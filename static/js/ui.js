// Tiện ích giao diện dùng chung (component theo design.md §6)
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const nl2br = (v) => esc(v).replace(/\n/g, '<br>');
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

const STATUS = { ongoing: 'Đang triển khai', handed_over: 'Đã bàn giao', closed: 'Đã đóng' };
const STATUS_ICON = { ongoing: 'clock', handed_over: 'inbox', closed: 'lock' };
const CONF = { public: 'Công khai', internal: 'Nội bộ', confidential: 'Mật' };
const PERSON_STATUS = { active: 'Đang làm việc', busy: 'Đang bận', left: 'Đã nghỉ' };
const ASSET_KIND = { video: 'Video', screenshot: 'Ảnh màn hình', slide: 'Slide', link: 'Link' };
const ASSET_ICON = { video: 'video', screenshot: 'image', slide: 'slides', link: 'link' };
const ASSET_TONE = { video: 'pink', screenshot: 'mint', slide: 'butter', link: 'lilac' };
const REQ_STATUS = { pending: ['Đang chờ', 'brand'], approved: ['Đã duyệt', 'sage'], rejected: ['Từ chối', 'field'] };

function toast(msg, isError) {
  const t = $('#toast');
  t.innerHTML = (isError ? icon('alert', 18) : icon('check', 18)) + `<span>${esc(msg)}</span>`;
  t.className = 'toast' + (isError ? ' error' : '');
  t.hidden = false;
  // Vùng live riêng luôn có trong DOM để trình đọc màn hình đọc được thông báo
  const sr = $('#sr-status');
  if (sr) { sr.textContent = ''; setTimeout(() => { sr.textContent = msg; }, 30); }
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { t.hidden = true; }, isError ? 4200 : 2800);
}

// Trạng thái đang xử lý cho nút: chặn bấm hai lần, báo cho trình đọc màn hình
async function busy(btn, fn) {
  if (!btn || btn.getAttribute('aria-busy') === 'true') return undefined;
  const html = btn.innerHTML;
  btn.setAttribute('aria-busy', 'true');
  btn.disabled = true;
  const ic = btn.querySelector('.ic');
  if (ic) ic.outerHTML = icon('reuse', 20, 'spin');
  try { return await fn(); } finally {
    if (btn.isConnected) { btn.innerHTML = html; btn.disabled = false; btn.removeAttribute('aria-busy'); }
  }
}

function skeleton() {
  const row = `<div class="card entity" aria-hidden="true"><div class="skel skel-tile"></div>
    <div class="entity-body"><div class="skel skel-line" style="width:30%"></div><div class="skel skel-title"></div>
    <div class="skel skel-line"></div><div class="skel skel-line" style="width:70%"></div></div></div>`;
  return `<header class="appbar hairline"><div class="appbar-inner"><div class="skel skel-title" style="width:220px"></div></div></header>
    <div class="page list" aria-busy="true"><span class="sr-only">Đang tải…</span>${row}${row}${row}</div>`;
}

function initials(name) {
  const parts = String(name || '?').trim().split(/\s+/);
  return (((parts[parts.length - 2] || '')[0] || '') + ((parts[parts.length - 1] || '')[0] || '')).toUpperCase();
}

// ---- Pill trạng thái (dot + nền nhạt) ----
function pill(text, tone = 'field', opts = {}) {
  const ic = opts.icon ? icon(opts.icon, 14) : '';
  return `<span class="pill pill-${tone} ${opts.icon || opts.noDot ? 'no-dot' : ''}">${ic}${esc(text)}</span>`;
}
function statusPill(s) {
  const tone = s === 'ongoing' ? 'brand' : s === 'handed_over' ? 'sage' : 'field';
  return pill(STATUS[s] || s, tone);
}
function confPill(c) {
  if (c === 'confidential') return pill('Mật', 'lilac', { icon: 'lock' });
  if (c === 'public') return pill('Công khai', 'mint');
  return '';
}
function demoPill(has) { return has ? pill('Có demo', 'sage', { icon: 'play' }) : ''; }
function personPill(s) {
  const tone = s === 'active' ? 'sage' : s === 'busy' ? 'brand' : 'field';
  return pill(PERSON_STATUS[s] || s, tone);
}
function reqPill(s) { const [t, tone] = REQ_STATUS[s] || [s, 'field']; return pill(t, tone); }
function tag(text) { return `<span class="tag">${esc(text)}</span>`; }

// ---- Ô icon pastel ----
function tile(iconName, tone, size = '') { return `<div class="tile ${size} tone-${tone}">${icon(iconName, size === 'xs' ? 18 : size === 'sm' ? 20 : 24)}</div>`; }
function industryTile(industry, size = '') { const [ic, tone] = industryStyle(industry); return tile(ic, tone, size); }
function avatarTile(name, size = 'sm') { return `<div class="tile ${size} avatar tone-${toneFor(name)}">${esc(initials(name))}</div>`; }

function progress(pct) {
  return `<span class="progress-inline" title="Checklist bàn giao ${pct}%"><span class="progress"><i style="width:${pct}%"></i></span>${pct}%</span>`;
}

function fmtDate(d) {
  if (!d) return '';
  const [y, m, day] = String(d).slice(0, 10).split('-');
  return day ? `${day}/${m}/${y}` : d;
}
function fmtDateTime(d) {
  if (!d) return '';
  const s = String(d);
  return `${fmtDate(s)} ${s.slice(11, 16)}`.trim();
}
function period(uc) {
  if (!uc.start_date) return '';
  return `${fmtDate(uc.start_date)} – ${uc.end_date ? fmtDate(uc.end_date) : 'nay'}`;
}
function fmtSec(s) {
  if (s === null || s === undefined) return '—';
  s = Math.round(s);
  const m = Math.floor(s / 60), r = s % 60;
  return m ? `${m}p ${String(r).padStart(2, '0')}s` : `${r}s`;
}

function options(list, selected, placeholder) {
  let html = placeholder !== undefined ? `<option value="">${esc(placeholder)}</option>` : '';
  for (const item of list) {
    const [value, label] = Array.isArray(item) ? item : [item, item];
    html += `<option value="${esc(value)}" ${String(value) === String(selected ?? '') ? 'selected' : ''}>${esc(label)}</option>`;
  }
  return html;
}

// Chip dạng select cho bộ lọc phụ
function chipSelect(name, label, list, selected) {
  const on = !!selected;
  return `<span class="chip-select ${on ? 'on' : ''}"><select name="${name}" aria-label="${esc(label)}">
    ${options(list, selected, label)}</select>${icon('chevronDown', 16)}</span>`;
}

// App bar: hairline vàng cho màn danh sách/chi tiết
function appbar({ title, sub, back, actions = '', hairline = true }) {
  return `<header class="appbar ${hairline ? 'hairline' : 'appbar-plain'}"><div class="appbar-inner">
    ${back ? `<a class="btn icon-btn btn-ghost" href="${back}" aria-label="Quay lại" title="Quay lại">${icon('arrowLeft')}</a>` : ''}
    <div class="appbar-title"><h1>${esc(title)}</h1>${sub ? `<div class="meta">${sub}</div>` : ''}</div>
    <div class="appbar-actions">${actions}</div>
  </div></header>`;
}

function emptyState({ iconName = 'search', tone = 'mint', title, body = '', action = '' }) {
  return `<div class="card empty"><div class="ring tone-${tone}" aria-hidden="true">${icon(iconName, 32)}</div>
    <h3>${esc(title)}</h3>${body ? `<p>${body}</p>` : ''}${action}</div>`;
}

// Bottom sheet (mobile) / sheet giữa màn (desktop)
function modal(html, onMount) {
  const root = $('#modal-root');
  const opener = document.activeElement;
  root.innerHTML = `<div class="sheet-backdrop"><div class="sheet" role="dialog" aria-modal="true"><div class="grabber" aria-hidden="true"></div>${html}</div></div>`;
  const sheet = root.querySelector('.sheet');
  const title = sheet.querySelector('h2, h3');
  if (title) { title.id = title.id || 'sheet-title'; sheet.setAttribute('aria-labelledby', title.id); }
  const focusables = () => $$('a[href], button:not([disabled]), input:not([disabled]):not([type=hidden]), select:not([disabled]), textarea:not([disabled])', sheet);
  const onKey = (e) => {
    if (e.key === 'Escape') { close(); return; }
    if (e.key !== 'Tab') return;
    const f = focusables();
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  };
  const close = () => {
    root.innerHTML = '';
    document.removeEventListener('keydown', onKey);
    if (opener && opener.isConnected && typeof opener.focus === 'function') opener.focus();
  };
  document.addEventListener('keydown', onKey);
  root.querySelector('.sheet-backdrop').addEventListener('click', (e) => { if (e.target.classList.contains('sheet-backdrop')) close(); });
  $$('[data-close]', root).forEach((b) => b.addEventListener('click', close));
  if (onMount) onMount(sheet, close);
  const first = sheet.querySelector('input:not([type=hidden]):not([type=radio]), textarea, select') || focusables()[0];
  if (first) first.focus();
  return close;
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (e) {
    const ta = document.createElement('textarea');
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    let ok = false;
    try { ok = document.execCommand('copy'); } catch (e2) { ok = false; }
    ta.remove();
    return ok;
  }
}

const store = {
  get(key) { try { return JSON.parse(localStorage.getItem(key)); } catch (e) { return null; } },
  set(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) { /* bỏ qua */ } },
  del(key) { try { localStorage.removeItem(key); } catch (e) { /* bỏ qua */ } },
};

// Line-art skyline cho màn đăng nhập & lời chào (minh họa chung, tự vẽ)
const SKYLINE_SVG = `<svg class="skyline" viewBox="0 0 600 160" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
  <path d="M0 158h600"/>
  <path d="M20 158V96h44v62M30 108h8M46 108h8M30 122h8M46 122h8M30 136h8M46 136h8"/>
  <path d="M80 158V60l30-14 30 14v98M96 74h8M116 74h8M96 90h8M116 90h8M96 106h8M116 106h8M96 122h8M116 122h8M104 140h12v18h-12z"/>
  <path d="M158 158V110h40v48M166 120h24M166 132h24M166 144h24"/>
  <path d="M214 158V30h48v128M226 44v100M238 44v100M250 44v100M214 30l24-18 24 18"/>
  <path d="M278 158V88h56v70M290 100h10M312 100h10M290 116h10M312 116h10M290 132h10M312 132h10"/>
  <path d="M350 158V50h36v108M358 62h20M358 76h20M358 90h20M358 104h20M358 118h20M358 132h20M368 50V36"/>
  <path d="M402 158V104c0-10 30-10 30 0v54M410 118h14M410 132h14"/>
  <path d="M446 158V74h52v84M446 74l26-16 26 16M458 88h8M478 88h8M458 104h8M478 104h8M458 120h8M478 120h8M466 140h12v18h-12z"/>
  <path d="M514 158V118h34v40M522 128h18M522 140h18"/>
  <path d="M560 158V92h30v66M568 104h14M568 118h14M568 132h14"/>
</svg>`;
