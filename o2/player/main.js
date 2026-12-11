// The O2 player: her VRM drawn with her Blender look (baked lit, shadow and lining textures through MToon), in her arms-down pose.
// Page query: ?view=<name from views.json>&bg=<css colour>. Sets window.ready when drawn; window.draw() redraws.
// ?live: she lives in the window (view stage unless one is named), moving on her own; see the end of this file.
// ?desktop (with ?live): her on the desktop, in the Electron app: no background, the screen's own pixel density, her
// soles on her floor line and her height desktop.tall of the screen (stage.js); &screenH=<CSS px> the screen's height,
// &floorY=<CSS px from the window's top> her floor line (the window's bottom unless given).
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { VRMLoaderPlugin, MToonMaterial } from "@pixiv/three-vrm";
import { createFace, seeded } from "./face.js";
import { REEL, backdrop, reelMaterials, composer } from "./look.js";
import { createBody } from "./body.js";
import { createWander } from "./wander.js";
import { createSprings } from "./springs.js";
import { desktopStage } from "./stage.js";

const MODEL = "/model/";
// Blender's light, measured on a 0.8 diffuse sphere under her review light: grey = A + B * max(N.L, 0).
const A = 0.6701;
const B = 0.7668;
// Her toon review sun, rotation (33, 0, -22) degrees, as a direction toward the sun in glTF axes.
const SUN = new THREE.Vector3(-0.204, 0.8387, 0.5049).normalize();
const BROW = "N00_000_00_FaceBrow_00_FACE.001";
const BROW_COLOUR = new THREE.Color(0x16 / 255, 0x28 / 255, 0x8a / 255).convertSRGBToLinear();
const BROW_STRENGTH = 0.82;
// None of these is solid in front of a brow (brow_over.SEE_THROUGH): the fringe by design, the rest lie on her skin.
const SEE_THROUGH = [
  "hair_bob",
  "face_outline",
  "accent_tattoo",
  "blush",
  "blush_light",
  "flush",
  "hau",
  "kirakira",
  "guruguru",
];
// Her eye and face layers are transparent and all sit at her head: draw them in this order.
const LAYERS = {
  "N00_000_00_EyeWhite_00_EYE.001": 1,
  "N00_000_00_EyeIris_00_EYE.001": 2,
  "N00_000_00_EyeHighlight_00_EYE.001": 3,
  "N00_000_00_FaceEyeline_00_FACE.001": 4,
  "N00_000_00_FaceEyelash_00_FACE.001": 5,
  [BROW]: 6,
  // Her symbols lie on her skin, or on the eye patch over her eye layers.
  blush: 7,
  blush_light: 7,
  flush: 7,
  hau: 7,
  kirakira: 7,
  guruguru: 7,
  tattoo: 8,
  tattoo_rim: 9,
};
const HIDDEN = ["face_hidden", "hidden", "clear"];

const params = new URLSearchParams(location.search);
const live = params.has("live");
const desktop = live && params.has("desktop");
// the desktop shows through the page as well as through her canvas, from before the first wait, so her window never
// shows the page's black
if (desktop)
  document.documentElement.style.background = document.body.style.background = "transparent";
const views = await (await fetch("/views.json")).json();
const view = views[params.get("view") || (live ? "stage" : "chest")];
if (live) Object.assign(view, { w: innerWidth, h: innerHeight }); // the window's own size, kept as it resizes
const reel = view.look === "reel"; // the reel presentation (look.js); other views match her Blender review render
const look = await (await fetch(MODEL + "look.json")).json();
const pose = await (await fetch(MODEL + "pose.json")).json();
const faceData = await (await fetch(MODEL + "face.json")).json();
const faceConfig = await (await fetch("face.config.json")).json();

const renderer = new THREE.WebGLRenderer({
  antialias: true,
  preserveDrawingBuffer: true,
  alpha: true,
});
renderer.setPixelRatio(desktop ? devicePixelRatio : 1); // recordings and the browser's live page draw a pixel per CSS pixel
renderer.setSize(view.w, view.h);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
// Blender's review world, (0.84, 0.84, 0.89) linear, unless the page asks for another colour.
scene.background = desktop
  ? null
  : reel
    ? backdrop(view.w, view.h)
    : params.get("bg")
      ? new THREE.Color(params.get("bg"))
      : new THREE.Color().setRGB(0.84, 0.84, 0.89, THREE.LinearSRGBColorSpace);
const sun = new THREE.DirectionalLight(0xffffff, Math.PI); // MToon divides by pi: this makes lit exactly the lit colour
sun.position.copy(reel ? REEL.key : SUN).multiplyScalar(5);
if (reel) sun.color.setRGB(...REEL.keyColour);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
Object.assign(sun.shadow.camera, { left: -1, right: 1, top: 2, bottom: -0.2, near: 0.1, far: 12 });
sun.shadow.bias = -0.0005;
sun.shadow.normalBias = 0.004;
scene.add(sun, sun.target);

// Blender (x, y, z) is three (x, z, -y).
const gl = ([x, y, z]) => new THREE.Vector3(x, z, -y);
const camera = view.fov
  ? new THREE.PerspectiveCamera(view.fov, view.w / view.h, 0.05, 40)
  : new THREE.OrthographicCamera();
function frame() {
  // Perspective: far enough that the frame is view.height metres tall at her. Orthographic: that height, from 6 m.
  camera.aspect = view.w / view.h;
  const h = view.height / 2;
  const w = (h * view.w) / view.h;
  const far = view.fov ? h / Math.tan(THREE.MathUtils.degToRad(view.fov / 2)) : 6;
  if (!view.fov)
    Object.assign(camera, { left: -w, right: w, top: h, bottom: -h, near: 0.1, far: 40 });
  camera.updateProjectionMatrix();
  const a = THREE.MathUtils.degToRad(view.az);
  const centre = gl(view.centre);
  camera.position
    .copy(centre)
    .add(new THREE.Vector3(Math.sin(a), 0, Math.cos(a)).multiplyScalar(far));
  camera.lookAt(centre);
}
frame();

const loader = new GLTFLoader();
loader.register((parser) => new VRMLoaderPlugin(parser));
const gltf = await loader.loadAsync(MODEL + "spica.vrm");
const vrm = gltf.userData.vrm;
scene.add(vrm.scene);
// every bone where it rests, before she is posed: her swing bones' deforms are measured from here
vrm.scene.updateMatrixWorld(true);
const restWorld = new Map();
vrm.scene.traverse((o) => o.isBone && restWorld.set(o.name, o.matrixWorld.clone()));

const textures = new THREE.TextureLoader();
const tex = (name) => {
  const t = textures.load(MODEL + "tex/" + name);
  t.colorSpace = THREE.SRGBColorSpace;
  t.flipY = false; // glTF UVs
  return t;
};

function shift(cut) {
  // Blender is lit where A + B * max(N.L, 0) passes the cut. Below A that is everywhere, even in shadow.
  return cut < A ? 2 : -(cut - A) / B;
}

function toon(entry, lit, shade) {
  return new MToonMaterial({
    map: tex(lit),
    shadeMultiplyTexture: tex(shade),
    shadeColorFactor: new THREE.Color(1, 1, 1),
    shadingShiftFactor: shift(entry.cut),
    shadingToonyFactor: 1 - Math.max(entry.soft, 0.005) / B,
    giEqualizationFactor: 0,
    side: THREE.FrontSide,
  });
}

// A glow sphere: its colour, opaque in the middle and fading to the edge as |N.V| squared (accents.emission with soft=True).
function halo(name, entry) {
  return new THREE.ShaderMaterial({
    name,
    uniforms: {
      colour: { value: new THREE.Color().setRGB(...entry.colour) },
      alpha: { value: entry.alpha },
    },
    vertexShader:
      "varying vec3 vN; varying vec3 vV; void main() { vec4 p = modelViewMatrix * vec4(position, 1.0);" +
      " vN = normalMatrix * normal; vV = isOrthographic ? vec3(0.0, 0.0, 1.0) : -p.xyz; gl_Position = projectionMatrix * p; }",
    fragmentShader:
      "uniform vec3 colour; uniform float alpha; varying vec3 vN; varying vec3 vV;" +
      "void main() { float f = abs(dot(normalize(vN), normalize(vV))); gl_FragColor = vec4(colour, f * f * alpha);\n#include <colorspace_fragment>\n}",
    transparent: true,
    depthWrite: false,
  });
}

function material(old) {
  const entry = look[old.name];
  if (!entry || HIDDEN.includes(old.name)) return null;
  if (entry.kind === "toon") {
    const front = toon(entry, entry.lit, entry.shade);
    front.name = old.name;
    if (!entry.lining_lit) return front;
    // The lining is the same cloth seen from inside: a second, back-face-only copy.
    const back = toon(entry, entry.lining_lit, entry.lining_shade);
    back.side = THREE.BackSide;
    back.name = old.name + "_lining";
    return [front, back];
  }
  if (entry.halo) return halo(old.name, entry);
  const m = new THREE.MeshBasicMaterial({ name: old.name });
  if (entry.kind === "texture") m.map = tex(entry.lit);
  else m.color.setRGB(...entry.colour);
  m.transparent = entry.blend;
  m.depthWrite = !entry.blend;
  if (old.name.includes("FaceMouth")) {
    // Her mouth's inside, teeth and tongue are one mesh: blended, they draw in no set order and her teeth vanish behind
    // the back of her mouth. Cut out at its edge and depth-sorted, each part covers what is behind it.
    m.transparent = false;
    m.depthWrite = true;
    m.alphaTest = 0.5;
  }
  m.side = entry.double_sided ? THREE.DoubleSide : THREE.FrontSide;
  if (entry.alpha !== undefined) m.opacity = entry.alpha;
  if (old.name.startsWith("outline_")) {
    // The outline shell lies almost on the cloth where her outline weight is near zero (collar, sleeve against her side):
    // pushed back in depth, the cloth wins those ties instead of black flickering through.
    m.polygonOffset = true;
    m.polygonOffsetFactor = 1;
    m.polygonOffsetUnits = 4;
  }
  return m;
}

const meshes = [];
const found = [];
vrm.scene.traverse((o) => o.isMesh && found.push(o)); // collected first: the loop below adds lining twins to the scene
for (const o of found) {
  o.frustumCulled = false;
  const made = material(o.material);
  if (made === null) {
    o.visible = false;
    continue;
  }
  if (Array.isArray(made)) {
    // Draw the lining with a twin of the mesh that shares its skeleton and morphs.
    const twin = o.clone();
    twin.material = made[1];
    o.parent.add(twin);
    o.material = made[0];
    twin.castShadow = false;
    twin.receiveShadow = look[o.material.name]?.cut >= A;
    meshes.push(twin);
  } else {
    o.material = made;
  }
  const entry = look[o.material.name] || {};
  o.renderOrder = LAYERS[o.material.name] ?? 0;
  o.castShadow = entry.kind === "toon";
  o.receiveShadow = entry.kind === "toon" && entry.cut >= A;
  meshes.push(o);
}

if (reel) reelMaterials(meshes, shift);

// Every object's name and its ancestors' names, so pose.json's Blender object names find their meshes.
const names = (o) => {
  const out = [];
  for (let p = o; p; p = p.parent) out.push(p.name);
  return out;
};

function setMorphs(table) {
  vrm.scene.traverse((o) => {
    if (!o.morphTargetDictionary) return;
    for (const n of names(o)) {
      const keys = table[n];
      if (!keys) continue;
      for (const [key, value] of Object.entries(keys)) {
        const i = o.morphTargetDictionary[key];
        if (i !== undefined) o.morphTargetInfluences[i] = value;
      }
    }
  });
}

// Her arms-down pose: Blender's per-bone turns, already in normalised humanoid space.
const humanOf = {};
for (const [human, bone] of Object.entries(vrm.humanoid.humanBones))
  humanOf[bone.node.name] = human;
const missing = [];
const posed = params.get("pose") !== "none"; // ?pose=none leaves her in her T-pose rest
for (const [bone, q] of posed ? Object.entries(pose.arms_down.bones) : []) {
  const human = humanOf[bone];
  if (!human) {
    missing.push(bone);
    continue;
  }
  vrm.humanoid.getNormalizedBoneNode(human).quaternion.set(...q);
}
vrm.update(0);
// Bone moves: a world-space offset, put into the raw bone's parent frame.
for (const [bone, d] of posed ? Object.entries(pose.arms_down.moves || {}) : []) {
  const raw = vrm.humanoid.getRawBoneNode(humanOf[bone]);
  if (!raw) continue;
  const q = raw.parent.getWorldQuaternion(new THREE.Quaternion()).invert();
  raw.position.add(new THREE.Vector3(...d).applyQuaternion(q));
}
vrm.scene.updateMatrixWorld(true);
if (posed) setMorphs(pose.arms_down.morphs);

// Her brows over her fringe, as brow_over.py does: a mask pass of only the brows, unhidden by anything in SEE_THROUGH, laid over the picture.
// sampled by screen place, so as large as the drawing buffer
const maskTarget = new THREE.WebGLRenderTarget(
  view.w * renderer.getPixelRatio(),
  view.h * renderer.getPixelRatio(),
);
const black = new THREE.MeshBasicMaterial({ color: 0x000000 });
const browMat = new THREE.MeshBasicMaterial({ transparent: true });
const overlay = new THREE.ShaderMaterial({
  uniforms: {
    mask: { value: maskTarget.texture },
    colour: { value: BROW_COLOUR },
    strength: { value: BROW_STRENGTH },
  },
  vertexShader:
    "varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
  fragmentShader:
    "uniform sampler2D mask; uniform vec3 colour; uniform float strength; varying vec2 vUv;" +
    "void main() { float a = texture2D(mask, vUv).r * strength; gl_FragColor = vec4(colour, a);\n#include <colorspace_fragment>\n}",
  transparent: true,
  depthTest: false,
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), overlay);
const quadScene = new THREE.Scene();
quadScene.add(quad);
const quadCamera = new THREE.Camera();

function browPass() {
  const saved = [];
  for (const o of meshes) {
    saved.push([o, o.material, o.visible]);
    if (names(o).some((n) => SEE_THROUGH.includes(n))) o.visible = false;
    else if (o.material.name === BROW) {
      browMat.map = o.material.map;
      browMat.color.set(0xffffff);
      o.material = browMat;
    } else o.material = black;
  }
  const bg = scene.background;
  scene.background = new THREE.Color(0x000000);
  renderer.setRenderTarget(maskTarget);
  renderer.render(scene, camera);
  renderer.setRenderTarget(null);
  scene.background = bg;
  for (const [o, m, v] of saved) {
    o.material = m;
    o.visible = v;
  }
}

const post = reel
  ? composer(
      renderer,
      scene,
      camera,
      view.w,
      view.h,
      maskTarget.texture,
      BROW_COLOUR,
      BROW_STRENGTH,
    )
  : null;

window.draw = () => {
  browPass();
  if (post) return post.render();
  renderer.autoClear = true;
  renderer.render(scene, camera);
  renderer.autoClear = false;
  renderer.render(quadScene, quadCamera);
  renderer.autoClear = true;
};

// Her face. ?expr=name:weight,... sets VRM expressions directly, for checking them. Otherwise the alive layer
// (face.js) runs it: ?emotion=<name>[:<intensity>] (default neutral) and ?face=<named face> for a still;
// window.step(dt) moves her on a frame; window.emotion(name, intensity), window.react(sound, seconds),
// window.accent(face, seconds) and window.speak(on) change what she does. Her symbols show with the faces that name
// them, and a face's iris brightness dims her iris, as Kyndred's player shows symbol meshes per face.
const SYMBOLS = new Set(faceData.symbols); // every symbol mesh: one no face names yet stays hidden too
const DRIVEN = [
  faceData.blink,
  ...faceData.vowels,
  ...Object.values(faceData.faces).flatMap((f) => [f.upper, f.mouth]),
];
function showFace(weights) {
  for (const n of DRIVEN) vrm.expressionManager.setValue(n, weights[n] ?? 0);
  vrm.expressionManager.update();
  const on = Object.values(faceData.faces).filter((f) => (weights[f.upper] ?? 0) > 0.5);
  const symbols = new Set(on.flatMap((f) => f.symbols));
  const iris = on.at(-1)?.iris ?? 1;
  for (const o of meshes) {
    const symbol = names(o).find((n) => SYMBOLS.has(n));
    if (symbol) o.visible = symbols.has(symbol);
    if (o.material.name.includes("EyeIris") && o.material.color) o.material.color.setScalar(iris);
  }
}
const alive = createFace({
  config: faceConfig,
  faces: faceData.faces,
  random: seeded(+(params.get("seed") || 1)),
});
const asked = (params.get("expr") || "").split(",").filter(Boolean);
if (asked.length) {
  showFace(Object.fromEntries(asked.map((p) => [p.split(":")[0], +(p.split(":")[1] ?? 1)])));
} else {
  const [name, amount] = (params.get("emotion") || "neutral").split(":");
  alive.setEmotion(name, amount === undefined ? 1 : +amount);
  if (params.get("face")) alive.accent(params.get("face"), 1e9); // a still holds its face for good
  showFace(alive.step(1).weights); // one long step: the face has fully faded in
}
window.emotion = (name, intensity) => alive.setEmotion(name, intensity);
window.react = (sound, seconds) => alive.react(sound, seconds);
window.accent = (face, seconds) => alive.accent(face, seconds);
window.speak = (on) => alive.setSpeaking(on);
window.step = (dt) => {
  const { weights, gaze } = alive.step(dt);
  // her lookAt is expression-driven (lookLeft... on her Gaze keys); it sets them before showFace applies every expression
  vrm.lookAt.yaw = gaze.yaw;
  vrm.lookAt.pitch = gaze.pitch;
  vrm.lookAt.update(dt);
  showFace(weights);
  window.draw();
};

// Debugging: ?hide=a,b hides every mesh whose material name contains one of those words.
for (const word of (params.get("hide") || "").split(",").filter(Boolean))
  for (const o of meshes) if (o.material.name.includes(word)) o.visible = false;

// Textures load asynchronously: wait for them before the first picture.
await new Promise((resolve) => {
  if (THREE.DefaultLoadingManager.itemsLoaded >= THREE.DefaultLoadingManager.itemsTotal) resolve();
  THREE.DefaultLoadingManager.onLoad = resolve;
});
window.draw();
const handCheck = {};
for (const h of ["leftUpperArm", "leftLowerArm", "leftHand", "rightHand"]) {
  const p = vrm.humanoid.getRawBoneNode(h).getWorldPosition(new THREE.Vector3());
  handCheck[h] = [p.x, p.y, p.z].map((v) => +v.toFixed(4));
}
window.report = {
  handCheck,
  missingBones: missing,
  meshes: meshes.length,
  morphs: meshes
    .filter((o) => o.morphTargetDictionary && o.morphTargetInfluences.some((v) => v > 0))
    .map(
      (o) =>
        names(o).slice(0, 2).join("<") + ":" + o.morphTargetInfluences.filter((v) => v > 0).length,
    ),
};
window.ready = true;

// ---- Live. She wanders (wander.js) with her body moving live (body.js): every frame her body's bones, hips and place go
// on her rig, her face runs as above, and her hair and bust swing live (springs.js). A click on the floor walks her there;
// arrows walk her while held, L looks up, S sits her or stands her up, Space stops her; on the desktop a drag on her
// picks her up and carries her. ?stats shows her frame time; window.report.live holds it, with
// the most each kind of swing bone has swung from where its parent carries it, beside the cone it is held in.
if (live) {
  const bodyConfig = await (await fetch("body.config.json")).json();
  const rig = (await (await fetch("body.fixture.json")).json()).rig;
  const wanderConfig = await (await fetch("wander.config.json")).json();
  const springsConfig = await (await fetch("springs.config.json")).json();
  const springRig = await (await fetch("springs.fixture.json")).json();
  const desktopConfig = desktop ? await (await fetch("desktop.config.json")).json() : null;
  // her standing height, arms down, from her drawn meshes: what desktop.tall of the screen is measured against
  const herHeight = new THREE.Box3().setFromObject(vrm.scene, true).max.y;
  window.report.herHeight = herHeight;
  let screenHeight = +(params.get("screenH") || screen.height);
  let floorY = params.has("floorY") ? +params.get("floorY") : undefined;
  const bounds = [0, 0];
  const fit = () => {
    if (desktop) {
      const s = desktopStage({
        screenHeight,
        width: view.w,
        height: view.h,
        floorY,
        tall: desktopConfig.tall,
        herHeight,
        edge: desktopConfig.edge,
      });
      Object.assign(view, { height: s.height, centre: s.centre });
      [bounds[0], bounds[1]] = s.bounds;
      frame();
      return;
    }
    const half = ((view.height / 2) * view.w) / view.h;
    bounds[0] = -half + wanderConfig.edge;
    bounds[1] = half - wanderConfig.edge;
  };
  fit();
  addEventListener("resize", () => {
    Object.assign(view, { w: innerWidth, h: innerHeight });
    renderer.setSize(view.w, view.h);
    maskTarget.setSize(view.w * renderer.getPixelRatio(), view.h * renderer.getPixelRatio());
    frame();
    fit();
  });
  const body = createBody({ rig, config: bodyConfig, bounds });
  const wander = createWander({
    body,
    config: wanderConfig,
    random: seeded(+(params.get("seed") || Date.now() % 1e9)),
    bounds,
  });
  window.desktop?.onScreen((s) => ((screenHeight = s.screenHeight), (floorY = s.floorY), fit()));
  renderer.domElement.addEventListener("pointerdown", (e) => {
    if (desktop) return; // on the desktop a click on her gives her the keys; it doesn't walk her
    // Live views are orthographic (no fov): straight across the screen is straight along her floor.
    const ndc = new THREE.Vector3((e.clientX / view.w) * 2 - 1, 0, 0);
    wander.click(ndc.unproject(camera).x);
  });
  addEventListener("keydown", (e) => e.repeat || wander.key(e.key, true));
  addEventListener("keyup", (e) => wander.key(e.key, false));
  addEventListener("blur", () => wander.release());

  const hips = vrm.humanoid.getNormalizedBoneNode("hips");
  const hipsRest = hips.position.clone();
  const toSun = sun.position.clone();

  // Her swing bones, solved in her Blender axes and in a space that follows her place on the floor but not her facing: her
  // Blender springs were set as she walked on the spot, so her steps, bob and turns swing them and her travel doesn't.
  const swinging = createSprings({ rig: springRig, config: springsConfig });
  const blenderToGltf = new THREE.Matrix4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1);
  const gltfToBlender = blenderToGltf.clone().invert();
  const node = (name) => vrm.scene.getObjectByName(name);
  const parentNames = [...new Set(springRig.chains.map((c) => c.parent))];
  const swingNodes = springRig.chains.flatMap((c) => c.bones.map((b) => node(b.name)));
  const kindOf = {};
  for (const c of springRig.chains) for (const b of c.bones) kindOf[b.name] = c.kind;
  const travel = new THREE.Matrix4();
  // a bone's deform in the springs' space: from where it rests to where it is now, less her travel
  const deformOf = (o) =>
    gltfToBlender
      .clone()
      .multiply(travel.clone().invert())
      .multiply(o.matrixWorld)
      .multiply(restWorld.get(o.name).clone().invert())
      .multiply(blenderToGltf);
  function swing(dt, yaw) {
    vrm.scene.updateMatrixWorld(true);
    const parents = {};
    for (const name of parentNames) parents[name] = deformOf(node(name));
    const facing = new THREE.Matrix4().makeRotationZ(yaw); // her turn about Blender's up
    const { bones, swing: swung } = swinging.advance(dt, parents, facing);
    const toParent = new THREE.Matrix4();
    for (const o of swingNodes) {
      // the deform back into the scene, then the bone's own turn under its parent
      const world = travel
        .clone()
        .multiply(blenderToGltf)
        .multiply(bones[o.name])
        .multiply(gltfToBlender)
        .multiply(restWorld.get(o.name));
      toParent.copy(o.parent.matrixWorld).invert().multiply(world);
      o.quaternion.setFromRotationMatrix(toParent.extractRotation(toParent));
      o.updateMatrixWorld(true);
    }
    for (const name in swung) {
      const kind = kindOf[name];
      report.cones[kind] = Math.max(report.cones[kind] ?? 0, THREE.MathUtils.radToDeg(swung[name]));
    }
  }

  const stats = params.has("stats")
    ? document.body.appendChild(document.createElement("pre"))
    : null;
  if (stats)
    Object.assign(stats.style, {
      position: "fixed",
      left: "8px",
      top: "4px",
      margin: 0,
      font: "12px monospace",
      color: "#333",
    });
  const report = (window.report.live = { fps: 0, frameMs: 0, cones: {} });

  // On the desktop the window lets clicks through except where she is drawn: the pixel under the pointer, read from
  // the frame just drawn, counts as her when its alpha passes desktop.hitAlpha. A plain read makes the page wait for the
  // GPU to finish the frame, which stalled frames by 25 to 50 ms, so the live check reads without waiting: the pixel is
  // copied into a GPU buffer behind a fence and collected on a later frame, once the fence has passed (WebGL 2's
  // non-blocking readback). It is asked for as the pointer moves and every desktop.hitEvery seconds, since she may
  // walk under a still pointer or away from it. window.hitAt reads at once, for the desktop check only.
  const context = renderer.getContext(); // `gl` is taken: the Blender-to-three axes
  const pixel = new Uint8Array(4);
  const bufferPixel = (x, y) => {
    const r = renderer.getPixelRatio();
    return [Math.floor(x * r), Math.floor((view.h - y) * r) - 1];
  };
  window.hitAt = (x, y) => {
    context.readPixels(...bufferPixel(x, y), 1, 1, context.RGBA, context.UNSIGNED_BYTE, pixel);
    return pixel[3] > (desktopConfig?.hitAlpha ?? 0);
  };
  window.herScreenPoint = () => {
    const p = hips.getWorldPosition(new THREE.Vector3()).project(camera);
    return [((p.x + 1) / 2) * view.w, ((1 - p.y) / 2) * view.h];
  };
  let pack;
  let fence = null;
  const makePack = () => {
    pack = context.createBuffer();
    context.bindBuffer(context.PIXEL_PACK_BUFFER, pack);
    context.bufferData(context.PIXEL_PACK_BUFFER, 4, context.STREAM_READ);
    context.bindBuffer(context.PIXEL_PACK_BUFFER, null);
  };
  makePack();
  let pointer = null;
  let moved = false;
  let over = false;
  let sinceHit = 0;
  let press = null; // a press on her: where it began, and whether it has become a drag
  const show = (now) => {
    now ||= press !== null; // she keeps the pointer while pressed or held, wherever it goes
    window.report.overHer = now;
    if (now === over) return;
    over = now;
    window.desktop?.overHer(now);
  };
  // after a frame is drawn: collect a read that has finished, then ask for a new one if it is due
  const hitCheck = (dt) => {
    if (fence && context.clientWaitSync(fence, 0, 0) !== context.TIMEOUT_EXPIRED) {
      context.deleteSync(fence);
      fence = null;
      context.bindBuffer(context.PIXEL_PACK_BUFFER, pack);
      context.getBufferSubData(context.PIXEL_PACK_BUFFER, 0, pixel);
      context.bindBuffer(context.PIXEL_PACK_BUFFER, null);
      show(pointer !== null && pixel[3] > desktopConfig.hitAlpha);
    }
    sinceHit += dt;
    if (fence || pointer === null || !(moved || sinceHit >= desktopConfig.hitEvery)) return;
    moved = false;
    sinceHit = 0;
    context.bindBuffer(context.PIXEL_PACK_BUFFER, pack);
    context.readPixels(...bufferPixel(...pointer), 1, 1, context.RGBA, context.UNSIGNED_BYTE, 0);
    context.bindBuffer(context.PIXEL_PACK_BUFFER, null);
    fence = context.fenceSync(context.SYNC_GPU_COMMANDS_COMPLETE, 0);
    context.flush();
  };
  // A GPU reset loses the read's buffer and fence: until her context comes back the pointer is off her (clicks pass
  // through), then a new buffer is made and reading starts afresh.
  renderer.domElement.addEventListener("webglcontextlost", () => ((fence = null), show(false)));
  renderer.domElement.addEventListener("webglcontextrestored", () => ((moved = true), makePack()));
  // A press on her that moves past desktop.dragStart pixels picks her up there and carries her; less is a click (her
  // window takes the keys). The press captures the pointer, so a drag faster than her hit test keeps her.
  const canvas = renderer.domElement;
  const toStage = (x, y) => {
    const p = new THREE.Vector3((x / view.w) * 2 - 1, 1 - (y / view.h) * 2, 0).unproject(camera);
    return [p.x, p.y]; // orthographic: x along her floor, y up from it
  };
  if (desktop) {
    addEventListener("pointermove", (e) => {
      pointer = [e.clientX, e.clientY];
      moved = true;
      if (!press) return;
      if (
        !press.dragging &&
        Math.hypot(e.clientX - press.x, e.clientY - press.y) > desktopConfig.dragStart
      ) {
        press.dragging = true;
        wander.grab(...toStage(press.x, press.y));
      }
      if (press.dragging) wander.drag(...toStage(e.clientX, e.clientY));
    });
    document.addEventListener("pointerleave", () => ((pointer = null), show(false)));
    canvas.addEventListener("pointerdown", (e) => {
      if (!over || e.button !== 0 || !e.isPrimary) return;
      press = { x: e.clientX, y: e.clientY, id: e.pointerId, dragging: false };
      canvas.setPointerCapture(e.pointerId);
    });
    const letGo = (e) => {
      if (!press) return;
      if (press.dragging) wander.drop();
      press = null;
      if (canvas.hasPointerCapture(e.pointerId)) canvas.releasePointerCapture(e.pointerId);
      show(false); // clicks pass through again until the hit test finds the pointer still on her
      moved = true;
    };
    canvas.addEventListener("pointerup", letGo);
    canvas.addEventListener("pointercancel", letGo);
    // a press whose release never comes (the pointer taken by a system dialog, the window switched away from) lets her
    // go, or her whole-screen window would keep every click
    canvas.addEventListener("lostpointercapture", letGo);
    addEventListener("blur", () => press && letGo({ pointerId: press.id }));
  }

  // Held, she looks surprised, and for a moment after she lands; sitting, her parka's seat shape takes the edge.
  const [restFace, restAmount] = (params.get("emotion") || "neutral").split(":");
  let wasHeld = null;
  let surprise = 0;
  const seatShapes = [];
  vrm.scene.traverse((o) => {
    const i = o.morphTargetDictionary?.sit_seat;
    if (i !== undefined) seatShapes.push([o, i]);
  });
  const react = (f, dt) => {
    if (f.held && !wasHeld) {
      alive.setEmotion("surprised", desktopConfig?.held.face ?? 1);
      surprise = 0; // picked up again before her surprise had passed
    }
    if (!f.held && wasHeld) surprise = desktopConfig?.held.faceFor ?? 0;
    if (surprise > 0 && (surprise -= dt) <= 0)
      alive.setEmotion(restFace, restAmount === undefined ? 1 : +restAmount);
    wasHeld = f.held;
    for (const [o, i] of seatShapes) o.morphTargetInfluences[i] = f.seat;
  };

  let last = performance.now();
  let first = true;
  let window1 = { frames: 0, ms: 0, from: last };

  function tick(now) {
    const dt = Math.min((now - last) / 1000, bodyConfig.live.maxDt);
    last = now;
    const f = wander.step(first ? 0 : dt);
    react(f, dt);
    Object.assign(report, { root: f.root, seat: f.seat, held: f.held }); // for the desktop check
    for (const [bone, q] of Object.entries(f.bones))
      if (humanOf[bone]) vrm.humanoid.getNormalizedBoneNode(humanOf[bone]).quaternion.set(...q);
    hips.position.copy(hipsRest).add(new THREE.Vector3(...f.hips));
    vrm.scene.position.set(f.root.x, f.root.y, f.root.z);
    // her facing about her up, then her swing in the screen's plane (held, she swings about her chest: body.js places
    // her root for it)
    vrm.scene.rotation.set(
      0,
      THREE.MathUtils.degToRad(f.root.yaw),
      THREE.MathUtils.degToRad(f.root.roll),
      "ZYX",
    );
    travel.makeTranslation(vrm.scene.position.x, vrm.scene.position.y, vrm.scene.position.z);
    const { weights, gaze } = alive.step(dt);
    vrm.lookAt.yaw = gaze.yaw;
    vrm.lookAt.pitch = gaze.pitch;
    showFace(weights);
    vrm.update(first ? 0 : dt); // her humanoid, look and expressions
    swing(first ? 0 : dt, vrm.scene.rotation.y); // her first step hangs her swing bones from where she starts
    first = false;
    sun.target.position.copy(vrm.scene.position);
    sun.position.copy(vrm.scene.position).add(toSun);
    window.draw();
    if (desktop) hitCheck(dt);

    window1.frames++;
    window1.ms += performance.now() - now;
    if (now - window1.from > 1000) {
      report.fps = (window1.frames * 1000) / (now - window1.from);
      report.frameMs = window1.ms / window1.frames;
      const cones = springsConfig.kinds;
      if (stats)
        stats.textContent =
          `${report.fps.toFixed(0)} fps, ${report.frameMs.toFixed(1)} ms a frame, ${view.w}x${view.h}\n` +
          `most swing: ` +
          Object.entries(report.cones)
            .map(([k, d]) => `${k} ${d.toFixed(1)} of ${cones[k].cone} deg`)
            .join(", ");
      window1 = { frames: 0, ms: 0, from: now };
    }
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}
