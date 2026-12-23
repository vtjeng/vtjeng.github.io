# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "pyyaml==6.0.3"]
# ///
"""Generate the resized WebP images that the site serves and upload them to the photo bucket.

    uv run scripts/generate_images.py            # generate what is missing or out of date
    uv run scripts/generate_images.py --force    # regenerate everything
    uv run scripts/generate_images.py --check    # fail if anything is missing or out of date

Sources are the photos in _data/photos.yml, the thumbnails in _data/projects.yml and IMAGES below.
Originals are only read. Outputs go under generated/ in the bucket. _data/generated_images.json
records each source's hash and the size of its largest output, which pages use to reserve space
before an image loads.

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
# Browsers keep an image for a day, so a replaced one reaches returning visitors by then.
CACHE_CONTROL = "public,max-age=86400"

# Panoramas in the gallery exceed Pillow's default limit, which guards against untrusted files.
Image.MAX_IMAGE_PIXELS = None


def cover(width, height):
    """Shrink until the image just covers the box, so that CSS can crop it to fill the box."""
    return lambda w, h: max(width / w, height / h)


def within(width, height):
    """Shrink until the image fits inside the box."""
    return lambda w, h: min(width / w, height / h)


# Each entry maps a source, which is a path in the repository or in the bucket, to its outputs. An
# output is a path under generated/, a scaling rule and a WebP quality.
IMAGES = {
    # The homepage shows the portrait at 160px, so 480px is sharp on a 3x screen.
    "assets/images/vincent-tjeng.jpg": [("vincent-tjeng.webp", within(480, 480), 80)],
    "opengraph_card/DSC_4488_singapore_mount_faber.jpg": [
        ("posts/DSC_4488_singapore_mount_faber.webp", within(1200, 1200), 80)
    ],
}


def load_jobs():
    jobs = dict(IMAGES)
    for photos in yaml.safe_load((ROOT / "_data/photos.yml").read_text()).values():
        for photo in photos:
            name = Path(photo["path"]).with_suffix(".webp")
            jobs[f"full_res/{photo['path']}"] = [
                # Gallery cells are 3:2 and at most about 400px wide.
                (f"photos/thumb/{name}", cover(800, 533), 80),
                # The viewer fills 85% of the window's width: 2448px on a 1440px-wide 2x screen.
                (f"photos/large/{name}", within(2560, 1600), 80),
            ]
    for projects in yaml.safe_load((ROOT / "_data/projects.yml").read_text()).values():
        for project in projects:
            source = project["image"].lstrip("/")
            # Both widths give whole-pixel heights at 3:2. The higher quality keeps the text in charts
            # and screenshots crisp.
            jobs[source] = [
                (f"projects/{Path(source).stem}-{width}.webp", within(width, width), 85)
                for width in (480, 720)
            ]
    return jobs


def list_bucket():
    """Map the name of each object in the bucket to its MD5 hash."""
    hashes = {}
    query = {"fields": "items(name,md5Hash),nextPageToken"}
    while True:
        url = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o?{urllib.parse.urlencode(query)}"
        with urllib.request.urlopen(url) as response:
            page = json.load(response)
        hashes.update((item["name"], item["md5Hash"]) for item in page["items"])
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
    with urllib.request.urlopen(url) as response:
        return response.read()


def is_current(source, outputs, entry, bucket):
    if entry is None or any(f"generated/{path}" not in bucket for path, _, _ in outputs):
        return False
    return entry["md5"] == (bucket[source] if source in bucket else md5(read(source)))


def generate(source, directory):
    data = read(source)
    image = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    profile = image.info.get("icc_profile")
    image = image.convert("RGB")
    if profile:
        # The outputs carry no profile, which browsers read as sRGB.
        image = ImageCms.profileToProfile(
            image, io.BytesIO(profile), ImageCms.createProfile("sRGB")
        )

    sizes = []
    for path, scale_for, quality in load_jobs()[source]:
        scale = min(1, scale_for(*image.size))
        size = tuple(round(side * scale) for side in image.size)
        target = directory / path
        target.parent.mkdir(parents=True, exist_ok=True)
        image.resize(size, Image.Resampling.LANCZOS).save(
            target, "WEBP", quality=quality, method=6, icc_profile=None
        )
        sizes.append(size)
    width, height = max(sizes)
    return {"width": width, "height": height, "md5": md5(data)}


def upload(directory):
    """Copy a directory called generated, with everything in it, to the bucket."""
    subprocess.run(
        ["gcloud", "storage", "cp", "--recursive", f"--cache-control={CACHE_CONTROL}"]
        + [str(directory), f"gs://{BUCKET}/"],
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
        for source, outputs in jobs.items()
        if args.force or not is_current(source, outputs, manifest.get(source), bucket)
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
            directory = Path(temporary) / "generated"
            for source, entry in zip(outdated, pool.map(generate, outdated, repeat(directory))):
                manifest[source] = entry
                print(source)
            upload(directory)

    # Entries for sources that no page uses any more are dropped.
    manifest = {source: manifest[source] for source in sorted(jobs)}
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Generated {len(outdated)} of {len(jobs)} images.")


if __name__ == "__main__":
    main()
