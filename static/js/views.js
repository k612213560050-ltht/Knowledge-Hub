// Các màn hình. Mọi danh sách theo cùng một mẫu (design.md §7):
// Collection = Search + Chip trạng thái + Entity card (+ CTA tạo mới) · Detail = Header + Timeline + Khối thông tin + Hành động
const Views = {
  // ================= TRANG CHỦ: lối tắt + thông báo =================
  async home(view) {
    const u = App.user;
    const [recent, reqs, mine] = await Promise.all([
      API.get('/api/use-cases', { sort: 'updated', log: '0' }),
      API.get('/api/access-requests'),
      u.person_id ? API.get('/api/use-cases', { pic: u.person_id, sort: 'completeness', log: '0' }) : Promise.resolve({ results: [] }),
    ]);
    const firstName = u.full_name.trim().split(/\s+/).pop();
    const todo = mine.results.filter((r) => r.status !== 'ongoing' && r.completeness < 100).sort((a, b) => a.completeness - b.completeness);
    const quick = [
      ['Knowledge Repository', '#/knowledge', 'layers', 'mint'],
      ['Knowledge Analytics', '#/knowledge-analytics', 'chart', 'sage'],
      ['Healthcare', '#/knowledge/projects?industry=Healthcare', ...industryStyle('Healthcare')],
      ['Ngân hàng & Tài chính', '#/knowledge/projects?industry=' + encodeURIComponent('Banking & Finance'), ...industryStyle('Banking & Finance')],
      ['Dự án có AI', '#/knowledge/projects?technology=' + encodeURIComponent('AI/ML'), 'sparkles', 'lilac'],
      ['Có demo sẵn', '#/knowledge/projects?has_demo=1', 'play', 'sage'],
      ['Hỏi ai?', '#/people', 'users', 'mint'],
      ['Yêu cầu quyền', '#/requests', 'key', 'butter'],
      App.canCreate() ? ['Thêm use case', '#/uc/new', 'plus', 'pink'] : ['Thống kê', '#/stats', 'chart', 'pink'],
      ['Knowledge Access', '#/knowledge-requests', 'key', 'mint'],
    ];
    view.innerHTML = `
      ${appbar({ title: 'Trang chủ', hairline: false })}
      <div class="page stack-24">
        <section class="welcome">
          <div class="stack grow">
            <div><h2 class="welcome-title">Chào ${esc(firstName)},</h2><p class="meta welcome-sub">Hôm nay khách cần use case nào? Gõ theo cách khách mô tả.</p></div>
            <form class="row-nowrap welcome-form" id="home-search">
              <label class="search search-field grow">${icon('search', 20)}<input name="q" placeholder="Ví dụ: AI y tế, eKYC ngân hàng, app giao hàng…" aria-label="Tìm use case"></label>
              <button class="btn btn-cta">${icon('search', 20)}Tìm kiếm</button>
            </form>
          </div>
          <svg class="art desktop-only" viewBox="0 0 220 140" width="220" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M10 138h200M30 138V70h40v68M40 82h8M54 82h8M40 96h8M54 96h8M40 110h8M54 110h8M84 138V36l28-14 28 14v102M98 50h8M120 50h8M98 66h8M120 66h8M98 82h8M120 82h8M98 98h8M120 98h8M106 118h12v20h-12zM154 138V88h44v50M162 100h28M162 112h28M162 124h28"/>
          </svg>
        </section>

        <section>
          <div class="section-head"><h2>Lối tắt</h2></div>
          <div class="quick">${quick.map(([label, href, ic, tone]) => `
            <a class="qtile" href="${href}">${esc(label)}
              ${href === '#/requests' && App.pending ? `<span class="badge">${App.pending}</span>` : ''}
              <span class="ring tone-${tone}">${icon(ic, 24)}</span></a>`).join('')}</div>
        </section>

        <section>
          <div class="section-head"><h2>Mới cập nhật</h2><a class="inline-link" href="#/knowledge/projects?sort=updated">Xem tất cả ${icon('chevronRight', 16)}</a></div>
          <div class="notices">${recent.results.slice(0, 6).map((r) => `
            <a class="card notice" href="#/uc/${r.id}">
              <div class="row-nowrap"><span class="entity-id">#${esc(r.code)}</span><span class="spacer"></span>${statusPill(r.status)}</div>
              <h3 class="clamp-2">${esc(r.title)}</h3>
              <p class="entity-desc clamp-2">${r.restricted ? 'Thẻ mật: cần xin quyền để xem chi tiết.' : esc(r.summary)}</p>
              <span class="meta">${esc(r.industry || '')} · ${fmtDate(r.updated_at)}</span>
            </a>`).join('')}</div>
        </section>

        <section class="grid g2">
          <div class="card card-lg">
            <div class="card-head">${tile('key', 'butter', 'sm')}<h3 class="grow">Yêu cầu chờ bạn duyệt</h3>${reqs.to_decide.length ? pill(String(reqs.to_decide.length), 'brand', { noDot: true }) : ''}</div>
            ${reqs.to_decide.length ? reqs.to_decide.slice(0, 4).map((r) => `
              <a class="task-row" href="#/requests">${avatarTile(r.requester, 'xs')}
                <div class="grow"><div class="item-title">${esc(r.requester)} xin xem #${esc(r.code)}</div>
                <div class="meta clamp-2">${esc(r.reason)}</div></div>${icon('chevronRight', 20)}</a>`).join('')
              : '<p class="meta">Không có yêu cầu nào. Yêu cầu xem thẻ Mật mà bạn là PIC sẽ hiện ở đây.</p>'}
          </div>
          <div class="card card-lg">
            <div class="card-head">${tile('checklist', 'sage', 'sm')}<h3 class="grow">Thẻ của bạn thiếu checklist bàn giao</h3>${todo.length ? pill(String(todo.length), 'brand', { noDot: true }) : ''}</div>
            ${todo.length ? todo.slice(0, 4).map((r) => `
              <a class="task-row" href="#/uc/${r.id}">${industryTile(r.industry, 'xs')}
                <div class="grow"><div class="clamp-2 item-title">${esc(r.title)}</div><div class="meta">#${esc(r.code)} · ${STATUS[r.status]}</div></div>
                ${progress(r.completeness)}</a>`).join('')
              : `<p class="meta">${u.person_id ? 'Các thẻ bạn phụ trách đã đủ checklist.' : 'Tài khoản này chưa gắn với hồ sơ PIC.'}</p>`}
          </div>
        </section>
      </div>`;
    $('#home-search').addEventListener('submit', (e) => {
      e.preventDefault();
      const q = e.target.q.value.trim();
      location.hash = '#/knowledge/projects' + (q ? '?q=' + encodeURIComponent(q) : '');
    });
  },

  // ================= TÌM KIẾM (Collection) =================
  async projects(view, params) {
    const tax = App.tax;
    const p = Object.assign({}, params);
    const data = await API.get('/api/use-cases', p);
    const sc = data.status_counts || {};
    const anyFilter = ['industry', 'problem', 'technology', 'service', 'has_demo', 'showcase', 'pic'].some((k) => p[k]);
    const statusChips = [['', 'Tất cả', 'layers', sc.all], ...Object.entries(STATUS).map(([k, l]) => [k, l, STATUS_ICON[k], sc[k] || 0])];

    view.innerHTML = `
      ${appbar({ title: 'Knowledge Repository', sub: 'Tra cứu tài liệu và dự án để tái sử dụng.',
        actions: App.canCreate() ? `<a class="btn btn-cta desktop-only" href="#/uc/new">${icon('plus', 20)}Thêm use case</a>` : '' })}
      <div class="page">
        <div class="toolbar">
          ${Knowledge.browseTabs('projects', p.q)}
          <form id="search-form"><label class="search">${icon('search', 20)}
            <input name="q" value="${esc(p.q || '')}" placeholder="Ví dụ: AI y tế, ekyc ngân hàng, app giao hàng…" aria-label="Từ khóa">
            ${p.q ? `<button type="button" class="btn icon-btn sm btn-ghost" id="clear-q" aria-label="Xóa từ khóa">${icon('x', 18)}</button>` : ''}
          </label></form>
          <div class="chips" role="group" aria-label="Lọc theo trạng thái dự án">${statusChips.map(([k, l, ic, n]) => `
            <button class="chip ${String(p.status || '') === k ? 'on' : ''}" data-status="${k}" aria-pressed="${String(p.status || '') === k}">
              ${String(p.status || '') === k ? icon('check', 18) : icon(ic, 18)}${l}<span class="count">${n ?? 0}</span></button>`).join('')}
          </div>
          <div class="chips wrap" id="filters" role="group" aria-label="Bộ lọc phụ">
            ${chipSelect('industry', 'Lĩnh vực', tax.industry, p.industry)}
            ${chipSelect('problem', 'Loại bài toán', tax.problem, p.problem)}
            ${chipSelect('technology', 'Công nghệ', tax.technology, p.technology)}
            ${chipSelect('service', 'Dịch vụ', tax.service, p.service)}
            <button class="chip ${p.has_demo === '1' ? 'on' : ''}" data-toggle="has_demo" aria-pressed="${p.has_demo === '1'}">${icon('play', 18)}Có demo</button>
            <button class="chip ${p.showcase === '1' ? 'on' : ''}" data-toggle="showcase" aria-pressed="${p.showcase === '1'}">${icon('eye', 18)}Được nêu tên khách</button>
            ${anyFilter ? `<button class="btn btn-sm btn-ghost" id="clear-filters">${icon('x', 16)}Xóa bộ lọc</button>` : ''}
          </div>
        </div>
        <div class="result-meta">
          <span class="meta"><b class="text-ink">${data.count}</b> thẻ use case${data.query && data.expanded_terms.some((t) => Array.isArray(t)) ? ' · đã mở rộng từ đồng nghĩa' : ''}</span>
          <label class="sort-wrap"><span class="desktop-only">Sắp xếp:&nbsp;</span><select class="sort" id="sort">${options([
            ['relevance', 'Liên quan nhất'], ['newest', 'Mới nhất'], ['updated', 'Mới cập nhật'], ['popular', 'Dùng nhiều nhất'], ['completeness', 'Đầy đủ nhất'],
          ], data.sort)}</select>${icon('chevronDown', 14)}</label>
        </div>
        <div class="list" id="results" aria-live="polite">
          ${data.count ? data.results.map((r) => Views.entityCard(r)).join('') : emptyState({
            iconName: 'search', tone: 'mint', title: 'Chưa có thẻ nào khớp',
            body: 'Tri thức này có thể đang nằm trong đầu ai đó. Lượt tìm không ra kết quả được ghi lại để Knowledge Manager bổ sung.',
            action: `<a class="btn" href="#/people${p.industry ? '?domain=' + encodeURIComponent(p.industry) : ''}">${icon('users', 20)}Xem ai phụ trách mảng này</a>`,
          })}
        </div>
      </div>`;

    const go = (patch) => {
      const next = Object.assign({}, p, patch);
      const qs = new URLSearchParams();
      Object.entries(next).forEach(([k, v]) => { if (v) qs.set(k, v); });
      location.hash = '#/knowledge/projects' + (qs.toString() ? '?' + qs : '');
    };
    $('#search-form').addEventListener('submit', (e) => { e.preventDefault(); go({ q: e.target.q.value.trim() }); });
    const cq = $('#clear-q'); if (cq) cq.addEventListener('click', () => go({ q: '' }));
    $$('[data-status]').forEach((b) => b.addEventListener('click', () => go({ status: b.dataset.status })));
    $$('#filters select').forEach((s) => s.addEventListener('change', () => go({ [s.name]: s.value })));
    $$('[data-toggle]').forEach((b) => b.addEventListener('click', () => go({ [b.dataset.toggle]: p[b.dataset.toggle] === '1' ? '' : '1' })));
    const cf = $('#clear-filters');
    if (cf) cf.addEventListener('click', () => go({ industry: '', problem: '', technology: '', service: '', has_demo: '', showcase: '', pic: '' }));
    $('#sort').addEventListener('change', (e) => go({ sort: e.target.value }));
  },

  entityCard(r) {
    const pics = r.pics.slice(0, 2).map((x) => `${esc(x.full_name)} (${esc(x.role)})`).join(', ') + (r.pics.length > 2 ? ` +${r.pics.length - 2}` : '');
    const techs = r.technologies.slice(0, 4).map(tag).join('') + (r.technologies.length > 4 ? tag('+' + (r.technologies.length - 4)) : '');
    return `<article class="card entity linked">
      ${industryTile(r.industry)}
      <div class="entity-body">
        <div class="entity-top"><span class="entity-id">#${esc(r.code)}</span><span class="meta">· ${esc(r.industry || 'Chưa phân loại')}</span>
          <span class="entity-pills">${confPill(r.confidentiality)}${demoPill(r.has_demo)}${statusPill(r.status)}</span></div>
        <h3 class="entity-title"><a class="entity-link" href="#/uc/${r.id}">${esc(r.title)}</a></h3>
        <p class="entity-desc clamp-2">${r.restricted ? 'Thẻ mật: nội dung chi tiết cần xin quyền. Vẫn xem được lĩnh vực, công nghệ và người phụ trách.' : esc(r.summary)}</p>
        <div class="entity-meta">
          <span>${icon('building', 18)}<span class="sr-only">Khách hàng: </span>${esc(r.client_display)}</span>
          ${pics ? `<span>${icon('user', 18)}<span class="sr-only">Người phụ trách: </span>${pics}</span>` : ''}
          ${period(r) ? `<span>${icon('calendar', 18)}<span class="sr-only">Thời gian: </span>${period(r)}</span>` : ''}
        </div>
        <div class="entity-foot">
          <div class="tags">${techs}</div><span class="spacer"></span>
          <span class="meta row-nowrap"><span title="Lượt xem" class="row-nowrap">${icon('eye', 16)}<span class="sr-only">Lượt xem</span>${r.views}</span>&nbsp;&nbsp;<span title="Lượt tái sử dụng" class="row-nowrap">${icon('reuse', 16)}<span class="sr-only">Lượt tái sử dụng</span>${r.reuses}</span></span>
          ${progress(r.completeness)}
        </div>
      </div>
    </article>`;
  },

  timeline(uc) {
    const order = ['ongoing', 'handed_over', 'closed'];
    const idx = order.indexOf(uc.status);
    const steps = [['Đang triển khai', fmtDate(uc.start_date)], ['Đã bàn giao', fmtDate(uc.end_date)], ['Đã đóng', '']];
    return `<div class="timeline">${steps.map(([label, date], i) => {
      const cls = i < idx || (i === idx && i === order.length - 1) ? 'done' : i === idx ? 'current' : '';
      return `<div class="tl-step ${cls}"><span class="tl-dot">${cls === 'done' ? icon('check', 12) : ''}</span>
        <span class="tl-label">${label}</span><span class="tl-date">${date || (i === idx ? 'Hiện tại' : '')}</span></div>`;
    }).join('')}</div>`;
  },

  // ================= CHI TIẾT (Detail) =================
  async detail(view, id) {
    const uc = await API.get(`/api/use-cases/${id}`);
    const canEdit = uc.editable_fields.length > 0;
    const projectField = (label, value, wide = false) => `<div${wide ? ' class="wide"' : ''}>
      <dt>${label}</dt><dd>${value || '<span class="meta">—</span>'}</dd></div>`;

    const pics = uc.pics.length ? uc.pics.map((p) => `
      <div class="person">${avatarTile(p.full_name, 'sm')}
        <div class="grow"><div class="row-nowrap"><span class="name">${esc(p.full_name)}</span><span class="spacer"></span>${personPill(p.status)}</div>
          <div class="meta">${esc(p.role)} · ${esc(p.title || '')}</div>
          ${p.email && p.status !== 'left' ? `<a class="meta inline-link" href="mailto:${esc(p.email)}">${icon('mail', 16)}${esc(p.email)}</a>` : ''}
          ${p.status === 'left' ? '<div class="meta mt-4">Đã nghỉ: hỏi người khác trong dự án.</div>' : ''}
        </div></div>`).join('') : '<p class="meta">Chưa gán người phụ trách.</p>';

    const checklist = uc.checklist.map((c) => `
      <label class="check ${canEdit ? '' : 'readonly'}"><input type="checkbox" data-check="${c.key}" ${c.done ? 'checked' : ''} ${canEdit ? '' : 'disabled'}>
        <span class="box">${icon('check', 14)}</span><span class="lbl">${esc(c.label)}</span></label>`).join('');

    let body;
    if (uc.restricted) {
      const req = uc.my_request;
      body = `
        <div class="callout">${tile('lock', 'lilac')}
          <div class="stack grow">
            <div><h3>Thẻ này được đánh dấu Mật</h3>
              <p class="meta callout-body">Giải pháp, kết quả, tài liệu và demo chỉ hiện khi PIC của dự án hoặc Knowledge Manager duyệt.</p></div>
            ${req && req.status === 'pending' ? `<div class="row">${reqPill('pending')}<span class="meta">Đã gửi yêu cầu lúc ${fmtDateTime(req.created_at)}</span></div>`
              : `<div class="row"><button class="btn btn-cta" id="req-access">${icon('key', 20)}${req && req.status === 'rejected' ? 'Gửi lại yêu cầu' : 'Xin quyền xem chi tiết'}</button>
                ${req && req.status === 'rejected' ? `<span class="meta">Yêu cầu trước bị từ chối. Ghi lý do cụ thể hơn hoặc liên hệ PIC.</span>` : ''}</div>`}
          </div></div>
        <div class="card card-lg"><div class="card-head">${tile('shield', 'lilac', 'sm')}<h3 class="grow">Thông tin được phép xem</h3></div>
          <dl class="detail-facts project-facts">
            ${projectField('Khách hàng', esc(uc.client_display))}
            ${projectField('Loại bài toán', esc(uc.problem || ''))}
            ${projectField('Công nghệ', uc.technologies.length ? `<div class="tags">${uc.technologies.map(tag).join('')}</div>` : '')}
            ${projectField('Dịch vụ', uc.services.length ? `<div class="tags">${uc.services.map(tag).join('')}</div>` : '')}
            ${projectField('Demo', uc.has_demo ? 'Có tài sản demo' : 'Chưa có')}
          </dl></div>`;
    } else {
      const links = [
        uc.onedrive_url ? ['folder', 'mint', 'Thư mục tài liệu sales', 'OneDrive · proposal, hợp đồng, case study', uc.onedrive_url] : null,
        uc.jira_url ? ['ticket', 'lilac', 'Project trên Jira', 'Jira · task, tài liệu kỹ thuật', uc.jira_url] : null,
      ].filter(Boolean);
      const assets = uc.demo_assets.map((a) => [ASSET_ICON[a.kind] || 'link', ASSET_TONE[a.kind] || 'mint', a.title, ASSET_KIND[a.kind] || a.kind, a.url]);
      const linkRow = ([ic, tone, title, sub, url]) => `<a class="detail-resource" href="${esc(url)}" target="_blank" rel="noopener">${tile(ic, tone, 'sm')}
        <div class="grow"><div>${esc(title)}</div><div class="meta">${esc(sub)}</div></div>${icon('external', 18)}</a>`;
      body = `
        <section class="summary project-summary">
          <div class="card-head">${tile('file', 'mint', 'sm')}<h3>Tóm tắt cho sales</h3></div>
          <p class="lead">${nl2br(uc.summary || 'Chưa có tóm tắt.')}</p>
          <div class="row">
            <button class="btn btn-cta" id="copy-showcase">${icon('copy', 20)}Copy mô tả cho proposal</button>
            <button class="btn" id="mark-reuse">${icon('reuse', 20)}Đánh dấu đã tái sử dụng</button>
          </div>
          ${!uc.showcase_allowed ? `<p class="meta mt-12">Đoạn copy dùng tên ẩn danh "${esc(uc.client_alias || 'một khách hàng')}" vì khách chưa cho phép nêu tên.</p>` : ''}
        </section>
        <div class="card card-lg">
          <div class="card-head">${tile('briefcase', 'butter', 'sm')}<h3 class="grow">Kinh doanh</h3><span class="meta">Sales · OneDrive</span></div>
          <dl class="detail-facts project-facts">
            ${projectField('Khách hàng', esc(uc.client_display) + (uc.client_alias && uc.client_name ? `<div class="meta">Tên ẩn danh: ${esc(uc.client_alias)}</div>` : ''))}
            ${projectField('Loại bài toán', esc(uc.problem || ''))}
            ${projectField('Bài toán của khách', nl2br(uc.business_challenge || ''), true)}
            ${projectField('Giá trị mang lại', nl2br(uc.business_value || ''), true)}
            ${projectField('Dịch vụ', uc.services.length ? `<div class="tags">${uc.services.map(tag).join('')}</div>` : '', true)}
          </dl>
        </div>
        <div class="card card-lg">
          <div class="card-head">${tile('code', 'mint', 'sm')}<h3 class="grow">Kỹ thuật</h3><span class="meta">PM · SA · Dev · Jira</span></div>
          <dl class="detail-facts project-facts">
            ${projectField('Giải pháp', nl2br(uc.solution || ''), true)}
            ${projectField('Tính năng chính', uc.key_features ? `<div class="tags">${uc.key_features.split(/;|\n/).filter((s) => s.trim()).map((s) => tag(s.trim())).join('')}</div>` : '', true)}
            ${projectField('Công nghệ', uc.technologies.length ? `<div class="tags">${uc.technologies.map(tag).join('')}</div>` : '', true)}
          </dl>
        </div>
        <div class="card card-lg">
          <div class="card-head">${tile('play', 'pink', 'sm')}<h3 class="grow">Demo & đính kèm</h3><span class="meta">${assets.length} tài sản demo</span></div>
          ${!assets.length ? `<p class="meta py-empty">Chưa lưu demo. ${uc.status === 'ongoing' ? 'Dự án đang chạy: hãy quay video demo trước ngày bàn giao.' : 'Môi trường demo có thể đã tắt sau bàn giao. Liên hệ PIC kỹ thuật.'}</p>` : ''}
          ${assets.length || links.length ? `<div class="detail-resources">${[...assets, ...links].map(linkRow).join('')}</div>` : ''}
        </div>
        <div class="card card-lg">
          <div class="card-head">${tile('bulb', 'butter', 'sm')}<h3 class="grow">Bài học rút ra</h3></div>
          <p>${nl2br(uc.lessons_learned || '') || '<span class="meta">Chưa ghi nhận.</span>'}</p>
        </div>`;
    }

    view.innerHTML = `
      ${appbar({ title: '#' + uc.code, sub: esc(uc.industry || ''), back: 'javascript:history.back()', actions: `
        ${canEdit ? `<a class="btn" href="#/uc/${uc.id}/edit">${icon('edit', 20)}<span class="desktop-only">Sửa thẻ</span></a>` : ''}
        ${uc.can_delete ? `<button class="btn icon-btn btn-danger" id="del" aria-label="Xóa thẻ">${icon('trash', 20)}</button>` : ''}` })}
      <div class="page stack-24">
        <section class="card detail-hero">
          <div class="detail-head">${industryTile(uc.industry)}
            <div class="grow">
              <div class="entity-top"><span class="entity-id">#${esc(uc.code)}</span>
                <span class="entity-pills">${confPill(uc.confidentiality)}${uc.showcase_allowed ? pill('Được nêu tên khách', 'mint') : ''}${statusPill(uc.status)}</span></div>
              <h2 class="detail-title">${esc(uc.title)}</h2>
              ${uc.tags.length ? `<div class="tags">${uc.tags.map((t) => tag('#' + t)).join('')}</div>` : ''}
            </div>
          </div>
          ${period(uc) ? `<div class="detail-period meta">${icon('calendar', 18)}${esc(period(uc))}</div>` : ''}
          ${Views.timeline(uc)}
        </section>
        <div class="detail">
          <div class="stack">${body}</div>
          <aside class="stack">
            <a class="detail-resource project-repository" href="#/knowledge?project_id=${uc.id}">
              ${tile('layers', 'mint', 'sm')}<span class="grow">Tài liệu trong Repository</span>${icon('arrowRight', 18)}
            </a>
            <div class="card card-lg"><div class="card-head">${tile('users', 'mint', 'sm')}<h3 class="grow">Hỏi ai?</h3></div>${pics}</div>
            <div class="card card-lg">
              <div class="card-head">${tile('checklist', 'sage', 'sm')}<h3 class="grow">Checklist bàn giao</h3><span id="completeness">${progress(uc.completeness)}</span></div>
              ${checklist}
              ${canEdit ? '' : '<p class="meta mt-8">Chỉ PIC hoặc người tạo thẻ cập nhật được.</p>'}
            </div>
            <div class="card card-lg">
              <div class="card-head">${tile('chart', 'lilac', 'sm')}<h3>Lượt sử dụng</h3></div>
              <dl class="kv compact">
                <dt>Lượt xem</dt><dd>${uc.stats.views}</dd>
                <dt>Tái sử dụng</dt><dd>${uc.stats.reuses} lần · copy ${uc.stats.copies} lần</dd>
                <dt>Cập nhật</dt><dd>${fmtDateTime(uc.updated_at)}${uc.updated_by_name ? '<div class="meta">bởi ' + esc(uc.updated_by_name) + '</div>' : ''}</dd>
              </dl>
            </div>
          </aside>
        </div>
      </div>`;

    $$('[data-check]').forEach((cb) => cb.addEventListener('change', async () => {
      try {
        const r = await API.post(`/api/use-cases/${id}/checklist`, { item_key: cb.dataset.check, done: cb.checked });
        $('#completeness').innerHTML = progress(r.completeness);
      } catch (e) { cb.checked = !cb.checked; toast(e.message, true); }
    }));
    const copyBtn = $('#copy-showcase');
    if (copyBtn) copyBtn.addEventListener('click', async () => {
      const ok = await copyText(uc.showcase_text);
      copyBtn.innerHTML = `${icon('check', 20)}Đã copy`;
      setTimeout(() => { if (copyBtn.isConnected) copyBtn.innerHTML = `${icon('copy', 20)}Copy mô tả cho proposal`; }, 2000);
      if (ok) {
        await API.post(`/api/use-cases/${id}/events`, { type: 'copy_summary' });
        toast('Đã copy. Dán vào proposal hoặc email.');
      } else {
        modal(`<h2>Copy thủ công</h2><pre class="showcase">${esc(uc.showcase_text)}</pre><div class="sheet-actions"><button class="btn" data-close>Đóng</button></div>`);
      }
    });
    const reuseBtn = $('#mark-reuse');
    if (reuseBtn) reuseBtn.addEventListener('click', () => {
      const purposes = ['Proposal / báo giá', 'Gặp khách / demo', 'Ước lượng effort', 'Tham khảo giải pháp', 'Onboarding', 'Khác'];
      modal(`<h2>Đánh dấu đã tái sử dụng</h2>
        <p class="meta mb-16">Bạn dùng thẻ này vào việc gì? Số liệu này đo mức độ tái sử dụng tri thức.</p>
        <div class="choice" id="reuse-choice">${purposes.map((x, i) => `<label><input type="radio" name="purpose" value="${esc(x)}" ${i === 0 ? 'checked' : ''}><span class="chip">${esc(x)}</span></label>`).join('')}</div>
        <div class="sheet-actions"><button class="btn" data-close>Hủy</button><button class="btn btn-cta" id="reuse-ok">Lưu</button></div>`,
      (m, close) => {
        $('#reuse-ok', m).addEventListener('click', (ev) => busy(ev.currentTarget, async () => {
          try {
            await API.post(`/api/use-cases/${id}/events`, { type: 'reuse', note: $('input[name=purpose]:checked', m).value });
            close(); toast('Đã ghi nhận lượt tái sử dụng'); Views.detail(view, id);
          } catch (e) { toast(e.message, true); }
        }));
      });
    });
    const reqBtn = $('#req-access');
    if (reqBtn) reqBtn.addEventListener('click', () => {
      modal(`<h2>Xin quyền xem #${esc(uc.code)}</h2>
        <p class="meta mb-16">Yêu cầu gửi đến PIC của dự án: ${esc(uc.pics.map((p) => p.full_name).join(', ') || 'Knowledge Manager')}.</p>
        <div class="field"><label for="req-reason">Lý do</label><textarea id="req-reason" placeholder="Ví dụ: chuẩn bị proposal eKYC cho khách ngân hàng, cần xem kiến trúc và kết quả."></textarea></div>
        <div class="sheet-actions"><button class="btn" data-close>Hủy</button><button class="btn btn-cta" id="req-ok">Gửi yêu cầu ${icon('arrowRight', 20)}</button></div>`,
      (m, close) => {
        $('#req-ok', m).addEventListener('click', (ev) => busy(ev.currentTarget, async () => {
          try {
            await API.post(`/api/use-cases/${id}/access-requests`, { reason: $('#req-reason', m).value });
            close(); toast('Đã gửi yêu cầu'); Views.detail(view, id);
          } catch (e) { toast(e.message, true); $('#req-reason', m).focus(); }
        }));
      });
    });
    const delBtn = $('#del');
    if (delBtn) delBtn.addEventListener('click', () => {
      modal(`<h2>Xóa thẻ #${esc(uc.code)}?</h2><p class="meta">Thao tác này không hoàn tác được.</p>
        <div class="sheet-actions"><button class="btn" data-close>Hủy</button><button class="btn btn-danger" id="del-ok">${icon('trash', 20)}Xóa thẻ</button></div>`,
      (m, close) => {
        $('#del-ok', m).addEventListener('click', (ev) => busy(ev.currentTarget, async () => {
          try { await API.del(`/api/use-cases/${id}`); close(); toast('Đã xóa thẻ'); location.hash = '#/knowledge/projects'; } catch (e) { toast(e.message, true); }
        }));
      });
    });
  },

  // ================= TẠO / SỬA (Create) =================
  async edit(view, id) {
    const tax = App.tax;
    const [uc, peopleRes] = await Promise.all([
      id ? API.get(`/api/use-cases/${id}`, { nolog: 1 }) : Promise.resolve(null),
      API.get('/api/people'),
    ]);
    const people = peopleRes.people;
    if (uc && uc.restricted) throw new Error('Bạn cần có quyền xem đầy đủ trước khi sửa thẻ này.');
    const role = App.user.role;
    const groups = {
      b: ['client_name', 'client_alias', 'industry', 'problem', 'business_challenge', 'business_value', 'services', 'onedrive_url'],
      t: ['solution', 'key_features', 'technologies', 'jira_url', 'lessons_learned'],
      c: ['title', 'summary', 'tags', 'status', 'start_date', 'end_date', 'confidentiality', 'showcase_allowed'],
    };
    const allowed = new Set(uc ? uc.editable_fields : []);
    if (!uc) ({ admin: 'b t c', sales: 'b c', pm: 't c', sa: 't c', dev: 't' }[role] || '').split(' ').filter(Boolean).forEach((g) => groups[g].forEach((f) => allowed.add(f)));
    const can = (f) => allowed.has(f);
    const canGroup = (g) => groups[g].some(can);
    const d = uc || { status: 'ongoing', confidentiality: 'internal', technologies: [], services: [], tags: [], pics: [], demo_assets: [] };
    const dis = (f) => (can(f) ? '' : 'disabled');
    const fid = (f) => 'f-' + f;
    const hint = (h) => (h ? ` <span class="hint">· ${h}</span>` : '');
    const input = (f, label, type = 'text', h = '', ph = '') => `<div class="field"><label for="${fid(f)}">${label}${hint(h)}</label>
      <input id="${fid(f)}" name="${f}" type="${type}" value="${esc(d[f] || '')}" placeholder="${esc(ph)}" ${dis(f)}></div>`;
    const area = (f, label, h = '', rows = 3, ph = '') => `<div class="field"><label for="${fid(f)}">${label}${hint(h)}</label>
      <textarea id="${fid(f)}" name="${f}" rows="${rows}" placeholder="${esc(ph)}" ${dis(f)}>${esc(d[f] || '')}</textarea></div>`;
    const select = (f, label, list, ph) => `<div class="field"><label for="${fid(f)}">${label}</label><select id="${fid(f)}" name="${f}" ${dis(f)}>${options(list, d[f], ph)}</select></div>`;
    const multi = (f, label, list) => {
      const all = list.concat(d[f].filter((v) => !list.includes(v)));
      return `<div class="field"><span class="label">${label}</span><div class="choice ${can(f) ? '' : 'disabled'}" data-multi="${f}">
        ${all.map((v) => `<label><input type="checkbox" value="${esc(v)}" ${d[f].includes(v) ? 'checked' : ''}><span class="chip sm">${esc(v)}</span></label>`).join('')}</div></div>`;
    };
    const block = (g, ic, tone, title, sub, inner) => `<section class="form-block ${g && !canGroup(g) ? 'locked' : ''}">
      <div class="form-block-head">${tile(ic, tone, 'sm')}<div class="grow"><h2 class="text-16">${title}</h2><p>${sub}</p></div>
        ${g && !canGroup(g) ? pill('Phần của vai trò khác', 'field', { icon: 'lock' }) : ''}</div>${inner}</section>`;
    const canPics = role !== 'dev';
    const picRow = (p = {}) => `<div class="repeat-row" data-pic>
      <select name="person_id" aria-label="Người" ${canPics ? '' : 'disabled'}>${options(people.map((x) => [x.id, `${x.full_name} · ${x.title || ''}${x.status === 'left' ? ' (đã nghỉ)' : ''}`]), p.person_id, 'Chọn người')}</select>
      <select name="role" aria-label="Vai trò" ${canPics ? '' : 'disabled'}>${options(tax.pic_roles, p.role, 'Vai trò')}</select>
      <button type="button" class="btn icon-btn btn-ghost" data-remove aria-label="Bỏ dòng" ${canPics ? '' : 'disabled'}>${icon('x', 18)}</button></div>`;
    const assetRow = (a = {}) => `<div class="repeat-row assets" data-asset>
      <select name="kind" aria-label="Loại">${options(Object.entries(ASSET_KIND), a.kind || 'video')}</select>
      <input name="title" aria-label="Tên" placeholder="Tên, vd: Video luồng đặt lịch" value="${esc(a.title || '')}">
      <input name="url" aria-label="Link" placeholder="Link OneDrive / SharePoint" value="${esc(a.url || '')}">
      <button type="button" class="btn icon-btn btn-ghost" data-remove aria-label="Bỏ dòng">${icon('x', 18)}</button></div>`;
    const back = uc ? '#/uc/' + uc.id : '#/knowledge/projects';

    view.innerHTML = `
      ${appbar({ title: uc ? 'Sửa #' + uc.code : 'Thêm use case', sub: 'Mỗi vai trò điền phần mình nắm. Khối mờ là phần của vai trò khác.', back })}
      <div class="page">
        <form class="form" id="uc-form">
          ${block('c', 'layers', 'mint', 'Thông tin chung', 'Tên và tóm tắt là thứ sales đọc đầu tiên.', `
            <div class="grid g2 mb-12">${input('title', 'Tên use case <span aria-hidden="true">*</span>', 'text', 'bắt buộc', 'Ví dụ: App đặt lịch khám cho bệnh viện').replace('<input ', '<input required aria-required="true" ')}
              ${uc ? `<div class="field"><label for="f-code-ro">Mã thẻ</label><input id="f-code-ro" value="${esc(uc.code)}" disabled></div>` : `<div class="field"><label for="f-code">Mã thẻ<span class="hint"> · để trống sẽ tự sinh</span></label><input id="f-code" name="code" placeholder="UC-023"></div>`}</div>
            ${area('summary', 'Tóm tắt cho sales', 'viết như đang kể cho khách, 2–3 câu', 3)}
            <div class="grid g3 mt-12">${select('status', 'Trạng thái', Object.entries(STATUS))}${input('start_date', 'Bắt đầu', 'date')}${input('end_date', 'Kết thúc / bàn giao', 'date')}</div>
            <div class="field mt-12"><label for="f-tags">Tag tự do<span class="hint"> · cách nhau bằng dấu phẩy</span></label>
              <input id="f-tags" name="tags" value="${esc((d.tags || []).join(', '))}" ${dis('tags')}></div>`)}
          ${block('b', 'briefcase', 'butter', 'Kinh doanh', 'Sales điền · lấy từ tài liệu trên OneDrive.', `
            <div class="grid g2">${input('client_name', 'Tên khách hàng thật')}${input('client_alias', 'Tên ẩn danh', 'text', 'dùng khi chưa được nêu tên')}
              ${select('industry', 'Lĩnh vực', tax.industry, 'Chọn lĩnh vực')}${select('problem', 'Loại bài toán', tax.problem, 'Chọn loại bài toán')}</div>
            <div class="stack mt-12">
              ${area('business_challenge', 'Bài toán của khách')}
              ${area('business_value', 'Giá trị mang lại', 'có số liệu càng tốt')}
              ${multi('services', 'Dịch vụ Savvycom cung cấp', tax.service)}
              ${input('onedrive_url', 'Link thư mục OneDrive', 'url', 'proposal, hợp đồng, case study', 'https://…')}
            </div>`)}
          ${block('t', 'code', 'mint', 'Kỹ thuật', 'PM · SA · Dev điền · viết bằng ngôn ngữ sales đọc hiểu.', `
            <div class="stack">
              ${area('solution', 'Giải pháp')}
              ${area('key_features', 'Tính năng chính', 'cách nhau bằng dấu chấm phẩy', 2)}
              ${multi('technologies', 'Công nghệ', tax.technology)}
              ${input('jira_url', 'Link project Jira', 'url', '', 'https://…')}
              ${area('lessons_learned', 'Bài học rút ra')}
            </div>`)}
          ${block(null, 'play', 'pink', 'Demo & đính kèm', 'Lưu video, ảnh, slide lâu dài, vì môi trường demo thường bị tắt sau bàn giao.', `
            <div class="repeat" id="assets">${(d.demo_assets || []).map(assetRow).join('')}</div>
            <button type="button" class="btn btn-sm mt-12" id="add-asset">${icon('plus', 18)}Thêm tài sản demo</button>`)}
          ${block(null, 'lock', 'lilac', 'Quản trị & người phụ trách', 'Mức độ mật quyết định ai xem được chi tiết.', `
            <div class="grid g2">${select('confidentiality', 'Mức độ mật', Object.entries(CONF))}
              <label class="toggle"><input type="checkbox" name="showcase_allowed" ${d.showcase_allowed ? 'checked' : ''} ${dis('showcase_allowed')}><span class="track"></span>Khách đồng ý cho nêu tên khi showcase</label></div>
            <span class="label label-block">Người phụ trách (PIC)</span>
            <div class="repeat" id="pics">${(d.pics.length ? d.pics : (uc ? [] : [{}])).map(picRow).join('')}</div>
            <button type="button" class="btn btn-sm mt-12" id="add-pic" ${canPics ? '' : 'disabled'}>${icon('plus', 18)}Thêm PIC</button>`)}
          <div class="sticky-cta">
            <span class="meta desktop-only grow">${uc ? `Sửa lần cuối ${fmtDateTime(uc.updated_at)}` : 'Thẻ mới sẽ tự gán bạn làm PIC.'}</span>
            <a class="btn" href="${back}">Hủy</a>
            <button class="btn btn-cta">${icon('check', 20)}Lưu thẻ</button>
          </div>
        </form>
      </div>`;

    const form = $('#uc-form');
    $('#add-pic').addEventListener('click', () => $('#pics').insertAdjacentHTML('beforeend', picRow()));
    $('#add-asset').addEventListener('click', () => $('#assets').insertAdjacentHTML('beforeend', assetRow()));
    form.addEventListener('click', (e) => { const b = e.target.closest('[data-remove]'); if (b) b.closest('.repeat-row').remove(); });

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = {};
      $$('input[name], textarea[name], select[name]', form).forEach((el) => {
        if (el.closest('[data-pic]') || el.closest('[data-asset]') || el.closest('[data-multi]') || el.disabled) return;
        payload[el.name] = el.type === 'checkbox' ? el.checked : el.value;
      });
      $$('[data-multi]', form).forEach((m) => {
        if (!m.classList.contains('disabled')) payload[m.dataset.multi] = $$('input:checked', m).map((c) => c.value);
      });
      if (canPics) payload.pics = $$('[data-pic]', form).map((r) => ({ person_id: $('[name=person_id]', r).value, role: $('[name=role]', r).value }));
      payload.demo_assets = $$('[data-asset]', form).map((r) => ({ kind: $('[name=kind]', r).value, title: $('[name=title]', r).value, url: $('[name=url]', r).value }));
      await busy(e.submitter || $('button.btn-cta', form), async () => {
        try {
          const saved = uc ? await API.put(`/api/use-cases/${uc.id}`, payload) : await API.post('/api/use-cases', payload);
          toast('Đã lưu thẻ #' + saved.code);
          location.hash = '#/uc/' + saved.id;
        } catch (err) { toast(err.message, true); }
      });
    });
  },

  // ================= HỎI AI? (Collection người) =================
  async people(view, params) {
    const tax = App.tax;
    const p = Object.assign({}, params);
    const [data, km] = await Promise.all([API.get('/api/people', p), API.get('/api/knowledge/meta')]);
    const isAdmin = App.user.role === 'admin';
    const statusChips = [['', 'Tất cả', 'users'], ['active', 'Đang làm việc', 'check'], ['busy', 'Đang bận', 'clock'], ['left', 'Đã nghỉ', 'logout']];
    view.innerHTML = `
      ${appbar({ title: 'Hỏi ai?', sub: 'Chọn lĩnh vực hoặc công nghệ để biết ai từng làm và còn hỏi được.',
        actions: isAdmin ? `<button class="btn btn-cta" id="add-person">${icon('plus', 20)}<span class="desktop-only">Thêm người</span></button>` : '' })}
      <div class="page">
        <div class="toolbar">
          <form id="people-form"><label class="search">${icon('search', 20)}<input name="q" value="${esc(p.q || '')}" placeholder="Tìm theo tên, chức danh, công nghệ" aria-label="Tìm người"></label></form>
          <div class="chips" role="group" aria-label="Lọc theo trạng thái">${statusChips.map(([k, l, ic]) => `<button class="chip ${String(p.status || '') === k ? 'on' : ''}" data-status="${k}" aria-pressed="${String(p.status || '') === k}">${icon(String(p.status || '') === k ? 'check' : ic, 18)}${l}</button>`).join('')}</div>
          <div class="chips wrap" id="pfilters">${chipSelect('domain', 'Lĩnh vực', tax.industry, p.domain)}${chipSelect('technology', 'Công nghệ', tax.technology, p.technology)}<label>Dự án <select name="project_id">${Knowledge.opts(km.projects,p.project_id,'Tất cả')}</select></label></div>
        </div>
        <div class="result-meta"><span class="meta"><b class="text-ink">${data.count}</b> người${p.domain || p.technology ? ' · người đang làm việc và có nhiều dự án liên quan được xếp trước' : ''}</span></div>
        ${!data.count ? emptyState({ iconName: 'users', tone: 'lilac', title: 'Không có ai khớp bộ lọc', body: 'Thử bỏ bớt điều kiện lọc.' }) : `<div class="grid g2">${data.people.map((x) => `
          <article class="card entity">
            ${avatarTile(x.full_name, '')}
            <div class="entity-body">
              <div class="entity-top"><span class="entity-title minw0">${esc(x.full_name)}</span>
                <span class="entity-pills">${personPill(x.status)}${isAdmin ? `<button class="btn icon-btn sm btn-ghost" data-edit-person="${x.id}" aria-label="Sửa">${icon('edit', 18)}</button>` : ''}</span></div>
              <div class="entity-meta"><span>${icon('briefcase', 18)}${esc(x.title || '')}${x.department ? ' · ' + esc(x.department) : ''}</span>
                ${x.email && x.status !== 'left' ? `<a href="mailto:${esc(x.email)}" class="inline-link">${icon('mail', 18)}${esc(x.email)}</a>` : ''}</div>
              ${x.domains.length || x.technologies.length ? `<div class="tags">${x.domains.map((dm) => `<span class="tag tone-${industryStyle(dm)[1]}">${esc(dm)}</span>`).join('')}${x.technologies.map(tag).join('')}</div>` : ''}
              <div class="stack stack-4 mt-4">
                <span class="caps">${x.use_case_count} dự án</span>
                ${x.use_cases.slice(0, 3).map((uc) => `<a href="#/uc/${uc.id}" class="inline-link text-14"><span class="entity-id">#${esc(uc.code)}</span><span class="clamp-2 grow">${esc(uc.title)}</span><span class="meta">${esc(uc.role)}</span></a>`).join('')}
                ${x.use_cases.length > 3 ? `<a class="meta inline-link" href="#/knowledge/projects?pic=${x.id}">+ ${x.use_cases.length - 3} dự án khác</a>` : ''}
              </div>
              ${x.status === 'left' ? '<p class="meta">Đã nghỉ việc: hãy hỏi người cùng dự án.</p>' : ''}
            </div>
          </article>`).join('')}</div>`}
      </div>`;
    const go = (patch) => {
      const next = Object.assign({}, p, patch);
      const qs = new URLSearchParams();
      ['q', 'domain', 'technology', 'status', 'project_id'].forEach((k) => { if (next[k]) qs.set(k, next[k]); });
      location.hash = '#/people' + (qs.toString() ? '?' + qs : '');
    };
    $('#people-form').addEventListener('submit', (e) => { e.preventDefault(); go({ q: e.target.q.value.trim() }); });
    $$('[data-status]').forEach((b) => b.addEventListener('click', () => go({ status: b.dataset.status })));
    $$('#pfilters select').forEach((s) => s.addEventListener('change', () => go({ [s.name]: s.value })));
    const addBtn = $('#add-person');
    if (addBtn) addBtn.addEventListener('click', () => Views.personModal(null, () => Views.people(view, params)));
    $$('[data-edit-person]').forEach((b) => b.addEventListener('click', () => {
      Views.personModal(data.people.find((x) => String(x.id) === b.dataset.editPerson), () => Views.people(view, params));
    }));
  },

  personModal(person, done) {
    const x = person || { domains: [], technologies: [], status: 'active' };
    modal(`<h2>${person ? 'Sửa' : 'Thêm'} người phụ trách</h2>
      <div class="stack mt-12">
        <div class="field"><label for="pf-name">Họ tên</label><input id="pf-name" value="${esc(x.full_name || '')}"></div>
        <div class="grid g2"><div class="field"><label for="pf-title">Chức danh</label><input id="pf-title" value="${esc(x.title || '')}"></div>
          <div class="field"><label for="pf-dept">Phòng ban</label><input id="pf-dept" value="${esc(x.department || '')}"></div></div>
        <div class="grid g2"><div class="field"><label for="pf-email">Email</label><input id="pf-email" type="email" value="${esc(x.email || '')}"></div>
          <div class="field"><label for="pf-status">Trạng thái</label><select id="pf-status">${options(Object.entries(PERSON_STATUS), x.status)}</select></div></div>
        <div class="field"><label for="pf-domains">Lĩnh vực phụ trách<span class="hint"> · cách nhau dấu phẩy</span></label><input id="pf-domains" value="${esc(x.domains.join(', '))}"></div>
        <div class="field"><label for="pf-tech">Công nghệ thành thạo<span class="hint"> · cách nhau dấu phẩy</span></label><input id="pf-tech" value="${esc(x.technologies.join(', '))}"></div>
      </div>
      <div class="sheet-actions"><button class="btn" data-close>Hủy</button><button class="btn btn-cta" id="pf-ok">Lưu</button></div>`,
    (m, close) => {
      $('#pf-ok', m).addEventListener('click', (ev) => busy(ev.currentTarget, async () => {
        const body = { full_name: $('#pf-name', m).value, title: $('#pf-title', m).value, department: $('#pf-dept', m).value,
          email: $('#pf-email', m).value, status: $('#pf-status', m).value, domains: $('#pf-domains', m).value, technologies: $('#pf-tech', m).value };
        try {
          if (person) await API.put(`/api/people/${person.id}`, body); else await API.post('/api/people', body);
          close(); toast('Đã lưu'); done();
        } catch (e) { toast(e.message, true); }
      }));
    });
  },

  // ================= YÊU CẦU QUYỀN (Collection) =================
  async requests(view, params) {
    const data = await API.get('/api/access-requests');
    const tab = (params && params.tab) || (data.to_decide.length ? 'decide' : 'mine');
    const list = tab === 'decide' ? data.to_decide : data.mine;
    view.innerHTML = `
      ${appbar({ title: 'Quyền xem dự án', sub: 'Thẻ Mật chỉ hiện chi tiết khi PIC của dự án hoặc Knowledge Manager duyệt.',
        actions: `<a class="btn" href="#/knowledge-requests">${icon('key', 18)}Quyền tài liệu</a>` })}
      <div class="page">
        <div class="toolbar"><div class="chips">
          <a class="chip ${tab === 'decide' ? 'on' : ''}" href="#/requests?tab=decide" ${tab === 'decide' ? 'aria-current="page"' : ''}>${icon(tab === 'decide' ? 'check' : 'inbox', 18)}Chờ tôi duyệt<span class="count">${data.to_decide.length}</span></a>
          <a class="chip ${tab === 'mine' ? 'on' : ''}" href="#/requests?tab=mine" ${tab === 'mine' ? 'aria-current="page"' : ''}>${icon(tab === 'mine' ? 'check' : 'key', 18)}Yêu cầu của tôi<span class="count">${data.mine.length}</span></a>
        </div></div>
        <div class="list">${list.length ? list.map((r) => `
          <article class="card entity">
            ${tab === 'decide' ? avatarTile(r.requester, '') : tile('key', 'butter')}
            <div class="entity-body">
              <div class="entity-top"><span class="entity-id">#R${r.id} · #${esc(r.code)}</span><span class="entity-pills">${reqPill(r.status)}</span></div>
              <h3 class="entity-title"><a class="inline-link" href="#/uc/${r.use_case_id}">${esc(r.title)}</a></h3>
              <p class="entity-desc">${esc(r.reason)}</p>
              <div class="entity-meta"><span>${icon('user', 18)}${esc(r.requester)}</span><span>${icon('clock', 18)}${fmtDateTime(r.created_at)}</span>
                ${r.decider ? `<span>${icon('check', 18)}${esc(r.decider)} · ${fmtDateTime(r.decided_at)}</span>` : ''}</div>
              ${tab === 'decide' ? `<div class="row mt-8">
                <button class="btn btn-success" data-decide="${r.id}" data-d="approved">${icon('check', 20)}Duyệt</button>
                <button class="btn btn-danger" data-decide="${r.id}" data-d="rejected">${icon('x', 20)}Từ chối</button></div>` : ''}
            </div>
          </article>`).join('') : emptyState({ iconName: tab === 'decide' ? 'inbox' : 'key', tone: 'butter',
            title: tab === 'decide' ? 'Không có yêu cầu chờ duyệt' : 'Bạn chưa gửi yêu cầu nào',
            body: tab === 'decide' ? 'Khi ai đó xin xem thẻ Mật mà bạn là PIC, yêu cầu sẽ hiện ở đây.' : 'Mở một thẻ Mật và bấm "Xin quyền xem chi tiết".' })}
        </div>
      </div>`;
    $$('[data-decide]').forEach((b) => b.addEventListener('click', () => busy(b, async () => {
      try {
        await API.post(`/api/access-requests/${b.dataset.decide}/decide`, { decision: b.dataset.d });
        toast(b.dataset.d === 'approved' ? 'Đã duyệt yêu cầu' : 'Đã từ chối yêu cầu');
        await App.refreshPending();
        Views.requests(view, { tab: 'decide' });
      } catch (e) { toast(e.message, true); }
    })));
  },

  // ================= THỐNG KÊ =================
  async stats(view) {
    const s = await API.get('/api/stats');
    const bars = (list, labels, withTile) => {
      const max = Math.max(1, ...list.map((x) => x.n));
      return `<div class="bars">${list.map((x) => `<div class="bar-row"><span class="row-nowrap minw0">${withTile ? industryTile(x.label, 'xs') : ''}<span class="clamp-2">${esc((labels && labels[x.label]) || x.label)}</span></span>
        <div class="bar"><i style="width:${(100 * x.n) / max}%"></i></div><b>${x.n}</b></div>`).join('')}</div>`;
    };
    const ev = Object.fromEntries(s.events_30d.map((e) => [e.label, e.n]));
    const filt = (f) => { try { return Object.values(JSON.parse(f || '{}')).join(', '); } catch (e) { return ''; } };
    const rank = (list) => list.length ? list.map((x, i) => `<a class="rank" href="#/uc/${x.id}"><span class="tile xs tone-field rank-n">${i + 1}</span>
      <span class="minw0"><span class="entity-id">#${esc(x.code)}</span> <span>${esc(x.title)}</span></span><span class="n">${x.n}</span></a>`).join('') : '<p class="meta">Chưa có dữ liệu.</p>';
    const kpi = (ic, tone, num, label) => `<div class="card kpi">${tile(ic, tone)}<div><div class="num">${num}</div><div class="meta">${label}</div></div></div>`;
    view.innerHTML = `
      ${appbar({ title: 'Thống kê sử dụng', sub: 'Mức độ đầy đủ của kho và mức độ tri thức được tìm, xem, tái sử dụng.' })}
      <div class="page stack-24">
        <div class="kpis">
          ${kpi('layers', 'mint', s.total_use_cases, 'thẻ use case')}
          ${kpi('play', 'pink', s.with_demo, `thẻ có demo · ${s.total_use_cases ? Math.round(100 * s.with_demo / s.total_use_cases) : 0}%`)}
          ${kpi('checklist', 'sage', s.avg_completeness + '%', 'checklist bàn giao trung bình')}
          ${kpi('reuse', 'butter', ev.reuse || 0, `lượt tái sử dụng 30 ngày · copy ${ev.copy_summary || 0}`)}
        </div>
        <div class="grid g2">
          <div class="card card-lg"><div class="section-head"><h2 class="text-16">Thẻ theo lĩnh vực</h2></div>${bars(s.by_industry, null, true)}</div>
          <div class="card card-lg stack">
            <div><div class="section-head"><h2 class="text-16">Thẻ theo trạng thái</h2></div>${bars(s.by_status, STATUS)}</div>
            <div><div class="section-head mt-12"><h2 class="text-16">Tìm kiếm</h2></div>
              <div class="grid g3">
                <div><div class="kpi kpi-flat"><div><div class="num">${s.searches_total}</div><div class="meta">lượt tìm</div></div></div></div>
                <div><div class="kpi kpi-flat"><div><div class="num">${s.searches_avg_results}</div><div class="meta">kết quả trung bình</div></div></div></div>
                <div><div class="kpi kpi-flat"><div><div class="num">${s.zero_result_rate}%</div><div class="meta">không ra kết quả</div></div></div></div>
              </div></div>
          </div>
          <div class="card card-lg"><div class="section-head"><h2 class="text-16">Được xem nhiều nhất</h2></div>${rank(s.top_viewed)}</div>
          <div class="card card-lg"><div class="section-head"><h2 class="text-16">Được tái sử dụng nhiều nhất</h2></div>${rank(s.top_reused)}</div>
          <div class="card card-lg"><div class="card-head">${tile('alert', 'pink', 'sm')}<div class="grow"><h2 class="text-16">Tìm mà không ra</h2><p class="meta">Lỗ hổng tri thức: use case cần bổ sung hoặc từ khóa cần thêm.</p></div></div>
            ${s.zero_result_queries.length ? `<div class="table-wrap"><table><tr><th>Từ khóa</th><th>Bộ lọc</th><th class="num">Số lần</th></tr>${s.zero_result_queries.map((z) => `<tr><td><b>${esc(z.query || '(trống)')}</b></td><td class="meta">${esc(filt(z.filters))}</td><td class="num">${z.n}</td></tr>`).join('')}</table></div>` : '<p class="meta">Chưa có lượt tìm nào không ra kết quả.</p>'}</div>
          <div class="card card-lg"><div class="card-head">${tile('checklist', 'sage', 'sm')}<div class="grow"><h2 class="text-16">Đã bàn giao nhưng thiếu checklist</h2><p class="meta">Cần nhắc PIC bổ sung trước khi demo bị mất.</p></div></div>
            ${s.incomplete.map((x) => `<a class="rank" href="#/uc/${x.id}"><span class="grow"><span class="entity-id">#${esc(x.code)}</span> ${esc(x.title)}</span>${progress(Math.round(100 * x.done / s.checklist_total))}</a>`).join('')}</div>
        </div>
        <div class="card card-lg"><div class="section-head"><h2 class="text-16">Tìm kiếm gần đây</h2></div>
          ${s.recent_searches.length ? `<div class="table-wrap"><table><tr><th>Lúc</th><th>Người</th><th>Từ khóa</th><th>Bộ lọc</th><th class="num">Kết quả</th></tr>
          ${s.recent_searches.map((r) => `<tr><td class="meta">${fmtDateTime(r.created_at)}</td><td>${esc(r.full_name || '')}</td><td><b>${esc(r.query || '')}</b></td><td class="meta">${esc(filt(r.filters))}</td><td class="num">${r.result_count}</td></tr>`).join('')}</table></div>` : '<p class="meta">Chưa có.</p>'}
        </div>
      </div>`;
  },

  // ================= BỘ PHÂN LOẠI =================
  async admin(view) {
    if (App.user.role !== 'admin') throw new Error('Chỉ Knowledge Manager truy cập trang này.');
    const tax = await API.get('/api/taxonomy');
    App.tax = tax;
    const kinds = [['industry', 'Lĩnh vực', 'building', 'butter'], ['problem', 'Loại bài toán', 'bulb', 'pink'], ['technology', 'Công nghệ', 'code', 'mint'], ['service', 'Dịch vụ', 'briefcase', 'lilac']];
    view.innerHTML = `
      ${appbar({ title: 'Bộ phân loại', sub: 'Danh sách dùng cho bộ lọc và form nhập. Cập nhật theo kết quả phỏng vấn, không cần sửa code.' })}
      <div class="page stack">
        <div class="grid g2">${kinds.map(([k, l, ic, tone]) => `
          <section class="card card-lg">
            <div class="card-head">${tile(ic, tone, 'sm')}<h2 class="text-16 grow">${l}</h2><span class="meta">${tax[k].length} giá trị</span></div>
            <div class="tags mb-16">${tax[k].map((v) => `<span class="tag removable">${esc(v)}<button class="tag-x" data-del="${k}" data-v="${esc(v)}" aria-label="Xóa ${esc(v)}" title="Xóa">${icon('x', 16)}</button></span>`).join('')}</div>
            <form class="row-nowrap" data-add="${k}"><input name="value" class="input-inline" placeholder="Thêm ${l.toLowerCase()}" aria-label="Thêm ${l.toLowerCase()}" required><button class="btn">${icon('plus', 18)}Thêm</button></form>
          </section>`).join('')}</div>
        <p class="meta">Xóa một giá trị không xóa nó khỏi các thẻ đã gắn: thẻ cũ vẫn giữ giá trị đó.</p>
      </div>`;
    $$('[data-add]').forEach((f) => f.addEventListener('submit', async (e) => {
      e.preventDefault();
      try { App.tax = await API.post('/api/taxonomy', { kind: f.dataset.add, value: f.value.value }); Views.admin(view); } catch (err) { toast(err.message, true); }
    }));
    $$('[data-del]').forEach((b) => b.addEventListener('click', async () => {
      App.tax = await API.del('/api/taxonomy', { kind: b.dataset.del, value: b.dataset.v }); Views.admin(view);
    }));
  },
};
