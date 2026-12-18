/* 펜슬 다이어리 PWA
   - 노트는 이 기기의 IndexedDB에 먼저 저장 (오프라인에서도 동작)
   - 구글 연결 시: 구글드라이브 앱 전용 폴더(appDataFolder)에 동기화, 구글캘린더 일정 보기·추가·삭제·링크 */
'use strict';
{
const APP_VERSION = '2.2.0';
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
  // v1.96 시안 C6: 연결이 닫히거나(iOS가 뒤로 보낸 앱의 저장소를 닫음) 열기가 실패하면 다음 번에 새로 엶
  const open = () => {
    if (op) return op;
    const mine = op = new Promise((res, rej) => {
      const r = indexedDB.open('pencil-diary', 1);
      r.onupgradeneeded = () => { const db = r.result; db.createObjectStore('notes', {keyPath: 'd'}); db.createObjectStore('kv'); };
      r.onsuccess = () => { const db = r.result; db.onclose = () => { if (op === mine) op = null; }; db.onversionchange = () => { db.close(); if (op === mine) op = null; }; res(db); };
      r.onerror = () => { if (op === mine) op = null; rej(r.error); };
    });
    return mine;
  };
  const tx1 = async (store, mode, fn) => {
    const db = await open();
    return new Promise((res, rej) => {
      const t = db.transaction(store, mode), req = fn(t.objectStore(store));
      let out; if (req) req.onsuccess = () => { out = req.result; };
      t.oncomplete = () => res(out); t.onerror = () => rej(t.error); t.onabort = () => rej(t.error);
    });
  };
  const tx = (store, mode, fn) => tx1(store, mode, fn).catch(e => {   // 닫힌 연결이면 한 번만 새로 열고 다시 시도
    if (e && (e.name === 'InvalidStateError' || e.name === 'UnknownError' || /clos/i.test(e.message || ''))) { op = null; return tx1(store, mode, fn); }
    throw e;
  });
  return {
    get: (s, k) => tx(s, 'readonly', st => st.get(k)),
    put: (s, v, k) => tx(s, 'readwrite', st => k === undefined ? st.put(v) : st.put(v, k)),
    del: (s, k) => tx(s, 'readwrite', st => st.delete(k)),
    range: (s, a, b) => tx(s, 'readonly', st => st.getAll(IDBKeyRange.bound(a, b))),
    all: s => tx(s, 'readonly', st => st.getAll()),
    reopen: () => { const p = op; op = null; p?.then(db => { try { db.close(); } catch (e) {} }, () => {}); },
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
  if (!CFG.clientId) { openSettings('google'); return; }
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
  c.className = 'chip ' + cls; c.title = txt + ' (누르면 설정)';
  refreshBk();
  s.textContent = cls === 'ok' && lastSync ? '백업 ' + hm(lastSync) : (!CFG.clientId || !wasConnected()) ? '이 기기에만 저장' : txt;   // v1.35 시안 버전은 글자 칩으로 보임   // 상단 메뉴가 넘치지 않게 짧게
}
$('gStat').onclick = () => { if (CFG.clientId && wasConnected() && !tokenOk() && navigator.onLine) connect(false); else openSettings('google'); };

/* ================= 구글드라이브 동기화 ================= */
const DRIVE = 'https://www.googleapis.com/drive/v3/files', UP = 'https://www.googleapis.com/upload/drive/v3/files';
async function listRemote() {
  const out = new Map(); let pt = '';
  do {
    const q = new URLSearchParams({spaces: 'appDataFolder', fields: 'nextPageToken,files(id,name,appProperties)', pageSize: '1000', ...(pt ? {pageToken: pt} : {})});
    const r = await api(DRIVE + '?' + q);
    for (const f of r.files || []) if (/^note-(\d{4}-\d{2}-\d{2}|w\d{4}-\d{2}-\d{2}|[mh]\d{4}-\d{2}|todo|b[a-z0-9]{4,12})\.json$|^(roadmap|routines)\.json$|^link-(dates|events)\.json$/.test(f.name)) {
      const v = {id: f.id, u: +(f.appProperties?.u || 0)}, old = out.get(f.name);
      if (!old || v.u > old.u) out.set(f.name, v);   // 같은 이름이 여럿이면(예전 버전이 routines.json을 고칠 때마다 새로 만듦) 가장 최근 것
    }
    pt = r.nextPageToken || '';
  } while (pt);
  return out;
}
async function upload(n, fid) {
  const b = 'diary' + Math.random().toString(36).slice(2);
  const meta = fid ? {appProperties: {u: String(n.u)}} : {name: `note-${n.d}.json`, parents: ['appDataFolder'], appProperties: {u: String(n.u)}};
  const body = `--${b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify(meta)}\r\n--${b}\r\nContent-Type: application/json\r\n\r\n${JSON.stringify({d: n.d, pages: n.pages, ps: n.ps, ws: n.ws || [], t: n.t, u: n.u, bk: n.bk})}\r\n--${b}--`;
  const r = await api(fid ? `${UP}/${fid}?uploadType=multipart&fields=id` : `${UP}?uploadType=multipart&fields=id`,
    {method: fid ? 'PATCH' : 'POST', headers: {'Content-Type': 'multipart/related; boundary=' + b}, body});
  return r.id;
}
let syncAgain = false, syncTimer = null;
// 무거운 뒷작업(전체 동기화·캘린더 이미지)은 화면을 만지는 동안 미룸: 쓰다가 잠깐 멈출 때마다 앱이 몇 초씩 굳던 원인
let lastTouchAt = 0; ['pointerdown', 'touchstart'].forEach(ev => window.addEventListener(ev, () => { lastTouchAt = performance.now(); }, {capture: true, passive: true}));
const IDLE_MS = 15000;
const whenIdle = (fn, keep) => function run() { const left = IDLE_MS - (performance.now() - lastTouchAt); if (left > 0 && !document.hidden) { keep(setTimeout(run, left)); return; } fn(); };   // 다시 예약한 타이머도 keep으로 넘겨 clearTimeout이 지울 수 있게
const syncSoon = (ms = 3000) => { clearTimeout(syncTimer); syncTimer = setTimeout(whenIdle(syncAll, id => { syncTimer = id; }), ms); };
async function syncAll() { const t0 = performance.now(); try { await syncAll0(); } finally { perfNote('구글 동기화(전체 시간)', performance.now() - t0); } }
async function syncAll0() {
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
    await syncRoad(remote); await syncRoutines(remote); await syncLinks(remote).catch(() => {});
    for (const [name, r] of remote) {
      if (!name.startsWith('note-')) continue;
      const d = name.slice(5, -5), l = lmap.get(d);
      if (!validKey(d)) continue;
      if (l && r.u <= l.u) continue;
      if (d === cur && dirty) continue;
      const c = await api(`${DRIVE}/${r.id}?alt=media`);
      const data = typeof c === 'string' ? JSON.parse(c) : c;
      const now = await idb.get('notes', d);
      if (now && now.u >= r.u) continue;
      await idb.put('notes', summarize({d, pages: Array.isArray(data.pages) ? data.pages : [[]], ps: Array.isArray(data.ps) ? data.ps : [], ws: 'ws' in Object(data) ? cleanWs(data.ws) : cleanWs(now?.ws), t: String(data.t || ''), u: r.u, synced: true, fid: r.id, ...(cleanBk(data.bk) || now?.bk ? {bk: cleanBk(data.bk) || now.bk} : {})}));   // 구버전 앱(ws 없음)이 올린 노트면 이 기기의 칸 상태 유지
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
      const sm = st.getHours() * 60 + st.getMinutes(), em = !et ? sm + 60 : ymd(et) === d ? et.getHours() * 60 + et.getMinutes() : 1440;   // 시간표 띠용 (분)
      (byDay[d] ||= []).push({id: e.id, label: tm + ' ' + title, time: tm + (et ? '–' + `${pad(et.getHours())}:${pad(et.getMinutes())}` : ''), title, desc, sm, em: Math.max(em, sm + 10)});
    }
  }
  for (const k in byDay) byDay[k].sort((a, b) => (a.allDay ? '' : a.time).localeCompare(b.allDay ? '' : b.time));
}
let evReq = 0;
// 데일리 시간표의 일정 띠: 열린 날의 일정이 바뀌었을 때만 데일리 쪽을 다시 그림
let evBandSig = '';
function redrawEvBands() {
  if (!cur || kindOf(cur) !== 'day') return;
  const sig = cur + JSON.stringify((byDay[cur] || []).filter(e => !e.allDay).concat(linkBands(cur)).map(e => [e.sm, e.em, e.title]));
  if (sig === evBandSig) return; evBandSig = sig;
  papers.forEach((p, i) => { if (ptype(p) === 'daily') redrawPage(i); });
}
async function loadEvents() {
  const key = 'ev-' + monthKey(view), my = ++evReq;
  const cached = await idb.get('kv', key).catch(() => null);
  if (cached && my === evReq) { events = cached; groupEvents(); renderCal(); if (cur) { renderDayEv(); redrawEvBands(); } }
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
    groupEvents(); renderCal(); if (cur) { renderDayEv(); redrawEvBands(); }
  } catch (e) { if (cur) { $('evMsg').className = 'msg err'; $('evMsg').textContent = '일정 불러오기 실패: ' + errText(e); } }
  gStat();
}

/* ================= 달력 화면 ================= */
let view = new Date(); view.setDate(1);
let index = {}, cur = null;
const monthKey = d => `${d.getFullYear()}-${pad(d.getMonth()+1)}`;
/* 노트 종류(키): 날짜 YYYY-MM-DD(그날 노트, 첫 쪽 데일리 플래너) · 주간 wYYYY-MM-DD(월요일) · 월간 mYYYY-MM · 습관 hYYYY-MM · 할 일 todo */
const kindOf = k => /^\d{4}-\d{2}-\d{2}$/.test(k) ? 'day' : /^w\d{4}-\d{2}-\d{2}$/.test(k) ? 'week' : /^m\d{4}-\d{2}$/.test(k) ? 'month' : /^h\d{4}-\d{2}$/.test(k) ? 'habit' : k === 'todo' ? 'todo' : /^b[a-z0-9]{4,12}$/.test(k) ? 'book' : null;   // v1.95 공책 b<id>
/* v1.95 공책: 이름·표지 색·종이를 노트의 bk 칸에 저장 (동기화·내보내기에 함께 실림, 지우면 del 표시만 → 휴지통) */
const BOOK_COLORS = ['#A8475F', '#3E63C9', '#3D8B5A', '#B7791F', '#7B5CC4', '#2A2224', '#C2410C', '#7A7272'];
const BOOK_PAPERS = [['blank', '무지'], ['lined', '줄'], ['grid', '모눈'], ['dot', '점']];
const cleanBk = v => { if (!v || typeof v !== 'object') return null; const o = {n: String(v.n || '').trim().slice(0, 40) || '공책', c: BOOK_COLORS.includes(v.c) ? v.c : '', pp: BOOK_PAPERS.some(p => p[0] === v.pp) ? v.pp : 'lined'}; if (+v.del > 0) o.del = +v.del; if (typeof v.ph === 'string' && /^data:image\/(jpeg|webp);base64,[A-Za-z0-9+/=]+$/.test(v.ph) && v.ph.length <= 160000) o.ph = v.ph; if (v.x) o.x = 1; return o; };   // v1.96 ph 내 사진 표지(줄인 JPEG) · x 휴지통 30일 지나 비움
const bookNames = {};
const dateOf = k => { const t = kindOf(k); return t === 'day' ? parse(k) : t === 'week' ? parse(k.slice(1)) : t === 'month' || t === 'habit' ? parse(k.slice(1) + '-01') : new Date(); };
const validKey = k => !!kindOf(k) && !isNaN(dateOf(k));
const monFirst = () => ls.get('weekStart') !== 'sun';   // v1.57 시안: 달력은 월요일 시작 (설정 › 디자인 › 주 시작)
const dowOff = d => monFirst() ? (d.getDay() + 6) % 7 : d.getDay();
const mondayOf = d => { const m = new Date(d); m.setHours(0, 0, 0, 0); m.setDate(m.getDate() - ((m.getDay() + 6) % 7)); return m; };
const weekKey = d => 'w' + ymd(mondayOf(d));
const monthPlanKey = d => 'm' + monthKey(d);
const habitKey = d => 'h' + monthKey(d);
const isoWeekNum = t => { const a = new Date(Date.UTC(t.getFullYear(), t.getMonth(), t.getDate())); const dn = a.getUTCDay() || 7; a.setUTCDate(a.getUTCDate() + 4 - dn); const y0 = new Date(Date.UTC(a.getUTCFullYear(), 0, 1)); return Math.ceil(((a - y0) / 864e5 + 1) / 7); };
const PLAN_PAPER = {day: 'daily', week: 'weekly', month: 'monthly', habit: 'habit', todo: 'todo'};
/* 하루 요약: 데일리·일기·감사 일기 서식에서 고른 날씨·기분·물, 데일리 할 일 진행 → 월·주·연간 보기에 표시 */
const DAILY_TODO_Y = n => 586 + n * 47;                 // 데일리 '할 일' n번째 줄의 글씨 자리(밑줄은 +6)
const MOOD_COL = ['#3f9e6e', '#8cc56b', '#e2b93b', '#ee8f55', '#d65f6b'], MD_NAME = ['아주 좋음', '좋음', '보통', '나쁨', '아주 나쁨'];
const WX_COL = ['#e9a91c', '#8fa3b0', '#4f8fd0', '#7fb8c9', '#6fae84'], WX_NAME = ['맑음', '흐림', '비', '눈', '바람'];
const WX_SVG = [
  '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4"/>',
  '<path d="M7 18h10a4 4 0 0 0 0-8 6 6 0 0 0-11.5 1.5A3.3 3.3 0 0 0 7 18z"/>',
  '<path d="M7 14h10a3.5 3.5 0 0 0 0-7 5 5 0 0 0-10 1A3 3 0 0 0 7 14z"/><path d="M9 17l-1 3M13 17l-1 3M17 17l-1 3"/>',
  '<path d="M7 14h10a3.5 3.5 0 0 0 0-7 5 5 0 0 0-10 1A3 3 0 0 0 7 14z"/><path d="M9 18h.01M13 20h.01M17 18h.01" stroke-width="2.6"/>',
  '<path d="M3 9h11a2.5 2.5 0 1 0-2.5-2.5M3 13h15a2.5 2.5 0 1 1-2.5 2.5M3 17h7"/>'];
function daySum(n) {
  if (!n) return null;
  const ws = cleanWs(n.ws), ps = n.ps || [], o = {};
  ws.forEach((w, i) => {
    const t = ptype(ps[i]);
    if (t === 'daily' || t === 'diary' || t === 'gratitude') for (const k of ['wx', 'md', 'wa']) if (w[k] && !o[k]) o[k] = w[k];
    if (t === 'daily' && o.todo == null) {                // 할 일: 글씨가 있거나 체크된 줄 수 대비 완료 수
      const rows = new Set();
      for (const s of n.pages[i] || []) { const x = s[2], y = s[3]; if (x >= 86 && x <= 482) { const r = Math.floor((y - DAILY_TODO_Y(0) + 38) / 47); if (r >= 0 && r < 9) rows.add(r); } }
      let done = 0; for (let r = 0; r < 9; r++) { if (w['c' + r] || w['r' + r] || w['kt' + r]) rows.add(r); if (w['c' + r] === 1) done++; if (w['c' + r] === 3) rows.delete(r); }   // 버린 할 일은 완료율에서 뺌
      if (rows.size) o.todo = [done, rows.size];
    }
  });
  return Object.keys(o).length ? o : null;
}
function sumHtml(o, big) {
  if (!o) return '';
  return `<div class="dsum${big ? ' big' : ''}">`
    + (o.wx ? `<svg viewBox="0 0 24 24" style="color:${WX_COL[o.wx - 1]}" role="img" aria-label="날씨 ${WX_NAME[o.wx - 1]}">${WX_SVG[o.wx - 1]}</svg>` : '')
    + (o.md ? `<i class="mdot" style="background:${MOOD_COL[o.md - 1]}" role="img" aria-label="기분 ${MD_NAME[o.md - 1]}" title="기분 ${MD_NAME[o.md - 1]}"></i>` : '')
    + (o.todo ? `<span class="dtodo${o.todo[0] >= o.todo[1] ? ' all' : ''}" title="할 일 ${o.todo[1]}개 중 ${o.todo[0]}개 완료">✓${o.todo[0]}/${o.todo[1]}</span>` : '')
    + (o.wa ? `<span class="dwa" title="물 ${o.wa * 250}ml">💧${o.wa}</span>` : '') + '</div>';
}
function keyLabel(k) {
  const t = kindOf(k), dt = dateOf(k);
  if (t === 'day') return `${dt.getMonth()+1}월 ${dt.getDate()}일 ${'일월화수목금토'[dt.getDay()]}요일`;
  if (t === 'week') { const e = new Date(dt); e.setDate(dt.getDate() + 6); return `주간 플래너 · ${dt.getMonth()+1}월 ${dt.getDate()}일 – ${e.getMonth() !== dt.getMonth() ? e.getMonth()+1 + '월 ' : ''}${e.getDate()}일`; }
  if (t === 'month') return `${dt.getFullYear()}년 ${dt.getMonth()+1}월 월간 계획`;
  if (t === 'habit') return `${dt.getFullYear()}년 ${dt.getMonth()+1}월 습관 트래커`;
  if (t === 'book') return bookNames[k] || '공책';
  return '할 일';
}
// 그 기간 안에서 오늘이 있으면 오늘, 없으면 기간의 첫날
function focusDay(k) {
  const t = kindOf(k), dt = dateOf(k), now = new Date(); now.setHours(0, 0, 0, 0);
  if (t === 'day') return dt;
  if (t === 'week') { const e = new Date(dt); e.setDate(dt.getDate() + 6); return now >= dt && now <= e ? now : dt; }
  if (t === 'month' || t === 'habit') return monthKey(now) === monthKey(dt) ? now : dt;
  return now;
}
function setTitle(num, en, ko, aria) {   // 큰 세리프 숫자 + 기울인 영문 + 자간 넓은 작은 글씨
  const t = $('mLabel'); t.classList.add('big'); t.setAttribute('aria-label', aria);
  t.innerHTML = `<span class="tn" aria-hidden="true">${num}</span><span class="ts" aria-hidden="true"><span class="te">${en}</span><span class="tk">${ko}</span></span>`;
}
function renderCal() {
  if (viewMode !== 'month') { if (viewMode === 'week' && !cur) renderWeek(); return; }
  setTitle(pad(view.getMonth()+1), MONTHS_EN[view.getMonth()], `${view.getFullYear()}`, `${view.getFullYear()}년 ${view.getMonth()+1}월`);
  const start = new Date(view); start.setDate(1 - dowOff(view));
  { const dw = document.querySelector('.dow'); if (dw) { const L = monFirst() ? '월화수목금토일' : '일월화수목금토'; dw.classList.toggle('mf', monFirst()); dw.innerHTML = L.split('').map(c => `<div>${c}</div>`).join(''); } }
  const t = ymd(new Date()); let h = '';
  for (let i = 0; i < 42; i++) {
    const d = new Date(start); d.setDate(start.getDate() + i);
    const k = ymd(d), evs = byDay[k] || [], inMonth = d.getMonth() === view.getMonth(), ix = inMonth ? index[k] : null;
    const hn = holOf(k), cls = ['cell', inMonth ? '' : 'out', d.getDay() === 0 || hn ? 'sun' : d.getDay() === 6 ? 'sat' : '', hn ? 'hol' : '', k === t ? 'today' : '', ix?.a ? 'a' + (ix.a >= 120 ? 3 : ix.a >= 30 ? 2 : 1) : ''].join(' ');
    h += `<div class="${cls}" tabindex="0" data-d="${k}"><div class="n"><span>${d.getDate()}</span>${hn && inMonth ? `<small class="hn">${esc(hn)}</small>` : ''}${d.getDay() === 1 ? `<button class="wk" data-w="${weekKey(d)}" title="이 주 주간 플래너" aria-label="${isoWeekNum(d)}주차 주간 플래너">W${isoWeekNum(d)}</button>` : ''}${ix && (ix.i || ix.p) ? '<em class="ink" title="메모 있음">✎</em>' : ''}</div>` + (ix?.s ? sumHtml(ix.s) : '')
      + linkOn(k).slice(0, 2).map(x => `<div class="ev lkev${x.done ? ' done' : ''}" title="마인드맵 · ${esc(x.path)}">${x.e === k ? '⚑' : '▷'} ${esc(x.path.split(' › ').pop())}</div>`).join('')
      + evs.slice(0, 3).map(e => `<div class="ev">${esc(e.label)}</div>`).join('')
      + (evs.length > 3 ? `<div class="more">+${evs.length - 3}개</div>` : '')
      + (ix && ix.p ? `<div class="prev">${esc(ix.p)}</div>` : '') + '</div>';
  }
  $('grid').innerHTML = h;
  monthEmptyTip();
}
async function loadIndex() {
  const mk = monthKey(view);
  try {
    const ns = await idb.range('notes', mk + '-01', mk + '-31');
    if (mk !== monthKey(view)) return;
    index = {}; for (const n of ns) { const s = daySum(n), a = (n.pages || []).reduce((t, pg) => t + (Array.isArray(pg) ? pg.length : 0), 0); if (n.i || n.p || s || a) index[n.d] = {p: n.p, i: n.i, s, a}; }   // a = 획 수 (v1.35 월 칸 기록량)
  } catch { index = {}; }
  monthEmptyTip.mk = mk;
  renderCal();
}
function monthChanged() { renderCal(); loadIndex(); loadEvents(); const y = view.getFullYear(); if (holGoogle[y] === undefined) loadHolidays(y).then(() => { if (viewMode === 'month') renderCal(); }); }
$('grid').addEventListener('click', e => { const w = e.target.closest('.wk'); if (w) { e.stopPropagation(); openNote(w.dataset.w); return; } const c = e.target.closest('.cell'); if (c) openNote(c.dataset.d); });
$('grid').addEventListener('keydown', e => { if (e.key === 'Enter') { const c = e.target.closest('.cell'); if (c) openNote(c.dataset.d); } });
$('prev').onclick = () => { view.setMonth(view.getMonth() - 1); monthChanged(); };
$('next').onclick = () => { view.setMonth(view.getMonth() + 1); monthChanged(); };
$('today').onclick = () => { view = new Date(); view.setDate(1); monthChanged(); };

/* ================= 노트 ================= */
let pages = [[]], papers = [], undoStack = [], redoStack = [], dirty = false, saveTimer = null, ready = false;
// 서식 칸 상태: 쪽마다 {칸id: 값} — 체크(1), 하나 고르기(번호), 개수(1~n). 노트의 ws 배열로 저장·동기화
let wstate = [{}];
const cleanWs = v => Array.isArray(v) ? v.map(o => { const r = {}; if (o && typeof o === 'object') for (const [k, x] of Object.entries(o)) if (/^[a-z]{1,3}\d{0,3}(_\d{1,3})?$/.test(k) && Number.isInteger(x) && x >= 0 && x <= 99) r[k] = x; else if (/^kt\d$/.test(k) && typeof x === 'string' && x.trim()) r[k] = x.trim().slice(0, 60); return r; }) : [];
const summarize = n => { const t = (n.t || '').trim(); return {...n, p: t.split('\n')[0].slice(0, 40), i: n.pages.some(p => p.length) || (n.ws || []).some(o => o && Object.keys(o).length)}; };
async function loadNoteIntoView(d, fromSync) {
  const n = await idb.get('notes', d).catch(() => null);
  if (cur !== d) return;
  if (n?.bk) { bookNames[d] = n.bk.n; $('dLabel').textContent = n.bk.n; }
  pages = n?.pages?.length ? n.pages.map(p => p.slice()) : [[]];
  papers = pages.map((_, i) => n?.ps?.[i] ? paperVal(ptype(n.ps[i]), pcolor(n.ps[i])) : n ? 'lined' : i === 0 ? paperVal(PLAN_PAPER[kindOf(d)], pcolor(defPaper())) : defPaper());   // 예전 노트는 줄 노트, 새 노트 첫 쪽은 플래너
  wstate = pages.map((_, i) => ({...(cleanWs(n?.ws)[i] || {})}));
  $('memo').value = n?.t || '';
  if (!fromSync) { undoStack = []; redoStack = []; histOpen(false); }
  undoUi();
  const rtAdded = !fromSync && kindOf(d) === 'day' && await applyRoutines(d, false);
  if (cur !== d) return;
  ready = true; $('memo').disabled = false;
  if (fromSync) { setLocal('saved', n?.u); SS.pullUntil = Date.now() + 1500; setBackup('pull'); refreshBk(); }
  else if (n) { setLocal('saved', n.u); SS.pullUntil = 0; setBackup(bkOf(n)); }
  else { SS.lt = 0; setLocal('none'); SS.pullUntil = 0; setBackup(wasConnected() ? 'wait' : 'off'); }
  showSaveFail(false);
  buildSheets();
  if (rtAdded) changed();
  if (!fromSync) { emptyTip(d); kindPenOpen(d); }
}
// v1.35 저장 문구: 실제로 저장이 끝난 뒤에만 '저장됨', 어디에 있는지 분명히
const DEV = /iPad/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1) ? 'iPad' : '기기';
/* v2.2 저장·백업 상태: 상단 상자 하나에 [기기][구름] 아이콘 두 개, 색으로 상태, 누르면 짧은 안내 */
var SS = {l: 'none', lt: 0, b: 'off', pullUntil: 0};
const SS_L = {none: () => '아직 쓴 내용 없음', saving: () => '저장 중…', saved: () => '저장됨' + (SS.lt ? ' ' + hm(SS.lt) : ''), fail: () => '저장 실패 · 다시 시도 중'};
const SS_B = {off: () => '백업 안 함', wait: () => '백업 대기', done: () => '백업됨' + (lastSync ? ' ' + hm(lastSync) : ''), fail: () => '백업 실패', pull: () => '다른 기기에서 불러옴'};
function ssDraw() {
  const el = $('saveStat'); if (!el) return;
  el.dataset.l = SS.l; el.dataset.b = SS.b;
  const t = SS_L[SS.l]() + ', ' + SS_B[SS.b](); el.setAttribute('aria-label', t); el.title = t;
  const pop = $('ssPop'); if (pop && !pop.hidden) ssPopFill();
}
function setLocal(st, t) { SS.l = st; if (t) SS.lt = t; ssDraw(); }
function setBackup(st) { SS.b = st; ssDraw(); }
const bkOf = n => !wasConnected() ? 'off' : n?.synced ? 'done' : syncErr ? 'fail' : 'wait';
async function refreshBk() {   // 동기화가 끝나거나 실패하면 열린 노트의 구름 색을 바로 바꿈
  if (typeof SS === 'undefined' || !cur) return;
  const left = SS.pullUntil - Date.now(); if (left > 0) { clearTimeout(refreshBk.t); refreshBk.t = setTimeout(refreshBk, left + 20); return; }
  if (dirty || saving) { setBackup(wasConnected() ? 'wait' : 'off'); return; }
  const d = cur, n = await idb.get('notes', d).catch(() => null);
  if (cur === d && !dirty) setBackup(bkOf(n));
}
function ssPopFill() {
  const pop = $('ssPop'), el = $('saveStat');
  pop.innerHTML = `<div class="ln" data-l="${SS.l}">${el.querySelector('.ic-l').outerHTML}<span>${SS_L[SS.l]()}</span></div><div class="ln" data-b="${SS.b}">${el.querySelector('.ic-b').outerHTML}<span>${SS_B[SS.b]()}</span></div>`;
  const r = el.getBoundingClientRect(); pop.style.top = (r.bottom + 8) + 'px'; pop.style.left = (r.left + r.width / 2) + 'px';
}
function ssPop(open) {
  const pop = $('ssPop'); clearTimeout(ssPop.t);
  pop.hidden = !open; if (!open) return;
  ssPopFill(); ssPop.t = setTimeout(() => { pop.hidden = true; }, 3000);
}
var navStack = [], navPopping = false;                    // v1.42 [뒤로]: 노트에서 노트로 넘어간 길
async function openNote(d) {
  if (cur && cur !== d && !navPopping) { navStack = (navStack || []).concat(cur).slice(-20); }
  if (cur && cur !== d) await flush();
  cur = d; ready = false; { const et = $('emptyTip'); if (et) et.hidden = true; }
  if (location.hash !== '#d-' + d) location.hash = 'd-' + d;
  const dt = dateOf(d);
  $('dLabel').textContent = keyLabel(d); document.body.dataset.kind = kindOf(d);
  $('cal').hidden = true; $('note').hidden = false; window.scrollTo(0, 0); resetNativeZoom();
  pages = [[]]; papers = [defPaper()]; wstate = [{}]; $('memo').value = ''; $('memo').disabled = true; $('evMsg').textContent = '';
  if (kindOf(d) !== 'todo' && kindOf(d) !== 'book' && monthKey(dt) !== monthKey(view)) { view = new Date(dt.getFullYear(), dt.getMonth(), 1); monthChanged(); }
  renderDayEv(); renderPlanNav(); buildSheets(); requestAnimationFrame(palApply);
  await loadNoteIntoView(d);
  navChips();
}
async function closeNote() {
  selClear();
  await flush();
  if (calPending().size) calRun();
  cur = null; delete document.body.dataset.kind; $('note').hidden = true; $('cal').hidden = false;
  if (/^#d-/.test(location.hash)) location.hash = 'cal';
  loadIndex(); refreshView(); navStack = []; navChips();
}
$('back').onclick = closeNote;
/* ================= 플래너 이동 막대 (노트 화면) · 달력 메뉴 ================= */
let pnavMoreOpen = false;
function renderPlanNav() {
  const k = cur, t = kindOf(k), f = focusDay(k), wk0 = mondayOf(f);
  if (t === 'book') { $('pnav').innerHTML = '<button class="pchip" data-books="1">‹ 내 공책</button>'; return; }   // v1.95 공책엔 날짜 이동 없음
  const items = [['month', monthPlanKey(f), `${f.getMonth()+1}월 월간`], ['week', weekKey(f), `W${isoWeekNum(wk0)} 주간`], ['day', ymd(f), `${f.getMonth()+1}/${f.getDate()} 데일리`], ['habit', habitKey(f), `${f.getMonth()+1}월 습관`], ['todo', 'todo', '할 일']];
  if (ls.get('pnavMode') === 'three') {   // v1.79 시안 D2: [‹][오늘][›] · 하루·주간·월간 세 칸 · 나머지는 [보기 ⌄] 안
    const now = new Date(); now.setHours(0, 0, 0, 0);
    const todayKey = t === 'week' ? weekKey(now) : t === 'month' ? monthPlanKey(now) : t === 'habit' ? habitKey(now) : ymd(now);
    const main3 = [items[2], items[1], items[0]].map(([kk, key, label]) => [kk, key, label.replace(/^.* (데일리|주간|월간)$/, (m, w) => w === '데일리' ? '하루' : w)]);
    const more = items.slice(3), moreOn = more.some(([kk]) => kk === t);
    $('pnav').innerHTML = (t !== 'todo' ? `<button class="pstep" data-step="-1" aria-label="이전">‹</button><button class="ptoday" data-key="${todayKey}"${todayKey === cur ? ' aria-current="true"' : ''}>오늘</button><button class="pstep" data-step="1" aria-label="다음">›</button>` : '')
      + `<span class="p3">` + main3.map(([kk, key, label]) => `<button class="pchip${kk === t ? ' on' : ''}" data-key="${key}">${label}</button>`).join('') + `</span>`
      + `<button class="pmore${moreOn ? ' on' : ''}" data-more="1" aria-expanded="${pnavMoreOpen}">보기 ⌄</button>`
      + (pnavMoreOpen ? more.map(([kk, key, label]) => `<button class="pchip${kk === t ? ' on' : ''}" data-key="${key}">${label}</button>`).join('') : '');
    return;
  }
  $('pnav').innerHTML = (t !== 'todo' ? `<button class="pstep" data-step="-1" aria-label="이전">‹</button>` : '')
    + items.map(([kk, key, label]) => `<button class="pchip${kk === t ? ' on' : ''}" data-key="${key}">${label}</button>`).join('')
    + (t !== 'todo' ? `<button class="pstep" data-step="1" aria-label="다음">›</button>` : '')
    + `<span class="phint">날짜·주·달을 손가락이나 펜으로 톡 누르면 이동</span>`;
}
function stepKey(k, n) {
  const t = kindOf(k), dt = dateOf(k);
  if (t === 'day') { const d = new Date(dt); d.setDate(d.getDate() + n); return ymd(d); }
  if (t === 'week') { const d = new Date(dt); d.setDate(d.getDate() + 7 * n); return weekKey(d); }
  const d = new Date(dt.getFullYear(), dt.getMonth() + n, 1); return t === 'month' ? monthPlanKey(d) : habitKey(d);
}
$('pnav').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || !cur) return;
  if (b.dataset.books) { bookListOpen(); return; }
  if (b.dataset.more) { pnavMoreOpen = !pnavMoreOpen; renderPlanNav(); return; }
  if (b.dataset.key) { if (b.dataset.key !== cur) openNote(b.dataset.key); }
  else if (b.dataset.step) openNote(stepKey(cur, +b.dataset.step));
});
// 달력 화면 위쪽 플래너 메뉴: 보고 있는 달·주 기준으로 엶
$('planSeg').addEventListener('click', e => {
  const b = e.target.closest('button[data-plan]'); if (!b) return;
  const now = new Date(); now.setHours(0, 0, 0, 0);
  let base = now;
  if (viewMode === 'month' && monthKey(view) !== monthKey(now)) base = new Date(view);
  if (viewMode === 'week') { const e2 = new Date(wk); e2.setDate(wk.getDate() + 6); base = now >= wk && now <= e2 ? now : new Date(wk); }
  const p = b.dataset.plan;
  openNote(p === 'month' ? monthPlanKey(base) : p === 'week' ? weekKey(base) : p === 'day' ? ymd(base) : p === 'habit' ? habitKey(base) : 'todo');
});
function route() {
  const m = location.hash.match(/^#d-(.+)$/);
  if (m && validKey(m[1])) { if (m[1] !== cur) openNote(m[1]); }
  else if (cur) closeNote();
}
window.addEventListener('hashchange', route);

/* 이날 일정 */
function renderDayEv() {
  const evs = byDay[cur] || [], on = wasConnected();
  $('dayEv').innerHTML = linkDayHtml(cur) + (!on ?'<li class="empty">구글을 연결하면 일정이 보입니다 (설정)</li>'
    : evs.length ? evs.map((e, i) => { const linked = e.desc.includes(TAG_A);
        const act = e.auto ? '<span class="t">자동</span>' : `<button class="lk${linked ? ' done' : ''}" data-link="${i}" title="이 일정 설명에 다이어리 링크와 글 메모 넣기">${linked ? '링크 갱신' : '링크 넣기'}</button><button data-id="${esc(e.id)}" aria-label="일정 삭제" title="삭제">×</button>`;
        return `<li><span class="t">${esc(e.time)}</span><span class="s">${esc(e.title)}</span>${act}</li>`; }).join('')
    : '<li class="empty">일정 없음</li>');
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
  clearTimeout(calTimer); calTimer = setTimeout(whenIdle(calRun, id => { calTimer = id; }), ms);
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
    const h = strHash(JSON.stringify([n.pages, n.ps || [], n.ws || []]));
    if (h !== imgHash) { files = await syncImages(d, n.pages, files, n.ps || [], n.ws || []); imgHash = h; await idb.put('kv', {...st, files, imgHash}, 'cal-' + d); }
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
async function syncImages(d, pgs, old, ps, ws = []) {
  let folder = await ensureFolder();
  const ink = pgs.map((p, i) => ({p, i})).filter(x => x.p.length), out = [];
  for (let k = 0; k < ink.length; k++) {
    const {p, i} = ink[k], blob = await renderPng(p, ps[i], d, ws[i]), title = `다이어리 ${d} (${i + 1}쪽).png`;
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
const ZCAP = 2600;                             // 확대 때 캔버스 가로 픽셀 상한
const SEL_C = '#d9706a'; // 올가미·선택·영역 지우개 표시색 (잉크 색 COLORS와 별개) — v1.25 코랄
const COLORS = [null, '#2347d6', '#d63a3a', '#f5d90a', '#1f8a4c'];
// 획 형식: [색, 펜정보(종류*16+두께), x,y,압력, x,y,압력, ...]
//  색: 0~4 기본 팔레트, 16 이상은 사용자 색(16 + RGB 정수)   펜정보 0은 예전 획(볼펜 3, 노랑이면 형광펜 5)
// 펜 종류: 0 볼펜(펜) 1 만년필 2 연필 3 마커 4 형광펜 5 도장 6 모노라인 7 크레용 8 수채화
// 압력 칸 = 압력(0~100) + 128 × 기울기 단계(0 세움 ~ 7 거의 눕힘) — 펜슬을 눕혀 칠하는 연필 음영용
const typeOf = s => s[1] ? s[1] >> 4 : (s[0] === 3 ? 4 : 0);
const zIdx = t => t >= 6 ? t + 1 : t;                     // pen.z 칸: 0~4 펜, 5 도장, 6 부분 지우개, 7~9 모노라인·크레용·수채화
const sizeOf = s => s[1] ? (s[1] & 15) : (s[0] === 3 ? 5 : 3);
function penStyle(t, z, pr) {
  const p = pr / 100, b = z * 1.1;
  if (t === 1) return [b * (0.3 + 1.3 * p), 1];             // 만년필: 압력 + 펜촉 방향(drawStroke)
  if (t === 6) return [b * 0.9, 1];                         // 모노라인: 압력과 상관없이 같은 굵기
  if (t === 7) return [b * (1.5 + 0.7 * p), 0.92];          // 크레용: 굵고 왁스 결
  if (t === 8) return [b * (3 + 1.6 * p), 0.5 + 0.2 * p];   // 수채화: 넓고 투명하게 번짐
  if (t === 2) return [b * (0.6 + 0.5 * p), 0.6 + 0.4 * p];  // 연필: 압력에 따라 진하기 (결 질감은 drawStroke의 그레인)
  if (t === 3) return [b * 2, 1];                           // 마커: 일정한 굵기
  if (t === 4) return [b * 5, 0.35];                        // 형광펜: 반투명
  return [b * (0.5 + 0.6 * p), 1];                          // 볼펜
}
let pen = {t: 0, c: 0, z: [3, 3, 2, 4, 4]};
{ const sv = ls.get('pen'); if (sv && Array.isArray(sv.z)) pen = sv; }
while (pen.z.length < 6) pen.z.push(5);   // 6번째 = 도장 크기
while (pen.z.length < 7) pen.z.push(4);   // 7번째 = 부분 지우개 크기
while (pen.z.length < 10) pen.z.push([3, 4, 4][pen.z.length - 7]);   // 8~10번째 = 모노라인·크레용·수채화
const box = $('pages');
// iPad 전용: 애플펜슬(과 마우스)만 필기, 손가락은 스크롤·확대·칸 누르기
let scale = 1, dpr = 1, erasing = false, live = null, livePage = -1, lastT = 0, liveRaf = 0;
const sheets = () => box.querySelectorAll('.sheet');

/* 종이 양식·색 — 값은 '양식' 또는 '양식:색' (예: 'grid:ivory') */
const PAPERS = {lined: '줄 노트', grid: '모눈', dot: '점', blank: '무지', cornell: '코넬 노트', daily: '데일리 플래너', weekly: '주간 플래너', monthly: '월간 계획', todo: '할 일', study: '스터디 플래너', diary: '일기장', gratitude: '감사 일기', habit: '습관 트래커', meeting: '회의록'};
const PAPER_GROUPS = [['기본 노트', ['lined', 'grid', 'dot', 'blank', 'cornell']], ['기록', ['diary', 'gratitude', 'study', 'meeting']]];
const CAL_PLANS = new Set(['daily', 'weekly', 'monthly', 'todo', 'habit']);   // 달력 메뉴의 플래너 (종이 양식 목록에는 없음)
const PLANNERS = new Set(['daily', 'weekly', 'monthly', 'todo', 'study', 'diary', 'gratitude', 'habit', 'meeting']);
const PAPER_COLORS = {white: ['흰색', null], ivory: ['아이보리', '#fbf6e9'], yellow: ['연노랑', '#fff8d6'], sky: ['연하늘', '#eaf3fc'], mint: ['연민트', '#eaf7f0'], pink: ['연분홍', '#fdeef0'], gray: ['연회색', '#f1f2f4'], dark: ['검정', '#24211d']};
const ptype = v => { const t = String(v || '').split(':')[0]; return PAPERS[t] ? t : 'lined'; };
const pcolor = v => { const c = String(v || '').split(':')[1]; return PAPER_COLORS[c] ? c : 'white'; };
const paperVal = (t, c) => c === 'white' ? t : `${t}:${c}`;
// 새 노트·새 쪽은 마지막으로 고른 양식과 색을 그대로 씀
const defPaper = () => { const v = ls.get('paper'); return v ? paperVal(CAL_PLANS.has(ptype(v)) ? 'lined' : ptype(v), pcolor(v)) : 'lined'; };
const scheme = () => ['light', 'dark'].includes(ls.get('scheme')) ? ls.get('scheme') : 'auto';   // v1.32 화면 모드 (D-76)
const isDark = () => scheme() === 'dark' || (scheme() === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches);
function applyScheme() { document.documentElement.style.colorScheme = scheme() === 'auto' ? '' : scheme(); $('schemeSeg')?.querySelectorAll('[data-sc]').forEach(b => b.classList.toggle('on', b.dataset.sc === scheme())); }
applyScheme();
$('schemeSeg')?.addEventListener('click', e => { const b = e.target.closest('[data-sc]'); if (!b) return; ls.set('scheme', b.dataset.sc); applyScheme(); if (cur) sizeSheets(); else refreshView(); });
function paperLook(v, forExport) {
  const c = pcolor(v);
  if (c === 'dark' || (c === 'white' && !forExport && isDark()))
    return {bg: c === 'dark' ? '#24211d' : '#1f1c19', ink0: '#efe9e1', rule: '#3e3730', margin: '#5a3530'};   // v1.31 따뜻한 다크
  if (c === 'white') return {bg: '#ffffff', ink0: '#16181c', rule: '#d6e0f0', margin: '#f0b8b8'};
  const warm = c === 'ivory' || c === 'yellow';   // v1.31 따뜻한 종이엔 갈색 줄 (D-65)
  return {bg: PAPER_COLORS[c][1], ink0: '#16181c', rule: warm ? 'rgba(120,88,50,.22)' : 'rgba(40,70,120,.2)', margin: 'rgba(210,90,90,.35)'};
}
const colorCss0 = (c, look) => c === 0 ? look.ink0 : c < 16 ? (COLORS[c] || '#16181c') : '#' + (c - 16).toString(16).padStart(6, '0');
// v1.61 어두운 종이 짝 색 (설정 › 디자인 › 어두운 종이에서 색: 그대로(기본) / 밝은 짝 색) — 저장된 획 색은 그대로, 보일 때만 바꿈
let darkPair = ls.get('darkPair') === 1;
const DARK_PAIR = {1: '#7d95ff', 2: '#ff7b72', 4: '#5cc98a'}, pairCache = new Map();
function pairOf(c) {
  if (DARK_PAIR[c]) return DARK_PAIR[c];
  if (c < 16) return null;
  if (pairCache.has(c)) return pairCache.get(c);
  const v = c - 16, r = v >> 16 & 255, g = v >> 8 & 255, b = v & 255, L = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
  const m = L >= 0.5 ? 0 : (0.5 - L) / (1 - L) + 0.15, mix = x => Math.round(x + (255 - x) * Math.min(.7, m));
  const out = m ? '#' + [mix(r), mix(g), mix(b)].map(x => x.toString(16).padStart(2, '0')).join('') : null;
  pairCache.set(c, out); return out;
}
const colorCss = (c, look) => (darkPair && c && look && look.ink0 === '#efe9e1' && pairOf(c)) || colorCss0(c, look);
function drawPaper(ctx, type, k, rule, margin, d, txt) {
  if (PLANNERS.has(type)) return drawPlanner(ctx, type, k, rule, margin, d, txt || '#16181c');
  const lw = Math.max(1, k);
  const hline = (y, x0 = 0, x1 = W, c = rule, w = lw) => { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(x0 * k, y * k); ctx.lineTo(x1 * k, y * k); ctx.stroke(); };
  const vline = (x, y0 = 0, y1 = H, c = rule, w = lw) => { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(x * k, y0 * k); ctx.lineTo(x * k, y1 * k); ctx.stroke(); };
  ctx.save();
  if (type === 'grid') { for (let x = 40; x < W; x += 40) vline(x); for (let y = 40; y < H; y += 40) hline(y); }
  else if (type === 'dot') { ctx.fillStyle = rule; const r = Math.max(1.2, 2.2 * k); for (let y = 40; y < H; y += 40) for (let x = 40; x < W; x += 40) { ctx.beginPath(); ctx.arc(x * k, y * k, r, 0, 7); ctx.fill(); } }
  else if (type === 'cornell') { for (let y = 128; y < H - 280; y += 48) hline(y, 260, W); hline(80, 0, W, rule, lw * 2); vline(250, 80, H - 280, margin, lw * 1.5); hline(H - 280, 0, W, rule, lw * 2); }
  else if (type !== 'blank') { for (let y = 80; y < H; y += 48) hline(y); vline(90, 0, H, margin); }
  ctx.restore();
}

/* 획 그리기: 점들을 부드럽게 다듬은 뒤, 압력에 따른 굵기로 외곽선을 만들어 한 번에 채움 → 마디·겹침 얼룩 없음 */
function strokeGeom(s) {
  const n = (s.length - 2) / 3, x = new Float64Array(n), y = new Float64Array(n), p = new Float64Array(n);
  const tl = new Float64Array(n);
  for (let i = 0; i < n; i++) { x[i] = s[2 + i*3]; y[i] = s[3 + i*3]; const v = s[4 + i*3]; p[i] = v % 128; tl[i] = Math.floor(v / 128) / 7; }
  const passes = n >= 3 ? ink.smooth : 0;
  for (let pass = 0; pass < passes; pass++) {                 // 위치 다듬기 (양끝 고정, 꺾이는 모서리는 그대로)
    let px = x[0], py = y[0];
    for (let i = 1; i < n - 1; i++) {
      const cx = x[i], cy = y[i];
      if (ink.corner) {
        const ax = cx - px, ay = cy - py, bx = x[i+1] - cx, by = y[i+1] - cy, la = Math.hypot(ax, ay), lb = Math.hypot(bx, by);
        if (la > 0.5 && lb > 0.5 && (ax * bx + ay * by) / (la * lb) < 0.35) { px = cx; py = cy; continue; }
      }
      x[i] = .25 * px + .5 * cx + .25 * x[i+1]; y[i] = .25 * py + .5 * cy + .25 * y[i+1]; px = cx; py = cy;
    }
  }
  const pw = n >= 3 ? Math.min(2, ink.smooth) : 0;            // 압력 다듬기
  if (pw) { const q = p.slice(); for (let i = 0; i < n; i++) { let a = 0, c = 0; for (let j = Math.max(0, i - pw); j <= Math.min(n - 1, i + pw); j++) { a += q[j]; c++; } p[i] = a / c; } }
  return {n, x, y, p, tl};
}
/* 연필 질감: 실제 연필(PencilKit·Procreate 연필류)처럼 흑연이 종이 결의 튀어나온 곳에만 묻는 효과.
   획을 임시 캔버스에 채운 뒤 종이 결 무늬(잡음 타일)로 군데군데 지워 내고 옮겨 그림.
   결 무늬는 쪽 좌표에 고정 → 다시 그려도, 겹쳐 칠해도 같은 자리에 같은 결. 세게 누를수록 결이 메워짐 */
let grainCv = null, grainPat = null, coarseCv = null, coarsePat = null, scratchCv = null, scratchCtx = null, toothCv = null, toothPat = null;
// 흑연 쌓기용 종이 결: 고운 잡음 + 가로로 늘인 섬유 결, 대비를 키워 흑연이 결의 봉우리에만 묻게
function toothTile() {
  const N = 256, c = document.createElement('canvas'); c.width = c.height = N;
  const g = c.getContext('2d'), im = g.createImageData(N, N);
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const grid = (s, ax) => { const mx = N / (s * ax), my = N / s, a = Array.from({length: mx * my}, rnd); return (x, y) => {
    const gx = x / (s * ax), gy = y / s, x0 = Math.floor(gx), y0 = Math.floor(gy), fx = gx - x0, fy = gy - y0, sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
    const v = (i, j) => a[((j % my) * mx) + (i % mx)];
    return (v(x0, y0) * (1 - sx) + v(x0 + 1, y0) * sx) * (1 - sy) + (v(x0, y0 + 1) * (1 - sx) + v(x0 + 1, y0 + 1) * sx) * sy; }; };
  const fine = grid(2, 1), fib = grid(2, 4), mid = grid(8, 1), coarse = grid(32, 1);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const v = 0.3 * rnd() + 0.3 * fine(x, y) + 0.22 * fib(x, y) + 0.12 * mid(x, y) + 0.06 * coarse(x, y);
    im.data[(y * N + x) * 4 + 3] = Math.max(0, Math.min(1, (v - 0.43) * 4.6)) * 255;
  }
  g.putImageData(im, 0, 0); return c;
}
const dabH = n => { const v = Math.sin(n * 12.9898) * 43758.5453; return v - Math.floor(v); };   // 점 번호로 정해지는 난수 → 다시 그려도 같은 자리
function grainTile(coarseMode) {
  const N = 256, c = document.createElement('canvas'); c.width = c.height = N;
  const g = c.getContext('2d'), im = g.createImageData(N, N);
  let seed = coarseMode ? 13 : 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const grid = s => { const m = N / s, a = Array.from({length: m * m}, rnd); return (x, y) => {   // 이어지는(타일링) 값 잡음
    const gx = x / s, gy = y / s, x0 = Math.floor(gx), y0 = Math.floor(gy), fx = gx - x0, fy = gy - y0, sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
    const v = (i, j) => a[((j % m) * m) + (i % m)];
    return (v(x0, y0) * (1 - sx) + v(x0 + 1, y0) * sx) * (1 - sy) + (v(x0, y0 + 1) * (1 - sx) + v(x0 + 1, y0 + 1) * sx) * sy; }; };
  const fine = grid(2), mid = grid(8), coarse = grid(32);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const v = coarseMode ? 0.2 * rnd() + 0.3 * fine(x, y) + 0.3 * mid(x, y) + 0.2 * coarse(x, y)   // 굵은 결: 덩어리 위주
      : 0.45 * rnd() + 0.35 * fine(x, y) + 0.13 * mid(x, y) + 0.07 * coarse(x, y);                  // 고운 결 위주, 큰 얼룩은 약하게
    const al = Math.max(0, Math.min(1, (v - 0.47) * 3.2));   // 결의 골(흑연이 안 묻는 곳)
    im.data[(y * N + x) * 4 + 3] = al * 255;
  }
  g.putImageData(im, 0, 0); return c;
}
function pencilLayer(w, h) {
  const pats = () => { grainPat = scratchCtx.createPattern(grainCv, 'repeat'); coarsePat = scratchCtx.createPattern(coarseCv, 'repeat'); toothPat = scratchCtx.createPattern(toothCv, 'repeat'); };
  if (!scratchCv) { scratchCv = document.createElement('canvas'); scratchCtx = scratchCv.getContext('2d'); grainCv = grainTile(false); coarseCv = grainTile(true); toothCv = toothTile(); pats(); }
  if (scratchCv.width < w || scratchCv.height < h) { scratchCv.width = Math.max(scratchCv.width, Math.ceil(w)); scratchCv.height = Math.max(scratchCv.height, Math.ceil(h)); pats(); }
  return scratchCtx;
}
/* 다 그린 연필 획은 결과 그림을 획마다 저장해 두고 다시 씀 (연필은 흑연 점이 많아 꽉 찬 쪽을 다시 그리면 느려짐).
   확대율·색(테마)·필기 설정·점 개수가 같을 때만 다시 쓰고, 쓰는 중인 획은 저장하지 않음. 전체 1,200만 픽셀을 넘으면 오래된 것부터 버림 */
const pencilCache = new Map(); let pencilPx = 0, pencilCacheOn = false;   // 꺼내 쓰기는 늘, 저장·버리기는 화면 쪽 다시 그리기(redrawPage0)에서만
function pencilCacheGet(s, key) {
  const e = pencilCache.get(s); if (!e) return null;
  if (e.key === key && e.n === s.length) { pencilCache.delete(s); pencilCache.set(s, e); return e; }   // 최근에 쓴 것을 뒤로 (오래 안 쓴 것부터 버림)
  if (pencilCacheOn) { pencilCache.delete(s); pencilPx -= e.cv.width * e.cv.height; e.cv.width = 0; }
  return null;
}
function pencilCachePut(s, key, bx, by, bw, bh) {
  if (bw * bh > 2e6 || bw < 1 || bh < 1) return;
  const cv = document.createElement('canvas'); cv.width = bw; cv.height = bh;
  cv.getContext('2d').drawImage(scratchCv, 0, 0, bw, bh, 0, 0, bw, bh);
  pencilCache.set(s, {key, n: s.length, cv, bx, by}); pencilPx += bw * bh;
  while (pencilPx > 12e6 && pencilCache.size) { const [k0, e0] = pencilCache.entries().next().value; pencilCache.delete(k0); pencilPx -= e0.cv.width * e0.cv.height; e0.cv.width = 0; }
}
function drawStroke(ctx, s, k, inkf) {
  const t = typeOf(s), z = sizeOf(s);
  if (t === 5) { drawStamp(ctx, s[4], s[2] * k, s[3] * k, stampRadius(z) * k, inkf(s[0])); return; }
  const ckey = t === 2 && s !== live ? k + '|' + inkf(s[0]) + '|' + JSON.stringify(ink) : null;
  if (ckey) { const e = pencilCacheGet(s, ckey); if (e) { ctx.save(); ctx.globalAlpha = 1; ctx.drawImage(e.cv, e.bx, e.by); ctx.restore(); return; } }
  const g = strokeGeom(s), {n, x, y, p, tl} = g;
  if (!n) return;
  const r = new Float64Array(n), pq = new Float64Array(n), gma = PRESS_G[ink.press] || 1, floor = z * 1.1 * 0.2 * ink.minW; let aSum = 0, tSum = 0;
  const NIB = -Math.PI / 4;                                    // 만년필 펜촉 각도(오른손 45°): 이 방향과 직각으로 그을 때 가장 굵음
  for (let i = 0; i < n; i++) {
    const pp = ink.press === 'off' ? 50 : 100 * Math.pow(Math.max(0, Math.min(1, p[i] / 100)), gma);   // v1.77 필압 끔: 늘 보통 굵기 (저장된 획은 그대로)
    let [w, a] = penStyle(t, z, pp); pq[i] = pp / 100;
    if (t === 1 && n > 1) { const j0 = Math.max(0, i - 2), j1 = Math.min(n - 1, i + 2), d = Math.atan2(y[j1] - y[j0], x[j1] - x[j0]); w *= 0.35 + 0.9 * Math.abs(Math.sin(d - NIB)); }
    if (t === 2 && tl[i]) { w *= 1 + 3.2 * tl[i]; a *= 1 - 0.45 * tl[i]; }   // 연필을 눕히면 넓고 옅게 (음영 칠하기)
    let rr = Math.max(0.6, w, t === 4 || t === 6 ? 0 : floor) / 2;
    if (ink.taper && t !== 4 && t !== 6 && n > 8) { const e = Math.min(i, n - 1 - i); if (e < 6) rr *= 0.35 + 0.65 * e / 6; }
    r[i] = rr * k; aSum += a; tSum += tl[i];
  }
  let out = null, bx = 0, by = 0, bw = 0, bh = 0, pAvg = 0;
  if (t === 2 || t === 7 || t === 8) {                         // 연필·크레용·수채화는 임시 캔버스에 그린 뒤 결 무늬를 입혀 옮김
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, rm = 0;
    for (let i = 0; i < n; i++) { x0 = Math.min(x0, x[i]); y0 = Math.min(y0, y[i]); x1 = Math.max(x1, x[i]); y1 = Math.max(y1, y[i]); rm = Math.max(rm, r[i]); pAvg += p[i]; }
    pAvg /= n * 100;
    const mg = t === 2 ? rm * 1.35 : rm;   // 연필 흑연 점은 중심에서 최대 약 1.33r까지 나감
    bx = Math.floor(x0 * k - mg - 2); by = Math.floor(y0 * k - mg - 2); bw = Math.ceil((x1 - x0) * k + mg * 2 + 4); bh = Math.ceil((y1 - y0) * k + mg * 2 + 4);
    out = ctx; ctx = pencilLayer(bw, bh);
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, bw, bh); ctx.setTransform(1, 0, 0, 1, -bx, -by);
  }
  const finish = () => {
    if (!out) return;
    const tAvg = tSum / n;
    const [pat, sc, al] = t === 7 ? [coarsePat, 1.1, 0.8 - 0.35 * pAvg]                  // 크레용: 굵은 왁스 결
      : t === 8 ? [coarsePat, 2.4, 0.4]                                                     // 수채화: 안료가 뭉친 얼룩
      : [toothPat, 1.2, Math.min(0.95, 0.9 - 0.35 * pAvg + 0.2 * tAvg)];                    // 연필: 종이 결 봉우리에만 흑연 (눕히면 결이 더 드러남)
    ctx.save(); ctx.globalCompositeOperation = 'destination-out'; ctx.globalAlpha = Math.max(t === 2 ? 0.45 : 0.25, al);
    // 연필 결은 작게 볼 때도 화면 1.6픽셀보다 작아지지 않게 (너무 고우면 결이 뭉개져 사인펜처럼 보임)
    const gs = Math.max(t === 2 ? 1.6 : 1, k * sc); pat.setTransform(new DOMMatrix([gs, 0, 0, gs, 0, 0]));
    ctx.fillStyle = pat; ctx.fillRect(bx, by, bw, bh); ctx.restore();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    out.save(); out.globalAlpha = t === 2 ? 1 : aSum / n; out.drawImage(scratchCv, 0, 0, bw, bh, bx, by, bw, bh); out.restore();
    if (ckey && pencilCacheOn && !pencilCache.has(s)) pencilCachePut(s, ckey, bx, by, bw, bh);
  };
  ctx.save(); ctx.fillStyle = inkf(s[0]); ctx.globalAlpha = out ? 1 : aSum / n;
  if (t === 2) {                                               // 연필: 흑연 점을 촘촘히 찍어 쌓음 — 겹칠수록 진하고 가장자리가 부서짐 (Procreate 연필류 방식)
    let idx = 0, carry = 0;
    const dab = (cx, cy, rr, pp, tl, ux, uy) => {
      const h1 = dabH(idx * 3 + 1), h2 = dabH(idx * 3 + 2), h3 = dabH(idx * 3 + 3), o = (h2 - 0.5) * rr * 0.35, q = rr * (0.8 + h1 * 0.35); idx++;
      ctx.globalAlpha = (0.07 + 0.16 * pp) * (1 - 0.5 * tl);
      ctx.beginPath(); ctx.ellipse(cx + ux * o, cy + uy * o, q, q * (0.75 + h3 * 0.25), h3 * 3, 0, 7); ctx.fill();
    };
    let ux = 0, uy = -1;
    if (n === 1) { const m = Math.max(1, Math.round(2 * r[0] / Math.max(0.15, r[0] * 0.22))); for (let j = 0; j < m; j++) dab(x[0] * k, y[0] * k, r[0], pq[0], tl[0], 0, 0); }   // 톡 찍은 점: 이어 그은 획만큼 겹쳐 찍어 같은 진하기로
    for (let i = 0; i < n - 1; i++) {
      const ax = x[i] * k, ay = y[i] * k, bx2 = x[i + 1] * k, by2 = y[i + 1] * k, seg = Math.hypot(bx2 - ax, by2 - ay);
      if (seg > 1e-6) { ux = -(by2 - ay) / seg; uy = (bx2 - ax) / seg; }
      const step = Math.max(0.15, r[i] * 0.22);   // 간격은 굵기로만 정함 (획 길이에 따라 바꾸면 쓰는 중에 점 배치가 흔들리고 옅어짐)
      let d = carry;
      while (d <= seg) { const u = seg ? d / seg : 0; dab(ax + (bx2 - ax) * u, ay + (by2 - ay) * u, r[i] + (r[i + 1] - r[i]) * u, pq[i] + (pq[i + 1] - pq[i]) * u, tl[i], ux, uy); d += step; }
      carry = d - seg;
    }
    if (n > 1) {   // 살짝 끌린 점(획 전체가 지름보다 짧음): 모자란 만큼 가운데에 더 찍어 톡 찍은 점과 같은 진하기로
      let L = 0; for (let i = 1; i < n; i++) L += Math.hypot(x[i] - x[i - 1], y[i] - y[i - 1]) * k;
      const j0 = n >> 1, R0 = r[j0];
      if (L < 2 * R0) { const st0 = Math.max(0.15, R0 * 0.22), m = Math.round((2 * R0 - L) / st0); for (let j = 0; j < m; j++) dab(x[j0] * k, y[j0] * k, r[j0], pq[j0], tl[j0], 0, 0); }
    }
    ctx.restore(); finish(); return;
  }
  if (n === 1) { ctx.beginPath(); ctx.arc(x[0] * k, y[0] * k, r[0], 0, 7); ctx.fill(); ctx.restore(); finish(); return; }
  const nrm = [];
  let nx = 0, ny = -1;
  for (let i = 0; i < n; i++) {
    const dx = x[Math.min(i + 1, n - 1)] - x[Math.max(i - 1, 0)], dy = y[Math.min(i + 1, n - 1)] - y[Math.max(i - 1, 0)], len = Math.hypot(dx, dy);
    if (len > 1e-6) { nx = -dy / len; ny = dx / len; }
    nrm.push([nx, ny]);
  }
  const flat = t === 4;                                        // 형광펜은 끝이 납작
  const outline = m => {                                       // 굵기 배율 m의 외곽선을 채움
    const L = [], R = [], ang = [];
    for (let i = 0; i < n; i++) { const [ux, uy] = nrm[i], cx = x[i] * k, cy = y[i] * k, rr = r[i] * m; L.push([cx + ux * rr, cy + uy * rr]); R.push([cx - ux * rr, cy - uy * rr]); ang.push(Math.atan2(uy, ux)); }
    ctx.beginPath(); ctx.moveTo(L[0][0], L[0][1]);
    for (let i = 1; i < n - 1; i++) ctx.quadraticCurveTo(L[i][0], L[i][1], (L[i][0] + L[i+1][0]) / 2, (L[i][1] + L[i+1][1]) / 2);
    ctx.lineTo(L[n-1][0], L[n-1][1]);
    if (flat) ctx.lineTo(R[n-1][0], R[n-1][1]); else ctx.arc(x[n-1] * k, y[n-1] * k, r[n-1] * m, ang[n-1], ang[n-1] - Math.PI, true);
    for (let i = n - 2; i > 0; i--) ctx.quadraticCurveTo(R[i][0], R[i][1], (R[i][0] + R[i-1][0]) / 2, (R[i][1] + R[i-1][1]) / 2);
    ctx.lineTo(R[0][0], R[0][1]);
    if (!flat) ctx.arc(x[0] * k, y[0] * k, r[0] * m, ang[0] + Math.PI, ang[0], true);
    ctx.closePath(); ctx.fill('nonzero');
  };
  if (t === 2) for (const [m, al] of [[1, .42], [.86, .3], [.7, .28], [.52, .3]]) { ctx.globalAlpha = al; outline(m); }   // 연필: 가운데서 가장자리로 갈수록 서서히 옅게
  else if (t === 7) { ctx.globalAlpha = .7; outline(1); ctx.globalAlpha = .6; outline(.75); }                        // 크레용: 거의 불투명한 왁스
  else if (t === 8) {                                                                                                  // 수채화: 옅은 물감 + 마르며 진해진 가장자리
    ctx.globalAlpha = .62; outline(1);                                                           // 물감 전체
    ctx.globalCompositeOperation = 'destination-out'; ctx.globalAlpha = .42; outline(.78);       // 가운데를 덜어 가장자리가 진하게 남음
    ctx.globalCompositeOperation = 'source-over';
  }
  else outline(1);
  ctx.restore(); finish();
}
const inkFor = i => { const look = paperLook(papers[i]); return c => colorCss(c, look); };
function drawAll(ctx, strokes, k, ink) {
  strokes.filter(s => typeOf(s) === 4).forEach(s => drawStroke(ctx, s, k, ink));   // 형광펜은 글씨 아래
  strokes.filter(s => typeOf(s) !== 4).forEach(s => drawStroke(ctx, s, k, ink));
}

const paperBtn = v => { const c = PAPER_COLORS[pcolor(v)][1] || 'var(--paper)'; return `<i style="background:${c}"></i>${PAPERS[ptype(v)]}<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10l5 5 5-5"/></svg>`; };

/* ================= 종이 양식 고르기: 미리보기 갤러리 ================= */
let paperTarget = 0;
function paperThumb(cv, v) {
  const dp = Math.min(window.devicePixelRatio || 1, 2), w = cv.clientWidth || 128;
  cv.width = Math.round(w * dp); cv.height = Math.round(w * 1.4 * dp);
  const ctx = cv.getContext('2d'), look = paperLook(v), kk = cv.width / W;
  ctx.fillStyle = look.bg; ctx.fillRect(0, 0, cv.width, cv.height);
  drawPaper(ctx, ptype(v), kk, look.rule, look.margin, cur, look.ink0);
}
function renderPaperDlg() {
  const v = papers[paperTarget] || defPaper(), t = ptype(v), c = pcolor(v);
  const plan = CAL_PLANS.has(t);
  $('pdTarget').textContent = `${paperTarget + 1}쪽 · 지금: ${PAPERS[t]} · ${PAPER_COLORS[c][0]}` + (plan ? ' — 달력 플래너 쪽이라 종이 색과 포인트 색만 바꿀 수 있습니다' : '');
  $('pdGroups').hidden = plan;
  const rec = (ls.get('paperRecent') || []).filter(p => PAPERS[p] && !CAL_PLANS.has(p)).slice(0, 3);   // v1.82 시안 D10: 최근 쓴 양식 3개를 맨 위에
  $('pdGroups').innerHTML = (rec.length ? [['최근 쓴 양식', rec]] : []).concat(PAPER_GROUPS).map(([g, list]) => `<h3>${g}</h3><div class="pgrid">` + list.map(p =>
    `<button class="ptile${p === t ? ' on' : ''}" data-ptype="${p}" aria-pressed="${p === t}"><canvas></canvas><span>${PAPERS[p]}</span></button>`).join('') + '</div>').join('');
  $('pdThemes').innerHTML = Object.entries(PTHEMES).map(([key, [name, col]]) =>
    `<button class="pcol${key === ptheme ? ' on' : ''}" data-ptheme="${key}" title="${name}" aria-label="포인트 색 ${name}"><b style="background:${col}"></b></button>`).join('');
  $('pdColors').innerHTML = Object.entries(PAPER_COLORS).map(([key, [name, bg]]) =>
    `<button class="pcol${key === c ? ' on' : ''}" data-pcolor="${key}" title="${name}" aria-label="종이 색 ${name}"><b style="background:${bg || '#fff'}"></b></button>`).join('');
  requestAnimationFrame(() => $('pdGroups').querySelectorAll('.ptile').forEach(b => paperThumb(b.querySelector('canvas'), paperVal(b.dataset.ptype, c))));
}
function setPaper(i, v) {
  if (ptype(v) !== ptype(papers[i])) { wstate[i] = {}; const t = ptype(v); if (!CAL_PLANS.has(t)) ls.set('paperRecent', [t, ...(ls.get('paperRecent') || []).filter(x => x !== t)].slice(0, 3)); }
  papers[i] = v; ls.set('paper', v); redrawPage(i); changed();
  const b = box.querySelector(`.pbtn[data-pp="${i}"]`); if (b) b.innerHTML = paperBtn(v);
  renderPaperDlg();
}
function openPaperDlg(i) { paperTarget = i; renderPaperDlg(); $('paperDlg').showModal(); }
$('pdGroups').addEventListener('click', e => { const b = e.target.closest('[data-ptype]'); if (b && ready) setPaper(paperTarget, paperVal(b.dataset.ptype, pcolor(papers[paperTarget]))); });
$('pdColors').addEventListener('click', e => { const b = e.target.closest('[data-pcolor]'); if (b && ready) setPaper(paperTarget, paperVal(ptype(papers[paperTarget]), b.dataset.pcolor)); });
$('pdThemes').addEventListener('click', e => { const b = e.target.closest('[data-ptheme]'); if (!b) return; ptheme = b.dataset.ptheme; ls.set('ptheme', ptheme); applyAccent(); if (cur) sizeSheets(); else refreshView(); renderPaperDlg(); });
// 양식 글꼴(세리프)이 늦게 받아지면 다시 그림
document.fonts?.load && Promise.all(['700 40px "Playfair Display"', 'italic 400 30px "Playfair Display"', '700 40px "Nanum Myeongjo"', '400 20px "Pretendard Variable"', '600 20px "Pretendard Variable"'].map(f => document.fonts.load(f, /Nanum|Pretendard/.test(f) ? '가나다 오늘의 우선순위 할 일 다음 주 기분 날씨 물 메모 감사 일정 0123456789' : 'Ab1'))).then(() => { if (cur) sizeSheets(); }).catch(() => {});
$('pdAll').onclick = () => { if (!ready) return; const v = papers[paperTarget], vt = ptype(v), vc = pcolor(v);
  papers = papers.map(p => CAL_PLANS.has(ptype(p)) || CAL_PLANS.has(vt) ? paperVal(ptype(p), vc) : v); ls.set('paper', v); buildSheets(); changed(); renderPaperDlg(); };
$('pdClose').onclick = () => $('paperDlg').close();

function buildSheets() {
  selClear();
  box.innerHTML = pages.map((_, i) => `<div class="sheet" data-i="${i}"><canvas class="base"></canvas><canvas class="live"></canvas></div>`
    + `<div class="pfoot"><span class="pno">${i+1} / ${pages.length}</span><button class="pbtn" data-pp="${i}" aria-label="${i+1}쪽 종이 양식 바꾸기">${paperBtn(papers[i])}</button>`
    + `<span class="grow"></span><button class="dup" data-i="${i}">복제</button><button class="clr" data-i="${i}">이 쪽 비우기</button></div>`).join('');
  box.style.opacity = ready ? 1 : .5;
  sizeSheets();
  $('delPage').hidden = pages.length < 2;
}
function sizeSheets() {
  const w = box.clientWidth; if (!w) return; boxW = w;
  scale = w / W; dpr = Math.min(window.devicePixelRatio || 1, 2, ZCAP / w);   // 크게 확대해도 캔버스가 너무 커지지 않게 (iPad 메모리)
  sheets().forEach((s, i) => {
    s.style.height = (H * scale) + 'px';
    for (const c of s.querySelectorAll('canvas')) { c.width = Math.round(w * dpr); c.height = Math.round(H * scale * dpr); }
    redrawPage(i);
  });
  if (sel) { drawSel(); if (selMenu.isConnected) showMenu('sel'); }
}
let boxW = 0;
new ResizeObserver(() => { if (cur && box.clientWidth !== boxW) sizeSheets(); }).observe(box);   // 폭이 바뀔 때만 (쪽 추가로 높이만 바뀌면 다시 그리지 않음)
const baseOf = i => sheets()[i]?.querySelector('canvas.base')?.getContext('2d');
const liveOf = i => sheets()[i]?.querySelector('canvas.live')?.getContext('2d');
let tgSink = null, pageTG = [];                   // 데일리 시간표의 위치 (시각 칸을 펜으로 그어 일정 만들기)
let linkSink = null, pageLinks = [];               // 플래너 쪽의 링크 영역 (그릴 때 함께 기록)
let ctlSink = null, pageCtls = [], planState = null; // 서식의 누를 수 있는 칸(체크·선택·채우기)과 그 상태
// 성능 진단: 오래 걸린 작업·화면 멈춤을 기억해 설정 맨 아래에 보여 줌 (실기기에서 원인 확인용)
const perfLog = [];
/* 입력 진단(설정에서 켬): iPad에서 멈출 때 원인을 보이게 — 지연 = 이벤트가 일어난 뒤 앱이 처리하기까지 걸린 시간(크면 앱 계산이 막힘), 막음 = 앱이 손바닥·펜으로 보고 막은 터치 */
let diagOn = !!ls.get('diag'); const diagLines = [];
function diag(msg) { if (!diagOn) return; diagLines.push(`${(performance.now() / 1000).toFixed(1)} ${msg}`); if (diagLines.length > 16) diagLines.shift(); const el = $('diag'); el.hidden = false; el.textContent = diagLines.join('\n'); }
const lagOf = e => Math.round(performance.now() - e.timeStamp);
function perfNote(what, ms) { if (ms >= 30) diag(`작업 ${what} ${Math.round(ms)}ms`); if (ms < 80) return; perfLog.push(`${new Date().toLocaleTimeString('ko-KR')} ${what} ${Math.round(ms)}ms`); if (perfLog.length > 20) perfLog.shift(); }
{ let last = performance.now(); const tick = now => { if (diagOn && !document.hidden && now - last > 150 && now - shownAt > 1000) diag(`화면 멈춤 ${Math.round(now - last)}ms`); if (!document.hidden && now - last > 400 && now - shownAt > 1000) perfNote('화면 멈춤', now - last); last = now; requestAnimationFrame(tick); };
  // 백그라운드에서 돌아온 직후는 멈춤으로 세지 않음
  let shownAt = 0; document.addEventListener('visibilitychange', () => { shownAt = performance.now(); }); requestAnimationFrame(tick); }
function redrawPage(i) {
  const t0 = performance.now(); redrawPage0(i); perfNote(`${i + 1}쪽 그리기(획 ${pages[i]?.length || 0})`, performance.now() - t0);
}
function redrawPage0(i) {
  const ctx = baseOf(i); if (!ctx || !pages[i]) return;
  const k = scale * dpr, look = paperLook(papers[i]);
  ctx.fillStyle = look.bg; ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  linkSink = []; ctlSink = []; tgSink = null; planState = wstate[i] || {};
  drawPaper(ctx, ptype(papers[i]), k, look.rule, look.margin, cur, look.ink0);
  pageLinks[i] = linkSink; pageCtls[i] = ctlSink; pageTG[i] = tgSink; linkSink = ctlSink = tgSink = planState = null;
  pencilCacheOn = live !== 'sel' && live !== 'erase';   // 올가미로 끌거나 지우개로 지우는 중에는 획이 매 프레임 새로 만들어지므로 저장하지 않음
  try { drawAll(ctx, pages[i], k, c => colorCss(c, look)); } finally { pencilCacheOn = false; }
}
function renderPng(strokes, paper, d, st, S = 0.8, tpl = true) {
  const c = document.createElement('canvas'); c.width = W * S; c.height = H * S;
  const ctx = c.getContext('2d'), look = paperLook(paper, true);
  ctx.fillStyle = look.bg; ctx.fillRect(0, 0, c.width, c.height);
  if (tpl) { planState = st || null; drawPaper(ctx, ptype(paper), S, look.rule, look.margin, d, look.ink0); planState = null; }   // v1.70 양식 빼기
  drawAll(ctx, strokes, S, x => colorCss(x, look));
  return new Promise(res => c.toBlob(res, 'image/png'));
}
const r1 = v => Math.round(v * 10) / 10;                     // 좌표는 소수 첫째 자리까지 (정수 반올림 계단 제거)
// 펜슬 기울기 → 0(세움)~7(거의 눕힘). altitudeAngle이 없으면 tiltX/tiltY로 계산, 마우스·손가락은 0
function tiltStep(e) {
  if (e.pointerType !== 'pen') return 0;
  let alt = e.altitudeAngle;
  if (typeof alt !== 'number' || !isFinite(alt)) {
    const tx = Math.tan((e.tiltX || 0) * Math.PI / 180), ty = Math.tan((e.tiltY || 0) * Math.PI / 180);
    alt = tx || ty ? Math.atan(1 / Math.hypot(tx, ty)) : Math.PI / 2;
  }
  const deg = alt * 180 / Math.PI;                       // 90° = 똑바로 세움
  return Math.round(Math.max(0, Math.min(1, (55 - deg) / 40)) * 7);   // 55°보다 눕히면 음영 시작, 15° 이하면 최대
}
const pressOf = e => Math.min(100, Math.round((e.pointerType === 'pen' ? e.pressure : .5) * 100)) + 128 * tiltStep(e);
const pt = (e, i) => { const r = sheets()[i].getBoundingClientRect(); return [r1((e.clientX - r.left) / scale), r1((e.clientY - r.top) / scale), pressOf(e)]; };
let handOn = false;                                        // v1.40 [손으로 쓰기]: 다음에 펜이 닿을 때까지 손가락으로도 씀
const ok = e => e.pointerType !== 'touch' || handOn || ls.get('penMode') === 'off';   // 평소(펜만 쓰기)엔 손가락은 필기하지 않음
// 지우개: erasing = 'stroke'(닿은 획 통째로) | 'area'(닿은 부분만, 획을 잘라냄)
const eraseHit = () => ({s: 8, m: 14, l: 22})[ls.get('eraseHit')] || 14;   // v1.73 획 지우개가 닿는 범위 (종이 단위, 기본 보통 14 = 예전과 같음)
const eraseR = () => 4 + pen.z[6] * 3;                          // 부분 지우개 반지름 (종이 단위)
var hlOnly = ls.get('hlOnly') === 1; var eraseOnce = ls.get('eraseOnce') !== 0;   /* v1.55 시안(설정_쓰기_지우개): 기본 켬 */   // v1.46 떼면 펜으로: 지우개로 한 번 지우고 펜을 떼면 원래 펜으로                         // v1.45 형광펜만 지우기: 켜면 지우개가 형광펜 획만 지움 (글씨는 그대로)
let eraseRaf = 0, eraseDirty = false;
function eraseAt(i, pnt) { if (erasing === 'area') eraseArea(i, pnt); else eraseStroke(i, pnt); }
function eraseStroke(i, [x, y]) {
  const before = pages[i].length;
  pages[i] = pages[i].filter(s => { if (hlOnly && typeOf(s) !== 4) return true; for (let j = 2; j < s.length; j += 3) if (Math.abs(s[j] - x) < eraseHit() && Math.abs(s[j+1] - y) < eraseHit()) return false; return true; });
  if (pages[i].length !== before) { redrawPage(i); changed(); }
}
function eraseArea(i, [x, y]) {
  const R = eraseR(), R2 = R * R, out = []; let hit = false;
  for (const s of pages[i]) {
    if (hlOnly && typeOf(s) !== 4) { out.push(s); continue; }
    if (typeOf(s) === 5) { const rr = R + stampRadius(sizeOf(s)) * 0.6; if ((s[2] - x) ** 2 + (s[3] - y) ** 2 < rr * rr) { hit = true; continue; } out.push(s); continue; }
    const pad = R + 20; let near = false;                     // 멀리 있는 획은 그대로
    for (let j = 2; j < s.length; j += 3) if (Math.abs(s[j] - x) < pad && Math.abs(s[j+1] - y) < pad) { near = true; break; }
    if (!near) { out.push(s); continue; }
    // 점 사이를 촘촘히 채운 뒤 지우개 원 안의 점을 빼고, 남은 구간을 각각 새 획으로
    const segs = []; let curSeg = [], removed = false;
    const keep = (px, py, pp) => { if ((px - x) ** 2 + (py - y) ** 2 < R2) { removed = true; if (curSeg.length) { segs.push(curSeg); curSeg = []; } } else curSeg.push(px, py, pp); };
    for (let j = 2; j < s.length; j += 3) {
      if (j > 2) {
        const ax = s[j-3], ay = s[j-2], ap = s[j-1], bx = s[j], by = s[j+1], bp = s[j+2], d = Math.hypot(bx - ax, by - ay), steps = Math.floor(d / Math.max(1, R / 3));
        for (let k = 1; k < steps; k++) { const t = k / steps; keep(r1(ax + (bx - ax) * t), r1(ay + (by - ay) * t), lerpPress(ap, bp, t)); }
      }
      keep(s[j], s[j+1], s[j+2]);
    }
    if (curSeg.length) segs.push(curSeg);
    if (!removed) { out.push(s); continue; }
    hit = true;
    for (const g of segs) if (g.length >= 6) out.push([s[0], s[1], ...g]);   // 한 점짜리 부스러기는 버림
  }
  if (hit) { pages[i] = out; eraseDirty = true; eraseRaf ||= requestAnimationFrame(() => { eraseRaf = 0; if (eraseDirty) { eraseDirty = false; redrawPage(i); changed(); } }); }
}
// 압력 칸 = 압력(0~100) + 128×기울기 → 보간할 땐 두 성분을 따로 (합친 값을 그대로 섞으면 압력이 망가짐)
function lerpPress(a, b, t) { const pa = a % 128, pb = b % 128; return Math.round(pa + (pb - pa) * t) + 128 * Math.floor((t < 0.5 ? a : b) / 128); }
function drawEraserRing(i, x, y) {                              // 부분 지우개 위치 표시
  const ctx = liveOf(i); if (!ctx) return; const k = scale * dpr;
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  if (x == null) return;
  ctx.save(); ctx.strokeStyle = SEL_C; ctx.globalAlpha = .7; ctx.lineWidth = Math.max(1, k); ctx.setLineDash([4 * k, 3 * k]);
  ctx.beginPath(); ctx.arc(x * k, y * k, eraseR() * k, 0, 7); ctx.stroke(); ctx.restore();
}
function drawLive() {                                          // 쓰는 중인 획: 위 겹 캔버스에 매 프레임 통째로 다시 그림
  liveRaf = 0;
  const ctx = liveOf(livePage); if (!ctx || !Array.isArray(live)) return;
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  drawStroke(ctx, live, scale * dpr, inkFor(livePage));
}
box.addEventListener('pointerdown', e => {
  const sh = e.target.closest('.sheet'); if (!sh || !ok(e)) return;
  if (e.pointerType === 'mouse' && e.button !== 0) return;   // 트랙패드·마우스 오른쪽 클릭으로는 쓰지 않음
  e.preventDefault(); if (!ready) return;
  try { sh.setPointerCapture(e.pointerId); } catch {}
  const i = +sh.dataset.i, p = pt(e, i); livePage = i; lastT = e.timeStamp;
  if (selMenu.dataset.kind !== 'sel') selMenu.remove();          // 붙여넣기·선택하기 말풍선은 다음 필기에 닫힘
  downInfo = {t: e.timeStamp, i, p};
  if (dropper) { dropPick(i, p); return; }   // v1.53 스포이드
  if (lassoOn) { lassoDown(i, p); return; }
  if (erasing) { pushUndo(i); live = 'erase'; eraseAt(i, p); if (erasing === 'area') drawEraserRing(i, p[0], p[1]); return; }
  if (stampSel >= 0) {
    const st = [pen.c, 5 * 16 + pen.z[5], p[0], p[1], stampSel];
    pushUndo(i); pages[i].push(st);
    const bc = baseOf(i); if (bc) drawStroke(bc, st, scale * dpr, inkFor(i));
    changed(); return;
  }
  live = [pen.c, pen.t * 16 + pen.z[zIdx(pen.t)], ...p];
  snapped = false; pendingCircle = null; armHold(p);
  liveRaf ||= requestAnimationFrame(drawLive);
});
box.addEventListener('pointermove', e => {
  if (!live || !ok(e)) return; e.preventDefault();
  const list = e.getCoalescedEvents?.() || [];
  for (const ce of (list.length ? list : [e])) {
    if (ce.timeStamp <= lastT) continue;   // iPad Safari가 이전 좌표를 다시 넘기는 경우 건너뜀
    lastT = ce.timeStamp;
    const p = pt(ce, livePage);
    if (live === 'erase') { eraseAt(livePage, p); if (erasing === 'area') drawEraserRing(livePage, p[0], p[1]); continue; }
    if (live === 'lasso' || live === 'sel') { lassoMove(p); continue; }
    if (snapped) continue;                                     // 도형으로 바뀐 뒤에는 더 그리지 않음
    const n = live.length;
    if (Math.abs(p[0] - live[n-3]) + Math.abs(p[1] - live[n-2]) < 0.6) continue;
    live.push(...p);
    if (!holdAt || Math.hypot(p[0] - holdAt[0], p[1] - holdAt[1]) > 4) armHold(p);   // 움직이면 멈춤 시간 다시 재기
  }
  if (Array.isArray(live)) liveRaf ||= requestAnimationFrame(drawLive);
});
// 데일리 시간표 왼쪽 시각 칸에서 펜으로 위아래로 그으면 → 그 시간 범위로 구글캘린더 일정 추가 양식을 채움 (필기는 남기지 않음)
function evRangeGesture(i, s) {
  const g = pageTG[i]; if (!g || s.length < 8 || !cur || kindOf(cur) !== 'day') return false;
  const xs = [], ys = []; for (let j = 2; j < s.length; j += 3) { xs.push(s[j]); ys.push(s[j + 1]); }
  const yb = g.y0 + g.rh * g.rows, x0 = xs[0], y0 = ys[0];
  if (x0 < g.x0 || x0 >= g.x1 || y0 < g.y0 || y0 >= yb) return false;
  const lo = Math.max(g.y0, Math.min(...ys)), hi = Math.min(yb, Math.max(...ys));
  if (hi - lo < g.rh * 0.35 || Math.max(...xs) - Math.min(...xs) > (hi - lo) * 0.8) return false;   // 짧거나 옆으로 많이 간 획은 보통 필기
  const toMin = yy => Math.round(((yy - g.y0) / g.rh * 60 + g.h0 * 60) / 10) * 10;
  let sm = toMin(lo), em = toMin(hi); if (em <= sm) em = sm + 10;
  const hhmm = m => `${pad(Math.floor(m / 60) % 24)}:${pad(m % 60)}`;
  if (!wasConnected() || !tokenOk()) { flashStat(`${hhmm(sm)}–${hhmm(em)} · 구글을 연결하면 일정으로 만들 수 있습니다 (설정)`); return true; }
  $('evAll').checked = false; $('evTimes').hidden = false; $('evStart').value = hhmm(sm); $('evEnd').value = hhmm(Math.min(em, 1439));
  evMsg(`${hhmm(sm)}–${hhmm(em)} 일정 · 제목을 쓰고 '구글캘린더에 추가'를 누르세요`);
  if (!$('note').classList.contains('side-open')) $('sideBtn').click(); // v1.26 일정 칸은 패널 안 — 닫혀 있으면 열기
  $('evCard').scrollIntoView({block: 'nearest', behavior: 'smooth'}); setTimeout(() => $('evTitle').focus(), 250);
  return true;
}
function endStroke(e) {
  clearTimeout(holdTimer); holdAt = null;
  if (!live) return;
  // 플래너 링크·칸: 펜이나 마우스로 톡 누르면(움직이지 않고 짧게) 칸은 체크·선택, 링크는 그 플래너로 이동
  if (Array.isArray(live) && e?.type === 'pointerup' && downInfo && live.length <= 11 && e.timeStamp - downInfo.t < 350) {
    const C = ctlAt(livePage, downInfo.p);
    if (C) { if (liveRaf) { cancelAnimationFrame(liveRaf); liveRaf = 0; } const lc = liveOf(livePage); lc?.clearRect(0, 0, lc.canvas.width, lc.canvas.height); const pg = livePage; live = null; useCtl(pg, C); return; }
    const L = linkAt(livePage, downInfo.p);
    if (L) { if (liveRaf) { cancelAnimationFrame(liveRaf); liveRaf = 0; } const lc = liveOf(livePage); lc?.clearRect(0, 0, lc.canvas.width, lc.canvas.height); live = null; openNote(L.to); return; }
  }
  if (live === 'lasso' || live === 'sel') { lassoUp(); live = null; return; }
  if (live === 'erase') { drawEraserRing(livePage); if (eraseOnce) setTimeout(() => { if (erasing && !live) { erasing = false; penUI(); } }, 0); }
  if (live !== 'erase') {
    if (liveRaf) { cancelAnimationFrame(liveRaf); liveRaf = 0; }
    const lc = liveOf(livePage); lc?.clearRect(0, 0, lc.canvas.width, lc.canvas.height);
    if (Array.isArray(live) && evRangeGesture(livePage, live)) { live = null; return; }
    // 문질러 지우기: 지그재그로 문지른 획이면 그 아래 필기를 지우고 문지른 획은 남기지 않음
    const hit = ink.scribble && !snapped && typeOf(live) !== 4 ? scribbleTargets(livePage, live) : null;
    if (hit) {
      pushUndo(livePage); const drop = new Set(hit);
      pages[livePage] = pages[livePage].filter((_, k) => !drop.has(k)); redrawPage(livePage); changed();
      if (ls.get('scribbleToast') === 1) scribbleToast(drop.size);   // v1.75
      live = null; return;
    }
    pushUndo(livePage);
    pages[livePage].push(live);
    if (typeOf(live) === 4) redrawPage(livePage); else { const bc = baseOf(livePage); if (bc) drawStroke(bc, live, scale * dpr, inkFor(livePage)); }
    changed();
    if (pendingCircle && pendingCircle.stroke === live) showMenu('circle', pendingCircle);
    pendingCircle = null;
  }
  live = null;
}
box.addEventListener('pointerup', endStroke);
let downInfo = null, fingerDown = null;
const linkAt = (i, [x, y]) => (pageLinks[i] || []).find(l => x >= l.x0 && x <= l.x1 && y >= l.y0 && y <= l.y1 && validKey(l.to));
// 미완료 할 일 넘기기(불렛저널 migration): 데일리 할 일 n번째 줄 글씨를 다음 날 데일리의 빈 줄로 복사하고, 이 줄엔 '>' 표시
const rowStrokes = (strokes, n) => { const y0 = DAILY_TODO_Y(n) - 38, y1 = DAILY_TODO_Y(n) + 9; return strokes.filter(s => coverage(s, (x, y) => x >= 86 && x <= 482 && y >= y0 && y <= y1) >= 0.5); };
let migrating = false;
async function migrateRow(i, n) {
  const d = cur;
  if (migrating || kindOf(d) !== 'day' || ptype(papers[i]) !== 'daily') return;
  if ((wstate[i] || {})['c' + n] === 2) { flashStat('이미 다음 날로 넘긴 할 일입니다'); return; }
  const from = rowStrokes(pages[i], n), kt = (wstate[i] || {})['kt' + n];
  if (!from.length && !kt) { flashStat('넘길 손글씨가 없습니다'); return; }
  migrating = true;
  try {
    const to = addDays(d, 1), dt = parse(to), t = await idb.get('notes', to).catch(() => null);
    if (cur !== d) return;
    const blank = !t || (!(t.ps || []).length && (t.pages || []).every(p => !p.length));   // 아직 아무것도 안 쓴 빈 노트는 새 노트처럼 데일리로
    const pg = blank ? [[]] : t.pages.map(p => p.slice()), ps = blank ? [paperVal('daily', pcolor(defPaper()))] : (t.ps || []).slice(), ws = blank ? [{}] : cleanWs(t.ws);
    const pi = pg.findIndex((_, k) => ptype(ps[k]) === 'daily');
    if (pi < 0) { flashStat(`${dt.getMonth() + 1}/${dt.getDate()} 노트에 데일리 서식이 없어 넘기지 못했습니다`); return; }
    const w = ws[pi] || {};
    let r = -1; for (let q = 0; q < 9; q++) if (!w['c' + q] && !w['kt' + q] && !rowStrokes(pg[pi], q).length) { r = q; break; }
    if (r < 0) { flashStat(`${dt.getMonth() + 1}/${dt.getDate()} 할 일 칸이 꽉 찼습니다`); return; }
    const dy = DAILY_TODO_Y(r) - DAILY_TODO_Y(n);
    const moved = from.map(s => tStroke(s, 1, 0, 0, 0, dy));
    pg[pi].push(...moved);
    while (ws.length < pg.length) ws.push({});
    if (kt) ws[pi] = {...(ws[pi] || {}), ['kt' + r]: kt};   // v2.00 키보드로 쓴 할 일도 같이 넘김
    await idb.put('notes', summarize({d: to, pages: pg, ps, ws, t: t?.t || '', u: Date.now(), synced: false, fid: t?.fid}));
    if (cur !== d) return;
    pushUndo(i); undoStack[undoStack.length - 1].x = {key: to, pi, s: moved, add: false, ...(kt ? {kt: ['kt' + r, kt]} : {})};   // 되돌리면 다음 날에 옮긴 글씨도 지움
    wstate[i] = {...(wstate[i] || {}), ['c' + n]: 2}; redrawPage(i); changed(); syncSoon(1500);
    flashStat(`${dt.getMonth() + 1}/${dt.getDate()} 할 일 ${r + 1}번째 줄로 넘겼습니다`);
  } finally { migrating = false; }
}
const ctlAt = (i, [x, y]) => (pageCtls[i] || []).find(c => x >= c.x0 && x < c.x1 && y >= c.y0 && y < c.y1);   // 오른쪽·아래 경계는 제외 → 붙어 있는 칸이 겹치지 않음
// 칸 누르기: chk 켜기/끄기 · one 하나 고르기(같은 걸 다시 누르면 해제) · cnt n번째까지 채우기(같은 칸 다시 누르면 하나 줄임) · row 한 줄 전체 채우기/비우기
function useCtl(i, c) {
  if (!ready || !pages[i]) return;
  if (c.kind === 'mig') { migrateRow(i, c.v); return; }
  if (c.kind === 'kbd') { ktOpen(i, c.v); return; }
  pushUndo(i);
  const s = wstate[i] = {...(wstate[i] || {})}, put = (id, v) => { if (v) s[id] = v; else delete s[id]; };
  if (c.kind === 'chk') put(c.id, s[c.id] ? 0 : 1);
  else if (c.kind === 'one') put(c.id, s[c.id] === c.v + 1 ? 0 : c.v + 1);
  else if (c.kind === 'cnt') put(c.id, s[c.id] === c.v + 1 ? c.v : c.v + 1);
  else if (c.kind === 'row') { const full = c.v.every(id => s[id]); c.v.forEach(id => put(id, full ? 0 : 1)); }
  redrawPage(i); changed();
}
// 손가락으로 톡 누르면 링크 이동 (손가락은 필기하지 않음)
/* ===== 손가락 · 펜슬 · 손바닥 구분 =====
   펜슬: 필기 / 손가락: 스크롤·확대·링크 누르기·두 손가락 톡(되돌리기)·세 손가락 톡(다시 실행) / 손바닥: 무시
   손바닥으로 보는 경우: ① 펜슬이 종이에 닿아 있거나 뗀 지 0.2초 안에 닿은 터치 ② 닿은 면이 아주 넓은 터치(지름 150px 이상)
   ④ 한꺼번에 4개 이상 닿은 터치
   (예전엔 0.7초·1.5초·넓은 범위라 펜으로 긋고 바로 손가락을 쓰면 확대·누르기가 통째로 무시돼 멈춘 것처럼 보였음.
    iPad는 펜슬을 쓰는 동안 손바닥을 스스로도 걸러 주므로 짧게 둠) */
const palm = {penDown: false, penUp: -1e9, penAt: null, ids: new Set(), gest: null};
// 손바닥 무시 감도(설정): [펜 뗀 뒤 막는 시간 ms, 손바닥으로 볼 접촉 지름 px]
// iPad 실측에서 손가락 지름이 63~84로 보고됨(입력 진단) → 지름 기준은 '강하게'도 손가락보다 넉넉히 큼
const PALM_LEVELS = {low: [100, 220, '약하게', '손가락이 잘 먹힘. 손바닥이 가끔 화면을 움직일 수 있음'], mid: [200, 150, '보통', '권장'], high: [500, 110, '강하게', '손바닥을 많이 대고 쓸 때. 펜을 놓고 바로 확대하면 0.5초쯤 늦게 반응']};
let palmLevel = PALM_LEVELS[ls.get('palm')] ? ls.get('palm') : 'mid';
let [PALM_AFTER, PALM_SIZE] = PALM_LEVELS[palmLevel];
function palmLike(t, now) {
  if (palm.penDown || now - palm.penUp < PALM_AFTER) return true;
  const rx = t.radiusX ?? t.webkitRadiusX, ry = t.radiusY ?? t.webkitRadiusY, w = rx != null ? rx * 2 : t.width || 0, h = ry != null ? ry * 2 : t.height || 0;
  if (Math.max(w, h) >= PALM_SIZE) return true;
  // (펜 끝 근처 0.6초 규칙은 삭제: iPad 실측에서 펜을 놓고 바로 두 손가락 확대하면 손바닥으로 막혔음. 손바닥은 iPadOS가 스스로도 거름)
  return false;
}
box.addEventListener('pointerdown', e => {
  if (e.pointerType === 'pen') { palm.penDown = true; palm.penAt = [e.clientX, e.clientY]; return; }
  if (e.pointerType === 'touch') fingerDown = palmLike(e, performance.now()) ? null : {x: e.clientX, y: e.clientY, t: e.timeStamp};
  if (diagOn && e.pointerType === 'touch') diag(`손가락 down 지연${lagOf(e)}ms ${fingerDown ? '' : '손바닥으로 봄(펜 뗀 지 ' + Math.round(performance.now() - palm.penUp) + 'ms, 지름 ' + Math.round(e.width) + ')'}`);
}, true);
const penLift = e => {
  if (e.pointerType === 'pen') { palm.penDown = false; palm.penUp = performance.now(); palm.penAt = [e.clientX, e.clientY]; diag(`펜 ${e.type === 'pointerup' ? '뗌' : '취소'} 지연${lagOf(e)}ms`); }
};
// 펜을 뗀 신호는 창 전체에서 받음: 누른 단추·종이가 다시 그려져 사라지면 상자까지 안 올라와 '펜 닿아 있음'이 남고 손가락 확대가 계속 막힘
window.addEventListener('pointerup', penLift, true); window.addEventListener('pointercancel', penLift, true);
box.addEventListener('pointermove', e => { if (e.pointerType === 'pen' && palm.penDown) palm.penAt = [e.clientX, e.clientY]; }, true);
box.addEventListener('click', e => {
  if (!fingerDown || !ready) return; const f = fingerDown; fingerDown = null;
  if (e.timeStamp - f.t > 600 || Math.hypot(e.clientX - f.x, e.clientY - f.y) > 10) return;
  const sh = e.target.closest('.sheet'); if (!sh) return;
  const i = +sh.dataset.i, q = pt(e, i), C = ctlAt(i, q); diag(`손가락 톡 처리 지연${lagOf(e)}ms ${C ? '칸 ' + C.id : '빈 곳'}`); if (C) { useCtl(i, C); return; }
  const L = linkAt(i, q); if (L) openNote(L.to);
});
// 마우스: 링크 위에서는 손가락 모양 커서
box.addEventListener('pointermove', e => {
  if (live || e.pointerType !== 'mouse') return; const sh = e.target.closest('.sheet'); if (!sh) return;
  { const i = +sh.dataset.i, q = pt(e, i); sh.style.cursor = ctlAt(i, q) || linkAt(i, q) ? 'pointer' : ''; }
});
box.addEventListener('pointercancel', endStroke);
// 터치 이벤트: 펜슬 터치와 손바닥 터치는 스크롤·확대를 막고, 손가락만 화면을 움직임
function onTouch(e) {
  if (!e.target.closest('.sheet')) return;
  const now = performance.now(), all = [...e.touches];
  if (e.type === 'touchstart') {
    for (const t of e.changedTouches) if (t.touchType !== 'stylus' && (palmLike(t, now) || all.length >= 4)) palm.ids.add(t.identifier);
    const fingers = all.filter(t => t.touchType !== 'stylus' && !palm.ids.has(t.identifier));
    if (!palm.gest) palm.gest = {t: now, n: 0, start: new Map(), moved: false, palm: false};
    for (const t of e.changedTouches) if (t.touchType !== 'stylus') palm.gest.start.set(t.identifier, [t.clientX, t.clientY]);
    palm.gest.n = Math.max(palm.gest.n, fingers.length); palm.gest.palm ||= palm.ids.size > 0;
  }
  if (e.type === 'touchmove' && palm.gest) for (const t of e.changedTouches) { const s = palm.gest.start.get(t.identifier); if (s && Math.hypot(t.clientX - s[0], t.clientY - s[1]) > 12) palm.gest.moved = true; }
  // 펜슬·손바닥 터치만 막음 → 손가락은 브라우저가 스크롤·확대(가로·세로 이동 포함)
  const block = palm.penDown || all.some(t => t.touchType === 'stylus' || palm.ids.has(t.identifier));
  if (block && e.cancelable && e.type !== 'touchmove') e.preventDefault();
  if (diagOn && e.type !== 'touchmove') diag(`${e.type.slice(5)} 손가락${all.filter(t => t.touchType !== 'stylus').length} 펜${all.filter(t => t.touchType === 'stylus').length} 지연${lagOf(e)}ms${block ? ' 막음' + (palm.penDown ? '(펜닿음)' : palm.ids.size ? '(손바닥)' : '(펜터치)') : ''}`);
  else if (diagOn && palm.gest && !palm.gest.logged && palm.gest.moved) { palm.gest.logged = true; diag(`move 시작 지연${lagOf(e)}ms`); }
  if (e.type === 'touchend' || e.type === 'touchcancel') {
    for (const t of e.changedTouches) palm.ids.delete(t.identifier);
    if (palm.penDown && !all.some(t => t.touchType === 'stylus')) { palm.penDown = false; palm.penUp = now; }   // 펜슬이 화면에서 떨어졌으면 확실히 풀어 줌
    if (!all.length && palm.gest) {   // 모든 손가락을 뗌: 짧게 톡 친 손가락 수로 되돌리기·다시 실행
      const g = palm.gest; palm.gest = null;
      if (e.type === 'touchend' && ink.fingerTap && !g.palm && !g.moved && now - g.t < 350 && ready && !live) {
        if (g.n === 2) {   // v1.62 한 번 톡(기본) / 두 번 톡: 두 번이면 0.45초 안에 한 번 더 쳐야 되돌림 → 실수로 되돌리는 일이 줄어듦
          if (ls.get('tapUndo') === 2) { if (now - (onTouch.two || 0) < 450) { onTouch.two = 0; doUndo(); gUsed('undo2'); } else onTouch.two = now; }
          else { doUndo(); gUsed('undo2'); }
        }
        // v2.00 최종 20번: 세 손가락 톡은 없앰 (다시 하기는 알림 띠·단추·⇧⌘Z)
      }
      // v2.00 최종 33번: 다이어리(하루·주간·월간)는 손가락 한 개로 옆으로 밀면 이전·다음 쪽 (공책은 위아래로 이어 씀, 손가락으로 쓸 때·확대 중엔 안 함)
      const t0 = e.changedTouches[0], s0 = t0 && g.start.get(t0.identifier);
      if (e.type === 'touchend' && s0 && g.n === 1 && !g.palm && ready && !live && zoom === 1 && !ok({pointerType: 'touch'}) && now - g.t < 600 && ['day', 'week', 'month'].includes(kindOf(cur))) {
        const dx = t0.clientX - s0[0], dy = t0.clientY - s0[1], se = document.scrollingElement;
        if (Math.abs(dx) >= 110 && Math.abs(dy) < Math.abs(dx) * .35 && (!se || se.scrollWidth <= se.clientWidth + 2)) $('pnav')?.querySelector(`[data-step="${dx < 0 ? 1 : -1}"]`)?.click();
      }
    }
  }
}
function flashStat(msg) {   // v2.2 잠깐 뜨는 안내는 상단 상자가 아니라 화면 아래 알림으로
  let t = $('fToast'); if (!t) { t = document.createElement('div'); t.id = 'fToast'; t.className = 'ftoast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
  t.textContent = msg; t.hidden = false; clearTimeout(flashStat.t); flashStat.t = setTimeout(() => { t.hidden = true; }, 1800);
}
// touchmove는 passive: iPad가 손가락 확대·스크롤 때마다 앱의 작업이 끝나길 기다리지 않음 (펜슬·손바닥은 touchstart에서 막으면 그 터치 전체가 막힘)
for (const ev of ['touchstart', 'touchend', 'touchcancel']) box.addEventListener(ev, onTouch, {passive: false});
box.addEventListener('touchmove', onTouch, {passive: true});
/* ===== 앱 확대: 두 손가락 벌리기·오므리기 =====
   iPad 사파리 자체 확대는 확대한 채 몇 초씩 멈추는 문제가 있어 노트 화면에선 끄고(touch-action pan-x pan-y) 앱이 직접 처리.
   움직이는 동안은 transform으로 가볍게 늘려 보이고, 손을 떼면 그 배율로 종이 폭을 바꿔 선명하게 다시 그림 */
const pscroll = $('pscroll'), ZMAX = 3;
let zoom = 1, pinch = null;
const baseW = () => Math.min(pscroll.clientWidth || box.clientWidth, 1000);
function applyZoom() {
  if (zoom < 1.03) { zoom = 1; box.style.width = ''; box.style.maxWidth = ''; }
  else { box.style.maxWidth = 'none'; box.style.width = Math.round(baseW() * zoom) + 'px'; }
  if (cur && box.clientWidth !== boxW) sizeSheets();
}
new ResizeObserver(() => { if (cur && zoom > 1) applyZoom(); }).observe(pscroll);   // 화면 회전 등으로 기준 폭이 바뀌면 배율 유지
const fingersOf = e => [...e.touches].filter(t => t.touchType !== 'stylus' && !palm.ids.has(t.identifier));
const midDist = f => ({x: (f[0].clientX + f[1].clientX) / 2, y: (f[0].clientY + f[1].clientY) / 2, d: Math.hypot(f[0].clientX - f[1].clientX, f[0].clientY - f[1].clientY)});
function pinchStart(e) {
  const f = fingersOf(e); if (f.length !== 2 || palm.penDown || live) return;
  const m = midDist(f); if (m.d < 8) return;
  const ss = sheets(); if (!ss.length) return;
  let i = 0; for (let k = 0; k < ss.length; k++) if (m.y >= ss[k].getBoundingClientRect().top) i = k;
  const r = ss[i].getBoundingClientRect(), b = box.getBoundingClientRect();
  pinch = {m0: m, m, z0: zoom, s: 1, i, px: (m.x - r.left) / scale, py: (m.y - r.top) / scale};   // 손가락 사이 지점의 종이 좌표
  box.style.transformOrigin = `${m.x - b.left}px ${m.y - b.top}px`; box.style.willChange = 'transform';
  diag(`앱 확대 시작 ${Math.round(zoom * 100)}%`);
}
function pinchMove(e) {
  const f = fingersOf(e); if (f.length < 2) return;
  const m = midDist(f); pinch.m = m;
  pinch.s = Math.min(ZMAX, Math.max(1, pinch.z0 * m.d / pinch.m0.d)) / pinch.z0;
  box.style.transform = `translate(${m.x - pinch.m0.x}px, ${m.y - pinch.m0.y}px) scale(${pinch.s})`;
}
function pinchEnd() {
  const p = pinch; pinch = null; if (!p) return;
  box.style.transform = ''; box.style.transformOrigin = ''; box.style.willChange = '';
  zoom = p.z0 * p.s; applyZoom();
  const sh = sheets()[p.i];
  if (sh) { const r = sh.getBoundingClientRect(); pscroll.scrollLeft += r.left + p.px * scale - p.m.x; window.scrollBy(0, r.top + p.py * scale - p.m.y); }   // 손가락 사이에 있던 지점이 그대로 손가락 사이에
  diag(`앱 확대 끝 ${Math.round(zoom * 100)}%`);
  if (Math.abs(p.s - 1) > 0.03) flashStat(zoom === 1 ? '원래 크기' : `확대 ${Math.round(zoom * 100)}%`);
}
box.addEventListener('touchstart', e => { if (!e.target.closest('.sheet')) return; if (!pinch) pinchStart(e); if (pinch && e.cancelable) e.preventDefault(); }, {passive: false});
box.addEventListener('touchmove', e => { if (!pinch) return; if (e.cancelable) e.preventDefault(); pinchMove(e); }, {passive: false});
for (const ev of ['touchend', 'touchcancel']) box.addEventListener(ev, e => { if (pinch && fingersOf(e).length < 2) pinchEnd(); });
document.addEventListener('gesturestart', e => { if (cur) e.preventDefault(); }, {passive: false});   // 사파리 자체 확대 막기
// 예전에 사파리로 확대해 둔 상태면 노트를 열 때 원래 크기로 (그 상태에선 끈 확대로 되돌릴 수 없으므로)
function resetNativeZoom() {
  if (!window.visualViewport || visualViewport.scale < 1.01) return;
  const vp = $('vp'), c = vp.content; vp.content = c + ', maximum-scale=1'; setTimeout(() => { vp.content = c; }, 400);
}
for (const ev of ['gesturestart', 'gestureend']) document.addEventListener(ev, e => diag(`확대 ${ev === 'gesturestart' ? '시작' : '끝'} 지연${lagOf(e)}ms 배율${(e.scale || 1).toFixed(2)}`), {passive: true});
window.visualViewport?.addEventListener('resize', () => diag(`화면 배율 ${visualViewport.scale.toFixed(2)}`));
box.addEventListener('change', e => {
  const s = e.target.closest('select[data-pt],select[data-pc]'); if (!s || !ready) return;
  const i = +(s.dataset.pt ?? s.dataset.pc);
  papers[i] = s.dataset.pt !== undefined ? paperVal(s.value, pcolor(papers[i])) : paperVal(ptype(papers[i]), s.value);
  ls.set('paper', papers[i]); redrawPage(i); changed();
});
box.addEventListener('click', e => {
  const pb = e.target.closest('.pbtn'); if (pb) { openPaperDlg(+pb.dataset.pp); return; }
  const dp = e.target.closest('.dup');
  if (dp && ready) {
    const i = +dp.dataset.i; pages.splice(i + 1, 0, pages[i].map(s => s.slice())); papers.splice(i + 1, 0, papers[i]); wstate.splice(i + 1, 0, {...(wstate[i] || {})});
    undoStack = []; redoStack = []; buildSheets(); changed(); sheets()[i + 1].scrollIntoView({behavior: 'smooth', block: 'start'}); return;
  }
  const b = e.target.closest('.clr'); if (!b || !ready) return;
  if (!b.dataset.armed) { b.dataset.armed = '1'; b.textContent = '정말 비울까요?'; setTimeout(() => { delete b.dataset.armed; b.textContent = '이 쪽 비우기'; }, 3000); return; }
  const i = +b.dataset.i; pushUndo(i); pages[i] = []; redrawPage(i); changed();
  delete b.dataset.armed; b.textContent = '이 쪽 비우기';
});
$('addPage').onclick = () => {
  if (!ready) return;
  pages.push([]); papers.push(addPaper()); wstate[pages.length - 1] = {}; buildSheets(); changed();
  sheets()[pages.length - 1].scrollIntoView({behavior: 'smooth', block: 'start'});
};
$('delPage').onclick = () => {
  const b = $('delPage'); if (!ready || pages.length < 2) return;
  if (!b.dataset.armed) { b.dataset.armed = '1'; b.textContent = `${pages.length}쪽을 삭제할까요?`; setTimeout(() => { delete b.dataset.armed; b.textContent = '마지막 쪽 삭제'; }, 3000); return; }
  delete b.dataset.armed; b.textContent = '마지막 쪽 삭제';
  pages.pop(); papers.length = pages.length; wstate.length = pages.length; undoStack = undoStack.filter(u => u.i < pages.length); redoStack = redoStack.filter(u => u.i < pages.length); buildSheets(); changed();
};

/* 펜 색: 기본 5색 + 직접 고른 색(최대 4개)
   - 무지개 버튼으로 고르는 동안에는 한 칸만 바뀜 (고를 때마다 늘어나지 않음)
   - 선택된 사용자 색을 한 번 더 누르면 ×로 바뀌고, 그때 또 누르면 삭제 */
const INK_CORAL = 16 + 0xc8564f;   // v1.32 코랄 잉크 — 사용자 색 인코딩이라 예전 버전 기기에서도 같은 색 (선택 표시 코랄과는 조금 다른 톤)
const PALETTE = [0, 1, 2, 4, INK_CORAL, 3], MAX_CUSTOM = 5;   // v1.59 최근 고른 색 5개
const swatchBg = c => c === 0 ? 'var(--ink)' : colorCss(c, {ink0: '#16181c'});
const customColors = () => [...new Set((ls.get('recentColors') || []).filter(c => c >= 16 && !PALETTE.includes(c)))].slice(0, MAX_CUSTOM);
let pickSlot = null, delArmed = null, delTimer = null;
function renderSwatches() {
  $('swatchList').innerHTML = [...PALETTE, ...customColors()].map(c => {
    const custom = c >= 16 && !PALETTE.includes(c), armed = custom && delArmed === c;
    return `<button class="sw${armed ? ' del' : ''}" data-c="${c}" aria-label="${armed ? '이 색 삭제' : '색 ' + (custom ? swatchBg(c) : c)}"${custom ? ' title="한 번 더 누르면 삭제할 수 있습니다"' : ''}>${armed ? '<b>×</b>' : `<b style="background:${swatchBg(c)}"></b>`}</button>`;
  }).join('');
}
$('swatchList').addEventListener('click', e => {
  const b = e.target.closest('button[data-c]'); if (!b) return;
  const c = +b.dataset.c; clearTimeout(delTimer);
  const isCustom = c >= 16 && !PALETTE.includes(c);
  if (isCustom && delArmed === c) {                                   // 삭제
    ls.set('recentColors', customColors().filter(x => x !== c)); delArmed = null;
    if (pen.c === c) pen.c = 0;
  } else if (isCustom && pen.c === c && !erasing && stampSel < 0) {    // 선택된 색을 다시 누름 → 삭제 대기
    delArmed = c; delTimer = setTimeout(() => { delArmed = null; renderSwatches(); penUI(); }, 3000);
  } else { delArmed = null; pen.c = c; erasing = false; if (isCustom && ls.get('recentOrder') === 'use') ls.set('recentColors', [c, ...customColors().filter(x => x !== c)]); }   // v1.66 쓸 때마다 앞으로
  renderSwatches(); penUI();
});
$('colorPick').addEventListener('click', () => { pickSlot = null; delArmed = null; });
function pickColor(hex, commit) {
  const c = 16 + parseInt(hex.slice(1), 16);
  let list = customColors();
  if (pickSlot != null && list.includes(pickSlot)) list = list.map(x => x === pickSlot ? c : x);   // 같은 선택 중이면 그 칸만 바꿈
  else list = [c, ...list.filter(x => x !== c)];
  list = [...new Set(list)].slice(0, MAX_CUSTOM);
  pickSlot = c; ls.set('recentColors', list);
  pen.c = c; erasing = false; renderSwatches(); penUI();
  if (commit) pickSlot = null;
}
$('colorPick').addEventListener('input', e => pickColor(e.target.value, false));
$('colorPick').addEventListener('change', e => pickColor(e.target.value, true));
function penUI(full = true) {
  if (pen.c !== lastC) { if (lastC !== undefined) { prevC = lastC; ls.set('prevColor', prevC); inkWarn(); } lastC = pen.c; }   // v1.48 바로 전 색 (색 버튼 길게 누르기)
  document.querySelectorAll('#types button').forEach(b => { b.classList.toggle('on', !erasing && stampSel < 0 && !lassoOn && +b.dataset.t === pen.t); b.classList.toggle('cur', +b.dataset.t === pen.t); });   // v1.44 cur: 접힌 도구 상자에 남는 지금 펜
  $('lasso').classList.toggle('on', lassoOn);
  if (sel && selMenu.isConnected && selMenu.dataset.kind === 'sel') showMenu('sel');
  if (full) document.querySelectorAll('#swatchList .sw[data-c]').forEach(b => b.classList.toggle('on', !erasing && +b.dataset.c === pen.c));
  $('palette').classList.toggle('ers', erasing === 'stroke');   // v1.56 좁은 화면: 획 지우개일 땐 쓰지 않는 두께 칸을 접어 칩 자리를 만듦
  $('eraser').classList.toggle('on', erasing === 'stroke'); $('eraserArea').classList.toggle('on', erasing === 'area');
  { const h = $('hlOnly'); if (h) { h.hidden = !erasing; h.classList.toggle('on', hlOnly); h.setAttribute('aria-pressed', hlOnly ? 'true' : 'false'); } }
  { const h = $('eraseOnce'); if (h) { h.hidden = !erasing; h.classList.toggle('on', eraseOnce); h.setAttribute('aria-pressed', eraseOnce ? 'true' : 'false'); } }
  const zi = erasing === 'area' ? 6 : stampSel >= 0 ? 5 : zIdx(pen.t), z = pen.z[zi]; $('size').value = z; $('sizeV').textContent = z;
  // 펜 단추마다 그 펜의 두께를 작게 표시, 획 지우개·올가미일 때는 두께 칸을 잠금 (펜 두께가 대신 바뀌지 않게)
  document.querySelectorAll('#types button[data-t]').forEach(b => { let s = b.querySelector('.pz'); if (!s) { s = document.createElement('i'); s.className = 'pz'; b.appendChild(s); } s.textContent = pen.z[zIdx(+b.dataset.t)]; });
  document.querySelector('.sizebox').classList.toggle('off', erasing === 'stroke' || (lassoOn && stampSel < 0));
  const [w, a] = erasing === 'area' ? [eraseR() * 2 * 0.8, .35] : stampSel >= 0 ? [stampRadius(z) * 0.9, 1] : penStyle(pen.t, z, 60), dot = $('sizeDot'), px = Math.min(34, Math.max(2, w * 0.8));
  if (stampSel >= 0 && !$('stampBar').hidden) renderStampBar();
  $('pMini').style.background = erasing ? 'repeating-linear-gradient(45deg,#ccc 0 3px,#fff 3px 6px)' : swatchBg(pen.c);
  $('colorBtnDot').style.background = swatchBg(pen.c); $('stampBtn').classList.toggle('on', stampSel >= 0);
  dot.style.width = dot.style.height = px + 'px'; dot.style.opacity = a; dot.style.background = erasing === 'area' ? SEL_C : swatchBg(pen.c);
  ls.set('pen', pen);
  kindPenSave();
}
$('types').addEventListener('click', e => { const b = e.target.closest('button[data-t]'); if (!b) return; pen.t = +b.dataset.t; erasing = false; stampSel = -1; if (lassoOn) $('lasso').click(); selClear(); flyClose(); if (pen.t === 4 && pen.c !== 1 && pen.c < 3) pen.c = 3; penUI(); });
$('size').addEventListener('input', e => { if (erasing === 'stroke' || (lassoOn && stampSel < 0)) { penUI(); return; } pen.z[erasing === 'area' ? 6 : stampSel >= 0 ? 5 : zIdx(pen.t)] = +e.target.value; penUI(); });
function setEraser(mode) { erasing = erasing === mode ? false : mode; if (erasing) { stampSel = -1; lassoOn = false; selClear(); flyClose(); } penUI(); }
$('eraser').onclick = () => setEraser('stroke');
$('eraserArea').onclick = () => setEraser('area');
$('eraseOnce').onclick = () => { eraseOnce = !eraseOnce; ls.set('eraseOnce', eraseOnce ? 1 : 0); penUI(); flashStat(eraseOnce ? '지우고 펜을 떼면 펜으로 돌아가요' : '지우개가 계속 켜져 있어요'); };
$('hlOnly').onclick = () => { hlOnly = !hlOnly; ls.set('hlOnly', hlOnly ? 1 : 0); penUI(); flashStat(hlOnly ? '형광펜만 지워요' : '모든 획을 지워요'); };

/* ================= 되돌리기 · 다시 실행 ================= */
function pushUndo(i) { undoStack.push({i, prev: pages[i].slice(), w: {...(wstate[i] || {})}, t: Date.now()}); if (undoStack.length > 300) undoStack.shift(); redoStack = []; }
function undoRedo(from, to) {
  const u = from.pop(); if (!u || u.i >= pages.length) return;
  selClear(); to.push({i: u.i, prev: pages[u.i].slice(), w: {...(wstate[u.i] || {})}, x: u.x && {...u.x, add: !u.x.add}, t: u.t}); pages[u.i] = u.prev; if (u.w) wstate[u.i] = u.w; redrawPage(u.i); changed();
  if (u.x) migUndo(u.x);
  return u;
}
// 할 일 넘기기의 되돌리기·다시 실행: 다음 날 노트에서 옮긴 글씨만 빼거나 다시 넣음 (그 사이 다음 날에 쓴 글씨는 그대로)
async function migUndo(x) {
  const t = await idb.get('notes', x.key).catch(() => null); if (!t || !t.pages?.[x.pi]) return;
  const pg = t.pages.map(p => p.slice()), keys = new Set(x.s.map(s => JSON.stringify(s)));
  pg[x.pi] = pg[x.pi].filter(s => !keys.has(JSON.stringify(s)));   // 다시 넣을 때도 먼저 빼서 중복 방지
  if (x.add) pg[x.pi].push(...x.s);
  let ws = t.ws; if (x.kt) { ws = cleanWs(t.ws); while (ws.length <= x.pi) ws.push({}); const w = {...ws[x.pi]}; if (x.add) w[x.kt[0]] = x.kt[1]; else if (w[x.kt[0]] === x.kt[1]) delete w[x.kt[0]]; ws[x.pi] = w; }
  await idb.put('notes', summarize({...t, pages: pg, ws, u: Date.now(), synced: false})); syncSoon(1500);
}
/* v1.37 되돌리기·다시 하기: 화면 버튼 · 두/세 손가락 톡 · ⌘Z / ⇧⌘Z, 기록 창, 알림 띠 */
// 한 동작이 바꾼 것을 짧게: 앞뒤 획을 비교 (획 배열은 그대로 옮겨지므로 같은 객체인지로 셈)
function actDesc(i, before, after) {
  const A = new Set(before || []), B = new Set(after || []);
  let add = 0, del = 0; for (const s of B) if (!A.has(s)) add++; for (const s of A) if (!B.has(s)) del++;
  const pg = pages.length > 1 ? ` · ${i + 1}쪽` : '';
  if (add && !del) return `글씨 ${add}획${pg}`;
  if (del && !add) return `${del}획 지움${pg}`;
  if (add && del) return `${Math.max(add, del)}획 옮김·고침${pg}`;
  return `칸 표시 바꿈${pg}`;
}
const ago = t => { if (!t) return ''; const m = Math.floor((Date.now() - t) / 60000); return m < 1 ? '방금' : m < 60 ? `${m}분 전` : hm(t); };
// 동작마다 {앞, 뒤} 상태: 되돌리기 칸은 다음 같은 쪽 기록이나 지금 쪽이 '뒤', 다시 하기 칸은 저장된 것이 '뒤'
function timeline() {
  const done = undoStack.map((u, k) => { const nx = undoStack.slice(k + 1).find(v => v.i === u.i); return {u, k, after: nx ? nx.prev : pages[u.i], before: u.prev}; });
  const fut = []; const last = {};
  for (let j = redoStack.length - 1; j >= 0; j--) { const r = redoStack[j]; const before = r.i in last ? last[r.i] : pages[r.i]; fut.push({r, j, before, after: r.prev}); last[r.i] = r.prev; }
  return {done, fut};
}
function undoUi() {
  const u = $('undo'), r = $('redo'); if (u) u.disabled = !undoStack.length; if (r) r.disabled = !redoStack.length;
  if (!$('histPop').hidden) renderHist();
}
let toastT = 0;
function undoToast(msg, canRedo) {
  const t = $('uToast'); $('uToastMsg').textContent = msg; $('uToastRedo').hidden = !canRedo; { const u = $('uToastUndo'); if (u) u.hidden = true; } t.hidden = false;
  clearTimeout(toastT); toastT = setTimeout(() => { t.hidden = true; }, 4000);
}
function doUndo(how) {
  if (!undoStack.length) { flashStat('되돌릴 것이 없어요'); return; }
  const top = undoStack[undoStack.length - 1], desc = actDesc(top.i, top.prev, pages[top.i]);
  if (!undoRedo(undoStack, redoStack)) return;
  const A = new Set(top.prev || []), B = new Set(pages[top.i] || []); let add = 0, del = 0; for (const s of B) if (!A.has(s)) add++; for (const s of A) if (!B.has(s)) del++;
  const pg = pages.length > 1 ? ` · ${top.i + 1}쪽` : '';
  undoUi(); undoToast(add && !del ? `획 ${add}개를 되돌렸어요${pg}` : del && !add ? `지운 획 ${del}개를 되살렸어요${pg}` : `되돌렸어요 · ${desc}`, true);   // v2.00 최종 20번 알림 문구
}
function doRedo() {
  if (!redoStack.length) { flashStat('다시 할 것이 없어요'); return; }
  const top = redoStack[redoStack.length - 1], desc = actDesc(top.i, pages[top.i], top.prev);
  if (!undoRedo(redoStack, undoStack)) return;
  undoUi(); undoToast(`다시 했어요 · ${desc}`, false);
}
$('undo').onclick = () => { doUndo(); if (ink.fingerTap) gTip('undo2', `두 손가락으로 화면을 ${ls.get('tapUndo') === 2 ? '두 번' : '한 번'} 톡 쳐도 되돌릴 수 있어요`); };   // v1.49 느린 방법일 때만 팁
$('redo').onclick = () => doRedo();
$('uToastRedo').onclick = () => { $('uToast').hidden = true; doRedo(); };
$('hpUndo').onclick = () => doUndo();
$('hpRedo').onclick = () => doRedo();
function renderHist() {
  const {done, fut} = timeline(), rows = [];
  for (const f of fut.slice().reverse()) rows.push(`<li><button class="fut" data-redo="${f.j}"><i></i><span class="t"><b>${esc(actDesc(f.r.i, f.before, f.after))}</b><small>${ago(f.r.t)}</small></span><span class="tag">되돌림</span></button></li>`);
  for (const d of done.slice().reverse()) { const now = d.k === undoStack.length - 1; rows.push(`<li><button class="${now ? 'now' : ''}" data-undo="${d.k}"><i></i><span class="t"><b>${esc(actDesc(d.u.i, d.before, d.after))}</b><small>${ago(d.u.t)}${now ? ' · 지금 여기' : ''}</small></span><span></span></button></li>`); }
  rows.push(`<li><button class="${undoStack.length ? '' : 'now'}" data-undo="-1"><i></i><span class="t"><b>이 쪽을 연 때</b><small>${undoStack.length ? '처음 상태' : '지금 여기'}</small></span><span></span></button></li>`);
  $('hpList').innerHTML = rows.join('');
  $('hpUndo').disabled = !undoStack.length; $('hpRedo').disabled = !redoStack.length;
}
function histOpen(on) {
  const p = $('histPop'), b = $('histBtn'); p.hidden = !on; b.setAttribute('aria-expanded', on ? 'true' : 'false'); if (!on) return;
  renderHist();
  const r = b.getBoundingClientRect(), W = p.offsetWidth || 390, vw = window.innerWidth;
  const below = r.bottom + 10, x = Math.min(Math.max(12, r.left + r.width / 2 - W / 2), vw - W - 12);
  p.style.left = x + 'px';
  if (below + 300 < viewH()) { p.style.top = below + 'px'; p.style.bottom = ''; } else { p.style.top = ''; p.style.bottom = (viewH() - r.top + 10) + 'px'; }
}
$('histBtn').onclick = () => histOpen($('histPop').hidden);
$('hpList').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.undo != null) { const k = +b.dataset.undo; let n = undoStack.length - 1 - k; if (!n) return; while (n-- > 0 && undoStack.length) undoRedo(undoStack, redoStack); undoUi(); undoToast('그때로 돌아갔어요', true); }
  else if (b.dataset.redo != null) { const j = +b.dataset.redo; let n = redoStack.length - j; while (n-- > 0 && redoStack.length) undoRedo(redoStack, undoStack); undoUi(); undoToast('다시 했어요', false); }
});
document.addEventListener('pointerdown', e => { if (!$('histPop').hidden && !e.target.closest('#histPop,#histBtn')) histOpen(false); }, true);
document.addEventListener('keydown', e => {
  if ($('note').hidden || e.target.closest?.('input,textarea,[contenteditable]')) return;   // 글자 칸은 브라우저 자체 되돌리기
  const mod = e.metaKey || e.ctrlKey, k = e.key.toLowerCase();
  if (mod && k === 'z' && !e.shiftKey) { e.preventDefault(); doUndo(); }
  else if (mod && ((k === 'z' && e.shiftKey) || k === 'y')) { e.preventDefault(); doRedo(); }
  else if (e.key === 'Escape' && !$('histPop').hidden) histOpen(false);
});

/* ================= 도형 · 획 계산 도구 ================= */
const ptsOf = s => { const a = []; for (let j = 2; j < s.length; j += 3) a.push([s[j], s[j+1], s[j+2]]); return a; };
const pathLen = P => { let L = 0; for (let k = 1; k < P.length; k++) L += Math.hypot(P[k][0] - P[k-1][0], P[k][1] - P[k-1][1]); return L; };
function bboxOf(P) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of P) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  return {x0, y0, x1, y1, w: x1 - x0, h: y1 - y0};
}
function segDist([px, py], [ax, ay], [bx, by]) {
  const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
  const t = l2 ? Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / l2)) : 0;
  return Math.hypot(px - ax - t * dx, py - ay - t * dy);
}
function rdp(P, eps) {                                           // 꼭짓점만 남기기 (Ramer–Douglas–Peucker)
  if (P.length < 3) return P.slice();
  const keep = new Uint8Array(P.length); keep[0] = keep[P.length - 1] = 1;
  const st = [[0, P.length - 1]];
  while (st.length) {
    const [a, b] = st.pop(); let md = 0, mi = -1;
    for (let k = a + 1; k < b; k++) { const d = segDist(P[k], P[a], P[b]); if (d > md) { md = d; mi = k; } }
    if (md > eps && mi > 0) { keep[mi] = 1; st.push([a, mi], [mi, b]); }
  }
  return P.filter((_, k) => keep[k]);
}
const lassoMin = () => ls.get('lassoMin') === 80 ? 0.8 : 0.5;   // v1.63 올가미 선택 기준: 획의 반 넘게(기본) / 80% 넘게
function inPoly(x, y, poly) {
  let inside = false;
  for (let a = 0, b = poly.length - 1; a < poly.length; b = a++) {
    const [xa, ya] = poly[a], [xb, yb] = poly[b];
    if ((ya > y) !== (yb > y) && x < (xb - xa) * (y - ya) / (yb - ya) + xa) inside = !inside;
  }
  return inside;
}
function hull(P) {                                               // 볼록 껍질 (문질러 지우기 범위)
  const p = P.map(q => [q[0], q[1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (p.length < 3) return p;
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const q of p) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (let k = p.length - 1; k >= 0; k--) { const q = p[k]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}
function densify(V, closed, step = 3) {                          // 꼭짓점 사이를 촘촘한 점으로
  const out = [], vs = closed ? V.concat([V[0]]) : V;
  for (let k = 0; k < vs.length - 1; k++) {
    const [ax, ay] = vs[k], [bx, by] = vs[k+1], n = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / step));
    for (let t = 0; t < n; t++) out.push([ax + (bx - ax) * t / n, ay + (by - ay) * t / n]);
  }
  out.push(vs[vs.length - 1].slice(0, 2));
  return out;
}
// 그 획이 영역 안에 얼마나 들어 있는지 (0~1). 도장은 중심점으로 판단
function coverage(s, test) {
  if (typeOf(s) === 5) return test(s[2], s[3]) ? 1 : 0;
  let inn = 0, n = 0;
  for (let j = 2; j < s.length; j += 3) { n++; if (test(s[j], s[j+1])) inn++; }
  return n ? inn / n : 0;
}

/* ================= 도형 자동 보정: 그린 뒤 펜을 잠깐 멈추면 반듯한 도형으로 ================= */
function recognizeShape(P) {
  if (P.length < 4) return null;
  const L = pathLen(P), b = bboxOf(P), diag = Math.hypot(b.w, b.h);
  if (diag < 40) return null;                                    // 글씨 한 획 크기는 건드리지 않음
  const a = P[0], z = P[P.length - 1], chord = Math.hypot(z[0] - a[0], z[1] - a[1]);
  // 직선 (수평·수직에 가까우면 딱 맞춤)
  let dev = 0; for (const q of P) dev = Math.max(dev, segDist(q, a, z));
  if (chord > 30 && dev < Math.max(5, chord * 0.06)) {
    let [ex, ey] = z; const ang = Math.atan2(ey - a[1], ex - a[0]) * 180 / Math.PI, m = ((ang % 90) + 90) % 90;
    if (m < 6 || m > 84) { if (Math.abs(ex - a[0]) > Math.abs(ey - a[1])) ey = a[1]; else ex = a[0]; }
    return {kind: 'line', V: [[a[0], a[1]], [ex, ey]], closed: false};
  }
  const closed = chord < Math.max(20, 0.2 * L);
  const fitErr = (V, cl) => { const vs = cl ? V.concat([V[0]]) : V; let e = 0; for (const q of P) { let m = Infinity; for (let k = 0; k < vs.length - 1; k++) m = Math.min(m, segDist(q, vs[k], vs[k+1])); e += m; } return e / P.length; };
  if (closed) {
    // 다각형 꼭짓점 찾기 → 거의 일직선인 꼭짓점은 빼기
    let V = rdp(P.concat([P[0]]), diag * 0.07).slice(0, -1);
    for (let changedV = true; changedV && V.length > 2;) {
      changedV = false;
      for (let k = 0; k < V.length; k++) {
        const p0 = V[(k + V.length - 1) % V.length], p1 = V[k], p2 = V[(k + 1) % V.length];
        const a1 = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]), a2 = Math.atan2(p2[1] - p1[1], p2[0] - p1[0]);
        let d = Math.abs(a2 - a1); if (d > Math.PI) d = 2 * Math.PI - d;
        const short = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < diag * 0.08;
        if (d < 0.45 || short) { V.splice(k, 1); changedV = true; break; }
      }
    }
    V = V.map(q => [q[0], q[1]]);
    if ((V.length === 3 || V.length === 4) && fitErr(V, true) < diag * 0.05) {
      if (V.length === 4) {
        const axis = V.every((q, k) => { const r = V[(k + 1) % 4], an = Math.abs(Math.atan2(r[1] - q[1], r[0] - q[0]) * 180 / Math.PI) % 90; return an < 12 || an > 78; });
        if (axis) { const vb = bboxOf(V); V = [[vb.x0, vb.y0], [vb.x1, vb.y0], [vb.x1, vb.y1], [vb.x0, vb.y1]]; return {kind: 'rect', V, closed: true}; }
        return {kind: 'quad', V, closed: true};
      }
      return {kind: 'triangle', V, closed: true};
    }
    // 원·타원
    const cx = (b.x0 + b.x1) / 2, cy = (b.y0 + b.y1) / 2; let rx = b.w / 2, ry = b.h / 2;
    if (rx < 8 || ry < 8) return null;
    let e = 0; for (const [x, y] of P) e += Math.abs(Math.hypot((x - cx) / rx, (y - cy) / ry) - 1); e /= P.length;
    if (e > 0.2) return null;
    if (Math.abs(rx - ry) / Math.max(rx, ry) < 0.12) rx = ry = (rx + ry) / 2;
    const n = Math.max(48, Math.round((rx + ry) / 3)), E = [];
    const st = Math.atan2(a[1] - cy, a[0] - cx);                 // 그리기 시작한 곳에서 시작
    for (let k = 0; k <= n; k++) { const t = st + 2 * Math.PI * k / n; E.push([cx + rx * Math.cos(t), cy + ry * Math.sin(t)]); }
    return {kind: rx === ry ? 'circle' : 'ellipse', V: E, closed: false, smooth: true};
  }
  // 열린 꺾은선 (ㄱ자, 지그재그 3마디까지)
  const V = rdp(P, diag * 0.06).map(q => [q[0], q[1]]);
  if (V.length >= 3 && V.length <= 4 && fitErr(V, false) < diag * 0.04) return {kind: 'polyline', V, closed: false};
  return null;
}
function shapeStroke(base, shp) {
  let pr = 0, c = 0; for (let j = 4; j < base.length; j += 3) { pr += base[j] % 128; c++; }   // 기울기 성분은 빼고 압력만 평균
  pr = Math.round(pr / Math.max(1, c)) || 50;
  const pts = shp.smooth ? shp.V : densify(shp.V, shp.closed);
  const s = [base[0], base[1]]; for (const [x, y] of pts) s.push(r1(x), r1(y), pr);
  return s;
}
let holdTimer = 0, holdAt = null, snapped = false, pendingCircle = null;
function armHold(p) { holdAt = p; clearTimeout(holdTimer); if (ink.shape) holdTimer = setTimeout(onHold, 600); }
function onHold() {
  if (!Array.isArray(live) || snapped || typeOf(live) === 5) return;
  const shp = recognizeShape(ptsOf(live)); if (!shp) return;
  live = shapeStroke(live, shp); snapped = true;
  // 동그라미 올가미: 닫힌 도형 안에 필기가 있으면 "선택하기" 말풍선을 띄울 준비
  if (shp.kind !== 'line' && shp.kind !== 'polyline') {
    const poly = shp.V, idx = [];
    pages[livePage].forEach((s, k) => { if (coverage(s, (x, y) => inPoly(x, y, poly)) > lassoMin()) idx.push(k); });   // v1.63 반 넘게(기본) / 거의 다
    pendingCircle = idx.length ? {i: livePage, idx, stroke: live, b: bboxOf(poly)} : null;
  }
  liveRaf ||= requestAnimationFrame(drawLive);
  navigator.vibrate?.(8);
}

/* ================= 문질러 지우기: 글씨 위를 지그재그로 문지르면 지워짐 ================= */
function scribbleTargets(i, s) {
  const P = ptsOf(s); if (P.length < 14) return null;
  const L = pathLen(P), b = bboxOf(P), major = Math.max(b.w, b.h);
  if (major < 15 || L < 3 * major) return null;
  // 주된 방향(주성분)으로 투영해서 왕복 횟수 세기
  let mx = 0, my = 0; for (const [x, y] of P) { mx += x; my += y; } mx /= P.length; my /= P.length;
  let sxx = 0, syy = 0, sxy = 0; for (const [x, y] of P) { sxx += (x - mx) ** 2; syy += (y - my) ** 2; sxy += (x - mx) * (y - my); }
  const th = 0.5 * Math.atan2(2 * sxy, sxx - syy), ux = Math.cos(th), uy = Math.sin(th);
  const proj = P.map(([x, y]) => (x - mx) * ux + (y - my) * uy), span = Math.max(...proj) - Math.min(...proj), need = span * 0.3;
  let dir = 0, ext = proj[0], turns = 0;
  for (const v of proj) {
    if (dir >= 0 && v > ext) { ext = v; dir = 1; } else if (dir <= 0 && v < ext) { ext = v; dir = -1; }
    else if (Math.abs(v - ext) > need) { turns++; dir = v > ext ? 1 : -1; ext = v; }
  }
  if (turns < 4) return null;
  // 문지른 범위(볼록 껍질)를 조금 넉넉하게: 범위 안이거나 가장자리에서 pad 이내면 덮인 것으로
  const Hl = hull(P), idx = [], pad = Math.max(8, Math.min(b.w, b.h) * 0.35);
  const near = (x, y) => { for (let a = 0; a < Hl.length; a++) if (segDist([x, y], Hl[a], Hl[(a + 1) % Hl.length]) < pad) return true; return false; };
  pages[i].forEach((t, k) => { if (coverage(t, (x, y) => inPoly(x, y, Hl) || near(x, y)) >= 0.5) idx.push(k); });
  return idx.length ? idx : null;
}

/* ================= 올가미: 둘러서 선택 → 옮기기 · 크기 · 색 · 복제 · 복사 · 삭제 ================= */
let lassoOn = false, sel = null, lassoPath = null, drag = null, clip = null, menuTimer = 0;
const selMenu = document.createElement('div'); selMenu.className = 'selmenu';
function strokeBox(s) {
  if (typeOf(s) === 5) { const r = stampRadius(sizeOf(s)); return {x0: s[2] - r, y0: s[3] - r, x1: s[2] + r, y1: s[3] + r}; }
  const b = bboxOf(ptsOf(s)), w = penStyle(typeOf(s), sizeOf(s), 100)[0] / 2 + 2;
  return {x0: b.x0 - w, y0: b.y0 - w, x1: b.x1 + w, y1: b.y1 + w};
}
function selBox() {
  const bs = sel.idx.map(k => strokeBox(pages[sel.i][k]));
  sel.b = {x0: Math.min(...bs.map(q => q.x0)) - 6, y0: Math.min(...bs.map(q => q.y0)) - 6, x1: Math.max(...bs.map(q => q.x1)) + 6, y1: Math.max(...bs.map(q => q.y1)) + 6};
}
function selClear() {
  const was = sel; sel = null; drag = null; selMenu.remove(); clearTimeout(menuTimer);
  if (was) { const c = liveOf(was.i); c?.clearRect(0, 0, c.canvas.width, c.canvas.height); }
}
function selSet(i, idx) {
  selClear(); if (!idx.length) return;
  sel = {i, idx}; selBox(); drawSel(); showMenu('sel');
}
function drawSel() {
  if (!sel) return; const ctx = liveOf(sel.i); if (!ctx) return; const k = scale * dpr, {x0, y0, x1, y1} = sel.b;
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.save(); ctx.strokeStyle = SEL_C; ctx.lineWidth = Math.max(1, 1.2 * k); ctx.setLineDash([6 * k, 4 * k]);
  ctx.strokeRect(x0 * k, y0 * k, (x1 - x0) * k, (y1 - y0) * k);
  ctx.setLineDash([]); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x1 * k, y1 * k, 9 * k, 0, 7); ctx.fill(); ctx.stroke();
  ctx.beginPath(); ctx.moveTo((x1 - 4) * k, (y1 + 4) * k); ctx.lineTo((x1 + 4) * k, (y1 - 4) * k); ctx.stroke();
  ctx.restore();
}
function drawLassoPath() {
  const ctx = liveOf(livePage); if (!ctx || !lassoPath) return; const k = scale * dpr;
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.save(); ctx.strokeStyle = SEL_C; ctx.fillStyle = SEL_C + '10'; ctx.lineWidth = Math.max(1, 1.4 * k); ctx.setLineDash([5 * k, 4 * k]);
  ctx.beginPath(); lassoPath.forEach(([x, y], n) => n ? ctx.lineTo(x * k, y * k) : ctx.moveTo(x * k, y * k)); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.restore();
}
// 말풍선 메뉴: 'sel' 선택 메뉴 · 'paste' 붙여넣기 · 'circle' 동그라미 올가미
function showMenu(kind, at) {
  const i = kind === 'sel' ? sel.i : at.i, sh = sheets()[i]; if (!sh) return;
  const B = (act, label) => `<button data-act="${act}">${label}</button>`;
  selMenu.innerHTML = kind === 'sel'
    ? B('color', '<i style="background:' + swatchBg(pen.c) + '"></i>지금 색으로') + B('dup', '복제') + B('copy', '복사') + B('cut', '잘라내기') + B('del', '삭제')
    : kind === 'paste' ? B('paste', '붙여넣기') : B('circle', '선택하기');
  selMenu.dataset.kind = kind; selMenu._at = at;
  const b = kind === 'sel' ? sel.b : at.b, below = (b.y1 + 14) * scale, h = sh.clientHeight;
  sh.appendChild(selMenu);
  const mx = handL() ? b.x1 * scale - selMenu.offsetWidth : b.x0 * scale;   // v1.50 메뉴는 쓰는 손 반대쪽 끝에 맞춤
  selMenu.style.left = Math.max(4, Math.min(mx, sh.clientWidth - selMenu.offsetWidth - 4)) + 'px';
  selMenu.style.top = (below + selMenu.offsetHeight < h ? below : Math.max(4, (b.y0 - 14) * scale - selMenu.offsetHeight)) + 'px';
  clearTimeout(menuTimer); if (kind !== 'sel') menuTimer = setTimeout(() => selMenu.remove(), 4000);
}
const tStroke = (s, f, ax, ay, dx, dy) => {
  const c = s.slice();
  if (typeOf(s) === 5) { c[2] = r1(ax + (s[2] - ax) * f + dx); c[3] = r1(ay + (s[3] - ay) * f + dy); c[1] = 5 * 16 + Math.max(1, Math.min(15, Math.round(sizeOf(s) * f))); return c; }
  for (let j = 2; j < c.length; j += 3) { c[j] = r1(ax + (s[j] - ax) * f + dx); c[j+1] = r1(ay + (s[j+1] - ay) * f + dy); }
  return c;
};
function pasteInto(i, strokes, cx, cy) {
  const b0 = strokes.map(strokeBox), x0 = Math.min(...b0.map(q => q.x0)), y0 = Math.min(...b0.map(q => q.y0));
  const x1 = Math.max(...b0.map(q => q.x1)), y1 = Math.max(...b0.map(q => q.y1));
  const dx = Math.max(-x0, Math.min(W - x1, cx - (x0 + x1) / 2)), dy = Math.max(-y0, Math.min(H - y1, cy - (y0 + y1) / 2));
  pushUndo(i); const n0 = pages[i].length;
  pages[i].push(...strokes.map(s => tStroke(s, 1, 0, 0, dx, dy)));
  redrawPage(i); changed(); lassoOn = true; penUI(); selSet(i, strokes.map((_, k) => n0 + k));
}
function selAction(act) {
  if (act === 'circle') {                                       // 동그라미를 지우고 안의 필기를 선택
    const at = selMenu._at; selMenu.remove(); if (!at || !pages[at.i]) return;
    const pos = pages[at.i].indexOf(at.stroke); if (pos < 0) return;
    pushUndo(at.i); pages[at.i].splice(pos, 1); redrawPage(at.i); changed();
    lassoOn = true; erasing = false; stampSel = -1; penUI();
    selSet(at.i, at.idx.map(k => k > pos ? k - 1 : k)); return;
  }
  if (act === 'paste') { const at = selMenu._at; selMenu.remove(); if (clip && at) pasteInto(at.i, clip, at.x, at.y); return; }
  if (!sel) return;
  const i = sel.i, chosen = sel.idx.map(k => pages[i][k]);
  if (act === 'copy' || act === 'cut') clip = chosen.map(s => s.slice());
  if (act === 'copy') { showMenu('sel'); return; }
  if (act === 'color') { pushUndo(i); sel.idx.forEach(k => { const c = pages[i][k].slice(); c[0] = pen.c; pages[i][k] = c; }); redrawPage(i); drawSel(); changed(); return; }
  if (act === 'dup') { const b = sel.b; pasteInto(i, chosen, (b.x0 + b.x1) / 2 + 24, (b.y0 + b.y1) / 2 + 24); return; }
  if (act === 'del' || act === 'cut') { pushUndo(i); const drop = new Set(sel.idx); pages[i] = pages[i].filter((_, k) => !drop.has(k)); selClear(); redrawPage(i); changed(); }
}
selMenu.addEventListener('pointerdown', e => e.stopPropagation());
selMenu.addEventListener('click', e => { const b = e.target.closest('button[data-act]'); if (b) selAction(b.dataset.act); });
function lassoDown(i, p) {
  livePage = i;
  if (sel && sel.i === i) {
    const {x0, y0, x1, y1} = sel.b, onHandle = Math.hypot(p[0] - x1, p[1] - y1) < 22;
    if (onHandle || (p[0] >= x0 && p[0] <= x1 && p[1] >= y0 && p[1] <= y1)) {
      pushUndo(i); selMenu.remove();
      drag = {mode: onHandle ? 'scale' : 'move', s: p, b0: {...sel.b}, orig: sel.idx.map(k => pages[i][k])};
      live = 'sel'; return;
    }
  }
  selClear(); lassoPath = [[p[0], p[1]]]; live = 'lasso';
}
let selRaf = 0;
function lassoMove(p) {
  if (live === 'lasso') { const q = lassoPath[lassoPath.length - 1]; if (Math.hypot(p[0] - q[0], p[1] - q[1]) > 2) lassoPath.push([p[0], p[1]]); selRaf ||= requestAnimationFrame(() => { selRaf = 0; drawLassoPath(); }); return; }
  if (!drag || !sel) return;
  const {b0, s} = drag; let f = 1, dx = 0, dy = 0;
  if (drag.mode === 'move') { dx = p[0] - s[0]; dy = p[1] - s[1]; }
  else { const d0 = Math.hypot(s[0] - b0.x0, s[1] - b0.y0), d1 = Math.hypot(p[0] - b0.x0, p[1] - b0.y0); f = Math.max(0.15, Math.min(8, d1 / Math.max(1, d0))); }
  drag.orig.forEach((o, n) => { pages[sel.i][sel.idx[n]] = tStroke(o, f, b0.x0, b0.y0, dx, dy); });
  sel.b = {x0: b0.x0 + dx, y0: b0.y0 + dy, x1: b0.x0 + (b0.x1 - b0.x0) * f + dx, y1: b0.y0 + (b0.y1 - b0.y0) * f + dy};
  selRaf ||= requestAnimationFrame(() => { selRaf = 0; if (sel) { redrawPage(sel.i); drawSel(); } });
}
function lassoUp() {
  if (live === 'lasso') {
    const P = lassoPath || [], i = livePage; lassoPath = null;
    const c = liveOf(i); c?.clearRect(0, 0, c.canvas.width, c.canvas.height);
    const bb = bboxOf(P);
    if (P.length < 3 || bb.w + bb.h < 12) {                       // 그냥 누른 것: 복사해 둔 게 있으면 붙여넣기
      if (clip && P.length) showMenu('paste', {i, x: P[0][0], y: P[0][1], b: {x0: P[0][0] - 20, y0: P[0][1], x1: P[0][0], y1: P[0][1]}});
      return;
    }
    const idx = []; pages[i].forEach((s, k) => { if (coverage(s, (x, y) => inPoly(x, y, P)) > lassoMin()) idx.push(k); });
    selSet(i, idx); return;
  }
  if (live === 'sel' && sel) { drag = null; selBox(); redrawPage(sel.i); drawSel(); showMenu('sel'); changed(); }
}
function setLasso(on) { lassoOn = on; if (on) { erasing = false; stampSel = -1; flyClose(); } else selClear(); penUI(); }
$('lasso').onclick = () => setLasso(!lassoOn);
$('memo').addEventListener('input', changed);

/* ================= 플래너 양식 (날짜 자동 인쇄) ================= */
const DOW = '일월화수목금토', DOW_EN = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'];
function paperFont(ctx, px, k, bold) { ctx.font = `${bold ? 600 : 400} ${px * FS() * k}px ${PF()}`; }
/* 플래너 양식 디자인 원칙 (굿노트 마켓 인기 플래너 참고)
   - 머리말: 큰 날짜 숫자 + 이탤릭 세리프 월 이름 + 작은 보조 글, 오른쪽 미니 달력, 아래 물결 구분선
   - 칸: 연한 색 띠에 제목을 넣은 둥근 상자, 아주 얇은 선, 작은 글씨는 자간을 넓혀 차분하게
   - 색: 포인트 색 하나(테마)와 그 옅은 색만 */
const PTHEMES = {deeprose: ['딥로즈', '#b04a6a'], coral: ['코랄', '#d9706a'], navy: ['네이비', '#3d4f73'], sage: ['세이지', '#5c7a63'], mocha: ['모카', '#8a6a55'], rose: ['로즈', '#a35d6c'], ink: ['먹색', '#44464b'], terra: ['테라코타', '#c0623b']};
if (!ls.get('ptMig134') && ls.get('menuTheme') !== 'tab' && (!ls.get('ptheme') || ls.get('ptheme') === 'coral')) { ls.set('ptheme', 'deeprose'); } ls.set('ptMig134', 1); // v1.34 기본 강조 = 딥로즈 (코랄 기본값 사용자도 한 번 옮김, 다른 색을 고른 사람은 그대로)
let ptheme = PTHEMES[ls.get('ptheme')] ? ls.get('ptheme') : 'deeprose';
function applyAccent() {   // 플래너 포인트 색을 달력·주·로드맵 화면에도 씀 (다크는 밝게 섞음)
  const h = PTHEMES[ptheme][1], n = parseInt(h.slice(1), 16), lite = [n >> 16, (n >> 8) & 255, n & 255].map(v => Math.round(v + (255 - v) * .5));
  document.documentElement.style.setProperty('--acc', `light-dark(${h}, rgb(${lite.join(',')}))`);
  document.documentElement.dataset.pt = ptheme;   // v1.97 테마 기본 포인트 색일 때만 테마의 정확한 색으로 (CSS)
}
applyAccent();
/* 글꼴: 앱 화면과 플래너 서식 글씨에 함께 적용 (영문 큰 숫자·제목은 Playfair 유지) */
const FONTS = {plex: ['기본', '"Pretendard Variable", Pretendard', 1], gowun: ['고운돋움', '"Gowun Dodum"', 1], ibm: ['플렉스 산스', '"IBM Plex Sans KR"', 1], myeongjo: ['나눔명조', '"Nanum Myeongjo"', 1], jua: ['주아', '"Jua"', 1], batang: ['고운바탕', '"Gowun Batang"', 1], pen: ['나눔펜 손글씨', '"Nanum Pen Script"', 1.3]};   // v1.97 최종 테마: 플렉스 산스·주아 추가
let fontKey = FONTS[ls.get('font')] ? ls.get('font') : 'plex';
const PF = () => `${FONTS[fontKey][1]}, "IBM Plex Sans KR", system-ui, sans-serif`, FS = () => FONTS[fontKey][2];
function applyFont(redraw) {
  const r = document.documentElement.style;
  r.setProperty('--uf', `${FONTS[fontKey][1]}, "IBM Plex Sans KR"`);
  if (fontKey === 'plex') r.removeProperty('--tf'); else r.setProperty('--tf', 'var(--uf)');
  document.body.classList.toggle('fpen', fontKey === 'pen'); document.documentElement.dataset.fk = fontKey;
  if (redraw) document.fonts?.load(`400 20px ${FONTS[fontKey][1]}`, '가나다').catch(() => {}).then(() => { if (cur) sizeSheets(); else refreshView(); });
}
applyFont(fontKey !== 'plex');
function renderFontPick() {
  $('fontPick').innerHTML = Object.entries(FONTS).map(([k, [name, fam]]) => `<button role="radio" aria-checked="${k === fontKey}" class="${k === fontKey ? 'on' : ''}" data-f="${k}" style="font-family:${fam.replace(/"/g, "'")}, 'IBM Plex Sans KR'"><b>${name}</b><span>오늘의 할 일 · 12월 4일</span></button>`).join('');
}
$('fontPick').addEventListener('click', e => { const b = e.target.closest('[data-f]'); if (!b) return; fontKey = b.dataset.f; ls.set('font', fontKey); applyFont(true); renderFontPick(); });
/* 달력 디자인: 고른 스타일을 body[data-cal]로 — 실제 모양은 index.html의 body[data-cal=…] CSS */
const CAL_STYLES = {classic: ['클래식', '세리프 숫자 · 색 띠 머리'], minimal: ['미니멀', '가는 선 · 여백 · 점 일정'], paper: ['종이 노트', '크림 종이 · 손글씨 · 점선'], modern: ['모던 카드', '둥근 카드 · 굵은 숫자']};
let calStyle = CAL_STYLES[ls.get('calStyle')] ? ls.get('calStyle') : 'classic';
document.body.dataset.cal = calStyle;
function renderStylePicker() {
  const pv = s => `<div class="pv pv-${s}" aria-hidden="true">${['일', '월', '화', '수'].map(x => `<i>${x}</i>`).join('')}${[1, 2, 3, 4, 5, 6, 7, 8].map(n => `<i${n === 6 ? ' class="t"' : ''}>${n === 6 ? '' : n}</i>`).join('')}</div>`;
  $('calStyles').innerHTML = Object.entries(CAL_STYLES).map(([k, [name, desc]]) => `<button role="radio" aria-checked="${k === calStyle}" class="${k === calStyle ? 'on' : ''}" data-cs="${k}">${pv(k)}<b>${name}</b><small>${desc}</small></button>`).join('');
  $('calAccents').innerHTML = Object.entries(PTHEMES).map(([k, [name, col]]) => `<button role="radio" aria-checked="${k === ptheme}" class="${k === ptheme ? 'on' : ''}" data-pt="${k}" title="${name}" aria-label="포인트 색 ${name}"><b style="background:${col}"></b></button>`).join('');
}
$('calStyles').addEventListener('click', e => { const b = e.target.closest('[data-cs]'); if (!b) return; calStyle = b.dataset.cs; ls.set('calStyle', calStyle); document.body.dataset.cal = calStyle; renderStylePicker(); refreshView(); });
$('calAccents').addEventListener('click', e => { const b = e.target.closest('[data-pt]'); if (!b) return; ptheme = b.dataset.pt; ls.set('ptheme', ptheme); applyAccent(); renderStylePicker(); if (cur) sizeSheets(); else refreshView(); });
const MONTHS_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
function drawPlanner(ctx, type, k, rule, margin, d, txt) {
  const lw = Math.max(1, k), dark = txt !== '#16181c';
  const hex2 = h => { const n = parseInt(h.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; };
  const rgba = (h, a) => `rgba(${hex2(h).join(',')},${a})`;
  const base = PTHEMES[ptheme][1], accent = dark ? `rgb(${hex2(base).map(v => Math.round(v + (255 - v) * .5)).join(',')})` : base;
  const acc = a => dark ? rgba('#e2d6c6', a) : rgba(base, a);   // v1.31 다크 선·띠도 따뜻한 색
  const tint = acc(dark ? .12 : .07), inkLine = rgba(txt, dark ? .45 : .5), soft = rgba(txt, dark ? .16 : .13);
  const sunC = dark ? '#ff9a9f' : '#b8404a', satC = accent;
  const SERIF = '"Playfair Display", "Nanum Myeongjo", Georgia, serif';
  const hl = (y, x0, x1, w = lw, c = soft, dash) => { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.setLineDash(dash ? dash.map(v => v * k) : []); ctx.beginPath(); ctx.moveTo(x0 * k, y * k); ctx.lineTo(x1 * k, y * k); ctx.stroke(); ctx.setLineDash([]); };
  const vl = (x, y0, y1, w = lw, c = soft, dash) => { ctx.strokeStyle = c; ctx.lineWidth = w; ctx.setLineDash(dash ? dash.map(v => v * k) : []); ctx.beginPath(); ctx.moveTo(x * k, y0 * k); ctx.lineTo(x * k, y1 * k); ctx.stroke(); ctx.setLineDash([]); };
  const text = (s, x, y, px, o = {}) => {
    ctx.font = o.serif ? `${o.italic ? 'italic ' : ''}${o.bold ? 700 : 400} ${px * k}px ${SERIF}` : `${o.bold ? 600 : 400} ${px * FS() * k}px ${PF()}`;
    ctx.fillStyle = o.color || txt; ctx.globalAlpha = Math.max(o.alpha ?? .8, .68); ctx.textAlign = o.align || 'left';   // v1.99 최종 2번: 흐린 글자도 대비 4.5 이상
    if ('letterSpacing' in ctx) ctx.letterSpacing = (o.track || 0) * k + 'px';
    ctx.fillText(s, x * k, y * k); const w = ctx.measureText(s).width / k;
    ctx.globalAlpha = 1; if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
    return w;
  };
  const rbox = (x, y, w, h, r = 8, stroke = soft, fill, sw = lw) => {
    ctx.beginPath(); const rr = Array.isArray(r) ? r.map(v => v * k) : r * k;
    if (ctx.roundRect) ctx.roundRect(x * k, y * k, w * k, h * k, rr); else ctx.rect(x * k, y * k, w * k, h * k);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); } if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = sw; ctx.stroke(); }
  };
  const circle = (x, y, r, stroke = soft, fill, sw = lw * 1.2) => { ctx.beginPath(); ctx.arc(x * k, y * k, r * k, 0, 7); if (fill) { ctx.fillStyle = fill; ctx.fill(); } if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = sw; ctx.stroke(); } };
  // ---- 누를 수 있는 칸 (상태는 planState, 칸 위치는 ctlSink로 기록) ----
  const st = planState || {};
  const ctl = (id, x0, y0, x1, y1, kind = 'chk', v) => { if (ctlSink) ctlSink.push({id, x0, y0, x1, y1, kind, v}); };
  const strikeLine = (x0, x1, y) => hl(y, x0, x1, lw * 1.4, acc(dark ? .55 : .45));
  const tick = (x, top, s) => { ctx.save(); ctx.strokeStyle = accent; ctx.lineWidth = Math.max(1.5, 2.4 * k); ctx.lineCap = ctx.lineJoin = 'round'; ctx.beginPath(); ctx.moveTo((x + s * .2) * k, (top + s * .52) * k); ctx.lineTo((x + s * .42) * k, (top + s * .76) * k); ctx.lineTo((x + s * .84) * k, (top + s * .22) * k); ctx.stroke(); ctx.restore(); };
  // 체크 상자: id가 있으면 누르면 체크, 체크되면 그 줄(strike = [x0, x1, y])에 취소선
  const check = (x, y, s = 20, id, strike) => {
    const top = y - s + 3, on = id && st[id];
    rbox(x, top, s, s, 5, on ? accent : inkLine, on ? acc(dark ? .2 : .12) : null, lw * 1.1);
    if (!id) return;
    ctl(id, x - 12, top - 10, x + s + 12, top + s + 10);
    if (on === 3) { ctx.save(); ctx.strokeStyle = inkLine; ctx.lineWidth = Math.max(1.2, 1.8 * k); ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo((x + s * .28) * k, (top + s * .28) * k); ctx.lineTo((x + s * .72) * k, (top + s * .72) * k); ctx.moveTo((x + s * .72) * k, (top + s * .28) * k); ctx.lineTo((x + s * .28) * k, (top + s * .72) * k); ctx.stroke(); ctx.restore(); if (strike) strikeLine(...strike); }   // 버림 '×'
    else if (on === 2) { ctx.save(); ctx.strokeStyle = accent; ctx.lineWidth = Math.max(1.5, 2.2 * k); ctx.lineCap = ctx.lineJoin = 'round'; ctx.beginPath(); ctx.moveTo((x + s * .32) * k, (top + s * .22) * k); ctx.lineTo((x + s * .72) * k, (top + s * .5) * k); ctx.lineTo((x + s * .32) * k, (top + s * .78) * k); ctx.stroke(); ctx.restore(); }   // 넘김 '>'
    else if (on) { tick(x, top, s); if (strike) strikeLine(...strike); }
  };
  const doneCount = re => Object.keys(st).filter(id => re.test(id) && st[id] === 1).length;   // 넘긴 할 일(2)은 완료로 세지 않음
  const doneLabel = re => { const n = doneCount(re); return n ? `${n}개 완료` : ''; };
  const hm = min => `${Math.floor(min / 60) ? Math.floor(min / 60) + '시간 ' : ''}${min % 60 ? min % 60 + '분' : ''}`.trim();
  // 시간표 칸 채우기: rows×6칸(10분), 시각 숫자를 누르면 그 시간 6칸 전체
  const timeGrid = (labelX0, hx, x1, y0, y1, rows, cols = 6) => {
    const rh = (y1 - y0) / rows, cw = (x1 - hx) / cols;
    for (let r = 0; r < rows; r++) {
      const yy = y0 + r * rh, ids = [];
      for (let c = 0; c < cols; c++) {
        const id = `t${r}_${c}`; ids.push(id);
        if (st[id]) rbox(hx + c * cw + 1.5, yy + 1.5, cw - 3, rh - 3, 3, null, acc(dark ? .38 : .26));
        ctl(id, hx + c * cw, yy, hx + (c + 1) * cw, yy + rh);
      }
      ctl('t' + r, labelX0, yy, hx, yy + rh, 'row', ids);
    }
  };
  const dots = (x0, y0, x1, y1, st = 28) => { ctx.fillStyle = soft; const r = Math.max(.9, 1.6 * k); for (let y = y0; y <= y1; y += st) for (let x = x0; x <= x1; x += st) { ctx.beginPath(); ctx.arc(x * k, y * k, r, 0, 7); ctx.fill(); } };
  const wave = (y, x0 = 40, x1 = W - 40) => { hl(y, x0, x1, lw, soft); hl(y, x0, x0 + 56, Math.max(1.5, 2.4 * k), accent); };   // v1.27 모던: 물결 대신 가는 선 + 강조색 짧은 구간 (자리는 그대로)
  // 색 띠 제목이 있는 칸. 돌려주는 값 = 내용이 시작하는 y
  // v1.24 Zinnia식 카드: 밝은 종이에서는 흰 카드 + 은은한 그림자 + 칸마다 다른 파스텔 제목 띠(같은 계열 진한 글자). 칸 위치·크기는 그대로(기존 필기 자리 유지)
  const CARD_C = [['#fde4cf', '#9a4a12'], ['#d7f2e6', '#1f6b4f'], ['#e7e3fb', '#4b3a9a'], ['#dcebfb', '#1f5a99'], ['#fbf0c9', '#7a5a00'], ['#fbe0e8', '#8e2a4b']];
  let cardN = 0; const cardC = () => CARD_C[cardN++ % CARD_C.length];   // 그리는 순서대로 색을 돌려 이웃 칸이 겹치지 않게
  const shadowed = (fn) => { ctx.save(); ctx.shadowColor = 'rgba(60,50,30,.08)'; ctx.shadowBlur = 4 * k; ctx.shadowOffsetY = 1 * k; fn(); ctx.restore(); };
  const panel = (x, y, w, h, title, right) => {
    if (dark) {
      rbox(x, y, w, h, 10, soft);
      rbox(x, y, w, 36, [10, 10, 0, 0], null, tint); hl(y + 36, x, x + w, lw, soft);
      text(title, x + w / 2, y + 24, 13, {bold: true, align: 'center', color: accent, alpha: 1, track: 2});
      if (right) text(right, x + w - 14, y + 24, 12, {align: 'right', alpha: .45});
      return y + 36;
    }
    cardC(title); const bg = acc(.08), fg = `rgb(${hex2(base).map(v => Math.round(v * .78)).join(',')})`;   // v1.27 모던: 띠는 강조색 옅게, 제목은 강조색 진하게 (한 계열)
    shadowed(() => rbox(x, y, w, h, 14, null, '#ffffff'));
    rbox(x, y, w, h, 14, 'rgba(60,50,30,.10)', null, lw);
    rbox(x, y, w, 36, [14, 14, 0, 0], null, bg);
    text(title, x + 18, y + 24.5, 15, {bold: true, color: fg, alpha: 1, track: .3});
    if (right) text(right, x + w - 16, y + 24, 12, {align: 'right', color: fg, alpha: .7});
    return y + 36;
  };
  // 날씨·기분·물 같은 알약 칸: 밝은 종이에서는 흰 알약 + 그림자
  const pillBox = (x, y, w, h) => { if (dark) { rbox(x, y, w, h, h / 2, soft); return; } shadowed(() => rbox(x, y, w, h, h / 2, null, '#ffffff')); rbox(x, y, w, h, h / 2, 'rgba(60,50,30,.10)', null, lw); };
  // 마스킹 테이프 (빗금 무늬, 살짝 기울임)
  const tape = (x, y, w, h, rot, c1, c2) => {
    ctx.save(); ctx.translate((x + w / 2) * k, (y + h / 2) * k); ctx.rotate(rot); ctx.globalAlpha = .8;
    ctx.beginPath(); ctx.rect(-w / 2 * k, -h / 2 * k, w * k, h * k); ctx.fillStyle = c1; ctx.fill(); ctx.clip();
    ctx.restore();
  };
  const face = (x, y, r, mood) => {
    circle(x, y, r, inkLine, null, lw);
    ctx.fillStyle = inkLine; for (const ex of [-r * .35, r * .35]) { ctx.beginPath(); ctx.arc((x + ex) * k, (y - r * .18) * k, Math.max(.8, r * .1 * k), 0, 7); ctx.fill(); }
    ctx.strokeStyle = inkLine; ctx.lineWidth = lw; ctx.beginPath();
    const my = y + r * .36, c = mood * r * .16;
    ctx.moveTo((x - r * .38) * k, (my - c) * k); ctx.quadraticCurveTo(x * k, (my + c) * k, (x + r * .38) * k, (my - c) * k); ctx.stroke();
  };
  const pick = (x, y, r) => circle(x, y, r, accent, acc(dark ? .22 : .14), lw * 1.3);   // 고른 것 표시
  const weather = (kind, x, y, s = 1) => {
    const inkLine = rgba(txt, dark ? .66 : .74);   // v1.99 최종 8번: 날씨 그림 선을 더 진하게
    ctx.save(); ctx.strokeStyle = inkLine; ctx.lineWidth = lw * 1.1; ctx.lineCap = 'round';
    const L = (a, b, c, e) => { ctx.beginPath(); ctx.moveTo(a * k, b * k); ctx.lineTo(c * k, e * k); ctx.stroke(); };
    const cloud = (cx, cy) => { ctx.beginPath(); ctx.arc((cx - 6 * s) * k, cy * k, 6 * s * k, Math.PI * .5, Math.PI * 1.5); ctx.arc((cx + 1 * s) * k, (cy - 4 * s) * k, 7.5 * s * k, Math.PI, 0); ctx.arc((cx + 8 * s) * k, (cy + 1 * s) * k, 5 * s * k, Math.PI * 1.5, Math.PI * .5); ctx.closePath(); ctx.stroke(); };
    if (kind === 'sun') { circle(x, y, 5.5 * s, inkLine, null, lw * 1.1); for (let a = 0; a < 8; a++) { const t = a * Math.PI / 4; L(x + Math.cos(t) * 9 * s, y + Math.sin(t) * 9 * s, x + Math.cos(t) * 12 * s, y + Math.sin(t) * 12 * s); } }
    else if (kind === 'cloud') cloud(x, y + 2 * s);
    else if (kind === 'rain') { cloud(x, y - 3 * s); for (const dx of [-5, 1, 7]) L(x + dx * s, y + 7 * s, x + (dx - 2) * s, y + 12 * s); }
    else if (kind === 'snow') { cloud(x, y - 3 * s); for (const dx of [-5, 1.5, 8]) circle(x + dx * s, y + 10 * s, 1.2, null, inkLine); }
    else if (kind === 'wind') { for (const [dy, w] of [[-5, 18], [1, 24], [7, 14]]) L(x - 12 * s, y + dy * s, x + (w - 12) * s, y + dy * s); }
    ctx.restore();
  };
  const drop = (x, y, r = 8, full) => { ctx.beginPath(); ctx.moveTo(x * k, (y - r * 1.5) * k); ctx.quadraticCurveTo((x + r) * k, (y - r * .2) * k, (x + r) * k, (y + r * .3) * k); ctx.arc(x * k, (y + r * .3) * k, r * k, 0, Math.PI); ctx.quadraticCurveTo((x - r) * k, (y - r * .2) * k, x * k, (y - r * 1.5) * k); if (full) { ctx.fillStyle = acc(dark ? .6 : .5); ctx.fill(); } ctx.strokeStyle = full ? accent : soft; ctx.lineWidth = lw * 1.1; ctx.stroke(); };
  const weatherRow = (x0, dx, y, s, hit) => ['sun', 'cloud', 'rain', 'snow', 'wind'].forEach((w, n) => { const x = x0 + n * dx; if (st.wx === n + 1) pick(x, y, 17 * s + 2); weather(w, x, y, s); ctl('wx', x - hit, y - 22, x + hit, y + 22, 'one', n); });
  const moodRow = (x0, dx, y, r, hit) => { for (let n = 0; n < 5; n++) { const x = x0 + n * dx; if (st.md === n + 1) pick(x, y, r + 5); face(x, y, r, 2 - n); ctl('md', x - hit, y - r - 9, x + hit, y + r + 9, 'one', n); } };
  const dt = d ? dateOf(d) : new Date(), Y = dt.getFullYear(), M = dt.getMonth() + 1, D = dt.getDate(), dw = DOW[dt.getDay()];
  const link = (x0, y0, x1, y1, to) => { if (linkSink) linkSink.push({x0, y0, x1, y1, to}); };
  const tdy = new Date(), todayInMonth = tdy.getFullYear() === Y && tdy.getMonth() + 1 === M ? tdy.getDate() : -1;
  const dateStr = `${Y}. ${M}. ${D} (${dw})`;
  const isoWeek = t => { const a = new Date(Date.UTC(t.getFullYear(), t.getMonth(), t.getDate())); const dn = a.getUTCDay() || 7; a.setUTCDate(a.getUTCDate() + 4 - dn); const y0 = new Date(Date.UTC(a.getUTCFullYear(), 0, 1)); return Math.ceil(((a - y0) / 864e5 + 1) / 7); };
  // 미니 달력: 그 달, 강조할 날(범위)과 오늘 동그라미
  const miniCal = (x, y, cw, rh, from, to, mark) => {
    const first = new Date(Y, M - 1, 1), days = new Date(Y, M, 0).getDate(), off = dowOff(first), sh = monFirst() ? 1 : 0;
    for (let c = 0; c < 7; c++) text(DOW[(c + sh) % 7], x + c * cw + cw / 2, y, 11, {align: 'center', alpha: .5, bold: true, color: (c + sh) % 7 === 0 ? sunC : txt});
    for (let n = 1; n <= days; n++) {
      const p = off + n - 1, cx = x + (p % 7) * cw + cw / 2, cy = y + 24 + Math.floor(p / 7) * rh;
      if (n >= from && n <= to) rbox(cx - cw / 2 + 1, cy - rh + 6, cw - 2, rh - 2, 4, null, tint);
      if (n === mark) circle(cx, cy - 4, rh * .44, null, accent);
      link(cx - cw / 2, cy - rh + 6, cx + cw / 2, cy + 6, ymd(new Date(Y, M - 1, n)));
      text(String(n), cx, cy, 11, {align: 'center', alpha: n === mark ? 1 : .65, bold: n === mark, color: n === mark ? (dark ? '#111' : '#fff') : (p + sh) % 7 === 0 ? sunC : txt});
    }
  };
  // 날짜 머리말: 큰 숫자 + 이탤릭 월 이름 + 보조 글
  const headDate = (num, month, sub) => {
    const w = text(num, 36, 142, 96, {serif: true, bold: true, alpha: dark ? .9 : 1, color: dark ? undefined : accent});
    const mw = text(month, 36 + w + 18, 100, 34, {serif: true, italic: true, alpha: dark ? .85 : .85});
    const sw = text(sub, 36 + w + 20, 136, 15, {alpha: .5, track: 1});
    return {x: 36 + w + 18, mw, sw};
  };
  // 글 머리말: 작은 영문 머리표 + 세리프 제목 + 오른쪽 날짜
  const head = (kicker, title, right) => {
    text(kicker, 40, 66, 13, {bold: true, color: accent, alpha: 1, track: 4});
    text(title, 40, 122, 42, {serif: true, bold: true, alpha: .9});
    if (right) text(right, W - 40, 122, 17, {align: 'right', alpha: .5, track: 1});
    wave(160);
  };
  ctx.save();

  if (type === 'daily') {
    const hd = headDate(String(D).padStart(2, '0'), MONTHS_EN[M - 1], `${Y} · ${dw}요일 · WEEK ${isoWeek(dt)}`);
    link(30, 40, hd.x + hd.mw + 8, 108, monthPlanKey(dt)); link(hd.x, 116, hd.x + hd.sw + 10, 146, weekKey(dt));   // 월 → 월간, WEEK → 주간
    miniCal(706, 52, 36, 21, 0, -1, D);
    wave(196);
    // 날씨 · 기분 · 물
    pillBox(40, 218, 290, 50); text('날씨', 62, 249, 13, {bold: true, color: accent, alpha: 1, track: 1});
    weatherRow(132, 42, 243, .9, 21);
    pillBox(350, 218, 300, 50); text('기분', 372, 249, 13, {bold: true, color: accent, alpha: 1, track: 1});
    moodRow(446, 44, 243, 13, 22);
    pillBox(670, 218, 290, 50); text('물', 692, 249, 13, {bold: true, color: accent, alpha: 1, track: 1});
    for (let n = 0; n < 8; n++) { drop(738 + n * 28, 245, 7, n < (st.wa || 0)); ctl('wa', 724 + n * 28, 220, 752 + n * 28, 266, 'cnt', n); }
    if (st.wa) text(`${st.wa * 250}ml`, 948, 249, 11, {align: 'right', bold: true, color: accent, alpha: 1});
    // 왼쪽: 우선순위 · 할 일 · 메모
    let y = panel(40, 292, 440, 196, '오늘의 우선순위');
    for (let n = 0; n < 3; n++) {
      const yy = y + 48 + n * 50, on = st['p' + n];
      circle(66, yy - 6, 13, accent, on ? accent : null, lw * 1.2); text(String(n + 1), 66, yy - 1, 13, {bold: true, align: 'center', color: on ? (dark ? '#111' : '#fff') : accent, alpha: 1}); hl(yy + 8, 92, 460);
      ctl('p' + n, 40, yy - 26, 90, yy + 14); if (on) strikeLine(96, 456, yy - 8);
    }
    y = panel(40, 506, 440, 470, '할 일', doneLabel(/^c\d+$/));
    for (let n = 0; n < 9; n++) {
      const yy = y + 44 + n * 47; check(58, yy, 20, 'c' + n, [94, 448, yy - 8]); hl(yy + 6, 90, 448);
      const rt = st['r' + n] && rtById(st['r' + n]); if (rt) { text('↻', 96, yy - 2, 12, {color: accent, alpha: .6, bold: true}); text(rt.title.length > 24 ? rt.title.slice(0, 23) + '…' : rt.title, 114, yy - 2, 15, {alpha: .85}); }   // 반복 할 일
      if (st['kt' + n]) { const kt = st['kt' + n]; text(kt.length > 26 ? kt.slice(0, 25) + '…' : kt, rt ? 260 : 96, yy - 2, 16, {alpha: .9}); }   // v2.00 최종 19번: 키보드로 쓴 할 일
      if (ctlSink) { const kx = 424, ky = yy - 17; rbox(kx, ky, 20, 13, 3, rgba(txt, .38), null, lw * .9); for (const [a, b] of [[4, 4], [9, 4], [14, 4], [6, 9]]) hl(ky + b, kx + a, kx + a + (b === 9 ? 8 : 2), lw * .9, rgba(txt, .38)); ctl('kb' + n, 418, yy - 30, 452, yy + 12, 'kbd', n); }   // [키보드] 단추
      if (d && kindOf(d) === 'day' && st['c' + n] !== 1) { text(st['c' + n] === 2 ? '›' : '→', 466, yy - 2, 15, {align: 'center', bold: true, color: accent, alpha: st['c' + n] === 2 ? .35 : .55}); ctl('mv' + n, 452, yy - 30, 482, yy + 12, 'mig', n); }   // 내일로 넘기기
    }
    y = panel(40, 994, 440, 366, '메모');
    dots(62, y + 26, 460, 1342, 28);
    // 오른쪽: 타임 트래커 (06~23시, 10분 칸)
    const tMin = doneCount(/^t\d+_\d+$/) * 10;
    y = panel(500, 292, 460, 1068, '타임 트래커', tMin ? `합계 ${hm(tMin)}` : '10분 · 시각을 펜으로 그으면 일정');
    const rows = 18, rh = (1360 - y) / rows, hx = 556, cw = (960 - hx) / 6;
    timeGrid(500, hx, 960, y, 1360, rows);
    for (let r = 0; r < rows; r++) {
      const yy = y + r * rh, h = 6 + r;
      if (r) hl(yy, 500, 960, lw, soft);
      text(String(h > 12 ? h - 12 : h), 528, yy + rh / 2 + 6, 15, {bold: true, align: 'center', alpha: .65});
      if (h === 6 || h === 12) text(h < 12 ? 'AM' : 'PM', 528, yy + rh / 2 + 20, 8, {align: 'center', alpha: .45, track: 1, bold: true});
    }
    if (ctlSink) tgSink = {x0: 500, x1: hx, y0: y, rh, rows, h0: 6};
    // 구글 캘린더 시간 일정을 반투명 띠로 (겹치면 가로로 나눔, 최대 3열)
    const evs = d && kindOf(d) === 'day' ? (byDay[d] || []).filter(e => !e.allDay && e.em > 360 && e.sm < 1440).concat(linkBands(d)).sort((a, b) => a.sm - b.sm || b.em - a.em) : [];
    const lanes = [], laneOf = new Map();
    for (const e of evs) { let l = lanes.findIndex(end => end <= e.sm); if (l < 0) { l = lanes.length; lanes.push(0); } lanes[l] = e.em; laneOf.set(e, l); }
    const nl = Math.min(3, lanes.length || 1), lw2 = (960 - hx - 4) / nl;
    for (const e of evs) {
      const l = laneOf.get(e); if (l >= 3) continue;
      const t0 = y + (Math.max(e.sm, 360) - 360) / 60 * rh, t1 = y + (Math.min(e.em, 1440) - 360) / 60 * rh, x = hx + 2 + l * lw2, h2 = Math.max(t1 - t0 - 2, 16);
      const vio = a => `rgba(112,72,232,${a})`, ec = e.mm ? vio : acc;   // 마인드맵 주제 띠는 보라
      rbox(x, t0 + 1, lw2 - 3, h2, 5, ec(dark ? .5 : .45), ec(dark ? .2 : .12), lw);
      rbox(x, t0 + 1, 4, h2, [5, 0, 0, 5], null, ec(.85));
      const maxCh = Math.max(4, Math.floor((lw2 - 16) / 11)), tt = e.title.length > maxCh ? e.title.slice(0, maxCh - 1) + '…' : e.title;
      text(tt, x + 10, t0 + 15, 11, {bold: true, color: e.mm ? '#5b3fc4' : accent, alpha: .95});
      if (h2 > 30) text(e.time, x + 10, t0 + 29, 9, {color: e.mm ? '#5b3fc4' : accent, alpha: .7});
    }
    vl(hx, y, 1360, lw, soft);
    for (let c = 1; c < 6; c++) vl(hx + c * cw, y, 1360, lw, c === 3 ? soft : acc(.08), c === 3 ? null : [2, 3]);
  }

  else if (type === 'weekly') {
    const mon = new Date(dt); mon.setDate(dt.getDate() - ((dt.getDay() + 6) % 7));
    const sun = new Date(mon); sun.setDate(mon.getDate() + 6);
    const w1 = text('WEEK', 36, 110, 46, {serif: true, bold: true, alpha: .9});
    vl(36 + w1 + 16, 72, 116, lw * 1.5, inkLine);
    text(String(isoWeek(mon)).padStart(2, '0'), 36 + w1 + 32, 110, 46, {serif: true, alpha: .7});
    text(`${MONTHS_EN[mon.getMonth()]} ${mon.getDate()} – ${MONTHS_EN[sun.getMonth()]} ${sun.getDate()}, ${sun.getFullYear()}`, 38, 148, 19, {serif: true, italic: true, alpha: .6});
    link(30, 60, 600, 160, monthPlanKey(dt));
    const hi = mon.getMonth() === dt.getMonth() ? [mon.getDate(), mon.getDate() + 6] : [1, sun.getDate()];
    miniCal(706, 52, 36, 21, hi[0], hi[1], -1);
    wave(196);
    // 왼쪽: 목표 · 습관 · 메모
    let y = panel(40, 220, 280, 280, '이번 주 목표');
    for (let n = 0; n < 5; n++) { const yy = y + 42 + n * 46; check(56, yy, 20, 'g' + n, [88, 300, yy - 8]); hl(yy + 6, 86, 304); }
    y = panel(40, 518, 280, 420, '습관 트래커');
    const hcx = 150, hcw = (320 - 10 - hcx) / 7;
    for (let c = 0; c < 7; c++) text('월화수목금토일'[c], hcx + c * hcw + hcw / 2, y + 26, 11, {align: 'center', bold: true, alpha: .55, color: c === 6 ? sunC : txt});
    for (let r = 0; r < 8; r++) { const yy = y + 40 + r * 42; hl(yy, 40, 320); hl(yy + 30, 56, hcx - 10, lw, soft); for (let c = 0; c < 7; c++) { const id = `h${r}_${c}`; circle(hcx + c * hcw + hcw / 2, yy + 21, 7, st[id] ? accent : soft, st[id] ? accent : null, lw); ctl(id, hcx + c * hcw, yy, hcx + (c + 1) * hcw, yy + 42); } }
    y = panel(40, 956, 280, 404, '메모');
    dots(62, y + 26, 300, 1342, 28);
    // 오른쪽: 월~일 + 다음 주
    const gx = 340, cw2 = 300, gap = 20, top = 220, ch = (1360 - top - 3 * 16) / 4;
    for (let i = 0; i < 8; i++) {
      const x = gx + (i % 2) * (cw2 + gap), yy = top + Math.floor(i / 2) * (ch + 16);
      if (i === 7) { const cy = panel(x, yy, cw2, ch, '다음 주에 할 일'); for (let n = 0; n < 5; n++) { const ly = cy + 40 + n * 40; check(x + 14, ly, 18, 'n' + n, [x + 44, x + cw2 - 16, ly - 8]); hl(ly + 4, x + 42, x + cw2 - 14); } continue; }
      const day = new Date(mon); day.setDate(mon.getDate() + i);
      const wd = day.getDay(), col = wd === 0 ? sunC : wd === 6 ? satC : txt;
      const nw = text(String(day.getDate()).padStart(2, '0'), x, yy + 36, 32, {serif: true, bold: true, color: col, alpha: .9});
      text(`${DOW[wd]}요일`, x + nw + 10, yy + 34, 13, {bold: true, color: col, alpha: .65, track: 2});
      link(x, yy, x + cw2, yy + 50, ymd(day));
      hl(yy + 50, x, x + cw2, lw * 1.2, inkLine);
      for (let ly = yy + 90; ly < yy + ch; ly += 40) hl(ly, x, x + cw2);
    }
  }

  else if (type === 'monthly') {
    headDate(String(M).padStart(2, '0'), MONTHS_EN[M - 1], `${Y} · 월간 계획`);
    wave(196);
    const first = new Date(Y, M - 1, 1), days = new Date(Y, M, 0).getDate(), off = first.getDay(), weeks = Math.ceil((off + days) / 7);
    // 주간 플래너로 가는 주 번호
    text('WEEKLY', W - 40, 78, 11, {bold: true, align: 'right', color: accent, alpha: 1, track: 3});
    for (let r = 0; r < weeks; r++) {
      const mon = new Date(Y, M - 1, 1 - off + r * 7 + 1), x = W - 40 - (weeks - r) * 62, y = 98;
      rbox(x, y, 54, 36, 18, soft); text(`W${isoWeek(mon)}`, x + 27, y + 24, 14, {bold: true, align: 'center', alpha: .75});
      link(x - 2, y - 4, x + 56, y + 40, 'w' + ymd(mon));
    }
    const gx = 40, gy = 250, cw = (W - 80) / 7, gh = 790, rh = gh / weeks;
    rbox(gx, gy - 34, W - 80, 34, [8, 8, 0, 0], null, tint);
    for (let c = 0; c < 7; c++) text(`${DOW[c]}`, gx + c * cw + cw / 2, gy - 11, 13, {bold: true, align: 'center', track: 2, color: c === 0 ? sunC : c === 6 ? satC : accent, alpha: 1});
    rbox(gx, gy - 34, W - 80, gh + 34, 8, soft);
    for (let r = 1; r < weeks; r++) hl(gy + r * rh, gx, W - 40);
    for (let c = 1; c < 7; c++) vl(gx + c * cw, gy, gy + gh);
    hl(gy, gx, W - 40);
    for (let n = 1; n <= days; n++) {
      const p = off + n - 1, x = gx + (p % 7) * cw, y = gy + Math.floor(p / 7) * rh, wd = p % 7;
      if (n === todayInMonth) circle(x + 22, y + 22, 15, null, accent);
      text(String(n), x + 22, y + 28, 15, {bold: true, align: 'center', color: n === todayInMonth ? (dark ? '#111' : '#fff') : wd === 0 ? sunC : wd === 6 ? satC : txt, alpha: n === todayInMonth ? 1 : .75});
      link(x + 2, y + 2, x + 46, y + 44, ymd(new Date(Y, M - 1, n)));   // 날짜 숫자를 누르면 그날로
    }
    let y = panel(40, 1066, 450, 294, '이번 달 목표');
    for (let n = 0; n < 5; n++) { const yy = y + 42 + n * 46; check(58, yy, 20, 'g' + n, [94, 466, yy - 8]); hl(yy + 6, 90, 470); }
    y = panel(510, 1066, 450, 294, '메모');
    for (let ly = y + 46; ly < 1350; ly += 42) hl(ly, 528, 942);
  }

  else if (type === 'todo') {
    head('TO DO LIST', '할 일 목록', dateStr);
    const y0 = panel(40, 196, W - 80, H - 236, '할 일', doneLabel(/^c\d+$/));
    text('완료', 66, y0 + 30, 12, {bold: true, align: 'center', alpha: .5, track: 1}); text('할 일', 104, y0 + 30, 12, {bold: true, alpha: .5, track: 1});
    text('중요도', 742, y0 + 30, 12, {bold: true, align: 'center', alpha: .5, track: 1}); text('기한', 870, y0 + 30, 12, {bold: true, align: 'center', alpha: .5, track: 1});
    hl(y0 + 44, 40, W - 40, lw, soft);
    vl(92, y0 + 44, H - 40); vl(690, y0 + 44, H - 40); vl(800, y0 + 44, H - 40);
    for (let y = y0 + 44 + 52, r = 0; y < H - 40; y += 52, r++) {
      check(56, y - 14, 20, 'c' + r, [100, 684, y - 22]); hl(y, 40, W - 40);
      for (let s = 0; s < 3; s++) { const on = s < (st['i' + r] || 0); circle(718 + s * 24, y - 26, 7, on ? accent : soft, on ? accent : null, lw); ctl('i' + r, 706 + s * 24, y - 46, 730 + s * 24, y - 4, 'cnt', s); }
    }
  }

  else if (type === 'study') {
    head('STUDY PLANNER', '스터디 플래너', dateStr);
    const sMin = doneCount(/^t\d+_\d+$/) * 10;   // 타임 테이블에 칠한 칸으로 총 공부 시간 자동 계산
    [[40, 250, 'D-DAY', 'D -'], [306, 388, '오늘의 목표', ''], [710, 250, '총 공부 시간', sMin ? '' : '시간       분']].forEach(([x, w, l, v]) => {
      const cy = panel(x, 196, w, 96, l); if (v) text(v, x + w - 20, cy + 42, 18, {align: 'right', alpha: .5});
    });
    if (sMin) text(hm(sMin), 710 + 125, 196 + 36 + 44, 24, {serif: true, bold: true, align: 'center', color: accent, alpha: 1});
    let y = panel(40, 312, 520, 1048, '과목별 할 일');
    text('과목', 90, y + 28, 12, {bold: true, align: 'center', alpha: .5, track: 1}); text('공부할 내용', 160, y + 28, 12, {bold: true, alpha: .5, track: 1}); text('완료', 522, y + 28, 12, {bold: true, align: 'center', alpha: .5, track: 1});
    hl(y + 42, 40, 560); vl(140, y + 42, 1360); vl(494, y + 42, 1360);
    for (let ly = y + 42 + 50, r = 0; ly < 1360; ly += 50, r++) { hl(ly, 40, 560); check(512, ly - 14, 20, 's' + r, [146, 488, ly - 20]); }
    y = panel(580, 312, 380, 1048, '타임 테이블', '10분');
    const rows = 19, rh = (1360 - y) / rows, hx = 628, cw = (960 - hx) / 6;
    timeGrid(580, hx, 960, y, 1360, rows);
    for (let r = 0; r < rows; r++) { const yy = y + r * rh; if (r) hl(yy, 580, 960); text(String((6 + r) % 24).padStart(2, '0'), 604, yy + rh / 2 + 6, 13, {bold: true, align: 'center', alpha: .65}); }
    vl(hx, y, 1360); for (let c = 1; c < 6; c++) vl(hx + c * cw, y, 1360, lw, c === 3 ? soft : acc(.08), c === 3 ? null : [2, 3]);
  }

  else if (type === 'gratitude') {
    head('5 MINUTE JOURNAL', '감사 일기', dateStr);
    const sec = (title, y, n, numbered) => { text(title, 64, y, 15, {bold: true, alpha: .8}); for (let i = 0; i < n; i++) { const yy = y + 46 + i * 44; if (numbered) text(`${i + 1}`, 72, yy - 6, 14, {bold: true, color: accent, alpha: 1, align: 'center'}); hl(yy, numbered ? 92 : 64, 940); } return y + 46 + n * 44; };
    let y = panel(40, 196, W - 80, 560, '아침  MORNING');
    weather('sun', 920, y - 18, .7);
    y = sec('감사한 일 세 가지', y + 46, 3, true);
    y = sec('오늘을 멋지게 만들 일', y + 34, 3, true);
    sec('오늘의 다짐', y + 34, 1, false);
    y = panel(40, 776, W - 80, 470, '저녁  EVENING');
    y = sec('오늘 있었던 좋은 일', y + 46, 3, true);
    sec('더 나아질 수 있었던 점', y + 34, 2, false);
    rbox(40, 1270, W - 80, 90, 45, soft);
    text('오늘의 기분', 80, 1322, 14, {bold: true, color: accent, alpha: 1, track: 1});
    moodRow(260, 64, 1315, 20, 30);
    text('잠든 시간', 640, 1322, 14, {bold: true, color: accent, alpha: 1, track: 1}); hl(1328, 730, 930);
  }

  else if (type === 'habit') {
    head('HABIT TRACKER', `${M}월 습관 기록`, `${MONTHS_EN[M - 1]} ${Y}`);
    const days = new Date(Y, M, 0).getDate(), gx = 230, gw = W - 40 - gx, cw = gw / days, rows = 12, rh = 64;
    const y = panel(40, 196, W - 80, 36 + 46 + rows * rh, `${M}월`);
    text('습관', 135, y + 30, 12, {bold: true, align: 'center', alpha: .5, track: 1});
    for (let n = 1; n <= days; n++) {
      const wd = new Date(Y, M - 1, n).getDay(), x = gx + (n - 1) * cw;
      if (wd === 0 || wd === 6) rbox(x, y, cw, 46 + rows * rh, 0, null, tint);
      text(String(n), x + cw / 2, y + 20, 11, {align: 'center', alpha: .7, bold: true, color: wd === 0 ? sunC : txt});
      text(DOW[wd], x + cw / 2, y + 37, 9, {align: 'center', alpha: .45, color: wd === 0 ? sunC : txt});
      link(x, y, x + cw, y + 46, ymd(new Date(Y, M - 1, n)));
    }
    hl(y + 46, 40, W - 40); vl(gx, y, y + 46 + rows * rh);
    for (let r = 0; r < rows; r++) {
      const yy = y + 46 + r * rh; if (r) hl(yy, 40, W - 40);
      let cnt = 0;
      for (let n = 0; n < days; n++) { const id = `h${r}_${n}`, on = st[id]; if (on) cnt++; circle(gx + n * cw + cw / 2, yy + rh / 2, Math.min(7.5, cw * .32), on ? accent : soft, on ? accent : null, lw); ctl(id, gx + n * cw, yy, gx + (n + 1) * cw, yy + rh); }
      let end = todayInMonth > 0 ? todayInMonth : days; if (!st[`h${r}_${end - 1}`]) end--;   // 오늘 아직 안 했으면 어제까지로 연속 계산
      let streak = 0; while (end - 1 - streak >= 0 && st[`h${r}_${end - 1 - streak}`]) streak++;
      if (cnt) text(`${cnt}/${days}${streak >= 2 ? ` · 연속 ${streak}일` : ''}`, gx - 8, yy + rh - 8, 11, {align: 'right', bold: true, color: accent, alpha: 1});   // 이번 달 달성 횟수 · 지금 이어지는 연속 일수
    }
    const by = y + 46 + rows * rh + 24;
    const cy = panel(40, by, W - 80, H - 40 - by, '이번 달 돌아보기');
    for (let ly = cy + 46; ly < H - 50; ly += 44) hl(ly, 60, 940);
  }

  else if (type === 'diary') {
    headDate(String(D).padStart(2, '0'), MONTHS_EN[M - 1], `${Y} · ${dw}요일`);
    rbox(700, 64, 260, 46, 23, soft); weatherRow(734, 48, 87, .85, 24);
    rbox(700, 120, 260, 46, 23, soft); moodRow(734, 48, 143, 13, 24);
    wave(196);
    text('TITLE', 40, 250, 12, {bold: true, color: accent, alpha: 1, track: 3}); hl(262, 106, W - 40, lw * 1.2, inkLine);
    for (let y = 330; y < H - 40; y += 52) hl(y, 40, W - 40);
    vl(40, 290, H - 40, lw, margin);
  }

  else if (type === 'meeting') {
    head('MEETING NOTES', '회의록', dateStr);
    let y = panel(40, 196, W - 80, 150, '회의 정보');
    [['회의명', 60, 480], ['일시', 520, 940], ['장소', 60, 480], ['참석자', 520, 940]].forEach(([l, x0, x1], n) => { const yy = y + 46 + Math.floor(n / 2) * 52; text(l, x0, yy, 13, {bold: true, color: accent, alpha: 1, track: 1}); hl(yy + 8, x0 + 64, x1); });
    text(dateStr, 590, y + 44, 15, {alpha: .45});
    y = panel(40, 366, W - 80, 540, '안건 · 논의 내용');
    for (let ly = y + 46; ly < 900; ly += 44) hl(ly, 60, 940);
    y = panel(40, 926, W - 80, 196, '결정 사항');
    for (let ly = y + 46; ly < 1116; ly += 44) hl(ly, 60, 940);
    y = panel(40, 1142, W - 80, 218, '할 일');
    text('담당', 735, y + 26, 12, {bold: true, align: 'center', alpha: .5}); text('기한', 870, y + 26, 12, {bold: true, align: 'center', alpha: .5});
    hl(y + 38, 40, W - 40); vl(670, y, 1360); vl(800, y, 1360);
    for (let ly = y + 38 + 44, r = 0; ly < 1360; ly += 44, r++) { check(56, ly - 12, 18, 'm' + r, [86, 664, ly - 18]); hl(ly, 40, W - 40); }
  }
  ctx.restore();
}

/* ================= 도장·스티커 (획 종류 5: [색, 5*16+크기, x, y, 도장번호]) ================= */
const STAMPS = ['check', 'star', 'heart', 'sun', 'cloud', 'umbrella', 'circle', 'cross', 'bang', 'flag'];
const STAMP_NAMES = ['체크', '별', '하트', '해', '구름', '우산', '동그라미', '엑스', '느낌표', '깃발'];
function drawStamp(ctx, idx, cx, cy, r, col) {
  ctx.save(); ctx.translate(cx, cy); ctx.fillStyle = col; ctx.strokeStyle = col; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const line = (pts, w) => { ctx.lineWidth = w; ctx.beginPath(); pts.forEach(([x, y], i) => i ? ctx.lineTo(x * r, y * r) : ctx.moveTo(x * r, y * r)); ctx.stroke(); };
  switch (STAMPS[idx]) {
    case 'check': line([[-.65, 0], [-.18, .5], [.7, -.55]], .24 * r); break;
    case 'star': ctx.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? .42 : 1; ctx.lineTo(Math.cos(a) * rr * r, Math.sin(a) * rr * r); } ctx.closePath(); ctx.fill(); break;
    case 'heart': ctx.beginPath(); ctx.moveTo(0, .8 * r); ctx.bezierCurveTo(-1.25 * r, -.05 * r, -.6 * r, -1.05 * r, 0, -.4 * r); ctx.bezierCurveTo(.6 * r, -1.05 * r, 1.25 * r, -.05 * r, 0, .8 * r); ctx.fill(); break;
    case 'sun': ctx.beginPath(); ctx.arc(0, 0, .42 * r, 0, 7); ctx.fill(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; line([[Math.cos(a) * .62, Math.sin(a) * .62], [Math.cos(a) * .95, Math.sin(a) * .95]], .13 * r); } break;
    case 'cloud': ctx.beginPath(); ctx.arc(-.45 * r, .15 * r, .38 * r, 0, 7); ctx.arc(0, -.15 * r, .5 * r, 0, 7); ctx.arc(.45 * r, .15 * r, .38 * r, 0, 7); ctx.fill(); ctx.fillRect(-.45 * r, .1 * r, .9 * r, .43 * r); break;
    case 'umbrella': ctx.beginPath(); ctx.arc(0, -.05 * r, .85 * r, Math.PI, 0); ctx.closePath(); ctx.fill(); line([[0, -.05], [0, .7], [-.12, .85], [-.28, .72]], .12 * r); break;
    case 'circle': ctx.lineWidth = .16 * r; ctx.beginPath(); ctx.arc(0, 0, .78 * r, 0, 7); ctx.stroke(); break;
    case 'cross': line([[-.65, -.65], [.65, .65]], .22 * r); line([[.65, -.65], [-.65, .65]], .22 * r); break;
    case 'bang': line([[0, -.8], [0, .25]], .26 * r); ctx.beginPath(); ctx.arc(0, .68 * r, .16 * r, 0, 7); ctx.fill(); break;
    case 'flag': line([[-.55, .9], [-.55, -.85]], .13 * r); ctx.beginPath(); ctx.moveTo(-.5 * r, -.85 * r); ctx.lineTo(.75 * r, -.5 * r); ctx.lineTo(-.5 * r, -.12 * r); ctx.closePath(); ctx.fill(); break;
  }
  ctx.restore();
}
const stampRadius = z => 10 + z * 4;
let stampSel = -1;
function renderStampBar() {
  $('stampBar').innerHTML = STAMPS.map((_, i) => `<button class="stp${stampSel === i ? ' on' : ''}" data-s="${i}" aria-label="${STAMP_NAMES[i]} 도장" title="${STAMP_NAMES[i]}"><canvas width="56" height="56"></canvas></button>`).join('');
  $('stampBar').querySelectorAll('canvas').forEach((c, i) => drawStamp(c.getContext('2d'), i, 28, 28, 20, stampSel === i ? getComputedStyle(document.body).backgroundColor : swatchBg(pen.c).replace('var(--ink)', getComputedStyle(document.body).color)));
}
$('stampBtn').onclick = () => { if (stampSel >= 0 && flyPanel === 'stamp') { stampSel = -1; flyClose(); } else { if (stampSel < 0) stampSel = 0; erasing = false; lassoOn = false; selClear(); flyOpen('stamp'); renderStampBar(); } penUI(); };
$('stampBar').addEventListener('click', e => { const b = e.target.closest('button[data-s]'); if (!b) return; stampSel = +b.dataset.s; erasing = false; lassoOn = false; selClear(); renderStampBar(); penUI(); });

/* ================= 주간 보기 ================= */
let viewMode = ['month', 'week', 'road', 'year', 'review'].includes(ls.get('viewMode')) ? ls.get('viewMode') : 'month';
let revMode = ls.get('revMode') === 'month' ? 'month' : 'week';
let yearV = new Date().getFullYear();
let wk = (() => { const t = new Date(); t.setHours(0, 0, 0, 0); t.setDate(t.getDate() - ((t.getDay() + 6) % 7)); return t; })();
let roadYear = new Date().getFullYear();
function setView(v) {
  viewMode = v; ls.set('viewMode', v);
  document.querySelectorAll('#viewSeg button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
  $('monthView').hidden = v !== 'month'; $('weekView').hidden = v !== 'week'; $('roadView').hidden = v !== 'road'; $('yearView').hidden = v !== 'year'; $('reviewView').hidden = v !== 'review';
  $('openReview').classList.toggle('on', v === 'review');
  refreshView();
}
function refreshView() {
  if (viewMode === 'month') { renderCal(); }
  else if (viewMode === 'week') { const mid = new Date(wk); mid.setDate(wk.getDate() + 3); if (monthKey(mid) !== monthKey(view)) { view = new Date(mid.getFullYear(), mid.getMonth(), 1); loadIndex(); loadEvents(); } renderWeek(); }
  else if (viewMode === 'year') renderYear();
  else if (viewMode === 'review') renderReview();
  else renderRoad();
}
$('viewSeg').addEventListener('click', e => { const b = e.target.closest('button[data-v]'); if (!b) return; if (b.dataset.v === 'day') { openNote(ymd(new Date())); return; } if (b.dataset.v === 'books') { bookListOpen(); return; } setView(b.dataset.v); });   // v1.35 '일' = 오늘 데일리
function shiftView(dir) {
  if (viewMode === 'month') { view.setMonth(view.getMonth() + dir); monthChanged(); }
  else if (viewMode === 'week') { wk.setDate(wk.getDate() + 7 * dir); refreshView(); }
  else if (viewMode === 'year') { yearV += dir; renderYear(); }
  else if (viewMode === 'review') { if (revMode === 'week') wk.setDate(wk.getDate() + 7 * dir); else view.setMonth(view.getMonth() + dir); renderReview(); }
  else { roadYear += dir; renderRoad(); }
}
$('prev').onclick = () => shiftView(-1);
$('next').onclick = () => shiftView(1);
$('today').onclick = () => {
  const t = new Date(); t.setHours(0, 0, 0, 0);
  view = new Date(t.getFullYear(), t.getMonth(), 1); wk = new Date(t); wk.setDate(t.getDate() - ((t.getDay() + 6) % 7)); roadYear = t.getFullYear(); yearV = t.getFullYear();
  if (viewMode === 'month') monthChanged(); else refreshView();
};
let weekReq = 0;
async function renderWeek() {
  const my = ++weekReq, days = Array.from({length: 7}, (_, i) => { const d = new Date(wk); d.setDate(wk.getDate() + i); return d; });
  const end = days[6];
  const range = `${wk.getMonth()+1}월 ${wk.getDate()}일 – ${end.getMonth() !== wk.getMonth() ? end.getMonth()+1 + '월 ' : ''}${end.getDate()}일`;
  setTitle(pad(isoWeekNum(wk)), 'Week', `${end.getFullYear()} · ${range}`, `${end.getFullYear()}년 ${isoWeekNum(wk)}주차, ${range}`);
  const notes = await idb.range('notes', ymd(wk), ymd(end)).catch(() => []);
  if (my !== weekReq) return;
  const nmap = new Map(notes.map(n => [n.d, n])), today = ymd(new Date());
  const items = (await roadItems()).filter(it => it.start <= ymd(end) && it.end >= ymd(wk));
  if (my !== weekReq) return;
  $('weekRoad').innerHTML = items.length ? '<span class="wrl">이번 주 로드맵</span>' + items.map(it => { const p = Math.min(100, +it.prog || 0); return `<span class="wrc" style="--c:${esc(it.color)}"><i></i>${esc(it.title)}<em><s style="width:${p}%"></s></em><b>${p}%</b></span>`; }).join('') : '';
  if (!items.length && !notes.length && !days.some(d => (byDay[ymd(d)] || []).length) && document.documentElement.dataset.dv === 'sian')   // v1.86 시안 C2: 빈 주 (펜슬 시안 버전에서만)
    $('weekRoad').innerHTML = '<span class="wrl wkEmpty">이번 주는 아직 비어 있어요 · 날짜 칸을 누르면 그날 데일리가 열려요</span>';
  $('weekGrid').innerHTML = days.map(d => {
    const k = ymd(d), n = nmap.get(k), evs = byDay[k] || [], lines = (n?.t || '').trim().split('\n').filter(Boolean).slice(0, 4);
    return `<div class="wday${k === today ? ' today' : ''}${d.getDay() === 0 || holOf(k) ? ' sun' : d.getDay() === 6 ? ' sat' : ''}" tabindex="0" data-d="${k}" aria-label="${d.getMonth()+1}월 ${d.getDate()}일 ${DOW[d.getDay()]}요일">
      <div class="wh"><span class="wd">${DOW_EN[d.getDay()]} · ${DOW[d.getDay()]}</span><b class="wn">${d.getDate()}</b><span class="wmo">${d.getMonth()+1}월${k === today ? ' · 오늘' : ''}${holOf(k) ? ' · ' + esc(holOf(k)) : ''}</span>${sumHtml(daySum(n), true)}</div>
      <div class="wb">${evs.slice(0, 5).map(e => `<div class="ev">${esc(e.label)}</div>`).join('')}${evs.length > 5 ? `<div class="more">+${evs.length - 5}개</div>` : ''}
      ${lines.map(l => `<div class="wm">${esc(l)}</div>`).join('')}
      ${n?.i ? '<canvas class="wthumb"></canvas>' : ''}</div>
    </div>`;
  }).join('');
  $('weekGrid').querySelectorAll('.wday').forEach(el => {
    const c = el.querySelector('canvas.wthumb'); if (!c) return;
    const n = nmap.get(el.dataset.d), pi = n.pages.findIndex(p => p.length); if (pi < 0) return;
    const w = Math.min(el.querySelector('.wb').clientWidth - 20, 220) || 120, k = w / W, dp = Math.min(window.devicePixelRatio || 1, 2), crop = 0.55;
    c.width = w * dp; c.height = H * crop * k * dp; c.style.width = w + 'px'; c.style.height = (H * crop * k) + 'px';
    const ctx = c.getContext('2d'), paper = n.ps?.[pi] || 'lined', look = paperLook(paper);
    ctx.fillStyle = look.bg; ctx.fillRect(0, 0, c.width, c.height);
    planState = cleanWs(n.ws)[pi] || null; drawPaper(ctx, ptype(paper), k * dp, look.rule, look.margin, n.d, look.ink0); planState = null;
    drawAll(ctx, n.pages[pi], k * dp, x => colorCss(x, look));
  });
  weekTodos(nmap); weekPast(nmap, days);
}
$('weekGrid').addEventListener('click', e => { const c = e.target.closest('.wday'); if (c) openNote(c.dataset.d); });
$('weekGrid').addEventListener('keydown', e => { if (e.key === 'Enter') { const c = e.target.closest('.wday'); if (c) openNote(c.dataset.d); } });

/* ================= 주간·월간 회고 (할 일 완료율·넘긴 할 일·습관 달성률·기분·날씨·물) ================= */
let revReq = 0;
$('openReview').onclick = () => setView(viewMode === 'review' ? 'month' : 'review');
$('revMode').addEventListener('click', e => { const b = e.target.closest('button[data-rm]'); if (!b) return; revMode = b.dataset.rm; ls.set('revMode', revMode); renderReview(); });
async function renderReview() {
  const my = ++revReq, today = new Date(); today.setHours(0, 0, 0, 0);
  const a = revMode === 'week' ? new Date(wk) : new Date(view.getFullYear(), view.getMonth(), 1);
  const b = revMode === 'week' ? (() => { const t = new Date(wk); t.setDate(t.getDate() + 6); return t; })() : new Date(view.getFullYear(), view.getMonth() + 1, 0);
  const days = []; for (let t = new Date(a); t <= b; t.setDate(t.getDate() + 1)) days.push(new Date(t));
  const range = revMode === 'week' ? `${a.getMonth() + 1}월 ${a.getDate()}일 – ${b.getMonth() + 1}월 ${b.getDate()}일` : `${a.getFullYear()}년 ${a.getMonth() + 1}월`;
  setTitle(revMode === 'week' ? pad(isoWeekNum(a)) : pad(a.getMonth() + 1), revMode === 'week' ? 'Weekly Review' : 'Monthly Review', `${b.getFullYear()} · ${range}`, `${range} 회고`);
  document.querySelectorAll('#revMode button').forEach(x => x.classList.toggle('on', x.dataset.rm === revMode));
  const ns = await idb.range('notes', ymd(a), ymd(b)).catch(() => []);
  const months = [...new Set(days.map(d => monthKey(d)))];
  const habits = await Promise.all(months.map(m => idb.get('notes', 'h' + m).catch(() => null)));
  if (my !== revReq || viewMode !== 'review') return;
  const nm = new Map(ns.map(n => [n.d, n]));
  let done = 0, rows = 0, mig = 0, waSum = 0, waDays = 0, recDays = 0; const md = [0, 0, 0, 0, 0], wx = [0, 0, 0, 0, 0];
  const bars = days.map(d => {
    const k = ymd(d), n = nm.get(k), s = daySum(n);
    if (n && (n.i || n.p)) recDays++;
    if (s?.todo) { done += s.todo[0]; rows += s.todo[1]; }
    if (s?.md) md[s.md - 1]++; if (s?.wx) wx[s.wx - 1]++; if (s?.wa) { waSum += s.wa; waDays++; }
    if (n) cleanWs(n.ws).forEach((w, i) => { if (ptype(n.ps?.[i]) === 'daily') for (let r = 0; r < 9; r++) if (w['c' + r] === 2) mig++; });
    return {k, d, t: s?.todo};
  });
  // 습관: 그 달 한 번이라도 체크한 줄 = 하는 습관, 기간 중 오늘까지의 날 × 습관 수 대비 체크 수
  let hDone = 0, hSlots = 0;
  months.forEach((m, mi) => {
    const w = cleanWs(habits[mi]?.ws)[0] || {}, used = new Set(Object.keys(w).filter(id => /^h\d+_\d+$/.test(id) && w[id]).map(id => id.split('_')[0]));
    for (const d of days) if (monthKey(d) === m && d <= today) for (const h of used) { hSlots++; if (w[`${h}_${d.getDate() - 1}`]) hDone++; }
  });
  const pct = (x, y) => y ? Math.round(x / y * 100) + '%' : '—';
  const card = (v, l) => `<div class="rv-card"><b>${v}</b><span>${l}</span></div>`;
  const dist = (cnt, names, cols) => { const mx = Math.max(1, ...cnt); return '<div class="rv-dist">' + names.map((nm2, i) => `<div class="rv-row"><span>${nm2}</span><em><s style="width:${cnt[i] / mx * 100}%;background:${cols[i]}"></s></em><b>${cnt[i]}</b></div>`).join('') + '</div>'; };
  const short = revMode === 'month';
  if (!rows && !hSlots && !waDays && !mig && !recDays && !md.some(Boolean) && !wx.some(Boolean)) {
    $('revInfo').textContent = '';   // v1.32 빈 회고: 고장처럼 보이지 않게 안내 (D-34)
    $('revBody').innerHTML = `<div class="rv-empty"><b>아직 돌아볼 기록이 없어요</b><span>데일리에 할 일·기분·날씨를 적으면 ${revMode === 'week' ? '이번 주' : '이번 달'} 회고가 여기에 모입니다.</span><button id="rvToday" class="pri">오늘 데일리 쓰기</button></div>`;
    $('rvToday').onclick = () => openNote(ymd(new Date())); return;
  }
  $('revBody').innerHTML = `<div class="rv-cards">${card(pct(done, rows), `할 일 완료 (${done}/${rows})`)}${card(mig, '내일로 넘긴 할 일')}${card(pct(hDone, hSlots), '습관 달성률')}${card(waDays ? Math.round(waSum / waDays * 250) + 'ml' : '—', '하루 평균 물')}${card(`${recDays}/${days.length}`, '기록한 날')}</div>`
    + `<div class="rv-sec"><h3>날마다 할 일 완료율</h3><div class="rv-bars">${bars.map(x => { const r = x.t ? x.t[0] / x.t[1] : 0; return `<div class="rv-bar" data-d="${x.k}" title="${x.d.getMonth() + 1}/${x.d.getDate()} ${x.t ? x.t[0] + '/' + x.t[1] : '기록 없음'}"><i class="${x.t ? '' : 'none'}" style="height:${x.t ? Math.max(4, r * 100) : 3}%"></i><small>${short ? (x.d.getDate() % 5 === 1 ? x.d.getDate() : '') : DOW[x.d.getDay()] + ' ' + x.d.getDate()}</small></div>`; }).join('')}</div></div>`
    + `<div class="rv-two"><div class="rv-sec"><h3>기분</h3>${dist(md, MD_NAME, MOOD_COL)}</div><div class="rv-sec"><h3>날씨</h3>${dist(wx, WX_NAME, WX_COL)}</div></div>`;
  $('revInfo').textContent = rows || md.some(Boolean) || hSlots ? '막대를 누르면 그 날 데일리가 열립니다' : '이 기간에 데일리 기록이 없습니다';
}
$('revBody').addEventListener('click', e => { const b = e.target.closest('.rv-bar'); if (b) openNote(b.dataset.d); });

/* ================= 연간 보기 (한국 공휴일 연간 달력) ================= */
// 음력 공휴일·선거일 등은 연도별 표 (설·추석은 전날~다음날), 구글 연결 시 구글 '대한민국의 휴일' 캘린더로 보충
const HOL_FIX = {'01-01': '신정', '03-01': '삼일절', '05-05': '어린이날', '06-06': '현충일', '08-15': '광복절', '10-03': '개천절', '10-09': '한글날', '12-25': '성탄절'};
const HOL_LUNAR = {2024: ['02-10', '05-15', '09-17'], 2025: ['01-29', '05-05', '10-06'], 2026: ['02-17', '05-24', '09-25']};
const HOL_EXTRA = {2024: {'04-10': '국회의원 선거일', '10-01': '국군의 날(임시)'}, 2025: {'01-27': '임시공휴일', '06-03': '대통령 선거일'}, 2026: {'06-03': '지방선거일'}};
const holCache = {};
function krHolidays(y) {
  if (holCache[y]) return holCache[y];
  const m = new Map(), add = (md, nm) => { const k = `${y}-${md}`; m.set(k, m.has(k) ? m.get(k) + ' · ' + nm : nm); };
  const md = d => `${pad(d.getMonth() + 1)}-${pad(d.getDate())}`, at = s => parse(`${y}-${s}`);
  for (const k in HOL_FIX) add(k, HOL_FIX[k]);
  const lun = HOL_LUNAR[y], groups = [];   // 대체공휴일 판단용: [날짜들, 토요일도 대체하는지]
  if (lun) {
    const s = at(lun[0]), c = at(lun[2]);
    const three = (d0, nm) => { const ds = [-1, 0, 1].map(i => { const t = new Date(d0); t.setDate(t.getDate() + i); return t; }); ds.forEach((t, i) => add(md(t), i === 1 ? nm : nm + ' 연휴')); return ds; };
    groups.push([three(s, '설날'), false], [three(c, '추석'), false]);
    add(lun[1], '부처님오신날'); groups.push([[at(lun[1])], true]);
  }
  for (const k of ['03-01', '05-05', '08-15', '10-03', '10-09', '12-25']) groups.push([[at(k)], true]);
  for (const k in HOL_EXTRA[y] || {}) add(k, HOL_EXTRA[y][k]);
  // 대체공휴일: 설·추석은 일요일 또는 다른 공휴일과 겹칠 때, 나머지는 토·일요일이거나 겹칠 때 → 그 뒤 첫 평일
  // 같은 날 두 공휴일이 겹치면 대체공휴일은 하루만 (예: 2025-05-05 어린이날·부처님오신날 → 5/6)
  const base = new Map(m), own = new Set(), used = new Set();
  for (const [ds, sat] of groups) {
    const hit = ds.filter(d => !used.has(ymd(d)) && (d.getDay() === 0 || (sat && d.getDay() === 6) || (base.get(ymd(d)) || '').includes(' · ')));
    if (!hit.length) continue;
    hit.forEach(d => used.add(ymd(d)));
    const t = new Date(ds[ds.length - 1]);
    do t.setDate(t.getDate() + 1); while (t.getDay() === 0 || t.getDay() === 6 || m.has(ymd(t)) || own.has(ymd(t)));
    if (t.getFullYear() === y) { add(md(t), '대체공휴일'); own.add(ymd(t)); }
  }
  // 구글 휴일 캘린더에서 받은 것(있으면)으로 보충·우선
  const g = holGoogle[y]; if (g) for (const [k, nm] of Object.entries(g)) if (!m.has(k)) m.set(k, nm);
  return (holCache[y] = m);
}
const holGoogle = {};
const HOL_CAL = 'https://www.googleapis.com/calendar/v3/calendars/' + encodeURIComponent('ko.south_korea#holiday@group.v.calendar.google.com') + '/events';
async function loadHolidays(y) {
  if (holGoogle[y] !== undefined) return;
  holGoogle[y] = (await idb.get('kv', 'hol-' + y).catch(() => null))?.m || null; delete holCache[y];
  if (!wasConnected() || !tokenOk() || !navigator.onLine) return;
  try {
    const q = new URLSearchParams({singleEvents: 'true', maxResults: '250', timeMin: new Date(y, 0, 1).toISOString(), timeMax: new Date(y + 1, 0, 1).toISOString()});
    const r = await api(HOL_CAL + '?' + q), o = {};
    for (const e of r.items || []) {
      if (!e.start?.date || /기념일|observance/i.test(e.description || '')) continue;   // 공휴일이 아닌 기념일 제외
      for (let d = e.start.date; d < (e.end?.date || addDays(e.start.date, 1)); d = addDays(d, 1)) if (d.startsWith(y + '-')) o[d] = o[d] ? o[d] + ' · ' + e.summary : e.summary;
    }
    holGoogle[y] = o; delete holCache[y]; idb.put('kv', {m: o, at: Date.now()}, 'hol-' + y).catch(() => {});
  } catch {}
}
const holOf = k => krHolidays(+k.slice(0, 4)).get(k) || '';
let yearReq = 0;
async function renderYear() {
  const my = ++yearReq, y = yearV;
  setTitle(y, 'Calendar', `${y} · 대한민국 공휴일`, `${y}년 연간 달력`);
  const paint = async () => {
    const ns = await idb.range('notes', `${y}-01-01`, `${y}-12-31`).catch(() => []);
    if (my !== yearReq || viewMode !== 'year') return;
    const rec = new Set(ns.filter(n => n.i || n.p).map(n => n.d)), hol = krHolidays(y), today = ymd(new Date());
    let h = '';
    for (let mo = 0; mo < 12; mo++) {
      const first = new Date(y, mo, 1), last = new Date(y, mo + 1, 0).getDate();
      h += `<div class="ym"><button class="ymh" data-m="${mo}" aria-label="${mo + 1}월 달력 보기">${mo + 1}<small>월</small><span>${MONTHS_EN[mo]}</span></button><div class="ymg">`
        + (monFirst() ? '월화수목금토일' : '일월화수목금토').split('').map(c => `<b class="${c === '일' ? 'sun' : c === '토' ? 'sat' : ''}">${c}</b>`).join('')
        + '<i></i>'.repeat(dowOff(first));
      for (let dd = 1; dd <= last; dd++) {
        const k = `${y}-${pad(mo + 1)}-${pad(dd)}`, dw = (first.getDay() + dd - 1) % 7, hn = hol.get(k);
        const cls = [hn || dw === 0 ? 'sun' : dw === 6 ? 'sat' : '', hn ? 'hol' : '', k === today ? 'today' : '', rec.has(k) ? 'rec' : ''].filter(Boolean).join(' ');
        h += `<button class="${cls}" data-d="${k}" title="${mo + 1}월 ${dd}일${hn ? ' · ' + esc(hn) : ''}" aria-label="${mo + 1}월 ${dd}일${hn ? ', ' + esc(hn) : ''}${rec.has(k) ? ', 기록 있음' : ''}">${dd}</button>`;
      }
      h += '</div></div>';
    }
    $('yearGrid').innerHTML = h;
    const list = [...hol].filter(([k, nm]) => !/ 연휴$/.test(nm)).sort(([a], [b]) => a.localeCompare(b));
    $('yearLegend').innerHTML = list.length ? list.map(([k, nm]) => { const d = parse(k); return `<span><b>${d.getMonth() + 1}.${d.getDate()}</b> ${DOW[d.getDay()]} · ${esc(nm)}</span>`; }).join('') : '';
    $('yearInfo').textContent = (HOL_LUNAR[y] || holGoogle[y]) ? '빨간 날 = 공휴일 · 점 = 기록 있는 날' : '이 해의 설·추석·부처님오신날은 구글 연결 시 표시됩니다';
    if (!rec.size && document.documentElement.dataset.dv === 'sian') $('yearInfo').textContent = `${y}년은 아직 기록이 없어요 · 날짜를 누르면 그날 데일리가 열려요 · ` + $('yearInfo').textContent;   // v1.85 시안 C2: 기록 없는 해 (펜슬 시안 버전에서만)
  };
  await paint();
  if (holGoogle[y] === undefined) { await loadHolidays(y); if (my === yearReq) paint(); }
}
$('yearGrid').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.d) openNote(b.dataset.d);
  else if (b.dataset.m) { view = new Date(yearV, +b.dataset.m, 1); setView('month'); monthChanged(); }
});

/* ================= 메모 검색 ================= */
let searchTimer = null;
$('openSearch').onclick = () => { $('searchDlg').showModal(); $('q').focus(); runSearch(); };
$('closeSearch').onclick = () => $('searchDlg').close();
$('q').addEventListener('input', () => { clearTimeout(searchTimer); searchTimer = setTimeout(runSearch, 200); });
async function runSearch() {
  const q = $('q').value.trim().toLowerCase(), out = $('sResults');
  const rqs = ls.get('recentQ') || [];
  if (!q) { out.innerHTML = '<li class="empty">글 메모, 로드맵 항목, 불러온 일정 제목에서 찾습니다</li>' + (rqs.length ? `<li class="empty">최근 찾은 말</li><li class="rq">${rqs.map(s => `<button data-rq="${esc(s)}">${esc(s)}</button>`).join('')}</li>` : ''); return; }
  const [r0, r1] = sRange(), inR = d => !r0 || (d >= r0 && d <= r1);   // v1.68 찾을 범위
  const notes = (await idb.all('notes').catch(() => [])).filter(n => (n.t || '').toLowerCase().includes(q) && inR(dateOf(n.d))).sort((a, b) => b.d.localeCompare(a.d)).slice(0, 100);
  const roads = (await roadItems()).filter(it => (it.title + ' ' + (it.note || '')).toLowerCase().includes(q) && (!r0 || !(parse(it.start) > r1 || parse(it.end) < r0)));
  const hit = s => { const i = s.toLowerCase().indexOf(q), a = Math.max(0, i - 24); const part = s.slice(a, i + q.length + 50); const j = part.toLowerCase().indexOf(q);
    return (a ? '…' : '') + esc(part.slice(0, j)) + '<mark>' + esc(part.slice(j, j + q.length)) + '</mark>' + esc(part.slice(j + q.length)); };
  const evHits = []; for (const [d, evs] of Object.entries(byDay)) for (const e of evs) if (e.title.toLowerCase().includes(q) && inR(parse(d))) evHits.push({d, e});
  out.innerHTML = notes.map(n => { const dt = dateOf(n.d); return `<li><button data-d="${n.d}"><b>${kindOf(n.d) === 'day' ? `${dt.getFullYear()}.${dt.getMonth()+1}.${dt.getDate()} (${DOW[dt.getDay()]})` : esc(keyLabel(n.d))}</b><span>${hit(n.t.replace(/\n/g, ' '))}</span></button></li>`; }).join('')
    + roads.map(it => `<li><button data-road="${esc(it.id)}"><b>로드맵 · ${esc(it.start)} ~ ${esc(it.end)}</b><span>${hit(it.title + (it.note ? ' — ' + it.note : ''))}</span></button></li>`).join('')
    + evHits.slice(0, 30).map(({d, e}) => `<li><button data-d="${d}"><b>일정 · ${d}</b><span>${hit(e.title)}</span></button></li>`).join('')
    || `<li class="empty none"><b>'${esc($('q').value.trim())}'을(를) ${SR_NAME[sRangeKey()]}에서 찾지 못했어요</b>${sRangeKey() !== 'all' ? '다른 날에 썼을 수 있어요.<br><button data-sall="1">전체에서 찾기</button>' : '손글씨는 아직 찾지 못해요. 글 메모·로드맵·일정 제목만 찾아요.'}</li>`;
  searchThumbs(out, notes);
}
const SR_NAME = {all: '전체', month: '이번 달', week: '이번 주'};
const sRangeKey = () => ['month', 'week'].includes(ls.get('searchRange')) ? ls.get('searchRange') : 'all';
function sRange() {
  const k = sRangeKey(), t = new Date(); t.setHours(0, 0, 0, 0);
  if (k === 'week') { const a = mondayOf(t), b = new Date(a); b.setDate(a.getDate() + 6); return [a, b]; }
  if (k === 'month') return [new Date(t.getFullYear(), t.getMonth(), 1), new Date(t.getFullYear(), t.getMonth() + 1, 0)];
  return [null, null];
}
const sRangeUI = () => $('sRangeSeg')?.querySelectorAll('[data-sr]').forEach(b => b.classList.toggle('on', b.dataset.sr === sRangeKey()));
$('sRangeSeg')?.addEventListener('click', e => { const b = e.target.closest('[data-sr]'); if (!b) return; ls.set('searchRange', b.dataset.sr); sRangeUI(); runSearch(); });
sRangeUI();
$('sResults').addEventListener('click', async e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.sall) { ls.set('searchRange', 'all'); sRangeUI(); runSearch(); return; }
  if (b.dataset.rq != null) { $('q').value = b.dataset.rq; runSearch(); return; }
  { const qv = $('q').value.trim(); if (qv) ls.set('recentQ', [qv, ...(ls.get('recentQ') || []).filter(x => x !== qv)].slice(0, 5)); }   // v1.68 최근 찾은 말 5개
  $('searchDlg').close();
  if (b.dataset.d) openNote(b.dataset.d);
  else if (b.dataset.road) { if (cur) await closeNote(); const it = (await roadItems()).find(x => x.id === b.dataset.road); if (it) { roadYear = +it.start.slice(0, 4); setView('road'); editRoad(it); } }
});

/* ================= 로드맵 ================= */
const ROAD_COLORS = {'#2347d6': '파랑', '#1f8a4c': '초록', '#d63a3a': '빨강', '#e08a00': '주황', '#7a3cd6': '보라', '#5b6470': '회색'};
/* ================= 반복 할 일 (매일 · 요일 · 매월 며칠) ==========   규칙은 kv 'routines'에 따로 저장(구글드라이브 routines.json으로 동기화). 데일리를 처음 열 때(오늘·이후 날짜) 맞는 규칙을
   할 일 빈 줄(손글씨·체크·다른 반복 없음)에 넣고 ws에는 줄 번호 → 규칙 번호(r줄 = id)만 남김. 한 날짜에 한 번만(ra=1) */
let rtCache = null;
async function rtData() { if (!rtCache) rtCache = (await idb.get('kv', 'routines').catch(() => null)) || {items: [], u: 0}; return rtCache; }
const rtById = id => (rtCache?.items || []).find(r => r.id === id);
function rtMatch(r, d) {
  if (r.start && ymd(d) < r.start) return false;
  if (r.freq === 'daily') return true;
  if (r.freq === 'weekly') return (r.days || []).includes(d.getDay());
  const last = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate(), dd = d.getDate();
  return (r.mdays || []).some(m => m === dd || (m > last && dd === last));   // 31일처럼 없는 날은 그 달 마지막 날에
}
async function applyRoutines(d, force) {
  const data = await rtData(); if (!data.items.length) return false;
  const dt = parse(d), today = new Date(); today.setHours(0, 0, 0, 0);
  if (dt < today) return false;                                         // 지난 날은 채우지 않음
  const pi = papers.findIndex(p => ptype(p) === 'daily'); if (pi < 0) return false;
  if (wstate[pi]?.ra && !force) return false;
  const w = wstate[pi] = {...(wstate[pi] || {})};
  let added = false;
  for (const r of data.items.filter(r => rtMatch(r, dt))) {
    if (Object.keys(w).some(k => /^r\d$/.test(k) && w[k] === r.id)) continue;   // 이미 들어 있음
    let n = -1; for (let q = 0; q < 9; q++) if (!w['c' + q] && !w['r' + q] && !w['kt' + q] && !rowStrokes(pages[pi] || [], q).length) { n = q; break; }
    if (n < 0) break;
    w['r' + n] = r.id; added = true;
  }
  if (added) w.ra = 1;   // 실제로 넣은 날만 표시 (그냥 열어 본 날에 빈 노트가 생기지 않게)
  return added;
}
async function rtSave(items) { rtCache = {items, u: Date.now(), synced: false}; await idb.put('kv', rtCache, 'routines'); syncSoon(1500); }
async function syncRoutines(remote) {
  const r = remote.get('routines.json'), l = await rtData();
  if (l.u && !l.synced && (!r || l.u >= r.u)) {
    const id = await uploadJson('routines.json', {items: l.items, u: l.u}, l.u, r?.id);
    if (rtCache.u === l.u) { rtCache = {...rtCache, synced: true, fid: id}; await idb.put('kv', rtCache, 'routines'); }
  } else if (r && r.u > (l.u || 0)) {
    const c = await api(`${DRIVE}/${r.id}?alt=media`), data = typeof c === 'string' ? JSON.parse(c) : c;
    if ((rtCache?.u || 0) < r.u) { rtCache = {items: Array.isArray(data.items) ? data.items.filter(x => Number.isInteger(x.id) && x.id >= 1 && x.id <= 99 && typeof x.title === 'string') : [], u: r.u, synced: true, fid: r.id}; await idb.put('kv', rtCache, 'routines'); }
  }
}
const RT_FREQ = {daily: '매일', weekly: '요일', monthly: '매월'};
let rtFreq = 'daily';
const rtDesc = r => r.freq === 'daily' ? '매일' : r.freq === 'weekly' ? '매주 ' + [1, 2, 3, 4, 5, 6, 0].filter(x => r.days.includes(x)).map(x => DOW[x]).join('·') : '매월 ' + r.mdays.join('·') + '일';
async function renderRoutines() {
  const data = await rtData();
  $('rtList').innerHTML = data.items.length ? data.items.map(r => `<li><span>${esc(r.title)}</span><em>${rtDesc(r)}</em><button data-del="${r.id}" aria-label="${esc(r.title)} 삭제">×</button></li>`).join('') : (document.documentElement.dataset.dv === 'sian' ? '<li class="rtEmpty"><b>아직 반복 할 일이 없어요</b><small>매일·요일·매월 정해 두면 데일리를 열 때 저절로 들어가요 · 예시를 누르면 아래 칸에 채워져요</small><span>' + ['물 2L 마시기', '운동 30분', '일기 쓰기', '영양제 먹기'].map(x => `<button type="button" data-ex="${x}">${x}</button>`).join('') + '</span></li>' : '<li><em>아직 없습니다</em></li>');
  document.querySelectorAll('#rtFreq button').forEach(b => b.classList.toggle('on', b.dataset.f === rtFreq));
  $('rtDays').hidden = rtFreq !== 'weekly'; $('rtMdays').hidden = rtFreq !== 'monthly';
}
$('rtFreq').addEventListener('click', e => { const b = e.target.closest('button[data-f]'); if (!b) return; rtFreq = b.dataset.f; renderRoutines(); });
$('rtDays').addEventListener('click', e => { const b = e.target.closest('button[data-d]'); if (b) b.classList.toggle('on'); });
$('rtList').addEventListener('click', async e => {
  const b = e.target.closest('button[data-del]'); if (!b) return;
  const data = await rtData(); await rtSave(data.items.filter(r => r.id !== +b.dataset.del)); renderRoutines(); $('rtMsg').textContent = '삭제했습니다 (이미 채워진 날에서는 글자가 사라집니다)';
  if (cur) papers.forEach((p, i) => { if (ptype(p) === 'daily') redrawPage(i); });
});
$('rtAdd').onclick = async () => {
  const title = $('rtTitle').value.trim(), msg = t => { $('rtMsg').textContent = t; };
  if (!title) return msg('할 일 이름을 써 주세요');
  const days = [...document.querySelectorAll('#rtDays button.on')].map(b => +b.dataset.d);
  const mdays = [...new Set(($('rtMdays').value.match(/\d+/g) || []).map(Number).filter(x => x >= 1 && x <= 31))].sort((a, b) => a - b);
  if (rtFreq === 'weekly' && !days.length) return msg('요일을 하나 이상 골라 주세요');
  if (rtFreq === 'monthly' && !mdays.length) return msg('날짜를 1~31 사이로 써 주세요');
  const data = await rtData(), used = new Set(data.items.map(r => r.id)); let id = 1; while (used.has(id) && id < 100) id++;
  if (id > 99) return msg('반복 할 일은 99개까지입니다');
  const r = {id, title, freq: rtFreq, days, mdays, start: ymd(new Date())};
  await rtSave([...data.items, r]);
  $('rtTitle').value = ''; document.querySelectorAll('#rtDays button.on').forEach(b => b.classList.remove('on')); $('rtMdays').value = '';
  renderRoutines(); msg(`'${title}' 추가 · ${rtDesc(r)}`);
  if (cur && kindOf(cur) === 'day' && ready && await applyRoutines(cur, true)) { papers.forEach((p, i) => { if (ptype(p) === 'daily') redrawPage(i); }); changed(); }   // 열린 오늘 데일리에도 바로
};
/* ================= 마인드맵 연동 ==========   - 마인드맵이 드라이브 앱 폴더에 쓴 link-dates.json(날짜 단 주제 목록)을 읽어 달력·그날 일정·로드맵에 표시 (읽기만)
   - 다이어리는 구글캘린더 일정(오늘 -7일 ~ +62일)을 link-events.json 에 써 둠 → 마인드맵 '다이어리 일정 불러오기'가 읽음
     (마인드맵은 캘린더 권한이 없으므로 다이어리를 거쳐서 봄) */
const MM_URL = location.hostname.endsWith('github.io') ? '/mindmap/' : 'http://localhost:8766/';
const LINK_DATES = 'link-dates.json', LINK_EVENTS = 'link-events.json';
var linkCache = null;   // var·함수 선언: 이 줄보다 먼저 실행되는 달력 그리기에서도 부를 수 있게
async function linkData() { if (!linkCache) linkCache = (await idb.get('kv', 'linkDates').catch(() => null)) || {items: [], u: 0}; return linkCache; }
function linkItems() { return (linkCache?.items || []).filter(x => x && typeof x.path === 'string' && typeof x.map === 'string'); }
function linkOn(k) { return linkItems().filter(x => x.s === k || x.e === k); }
function openMindmap(map, node) { window.open(MM_URL + (node ? '?n=' + encodeURIComponent(node) : '') + '#m-' + encodeURIComponent(map), '_blank', 'noopener'); }
var LINK_AHEAD = 3;   // [아이디어 1] 그날부터 며칠 뒤 마감까지 미리 보여 줄지
function linkDayHtml(k) {
  if (!k || kindOf(k) !== 'day') return '';
  const today = ymd(new Date()), rows = [], ahead = addDays(k, LINK_AHEAD || 3), md2 = s => (+s.slice(5, 7)) + '/' + (+s.slice(8));
  for (const x of linkItems()) {
    if (x.e === k) rows.push([0, '⚑ 오늘 마감', x, 'due']);
    else if (x.s === k) rows.push([1, x.t ? '▷ ' + x.t : '▷ 예정', x, 'plan']);
    else if (k === today && x.e && x.e < k && !x.done) rows.push([-1, '지난 마감 ' + md2(x.e), x, 'late']);
    if (x.e && x.e > k && x.e <= ahead && !x.done) rows.push([2, `D-${Math.round((parse(x.e) - parse(k)) / 864e5)} ⚑ ${md2(x.e)}`, x, 'soon']);
  }
  rows.sort((a, b) => a[0] - b[0] || (a[2].e || a[2].s || '').localeCompare(b[2].e || b[2].s || ''));
  return rows.map(([, lab, x, c]) => `<li class="lkrow ${c}${x.done ? ' done' : ''}"><span class="t">${esc(lab)}</span><button class="s lkgo" data-map="${esc(x.map)}" data-node="${esc(x.node || '')}" title="마인드맵에서 열기">${x.done ? '✓ ' : ''}${esc(x.path)}</button></li>`).join('');
}
// [아이디어 2] 데일리 타임 트래커에 그릴 마인드맵 주제 띠: 그날 예정이고 시각(t)이 있는 주제, 길이 1시간
function linkBands(d) {
  return linkItems().filter(x => x.s === d && /^\d{2}:\d{2}$/.test(x.t || '')).map(x => {
    const sm = +x.t.slice(0, 2) * 60 + +x.t.slice(3);
    return {mm: true, title: '◆ ' + x.path.split(' › ').pop(), time: x.t + ' · 마인드맵', sm, em: sm + 60};
  });
}
$('dayEv').addEventListener('click', e => { const b = e.target.closest('.lkgo'); if (b) { e.stopPropagation(); openMindmap(b.dataset.map, b.dataset.node); } }, true);
// 로드맵: 마인드맵의 '중심 주제 › 첫 단계 가지'마다 막대 하나 (기간 = 그 가지 아래 날짜들의 처음~끝, 진행률 = 완료 비율)
function linkRoadItems() {
  const g = new Map();
  for (const x of linkItems()) {
    const segs = x.path.split(' › '), key = x.map + '|' + (segs[1] || segs[0]);
    const a = x.s || x.e, b = x.e || x.s; if (!a) continue;
    const o = g.get(key) || {id: 'lk:' + key, map: x.map, title: segs.slice(0, 2).join(' › '), start: a, end: b, color: '#7048e8', n: 0, done: 0, note: ''};
    if (a < o.start) o.start = a; if (b > o.end) o.end = b; o.n++; if (x.done) o.done++;
    g.set(key, o);
  }
  return [...g.values()].map(o => ({...o, prog: Math.round(o.done / o.n * 100)}));
}
async function syncLinks(remote) {
  const r = remote.get(LINK_DATES), l = await linkData();
  if (r && r.u > (l.u || 0)) {
    const c = await api(`${DRIVE}/${r.id}?alt=media`), data = typeof c === 'string' ? JSON.parse(c) : c;
    linkCache = {items: Array.isArray(data.items) ? data.items : [], u: r.u};
    await idb.put('kv', linkCache, 'linkDates');
    renderCal(); if (cur) { renderDayEv(); redrawEvBands(); } if (viewMode === 'road' && !cur) renderRoad();
  }
  if (Date.now() - (ls.get('linkEvAt') || 0) > 30 * 60000) await pushLinkEvents(remote.get(LINK_EVENTS));
}
async function pushLinkEvents(r) {
  const a = new Date(); a.setHours(0, 0, 0, 0); a.setDate(a.getDate() - 7);
  const b = new Date(a); b.setDate(b.getDate() + 69);
  let all = [], pt = '';
  do {
    const q = new URLSearchParams({singleEvents: 'true', orderBy: 'startTime', maxResults: '250', timeMin: a.toISOString(), timeMax: b.toISOString(), ...(pt ? {pageToken: pt} : {})});
    const x = await api(CAL + '?' + q); all = all.concat(x.items || []); pt = x.nextPageToken || '';
  } while (pt);
  const evs = all.filter(e => e.status !== 'cancelled' && !e.extendedProperties?.private?.[AUTO_KEY]).map(e => {
    const s = e.start || {}, en = e.end || {}, t = e.summary || '(제목 없음)', link = e.htmlLink || '';
    if (s.date) { const last = en.date ? addDays(en.date, -1) : s.date; return {id: e.id, t, s: s.date, e: last > s.date ? last : '', tm: '', link}; }
    const st = new Date(s.dateTime); return {id: e.id, t, s: ymd(st), e: '', tm: `${pad(st.getHours())}:${pad(st.getMinutes())}`, link};
  });
  const u = Date.now();
  await uploadJson(LINK_EVENTS, {v: 1, u, from: ymd(a), to: ymd(b), events: evs}, u, r?.id);
  ls.set('linkEvAt', u);
}
linkData().then(() => { renderCal(); if (cur) renderDayEv(); });

let roadCache = null;
async function roadData() { if (!roadCache) roadCache = (await idb.get('kv', 'roadmap').catch(() => null)) || {items: [], u: 0}; return roadCache; }
async function roadItems() { return (await roadData()).items || []; }
async function saveRoad(items) {
  roadCache = {items, u: Date.now(), synced: false, fid: roadCache?.fid};
  await idb.put('kv', roadCache, 'roadmap'); syncSoon(1500);
}
async function renderRoad() {
  
  const y0 = new Date(roadYear, 0, 1), y1 = new Date(roadYear + 1, 0, 1), span = y1 - y0;
  const pos = s => Math.min(1, Math.max(0, (parse(s) - y0) / span));
  await linkData();
  const items = (await roadItems()).concat(linkRoadItems()).filter(it => it.start < `${roadYear + 1}-01-01` && it.end >= `${roadYear}-01-01`).sort((a, b) => a.start.localeCompare(b.start));
  if (viewMode !== 'road') return;   // 기다리는 사이 다른 보기로 바뀌었으면 제목을 덮어쓰지 않음
  const t = new Date(), thisYear = t.getFullYear() === roadYear, tp = thisYear ? (t - y0) / span : -1;
  const done = items.filter(it => +it.prog >= 100).length;
  setTitle(roadYear, 'Roadmap', items.length ? `항목 ${items.length}개 · 완료 ${done}개` : '한 해의 목표와 프로젝트', `${roadYear}년 로드맵`);
  const md = s => `${+s.slice(5, 7)}.${+s.slice(8, 10)}`;
  const quarters = [1, 2, 3, 4].map(q => `<span>Q${q}</span>`).join('');
  const months = Array.from({length: 12}, (_, i) => `<span${thisYear && i === t.getMonth() ? ' class="on"' : ''}>${MONTHS_EN[i].slice(0, 3)}</span>`).join('');
  $('roadGrid').innerHTML = `<div class="rtitles"><div class="rh"><span>항목</span></div>${items.map(it => `<button class="rt${it.map ? ' lk' : ''}" data-id="${esc(it.id)}"${it.map ? ` data-map="${esc(it.map)}" title="마인드맵에서 온 항목 (누르면 마인드맵 열기)"` : ''} style="--c:${esc(it.color)}"><i></i><span><b>${it.map ? '🧠 ' : ''}${esc(it.title)}</b><small>${it.start === it.end ? '◆ ' + md(it.start) : md(it.start) + ' – ' + md(it.end)}</small></span></button>`).join('')}</div>
    <div class="rtracks">${thisYear ? `<div class="rcur" style="left:${(t.getMonth() / 12 * 100).toFixed(3)}%"></div>` : ''}<div class="rh"><div class="rq">${quarters}</div><div class="rmonths">${months}</div></div>
    ${items.map(it => { const a = pos(it.start), b = Math.max(pos(addDays(it.end, 1)), a + 0.004), ms = it.start === it.end, p = Math.min(100, +it.prog || 0);
      return `<div class="rtrack"><button class="rbar${ms ? ' ms' : ''}${p >= 100 ? ' done' : ''}${it.map ? ' lk' : ''}" data-id="${esc(it.id)}"${it.map ? ` data-map="${esc(it.map)}"` : ''} style="left:${(a * 100).toFixed(2)}%;width:${((b - a) * 100).toFixed(2)}%;--c:${esc(it.color)}" title="${esc(it.title)} ${esc(it.start)} ~ ${esc(it.end)} · ${p}%" aria-label="${esc(it.title)} ${p}%"><i style="width:${p}%"></i><span>${ms ? '' : (b - a > 0.09 ? esc(it.title) + ' · ' : '') + p + '%'}</span></button></div>`; }).join('')}
    ${tp >= 0 ? `<div class="rtoday" style="left:${(tp * 100).toFixed(2)}%"><b>오늘</b></div>` : ''}</div>`;
  $('roadEmpty').hidden = items.length > 0;
}
$('roadGrid').addEventListener('click', async e => { const b = e.target.closest('[data-id]'); if (!b) return; if (b.dataset.map) { openMindmap(b.dataset.map); return; } const it = (await roadItems()).find(x => x.id === b.dataset.id); if (it) editRoad(it); });
$('roadAdd').onclick = () => { const t = ymd(new Date()); editRoad(null, roadYear === new Date().getFullYear() ? t : `${roadYear}-01-01`); };
let roadEditing = null;
function editRoad(it, start) {
  roadEditing = it;
  $('rdTitle').textContent = it ? '로드맵 항목 고치기' : '로드맵 항목 추가';
  $('rTitle').value = it?.title || ''; $('rStart').value = it?.start || start; $('rEnd').value = it?.end || addDays(start, 30);
  $('rColor').innerHTML = Object.entries(ROAD_COLORS).map(([v, l]) => `<option value="${v}"${v === (it?.color || '#2347d6') ? ' selected' : ''}>${l}</option>`).join('');
  $('rProg').value = it?.prog || 0; $('rProgV').textContent = (it?.prog || 0) + '%'; $('rNote').value = it?.note || '';
  $('rDel').hidden = !it; $('rMsg').textContent = '';
  $('roadDlg').showModal();
}
$('rProg').oninput = e => { $('rProgV').textContent = e.target.value + '%'; };
$('rCancel').onclick = () => $('roadDlg').close();
$('rSave').onclick = async () => {
  const title = $('rTitle').value.trim(), s = $('rStart').value, en = $('rEnd').value;
  if (!title) { $('rMsg').textContent = '제목을 적어 주세요'; return; }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s) || !/^\d{4}-\d{2}-\d{2}$/.test(en)) { $('rMsg').textContent = '시작일과 종료일을 골라 주세요'; return; }
  if (en < s) { $('rMsg').textContent = '종료일이 시작일보다 빠릅니다'; return; }
  const items = (await roadItems()).slice(), rec = {id: roadEditing?.id || Date.now().toString(36) + Math.random().toString(36).slice(2, 6), title, start: s, end: en, color: $('rColor').value, prog: +$('rProg').value, note: $('rNote').value.trim()};
  const i = items.findIndex(x => x.id === rec.id); if (i >= 0) items[i] = rec; else items.push(rec);
  await saveRoad(items); $('roadDlg').close(); renderRoad();
};
$('rDel').onclick = async () => {
  const b = $('rDel');
  if (!b.dataset.armed) { b.dataset.armed = '1'; b.textContent = '정말 삭제할까요?'; setTimeout(() => { delete b.dataset.armed; b.textContent = '삭제'; }, 3000); return; }
  delete b.dataset.armed; b.textContent = '삭제';
  await saveRoad((await roadItems()).filter(x => x.id !== roadEditing?.id)); $('roadDlg').close(); renderRoad();
};
async function syncRoad(remote) {
  const r = remote.get('roadmap.json'), l = await roadData();
  if (l.u && !l.synced && (!r || l.u >= r.u)) {
    const id = await uploadJson('roadmap.json', {items: l.items, u: l.u}, l.u, r?.id);
    if (roadCache.u === l.u) { roadCache = {...roadCache, synced: true, fid: id}; await idb.put('kv', roadCache, 'roadmap'); }
  } else if (r && r.u > (l.u || 0)) {
    const c = await api(`${DRIVE}/${r.id}?alt=media`), data = typeof c === 'string' ? JSON.parse(c) : c;
    if ((roadCache?.u || 0) < r.u) { roadCache = {items: Array.isArray(data.items) ? data.items : [], u: r.u, synced: true, fid: r.id}; await idb.put('kv', roadCache, 'roadmap'); if (viewMode === 'road' && !cur) renderRoad(); }
  }
}
async function uploadJson(name, obj, u, fid) {
  const b = 'diary' + Math.random().toString(36).slice(2);
  const meta = fid ? {appProperties: {u: String(u)}} : {name, parents: ['appDataFolder'], appProperties: {u: String(u)}};
  const body = `--${b}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${JSON.stringify(meta)}\r\n--${b}\r\nContent-Type: application/json\r\n\r\n${JSON.stringify(obj)}\r\n--${b}--`;
  return (await api(fid ? `${UP}/${fid}?uploadType=multipart&fields=id` : `${UP}?uploadType=multipart&fields=id`, {method: fid ? 'PATCH' : 'POST', headers: {'Content-Type': 'multipart/related; boundary=' + b}, body})).id;
}

/* ================= 필기 설정 ================= */
// smooth: 떨림 보정 0~3 · corner: 모서리 살리기 · press: 압력 감도(둔하게/보통/민감하게) · taper: 획 끝 가늘게 · minW: 최소 굵기 배율
const INK_DEF = {smooth: 1, corner: true, press: 'normal', taper: false, minW: 1, shape: true, scribble: true, fingerTap: true};
let ink = {...INK_DEF, ...(ls.get('ink') || {})};
const PRESS_G = {soft: 0.6, normal: 1, strong: 1.7};
function inkUI() {
  $('inkSmooth').value = ink.smooth; $('inkSmoothV').textContent = ['끄기', '약하게', '보통', '강하게'][ink.smooth];
  $('inkCorner').checked = ink.corner; $('inkTaper').checked = ink.taper; $('inkShape').checked = ink.shape; $('inkScribble').checked = ink.scribble; $('inkFinger').checked = ink.fingerTap;
  document.querySelectorAll('#inkPress button').forEach(b => b.classList.toggle('on', b.dataset.p === ink.press));
  $('inkMin').value = ink.minW; $('inkMinV').textContent = ink.minW.toFixed(1) + '배';
}
function inkChanged() { ls.set('ink', ink); inkUI(); feelUI(); drawTestPad(); if (cur) sizeSheets(); }
$('inkSet').onclick = () => { $('settings').close(); inkUI(); $('inkDlg').showModal(); requestAnimationFrame(sizeTestPad); };
$('inkClose').onclick = () => $('inkDlg').close();
$('inkReset').onclick = () => { ink = {...INK_DEF}; inkChanged(); };
$('inkSmooth').oninput = e => { ink.smooth = +e.target.value; inkChanged(); };
$('inkMin').oninput = e => { ink.minW = +e.target.value; inkChanged(); };
$('inkCorner').onchange = e => { ink.corner = e.target.checked; inkChanged(); };
$('inkTaper').onchange = e => { ink.taper = e.target.checked; inkChanged(); };
$('inkShape').onchange = e => { ink.shape = e.target.checked; inkChanged(); };
$('inkScribble').onchange = e => { ink.scribble = e.target.checked; inkChanged(); };
$('inkFinger').onchange = e => { ink.fingerTap = e.target.checked; inkChanged(); };
$('gTipsChk').checked = ls.get('gTips') !== 0;
$('gTipsChk').onchange = e => { ls.set('gTips', e.target.checked ? 1 : 0); if (!e.target.checked) $('gTip').hidden = true; };
$('inkPress').addEventListener('click', e => { const b = e.target.closest('button[data-p]'); if (!b) return; ink.press = b.dataset.p; inkChanged(); });

// 시험 패드: 설정을 바꾸면 여기 쓴 글씨가 바로 다시 그려짐
const tp = $('testPad'); let tpStrokes = [], tpLive = null, tpK = 1, tpLast = 0;
function sizeTestPad() { const w = tp.clientWidth; if (!w) return; const dp = Math.min(window.devicePixelRatio || 1, 2); tp.width = w * dp; tp.height = tp.clientHeight * dp; tpK = (w / 500) * dp; drawTestPad(); }
function drawTestPad() {
  const ctx = tp.getContext('2d'); if (!tp.width) return;
  const look = paperLook('lined'); ctx.fillStyle = look.bg; ctx.fillRect(0, 0, tp.width, tp.height);
  ctx.strokeStyle = look.rule; ctx.lineWidth = 1; for (let y = 44; y * tpK < tp.height; y += 44) { ctx.beginPath(); ctx.moveTo(0, y * tpK); ctx.lineTo(tp.width, y * tpK); ctx.stroke(); }
  const f = c => colorCss(c, look);
  if (tpCmp) { drawPressCmp(ctx, look, f); return; }
  for (const s of tpStrokes) drawStroke(ctx, s, tpK, f);
  if (Array.isArray(tpLive)) drawStroke(ctx, tpLive, tpK, f);
}
/* v1.80 시안 D16: 세기별 같은 획 비교 — 지금 펜으로 살짝→세게 누른 같은 물결 획을 [끔][둔하게][보통][민감하게]로 나란히 (저장 안 됨) */
let tpCmp = false;
function drawPressCmp(ctx, look, f) {
  const H = tp.height / tpK, rows = [['off', '끔'], ['soft', '둔하게'], ['normal', '보통'], ['strong', '민감하게']], rh = H / rows.length, keep = ink.press;
  ctx.font = `${12 * tpK}px system-ui, sans-serif`; ctx.textBaseline = 'middle';
  rows.forEach(([m, label], i) => {
    const cy = rh * i + rh / 2, st = [pen.c, pen.t * 16 + pen.z[zIdx(pen.t)]];
    for (let j = 0; j <= 60; j++) { const x = 110 + j * 6.2, y = cy + Math.sin(j / 60 * Math.PI * 3) * Math.min(14, rh * 0.28); st.push(r1(x), r1(y), Math.round(8 + 92 * j / 60)); }
    ink.press = m;
    try { drawStroke(ctx, st, tpK, f); } finally { ink.press = keep; }
    ctx.fillStyle = m === keep ? colorCss(pen.c, look) : look.rule === 'transparent' ? '#888' : '#8a8580';
    ctx.fillText((m === keep ? '● ' : '') + label, 14 * tpK, cy * tpK);
    if (i) { ctx.strokeStyle = look.rule; ctx.beginPath(); ctx.moveTo(0, rh * i * tpK); ctx.lineTo(tp.width, rh * i * tpK); ctx.stroke(); }
  });
  ctx.fillStyle = '#8a8580'; ctx.textAlign = 'right'; ctx.fillText('살짝 → 세게', tp.width - 10 * tpK, 10 * tpK); ctx.textAlign = 'left';
}
const tpPt = e => { const r = tp.getBoundingClientRect(), dp = tp.width / r.width; return [r1((e.clientX - r.left) * dp / tpK), r1((e.clientY - r.top) * dp / tpK), pressOf(e)]; };
tp.addEventListener('pointerdown', e => { if (e.pointerType === 'touch') return; e.preventDefault(); try { tp.setPointerCapture(e.pointerId); } catch {} tpLast = e.timeStamp; tpLive = [pen.c, pen.t * 16 + pen.z[zIdx(pen.t)], ...tpPt(e)]; drawTestPad(); });
tp.addEventListener('pointermove', e => {
  if (!tpLive) return; e.preventDefault();
  const list = e.getCoalescedEvents?.() || [];
  for (const ce of (list.length ? list : [e])) { if (ce.timeStamp <= tpLast) continue; tpLast = ce.timeStamp; tpLive.push(...tpPt(ce)); }
  drawTestPad();
});
const tpEnd = () => { if (tpLive) { tpStrokes.push(tpLive); tpLive = null; drawTestPad(); } };
tp.addEventListener('pointerup', tpEnd); tp.addEventListener('pointercancel', tpEnd);
tp.addEventListener('touchstart', e => { if ([...e.touches].some(t => t.touchType === 'stylus')) e.preventDefault(); }, {passive: false});
$('tpClear').onclick = () => { tpStrokes = []; drawTestPad(); };
$('tpCmp').onclick = e => { tpCmp = !tpCmp; e.currentTarget.classList.toggle('on', tpCmp); e.currentTarget.textContent = tpCmp ? '내 글씨 보기' : '세기 비교'; drawTestPad(); };
tp.addEventListener('pointerdown', () => { if (tpCmp) $('tpCmp').click(); }, true);

/* ================= 떠 있는 필기 도구 상자 (가로 2줄 / 세로 1열 · 끌어 옮기기 · 크기 · 접기) ================= */
const pal = $('palette');
/* v1.35 보이는 화면 높이 (키보드·주소 막대를 뺀 실제 높이). 100vh 대신 씀 */
const viewH = () => Math.round(window.visualViewport?.height || window.innerHeight);
let palSt = {x: null, y: null, o: 'h', s: 1, f: false, ...(ls.get('palette') || {d: 'top'})}; // v1.30 처음 쓰면 위에 붙임 (아래는 펜슬 손에 가림 — 아래 가운데는 고를 수 있는 자리로만)
let flyPanel = null;
const DOCKS = ['top', 'left', 'right', 'bottom'], padEl = pal.parentElement;
const palDock = () => DOCKS.includes(palSt.d) ? palSt.d : null;
const palO = () => palDock() === 'top' || palDock() === 'bottom' ? 'h' : palDock() ? 'v' : palSt.o;   // 위에 붙이면 가로, 옆에 붙이면 세로
function palApply() {
  const d = palDock(), o = palO();
  pal.classList.toggle('h', o === 'h'); pal.classList.toggle('v', o === 'v'); pal.classList.toggle('folded', !!palSt.f);
  pal.classList.toggle('dbot', d === 'bottom'); $('note').classList.toggle('pal-bot', d === 'bottom');
  pal.classList.toggle('dtop', d === 'top'); padEl.classList.toggle('dock-left', d === 'left'); padEl.classList.toggle('dock-right', d === 'right');
  palTopSpace();
  $('pDock').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.d === (d || 'float')));
  $('pOrient').hidden = !!d;
  pal.style.setProperty('--ps', palSt.s);
  $('pOrient').textContent = palSt.o === 'h' ? '세로로 놓기' : '가로로 놓기';
  $('pFold').textContent = palSt.f ? '펼치기' : '접기';
  $('pScaleV').textContent = Math.round(palSt.s * 100) + '%';
  palPlace(); flyPlace();
}
/* 가로 도구 상자를 한 줄로: 실제로 그려진 한 줄 폭을 재서 넘치면 그만큼만 작게 (사파리는 크롬보다 넓게 그림).
   70% 아래로 줄여야 하면(폰) 줄바꿈. 돌려주는 값 = 실제 배율 */
function palFit(avail) {
  pal.classList.add('nowrap'); const w0 = pal.style.width; pal.style.width = 'max-content'; pal.style.maxWidth = 'none';
  const natural = pal.offsetWidth; pal.style.width = w0; pal.style.maxWidth = '';
  const s = Math.min(palSt.s, avail / natural);
  if (!natural || s < 0.7) { pal.classList.remove('nowrap'); pal.style.setProperty('--ps', palSt.s); return palSt.s; }
  pal.style.setProperty('--ps', s); return s;
}
function palPlace() {
  if ($('note').hidden) return;
  if (palO() !== 'h') { pal.classList.remove('nowrap'); pal.style.setProperty('--ps', palSt.s); }
  if (palDock() === 'top') {                                // 위: 달력 메뉴 줄 바로 아래, 스크롤하면 화면 맨 위에 붙어 따라옴 (폭은 노트 화면 전체)
    const n = $('note').getBoundingClientRect(), nav = $('pnav').getBoundingClientRect();
    const s = palFit(n.width);
    pal.style.left = n.left + 'px'; pal.style.width = n.width / s + 'px';
    pal.style.top = Math.max(0, Math.round(nav.bottom + 4)) + 'px'; return;
  }
  pal.style.width = '';
  if (palDock() === 'bottom') {                             // 아래 가운데 알약: 화면 폭에 맞춰 한 줄, 홈 막대(안전 영역) 위
    palFit(Math.min(window.innerWidth - 32, 980));
    pal.style.left = Math.round((window.innerWidth - pal.offsetWidth) / 2) + 'px'; pal.style.top = ''; return;   // 배율은 가운데·아래 기준(CSS)이라 원래 폭으로 가운데 맞춤, 세로 자리는 CSS(bottom + 안전 영역)   // 세로 자리는 CSS(bottom + 안전 영역)
  }
  if (palO() === 'h') palFit(window.innerWidth - 8);
  if (palDock()) { pal.style.left = pal.style.top = ''; return; }   // 옆에 붙어 있으면 자리는 CSS가 정함
  const r = pal.getBoundingClientRect(); if (!r.width) return;
  if (palSt.x == null) {                                    // 처음: 오른쪽 끝, 상단 메뉴 바로 아래
    const nav = $('pnav')?.getBoundingClientRect();
    palSt.y = Math.round(nav && nav.height ? nav.bottom + 8 : 70); palSt.r = true;
  }
  if (palSt.r || palSt.x == null) palSt.x = window.innerWidth - r.width - 16;   // 오른쪽에 붙여 두었으면 창 크기가 바뀌어도 계속 오른쪽에
  palSt.x = Math.round(Math.min(Math.max(4, palSt.x), Math.max(4, window.innerWidth - r.width - 4)));
  palSt.y = Math.round(Math.min(Math.max(4, palSt.y), Math.max(4, viewH() - r.height - 4)));
  pal.style.left = palSt.x + 'px'; pal.style.top = palSt.y + 'px';
}
const palSave = () => ls.set('palette', palSt);
/* 위에 붙인 막대 높이만큼 메뉴 아래 내용을 내림 (막대 높이가 바뀌면 따라서) */
function palTopSpace() { $('note').querySelector(':scope > .note').style.marginTop = palDock() === 'top' ? Math.ceil(pal.getBoundingClientRect().height) + 8 + 'px' : ''; }
new ResizeObserver(() => palTopSpace()).observe(pal);
window.addEventListener('scroll', () => { if (palDock() === 'top') palPlace(); }, {passive: true});
/* 작은 팝업: 색(세로일 때) · 도장 · 도구 상자 설정 */
function flyOpen(name) {
  flyPanel = name;
  if (name === 'colors') { $('flyColors').appendChild($('swatches')); pageColorsRender(); }
  $('flyColors').hidden = name !== 'colors'; $('stampBar').hidden = name !== 'stamp'; $('pMenuPanel').hidden = name !== 'menu';
  $('pFly').hidden = false; $('pMenu').classList.toggle('on', name === 'menu');
  flyPlace();
}
function flyClose() {
  if ($('flyColors').contains($('swatches'))) $('colorsHome').appendChild($('swatches'));
  flyPanel = null; $('pFly').hidden = true; $('pMenu').classList.remove('on');
}
function flyPlace() {
  const f = $('pFly'); if (f.hidden) return;
  const r = pal.getBoundingClientRect(), s = palSt.s;
  f.style.left = f.style.right = f.style.top = f.style.bottom = '';
  if (palO() === 'v') {                                     // 기둥 옆으로 (화면 오른쪽 절반이면 왼쪽에)
    if (r.left + r.width / 2 > window.innerWidth / 2) f.style.right = 'calc(100% + 6px)'; else f.style.left = 'calc(100% + 6px)';
    f.style.top = '0';
  } else {                                                  // 막대 아래로 (화면 아래쪽이면 위로)
    if (r.bottom + 220 * s > viewH()) f.style.bottom = 'calc(100% + 6px)'; else f.style.top = 'calc(100% + 6px)';
    const btn = $({colors: 'colorBtn', stamp: 'stampBtn', menu: 'pMenu'}[flyPanel]);   // 누른 버튼 바로 아래 (한 줄이라 막대가 길어서)
    f.style.left = Math.max(0, Math.min(btn.offsetLeft + btn.offsetWidth / 2 - f.offsetWidth / 2, pal.clientWidth - f.offsetWidth)) + 'px';
  }
}
$('colorBtn').onclick = () => flyPanel === 'colors' ? flyClose() : flyOpen('colors');
$('pMenu').onclick = () => flyPanel === 'menu' ? flyClose() : flyOpen('menu');
$('swatchList').addEventListener('click', () => { if (flyPanel === 'colors') setTimeout(flyClose, 150); });
document.addEventListener('pointerdown', e => { if (flyPanel && !pal.contains(e.target)) { if (flyPanel !== 'stamp') flyClose(); else if (!e.target.closest('.sheet')) flyClose(); } }, true);
$('pMini').onclick = () => { palSt.f = false; palApply(); palSave(); };
/* 손잡이로 끌기: 화면 위·왼쪽·오른쪽 끝에 놓으면 붙고, 붙은 상자를 끌어내면 다시 떠 있음 */
let palDrag = null;
const EDGE = 48, dockHint = document.body.appendChild(Object.assign(document.createElement('div'), {className: 'dockhint'}));
const dockZone = e => e.clientY > viewH() - EDGE ? 'bottom' : e.clientY < EDGE ? 'top' : e.clientX < EDGE ? 'left' : e.clientX > window.innerWidth - EDGE ? 'right' : null;
function showDockHint(z) {
  if (!z) { dockHint.style.display = 'none'; return; }
  const p = padEl.getBoundingClientRect(), top = Math.max(4, p.top), S = 56;
  if (z === 'bottom') { const w = Math.min(window.innerWidth - 32, 760); Object.assign(dockHint.style, {display: 'block', left: (window.innerWidth - w) / 2 + 'px', top: viewH() - 76 + 'px', width: w + 'px', height: '60px'}); return; }
  if (z === 'top') {                                        // 붙을 자리: 달력 메뉴 줄 바로 아래
    const n = $('note').getBoundingClientRect(), nb = Math.max(4, $('pnav').getBoundingClientRect().bottom + 4);
    Object.assign(dockHint.style, {display: 'block', left: n.left + 'px', top: nb + 'px', width: n.width + 'px', height: '48px'}); return;
  }
  Object.assign(dockHint.style, {display: 'block',
    left: (z === 'right' ? p.right - S : p.left) + 'px', top: top + 'px',
    width: (z === 'top' ? p.width : S) + 'px', height: (z === 'top' ? S : viewH() - top - 4) + 'px'});
}
$('pGrip').addEventListener('pointerdown', e => {
  e.preventDefault(); try { $('pGrip').setPointerCapture(e.pointerId); } catch {}
  palDrag = {px: e.clientX, py: e.clientY, x: palSt.x, y: palSt.y, docked: !!palDock()}; palSt.r = false;
});
$('pGrip').addEventListener('pointermove', e => {
  if (!palDrag) return; e.preventDefault();
  if (palDrag.docked) {                                     // 붙은 상자: 조금 끌면 떼어 내서 손가락 밑에 띄움
    if (Math.hypot(e.clientX - palDrag.px, e.clientY - palDrag.py) < 10) return;
    flyClose(); palSt.d = null; palSt.x = e.clientX - 14; palSt.y = e.clientY - 14; palApply();
    palDrag = {px: e.clientX, py: e.clientY, x: palSt.x, y: palSt.y};
  }
  palSt.x = palDrag.x + e.clientX - palDrag.px; palSt.y = palDrag.y + e.clientY - palDrag.py; palPlace(); flyPlace();
  showDockHint(palDrag.zone = dockZone(e));
});
const palDrop = () => {
  if (!palDrag) return; const z = palDrag.zone, was = palDrag.docked; palDrag = null; showDockHint(null);
  if (was) return;                                          // 붙은 채로 톡 누르기만 함
  if (z) { palSt.d = z; flyClose(); palApply(); }
  else palSt.r = window.innerWidth - pal.getBoundingClientRect().right <= 24;   // 오른쪽 끝 가까이 놓으면 오른쪽에 붙임
  palSave();
};
$('pDock').addEventListener('click', e => {
  const b = e.target.closest('button[data-d]'); if (!b) return;
  palSt.d = b.dataset.d === 'float' ? null : b.dataset.d; flyClose(); palApply(); palSave();
});
$('pGrip').addEventListener('pointerup', palDrop); $('pGrip').addEventListener('pointercancel', palDrop);
$('pOrient').onclick = () => { palSt.o = palSt.o === 'h' ? 'v' : 'h'; flyClose(); palApply(); palSave(); };
$('pFold').onclick = () => { palSt.f = !palSt.f; flyClose(); palApply(); palSave(); };
$('pSmaller').onclick = () => { palSt.s = Math.max(0.7, Math.round((palSt.s - 0.1) * 10) / 10); palApply(); palSave(); };
$('pBigger').onclick = () => { palSt.s = Math.min(1.5, Math.round((palSt.s + 0.1) * 10) / 10); palApply(); palSave(); };
const sizeStep = d => { const sl = $('size'); sl.value = Math.min(10, Math.max(1, +sl.value + d)); sl.dispatchEvent(new Event('input')); };
$('sizeInc').onclick = () => sizeStep(1); $('sizeDec').onclick = () => sizeStep(-1);
window.addEventListener('resize', () => requestAnimationFrame(() => { palPlace(); flyPlace(); }));
window.visualViewport?.addEventListener('resize', () => requestAnimationFrame(() => { palPlace(); flyPlace(); }));   // v1.35 키보드가 올라오면 막대도 보이는 곳으로
new MutationObserver(() => { if (!$('note').hidden) requestAnimationFrame(() => { palPlace(); flyPlace(); }); }).observe($('note'), {attributes: true, attributeFilter: ['hidden']}); // 노트를 열 때 자리 다시 (아래 가운데는 JS가 가운데 맞춤) — hidden만 보므로 되풀이 없음

/* ================= 저장 (기기에 즉시, 드라이브는 뒤이어) ================= */
// v1.35 '저장 중…'은 1초 넘게 걸릴 때만, 실패하면 화면 위 카드 (화면의 내용은 그대로 두고 저절로 다시 시도)
var slowSave = null, saveFailed = false;   // var: 노트를 처음 열 때 먼저 불릴 수 있어서
function changed() {
  undoUi();
  if (!ready) return; markLast(); dirty = true; clearTimeout(saveTimer); saveTimer = setTimeout(flush, 500);
  if (SS.b === 'done' || SS.b === 'fail') setBackup('wait');   // 고친 내용은 아직 백업 전
  if (!saveFailed) { if (!slowSave) slowSave = setTimeout(() => { slowSave = null; if (dirty || saving) setLocal('saving'); }, 1000); }
}
let flushing = Promise.resolve(); var saving = false;
function flush() { flushing = flushing.then(timedFlush, timedFlush); return flushing; }
async function timedFlush() { const t0 = performance.now(); await doFlush(); perfNote('저장', performance.now() - t0); }
async function doFlush() {
  clearTimeout(saveTimer); if (!dirty || !cur) return;
  const d = cur; dirty = false; saving = true;
  const prev = await idb.get('notes', d).catch(() => null);
  const n = summarize({d, pages: pages.map(p => p.slice()), ps: papers.slice(0, pages.length), ws: wstate.slice(0, pages.length).map(o => ({...(o || {})})), t: $('memo').value, u: Date.now(), synced: false, fid: prev?.fid, ...(prev?.bk ? {bk: prev.bk} : {})});
  try {
    await idb.put('notes', n);
    saving = false;
    if (cur === d && !dirty) { clearTimeout(slowSave); slowSave = null; setLocal('saved', n.u); setBackup(wasConnected() ? 'wait' : 'off'); }
    persistOnce();   // v1.94 시안 C6: 첫 저장 순간 조용히 저장소 보호 요청
    if (saveFailed) showSaveFail(false);
    if (kindOf(d) === 'day' && d.slice(0, 7) === monthKey(view)) { if (n.i || n.p) index[d] = {p: n.p, i: n.i}; else delete index[d]; }
    syncSoon(); if (kindOf(d) === 'day') calQueue(d); renderCalStat();
  } catch (e) {
    saving = false; dirty = true; clearTimeout(slowSave); slowSave = null;
    showSaveFail(true, e); saveTimer = setTimeout(flush, 3000);
  }
}
function showSaveFail(on, e) {
  saveFailed = on; $('saveFail').hidden = !on;
  if (!on) return;
  const full = e && (e.name === 'QuotaExceededError' || /quota/i.test(e.message || ''));
  $('sfTitle').textContent = full ? `이 ${DEV}의 저장 공간이 거의 차서 방금 쓴 내용을 저장하지 못했어요.` : '방금 쓴 내용을 저장하지 못했어요.';
  setLocal('fail');
}
$('sfRetry').onclick = () => { setLocal('saving'); dirty = true; flush(); };
$('sfExport').onclick = () => exportBackup();
$('saveStat').onclick = e => { e.stopPropagation(); ssPop($('ssPop').hidden); };
document.addEventListener('pointerdown', e => { const p = $('ssPop'); if (p && !p.hidden && !e.target.closest('#saveStat')) ssPop(false); }, true);
ssDraw();
window.addEventListener('pagehide', () => { flush(); });
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { flush(); if (calPending().size) calRun(); }   // 앱을 내리면 미뤄 둔 캘린더 등록도 바로 시도
  else { if (dirty || saveFailed) flush();   // v1.98 최종 16번: 앱이 다시 앞으로 오면 밀린 저장부터
    if (wasConnected() && !tokenOk() && navigator.onLine && CFG.clientId && !cur && !ls.get('needInteractive')) connect(true); else { syncSoon(300); loadEvents(); } }
});
window.addEventListener('online', () => { gStat(); syncSoon(300); loadEvents(); });
window.addEventListener('offline', gStat);
matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => { if (cur) sizeSheets(); });
setInterval(() => { if (!document.hidden && performance.now() - lastTouchAt > IDLE_MS) { syncAll(); loadEvents(); } }, 120000);   // 쓰는 중(15초 안에 손댐)엔 다음 차례로 미룸

/* ================= 설정 · 백업 파일 ================= */
// 설정 창: 묶음을 탭으로 — 한 번에 한 묶음만 보여 창이 길지 않게 (마지막에 본 탭을 기억)
const setGroups = [...document.querySelectorAll('#settings .sgrp')];
setGroups.forEach(s => { const b = document.createElement('button'); b.type = 'button'; b.dataset.k = s.dataset.k; b.setAttribute('role', 'tab'); b.innerHTML = s.querySelector('h5').innerHTML; $('setTabs').appendChild(b); });
function setTab(k) {
  if (!setGroups.some(s => s.dataset.k === k)) k = setGroups[0].dataset.k;
  setGroups.forEach(s => { s.hidden = s.dataset.k !== k; });
  for (const b of $('setTabs').children) { const on = b.dataset.k === k; b.classList.toggle('on', on); b.setAttribute('aria-selected', String(on)); }
  ls.set('setTab', k); $('settings').scrollTop = 0;
}
$('setTabs').addEventListener('click', e => { const b = e.target.closest('button[data-k]'); if (b) setTab(b.dataset.k); });
/* ================= v1.38 앱 잠금 PIN (잠금은 화면만 가림 — 틀리거나 잊어도 기록은 지우지 않음) ================= */
const lockSt = () => ({on: false, after: 60, cover: true, ...(ls.get('lock') || {})});
const lockSave = o => ls.set('lock', o);
async function pinHash(pin, salt) { const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(salt + ':' + pin)); return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, '0')).join(''); }
const rndCode = () => { const A = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789', v = crypto.getRandomValues(new Uint8Array(8)); const c = [...v].map(x => A[x % A.length]).join(''); return c.slice(0, 4) + '-' + c.slice(4); };
let lkMode = '', lkBuf = '', lkFirst = '', lkWrong = 0, lkHold = 0, lkHiddenAt = 0;
function lkDraw() { $('lkDots').querySelectorAll('i').forEach((d, k) => d.classList.toggle('f', k < lkBuf.length)); }
function lkSub(t, err) { const s = $('lkSub'); s.textContent = t; s.classList.toggle('err', !!err); }
function lkShow(mode) {
  lkMode = mode; lkBuf = ''; lkDraw();
  if (mode !== 'unlock') { lkHold = 0; lkWrong = 0; } $('lkPad').classList.toggle('off', mode === 'unlock' && lkHold > Date.now());
  const pinMode = mode === 'unlock' || mode === 'set1' || mode === 'set2';
  $('lkDots').hidden = $('lkPad').hidden = !pinMode; $('lkRec').hidden = mode !== 'recover'; $('lkCode').hidden = mode !== 'code';
  $('lkForgot').hidden = mode !== 'unlock'; $('lkFoot').hidden = mode !== 'unlock' && mode !== 'recover';
  $('lkCancel').hidden = !(mode === 'set1' || mode === 'set2' || mode === 'recover');
  const T = {unlock: ['펜슬 다이어리가 잠겨 있어요', 'PIN 4자리를 눌러 주세요'], set1: ['새 PIN 만들기', '새 PIN 4자리를 눌러 주세요'], set2: ['새 PIN 만들기', '한 번 더 눌러 주세요'],
    recover: ['복구 코드로 열기', 'PIN을 정할 때 받은 복구 코드를 적어 주세요'], code: ['복구 코드를 적어 두세요', 'PIN을 잊으면 이 코드로 새 PIN을 만들어요. 설정 › 잠금에서 다시 볼 수 있어요']}[mode];
  $('lkTitle').textContent = T[0]; lkSub(T[1]);
  const d = $('lockDlg'); if (!d.open) { try { d.showModal(); } catch { d.setAttribute('open', ''); } }
  if (mode === 'recover') setTimeout(() => $('lkRecIn').focus(), 50);
}
function lkClose() { lkMode = ''; const d = $('lockDlg'); if (d.open) d.close(); document.body.classList.remove('covered'); }
$('lockDlg').addEventListener('cancel', e => { if (lkMode === 'unlock' || lkMode === 'code') e.preventDefault(); else { e.preventDefault(); lkAbort(); } });
function lkAbort() { if (lockSt().on && lockSt().h) lkClose(); else { lockSave({...lockSt(), on: false}); lkClose(); lockUi(); } }
$('lkCancel').onclick = () => { if (lkMode === 'recover') lkShow('unlock'); else lkAbort(); };
async function lkKey(n) {
  if (lkHold > Date.now() && lkMode === 'unlock') return;
  if (n === 'del') { lkBuf = lkBuf.slice(0, -1); lkDraw(); return; }
  if (lkBuf.length >= 4) return;
  lkBuf += n; lkDraw(); if (lkBuf.length < 4) return;
  const pin = lkBuf; await sleep(120);
  if (lkMode === 'unlock') {
    const st = lockSt();
    if (await pinHash(pin, st.s) === st.h) { lkWrong = 0; lkClose(); return; }
    lkWrong++; lkBuf = ''; lkDraw(); const dots = $('lkDots'); dots.classList.remove('shake'); void dots.offsetWidth; dots.classList.add('shake');
    if (lkWrong >= 5) { lkHold = Date.now() + 30000; $('lkPad').classList.add('off'); lkTick(); }
    else lkSub(`PIN이 맞지 않아요. 다시 눌러 주세요 (${lkWrong}번 틀림)`, true);
  } else if (lkMode === 'set1') { lkFirst = pin; lkShow('set2'); }
  else if (lkMode === 'set2') {
    if (pin !== lkFirst) { lkShow('set1'); lkSub('두 번 누른 PIN이 달라요. 처음부터 다시 눌러 주세요', true); return; }
    const st = lockSt(), s = rndCode().replace('-', ''), rc = st.rc || rndCode();
    lockSave({...st, on: true, s, h: await pinHash(pin, s), rc});
    lockUi();
    if (!st.rc) { lkShow('code'); $('lkCodeTxt').textContent = rc; } else { lkClose(); $('lockMsg').textContent = 'PIN을 바꿨어요'; }
  }
}
function lkTick() {
  if (lkMode !== 'unlock') return;
  const left = Math.ceil((lkHold - Date.now()) / 1000);
  if (left <= 0) { $('lkPad').classList.remove('off'); lkWrong = 0; lkSub('PIN 4자리를 눌러 주세요'); return; }
  lkSub(`여러 번 틀렸어요. ${left}초 뒤에 다시 눌러 주세요`, true); setTimeout(lkTick, 1000);
}
$('lkPad').addEventListener('click', e => { const b = e.target.closest('button[data-n]'); if (b) lkKey(b.dataset.n); });
$('lockDlg').addEventListener('keydown', e => { if (lkMode === 'recover') return; if (/^[0-9]$/.test(e.key)) { e.preventDefault(); lkKey(e.key); } else if (e.key === 'Backspace') { e.preventDefault(); lkKey('del'); } });
$('lkForgot').onclick = () => { lkShow('recover'); $('lkRecIn').value = ''; };
$('lkRecOk').onclick = () => {
  const v = $('lkRecIn').value.toUpperCase().replace(/[^A-Z0-9]/g, ''), rc = (lockSt().rc || '').replace('-', '');
  if (rc && v === rc) { lkShow('set1'); $('lkCancel').hidden = true; lkSub('복구 코드가 맞아요. 새 PIN 4자리를 눌러 주세요'); }
  else lkSub('복구 코드가 맞지 않아요. 대문자·숫자 8자리를 다시 확인해 주세요', true);
};
$('lkRecIn').addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); $('lkRecOk').click(); } });
$('lkCodeOk').onclick = () => { lkClose(); $('lockMsg').textContent = '앱 잠금을 켰어요'; };
// 설정 › 잠금
function lockUi() {
  const st = lockSt();
  $('lockOn').checked = !!(st.on && st.h);
  $('lockCover').checked = st.cover !== false;
  for (const b of $('lockAfter').children) b.classList.toggle('on', +b.dataset.la === st.after);
  $('lockChange').disabled = $('lockCode').disabled = !(st.on && st.h);
}
$('lockOn').addEventListener('change', () => {
  const st = lockSt();
  if ($('lockOn').checked) { $('settings').close(); lockSave({...st, on: false}); lkShow('set1'); }
  else { lockSave({...st, on: false}); lockUi(); $('lockMsg').textContent = '앱 잠금을 껐어요. 기록은 그대로예요'; }
});
$('lockCover').addEventListener('change', () => lockSave({...lockSt(), cover: $('lockCover').checked}));
$('lockAfter').addEventListener('click', e => { const b = e.target.closest('button[data-la]'); if (!b) return; lockSave({...lockSt(), after: +b.dataset.la}); lockUi(); });
$('lockChange').onclick = () => { $('settings').close(); lkShow('set1'); $('lkCancel').hidden = false; };
$('lockCode').onclick = () => { const st = lockSt(); $('lockMsg').textContent = st.rc ? `복구 코드: ${st.rc}` : '복구 코드가 없어요'; };
// 언제 잠그나: 앱을 열 때, 다른 앱을 쓰다 '잠그기까지' 시간이 지나 돌아올 때
document.addEventListener('visibilitychange', () => {
  const st = lockSt(); if (!(st.on && st.h)) return;
  if (document.hidden) { lkHiddenAt = Date.now(); if (st.cover !== false) document.body.classList.add('covered'); if (st.after === 0) lkShow('unlock'); return; }
  if (lkMode === 'unlock') return;
  if (Date.now() - lkHiddenAt >= (st.after || 0) * 1000) lkShow('unlock'); else document.body.classList.remove('covered');
});
if (lockSt().on && lockSt().h) lkShow('unlock');
function openSettings(tab) {
  setTab(typeof tab === 'string' ? tab : ls.get('setTab'));
  const c = !!CFG.clientId;
  $('gInfo').textContent = !c ? 'config.js에 구글 OAuth 클라이언트 ID를 넣어야 구글 연결을 쓸 수 있습니다. 그 전에도 필기는 이 기기에 저장됩니다.'
    : wasConnected() ? (tokenOk() ? '연결됨. 캘린더 일정을 보고 추가할 수 있고, 필기는 구글드라이브 앱 전용 공간에 백업됩니다.' + (lastSync ? ` 마지막 백업 ${new Date(lastSync).toLocaleString('ko-KR')}` : '') : '연결이 만료되었습니다. 다시 연결을 눌러 주세요.')
    : '연결하면 구글캘린더 일정을 보고 추가할 수 있고, 필기가 내 구글드라이브의 앱 전용 공간에 백업됩니다.';
  $('gConnect').textContent = wasConnected() ? '다시 연결' : '구글 연결';
  $('gConnect').disabled = !c; $('gSync').disabled = !(wasConnected() && tokenOk()); $('gOff').disabled = !wasConnected();
  $('verInfo').textContent = `펜슬 다이어리 ${APP_VERSION}` + (perfLog.length && ls.get('diag') ? '\n최근 느린 작업:\n' + perfLog.slice(-8).join('\n') : '');   // v1.28 진단 정보는 진단을 켰을 때만 (localStorage diary:diag)
  $('autoCal').checked = autoCalOn();
  $('scopeInfo').textContent = wasConnected() && !hasFileScope() ? '필기 이미지 첨부를 쓰려면 "다시 연결"을 눌러 드라이브 파일 권한을 허용해 주세요.' : '';
  $('fileMsg').textContent = '';
  renderStylePicker(); renderFontPick(); renderPalmPick(); renderRoutines(); lockUi(); $('lockMsg').textContent = '';
  if (!$('settings').open) $('settings').showModal();
}
const diagUI = () => { $('diagBtn').classList.toggle('on', !!diagOn); $('diagBtn').setAttribute('aria-pressed', String(!!diagOn)); if (!diagOn) $('diag').hidden = true; };   // 켜짐/꺼짐 스위치 모양
$('diagBtn').onclick = () => { diagOn = !diagOn; ls.set('diag', diagOn); diagLines.length = 0; diagUI(); diag('진단 켜짐 · 펜으로 긋고 손가락으로 확대·톡 해 보세요'); };
diagUI();
function renderPalmPick() {
  document.querySelectorAll('#palmPick button').forEach(b => { const on = b.dataset.pl === palmLevel; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
  $('palmInfo').textContent = PALM_LEVELS[palmLevel][3];
}
$('palmPick').addEventListener('click', e => { const b = e.target.closest('button[data-pl]'); if (!b) return; palmLevel = b.dataset.pl; ls.set('palm', palmLevel); [PALM_AFTER, PALM_SIZE] = PALM_LEVELS[palmLevel]; renderPalmPick(); });
$('openSet').onclick = () => openSettings();
$('openSet2').onclick = () => openSettings();
$('closeSet').onclick = () => $('settings').close();
// 설정 창이 열린 채 설정 단추(⚙) 자리를 다시 누르면 닫기 — 창은 화면을 덮는 모달이라 단추 대신 어두운 배경이 눌림
$('settings').addEventListener('click', e => {
  const dlg = $('settings'); if (e.target !== dlg) return;
  const r = dlg.getBoundingClientRect(), x = e.clientX, y = e.clientY;
  if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) return;   // 창 안(여백)
  for (const id of ['openSet', 'openSet2']) {
    const b = $(id); if (!b || !b.offsetParent) continue;
    const q = b.getBoundingClientRect();
    if (x >= q.left - 8 && x <= q.right + 8 && y >= q.top - 8 && y <= q.bottom + 8) { dlg.close(); return; }
  }
});
$('autoCal').onchange = e => { ls.set('autoCal', e.target.checked); renderCalStat(); if (e.target.checked) calRun(); };
$('gConnect').onclick = () => connect(false);
$('gSync').onclick = async () => { await flush(); await syncAll(); openSettings(); };
$('gOff').onclick = () => { disconnect(); openSettings(); };
$('exportBtn').onclick = () => exportBackup();
// v1.35 저장이 실패해도 내보낼 수 있게: 기기에 있는 노트 + 지금 화면의 노트(저장 전이어도)
async function exportBackup() {
  if (!saveFailed) await flush();
  const notes = (await idb.all('notes').catch(() => [])).map(n => ({d: n.d, pages: n.pages, ps: n.ps || [], ws: n.ws || [], t: n.t, u: n.u, ...(n.bk ? {bk: n.bk} : {})}));
  if (cur && ready) { const k = notes.findIndex(n => n.d === cur); const now = {d: cur, pages: pages.map(p => p.slice()), ps: papers.slice(0, pages.length), ws: wstate.slice(0, pages.length).map(o => ({...(o || {})})), t: $('memo').value, u: Date.now(), ...(notes[k]?.bk ? {bk: notes[k].bk} : {})}; if (k >= 0) notes[k] = now; else notes.push(now); }
  // v1.98 최종 10번: 다시 고칠 수 있는 파일에 획 형식(점 목록: 위치·압력·기울기)과 펜 정의를 따로 적음. 노트 내용은 예전 그대로라 예전 앱도 읽음
  const fmt = {stroke: '[색, 펜(종류*16+굵기), x, y, p, x, y, p, ...]', point: {x: '0~1000', y: '0~1400', p: '압력 0~100 + 128 × 기울기 0~7'}, color: '0~4 기본 칸, 16 이상은 16 + RGB', pens: ['볼펜', '만년필', '연필', '마커', '형광펜', '도장', '모노라인', '크레용', '수채화']};
  const blob = new Blob([JSON.stringify({app: 'pencil-diary', v: 2, kind: '다시 고칠 수 있는 파일', exported: Date.now(), format: fmt, notes})], {type: 'application/json'});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `diary-backup-${ymd(new Date())}.json`;
  document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  $('fileMsg').textContent = `노트 ${notes.length}개를 내보냈어요`;
  if (saveFailed) flashStat(`노트 ${notes.length}개를 파일로 내보냈어요`);
}
$('importBtn').onclick = () => $('importFile').click();
$('importFile').onchange = async e => {
  const f = e.target.files[0]; e.target.value = ''; if (!f) return;
  let data;
  try { data = JSON.parse(await f.text()); if (!Array.isArray(data.notes)) throw new Error('형식 오류'); }
  catch (err) { $('fileMsg').textContent = '가져오기 실패: 다이어리 백업 파일이 아니에요'; return; }
  // v1.51 겹치는 노트는 '바꾸기·덧붙이기·건너뛰기'를 물어봄 (안 고르면 건너뜀, 바꿀 때는 지금 것을 따로 보관)
  let n = 0; const clash = [];
  for (const x of data.notes) {
    if (!validKey(String(x.d)) || !Array.isArray(x.pages)) continue;
    const l = await idb.get('notes', x.d);
    const has = l && ((l.pages || []).some(p => p.length) || (l.t || '').trim());
    if (has) { if (JSON.stringify(l.pages) !== JSON.stringify(x.pages) || (l.t || '') !== String(x.t || '')) clash.push({x, l}); continue; }
    await idb.put('notes', impNote(x, l)); n++;
  }
  impDone(n, 0, clash.length && null);
  if (clash.length) impAsk(clash, n);
};
const impNote = (x, l) => summarize({d: x.d, pages: x.pages, ps: Array.isArray(x.ps) ? x.ps : [], ws: 'ws' in x ? cleanWs(x.ws) : cleanWs(l?.ws), t: String(x.t || ''), u: +x.u || Date.now(), synced: false, fid: l?.fid, ...(cleanBk(x.bk) || l?.bk ? {bk: cleanBk(x.bk) || l.bk} : {})});
function impDone(n, m, wait) {
  $('fileMsg').textContent = wait === null ? `노트 ${n}개를 가져왔어요 · 겹치는 노트는 고르는 중이에요` : `노트 ${n}개를 가져왔어요${m ? ` · 겹친 노트 ${m}개 처리` : ''}`;
  loadIndex(); syncSoon(500); if (cur) loadNoteIntoView(cur);
}
function impAsk(clash, n0) {
  const dl = $('impDlg'); let pick = null;
  $('impSum').textContent = `이 기기에 이미 쓴 노트 ${clash.length}개가 파일에도 있어요 (${clash.slice(0, 3).map(c => c.x.d).join(', ')}${clash.length > 3 ? ' 외' : ''}). 어떻게 할까요?`;
  dl.querySelectorAll('.expopt').forEach(b => { b.classList.remove('on'); b.setAttribute('aria-checked', 'false'); b.onclick = () => { pick = b.dataset.k; dl.querySelectorAll('.expopt').forEach(o => { o.classList.toggle('on', o === b); o.setAttribute('aria-checked', o === b); }); $('impGo').disabled = false; $('impGo').textContent = {rep: '바꾸기', add: '새로 만들기', skip: '건너뛰기'}[pick]; }; });
  $('impGo').disabled = true; $('impGo').textContent = '하나를 골라 주세요';
  $('impGo').onclick = async () => {
    if (!pick) return; dl.close(); let m = 0;
    if (pick !== 'skip') for (const {x, l} of clash) {
      if (pick === 'rep') { await idb.put('kv', l, `bak:${x.d}:${Date.now()}`).catch(() => {}); await idb.put('notes', impNote(x, l)); }
      else {
        const L = l.pages.length, pad = (a, k, v) => { a = Array.isArray(a) ? a.slice(0, k) : []; while (a.length < k) a.push(v); return a; };
        const ps = [...pad(l.ps, L, 'lined'), ...pad(x.ps, x.pages.length, 'lined')], ws = [...pad(cleanWs(l.ws), L, {}), ...pad(cleanWs(x.ws), x.pages.length, {})];
        const t = [(l.t || '').trim(), String(x.t || '').trim()].filter(Boolean).join('\n');
        await idb.put('notes', summarize({...l, pages: [...l.pages, ...x.pages], ps, ws, t, u: Date.now(), synced: false}));
      }
      m++;
    }
    impDone(n0, m); flashStat(pick === 'rep' ? `노트 ${m}개를 바꿨어요 · 원래 것은 따로 보관했어요` : pick === 'add' ? `노트 ${m}개는 지금 것을 두고 새 쪽으로 만들었어요` : '겹친 노트는 그대로 두었어요');
  };
  $('impClose').onclick = () => { dl.close(); flashStat('겹친 노트는 그대로 두었어요'); impDone(n0, 0); };
  dl.oncancel = e => { e.preventDefault(); $('impClose').onclick(); };
  dl.showModal();
}

/* ================= 시작 ================= */
if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
  // 홈 화면 앱은 며칠씩 켜져 있어 옛 버전에 머물기 쉬움 → 다시 볼 때마다 새 버전 확인, 받으면 쓰는 중이 아닐 때 새로 고침
  navigator.serviceWorker.register('sw.js', {updateViaCache: 'none'}).then(reg => {
    const check = () => reg.update().catch(() => {});
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') check(); });
    setInterval(check, 30 * 60e3);
  }).catch(() => {});
  let hadCtl = !!navigator.serviceWorker.controller, upd = false;
  const applyUpd = () => { if (!upd) return; if (live || dirty || cur) { setTimeout(applyUpd, 2000); return; } location.reload(); };
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (!hadCtl) { hadCtl = true; return; }   // 처음 설치는 새로 고칠 필요 없음
    if (upd) return; upd = true; flashStat('새 버전을 받았습니다 · 노트를 닫으면 적용됩니다'); applyUpd();
  });
}
parseOAuthReturn();
rtData();   // 반복 할 일 규칙을 미리 읽어 둠 (데일리 그릴 때 이름 표시)
renderSwatches(); penUI();
gStat(); monthChanged(); setView(viewMode); route();
if (wasConnected() && CFG.clientId && navigator.onLine) {
  if (tokenOk()) syncSoon(200);
  else if (!ls.get('needInteractive')) connect(true);   // 만료되면 조용히 다시 받기
}
if (tokenOk()) ls.del('needInteractive');
/* ===== v1.32 연간 공휴일 목록: 눌러서 펼치기·접기 (D-33) ===== */
$('yearLegend').addEventListener('click', () => $('yearLegend').classList.toggle('open'));
new ResizeObserver(() => { const L = $('yearLegend'); if (!L.classList.contains('open')) L.classList.toggle('more', L.scrollHeight > 52); }).observe($('yearLegend'));   // 넘칠 때만 '모두 보기'
/* ===== v1.27 펜슬로 쓰는 동안 도구 막대를 흐리게 ===== */
{
  const off = () => document.body.classList.remove('inking');
  document.addEventListener('pointerdown', e => { if (e.pointerType === 'pen' && e.target.closest?.('.sheet')) document.body.classList.add('inking'); }, {passive: true, capture: true});
  for (const ev of ['pointerup', 'pointercancel']) document.addEventListener(ev, e => { if (e.pointerType === 'pen') off(); }, {passive: true, capture: true});
  window.addEventListener('blur', off);
}
/* ===== v1.26 크롬 줄이기: '플래너 ▾' 팝오버 · 일정·메모 패널 열고 닫기 ===== */
{
  const W = $('planWrap'), B = $('planBtn');
  const setOpen = on => { W.classList.toggle('open', on); B.setAttribute('aria-expanded', on); };
  B.addEventListener('click', () => setOpen(!W.classList.contains('open')));
  $('planSeg').addEventListener('click', e => { if (e.target.closest('button[data-plan]')) setOpen(false); });
  document.addEventListener('pointerdown', e => { if (W.classList.contains('open') && !W.contains(e.target)) setOpen(false); }, true);
  const N = $('note'), S = $('sideBtn');
  const SD = N.querySelector('.side');
  const setSide = on => { // 열 때마다 플래너 이동 줄 아래에 놓음 · 바깥을 누르거나 Esc면 닫힘 (노트마다 기본 닫힘)
    if (on) { const nb = $('pnav').getBoundingClientRect().bottom; SD.style.top = Math.round(Math.max(60, nb + 8)) + 'px'; }
    N.classList.toggle('side-open', on); S.setAttribute('aria-pressed', on);
  };
  S.addEventListener('click', () => setSide(!N.classList.contains('side-open')));
  document.addEventListener('pointerdown', e => { if (N.classList.contains('side-open') && !SD.contains(e.target) && !S.contains(e.target) && !e.target.closest?.('.palette')) setSide(false); }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && N.classList.contains('side-open')) setSide(false); });
  $('back').addEventListener('click', () => setSide(false));
}

/* v1.33 메뉴 테마 3종: 모양(body[data-mt]) + 포인트 색 + 도구 상자 자리. 고른 뒤 포인트 색·자리를 따로 바꿔도 모양은 유지 */
{
  const MT = [['std', '기본', '딥로즈 · 로즈 크림', 'deeprose', 'top'], ['tab', '색인 탭', '코랄 리넨', 'coral', 'top'], ['rail', '세로 레일', '샌드 테라코타', 'terra', 'left'], ['chip', '라벨 칩', '세이지 크림', 'sage', 'top']];
  const mt = () => MT.some(m => m[0] === ls.get('menuTheme')) ? ls.get('menuTheme') : 'std'; // v1.34 기본 = 1단계 기준
  const renderMT = () => { const el = $('mtPick'); if (el) el.innerHTML = MT.map(([k, n, c]) => `<button role="radio" aria-checked="${mt() === k}" class="${mt() === k ? 'on' : ''}" data-mtk="${k}"><span class="pv pv-${k}"><i></i><i></i><i></i></span><b>${n}</b><small>${c}</small></button>`).join(''); };
  document.documentElement.dataset.mt = mt(); renderMT();
  $('mtPick')?.addEventListener('click', e => {
    const b = e.target.closest('[data-mtk]'); if (!b) return;
    const m = MT.find(x => x[0] === b.dataset.mtk); if (!m) return;
    ls.set('menuTheme', m[0]); document.documentElement.dataset.mt = m[0];
    ptheme = m[3]; ls.set('ptheme', ptheme); applyAccent(); renderStylePicker();
    palSt.d = m[4]; palSt.o = m[4] === 'left' ? 'v' : 'h'; palSt.f = false; palApply(); palSave();
    renderMT(); if (cur) sizeSheets(); else refreshView();
  });
}

/* ===== v1.34 글자 기호 단추 → 선 아이콘 (‹ › ✕ × + −) — 1단계 아이콘 한 벌 ===== */
{
  const P = {'‹': '<path d="M15 18l-6-6 6-6"/>', '›': '<path d="M9 18l6-6-6-6"/>', '✕': '<path d="M6 6l12 12M18 6L6 18"/>', '×': '<path d="M6 6l12 12M18 6L6 18"/>', '+': '<path d="M12 5v14M5 12h14"/>', '−': '<path d="M5 12h14"/>'};
  const L = {'‹': '이전', '›': '다음', '✕': '닫기', '×': '닫기', '+': '더하기', '−': '빼기'};
  const fix = root => {
    for (const b of (root.querySelectorAll ? root.querySelectorAll('button') : [])) {
      const t = b.textContent.trim();
      if (b.children.length || !P[t] || b.closest('#swatchList')) continue;
      if (!b.getAttribute('aria-label')) b.setAttribute('aria-label', b.title || L[t]);
      b.innerHTML = `<svg class="gic" viewBox="0 0 24 24" aria-hidden="true">${P[t]}</svg>`;
    }
  };
  fix(document);
  new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1) fix(n.tagName === 'BUTTON' ? (n.parentElement || n) : n); })
    .observe(document.body, {childList: true, subtree: true});
}

/* ===== v1.35 디자인 버전: 한 번에 바꾸는 묶음 (메뉴 테마·달력 디자인·포인트 색·글꼴·바탕·글자 크기·월 칸) =====
   이 기기 localStorage(diary:dver 등)에만 저장. 노트·필기 데이터는 건드리지 않음. 고른 뒤 세부 조정은 따로 바꿀 수 있음 */
{
  const DV = {
    base:    ['기본', '지금 앱 그대로 · 딥로즈 로즈 크림', {mt: 'std', cal: 'classic', pt: 'deeprose', font: 'plex', bg: 'dot', ts: 'm', cs: 'basic'}, ['#F6E6E3', '#EBD6D2', '#ffffff', '#b04a6a']],
    sian:    ['펜슬 시안', '채널 시안 · 저장 칩·일 보기·기록량 칸', {mt: 'std', cal: 'classic', pt: 'deeprose', font: 'plex', bg: 'dot', ts: 'm', cs: 'amount'}, ['#F4E6E4', '#E6D0CD', '#ffffff', '#A8475F']],
    paper:   ['종이 노트', '크림 종이 · 줄 바탕 · 손글씨 달력', {mt: 'tab', cal: 'paper', pt: 'mocha', font: 'batang', bg: 'line', ts: 'm', cs: 'basic'}, ['#EFE6D6', '#E2D5BF', '#FBF7EE', '#8a6a55'], 1],
    minimal: ['미니멀', '흰 바탕 · 먹색 · 가는 선', {mt: 'std', cal: 'minimal', pt: 'ink', font: 'plex', bg: 'plain', ts: 'm', cs: 'basic'}, ['#F6F6F4', 'transparent', '#ffffff', '#44464b']],
    modern:  ['모던 카드', '회청 책상 · 둥근 카드 · 네이비', {mt: 'chip', cal: 'modern', pt: 'navy', font: 'plex', bg: 'plain', ts: 'm', cs: 'basic'}, ['#EEF1F5', 'transparent', '#ffffff', '#3d4f73']],
    rail:    ['세로 레일', '샌드 테라코타 · 도구 상자 왼쪽', {mt: 'rail', cal: 'classic', pt: 'terra', font: 'gowun', bg: 'dot', ts: 'm', cs: 'basic'}, ['#efe7dc', '#e2d6c6', '#fffdf9', '#c0623b']],
    night:   ['밤 서재', '어두운 따뜻한 종이 · 세이지', {mt: 'std', cal: 'classic', pt: 'sage', font: 'plex', bg: 'dot', ts: 'm', cs: 'basic', scheme: 'dark'}, ['#191814', '#2a2822', '#2a2622', '#9bb5a0']],
  };
  const root = document.documentElement;
  const dver = () => DV[ls.get('dver')] ? ls.get('dver') : 'base';
  const BG = ['dot', 'line', 'plain'], TS = ['s', 'm', 'l'], CS = ['amount', 'basic', 'none'];
  const pick = (k, list, def) => list.includes(ls.get(k)) ? ls.get(k) : def;
  const applyDv = () => {
    root.dataset.dv = dver(); root.dataset.bg = pick('dbg', BG, 'dot'); root.dataset.ts = pick('dts', TS, 'm'); root.dataset.cs = pick('dcs', CS, 'basic');
    $('bgSeg')?.querySelectorAll('[data-bgv]').forEach(b => b.classList.toggle('on', b.dataset.bgv === root.dataset.bg));
    $('tsSeg')?.querySelectorAll('[data-tsv]').forEach(b => b.classList.toggle('on', b.dataset.tsv === root.dataset.ts));
    document.querySelectorAll('#csSeg [data-csv],#cshowBar [data-csv]').forEach(b => { b.classList.toggle('on', b.dataset.csv === root.dataset.cs); b.setAttribute('aria-checked', b.dataset.csv === root.dataset.cs); });
  };
  const renderDv = () => {
    const el = $('dvPick'); if (!el) return;
    el.innerHTML = Object.entries(DV).map(([k, [n, d, , c, ln]]) => `<button role="radio" aria-checked="${dver() === k}" class="${dver() === k ? 'on' : ''}" data-dv="${k}"><span class="dpv${ln ? ' ln' : ''}" style="--d:${c[0]};--dd:${c[1]};--p:${c[2]};--a:${c[3]}" aria-hidden="true"><em></em><em></em><i></i></span><b>${n}</b><small>${d}</small></button>`).join('');
  };
  const clickIf = sel => { const b = document.querySelector(sel); if (b && !b.classList.contains('on')) b.click(); };
  function setDv(k) {
    const prev = dver(), p = DV[k][2];
    renderStylePicker(); renderFontPick();
    if ((ls.get('menuTheme') || 'std') !== p.mt) document.querySelector(`#mtPick [data-mtk="${p.mt}"]`)?.click();   // 메뉴 테마 (도구 상자 자리도 테마 기본으로)
    clickIf(`#calStyles [data-cs="${p.cal}"]`);
    if (ptheme !== p.pt) document.querySelector(`#calAccents [data-pt="${p.pt}"]`)?.click();
    if (fontKey !== p.font) document.querySelector(`#fontPick [data-f="${p.font}"]`)?.click();
    if (p.scheme) document.querySelector(`#schemeSeg [data-sc="${p.scheme}"]`)?.click();
    else if (DV[prev][2].scheme) document.querySelector('#schemeSeg [data-sc="auto"]')?.click();   // 밤 서재에서 나오면 화면 모드 자동으로
    ls.set('dver', k); ls.set('dbg', p.bg); ls.set('dts', p.ts); ls.set('dcs', p.cs);
    applyDv(); renderDv(); if (cur) sizeSheets(); else refreshView();
  }
  applyDv(); renderDv();
  $('dvPick')?.addEventListener('click', e => { const b = e.target.closest('[data-dv]'); if (b) { if (e.isTrusted) window.dispatchEvent(new Event('themeoff')); setDv(b.dataset.dv); } });
  $('bgSeg')?.addEventListener('click', e => { const b = e.target.closest('[data-bgv]'); if (b) { ls.set('dbg', b.dataset.bgv); applyDv(); } });
  $('tsSeg')?.addEventListener('click', e => { const b = e.target.closest('[data-tsv]'); if (b) { ls.set('dts', b.dataset.tsv); applyDv(); if (!cur) refreshView(); } });
  document.addEventListener('click', e => { const b = e.target.closest('#csSeg [data-csv],#cshowBar [data-csv]'); if (b) { ls.set('dcs', b.dataset.csv); applyDv(); } });
}

/* ===== v1.35 필기 쪽 위 메뉴 따라오기: 뒤로·제목·설정 줄과 플래너 이동 줄을 한 덩어리(.nhead)로 묶어 화면 위에 붙임.
   위에 붙인 도구 상자는 이 덩어리 바로 아래 (palPlace가 pnav 아래로 계산) — 아래로 늘어난 쪽에서도 메뉴·도구를 바로 씀 ===== */
{
  const N = $('note'), bar = N.querySelector(':scope > .bar'), nav = $('pnav');
  if (bar && nav) {
    const h = document.createElement('div'); h.className = 'nhead'; h.id = 'nhead';
    N.insertBefore(h, bar); h.append(bar, nav);
    const setH = () => { document.documentElement.style.setProperty('--nheadH', h.offsetHeight + 'px'); if (!N.hidden) palPlace(); };
    new ResizeObserver(setH).observe(h);
    const onScroll = () => h.classList.toggle('stuck', !N.hidden && window.scrollY > 6);
    window.addEventListener('scroll', onScroll, {passive: true}); onScroll();
  }
}

/* v1.40 펜만 쓰기 표시 + [손으로 쓰기] (시안: 펜만쓰기표시) — 펜이 처음 닿으면 표시가 나타나고, 눌러서 손가락으로도 잠시 쓰기 */
{
  const chip = $('penOnly'), N = $('note');
  const paint = () => {
    chip.hidden = ls.get('penMode') === 'off' || (!ls.get('penSeen') && !handOn);
    chip.classList.toggle('hand', handOn);
    chip.querySelector('span').textContent = handOn ? '손으로 쓰는 중' : '펜만 쓰기';
    chip.title = handOn ? '펜을 대면 다시 펜만 쓰기로 돌아가요. 누르면 지금 돌아가요' : '손가락으로는 쓰지 않아요. 누르면 다음에 펜을 댈 때까지 손가락으로도 써요';
    chip.setAttribute('aria-pressed', handOn);
    document.body.classList.toggle('hand', handOn);
  };
  const setHand = v => { handOn = v; paint(); };
  chip.onclick = () => setHand(!handOn);
  box.addEventListener('pointerdown', e => {
    if (e.pointerType !== 'pen') return;
    if (handOn) setHand(false);
    if (!ls.get('penSeen')) {                                  // 처음 한 번만 안내
      ls.set('penSeen', 1); paint(); chip.classList.add('hint');
      setTimeout(() => chip.classList.remove('hint'), 5000);
    }
  }, true);
  new MutationObserver(() => { if (N.hidden && handOn) setHand(false); }).observe(N, {attributes: true, attributeFilter: ['hidden']});
  paint();
}
/* v1.40 펜 띄우면 미리보기 (시안: 펜띄우기_1펜미리보기·2지우개범위) — 펜(호버)·마우스를 종이 위에 띄우면 굵기·색, 지우개는 지울 범위를 보여 줌 */
{
  let hp = -1;
  const clr = () => { if (hp >= 0 && !live && !(sel && sel.i === hp)) { const c = liveOf(hp); c?.clearRect(0, 0, c.canvas.width, c.canvas.height); } hp = -1; };
  box.addEventListener('pointermove', e => {
    if (live || e.buttons || lassoOn || sel || stampSel >= 0 || (e.pointerType !== 'pen' && e.pointerType !== 'mouse')) { if (!live) clr(); return; }
    const sh = e.target.closest?.('.sheet'); if (!sh) { clr(); return; }
    const i = +sh.dataset.i; if (hp !== i) clr();
    const ctx = liveOf(i); if (!ctx) return; hp = i;
    const [x, y] = pt(e, i), k = scale * dpr;
    ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
    ctx.save(); ctx.lineWidth = Math.max(1, k);
    if (erasing) {
      const R = (erasing === 'area' ? eraseR() : eraseHit()) * k;
      ctx.strokeStyle = SEL_C; ctx.globalAlpha = .8; ctx.setLineDash([4 * k, 3 * k]);
      ctx.beginPath(); ctx.arc(x * k, y * k, R, 0, 7); ctx.stroke();
      ctx.globalAlpha = .08; ctx.fillStyle = SEL_C; ctx.fill();
    } else {
      const z = pen.z[zIdx(pen.t)], [w] = penStyle(pen.t, z, 60), r = Math.max(.6, w) / 2 * k;
      ctx.fillStyle = inkFor(i)(pen.c); ctx.globalAlpha = .55;
      ctx.beginPath(); ctx.arc(x * k, y * k, r, 0, 7); ctx.fill();
      ctx.globalAlpha = .5; ctx.strokeStyle = SEL_C; ctx.beginPath(); ctx.arc(x * k, y * k, r + 3 * k, 0, 7); ctx.stroke();
    }
    ctx.restore();
  });
  box.addEventListener('pointerleave', clr);
  box.addEventListener('pointerdown', clr, true);
}


/* ================= v1.41 하루 쪽 할 일 → 주간 요일 칸 자동 모음 (손글씨 그대로 미리보기, 두 번 쓰지 않게) ================= */
function weekTodos(nmap) {
  $('weekGrid').querySelectorAll('.wday').forEach(el => {
    const n = nmap.get(el.dataset.d); if (!n) return;
    const ps = n.ps || [], pi = (n.pages || []).findIndex((_, k) => ptype(ps[k]) === 'daily'); if (pi < 0) return;
    const w = cleanWs(n.ws)[pi] || {}, st = n.pages[pi] || [], items = [];
    for (let r = 0; r < 9; r++) {
      const ss = rowStrokes(st, r), rt = w['r' + r] && rtById(w['r' + r]);
      if (ss.length || w['c' + r] || rt || w['kt' + r]) items.push({r, ss, rt, kt: w['kt' + r], c: w['c' + r] || 0});
    }
    if (!items.length) return;
    const done = items.filter(x => x.c === 1).length, wb = el.querySelector('.wb');
    wb.querySelector('canvas.wthumb')?.remove();                 // 같은 데일리 쪽을 두 번 보여 주지 않음
    const box = document.createElement('div'); box.className = 'wtodo';
    box.setAttribute('aria-label', `데일리 할 일 ${items.length}개 중 ${done}개 완료`);
    box.innerHTML = `<div class="wtl">할 일 <b>${done}/${items.length}</b>${done === items.length && document.documentElement.dataset.dv === 'sian' ? '<em class="wtAll"> · 다 끝냄</em>' : ''}</div>` + items.map(x =>
      `<div class="wtr s${x.c}" title="${WT_NAME[x.c] || '아직'}"><i role="button" tabindex="0" data-r="${x.r}" data-pi="${pi}" aria-label="${WT_NAME[x.c] || '아직'} · 눌러서 바꾸기">${WT_MARK[x.c] || ''}</i>`
      + (x.ss.length ? '<canvas></canvas>' : x.kt ? `<span>${esc(x.kt)}</span>` : `<span>↻ ${esc(x.rt ? x.rt.title : '')}</span>`) + '</div>').join('');
    const ev = wb.querySelector('.wm'); ev ? wb.insertBefore(box, ev) : wb.appendChild(box);
    const look = paperLook(ps[pi] || 'daily'), dp = Math.min(window.devicePixelRatio || 1, 2);
    box.querySelectorAll('.wtr').forEach((row, j) => {
      const c = row.querySelector('canvas'), x = items[j]; if (!c) return;
      const cw = Math.max(60, Math.min(220, (wb.clientWidth || 140) - 34)), k = cw / 396, y0 = DAILY_TODO_Y(x.r) - 38;
      c.width = Math.round(cw * dp); c.height = Math.round(47 * k * dp); c.style.width = cw + 'px'; c.style.height = (47 * k) + 'px';
      const ctx = c.getContext('2d'); ctx.translate(-86 * k * dp, -y0 * k * dp);
      drawAll(ctx, x.ss, k * dp, v => colorCss(v, look));
    });
  });
}


/* ================= v1.42 어느 화면이든 [뒤로]·[마지막으로 쓴 쪽] ================= */
function shortKey(k) {
  const t = kindOf(k), dt = dateOf(k);
  if (t === 'day') return `${dt.getMonth() + 1}월 ${dt.getDate()}일`;
  if (t === 'week') return `W${isoWeekNum(dt)} 주간`;
  if (t === 'month') return `${dt.getMonth() + 1}월 월간`;
  if (t === 'habit') return `${dt.getMonth() + 1}월 습관`;
  if (t === 'book') return bookNames[k] || '공책';
  return '할 일';
}
function markLast() {
  if (!cur) return;
  const i = livePage >= 0 ? livePage : 0, o = ls.get('lastWrite');
  if (o && o.k === cur && o.i === i && Date.now() - o.t < 60000) return;
  ls.set('lastWrite', {k: cur, i, t: Date.now()});
}
function lastWrite() { const o = ls.get('lastWrite'); return o && (o.k === 'todo' || validKey(o.k)) ? o : null; }
async function goLast() {
  const o = lastWrite(); if (!o) return;
  if (cur !== o.k) await openNote(o.k);
  requestAnimationFrame(() => {
    const sh = document.querySelector(`#note .sheet[data-i="${o.i}"]`); if (!sh) return;
    const top = sh.getBoundingClientRect().top + window.scrollY - (($('nhead') || {}).offsetHeight || 0) - 8;
    window.scrollTo({top: Math.max(0, top), behavior: 'smooth'});
  });
}
async function goBack() {
  const k = navStack.pop(); if (!k) return navChips();
  navPopping = true; try { await openNote(k); } finally { navPopping = false; }
}
function navChips() {
  const b = $('navBack'), l = $('navLast'), f = $('calLast'), o = lastWrite();
  const prev = navStack[navStack.length - 1];
  if (b) { b.hidden = !cur || !prev; if (prev) { b.querySelector('span').textContent = shortKey(prev); b.title = `${keyLabel(prev)}(으)로 돌아가기`; } }
  const page = o ? ` · ${o.i + 1}쪽` : '';
  if (l) { l.hidden = !cur || !o || o.k === cur || o.k === prev; if (o) { l.querySelector('span').textContent = '마지막으로 쓴 쪽'; l.title = `마지막으로 쓴 쪽: ${keyLabel(o.k)}${page}`; } }
  if (f) { f.hidden = !!cur || !o; if (o) { f.querySelector('span').innerHTML = `마지막으로 쓴 쪽 <b>${esc(shortKey(o.k))}${page}</b>`; f.title = `${keyLabel(o.k)}${page} 열기`; } }
}
$('navBack')?.addEventListener('click', goBack);
$('navLast')?.addEventListener('click', goLast);
$('calLast')?.addEventListener('click', goLast);
navChips();


/* ================= v1.43 단축키와 단축키 목록 (Cmd-/ 또는 ?) — 모든 단축키는 화면 버튼으로도 됨, Safari와 겹치는 Cmd-W·T·N·L은 쓰지 않음 ================= */
const KEYS = [
  ['어디서나', [['⌘ /', '단축키 목록 열기'], ['?', '단축키 목록 열기'], ['T', '오늘로 가기'], ['⌘ ← / ⌘ →', '이전·다음 (달·주·하루, 노트에선 이전·다음 플래너)']]],
  ['쓰는 화면', [['P', '펜으로 돌아가기'], ['E', '획 지우개'], ['L', '올가미'], ['⌘ Z', '되돌리기'], ['⇧ ⌘ Z', '다시 하기'], ['Esc', '열린 창 닫기']]],
  ['손가락', [['두 손가락 한 번 톡 (설정에서 바꾸거나 끔)', '되돌리기'], ['되돌린 뒤 알림 띠의 [다시 하기]', '다시 하기']]]];
function keysOpen() {
  const d = $('keysDlg'); if (!d) return;
  $('keysBody').innerHTML = KEYS.map(([h, rows]) => `<h3>${h}</h3><dl>${rows.map(([k, v]) => `<dt>${/손가락/.test(k) ? k : k.split(' ').map(x => x === '/' ? x : `<kbd>${x}</kbd>`).join(' ')}</dt><dd>${v}</dd>`).join('')}</dl>`).join('');
  if (!d.open) d.showModal();
}
$('keysClose')?.addEventListener('click', () => $('keysDlg').close());
$('keysBtn')?.addEventListener('click', () => { $('settings')?.open && $('settings').close(); keysOpen(); });
document.addEventListener('keydown', e => {
  if (e.defaultPrevented || e.isComposing || e.target.closest?.('input,textarea,select,[contenteditable]')) return;
  if (document.querySelector('dialog[open]:not(#keysDlg)')) return;            // 다른 창이 열려 있으면 그 창이 키를 받음
  const mod = e.metaKey || e.ctrlKey, k = e.key;
  if ((mod && k === '/') || (!mod && k === '?')) { e.preventDefault(); keysOpen(); return; }
  if ($('keysDlg')?.open) return;
  if (mod && (k === 'ArrowLeft' || k === 'ArrowRight')) {
    e.preventDefault(); const dir = k === 'ArrowLeft' ? -1 : 1;
    if (!$('note').hidden) document.querySelector(`#pnav .pstep[data-step="${dir}"]`)?.click();
    else $(dir < 0 ? 'prev' : 'next')?.click();
    return;
  }
  if (mod || e.altKey) return;
  const c = k.toLowerCase();
  if (c === 't') { e.preventDefault(); if (!$('note').hidden) closeNote().then(() => $('today').click()); else $('today').click(); return; }
  if ($('note').hidden) return;
  if (c === 'p') { e.preventDefault(); document.querySelector(`#types button[data-t="${pen.t}"]`)?.click(); }
  else if (c === 'e') { e.preventDefault(); $('eraser')?.click(); }
  else if (c === 'l') { e.preventDefault(); $('lasso')?.click(); }
});

/* ================= v1.47 내보내기 창: 세 가지 이름(다시 고칠 수 있는 파일·PDF·그림) + 미리보기 + 'N쪽 모두 포함' ================= */
var expKind = 'json', expImgs = [], expBusy = 0;
function expFree() { expImgs.forEach(x => URL.revokeObjectURL(x.url)); expImgs = []; }
async function expOpen() {
  const d = $('expDlg'); if (!d) return;
  if (!cur) expKind = 'json';
  if (!expOpen.keep) expRange = 'page'; expOpen.keep = false;
  $('expTitle').textContent = cur ? `내보내기 · ${keyLabel(cur)}` : '내보내기';
  d.querySelectorAll('.expopt').forEach(b => { const need = b.dataset.k !== 'json'; b.disabled = need && !cur; });
  expFree(); expRender(); if (!d.open) d.showModal();
  if (cur) {
    const job = ++expBusy; expN = null;
    $('expPrev').innerHTML = `<p class="expwait">미리보기를 만드는 중이에요…</p>`;
    const list = await expPages(); if (job !== expBusy) return;   // v1.72 기간
    expN = list.length;
    const long = expN > 3;   // v1.74 긴 기간: 진행 막대와 [취소]
    $('expPrev').innerHTML = long ? `<div class="expprog"><p class="expwait">${expN}쪽 중 <b id="expProgN">0</b>쪽 만들었어요…</p><progress id="expProgBar" max="${expN}" value="0"></progress><button type="button" class="ghost" id="expProgStop">취소</button></div>` : `<p class="expwait">${expN}쪽 미리보기를 만드는 중이에요…</p>`;
    $('expProgStop')?.addEventListener('click', () => { expBusy++; expRange = 'page'; expOpen.keep = true; expOpen(); flashStat('긴 기간 내보내기를 멈추고 이 쪽으로 돌아왔어요'); });
    const out = [];
    for (let j = 0; j < list.length; j++) { if (long) { const nb = $('expProgN'), pb = $('expProgBar'); if (nb) nb.textContent = j; if (pb) pb.value = j; } const x = list[j], blob = await renderPng(x.p, x.ps, x.d, x.ws, expS(), expTpl()); if (job !== expBusy) return; out.push({blob, url: URL.createObjectURL(blob), i: j, cap: x.cap}); }
    expImgs = out; expRender();
  }
}
async function expNoteCount() { try { const all = await idb.all('notes'); const set = new Set(all.map(n => n.d)); if (cur) set.add(cur); return set.size; } catch (e) { return 0; } }
async function expRender() {
  const d = $('expDlg'); if (!d) return;
  d.querySelectorAll('.expopt').forEach(b => { const on = b.dataset.k === expKind; b.classList.toggle('on', on); b.setAttribute('aria-checked', on ? 'true' : 'false'); });
  const n = cur ? (expN ?? pages.length) : 0, pv = $('expPrev'), sum = $('expSum'), go = $('expGo');
  { const m = $('expMore'); if (m) m.hidden = expKind === 'json'; expMoreUI(); }
  if (expKind === 'json') {
    const c = await expNoteCount(); if (expKind !== 'json') return;
    pv.innerHTML = `<div class="expjson"><b>${c}</b><span>노트 모두</span><small>손글씨는 획 그대로 들어가서, 다시 가져오면 이어서 고칠 수 있어요</small></div>`;
    sum.innerHTML = `노트 <b>${c}개</b>를 모두 넣어요 · <code>.json</code>`; go.textContent = '파일 내보내기';
  } else {
    if (expImgs.length === n && n) pv.innerHTML = expImgs.map(x => `<figure><img src="${x.url}" alt="${esc(x.cap || x.i + 1 + '쪽')} 미리보기"><figcaption>${esc(x.cap || x.i + 1 + '쪽')}</figcaption></figure>`).join('');
    const mb = expImgs.length === n && n ? ` · 약 ${Math.max(0.1, expImgs.reduce((t, x) => t + x.blob.size, 0) / 1048576).toFixed(1)}MB` : '';
    sum.innerHTML = (expKind === 'pdf' ? `<b>${n}쪽 모두</b> 포함돼요 · 인쇄 창에서 'PDF로 저장'을 고르세요` : `<b>${n}쪽 모두</b> 포함돼요 · 쪽마다 그림 파일(PNG) 1개`) + mb;
    go.textContent = expKind === 'pdf' ? 'PDF 만들기' : '그림 내보내기';
  }
  go.disabled = expKind !== 'json' && expImgs.length !== n;
}
function expPdf() {
  let area = $('printArea'); if (area) area.remove();
  area = document.createElement('div'); area.id = 'printArea';
  area.innerHTML = expImgs.map(x => `<img src="${x.url}" alt="">`).join('');
  document.body.appendChild(area); document.body.classList.add('printing');
  const t0 = document.title; document.title = expName();   // v1.71 PDF로 저장할 때 파일 이름
  const done = () => { document.title = t0; document.body.classList.remove('printing'); area.remove(); window.removeEventListener('afterprint', done); expFree(); };
  window.addEventListener('afterprint', done);
  window.print();
  setTimeout(() => { if (document.body.classList.contains('printing') && !matchMedia('print').matches) done(); }, 60000);
}
async function expPng() {
  const base = expName(), files = expImgs.map(x => new File([x.blob], `${base}${expImgs.length > 1 ? `_${x.i + 1}쪽` : ''}.png`, {type: 'image/png'}));
  try { if (navigator.canShare && navigator.canShare({files})) { await navigator.share({files, title: base}); return true; } } catch (e) { if (e && e.name === 'AbortError') return false; }
  for (const f of files) { const a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 10000); await new Promise(r => setTimeout(r, 400)); }
  return true;
}
$('expDlg')?.addEventListener('click', e => { const b = e.target.closest('.expopt'); if (b && !b.disabled) { expKind = b.dataset.k; expRender(); } });
$('expClose')?.addEventListener('click', () => $('expDlg').close());
$('expDlg')?.addEventListener('close', () => { expBusy++; if (!document.body.classList.contains('printing')) expFree(); });
$('expGo')?.addEventListener('click', async () => {
  if (expKind === 'json') { await exportBackup(); flashStat('다시 고칠 수 있는 파일로 내보냈어요'); $('expDlg').close(); return; }
  if (expKind === 'pdf') { $('expDlg').close(); expPdf(); return; }
  if (await expPng()) { flashStat(`그림 ${expImgs.length}개를 내보냈어요`); $('expDlg').close(); }
});
$('expOpen')?.addEventListener('click', () => expOpen());
$('expFromSet')?.addEventListener('click', () => { document.querySelector('dialog[open]')?.close(); expOpen(); });

/* v1.48 색 고르기: 이 쪽에서 쓴 색 줄 + 색 버튼 길게 누르면 바로 전 색 */
var lastC, prevC = ls.get('prevColor');   // lastC는 초기화하지 않음 (앞서 penUI가 넣은 값 유지)
function pageInView() {
  const ss = sheets(); let i = 0;
  for (let k = 0; k < ss.length; k++) if (ss[k].getBoundingClientRect().top <= window.innerHeight / 2) i = k;
  return ss[i] ? +ss[i].dataset.i : 0;
}
function pageColorsRender() {
  let el = $('pageColors');
  if (!el) { el = document.createElement('div'); el.id = 'pageColors'; el.className = 'pagecolors'; }
  $('flyColors').appendChild(el);
  const pg = (cur && pages[pageInView()]) || [], seen = [];
  for (const s of pg) { if (typeOf(s) === 5) continue; const c = s[0]; if (!seen.includes(c)) seen.push(c); if (seen.length >= 8) break; }
  const hint = prevC != null && prevC !== pen.c ? `<p class="pchint">색 버튼을 길게 누르면 바로 전 색 <b style="background:${swatchBg(prevC)}"></b>으로 돌아가요</p>` : '';
  el.innerHTML = `<button class="pcdrop" id="dropBtn" type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 4l5 5-2 2-1-1-7 7H7v-3l7-7-1-1z"/><path d="M4 20l3-3"/></svg>종이에서 색 가져오기</button>` + (seen.length ? `<p class="pclab">이 쪽에서 쓴 색</p><div class="pcrow">${seen.map(c => `<button class="sw${!erasing && c === pen.c ? ' on' : ''}" data-c="${c}" aria-label="이 쪽에서 쓴 색"><b style="background:${swatchBg(c)}"></b></button>`).join('')}</div>${hint}` : hint);
}
document.addEventListener('click', e => {
  const b = e.target.closest('#pageColors button[data-c]'); if (!b) return;
  pen.c = +b.dataset.c; erasing = false; renderSwatches(); penUI(); flyClose();
});
{
  let lpT = 0, lpDone = false;
  const cb = $('colorBtn');
  cb.addEventListener('pointerdown', () => { lpDone = false; clearTimeout(lpT); lpT = setTimeout(() => {
    if (prevC == null || prevC === pen.c) { flashStat('바로 전 색이 없어요'); lpDone = true; return; }
    pen.c = prevC; erasing = false; lpDone = true; if (flyPanel) flyClose(); renderSwatches(); penUI(); flashStat('바로 전 색으로 바꿨어요');
  }, 550); });
  ['pointerup', 'pointerleave', 'pointercancel'].forEach(t => cb.addEventListener(t, () => clearTimeout(lpT)));
  cb.addEventListener('click', e => { if (lpDone) { lpDone = false; e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  cb.addEventListener('contextmenu', e => e.preventDefault());
}

/* v1.49 손동작 알리기: 튜토리얼 대신 느린 방법을 쓸 때 한 문장 팁 (하루 1개, 팁마다 3번까지, 손동작을 한 번 쓰면 다시 안 띄움, 쓰는 중엔 안 띄움) */
function gTip(id, msg) {
  if (ls.get('gTips') === 0 || live || palm.penDown) return;
  const st = ls.get('tipSt') || {}, day = new Date().toDateString(), t = st[id] || {n: 0, used: false};
  if (t.used || t.n >= 3 || st.day === day) return;
  t.n++; st[id] = t; st.day = day; ls.set('tipSt', st);
  $('gTipMsg').textContent = msg; $('gTip').hidden = false;
  clearTimeout(gTip.t); gTip.t = setTimeout(() => { $('gTip').hidden = true; }, 7000);
}
function gUsed(id) {
  const st = ls.get('tipSt') || {}; if (st[id] && st[id].used) return;
  st[id] = {...(st[id] || {n: 0}), used: true}; ls.set('tipSt', st); $('gTip').hidden = true;
}
$('gTipOk').onclick = () => { $('gTip').hidden = true; };

/* v1.50 왼손 편집: 한 설정으로 일정·메모 패널, 붙은 도구 상자, 선택 메뉴를 한꺼번에 반대로 (처음엔 묻지 않음, 오른손 기본) */
function handL() { return ls.get('hand') === 'left'; }
function handApply() { document.documentElement.dataset.hand = handL() ? 'left' : 'right'; const h = $('inkHand'); if (h) h.value = handL() ? 'left' : 'right'; }
handApply();
$('inkHand').onchange = e => {
  const was = handL(), now = e.target.value === 'left'; if (was === now) return;
  ls.set('hand', now ? 'left' : 'right'); handApply();
  if (palSt.d === 'left' || palSt.d === 'right') palSt.d = palSt.d === 'left' ? 'right' : 'left';     // 옆에 붙은 도구 상자도 반대쪽으로
  else if (!palDock() && palSt.x != null) palSt.x = Math.max(0, window.innerWidth - palSt.x - pal.offsetWidth);
  flyClose(); palApply(); palSave();
  flashStat(now ? '왼손 편집으로 바꿨어요' : '오른손 편집으로 바꿨어요');
};

/* v1.52 C12 종이에서 잘 안 보이는 색: 처음 고를 때 한 줄 안내만 (막지 않음, 같은 색은 다시 안내 안 함) */
function inkWarn() {
  try {
    if (!cur || erasing) return;
    const look = paperLook(papers[pageInView()] || '');
    const rgb = h => { const m = /^#([0-9a-f]{6})$/i.exec(h); if (!m) return null; const n = parseInt(m[1], 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
    const a = rgb(colorCss(pen.c, look)), b = rgb(look.bg); if (!a || !b) return;
    const L = c => { const v = c.map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
    const la = L(a), lb = L(b), ratio = (Math.max(la, lb) + .05) / (Math.min(la, lb) + .05);
    if (ratio >= 1.5) return;
    const seen = ls.get('inkWarned') || []; if (seen.includes(pen.c)) return;
    ls.set('inkWarned', [...seen, pen.c].slice(-40));
    flashStat('이 색은 지금 종이에서 잘 안 보여요 · 그대로 써도 돼요');
  } catch (e) {}
}

/* v1.53 C12 스포이드: 캔버스 안에서만, 누른 자리에서 가장 가까운 획의 색을 펜 색으로 */
var dropper = false;
document.addEventListener('click', e => {
  if (!e.target.closest('#dropBtn')) return;
  dropper = true; document.body.classList.add('dropping'); flyClose();
  flashStat('색을 가져올 획을 눌러 주세요');
});
function dropPick(i, p) {
  dropper = false; document.body.classList.remove('dropping');
  let best = null, bd = 16 * 16;
  for (const s of pages[i] || []) {
    const t = typeOf(s);
    for (let k = 2; k + 1 < s.length; k += t === 5 ? 99999 : 3) { const dx = s[k] - p[0], dy = s[k + 1] - p[1], d = dx * dx + dy * dy; if (d < bd) { bd = d; best = s; } }
  }
  if (!best) { flashStat('그 자리에 획이 없어서 색을 그대로 뒀어요'); return; }
  pen.c = best[0]; erasing = false; renderSwatches(); penUI();
  dropToast(best);   // v1.60 기본은 '이 색만', 토스트의 [이 펜 그대로]를 누르면 펜 종류·굵기까지
}
let dropT = 0;
function dropToast(s) {
  const t = $('dropToast'), b = $('dropPen'), ty = typeOf(s);
  if (!t) { flashStat('그 획의 색을 가져왔어요'); return; }
  $('uToast').hidden = true;
  $('dropMsg').textContent = '이 색만 가져왔어요';
  b.hidden = ty === 5 || (ty === pen.t && sizeOf(s) === pen.z[zIdx(ty)]);   // 도장이거나 이미 같은 펜이면 버튼 없음
  b.onclick = () => {
    pen.t = ty; pen.z[zIdx(ty)] = sizeOf(s); erasing = false; stampSel = -1; if (lassoOn) $('lasso').click();
    penUI(); t.hidden = true; flashStat('그 획의 펜과 굵기까지 그대로 가져왔어요');
  };
  t.hidden = false; clearTimeout(dropT); dropT = setTimeout(() => { t.hidden = true; }, 5000);
}

/* v1.54 펜만 쓰기 설정 (시안: 상태_펜만쓰기켜짐·팝업_펜만쓰기) — 자동(기본)·켬·끔, 펜을 안 쓰면 자동 해제 15분(기본)·30분·안 함 */
{
  const mode = () => ['auto', 'on', 'off'].includes(ls.get('penMode')) ? ls.get('penMode') : 'auto';
  const rel = () => [0, 15, 30].includes(ls.get('penRelease')) ? ls.get('penRelease') : 15;
  let lastPen = Date.now();
  const chip = $('penOnly');
  const apply = () => {
    const m = mode();
    if (m === 'off') { chip.hidden = true; document.body.classList.remove('hand'); }
    else { if (m === 'on' && !ls.get('penSeen')) ls.set('penSeen', 1); chip.click(); chip.click(); }   // 두 번 눌러 상태는 그대로, 표시만 다시 그림
    $('penModeSeg')?.querySelectorAll('[data-pm]').forEach(b => b.classList.toggle('on', b.dataset.pm === m));
    $('penRelSeg')?.querySelectorAll('[data-pr]').forEach(b => b.classList.toggle('on', +b.dataset.pr === rel()));
    if ($('penRelRow')) $('penRelRow').hidden = $('penRelSeg').hidden = m !== 'auto';
  };
  box.addEventListener('pointerdown', e => {
    if (e.pointerType === 'pen') { lastPen = Date.now(); return; }
    if (e.pointerType !== 'touch' || mode() !== 'auto' || handOn || !ls.get('penSeen') || !rel()) return;
    if (Date.now() - lastPen >= rel() * 60000) { chip.click(); flashStat(`펜을 ${rel()}분 쓰지 않아서 손가락으로도 쓸 수 있게 했어요`); }
  }, true);
  $('penModeSeg')?.addEventListener('click', e => { const b = e.target.closest('[data-pm]'); if (!b) return; ls.set('penMode', b.dataset.pm); if (b.dataset.pm !== 'off' && handOn) chip.click(); apply(); flashStat(b.dataset.pm === 'off' ? '손가락으로도 쓰도록 바꿨어요' : b.dataset.pm === 'on' ? '언제나 펜으로만 써요' : '펜이 닿으면 펜만 쓰기를 켜요'); });
  $('penRelSeg')?.addEventListener('click', e => { const b = e.target.closest('[data-pr]'); if (!b) return; ls.set('penRelease', +b.dataset.pr); apply(); });
  apply();
}

/* v1.55 설정 › 펜슬·필기 › 지우개 (시안: 설정_쓰기_지우개·팝업_지우개설정) — 기본 획 단위, 형광펜만 지우기 끔, 펜 떼면 펜으로 켬 */
{
  const a = $('setHlOnly'), b = $('setEraseOnce');
  const sync = () => { if (a) a.checked = hlOnly; if (b) b.checked = eraseOnce; };
  a?.addEventListener('change', () => { hlOnly = a.checked; ls.set('hlOnly', hlOnly ? 1 : 0); penUI(); });
  b?.addEventListener('change', () => { eraseOnce = b.checked; ls.set('eraseOnce', eraseOnce ? 1 : 0); penUI(); });
  $('settings')?.addEventListener('toggle', sync); new MutationObserver(sync).observe($('settings'), {attributes: true, attributeFilter: ['open']});
  sync();
}

/* v1.57 설정 › 디자인 › 주 시작 요일 (월요일 기본) — 화면 달력·데일리/주간 작은 달력·연간 보기. 월간 플래너 종이는 이미 쓴 글씨 자리가 어긋나지 않게 그대로 */
{
  const seg = $('weekStartSeg');
  const paint = () => seg?.querySelectorAll('[data-ws]').forEach(b => b.classList.toggle('on', b.dataset.ws === (monFirst() ? 'mon' : 'sun')));
  seg?.addEventListener('click', e => { const b = e.target.closest('[data-ws]'); if (!b) return; ls.set('weekStart', b.dataset.ws); paint(); try { renderCal(); } catch {} try { if (cur) sizeSheets(); else refreshView(); } catch {} flashStat(b.dataset.ws === 'mon' ? '달력을 월요일부터 보여 줘요' : '달력을 일요일부터 보여 줘요'); });
  paint();
}

/* ================= v1.58 주간 할 일: 줄 왼쪽 톡 ○→✓→→ · 지난 할 일 한꺼번에 [모두 오늘로][모두 버리기] (자동 이월 없음) ================= */
const WT_NAME = ['아직', '완료', '다음 날로 넘김', '버림'], WT_MARK = ['', '✓', '→', '×'];
// 하루 노트 n의 데일리 pi쪽 r번째 줄 글씨를 toKey 날의 데일리 빈 줄로 복사. 성공하면 {r2}, 아니면 메시지 문자열
async function copyTodoRow(n, pi, r, toKey) {
  const from = rowStrokes(n.pages[pi] || [], r), dt = parse(toKey), lab = `${dt.getMonth() + 1}/${dt.getDate()}`;
  if (!from.length) return null;                                   // 반복 할 일처럼 손글씨가 없는 줄은 표시만 바꿈
  const t = await idb.get('notes', toKey).catch(() => null);
  const blank = !t || (!(t.ps || []).length && (t.pages || []).every(p => !p.length));
  const pg = blank ? [[]] : t.pages.map(p => p.slice()), ps = blank ? [paperVal('daily', pcolor(defPaper()))] : (t.ps || []).slice(), ws = blank ? [{}] : cleanWs(t.ws);
  const ti = pg.findIndex((_, k) => ptype(ps[k]) === 'daily');
  if (ti < 0) return `${lab} 노트에 데일리 서식이 없어 넘기지 못했어요`;
  const w = ws[ti] || {};
  let r2 = -1; for (let q = 0; q < 9; q++) if (!w['c' + q] && !w['r' + q] && !rowStrokes(pg[ti], q).length) { r2 = q; break; }
  if (r2 < 0) return `${lab} 할 일 칸이 꽉 찼어요`;
  const dy = DAILY_TODO_Y(r2) - DAILY_TODO_Y(r);
  pg[ti].push(...from.map(s => tStroke(s, 1, 0, 0, 0, dy)));
  while (ws.length < pg.length) ws.push({});
  await idb.put('notes', summarize({d: toKey, pages: pg, ps, ws, t: t?.t || '', u: Date.now(), synced: false, fid: t?.fid}));
  return {r2};
}
// 넘김을 되돌릴 때: 옮겨 둔 줄의 글씨가 그대로면 지움(손댄 줄은 남김)
async function uncopyTodoRow(n, pi, r, mv) {
  const diff = Math.floor(mv / 10), r2 = mv % 10 - 1; if (diff < 1 || r2 < 0) return;
  const toKey = addDays(n.d, diff), t = await idb.get('notes', toKey).catch(() => null); if (!t) return;
  const ti = (t.pages || []).findIndex((_, k) => ptype((t.ps || [])[k]) === 'daily'); if (ti < 0) return;
  const dy = DAILY_TODO_Y(r2) - DAILY_TODO_Y(r), want = new Set(rowStrokes(n.pages[pi] || [], r).map(s => JSON.stringify(tStroke(s, 1, 0, 0, 0, dy))));
  const pg = t.pages.map(p => p.slice()), keep = pg[ti].filter(s => !want.has(JSON.stringify(s)));
  if (keep.length === pg[ti].length) return;
  pg[ti] = keep;
  await idb.put('notes', summarize({...t, pages: pg, ws: cleanWs(t.ws), u: Date.now(), synced: false}));
}
async function saveWs(n, ws) { await idb.put('notes', summarize({...n, ws, u: Date.now(), synced: false})); syncSoon(1500); }
let wtBusy = false;
async function weekCycle(d, pi, r) {
  if (wtBusy) return; wtBusy = true;
  try {
    const n = await idb.get('notes', d).catch(() => null); if (!n) return;
    const ws = cleanWs(n.ws); while (ws.length < (n.pages || []).length) ws.push({});
    const w = ws[pi] = {...(ws[pi] || {})}, c = w['c' + r] || 0;
    if (c === 0) { w['c' + r] = 1; flashStat('완료로 표시했어요'); }
    else if (c === 1) {
      const to = addDays(d, 1), res = await copyTodoRow(n, pi, r, to);
      if (typeof res === 'string') { flashStat(res); return; }
      w['c' + r] = 2; if (res) w['cm' + r] = 10 + res.r2 + 1; else delete w['cm' + r];
      const dt = parse(to); flashStat(res ? `${dt.getMonth() + 1}/${dt.getDate()} 할 일 ${res.r2 + 1}번째 줄로 넘겼어요` : '다음 날로 넘김 표시했어요');
    } else {
      if (c === 2 && w['cm' + r]) await uncopyTodoRow(n, pi, r, w['cm' + r]);
      delete w['c' + r]; delete w['cm' + r]; flashStat(c === 2 ? '넘김을 되돌렸어요' : '다시 할 일로 돌렸어요');
    }
    await saveWs(n, ws);
  } finally { wtBusy = false; if (viewMode === 'week') renderWeek(); }
}
$('weekGrid').addEventListener('click', e => {
  const b = e.target.closest('.wtr i[data-r]'); if (!b) return;
  e.stopPropagation(); e.preventDefault();
  weekCycle(b.closest('.wday').dataset.d, +b.dataset.pi, +b.dataset.r);
}, true);
$('weekGrid').addEventListener('keydown', e => {
  const b = e.target.closest('.wtr i[data-r]'); if (!b || (e.key !== 'Enter' && e.key !== ' ')) return;
  e.stopPropagation(); e.preventDefault();
  weekCycle(b.closest('.wday').dataset.d, +b.dataset.pi, +b.dataset.r);
}, true);
// 이 주에서 오늘보다 앞선 날의 아직(○) 할 일
function pastTodos(nmap, days) {
  const today = ymd(new Date()), out = [];
  days.forEach(dd => {
    const k = ymd(dd); if (k >= today) return;
    const n = nmap.get(k); if (!n) return;
    const ps = n.ps || [], ws = cleanWs(n.ws);
    (n.pages || []).forEach((pg, pi) => {
      if (ptype(ps[pi]) !== 'daily') return;
      const w = ws[pi] || {};
      for (let r = 0; r < 9; r++) if (!w['c' + r] && (rowStrokes(pg, r).length || w['r' + r])) out.push({d: k, pi, r});
    });
  });
  return out;
}
function weekPast(nmap, days) {
  let bar = $('weekPast');
  if (!bar) { bar = document.createElement('div'); bar.id = 'weekPast'; bar.className = 'wpast'; $('weekGrid').before(bar); }
  const list = pastTodos(nmap, days);
  bar.hidden = !list.length;
  if (!list.length) { bar.innerHTML = ''; return; }
  bar.innerHTML = `<span>지난 할 일 <b>${list.length}개</b>가 남았어요</span><button type="button" data-wp="today">모두 오늘로</button><button type="button" data-wp="drop">모두 버리기</button>`;
  bar.onclick = e => { const b = e.target.closest('button[data-wp]'); if (b) pastAll(b.dataset.wp, list); };
}
async function pastAll(kind, list) {
  if (wtBusy || !list.length) return; wtBusy = true;
  let moved = 0, skipped = '';
  try {
    const today = ymd(new Date()), byDay = new Map();
    list.forEach(x => { if (!byDay.has(x.d)) byDay.set(x.d, []); byDay.get(x.d).push(x); });
    for (const [d, xs] of byDay) {
      const n = await idb.get('notes', d).catch(() => null); if (!n) continue;
      const ws = cleanWs(n.ws); while (ws.length < (n.pages || []).length) ws.push({});
      for (const x of xs) {
        const w = ws[x.pi] = {...(ws[x.pi] || {})}; if (w['c' + x.r]) continue;
        if (kind === 'drop') { w['c' + x.r] = 3; moved++; continue; }
        const res = await copyTodoRow(n, x.pi, x.r, today);
        if (typeof res === 'string') { skipped = res; break; }
        const diff = Math.round((parse(today) - parse(d)) / 864e5);
        w['c' + x.r] = 2; if (res && diff >= 1 && diff <= 9) w['cm' + x.r] = diff * 10 + res.r2 + 1; else delete w['cm' + x.r];
        moved++;
      }
      await saveWs(n, ws);
      if (skipped) break;
    }
    flashStat(kind === 'drop' ? `지난 할 일 ${moved}개를 버림으로 표시했어요 · 줄 왼쪽을 누르면 되돌릴 수 있어요`
      : `지난 할 일 ${moved}개를 오늘로 옮겼어요${skipped ? ' · ' + skipped : ''}`);
  } finally { wtBusy = false; if (viewMode === 'week') renderWeek(); }
}

/* ================= v1.59 설정 › 펜슬·필기 › 펜 색 개수: 기본 6색(기본) / 12색. 늘어난 6색은 사용자 색 인코딩이라 예전 버전 기기에서도 같은 색 ================= */
{
  const EXTRA = [0x86b83a, 0x7a5cc4, 0xe0892e, 0x2a8c9c, 0xd2559a, 0x8a6248].map(h => 16 + h);
  const n12 = () => ls.get('palCount') === 12;
  const apply = () => {
    PALETTE.length = 6; if (n12()) PALETTE.push(...EXTRA);
    $('palCountSeg')?.querySelectorAll('[data-pc]').forEach(b => b.classList.toggle('on', +b.dataset.pc === (n12() ? 12 : 6)));
    renderSwatches(); penUI();
  };
  $('palCountSeg')?.addEventListener('click', e => {
    const b = e.target.closest('[data-pc]'); if (!b) return;
    ls.set('palCount', +b.dataset.pc); apply();
    flashStat(+b.dataset.pc === 12 ? '펜 색을 12개로 늘렸어요 · 연두·보라·주황·청록·분홍·갈색' : '펜 색을 기본 6개로 돌렸어요');
  });
  apply();
}

/* ================= v1.61 설정 › 디자인 › 어두운 종이에서 색: 그대로(기본) / 밝은 짝 색 ================= */
{
  const apply = () => {
    $('darkPairSeg')?.querySelectorAll('[data-dp]').forEach(b => b.classList.toggle('on', +b.dataset.dp === (darkPair ? 1 : 0)));
  };
  $('darkPairSeg')?.addEventListener('click', e => {
    const b = e.target.closest('[data-dp]'); if (!b) return;
    darkPair = +b.dataset.dp === 1; ls.set('darkPair', darkPair ? 1 : 0); apply();
    if (cur && ready) buildSheets(); else if (typeof renderWeek === 'function' && viewMode === 'week') renderWeek();
    flashStat(darkPair ? '어두운 종이에서 진한 색을 밝게 보여 줘요' : '어두운 종이에서도 고른 색 그대로 보여 줘요');
  });
  apply();
}

/* ================= v1.62 필기 설정 › 되돌리기 손동작: 두 손가락 한 번 톡(기본) / 두 번 톡 · 세 손가락 톡: 다시 하기(기본) / 끔 ================= */
{
  const apply = () => {
    const tu = ls.get('tapUndo') === 2 ? 2 : 1, tr = ls.get('tapRedo') === 0 ? 0 : 1;
    $('tapUndoSeg')?.querySelectorAll('[data-tu]').forEach(b => b.classList.toggle('on', +b.dataset.tu === tu));
    $('tapRedoSeg')?.querySelectorAll('[data-tr]').forEach(b => b.classList.toggle('on', +b.dataset.tr === tr));
    const off = !ink.fingerTap; for (const id of ['tapUndoSeg', 'tapRedoSeg']) { const el = $(id); if (el) el.parentNode.style.opacity = off ? .45 : ''; }
  };
  $('tapUndoSeg')?.addEventListener('click', e => {
    const b = e.target.closest('[data-tu]'); if (!b) return;
    ls.set('tapUndo', +b.dataset.tu); apply();
    flashStat(+b.dataset.tu === 2 ? '두 손가락으로 두 번 톡 치면 되돌려요' : '두 손가락으로 한 번 톡 치면 되돌려요');
  });
  $('tapRedoSeg')?.addEventListener('click', e => {
    const b = e.target.closest('[data-tr]'); if (!b) return;
    ls.set('tapRedo', +b.dataset.tr); apply();
    flashStat(+b.dataset.tr ? '세 손가락 톡으로 다시 해요' : '세 손가락 톡은 쓰지 않아요');
  });
  $('inkFinger')?.addEventListener('change', apply);
  apply();
}

/* ================= v1.63 설정 › 펜슬·필기 › 올가미 선택 기준: 반 넘게(기본) / 거의 다 ================= */
{
  const apply = () => $('lassoMinSeg')?.querySelectorAll('[data-lm]').forEach(b => b.classList.toggle('on', +b.dataset.lm === (lassoMin() === 0.8 ? 80 : 50)));
  $('lassoMinSeg')?.addEventListener('click', e => {
    const b = e.target.closest('[data-lm]'); if (!b) return;
    ls.set('lassoMin', +b.dataset.lm); apply();
    flashStat(+b.dataset.lm === 80 ? '올가미 안에 거의 다 들어온 획만 골라요' : '올가미 안에 반 넘게 들어온 획을 골라요');
  });
  apply();
}

/* ================= v1.64 필기 설정 › 펜 뗀 직후 0.3초 동안 도구 상자 손 닿음 무시 (기본 켬) ================= */
{
  const on = () => ls.get('palGuard') !== 0; let guard = 0;
  const pal = $('palette'), chk = $('palGuardChk');
  if (chk) { chk.checked = on(); chk.onchange = e => { ls.set('palGuard', e.target.checked ? 1 : 0); flashStat(e.target.checked ? '펜 뗀 직후 도구 상자 손 닿음은 무시해요' : '펜 뗀 직후에도 도구 상자를 바로 눌러요'); }; }
  pal?.addEventListener('pointerdown', e => {
    if (on() && e.pointerType === 'touch' && performance.now() - palm.penUp < 300) { guard = performance.now(); e.preventDefault(); e.stopPropagation(); diag('펜 뗀 직후 도구 상자 손 닿음 무시'); }
  }, true);
  pal?.addEventListener('click', e => {
    if (guard && performance.now() - guard < 900) { guard = 0; e.preventDefault(); e.stopPropagation(); }
  }, true);
}

/* ================= v1.65 빈 입력칸에 펜 끝으로 톡 쳐서 들어간 '.'·',' 한 글자는 나갈 때 지움 (C9 결정) ================= */
{
  const wasEmpty = new WeakSet();
  const textLike = el => el && (el.tagName === 'TEXTAREA' || (el.tagName === 'INPUT' && /^(text|search|)$/.test(el.type || ''))) && !el.readOnly;
  document.addEventListener('focusin', e => { const el = e.target; if (textLike(el)) { if (!el.value) wasEmpty.add(el); else wasEmpty.delete(el); } }, true);
  document.addEventListener('focusout', e => {
    const el = e.target; if (!textLike(el) || !wasEmpty.has(el)) return; wasEmpty.delete(el);
    if (/^\s*[.,。、]\s*$/.test(el.value)) { el.value = ''; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); diag('빈 칸에 들어간 점 한 글자 지움'); }
  }, true);
}

/* ================= v1.66 설정 › 펜슬·필기 › 최근 색 순서: 고른 순서(기본) / 쓸 때마다 앞으로 ================= */
{
  const apply = () => $('recentOrderSeg')?.querySelectorAll('[data-ro]').forEach(b => b.classList.toggle('on', b.dataset.ro === (ls.get('recentOrder') === 'use' ? 'use' : 'pick')));
  $('recentOrderSeg')?.addEventListener('click', e => {
    const b = e.target.closest('[data-ro]'); if (!b) return;
    ls.set('recentOrder', b.dataset.ro); apply();
    flashStat(b.dataset.ro === 'use' ? '직접 고른 색은 쓸 때마다 맨 앞으로 와요' : '직접 고른 색은 고른 순서대로 둬요');
  });
  apply();
}

/* ================= v1.67 설정 › 디자인 › 첫 화면: 달력(기본) / 이번 주 / 오늘 하루 / 마지막 쓴 쪽 ================= */
{
  const st = () => ['week', 'day', 'last', 'view'].includes(ls.get('startView')) ? ls.get('startView') : 'cal';
  const apply = () => $('startSeg')?.querySelectorAll('[data-st]').forEach(b => b.classList.toggle('on', b.dataset.st === st()));
  $('startSeg')?.addEventListener('click', e => {
    const b = e.target.closest('[data-st]'); if (!b) return;
    ls.set('startView', b.dataset.st); apply();
    flashStat({cal: '앱을 열면 달력이 먼저 보여요', week: '앱을 열면 이번 주 주간 플래너가 열려요', day: '앱을 열면 오늘 하루 쪽이 열려요', last: '앱을 열면 마지막으로 쓴 쪽이 열려요', view: '앱을 열면 마지막으로 보던 쪽과 위치가 다시 열려요'}[b.dataset.st]);
  });
  apply();
  if (!location.hash && !cur) {   // 링크·새로 고침으로 연 쪽은 건드리지 않음
    const now = new Date(); now.setHours(0, 0, 0, 0);
    const k = st() === 'week' ? weekKey(now) : st() === 'day' ? ymd(now) : st() === 'last' ? lastWrite()?.k : null;
    if (st() === 'view') vsRestore().catch(err => diag('마지막 위치 열기 실패 ' + err));   // v2.1 최종 C13-d
    else if (k && (k === 'todo' || validKey(k))) openNote(k).catch(err => diag('첫 화면 열기 실패 ' + err));
  }
}

/* ================= v1.69 뒤로(달력으로) 단추를 길게 누르면 지나온 쪽 목록 (이번에 연 쪽 최근 8개) ================= */
{
  const trail = [], bb = $('back');
  const rec = () => { const m = location.hash.match(/^#d-(.+)$/); if (!m || !validKey(m[1])) return; const k = m[1], i = trail.indexOf(k); if (i >= 0) trail.splice(i, 1); trail.unshift(k); if (trail.length > 12) trail.pop(); };
  window.addEventListener('hashchange', rec); rec();
  const menu = document.createElement('div'); menu.id = 'trailMenu'; menu.className = 'trailmenu'; menu.hidden = true; menu.setAttribute('role', 'menu'); document.body.appendChild(menu);
  const close = () => { menu.hidden = true; };
  const show = () => {
    const list = trail.filter(k => k !== cur).slice(0, 8);
    if (!list.length) { flashStat('지나온 쪽이 아직 없어요'); return; }
    menu.innerHTML = '<p>지나온 쪽</p>' + list.map(k => `<button type="button" role="menuitem" data-k="${esc(k)}">${esc(keyLabel(k))}</button>`).join('');
    const r = bb.getBoundingClientRect(); menu.style.left = Math.max(8, r.left) + 'px'; menu.style.top = (r.bottom + 6) + 'px'; menu.hidden = false;
  };
  let lpT = 0, lpDone = false;
  bb.addEventListener('pointerdown', () => { lpDone = false; clearTimeout(lpT); lpT = setTimeout(() => { lpDone = true; show(); }, 550); });
  ['pointerup', 'pointerleave', 'pointercancel'].forEach(t => bb.addEventListener(t, () => clearTimeout(lpT)));
  bb.addEventListener('click', e => { if (lpDone) { lpDone = false; e.stopImmediatePropagation(); e.preventDefault(); } }, true);
  bb.addEventListener('contextmenu', e => e.preventDefault());
  menu.addEventListener('click', e => { const b = e.target.closest('[data-k]'); if (!b) return; close(); openNote(b.dataset.k).catch(err => diag('지나온 쪽 열기 실패 ' + err)); });
  document.addEventListener('pointerdown', e => { if (!menu.hidden && !menu.contains(e.target) && !bb.contains(e.target)) close(); }, true);
  window.addEventListener('hashchange', close);
  bb.title = '달력으로 · 길게 누르면 지나온 쪽';
}

/* ================= v1.70 내보내기(PDF·그림): 화질 작게/보통(기본)/크게, 종이 양식 넣기(기본 켬), 예상 크기 ================= */
function expS() { return {s: 1, m: 1.6, l: 2.4}[ls.get('expQ')] || 1.6; }
function expTpl() { return ls.get('expTpl') !== 0; }
function expMoreUI() {
  const q = ['s', 'l'].includes(ls.get('expQ')) ? ls.get('expQ') : 'm';
  $('expQSeg')?.querySelectorAll('[data-eq]').forEach(b => b.classList.toggle('on', b.dataset.eq === q));
  const c = $('expTplChk'); if (c) c.checked = expTpl();
  expRangeUI();
}
$('expQSeg')?.addEventListener('click', e => { const b = e.target.closest('[data-eq]'); if (!b) return; ls.set('expQ', b.dataset.eq); expMoreUI(); if (cur) { expOpen.keep = true; expOpen(); } });
$('expTplChk')?.addEventListener('change', e => { ls.set('expTpl', e.target.checked ? 1 : 0); if (cur) { expOpen.keep = true; expOpen(); } });

/* ================= v1.71 내보내기 파일 이름을 날짜로: 2026-12-17_하루쪽 · 2026-12-14~20_주간 · 2026-12_월간 ================= */
function expBase(k) {
  const t = kindOf(k), dt = dateOf(k), p2 = n => String(n).padStart(2, '0'), ym = `${dt.getFullYear()}-${p2(dt.getMonth() + 1)}`;
  if (t === 'day') return `${k}_하루쪽`;
  if (t === 'week') { const e = new Date(dt); e.setDate(dt.getDate() + 6); return `${ymd(dt)}~${e.getMonth() !== dt.getMonth() ? p2(e.getMonth() + 1) + '-' : ''}${p2(e.getDate())}_주간`; }
  if (t === 'month') return `${ym}_월간`;
  if (t === 'habit') return `${ym}_습관`;
  if (t === 'book') return (bookNames[k] || '공책').replace(/[\\/:*?"<>|]/g, '_');
  return '할일';
}

/* ================= v1.72 내보내기 기간(하루 쪽에서): 이 쪽(기본) / 이번 주 하루 쪽 / 이번 달 하루 쪽 ================= */
var expN = null, expRange = 'page', expSpan = null;
async function expPages() {
  expSpan = null;
  if (expRange === 'page' || kindOf(cur) !== 'day') return pages.map((p, i) => ({p, ps: papers[i], d: cur, ws: wstate[i], cap: `${i + 1}쪽`}));
  const dt = parse(cur); let a0, b0;
  if (expRange === 'week') { a0 = mondayOf(dt); b0 = new Date(a0); b0.setDate(a0.getDate() + 6); }
  else { a0 = new Date(dt.getFullYear(), dt.getMonth(), 1); b0 = new Date(dt.getFullYear(), dt.getMonth() + 1, 0); }
  expSpan = [ymd(a0), ymd(b0)];
  const out = [];
  for (const d = new Date(a0); d <= b0; d.setDate(d.getDate() + 1)) {
    const k = ymd(d), md = `${d.getMonth() + 1}/${d.getDate()}`;
    if (k === cur) { pages.forEach((p, i) => out.push({p, ps: papers[i], d: k, ws: wstate[i], cap: `${md} ${i + 1}쪽`})); continue; }
    const n = await idb.get('notes', k).catch(() => null);
    if (!n?.pages?.some(p => Array.isArray(p) && p.length)) continue;
    const ws = cleanWs(n.ws);
    n.pages.forEach((p, i) => { if (!Array.isArray(p) || !p.length) return; out.push({p, ps: n.ps?.[i] ? paperVal(ptype(n.ps[i]), pcolor(n.ps[i])) : 'lined', d: k, ws: ws[i] || {}, cap: `${md} ${i + 1}쪽`}); });
  }
  return out;
}
function expName() {
  if (!expSpan) return expBase(cur);
  const [a0, b0] = expSpan; return `${a0}~${a0.slice(0, 7) === b0.slice(0, 7) ? b0.slice(8) : b0.slice(5)}_하루쪽`;
}
function expRangeUI() {
  const row = $('expRangeRow'); if (row) row.hidden = !cur || kindOf(cur) !== 'day';
  $('expRangeSeg')?.querySelectorAll('[data-er]').forEach(b => b.classList.toggle('on', b.dataset.er === expRange));
}
$('expRangeSeg')?.addEventListener('click', e => { const b = e.target.closest('[data-er]'); if (!b || !cur) return; expRange = b.dataset.er; expRangeUI(); expOpen.keep = true; expOpen(); });

/* ================= v1.73 설정 › 펜슬·필기 › 획 지우개 크기: 작게 / 보통(기본) / 크게 ================= */
{
  const seg = $('eraseHitSeg');
  const apply = () => { const v = ls.get('eraseHit') || 'm'; seg?.querySelectorAll('[data-eh]').forEach(b => b.classList.toggle('on', b.dataset.eh === v)); };
  seg?.addEventListener('click', e => { const b = e.target.closest('[data-eh]'); if (!b) return; ls.set('eraseHit', b.dataset.eh); apply(); flashStat(`획 지우개 크기: ${b.textContent}`); });
  apply();
}

/* ================= v1.75 문질러 지운 뒤 [되돌리기] 알림 (설정 › 필기 설정, 기본 끔) ================= */
function scribbleToast(n) {
  undoToast(`문질러서 ${n}획 지웠어요`, false);
  const u = $('uToastUndo'); if (u) u.hidden = false;
}
{
  const u = $('uToastUndo'), c = $('inkScribbleToast');
  if (u) u.onclick = () => { $('uToast').hidden = true; u.hidden = true; doUndo(); };
  const t = $('uToast'); if (t && u) new MutationObserver(() => { if (t.hidden) u.hidden = true; }).observe(t, {attributes: true, attributeFilter: ['hidden']});
  if (c) { c.checked = ls.get('scribbleToast') === 1; c.addEventListener('change', () => { ls.set('scribbleToast', c.checked ? 1 : 0); flashStat(c.checked ? '문질러 지우면 되돌리기 알림을 보여 줘요' : '문질러 지워도 알림 없이 지워요'); }); }
}

/* ================= v1.76 설정 › 디자인 › "새로 더한 쪽 종이": 마지막 고른 종이(기본) / 앞 쪽과 같게 ================= */
function addPaper() {
  if (ls.get('addPaper') !== 'prev' || !papers.length) return defPaper();
  const v = papers[papers.length - 1], t = ptype(v);
  return CAL_PLANS.has(t) ? paperVal('lined', pcolor(v)) : v;   // 플래너 양식 다음 쪽은 같은 색 줄 노트
}
{
  const seg = $('addPaperSeg');
  const apply = () => { const v = ls.get('addPaper') || 'last'; seg?.querySelectorAll('[data-ap]').forEach(b => b.classList.toggle('on', b.dataset.ap === v)); };
  seg?.addEventListener('click', e => { const b = e.target.closest('[data-ap]'); if (!b) return; ls.set('addPaper', b.dataset.ap); apply(); flashStat(b.dataset.ap === 'prev' ? '새 쪽은 앞 쪽 종이를 따라가요' : '새 쪽은 마지막에 고른 종이로 시작해요'); });
  apply();
}

/* ================= v1.78 즐겨찾는 펜 3칸 (도구 상자 설정 ⋯ 안): 펜 종류·색·굵기를 함께 저장 ================= */
{
  const PN = ['볼펜', '만년필', '연필', '마커', '형광펜', '모노라인', '크레용', '수채화 붓'];
  const box = $('favPens');
  const fkey = () => cur && kindOf(cur) === 'book' ? 'favPens:' + cur : 'favPens';   // v2.00 최종 25번: 공책마다 즐겨찾는 펜
  const get = () => { const v = ls.get(fkey()) || (fkey() !== 'favPens' ? ls.get('favPens') : null); return Array.isArray(v) ? v.slice(0, 3).map(x => x && Number.isInteger(x.t) && x.t >= 0 && x.t < 8 && Number.isInteger(x.c) && Number.isInteger(x.z) ? x : null) : [null, null, null]; };
  const render = () => {
    if (!box) return; const f = get(); while (f.length < 3) f.push(null);
    const look = paperLook(papers[0] || defPaper());
    box.innerHTML = f.map((x, i) => x
      ? `<button data-fav="${i}" title="길게 누르면 비우기"><i style="background:${esc(colorCss(x.c, look))}"></i>${PN[x.t]} ${x.z}</button>`
      : `<button data-fav="${i}" class="empty">+ 지금 펜</button>`).join('');
    const fm = $('favMini'); if (fm) fm.innerHTML = f.map((x, i) => x ? `<button data-fm="${i}" title="${PN[x.t]} ${x.z}" aria-label="즐겨찾는 펜 ${i + 1}: ${PN[x.t]} ${x.z}"><i style="background:${esc(colorCss(x.c, look))}"></i></button>` : '').join('');   // v2.00 최종 24번: 접어도 즐겨찾는 펜
  };
  let lp = 0, lpFired = false;
  box?.addEventListener('pointerdown', e => { const b = e.target.closest('[data-fav]'); if (!b || b.classList.contains('empty')) return; lpFired = false; clearTimeout(lp); lp = setTimeout(() => { lpFired = true; const f = get(); f[+b.dataset.fav] = null; ls.set(fkey(), f); render(); flashStat('즐겨찾는 펜 칸을 비웠어요'); }, 550); });
  ['pointerup', 'pointerleave', 'pointercancel'].forEach(ev => box?.addEventListener(ev, () => clearTimeout(lp)));
  box?.addEventListener('click', e => {
    const b = e.target.closest('[data-fav]'); if (!b) return; if (lpFired) { lpFired = false; return; }
    const i = +b.dataset.fav, f = get(); while (f.length < 3) f.push(null);
    if (!f[i]) { f[i] = {t: pen.t, c: pen.c, z: pen.z[zIdx(pen.t)]}; ls.set(fkey(), f); render(); flashStat(`${PN[pen.t]}을(를) 즐겨찾는 펜 ${i + 1}번에 담았어요`); return; }
    const x = f[i]; pen.t = x.t; pen.c = x.c; pen.z[zIdx(x.t)] = Math.max(1, Math.min(10, x.z)); erasing = false; stampSel = -1; if (lassoOn) $('lasso').click(); selClear(); flyClose(); renderSwatches(); penUI(); flashStat(`${PN[x.t]} ${x.z}로 바꿨어요`);
  });
  $('pMenu')?.addEventListener('click', render);
  $('favMini')?.addEventListener('click', e => { const b = e.target.closest('[data-fm]'); if (b) box.querySelector(`[data-fav="${b.dataset.fm}"]`)?.click(); });
  $('pFold')?.addEventListener('click', render);
  favRender = render; render();
}

/* ================= v1.79 플래너 이동 줄 모양 (설정 › 첫 화면 아래): 다섯 칸 그대로(기본) / 시안 세 칸 + 보기 ⌄ + 오늘 ================= */
{
  const seg = $('pnavSeg');
  const apply = () => { const v = ls.get('pnavMode') || 'all'; seg?.querySelectorAll('[data-pn]').forEach(b => b.classList.toggle('on', b.dataset.pn === v)); };
  seg?.addEventListener('click', e => { const b = e.target.closest('[data-pn]'); if (!b) return; ls.set('pnavMode', b.dataset.pn); pnavMoreOpen = false; apply(); if (cur) renderPlanNav(); flashStat(b.dataset.pn === 'three' ? '이동 줄을 하루·주간·월간 세 칸으로 바꿨어요' : '이동 줄을 다섯 칸으로 되돌렸어요'); });
  apply();
}

/* ================= v1.81 시안 D14: 설정 › 펜슬·필기 › 쓰는 느낌 [볼펜처럼][만년필처럼] — 압력 감도 끔/켬을 한눈에 (값은 ink.press 하나) ================= */
function feelUI() { const off = ink.press === 'off'; if (!off) feelUI.prev = ink.press; $('feelSeg')?.querySelectorAll('[data-fl]').forEach(b => b.classList.toggle('on', (b.dataset.fl === 'off') === off)); }
$('feelSeg')?.addEventListener('click', e => {
  const b = e.target.closest('[data-fl]'); if (!b) return;
  ink.press = b.dataset.fl === 'off' ? 'off' : (PRESS_G[feelUI.prev] ? feelUI.prev : 'normal'); inkChanged();
  flashStat(b.dataset.fl === 'off' ? '볼펜처럼 늘 같은 굵기로 써요' : '만년필처럼 누르는 힘 따라 굵기가 바뀌어요');
});
feelUI();

/* v1.83 시안 C3: 빈 주·빈 달 안내 (설정 > 디자인, 기본 안 보이기 · 저장 형식 그대로) */
function emptyTip(d) {
  const el = $('emptyTip'); if (!el) return;
  const t = kindOf(d);
  const blank = pages.every(p => !p.length) && !($('memo').value || '').trim();
  if (ls.get('emptyTipMode') !== 'on' || !(t === 'week' || t === 'month') || !blank || cur !== d) { el.hidden = true; return; }
  const f = focusDay(d), what = t === 'week' ? `W${isoWeekNum(mondayOf(f))} 주간` : `${f.getMonth() + 1}월 월간`;
  el.innerHTML = `<span><b>${what}</b>은 아직 비어 있어요 · 펜으로 바로 쓰면 돼요</span><button data-prev="${esc(stepKey(d, -1))}">${t === 'week' ? '지난주' : '지난달'} 보기</button>`;
  el.hidden = false;
}
{
  const el = $('emptyTip');
  el?.addEventListener('click', e => { const b = e.target.closest('[data-prev]'); if (b) openNote(b.dataset.prev).catch(() => {}); });
  $('pages')?.addEventListener('pointerdown', () => { if (el) el.hidden = true; }, true);
  const seg = $('emptyTipSeg');
  const apply = () => { const v = ls.get('emptyTipMode') || 'off'; seg?.querySelectorAll('[data-et]').forEach(b => b.classList.toggle('on', b.dataset.et === v)); };
  seg?.addEventListener('click', e => { const b = e.target.closest('[data-et]'); if (!b) return; ls.set('emptyTipMode', b.dataset.et); apply(); if (cur && ready) emptyTip(cur); flashStat(b.dataset.et === 'on' ? '빈 주간·월간 쪽에 안내를 보여 줘요' : '빈 쪽 안내를 껐어요'); });
  apply();
}

/* v1.84 시안 C5: 반복 할 일 빈 목록 — 펜슬 시안 버전에서만 안내와 예시 (누르면 입력 칸에만 채움, 저장은 [추가]로) */
$('rtList')?.addEventListener('click', e => { const b = e.target.closest('[data-ex]'); if (!b) return; const t = $('rtTitle'); if (t) { t.value = b.dataset.ex; t.focus(); } });

/* ================= v1.89 월 보기 빈 달 안내 (시안 C2, 펜슬 시안 버전에서만) ================= */
function monthEmptyTip() {
  const el = $('monthEmpty'); if (!el) return;
  const mk = monthKey(view);
  el.hidden = !(document.documentElement.dataset.dv === 'sian' && monthEmptyTip.mk === mk && !Object.keys(index).length && !Object.keys(byDay).some(k => k.startsWith(mk) && (byDay[k] || []).length));
}

/* ================= v1.90 쪽 종류마다 마지막 펜 (시안 A58·25번, 기본 끔, 이 기기 설정에만 저장) ================= */
const KP_NAME = {day: '하루', week: '주간', month: '월간', habit: '습관', todo: '할 일', book: '공책'};
function kindPenSave() {
  if (!cur || kindPenSave.busy) return;
  const k = kindOf(cur); if (!k) return;
  if (k === 'book') { const m = ls.get('bookPenMap') || {}; m[cur] = {t: pen.t, c: pen.c}; ls.set('bookPenMap', m); return; }   // v2.00 최종 25번: 공책마다 마지막 펜 (늘 기억)
  if (ls.get('kindPen') !== 'on') return;
  const m = ls.get('kindPenMap') || {}; m[k] = {t: pen.t, c: pen.c}; ls.set('kindPenMap', m);
}
var favRender;   // var: 즐겨찾는 펜 블록이 먼저 채움
function kindPenOpen(d) {
  setTimeout(() => favRender?.(), 0);
  const tip = $('kpTip'); if (tip) tip.hidden = true;
  const k = kindOf(d), book = k === 'book';
  if (!book && ls.get('kindPen') !== 'on') return;
  const m = ls.get(book ? 'bookPenMap' : 'kindPenMap') || {}, v = k && m[book ? d : k];
  if (!v || (v.t === pen.t && v.c === pen.c) || erasing) return;
  const prev = {t: pen.t, c: pen.c};
  kindPenSave.busy = true; pen.t = v.t; pen.c = v.c; penUI(); kindPenSave.busy = false;
  if (!tip) return;
  tip.innerHTML = `<span><b>${book ? esc(bookNames[d] || '이 공책') : (KP_NAME[k] || '') + ' 쪽'}</b>에서 마지막에 쓴 펜으로 바꿨어요</span><button type="button" id="kpUndo">되돌리기</button>`;
  tip.hidden = false; clearTimeout(kindPenOpen.t); kindPenOpen.t = setTimeout(() => { tip.hidden = true; }, 5000);
  $('kpUndo').onclick = () => { pen.t = prev.t; pen.c = prev.c; penUI(); tip.hidden = true; };
}
{
  const seg = $('kindPenSeg');
  const apply = () => seg && seg.querySelectorAll('[data-kp]').forEach(b => b.classList.toggle('on', b.dataset.kp === (ls.get('kindPen') || 'off')));
  seg?.addEventListener('click', e => { const b = e.target.closest('[data-kp]'); if (!b) return; ls.set('kindPen', b.dataset.kp); apply(); if (b.dataset.kp === 'on') kindPenSave(); flashStat(b.dataset.kp === 'on' ? '쪽 종류마다 마지막 펜으로 열어요' : '펜을 쪽마다 바꾸지 않아요'); });
  apply();
}

// v1.91 시안 C7 오류 3단계(막힌 화면): 기기 저장소(IndexedDB)를 아예 열 수 없을 때만, 시안 버전에서
function dbBlockedCheck() {
  if (document.documentElement.dataset.dv !== 'sian') return;
  idb.get('kv', '__ping').then(() => {}, () => showDbBlocked());
}
function showDbBlocked() { const el = $('dbBlocked'); if (el) el.hidden = false; }
$('dbbRetry').onclick = () => location.reload();
$('dbbLook').onclick = () => { $('dbBlocked').hidden = true; setLocal('fail'); };
setTimeout(dbBlockedCheck, 600);

// v1.92 시안 C7 오류 1단계(가벼운 띠): 구글에 연결한 적이 있고 인터넷이 끊겼을 때만, 시안 버전에서
function netBandUpdate() {
  const el = $('netBand'); if (!el) return;
  el.hidden = !(document.documentElement.dataset.dv === 'sian' && !navigator.onLine && wasConnected());
}
window.addEventListener('online', netBandUpdate); window.addEventListener('offline', netBandUpdate);
setTimeout(netBandUpdate, 700);

// v1.93 시안 D7 일부: 찾은 노트 줄마다 첫 쪽 손글씨 썸네일 (시안 버전만, 저장 형식은 그대로)
function searchThumbs(out, notes) {
  if (document.documentElement.dataset.dv !== 'sian') return;
  const byD = new Map(notes.map(n => [n.d, n]));
  out.querySelectorAll('button[data-d]').forEach(b => {
    const n = byD.get(b.dataset.d); if (!n || !Array.isArray(n.pages) || !n.pages[0] || !n.pages[0].length || b.querySelector('canvas')) return;
    try {
      const cv = document.createElement('canvas'); cv.className = 'sThumb';
      const tx = document.createElement('div'); tx.className = 'sTx'; while (b.firstChild) tx.appendChild(b.firstChild);
      b.classList.add('hasTh'); b.append(cv, tx);
      const dp = Math.min(window.devicePixelRatio || 1, 2); cv.width = Math.round(44 * dp); cv.height = Math.round(44 * 1.4 * dp);
      const ctx = cv.getContext('2d'), look = paperLook((n.ps || [])[0]), kk = cv.width / W;
      ctx.fillStyle = look.bg; ctx.fillRect(0, 0, cv.width, cv.height);
      drawAll(ctx, n.pages[0], kk, c => colorCss(c, look));
    } catch (e) {}
  });
}

/* ================= v1.94 시안 C6: 홈 화면 추가 안내 띠 + 저장 공간 보호 (펜슬 시안 버전에서만) =================
   Safari 탭으로 열었을 때만 띠. 닫으면 30일 뒤 한 번 더, 두 번째로 닫으면 끝(설정에서만 다시). 첫 저장 때 persist() 조용히 요청. */
const isSian = () => document.documentElement.dataset.dv === 'sian';
const isStandalone = () => navigator.standalone === true || (window.matchMedia && matchMedia('(display-mode: standalone)').matches);
async function persistOnce() {
  if (!isSian() || persistOnce.done) return; persistOnce.done = true;
  try { if (navigator.storage?.persist && !(await navigator.storage.persisted())) await navigator.storage.persist(); } catch (e) {}
  storeInfo();
}
function homeBandUpdate() {
  const el = $('homeBand'); if (!el) return;
  const st = ls.get('homeBand') || {n: 0, t: 0};
  const due = st.n === 0 || (st.n === 1 && Date.now() - st.t >= 30 * 864e5);
  el.hidden = !(isSian() && !isStandalone() && due);
}
$('hbClose').onclick = () => { const st = ls.get('homeBand') || {n: 0, t: 0}; ls.set('homeBand', {n: st.n + 1, t: Date.now()}); homeBandUpdate(); flashStat(st.n ? '홈 화면 안내는 이제 띄우지 않아요 · 설정에서 다시 볼 수 있어요' : '30일 뒤에 한 번 더 알려 드릴게요'); };
$('hbExp').onclick = () => exportBackup();
$('homeBandAgain').onclick = () => { ls.set('homeBand', {n: 0, t: 0}); homeBandUpdate(); flashStat(isStandalone() ? '홈 화면 앱으로 열려 있어 띠는 뜨지 않아요' : '홈 화면 안내를 다시 띄웠어요'); };
async function storeInfo() {
  const pe = $('storeProt'), ue = $('storeUse'); if (!pe || !ue) return;
  try {
    const prot = navigator.storage?.persisted ? await navigator.storage.persisted() : false;
    pe.textContent = prot ? '보호됨' : '보호 안 됨';
    pe.style.color = prot ? '' : '#9A4A00';
    const est = navigator.storage?.estimate ? await navigator.storage.estimate() : null;
    const mb = est && est.usage != null ? est.usage / 1048576 : null;
    ue.textContent = (mb == null ? '쓴 양을 알 수 없어요' : `약 ${mb < 1 ? mb.toFixed(1) : Math.round(mb)}MB 사용`) + (prot ? ' · 브라우저가 공간이 모자라도 지우지 않아요' : ' · 홈 화면에 추가하고 한 번 저장하면 보호돼요');
  } catch (e) { pe.textContent = '확인 못 함'; ue.textContent = '이 브라우저는 저장 공간 정보를 알려 주지 않아요'; }
}
new MutationObserver(() => { homeBandUpdate(); if (isSian()) storeInfo(); }).observe(document.documentElement, {attributes: true, attributeFilter: ['data-dv']});
setTimeout(() => { homeBandUpdate(); if (isSian()) storeInfo(); }, 800);

/* ================= v1.95 공책 (시안 16차: 내 공책 목록 · 새 공책 · 길게 누르기 메뉴, 펜슬 시안 버전에서만) ================= */
let bookTrash = false, bookEdit = null, bookMenuK = null;
const bookNew = () => 'b' + Date.now().toString(36) + Math.random().toString(36).slice(2, 4);
const bookWhen = u => { const d = new Date(u), t = new Date(); t.setHours(0, 0, 0, 0); const y = new Date(t); y.setDate(t.getDate() - 1); return d >= t ? '오늘' : d >= y ? '어제' : `${pad(d.getMonth() + 1)}/${pad(d.getDate())}`; };
async function bookAll() { const ns = (await idb.range('notes', 'b', 'b\uffff').catch(() => [])).filter(n => kindOf(n.d) === 'book' && n.bk && !n.bk.x); await bookPurge(ns); return ns.filter(n => !n.bk.x).map(n => { bookNames[n.d] = n.bk.n; return n; }).sort((a, b) => b.u - a.u); }
async function bookPut(k, patch, base) {
  const l = base || await idb.get('notes', k).catch(() => null);
  const bk = cleanBk({...(l?.bk || {}), ...patch}); if (!bk) return;
  if (!patch.del && 'del' in patch) delete bk.del;
  if ('ph' in patch && !patch.ph) delete bk.ph;
  const n = l ? {...l, d: k} : {d: k, pages: [[]], ps: [bk.pp], ws: [], t: ''};
  delete n.p; delete n.i;
  await idb.put('notes', summarize({...n, bk, u: Date.now(), synced: false}));
  bookNames[k] = bk.n; syncSoon();
}
const coverHtml = (bk, cls = '') => `<span class="bkcover${bk.ph ? ' photo' : bk.c ? '' : ' none'}${cls}" style="${bk.ph ? `background-image:url(${bk.ph})` : bk.c ? `--bc:${bk.c}` : ''}" aria-hidden="true"><i></i><b>${esc(bk.n)}</b></span>`;
async function bookListOpen() {
  if (cur) await flush();
  const dl = $('bookDlg'); if (!dl) return;
  bookTrash = false; $('bookQ').value = ''; $('bookMsg').textContent = ''; await bookRender();
  if (!dl.open) dl.showModal();
}
async function bookRender() {
  const all = await bookAll(), q = $('bookQ').value.trim().toLowerCase();
  const live = all.filter(n => !n.bk.del), dead = all.filter(n => n.bk.del);
  const list = (bookTrash ? dead : live).filter(n => !q || n.bk.n.toLowerCase().includes(q));
  const diary = bookTrash || (q && !'다이어리'.includes(q)) ? '' : `<button type="button" class="bkcard" data-diary="1">${coverHtml({n: new Date().getFullYear() + ' 다이어리', c: 'var(--acc)'}, ' diary')}<b>${new Date().getFullYear()} 다이어리</b><small>달력 · 플래너</small></button>`;
  $('bookGrid').innerHTML = diary + list.map(n => `<button type="button" class="bkcard${bookTrash ? ' dead' : ''}" data-k="${n.d}">${coverHtml(n.bk)}${bookEdit === n.d ? `<input class="bkren" value="${esc(n.bk.n)}" maxlength="40" aria-label="공책 이름">` : `<b>${esc(n.bk.n)}</b>`}<small>${bookTrash ? `${bookDaysLeft(n.bk.del)}일 뒤 영구 삭제 · 누르면 되살려요` : '마지막 수정 ' + bookWhen(n.u)}</small>${bookTrash ? '' : bookBackupMark(n)}</button>`).join('')
    + (!list.length && (bookTrash || q) ? `<p class="bkempty">${bookTrash ? '휴지통이 비어 있어요' : `'${esc($('bookQ').value.trim())}' 공책이 없어요`}</p>` : '');
  $('bookH').textContent = bookTrash ? '휴지통' : '내 공책';
  $('bookNew').hidden = bookTrash;
  const tb = $('bookTrashBtn'); tb.hidden = !bookTrash && !dead.length; tb.textContent = bookTrash ? '‹ 내 공책으로' : `휴지통 ${dead.length}개`;
  $('bookTrashNote').hidden = !bookTrash || !dead.length;
  $('bookHint').hidden = bookTrash || !live.length;
  const inp = $('bookGrid').querySelector('.bkren');
  if (inp) { inp.focus(); inp.select(); const done = async ok => { if (bookEdit !== inp.closest('[data-k]').dataset.k) return; const k = bookEdit; bookEdit = null; if (ok && inp.value.trim()) await bookPut(k, {n: inp.value}); bookRender(); };
    inp.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); done(true); } else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); done(false); } };
    inp.onblur = () => done(true); inp.onclick = e => e.stopPropagation(); }
}
function bookMenuClose() { const m = $('bookMenu'); if (m) m.hidden = true; bookMenuK = null; }
function bookMenuOpen(card) {
  const m = $('bookMenu'); bookMenuK = card.dataset.k;
  const r = card.getBoundingClientRect(), dr = $('bookDlg').getBoundingClientRect();
  m.hidden = false;
  const w = m.offsetWidth, h = m.offsetHeight;
  let x = r.right - dr.left + 8; if (r.right + 8 + w > dr.right) x = r.left - dr.left - w - 8; if (x < 8) x = Math.max(8, r.left - dr.left + 12);
  const dl = $('bookDlg'); m.style.left = x + 'px'; m.style.top = Math.max(8, Math.min(r.top - dr.top + dl.scrollTop + 10, dl.scrollHeight - h - 8)) + 'px';
  m.querySelector('button').focus();
}
async function bookDlgOpen(mode, k) {   // mode: new · cover
  const dl = $('newBookDlg'), all = await bookAll(), now = new Date();
  const last = all.find(n => !n.bk.del && n.bk.c)?.bk.c || null, avoid = last || BOOK_COLORS[0];   // 공책이 없으면 다이어리 표지색(첫 색)을 피함
  const st = {mode, k, n: `${now.getFullYear()}년 ${now.getMonth() + 1}월 공책`, c: BOOK_COLORS.find(c => c !== avoid), pp: 'lined'};
  st.ph = '';
  if (mode === 'cover') { const n = all.find(x => x.d === k); if (!n) return; Object.assign(st, {n: n.bk.n, c: n.bk.c, pp: n.bk.pp, ph: n.bk.ph || ''}); }
  const recent = bookRecentCovers(all);
  $('nbH').textContent = mode === 'cover' ? '표지 바꾸기' : '새 공책'; $('nbGo').textContent = mode === 'cover' ? '바꾸기' : '만들기';
  $('nbNameRow').hidden = $('nbPaperRow').hidden = mode === 'cover';
  $('nbName').value = st.n;
  $('nbColorHint').textContent = mode === 'new' && last ? '최근 공책과 다른 색으로 골라 뒀어요' : '';
  const draw = () => {
    $('nbColors').innerHTML = BOOK_COLORS.map(c => `<button type="button" role="radio" aria-checked="${!st.ph && st.c === c}" class="nbc${!st.ph && st.c === c ? ' on' : ''}" data-c="${c}" style="--bc:${c}" aria-label="표지 색 ${c}"></button>`).join('') + `<button type="button" role="radio" aria-checked="${!st.c && !st.ph}" class="nbnone${!st.c && !st.ph ? ' on' : ''}" data-c="">표지 없음</button>`
      + `<button type="button" role="radio" aria-checked="${!!st.ph}" class="nbphoto${st.ph ? ' on' : ''}" data-photo="1">${st.ph ? `<span style="background-image:url(${st.ph})"></span>` : ''}${st.ph ? '다른 사진' : '내 사진'}</button>`;
    const rc = recent.filter(r => r.ph ? r.ph !== st.ph : !(r.c === st.c && !st.ph));
    $('nbRecentRow').hidden = !rc.length;
    $('nbRecent').innerHTML = rc.map((r, i) => `<button type="button" class="nbrc${r.ph ? ' ph' : ''}" data-ri="${recent.indexOf(r)}" style="${r.ph ? `background-image:url(${r.ph})` : `--bc:${r.c}`}" aria-label="${r.ph ? '최근 쓴 사진 표지' : '최근 쓴 표지 색 ' + r.c}"></button>`).join('');
    $('nbPaper').innerHTML = BOOK_PAPERS.map(([v, t]) => `<button type="button" role="radio" aria-checked="${st.pp === v}" class="${st.pp === v ? 'on' : ''}" data-pp="${v}">${t}</button>`).join('');
    $('nbPrev').innerHTML = coverHtml({n: $('nbName').value.trim() || '공책', c: st.c, ph: st.ph}, ' big');
    $('nbGo').disabled = mode === 'new' && !$('nbName').value.trim();
  };
  $('nbColors').onclick = e => {
    if (e.target.closest('[data-photo]')) { const f = $('nbFile'); f.value = ''; f.onchange = async () => { const file = f.files?.[0]; if (!file) return; try { st.ph = await bookPhoto(file); $('nbColorHint').textContent = '사진을 표지 크기로 줄여 담았어요'; } catch (err) { $('nbColorHint').textContent = '이 사진은 열 수 없어요 · 다른 사진을 골라 주세요'; } draw(); }; f.click(); return; }
    const b = e.target.closest('[data-c]'); if (!b) return; st.c = b.dataset.c; st.ph = ''; $('nbColorHint').textContent = ''; draw(); };
  $('nbRecent').onclick = e => { const b = e.target.closest('[data-ri]'); if (!b) return; const r = recent[+b.dataset.ri]; if (!r) return; st.ph = r.ph || ''; if (!r.ph) st.c = r.c; $('nbColorHint').textContent = ''; draw(); };
  $('nbPaper').onclick = e => { const b = e.target.closest('[data-pp]'); if (!b) return; st.pp = b.dataset.pp; draw(); };
  $('nbName').oninput = draw;
  $('nbNameX').onclick = () => { $('nbName').value = ''; $('nbName').focus(); draw(); };
  $('nbClose').onclick = () => dl.close();
  $('nbGo').onclick = async () => {
    if (mode === 'cover') { await bookPut(k, {c: st.c, ph: st.ph}); dl.close(); bookRender(); return; }
    const name = $('nbName').value.trim(); if (!name) return;
    const nk = bookNew(); await bookPut(nk, {n: name, c: st.c, pp: st.pp, ph: st.ph});
    dl.close(); $('bookDlg').close(); openNote(nk);
  };
  draw(); dl.showModal(); if (mode === 'new') { $('nbName').focus(); $('nbName').select(); }
}
{
  const dl = $('bookDlg'), grid = $('bookGrid'), menu = $('bookMenu');
  if (dl && grid && menu) {
    $('bookClose').onclick = () => dl.close();
    dl.addEventListener('close', () => { bookMenuClose(); bookEdit = null; });
    $('bookQ').oninput = () => bookRender();
    $('bookNew').onclick = () => bookDlgOpen('new');
    $('bookTrashBtn').onclick = () => { bookTrash = !bookTrash; bookMenuClose(); bookRender(); };
    let lpT = 0, lpDone = false, lpXY = null;
    grid.addEventListener('pointerdown', e => { const c = e.target.closest('[data-k]'); lpDone = false; clearTimeout(lpT); if (!c || bookTrash || bookEdit) return; lpXY = [e.clientX, e.clientY]; lpT = setTimeout(() => { lpDone = true; c.classList.add('lift'); bookMenuOpen(c); }, 550); });
    grid.addEventListener('pointermove', e => { if (lpXY && Math.hypot(e.clientX - lpXY[0], e.clientY - lpXY[1]) > 10) clearTimeout(lpT); });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(ev => grid.addEventListener(ev, () => clearTimeout(lpT)));
    grid.addEventListener('contextmenu', e => { const c = e.target.closest('[data-k]'); if (!c || bookTrash) return; e.preventDefault(); clearTimeout(lpT); if (menu.hidden) { c.classList.add('lift'); bookMenuOpen(c); } });
    grid.addEventListener('click', async e => {
      if (lpDone) { lpDone = false; return; }
      if (!menu.hidden) { bookMenuClose(); grid.querySelectorAll('.lift').forEach(x => x.classList.remove('lift')); return; }
      const c = e.target.closest('.bkcard'); if (!c || bookEdit) return;
      if (c.dataset.diary) { dl.close(); if (cur) closeNote(); return; }
      if (bookTrash) { await bookPut(c.dataset.k, {del: 0}); $('bookMsg').textContent = '공책을 되살렸어요'; bookRender(); return; }
      dl.close(); openNote(c.dataset.k);
    });
    dl.addEventListener('click', e => { if (!menu.hidden && !e.target.closest('#bookMenu') && !e.target.closest('.bkcard')) { bookMenuClose(); grid.querySelectorAll('.lift').forEach(x => x.classList.remove('lift')); } });
    menu.addEventListener('click', async e => {
      const b = e.target.closest('[data-bm]'), k = bookMenuK; if (!b || !k) return;
      bookMenuClose();
      const n = await idb.get('notes', k).catch(() => null); if (!n?.bk) return;
      if (b.dataset.bm === 'cover') { bookDlgOpen('cover', k); }
      else if (b.dataset.bm === 'rename') { bookEdit = k; }
      else if (b.dataset.bm === 'dup') { const nk = bookNew(), cp = {...n}; delete cp.fid; delete cp.synced; await bookPut(nk, {...n.bk, n: n.bk.n + ' 사본', del: 0}, cp); $('bookMsg').textContent = `'${n.bk.n} 사본'을 만들었어요`; }
      else if (b.dataset.bm === 'del') { if (cur === k) await closeNote(); await bookPut(k, {del: Date.now()}); $('bookMsg').textContent = `'${n.bk.n}'을(를) 휴지통으로 옮겼어요 · 30일 동안 휴지통에서 되살릴 수 있어요`; }
      bookRender();
    });
    menu.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); bookMenuClose(); } });
  }
}

/* ================= v1.96 공책 마무리: 내 사진 표지 · 최근 표지 줄 · 휴지통 30일 · 백업 표시 (펜슬 시안 버전의 공책에서만) + 시안 C6 저장소 다시 열기 ================= */
const BOOK_KEEP = 30 * 864e5;
function bookDaysLeft(del) { return Math.max(1, Math.ceil((+del + BOOK_KEEP - Date.now()) / 864e5)); }
async function bookPurge(ns) {   // 휴지통에서 30일 지난 공책: 손글씨를 비우고 x 표시만 남김(동기화로 다른 기기에서도 사라지게)
  for (const n of ns) {
    if (!n.bk.del || Date.now() - n.bk.del < BOOK_KEEP) continue;
    if (cur === n.d) continue;
    const bk = {...n.bk, x: 1}; delete bk.ph;
    const t = {d: n.d, pages: [[]], ps: [n.bk.pp], ws: [], t: '', bk, u: Date.now(), synced: false, ...(n.fid ? {fid: n.fid} : {})};
    await idb.put('notes', summarize(t)).catch(() => {});
    n.bk = bk; delete bookNames[n.d];
  }
  if (ns.some(n => n.bk.x && !n.synced)) syncSoon();
}
function bookBackupMark(n) {   // 구글에 연결했을 때만: 백업됨 · 백업 대기, 연결 안 했으면 이 기기에만
  if (!wasConnected()) return `<span class="bkbk local">이 ${DEV}에만</span>`;
  return n.synced ? '<span class="bkbk ok">백업됨</span>' : '<span class="bkbk wait">백업 대기</span>';
}
function bookRecentCovers(all) {   // 최근 수정한 공책들의 표지 (같은 것은 한 번만, 4개까지)
  const out = [], seen = new Set();
  for (const n of all) {
    if (n.bk.del) continue;
    const key = n.bk.ph ? 'p' + n.bk.ph.length + n.bk.ph.slice(-40) : n.bk.c ? 'c' + n.bk.c : '';
    if (!key || seen.has(key)) continue; seen.add(key);
    out.push(n.bk.ph ? {ph: n.bk.ph} : {c: n.bk.c});
    if (out.length >= 4) break;
  }
  return out;
}
function bookPhoto(file) {   // 사진을 표지 크기(최대 360×480)로 잘라 JPEG로 줄임
  return new Promise((res, rej) => {
    const url = URL.createObjectURL(file), im = new Image();
    im.onload = () => {
      URL.revokeObjectURL(url);
      const W2 = 360, H2 = 480, cv = document.createElement('canvas'); cv.width = W2; cv.height = H2;
      const r = Math.max(W2 / im.naturalWidth, H2 / im.naturalHeight), w = im.naturalWidth * r, h = im.naturalHeight * r;
      const cx = cv.getContext('2d'); cx.fillStyle = '#fff'; cx.fillRect(0, 0, W2, H2); cx.drawImage(im, (W2 - w) / 2, (H2 - h) / 2, w, h);
      let q = .78, out = cv.toDataURL('image/jpeg', q);
      while (out.length > 150000 && q > .35) { q -= .1; out = cv.toDataURL('image/jpeg', q); }
      out.length <= 160000 ? res(out) : rej(new Error('too big'));
    };
    im.onerror = () => { URL.revokeObjectURL(url); rej(new Error('bad image')); };
    im.src = url;
  });
}
// 시안 C6: 앱이 다시 앞으로 오거나 다시 보일 때 저장소 연결을 확인하고, 닫혔으면 새로 엶
async function dbRecheck() {
  try { await idb.get('kv', '__ping'); return; } catch (e) {}
  idb.reopen();
  try { await idb.get('kv', '__ping'); const el = $('dbBlocked'); if (el && !el.hidden) { el.hidden = true; flashStat('저장소를 다시 열었어요'); } }
  catch (e) { dbBlockedCheck(); }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) dbRecheck(); });
window.addEventListener('pageshow', e => { if (e.persisted) dbRecheck(); });
window.addEventListener('focus', () => dbRecheck());

/* ================= v1.97 최종 테마 5개 (펜슬-다이어리 최종 묶음 1/2) =================
   설정 › 디자인 › 테마: 세이지 라운드 · 잉크 나이트 · 네이비 바인더 · 코랄 팝 · 먹 미니멀. 색만이 아니라 메뉴 자리·펜 도구 막대·모서리·글꼴·단추 높이·글자 배율까지.
   앱을 처음 열면 지금 디자인 그대로(테마 없음). 고르면 이 기기 localStorage(diary:theme)에만 저장, 노트·필기 데이터는 건드리지 않음 */
const THEMES = {
  sage:   {n: '세이지 라운드', d: '둥근 알약 칩 · 세이지 · 고운돋움', menu: 'chip', pal: 'top', cal: 'modern', pt: 'sage', font: 'gowun', sc: 'auto', bg: 'plain', pv: ['#E6EDE4', '#FFFFFF', '#4D7A5E', '#1F2A22']},
  inkn:   {n: '잉크 나이트', d: '어두운 화면 · 왼쪽 레일 · 플렉스 산스', menu: 'rail', pal: 'right', cal: 'modern', pt: 'coral', font: 'ibm', sc: 'dark', bg: 'dot', pv: ['#15161A', '#1F2127', '#E8916C', '#ECEAE4']},
  navyb:  {n: '네이비 바인더', d: '오른쪽 색인 탭 · 남색 띠 · 명조 숫자', menu: 'tabs', pal: 'top', cal: 'paper', pt: 'navy', font: 'plex', sc: 'light', bg: 'plain', pv: ['#DDE2EB', '#FBFAF6', '#22386B', '#1C2333']},
  coralp: {n: '코랄 팝', d: '아래 독 · 굵은 테두리 · 주아 숫자', menu: 'dock', pal: 'top', cal: 'modern', pt: 'coral', font: 'plex', sc: 'light', bg: 'plain', pv: ['#FFF1E2', '#FFFFFF', '#E4573D', '#141414']},
  muk:    {n: '먹 미니멀', d: '글자 링크 · 흑백 · 가는 선', menu: 'links', pal: 'top', cal: 'minimal', pt: 'ink', font: 'plex', sc: 'light', bg: 'plain', pv: ['#FFFFFF', '#FFFFFF', '#111111', '#111111']},
};
const TH_MENUS = [['chip', '라벨 칩'], ['rail', '세로 레일'], ['tabs', '색인 탭'], ['dock', '아래 독'], ['links', '글자 링크']];
const thKey = () => THEMES[ls.get('theme')] ? ls.get('theme') : '';
const thMenu = () => TH_MENUS.some(m => m[0] === ls.get('thMenu')) ? ls.get('thMenu') : (THEMES[thKey()]?.menu || 'chip');
const TH_IC = {
  cal: '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
  month: '<rect x="4" y="4" width="16" height="16" rx="1.5"/><path d="M4 9.5h16M4 15h16M9.5 4v16M14.5 4v16"/>',
  week: '<path d="M6 4v16M10 4v16M14 4v16M18 4v16"/>',
  day: '<rect x="6" y="3.5" width="12" height="17" rx="1.5"/><path d="M9 8h6M9 12h6M9 16h4"/>',
  habit: '<circle cx="12" cy="12" r="8"/><path d="M8.5 12.2l2.4 2.4 4.6-4.8"/>',
  todo: '<path d="M10 6h10M10 12h10M10 18h10"/><rect x="4" y="4.5" width="3" height="3"/><rect x="4" y="10.5" width="3" height="3"/><rect x="4" y="16.5" width="3" height="3"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
  set: '<circle cx="12" cy="12" r="3"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
};
const thIc = k => `<svg viewBox="0 0 24 24" aria-hidden="true">${TH_IC[k]}</svg>`;
function thNavBuild() {
  let nav = $('thNav');
  if (!nav) {
    nav = document.createElement('nav'); nav.id = 'thNav'; nav.className = 'thnav'; nav.setAttribute('aria-label', '메뉴');
    nav.innerHTML = `<span class="thlogo"><b class="thmark" aria-hidden="true">${thIc('cal')}</b><span>펜슬 다이어리</span></span><div class="thmain">`
      + [['cal', '달력'], ['month', '월간'], ['week', '주간'], ['day', '데일리'], ['habit', '습관'], ['todo', '할 일']].map(([k, l]) => `<button type="button" data-tg="${k}">${thIc(k)}<span>${l}</span></button>`).join('')
      + `</div><div class="thend"><button type="button" data-tg="search" aria-label="검색">${thIc('search')}<span>검색</span></button><button type="button" data-tg="set" aria-label="설정">${thIc('set')}<span>설정</span></button></div>`;
    document.querySelector('.wrap').prepend(nav);
    nav.addEventListener('click', async e => {
      const b = e.target.closest('[data-tg]'); if (!b) return;
      const g = b.dataset.tg;
      if (g === 'search') { $('openSearch').click(); return; }
      if (g === 'set') { openSettings(); return; }
      if (g === 'cal') { if (cur) await closeNote(); document.querySelector('#viewSeg [data-v="month"]')?.click(); thNavMark(); return; }
      document.querySelector(`#planSeg [data-plan="${g}"]`)?.click(); setTimeout(thNavMark, 300);
    });
  }
  return nav;
}
function thNavMark() {
  const nav = $('thNav'); if (!nav || nav.hidden) return;
  const k = cur ? kindOf(cur) : 'cal', on = {day: 'day', week: 'week', month: 'month', habit: 'habit', todo: 'todo'}[k] || (cur ? '' : 'cal');
  nav.querySelectorAll('.thmain [data-tg]').forEach(b => { const y = b.dataset.tg === on; b.classList.toggle('on', y); if (y) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current'); });
}
function themeApply() {
  const k = thKey(), r = document.documentElement;
  if (k) { r.dataset.th = k; r.dataset.thm = thMenu(); } else { delete r.dataset.th; delete r.dataset.thm; }
  const nav = thNavBuild(); nav.hidden = !k; thNavMark();
  if (k && !themeApply.font) { themeApply.font = 1; document.fonts?.load('400 16px "Jua"', '가').catch(() => {}); }
  themeRender();
  if (!$('note').hidden) palPlace();
}
function themeRender() {
  const el = $('thPick'); if (!el) return;
  const k = thKey();
  el.innerHTML = Object.entries(THEMES).map(([tk, t], i) => `<button type="button" role="radio" aria-checked="${k === tk}" class="${k === tk ? 'on' : ''}" data-th="${tk}"><span class="thpv" style="--a:${t.pv[0]};--b:${t.pv[1]};--c:${t.pv[2]};--d:${t.pv[3]}" aria-hidden="true"><i></i><em></em><em></em></span><b>${t.n}</b><small>${i === 0 ? '테마 기본 · ' : ''}${t.d}</small></button>`).join('')
    + `<button type="button" role="radio" aria-checked="${!k}" class="thoff${!k ? ' on' : ''}" data-th=""><b>테마 안 씀</b><small>지금 앱 디자인 그대로</small></button>`;
  const mr = $('thMenuRow'); if (mr) mr.hidden = !k;
  const mp = $('thMenuPick');
  if (mp) mp.innerHTML = TH_MENUS.map(([mk, l]) => `<button type="button" role="radio" aria-checked="${thMenu() === mk}" class="${thMenu() === mk ? 'on' : ''}" data-thm="${mk}"><span class="thmpv thmpv-${mk}" aria-hidden="true"><i></i><i></i><i></i></span><b>${l}</b></button>`).join('');
}
function themeSet(k) {
  const t = THEMES[k], prev = thKey();
  if (!t) {   // 테마 끄기: 지금 디자인(기본)으로
    ls.del('theme'); ls.del('thMenu');
    if (prev) { document.querySelector('#dvPick [data-dv="base"]')?.click(); document.querySelector('#schemeSeg [data-sc="auto"]')?.click(); }
    themeApply(); flashStat('테마를 껐어요 · 지금 디자인으로 돌아왔어요'); return;
  }
  if (document.documentElement.dataset.dv !== 'sian') document.querySelector('#dvPick [data-dv="sian"]')?.click();   // 시안 기능(공책·안내 등)은 테마에서도 켬
  const click = sel => { const b = document.querySelector(sel); if (b && !b.classList.contains('on')) b.click(); };
  click(`#calStyles [data-cs="${t.cal}"]`);
  if (ptheme !== t.pt) document.querySelector(`#calAccents [data-pt="${t.pt}"]`)?.click();
  if (fontKey !== t.font) document.querySelector(`#fontPick [data-f="${t.font}"]`)?.click();
  document.querySelector(`#schemeSeg [data-sc="${t.sc}"]`)?.click();
  document.querySelector(`#bgSeg [data-bgv="${t.bg}"]`)?.click();
  palSt.d = t.pal; palSt.o = t.pal === 'right' || t.pal === 'left' ? 'v' : 'h'; palSt.f = false; palApply(); palSave();
  ls.set('theme', k); ls.del('thMenu');
  themeApply(); if (cur) sizeSheets(); else refreshView();
  flashStat(`${t.n} 테마로 바꿨어요 · 쓴 기록은 그대로예요`);
}
{
  // 디자인 설정: 묶음(라벨+단추)을 .sblk로 감싸 가로 화면에서 두 열로 (테마일 때만 CSS가 두 열로 나눔, 다른 디자인은 그대로)
  const sec = document.querySelector('#settings .sgrp[data-k="design"]');
  if (sec) {
    const kids = [...sec.children]; let blk = null;
    for (const c of kids) {
      if (c.tagName === 'H5') { blk = null; continue; }
      if (c.classList.contains('slab') || c.classList.contains('dvSub') || c.classList.contains('srow')) { blk = document.createElement('div'); blk.className = 'sblk'; sec.insertBefore(blk, c); }
      if (blk) blk.append(c);
    }
  }
  $('thPick')?.addEventListener('click', e => { const b = e.target.closest('[data-th]'); if (b) themeSet(b.dataset.th); });
  $('thMenuPick')?.addEventListener('click', e => { const b = e.target.closest('[data-thm]'); if (!b) return; ls.set('thMenu', b.dataset.thm); themeApply(); });
  window.addEventListener('themeoff', () => { if (thKey()) { ls.del('theme'); ls.del('thMenu'); themeApply(); } });
  themeApply();
  setInterval(() => { if (thKey()) thNavMark(); }, 800);
}

/* ================= v2.00 최종 19번: 할 일 칸 [키보드] — 손글씨가 기본, 원할 때만 글자로 (ws의 kt줄 = 글자) ================= */
let ktAt = null;
function ktOpen(i, n) {
  if (ptype(papers[i]) !== 'daily') return;
  ktAt = [i, n]; $('ktIn').value = (wstate[i] || {})['kt' + n] || ''; $('ktH').textContent = `할 일 ${n + 1}번째 줄 · 키보드로 쓰기`;
  { const dr = ls.get('ktDraft'); if (dr && dr.k === cur && dr.i === i && dr.n === n && typeof dr.v === 'string' && dr.v !== $('ktIn').value) { $('ktIn').value = dr.v.slice(0, 60); flashStat('쓰다 만 글을 되살렸어요'); } }   // v2.1 C13-b
  $('ktDel').hidden = !$('ktIn').value; $('ktDlg').showModal(); setTimeout(() => $('ktIn').focus(), 50);
}
function ktSave(v) {
  if (!ktAt) return; const [i, n] = ktAt; ktAt = null; $('ktDlg').close(); clearTimeout(ktDraftT); ls.del('ktDraft');
  v = (v || '').trim().slice(0, 60); const old = (wstate[i] || {})['kt' + n] || '';
  if (v === old) return;
  pushUndo(i); const w = wstate[i] = {...(wstate[i] || {})}; if (v) w['kt' + n] = v; else delete w['kt' + n];
  redrawPage(i); changed(); flashStat(v ? '할 일을 글자로 적었어요' : '글자로 적은 할 일을 지웠어요');
}
$('ktOk')?.addEventListener('click', () => ktSave($('ktIn').value));
$('ktDel')?.addEventListener('click', () => ktSave(''));
$('ktCancel')?.addEventListener('click', () => { ktAt = null; $('ktDlg').close(); clearTimeout(ktDraftT); ls.del('ktDraft'); });
var ktDraftT = 0;   // v2.1 최종 C13-b: 입력 중 글은 1초 뒤 따로 임시 저장 (확인을 누르기 전 앱이 닫혀도 남게)
$('ktIn')?.addEventListener('input', () => { clearTimeout(ktDraftT); ktDraftT = setTimeout(() => { if (ktAt && cur) ls.set('ktDraft', {k: cur, i: ktAt[0], n: ktAt[1], v: $('ktIn').value.slice(0, 60)}); }, 1000); });
$('ktIn')?.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); ktSave($('ktIn').value); } });

/* ================= v2.1 최종 C13: 마지막 위치 되살리기 — 화면 상태는 데이터와 다른 키(diary:viewState)에 쪽 ID·스크롤만 ================= */
function vsSave() { if (vsRestoring) return; ls.set('viewState', {v: APP_VERSION, k: cur || null, y: cur ? Math.round(window.scrollY) : 0}); }   // 팝업·확인 창은 넣지 않음
var vsRestoring = false;
function vsTodayKey(k) { const now = new Date(); now.setHours(0, 0, 0, 0); const t = kindOf(k); return t === 'day' ? ymd(now) : t === 'week' ? weekKey(now) : t === 'month' ? monthPlanKey(now) : t === 'habit' ? habitKey(now) : null; }
function vsToast(msg, ms) {
  let el = $('vsToast'); if (!el) { el = document.createElement('div'); el.id = 'vsToast'; el.className = 'vstoast'; el.setAttribute('role', 'status'); document.body.appendChild(el); }
  el.textContent = msg; el.hidden = false; window.floatStack?.(); clearTimeout(vsToast.t); vsToast.t = setTimeout(() => { el.hidden = true; window.floatStack?.(); }, ms || 4000);
}
function vsTodayChip(k) {   // C13-d: 마지막 본 쪽으로 열었을 때 '오늘로' 칩 3초 — 떠 있지 않고 이동 줄 안에 (다른 것을 가리지 않게)
  const tk = vsTodayKey(k), nav = $('pnav'); if (!tk || tk === k || !nav) return;
  nav.querySelector('.todaychip')?.remove();
  const c = document.createElement('button'); c.type = 'button'; c.className = 'pchip todaychip'; c.dataset.key = tk; c.textContent = '오늘로 ›';
  nav.appendChild(c); clearTimeout(vsTodayChip.t); vsTodayChip.t = setTimeout(() => c.remove(), 3000);
}
async function vsRestore() {
  const vs = ls.get('viewState');
  if (!vs || vs.v !== APP_VERSION) { ls.del('viewState'); return false; }   // 앱 버전이 바뀌면 화면 상태만 버림 (데이터는 그대로)
  if (!vs.k) return true;   // 달력을 보고 있었음
  const bad = () => { if (cur) closeNote(); ls.del('viewState'); vsToast('마지막 위치를 찾지 못해 처음 화면을 열었어요'); return false; };   // C13-c
  if (!(vs.k === 'todo' || validKey(vs.k))) return bad();
  if (kindOf(vs.k) === 'book') { const n = await idb.get('notes', vs.k).catch(() => null); if (!n?.bk || n.bk.del || n.bk.x) return bad(); }
  vsRestoring = true;
  try { await openNote(vs.k); } catch (e) { vsRestoring = false; diag('마지막 위치 열기 실패 ' + e); return bad(); }
  vsRestoring = false;
  if (cur !== vs.k) return bad();
  if (vs.y > 0) requestAnimationFrame(() => requestAnimationFrame(() => window.scrollTo(0, Math.min(vs.y, document.documentElement.scrollHeight))));
  vsTodayChip(vs.k);
  return true;
}
{ let t = 0;
  window.addEventListener('hashchange', () => { clearTimeout(t); t = setTimeout(vsSave, 400); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) vsSave(); });   // C13-b: unload에 기대지 않고 숨을 때 저장
  window.addEventListener('pagehide', vsSave);
}

/* ================= v2.1 '메뉴가 가리거나 겹치지 않게': 아래쪽에 떠 있는 안내·단추가 서로 겹치면 위로 쌓음 ================= */
{
  const ids = ['calLast', 'homeBand', 'emptyTip', 'kpTip', 'vsToast'];
  const vis = el => el && !el.hidden && getComputedStyle(el).display !== 'none' && el.getClientRects().length > 0;
  let q = 0;
  const run = () => { q = 0;
    const els = ids.map(id => $(id)).filter(Boolean); els.forEach(el => { el.style.bottom = ''; el.style.left = ''; el.style.maxWidth = ''; });
    // 테마 메뉴(옆 레일·색인 탭·아래 독)를 가리지 않게: 옆이면 남은 폭 가운데로, 아래면 그 위로
    const placed = [], nav = [...document.querySelectorAll('.thnav')].find(vis);
    if (nav) { const main = nav.querySelector('.thmain'), mr = main && vis(main) ? main.getBoundingClientRect() : null;
      const r = mr && mr.height > innerHeight * .5 && mr.width < innerWidth * .4 ? mr : nav.getBoundingClientRect();   // 색인 탭은 줄 안의 메뉴만 옆에 붙음
      if (r.height > innerHeight * .5 && r.width < innerWidth * .4) { const a = r.left < innerWidth / 2 ? [r.right, innerWidth] : [0, r.left];
        els.forEach(el => { el.style.left = Math.round((a[0] + a[1]) / 2) + 'px'; el.style.maxWidth = Math.max(200, Math.round(a[1] - a[0] - 24)) + 'px'; }); }
      else if (r.top > innerHeight * .6) placed.push(r); }
    const shown = els.filter(vis).map(el => ({el, r: el.getBoundingClientRect()})).sort((a, b) => b.r.bottom - a.r.bottom);
    for (const o of shown) {
      let r = o.r;
      for (let n = 0; n < 6; n++) {
        const hit = placed.find(p => r.left < p.right && r.right > p.left && r.bottom > p.top - 8 && r.top < p.bottom + 8);
        if (!hit) break;
        o.el.style.bottom = Math.round(innerHeight - hit.top + 8) + 'px'; r = o.el.getBoundingClientRect();
      }
      placed.push(r);
    }
    // 떠 있는 안내가 쪽 맨 아래 메뉴(쪽 양식·+ 쪽 추가)를 가리지 않게, 끝까지 내리면 그 위로 올라오도록 빈칸
    let sp = $('fpad'); if (!sp) { sp = document.createElement('div'); sp.id = 'fpad'; sp.setAttribute('aria-hidden', 'true'); document.body.appendChild(sp); }
    const top = Math.min(innerHeight, ...placed.map(p => p.top));
    sp.style.height = Math.max(0, Math.round(innerHeight - top + 8)) + 'px';
  };
  const soon = () => { if (!q) q = requestAnimationFrame(run); };
  window.floatStack = soon;
  const mo = new MutationObserver(soon);
  const watch = () => { ids.concat(['note', 'cal']).forEach(id => { const el = $(id); if (el && !el.dataset.fsw) { el.dataset.fsw = 1; mo.observe(el, {attributes: true, attributeFilter: ['hidden', 'class'], childList: true, characterData: true, subtree: id !== 'note' && id !== 'cal'}); } }); };
  watch(); setTimeout(watch, 1500); mo.observe(document.documentElement, {attributes: true, attributeFilter: ['data-thm', 'class']});
  window.addEventListener('resize', soon); soon();
}
}
