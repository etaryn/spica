// Her wandering, and Ethan steering her. Left to herself she picks what to do next from weighted choices (stand a
// while, look up, sit on her floor's edge, walk somewhere along her floor), each for a while; her face's own alive layer glances around on top.
// A click or a key takes over at once, through her body's own blends, and once his last steer has played out and she
// has stood as he left her for resumeAfter seconds, she wanders again.
//
// createWander({ body, config, random, bounds: [minX, maxX] })
//   → { step(dt), click(x), key(name, down), release(), grab(x, y), drag(x, y), drop(), doing }
// step(dt) steps her body too and returns its frame; doing is her own current choice, or null while steered. bounds is
// read each time it is needed, so the page can change it in place when the window resizes.

const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
const ARROWS = { ArrowLeft: -1, ArrowRight: 1 };

export function createWander({ body, config, random, bounds }) {
  const between = ([a, b]) => a + random() * (b - a);
  let doing = null;
  let left = 0; // seconds her choice has to run
  let steered = false;
  let quiet = 0; // seconds she has stood as Ethan left her
  const held = new Set();

  function choose() {
    const choices = Object.entries(config.choices);
    let r = random() * choices.reduce((sum, [, c]) => sum + c.weight, 0);
    const [kind, choice] = choices.find(([, c]) => (r -= c.weight) < 0) ?? choices.at(-1);
    doing = kind;
    left = choice.seconds ? between(choice.seconds) : Infinity;
    if (kind === "stand") body.stop();
    if (kind === "lookUp") body.lookUp();
    if (kind === "sit") body.sit();
    if (kind === "walk") {
      const [lo, hi] = [bounds[0] + config.margin, bounds[1] - config.margin]; // read now: the window may have changed
      const way = random() < 0.5 ? -1 : 1;
      const far = between(config.walk);
      let x = body.x + way * far;
      if (x < lo || x > hi) x = body.x - way * far; // she turns back at her floor's edges
      body.walkTo(clamp(x, lo, hi));
    }
  }

  function steer() {
    steered = true;
    doing = null;
    quiet = 0;
  }

  return {
    step(dt) {
      if (steered) {
        quiet = body.busy || held.size ? 0 : quiet + dt;
        if (quiet >= config.resumeAfter) steered = false;
      } else if (doing === null) choose();
      else if (doing === "walk") {
        if (!body.busy) doing = null;
      } else if ((left -= dt) <= 0) {
        if (doing === "lookUp") body.stop();
        if (doing === "sit") body.stand();
        doing = null;
      }
      return body.step(dt);
    },
    // walk to a floor x, clamped to her floor
    click(x) {
      steer();
      body.walkTo(clamp(x, bounds[0], bounds[1]));
    },
    // arrows walk her while held (to her floor's edge at most), L looks up, S sits her down or stands her up, Space
    // stops her
    key(name, down) {
      if (name in ARROWS) {
        if (down) held.add(name);
        else held.delete(name);
        steer();
        const way = [...held].reduce((sum, k) => sum + ARROWS[k], 0);
        if (way) body.walkTo(way < 0 ? bounds[0] : bounds[1]);
        else body.stop();
        return;
      }
      if (!down) return;
      if (name === "l" || name === "L") {
        steer();
        body.lookUp();
      }
      if (name === "s" || name === "S") {
        steer();
        if (body.sitting) body.stand();
        else body.sit();
      }
      if (name === " " || name === "Space") {
        steer();
        body.stop();
      }
    },
    // picked up at a point on her stage (metres: x along her floor, y up from it), moved, and let go
    grab(x, y) {
      steer();
      body.grab(x, y);
    },
    drag(x, y) {
      body.drag(x, y);
    },
    drop() {
      steer();
      body.drop();
    },
    // her window lost the keys: every held key is let go, as a keyup would
    release() {
      for (const name of [...held]) this.key(name, false);
    },
    get doing() {
      return doing;
    },
  };
}
