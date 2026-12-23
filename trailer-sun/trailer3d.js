// Modelo 3D do Mini Trailer Sun, montado a partir das fotos (proporções aproximadas).
// Eixos: x = comprimento (frente negativa), y = altura, z = largura (porta no lado negativo).
import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';

const S = 0.00345;
const P = (px, py) => new THREE.Vector2((px - 1000) * S, (1345 - py) * S); // pixel da foto lateral -> metros
const HW = 0.9;

const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.5, ...o });
const M = {
  white: new THREE.MeshPhysicalMaterial({ color: 0xf6f7f7, roughness: 0.28, clearcoat: 0.7, clearcoatRoughness: 0.2, side: THREE.DoubleSide }),
  inner: mat(0xe3ebe9, { roughness: 0.7, side: THREE.DoubleSide }),
  graphite: mat(0x4d5056, { roughness: 0.4, side: THREE.DoubleSide }),
  black: mat(0x17181a, { roughness: 0.55 }),
  tube: mat(0x1b1c1f, { roughness: 0.4, metalness: 0.3 }),
  rubber: mat(0x1c1c1d, { roughness: 0.92 }),
  glass: new THREE.MeshPhysicalMaterial({ color: 0x20262b, roughness: 0.08, transparent: true, opacity: 0.72 }),
  steel: mat(0xa9adb0, { roughness: 0.35, metalness: 0.8 }),
  alu: mat(0xd5d7d8, { roughness: 0.4, metalness: 0.5 }),
  cream: mat(0xeae5d6, { roughness: 0.6 }),
  red: mat(0xb3161c, { roughness: 0.3 }), amber: mat(0xf08a1c, { roughness: 0.3 }), green: mat(0x1d9a50, { roughness: 0.3 }),
  yellow: mat(0xf2a413), wood: mat(0xd9a566, { roughness: 0.65 }), fabric: mat(0x57555a, { roughness: 0.95 }),
  lamp: mat(0xf4efdc, { emissive: 0xfff0c0, emissiveIntensity: 0.25 }),
};

const mesh = (geo, m, parent, x = 0, y = 0, z = 0) => {
  const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; parent.add(o); return o;
};
const box = (p, m, x, y, z, w, h, d) => mesh(new THREE.BoxGeometry(w, h, d), m, p, x, y, z);
const tube = (p, m, pts, r = 0.014, closed = false) => {
  const path = new THREE.CurvePath(); const v = pts.map(a => new THREE.Vector3(...a)); if (closed) v.push(v[0].clone());
  for (let i = 0; i < v.length - 1; i++) {
    const d = v[i + 1].clone().sub(v[i]), c = mesh(new THREE.CylinderGeometry(r, r, d.length(), 10), m, p);
    c.position.copy(v[i]).addScaledVector(d, 0.5); c.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
    mesh(new THREE.SphereGeometry(r, 10, 8), m, p, v[i].x, v[i].y, v[i].z);
  }
};
const rr = (x, y, w, h, r, T = THREE.Shape) => { // retângulo arredondado
  const s = new T();
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + h - r);
  s.quadraticCurveTo(x + w, y + h, x + w - r, y + h); s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y); return s;
};
const rbox = (p, m, x, y, z, w, h, d, r = 0.03) => { // caixa de cantos arredondados
  const b = Math.min(r, d / 2.1) * 0.6;
  const g = new THREE.ExtrudeGeometry(rr(-w / 2 + b, -h / 2 + b, w - 2 * b, h - 2 * b, r), { depth: d - 2 * b, bevelSize: b, bevelThickness: b, bevelSegments: 3, curveSegments: 6 });
  g.translate(0, 0, -(d - 2 * b) / 2); return mesh(g, m, p, x, y, z);
};
const extr = (shape, depth) => new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false, curveSegments: 20 });
const canvasTex = (w, h, draw) => {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
};

/* ---------- contorno da carroceria ---------- */
const FRONT = new THREE.Vector2(-1.0, 0.27), REAR = new THREE.Vector2(1.38, 0.55);
const spline = new THREE.CatmullRomCurve3([
  [-1.0, 0.27], [-1.03, 0.75], [-1.05, 1.3], [-0.98, 1.66], [-0.78, 1.93], [-0.35, 2.08], [0.14, 2.11], [0.62, 2.0],
  [0.99, 1.78], [1.22, 1.47], [1.33, 1.05], [1.38, 0.55]].map(a => new THREE.Vector3(a[0], a[1], 0)), false, 'centripetal');
const OUT = spline.getSpacedPoints(90).map(v => new THREE.Vector2(v.x, v.y));
const NORM = OUT.map((p, i) => { const a = OUT[Math.max(0, i - 1)], b = OUT[Math.min(90, i + 1)], d = b.clone().sub(a).normalize(); return new THREE.Vector2(d.y, -d.x); }); // para dentro
const inset = k => OUT.map((p, i) => p.clone().addScaledVector(NORM[i], k));
const RAD = 0.055;

function skin(i0, i1, m, thick = 0, part = 'all') { // part: 'mid' = só a tampa, 'edge' = só as bordas
  // casca varrida, com quina arredondada
  const sec = []; const N = 7;
  for (let j = 0; j <= N; j++) { const a = j / N * Math.PI / 2; sec.push([RAD - RAD * Math.sin(a), HW - RAD + RAD * Math.cos(a)]); }
  const full = [...sec, ...sec.slice().reverse().map(([a, z]) => [a, -z])], pos = [], idx = [], W = full.length;
  for (let i = i0; i <= i1; i++) for (const [k, z] of full) { const p = OUT[i].clone().addScaledVector(NORM[i], k + thick); pos.push(p.x, p.y, z * (thick ? 0.985 : 1)); }
  for (let i = 0; i < i1 - i0; i++) for (let j = 0; j < W - 1; j++) { if ((part === 'mid' && j !== N) || (part === 'edge' && j === N)) continue; const a = i * W + j, b = a + W; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  return new THREE.Mesh(g, m);
}

const DOOR = () => { // recorte da porta, com o canto traseiro chanfrado
  const s = new THREE.Shape(); const x0 = -0.86, x1 = -0.14, y0 = 0.4, y1 = 1.62, r = 0.1;
  s.moveTo(x0 + r, y0); s.lineTo(x1 - 0.2, y0); s.quadraticCurveTo(x1 - 0.12, y0, x1 - 0.07, y0 + 0.09); s.lineTo(x1 - 0.02, y0 + 0.2);
  s.quadraticCurveTo(x1, y0 + 0.24, x1, y0 + 0.3); s.lineTo(x1, y1 - r); s.quadraticCurveTo(x1, y1, x1 - r, y1); s.lineTo(x0 + r, y1);
  s.quadraticCurveTo(x0, y1, x0, y1 - r); s.lineTo(x0, y0 + r); s.quadraticCurveTo(x0, y0, x0 + r, y0); return s;
};
const WIN = [-0.7, 1.04, 0.66, 0.52, 0.07];
const ARCH = [[1.33, 0.52], [0.96, 0.5], [0.83, 0.6], [0.72, 0.72], [0.58, 0.79], [0.42, 0.79], [0.28, 0.7], [0.18, 0.55], [0.08, 0.41], [-0.08, 0.335], [-0.4, 0.3], [-0.95, 0.27]];
const archLine = new THREE.CatmullRomCurve3(ARCH.map(a => new THREE.Vector3(a[0], a[1], 0)), false, 'centripetal').getSpacedPoints(60);

function wallShape(hole) {
  const s = new THREE.Shape([...inset(RAD), ...archLine.map(v => new THREE.Vector2(v.x, v.y))]); s.holes.push(hole); return s;
}

/* ---------- construção ---------- */
export function buildTrailer() {
  const T = new THREE.Group(), roof = new THREE.Group(), inside = new THREE.Group(), door = new THREE.Group();
  T.add(roof, inside, door);
  // tampa traseira: gira em torno da dobradiça; 'lid' usa as mesmas coordenadas do trailer
  const H0 = 58, H1 = 87, hatch = new THREE.Group(), lid = new THREE.Group(); hatch.position.set(OUT[H0].x, OUT[H0].y, 0); lid.position.set(-OUT[H0].x, -OUT[H0].y, 0); hatch.add(lid); roof.add(hatch);

  // casca: frente e traseira fixas, teto removível
  const A = 24, B = 71;
  for (const [a, b, g, part] of [[0, A, T], [A, H0, roof], [H0, H1, lid, 'mid'], [H0, B, roof, 'edge'], [B, H1, T, 'edge'], [H1, 90, T]]) for (const [m, t] of [[M.white, 0], [M.inner, 0.03]]) {
    const o = skin(a, b, m, t, part); o.castShadow = o.receiveShadow = true; g.add(o);
  }
  const back = OUT.findIndex((p, i) => i > 45 && p.x >= 0.87); const frame = skin(H0, back, M.inner, 0.045); roof.add(frame); // moldura sob a tampa
  // paredes laterais
  for (const side of [1, -1]) {
    const hole = () => side > 0 ? rr(...WIN, THREE.Path) : new THREE.Path(DOOR().getPoints(12));
    const w = mesh(extr(wallShape(hole()), 0.028), M.white, T); w.position.z = side > 0 ? HW - 0.028 : -HW;
    const n = mesh(new THREE.ShapeGeometry(wallShape(hole())), M.inner, T); n.position.z = side * (HW - 0.03);
    // faixa grafite acompanhando o contorno
    const o1 = inset(RAD + 0.004), i1 = inset(RAD + 0.13);
    const band = new THREE.Shape([...o1, ...i1.reverse()]);
    mesh(extr(band, 0.006), M.graphite, T).position.z = side > 0 ? HW : -HW - 0.006;
    // friso em relevo sobre a caixa de roda
    const lip = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(archLine.map(v => new THREE.Vector3(v.x, v.y + 0.012, side * (HW - 0.004)))), 80, 0.03, 8);
    mesh(lip, M.white, T);
    // caixa de roda
    const well = new THREE.CylinderGeometry(0.47, 0.47, 0.3, 28, 1, true, Math.PI / 2, Math.PI); well.rotateX(Math.PI / 2);
    mesh(well, mat(0x202123, { side: THREE.DoubleSide }), T, 0.48, 0.34, side * (HW - 0.17));
    const back = new THREE.CircleGeometry(0.47, 28, 0, Math.PI); mesh(back, mat(0x202123, { side: THREE.DoubleSide }), T, 0.48, 0.34, side * (HW - 0.32));
    sun(T, side); wheel(T, side);
    // refletivos e lanternas laterais
    box(T, M.red, -0.88, 0.34, side * (HW + 0.02), 0.12, 0.045, 0.008); box(T, M.alu, -0.74, 0.345, side * (HW + 0.02), 0.14, 0.04, 0.008);
    pill(T, M.amber, 0.93, 0.57, side, 0.1); box(T, M.alu, 1.06, 0.56, side * (HW + 0.02), 0.11, 0.045, 0.012); box(T, M.red, 1.18, 0.56, side * (HW + 0.02), 0.11, 0.045, 0.012);
    pill(T, side > 0 ? M.green : M.red, 1.31, 0.57, side, 0.1);
  }
  window_(T, M.black, WIN, HW); // janela
  // portinhola, entrada e saídas de ar
  rbox(T, M.black, 1.04, 1.14, HW + 0.012, 0.3, 0.23, 0.035, 0.04); disc(T, 1.045, 0.84, HW + 0.012, 0.055, true);
  mesh(new THREE.SphereGeometry(0.012, 10, 8), M.steel, T, 1.04, 1.2, HW + 0.035);
  disc(T, 0.83, 1.12, -HW - 0.012, 0.1); rbox(T, M.lamp, 0.0, 1.8, -HW - 0.015, 0.17, 0.2, 0.04, 0.03);

  // porta (dobradiça na frente)
  door.position.set(-0.86, 0, -HW - 0.004);
  const leaf = DOOR(); leaf.holes.push(rr(-0.71, 1.02, 0.42, 0.45, 0.05, THREE.Path));
  const lg = extr(leaf, 0.035); lg.translate(0.86, 0, -0.03); mesh(lg, M.graphite.clone(), door).material.color.set(0x303236);
  const dg = new THREE.ShapeGeometry(rr(-0.71, 1.02, 0.42, 0.45, 0.05)); dg.translate(0.86, 0, -0.012); const gl = mesh(dg, M.glass.clone(), door); gl.material.side = THREE.DoubleSide;
  rbox(door, M.black, 0.65, 0.93, -0.045, 0.05, 0.14, 0.03, 0.015);
  const jamb = new THREE.Shape(DOOR().getPoints(12).map(p => new THREE.Vector2((p.x + 0.5) * 1.09 - 0.5, (p.y - 1.01) * 1.055 + 1.01))); jamb.holes.push(new THREE.Path(DOOR().getPoints(12).map(p => new THREE.Vector2((p.x + 0.5) * 0.975 - 0.5, (p.y - 1.01) * 0.985 + 1.01))));
  mesh(extr(jamb, 0.05), M.black, T).position.z = -HW - 0.018;

  nose(T); rear(T, lid, roof); kitchen(inside); const struts = [0.8, -0.8].map(z => ({ a: new THREE.Vector3(1.12, 1.3, z), b: new THREE.Vector3(1.0, 1.66, z), m: mesh(new THREE.CylinderGeometry(0.012, 0.012, 1, 10), M.black, roof) }));
  const setHatch = k => { hatch.rotation.z = k; for (const s of struts) { const p = s.b.clone().sub(hatch.position).applyAxisAngle(new THREE.Vector3(0, 0, 1), k).add(hatch.position), d = p.clone().sub(s.a); s.m.scale.y = d.length(); s.m.position.copy(s.a).addScaledVector(d, 0.5); s.m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); } }; setHatch(0); chassis(T); rack(roof); interior(inside, roof);
  return { group: T, roof, door, setHatch };
}

function window_(p, m, [x, y, w, h, r], z) {
  const f = rr(x - 0.03, y - 0.03, w + 0.06, h + 0.06, r + 0.02); f.holes.push(rr(x + 0.03, y + 0.03, w - 0.06, h - 0.06, r - 0.02, THREE.Path));
  mesh(extr(f, 0.05), m, p).position.z = z - 0.025;
  const g = mesh(new THREE.ShapeGeometry(rr(x, y, w, h, r)), M.glass.clone(), p); g.position.z = z + 0.012; g.material.side = THREE.DoubleSide; g.castShadow = false;
}
function pill(p, m, x, y, side, w) { const o = mesh(new THREE.SphereGeometry(w / 2, 16, 10), m, p, x, y, side * (HW + 0.024)); o.scale.set(1, 0.5, 0.35); }
function disc(p, x, y, z, r, port) {
  const g = new THREE.Group(); g.position.set(x, y, z); p.add(g); const s = Math.sign(z);
  const c = mesh(new THREE.CylinderGeometry(r, r * 1.05, 0.03, 28), M.black, g); c.rotation.x = s * Math.PI / 2;
  if (port) { const k = mesh(new THREE.CylinderGeometry(r * 0.35, r * 0.35, 0.04, 16), M.graphite, g); k.rotation.x = Math.PI / 2; }
  else for (let i = -3; i <= 3; i++) box(g, M.graphite, 0, i * r * 0.23, s * 0.016, 2 * Math.sqrt(r * r * 0.8 - (i * r * 0.23) ** 2), r * 0.07, 0.008);
}
function sun(p, side) { // grafismo do sol, com pontos lidos da foto lateral
  const K = 0.84, cx = 0.92, cy = 1.33, fitS = q => new THREE.Vector2(cx - 0.1 + (q.x - cx) * K, cy - 0.03 + (q.y - cy) * K); // recuo para caber dentro da faixa
  const add = pts => { pts = pts.map(fitS); const m = mesh(new THREE.ShapeGeometry(new THREE.Shape(pts)), M.graphite, p); m.position.z = side * (HW + 0.004); m.castShadow = false; };
  const c = new THREE.QuadraticBezierCurve(P(1200, 792), P(1222, 912), P(1369, 936)).getPoints(30), o = [], n = [];
  c.forEach((q, i) => { const a = c[Math.max(0, i - 1)], b = c[Math.min(30, i + 1)], d = b.clone().sub(a).normalize(), t = 0.004 + 0.014 * Math.sin(i / 30 * Math.PI); o.push(new THREE.Vector2(q.x - d.y * t, q.y + d.x * t)); n.push(new THREE.Vector2(q.x + d.y * t, q.y - d.x * t)); });
  add([...o, ...n.reverse()]);
  for (const [a, b, c1, d1] of [[1104, 829, 1180, 805], [1146, 860, 1193, 841], [1138, 916, 1200, 878], [1189, 935, 1229, 898], [1196, 1008, 1251, 922], [1266, 983, 1280, 940], [1300, 983, 1308, 951], [1333, 983, 1337, 958], [1366, 1048, 1363, 960]]) {
    const u = P(a, b), v = P(c1, d1), d = v.clone().sub(u).normalize().multiplyScalar(0.013), q = new THREE.Vector2(-d.y, d.x);
    add([u.clone().add(q), v.clone().add(q), v.clone().sub(q), u.clone().sub(q)]);
  }
}
function wheel(p, side) {
  const g = new THREE.Group(); g.position.set(0.48, 0.335, side * (HW - 0.12)); p.add(g); if (side < 0) g.rotation.y = Math.PI;
  const prof = [[0.2, -0.1], [0.3, -0.105], [0.325, -0.08], [0.335, -0.04], [0.335, 0.04], [0.325, 0.08], [0.3, 0.105], [0.2, 0.1]].map(a => new THREE.Vector2(...a));
  const t = new THREE.LatheGeometry(prof, 48); t.rotateX(Math.PI / 2); mesh(t, M.rubber, g).material = Object.assign(M.rubber.clone(), { side: THREE.DoubleSide });
  const rim = new THREE.LatheGeometry([[0.0, 0.055], [0.06, 0.06], [0.08, 0.035], [0.15, 0.03], [0.175, 0.06], [0.2, 0.085], [0.21, 0.1]].map(a => new THREE.Vector2(...a)), 40); rim.rotateX(Math.PI / 2);
  mesh(rim, mat(0x2a2b2e, { metalness: 0.5, roughness: 0.35, side: THREE.DoubleSide }), g);
  for (let i = 0; i < 14; i++) { const a = i / 14 * 6.283; const h = mesh(new THREE.CylinderGeometry(0.013, 0.013, 0.012, 12), M.black, g, Math.cos(a) * 0.135, Math.sin(a) * 0.135, 0.036); h.rotation.x = Math.PI / 2; }
  for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283; const h = mesh(new THREE.CylinderGeometry(0.01, 0.01, 0.02, 6), M.steel, g, Math.cos(a) * 0.045, Math.sin(a) * 0.045, 0.062); h.rotation.x = Math.PI / 2; }
}

function nose(T) {
  const s = new THREE.Shape(); s.moveTo(-0.95, 0.35); s.lineTo(-1.56, 0.35); s.lineTo(-1.6, 0.42); s.lineTo(-1.58, 1.2); s.bezierCurveTo(-1.56, 1.5, -1.35, 1.72, -0.9, 1.86); s.lineTo(-0.9, 0.35);
  const b = 0.12, g = new THREE.ExtrudeGeometry(s, { depth: 1.18 - 2 * b, bevelSize: b * 0.7, bevelThickness: b, bevelSegments: 8, curveSegments: 24 }); g.translate(0, 0, -(1.18 - 2 * b) / 2);
  mesh(g, M.white, T);
  const f = new THREE.Group(); f.position.set(-1.69, 0, 0); f.rotation.y = -Math.PI / 2; T.add(f); // +x local = +z
  const seam = rr(-0.36, 0.42, 0.72, 0.72, 0.02); seam.holes.push(rr(-0.352, 0.428, 0.704, 0.704, 0.015, THREE.Path));
  mesh(extr(seam, 0.012), M.graphite, f, 0, 0, 0.0);
  const face = mesh(new THREE.ShapeGeometry(rr(-0.352, 0.428, 0.704, 0.704, 0.015)), M.white, f, 0, 0, 0.004); face.castShadow = false;
  for (const x of [-0.24, 0.24]) rbox(f, M.black, x, 1.14, 0.012, 0.06, 0.09, 0.03, 0.01);
  mesh(new THREE.SphereGeometry(0.014, 10, 8), M.steel, f, 0, 0.47, 0.01);
  const tex = canvasTex(1024, 512, (c, w, h) => {
    c.textAlign = 'center'; c.lineWidth = 34; c.fillStyle = '#5aae32'; c.beginPath(); c.moveTo(430, 40); c.lineTo(625, 40); c.quadraticCurveTo(610, 88, 560, 88); c.lineTo(430, 88); c.fill();
    c.strokeStyle = '#1f57a5'; c.beginPath(); c.moveTo(450, 250); c.quadraticCurveTo(450, 125, 545, 125); c.quadraticCurveTo(610, 130, 600, 185); c.stroke(); c.fillStyle = '#1f57a5'; c.beginPath(); c.arc(565, 215, 40, 0, 7); c.fill();
    c.font = '800 118px Arial, sans-serif'; c.textAlign = 'left'; const a = c.measureText('BLU').width, t = a + c.measureText('HOME').width, x = (w - t) / 2;
    c.fillStyle = '#5aae32'; c.fillText('BLU', x, 385); c.fillStyle = '#1f57a5'; c.fillText('HOME', x + a, 385);
    c.fillStyle = '#26282b'; c.font = '600 44px Arial, sans-serif'; c.textAlign = 'center'; c.fillText('MOTORHOMES e TRAILERS', w / 2, 455);
  });
  // o logotipo acompanha a curva da frente
  const lg = new THREE.PlaneGeometry(0.5, 0.25, 1, 10), pp = lg.attributes.position; const curve = new THREE.CubicBezierCurve(new THREE.Vector2(-1.58, 1.2), new THREE.Vector2(-1.56, 1.5), new THREE.Vector2(-1.35, 1.72), new THREE.Vector2(-0.9, 1.86));
  const off = curve.getPoints(60).map((q, i) => { const t = curve.getTangent(i / 60); return [q.x - t.y * 0.092, q.y + t.x * 0.092]; });
  for (let i = 0; i < pp.count; i++) { const y = 1.35 + pp.getY(i); let k = off.findIndex(q => q[1] >= y); k = Math.max(1, k); const [x0, y0] = off[k - 1], [x1, y1] = off[k]; const x = y < off[0][1] ? off[0][0] : x0 + (x1 - x0) * (y - y0) / (y1 - y0); pp.setXYZ(i, x, y, pp.getX(i)); }
  lg.computeVertexNormals(); const l = mesh(lg, new THREE.MeshStandardMaterial({ map: tex, transparent: true, roughness: 0.5, side: THREE.DoubleSide }), T); l.castShadow = false;
  disc(T, -1.32, 1.3, 0.602, 0.085); disc(T, -1.32, 1.48, -0.602, 0.085); disc(T, -1.32, 0.55, -0.602, 0.085);
  for (const z of [0.76, -0.76]) for (const y of [0.4, 1.62]) { const o = mesh(new THREE.SphereGeometry(0.05, 14, 10), M.lamp, T, y > 1 ? -1.0 : -1.015, y, z); o.scale.set(0.3, 0.5, 1); }
}

function rear(T, lid, roof) {
  // para-choque
  const s = new THREE.Shape(); s.moveTo(1.2, 0.5); s.lineTo(1.4, 0.44); s.lineTo(1.47, 0.48); s.lineTo(1.48, 0.7); s.lineTo(1.38, 0.74); s.lineTo(1.2, 0.72);
  const g = new THREE.ExtrudeGeometry(s, { depth: 1.8, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 3 }); g.translate(0, 0, -0.9); mesh(g, M.white, T);
  const at = (z, y, x = 1.496, to = T) => { const h = new THREE.Group(); h.position.set(x, y, z); h.rotation.y = Math.PI / 2; to.add(h); return h; };
  for (const z of [0.7, -0.7]) {
    const h = at(z, 0.6); rbox(h, M.steel, 0, 0, 0, 0.29, 0.15, 0.03, 0.07); rbox(h, M.red, 0, 0, 0.012, 0.26, 0.125, 0.03, 0.06); rbox(h, M.alu, 0, 0, 0.024, 0.2, 0.026, 0.025, 0.012);
    const xAt = y => { let k = OUT.length - 1; while (k > 40 && OUT[k].y < y) k--; return OUT[k].x + 0.006; };
    const t = at(z * 0.86, 0.95, xAt(0.97), lid); t.rotation.z = 0; const tri = new THREE.Shape([[-0.085, -0.075], [0.085, -0.075], [0, 0.085]].map(a => new THREE.Vector2(...a))); mesh(extr(tri, 0.02), M.red, t);
    const o = at(z * 1.14, 0.93, xAt(0.93), lid); rbox(o, M.black, 0, 0, 0.005, 0.09, 0.045, 0.03, 0.02);
    const r = at(0, 0.8, xAt(0.8) + 0.004, lid); const q = Math.sign(z); box(r, M.red, -q * 0.78, 0, 0, 0.14, 0.055, 0.008); box(r, M.alu, -q * 0.63, 0, 0, 0.14, 0.055, 0.008);
    let k = 60; const n = NORM[k]; const hinge = rbox(lid, M.black, OUT[k].x - n.x * 0.02, OUT[k].y - n.y * 0.02, z * 0.72, 0.16, 0.04, 0.08, 0.015); hinge.rotation.z = Math.atan2(-n.x * -1, -n.y) * -1;
    const br = mesh(new THREE.SphereGeometry(0.05, 14, 10), M.red, roof, OUT[54].x, OUT[54].y + 0.004, z * 0.95); br.scale.set(0.6, 0.3, 1);
  }
  const plate = at(0, 0.59, 1.492); rbox(plate, M.black, 0, 0, 0, 0.42, 0.15, 0.015, 0.012);
  const pt = canvasTex(512, 170, (c, w, h) => { c.fillStyle = '#fff'; c.fillRect(0, 0, w, h); c.fillStyle = '#1c4aa8'; c.fillRect(0, 0, w, 34); c.fillStyle = '#222'; c.font = '800 112px Arial, sans-serif'; c.textAlign = 'center'; c.fillText('SUN', w / 2, 142); });
  mesh(new THREE.PlaneGeometry(0.4, 0.13), new THREE.MeshStandardMaterial({ map: pt, roughness: 0.4 }), plate, 0, 0, 0.011);
  // linhas da tampa traseira
  const line = (z, g, a, b) => { const pts = []; for (let i = a; i <= b; i++) pts.push([OUT[i].x - NORM[i].x * 0.001, OUT[i].y - NORM[i].y * 0.001, z]); mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(a => new THREE.Vector3(...a))), 60, 0.004, 5), M.graphite, g).castShadow = false; };
  for (const z of [0.835, -0.835]) { line(z, lid, 58, 87); }
}

function chassis(T) {
  box(T, M.tube, -0.2, 0.27, 0.45, 2.5, 0.08, 0.06); box(T, M.tube, -0.2, 0.27, -0.45, 2.5, 0.08, 0.06); box(T, M.tube, 0.48, 0.335, 0, 0.07, 0.07, 1.5);
  box(T, mat(0x2a2b2d), -0.02, 0.325, 0, 1.9, 0.03, 1.14); // assoalho
  for (const z of [1, -1]) { const a = new THREE.Vector3(-1.45, 0.29, z * 0.42), b = new THREE.Vector3(-2.35, 0.29, z * 0.05), d = b.clone().sub(a); const m = box(T, M.tube, 0, 0, 0, d.length(), 0.1, 0.06); m.position.copy(a).addScaledVector(d, 0.5); m.rotation.y = -Math.atan2(d.z, d.x); }
  box(T, M.tube, -1.92, 0.29, 0, 0.06, 0.08, 0.45); box(T, M.steel, -2.25, 0.36, 0, 0.34, 0.05, 0.12);
  const cyl = (m, x0, x1, r, y = 0.35) => { const c = mesh(new THREE.CylinderGeometry(r, r, Math.abs(x1 - x0), 18), m, T, (x0 + x1) / 2, y, 0); c.rotation.z = Math.PI / 2; };
  for (let i = 0; i < 6; i++) cyl(M.rubber, -2.4 - i * 0.026, -2.418 - i * 0.026, i % 2 ? 0.042 : 0.055);
  cyl(M.steel, -2.55, -2.8, 0.04); const ball = mesh(new THREE.SphereGeometry(0.062, 18, 12), M.steel, T, -2.82, 0.34, 0); ball.scale.y = 0.85; mesh(new THREE.CylinderGeometry(0.06, 0.066, 0.04, 18), M.rubber, T, -2.82, 0.29, 0);
  tube(T, M.black, [[-2.68, 0.38, 0], [-2.58, 0.53, 0]], 0.018); tube(T, M.steel, [[-2.2, 0.4, -0.09], [-2.52, 0.43, -0.09]], 0.016);
  // roda de apoio
  tube(T, M.steel, [[-2.02, 0.2, 0.2], [-2.02, 0.66, 0.2]], 0.03); tube(T, M.steel, [[-2.02, 0.66, 0.2], [-2.02, 0.72, 0.2], [-2.1, 0.75, 0.2], [-2.1, 0.79, 0.2]], 0.009); box(T, M.red, -2.1, 0.8, 0.2, 0.05, 0.05, 0.05);
  tube(T, M.steel, [[-2.02, 0.2, 0.2], [-1.94, 0.09, 0.2]], 0.014); const w = mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.045, 26), M.yellow, T, -1.94, 0.092, 0.245); w.rotation.x = Math.PI / 2; const w2 = mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.05, 22), M.black, T, -1.94, 0.092, 0.245); w2.rotation.x = Math.PI / 2;
}

function rack(R) {
  const x0 = -0.9, x1 = 0.86, z = 0.86;
  for (const [y, k] of [[2.21, 0], [2.31, 0]]) tube(R, M.tube, [[x0, y, z], [x1 - 0.1, y, z], [x1, y, z - 0.12], [x1, y, -z + 0.12], [x1 - 0.1, y, -z], [x0, y, -z]], 0.016, true);
  for (const s of [z, -z]) for (const x of [x0, -0.48, -0.06, 0.36, 0.74]) tube(R, M.tube, [[x, 2.21, s], [x, 2.38, s]], 0.012);
  for (const x of [x0, -0.5, -0.1, 0.3, 0.72]) tube(R, M.tube, [[x, 2.21, z], [x, 2.21, -z]], 0.012);
  for (const s of [0.75, -0.75]) for (const [x, y] of [[-0.75, 1.93], [0.68, 1.97]]) tube(R, M.tube, [[x, y, s], [x, 2.21, s]], 0.018);
  // dois painéis solares
  const cells = canvasTex(512, 1024, (c, w, h) => { c.fillStyle = '#e8eaec'; c.fillRect(0, 0, w, h); const nx = 6, ny = 12, m = 12, cw = (w - 2 * m) / nx, ch = (h - 2 * m) / ny; for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { const x = m + i * cw + 3, y = m + j * ch + 3; const g = c.createLinearGradient(x, y, x + cw, y + ch); g.addColorStop(0, '#16233f'); g.addColorStop(1, '#0d1629'); c.fillStyle = g; c.fillRect(x, y, cw - 6, ch - 6); c.fillStyle = 'rgba(210,220,235,.55)'; for (let b = 1; b < 4; b++) c.fillRect(x + b * (cw - 6) / 4, y, 1.6, ch - 6); } });
  // um de cada lado, da claraboia até o fim do rack, apoiados acima dele
  for (const cz of [-0.52, 0.52]) {
    const cx = 0, L = 1.76, y = 2.47;
    for (const x of [-0.76, 0.0, 0.76]) { box(R, M.tube, x, y - 0.035, cz, 0.04, 0.03, 0.72); for (const e of [-0.34, 0.34]) tube(R, M.tube, [[x, 2.21, cz + e], [x, y - 0.03, cz + e]], 0.013); }
    box(R, M.alu, cx, y, cz, L, 0.035, 0.74);
    const p = mesh(new THREE.PlaneGeometry(0.71, L - 0.03), new THREE.MeshPhysicalMaterial({ map: cells, roughness: 0.18, clearcoat: 1 }), R, cx, y + 0.019, cz); p.rotation.set(-Math.PI / 2, 0, Math.PI / 2);
  }
  // toldo enrolado, climatizador e claraboia
  rbox(R, mat(0x242527, { roughness: 0.9 }), -0.1, 2.2, -0.98, 2.0, 0.14, 0.14, 0.05);
  rbox(R, M.cream, 0.2, 2.13, 0, 0.74, 0.15, 0.62, 0.06); rbox(R, M.cream, -0.62, 2.07, 0.0, 0.42, 0.13, 0.42, 0.05);
  // escada: sobe reta na frente da cabine, do lado da porta, e dobra para trás até o rack
  const L = [[x0, 2.33], [x0, 2.21], [-1.0, 1.93], [-1.13, 1.6], [-1.15, 1.3], [-1.15, 0.4]], zs = [-0.66, -0.92];
  const lx = y => { for (let k = 1; k < L.length; k++) if (y >= L[k][1]) { const [a, b] = [L[k - 1], L[k]]; return b[0] + (a[0] - b[0]) * (y - b[1]) / (a[1] - b[1]); } return -1.15; };
  for (const s of zs) tube(R, M.tube, L.map(([x, y]) => [x, y, s]), 0.016);
  for (const y of [0.4, 0.66, 0.92, 1.18, 1.44, 1.7, 1.96]) tube(R, M.tube, [[lx(y), y, zs[0]], [lx(y), y, zs[1]]], 0.013);
  for (const y of [0.5, 1.4]) for (const s of zs) tube(R, M.tube, [[-1.15, y, s], [-1.04, y, s]], 0.012); // apoios na carroceria
}

function interior(I, roof) {
  const plank = canvasTex(512, 512, (c, w, h) => { for (let i = 0; i < 6; i++) { c.fillStyle = ['#6f6a4c', '#7a7354', '#676246', '#746c50', '#6b664a', '#7c7658'][i]; c.fillRect(0, i * h / 6, w, h / 6 - 2); c.fillStyle = 'rgba(30,28,18,.18)'; for (let k = 0; k < 22; k++) c.fillRect((k * 97) % w, i * h / 6 + (k * 31) % 80, 90, 1.5); } });
  const tri = canvasTex(512, 256, (c, w, h) => { const s = 32; for (let y = 0; y < h; y += s) for (let x = 0; x < w; x += s) { [['#e6e5e8', [0, 0, s, 0, s / 2, s / 2]], ['#c5c3c9', [s, 0, s, s, s / 2, s / 2]], ['#a9a6ae', [s, s, 0, s, s / 2, s / 2]], ['#d6d4d9', [0, s, 0, 0, s / 2, s / 2]]].forEach(([f, p]) => { c.fillStyle = f; c.beginPath(); c.moveTo(x + p[0], y + p[1]); c.lineTo(x + p[2], y + p[3]); c.lineTo(x + p[4], y + p[5]); c.fill(); }); } });
  const X0 = -1.0, X1 = 0.86, Z = HW - 0.035;
  const fl = mesh(new THREE.PlaneGeometry(0.2 - X0, 2 * Z), new THREE.MeshStandardMaterial({ map: plank, roughness: 0.7 }), I, (X0 + 0.2) / 2, 0.345, 0); fl.rotation.x = -Math.PI / 2;
  // divisória traseira recortada no perfil do teto
  const top = OUT.findIndex((p, i) => i > 45 && p.x >= X1); box(I, M.inner, X1 + 0.015, (0.55 + OUT[top].y) / 2 - 0.02, 0, 0.03, OUT[top].y - 0.62, 2 * Z);
  // cama em L
  const by = 0.345, H = 0.46, mt = 0.15, zc = -0.08;
  box(I, M.wood, (X0 + 0.18) / 2, by + H / 2, zc + 0.01, 0.18 - X0, H, 0.02); box(I, M.wood, 0.19, by + H / 2, (-Z + zc) / 2, 0.02, H, Z + zc);
  box(I, M.wood, (X0 + X1) / 2, by + H - 0.005, (zc + Z) / 2, X1 - X0 - 0.02, 0.02, Z - zc); box(I, M.wood, (0.18 + X1) / 2, by + H - 0.005, (-Z + zc) / 2, X1 - 0.18, 0.02, Z + zc);
  rbox(I, M.fabric, -0.42, by + H + mt / 2, 0.17, 1.12, mt, 0.54, 0.045); rbox(I, M.fabric, -0.42, by + H + mt / 2, 0.65, 1.12, mt, 0.4, 0.045);
  rbox(I, M.fabric, 0.505, by + H + mt / 2, 0.38, 0.69, mt, 0.93, 0.045); rbox(I, M.fabric, 0.505, by + H + mt / 2, -0.475, 0.69, mt, 0.76, 0.045);
  // painel, tomadas e medidor solar
  rbox(I, M.cream, 0.172, 0.62, -0.38, 0.02, 0.17, 0.17, 0.008); box(I, M.black, 0.17, 0.66, -0.22, 0.03, 0.08, 0.11); box(I, M.black, 0.172, 0.62, -0.64, 0.02, 0.09, 0.2);
  // parede de revestimento 3D, prateleira e armários
  const tl = mesh(new THREE.PlaneGeometry(2 * Z, 0.3), new THREE.MeshStandardMaterial({ map: tri, roughness: 0.55 }), I, X1 - 0.004, 1.09, 0); tl.rotation.y = -Math.PI / 2;
  box(I, M.wood, X1 - 0.07, 1.25, 0, 0.14, 0.022, 2 * Z - 0.1);
  box(I, M.white, X1 - 0.16, 1.53, 0, 0.32, 0.3, 2 * Z - 0.02);
  for (const z of [-0.29, 0.29]) box(I, M.graphite, X1 - 0.323, 1.53, z, 0.004, 0.3, 0.004);
  for (const z of [-0.36, 0.0, 0.62]) mesh(new THREE.SphereGeometry(0.015, 12, 8), M.steel, I, X1 - 0.335, 1.43, z);
  // split na parede da frente
  rbox(I, M.cream, X0 + 0.15, 1.42, 0.36, 0.2, 0.27, 0.78, 0.05).material = M.white; box(I, M.black, X0 + 0.23, 1.3, 0.36, 0.06, 0.012, 0.66);
  // parte interna do climatizador e da claraboia saem junto com o teto
  rbox(roof, M.black, 0.2, 2.03, 0, 0.5, 0.05, 0.5, 0.03); rbox(roof, M.cream, -0.62, 1.98, 0, 0.42, 0.04, 0.42, 0.03); box(roof, mat(0x4a4038, { roughness: 0.2 }), -0.62, 1.957, 0, 0.3, 0.006, 0.3);
}

function kitchen(I) { // cozinha sob a tampa traseira: pia, fogão, frigobar, forno e armários
  const W = mat(0xcf8d4c, { roughness: 0.55 }), top = mat(0xf1efea, { roughness: 0.35 }), knob = (x, y, z) => mesh(new THREE.SphereGeometry(0.014, 12, 8), M.steel, I, x, y, z);
  box(I, W, 1.1, 0.545, 0, 0.44, 0.03, 1.7); // base
  box(I, W, 0.888, 1.55, 0, 0.008, 0.5, 1.7); box(I, top, 0.895, 1.17, 0.34, 0.01, 0.3, 1.0);
  // gabinete, portas e gaveta
  box(I, W, 1.08, 0.728, 0.35, 0.34, 0.345, 0.98); const f = 1.256;
  for (const [y, h, z, w] of [[0.78, 0.42, 0.66, 0.31], [0.78, 0.42, 0.34, 0.31], [0.7, 0.26, 0.015, 0.31], [0.92, 0.14, 0.015, 0.31]]) box(I, W, f, y, z, 0.014, h, w);
  knob(1.275, 0.93, 0.54); knob(1.275, 0.93, 0.46); knob(1.275, 0.79, 0.1); tube(I, M.steel, [[1.285, 0.95, -0.09], [1.285, 0.95, 0.12]], 0.007);
  // bancada com cuba embutida
  const c = new THREE.Shape([[-0.84, 0.9], [0.15, 0.9], [0.15, 1.28], [-0.84, 1.28]].map(a => new THREE.Vector2(...a))); c.holes.push(rr(-0.76, 0.97, 0.36, 0.25, 0.05, THREE.Path));
  const g = extr(c, 0.025), q = g.attributes.position; for (let i = 0; i < q.count; i++) q.setXYZ(i, q.getY(i), -q.getZ(i), -q.getX(i));
  g.computeVertexNormals(); mesh(g, Object.assign(top.clone(), { side: THREE.DoubleSide }), I, 0, 1.045, 0);
  const steel = mat(0xc4c7c9, { metalness: 0.75, roughness: 0.3, side: THREE.DoubleSide });
  box(I, steel, 1.095, 0.92, 0.58, 0.27, 0.008, 0.38); for (const [x, z, w, d] of [[0.965, 0.58, 0.006, 0.38], [1.225, 0.58, 0.006, 0.38], [1.095, 0.395, 0.27, 0.006], [1.095, 0.765, 0.27, 0.006]]) box(I, steel, x, 0.982, z, w, 0.128, d);
  mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.006, 18), M.black, I, 1.095, 0.927, 0.58);
  // fogão de 2 bocas
  box(I, steel, 1.08, 1.05, 0.08, 0.27, 0.012, 0.42); for (const z of [0.17, 0.0]) { const b = mesh(new THREE.CylinderGeometry(0.055, 0.06, 0.012, 24), M.alu, I, 1.08, 1.062, z); mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.014, 18), M.black, I, 1.08, 1.07, z); }
  for (const x of [1.0, 1.1]) mesh(new THREE.CylinderGeometry(0.014, 0.014, 0.03, 12), M.black, I, x, 1.07, -0.1);
  // frigobar, prateleira e forno
  rbox(I, mat(0xa9afb2, { metalness: 0.35, roughness: 0.4 }), 1.08, 0.93, -0.44, 0.33, 0.72, 0.48, 0.02); box(I, M.graphite, 1.248, 1.25, -0.44, 0.012, 0.012, 0.46);
  box(I, W, 1.06, 0.94, -0.76, 0.3, 0.74, 0.1); box(I, top, 1.06, 1.32, -0.49, 0.36, 0.022, 0.7);
  rbox(I, M.black, 1.02, 1.43, -0.46, 0.2, 0.19, 0.42, 0.03); box(I, new THREE.MeshPhysicalMaterial({ color: 0x59605f, roughness: 0.1, metalness: 0.3 }), 1.123, 1.435, -0.41, 0.006, 0.13, 0.27); for (const y of [1.39, 1.46]) { const k = mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.02, 14), M.steel, I, 1.128, y, -0.61); k.rotation.z = Math.PI / 2; }
  // armários de cima e varais
  box(I, W, 0.98, 1.45, 0.35, 0.18, 0.25, 0.98); for (const z of [0.6, 0.11]) { box(I, W, 1.076, 1.45, z, 0.012, 0.24, 0.475); knob(1.092, 1.36, z); }
  for (const y of [1.63, 1.68]) tube(I, mat(0x25a3c4), [[0.92, y, -0.8], [0.92, y, 0.8]], 0.004);
}

/* ---------- visualizador ---------- */
export function mount(el, onMarks = () => {}) { // onMarks recebe a posição na tela de cada marcador
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
  const cv = renderer.domElement; cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', 'Modelo 3D do mini trailer. Arraste para girar.'); el.append(cv);
  const scene = new THREE.Scene(), pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.03).texture; scene.environmentIntensity = 0.62;
  const key = new THREE.DirectionalLight(0xfff4de, 2.3); key.position.set(-3.5, 6, 4); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004; key.shadow.normalBias = 0.02; key.shadow.radius = 5;
  Object.assign(key.shadow.camera, { left: -3.6, right: 3.6, top: 3.6, bottom: -3.6, near: 1, far: 16 }); scene.add(key);
  const fill = new THREE.DirectionalLight(0xdfe9ff, 0.7); fill.position.set(4, 3, -5); scene.add(fill);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(9, 48), new THREE.ShadowMaterial({ opacity: 0.3 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  const t = buildTrailer(); scene.add(t.group);

  const cam = new THREE.PerspectiveCamera(32, 1, 0.05, 60), ctl = new OrbitControls(cam, cv);
  ctl.enableDamping = true; ctl.enablePan = false; ctl.enableZoom = false; ctl.minDistance = 0.4; ctl.maxDistance = 14; ctl.maxPolarAngle = 1.54;
  const EYE = 0.02, isIn = () => view === 'interior'; // por dentro, o alvo fica colado na câmera: arrastar olha em volta
  cv.style.touchAction = 'pan-y'; // no celular, deslizar na vertical continua rolando a página
  const V = { // posição, alvo, se a distância se ajusta à tela
    inicio: [[-4.6, 3.1, 5.6], [-0.45, 1.12, 0], 1], porta: [[-3.6, 2.7, -6.5], [-0.68, 1.12, 0], 1], frente: [[-7.4, 1.8, 0.9], [-0.4, 1.12, 0], 1],
    traseira: [[6.0, 2.2, 4.4], [-0.2, 1.12, 0], 1], cozinha: [[5.7, 1.55, 1.9], [1.0, 1.36, 0], 1], cima: [[-2.4, 6.2, -4.6], [-0.3, 0.95, 0], 1], interior: [[-0.72, 1.6, -0.74], [0.1, 1.12, 0.3], 0],
  };
  let anim = null, doorTo = 0, lidTo = 0, lidK = 0, roofTo = 0, roofK = 0, dirty = true, fit = 1, view = 'inicio', touched = false;
  const place = k => { const [p, a, f] = V[k], A = new THREE.Vector3(...a); return [new THREE.Vector3(...p).sub(A).multiplyScalar(f ? fit : 1).add(A), A]; };
  const go = (k, now) => {
    view = k; const [p, a] = place(k); cam.fov = isIn() ? 78 : 32; cam.updateProjectionMatrix();
    if (isIn()) a.sub(p).setLength(EYE).add(p);
    ctl.minDistance = isIn() ? EYE / 2 : 0.4; ctl.maxPolarAngle = isIn() ? 2.9 : 1.54; ctl.rotateSpeed = isIn() ? -0.45 : 1;
    if (now || calm) { cam.position.copy(p); ctl.target.copy(a); anim = null; } else anim = { p0: cam.position.clone(), a0: ctl.target.clone(), p, a, t: 0 }; dirty = true;
  };
  const size = () => {
    const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return; renderer.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
    fit = Math.max(0.72, 1.14 / cam.aspect); if (!touched) go(view, true); dirty = true;
  };
  new ResizeObserver(size).observe(el); size();
  ctl.addEventListener('start', () => { touched = true; anim = null; }); ctl.addEventListener('change', () => { dirty = true; });
  let seen = true; new IntersectionObserver(e => { seen = e[0].isIntersecting; dirty = true; }).observe(el);
  // marcadores: projeta na tela e testa se há algo na frente
  let marks = [], lastRay = 0, moved = true; const ray = new THREE.Raycaster(), tmp = new THREE.Vector3();
  const project = now => {
    if (moved && now - lastRay > 140 && !anim) {
      lastRay = now; moved = false; const list = []; t.group.traverseVisible(o => { if (o.isMesh && !o.material.transparent) list.push(o); });
      for (const m of marks) { tmp.copy(m.v3).sub(cam.position); const d = tmp.length(); ray.set(cam.position, tmp.normalize()); ray.far = d - 0.03; m.free = !(m.teto && !t.roof.visible) && !ray.intersectObjects(list, false).length; }
    }
    onMarks(marks.map(m => { tmp.copy(m.v3).project(cam); return { x: (tmp.x + 1) / 2 * el.clientWidth, y: (1 - tmp.y) / 2 * el.clientHeight, on: !anim && m.free && tmp.z < 1 && Math.abs(tmp.x) < 0.97 && Math.abs(tmp.y) < 0.95 }; }));
  };
  const clock = new THREE.Clock(); let spin = calm ? 0 : 1;
  renderer.setAnimationLoop(() => {
    const dt = Math.min(clock.getDelta(), 0.05); if (!seen) return;
    if (anim) { anim.t = Math.min(1, anim.t + dt / 0.9); const e = 1 - (1 - anim.t) ** 3; cam.position.lerpVectors(anim.p0, anim.p, e); ctl.target.lerpVectors(anim.a0, anim.a, e); if (anim.t === 1) anim = null; dirty = true; }
    ctl.autoRotate = !!spin && !touched && !anim; ctl.autoRotateSpeed = 0.7; ctl.update();
    const d = t.door.rotation, step = calm ? 1 : dt * 4;
    if (Math.abs(d.y - doorTo) > 0.002) { d.y += (doorTo - d.y) * Math.min(1, step); dirty = true; }
    if (Math.abs(roofK - roofTo) > 0.002) { roofK += (roofTo - roofK) * Math.min(1, step); t.roof.position.y = roofK * 2.6; t.roof.visible = roofK < 0.93; dirty = true; }
    if (Math.abs(lidK - lidTo) > 0.002) { lidK += (lidTo - lidK) * Math.min(1, step); t.setHatch(lidK); dirty = true; }
    const now = performance.now(); if (dirty) { dirty = false; moved = true; renderer.render(scene, cam); project(now); } else if (moved) project(now);
  });
  return {
    view(k) { touched = true; lidTo = k === 'cozinha' ? 0.92 : 0; if (k === 'interior') this.door(true); if (k === 'interior' || k === 'cozinha') this.roof(false); go(k); },
    door(o) { doorTo = o ? 2.3 : 0; dirty = true; }, roof(o) { roofTo = o ? 1 : 0; t.roof.visible = true; dirty = true; },
    hold() { touched = true; }, // para o giro automático
    marks(list) { marks = list.map(m => ({ ...m, v3: new THREE.Vector3(...m.p), free: false })); dirty = true; },
    look(p) { // por dentro: vira o olhar para o ponto
      touched = true; const a = new THREE.Vector3(...p).sub(cam.position).setLength(EYE).add(cam.position);
      if (calm) ctl.target.copy(a); else anim = { p0: cam.position.clone(), a0: ctl.target.clone(), p: cam.position.clone(), a, t: 0 }; dirty = true;
    },
    zoom(f) { touched = true; if (isIn()) { cam.fov = Math.min(88, Math.max(38, cam.fov * f)); cam.updateProjectionMatrix(); dirty = true; return; } const v = cam.position.clone().sub(ctl.target); v.setLength(Math.min(13, Math.max(0.5, v.length() * f))); cam.position.copy(ctl.target).add(v); dirty = true; },
  };
}
