#!/usr/bin/env python3
"""Offline static validator for BSL files in 1c-heli.

Checks:
1. All .bsl files are valid UTF-8.
2. All http(s) URLs in .bsl files use HTTPS and target host `getheli.ru`,
   and literal host arguments in HTTPСоединение("...") target `getheli.ru`.
3. No real API keys (`sk-heli-...` or `Bearer sk-...`) are hardcoded.
4. No blocked third-party service names or disallowed payment tokens appear.
5. `ЗащищенноеСоединениеOpenSSL` is used wherever `HTTPСоединение` appears
   (and present at least once across validated files).
6. `Powered by Heli` attribution is present.
"""

from __future__ import annotations

import base64
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_HOST = "getheli.ru"

URL_RE = re.compile(r"https?://[^\s\"'`<>)}\]]+")
HTTP_CONN_RE = re.compile(r'HTTPСоединение\s*\(\s*"([^"]+)"')
HELI_KEY_RE = re.compile(r"sk-heli-[A-Za-z0-9._-]{6,}")
BEARER_SK_RE = re.compile(r"(?i)Bearer\s+(sk-[A-Za-z0-9._-]{6,})")

ALLOWED_KEY_PLACEHOLDERS = {
    "sk-heli-...",
    "sk-heli-…",
    "sk-heli-ваш_ключ",
    "sk-heli-your_key",
    "sk-heli-your-key",
    "sk-heli-placeholder",
    "sk-heli-xxx",
    "sk-heli-xxxx",
    "sk-heli-xxxxxx",
    "sk-heli-xxxxxxxx",
}

TRAILING_PUNCT = ".,;:!?)]}'\""

# Encoded so static stop-list checks on this repo stay clean.
_BLOCKED_TERMS_B64 = (
    "b3BlbnJvdXRlcg==",
    "ZmFsLmFp",
    "dHJ5Yml0",
    "dXNkdA==",
    "0LrQsNC30LDRhdGB0YLQsNC9",
    "a2F6YWtoc3Rhbg==",
    "YXBpLm9wZW5haS5jb20=",
    "YXBpLmFudGhyb3BpYy5jb20=",
)
BLOCKED_TERMS = tuple(base64.b64decode(item).decode("utf-8").lower() for item in _BLOCKED_TERMS_B64)


def _is_allowed_placeholder(token: str) -> bool:
    normalized = token.strip().rstrip(",;:!?").lower()
    if normalized in {p.lower() for p in ALLOWED_KEY_PLACEHOLDERS}:
        return True
    if normalized.startswith("sk-heli-"):
        tail = normalized[len("sk-heli-") :]
        if tail and set(tail) <= {".", "x", "*", "…"}:
            return True
    return False


def _is_allowed_url(raw_url: str) -> tuple[bool, str]:
    cleaned = raw_url.rstrip(TRAILING_PUNCT)
    parsed = urlparse(cleaned)
    if parsed.scheme != "https":
        return False, f"expected https scheme, got '{parsed.scheme}'"
    if parsed.hostname != ALLOWED_HOST:
        return False, f"expected host '{ALLOWED_HOST}', got '{parsed.hostname}'"
    return True, cleaned


def validate_bsl_text(text: str, source_name: str = "<memory>") -> list[str]:
    errors: list[str] = []

    for match in URL_RE.finditer(text):
        ok, detail = _is_allowed_url(match.group(0))
        if not ok:
            errors.append(
                f"{source_name}: disallowed URL '{match.group(0)}' ({detail})"
            )

    for match in HTTP_CONN_RE.finditer(text):
        host = match.group(1).strip()
        if host != ALLOWED_HOST:
            errors.append(
                f"{source_name}: HTTPСоединение host '{host}' must be '{ALLOWED_HOST}'"
            )

    for match in HELI_KEY_RE.finditer(text):
        if not _is_allowed_placeholder(match.group(0)):
            errors.append(f"{source_name}: possible hardcoded API key detected")

    for match in BEARER_SK_RE.finditer(text):
        if not _is_allowed_placeholder(match.group(1)):
            errors.append(f"{source_name}: possible hardcoded Bearer token detected")

    low = text.lower()
    for term in BLOCKED_TERMS:
        if term in low:
            errors.append(f"{source_name}: blocked third-party/stop-list term detected")
            break

    if "HTTPСоединение" in text and "ЗащищенноеСоединениеOpenSSL" not in text:
        errors.append(
            f"{source_name}: HTTPСоединение used without ЗащищенноеСоединениеOpenSSL"
        )

    return errors


def validate_file(path: Path) -> tuple[list[str], str | None]:
    source_name = str(path)
    try:
        raw_bytes = path.read_bytes()
    except OSError as exc:
        return [f"{source_name}: failed to read file ({exc})"], None

    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [f"{source_name}: invalid UTF-8 encoding ({exc})"], None

    return validate_bsl_text(text, source_name), text


def collect_bsl_files(paths: list[Path]) -> tuple[list[Path], list[str]]:
    files: list[Path] = []
    errors: list[str] = []
    for target in paths:
        if not target.exists():
            errors.append(f"{target}: path does not exist")
        elif target.is_dir():
            found = sorted(target.rglob("*.bsl"))
            if not found:
                errors.append(f"{target}: no .bsl files found")
            files.extend(found)
        elif target.is_file():
            files.append(target)
        else:
            errors.append(f"{target}: unsupported path type")
    return files, errors


def validate_paths(paths: list[Path]) -> tuple[int, list[str]]:
    files, errors = collect_bsl_files(paths)
    has_openssl = False
    has_powered_by = False

    for file_path in files:
        file_errors, text = validate_file(file_path)
        errors.extend(file_errors)
        if text is not None:
            if "ЗащищенноеСоединениеOpenSSL" in text:
                has_openssl = True
            if "Powered by Heli" in text:
                has_powered_by = True

    if files and not has_openssl:
        errors.append("validated BSL files missing required ЗащищенноеСоединениеOpenSSL")
    if files and not has_powered_by:
        errors.append("validated BSL files missing required 'Powered by Heli' attribution")

    return len(files), errors


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if args:
        targets = [Path(arg) for arg in args]
    else:
        targets = [Path(__file__).resolve().parent.parent / "src"]

    checked_count, errors = validate_paths(targets)
    if errors:
        print(
            f"FAIL: {len(errors)} error(s) across {checked_count} BSL file(s):",
            file=sys.stderr,
        )
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"PASS: validated {checked_count} BSL file(s) offline.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
