import * as T from "./three.js";
// Metres. Front of the alcove is -Z, daylight enters from -X.
export const layout = {
  mat: 0.91,
  height: 2.35,
  hearth: [0.12, 0.08],
  eyes: [0.81, 1.54],
};
export const radius = layout.mat * 1.5;

function texture(draw) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 512;
  draw(canvas.getContext("2d"));
  const map = new T.CanvasTexture(canvas);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 4;
  return map;
}
function materials() {
  let seed = 17;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  function surface(color, kind) {
    const map = texture((c) => {
      c.fillStyle = color;
      c.fillRect(0, 0, 512, 512);
      const pixels = c.getImageData(0, 0, 512, 512);
      for (let i = 0; i < pixels.data.length; i += 4) {
        const grain = (rand() - 0.5) * (kind === "iron" ? 58 : 28);
        for (let k = 0; k < 3; k++) pixels.data[i + k] += grain;
      }
      c.putImageData(pixels, 0, 0);
      if (kind === "wood") {
        for (let i = 0; i < 750; i++) {
          const x = rand() * 512;
          c.strokeStyle = rand() < 0.5 ? "#2a110c36" : "#ffca8222";
          c.beginPath();
          for (let y = 0; y <= 512; y += 8)
            c.lineTo(x + Math.sin(y / 90 + x * 0.04) * 5, y);
          c.stroke();
        }
      }
      if (kind === "mat") {
        for (let x = 0; x < 512; x += 4) {
          c.fillStyle = "rgba(63,38,5," + (0.09 + rand() * 0.19) + ")";
          c.fillRect(x, 0, 1, 512);
          c.fillStyle = "#fff5c640";
          c.fillRect(x + 1, 0, 1, 512);
          for (let y = 0; y < 512; y += 16) {
            c.fillStyle = "#43370e55";
            c.fillRect(x, y + (x % 8), 4, 2);
          }
        }
      }
    });
    return new T.MeshStandardMaterial({
      map,
      bumpMap: map,
      bumpScale: 0.012,
      roughness: 0.86,
    });
  }
  return {
    wood: surface("#855333", "wood"),
    soil: surface("#b79c76"),
    mat: surface("#d7c489", "mat"),
    iron: surface("#413938", "iron"),
    edge: new T.MeshStandardMaterial({ color: 0x364336 }),
  };
}
function scroll() {
  return new T.MeshBasicMaterial({
    map: texture((c) => {
      c.fillStyle = "#d9c8a4";
      c.fillRect(0, 0, 512, 512);
      c.fillStyle = "#b64a2c";
      c.beginPath();
      c.ellipse(317, 178, 53, 22, 0, 0, 7);
      c.fill();
      for (let i = 0; i < 5; i++) {
        c.fillStyle = ["#b7ac92", "#a99e87", "#808579", "#535e56", "#2d3d38"][
          i
        ];
        c.beginPath();
        c.moveTo(0, 512);
        for (let x = 0; x <= 512; x++)
          c.lineTo(
            x,
            256 +
              42 * i +
              42 * Math.sin(x / 126 + i * 3) +
              7 * Math.sin(x / 25 + i) +
              3 * Math.sin(x / 4),
          );
        c.lineTo(512, 512);
        c.fill();
      }
      c.fillStyle = "#9d3622";
      c.fillRect(60, 116, 24, 10);
    }),
  });
}
export function build() {
  const scene = new T.Scene(),
    m = materials(),
    r = radius,
    h = layout.height;
  const cube = new T.BoxGeometry();
  function box(mat, x, y, z, w, t, d, turn = 0) {
    const mesh = new T.Mesh(
      cube,
      typeof mat === "number"
        ? new T.MeshStandardMaterial({ color: mat })
        : mat,
    );
    mesh.position.set(x, y, z);
    mesh.scale.set(w, t, d);
    mesh.rotation.y = turn;
    mesh.receiveShadow = true;
    scene.add(mesh);
    return mesh;
  }
  function floor() {
    const a = layout.mat;
    for (const [x, z, length, turn] of [
      [-0.5, -1, 2, 0],
      [1, -0.5, 2, 1],
      [0.5, 1, 2, 0],
      [-1, 0.5, 2, 1],
      [0, 0, 1, 0],
    ]) {
      const angle = (turn * Math.PI) / 2;
      box(
        m.mat,
        x * a,
        -0.032,
        z * a,
        length * a - 0.004,
        0.064,
        a - 0.004,
        angle,
      );
      for (const s of [-1, 1]) {
        const offset = s * (a / 2 - 0.018);
        box(
          m.edge,
          x * a + turn * offset,
          0,
          z * a + (1 - turn) * offset,
          length * a,
          0.004,
          0.034,
          angle,
        );
      }
    }
  }
  function shell() {
    box(0x281b12, 0, h + 0.05, 0, 2 * r, 0.02, 2 * r);
    box(m.soil, 0, h / 2, r + 0.05, 2 * r, h, 0.1);
    box(m.soil, r + 0.05, h / 2, 0, 0.1, h, 2 * r);
    box(m.soil, -r - 0.05, h / 2, 0, 0.1, h, 2 * r);
    box(m.soil, 0.68, h / 2, -r - 0.05, r, h, 0.1);
    for (const x of [-r, r])
      for (const z of [-r, r]) box(m.wood, x, h / 2, z, 0.14, h, 0.14);
    for (const side of [-1, 1]) {
      for (const y of [0.04, 1.91, h - 0.07]) {
        if (side > 0) box(m.wood, 0, y, r, 2 * r, 0.09, 0.07);
        box(m.wood, side * r, y, 0, 0.07, 0.09, 2 * r);
      }
    }
    for (let i = 0; i < 14; i++)
      box(
        m.wood,
        -r + ((i + 0.5) * 2 * r) / 14,
        h + 0.02,
        0,
        (2 * r) / 14 - 0.003,
        0.04,
        2 * r,
      );
    for (let z = -r; z <= r; z += r / 3)
      box(m.wood, 0, h - 0.035, z, 2 * r, 0.07, 0.055);
  }
  function alcove() {
    const x = -r / 2;
    box(m.soil, x, h / 2, -r - 0.52, r, h, 0.08);
    for (const side of [-r, 0])
      box(m.soil, side, h / 2, -r - 0.25, 0.08, h, 0.5);
    box(m.wood, x, 0.07, -r - 0.21, r, 0.14, 0.56);
    box(m.wood, 0, h / 2, -r, 0.13, h, 0.13);
    box(m.soil, 0, h - 0.19, -r, 2 * r, 0.38, 0.09);
    box(m.wood, 0, h - 0.42, -r, 2 * r, 0.09, 0.13);
    box(0x515c49, x, 1.07, -r - 0.443, 0.46, 1.4, 0.024);
    box(scroll(), x, 1.07, -r - 0.425, 0.395, 0.94, 0.02);
    for (const y of [0.37, 1.77])
      box(m.wood, x, y, -r - 0.44, 0.53, 0.028, 0.033);
  }
  function windowScreen() {
    const paper = new T.MeshBasicMaterial({
      map: texture((c) => {
        const g = c.createLinearGradient(0, 0, 0, 512);
        g.addColorStop(0, "#fffef0");
        g.addColorStop(0.6, "#fff4cc");
        g.addColorStop(1, "#c7c6a5");
        c.fillStyle = g;
        c.fillRect(0, 0, 512, 512);
      }),
    });
    box(paper, -r + 0.03, 1, 0, 0.03, 1.72, 2.24);
    for (let i = -6; i <= 6; i++) {
      const size = i % 6 === 0 ? 0.058 : 0.016;
      box(m.wood, -r + 0.072, 1, (i * 1.12) / 6, 0.04, 1.78, size).castShadow =
        true;
    }
    for (let j = 0; j <= 8; j++)
      box(
        m.wood,
        -r + 0.067,
        0.14 + j * 0.215,
        0,
        0.04,
        j % 8 === 0 ? 0.06 : 0.016,
        2.24,
      ).castShadow = true;
  }
  function crawlDoor() {
    for (let i = 0; i < 6; i++)
      box(m.wood, 0.46 + i * 0.11, 0.39, -r + 0.022, 0.107, 0.76, 0.05);
    for (const x of [0.38, 1.09])
      box(m.wood, x, 0.4, -r + 0.04, 0.06, 0.8, 0.09);
    for (const y of [0.035, 0.79])
      box(m.wood, 0.735, y, -r + 0.04, 0.78, 0.06, 0.09);
    box(m.iron, 0.95, 0.51, -r + 0.05, 0.028, 0.11, 0.016);
  }
  function kettle() {
    const [x, z] = layout.hearth;
    box(0x492319, x, 0.009, z, 0.47, 0.018, 0.47);
    box(0x171311, x, 0.019, z, 0.416, 0.005, 0.416);
    function lathe(mat, points) {
      const mesh = new T.Mesh(
        new T.LatheGeometry(
          points.map((p) => new T.Vector2(...p)),
          48,
        ),
        mat,
      );
      mesh.position.set(x, 0, z);
      mesh.castShadow = mesh.receiveShadow = true;
      scene.add(mesh);
    }
    lathe(m.iron, [
      [0, 0.02],
      [0.125, 0.02],
      [0.153, 0.086],
      [0.157, 0.15],
      [0.15, 0.192],
      [0.127, 0.221],
      [0.09, 0.24],
      [0.09, 0.26],
      [0, 0.26],
    ]);
    lathe(new T.MeshStandardMaterial({ color: 0x9f713d, roughness: 0.39 }), [
      [0.096, 0.26],
      [0.094, 0.268],
      [0.02, 0.284],
      [0.012, 0.29],
      [0.021, 0.303],
      [0.015, 0.313],
      [0, 0.314],
    ]);
    for (const s of [-1, 1]) {
      const ring = new T.Mesh(new T.TorusGeometry(0.026, 0.006, 8, 24), m.iron);
      ring.position.set(x + s * 0.154, 0.163, z);
      scene.add(ring);
    }
  }
  function daylight() {
    scene.add(new T.HemisphereLight(0xfff4db, 0xe5b791, 1.48));
    const sun = new T.DirectionalLight(0xffedd0, 2.5);
    sun.position.set(-4, 2.8, -1.1);
    sun.castShadow = true;
    Object.assign(sun.shadow.camera, {
      left: -2,
      right: 2,
      top: 2,
      bottom: -2,
      near: 0.1,
      far: 10,
    });
    sun.shadow.mapSize.set(1024, 1024);
    sun.shadow.bias = -0.0004;
    sun.shadow.radius = 4;
    scene.add(sun);
    const light = new T.PointLight(0xfff2d7, 2.6, 4);
    light.position.set(-1, 1.25, 0);
    scene.add(light);
  }
  floor();
  shell();
  alcove();
  windowScreen();
  crawlDoor();
  kettle();
  daylight();
  return scene;
}
