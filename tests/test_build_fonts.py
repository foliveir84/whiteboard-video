import os
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import build  # noqa: E402
import common  # noqa: E402


class TestWhiteboardHandFont(unittest.TestCase):
    def test_whiteboard_style_resolves_existing_patrick_hand_font(self):
        with tempfile.TemporaryDirectory() as tmp:
            style = common.load_style(tmp, style_arg="whiteboard")
            hand_font = style["theme"].get("hand_font")
            self.assertIsNotNone(hand_font)
            self.assertTrue(os.path.isfile(hand_font), f"hand_font file not found: {hand_font}")
            self.assertIn("PatrickHand", os.path.basename(hand_font))

    def test_build_emits_fhand_font_face_and_copies_font(self):
        with tempfile.TemporaryDirectory() as tmp:
            script_path = Path(tmp) / "script.md"
            script_path.write_text(
                "Title: Font Test\n"
                "Voice: none\n"
                "Style: whiteboard\n"
                "Aspect: 16:9\n\n"
                "## Scenes\n"
                "| id | start | end | visual |\n"
                "|----|-------|-----|--------|\n"
                "| s01 | 0 | 2 | number: 42 ; Test |\n",
                encoding="utf-8",
            )
            build.build(tmp)
            font_dst = Path(tmp) / "hf" / "assets" / "fonts" / "PatrickHand-Regular.ttf"
            index_html = Path(tmp) / "hf" / "index.html"
            self.assertTrue(font_dst.is_file(), f"Copied font missing: {font_dst}")
            html = index_html.read_text(encoding="utf-8")
            self.assertIn('font-family: "Fhand"', html)


if __name__ == "__main__":
    unittest.main()
