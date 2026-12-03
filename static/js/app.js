// Khởi động, khung ứng dụng (sidebar desktop · bottom nav + FAB mobile), điều hướng theo hash
const App = {
  user: null,
  tax: null,
  pending: 0,

  canCreate() { return this.user && ['admin', 'sales', 'pm', 'sa'].includes(this.user.role); },

  async start() {
    window.addEventListener('hashchange', () => this.route());
    try {
      const me = await API.get('/api/me');
      this.user = me.user;
      await this.afterLogin();
    } catch (e) {
      this.renderLogin();
    }
  },

  async afterLogin() {
    this.tax = await API.get('/api/taxonomy');
    await this.refreshPending();
    this.renderShell();
    this.route();
  },

  async refreshPending() {
    try {
      const r = await API.get('/api/access-requests');
      this.pending = r.to_decide.length;
    } catch (e) { this.pending = 0; }
    $$('[data-pending]').forEach((el) => { el.innerHTML = `<span class="sr-only">Chờ duyệt: </span>${this.pending}`; el.hidden = !this.pending; });
  },

  // ---------- Đăng nhập (design.md §5.7) ----------
  renderLogin() {
    const accounts = [['linh', 'Sales'], ['minh', 'Sales'], ['duc', 'PM'], ['khoa', 'SA'], ['hung', 'Dev'], ['admin', 'Knowledge Manager']];
    $('#app').innerHTML = `
      <div class="auth">
        <section class="auth-hero">
          <div class="brand brand-flat"><div class="brand-mark">${icon('layers', 22)}</div>
            <div><div class="brand-name">Knowledge Hub</div><div class="brand-sub">Savvycom · DKMS</div></div></div>
          <h2>Tìm use case, demo và người phụ trách trong một nơi.</h2>
          <p>Kho tri thức dự án nối tài liệu sales trên OneDrive và thông tin kỹ thuật trên Jira.</p>
          ${SKYLINE_SVG}
        </section>
        <section class="auth-sheet">
          <form class="auth-form" id="login-form">
            <h1>Đăng nhập</h1>
            <p class="meta">Dùng tài khoản demo bên dưới để trải nghiệm từng vai trò.</p>
            <div class="field"><label for="lg-u">Tên đăng nhập</label><input id="lg-u" name="username" autocomplete="username" required></div>
            <div class="field"><label for="lg-p">Mật khẩu</label><input id="lg-p" name="password" type="password" autocomplete="current-password" required></div>
            <button class="btn btn-cta btn-round">Đăng nhập ${icon('arrowRight', 20)}</button>
            <div class="caps mt-8" id="demo-label">Tài khoản demo</div>
            <div class="demo-accounts" role="group" aria-labelledby="demo-label">
              ${accounts.map(([u, r]) => `<button type="button" class="chip sm" data-u="${u}">${icon('user', 16)}${u} · ${r}</button>`).join('')}
            </div>
            <p class="meta">Mật khẩu: <b>demo123</b> · admin dùng <b>admin123</b></p>
          </form>
        </section>
      </div>`;
    const form = $('#login-form');
    $$('[data-u]').forEach((b) => b.addEventListener('click', () => {
      form.username.value = b.dataset.u;
      form.password.value = b.dataset.u === 'admin' ? 'admin123' : 'demo123';
      form.requestSubmit();
    }));
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      await busy($('button.btn-cta', form), async () => {
        try {
          const r = await API.post('/api/login', { username: form.username.value, password: form.password.value });
          this.user = r.user;
          if (!location.hash) location.hash = '#/home';
          await this.afterLogin();
        } catch (err) { toast(err.message, true); form.password.select(); }
      });
    });
  },

  // ---------- Khung ----------
  navItems() {
    const isAdmin = this.user.role === 'admin';
    return {
      main: [
        ['home', '#/home', 'home', 'Trang chủ'],
        ['knowledge', '#/knowledge', 'layers', 'Knowledge Repository'],
        ['people', '#/people', 'users', 'Hỏi ai?'],
        ['requests', '#/requests', 'key', 'Yêu cầu quyền'],
      ],
      more: [
        ['knowledge-analytics', '#/knowledge-analytics', 'chart', 'Knowledge Analytics'],
        ['knowledge-requests', '#/knowledge-requests', 'key', 'Knowledge Access'],
        ['stats', '#/stats', 'chart', 'Thống kê sử dụng'],
        ...(isAdmin ? [['admin', '#/admin', 'sliders', 'Bộ phân loại']] : []),
      ],
    };
  },

  renderShell() {
    const u = this.user;
    const nav = this.navItems();
    const navLink = ([key, href, ic, label]) => `<a class="nav-item" href="${href}" data-nav="${key}">${icon(ic)}<span>${label}</span>
      ${key === 'requests' ? `<span class="badge" data-pending ${this.pending ? '' : 'hidden'}><span class="sr-only">Chờ duyệt: </span>${this.pending}</span>` : ''}</a>`;
    $('#app').innerHTML = `
      <div class="shell">
        <aside class="sidebar">
          <div class="brand"><div class="brand-mark">${icon('layers', 22)}</div>
            <div><div class="brand-name">Knowledge Hub</div><div class="brand-sub">Savvycom · DKMS v1.0</div></div></div>
          <nav aria-label="Điều hướng chính" class="stack-4 nav-group">
            ${nav.main.map(navLink).join('')}
            ${this.canCreate() ? navLink(['new', '#/uc/new', 'plus', 'Thêm use case']) : ''}
          </nav>
          <nav aria-labelledby="nav-admin" class="stack-4 nav-group">
            <div class="nav-sep caps" id="nav-admin">Quản trị & thống kê</div>
            ${nav.more.map(navLink).join('')}
          </nav>
          <div class="userbox">
            ${avatarTile(u.full_name, 'sm')}
            <div class="grow"><div class="name">${esc(u.full_name)}</div><div class="meta">${esc(u.role_label)}</div></div>
            <button class="btn icon-btn sm btn-ghost" id="logout" title="Đăng xuất" aria-label="Đăng xuất">${icon('logout', 20)}</button>
          </div>
        </aside>
        <main class="main" id="view"></main>
      </div>
      <nav class="bottom-nav mobile-only" aria-label="Điều hướng nhanh">
        <a class="bn-item" href="#/home" data-nav="home">${icon('home')}Trang chủ</a>
        <a class="bn-item" href="#/knowledge" data-nav="knowledge">${icon('search')}Tra cứu</a>
        ${this.canCreate() ? `<a class="fab" href="#/uc/new" aria-label="Thêm use case">${icon('plus', 26)}</a>` : `<a class="bn-item" href="#/requests" data-nav="requests">${icon('key')}Yêu cầu<span class="badge" data-pending ${this.pending ? '' : 'hidden'}>${this.pending}</span></a>`}
        <a class="bn-item" href="#/people" data-nav="people">${icon('users')}Hỏi ai?</a>
        <button class="bn-item" id="more-btn" data-nav="more" aria-haspopup="dialog">${icon('grid')}Thêm</button>
      </nav>`;
    $('#logout').addEventListener('click', () => this.logout());
    $('#more-btn').addEventListener('click', () => this.moreSheet());
  },

  moreSheet() {
    const items = [...(this.canCreate() ? [['requests', '#/requests', 'key', 'Yêu cầu quyền']] : []), ...this.navItems().more];
    modal(`<div class="row-nowrap mb-12">${avatarTile(this.user.full_name, 'sm')}
        <div><h2 class="text-16">${esc(this.user.full_name)}</h2><div class="meta">${esc(this.user.role_label)}</div></div></div>
      <div class="sheet-menu">
        ${items.map(([, href, ic, label]) => `<a href="${href}" data-close>${tile(ic, toneFor(label), 'sm')}${label}<span class="chev">${icon('chevronRight', 20)}</span></a>`).join('')}
        <button id="m-logout">${tile('logout', 'field', 'sm')}Đăng xuất</button>
      </div>`, (m, close) => { $('#m-logout', m).addEventListener('click', () => { close(); this.logout(); }); });
  },

  async logout() {
    try { await API.post('/api/logout'); } catch (e) { /* bỏ qua */ }
    this.user = null;
    location.hash = '';
    this.renderLogin();
  },

  parseHash() {
    const raw = location.hash.replace(/^#/, '') || '/home';
    const [path, qs] = raw.split('?');
    const params = Object.fromEntries(new URLSearchParams(qs || ''));
    return { parts: path.split('/').filter(Boolean), params };
  },

  async route() {
    if (!this.user) return;
    const view = $('#view');
    if (!view) return;
    const { parts, params } = this.parseHash();
    const [a, b, c] = parts;
    if (a === 'search') {
      const query = new URLSearchParams(params).toString();
      location.replace('#/knowledge/projects' + (query ? '?' + query : ''));
      return;
    }
    let nav = a || 'home';
    if (a === 'uc') nav = b === 'new' ? 'new' : 'knowledge';
    $$('[data-nav]').forEach((el) => {
      const on = el.dataset.nav === nav;
      el.classList.toggle('active', on);
      if (el.tagName === 'A') { if (on) el.setAttribute('aria-current', 'page'); else el.removeAttribute('aria-current'); }
    });
    window.scrollTo(0, 0);
    // Chỉ hiện skeleton khi tải lâu hơn 150ms, tránh nháy màn hình
    const token = (this._routeToken = (this._routeToken || 0) + 1);
    const skelTimer = setTimeout(() => { if (this._routeToken === token) view.innerHTML = skeleton(); }, 150);
    try {
      if (!a || a === 'home') await Views.home(view);
      else if (a === 'knowledge' && b === 'projects') await Views.projects(view, params);
      else if (a === 'knowledge' && b === 'new') await Knowledge.edit(view,null);
      else if (a === 'knowledge' && b && c === 'edit') await Knowledge.edit(view,Number(b));
      else if (a === 'knowledge' && b) await Knowledge.detail(view, Number(b), params);
      else if (a === 'knowledge') await Knowledge.list(view, params);
      else if (a === 'knowledge-analytics') await Knowledge.analytics(view);
      else if (a === 'knowledge-requests') await Knowledge.requests(view, params);
      else if (a === 'uc' && b === 'new') await Views.edit(view, null);
      else if (a === 'uc' && b && c === 'edit') await Views.edit(view, Number(b));
      else if (a === 'uc' && b) await Views.detail(view, Number(b));
      else if (a === 'people') await Views.people(view, params);
      else if (a === 'requests') await Views.requests(view, params);
      else if (a === 'stats') await Views.stats(view);
      else if (a === 'admin') await Views.admin(view);
      else view.innerHTML = appbar({ title: 'Không tìm thấy trang' }) + `<div class="page">${emptyState({ iconName: 'alert', title: 'Trang này không tồn tại', action: '<a class="btn" href="#/home">Về trang chủ</a>' })}</div>`;
    } catch (err) {
      if (err.status === 401) { this.user = null; this.renderLogin(); return; }
      view.innerHTML = appbar({ title: 'Có lỗi', back: 'javascript:history.back()' }) + `<div class="page">${emptyState({ iconName: 'alert', tone: 'pink', title: err.message, action: '<a class="btn" href="#/home">Về trang chủ</a>' })}</div>`;
    } finally {
      clearTimeout(skelTimer);
    }
    // Đưa focus về tiêu đề trang mới để người dùng bàn phím/trình đọc màn hình biết đã chuyển trang
    const h1 = $('#view h1');
    if (h1 && this._routed) { h1.setAttribute('tabindex', '-1'); h1.focus({ preventScroll: true }); }
    this._routed = true;
  },
};

document.addEventListener('DOMContentLoaded', () => App.start());
