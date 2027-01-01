import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const byId = id => document.getElementById(id);
const report = byId('status');

async function openStudy() {
  const renderer = new T.WebGLRenderer({ antialias: true, alpha: true });
  document.body.prepend(renderer.domElement);
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.25;

  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(36, 1, .01, 1000);
  const controls = new OrbitControls(camera, renderer.domElement);
  const loader = new GLTFLoader();
  const asset = await loader.loadAsync('./study.glb');
  const model = asset.scene;
  scene.add(model);

  const bounds = new T.Box3().setFromObject(model, true);
  const {center, radius} = bounds.getBoundingSphere(new T.Sphere());
  if (!(radius > 0 && Number.isFinite(radius))) throw Error('No visible geometry');
  const materials = new Set();
  let meshes = 0;
  model.traverse(node => {
    if (!node.isMesh) return;
    meshes++;
    for (const material of [node.material].flat()) materials.add(material);
  });
  report.textContent = meshes + ' meshes  /  ' + materials.size + ' materials';

  scene.add(new T.HemisphereLight(0xeaf9ff, 0x775557, 1.9));
  for (const [rgb, power, x, y, z] of [
    [0xffe4b6, 3.1, 5, 7, 3], [0x87caff, 3.7, -2, 4, -1], [0xff905e, 1.9, -4, 0, 1]
  ]) {
    const light = new T.DirectionalLight(rgb, power);
    light.position.set(x,y,z);
    scene.add(light);
  }
  const grid = new T.GridHelper(6 * radius, 30, 0x8e9698, 0x838890);
  grid.material.transparent = true;
  grid.material.opacity = .23;
  grid.position.copy(center);
  grid.position.y = bounds.min.y - radius * .002;
  scene.add(grid);

  const render = () => renderer.render(scene, camera);
  function reset() {
    const fov = T.MathUtils.degToRad(camera.fov / 2);
    const angle = Math.atan(Math.tan(fov) * Math.min(1, camera.aspect));
    const distance = radius * 1.13 / Math.sin(angle);
    camera.position.set(1.1, .55, 2.6).setLength(distance).add(center);
    controls.target.copy(center);
    controls.minDistance = radius * .06;
    controls.maxDistance = distance * 6;
    camera.near = radius / 1000;
    camera.far = distance * 20;
    camera.updateProjectionMatrix();
    controls.update();
    render();
  }
  function resize() {
    renderer.setPixelRatio(devicePixelRatio);
    renderer.setSize(innerWidth, innerHeight);
    camera.aspect = innerWidth / innerHeight;
    reset();
  }
  byId('home').onclick = reset;
  window.addEventListener('resize', resize);
  controls.addEventListener('change', render);
  resize();

  const ray = new T.Raycaster();
  let start;
  let highlight;
  renderer.domElement.addEventListener('pointerdown', event => {
    start = new T.Vector2(event.clientX, event.clientY);
  });
  renderer.domElement.addEventListener('click', event => {
    if (!start || start.distanceTo(new T.Vector2(event.clientX,event.clientY)) > 5) return;
    ray.setFromCamera(new T.Vector2(2*start.x/innerWidth-1, 1-2*start.y/innerHeight), camera);
    const hit = ray.intersectObject(model).find(item => item.object.isMesh);
    if (highlight) {
      scene.remove(highlight);
      highlight.dispose();
      highlight = null;
    }
    byId('part').textContent = hit ? hit.object.name || hit.object.type : '';
    if (hit) {
      highlight = new T.BoxHelper(hit.object,0xffbe51);
      scene.add(highlight);
    }
    render();
  });
  const wire = byId('wire');
  wire.onclick = () => {
    const toggle = wire.getAttribute('aria-pressed') !== 'true';
    wire.setAttribute('aria-pressed', String(toggle));
    materials.forEach(material => { material.wireframe = toggle; });
    render();
  };
  byId('save').onclick = () => {
    render();
    const link = document.createElement('a');
    link.download = 'study.png';
    link.href = renderer.domElement.toDataURL('image/png');
    link.click();
  };

  const select = byId('clip');
  const play = byId('play');
  if (!asset.animations.length) return;
  const mixer = new T.AnimationMixer(model);
  let previous;
  let playing = true;
  function animate(now) {
    if (previous !== undefined) mixer.update((now - previous)/1000);
    previous = now;
    highlight?.update();
    render();
  }
  asset.animations.forEach((clip, index) => {
    select.add(new Option(clip.name || 'Clip ' + (index + 1), index));
  });
  select.onchange = () => {
    mixer.stopAllAction();
    mixer.clipAction(asset.animations[select.selectedIndex]).play();
    mixer.update(0);
    highlight?.update();
    render();
  };
  select.onchange();
  play.hidden = false;
  select.hidden = asset.animations.length < 2;
  play.onclick = () => {
    playing = !playing;
    play.textContent = playing ? 'Pause' : 'Play';
    previous = undefined;
    renderer.setAnimationLoop(playing ? animate : null);
  };
  renderer.setAnimationLoop(animate);
}
openStudy().catch(error => { report.textContent = error.message; });
