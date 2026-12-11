// Her hair and bust swing, live: her Blender spring solver (assets/model_v2/build/spring.py) ported one for one, so the swing is the
// one already judged in her clips. Each bone's tail is pulled back toward where it hangs, carried by its own inertia, held at bone
// length, kept within a small cone of its rest and, for the ponytail, out of her torso outline. Pure: three's math only, no scene.
// Everything is in her Blender axes (x right, y back, z up). A bone's pose is given and returned as a deform: the rigid move from
// where it rests in her armature to where it is now, so no bone's own axes are involved.
//   const springs = createSprings({ rig, config }); const { bones } = springs.advance(dt, parents, facing)
// `rig` (each chain's bones at rest) is written by o2/export/spring_fixture.py. Her mesh clearance, which Blender adds for the
// ponytail, is left out: it needs her meshes, and over her walk it moves no bone at all.
import { Matrix4, Quaternion, Vector3 } from "three";

const Y = new Vector3(0, 1, 0);
const DEG = Math.PI / 180;

// the turn taking unit direction u to unit direction v the short way, no more than `limit` radians of it
function within(u, v, limit) {
  const q = new Quaternion().setFromUnitVectors(u, v);
  const angle = 2 * Math.acos(Math.min(1, Math.abs(q.w)));
  return angle > limit ? new Quaternion().slerp(q, limit / angle) : q;
}

// If p (in her armature) is inside her torso outline, the nearest place just outside it.
function outOfTorso(torso, p, margin) {
  if (p.z < torso[0][0] || p.z > torso.at(-1)[0]) return p;
  const at = (c) => {
    let i = 0;
    while (i < torso.length - 2 && torso[i + 1][0] < p.z) i++;
    const [a, b] = [torso[i], torso[i + 1]];
    return a[c] + ((b[c] - a[c]) * (p.z - a[0])) / (b[0] - a[0]);
  };
  const [half, front, back] = [at(1), at(2), at(3)];
  if (!(Math.abs(p.x) < half && front < p.y && p.y < back)) return p;
  const moves = [
    new Vector3(Math.sign(p.x) * (half + margin), p.y, p.z),
    new Vector3(p.x, front - margin, p.z),
    new Vector3(p.x, back + margin, p.z),
  ];
  return moves.reduce((m, n) => (n.distanceTo(p) < m.distanceTo(p) ? n : m));
}

// a rigid move part of the way from a to b
function between(a, b, t) {
  const [pa, qa, pb, qb, s] = [
    new Vector3(),
    new Quaternion(),
    new Vector3(),
    new Quaternion(),
    new Vector3(),
  ];
  a.decompose(pa, qa, s);
  b.decompose(pb, qb, s);
  return new Matrix4().compose(pa.lerp(pb, t), qa.slerp(qb, t), new Vector3(1, 1, 1));
}

export function createSprings({ rig, config }) {
  const chains = rig.chains.map((c) => ({
    ...config.kinds[config.chains[c.bones[0].name]],
    parent: c.parent,
    bones: c.bones.map((b) => {
      const rest = new Matrix4().fromArray(b.rest);
      return {
        name: b.name,
        head: new Vector3().setFromMatrixPosition(rest),
        along: Y.clone().transformDirection(rest),
        length: b.length,
      };
    }),
  }));
  const h = 1 / config.fps; // her springs step as Blender's do, one frame of her clips at a time, whatever her frame rate
  let state = new Map(); // per bone: its free tail now and a step ago, and where its head was
  let carry = 0;
  let before = null;
  let turns = { was: {}, now: {} }; // each bone's turn at the last two steps, relative to how its parent carries it
  let swing = {};

  // a turn about a bone's resting head, in her armature, laid under the deform that carries it
  function about(deform, head, q) {
    const m = new Matrix4().makeTranslation(head.x, head.y, head.z);
    m.multiply(new Matrix4().makeRotationFromQuaternion(q)).multiply(
      new Matrix4().makeTranslation(-head.x, -head.y, -head.z),
    );
    return deform.clone().multiply(m);
  }

  // One step of Blender's solver: each bone's turn from where its parent carries it.
  function solve(parents, facing) {
    const out = {};
    swing = {};
    const toArmature = facing.clone().invert();
    for (const c of chains) {
      let deform = parents[c.parent];
      c.bones.forEach((b, i) => {
        const head = b.head.clone().applyMatrix4(deform);
        const along = b.along.clone().transformDirection(deform);
        const standing = b.along.clone().transformDirection(facing);
        // hair keeps part of the line it hangs in when she stands, so it doesn't tip with her head like a handle
        const target = along
          .clone()
          .lerp(standing, c.hang)
          .normalize()
          .multiplyScalar(b.length)
          .add(head);
        if (!state.has(b.name))
          state.set(b.name, { tail: target.clone(), prev: target.clone(), was: head.clone() });
        const s = state.get(b.name);
        // a bone left behind by the bones above it whips: small turns grow down a chain
        const moved = head
          .clone()
          .sub(s.was)
          .multiplyScalar(i === 0 ? c.follow : 1);
        const tail = s.tail.clone().add(moved);
        const prev = s.prev.clone().add(moved);
        const next = tail
          .clone()
          .add(
            tail
              .clone()
              .sub(prev)
              .multiplyScalar(1 - c.drag),
          )
          .add(target.clone().sub(tail).multiplyScalar(c.stiffness));
        let q = within(along, next.clone().sub(head).normalize(), c.cone * DEG);
        const free = along.clone().applyQuaternion(q).multiplyScalar(b.length).add(head);
        state.set(b.name, { tail: free, prev: tail, was: head }); // the free motion: the torso only corrects what is shown, so it never sticks
        if (c.margin) {
          const local = free.clone().applyMatrix4(toArmature);
          const outside = outOfTorso(config.torso, local, c.margin);
          if (outside !== local)
            q = within(along, outside.applyMatrix4(facing).sub(head).normalize(), c.cone * DEG);
        }
        // q turns the bone in the world; kept relative to its carry, the turn stays on her as her head moves between steps
        const carried = new Quaternion().setFromRotationMatrix(deform);
        out[b.name] = carried.clone().invert().multiply(q).multiply(carried);
        swing[b.name] = 2 * Math.atan2(Math.hypot(q.x, q.y, q.z), Math.abs(q.w));
        deform = about(deform, b.head, out[b.name]);
      });
    }
    return out;
  }

  // every swing bone's deform: its turns laid down each chain from where its parent bone is now
  function pose(parents, share) {
    const bones = {};
    for (const c of chains) {
      let deform = parents[c.parent];
      for (const b of c.bones) {
        const was = turns.was[b.name] ?? turns.now[b.name];
        deform = about(deform, b.head, was.clone().slerp(turns.now[b.name], share));
        bones[b.name] = deform;
      }
    }
    return bones;
  }

  return {
    // Moves her springs on by dt seconds and gives each swing bone's deform, shown part way between its last two steps.
    // parents: each chain's parent bone as a deform; facing: her armature's turn (no travel). Shown a step late, never jumping.
    advance(dt, parents, facing) {
      if (!before) {
        turns = { was: {}, now: solve(parents, facing) }; // her first step hangs every bone from where she starts
        before = parents;
        return { bones: pose(parents, 1), swing, latest: () => pose(parents, 1) };
      }
      carry += dt;
      const steps = Math.floor(carry / h + 1e-6);
      carry = Math.max(0, carry - steps * h);
      for (let j = 1; j <= steps; j++) {
        // her parent bones part way through the frame, at the moment this step falls
        const t = 1 - (carry + (steps - j) * h) / dt;
        const at = {};
        for (const name in parents) at[name] = between(before[name], parents[name], t);
        turns = { was: turns.now, now: solve(at, facing) };
      }
      before = parents;
      return {
        bones: pose(parents, Math.min(1, carry / h)),
        swing,
        latest: () => pose(parents, 1),
      };
    },
    reset() {
      state = new Map();
      carry = 0;
      before = null;
      turns = { was: {}, now: {} };
      swing = {};
    },
  };
}
