// Serves o2/ (player, model, node_modules) on a local port, for record.js, the live page and her desktop app; only paths
// inside o2/ are served, only to this machine, and only to requests addressed to this server by name (127.0.0.1 or
// localhost): a page elsewhere that reaches it under another name (DNS rebinding) is refused, since it serves her model.
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize, dirname, sep } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = dirname(fileURLToPath(import.meta.url));
const TYPES = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".json": "application/json",
  ".png": "image/png",
  ".vrm": "model/gltf-binary",
};

export function serve(port = 0) {
  const server = createServer(async (req, res) => {
    const name = (req.headers.host || "").replace(/:\d+$/, "");
    if (name !== "127.0.0.1" && name !== "localhost") return res.writeHead(403).end();
    const path = normalize(join(ROOT, decodeURIComponent(new URL(req.url, "http://x").pathname)));
    if (!path.startsWith(ROOT + sep)) return res.writeHead(403).end();
    try {
      const body = await readFile(path);
      res
        .writeHead(200, { "content-type": TYPES[extname(path)] || "application/octet-stream" })
        .end(body);
    } catch {
      res.writeHead(404).end();
    }
  });
  return new Promise((resolve) => server.listen(port, "127.0.0.1", () => resolve(server)));
}
