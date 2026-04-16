import * as THREE from "three";
import { Box3, Vector3 } from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import "./style.css";
import { firstPacket, loadJson, resolveRelative, toFetchUrl } from "./packet.js";

const viewport = document.querySelector("#viewport");
const statusEl = document.querySelector("#status");
const metadataEl = document.querySelector("#metadata");

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(viewport.clientWidth, viewport.clientHeight);
renderer.setClearColor(0x111111, 1);
viewport.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, viewport.clientWidth / viewport.clientHeight, 0.01, 1000);
camera.position.set(2.8, 1.8, 3.2);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;

const light = new THREE.HemisphereLight(0xffffff, 0x444444, 2.8);
scene.add(light);
const grid = new THREE.GridHelper(4, 16, 0x4b6f62, 0x303030);
scene.add(grid);
const axes = new THREE.AxesHelper(1.4);
scene.add(axes);

const overlays = {
  box: new THREE.Group(),
  planes: new THREE.Group(),
  arrows: new THREE.Group(),
};
scene.add(overlays.box, overlays.planes, overlays.arrows);

let model = null;
let originalMaterials = [];
let paintedMaterials = [];
let analysis = null;
let axisSigns = { up: 1, right: 1, front: 1 };

function setStatus(text) {
  statusEl.textContent = text;
}

function setMetadata(entries) {
  metadataEl.innerHTML = "";
  for (const [label, value] of entries) {
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = String(value ?? "");
    metadataEl.append(dt, dd);
  }
}

function clearGroup(group) {
  while (group.children.length) group.remove(group.children[0]);
}

function fitCamera(object) {
  const box = new Box3().setFromObject(object);
  const size = box.getSize(new Vector3());
  const center = box.getCenter(new Vector3());
  const maxSize = Math.max(size.x, size.y, size.z, 1);
  camera.position.copy(center).add(new Vector3(maxSize * 1.2, maxSize * 0.8, maxSize * 1.4));
  camera.near = Math.max(maxSize / 1000, 0.001);
  camera.far = maxSize * 20;
  camera.updateProjectionMatrix();
  controls.target.copy(center);
  controls.update();
}

function addBounds(object) {
  clearGroup(overlays.box);
  const helper = new THREE.BoxHelper(object, 0xffffff);
  overlays.box.add(helper);
}

function addAnalysisOverlays(payload, object) {
  clearGroup(overlays.planes);
  clearGroup(overlays.arrows);
  const box = new Box3().setFromObject(object);
  const size = box.getSize(new Vector3());
  const center = box.getCenter(new Vector3());
  const scale = Math.max(size.x, size.y, size.z, 1);
  const axesMap = {
    up: new Vector3(0, axisSigns.up, 0),
    right: new Vector3(axisSigns.right, 0, 0),
    front: new Vector3(0, 0, axisSigns.front),
  };
  const colors = { up: 0xff4040, right: 0x35d07f, front: 0xffc247 };
  for (const [name, direction] of Object.entries(axesMap)) {
    const arrow = new THREE.ArrowHelper(direction, center, scale * 0.62, colors[name], scale * 0.12, scale * 0.06);
    overlays.arrows.add(arrow);
  }
  const planeSpecs = [
    { normal: [0, 1, 0], size: [size.x, size.z], rotation: [-Math.PI / 2, 0, 0], color: 0xff4040 },
    { normal: [1, 0, 0], size: [size.z, size.y], rotation: [0, Math.PI / 2, 0], color: 0x35d07f },
    { normal: [0, 0, 1], size: [size.x, size.y], rotation: [0, 0, 0], color: 0xffc247 },
  ];
  for (const spec of planeSpecs) {
    const geometry = new THREE.PlaneGeometry(Math.max(spec.size[0], 0.001), Math.max(spec.size[1], 0.001));
    const material = new THREE.MeshBasicMaterial({ color: spec.color, transparent: true, opacity: 0.16, side: THREE.DoubleSide });
    const plane = new THREE.Mesh(geometry, material);
    plane.position.copy(center);
    plane.rotation.set(...spec.rotation);
    overlays.planes.add(plane);
  }
  analysis = payload;
}

async function loadModel(preferredUrl, fallbackUrl) {
  const loader = new GLTFLoader();
  try {
    return await loader.loadAsync(preferredUrl);
  } catch (error) {
    if (!fallbackUrl || fallbackUrl === preferredUrl) throw error;
    setStatus("Painted GLB unavailable. Loading normalized model.");
    return loader.loadAsync(fallbackUrl);
  }
}

function captureMaterials(root) {
  originalMaterials = [];
  paintedMaterials = [];
  root.traverse((child) => {
    if (!child.isMesh) return;
    originalMaterials.push([child, child.material]);
    const material = child.material.clone();
    material.vertexColors = true;
    paintedMaterials.push([child, material]);
    child.material = material;
  });
}

function setOriginalMaterialMode(enabled) {
  for (const [mesh, material] of enabled ? originalMaterials : paintedMaterials) {
    mesh.material = material;
  }
}

function makeDemoScene() {
  const geometry = new THREE.BoxGeometry(0.8, 1.8, 0.45);
  const material = new THREE.MeshStandardMaterial({ color: 0x35d07f, roughness: 0.7 });
  const mesh = new THREE.Mesh(geometry, material);
  scene.add(mesh);
  model = mesh;
  addBounds(mesh);
  addAnalysisOverlays(null, mesh);
  fitCamera(mesh);
  setStatus("No packet specified. Showing a local debug body.");
  setMetadata([
    ["Query", "?registry=... or ?manifest=..."],
    ["Mode", "Demo"],
  ]);
}

async function boot() {
  const params = new URLSearchParams(window.location.search);
  const registryParam = params.get("registry");
  const manifestParam = params.get("manifest");
  if (!registryParam && !manifestParam) {
    makeDemoScene();
    return;
  }

  let manifestUrl = manifestParam ? toFetchUrl(manifestParam) : "";
  let registry = null;
  if (registryParam) {
    registry = await loadJson(registryParam);
    const packet = firstPacket(registry);
    if (!packet) throw new Error("Registry has no packets.");
    manifestUrl = packet.manifest_path ? toFetchUrl(packet.manifest_path) : resolveRelative(toFetchUrl(registryParam), packet.manifest_relpath);
  }
  const manifest = await loadJson(manifestUrl);
  const preferred = resolveRelative(manifestUrl, manifest.viewer?.preferred_model ?? manifest.expected_outputs?.painted_glb);
  const fallback = resolveRelative(manifestUrl, manifest.expected_outputs?.normalized_glb ?? manifest.viewer?.fallback_model);
  const analysisUrl = resolveRelative(manifestUrl, manifest.expected_outputs?.analysis_json ?? manifest.viewer?.analysis);
  let analysisPayload = null;
  try {
    analysisPayload = await loadJson(analysisUrl);
  } catch {
    analysisPayload = null;
  }

  const gltf = await loadModel(preferred, fallback);
  model = gltf.scene;
  scene.add(model);
  captureMaterials(model);
  addBounds(model);
  addAnalysisOverlays(analysisPayload, model);
  fitCamera(model);
  setStatus("Packet loaded.");
  setMetadata([
    ["Sample", manifest.sample_id],
    ["Package", manifest.package_id],
    ["Preferred", preferred],
    ["Analysis", analysisPayload ? "loaded" : "missing"],
    ["Up confidence", analysisPayload?.confidence?.up ?? ""],
    ["Right confidence", analysisPayload?.confidence?.right ?? ""],
    ["Front confidence", analysisPayload?.confidence?.front ?? ""],
  ]);
}

function bindControls() {
  document.querySelector("#toggle-grid").addEventListener("change", (event) => {
    grid.visible = event.target.checked;
    axes.visible = event.target.checked;
  });
  document.querySelector("#toggle-box").addEventListener("change", (event) => {
    overlays.box.visible = event.target.checked;
  });
  document.querySelector("#toggle-planes").addEventListener("change", (event) => {
    overlays.planes.visible = event.target.checked;
    overlays.arrows.visible = event.target.checked;
  });
  document.querySelector("#toggle-original").addEventListener("change", (event) => {
    setOriginalMaterialMode(event.target.checked);
  });
  for (const [id, key] of [["#flip-up", "up"], ["#flip-right", "right"], ["#flip-front", "front"]]) {
    document.querySelector(id).addEventListener("click", () => {
      axisSigns[key] *= -1;
      if (model) addAnalysisOverlays(analysis, model);
    });
  }
}

function resize() {
  const width = viewport.clientWidth || 1;
  const height = viewport.clientHeight || 1;
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setSize(width, height);
}

function animate() {
  controls.update();
  renderer.render(scene, camera);
  requestAnimationFrame(animate);
}

bindControls();
window.addEventListener("resize", resize);
boot().catch((error) => {
  console.error(error);
  setStatus(error.message);
  makeDemoScene();
});
animate();
