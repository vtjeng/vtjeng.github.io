# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "pyyaml==6.0.3"]
# ///
"""Refresh the thumbnails listed in _data/social_cards.json from their projects' public pages."""

import hashlib
import io
import json
import os
import re
import sys
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import yaml
from PIL import Image, ImageChops, ImageOps, ImageStat

ROOT = Path(__file__).resolve().parents[1]
SIZE = (720, 378)


class SocialImage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = {}

    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            meta = dict(attrs)
            key = (meta.get("property") or meta.get("name") or "").lower()
            value = (meta.get("content") or "").strip()
            if value:
                self.urls.setdefault(key, value)

    def find(self, page, html):
        self.feed(html.decode("utf-8", errors="replace"))
        for key in ("og:image", "og:image:url", "twitter:image", "twitter:image:src"):
            if key in self.urls:
                return urljoin(page, self.urls[key])
        raise ValueError("no social image in page metadata")


# Do not let a redirect bypass the same-origin check on the image URL.
class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def download(url, limit):
    request = Request(
        url, headers={"User-Agent": "vtjeng.com project thumbnails", "Cache-Control": "no-cache"}
    )
    with build_opener(NoRedirects).open(request, timeout=15) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("response too large")
    return data


def source_image(page):
    origin = urlsplit(page)
    if origin.scheme != "https" or not re.fullmatch(r"[a-z0-9-]+\.vtjeng\.com", origin.netloc):
        raise ValueError("expected an HTTPS project subdomain")
    url = SocialImage().find(page, download(page, 2_000_000))
    image = urlsplit(url)
    if (image.scheme, image.netloc) != (origin.scheme, origin.netloc):
        raise ValueError("social image must be on the project's origin")
    return download(url, 10_000_000)


def thumbnail(data):
    with Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as image:
        if image.width * image.height > 16_000_000 or getattr(image, "is_animated", False):
            raise ValueError("expected a still image of at most 16 megapixels")
        image = ImageOps.exif_transpose(image)
        if (
            image.width < SIZE[0]
            or image.height < SIZE[1]
            or abs(image.width / image.height - SIZE[0] / SIZE[1]) > 0.05
        ):
            raise ValueError(f"unexpected social card dimensions {image.size}")
        out = io.BytesIO()
        ImageOps.fit(image.convert("RGBA"), SIZE, method=Image.Resampling.LANCZOS).save(
            out, format="WEBP", quality=86, method=6
        )
        return out.getvalue()


def negligible(path, candidate):
    with Image.open(path) as previous, Image.open(io.BytesIO(candidate)) as current:
        if previous.size != SIZE:
            return False
        # Compare at display scale to reduce sensitivity to codecs and antialiasing.
        old = previous.convert("RGB").resize((240, 126))
        new = current.convert("RGB").resize((240, 126))
    # A whole-image average can hide a new word or logo. Also check the most changed tile.
    diff = ImageChops.difference(old, new)
    tiles = diff.resize((20, 10), Image.Resampling.BOX)
    return max(ImageStat.Stat(diff).rms) < 4 and max(upper for _, upper in tiles.getextrema()) < 12


def refresh(root):
    manifest = root / "_data/social_cards.json"
    hashes = json.loads(manifest.read_text())
    sections = yaml.safe_load((root / "_data/projects.yml").read_text())
    pages = {p["card"]: p["url"] for projects in sections.values() for p in projects if "card" in p}
    cards = root / "assets/images/projects/cards"
    changes = {}
    failed = []
    for name, previous in hashes.items():
        if name not in pages or not re.fullmatch(r"[a-z0-9-]+\.webp", name):
            raise ValueError(f"unexpected project card {name}")
        try:
            data = source_image(pages[name])
            digest = hashlib.sha256(data).hexdigest()
            path = cards / name
            if digest == previous and path.is_file():
                print(f"Unchanged {name}")
                continue
            candidate = thumbnail(data)
            if previous and path.is_file() and negligible(path, candidate):
                print(f"Negligible visual change: {name}")
                continue
            changes[name] = candidate
            hashes[name] = digest
            print(f"Updated {name}")
        except (OSError, ValueError, HTTPException, Image.DecompressionBombError) as error:
            print(f"Skipped {name}: {error}", file=sys.stderr)
            failed.append(name)

    if changes:
        for name, data in changes.items():
            (cards / name).write_bytes(data)
        manifest.write_text(json.dumps(hashes, indent=2, sort_keys=True) + "\n")
        if "GITHUB_OUTPUT" in os.environ:
            with open(os.environ["GITHUB_OUTPUT"], "a") as output:
                print("changed=true", file=output)
    return failed


if __name__ == "__main__":
    failures = refresh(ROOT)
    if failures:
        sys.exit("Could not refresh " + ", ".join(failures))
