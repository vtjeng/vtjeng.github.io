# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "pyyaml==6.0.3"]
# ///
"""Offline checks for the project card updater."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import refresh_social_cards as cards
from PIL import Image

PAGE = "https://example.vtjeng.com/"
META = b'<meta name="twitter:image" content="/fallback"><meta content="card?a=1&amp;b=2" property="og:image">'


def webp(image):
    output = io.BytesIO()
    image.save(output, "WEBP", lossless=True)
    return output.getvalue()


def chart(offset):
    image = Image.new("RGB", cards.SIZE, "#f7f8f6")
    image.paste("black", (250, 48, 470, 68))
    image.paste("#efefef", (228, 311, 528, 313))
    for rank, colour in enumerate(["blue", "orange", "green", "gold", "pink", "purple"]):
        y = 140 + rank * 23 + offset
        image.paste(colour, (228, y, 528, y + 4))
        image.paste(colour, (564, y, 575, y + 4))
    return image


class SocialCards(unittest.TestCase):
    def test_rankings_exception_is_specific_to_tennis_and_its_design(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tennis.webp"
            path.write_bytes(webp(chart(0)))
            weekly = webp(chart(12))
            self.assertEqual(cards.skip_reason(path, weekly), "Routine rankings update")
            for part, box in [
                ("title", (250, 48, 470, 68)),
                ("legend", (564, 152, 575, 156)),
                ("baseline", (228, 311, 528, 313)),
                ("plot", (228, 120, 528, 310)),
            ]:
                with self.subTest(part=part):
                    redesigned = chart(12)
                    redesigned.paste("red", box)
                    self.assertIsNone(cards.skip_reason(path, webp(redesigned)))
            other = path.rename(path.with_name("other.webp"))
            self.assertIsNone(cards.skip_reason(other, weekly))

    def test_noise_does_not_advance_the_hash_or_replace_the_image(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            card = root / "assets/images/projects/cards/a.webp"
            card.parent.mkdir(parents=True)
            original = webp(Image.new("RGB", cards.SIZE, "white"))
            card.write_bytes(original)
            index = root / "_data/social_cards.json"
            index.parent.mkdir()
            index.write_text('{"a.webp": "original"}')
            (index.parent / "projects.yml").write_text(f"Games: [{{card: a.webp, url: {PAGE}}}]")
            noise = Image.new("RGB", cards.SIZE, "#fefefe")
            noise.putpixel((42, 42), (0, 0, 0))
            with patch.object(cards, "source_image", return_value=webp(noise)):
                self.assertEqual(cards.refresh(root), [])
            self.assertEqual(card.read_bytes(), original)
            self.assertEqual(index.read_text(), '{"a.webp": "original"}')

            # Even an isolated, small mark should count if it visibly changes a tile.
            noise.paste("black", (20, 20, 32, 32))
            self.assertIsNone(cards.skip_reason(card, webp(noise)))

    def test_discovery(self):
        self.assertEqual(cards.SocialImage().find(PAGE, META), PAGE + "card?a=1&b=2")
        self.assertEqual(
            cards.SocialImage().find(PAGE, META.split(b"><")[0] + b">"), PAGE + "fallback"
        )
        with self.assertRaises(ValueError):
            cards.SocialImage().find(PAGE, b"<html></html>")

    def test_reject_external_images(self):
        for url in ("http://example.vtjeng.com/card", "//elsewhere.example/card"):
            html = f'<meta property="og:image" content="{url}">'.encode()
            with patch.object(cards, "download", return_value=html) as fetch:
                with self.assertRaises(ValueError):
                    cards.source_image(PAGE)
                self.assertEqual(fetch.call_count, 1)

    def test_refresh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "assets/images/projects/cards"
            folder.mkdir(parents=True)
            index = root / "_data/social_cards.json"
            index.parent.mkdir()
            index.write_text('{"a.webp": "", "b.webp": ""}')
            (index.parent / "projects.yml").write_text(
                "Games:\n"
                f"  - {{card: a.webp, url: {PAGE}}}\n"
                f"  - {{card: b.webp, url: {PAGE}broken}}\n"
                f"  - {{card: custom.webp, url: {PAGE}custom}}\n"
            )
            (folder / "b.webp").write_bytes(b"original")
            data = io.BytesIO()
            Image.new("RGB", (1200, 630)).save(data, "PNG")
            with patch.object(
                cards, "source_image", side_effect=[data.getvalue(), b"broken"]
            ) as fetch:
                self.assertEqual(cards.refresh(root), ["b.webp"])
                self.assertEqual(fetch.call_count, 2)
            self.assertEqual((folder / "b.webp").read_bytes(), b"original")
            with Image.open(folder / "a.webp") as card:
                self.assertEqual((card.format, card.size), ("WEBP", (720, 378)))
            hashes = json.loads(index.read_text())
            self.assertTrue(hashes["a.webp"])
            self.assertEqual(hashes["b.webp"], "")
            index.write_text(json.dumps({"a.webp": hashes["a.webp"]}))
            with (
                patch.object(cards, "source_image", return_value=data.getvalue()),
                patch.object(cards, "thumbnail") as resize,
            ):
                self.assertEqual(cards.refresh(root), [])
                resize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
