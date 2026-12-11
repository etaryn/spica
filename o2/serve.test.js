// The local server answers only requests addressed to itself: a web page that tricks the browser into reaching it
// under another name (DNS rebinding) is refused, so her model never leaves this machine that way.
import { test } from "node:test";
import assert from "node:assert/strict";
import { request } from "node:http";
import { serve } from "./serve.js";

const get = (port, host) =>
  new Promise((done, fail) =>
    request({ host: "127.0.0.1", port, path: "/player/index.html", headers: { host } }, (res) => {
      res.resume();
      done(res.statusCode);
    })
      .on("error", fail)
      .end(),
  );

test("a request named for this server is served; one named for another host is refused", async () => {
  const server = await serve(0);
  const port = server.address().port;
  try {
    assert.equal(await get(port, `127.0.0.1:${port}`), 200);
    assert.equal(await get(port, `localhost:${port}`), 200);
    assert.equal(await get(port, `evil.example:${port}`), 403);
  } finally {
    server.close();
  }
});
