// The desktop window's check, for `npm run desktop -- --check`: her page is ready with no errors, the pointer counts
// as on her at her hips and not at the window's corner (read at once, and through the live non-blocking check with a
// pointer moved there), her height is a person's, and her frame rate over 20 s of wandering at the screen's own pixel
// density, with a pointer swept across her every frame so the live check reads a pixel every frame. Saves what the window shows to renders/desktop.png (git-ignored), for a
// look at her edges over the desktop.
import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "renders", "desktop.png");
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const FRAME_MS = 1000 / 60; // the frame time 60 fps allows

export async function check(win) {
  const errors = [];
  win.webContents.on("console-message", (e) => e.level === "error" && errors.push(e.message));
  const page = (js) => win.webContents.executeJavaScript(js);
  while (!(await page("window.ready === true && !!window.report?.live"))) await wait(250);
  await wait(3000);
  const [onHer, offHer, herHeight] = await page(
    "[window.hitAt(...window.herScreenPoint()), window.hitAt(2, 2), window.report.herHeight]",
  );
  const pointAt = async ([x, y]) => {
    await page(`dispatchEvent(new PointerEvent("pointermove", { clientX: ${x}, clientY: ${y} }))`);
    await wait(300);
    return page("window.report.overHer === true");
  };
  const liveOnHer = await pointAt(await page("window.herScreenPoint()"));
  const liveOffHer = await pointAt([2, 2]);
  const gaps = await page(`new Promise((done) => {
    const gaps = []; let last = performance.now(); const end = last + 20000;
    const f = (now) => {
      gaps.push(now - last); last = now;
      const [x, y] = window.herScreenPoint();
      dispatchEvent(new PointerEvent("pointermove", { clientX: x + 80 * Math.sin(now / 150), clientY: y }));
      now < end ? requestAnimationFrame(f) : done(gaps);
    };
    requestAnimationFrame(f);
  })`);
  const sorted = gaps.slice(1).sort((a, b) => a - b);
  const at = (p) => +sorted[Math.floor(p * (sorted.length - 1))].toFixed(1);
  const fps = +((1000 * sorted.length) / sorted.reduce((a, b) => a + b, 0)).toFixed(1);
  const result = {
    window: win.getContentSize(),
    scale: await page("devicePixelRatio"),
    onHer,
    offHer,
    liveOnHer,
    liveOffHer,
    herHeight: +herHeight.toFixed(3),
    fps,
    median: at(0.5),
    p99: at(0.99),
    worst: at(1),
    slow: sorted.filter((g) => g > FRAME_MS).length,
    errors,
  };
  await mkdir(dirname(OUT), { recursive: true });
  await writeFile(OUT, (await win.webContents.capturePage()).toPNG());
  // a GPU reset (driver update, sleep): after her context comes back, the live check still finds her and lets the
  // corner through, rather than keeping its last answer
  await pointAt([2, 2]);
  await page(`(() => {
    const lose = document.querySelector("canvas").getContext("webgl2").getExtension("WEBGL_lose_context");
    lose.loseContext();
    setTimeout(() => lose.restoreContext(), 500);
  })()`);
  await wait(2500);
  result.afterResetOnHer = await pointAt(await page("window.herScreenPoint()"));
  result.afterResetOffHer = await pointAt([2, 2]);
  console.log(JSON.stringify(result));
  const ok =
    onHer &&
    !offHer &&
    liveOnHer &&
    !liveOffHer &&
    result.afterResetOnHer &&
    !result.afterResetOffHer &&
    herHeight > 1.4 &&
    herHeight < 1.8 &&
    at(0.99) <= FRAME_MS &&
    !errors.length;
  return ok ? 0 : 1;
}
