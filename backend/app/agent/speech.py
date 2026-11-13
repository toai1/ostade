"""Speech helpers for Ostade.

* Speech-to-text runs fully offline through the bundled ``whisper.cpp``
  executable and a multilingual Whisper base model. Arabic, French and English
  are supported; when the caller is unsure the language is auto-detected and an
  Arabic result is preferred over a transliteration.
* Text-to-speech uses the Edge neural voices (natural male voices in Arabic,
  French and English). If the network is unavailable the client falls back to
  the system voices.
* :func:`plain_speech` turns a formatted answer into something that sounds
  natural when read aloud: no ``**``, no bullets, no numbering, no URLs and no
  citation markers.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Optional

from app.core.config import settings

WHISPER_LANGUAGES = {"ar": "ar", "fr": "fr", "en": "en"}

TTS_VOICES = {
    "ar": ["ar-DZ-IsmaelNeural", "ar-SA-HamedNeural", "ar-EG-ShakirNeural"],
    "fr": ["fr-FR-HenriNeural", "fr-FR-RemyMultilingualNeural", "fr-FR-ClaudeNeural"],
    "en": ["en-US-AndrewNeural", "en-US-GuyNeural", "en-GB-ThomasNeural"],
}

# A short legal vocabulary helps the base Whisper model with legal terms.
# whisper.cpp accepts this as an initial prompt; it is deliberately kept well
# below the 224-token window.
#
# Arabic is intentionally absent: with the bundled base model any Arabic
# ``--prompt`` at all (even a five-word one) makes ``-l ar`` collapse to a bare
# "؟" or mangles the transcript. Without a prompt the same audio transcribes
# correctly, so Arabic relies on the language flag and the auto-detect retry in
# :func:`transcribe_audio` instead.
WHISPER_PROMPTS = {
    "fr": (
        "Question juridique algérienne. tribunal, juge, avocat, divorce, pension "
        "alimentaire, garde des enfants, héritage, chèque sans provision, "
        "licenciement, salaire, procédure, appel, code de la famille."
    ),
    "en": (
        "Algerian legal question. court, judge, lawyer, divorce, alimony, child "
        "custody, inheritance, bounced cheque, dismissal, salary, procedure, appeal."
    ),
}

_ARABIC_RE = re.compile(r"[\u0600-\u06FF]")
_LATIN_RE = re.compile(r"[A-Za-zÀ-ÿ]")
_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\uFE0F\u200D]"
)
_HTML_RE = re.compile(r"<[^>]{1,80}>")
_URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.I)
_MD_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_CITATION_RE = re.compile(r"【[^】]*】|\[(?:\d{1,3}|[a-zA-Z]{0,4}\d{1,3})\]")
_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s*", re.M)
_BULLET_RE = re.compile(
    r"^\s*(?:[-*+•·▪◦–—]|\(?\d{1,2}[.)\]]|[٠-٩]{1,2}[.)\]]|[A-Za-z][.)])\s+",
    re.M,
)
_TABLE_RULE_RE = re.compile(r"^\s*\|?[\s:|-]{3,}\|?\s*$", re.M)


def _candidate_dirs() -> list[Path]:
    dirs: list[Path] = []
    env = (os.environ.get("WHISPER_DIR") or "").strip()
    if env:
        dirs.append(Path(env))
    here = Path(__file__).resolve()
    backend = here.parents[2] if len(here.parents) > 2 else here.parent
    project = backend.parent
    dirs.extend(
        [
            backend / "whisper-dist",
            project / "whisper-dist",
            Path(sys.executable).resolve().parent / "whisper",
            Path(sys.executable).resolve().parent.parent / "whisper",
        ]
    )
    return dirs


def _whisper_binary(directory: Path) -> Optional[Path]:
    """Return the whisper.cpp CLI in ``directory`` for any platform.

    Windows builds ship ``whisper-cli.exe``; macOS/Linux builds ship
    ``whisper-cli`` (older releases used ``main``).
    """
    for name in ("whisper-cli.exe", "whisper-cli", "main.exe", "main"):
        candidate = directory / name
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def whisper_dir() -> Optional[Path]:
    for directory in _candidate_dirs():
        try:
            if _whisper_binary(directory) is not None and (directory / "ggml-base.bin").is_file():
                return directory
        except OSError:
            continue
    return None


def speech_available() -> bool:
    return whisper_dir() is not None


# ---------------------------------------------------------------------------
# Reading answers aloud
# ---------------------------------------------------------------------------


def _strip_diacritics(value: str) -> str:
    return "".join(
        char
        for char in unicodedata.normalize("NFD", value)
        if unicodedata.category(char) != "Mn"
    )


def guess_language(text: str, fallback: str = "fr") -> str:
    """Infer the language of a transcript from the script it uses."""
    value = str(text or "")
    arabic = len(_ARABIC_RE.findall(value))
    latin = len(_LATIN_RE.findall(value))
    if arabic >= 3 and arabic >= latin * 0.35:
        return "ar"
    if latin:
        lowered = _strip_diacritics(value.lower())
        french = (
            " le ", " la ", " les ", " des ", " une ", " est ", " pour ", " dans ",
            " avec ", " que ", " qui ", " pas ", " sur ", " mon ", " ma ", " je ",
        )
        english = (
            " the ", " and ", " is ", " are ", " was ", " for ", " with ", " what ",
            " how ", " my ", " can ", " should ", " does ", " this ",
        )
        fr_hits = sum(1 for token in french if token in f" {lowered} ")
        en_hits = sum(1 for token in english if token in f" {lowered} ")
        if fr_hits or en_hits:
            return "fr" if fr_hits >= en_hits else "en"
        if "ç" in value.lower() or "œ" in value.lower():
            return "fr"
    return fallback


def plain_speech(text: str, language: Optional[str] = None, limit: int = 1800) -> str:
    """Return a clean, speakable version of a formatted answer.

    Markdown emphasis, bullet/number markers, headings, tables, links, URLs,
    emoji and inline citation markers are removed, and line breaks become short
    pauses so the voice reads in sentences instead of spelling symbols out.
    """
    value = str(text or "")
    lang = (language or "").strip().lower()
    if lang not in ("ar", "fr", "en"):
        lang = guess_language(value) if value.strip() else "fr"
    comma = "،" if lang == "ar" else ","

    # Fenced code, images, links, citations and raw HTML never belong in audio.
    value = re.sub(r"```[\s\S]*?```", " ", value)
    value = _MD_IMAGE_RE.sub(" ", value)
    value = _MD_LINK_RE.sub(r"\1", value)
    value = _CITATION_RE.sub(" ", value)
    value = _HTML_RE.sub(" ", value)
    value = _URL_RE.sub(" ", value)
    value = _EMOJI_RE.sub(" ", value)
    # A source list at the end is for the eyes, not for the voice.
    value = re.split(
        r"\n\s*(?:المصادر|المراجع|الروابط|sources?|references?|citations?|links?)\s*[:：]",
        value,
        maxsplit=1,
        flags=re.I,
    )[0]

    # Headings, list markers and table separators.
    value = _TABLE_RULE_RE.sub(" ", value)
    value = _HEADING_RE.sub("", value)
    value = _BULLET_RE.sub("", value)
    value = value.replace("|", f" {comma} ")

    # Emphasis / inline code / quote markers, keeping the words themselves.
    value = value.replace("**", "").replace("__", "")
    value = value.replace("`", "").replace("~~", "")
    value = re.sub(r"(?<!\w)[*_](\S[^*_\n]*?)[*_](?!\w)", r"\1", value)
    value = re.sub(r"^\s*>\s?", "", value, flags=re.M)
    value = value.replace("•", " ").replace("·", " ")
    value = value.replace("—", f" {comma} ").replace("–", f" {comma} ")
    # Brackets left behind by removed links or citations.
    value = re.sub(r"\(\s*\)|\[\s*\]|\{\s*\}", " ", value)
    value = re.sub(rf"\(\s*(?=[{re.escape(comma)}.;]|$)", " ", value)
    value = re.sub(rf"[\s{re.escape(comma)}]+\)", ")", value)

    # Normalise spacing without leaving " ," or double punctuation.
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\s*\n\s*", "\n", value)
    value = re.sub(r"\n{2,}", "\n", value)
    value = re.sub(rf"\s*{re.escape(comma)}\s*{re.escape(comma)}+", comma, value)
    value = re.sub(r"\s+([.,;:!?%])", r"\1", value)
    value = re.sub(r"([.,;:!?])\1+", r"\1", value)
    value = re.sub(rf"([.!?{re.escape(comma)}])\s*(?=[.!?{re.escape(comma)}])", "", value)

    # Newlines become sentence pauses, not one long run-on sentence.
    lines = [line.strip(" .;:،") for line in value.splitlines() if line.strip()]
    value = f"{comma} ".join(line for line in lines if line)
    value = re.sub(rf"\s*{re.escape(comma)}\s*{re.escape(comma)}+", comma, value)
    value = re.sub(r"[ \t]+", " ", value).strip()

    if limit and len(value) > limit:
        cut = value[:limit]
        boundary = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"), cut.rfind("،"))
        value = (cut[: boundary + 1] if boundary > limit * 0.55 else cut).strip()
        if value and value[-1] not in ".!?،":
            value += "."
    return value


# ---------------------------------------------------------------------------
# Speech to text
# ---------------------------------------------------------------------------


def _clean_transcript(text: str) -> str:
    lines = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        # whisper-cli prints progress lines that we never want in the box.
        if line.startswith(("whisper_", "load_", "read_audio", "system_info", "main:")):
            continue
        line = re.sub(r"^\[[\d:.\s>-]+\]\s*", "", line)
        lines.append(line)
    cleaned = " ".join(lines).strip()
    # Some builds wrap every word on its own line; collapse the padding.
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\s+([.,;:!?،؛])", r"\1", cleaned)
    return cleaned.strip(" -–—")


def _audio_suffix(data: bytes) -> str:
    if data[:4] == b"OggS":
        return ".ogg"
    if data[:4] == b"RIFF":
        return ".wav"
    if data[:4] == b"\x1aE\xdf\xa3":
        return ".webm"
    if data[4:8] == b"ftyp":
        return ".m4a"
    if data[:3] == b"ID3" or data[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return ".mp3"
    return ".wav"


async def _run_whisper(
    executable: Path,
    model: Path,
    path: str,
    language: str,
) -> str:
    command = [
        str(executable),
        "-m",
        str(model),
        "-f",
        path,
        "-l",
        language or "auto",
        "-nt",
        "-np",
        "-t",
        str(max(2, min(8, os.cpu_count() or 4))),
    ]
    prompt = WHISPER_PROMPTS.get(language)
    if prompt:
        command.extend(["--prompt", prompt])
    if os.name != "nt":
        # Some unpackers drop the executable bit; restore it before spawning.
        try:
            executable.chmod(executable.stat().st_mode | 0o111)
        except OSError:
            pass
    creationflags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        creationflags=creationflags,
    )
    try:
        stdout, _stderr = await asyncio.wait_for(process.communicate(), timeout=120)
    except asyncio.TimeoutError:
        process.kill()
        await process.wait()
        return ""
    return _clean_transcript(stdout.decode("utf-8", errors="replace"))


def _clean_arabic(text: str) -> bool:
    value = str(text or "")
    arabic = len(_ARABIC_RE.findall(value))
    latin = len(_LATIN_RE.findall(value))
    return arabic >= 3 and arabic >= latin


def _clean_latin(text: str) -> bool:
    value = str(text or "")
    arabic = len(_ARABIC_RE.findall(value))
    latin = len(_LATIN_RE.findall(value))
    return latin >= 3 and latin > arabic


async def transcribe_audio(data: bytes, language: str = "") -> str:
    """Transcribe a WAV/MP3/WebM recording with the bundled whisper model.

    A French or English UI used to make Whisper transliterate Arabic speech.
    Now a second, auto-detected pass is tried whenever the first transcript has
    no Arabic letters, so Arabic is recognised even when the interface is in
    another language.
    """
    directory = whisper_dir()
    if directory is None or not data:
        return ""
    executable = _whisper_binary(directory)
    if executable is None:
        return ""
    model = directory / "ggml-base.bin"
    requested = WHISPER_LANGUAGES.get((language or "").strip().lower(), "")
    suffix = _audio_suffix(data)

    handle, path = tempfile.mkstemp(prefix="ostade-", suffix=suffix)
    try:
        with os.fdopen(handle, "wb") as audio:
            audio.write(data)
        first = await _run_whisper(executable, model, path, requested)
        # A transcript is "cleanly Arabic" when Arabic letters dominate. A mixed
        # result (transliteration, or a half-translated sentence) is not trusted
        # even when the UI language is Arabic.
        if _clean_arabic(first):
            return first
        # Either the forced language produced no clean result, or the UI
        # language is French/English and the audio may still be Arabic. One
        # auto-detected pass settles it in both directions.
        auto = await _run_whisper(executable, model, path, "")
        candidates = [text for text in (first, auto) if text]
        arabic = [text for text in candidates if _clean_arabic(text)]
        if arabic:
            return max(arabic, key=lambda text: len(_ARABIC_RE.findall(text)))
        latin = [text for text in candidates if _clean_latin(text)]
        if latin:
            return max(latin, key=lambda text: len(_LATIN_RE.findall(text)))
        return candidates[0] if candidates else ""
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Text to speech
# ---------------------------------------------------------------------------


def _cache_dir() -> Path:
    base = Path(settings.PROCESSED_DIR or ".").resolve().parent
    target = base / "tts"
    try:
        target.mkdir(parents=True, exist_ok=True)
    except OSError:
        target = Path(tempfile.gettempdir()) / "ostade-tts"
        target.mkdir(parents=True, exist_ok=True)
    return target


async def synthesize_speech(text: str, language: str = "fr") -> bytes:
    """Return MP3 audio for ``text`` using a natural neural voice."""
    lang = language if language in TTS_VOICES else guess_language(text, "fr")
    spoken = plain_speech(text, lang)
    if not spoken:
        return b""
    digest = hashlib.sha256(f"{lang}:{spoken}".encode("utf-8")).hexdigest()[:24]
    cached = _cache_dir() / f"{digest}.mp3"
    if cached.is_file() and cached.stat().st_size > 1000:
        return cached.read_bytes()

    try:
        import edge_tts
    except Exception:
        return b""

    async def render(current_voice: str) -> bytearray:
        communicate = edge_tts.Communicate(spoken, current_voice, rate="+2%")
        audio = bytearray()
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio":
                audio.extend(chunk.get("data") or b"")
        return audio

    for voice in TTS_VOICES[lang]:
        try:
            audio = await asyncio.wait_for(render(voice), timeout=12)
            if len(audio) > 1000:
                try:
                    cached.write_bytes(bytes(audio))
                except OSError:
                    pass
                return bytes(audio)
        except Exception:
            continue
    return b""
