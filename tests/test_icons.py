import io
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import icons  # noqa: E402


class TestIconsSearchAndCache(unittest.TestCase):
    def test_tier_prefixes_prioritize_openmoji_for_cartoon(self):
        self.assertEqual(icons.TIER_PREFIXES["cartoon"][0], "openmoji")
        self.assertIn("tabler", icons.TIER_PREFIXES["line"])
        self.assertIn("logos", icons.TIER_PREFIXES["logo"])

    def test_rank_results_prefers_higher_priority_prefix(self):
        raw = [
            "fluent-emoji-flat:bank",
            "noto:bank",
            "openmoji:bank",
            "streamline-emojis:bank",
        ]
        ranked = icons.rank_icon_ids(raw, tier="cartoon")
        self.assertEqual(ranked[0], "openmoji:bank")
        self.assertEqual(ranked[1], "streamline-emojis:bank")
        self.assertEqual(ranked[2], "noto:bank")
        self.assertEqual(ranked[3], "fluent-emoji-flat:bank")

    def test_fetch_svg_uses_local_cache_without_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / "cache"
            cached_file = cache_dir / "openmoji" / "bank.svg"
            cached_file.parent.mkdir(parents=True, exist_ok=True)
            sample_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 72 72"><path d="M0 0h72"/></svg>'
            cached_file.write_text(sample_svg, encoding="utf-8")

            with patch.object(icons, "CACHE_DIR", cache_dir), patch.object(
                icons, "_http_get_text", side_effect=AssertionError("should not hit network")
            ):
                got = icons.fetch_iconify_svg("openmoji:bank")
            self.assertEqual(got, sample_svg)


class TestIconsSanitizeAndGeminiFallback(unittest.TestCase):
    def test_sanitize_svg_prefixes_ids_and_strips_fixed_dimensions(self):
        raw = (
            '<?xml version="1.0"?>'
            '<svg xmlns="http://www.w3.org/2000/svg" width="72" height="72" viewBox="0 0 72 72">'
            '<defs><linearGradient id="g1"><stop offset="0"/></linearGradient></defs>'
            '<path fill="url(#g1)" d="M0 0h72"/></svg>'
        )
        out = icons.sanitize_svg_for_inline(raw, "openmoji:money-bag", id_prefix="m1")
        self.assertNotIn('width="72"', out)
        self.assertNotIn('height="72"', out)
        self.assertIn('viewBox="0 0 72 72"', out)
        self.assertIn('id="m1_g1"', out)
        self.assertIn("url(#m1_g1)", out)
        self.assertIn('data-wb-icon="openmoji:money-bag"', out)
        self.assertIn('class="wb-icon"', out)

    def test_build_contact_sheet_html_contains_all_candidates(self):
        svg_map = {
            "openmoji:bank": '<svg viewBox="0 0 72 72"><rect width="72" height="72"/></svg>',
            "noto:bank": '<svg viewBox="0 0 128 128"><circle cx="64" cy="64" r="50"/></svg>',
        }
        doc = icons.build_contact_sheet_html("bank", ["openmoji:bank", "noto:bank"], svg_map)
        self.assertIn("openmoji:bank", doc)
        self.assertIn("noto:bank", doc)
        self.assertIn("#FAF8F4", doc)

    def test_gemini_generate_blocks_without_confirmed_flag(self):
        res = icons.generate_gemini_illustration("pharmacist at counter", "out.png", confirmed=False)
        self.assertEqual(res["status"], "blocked")

    def test_gemini_generate_falls_back_cleanly_on_quota_error(self):
        err = urllib.error.HTTPError(
            url="https://generativelanguage.googleapis.com",
            code=429,
            msg="Too Many Requests",
            hdrs=None,
            fp=io.BytesIO(b'{"error":{"message":"Quota exceeded"}}'),
        )
        with patch.object(icons, "settings_key", return_value="fake-key"), patch(
            "urllib.request.urlopen", side_effect=err
        ):
            res = icons.generate_gemini_illustration("pharmacist", "out.png", confirmed=True)
        self.assertEqual(res["status"], "fallback")
        self.assertIn("429", res["reason"])

    def test_gemini_generate_falls_back_cleanly_when_no_key(self):
        with patch.object(icons, "settings_key", return_value=None):
            res = icons.generate_gemini_illustration("pharmacist", "out.png", confirmed=True)
        self.assertEqual(res["status"], "fallback")

    def test_gemini_generate_sends_api_key_in_header_not_url(self):
        captured = {}

        def _fake_urlopen(req, timeout=60):
            captured["req"] = req
            raise urllib.error.URLError("stop after capture")

        with patch.object(icons, "settings_key", return_value="secret-key-123"), patch(
            "urllib.request.urlopen", side_effect=_fake_urlopen
        ):
            icons.generate_gemini_illustration("pharmacist", "out.png", confirmed=True)

        req = captured["req"]
        self.assertNotIn("secret-key-123", req.full_url)
        self.assertNotIn("key=", req.full_url)
        headers_lower = {k.lower(): v for k, v in req.header_items()}
        self.assertEqual(headers_lower.get("x-goog-api-key"), "secret-key-123")

    def test_sanitize_svg_handles_single_quoted_attrs_and_url_quotes(self):
        raw = (
            "<svg xmlns='http://www.w3.org/2000/svg' width='72' height='72' viewBox='0 0 72 72'>"
            "<defs><linearGradient id='g1'><stop offset='0'/></linearGradient></defs>"
            "<path fill=\"url('#g1')\" stroke='url(\"#g1\")' href='#g1' d='M0 0h72'/></svg>"
        )
        out = icons.sanitize_svg_for_inline(raw, "openmoji:pill", id_prefix="m2")
        self.assertNotIn("width='72'", out)
        self.assertNotIn("height='72'", out)
        self.assertIn("viewBox='0 0 72 72'", out)
        self.assertIn("id='m2_g1'", out)
        self.assertIn("url('#m2_g1')", out)
        self.assertIn('url("#m2_g1")', out)
        self.assertIn("href='#m2_g1'", out)


if __name__ == "__main__":
    unittest.main()
