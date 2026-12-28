from __future__ import annotations

import base64
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VALIDATOR_PATH = REPO_ROOT / "scripts" / "validate_bsl.py"

spec = importlib.util.spec_from_file_location("validate_bsl", VALIDATOR_PATH)
assert spec is not None and spec.loader is not None
validator = importlib.util.module_from_spec(spec)
sys.modules["validate_bsl"] = validator
spec.loader.exec_module(validator)

VALID_BSL = """// Test module — Powered by Heli
// POST https://getheli.ru/v1/chat/completions
Функция Тест()
    Ключ = "sk-heli-...";
    ЗащищенноеСоединение = Новый ЗащищенноеСоединениеOpenSSL;
    Соединение = Новый HTTPСоединение("getheli.ru", 443, , , , 60, ЗащищенноеСоединение);
    Возврат Соединение;
КонецФункции
"""


class TestValidateBsl(unittest.TestCase):
    def test_repository_src_passes(self) -> None:
        count, errors = validator.validate_paths([REPO_ROOT / "src"])
        self.assertEqual(count, 3)
        self.assertEqual(errors, [])

    def test_valid_synthetic_bsl_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "ok.bsl"
            p.write_text(VALID_BSL, encoding="utf-8")
            count, errors = validator.validate_paths([p])
            self.assertEqual(count, 1)
            self.assertEqual(errors, [])

    def test_disallowed_urls_and_hosts_fail(self) -> None:
        for bad_snippet in (
            'Адрес = "https://example.com/v1/chat/completions";',
            'Адрес = "http://getheli.ru/v1/chat/completions";',
            'С = Новый HTTPСоединение("example.com", 443, , , , 60, ЗащищенноеСоединениеOpenSSL);',
        ):
            with self.subTest(snippet=bad_snippet):
                errors = validator.validate_bsl_text(
                    bad_snippet + "\n// Powered by Heli\n", "bad.bsl"
                )
                self.assertTrue(errors, f"expected failure for {bad_snippet}")

    def test_hardcoded_keys_fail(self) -> None:
        for leak in (
            "sk-heli-9a8b7c6d5e4f3a2b1c",
            "Bearer sk-test12345678",
        ):
            with self.subTest(leak=leak):
                text = VALID_BSL.replace("sk-heli-...", leak)
                errors = validator.validate_bsl_text(text, "leak.bsl")
                self.assertTrue(any("hardcoded" in e for e in errors), errors)

    def test_missing_openssl_fails(self) -> None:
        bad = """// Powered by Heli
Соединение = Новый HTTPСоединение("getheli.ru", 443);
"""
        errors = validator.validate_bsl_text(bad, "no_ssl.bsl")
        self.assertTrue(any("ЗащищенноеСоединениеOpenSSL" in e for e in errors), errors)

    def test_missing_powered_by_heli_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "no_attr.bsl"
            p.write_text(VALID_BSL.replace("Powered by Heli", "No attribution"), encoding="utf-8")
            _, errors = validator.validate_paths([p])
            self.assertTrue(any("Powered by Heli" in e for e in errors), errors)

    def test_invalid_utf8_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = Path(tmpdir) / "cp1251.bsl"
            p.write_bytes(b"\xcf\xf0\xe8\xe2\xe5\xf2")  # invalid UTF-8
            errors, text = validator.validate_file(p)
            self.assertIsNone(text)
            self.assertTrue(any("UTF-8" in e for e in errors), errors)

    def test_blocked_term_fails(self) -> None:
        blocked = base64.b64decode("b3BlbnJvdXRlcg==").decode("utf-8")
        text = VALID_BSL + f"\n// {blocked}\n"
        errors = validator.validate_bsl_text(text, "blocked.bsl")
        self.assertTrue(any("blocked" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
