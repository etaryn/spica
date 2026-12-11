// Her body's moves, live: her clip functions from Blender (assets/model_v2/build/clips.py) ported one for one, so the walk and idle
// are the ones already judged, and her moves made live (crouching, being held), and the conversion of their turns to the player's normalised humanoid bones. Pure: three's math
// only, no scene. A move is a function of time (or of its step's phase, for the walk) returning bone turns and a hips offset in her
// own Blender axes (x right, y back, z up), each turn relative to the bone's parent and laid over her arms-down stance.
//   const pose = moves.walk(rig, config, 0.25); const { bones, hips } = normalise(rig, pose)
// `rig` (her rest joints, standing turns and arms-down turns) is written by o2/export/body_fixture.py.
import { Quaternion, Vector3 } from "three";

const TAU = 2 * Math.PI;
const AXES = { X: new Vector3(1, 0, 0), Y: new Vector3(0, 1, 0), Z: new Vector3(0, 0, 1) };
export const HIPS = "J_Bip_C_Hips";
const SPINE = "J_Bip_C_Spine";
const CHEST = "J_Bip_C_Chest";
const UPPER_CHEST = "J_Bip_C_UpperChest";
const NECK = "J_Bip_C_Neck";
const HEAD = "J_Bip_C_Head";
export const B = (side, name) => `J_Bip_${side}_${name}`;

export const turn = (axis, degrees) =>
  new Quaternion().setFromAxisAngle(AXES[axis], (degrees * Math.PI) / 180);
const mul = (...qs) => qs.reduce((a, b) => a.clone().multiply(b));
const rot = (q, v) => v.clone().applyQuaternion(q);
const vec = (a) => new Vector3(...a);
const head = (rig, bone) => vec(rig.rest[bone]);
const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);
// the turn taking direction u to direction v the short way (Blender's rotation_difference)
const between = (u, v) =>
  new Quaternion().setFromUnitVectors(u.clone().normalize(), v.clone().normalize());

// Turns that put her ankle at a point, foot pitched (positive lifts her heel); knee and foot point `yaw` degrees toward her left.
function leg(rig, side, ankle, pitch, hipsTurn, hipsAt, yaw = 0) {
  const [hip0, knee0, ankle0] = ["UpperLeg", "LowerLeg", "Foot"].map((n) => head(rig, B(side, n)));
  const centre = head(rig, HIPS);
  const hip = centre
    .clone()
    .add(hipsAt)
    .add(rot(hipsTurn, hip0.clone().sub(centre)));
  const upper = knee0.distanceTo(hip0);
  const lower = ankle0.distanceTo(knee0);
  const toAnkle = ankle.clone().sub(hip);
  const reach = Math.min(toAnkle.length(), (upper + lower) * 0.998);
  const axis = toAnkle.clone().normalize();
  const along = (upper * upper - lower * lower + reach * reach) / (2 * reach);
  const facing = turn("Z", yaw);
  const forward = rot(facing, new Vector3(0, -1, 0));
  const bend = forward
    .clone()
    .sub(axis.clone().multiplyScalar(forward.dot(axis)))
    .normalize();
  const knee = hip
    .clone()
    .add(axis.clone().multiplyScalar(along))
    .add(bend.multiplyScalar(Math.sqrt(Math.max(upper * upper - along * along, 0))));
  // twisted to the facing first, so the knee bends that way, not sideways
  const worldUpper = mul(
    between(rot(facing, knee0.clone().sub(hip0)), knee.clone().sub(hip)),
    facing,
  );
  const end = hip.clone().add(axis.clone().multiplyScalar(reach));
  const worldLower = mul(between(rot(facing, ankle0.clone().sub(knee0)), end.sub(knee)), facing);
  return {
    [B(side, "UpperLeg")]: mul(hipsTurn.clone().invert(), worldUpper),
    [B(side, "LowerLeg")]: mul(worldUpper.clone().invert(), worldLower),
    [B(side, "Foot")]: mul(worldLower.clone().invert(), facing, turn("X", pitch)),
  };
}

// A smooth curve through (phase, degrees) keys that wraps round at the end of the step (cubic Hermite, Catmull-Rom slopes).
export function gait(keys, p) {
  const n = keys.length;
  const t = keys.map((k) => k[0]);
  const v = keys.map((k) => k[1]);
  const mod = (j) => ((j % n) + n) % n;
  const at = (j) => t[mod(j)] + Math.floor(j / n); // phases past the end belong to the next step
  const slope = (j) => (v[mod(j + 1)] - v[mod(j - 1)]) / (at(j + 1) - at(j - 1));
  p = ((p % 1) + 1) % 1;
  let i = 0;
  for (let j = 0; j < n; j++) if (t[j] <= p) i = j;
  const width = at(i + 1) - t[i];
  const u = (p - t[i]) / width;
  return (
    (2 * u ** 3 - 3 * u ** 2 + 1) * v[i] +
    (u ** 3 - 2 * u ** 2 + u) * width * slope(i) +
    (-2 * u ** 3 + 3 * u ** 2) * v[mod(i + 1)] +
    (u ** 3 - u ** 2) * width * slope(i + 1)
  );
}

// One leg at phase p of its step: its turns, the height of its lowest sole point, and where its ankle is, with her hips at `at`.
function gaitLeg(rig, config, side, p, hips, at) {
  const W = config.walk;
  const F = config.foot;
  const [hip0, knee0, ankle0, toe0] = ["UpperLeg", "LowerLeg", "Foot", "ToeBase"].map((n) =>
    head(rig, B(side, n)),
  );
  const centre = head(rig, HIPS);
  const upper = turn("X", -gait(W.hipFlex, p));
  const knee = turn("X", gait(W.kneeFlex, p));
  const foot = turn("X", -gait(W.ankleUp, p));
  const worldUpper = mul(hips, upper);
  const worldLower = mul(worldUpper, knee);
  const worldFoot = mul(worldLower, foot);
  const down = -rot(worldFoot, new Vector3(0, -1, 0)).z;
  const heelUp = (Math.asin(clamp(down, -1, 1)) * 180) / Math.PI; // positive when the foot tips onto its ball
  const onGround = 1 - clamp((p - W.toesLift[0]) / W.toesLift[1], 0, 1); // toes stay flat until the foot leaves the ground
  const toes = turn("X", -Math.max(heelUp, 0) * onGround);
  const ankle = centre
    .clone()
    .add(at)
    .add(rot(hips, hip0.clone().sub(centre)))
    .add(rot(worldUpper, knee0.clone().sub(hip0)))
    .add(rot(worldLower, ankle0.clone().sub(knee0)));
  const ball = ankle.clone().add(rot(worldFoot, toe0.clone().sub(ankle0)));
  const points = [
    ankle.clone().add(rot(worldFoot, vec(F.heel))),
    ball.clone().add(rot(worldFoot, vec(F.ball))),
    ball.clone().add(rot(mul(worldFoot, toes), vec(F.toeTip))),
  ];
  return {
    turns: {
      [B(side, "UpperLeg")]: upper,
      [B(side, "LowerLeg")]: knee,
      [B(side, "Foot")]: foot,
      [B(side, "ToeBase")]: toes,
    },
    low: Math.min(...points.map((q) => q.z)),
    ankle,
  };
}

function standingLegs(rig, turns, hips, at) {
  for (const side of "LR")
    Object.assign(turns, leg(rig, side, head(rig, B(side, "Foot")), 0, hips, at));
}

export const moves = {
  // She stands: a slow sway over her feet, breathing, her head drifting.
  idle(rig, config, t) {
    const P = config.poses.idle;
    const s = t / config.idle.period;
    const sway = Math.sin(TAU * s);
    const breath = Math.sin(TAU * 2 * s);
    const at = new Vector3(P.swayX * sway, 0, P.dropZ);
    const hips = turn("Y", P.hipsYaw * sway);
    const turns = {
      [HIPS]: hips,
      [SPINE]: turn("Y", P.spineYaw * sway),
      [CHEST]: turn("X", P.chestBreath * breath),
      [UPPER_CHEST]: mul(turn("X", P.upperChestBreath * breath), turn("Y", P.upperChestYaw * sway)),
      [HEAD]: mul(
        turn("Z", P.headRoll * Math.sin(TAU * s + P.headRollPhase)),
        turn("X", P.headNod * Math.sin(TAU * 2 * s)),
      ),
      [B("L", "UpperArm")]: turn("X", P.armSwing * Math.sin(TAU * s + P.armPhases[0])),
      [B("R", "UpperArm")]: turn("X", P.armSwing * Math.sin(TAU * s + P.armPhases[1])),
    };
    standingLegs(rig, turns, hips, at);
    return { turns, at };
  },

  // Her legs follow an ordinary human walk; her hips sit so the lowest foot just meets the ground. p: phase of one cycle.
  // Also gives each ankle, so the live body can keep a planted foot where it is.
  walk(rig, config, p) {
    const P = config.poses.walk;
    p = ((p % 1) + 1) % 1;
    const c = Math.cos(TAU * p);
    const s = Math.sin(TAU * p);
    const at = new Vector3(P.swayX * s, 0, 0);
    const hips = mul(turn("Z", P.hipsRoll * c), turn("Y", P.hipsYaw * s));
    const turns = {
      [HIPS]: hips,
      [SPINE]: mul(turn("X", P.spineLean), turn("Z", P.spineRoll * c)),
      [CHEST]: mul(turn("Z", P.chestRoll * c), turn("Y", P.chestYaw * s)),
      [UPPER_CHEST]: turn("Z", P.upperChestRoll * c),
      [NECK]: turn("X", P.neckLean),
      [HEAD]: turn("Z", P.headRoll * c),
      [B("L", "UpperArm")]: turn("X", P.armSwing * c),
      [B("R", "UpperArm")]: turn("X", -P.armSwing * c),
      [B("L", "LowerArm")]: turn("X", P.elbowBend + P.elbowSwing * c),
      [B("R", "LowerArm")]: turn("X", P.elbowBend - P.elbowSwing * c),
    };
    const legs = [
      ["L", p],
      ["R", (p + 0.5) % 1],
    ].map(([side, phase]) => gaitLeg(rig, config, side, phase, hips, at));
    for (const l of legs) Object.assign(turns, l.turns);
    const lift = config.foot.soleZ - Math.min(legs[0].low, legs[1].low);
    at.z = lift;
    const ankles = legs.map((l) => l.ankle.setZ(l.ankle.z + lift));
    return { turns, at, ankles, lows: legs.map((l) => l.low + lift) };
  },

  // She stands, then her head and eyes rise to something above her, and she holds. t: seconds since it began.
  lookUp(rig, config, t) {
    let rise = clamp((t - config.lookUp.delay) / config.lookUp.rise, 0, 1);
    rise = rise * rise * (3 - 2 * rise);
    const P = config.poses.lookUp;
    const at = new Vector3(0, 0, P.dropZ);
    const hips = new Quaternion();
    const turns = {
      [HIPS]: hips,
      [CHEST]: turn("X", P.chest * rise),
      [UPPER_CHEST]: turn("X", P.upperChest * rise),
      [NECK]: turn("X", P.neck * rise),
      [HEAD]: turn("X", P.head * rise),
    };
    standingLegs(rig, turns, hips, at);
    return { turns, at };
  },

  // She sits on an edge, shins hanging, hands beside her hips, one foot swinging slowly.
  sitEdge(_rig, config, t) {
    const P = config.poses.sitEdge;
    const s = t / config.sitEdge.period;
    const breath = Math.sin(TAU * 2 * s);
    const turns = {
      [HIPS]: new Quaternion(),
      [SPINE]: turn("X", P.spineLean),
      [CHEST]: turn("X", P.chestBreath * breath),
      [UPPER_CHEST]: turn("X", P.upperChest + P.upperChestBreath * breath),
      [NECK]: turn("X", P.neck),
      [HEAD]: mul(turn("X", P.head), turn("Z", P.headRoll * Math.sin(TAU * s + P.headRollPhase))),
      [B("L", "UpperLeg")]: mul(turn("Z", P.thighSplay), turn("X", P.thigh)),
      [B("R", "UpperLeg")]: mul(turn("Z", -P.thighSplay), turn("X", P.thigh)),
      [B("L", "LowerLeg")]: turn("X", P.shinL + P.shinLSwing * Math.sin(TAU * s)),
      [B("R", "LowerLeg")]: turn("X", P.shinR + P.shinRSwing * Math.sin(TAU * s + P.shinRPhase)),
      [B("L", "Foot")]: turn("X", P.foot),
      [B("R", "Foot")]: turn("X", P.foot),
      [B("L", "UpperArm")]: turn("X", P.arm),
      [B("R", "UpperArm")]: turn("X", P.arm),
    };
    return { turns, at: new Vector3(0, 0, -config.sitEdge.drop) };
  },

  // She crouches, her feet where they stand: her hips down, leaning in, her hands reaching forward for the edge. Laid
  // over another pose, her legs are solved again for the blend (standingLegs), or her feet would lift mid-way.
  crouch(rig, config) {
    const P = config.crouch;
    const at = new Vector3(0, 0, -P.drop);
    const hips = new Quaternion();
    const turns = {
      [HIPS]: hips,
      [SPINE]: turn("X", P.spineLean),
      [NECK]: turn("X", P.neck),
      [B("L", "UpperArm")]: turn("X", P.arm),
      [B("R", "UpperArm")]: turn("X", P.arm),
      [B("L", "LowerArm")]: turn("X", P.elbow),
      [B("R", "LowerArm")]: turn("X", P.elbow),
    };
    standingLegs(rig, turns, hips, at);
    return { turns, at };
  },

  // She dangles, held at her chest: her arms a little out, her knees bent, her toes pointed, her legs `lag` degrees
  // behind her swing (about her back axis).
  held(rig, config, lag = 0) {
    const P = config.held.pose;
    const turns = {
      [HIPS]: new Quaternion(),
      [B("L", "UpperArm")]: turn("Y", -P.arm),
      [B("R", "UpperArm")]: turn("Y", P.arm),
      [B("L", "LowerArm")]: turn("X", P.elbow),
      [B("R", "LowerArm")]: turn("X", P.elbow),
      [B("L", "UpperLeg")]: mul(turn("Y", lag), turn("X", P.thigh)),
      [B("R", "UpperLeg")]: mul(turn("Y", lag), turn("X", P.thigh)),
      [B("L", "LowerLeg")]: turn("X", P.knee),
      [B("R", "LowerLeg")]: turn("X", P.knee),
      [B("L", "Foot")]: turn("X", P.foot),
      [B("R", "Foot")]: turn("X", P.foot),
    };
    return { turns, at: new Vector3() };
  },
};

// A pose in the player's terms: each humanoid bone's turn relative to its parent in glTF axes (her turn laid over her stance, as
// clips.py keys it), and the hips offset. A bone a pose doesn't turn keeps its arms-down turn.
export function normalise(rig, pose) {
  const bones = {};
  for (const bone of Object.keys(rig.standing)) {
    const parent = rig.parent[bone];
    const held =
      parent && rig.standing[parent] ? new Quaternion(...rig.standing[parent]) : new Quaternion();
    const q = pose.turns[bone] ?? new Quaternion();
    const down = rig.down[bone] ? new Quaternion(...rig.down[bone]) : new Quaternion();
    const local = mul(held.clone().invert(), q, held, down);
    bones[bone] = [local.x, local.z, -local.y, local.w];
  }
  const a = pose.at;
  return { bones, hips: [a.x, a.z, -a.y] };
}

// Where her ankles are in a pose, in her own axes: down the leg from her hips (turns in her stance's axes compose directly).
export function ankles(rig, pose) {
  const centre = head(rig, HIPS);
  const hips = pose.turns[HIPS] ?? new Quaternion();
  return ["L", "R"].map((side) => {
    const [hip0, knee0, ankle0] = ["UpperLeg", "LowerLeg", "Foot"].map((n) =>
      head(rig, B(side, n)),
    );
    const upper = mul(hips, pose.turns[B(side, "UpperLeg")] ?? new Quaternion());
    const lower = mul(upper, pose.turns[B(side, "LowerLeg")] ?? new Quaternion());
    return centre
      .clone()
      .add(pose.at)
      .add(rot(hips, hip0.clone().sub(centre)))
      .add(rot(upper, knee0.clone().sub(hip0)))
      .add(rot(lower, ankle0.clone().sub(knee0)));
  });
}

// Two poses mixed, w of the way from a to b: every bone's turn slerped, the hips offset lerped.
function blend(a, b, w) {
  if (w <= 0) return a;
  if (w >= 1) return b;
  const turns = {};
  for (const bone of new Set([...Object.keys(a.turns), ...Object.keys(b.turns)]))
    turns[bone] = (a.turns[bone] ?? new Quaternion())
      .clone()
      .slerp(b.turns[bone] ?? new Quaternion(), w);
  return { turns, at: a.at.clone().lerp(b.at, w) };
}

// A critically damped spring toward a target, its pull capped: what it drives never jumps, in value or in speed, and
// changes no faster than omega^2 x cap allows (the standard smoothing spring; the cap bounds its pull on a big change).
// It steps in pieces of at most FOLLOW_STEP / omega seconds: stepped whole, a quick spring overshoots on a slow frame.
const FOLLOW_STEP = 0.25;
function follow(state, key, target, { omega, cap }, dt) {
  const v = `${key}Vel`;
  const n = Math.max(1, Math.ceil((omega * dt) / FOLLOW_STEP));
  for (let i = 0; i < n; i++) {
    const pull = omega * omega * clamp(target - state[key], -cap, cap) - 2 * omega * state[v];
    state[v] += (pull * dt) / n;
    state[key] += (state[v] * dt) / n;
  }
}
// A limit that bends rather than stops: about x near 0, never past most.
const soft = (x, most) => most * Math.tanh(x / most);
// Her own axes (x right, y back, z up) to the player's (x right, y up, z toward the camera), turned by her facing.
const placed = (v, yaw, root) => {
  const p = new Vector3(v.x, v.z, -v.y).applyAxisAngle(new Vector3(0, 1, 0), (yaw * Math.PI) / 180);
  return p.add(root);
};

// Her body, live. She stands (breathing and swaying), walks across the floor (x, metres; facing +90 walks toward +x, 0 faces the
// screen), looks up, sits on her floor's edge (crouching, then lowering herself onto it), is picked up (grab, drag, drop:
// held at her chest she swings as a pendulum; dropped she falls, lands with her knees giving, and walks back in if past
// `bounds`), and changes between them without a jump:
// - every quantity that changes (her walking speed, how much walk and look are in her pose, her facing, her head's lead) follows
//   a capped critically damped spring, from wherever it is;
// - a walk starts and stops at mid-stance, the leg configuration nearest standing, its stride shortening as she slows, so it
//   grows out of standing and settles back into it; sent to a spot, her last step is fitted to the distance left;
// - her ground travel comes from her planted foot (it stays where it is in the world and she moves over it), so her feet cannot
//   slide, whatever the speed; she turns once her walk has settled, about her own centre, her head leading.
// step(dt) returns her normalised bones and hips offset (normalise), her root ({ x, y, z, yaw and roll in degrees }), which foot is
// planted, where her ankles are in the world (player axes), how far she sits (seat) and whether she is held (held).
export function createBody({ rig, config, bounds = [-Infinity, Infinity] }) {
  const L = config.live;
  const S = L.springs;
  const cycle = config.walk.cycleFrames / config.fps; // seconds per walk cycle at her own pace
  // her stride, as a share of its full length, eased so it changes without a corner as she slows
  const stride = (speed) => {
    const x = clamp(speed / L.fullAt, 0, 1);
    return L.minStride + (1 - L.minStride) * x * x * (3 - 2 * x);
  };
  const OFF = 1e-3; // a weight this small is off
  // Distance matching: her walk's clip carries her body unevenly through a step (her planted ankle sweeps back slowly at
  // first, fast as her heel lifts), so its phase is played by how far her planted foot has gone rather than by time: u runs
  // evenly with her pace, and the phase follows the travel. matchDistance 1 moves her body evenly, 0 plays her clip evenly.
  const N = 400;
  const U = [0];
  for (let i = 0; i < N; i++) {
    const foot = (i + 0.5) / N < 0.5 ? 0 : 1; // the foot that last struck carries her
    const a = moves.walk(rig, config, i / N).ankles[foot].y;
    const b = moves.walk(rig, config, (i + 1) / N).ankles[foot].y;
    U.push(U[i] + Math.max((b - a) * N, 1e-3) ** L.matchDistance);
  }
  const total = U[N];
  for (let i = 0; i <= N; i++) U[i] /= total;
  const toU = (p) => {
    const x = (((p % 1) + 1) % 1) * N;
    const i = Math.min(Math.floor(x), N - 1);
    return U[i] + (U[i + 1] - U[i]) * (x - i);
  };
  const toPhase = (u) => {
    u = ((u % 1) + 1) % 1;
    let [lo, hi] = [0, N];
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (U[mid] <= u) lo = mid;
      else hi = mid;
    }
    return (lo + (u - U[lo]) / (U[lo + 1] - U[lo])) / N;
  };
  const root = new Vector3();
  const s = {
    t: 0,
    phase: 0,
    walking: false,
    walkHeading: 0,
    heading: 0,
    mode: "stand",
    goal: 0,
    dir: 0,
    lookTarget: 0,
    lookT: 0,
    planted: 0,
    pin: null,
    local: null, // her ankles under her, as last posed
    u: 0, // her walk's progress through its cycle, even in her travel (see distance matching)
    rate: 0, // how fast u runs, cycles per second
    stopU: null, // the u where a stopping step ends
    // springs and their speeds
    speed: 0,
    speedVel: 0,
    walk: 0,
    walkVel: 0,
    warp: 1,
    warpVel: 0,
    look: 0,
    lookVel: 0,
    yaw: 0,
    yawVel: 0,
    head: 0,
    headVel: 0,
    // sitting: whether she is asked to sit, how far she crouches and how far she sits, and what she was asked to do
    // while sitting, which waits until she is on her feet
    sitTarget: 0,
    crouch: 0,
    crouchVel: 0,
    seat: 0,
    seatVel: 0,
    after: null,
    // held: null, "held" or "falling"; g the pointer, p a smoothed copy of it (for its speed and acceleration), off
    // the grab's offset from her chest, c her chest, theta her swing (radians, as a pendulum) and roll it as shown
    // (degrees), v her speed falling, heldW her dangle's weight, legs her legs' swing, lift how far below her floor
    // she was dropped
    held: null,
    gx: 0,
    gy: 0,
    px: 0,
    pxVel: 0,
    py: 0,
    pyVel: 0,
    lastPxVel: 0,
    offX: 0,
    offXVel: 0,
    offY: 0,
    offYVel: 0,
    cx: 0,
    cy: 0,
    theta: 0,
    thetaVel: 0,
    roll: 0,
    rollVel: 0,
    vx: 0,
    vy: 0,
    heldW: 0,
    heldWVel: 0,
    legs: 0,
    legsVel: 0,
    lift: 0,
    liftVel: 0,
    seatDrops: true, // her seat drops her body; not what is left of it after she is picked up, which only fades
  };
  // Where a walk sent to a spot ends. Her planted foot is pinned, so where she stops is set at her heel strikes: each stance
  // carries her as far as its foot travels back under her, and the last foot to land comes to rest under her. She plans the
  // fewest strikes (up to `warp.ahead`) that reach the spot at a full stride and fits all their strides alike to land there
  // (stride warping, solved on her own legs), so the fit begins steps ahead and her stride changes gently. Returns `here`
  // when stopping at this stance's mid-stance is far enough, else the walk weight that lands her and how many strikes that
  // takes, or null while the spot is further than that.
  const atStrike = [moves.walk(rig, config, 0), moves.walk(rig, config, 0.5)]; // the walk at each foot's heel strike
  const strikeAnkles = (which, weight, standing) =>
    ankles(rig, blend(standing, atStrike[which], weight));
  function landing(remaining) {
    const p = s.phase;
    const last = p < 0.5 ? 0 : 1; // the last heel strike: the left foot's (phase 0), or the right's (0.5)
    const standing = moves.idle(rig, config, s.t);
    const rest = ankles(rig, standing);
    const now = s.local[last].y; // her ankles' y grows backward: a planted ankle's growth is her travel forward
    const tolerance = L.arrive / 2;
    // over the next strikes: each foot that lands carries her until the next one does
    const travel = (strikes, weight) => {
      let foot = last;
      let from = now;
      let total = 0;
      for (let k = 1; k <= strikes; k++) {
        const which = (last + k) % 2; // the foot landing: 0, the left, at phase 0; 1, the right, at 0.5
        const a = strikeAnkles(which, weight, standing);
        total += a[foot].y - from;
        foot = which;
        from = a[which].y;
      }
      return total + rest[foot].y - from;
    };
    // before this stance's mid-stance she may stop there: when that is far enough, or nearer the spot than her smallest step
    if (p < last * 0.5 + L.stopAt) {
      const short = remaining - (rest[last].y - now);
      if (short <= Math.max(tolerance, travel(1, L.warp.least) - remaining)) return { here: true };
    }
    for (let strikes = 1; strikes <= L.warp.ahead; strikes++) {
      if (travel(strikes, 1) < remaining - tolerance) continue;
      let [lo, hi] = [L.warp.least, 1];
      for (let k = 0; k < 10; k++) {
        const mid = (lo + hi) / 2;
        if (travel(strikes, mid) < remaining) lo = mid;
        else hi = mid;
      }
      return { weight: (lo + hi) / 2, strikes };
    }
    return null;
  }
  const setLook = (target) => {
    if (target === 1 && s.look < OFF) s.lookT = 0; // a fresh look rises from the start
    s.lookTarget = target;
  };
  const settle = (key) => {
    if (Math.abs(s[key]) < OFF && Math.abs(s[`${key}Vel`]) < OFF) s[key] = s[`${key}Vel`] = 0;
  };
  let last = null;

  function step(dt) {
    dt = Math.min(dt, L.maxDt);
    s.t += dt;
    s.lookT += dt;

    // Where she is heading, and how fast she wants to go.
    let want = 0;
    const remaining = (s.goal - root.x) * s.dir;
    let warpTo = s.mode === "arrive" ? s.warp : 1; // her last stance holds its stride
    if (s.mode === "walkTo" && s.walking && s.local) {
      const plan = landing(remaining);
      if (plan?.here) s.mode = "arrive";
      else if (plan) {
        // her walk weight is walk x stride x warp: this lands her once her walk has faded in
        warpTo = clamp(plan.weight / stride(s.speed), L.warp.least, 1 / stride(s.speed));
      }
    }
    if (s.mode === "walkTo" || s.mode === "arrive") {
      s.heading = 90 * s.dir;
      want = remaining < L.brake ? Math.max(L.slowest, remaining / L.brake) : 1;
    }
    if (s.mode === "walkDir") {
      s.heading = 90 * s.dir;
      want = 1;
    }
    if (s.mode === "stand" || s.mode === "sit" || s.mode === "held") s.heading = 0; // she faces the screen
    if (Math.abs(s.heading - s.yaw) > L.walkWithin) want = 0; // turn first, then set off
    follow(s, "warp", warpTo, S.warp, dt);
    follow(s, "speed", want, S.speed, dt);
    s.speed = Math.max(s.speed, 0);
    // She turns only once her step is done, about her own centre: turning on a pinned foot would swing her body round it.
    follow(s, "yaw", s.walking ? s.walkHeading : s.heading, S.turn, dt);
    follow(s, "head", s.heading, S.head, dt);

    // Her walk: it begins at mid-stance on the foot she stands on, and its phase runs with her speed over a stride that
    // shortens as she slows. Asked to stop, she brakes her step evenly into a mid-stance: the next one she can reach braking
    // no harder than stopDecel, or for a walk to a spot the one she planned. Her limbs then come to rest instead of halting.
    const starts = [L.stopAt, (L.stopAt + 0.5) % 1]; // the left foot's mid-stance, then the right's
    if (want > 0 && !s.walking) {
      if (s.walk < OFF) s.phase = starts[s.planted];
      s.u = toU(s.phase);
      s.walking = true;
      s.walkHeading = s.heading;
    }
    const finishing = want === 0 || s.mode === "arrive"; // this step is her last
    if (s.walking && !finishing) {
      s.rate = s.speed / stride(s.speed) / cycle; // cycles per second
      s.stopU = null;
      s.u = (s.u + s.rate * dt) % 1;
    } else if (s.walking) {
      if (s.stopU === null) {
        s.rate = Math.max(s.rate, L.minCadence / cycle);
        const ahead = [0, 1, 2]
          .flatMap((c) => starts.map((q) => toU(q) + c))
          .filter((q) => q > s.u);
        ahead.sort((a, b) => a - b);
        const gentle = (q) => s.rate ** 2 / (2 * (q - s.u)) <= L.stopDecel;
        s.stopU = s.mode === "arrive" ? ahead[0] : ahead.find(gentle);
      }
      const d = s.stopU - s.u;
      const brake = s.rate ** 2 / (2 * d); // even braking that ends right at the stop
      if (s.rate * dt >= 2 * d || d < 1e-6) {
        s.u = s.stopU % 1;
        s.rate = 0;
        s.stopU = null;
        s.walking = false;
      } else {
        s.u += s.rate * dt - (brake * dt * dt) / 2;
        s.rate -= brake * dt;
        if (s.u >= 1) {
          s.u -= 1;
          s.stopU -= 1;
        }
      }
    }
    s.phase = toPhase(s.u);
    if (s.mode === "arrive" && !s.walking) s.mode = "stand";
    follow(s, "walk", s.walking ? 1 : 0, S.walk, dt);
    follow(s, "look", s.lookTarget, S.look, dt);
    for (const key of ["walk", "look", "speed"]) settle(key);
    // Sitting: she crouches, then lowers herself onto the edge once her crouch is deep enough; her crouch stays under
    // her seat while she sits, so standing up runs back through it.
    const SIT = config.sit;
    const sitting = s.sitTarget === 1;
    // she crouches once she has stopped walking, and rises from it once she is nearly off the edge
    const still = !s.walking && s.walk <= L.settledAt;
    follow(s, "crouch", (sitting && still) || s.seat > SIT.standBy ? 1 : 0, SIT.springs.crouch, dt);
    follow(
      s,
      "seat",
      sitting && (s.crouch > SIT.crouchBy || s.seat > OFF) ? 1 : 0,
      SIT.springs.seat,
      dt,
    );
    for (const key of ["crouch", "seat"]) settle(key);
    const crouch = clamp(s.crouch, 0, 1);
    const seat = clamp(s.seat, 0, 1);
    if (s.after && !sitting && seat === 0 && crouch === 0) {
      const { name, args } = s.after;
      s.after = null;
      api[name](...args);
    }
    const walkWeight = clamp(clamp(s.walk, 0, 1) * stride(s.speed) * s.warp, 0, 1);
    const look = clamp(s.look, 0, 1);

    // Her pose: standing, a look laid over it, her walk over that.
    const standing = moves.idle(rig, config, s.t);
    const upright = blend(standing, moves.lookUp(rig, config, s.lookT), look);
    let pose = blend(upright, moves.walk(rig, config, s.phase), walkWeight);
    if (crouch > 0) {
      // she crouches only standing still; her legs solved for the blend come in over the start of her crouch, so the
      // last of her walk fading out doesn't jump
      pose = blend(pose, moves.crouch(rig, config), crouch);
      const solved = { turns: { ...pose.turns }, at: pose.at };
      standingLegs(rig, solved.turns, solved.turns[HIPS], solved.at);
      pose = blend(pose, solved, clamp(crouch / SIT.solveBy, 0, 1));
    }
    pose = blend(pose, moves.sitEdge(rig, config, s.t), seat);

    // Held, she hangs from her chest and swings under it as a pendulum driven by the pointer's sideways acceleration;
    // dropped, she falls with the speed the pointer gave her, rights herself and lands with her knees giving.
    const H = config.held;
    const F = config.fall;
    if (s.held === "held" && dt > 0) {
      follow(s, "px", s.gx, H.pointer, dt);
      follow(s, "py", s.gy, H.pointer, dt);
      const ax = (s.pxVel - s.lastPxVel) / dt;
      s.lastPxVel = s.pxVel;
      const swing =
        -(F.gravity / H.pendulum) * Math.sin(s.theta) -
        H.damping * s.thetaVel -
        (ax / H.pendulum) * Math.cos(s.theta);
      s.thetaVel += swing * dt;
      s.theta += s.thetaVel * dt;
      const roll = soft((s.theta * 180) / Math.PI, H.maxRoll);
      s.rollVel = (roll - s.roll) / dt;
      s.roll = roll;
      follow(s, "offX", 0, H.follow, dt);
      follow(s, "offY", 0, H.follow, dt);
      s.cx = s.gx - s.offX;
      s.cy = s.gy - s.offY;
    } else if (s.held === "falling") {
      s.vy -= F.gravity * dt;
      s.vx *= Math.exp(-F.air * dt);
      s.cx += s.vx * dt;
      s.cy += s.vy * dt;
    }
    if (s.held !== "held") follow(s, "roll", 0, F.right, dt);
    follow(s, "heldW", s.held === "held" ? 1 : 0, H.springs.held, dt);
    follow(s, "legs", s.roll, H.springs.legs, dt);
    follow(s, "lift", 0, F.rise, dt);
    for (const key of ["heldW", "roll", "lift"]) settle(key);
    if (s.held) {
      const r = (s.roll * Math.PI) / 180;
      root.x = s.cx + Math.sin(r) * H.chest;
      root.y = s.cy - Math.cos(r) * H.chest;
      if (s.held === "falling" && root.y <= 0) {
        // her knees give with her landing speed: a critically damped spring's dip is its starting speed / (omega e)
        const most = F.land.most * config.sit.springs.crouch.omega * Math.E;
        s.crouchVel = Math.min(F.land.impulse * -s.vy, most);
        landed(0); // she lands on her floor, not where this frame's step took her through it
      }
    } else root.y = s.lift - (s.seatDrops ? SIT.seatHeight * seat : 0); // sitting, her body drops onto the edge
    const heldW = clamp(s.heldW, 0, 1);
    if (heldW > 0)
      pose = blend(pose, moves.held(rig, config, soft(s.roll - s.legs, H.pose.legsMost)), heldW);
    // breathing under the moves that have none of their own (standing has it)
    const breathing = 1 - (1 - look) * (1 - walkWeight);
    const breath = Math.sin((TAU * 2 * s.t) / config.idle.period) * breathing;
    const I = () => new Quaternion();
    pose.turns[CHEST] = mul(pose.turns[CHEST] ?? I(), turn("X", L.breath.chest * breath));
    pose.turns[UPPER_CHEST] = mul(
      pose.turns[UPPER_CHEST] ?? I(),
      turn("X", L.breath.upperChest * breath),
    );
    pose.turns[HEAD] = mul(turn("Z", soft(s.head - s.yaw, L.headLeadMax)), pose.turns[HEAD] ?? I());

    const local = ankles(rig, pose);
    s.local = local;
    // Her planted foot stays put and she moves over it. Her walk's foot contacts are marked on its phase: the left heel
    // strikes at 0, the right at 0.5, and the foot that last struck carries her; this frame's travel is the pinned foot's
    // before she shifts onto the next. Her step done at mid-stance, the foot under her is let go and she stands.
    const feet = () => local.map((a) => placed(a, s.yaw, root));
    const shift = (from, to) => {
      root.x += from.x - to.x;
      root.z += from.z - to.z;
    };
    if (s.pin) {
      let { foot, at } = s.pin;
      if (s.walking && (s.phase < 0.5 ? 0 : 1) !== foot) {
        // the other heel struck during this frame: the old foot carries her up to the strike, the new one after it
        const strike = ankles(
          rig,
          blend(upright, moves.walk(rig, config, foot === 0 ? 0.5 : 0), walkWeight),
        );
        shift(at, placed(strike[foot], s.yaw, root));
        foot = 1 - foot;
        at = placed(strike[foot], s.yaw, root);
      }
      shift(at, feet()[foot]);
    }
    if (s.walking) s.planted = s.phase < 0.5 ? 0 : 1;
    const world = feet();
    s.pin = s.walking ? { foot: s.planted, at: world[s.planted] } : null;

    last = {
      ...normalise(rig, pose),
      root: { x: root.x, y: root.y, z: root.z, yaw: s.yaw, roll: s.roll },
      held: s.held, // "held", "falling" or null
      seat: s.seat, // how far she sits
      planted: s.planted,
      feet: world.map((p) => [p.x, p.y, p.z]),
      speed: s.speed,
      walking: s.walking, // her feet are stepping, the planted one pinned
      walkWeight: s.walk,
      look: s.look, // how far she is looking up
    };
    return last;
  }

  // on her floor again, after a fall or dropped `below` it: she stands, and walks back in if she is past its ends
  function landed(below) {
    s.lift = below;
    s.seatDrops = false;
    s.liftVel = 0;
    root.y = s.lift;
    s.held = null;
    s.mode = "stand";
    s.vx = s.vy = 0;
    const inside = clamp(root.x, bounds[0], bounds[1]);
    if (inside !== root.x) api.walkTo(inside);
  }
  // asked to move while sitting, she stands up first and does it once she is on her feet
  const seated = (name, args) => {
    if (!s.sitTarget && s.seat <= OFF && s.crouch <= OFF) return false;
    s.after = { name, args };
    api.stand();
    return true;
  };
  const api = {
    step,
    state: () => last,
    // walk to a spot on the floor and face the screen there
    walkTo(x) {
      if (s.held || seated("walkTo", [x])) return; // held, she can't walk
      if (Math.abs(x - root.x) < L.minWalk && s.mode === "stand") return;
      s.mode = "walkTo";
      s.goal = x;
      s.dir = Math.sign(x - root.x) || 1;
      setLook(0);
    },
    // walk one way (-1 or +1) until told otherwise; 0 stops
    walkDir(dir) {
      if (s.held) return;
      if (!dir && s.after) return void (s.after = null); // the arrow let go before she was up
      if (dir && seated("walkDir", [dir])) return;
      s.mode = dir ? "walkDir" : "stand";
      if (dir) s.dir = dir;
      setLook(0);
    },
    lookUp() {
      if (s.held || seated("lookUp", [])) return;
      s.mode = "stand";
      setLook(1);
    },
    // stops what she is doing; sitting, she stays sat
    stop() {
      if (s.held) return;
      s.after = null;
      if (s.sitTarget) return;
      s.mode = "stand";
      setLook(0);
    },
    // sit on her floor's edge where she is, and stand back up
    sit() {
      if (s.held) return;
      s.after = null;
      s.seatDrops = true;
      s.mode = "sit";
      s.sitTarget = 1;
      setLook(0);
    },
    stand() {
      if (s.held) return;
      s.sitTarget = 0;
      if (s.mode === "sit") s.mode = "stand";
    },
    // picked up at a point (metres: x along her floor, y up from it), moved there, and let go
    grab(x, y) {
      const r = (s.roll * Math.PI) / 180;
      const chest = [
        root.x - Math.sin(r) * config.held.chest,
        root.y + Math.cos(r) * config.held.chest,
      ];
      Object.assign(s, {
        held: "held",
        mode: "held",
        sitTarget: 0,
        after: null,
        walking: false,
        pin: null,
      });
      setLook(0);
      Object.assign(s, { gx: x, gy: y, px: x, py: y, pxVel: 0, pyVel: 0, lastPxVel: 0 });
      Object.assign(s, { offX: x - chest[0], offY: y - chest[1], offXVel: 0, offYVel: 0 });
      // her swing carries on from how she hangs now
      const shown = clamp(s.roll / config.held.maxRoll, -0.999, 0.999);
      s.theta = (config.held.maxRoll * Math.atanh(shown) * Math.PI) / 180;
      s.thetaVel = (s.rollVel * Math.PI) / 180;
    },
    drag(x, y) {
      if (s.held !== "held") return;
      s.gx = x;
      s.gy = y;
    },
    drop() {
      if (s.held !== "held") return;
      const r = (s.roll * Math.PI) / 180;
      const y = s.cy - Math.cos(r) * config.held.chest;
      s.vx = s.pxVel * config.fall.keep;
      s.vy = s.pyVel * config.fall.keep;
      s.held = "falling";
      if (y <= 0) landed(y); // below her floor: she rises onto it
    },
    // whether she is sitting or sitting down
    get sitting() {
      return s.sitTarget === 1;
    },
    // how far she sits, 0 to 1
    get seated() {
      return s.seat;
    },
    // where she is and whether she is still doing something, for choosing her next move
    get x() {
      return root.x;
    },
    // sitting settled counts as still; sitting down or standing up doesn't
    get busy() {
      const moving = s.mode !== "stand" && s.mode !== "sit";
      const settling = s.sitTarget ? s.seat < config.sit.seated : s.seat > OFF || s.crouch > OFF;
      const held =
        s.held !== null || s.heldW > OFF || Math.abs(s.roll) > config.fall.upright || s.lift < -OFF;
      return (
        moving ||
        settling ||
        held ||
        !!s.after ||
        s.walking ||
        s.walk > L.settledAt ||
        Math.abs(s.yaw) > 1
      );
    },
  };
  return api;
}
