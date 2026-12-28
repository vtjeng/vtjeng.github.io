# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "pyyaml==6.0.3"]
# ///
"""Generate the resized WebP images that the site serves and upload them to the photo bucket.

    uv run scripts/generate_images.py            # generate what is missing or out of date
    uv run scripts/generate_images.py --force    # regenerate everything
    uv run scripts/generate_images.py --check    # fail if anything is missing or out of date

Sources are the photos in _data/photos.yml, the thumbnails in _data/projects.yml and IMAGES below.
Originals are only read. Outputs go under generated/ in the bucket, which the live site and every
preview share. Each output's name contains a hash of its contents and uploads never overwrite, so
generating an image cannot change a page that is already published. Pages find their images through
_data/generated_images.json: committing it is what puts new images on the site, and reverting it
brings the old ones back. For the same reason, do not delete old files from generated/.

--check also notices changed settings and originals replaced under the same name. Use --force after
changing how this script processes images.

Uploading needs the gcloud CLI and write access to the bucket. --check needs neither, because the
bucket is public.
"""

import argparse
import base64
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path

import yaml
from PIL import Image, ImageCms, ImageOps

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "_data/generated_images.json"
BUCKET = "vtjeng-photos"
# The file at a given name never changes, so browsers can keep it for a year.
CACHE_CONTROL = "public,max-age=31536000,immutable"
# Seconds without a response before a request fails, so that a stalled one cannot hang CI.
TIMEOUT = 60

# Panoramas in the gallery exceed Pillow's default limit, which guards against untrusted files.
Image.MAX_IMAGE_PIXELS = None


# Each source, which is a path in the repository or in the bucket, maps to its outputs. An output has
# a name, by which pages refer to it, and settings:
#   cover WxH    shrink until the image just covers the box, so that CSS can crop it to fill the box
#   within WxH   shrink until the image fits inside the box
#   qN           WebP quality
IMAGES = {
    # The homepage shows the portrait at 160px, so 480px is sharp on a 3x screen.
    "assets/images/vincent-tjeng.jpg": {"small": "within 480x480 q80"},
    "opengraph_card/DSC_4488_singapore_mount_faber.jpg": {"large": "within 1200x1200 q80"},
}
PHOTO = {
    # Gallery cells are 3:2 and at most about 400px wide.
    "thumb": "cover 800x533 q80",
    # The viewer fills 85% of the window's width: 2448px on a 1440px-wide 2x screen.
    "large": "within 2560x1600 q80",
}
# Both widths give whole-pixel heights at 3:2. The higher quality keeps the text in charts and
# screenshots crisp.
PROJECT = {"small": "within 480x480 q85", "large": "within 720x720 q85"}


def load_jobs():
    jobs = dict(IMAGES)
    for photos in yaml.safe_load((ROOT / "_data/photos.yml").read_text()).values():
        jobs.update((f"full_res/{photo['path']}", PHOTO) for photo in photos)
    for projects in yaml.safe_load((ROOT / "_data/projects.yml").read_text()).values():
        for project in projects:
            if "card_url" in project:
                # Remote cards are displayed at their original URL, never generated or uploaded.
                card_url = urllib.parse.urlsplit(project["card_url"])
                host = urllib.parse.urlsplit(project["url"]).netloc
                if card_url.scheme != "https" or not host or card_url.netloc != host:
                    sys.exit(f"_data/projects.yml: expected an HTTPS card on {host}: {project['card_url']}")
                continue
            if "card" in project:
                # These are already at the largest display size, served directly by Pages.
                card = ROOT / "assets/images/projects/cards" / project["card"]
                with Image.open(card) as image:
                    if image.format != "WEBP" or image.size != (720, 378):
                        sys.exit(f"{card}: expected a 720 × 378 WebP")
                    image.load()
                continue
            if not project["image"].startswith("/"):
                sys.exit(f"_data/projects.yml: start the image path with a slash: {project['image']}")
            jobs[project["image"].removeprefix("/")] = PROJECT
    return jobs


def list_bucket():
    """Map the name of each object in the bucket to its MD5 hash, or None if it was uploaded in parts."""
    hashes = {}
    query = {"fields": "items(name,md5Hash),nextPageToken"}
    while True:
        url = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o?{urllib.parse.urlencode(query)}"
        with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
            page = json.load(response)
        hashes.update((item["name"], item.get("md5Hash")) for item in page["items"])
        if "nextPageToken" not in page:
            return hashes
        query["pageToken"] = page["nextPageToken"]


def md5(data):
    """Hash data in the format that the bucket reports."""
    return base64.b64encode(hashlib.md5(data).digest()).decode()


def read(source):
    if (ROOT / source).is_file():
        return (ROOT / source).read_bytes()
    url = f"https://storage.googleapis.com/{BUCKET}/{urllib.parse.quote(source)}"
    with urllib.request.urlopen(url, timeout=TIMEOUT) as response:
        return response.read()


def is_current(source, settings, entry, bucket):
    if entry is None or entry["settings"] != settings:
        return False
    if any(file not in bucket for file in entry["files"].values()):
        return False
    return entry["md5"] == (bucket.get(source) or md5(read(source)))


def resize(image, settings):
    fit, box, quality = settings.split()
    ratios = [side / full for side, full in zip(map(int, box.split("x")), image.size)]
    scale = min(1, {"cover": max, "within": min}[fit](ratios))
    size = tuple(round(side * scale) for side in image.size)
    output = io.BytesIO()
    image.resize(size, Image.Resampling.LANCZOS).save(
        output, "WEBP", quality=int(quality.removeprefix("q")), method=6, icc_profile=None
    )
    return size, output.getvalue()


def generate(source, settings, directory):
    """Write a source's outputs to the directory and return its entry in the manifest."""
    data = read(source)
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    profile = image.info.get("icc_profile")
    # A grey or CMYK profile only applies to an image that is still in that mode.
    if not profile or image.mode not in ("L", "CMYK"):
        image = image.convert("RGB")
    if profile:
        # The outputs carry no profile, which browsers read as sRGB.
        image = ImageCms.profileToProfile(
            image, io.BytesIO(profile), ImageCms.createProfile("sRGB"), outputMode="RGB"
        )

    sizes, files = [], {}
    for name, setting in settings.items():
        size, output = resize(image, setting)
        digest = hashlib.sha256(output).hexdigest()[:16]
        file = f"generated/{Path(source).stem}-{name}-{digest}.webp"
        (directory / file).write_bytes(output)
        sizes.append(size)
        files[name] = file
    width, height = max(sizes)
    return {
        "md5": md5(data),
        "settings": settings,
        "files": files,
        "width": width,
        "height": height,
    }


def upload(directory):
    """Copy the generated directory to the bucket, leaving files that are already there alone."""
    subprocess.run(
        ["gcloud", "storage", "cp", "--recursive", "--no-clobber"]
        + [f"--cache-control={CACHE_CONTROL}", str(directory / "generated"), f"gs://{BUCKET}/"],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--force", action="store_true", help="regenerate every image")
    mode.add_argument("--check", action="store_true", help="report outdated images and exit")
    args = parser.parse_args()

    jobs = load_jobs()
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    bucket = list_bucket()
    outdated = [
        source
        for source, settings in jobs.items()
        if args.force or not is_current(source, settings, manifest.get(source), bucket)
    ]

    if args.check:
        for source in outdated:
            print(f"Out of date: {source}")
        if outdated:
            sys.exit("Run `uv run scripts/generate_images.py` and commit _data/generated_images.json.")
        print(f"All {len(jobs)} images are up to date.")
        return

    if outdated:
        with tempfile.TemporaryDirectory() as temporary, ProcessPoolExecutor() as pool:
            directory = Path(temporary)
            (directory / "generated").mkdir()
            settings = [jobs[source] for source in outdated]
            entries = pool.map(generate, outdated, settings, repeat(directory))
            for source, entry in zip(outdated, entries):
                manifest[source] = entry
                print(source)
            upload(directory)

    # Entries for sources that no page uses any more are dropped.
    manifest = {source: manifest[source] for source in sorted(jobs)}
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Generated {len(outdated)} of {len(jobs)} images.")


if __name__ == "__main__":
    main()
