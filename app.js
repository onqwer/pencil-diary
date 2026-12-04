/* 펜슬 다이어리 PWA
   - 노트는 이 기기의 IndexedDB에 먼저 저장 (오프라인에서도 동작)
   - 구글 연결 시: 구글드라이브 앱 전용 폴더(appDataFolder)에 동기화, 구글캘린더 일정 보기·추가·삭제·링크 */
'use strict';
{
const APP_VERSION = '1.2.0';
const CFG = window.DIARY_CONFIG || {};
const $ = id => document.getElementById(id);
const pad = n => String(n).padStart(2, '0');
const ymd = d => `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
const parse = s => { const [y,m,d] = s.split('-').map(Number); return new Date(y, m-1, d); };
const addDays = (s, n) => { const d = parse(s); d.setDate(d.getDate()+n); return ymd(d); };
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const hm = t => new Date(t).toLocaleTimeString('ko-KR', {hour:'2-digit', minute:'2-digit'});
const TZ = Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Seoul';
const ls = { get(k){ try { return JSON.parse(localStorage.getItem('diary:'+k)); } catch { return null; } },
             set(k,v){ try { localStorage.setItem('diary:'+k, JSON.stringify(v)); } catch {} },
             del(k){ try { localStorage.removeItem('diary:'+k); } catch {} } };

/* ================= IndexedDB ================= */
const idb = (() => {
  let op;
  const open = () => op ||= new Promise((res, rej) => {
    const r = indexedDB.open('pencil-diary', 1);
    r.onupgradeneeded = () => { const db = r.result; db.createObjectStore('notes', {keyPath: 'd'}); db.createObjectStore('kv'); };
    r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
  });
  const tx = async (store, mode, fn) => {
    const db = await open();
    return new Promise((res, rej) => {
      const t = db.transaction(store, mode), req = fn(t.objectStore(store));
      let out; if (req) req.onsuccess = () => { out = req.result; };
      t.oncomplete = () => res(out); t.onerror = () => rej(t.error); t.onabort = () => rej(t.error);
    });
  };
  return {
    get: (s, k) => tx(s, 'readonly', st => st.get(k)),
    put: (s, v, k) => tx(s, 'readwrite', st => k === undefined ? st.put(v) : st.put(v, k)),
    del: (s, k) => tx(s, 'readwrite', st => st.delete(k)),
    range: (s, a, b) => tx(s, 'readonly', st => st.getAll(IDBKeyRange.bound(a, b))),
    all: s => tx(s, 'readonly', st => st.getAll()),
  };
})();
navigator.storage?.persist?.().catch(() => {});

/* ================= 구글 로그인 (OAuth 토큰, 리디렉트 방식) ================= */
const SCOPES = 'https://www.googleapis.com/auth/calendar.events https://www.googleapis.com/auth/drive.appdata https://www.googleapis.com/auth/drive.file';
const REDIRECT = location.origin + location.pathname;
let tok = ls.get('tok');                       // {a: access_token, exp: ms}
const tokenOk = () => tok && tok.exp > Date.now() + 60000;
const wasConnected = () => !!ls.get('g');
function parseOAuthReturn() {
  if (!/access_token=|error=/.test(location.hash)) return;
  const q = new URLSearchParams(location.hash.slice(1)), saved = ls.get('oauth') || {};
  ls.del('oauth');
  let back = saved.h || '';
  if (q.get('state') && q.get('state') === saved.st) {
    if (q.get('access_token')) {
      tok = {a: q.get('access_token'), exp: Date.now() + (+q.get('expires_in') || 3600) * 1000};
      ls.set('tok', tok); ls.set('g', 1);
      if (q.get('scope')) ls.set('scopes', q.get('scope'));
    } else if (q.get('error') === 'interaction_required' || q.get('error') === 'login_required' || q.get('error') === 'consent_required') {
      ls.set('needInteractive', 1);
    }
  }
  history.replaceState(null, '', location.pathname + back);
}
async function connect(silent) {
  if (!CFG.clientId) { openSettings(); return; }
  await flush().catch(() => {});
  const st = Math.random().toString(36).slice(2) + Date.now().toString(36);
  ls.set('oauth', {st, h: location.hash});
  const u = new URL('https://accounts.google.com/o/oauth2/v2/auth');
  u.search = new URLSearchParams({client_id: CFG.clientId, redirect_uri: REDIRECT, response_type: 'token', scope: SCOPES,
    include_granted_scopes: 'true', state: st, ...(silent ? {prompt: 'none'} : {})}).toString();
  location.href = u.toString();
}
function disconnect() {
  if (tok) fetch('https://oauth2.googleapis.com/revoke?token=' + encodeURIComponent(tok.a), {method: 'POST'}).catch(() => {});
  tok = null; ls.del('tok'); ls.del('g'); events = []; groupEvents(); renderCal(); if (cur) renderDayEv(); gStat();
}
class ApiError extends Error { constructor(code, status, msg) { super(msg || code); this.code = code; this.status = status; } }
async function api(url, opts = {}) {
  if (!navigator.onLine) throw new ApiError('offline');
  if (!tokenOk()) throw new ApiError('auth');
  let r;
  try { r = await fetch(url, {...opts, headers: {...(opts.headers || {}), Authorization: 'Bearer ' + tok.a}}); }
  catch { throw new ApiError('network'); }
  if (r.status === 401) { tok = null; ls.del('tok'); gStat(); throw new ApiError('auth', 401); }
  if (!r.ok) { let m = ''; try { m = (await r.json()).error?.message || ''; } catch {} throw new ApiError('http', r.status, m); }
  if (r.status === 204) return null;
  const ct = r.headers.get('content-type') || '';
  return ct.includes('json') ? r.json() : r.text();
}
function errText(e) {
  const fixed = {offline: '오프라인입니다', auth: '구글 다시 연결이 필요합니다', network: '네트워크 오류'}[e.code];
  if (fixed) return fixed;
  const m = e.message || '';
  if (e.status === 403 && /Drive API has not been used|disabled/i.test(m) && /drive/i.test(m)) return 'Google Drive API가 꺼져 있습니다 (Cloud 콘솔에서 사용 설정)';
  if (e.status === 403 && /Calendar API has not been used|disabled/i.test(m) && /calendar/i.test(m)) return 'Google Calendar API가 꺼져 있습니다 (Cloud 콘솔에서 사용 설정)';
  if (e.status === 403 && /insufficient|scope/i.test(m)) return '권한이 부족합니다. 설정에서 다시 연결하세요';
  if (e.status === 429 || /rate/i.test(m)) return '요청이 많아 잠시 후 다시 시도합니다';
  return `구글 오류 ${e.status || ''}` + (m ? ' · ' + (m.length > 60 ? m.slice(0, 60) + '…' : m) : '');
}

/* 상태 표시 */
let syncing = false, lastSync = ls.get('lastSync') || 0, syncErr = '';
function gStat() {
  const c = $('gStat'), s = c.lastElementChild;
  let cls = '', txt;
  if (!CFG.clientId) { txt = '구글 연결 설정 필요'; }
  else if (!wasConnected()) { txt = '구글 미연결 · 이 기기에만 저장'; }
  else if (!navigator.onLine) { cls = 'busy'; txt = '오프라인 · 기기에 저장됨'; }
  else if (!tokenOk()) { cls = 'err'; txt = '구글 다시 연결 필요'; }
  else if (syncing) { cls = 'busy'; txt = '동기화 중…'; }
  else if (syncErr) { cls = 'err'; txt = '동기화 실패 · ' + syncErr; }
  else { cls = 'ok'; txt = '구글 연결됨' + (lastSync ? ' · 백업 ' + hm(lastSync) : ''); }
  c.className = 'chip ' + cls; s.textContent = txt;
}
$('gStat').onclick = () => { if (CFG.clientId && wasConnected() && !tokenOk() && navigator.onLine) connect(false); else openSettings(); };

/* ================= 구글드라이브 동기화 ================= */
const DRIVE = 'https://www.googleapis.com/drive/v3/files', UP = 'https://www.googleapis.com/upload/drive/v3/files';
async function listRemote() {
  const out = new Map(); let pt = '';
  do {
    const q = new URLSearchParams({spaces: 'appDataFolder', fields: 'nextPageToken,files(id,name,appProperties)', pageSize: '1000', ...(pt ? {pageToken: pt} : {})});
    const r = await api(DRIVE + '?' + q);
    for (const f of r.files || []) if (/^note-\d{4}-\d{2}-\d{2}\.json$/.test(f.name)) out.set(f.name, {id: f.id, u: +(f.appProperties?.u || 0)});
    pt = r.nextPageToken || '';
  } while (pt);
  return out;
}
async function upload(n, fid) {
  const b = 'diary' + Math.random().toString(36).slice(2);
  const meta = fid ? {appProperties: {u: String(n.u)}} : {name: `note-${n.d}.json`, parents: ['appDataFolder'], appProperties: {u: String(n.u)}};
  const body = `--${b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify(meta)}\r\n--${b}\r\nContent-Type: application/json\r\n\r\n${JSON.stringify({d: n.d, pages: n.pages, ps: n.ps, t: n.t, u: n.u})}\r\n--${b}--`;
  const r = await api(fid ? `${UP}/${fid}?uploadType=multipart&fields=id` : `${UP}?uploadType=multipart&fields=id`,
    {method: fid ? 'PATCH' : 'POST', headers: {'Content-Type': 'multipart/related; boundary=' + b}, body});
  return r.id;
}
let syncAgain = false, syncTimer = null;
const syncSoon = (ms = 3000) => { clearTimeout(syncTimer); syncTimer = setTimeout(syncAll, ms); };
async function syncAll() {
  if (!wasConnected() || !tokenOk() || !navigator.onLine) { gStat(); return; }
  if (syncing) { syncAgain = true; return; }
  syncing = true; gStat();
  let changedMonth = false;
  try {
    const remote = await listRemote();
    const locals = await idb.all('notes'), lmap = new Map(locals.map(n => [n.d, n]));
    for (const n of locals) {
      const r = remote.get(`note-${n.d}.json`);
      if (r ? (!n.synced && n.u >= r.u) : true) {
        const id = await upload(n, r?.id);
        const now = await idb.get('notes', n.d);              // 올리는 사이에 고쳤으면 synced 표시하지 않음
        if (now && now.u === n.u) await idb.put('notes', {...now, synced: true, fid: id});
      }
    }
    for (const [name, r] of remote) {
      const d = name.slice(5, 15), l = lmap.get(d);
      if (l && r.u <= l.u) continue;
      if (d === cur && dirty) continue;
      const c = await api(`${DRIVE}/${r.id}?alt=media`);
      const data = typeof c === 'string' ? JSON.parse(c) : c;
      const now = await idb.get('notes', d);
      if (now && now.u >= r.u) continue;
      await idb.put('notes', summarize({d, pages: Array.isArray(data.pages) ? data.pages : [[]], ps: Array.isArray(data.ps) ? data.ps : [], t: String(data.t || ''), u: r.u, synced: true, fid: r.id}));
      if (d.slice(0, 7) === monthKey(view)) changedMonth = true;
      if (d === cur && !dirty) await loadNoteIntoView(d, true);
    }
    lastSync = Date.now(); ls.set('lastSync', lastSync); syncErr = '';
  } catch (e) { syncErr = e.code === 'auth' ? '' : errText(e); }
  finally {
    syncing = false; gStat();
    if (changedMonth) loadIndex();
    if (calPending().size) calRun();
    if (syncAgain) { syncAgain = false; syncSoon(500); }
  }
}

/* ================= 구글캘린더 ================= */
const CAL = 'https://www.googleapis.com/calendar/v3/calendars/primary/events';
let events = [], byDay = {};
function groupEvents() {
  byDay = {};
  for (const e of events) {
    if (e.status === 'cancelled') continue;
    const s = e.start || {}, en = e.end || {}, title = e.summary || '(제목 없음)', desc = e.description || '';
    if (s.date) {
      for (let d = s.date; d < (en.date || addDays(s.date, 1)); d = addDays(d, 1)) (byDay[d] ||= []).push({id: e.id, label: title, time: '종일', title, desc, allDay: true, auto: !!e.auto});
    } else if (s.dateTime) {
      const st = new Date(s.dateTime), et = en.dateTime ? new Date(en.dateTime) : null;
      const d = ymd(st), tm = `${pad(st.getHours())}:${pad(st.getMinutes())}`;
      (byDay[d] ||= []).push({id: e.id, label: tm + ' ' + title, time: tm + (et ? '–' + `${pad(et.getHours())}:${pad(et.getMinutes())}` : ''), title, desc});
    }
  }
  for (const k in byDay) byDay[k].sort((a, b) => (a.allDay ? '' : a.time).localeCompare(b.allDay ? '' : b.time));
}
let evReq = 0;
async function loadEvents() {
  const key = 'ev-' + monthKey(view), my = ++evReq;
  const cached = await idb.get('kv', key).catch(() => null);
  if (cached && my === evReq) { events = cached; groupEvents(); renderCal(); if (cur) renderDayEv(); }
  if (!wasConnected() || !tokenOk() || !navigator.onLine) { gStat(); return; }
  const a = new Date(view.getFullYear(), view.getMonth(), 1 - 7), b = new Date(view.getFullYear(), view.getMonth() + 1, 1 + 7);
  try {
    let all = [], pt = '';
    do {
      const q = new URLSearchParams({singleEvents: 'true', orderBy: 'startTime', maxResults: '250', timeMin: a.toISOString(), timeMax: b.toISOString(), ...(pt ? {pageToken: pt} : {})});
      const r = await api(CAL + '?' + q); all = all.concat(r.items || []); pt = r.nextPageToken || '';
    } while (pt);
    if (my !== evReq) return;
    events = all.map(e => ({id: e.id, status: e.status, summary: e.summary, description: e.description, start: e.start, end: e.end, auto: !!e.extendedProperties?.private?.[AUTO_KEY]}));
    idb.put('kv', events, key).catch(() => {});
    groupEvents(); renderCal(); if (cur) renderDayEv();
  } catch (e) { if (cur) { $('evMsg').className = 'msg err'; $('evMsg').textContent = '일정 불러오기 실패: ' + errText(e); } }
  gStat();
}

/* ================= 달력 화면 ================= */
let view = new Date(); view.setDate(1);
let index = {}, cur = null;
const monthKey = d => `${d.getFullYear()}-${pad(d.getMonth()+1)}`;
function renderCal() {
  $('mLabel').textContent = `${view.getFullYear()}년 ${view.getMonth()+1}월`;
  const start = new Date(view); start.setDate(1 - view.getDay());
  const t = ymd(new Date()); let h = '';
  for (let i = 0; i < 42; i++) {
    const d = new Date(start); d.setDate(start.getDate() + i);
    const k = ymd(d), evs = byDay[k] || [], inMonth = d.getMonth() === view.getMonth(), ix = inMonth ? index[k] : null;
    const cls = ['cell', inMonth ? '' : 'out', d.getDay() === 0 ? 'sun' : '', k === t ? 'today' : ''].join(' ');
    h += `<div class="${cls}" tabindex="0" data-d="${k}"><div class="n"><span>${d.getDate()}</span>${ix ? '<em class="ink" title="메모 있음">✎</em>' : ''}</div>`
      + evs.slice(0, 3).map(e => `<div class="ev">${esc(e.label)}</div>`).join('')
      + (evs.length > 3 ? `<div class="more">+${evs.length - 3}개</div>` : '')
      + (ix && ix.p ? `<div class="prev">${esc(ix.p)}</div>` : '') + '</div>';
  }
  $('grid').innerHTML = h;
}
async function loadIndex() {
  const mk = monthKey(view);
  try {
    const ns = await idb.range('notes', mk + '-01', mk + '-31');
    if (mk !== monthKey(view)) return;
    index = {}; for (const n of ns) if (n.i || n.p) index[n.d] = {p: n.p, i: n.i};
  } catch { index = {}; }
  renderCal();
}
function monthChanged() { renderCal(); loadIndex(); loadEvents(); }
$('grid').addEventListener('click', e => { const c = e.target.closest('.cell'); if (c) openNote(c.dataset.d); });
$('grid').addEventListener('keydown', e => { if (e.key === 'Enter') { const c = e.target.closest('.cell'); if (c) openNote(c.dataset.d); } });
$('prev').onclick = () => { view.setMonth(view.getMonth() - 1); monthChanged(); };
$('next').onclick = () => { view.setMonth(view.getMonth() + 1); monthChanged(); };
$('today').onclick = () => { view = new Date(); view.setDate(1); monthChanged(); };

/* ================= 노트 ================= */
let pages = [[]], papers = [], undoStack = [], dirty = false, saveTimer = null, ready = false;
const summarize = n => { const t = (n.t || '').trim(); return {...n, p: t.split('\n')[0].slice(0, 40), i: n.pages.some(p => p.length)}; };
async function loadNoteIntoView(d, fromSync) {
  const n = await idb.get('notes', d).catch(() => null);
  if (cur !== d) return;
  pages = n?.pages?.length ? n.pages.map(p => p.slice()) : [[]];
  papers = pages.map((_, i) => PAPERS[n?.ps?.[i]] ? n.ps[i] : (n ? 'lined' : defPaper()));   // 예전 노트는 줄 노트
  $('memo').value = n?.t || '';
  if (!fromSync) undoStack = [];
  ready = true; $('memo').disabled = false;
  $('saveStat').textContent = fromSync ? '다른 기기의 변경을 불러왔습니다' : (n ? savedMsg(n) : '새 노트');
  buildSheets();
}
const savedMsg = n => n.synced ? '저장됨 · 구글드라이브 백업됨' : '저장됨 · 이 기기';
async function openNote(d) {
  if (cur && cur !== d) await flush();
  cur = d; ready = false;
  if (location.hash !== '#d-' + d) location.hash = 'd-' + d;
  const dt = parse(d);
  $('dLabel').textContent = `${dt.getMonth()+1}월 ${dt.getDate()}일 ${'일월화수목금토'[dt.getDay()]}요일`;
  $('cal').hidden = true; $('note').hidden = false; window.scrollTo(0, 0);
  pages = [[]]; papers = [defPaper()]; $('memo').value = ''; $('memo').disabled = true; $('evMsg').textContent = '';
  if (d.slice(0, 7) !== monthKey(view)) { view = new Date(dt.getFullYear(), dt.getMonth(), 1); monthChanged(); }
  renderDayEv(); buildSheets();
  await loadNoteIntoView(d);
}
async function closeNote() {
  await flush();
  if (calPending().size) calRun();
  cur = null; $('note').hidden = true; $('cal').hidden = false;
  if (/^#d-/.test(location.hash)) location.hash = 'cal';
  loadIndex();
}
$('back').onclick = closeNote;
function route() {
  const m = location.hash.match(/^#d-(\d{4}-\d{2}-\d{2})$/);
  if (m && !isNaN(parse(m[1]))) { if (m[1] !== cur) openNote(m[1]); }
  else if (cur) closeNote();
}
window.addEventListener('hashchange', route);

/* 이날 일정 */
function renderDayEv() {
  const evs = byDay[cur] || [], on = wasConnected();
  $('dayEv').innerHTML = !on ? '<li class="empty">구글을 연결하면 일정이 보입니다 (설정)</li>'
    : evs.length ? evs.map((e, i) => { const linked = e.desc.includes(TAG_A);
        const act = e.auto ? '<span class="t">자동</span>' : `<button class="lk${linked ? ' done' : ''}" data-link="${i}" title="이 일정 설명에 다이어리 링크와 글 메모 넣기">${linked ? '링크 갱신' : '링크 넣기'}</button><button data-id="${esc(e.id)}" aria-label="일정 삭제" title="삭제">×</button>`;
        return `<li><span class="t">${esc(e.time)}</span><span class="s">${esc(e.title)}</span>${act}</li>`; }).join('')
    : '<li class="empty">일정 없음</li>';
  $('addForm').hidden = !on;
  renderCalStat();
}
const evMsg = (txt, err) => { $('evMsg').className = 'msg' + (err ? ' err' : ''); $('evMsg').textContent = txt; };
$('dayEv').addEventListener('click', async e => {
  const lb = e.target.closest('button[data-link]');
  if (lb) { const ev = (byDay[cur] || [])[+lb.dataset.link]; if (ev && ready) linkEvent(ev, lb); return; }
  const b = e.target.closest('button[data-id]'); if (!b) return;
  if (b.dataset.armed !== '1') { b.dataset.armed = '1'; b.textContent = '삭제?'; b.style.fontSize = '13px'; b.style.minWidth = '56px'; return; }
  b.disabled = true;
  try { await api(`${CAL}/${encodeURIComponent(b.dataset.id)}?sendUpdates=none`, {method: 'DELETE'}); evMsg('삭제했습니다'); await loadEvents(); }
  catch (err) { evMsg('삭제 실패: ' + errText(err), true); b.disabled = false; }
});
$('evAll').onchange = e => { $('evTimes').hidden = e.target.checked; };
$('addForm').addEventListener('submit', async e => {
  e.preventDefault();
  const title = $('evTitle').value.trim(); if (!title || !cur) return;
  let body;
  if ($('evAll').checked) body = {summary: title, start: {date: cur}, end: {date: addDays(cur, 1)}};
  else {
    const s = $('evStart').value || '09:00', en = $('evEnd').value || s, endDay = en > s ? cur : addDays(cur, 1);
    body = {summary: title, start: {dateTime: `${cur}T${s}:00`, timeZone: TZ}, end: {dateTime: `${endDay}T${en}:00`, timeZone: TZ}};
  }
  $('evAdd').disabled = true; evMsg('추가하는 중…');
  try { await api(CAL, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}); evMsg('구글캘린더에 추가했습니다'); $('evTitle').value = ''; await loadEvents(); }
  catch (err) { evMsg('추가 실패: ' + errText(err), true); }
  finally { $('evAdd').disabled = false; }
});

/* 구글캘린더 일정에 다이어리 링크 넣기 (다른 일정에 수동으로) */
const TAG_A = '[펜슬 다이어리]', TAG_B = '[/펜슬 다이어리]';
const stripBlock = s => String(s || '').replace(/(\n|<br>)*\[펜슬 다이어리\][\s\S]*?\[\/펜슬 다이어리\]/g, '').trim();
function diaryBlockFrom(n, imgCount) {
  const t = (n.t || '').trim(), k = (n.pages || []).filter(p => p.length).length;
  const lines = [TAG_A, '다이어리 열기: ' + REDIRECT + '#d-' + n.d];
  if (k) lines.push(`필기 ${k}쪽` + (imgCount ? ' · 첨부 이미지로 볼 수 있음' : ''));
  if (t) lines.push('', t.length > 1500 ? t.slice(0, 1500) + '…' : t);
  lines.push(TAG_B);
  return lines.join('\n');
}
const diaryBlock = d => diaryBlockFrom({d, t: $('memo').value, pages});
async function linkEvent(ev, btn) {
  evMsg('링크 넣는 중…'); btn.disabled = true;
  await flush();
  const base = stripBlock(ev.desc);
  try {
    await api(`${CAL}/${encodeURIComponent(ev.id)}?sendUpdates=none`, {method: 'PATCH', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({description: (base ? base + '\n\n' : '') + diaryBlock(cur)})});
    evMsg(`'${ev.title}' 일정에 다이어리 링크를 넣었습니다`); await loadEvents();
  } catch (err) { evMsg(errText(err), true); }
  finally { btn.disabled = false; }
}

/* ================= 메모 → '다이어리' 종일 일정 자동 등록 + 필기 이미지 첨부 ================= */
const AUTO_KEY = 'pencilDiary';
const autoCalOn = () => ls.get('autoCal') !== false;
const hasFileScope = () => String(ls.get('scopes') || '').includes('drive.file');
const strHash = s => { let h = 5381; for (let i = 0; i < s.length; i++) h = (h * 33 + s.charCodeAt(i)) | 0; return (h >>> 0).toString(36) + s.length.toString(36); };
let calTimer = null, calBusy = false, calAgain = false, calErr = '', calLast = {};
const calPending = () => new Set(ls.get('calPending') || []);
function calQueue(d, ms = 8000) {
  const p = calPending(); p.add(d); ls.set('calPending', [...p]);
  clearTimeout(calTimer); calTimer = setTimeout(calRun, ms);
}
async function calRun() {
  clearTimeout(calTimer);
  if (!autoCalOn() || !wasConnected() || !tokenOk() || !navigator.onLine) { renderCalStat(); return; }
  if (calBusy) { calAgain = true; return; }
  calBusy = true; renderCalStat(); let did = false;
  try {
    for (const d of calPending()) {
      if (d === cur && dirty) continue;
      await calSyncDay(d); did = true;
      const p = calPending(); p.delete(d); ls.set('calPending', [...p]);
      calLast[d] = Date.now();
    }
    calErr = '';
  } catch (e) { calErr = errText(e); }
  finally {
    calBusy = false; renderCalStat();
    if (did) loadEvents();
    if (calAgain) { calAgain = false; calTimer = setTimeout(calRun, 1000); }
  }
}
function renderCalStat() {
  const el = $('calStat'); if (!el) return;
  if (!cur || !wasConnected()) { el.textContent = ''; return; }
  el.className = 'msg';
  if (!autoCalOn()) el.textContent = '구글캘린더 자동 등록 꺼짐 (설정)';
  else if (calBusy) el.textContent = '구글캘린더에 메모 등록 중…';
  else if (calErr) { el.className = 'msg err'; el.textContent = '자동 등록 실패: ' + calErr; }
  else if (calPending().has(cur)) el.textContent = '쓰기를 멈추면 구글캘린더에 자동 등록됩니다';
  else if (calLast[cur]) el.textContent = `구글캘린더 '다이어리' 일정에 등록됨 · ${hm(calLast[cur])}` + (hasFileScope() ? '' : ' (필기 이미지는 설정에서 다시 연결 후 첨부)');
  else el.textContent = hasFileScope() ? '메모·필기를 쓰면 구글캘린더에 자동 등록되고 필기 이미지가 첨부됩니다' : '메모를 쓰면 구글캘린더에 자동 등록됩니다 · 필기 이미지 첨부는 설정에서 다시 연결';
}
async function findAutoEvent(d) {
  const q = new URLSearchParams({privateExtendedProperty: `${AUTO_KEY}=${d}`, maxResults: '10'});
  const r = await api(CAL + '?' + q);
  return (r.items || []).find(e => e.status !== 'cancelled') || (r.items || [])[0] || null;
}
async function calSyncDay(d) {
  const n = await idb.get('notes', d), st = (await idb.get('kv', 'cal-' + d)) || {};
  const inked = !!n && n.pages.some(p => p.length), text = (n?.t || '').trim();
  if (!inked && !text) {                                       // 내용을 다 지우면 자동 일정과 이미지도 정리
    const ev = st.id ? {id: st.id} : await findAutoEvent(d);
    if (ev) await api(`${CAL}/${encodeURIComponent(ev.id)}?sendUpdates=none`, {method: 'DELETE'}).catch(e => { if (![404, 410].includes(e.status)) throw e; });
    for (const f of st.files || []) await api(`${DRIVE}/${f.id}`, {method: 'DELETE'}).catch(() => {});
    await idb.del('kv', 'cal-' + d); return;
  }
  let files = st.files || [], imgHash = st.imgHash || '';
  if (hasFileScope()) {
    const h = strHash(JSON.stringify([n.pages, n.ps || []]));
    if (h !== imgHash) { files = await syncImages(d, n.pages, files, n.ps || []); imgHash = h; await idb.put('kv', {...st, files, imgHash}, 'cal-' + d); }
  }
  const first = text.split('\n')[0].slice(0, 30);
  const summary = first ? `다이어리 · ${first}` : '다이어리 (필기)';
  const body = {summary, description: diaryBlockFrom(n, files.length), status: 'confirmed',
    attachments: files.map(f => ({fileUrl: f.link, title: f.title, mimeType: 'image/png', fileId: f.id}))};
  const sig = strHash(JSON.stringify(body));
  if (st.id && st.sig === sig) return;
  let ev = st.id ? {id: st.id} : await findAutoEvent(d);
  if (ev) {
    try { await api(`${CAL}/${encodeURIComponent(ev.id)}?supportsAttachments=true&sendUpdates=none`, {method: 'PATCH', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)}); }
    catch (e) { if ([404, 410].includes(e.status)) ev = null; else throw e; }
  }
  if (!ev) {
    ev = await api(`${CAL}?supportsAttachments=true&sendUpdates=none`, {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({...body, start: {date: d}, end: {date: addDays(d, 1)}, transparency: 'transparent', reminders: {useDefault: false},
        extendedProperties: {private: {[AUTO_KEY]: d}}})});
  }
  await idb.put('kv', {id: ev.id, sig, files, imgHash}, 'cal-' + d);
}

/* 필기 → PNG → 구글드라이브 '펜슬 다이어리' 폴더 */
function multipart(meta, blob, type) {
  const b = 'diary' + Math.random().toString(36).slice(2);
  return {ct: 'multipart/related; boundary=' + b,
    body: new Blob([`--${b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify(meta)}\r\n--${b}\r\nContent-Type: ${type}\r\n\r\n`, blob, `\r\n--${b}--`])};
}
async function ensureFolder() {
  const saved = ls.get('folderId'); if (saved) return saved;
  const q = new URLSearchParams({q: "name='펜슬 다이어리' and mimeType='application/vnd.google-apps.folder' and trashed=false", fields: 'files(id)', spaces: 'drive'});
  const r = await api(DRIVE + '?' + q);
  let id = r.files?.[0]?.id;
  if (!id) id = (await api(DRIVE + '?fields=id', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({name: '펜슬 다이어리', mimeType: 'application/vnd.google-apps.folder'})})).id;
  ls.set('folderId', id); return id;
}
function renderPng(strokes, paper) {
  const S = 0.8, c = document.createElement('canvas'); c.width = W * S; c.height = H * S;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, c.width, c.height);
  drawPaper(ctx, paper, S, '#d6e0f0', '#f0b8b8');
  const ink = c0 => c0 === 0 ? '#16181c' : COLORS[c0];
  strokes.filter(s => typeOf(s) === 4).forEach(s => drawStroke(ctx, s, S, ink));
  strokes.filter(s => typeOf(s) !== 4).forEach(s => drawStroke(ctx, s, S, ink));
  return new Promise(res => c.toBlob(res, 'image/png'));
}
async function syncImages(d, pgs, old, ps) {
  let folder = await ensureFolder();
  const ink = pgs.map((p, i) => ({p, i})).filter(x => x.p.length), out = [];
  for (let k = 0; k < ink.length; k++) {
    const {p, i} = ink[k], blob = await renderPng(p, ps[i]), title = `다이어리 ${d} (${i + 1}쪽).png`;
    let f = null;
    if (old[k]) {
      const m = multipart({name: title}, blob, 'image/png');
      try { f = await api(`${UP}/${old[k].id}?uploadType=multipart&fields=id,webViewLink`, {method: 'PATCH', headers: {'Content-Type': m.ct}, body: m.body}); }
      catch (e) { if (e.status !== 404) throw e; }
    }
    if (!f) {
      const mk = () => multipart({name: title, parents: [folder], mimeType: 'image/png', appProperties: {pdDate: d}}, blob, 'image/png');
      try { const m = mk(); f = await api(`${UP}?uploadType=multipart&fields=id,webViewLink`, {method: 'POST', headers: {'Content-Type': m.ct}, body: m.body}); }
      catch (e) { if (e.status !== 404) throw e; ls.del('folderId'); folder = await ensureFolder(); const m = mk(); f = await api(`${UP}?uploadType=multipart&fields=id,webViewLink`, {method: 'POST', headers: {'Content-Type': m.ct}, body: m.body}); }
    }
    out.push({id: f.id, link: f.webViewLink, title});
  }
  for (const f of old.slice(ink.length)) await api(`${DRIVE}/${f.id}`, {method: 'DELETE'}).catch(() => {});
  return out;
}

/* ================= 필기 ================= */
const W = 1000, H = 1400;                     // 종이 한 장의 논리 크기
const COLORS = [null, '#2347d6', '#d63a3a', '#f5d90a', '#1f8a4c'];
// 획 형식: [색, 펜정보(종류*16+두께), x,y,압력, x,y,압력, ...]  — 펜정보 0은 예전 획(볼펜 3, 노랑이면 형광펜 5)
const typeOf = s => s[1] ? s[1] >> 4 : (s[0] === 3 ? 4 : 0);
const sizeOf = s => s[1] ? (s[1] & 15) : (s[0] === 3 ? 5 : 3);
function penStyle(t, z, pr) {
  const p = pr / 100, b = z * 1.1;
  if (t === 1) return [b * (0.2 + 1.6 * p), 1];             // 만년필: 압력에 민감
  if (t === 2) return [b * (0.5 + 0.5 * p), 0.3 + 0.55 * p]; // 연필: 압력에 따라 진하기
  if (t === 3) return [b * 2, 1];                           // 마커: 일정한 굵기
  if (t === 4) return [b * 5, 0.35];                        // 형광펜: 반투명
  return [b * (0.5 + 0.6 * p), 1];                          // 볼펜
}
let pen = {t: 0, c: 0, z: [3, 3, 2, 4, 4]};
{ const sv = ls.get('pen'); if (sv && Array.isArray(sv.z)) pen = sv; }
const box = $('pages');
let scale = 1, dpr = 1, erasing = false, penOnly = true, live = null, livePage = -1, lastT = 0;
const sheets = () => box.querySelectorAll('.sheet');
/* 종이 양식 */
const PAPERS = {lined: '줄 노트', grid: '모눈', dot: '점', blank: '무지', cornell: '코넬 노트', diary: '일기장'};
const defPaper = () => PAPERS[ls.get('paper')] ? ls.get('paper') : 'lined';
function drawPaper(ctx, type, k, rule, margin) {
  const lw = Math.max(1, k);
  const hline = (y, x0 = 0, x1 = W, c = rule, w = lw) => { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(x0 * k, y * k); ctx.lineTo(x1 * k, y * k); ctx.stroke(); };
  const vline = (x, y0 = 0, y1 = H, c = rule, w = lw) => { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(x * k, y0 * k); ctx.lineTo(x * k, y1 * k); ctx.stroke(); };
  ctx.save();
  if (type === 'grid') { for (let x = 40; x < W; x += 40) vline(x); for (let y = 40; y < H; y += 40) hline(y); }
  else if (type === 'dot') { ctx.fillStyle = rule; const r = Math.max(1.2, 2.2 * k); for (let y = 40; y < H; y += 40) for (let x = 40; x < W; x += 40) { ctx.beginPath(); ctx.arc(x * k, y * k, r, 0, 7); ctx.fill(); } }
  else if (type === 'cornell') { for (let y = 128; y < H - 280; y += 48) hline(y, 260, W); hline(80, 0, W, rule, lw * 2); vline(250, 80, H - 280, margin, lw * 1.5); hline(H - 280, 0, W, rule, lw * 2); }
  else if (type === 'diary') {
    hline(150, 0, W, rule, lw * 2);
    for (let x = 0; x < 6; x++) { ctx.strokeStyle = rule; ctx.lineWidth = lw; ctx.strokeRect((620 + x * 60) * k, 40 * k, 48 * k, 48 * k); }
    for (let y = 230; y < H; y += 56) hline(y, 40, W - 40);
  }
  else if (type !== 'blank') { for (let y = 80; y < H; y += 48) hline(y); vline(90, 0, H, margin); }
  ctx.restore();
}
function buildSheets() {
  const opts = cur => Object.entries(PAPERS).map(([v, l]) => `<option value="${v}"${v === cur ? ' selected' : ''}>${l}</option>`).join('');
  box.innerHTML = pages.map((_, i) => `<div class="sheet" data-i="${i}"><canvas></canvas></div><div class="pfoot"><span>${i+1} / ${pages.length}쪽</span><label class="paper">종이 <select data-i="${i}" aria-label="${i+1}쪽 종이 양식">${opts(papers[i])}</select></label><button class="clr" data-i="${i}">이 쪽 비우기</button></div>`).join('');
  box.classList.toggle('pen', penOnly);
  box.style.opacity = ready ? 1 : .5;
  sizeSheets();
  $('delPage').hidden = pages.length < 2;
}
function sizeSheets() {
  const w = box.clientWidth; if (!w) return;
  scale = w / W; dpr = Math.min(window.devicePixelRatio || 1, 2);
  sheets().forEach((s, i) => {
    s.style.height = (H * scale) + 'px';
    const c = s.firstElementChild; c.width = Math.round(w * dpr); c.height = Math.round(H * scale * dpr);
    redrawPage(i);
  });
}
new ResizeObserver(() => { if (cur) sizeSheets(); }).observe(box);
const inkCol = c => c === 0 ? getComputedStyle(document.body).color : COLORS[c];
const ctxOf = i => sheets()[i]?.firstElementChild.getContext('2d');
function seg(ctx, s, x0, y0, x1, y1, pr, k = scale * dpr, ink = inkCol) {
  const t = typeOf(s), [w, a] = penStyle(t, sizeOf(s), pr);
  ctx.save(); ctx.lineCap = t === 4 ? 'butt' : 'round'; ctx.strokeStyle = ink(s[0]); ctx.globalAlpha = a;
  ctx.lineWidth = Math.max(0.6, w) * k;
  ctx.beginPath(); ctx.moveTo(x0 * k, y0 * k); ctx.lineTo(x1 * k, y1 * k); ctx.stroke(); ctx.restore();
}
function drawStroke(ctx, s, k = scale * dpr, ink = inkCol) {
  if (s.length === 5) {
    const [w, a] = penStyle(typeOf(s), sizeOf(s), s[4]);
    ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = ink(s[0]); ctx.beginPath(); ctx.arc(s[2] * k, s[3] * k, Math.max(0.6, w) / 2 * k, 0, 7); ctx.fill(); ctx.restore(); return;
  }
  if (typeOf(s) === 4) {   // 형광펜은 한 번에 그려 겹침 얼룩 없이
    const [w, a] = penStyle(4, sizeOf(s), 50);
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = ink(s[0]); ctx.lineWidth = w * k; ctx.lineCap = 'butt'; ctx.lineJoin = 'round';
    ctx.beginPath(); ctx.moveTo(s[2] * k, s[3] * k); for (let i = 5; i < s.length; i += 3) ctx.lineTo(s[i] * k, s[i+1] * k); ctx.stroke(); ctx.restore(); return;
  }
  for (let i = 5; i < s.length; i += 3) seg(ctx, s, s[i-3], s[i-2], s[i], s[i+1], s[i+2], k, ink);
}
function redrawPage(i) {
  const ctx = ctxOf(i); if (!ctx || !pages[i]) return;
  const cv = ctx.canvas, k = scale * dpr;
  ctx.clearRect(0, 0, cv.width, cv.height);
  const dark = matchMedia('(prefers-color-scheme: dark)').matches;   // 캔버스는 CSS light-dark()를 못 읽으므로 직접 고름
  drawPaper(ctx, papers[i], k, dark ? '#2c3a4a' : '#d6e0f0', dark ? '#5a2e33' : '#f0b8b8');
  pages[i].filter(s => typeOf(s) === 4).forEach(s => drawStroke(ctx, s));
  pages[i].filter(s => typeOf(s) !== 4).forEach(s => drawStroke(ctx, s));
}
const pt = (e, i) => { const r = sheets()[i].getBoundingClientRect(); return [Math.round((e.clientX - r.left) / scale), Math.round((e.clientY - r.top) / scale), Math.round((e.pointerType === 'pen' ? e.pressure : .5) * 100)]; };
const ok = e => !penOnly || e.pointerType !== 'touch';
function eraseAt(i, [x, y]) {
  const before = pages[i].length;
  pages[i] = pages[i].filter(s => { for (let j = 2; j < s.length; j += 3) if (Math.abs(s[j] - x) < 14 && Math.abs(s[j+1] - y) < 14) return false; return true; });
  if (pages[i].length !== before) { redrawPage(i); changed(); }
}
box.addEventListener('pointerdown', e => {
  const sh = e.target.closest('.sheet'); if (!sh || !ok(e)) return;
  e.preventDefault(); if (!ready) return;
  sh.setPointerCapture(e.pointerId);
  const i = +sh.dataset.i, p = pt(e, i); livePage = i; lastT = e.timeStamp;
  if (erasing) { undoStack.push({i, prev: pages[i].slice()}); live = 'erase'; eraseAt(i, p); return; }
  live = [pen.c, pen.t * 16 + pen.z[pen.t], ...p];
});
box.addEventListener('pointermove', e => {
  if (!live || !ok(e)) return; e.preventDefault();
  const list = e.getCoalescedEvents?.() || [], ctx = ctxOf(livePage);
  for (const ce of (list.length ? list : [e])) {
    if (ce.timeStamp <= lastT) continue;   // iPad Safari가 이전 좌표를 다시 넘기는 경우 건너뜀
    lastT = ce.timeStamp;
    const p = pt(ce, livePage);
    if (live === 'erase') { eraseAt(livePage, p); continue; }
    const n = live.length;
    if (Math.abs(p[0] - live[n-3]) + Math.abs(p[1] - live[n-2]) < 1) continue;
    live.push(...p);
    seg(ctx, live, live[n-3], live[n-2], p[0], p[1], p[2]);
  }
});
function endStroke() {
  if (!live) return;
  if (live !== 'erase') {
    undoStack.push({i: livePage, prev: pages[livePage].slice()});
    pages[livePage].push(live); if (typeOf(live) === 4) redrawPage(livePage); changed();
  }
  live = null;
}
box.addEventListener('pointerup', endStroke);
box.addEventListener('pointercancel', endStroke);
// 펜만 인식: 손가락은 화면 스크롤, 펜슬(stylus)만 필기
const stopStylus = e => { if ((!penOnly || [...e.touches].some(t => t.touchType === 'stylus')) && e.target.closest('.sheet')) e.preventDefault(); };
box.addEventListener('touchstart', stopStylus, {passive: false});
box.addEventListener('touchmove', stopStylus, {passive: false});
box.addEventListener('change', e => {
  const s = e.target.closest('select[data-i]'); if (!s || !ready) return;
  const i = +s.dataset.i; papers[i] = s.value; ls.set('paper', s.value); redrawPage(i); changed();
});
box.addEventListener('click', e => {
  const b = e.target.closest('.clr'); if (!b || !ready) return;
  if (!b.dataset.armed) { b.dataset.armed = '1'; b.textContent = '정말 비울까요?'; setTimeout(() => { delete b.dataset.armed; b.textContent = '이 쪽 비우기'; }, 3000); return; }
  const i = +b.dataset.i; undoStack.push({i, prev: pages[i].slice()}); pages[i] = []; redrawPage(i); changed();
  delete b.dataset.armed; b.textContent = '이 쪽 비우기';
});
$('addPage').onclick = () => {
  if (!ready) return;
  pages.push([]); papers.push(papers[papers.length - 1] || defPaper()); buildSheets(); changed();
  sheets()[pages.length - 1].scrollIntoView({behavior: 'smooth', block: 'start'});
};
$('delPage').onclick = () => {
  const b = $('delPage'); if (!ready || pages.length < 2) return;
  if (!b.dataset.armed) { b.dataset.armed = '1'; b.textContent = `${pages.length}쪽을 삭제할까요?`; setTimeout(() => { delete b.dataset.armed; b.textContent = '마지막 쪽 삭제'; }, 3000); return; }
  delete b.dataset.armed; b.textContent = '마지막 쪽 삭제';
  pages.pop(); papers.length = pages.length; undoStack = undoStack.filter(u => u.i < pages.length); buildSheets(); changed();
};
function penUI() {
  document.querySelectorAll('#types button').forEach(b => b.classList.toggle('on', !erasing && +b.dataset.t === pen.t));
  document.querySelectorAll('.sw').forEach(b => b.classList.toggle('on', !erasing && +b.dataset.c === pen.c));
  $('eraser').classList.toggle('on', erasing);
  const z = pen.z[pen.t]; $('size').value = z; $('sizeV').textContent = z;
  const [w, a] = penStyle(pen.t, z, 60), dot = $('sizeDot'), px = Math.min(34, Math.max(2, w * 0.8));
  dot.style.width = dot.style.height = px + 'px'; dot.style.opacity = a; dot.style.background = pen.c === 0 ? 'var(--ink)' : COLORS[pen.c];
  ls.set('pen', pen);
}
$('types').addEventListener('click', e => { const b = e.target.closest('button[data-t]'); if (!b) return; pen.t = +b.dataset.t; erasing = false; if (pen.t === 4 && pen.c !== 1 && pen.c < 3) pen.c = 3; penUI(); });
document.querySelectorAll('.sw').forEach(b => b.onclick = () => { pen.c = +b.dataset.c; erasing = false; penUI(); });
$('size').addEventListener('input', e => { pen.z[pen.t] = +e.target.value; penUI(); });
$('eraser').onclick = () => { erasing = !erasing; penUI(); };
$('undo').onclick = () => { const u = undoStack.pop(); if (!u || u.i >= pages.length) return; pages[u.i] = u.prev; redrawPage(u.i); changed(); };
$('penOnly').onclick = () => { penOnly = !penOnly; $('penOnly').classList.toggle('on', penOnly); box.classList.toggle('pen', penOnly); };
$('memo').addEventListener('input', changed);
penUI();

/* ================= 저장 (기기에 즉시, 드라이브는 뒤이어) ================= */
function changed() { if (!ready) return; dirty = true; $('saveStat').textContent = '저장 대기…'; clearTimeout(saveTimer); saveTimer = setTimeout(flush, 500); }
let flushing = Promise.resolve();
function flush() { flushing = flushing.then(doFlush, doFlush); return flushing; }
async function doFlush() {
  clearTimeout(saveTimer); if (!dirty || !cur) return;
  const d = cur; dirty = false;
  const prev = await idb.get('notes', d).catch(() => null);
  const n = summarize({d, pages: pages.map(p => p.slice()), ps: papers.slice(0, pages.length), t: $('memo').value, u: Date.now(), synced: false, fid: prev?.fid});
  try {
    await idb.put('notes', n);
    if (cur === d && !dirty) $('saveStat').textContent = wasConnected() ? '저장됨 · 백업 대기' : '저장됨 · 이 기기';
    if (d.slice(0, 7) === monthKey(view)) { if (n.i || n.p) index[d] = {p: n.p, i: n.i}; else delete index[d]; }
    syncSoon(); calQueue(d); renderCalStat();
  } catch (e) {
    dirty = true; $('saveStat').textContent = '저장 실패 — 다시 시도합니다'; saveTimer = setTimeout(flush, 3000);
  }
}
window.addEventListener('pagehide', () => { flush(); });
document.addEventListener('visibilitychange', () => {
  if (document.hidden) flush();
  else { if (wasConnected() && !tokenOk() && navigator.onLine && CFG.clientId && !cur && !ls.get('needInteractive')) connect(true); else { syncSoon(300); loadEvents(); } }
});
window.addEventListener('online', () => { gStat(); syncSoon(300); loadEvents(); });
window.addEventListener('offline', gStat);
matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => { if (cur) sizeSheets(); });
setInterval(() => { if (!document.hidden) { syncAll(); loadEvents(); } }, 120000);

/* ================= 설정 · 백업 파일 ================= */
function openSettings() {
  const c = !!CFG.clientId;
  $('gInfo').textContent = !c ? 'config.js에 구글 OAuth 클라이언트 ID를 넣어야 구글 연결을 쓸 수 있습니다. 그 전에도 필기는 이 기기에 저장됩니다.'
    : wasConnected() ? (tokenOk() ? '연결됨. 캘린더 일정을 보고 추가할 수 있고, 필기는 구글드라이브 앱 전용 공간에 백업됩니다.' + (lastSync ? ` 마지막 백업 ${new Date(lastSync).toLocaleString('ko-KR')}` : '') : '연결이 만료되었습니다. 다시 연결을 눌러 주세요.')
    : '연결하면 구글캘린더 일정을 보고 추가할 수 있고, 필기가 내 구글드라이브의 앱 전용 공간에 백업됩니다.';
  $('gConnect').textContent = wasConnected() ? '다시 연결' : '구글 연결';
  $('gConnect').disabled = !c; $('gSync').disabled = !(wasConnected() && tokenOk()); $('gOff').disabled = !wasConnected();
  $('verInfo').textContent = `펜슬 다이어리 ${APP_VERSION}`;
  $('autoCal').checked = autoCalOn();
  $('scopeInfo').textContent = wasConnected() && !hasFileScope() ? '필기 이미지 첨부를 쓰려면 "다시 연결"을 눌러 드라이브 파일 권한을 허용해 주세요.' : '';
  $('fileMsg').textContent = '';
  if (!$('settings').open) $('settings').showModal();
}
$('openSet').onclick = openSettings;
$('closeSet').onclick = () => $('settings').close();
$('autoCal').onchange = e => { ls.set('autoCal', e.target.checked); renderCalStat(); if (e.target.checked) calRun(); };
$('gConnect').onclick = () => connect(false);
$('gSync').onclick = async () => { await flush(); await syncAll(); openSettings(); };
$('gOff').onclick = () => { disconnect(); openSettings(); };
$('exportBtn').onclick = async () => {
  await flush();
  const notes = (await idb.all('notes')).map(n => ({d: n.d, pages: n.pages, ps: n.ps || [], t: n.t, u: n.u}));
  const blob = new Blob([JSON.stringify({app: 'pencil-diary', v: 1, exported: Date.now(), notes})], {type: 'application/json'});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `diary-backup-${ymd(new Date())}.json`;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  $('fileMsg').textContent = `노트 ${notes.length}개를 내보냈습니다`;
};
$('importBtn').onclick = () => $('importFile').click();
$('importFile').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  try {
    const data = JSON.parse(await f.text());
    if (!Array.isArray(data.notes)) throw new Error('형식 오류');
    let n = 0;
    for (const x of data.notes) {
      if (!/^\d{4}-\d{2}-\d{2}$/.test(x.d) || !Array.isArray(x.pages)) continue;
      const l = await idb.get('notes', x.d);
      if (l && l.u >= (+x.u || 0)) continue;
      await idb.put('notes', summarize({d: x.d, pages: x.pages, ps: Array.isArray(x.ps) ? x.ps : [], t: String(x.t || ''), u: +x.u || Date.now(), synced: false, fid: l?.fid})); n++;
    }
    $('fileMsg').textContent = `노트 ${n}개를 가져왔습니다`;
    loadIndex(); syncSoon(500); if (cur) loadNoteIntoView(cur);
  } catch (err) { $('fileMsg').textContent = '가져오기 실패: 다이어리 백업 파일이 아닙니다'; }
};

/* ================= 시작 ================= */
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) navigator.serviceWorker.register('sw.js').catch(() => {});
parseOAuthReturn();
gStat(); renderCal(); monthChanged(); route();
if (wasConnected() && CFG.clientId && navigator.onLine) {
  if (tokenOk()) syncSoon(200);
  else if (!ls.get('needInteractive')) connect(true);   // 만료되면 조용히 다시 받기
}
if (tokenOk()) ls.del('needInteractive');
}
