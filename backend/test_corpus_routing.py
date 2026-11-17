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

from app.agent import engine  # noqa: E402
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


if __name__ == "__main__":
    test_engine_prefers_corpus_over_curated_topic()
    test_chat_endpoint_uses_the_same_routing()
    test_wali_question_still_uses_wilaya_law()
    print("\nALL CORPUS ROUTING TESTS PASSED")
