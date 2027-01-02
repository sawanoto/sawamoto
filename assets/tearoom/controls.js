import { WebGLRenderer, PerspectiveCamera, PCFShadowMap } from "./three.js";
import { build, radius, layout } from "./scene.js";
export function start(root) {
  const canvas = root.querySelector("canvas"),
    enter = root.querySelector(".enter");
  const renderer = new WebGLRenderer({ canvas, antialias: true, alpha: false });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;
  const scene = build(),
    camera = new PerspectiveCamera(70, 1, 0.025, 12);
  const poses = [...root.querySelectorAll("[data-pose]")];
  const keys = new Set(),
    arrows = { arrowup: "w", arrowdown: "s", arrowleft: "a", arrowright: "d" };
  const clamp = (n, b) => Math.max(-b, Math.min(b, n));
  let active = false,
    visible = true,
    frame = 0,
    last = 0,
    drag = null;
  function move(dt) {
    const f = keys.has("w") - keys.has("s"),
      side = keys.has("d") - keys.has("a");
    const yaw = camera.rotation.y,
      step = (dt * 0.88) / Math.max(1, Math.hypot(f, side));
    const p = camera.position,
      bound = radius - 0.22;
    const x = clamp(
      p.x + step * (side * Math.cos(yaw) - f * Math.sin(yaw)),
      bound,
    );
    const z = clamp(
      p.z - step * (f * Math.cos(yaw) + side * Math.sin(yaw)),
      bound,
    );
    const [hx, hz] = layout.hearth;
    if (Math.abs(x - hx) > 0.32 || Math.abs(z - hz) > 0.32) {
      p.x = x;
      p.z = z;
    }
  }
  function render(now) {
    frame = 0;
    move(Math.min(0.05, (now - last) / 1000));
    last = now;
    renderer.render(scene, camera);
    if (keys.size) request();
  }
  function request() {
    if (active && visible && !frame) frame = requestAnimationFrame(render);
  }
  function stop() {
    keys.clear();
    drag = null;
    cancelAnimationFrame(frame);
    frame = 0;
  }
  function pose(i) {
    camera.position.y = layout.eyes[i];
    camera.rotation.x = i ? -0.54 : -0.12;
    poses.forEach((button, j) => button.setAttribute("aria-pressed", i === j));
    request();
  }
  function reset() {
    stop();
    camera.position.set(0.84, 0, 1.13);
    camera.rotation.set(0, 0.46, 0, "YXZ");
    pose(0);
  }
  function resize() {
    const { clientWidth: w, clientHeight: h } = canvas;
    if (!w || !h) return;
    renderer.setPixelRatio(Math.min(1.5, devicePixelRatio));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.fov = Math.max(65, Math.min(93, 78 / camera.aspect));
    camera.updateProjectionMatrix();
    request();
  }
  function toggle(on) {
    active = on;
    root.classList.toggle("active", on);
    enter.hidden = on;
    root.querySelectorAll(".tools,.walk").forEach((el) => (el.hidden = !on));
    if (on) {
      resize();
      reset();
      canvas.focus({ preventScroll: true });
    } else {
      stop();
      enter.focus({ preventScroll: true });
    }
  }
  enter.textContent = "茶室に入る";
  enter.disabled = false;
  enter.onclick = () => toggle(true);
  root.querySelector("[data-reset]").onclick = reset;
  root.querySelector("[data-exit]").onclick = () => toggle(false);
  poses.forEach((button, i) => (button.onclick = () => pose(i)));
  canvas.onpointerdown = (e) => {
    if (!e.isPrimary) return;
    canvas.setPointerCapture(e.pointerId);
    drag = [e.clientX, e.clientY, camera.rotation.y, camera.rotation.x];
  };
  canvas.onpointermove = (e) => {
    if (!drag || !e.isPrimary) return;
    camera.rotation.y = drag[2] + (e.clientX - drag[0]) * 0.006;
    camera.rotation.x = clamp(drag[3] + (e.clientY - drag[1]) * 0.006, 1.4);
    request();
  };
  canvas.onlostpointercapture = () => (drag = null);
  for (const button of root.querySelectorAll("[data-dir]")) {
    const key = button.dataset.dir;
    button.onpointerdown = (e) => {
      button.setPointerCapture(e.pointerId);
      keys.add(key);
      move(0.07);
      last = performance.now();
      request();
    };
    button.onlostpointercapture = () => keys.delete(key);
    button.onclick = (e) => {
      if (!e.detail) {
        keys.add(key);
        move(0.1);
        keys.delete(key);
        request();
      }
    };
  }
  function keyboard(e) {
    const k = e.key.toLowerCase(),
      key = arrows[k] || k;
    if (
      !active ||
      e.ctrlKey ||
      e.altKey ||
      e.metaKey ||
      !["w", "a", "s", "d"].includes(key)
    )
      return;
    e.preventDefault();
    if (e.type === "keydown") {
      if (!e.repeat) {
        keys.add(key);
        move(0.06);
        last = performance.now();
        request();
      }
    } else keys.delete(key);
  }
  root.onkeydown = root.onkeyup = keyboard;
  root.onfocusout = (e) => {
    if (!root.contains(e.relatedTarget)) stop();
  };
  window.addEventListener("blur", stop);
  document.addEventListener("visibilitychange", () =>
    document.hidden ? stop() : request(),
  );
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) request();
    else stop();
  }).observe(canvas);
  canvas.addEventListener("webglcontextlost", () => {
    toggle(false);
    enter.hidden = true;
    root.querySelector("[role=status]").textContent =
      "描画が中断されました。ページを再読み込みしてください。";
  });
  toggle(true);
}
