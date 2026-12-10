// Runs the O2 player in headless Chrome and saves what it draws.
//   node record.js still <view> [out.png]   one picture of her at a view from views.json (default out: renders/<view>.png)
//   node record.js clip <view> <seconds> <out.mp4> [script.json]   her face alive for that long, 30 fps; a script is
//     [{ "at": 0, "emotion": "happy", "intensity": 0.8 }, { "at": 2, "react": "laugh", "seconds": 1 },
//      { "at": 3, "accent": "smile_1", "seconds": 2 }, { "at": 4, "speak": 2.5 }] (speak: talk for that many seconds)
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile, mkdir, writeFile } from "node:fs/promises";
import { extname, join, normalize, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const ROOT = dirname(fileURLToPath(import.meta.url));
const FFMPEG =
  process.env.FFMPEG || join(ROOT, "..", "node_modules", "ffmpeg-static", "ffmpeg.exe");
const FPS = 30;
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const TYPES = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".json": "application/json",
  ".png": "image/png",
  ".vrm": "model/gltf-binary",
};

// Serves o2/ (player, model, node_modules) on a local port; only paths inside o2/ are served.
function serve() {
  const server = createServer(async (req, res) => {
    const path = normalize(join(ROOT, decodeURIComponent(new URL(req.url, "http://x").pathname)));
    if (!path.startsWith(ROOT)) return res.writeHead(403).end();
    try {
      const body = await readFile(path);
      res
        .writeHead(200, { "content-type": TYPES[extname(path)] || "application/octet-stream" })
        .end(body);
    } catch {
      res.writeHead(404).end();
    }
  });
  return new Promise((resolve) => server.listen(0, "127.0.0.1", () => resolve(server)));
}

async function open(view, query = process.env.Q) {
  const server = await serve();
  const browser = await puppeteer.launch({
    executablePath: CHROME,
    headless: true,
    args: ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"],
  });
  const page = await browser.newPage();
  page.on("pageerror", (e) => console.error("page error:", e.message));
  await page.goto(
    `http://127.0.0.1:${server.address().port}/player/index.html?view=${view}${query ? "&" + query : ""}`,
  );
  await page.waitForFunction("window.ready === true", { timeout: 180000 });
  return { page, close: async () => (await browser.close(), server.close()) };
}

async function clip(view, seconds, out, scriptPath) {
  const script = scriptPath ? JSON.parse(await readFile(scriptPath, "utf8")) : [];
  const { page, close } = await open(view);
  await mkdir(dirname(out), { recursive: true });
  const enc = spawn(
    FFMPEG,
    [
      "-y",
      "-f",
      "image2pipe",
      "-framerate",
      String(FPS),
      "-i",
      "-",
      "-c:v",
      "libx264",
      "-pix_fmt",
      "yuv420p",
      out,
    ],
    { stdio: ["pipe", "ignore", "inherit"] },
  );
  const done = new Promise((resolve, reject) =>
    enc.on("close", (c) => (c ? reject(new Error("ffmpeg " + c)) : resolve())),
  );
  try {
    let quietAt = Infinity;
    for (let i = 0; i < Math.round(seconds * FPS); i++) {
      const t = i / FPS;
      for (const cue of script.filter((c) => c.at <= t && c.at > t - 1 / FPS)) {
        if (cue.emotion) await page.evaluate((c) => window.emotion(c.emotion, c.intensity), cue);
        if (cue.react) await page.evaluate((c) => window.react(c.react, c.seconds), cue);
        if (cue.accent) await page.evaluate((c) => window.accent(c.accent, c.seconds), cue);
        if (cue.speak) {
          await page.evaluate(() => window.speak(true));
          quietAt = t + cue.speak;
        }
      }
      if (t >= quietAt) {
        await page.evaluate(() => window.speak(false));
        quietAt = Infinity;
      }
      await page.evaluate((dt) => window.step(dt), 1 / FPS);
      const data = await page.evaluate(() =>
        document.querySelector("canvas").toDataURL("image/png"),
      );
      if (!enc.stdin.write(Buffer.from(data.split(",")[1], "base64")))
        await new Promise((r) => enc.stdin.once("drain", r));
    }
    enc.stdin.end();
    await done;
    console.log("wrote", out);
  } finally {
    await close();
  }
}

async function still(view, out) {
  const server = await serve();
  const browser = await puppeteer.launch({
    executablePath: CHROME,
    headless: true,
    args: ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"],
  });
  try {
    const page = await browser.newPage();
    page.on("console", (m) => console.log("page:", m.text()));
    page.on("pageerror", (e) => console.error("page error:", e.message));
    await page.goto(
      `http://127.0.0.1:${server.address().port}/player/index.html?view=${view}${process.env.Q ? "&" + process.env.Q : ""}`,
    );
    await page.waitForFunction("window.ready === true", { timeout: 180000 });
    console.log("report", JSON.stringify(await page.evaluate("window.report")));
    console.log(
      "gl",
      await page.evaluate(() => {
        const g = document.querySelector("canvas").getContext("webgl2");
        const d = g.getExtension("WEBGL_debug_renderer_info");
        return d ? g.getParameter(d.UNMASKED_RENDERER_WEBGL) : "unknown";
      }),
    );
    const data = await page.evaluate(() => document.querySelector("canvas").toDataURL("image/png"));
    await mkdir(dirname(out), { recursive: true });
    await writeFile(out, Buffer.from(data.split(",")[1], "base64"));
    console.log("wrote", out);
  } finally {
    await browser.close();
    server.close();
  }
}

const [mode, view = "chest", ...rest] = process.argv.slice(2);
if (mode === "still") await still(view, rest[0] || join(ROOT, "renders", `${view}.png`));
else if (mode === "clip") await clip(view, +rest[0], rest[1], rest[2]);
else
  console.log(
    "usage: node record.js still <view> [out.png] | clip <view> <seconds> <out.mp4> [script.json]",
  );
