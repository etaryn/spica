// The reel presentation, as Kyndred's 3D characters are shown: a blurred night room behind her, a soft key light that
// shades her skin and lets her hair shadow her face, a cool rim, bloom and a light vignette. Her colours are unchanged;
// skin gets a shadow tone (her Blender cut never shades it, so its shadow colour equals its lit colour).
// Her hair shades in its own baked material (hair.py).
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

export const REEL = {
  // Key light from in front, up and to her right (glTF axes, toward the light).
  key: new THREE.Vector3(-0.35, 0.55, 0.76).normalize(),
  // Per material: the cut in Blender's units (lit where A + B * N.L passes it; hers, 0.38 to 0.40, are below A = 0.67 so
  // skin and hair never shade) and the shadow tone multiplied onto the lit colour (sRGB).
  shading: {
    "skin.001": { cut: 0.86, tone: [0.97, 0.86, 0.86] },
    // Her face never shades from the light (its normals are a sculpt's, not drawn: shading crosses the cheek and nose in
    // patches); only her hair's shadow falls on it, as on drawn anime faces.
    face_skin: { cut: 0.3, tone: [0.97, 0.86, 0.86] },
  },
  // Her draped cloth's normals are lumpy, which shades as blotches: average them over this many rings of neighbours.
  smooth: { hoodie: 12 },
  rim: { colour: [0.42, 0.55, 0.95], strength: 0.3, power: 5.0, lift: 0.0 },
  bloom: { strength: 0.3, radius: 0.5, threshold: 0.97 },
  // The key light, a fraction of the strength that shows her lit colours exactly, a little warm.
  keyColour: [0.93, 0.9, 0.87],
  vignette: 0.32,
};

// A stand-in for a painted room, blurred: a cool window to the left, a warm lamp to the right, out-of-focus lights.
export function backdrop(w, h) {
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  const g = c.getContext("2d");
  const sky = g.createLinearGradient(0, 0, 0, h);
  sky.addColorStop(0, "#0b1228");
  sky.addColorStop(0.55, "#1a1838");
  sky.addColorStop(1, "#2a1c2a");
  g.fillStyle = sky;
  g.fillRect(0, 0, w, h);
  const glow = (x, y, r, colour) => {
    const q = g.createRadialGradient(x, y, 0, x, y, r);
    q.addColorStop(0, colour);
    q.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = q;
    g.fillRect(0, 0, w, h);
  };
  glow(w * 0.05, h * 0.35, w * 0.75, "rgba(70,120,220,0.55)"); // window
  glow(w * 1.0, h * 0.62, w * 0.7, "rgba(255,150,70,0.55)"); // lamp
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
  g.filter = `blur(${Math.round(w / 180)}px)`;
  for (let i = 0; i < 46; i++) {
    const x = rnd() * w;
    const y = rnd() * h * 0.75;
    const r = w * (0.012 + rnd() * 0.03);
    const warm = rnd() < 0.55;
    const a = 0.25 + rnd() * 0.45;
    g.fillStyle = warm
      ? `rgba(255,${170 + rnd() * 50},${90 + rnd() * 60},${a})`
      : `rgba(${120 + rnd() * 60},${200 + rnd() * 40},255,${a})`;
    g.beginPath();
    g.arc(x, y, r, 0, Math.PI * 2);
    g.fill();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// Averages a mesh's normals with its neighbours' (welded by position, so UV seams stay smooth), passes times.
function smoothNormals(geometry, passes) {
  const pos = geometry.attributes.position;
  const nor = geometry.attributes.normal;
  const key = new Map();
  const weld = new Int32Array(pos.count);
  for (let i = 0; i < pos.count; i++) {
    const k = `${pos.getX(i).toFixed(5)},${pos.getY(i).toFixed(5)},${pos.getZ(i).toFixed(5)}`;
    if (!key.has(k)) key.set(k, key.size);
    weld[i] = key.get(k);
  }
  const n = key.size;
  const nbrs = Array.from({ length: n }, () => new Set());
  const idx = geometry.index.array;
  for (let t = 0; t < idx.length; t += 3) {
    const [a, b, c] = [weld[idx[t]], weld[idx[t + 1]], weld[idx[t + 2]]];
    nbrs[a].add(b).add(c);
    nbrs[b].add(a).add(c);
    nbrs[c].add(a).add(b);
  }
  let cur = new Float32Array(n * 3);
  for (let i = 0; i < pos.count; i++)
    for (let j = 0; j < 3; j++) cur[weld[i] * 3 + j] = nor.array[i * 3 + j];
  for (let p = 0; p < passes; p++) {
    const next = new Float32Array(n * 3);
    for (let v = 0; v < n; v++) {
      let x = cur[v * 3],
        y = cur[v * 3 + 1],
        z = cur[v * 3 + 2];
      for (const u of nbrs[v]) {
        x += cur[u * 3];
        y += cur[u * 3 + 1];
        z += cur[u * 3 + 2];
      }
      const l = Math.hypot(x, y, z) || 1;
      next[v * 3] = x / l;
      next[v * 3 + 1] = y / l;
      next[v * 3 + 2] = z / l;
    }
    cur = next;
  }
  for (let i = 0; i < pos.count; i++)
    for (let j = 0; j < 3; j++) nor.array[i * 3 + j] = cur[weld[i] * 3 + j];
  nor.needsUpdate = true;
}

// Rim, shadow tones and smoothed cloth on her toon materials. shift() is the player's Blender cut to MToon shift.
export function reelMaterials(meshes, shift) {
  const { colour, strength, power, lift } = REEL.rim;
  const smoothed = new Set();
  for (const o of meshes) {
    const m = o.material;
    if (!m.isMToonMaterial) continue;
    m.parametricRimColorFactor = new THREE.Color(...colour).multiplyScalar(strength);
    m.parametricRimFresnelPowerFactor = power;
    m.parametricRimLiftFactor = lift;
    const base = m.name.replace(/_lining$/, "");
    const s = REEL.shading[base];
    if (s) {
      m.shadingShiftFactor = shift(s.cut);
      m.shadeColorFactor = new THREE.Color().setRGB(...s.tone, THREE.SRGBColorSpace);
      o.receiveShadow = true;
    }
    if (REEL.smooth[base] && !smoothed.has(o.geometry)) {
      smoothNormals(o.geometry, REEL.smooth[base]);
      smoothed.add(o.geometry);
    }
  }
}

// Brows over the fringe as a pass: the brow mask laid over the picture in the brow colour.
const BrowShader = {
  uniforms: {
    tDiffuse: { value: null },
    mask: { value: null },
    colour: { value: new THREE.Color() },
    strength: { value: 0 },
  },
  vertexShader:
    "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader:
    "uniform sampler2D tDiffuse; uniform sampler2D mask; uniform vec3 colour; uniform float strength; varying vec2 vUv;" +
    "void main() { vec4 c = texture2D(tDiffuse, vUv); float a = texture2D(mask, vUv).r * strength; gl_FragColor = vec4(mix(c.rgb, colour, a), c.a); }",
};

const VignetteShader = {
  uniforms: { tDiffuse: { value: null }, amount: { value: 0 } },
  vertexShader:
    "varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader:
    "uniform sampler2D tDiffuse; uniform float amount; varying vec2 vUv;" +
    "void main() { vec4 c = texture2D(tDiffuse, vUv); vec2 d = (vUv - 0.5) * vec2(1.0, 1.25);" +
    " c.rgb *= 1.0 - amount * smoothstep(0.25, 0.75, length(d)); gl_FragColor = c; }",
};

export function composer(renderer, scene, camera, w, h, maskTexture, browColour, browStrength) {
  const target = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4 });
  const c = new EffectComposer(renderer, target);
  c.addPass(new RenderPass(scene, camera));
  const brow = new ShaderPass(BrowShader);
  brow.uniforms.mask.value = maskTexture;
  brow.uniforms.colour.value = browColour;
  brow.uniforms.strength.value = browStrength;
  c.addPass(brow);
  const { strength, radius, threshold } = REEL.bloom;
  c.addPass(new UnrealBloomPass(new THREE.Vector2(w, h), strength, radius, threshold));
  const v = new ShaderPass(VignetteShader);
  v.uniforms.amount.value = REEL.vignette;
  c.addPass(v);
  c.addPass(new OutputPass());
  return c;
}
