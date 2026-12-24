// Measures how fast built copies of the site load, for comparing a change against a baseline.
// README.md explains how to run it:
//
//   NODE_PATH=$(npm root -g) node scripts/measure_performance.js [--runs N] SITE_DIR...
//
// The script serves each directory as Cloudflare Pages would (HTTP/2, Brotli, `_headers` rules and
// URLs without `.html`) and loads it in Chromium with an empty cache and a throttled network. Runs
// alternate between the directories, so that a slow spell on the machine affects all of them. Files
// from other hosts come from the live internet.

const { execFileSync } = require("node:child_process");
const crypto = require("node:crypto");
const fs = require("node:fs");
const http2 = require("node:http2");
const os = require("node:os");
const path = require("node:path");
const zlib = require("node:zlib");
const { chromium } = require("playwright");

const PAGES = {
  home: "/",
  about: "/about/",
  blog: "/blog/",
  post: "/general/2025/04/04/singapore-recs",
  projects: "/projects/",
  photos: "/photos/",
};

// The mobile network figures are Lighthouse's "slow 4G".
const PROFILES = {
  mobile: {
    context: {
      viewport: { width: 412, height: 823 },
      deviceScaleFactor: 2.625,
      isMobile: true,
      hasTouch: true,
    },
    latency: 150,
    megabits: 1.6,
    cpuSlowdown: 4,
  },
  desktop: {
    context: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 },
    latency: 40,
    megabits: 10,
    cpuSlowdown: 1,
  },
};

const CONTENT_TYPES = {
  ".css": "text/css",
  ".html": "text/html; charset=utf-8",
  ".jpg": "image/jpeg",
  ".js": "text/javascript",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".webmanifest": "application/manifest+json",
  ".webp": "image/webp",
  ".woff2": "font/woff2",
  ".xml": "text/xml",
};
const COMPRESSED = new Set([".css", ".html", ".js", ".svg", ".webmanifest", ".xml"]);

/** Parses the subset of Cloudflare's `_headers` syntax that this site uses. */
function readHeaderRules(directory) {
  const file = path.join(directory, "_headers");
  const rules = [];
  if (!fs.existsSync(file)) return rules;
  for (const line of fs.readFileSync(file, "utf8").split("\n")) {
    if (!line.trim() || line.startsWith("#")) continue;
    if (line.startsWith("/")) {
      rules.push({ prefix: line.trim().replace(/\*$/, ""), headers: {} });
    } else {
      const [name, ...value] = line.split(":");
      rules.at(-1).headers[name.trim().toLowerCase()] = value.join(":").trim();
    }
  }
  return rules;
}

function createCertificate() {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "measure-performance-"));
  const key = path.join(directory, "key.pem");
  const cert = path.join(directory, "cert.pem");
  const options = "req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=localhost";
  execFileSync("openssl", [...options.split(" "), "-keyout", key, "-out", cert], {
    stdio: "ignore",
  });
  const certificate = { key: fs.readFileSync(key), cert: fs.readFileSync(cert) };
  fs.rmSync(directory, { recursive: true });
  return certificate;
}

/** Serves a built site and resolves to its origin and a function that stops the server. */
function serve(directory, certificate) {
  const rules = readHeaderRules(directory);
  const server = http2.createSecureServer({ ...certificate, allowHTTP1: true }, (req, res) => {
    const url = decodeURIComponent(new URL(req.url, "https://localhost").pathname);
    const base = path.join(directory, url);
    const file = [base, `${base}.html`, path.join(base, "index.html")].find(
      (candidate) => fs.existsSync(candidate) && fs.statSync(candidate).isFile(),
    );
    if (!file) return res.writeHead(404).end();

    const extension = path.extname(file);
    let body = fs.readFileSync(file);
    const headers = {
      "content-type": CONTENT_TYPES[extension] ?? "application/octet-stream",
      "cache-control": "public, max-age=0, must-revalidate",
      etag: `"${crypto.createHash("md5").update(body).digest("hex")}"`,
    };
    for (const rule of rules) if (url.startsWith(rule.prefix)) Object.assign(headers, rule.headers);
    if (req.headers["if-none-match"] === headers.etag) return res.writeHead(304, headers).end();
    if (COMPRESSED.has(extension)) {
      // Level 5 roughly matches what CDNs use for responses that they compress on the fly.
      const params = { [zlib.constants.BROTLI_PARAM_QUALITY]: 5 };
      body = zlib.brotliCompressSync(body, { params });
      headers["content-encoding"] = "br";
    }
    // Without a length, which Cloudflare sends for images, Chromium leaves some images out of LCP.
    headers["content-length"] = body.length;
    res.writeHead(200, headers).end(body);
  });
  return new Promise((resolve) => {
    // Only this machine can connect.
    server.listen(0, "127.0.0.1", () =>
      resolve({
        origin: `https://127.0.0.1:${server.address().port}`,
        close: () => server.close(),
      }),
    );
  });
}

/** Opens a page with an empty cache, a throttled network and a running count of bytes received. */
async function openPage(browser, profile) {
  const context = await browser.newContext({ ...profile.context, ignoreHTTPSErrors: true });
  const page = await context.newPage();
  const session = await context.newCDPSession(page);
  const bytesPerSecond = (profile.megabits * 1e6) / 8;
  await session.send("Network.enable");
  await session.send("Network.emulateNetworkConditions", {
    offline: false,
    latency: profile.latency,
    downloadThroughput: bytesPerSecond,
    uploadThroughput: bytesPerSecond,
  });
  await session.send("Emulation.setCPUThrottlingRate", { rate: profile.cpuSlowdown });
  const traffic = { bytes: 0, requests: 0 };
  session.on("Network.loadingFinished", (event) => (traffic.bytes += event.encodedDataLength));
  session.on("Network.requestWillBeSent", () => traffic.requests++);
  await page.addInitScript(() => {
    window.metrics = { lcp: 0, cls: 0 };
    new PerformanceObserver((list) => {
      window.metrics.lcp = list.getEntries().at(-1).startTime;
    }).observe({ type: "largest-contentful-paint", buffered: true });
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries()) window.metrics.cls += entry.value;
    }).observe({ type: "layout-shift", buffered: true });
  });
  return { context, page, traffic };
}

async function load(page, url) {
  const response = await page.goto(url, { waitUntil: "networkidle", timeout: 120_000 });
  if (!response.ok()) throw new Error(`${url} returned ${response.status()}`);
}

async function measureLoad(browser, profile, url) {
  const { context, page, traffic } = await openPage(browser, profile);
  await load(page, url);
  const metrics = await page.evaluate(() => ({
    fcp: performance.getEntriesByName("first-contentful-paint")[0].startTime,
    ...window.metrics,
  }));
  const first = { ...traffic };
  // The second visit shows what the browser cache saves.
  await load(page, url);
  await context.close();
  return {
    "FCP ms": metrics.fcp,
    "LCP ms": metrics.lcp,
    CLS: metrics.cls,
    requests: first.requests,
    KB: first.bytes / 1000,
    "repeat KB": (traffic.bytes - first.bytes) / 1000,
  };
}

/** Times from opening a photo, or moving to the next one, until its sharp version is on screen. */
async function measureViewer(browser, profile, url) {
  const { context, page, traffic } = await openPage(browser, profile);
  await load(page, url);
  const time = async (action) => {
    const before = traffic.bytes;
    const start = performance.now();
    await action();
    // The first two photos are landscape. Their thumbnails are at most 1600px wide and their sharp
    // versions at least 2400px.
    await page.waitForFunction(
      () => {
        const image = document.getElementById("modalImage");
        return image.complete && image.naturalWidth >= 2000;
      },
      null,
      { timeout: 300_000 },
    );
    return { ms: performance.now() - start, KB: (traffic.bytes - before) / 1000 };
  };
  const open = await time(() => page.locator(".photo-gallery-item").first().click());
  // Someone looking at a photo for two seconds gives the viewer time to fetch the next one.
  await page.waitForTimeout(2000);
  const next = await time(async () => {
    await page.locator("#nextButton").click();
    // Wait for the photo to change, so that the previous one does not count.
    await page
      .waitForFunction(() => document.getElementById("modalImage").naturalWidth < 2000, null, {
        polling: 10,
        timeout: 1000,
      })
      .catch(() => {});
  });
  await context.close();
  return { "open ms": open.ms, "open KB": open.KB, "next ms": next.ms, "next KB": next.KB };
}

function summarize(runs) {
  return Object.fromEntries(
    Object.keys(runs[0]).map((name) => {
      const values = runs.map((run) => run[name]).sort((a, b) => a - b);
      const format = (value) => (name === "CLS" ? value.toFixed(3) : String(Math.round(value)));
      const [low, median, high] = [0, values.length >> 1, values.length - 1].map((i) =>
        format(values[i]),
      );
      return [name, low === high ? median : `${median} (${low}–${high})`];
    }),
  );
}

async function main() {
  const args = process.argv.slice(2);
  const runs = args[0] === "--runs" ? Number(args.splice(0, 2)[1]) : 5;
  if (!args.length || !(runs > 0)) {
    console.error("Usage: node scripts/measure_performance.js [--runs N] SITE_DIR...");
    process.exit(1);
  }

  const certificate = createCertificate();
  const servers = await Promise.all(args.map((directory) => serve(directory, certificate)));
  const browser = await chromium.launch();
  const compare = async (measure, pathname) => {
    const results = args.map(() => []);
    for (let run = 0; run < runs; run++)
      for (const [i, server] of servers.entries())
        results[i].push(await measure(server.origin + pathname));
    return results.map((result, i) => ({ site: path.basename(args[i]), ...summarize(result) }));
  };

  console.log(`Median of ${runs} runs, with the range in parentheses where runs differ.`);
  for (const [name, profile] of Object.entries(PROFILES)) {
    const loads = [];
    for (const [page, pathname] of Object.entries(PAGES))
      for (const row of await compare((url) => measureLoad(browser, profile, url), pathname))
        loads.push({ page, ...row });
    console.log(`\n${name}: page loads`);
    console.table(loads);
    console.log(`${name}: photo viewer`);
    console.table(await compare((url) => measureViewer(browser, profile, url), PAGES.photos));
  }
  await browser.close();
  servers.forEach((server) => server.close());
}

main();
