'use strict';
/* 펜슬 마인드맵 — 타이핑 + 애플펜슬 필기 마인드맵 (PWA, 기기 안에 저장) */
const APP_VERSION = '1.0.0';
const $ = id => document.getElementById(id);
const BR = ['#e8590c', '#2f9e44', '#1971c2', '#9c36b5', '#e03131', '#0c8599', '#f08c00', '#5c7cfa'];
const PENC = ['#1d1d1f', '#1c62d6', '#d6336c', '#2b8a3e', '#e8590c'];
const PENW = [2, 4, 7];
const HG = 46, VG = 14, INK_K = 0.45, PAD_W = 1.6;
const ls = {
  get(k) { try { return JSON.parse(localStorage.getItem('mm:' + k)); } catch { return null; } },
  set(k, v) { localStorage.setItem('mm:' + k, JSON.stringify(v)); },
};
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const r1 = v => Math.round(v * 10) / 10;
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
function mixHex(a, b, t) { // a를 t만큼, b를 1-t만큼 섞음
  const p = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const A = p(a), B = p(b);
  return '#' + A.map((v, i) => Math.round(v * t + B[i] * (1 - t)).toString(16).padStart(2, '0')).join('');
}
let toastT;
function toast(msg) { const t = $('toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove('on'), 2000); }

/* ================= 저장소 (IndexedDB) ================= */
let dbp;
function db() {
  return dbp ||= new Promise((res, rej) => {
    const r = indexedDB.open('pencil-mindmap', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('maps', {keyPath: 'id'});
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
}
async function tx(mode, fn) {
  const d = await db();
  return new Promise((res, rej) => {
    const t = d.transaction('maps', mode); const q = fn(t.objectStore('maps'));
    t.oncomplete = () => res(q && q.result); t.onerror = () => rej(t.error);
  });
}
const dbAll = () => tx('readonly', s => s.getAll());
const dbGet = id => tx('readonly', s => s.get(id));
const dbPut = m => tx('readwrite', s => s.put(m));
const dbDel = id => tx('readwrite', s => s.delete(id));

/* ================= 상태 ================= */
let cur = null, sel = null, editing = null, editNew = false, editOrig = '', editSnap = null;
let mode = 'edit', view = {x: 0, y: 0, k: 1};
let CH = new Map(), INF = new Map();
const els = new Map(), sz = new Map();
let undoS = [], redoS = [];
let pen = {c: PENC[0], z: 1, t: 'pen', ...(ls.get('pen') || {})};
let pendingEdit = null;

const titleOf = m => m.named ? m.name : ((m.nodes[m.root]?.t || '').split('\n')[0].trim() || (m.nodes[m.root]?.ink ? '손글씨 마인드맵' : '새 마인드맵'));

/* ================= 목록 화면 ================= */
function preview(m) {
  const ns = Object.values(m.nodes); if (!ns.length) return '';
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const n of ns) { x0 = Math.min(x0, n.x); y0 = Math.min(y0, n.y); x1 = Math.max(x1, n.x); y1 = Math.max(y1, n.y); }
  const pad = 80; x0 -= pad; y0 -= pad / 2; x1 += pad; y1 += pad / 2;
  const w = Math.max(x1 - x0, 400), h = Math.max(y1 - y0, 200), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
  let out = '';
  for (const n of ns) { const p = m.nodes[n.p]; if (p) out += `<line x1="${p.x}" y1="${p.y}" x2="${n.x}" y2="${n.y}" stroke="#c9c5bb" stroke-width="2" vector-effect="non-scaling-stroke"/>`; }
  for (const n of ns) out += n.id === m.root
    ? `<rect x="${n.x - 50}" y="${n.y - 18}" width="100" height="36" rx="12" fill="#2b2f36"/>`
    : `<rect x="${n.x - 36}" y="${n.y - 12}" width="72" height="24" rx="8" fill="#fff" stroke="#9aa0a6" stroke-width="1.5" vector-effect="non-scaling-stroke"/>`;
  return `<svg viewBox="${cx - w / 2} ${cy - h / 2} ${w} ${h}" preserveAspectRatio="xMidYMid meet">${out}</svg>`;
}
const fmtDate = t => { const d = new Date(t); return `${d.getFullYear()}.${d.getMonth() + 1}.${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; };
async function showHome() {
  finishEdit(true); flush();
  cur = null; $('editor').hidden = true; $('home').hidden = false;
  const maps = (await dbAll()).sort((a, b) => b.updated - a.updated);
  const list = $('mapList');
  if (!maps.length) { list.innerHTML = '<p class="empty">아직 마인드맵이 없습니다. <b>＋ 새 마인드맵</b>을 눌러 시작하세요.</p>'; return; }
  list.innerHTML = maps.map(m => `<div class="card" data-id="${m.id}"><div class="cprev">${preview(m)}</div>
    <div class="cinfo"><b>${esc(titleOf(m))}</b><small>${fmtDate(m.updated)} · 주제 ${Object.keys(m.nodes).length}개</small></div>
    <button class="cdel" data-del="${m.id}">삭제</button></div>`).join('');
}
$('mapList').addEventListener('click', async e => {
  const del = e.target.closest('[data-del]');
  if (del) {
    const m = await dbGet(del.dataset.del); if (!m) return;
    if (!confirm(`'${titleOf(m)}' 마인드맵을 삭제할까요? 되돌릴 수 없습니다.`)) return;
    await dbDel(m.id); showHome(); return;
  }
  const c = e.target.closest('.card'); if (c) location.hash = 'm-' + c.dataset.id;
});
function newMapObj() {
  const id = uid(), rid = uid();
  return {id, name: '', named: false, created: Date.now(), updated: Date.now(), root: rid, auto: true,
    nodes: {[rid]: {id: rid, p: null, x: 0, y: 0, t: '', o: 0}}, ink: [], view: null};
}
$('newMap').onclick = async () => {
  const m = newMapObj(); await dbPut(m);
  pendingEdit = m.root; location.hash = 'm-' + m.id;
};
$('importBtn').onclick = () => $('importFile').click();
$('importFile').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  try {
    const m = JSON.parse(await f.text());
    if (!m || typeof m.nodes !== 'object' || !m.nodes[m.root]) throw new Error('마인드맵 파일이 아닙니다');
    m.id = uid(); m.updated = Date.now(); m.ink ||= []; m.view = null;
    await dbPut(m); toast('가져왔습니다'); showHome();
  } catch (err) { alert('가져오기 실패: ' + err.message); }
};

/* ================= 라우팅 ================= */
async function route() {
  const h = location.hash.slice(1);
  if (h.startsWith('m-')) { const m = await dbGet(h.slice(2)); if (m) return openMap(m); }
  showHome();
}
window.addEventListener('hashchange', route);
$('back').onclick = () => { location.hash = ''; };

function openMap(m) {
  finishEdit(true);
  for (const n of Object.values(m.nodes)) if (n.p && !m.nodes[n.p]) n.p = null; // 끊긴 연결 정리
  cur = m; sel = null; undoS = []; redoS = []; setMode('edit', true);
  $('home').hidden = true; $('editor').hidden = false; $('moreMenu').hidden = true; $('colorFly').hidden = true;
  for (const el of els.values()) el.remove(); els.clear(); sz.clear();
  render();
  if (m.view) { view = {...m.view}; applyView(); } else fit();
  if (pendingEdit && m.nodes[pendingEdit]) { sel = pendingEdit; render(); startEdit(pendingEdit, false); }
  pendingEdit = null;
}

/* ================= 트리 계산 ================= */
function index() {
  const M = new Map();
  for (const n of Object.values(cur.nodes)) if (n.p) { if (!M.has(n.p)) M.set(n.p, []); M.get(n.p).push(n); }
  for (const a of M.values()) a.sort((x, y) => x.o - y.o);
  return M;
}
const tops = () => Object.values(cur.nodes).filter(n => !n.p).sort((a, b) => (a.id === cur.root ? -1 : b.id === cur.root ? 1 : 0));
function info() {
  const I = new Map();
  const walk = (id, d, col, side, hid) => {
    const n = cur.nodes[id], c = n.c || col;
    I.set(id, {d, col: c, side, hid});
    (CH.get(id) || []).forEach((k, i) => walk(k.id, d + 1, d === 0 ? BR[i % BR.length] : c, d === 0 ? (k.s || 1) : side, hid || !!n.f));
  };
  let fi = 0;
  for (const t of tops()) {
    if (t.id === cur.root) walk(t.id, 0, '#2b2f36', 1, false);
    else walk(t.id, 1, BR[(fi++ + 3) % BR.length], 1, false); // 따로 떨어진 주제
  }
  return I;
}
function subtree(id) {
  const M = index(), out = [];
  const go = i => { out.push(i); (M.get(i) || []).forEach(k => go(k.id)); };
  go(id); return out;
}
const nextOrder = pid => Math.max(-1, ...(index().get(pid) || []).map(k => k.o)) + 1;

/* ================= 그리기 ================= */
function render() {
  if (!cur) return;
  CH = index(); INF = info();
  syncEls(); measure();
  if (cur.auto) layoutAll();
  position(); drawLinks(); drawInk(); updateBars();
  $('mapTitle').textContent = titleOf(cur);
}
function syncEls() {
  const layer = $('nodes'), seen = new Set();
  for (const n of Object.values(cur.nodes)) {
    const inf = INF.get(n.id); if (!inf) continue;
    seen.add(n.id);
    let el = els.get(n.id);
    if (!el) {
      el = document.createElement('div'); el.dataset.id = n.id;
      el.innerHTML = '<div class="tx"></div><div class="ik"></div><button class="fold" tabindex="-1"></button>';
      layer.appendChild(el); els.set(n.id, el);
    }
    el.hidden = inf.hid;
    const nk = CH.get(n.id)?.length || 0;
    const cls = 'node d' + Math.min(inf.d, 3) + (sel === n.id ? ' sel' : '') + (editing === n.id ? ' editing' : '') + (inf.side < 0 ? ' left' : '');
    if (el.className !== cls) el.className = cls;
    el.style.setProperty('--c', inf.col);
    el.style.setProperty('--bd', mixHex(inf.col, '#ffffff', 0.5));
    el.style.setProperty('--bg1', mixHex(inf.col, '#ffffff', 0.12));
    const tx = el.children[0];
    if (editing !== n.id) { const t = n.t || ''; if (tx.textContent !== t) tx.textContent = t; tx.classList.toggle('ph', !t && !n.ink); }
    const ik = el.children[1], key = n.ink ? String(n.ink.v) : '';
    if (ik.dataset.v !== key) { ik.dataset.v = key; ik.innerHTML = n.ink ? inkSVG(n.ink) : ''; }
    const fb = el.children[2]; fb.hidden = !(n.f && nk); fb.textContent = nk;
  }
  for (const [id, el] of els) if (!seen.has(id)) { el.remove(); els.delete(id); sz.delete(id); }
}
function measure(only) {
  for (const [id, el] of els) { if (only && id !== only) continue; if (!el.hidden) sz.set(id, {w: el.offsetWidth, h: el.offsetHeight}); }
}
function position() {
  for (const [id, el] of els) {
    const n = cur.nodes[id], s = sz.get(id); if (!n || !s || el.hidden) continue;
    el.style.transform = `translate(${r1(n.x - s.w / 2)}px,${r1(n.y - s.h / 2)}px)`;
  }
}
function layoutAll() {
  const H = new Map();
  const kidsOf = n => n.f ? [] : (CH.get(n.id) || []);
  const subH = id => {
    if (H.has(id)) return H.get(id);
    const n = cur.nodes[id], s = sz.get(id) || {w: 80, h: 32}, ks = kidsOf(n);
    let h = ks.length ? ks.reduce((a, k) => a + subH(k.id), 0) + VG * (ks.length - 1) : 0;
    h = Math.max(h, s.h); H.set(id, h); return h;
  };
  const place = (id, ks, side) => {
    const n = cur.nodes[id], s = sz.get(id) || {w: 80, h: 32};
    const tot = ks.reduce((a, k) => a + subH(k.id), 0) + VG * Math.max(0, ks.length - 1);
    let y = n.y - tot / 2;
    for (const k of ks) {
      const kh = subH(k.id), ks2 = sz.get(k.id) || {w: 80, h: 32};
      k.y = r1(y + kh / 2); k.x = r1(n.x + side * (s.w / 2 + HG + ks2.w / 2));
      place(k.id, kidsOf(k), side); y += kh + VG;
    }
  };
  for (const t of tops()) {
    const ks = kidsOf(t);
    if (t.id === cur.root) { place(t.id, ks.filter(k => (k.s || 1) > 0), 1); place(t.id, ks.filter(k => (k.s || 1) < 0), -1); }
    else place(t.id, ks, 1);
  }
}
function linkPath(n) {
  const p = cur.nodes[n.p], ps = sz.get(p.id), cs = sz.get(n.id);
  const side = Math.sign(n.x - p.x) || 1;
  const x1 = p.x + side * ps.w / 2, y1 = p.y, x2 = n.x - side * cs.w / 2, y2 = n.y, mx = (x1 + x2) / 2;
  return `M${r1(x1)} ${r1(y1)}C${r1(mx)} ${r1(y1)} ${r1(mx)} ${r1(y2)} ${r1(x2)} ${r1(y2)}`;
}
function drawLinks() {
  const out = [];
  for (const n of Object.values(cur.nodes)) {
    if (!n.p) continue;
    const inf = INF.get(n.id); if (!inf || inf.hid || !sz.get(n.id) || !sz.get(n.p)) continue;
    const w = inf.d === 1 ? 4 : inf.d === 2 ? 2.6 : 1.8;
    out.push(`<path d="${linkPath(n)}" stroke="${inf.col}" stroke-width="${w}"/>`);
  }
  $('links').innerHTML = out.join('');
}

/* ---------- 펜 획 → 굵기가 변하는 외곽선 ---------- */
function strokePath(s) {
  const P = s.p, n = P.length / 3, base = s.h ? s.w * 3 : s.w;
  const rad = i => s.h ? base / 2 : base / 2 * (0.35 + 0.65 * Math.min(1, (P[i * 3 + 2] ?? 50) / 100 * 1.4));
  const f = v => Math.round(v * 10) / 10;
  if (n < 2) { const r = rad(0); return `M${f(P[0] - r)} ${f(P[1])}a${f(r)} ${f(r)} 0 1 0 ${f(2 * r)} 0a${f(r)} ${f(r)} 0 1 0 ${f(-2 * r)} 0Z`; }
  const X = [], Y = [], R = [];
  for (let i = 0; i < n; i++) {
    if (i === 0 || i === n - 1) { X.push(P[i * 3]); Y.push(P[i * 3 + 1]); }
    else { X.push((P[i * 3 - 3] + 2 * P[i * 3] + P[i * 3 + 3]) / 4); Y.push((P[i * 3 - 2] + 2 * P[i * 3 + 1] + P[i * 3 + 4]) / 4); }
    R.push(rad(i));
  }
  for (let i = 1; i < n - 1; i++) R[i] = (R[i - 1] + 2 * R[i] + R[i + 1]) / 4;
  const L = [], Rt = [];
  for (let i = 0; i < n; i++) {
    const a = Math.max(0, i - 1), b = Math.min(n - 1, i + 1);
    const dx = X[b] - X[a], dy = Y[b] - Y[a], len = Math.hypot(dx, dy) || 1, nx = -dy / len, ny = dx / len;
    L.push([X[i] + nx * R[i], Y[i] + ny * R[i]]); Rt.push([X[i] - nx * R[i], Y[i] - ny * R[i]]);
  }
  let d = `M${f(L[0][0])} ${f(L[0][1])}`;
  const side = A => {
    for (let i = 1; i < A.length - 1; i++) d += `Q${f(A[i][0])} ${f(A[i][1])} ${f((A[i][0] + A[i + 1][0]) / 2)} ${f((A[i][1] + A[i + 1][1]) / 2)}`;
    d += `L${f(A[A.length - 1][0])} ${f(A[A.length - 1][1])}`;
  };
  side(L);
  const re = f(R[n - 1]); d += s.h ? `L${f(Rt[n - 1][0])} ${f(Rt[n - 1][1])}` : `A${re} ${re} 0 0 0 ${f(Rt[n - 1][0])} ${f(Rt[n - 1][1])}`;
  side(Rt.slice().reverse());
  const rs = f(R[0]); d += s.h ? 'Z' : `A${rs} ${rs} 0 0 0 ${f(L[0][0])} ${f(L[0][1])}Z`;
  return d;
}
const strokeEl = s => `<path d="${strokePath(s)}" fill="${s.c}"${s.h ? ' fill-opacity=".35"' : ''}/>`;
const inkSVG = ink => `<svg viewBox="0 0 ${ink.w} ${ink.h}" width="${r1(ink.w * INK_K)}" height="${r1(ink.h * INK_K)}">${ink.s.map(strokeEl).join('')}</svg>`;
function drawInk() { $('inkLayer').innerHTML = cur.ink.map(strokeEl).join('') + '<path id="liveInk"/>'; }

/* ================= 화면 이동·확대 ================= */
const stage = $('stage');
function applyView() { $('world').style.transform = `translate(${r1(view.x)}px,${r1(view.y)}px) scale(${view.k})`; }
let viewT;
function saveViewSoon() { if (!cur) return; cur.view = {...view}; clearTimeout(viewT); const m = cur; viewT = setTimeout(() => dbPut(m).catch(() => {}), 800); }
function bounds() {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [id, el] of els) {
    if (el.hidden) continue; const n = cur.nodes[id], s = sz.get(id); if (!n || !s) continue;
    x0 = Math.min(x0, n.x - s.w / 2); y0 = Math.min(y0, n.y - s.h / 2); x1 = Math.max(x1, n.x + s.w / 2); y1 = Math.max(y1, n.y + s.h / 2);
  }
  for (const s of cur.ink) for (let i = 0; i < s.p.length; i += 3) {
    x0 = Math.min(x0, s.p[i]); y0 = Math.min(y0, s.p[i + 1]); x1 = Math.max(x1, s.p[i]); y1 = Math.max(y1, s.p[i + 1]);
  }
  return isFinite(x0) ? {x0, y0, x1, y1} : null;
}
const TOP = 112; // 위쪽 도구 막대에 가리는 높이
function fit() {
  const r = stage.getBoundingClientRect(), b = bounds();
  const W = r.width, H = r.height - TOP;
  if (!b) { view = {x: W / 2, y: TOP + H / 2, k: 1}; applyView(); return; }
  const bw = b.x1 - b.x0 + 80, bh = b.y1 - b.y0 + 80;
  const k = Math.max(0.15, Math.min(1.3, W / bw, H / bh));
  view = {k, x: W / 2 - (b.x0 + b.x1) / 2 * k, y: TOP + H / 2 - (b.y0 + b.y1) / 2 * k};
  applyView(); saveViewSoon();
}
function ensureVisible(id) {
  const n = cur.nodes[id], s = sz.get(id); if (!n || !s) return;
  const r = stage.getBoundingClientRect();
  const sx0 = (n.x - s.w / 2) * view.k + view.x, sx1 = (n.x + s.w / 2) * view.k + view.x;
  const sy0 = (n.y - s.h / 2) * view.k + view.y, sy1 = (n.y + s.h / 2) * view.k + view.y;
  let dx = 0, dy = 0;
  if (sx1 > r.width - 30) dx = r.width - 30 - sx1; if (sx0 + dx < 30) dx = 30 - sx0;
  if (sy1 > r.height * 0.55) dy = r.height * 0.55 - sy1; if (sy0 + dy < TOP + 10) dy = TOP + 10 - sy0;
  if (dx || dy) { view.x += dx; view.y += dy; applyView(); saveViewSoon(); }
}
function zoomAt(cx, cy, f) {
  const r = stage.getBoundingClientRect(), k = Math.max(0.15, Math.min(4, view.k * f));
  const wx = (cx - r.left - view.x) / view.k, wy = (cy - r.top - view.y) / view.k;
  view = {k, x: cx - r.left - wx * k, y: cy - r.top - wy * k}; applyView();
}
const toWorld = (cx, cy) => { const r = stage.getBoundingClientRect(); return [(cx - r.left - view.x) / view.k, (cy - r.top - view.y) / view.k]; };
function hitNode(wx, wy, skip) {
  let hit = null;
  for (const [id, el] of els) {
    if (el.hidden || skip?.has(id)) continue; const n = cur.nodes[id], s = sz.get(id); if (!s) continue;
    if (Math.abs(wx - n.x) <= s.w / 2 + 4 && Math.abs(wy - n.y) <= s.h / 2 + 4) hit = id;
  }
  return hit;
}

/* ================= 되돌리기 · 저장 ================= */
const snap = () => JSON.stringify({n: cur.nodes, i: cur.ink, a: cur.auto});
function mark() { undoS.push(snap()); if (undoS.length > 100) undoS.shift(); redoS = []; updateUndo(); }
function restore(s) {
  const o = JSON.parse(s); cur.nodes = o.n; cur.ink = o.i; cur.auto = o.a;
  if (sel && !cur.nodes[sel]) sel = null; render(); save();
}
function undo() { finishEdit(true); if (!undoS.length) return; redoS.push(snap()); restore(undoS.pop()); updateUndo(); }
function redo() { finishEdit(true); if (!redoS.length) return; undoS.push(snap()); restore(redoS.pop()); updateUndo(); }
function updateUndo() { $('undo').disabled = !undoS.length; $('redo').disabled = !redoS.length; $('autoBtn').classList.toggle('on', !!cur?.auto); }
let saveT;
function save() {
  if (!cur) return; cur.updated = Date.now(); if (!cur.named) cur.name = titleOf(cur);
  clearTimeout(saveT); const m = cur;
  saveT = setTimeout(() => { saveT = null; dbPut(m).catch(e => toast('저장 실패: ' + e.message)); }, 300);
  updateUndo();
}
function flush() { if (saveT && cur) { clearTimeout(saveT); saveT = null; dbPut(cur).catch(() => {}); } }
document.addEventListener('visibilitychange', () => { if (document.hidden) { finishEdit(true); flush(); } });
window.addEventListener('pagehide', () => { finishEdit(true); flush(); });

/* ================= 주제 추가·편집 ================= */
function pickSide() {
  let r = 0, l = 0;
  for (const k of index().get(cur.root) || []) { const c = subtree(k.id).length; if ((k.s || 1) > 0) r += c; else l += c; }
  return r <= l ? 1 : -1;
}
function placeFree(n) {
  const p = cur.nodes[n.p], ps = sz.get(p.id), s = sz.get(n.id); if (!ps || !s) return;
  const side = p.id === cur.root ? (n.s || 1) : (INF.get(p.id)?.side || 1);
  const sibs = (index().get(p.id) || []).filter(k => k.id !== n.id && !els.get(k.id)?.hidden && Math.sign(k.x - p.x) === side);
  n.x = r1(p.x + side * (ps.w / 2 + HG + s.w / 2));
  n.y = sibs.length ? r1(Math.max(...sibs.map(k => k.y + (sz.get(k.id)?.h || 30) / 2)) + VG + s.h / 2) : p.y;
}
function addNode(pid, o, s) {
  const p = cur.nodes[pid], id = uid();
  const n = {id, p: pid, x: p.x, y: p.y, t: '', o};
  if (pid === cur.root) n.s = s || pickSide();
  cur.nodes[id] = n; sel = id;
  render();
  if (!cur.auto) { placeFree(n); position(); drawLinks(); }
  ensureVisible(id);
  return id;
}
function addChild(pid, viaPad) {
  finishEdit(true); if (!cur.nodes[pid]) return;
  mark(); const p = cur.nodes[pid]; if (p.f) p.f = false;
  const id = addNode(pid, nextOrder(pid));
  save(); if (viaPad) openPad(id, true); else startEdit(id, true);
}
function addSibling(id) {
  finishEdit(true); const n = cur.nodes[id]; if (!n) return;
  if (!n.p) return addChild(id);
  mark();
  const nid = addNode(n.p, n.o + 0.5, n.s);
  (index().get(n.p) || []).forEach((k, i) => { k.o = i; });
  render(); save(); startEdit(nid, true);
}
function addFloating(wx, wy) {
  mark(); const id = uid();
  cur.nodes[id] = {id, p: null, x: r1(wx), y: r1(wy), t: '', o: 0};
  sel = id; render(); save(); startEdit(id, true);
}
function delNode(id) {
  finishEdit(true);
  if (id === cur.root) { toast('중심 주제는 지울 수 없어요'); return; }
  const n = cur.nodes[id]; if (!n) return;
  mark(); for (const k of subtree(id)) delete cur.nodes[k];
  sel = n.p && cur.nodes[n.p] ? n.p : null; render(); save();
}
function toggleFold(id) {
  const n = cur.nodes[id]; if (!n || !(index().get(id) || []).length) return;
  mark(); n.f = !n.f; render(); save();
}
function select(id) { if (sel === id) return; sel = id; $('colorFly').hidden = true; render(); }

const CE = (() => { const d = document.createElement('div'); d.contentEditable = 'plaintext-only'; return d.contentEditable === 'plaintext-only' ? 'plaintext-only' : 'true'; })();
function startEdit(id, isNew, selectAll) {
  if (editing) finishEdit(true);
  const el = els.get(id); if (!el || !cur.nodes[id]) return;
  editing = id; editNew = !!isNew; editOrig = cur.nodes[id].t || ''; editSnap = snap();
  sel = id; el.classList.add('editing'); el.classList.add('sel');
  const tx = el.children[0]; tx.classList.remove('ph'); tx.contentEditable = CE; tx.focus();
  const r = document.createRange(); r.selectNodeContents(tx); if (!selectAll) r.collapse(false);
  const s = getSelection(); s.removeAllRanges(); s.addRange(r);
  updateBars();
}
function finishEdit(keepEmpty) {
  if (!editing) return;
  const id = editing, el = els.get(id); editing = null;
  if (!el) return;
  const tx = el.children[0]; tx.contentEditable = 'false'; el.classList.remove('editing');
  if (document.activeElement === tx) tx.blur();
  const n = cur?.nodes[id]; if (!n) return;
  n.t = tx.innerText.replace(/^\s+|\s+$/g, ''); tx.textContent = n.t;
  if (editNew && !n.t && !n.ink && !keepEmpty && id !== cur.root) {
    delete cur.nodes[id]; undoS.pop(); if (sel === id) sel = n.p || null;
  } else if (!editNew && n.t !== editOrig) { undoS.push(editSnap); redoS = []; }
  render(); save();
}
const nodesEl = $('nodes');
nodesEl.addEventListener('input', e => {
  if (!editing || !e.target.classList.contains('tx')) return;
  cur.nodes[editing].t = e.target.innerText;
  measure(editing); if (cur.auto) layoutAll(); position(); drawLinks(); ensureVisible(editing);
});
nodesEl.addEventListener('keydown', e => {
  if (!editing || !e.target.classList.contains('tx')) return;
  if (e.isComposing || e.keyCode === 229) return; // 한글 조합 중
  const id = editing;
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); finishEdit(); }
  else if (e.key === 'Tab') { e.preventDefault(); finishEdit(); if (cur.nodes[id]) (e.shiftKey ? addSibling(id) : addChild(id)); }
  else if (e.key === 'Escape') { e.preventDefault(); finishEdit(); }
  e.stopPropagation();
});
nodesEl.addEventListener('focusout', e => { if (editing && e.target.classList.contains('tx')) finishEdit(true); });
nodesEl.addEventListener('click', e => { const f = e.target.closest('.fold'); if (f) toggleFold(f.parentElement.dataset.id); });

/* ================= 도구 막대 ================= */
function updateBars() {
  const show = mode === 'edit' && sel && cur?.nodes[sel];
  $('nodeBar').hidden = !show; $('inkBar').hidden = mode !== 'ink';
  if (!show) { $('colorFly').hidden = true; return; }
  const n = cur.nodes[sel], k = CH.get(sel)?.length || 0;
  $('nbSib').disabled = !n.p;
  $('nbColor').hidden = sel === cur.root;
  $('nbFold').hidden = !k; $('nbFold').textContent = n.f ? `펼치기 (${k})` : '접기';
  $('nbColorDot').style.background = INF.get(sel)?.col || '#888';
  $('nbDel').disabled = sel === cur.root;
}
// 도구 막대를 눌러도 글자 입력이 끊기지 않게
for (const b of ['nodeBar', 'colorFly']) { $(b).addEventListener('pointerdown', e => e.preventDefault()); $(b).addEventListener('mousedown', e => e.preventDefault()); }
$('nbChild').onclick = () => sel && addChild(sel);
$('nbSib').onclick = () => sel && addSibling(sel);
$('nbText').onclick = () => { if (!sel) return; if (editing === sel) finishEdit(true); else startEdit(sel, false); };
$('nbInk').onclick = () => {
  if (!sel) return; const id = sel, wasNew = editing === id && editNew;
  finishEdit(true); const n = cur.nodes[id]; if (!n) return;
  openPad(id, wasNew && !n.t && !n.ink);
};
$('nbFold').onclick = () => sel && toggleFold(sel);
$('nbDel').onclick = () => sel && delNode(sel);
$('nbColor').onclick = e => {
  const f = $('colorFly');
  if (!f.hidden) { f.hidden = true; return; }
  f.innerHTML = BR.map(c => `<button data-c="${c}" style="background:${c}"></button>`).join('') + '<button data-c="" title="기본 색" style="background:#fff;font-size:12px">기본</button>';
  const r = e.currentTarget.getBoundingClientRect();
  f.hidden = false; f.style.top = (r.bottom + 8) + 'px'; f.style.left = Math.max(8, Math.min(innerWidth - f.offsetWidth - 8, r.left + r.width / 2 - f.offsetWidth / 2)) + 'px';
};
$('colorFly').addEventListener('click', e => {
  const b = e.target.closest('[data-c]'); if (!b || !sel) return;
  mark(); const n = cur.nodes[sel]; if (b.dataset.c) n.c = b.dataset.c; else delete n.c;
  $('colorFly').hidden = true; render(); save();
});

function setMode(m, quiet) {
  mode = m; if (m === 'ink') finishEdit(true);
  document.querySelectorAll('#modeSeg button').forEach(b => b.classList.toggle('on', b.dataset.m === m));
  renderPenBars(); if (!quiet) updateBars(); else { $('inkBar').hidden = m !== 'ink'; $('nodeBar').hidden = true; }
}
$('modeSeg').addEventListener('click', e => { const b = e.target.closest('[data-m]'); if (b) setMode(b.dataset.m); });
$('undo').onclick = undo; $('redo').onclick = redo;
$('autoBtn').onclick = () => {
  finishEdit(true); mark(); cur.auto = !cur.auto; render(); save();
  toast(cur.auto ? '자동 정렬: 주제가 가지런히 놓입니다' : '자유 배치: 끌어서 원하는 곳에 둘 수 있어요');
};
$('fitBtn').onclick = fit;
$('moreBtn').onclick = () => { $('moreMenu').hidden = !$('moreMenu').hidden; $('mVer').textContent = '펜슬 마인드맵 v' + APP_VERSION; };
document.addEventListener('pointerdown', e => {
  if (!$('moreMenu').hidden && !e.target.closest('#moreMenu,#moreBtn')) $('moreMenu').hidden = true;
  if (!$('colorFly').hidden && !e.target.closest('#colorFly,#nbColor')) $('colorFly').hidden = true;
}, true);
function rename() {
  const v = prompt('마인드맵 이름 (비우면 중심 주제를 이름으로 씁니다)', titleOf(cur)); if (v === null) return;
  cur.named = !!v.trim(); cur.name = v.trim(); render(); save();
}
$('mapTitle').onclick = rename;
$('mRename').onclick = () => { $('moreMenu').hidden = true; rename(); };
$('mClearInk').onclick = () => {
  $('moreMenu').hidden = true; if (!cur.ink.length) return toast('지울 자유 필기가 없습니다');
  mark(); cur.ink = []; drawInk(); save(); toast('자유 필기를 지웠습니다 (↶로 되돌리기)');
};

/* 펜 막대 (필기 모드 · 손글씨 창 공용) */
function penBarHTML() {
  return PENC.map(c => `<button class="pc${pen.c === c ? ' on' : ''}" data-pc="${c}" style="--pc:${c}" title="색"><i></i></button>`).join('')
    + '<span class="vsep"></span>'
    + PENW.map((w, i) => `<button class="pz${pen.z === i ? ' on' : ''}" data-pz="${i}" title="굵기"><i style="width:${4 + i * 4}px;height:${4 + i * 4}px"></i></button>`).join('')
    + '<span class="vsep"></span>'
    + [['pen', '펜'], ['hl', '형광펜'], ['er', '지우개']].map(([t, l]) => `<button class="${pen.t === t ? 'on' : ''}" data-pt="${t}">${l}</button>`).join('');
}
function renderPenBars() { const h = penBarHTML(); $('inkBar').innerHTML = h; $('padPen').innerHTML = h; }
document.addEventListener('click', e => {
  const b = e.target.closest('.penbar button'); if (!b) return;
  if (b.dataset.pc) { pen.c = b.dataset.pc; if (pen.t === 'er') pen.t = 'pen'; }
  if (b.dataset.pz) pen.z = +b.dataset.pz;
  if (b.dataset.pt) pen.t = b.dataset.pt;
  ls.set('pen', pen); renderPenBars();
});
const pr = e => Math.round((e.pointerType === 'pen' ? (e.pressure || 0.5) : 0.5) * 100);

/* ================= 캔버스 손가락·펜 처리 ================= */
const ptrs = new Map();
let gest = null, lastTap = null, liveRaf = 0;
const touchList = () => [...ptrs.values()].filter(p => p.touch);
function startPinch() {
  const [a, b] = touchList(); const r = stage.getBoundingClientRect();
  const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
  gest = {type: 'pinch', d0: Math.hypot(a.x - b.x, a.y - b.y) || 1, k0: view.k, wx: (mx - r.left - view.x) / view.k, wy: (my - r.top - view.y) / view.k};
}
function movePinch() {
  const [a, b] = touchList(); if (!b) return; const r = stage.getBoundingClientRect();
  const k = Math.max(0.15, Math.min(4, gest.k0 * Math.hypot(a.x - b.x, a.y - b.y) / gest.d0));
  const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
  view = {k, x: mx - r.left - gest.wx * k, y: my - r.top - gest.wy * k}; applyView();
}
function revertDrag(g) {
  g.ids.forEach((id, i) => { const n = cur.nodes[id]; if (n) { n.x = g.orig[i][0]; n.y = g.orig[i][1]; } });
  undoS.pop(); els.get(g.nid)?.classList.remove('dragging'); if (g.target) els.get(g.target)?.classList.remove('drop');
  render();
}
function drawLive() {
  if (liveRaf) return;
  liveRaf = requestAnimationFrame(() => {
    liveRaf = 0; const lp = $('liveInk'); if (!lp || !gest || gest.type !== 'draw') return;
    const s = gest.s; lp.setAttribute('d', strokePath(s)); lp.setAttribute('fill', s.c); lp.setAttribute('fill-opacity', s.h ? .35 : 1);
  });
}
function eraseAt(x, y) {
  const r = 10 / view.k;
  const hitIdx = new Set();
  cur.ink.forEach((s, j) => {
    const P = s.p, lim = r + (s.h ? s.w * 1.5 : s.w / 2);
    for (let i = 0; i < P.length; i += 3) if (Math.hypot(P[i] - x, P[i + 1] - y) < lim) { hitIdx.add(j); break; }
  });
  if (!hitIdx.size) return;
  if (!gest.changed) { mark(); gest.changed = true; }
  cur.ink = cur.ink.filter((s, j) => !hitIdx.has(j)); drawInk();
}

stage.addEventListener('pointerdown', e => {
  if (e.pointerType === 'mouse' && e.button > 0) return;
  if (editing && e.target.closest('.node.editing')) return; // 글자 사이 커서 이동
  if (e.target.closest('.fold')) return;
  e.preventDefault();
  const isTouch = e.pointerType === 'touch';
  if (isTouch && gest && (gest.type === 'draw' || gest.type === 'erase')) return; // 펜 쓰는 중 손바닥 무시
  ptrs.set(e.pointerId, {x: e.clientX, y: e.clientY, touch: isTouch});
  try { stage.setPointerCapture(e.pointerId); } catch {}
  const [wx, wy] = toWorld(e.clientX, e.clientY);
  if (mode === 'ink' && !isTouch) {
    gest = null; for (const [id, p] of ptrs) if (p.touch) ptrs.delete(id);
    if (pen.t === 'er') { gest = {type: 'erase', id: e.pointerId, changed: false}; eraseAt(wx, wy); }
    else { gest = {type: 'draw', id: e.pointerId, last: e.timeStamp, s: {c: pen.c, w: PENW[pen.z], h: pen.t === 'hl' ? 1 : 0, p: [r1(wx), r1(wy), pr(e)]}}; drawLive(); }
    return;
  }
  if (isTouch && touchList().length === 2 && (!gest || ['pan', 'node', 'none'].includes(gest.type))) {
    if (gest?.type === 'node' && gest.moved) revertDrag(gest);
    startPinch(); return;
  }
  if (gest) return;
  finishEdit();
  const nodeEl = mode === 'edit' ? e.target.closest('.node') : null;
  if (nodeEl) gest = {type: 'node', id: e.pointerId, nid: nodeEl.dataset.id, sx: e.clientX, sy: e.clientY, moved: false};
  else gest = {type: 'pan', id: e.pointerId, sx: e.clientX, sy: e.clientY, vx: view.x, vy: view.y, moved: false};
});
stage.addEventListener('pointermove', e => {
  const p = ptrs.get(e.pointerId); if (!p) return;
  p.x = e.clientX; p.y = e.clientY;
  if (!gest) return;
  if (gest.type === 'pinch') { movePinch(); return; }
  if (e.pointerId !== gest.id) return;
  if (gest.type === 'draw') {
    const list = e.getCoalescedEvents?.() || [];
    for (const ce of (list.length ? list : [e])) {
      if (ce.timeStamp < gest.last) continue; gest.last = ce.timeStamp;
      const [x, y] = toWorld(ce.clientX, ce.clientY), P = gest.s.p;
      if (Math.hypot(x - P[P.length - 3], y - P[P.length - 2]) < 0.8 / view.k) continue;
      P.push(r1(x), r1(y), pr(ce));
    }
    drawLive(); return;
  }
  if (gest.type === 'erase') { const [x, y] = toWorld(e.clientX, e.clientY); eraseAt(x, y); return; }
  const dx = e.clientX - gest.sx, dy = e.clientY - gest.sy;
  if (!gest.moved && Math.hypot(dx, dy) < 7) return;
  if (gest.type === 'pan') { gest.moved = true; view.x = gest.vx + dx; view.y = gest.vy + dy; applyView(); return; }
  if (gest.type === 'node') {
    if (!gest.moved) {
      gest.moved = true; finishEdit(true);
      gest.ids = subtree(gest.nid); gest.orig = gest.ids.map(id => [cur.nodes[id].x, cur.nodes[id].y]);
      mark(); els.get(gest.nid)?.classList.add('dragging');
    }
    gest.ids.forEach((id, i) => { const n = cur.nodes[id]; n.x = r1(gest.orig[i][0] + dx / view.k); n.y = r1(gest.orig[i][1] + dy / view.k); });
    position(); drawLinks();
    const [wx, wy] = toWorld(e.clientX, e.clientY);
    const t = gest.nid === cur.root ? null : hitNode(wx, wy, new Set(gest.ids));
    if (t !== gest.target) { if (gest.target) els.get(gest.target)?.classList.remove('drop'); gest.target = t; if (t) els.get(t)?.classList.add('drop'); }
  }
});
function endPtr(e) {
  const had = ptrs.delete(e.pointerId);
  if (!gest) return;
  if (gest.type === 'pinch' || gest.type === 'none') {
    if (!had) return;
    gest = touchList().length ? {type: 'none'} : null; saveViewSoon(); return;
  }
  if (e.pointerId !== gest.id) return;
  const g = gest; gest = null;
  if (g.type === 'draw') {
    $('liveInk')?.removeAttribute('d');
    mark(); cur.ink.push(g.s); drawInk(); save(); return;
  }
  if (g.type === 'erase') { if (g.changed) save(); return; }
  if (g.type === 'pan') { if (g.moved) saveViewSoon(); else if (e.type === 'pointerup') tapEmpty(e); return; }
  if (g.type === 'node') {
    if (!g.moved) { if (e.type === 'pointerup') tapNode(g.nid); return; }
    if (e.type === 'pointercancel') { revertDrag(g); return; }
    dropNode(g);
  }
}
stage.addEventListener('pointerup', endPtr);
stage.addEventListener('pointercancel', endPtr);
stage.addEventListener('wheel', e => {
  e.preventDefault();
  if (e.ctrlKey || e.metaKey) zoomAt(e.clientX, e.clientY, Math.exp(-e.deltaY * 0.01));
  else { view.x -= e.deltaX; view.y -= e.deltaY; applyView(); }
  saveViewSoon();
}, {passive: false});
for (const ev of ['gesturestart', 'gesturechange', 'gestureend']) document.addEventListener(ev, e => e.preventDefault());

function tapNode(id) {
  const now = Date.now();
  if (sel === id) startEdit(id, false); else select(id);
  lastTap = {t: now, id};
}
function tapEmpty(e) {
  const now = Date.now(), [wx, wy] = toWorld(e.clientX, e.clientY);
  if (mode === 'edit' && lastTap && !lastTap.id && now - lastTap.t < 380 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 30) {
    lastTap = null; addFloating(wx, wy); return; // 빈 곳 두 번 탭 → 새 주제
  }
  lastTap = {t: now, x: e.clientX, y: e.clientY};
  if (sel) { sel = null; render(); }
}
function dropNode(g) {
  els.get(g.nid)?.classList.remove('dragging'); if (g.target) els.get(g.target)?.classList.remove('drop');
  const n = cur.nodes[g.nid], root = cur.nodes[cur.root];
  if (g.target) { // 다른 주제 위에 놓으면 그 주제의 하위로
    n.p = g.target; n.o = nextOrder(g.target) + 1;
    if (g.target === cur.root) n.s = n.x < root.x ? -1 : 1; else delete n.s;
    const pt = cur.nodes[g.target]; if (pt.f) pt.f = false;
  } else if (n.p && cur.auto) { // 자동 정렬: 놓은 위치에 맞춰 순서·좌우 변경
    if (n.p === cur.root) n.s = n.x < root.x ? -1 : 1;
    const sibs = index().get(n.p) || [];
    sibs.sort((a, b) => ((a.s || 1) - (b.s || 1)) || (a.y - b.y)).forEach((k, i) => { k.o = i; });
  }
  sel = g.nid; render(); save();
}

/* 키보드 (아이패드 키보드 연결 시) */
document.addEventListener('keydown', e => {
  if (!cur || $('editor').hidden || $('padDlg').open || editing) return;
  if (e.target.matches?.('input,textarea')) return;
  const mod = e.metaKey || e.ctrlKey;
  if (mod && e.key.toLowerCase() === 'z') { e.preventDefault(); e.shiftKey ? redo() : undo(); return; }
  if (mod && e.key.toLowerCase() === 'y') { e.preventDefault(); redo(); return; }
  if (mode !== 'edit') return;
  if (!sel) { if (e.key.startsWith('Arrow') || e.key === 'Enter') { e.preventDefault(); select(cur.root); } return; }
  const n = cur.nodes[sel]; if (!n) return;
  switch (e.key) {
    case 'Tab': e.preventDefault(); addChild(sel); return;
    case 'Enter': e.preventDefault(); n.p ? addSibling(sel) : addChild(sel); return;
    case 'F2': case ' ': e.preventDefault(); startEdit(sel, false); return;
    case 'Backspace': case 'Delete': e.preventDefault(); delNode(sel); return;
    case 'Escape': select(null); return;
    case 'ArrowRight': case 'ArrowLeft': case 'ArrowUp': case 'ArrowDown': e.preventDefault(); nav(e.key); return;
  }
  if (e.key.length === 1 && !mod && !e.altKey) startEdit(sel, false, true); // 바로 타이핑하면 내용 바꾸기
});
function nav(key) {
  const n = cur.nodes[sel], side = sel === cur.root ? 0 : (INF.get(sel)?.side || 1);
  const ch = n.f ? [] : (CH.get(sel) || []);
  const toChild = s => { const c = ch.filter(k => sel !== cur.root || (k.s || 1) === s); if (c.length) { c.sort((a, b) => Math.abs(a.y - n.y) - Math.abs(b.y - n.y)); select(c[0].id); } };
  if (key === 'ArrowRight') { if (side >= 0) toChild(1); else if (n.p) select(n.p); }
  else if (key === 'ArrowLeft') { if (side <= 0) toChild(-1); else if (n.p) select(n.p); }
  else if (n.p) {
    const sib = (CH.get(n.p) || []).filter(k => n.p !== cur.root || (k.s || 1) === (n.s || 1)).sort((a, b) => a.y - b.y);
    const i = sib.findIndex(k => k.id === sel), j = i + (key === 'ArrowUp' ? -1 : 1);
    if (sib[j]) select(sib[j].id);
  }
  ensureVisible(sel);
}

/* ================= 손글씨 창 ================= */
const pad = $('pad');
let padS = [], padLive = null, padNode = null, padNew = false, padLast = 0;
(() => { let g = ''; for (let y = 60; y < 360; y += 60) g += `<line x1="0" y1="${y}" x2="800" y2="${y}" stroke="#e8e6df" stroke-width="1.5"/>`; $('padBg').innerHTML = g; })();
function openPad(id, isNew) {
  const n = cur.nodes[id]; if (!n) return;
  padNode = id; padNew = isNew;
  padS = n.ink ? n.ink.s.map(s => ({...s, p: s.p.map((v, i) => i % 3 === 2 ? v : r1(v + 20))})) : [];
  renderPenBars(); if (pen.t === 'er' && !padS.length) pen.t = 'pen';
  drawPad(); $('padDlg').showModal();
}
function drawPad() { $('padInk').innerHTML = padS.map(strokeEl).join(''); $('padLive').removeAttribute('d'); }
const padPt = e => { const r = pad.getBoundingClientRect(); return [r1((e.clientX - r.left) * 800 / r.width), r1((e.clientY - r.top) * 360 / r.height), pr(e)]; };
function padErase(e) {
  const [x, y] = padPt(e), n0 = padS.length;
  padS = padS.filter(s => { for (let i = 0; i < s.p.length; i += 3) if (Math.hypot(s.p[i] - x, s.p[i + 1] - y) < 12 + s.w) return false; return true; });
  if (padS.length !== n0) drawPad();
}
pad.addEventListener('pointerdown', e => {
  e.preventDefault(); if (e.pointerType === 'touch') return;
  try { pad.setPointerCapture(e.pointerId); } catch {}
  padLast = e.timeStamp;
  if (pen.t === 'er') { padLive = 'er'; padErase(e); return; }
  padLive = {c: pen.c, w: PENW[pen.z] * PAD_W, h: pen.t === 'hl' ? 1 : 0, p: padPt(e)};
  $('padLive').setAttribute('d', strokePath(padLive)); $('padLive').setAttribute('fill', padLive.c); $('padLive').setAttribute('fill-opacity', padLive.h ? .35 : 1);
});
pad.addEventListener('pointermove', e => {
  if (!padLive) return; e.preventDefault();
  if (padLive === 'er') { padErase(e); return; }
  const list = e.getCoalescedEvents?.() || [];
  for (const ce of (list.length ? list : [e])) {
    if (ce.timeStamp < padLast) continue; padLast = ce.timeStamp;
    const q = padPt(ce), P = padLive.p; if (Math.hypot(q[0] - P[P.length - 3], q[1] - P[P.length - 2]) < 0.8) continue;
    P.push(...q);
  }
  $('padLive').setAttribute('d', strokePath(padLive));
});
const padEnd = () => { if (padLive && padLive !== 'er') padS.push(padLive); padLive = null; drawPad(); };
pad.addEventListener('pointerup', padEnd); pad.addEventListener('pointercancel', padEnd);
pad.addEventListener('touchstart', e => { if ([...e.touches].some(t => t.touchType === 'stylus')) e.preventDefault(); }, {passive: false});
$('padClear').onclick = () => { padS = []; drawPad(); };
function closePad(apply) {
  $('padDlg').close();
  const n = cur?.nodes[padNode]; if (!n) return;
  if (apply) {
    const before = snap();
    if (!padS.length) n.ink = null;
    else {
      let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      for (const s of padS) { const m = (s.h ? s.w * 1.5 : s.w / 2) + 3; for (let i = 0; i < s.p.length; i += 3) { x0 = Math.min(x0, s.p[i] - m); y0 = Math.min(y0, s.p[i + 1] - m); x1 = Math.max(x1, s.p[i] + m); y1 = Math.max(y1, s.p[i + 1] + m); } }
      n.ink = {w: r1(x1 - x0), h: r1(y1 - y0), v: Date.now(), s: padS.map(s => ({...s, p: s.p.map((v, i) => i % 3 === 0 ? r1(v - x0) : i % 3 === 1 ? r1(v - y0) : v)}))};
    }
    if (!padNew) { undoS.push(before); redoS = []; }
  }
  if (padNew && !n.t && !n.ink && padNode !== cur.root) { delete cur.nodes[padNode]; undoS.pop(); sel = n.p || null; }
  padNode = null; render(); save();
}
$('padDone').onclick = () => closePad(true);
$('padCancel').onclick = () => closePad(false);
$('padDlg').addEventListener('cancel', e => { e.preventDefault(); closePad(false); });

/* ================= 내보내기 ================= */
function wrapText(ctx, text, W) {
  const out = [];
  for (const para of text.split('\n')) {
    let line = '';
    for (const tok of para.split(/(?<=\s)/)) {
      if (ctx.measureText(line + tok).width <= W) { line += tok; continue; }
      if (line) { out.push(line.trimEnd()); line = ''; }
      let t = tok;
      while (ctx.measureText(t).width > W && t.length > 1) {
        let k = t.length; while (k > 1 && ctx.measureText(t.slice(0, k)).width > W) k--;
        out.push(t.slice(0, k)); t = t.slice(k);
      }
      line = t;
    }
    out.push(line.trimEnd());
  }
  return out;
}
function fillStroke(ctx, s) { ctx.globalAlpha = s.h ? 0.35 : 1; ctx.fillStyle = s.c; ctx.fill(new Path2D(strokePath(s))); ctx.globalAlpha = 1; }
function drawNodeTo(ctx, n, s, el) {
  const cs = getComputedStyle(el), x = n.x - s.w / 2, y = n.y - s.h / 2;
  const rad = parseFloat(cs.borderTopLeftRadius) || 0, bw = parseFloat(cs.borderTopWidth) || 0;
  ctx.beginPath(); ctx.roundRect(x + bw / 2, y + bw / 2, s.w - bw, s.h - bw, rad);
  ctx.fillStyle = cs.backgroundColor; ctx.fill();
  if (bw) { ctx.lineWidth = bw; ctx.strokeStyle = cs.borderTopColor; ctx.stroke(); }
  const tx = el.children[0];
  if (tx.textContent && tx.offsetHeight) {
    const ts = getComputedStyle(tx);
    ctx.font = `${ts.fontWeight} ${ts.fontSize} ${ts.fontFamily}`; ctx.fillStyle = ts.color;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const lh = parseFloat(ts.lineHeight) || parseFloat(ts.fontSize) * 1.35;
    const cx = x + bw + tx.offsetLeft + tx.offsetWidth / 2;
    wrapText(ctx, tx.textContent, tx.offsetWidth + 1).forEach((ln, i) => ctx.fillText(ln, cx, y + bw + tx.offsetTop + lh * (i + 0.5)));
  }
  const ik = el.children[1];
  if (n.ink && ik.offsetHeight) {
    const w = n.ink.w * INK_K;
    ctx.save(); ctx.translate(x + bw + ik.offsetLeft + (ik.offsetWidth - w) / 2, y + bw + ik.offsetTop + 2); ctx.scale(INK_K, INK_K);
    n.ink.s.forEach(st => fillStroke(ctx, st)); ctx.restore();
  }
}
async function shareFile(blob, name) {
  const file = new File([blob], name, {type: blob.type});
  if ('ontouchend' in document && navigator.canShare?.({files: [file]})) {
    try { await navigator.share({files: [file]}); return; } catch (e) { if (e.name === 'AbortError') return; }
  }
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
const fileBase = () => titleOf(cur).replace(/[\\/:*?"<>|\n]+/g, ' ').trim().slice(0, 40) || 'mindmap';
$('mPng').onclick = async () => {
  $('moreMenu').hidden = true; finishEdit(true);
  const b = bounds(); if (!b) return;
  const M = 40, x0 = b.x0 - M, y0 = b.y0 - M, W = b.x1 - b.x0 + 2 * M, H = b.y1 - b.y0 + 2 * M;
  let sc = 2; if (W * H * sc * sc > 16e6) sc = Math.sqrt(16e6 / (W * H));
  const cv = document.createElement('canvas'); cv.width = Math.ceil(W * sc); cv.height = Math.ceil(H * sc);
  const ctx = cv.getContext('2d'); ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, cv.width, cv.height);
  ctx.setTransform(sc, 0, 0, sc, -x0 * sc, -y0 * sc);
  ctx.lineCap = 'round';
  for (const p of $('links').querySelectorAll('path')) { ctx.strokeStyle = p.getAttribute('stroke'); ctx.lineWidth = +p.getAttribute('stroke-width'); ctx.stroke(new Path2D(p.getAttribute('d'))); }
  for (const [id, el] of els) if (!el.hidden && cur.nodes[id] && sz.get(id)) drawNodeTo(ctx, cur.nodes[id], sz.get(id), el);
  cur.ink.forEach(s => fillStroke(ctx, s));
  const blob = await new Promise(r => cv.toBlob(r, 'image/png'));
  await shareFile(blob, fileBase() + '.png');
};
$('mJson').onclick = async () => {
  $('moreMenu').hidden = true; finishEdit(true); flush();
  await shareFile(new Blob([JSON.stringify(cur)], {type: 'application/json'}), fileBase() + '.json');
};

/* ================= 시작 ================= */
renderPenBars();
route();
if ('serviceWorker' in navigator && location.protocol !== 'file:') navigator.serviceWorker.register('sw.js').catch(() => {});
