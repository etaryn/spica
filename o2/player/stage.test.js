// Her desktop stage: she stands her share of the screen tall, her soles on the window's bottom, her floor the
// window's width less its edges.
import { test } from "node:test";
import assert from "node:assert/strict";
import { desktopStage } from "./stage.js";

const args = {
  screenHeight: 1067,
  width: 1707,
  height: 405,
  tall: 0.25,
  herHeight: 1.6,
  edge: 120,
};

test("she stands her share of the screen tall", () => {
  const s = desktopStage(args);
  assert.ok(Math.abs(args.herHeight / s.metresPerPx - 0.25 * 1067) < 2);
});

test("her soles are on the window's bottom: the frame's lower edge is her floor", () => {
  const s = desktopStage(args);
  assert.ok(Math.abs((s.centre[2] - s.height / 2) / s.metresPerPx) < 1);
  assert.ok(Math.abs(s.height / s.metresPerPx - args.height) < 1e-9);
});

test("her floor spans the window less its edges, centred", () => {
  const s = desktopStage(args);
  const half = (args.width / 2 - args.edge) * s.metresPerPx;
  assert.ok(Math.abs(s.bounds[0] + half) < 1e-9 && Math.abs(s.bounds[1] - half) < 1e-9);
});

test("a window narrower than its edges leaves her a floor of one spot", () => {
  const s = desktopStage({ ...args, width: 200 });
  assert.deepEqual(s.bounds, [0, 0]);
});

test("with the floor inside the window, her soles are on that line", () => {
  const s = desktopStage({ ...args, height: 1066, floorY: 1018 });
  const floorFromTop = (s.centre[2] + s.height / 2) / s.metresPerPx; // the window's top is centre + height/2 above z=0
  assert.ok(Math.abs(floorFromTop - 1018) < 1e-6);
});

test("a floor on the window's bottom is where it is unless given", () => {
  const a = desktopStage(args);
  const b = desktopStage({ ...args, floorY: args.height });
  assert.deepEqual(a, b);
});
