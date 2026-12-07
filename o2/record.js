// Runs the O2 player in headless Chrome and saves what it draws.
//   node record.js still <view> [out.png]   one picture of her at a view from views.json (default out: renders/<view>.png)
import { createServer } from "node:http";
import { readFile, mkdir, writeFile } from "node:fs/promises";
import { extname, join, normalize, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const ROOT = dirname(fileURLToPath(import.meta.url));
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

const [mode, view = "chest", out] = process.argv.slice(2);
if (mode === "still") await still(view, out || join(ROOT, "renders", `${view}.png`));
else console.log("usage: node record.js still <view> [out.png]");
