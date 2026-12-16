(() => {
  const P = document.createElement('div');
  P.style.cssText = 'position:fixed;right:8px;bottom:8px;z-index:9999;display:flex;flex-direction:column;gap:4px;background:#ffe;border:2px solid #c90;padding:6px;font:13px sans-serif';
  const sheet = () => document.querySelector('#box .sheet') || document.querySelector('.sheet');
  const fire = (type, x, y, pt, buttons) => {
    const el = document.elementFromPoint(x, y) || sheet();
    el.dispatchEvent(new PointerEvent(type, {bubbles: true, cancelable: true, composed: true, pointerId: pt === 'pen' ? 7 : 3, pointerType: pt, clientX: x, clientY: y, pressure: buttons ? .6 : 0, buttons, button: 0, isPrimary: true}));
  };
  const stroke = (pt, dx) => { const r = sheet().getBoundingClientRect(); const x0 = r.left + 120 + dx, y0 = r.top + 560;
    fire('pointerdown', x0, y0, pt, 1); for (let i = 1; i <= 20; i++) fire('pointermove', x0 + i * 12, y0 + Math.sin(i / 3) * 20, pt, 1); fire('pointerup', x0 + 240, y0, pt, 0); };
  const hover = (pt) => { const r = sheet().getBoundingClientRect(); fire('pointermove', r.left + 300, r.top + 620, pt, 0); };
  const B = (t, f) => { const b = document.createElement('button'); b.textContent = t; b.onclick = f; P.append(b); };
  B('T펜획', () => stroke('pen', 0)); B('T손가락획', () => stroke('touch', 0)); B('T펜호버', () => hover('pen'));
  B('T시드', () => { const st = (y, x0) => { const s = [0, 3]; for (let i = 0; i < 12; i++) s.push(x0 + i * 16, y + Math.sin(i) * 6, .5); return s; };
    const r = indexedDB.open('pencil-diary'); r.onsuccess = () => { const db = r.result, tx = db.transaction('notes', 'readwrite'), o = tx.objectStore('notes');
      o.put({d: '2026-12-15', pages: [[st(575, 110), st(622, 110), st(669, 130)]], ps: ['daily'], ws: [{}], t: '', u: Date.now(), synced: false, i: true, p: ''});
      o.put({d: '2026-12-14', pages: [[st(575, 110), st(622, 120)]], ps: ['daily'], ws: [{c1: 1}], t: '', u: Date.now(), synced: false, i: true, p: ''});
      tx.oncomplete = () => { out.textContent = 'seeded'; }; }; });
  B('T상태', () => { const c = document.getElementById('penOnly'); out.textContent = 'chip hidden=' + c?.hidden + ' text=' + c?.textContent + ' hand=' + document.body.classList.contains('hand') + ' undo=' + document.getElementById('undo')?.disabled; });
  const out = document.createElement('pre'); out.style.cssText = 'margin:0;white-space:pre-wrap;max-width:260px'; P.append(out);
  document.body.append(P);
})();
