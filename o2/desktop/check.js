// The desktop window's check, for `npm run desktop -- --check`: her page is ready with no errors, the pointer counts
// as on her at her hips and not at the window's corner (read at once, and through the live non-blocking check with a
// pointer moved there), her height is a person's, and her frame rate over 20 s of wandering at the screen's own pixel
// density, with a pointer swept across her every frame so the live check reads a pixel every frame; then S sits her
// on her floor line and S again stands her up, and a real drag picks her up, carries her 300 px right and lets her go,
// and she lands there on her floor; a right-button drag leaves her be, and a drag whose release never comes lets her go
// when the window loses focus. Saves what the window shows to renders/desktop.png and her seated to
// renders/desktop-seated.png (git-ignored), for a look at her edges over the desktop.
import { mkdir, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const RENDERS = join(dirname(fileURLToPath(import.meta.url)), "..", "renders");
const OUT = join(RENDERS, "desktop.png");
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const FRAME_MS = 1000 / 60; // the frame time 60 fps allows
const JITTER_MS = 1; // the display's own timing wobble: a 60 fps frame can measure a little over FRAME_MS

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
    slow: sorted.filter((g) => g > FRAME_MS + JITTER_MS).length,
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

  // S sits her (her wandering may have sat her already: then S stands her, and S again sits her), and S stands her
  const live = (key) => page(`window.report.live.${key}`);
  const pressS = () => page(`dispatchEvent(new KeyboardEvent("keydown", { key: "s" }))`);
  const until = async (test, ms) => {
    for (const end = Date.now() + ms; Date.now() < end; await wait(100))
      if (await test()) return true;
    return false;
  };
  const seated = async () => (await live("seat")) > 0.99;
  const up = async () => (await live("seat")) < 0.01 && Math.abs(await live("root.y")) < 0.002;
  for (let k = 0; k < 2 && !result.sat; k++) {
    await pressS();
    result.sat = await until(seated, 15000);
    if (!result.sat) await until(up, 15000);
  }
  await writeFile(
    join(RENDERS, "desktop-seated.png"),
    (await win.webContents.capturePage()).toPNG(),
  );
  await pressS();
  result.stood = await until(up, 15000);

  // a real drag: pressed on her hips, carried 300 px right and up, held still a moment, let go
  const mouse = (type, x, y, button = "left") =>
    win.webContents.sendInputEvent({
      type,
      x: Math.round(x),
      y: Math.round(y),
      button,
      clickCount: 1,
    });
  const [hx, hy] = await page("window.herScreenPoint()");
  mouse("mouseMove", hx, hy);
  await wait(300);
  mouse("mouseDown", hx, hy);
  for (let k = 1; k <= 40; k++) {
    mouse("mouseMove", hx + 7.5 * k, hy - 7.5 * k);
    await wait(700 / 40);
  }
  result.heldWhileDragged = (await live("held")) === "held";
  await wait(300);
  mouse("mouseUp", hx + 300, hy - 300);
  result.landed = await until(async () => (await live("held")) === null && (await up()), 5000);
  const [ex] = await page("window.herScreenPoint()");
  result.carried = Math.round(ex - hx);
  await wait(3000); // her knees and face settle

  // a right-button drag doesn't pick her up; a drag whose release never comes lets her go when the window loses focus
  const drag = async (button) => {
    const [x, y] = await page("window.herScreenPoint()");
    mouse("mouseMove", x, y);
    await wait(300);
    mouse("mouseDown", x, y, button);
    for (let k = 1; k <= 10; k++) {
      mouse("mouseMove", x + 4 * k, y - 4 * k, button);
      await wait(20);
    }
    await wait(100);
  };
  await drag("right");
  result.rightDragIgnored = (await live("held")) === null;
  mouse("mouseUp", 0, 0, "right");
  await drag("left");
  result.heldBeforeBlur = (await live("held")) === "held";
  await page(`dispatchEvent(new Event("blur"))`);
  await wait(300);
  result.letGoOnBlur = (await live("held")) !== "held";
  mouse("mouseUp", 0, 0);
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
    at(0.99) <= FRAME_MS + JITTER_MS &&
    result.sat &&
    result.stood &&
    result.heldWhileDragged &&
    result.landed &&
    result.carried > 200 &&
    result.carried < 400 &&
    result.rightDragIgnored &&
    result.heldBeforeBlur &&
    result.letGoOnBlur &&
    !errors.length;
  return ok ? 0 : 1;
}
