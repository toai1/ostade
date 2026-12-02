"""Regression coverage: ordinary questions must reach the full corpus.

Run from the backend directory with ``python test_corpus_routing.py``.
"""

import asyncio
import os
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

os.environ.setdefault("OSTADE_DATA_DIR", tempfile.mkdtemp(prefix="ostade-routing-"))
os.environ.setdefault(
    "SECRET_KEY", "0123456789abcdef0123456789abcdef0123456789abcdef"
)

from app.agent import corpus_search, engine, legal_refs, research  # noqa: E402
from app.api import agent as agent_api  # noqa: E402


CASES = [
    (
        "What is the notice period for dismissal in Algeria?",
        "loi-90-11",
        "notice periods",
    ),
    (
        "How do I obtain a building permit in Algeria?",
        "loi-90-29",
        "building permits",
    ),
    (
        "What are the conditions for marriage in Algeria?",
        "loi-84-11",
        "marriage",
    ),
    (
        "How do I register a company in Algeria?",
        "ordonnance-75-59",
        "companies",
    ),
]


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("ok -", message)


def test_engine_prefers_corpus_over_curated_topic():
    for question, expected_key, expected_phrase in CASES:
        result = asyncio.run(
            engine.answer_question(question, language="en", fast=True, country="DZ")
        )
        topics = [str(item) for item in result.get("topics") or []]
        answer = str(result.get("answer") or "")
        print(question, "->", result.get("engine"), topics)
        check(result.get("engine") == "corpus", f"{question}: corpus answer")
        check(expected_key in topics, f"{question}: finds {expected_key}")
        check("loi-12-07" not in topics, f"{question}: does not default to the wilaya law")
        check(expected_phrase in answer.lower(), f"{question}: English lead is on topic")
        check("Official Journal" in answer, f"{question}: names the public publisher")


def test_chat_endpoint_uses_the_same_routing():
    async def no_row(*_args, **_kwargs):
        return None

    class Member:
        id = "routing-test-id"
        username = "routing-test"

    with patch.object(agent_api, "_require_access", lambda _user: None), patch.object(
        agent_api, "_load_agent_row", no_row
    ), patch.object(agent_api, "_country_for", lambda _payload, _user: "DZ"):
        for question, expected_key, _phrase in CASES:
            payload = agent_api.ChatPayload(
                message=question, language="en", fast=True
            )
            result = asyncio.run(
                agent_api.agent_chat(payload, current_user=Member(), db=None)
            )
            topics = [str(item) for item in result.get("topics") or []]
            print("/chat", question, "->", result.get("engine"), topics)
            check(result.get("engine") == "corpus", f"/chat: {question} uses corpus")
            check(expected_key in topics, f"/chat: {question} finds {expected_key}")
            check("loi-12-07" not in topics, f"/chat: {question} is not the wilaya law")


def test_wali_question_still_uses_wilaya_law():
    result = asyncio.run(
        engine.answer_question(
            "What are the powers of the wali in Algeria?",
            language="en",
            fast=True,
            country="DZ",
        )
    )
    topics = [str(item) for item in result.get("topics") or []]
    check("loi-12-07" in topics, "wali question still cites the wilaya law")


def test_old_foreign_country_does_not_leak_into_a_new_question():
    history = [
        {"role": "user", "content": "Can you answer a legal question in the United States?"},
        {"role": "assistant", "content": "United States law context."},
    ]
    result = asyncio.run(
        engine.answer_question(
            "banana rocket spaceship",
            language="en",
            history=history,
            fast=True,
            country="DZ",
        )
    )
    check(
        result.get("jurisdiction", {}).get("code") == "DZ",
        "a stale foreign country is not applied to an unrelated new question",
    )
    unrelated = asyncio.run(
        engine.answer_question(
            "Can you answer a legal question in the United States?",
            language="en",
            fast=True,
            country="DZ",
        )
    )
    check(
        "2020 United States census" not in str(unrelated.get("answer") or ""),
        "foreign scope requests do not return unrelated census or encyclopedia text",
    )


def test_self_corrections_reset_the_previous_topic():
    history = [
        {"role": "user", "content": "What are the conditions for marriage in Algeria?"},
        {"role": "assistant", "content": "Marriage is governed by the Family Code."},
    ]
    corrections = [
        "No, I meant divorce procedure",
        "Actually, I meant employment dismissal",
        "Correction: I was asking about company registration",
        "لا بل المقصود الطلاق",
    ]
    for correction in corrections:
        merged = engine._merge_history(correction, history)
        safe = correction.encode("ascii", "backslashreplace").decode("ascii")
        check(
            merged == correction,
            f"self-correction resets context: {safe}",
        )


def test_self_corrections_reset_the_previous_topic():
    history = [
        {"role": "user", "content": "What are the conditions for marriage in Algeria?"},
        {"role": "assistant", "content": "Marriage is governed by the Family Code."},
    ]
    corrections = [
        "No, I meant divorce procedure",
        "Actually, I meant employment dismissal",
        "Correction: I was asking about company registration",
        "لا بل المقصود الطلاق",
    ]
    for correction in corrections:
        merged = engine._merge_history(correction, history)
        safe = correction.encode("ascii", "backslashreplace").decode("ascii")
        check(
            merged == correction,
            f"self-correction resets context: {safe}",
        )


def test_civil_code_exact_article_misspellings_and_followups():
    cases = [
        ("tell me about article 132 civil law what does it say", "132"),
        ("aticle 130 civil law", "130"),
        ("tell me about aricle 179 civil law what does it say", "179"),
        ("article 446 commercial code", "446"),
        ("artcle 7 family code", "7"),
        ("aricle 56 planning and urban development law", "56"),
        ("aticle 10 labour law", "10"),
        ("المادة 132 من القانون المدني", "132"),
    ]
    for question, article_number in cases:
        parsed = legal_refs.parse_citation(question)
        check(
            parsed is not None and parsed["article"] == article_number,
            f"parses misspelled Civil Code citation {article_number}",
        )
        answer = asyncio.run(
            engine.answer_question(
                question,
                language="en",
                fast=True,
                country="DZ",
            )
        )
        check(answer.get("engine") == "statute", f"{article_number}: exact statute wins")
        check(
            any(
                str(citation.get("title") or "").endswith(f"Article {article_number}")
                for citation in answer.get("citations") or []
            ),
            f"{article_number}: exact article citation is retained",
        )
        history = [
            {"role": "user", "content": question},
            {"role": "assistant", "content": str(answer.get("answer") or "")},
        ]
        followup = asyncio.run(
            engine.answer_question(
                "Explain it",
                language="en",
                history=history,
                fast=True,
                country="DZ",
            )
        )
        check(
            followup.get("engine") == "statute",
            f"{article_number}: Explain it stays on the exact article",
        )
        check(
            any(
                str(citation.get("title") or "").endswith(f"Article {article_number}")
                for citation in followup.get("citations") or []
            ),
            f"{article_number}: follow-up retains the same article",
        )


def test_typo_multilingual_and_followup_retrieval():
    cases = [
        ("What are the rules for marrige in Algeria?", "en", "loi-84-11"),
        ("What does zwaj require in Algeria?", "en", "loi-84-11"),
        ("I was dismissed from work without a notice period", "en", "loi-90-11"),
        ("ما هي شروط الزواج في الجزائر؟", "ar", "loi-84-11"),
    ]
    for question, language, expected_key in cases:
        hits = corpus_search.search(question, language, limit=4)
        keys = [hit["key"] for hit in hits]
        safe_question = question.encode("ascii", "backslashreplace").decode("ascii")
        print("retrieval", safe_question, "->", keys)
        check(expected_key in keys, f"retrieves {expected_key} for {safe_question}")

    history = [
        {"role": "user", "content": "What are the conditions for marriage in Algeria?"},
        {"role": "assistant", "content": "The marriage code sets conditions."},
    ]
    merged = engine._merge_history("Explain it", history)
    hits = corpus_search.search(merged, "en", limit=4)
    check("marriage" in merged.lower(), "resolves 'Explain it' to the prior legal topic")
    check(
        any(hit["key"] == "loi-84-11" for hit in hits),
        "follow-up retrieval keeps the marriage-law source",
    )

    answer = asyncio.run(
        engine.answer_question(
            "What are the rules for marrige in Algeria?",
            language="en",
            fast=True,
            country="DZ",
        )
    )
    check(
        "loi-84-11" in [str(item) for item in answer.get("topics") or []],
        "end-to-end typo question answers from the family code",
    )
    followup_answer = asyncio.run(
        engine.answer_question(
            "Explain it",
            language="en",
            history=history,
            fast=True,
            country="DZ",
        )
    )
    check(
        "loi-84-11" in [str(item) for item in followup_answer.get("topics") or []],
        "end-to-end 'Explain it' follow-up stays on the family code",
    )
    exact = asyncio.run(
        engine.answer_question(
            "article 7 of law 84-11",
            language="en",
            fast=True,
            country="DZ",
        )
    )
    check(exact.get("engine") == "statute", "exact article lookup outranks topic retrieval")
    check(
        "Article 7" in str(exact.get("citations") or []),
        "exact citation response names the requested article",
    )
    article_history = [
        {
            "role": "user",
            "content": "Article 7 of Law 84-11, what does it say?",
        },
        {
            "role": "assistant",
            "content": str(exact.get("answer") or ""),
        },
    ]
    article_followup = asyncio.run(
        engine.answer_question(
            "Explain it",
            language="en",
            history=article_history,
            fast=True,
            country="DZ",
        )
    )
    check(
        article_followup.get("engine") == "statute",
        "follow-up Explain it stays on the most recent exact article",
    )
    check(
        "Article 7" in str(article_followup.get("citations") or []),
        "exact-article follow-up retains the requested article",
    )
    article_999_history = [
        {"role": "user", "content": "Article 999 of Law 84-11"},
        {"role": "assistant", "content": "No such article."},
    ]
    missing_article = asyncio.run(
        engine.answer_question(
            "Article 999 of Law 84-11",
            language="en",
            history=article_999_history,
            fast=True,
            country="DZ",
        )
    )
    check(
        missing_article.get("engine") == "none",
        "an out-of-range article does not crash the assistant",
    )

def test_online_provider_sends_only_current_question_and_evidence():
    captured = {}

    async def fake_provider(_config, _system, turns, _deep, _on_token):
        captured["turns"] = turns
        return "The retrieved law says this.", None

    history = [
        {"role": "user", "content": "Client's unrelated confidential address: 12 Rue Test."},
        {"role": "assistant", "content": "Unrelated prior answer."},
    ]
    question = "What does the labour law say about dismissal notice?"
    evidence = [
        {
            "title": "Official legal excerpt",
            "source": "Official Journal",
            "url": "https://example.test/law",
            "extract": "The employment law provides a notice period.",
        }
    ]
    member_source = {
        "title": "PRIVATE CLIENT NAME",
        "url": "https://example.test/document?token=private-access-token",
        "text": (
            "The dismissal notice period is set by the employment law. "
            "Unrelated client residential address: 99 Orchard Road."
        ),
    }
    with patch.object(engine, "_ask_openai", fake_provider):
        result = asyncio.run(
            engine._ask_llm(
                question + "\nSources:\n" + member_source["text"],
                "en",
                [],
                history=history,
                web_sources=evidence,
                provided_sources=[member_source],
                agent={
                    "provider": "openai",
                    "api_key": "test-key-not-for-logs",
                    "model": "test-model",
                },
            )
        )
    serialized_turns = str(captured.get("turns") or [])
    check(len(captured["turns"]) == 1, "online request contains one current user turn")
    check(question in serialized_turns, "online request contains the current question")
    check("Official legal excerpt" in serialized_turns, "online request contains retrieved evidence")
    check("confidential address" not in serialized_turns, "online request omits unrelated history")
    check("test-key-not-for-logs" not in serialized_turns, "online request omits API credentials")
    check("PRIVATE CLIENT NAME" not in serialized_turns, "online request omits private source titles")
    check("private-access-token" not in serialized_turns, "online request omits private source URLs")
    check("99 Orchard Road" not in serialized_turns, "online request omits unrelated document text")
    check("dismissal notice period" in serialized_turns, "online request includes relevant source text")
    check(result and result.get("text"), "online provider answer is accepted")


def test_long_user_source_is_reduced_to_relevant_excerpt():
    unrelated = "This paragraph discusses unrelated office administration. " * 40
    relevant = "The dismissal notice period is specified in this employment clause."
    excerpt = engine._relevant_excerpt(
        unrelated + " " + relevant + " " + unrelated,
        "dismissal notice period",
        180,
    )
    check("dismissal notice period" in excerpt, "long source retains the relevant legal passage")
    check("office administration" not in excerpt, "long source excludes unrelated passages")


def test_legal_model_answer_is_blocked_without_retrieved_evidence():
    called = False

    async def fake_provider(*_args, **_kwargs):
        nonlocal called
        called = True
        return "An unsupported legal answer.", None

    with patch.object(engine, "_ask_openai", fake_provider):
        result = asyncio.run(
            engine._ask_llm(
                "Can I sue my employer?",
                "en",
                [],
                agent={"provider": "openai", "api_key": "test-key", "model": "test-model"},
            )
        )
    check(not called, "model is not asked to invent unsupported legal guidance")
    check("No relevant legal source" in result.get("error", ""), "missing legal evidence is explicit")


def test_online_provider_failure_keeps_grounded_fallback_visible():
    async def failed_provider(_config, _system, _turns, _deep, _on_token):
        return "", "OpenAI rate-limited the request (HTTP 429)."

    with patch.object(engine, "_ask_openai", failed_provider):
        result = asyncio.run(
            engine._ask_llm(
                "What does the labour law say about dismissal notice?",
                "en",
                [],
                web_sources=[
                    {
                        "title": "Official legal excerpt",
                        "source": "Official Journal",
                        "url": "https://example.test/law",
                        "extract": "The employment law provides a notice period.",
                    }
                ],
                agent={"provider": "openai", "api_key": "test-key", "model": "test-model"},
            )
        )
    fallback = {"answer": "The source-only answer.", "engine": "web"}
    engine._apply_llm(fallback, result)
    check(fallback["answer"] == "The source-only answer.", "provider failure keeps the source answer")
    check(fallback["engine"] == "web", "provider failure does not masquerade as an AI answer")
    check(fallback.get("model_status") == "failed", "provider failure is reported")
    check("429" in fallback.get("model_error", ""), "provider failure explains the rate limit")


def test_model_explanation_preserves_retrieved_article_text():
    original = "Article 7: Exact wording from the retrieved statute."
    answer = {
        "answer": original,
        "language": "en",
        "citations": [{"title": "Family Code — Article 7", "url": "https://example.test"}],
    }
    engine._apply_llm(
        answer,
        {
            "text": "In plain language, this provision explains the marriage conditions.",
            "provider": "openai",
            "provider_label": "OpenAI",
            "model": "test-model",
        },
    )
    check(answer["answer"].startswith(original), "AI explanation preserves the exact retrieved text")
    check("Plain-language explanation" in answer["answer"], "AI explanation is clearly separated")


def test_deep_research_uses_shared_provider_error_contract():
    captured = {}

    async def failed_provider(_config, _system, _turns, _deep, _on_token):
        captured["turns"] = _turns
        return "", "OpenAI did not respond before the request timed out."

    with patch.object(engine, "_ask_openai", failed_provider):
        result = asyncio.run(
            research._synthesize(
                "What notice period does this law provide?",
                "en",
                [
                    {
                        "index": 1,
                        "member": True,
                        "title": "PRIVATE CLIENT NAME",
                        "url": "https://example.test/doc?token=private-access-token",
                        "text": (
                            "The client's private address is 99 Orchard Road, "
                            "which appears only in this personal source file."
                        ),
                    },
                    {
                        "index": 2,
                        "member": True,
                        "title": "PRIVATE SOURCE TITLE",
                        "url": "https://example.test/other?token=another-private-token",
                        "text": (
                            "The law sets the notice period. "
                            "The client's private address is 99 Orchard Road."
                        ),
                    }
                ],
                {"provider": "openai", "api_key": "test-key", "model": "test-model"},
                None,
            )
        )
    check(not result[0], "deep research rejects an incomplete provider answer")
    check("timed out" in (result[3] or ""), "deep research preserves the provider failure reason")
    sent = str(captured.get("turns") or [])
    check("PRIVATE CLIENT NAME" not in sent, "deep research omits private source titles")
    check("PRIVATE SOURCE TITLE" not in sent, "deep research omits later private source titles")
    check("private-access-token" not in sent, "deep research omits private source URLs")
    check("another-private-token" not in sent, "deep research omits later private source URLs")
    check("99 Orchard Road" not in sent, "deep research omits irrelevant document text")
    check("notice period" in sent, "deep research sends relevant excerpts")
    check(
        "[2] Member-provided excerpt" in sent,
        "deep research keeps citation numbers aligned after relevance filtering",
    )


if __name__ == "__main__":
    test_engine_prefers_corpus_over_curated_topic()
    test_chat_endpoint_uses_the_same_routing()
    test_wali_question_still_uses_wilaya_law()
    test_typo_multilingual_and_followup_retrieval()
    test_online_provider_sends_only_current_question_and_evidence()
    test_long_user_source_is_reduced_to_relevant_excerpt()
    test_legal_model_answer_is_blocked_without_retrieved_evidence()
    test_online_provider_failure_keeps_grounded_fallback_visible()
    test_model_explanation_preserves_retrieved_article_text()
    test_deep_research_uses_shared_provider_error_contract()
    print("\nALL CORPUS ROUTING TESTS PASSED")
