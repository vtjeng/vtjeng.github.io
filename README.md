# vtjeng.github.io

## Contents

### Theme

This site uses a lightly-modified version of
[`minima@296bf6b`](https://github.com/jekyll/minima/tree/296bf6b).

The key differences are:

- Three vendored files in `_includes`:
  - `head.html` is modified to allow for custom titles.
  - `footer.html` is modified to include only the social links, removing descriptions and contact
    details.
  - `custom-head.html` adds a favicon and preloads the site fonts.

> :pencil: Note that custom CSS is specified in `_includes/style.scss`, which the vendored version
> of `_includes/head.html` compiles into each page, rather than in `assets/main.css`.

The footer icons in `_includes/icons/` come from [Font Awesome Free](https://fontawesome.com/)
7.3.0.

### Favicon

I used [RealFaviconGenerator](https://realfavicongenerator.net/) to generate the favicon. The
favicon assets are stored in the `assets/favicon` directory and include:

```sh
assets/favicon/
├── android-chrome-192x192.png
├── android-chrome-512x512.png
├── apple-touch-icon.png
├── browserconfig.xml
├── favicon-16x16.png
├── favicon-32x32.png
├── favicon.ico
├── mstile-150x150.png
├── safari-pinned-tab.svg
└── site.webmanifest
```

### Photos and other images

Pages show resized WebP copies of the original images, stored under `gs://vtjeng-photos/generated/`.
To add a photo to the gallery:

1. Upload the original to `gs://vtjeng-photos/full_res/`.
2. Add a line for it to `_data/photos.yml`.
3. Generate and upload the resized copies with [uv](https://docs.astral.sh/uv/) and the
   [gcloud CLI](https://cloud.google.com/sdk/docs/install), then commit
   `_data/generated_images.json`:

   ```sh
   uv run scripts/generate_images.py
   ```

For a project with a 1200 × 800 original, set `image` in `_data/projects.yml` and run the script
after adding or replacing it. For a wide social card, put the finished 720 × 378 WebP in
`assets/images/projects/cards/` and set `card` to its filename. Pages serves these smaller files
directly. CI checks their dimensions and format along with the generated images.

The live site and all previews share the bucket, but generating images cannot affect the live site.
Each generated file has a hash of its contents in its name and is never overwritten, and pages use
the names in `_data/generated_images.json`. New images therefore go live when that file is merged,
and reverting it restores the old ones. Do not delete old files from `generated/`.

### Refreshing social cards

The **Refresh project social cards** workflow checks the public project pages daily at 05:23 UTC. It
follows `og:image` (falling back to `twitter:image`) and compares the source bytes with the SHA-256
hashes in `_data/social_cards.json`. If the bytes change, it compares the candidate with the
published thumbnail at 240 × 126, both across the image and in small tiles. This filters out minor
rendering differences while catching local changes such as a new logo.

Tennis redraws its chart weekly. The workflow allows the lines, ticks, names and dates to change
while checking the heading, caption, margins, chart baseline, amount of coloured ink in the plot and
the six legend colours. This can miss design changes inside the moving parts, such as a new typeface
for player names. Check the regions in `scripts/refresh_social_cards.py` after a redesign.

Skipped changes leave both the thumbnail and its hash alone. Each run compares against the last
accepted card so small changes can accumulate. To force an update, set the card's hash to an empty
string and run the script locally. Each accepted hash changes the thumbnail URL on the homepage and
Projects page so browsers fetch the new artwork immediately.

The workflow opens or updates one pull request. Review the preview and check `image_alt` before
merging. A failed download leaves the existing thumbnail alone and flags the run for inspection. The
repository's **Settings → Actions → General** must allow GitHub Actions to create pull requests.

Only listed cards are tracked. To add one, set the project's `card` in `_data/projects.yml`, add its
filename with an empty string in `_data/social_cards.json` and run
`uv run scripts/refresh_social_cards.py`. The project and its image must use HTTPS on the same
`vtjeng.com` subdomain. Remove a filename from the JSON to keep that thumbnail under manual control.
The Projects page's own sharing collage is maintained separately.

### Hosting and project-site proxies

Cloudflare Pages builds this repository and serves it at `vtjeng.com`. GitHub Pages also builds the
repository at `vtjeng.github.io`. The `_headers` file sets how long browsers cache files from
`vtjeng.com`; GitHub Pages ignores it.

The route files under `functions/` expose selected GitHub Pages project sites at their former
`vtjeng.com/<repository>/` URLs. Each route calls the shared proxy in
`_cloudflare/github-pages-proxy.js`; the explicit directory names form the allowlist and prevent a
repository from colliding with an unrelated personal-site path.

To expose another project, first confirm that `https://vtjeng.github.io/<repository>/` works. Then
add `functions/<repository>/[[path]].js` with the same wrapper used by the existing routes, passing
`/<repository>` as the project path.

## Local Development

To view a copy of this site locally, install the
[prerequisites](https://jekyllrb.com/docs/installation/), and run

```sh
gem install jekyll bundler
```

You can now build the site and make it available on a local server.

```sh
bundle exec jekyll serve
```

Above instructions are from [the official Jekyll site](https://jekyllrb.com/docs/#instructions).

### Updating

```sh
bundle update
```

### Measuring performance

`scripts/measure_performance.js` compares how fast built copies of the site load. It needs
Playwright (`npm install -g playwright && npx playwright install chromium`) and `openssl`.

1. Build the version to compare against, such as `master`, from a separate checkout:

   ```sh
   git worktree add /tmp/baseline master
   (cd /tmp/baseline && bundle exec jekyll build --destination /tmp/before)
   git worktree remove /tmp/baseline
   ```

2. Build the working tree:

   ```sh
   bundle exec jekyll build --destination /tmp/after
   ```

3. Measure both:

   ```sh
   NODE_PATH=$(npm root -g) node scripts/measure_performance.js /tmp/before /tmp/after
   ```

The script prints load times, layout shift and transfer sizes for each page, and times for the photo
viewer, on a throttled phone and a throttled laptop. Pass `--runs N` before the directories to
change the number of runs from five. Compare results only within one invocation, because timings
depend on the machine.
