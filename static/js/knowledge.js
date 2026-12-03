// Knowledge repository UI; all mutations are validated on the server.
const Knowledge = {
  browseTabs(active, keyword) {
    const query = keyword ? '?q=' + encodeURIComponent(keyword) : '';
    const tabs = [
      ['documents', '#/knowledge', 'layers', 'Tài liệu'],
      ['projects', '#/knowledge/projects', 'briefcase', 'Dự án / Use case'],
    ];
    return `<nav class="chips wrap" aria-label="Loại nội dung tra cứu">
      ${tabs.map(([key, href, ic, label]) => `<a class="chip ${active === key ? 'on' : ''}" href="${href + esc(query)}"
        ${active === key ? 'aria-current="page"' : ''}>${icon(ic, 18)}${label}</a>`).join('')}
    </nav>`;
  },
  opts(values, selected, blank='') {return (blank ? `<option value="">${esc(blank)}</option>` : '')+values.map(x=>{const v=typeof x==='object'?x.id:x; const label=typeof x==='object'?(x.full_name||x.title):x;return `<option value="${esc(String(v))}" ${String(v)===String(selected)?'selected':''}>${esc(label)}</option>`}).join('');},
  async list(view, params={}) {
    const m=await API.get('/api/knowledge/meta'); const rows=await API.get('/api/knowledge',params);
    const query = new URLSearchParams(params).toString();
    const filters=[['category',m.categories],['industry',m.taxonomy.industry],['technology',m.taxonomy.technology],['project_type',m.types],['pic_id',m.people],['status',m.statuses],['project_id',m.projects]];
    view.innerHTML=`
      ${appbar({ title: 'Knowledge Repository', sub: 'Tra cứu tài liệu và dự án để tái sử dụng.' })}
      <div class="page stack-24">
        ${this.browseTabs('documents', params.q)}
        <div class="card card-lg">
          <form id="knowledge-filter" class="stack">
            <input class="input" name="q" aria-label="Tìm tri thức" placeholder="Search title, summary or tags…" value="${esc(params.q || '')}">
            <div class="grid g3">
              ${filters.map(([field, values]) => `
                <label ${field === 'category' ? 'class="knowledge-category"' : ''}>
                  ${esc(field.replaceAll('_', ' '))}
                  <select name="${field}">${this.opts(values, params[field], 'All')}</select>
                </label>`).join('')}
            </div>
            <div class="knowledge-actions">
              <button class="btn btn-cta">Search</button>
              <a class="btn" href="#/knowledge">Clear</a>
              <a class="btn" href="#/knowledge/new">+ Add knowledge</a>
              <a class="btn" href="#/knowledge-requests">${icon('key', 18)}Yêu cầu truy cập</a>
            </div>
          </form>
        </div>
        <div class="section-head"><h2>${rows.length} knowledge items</h2></div>
        <div class="grid g2">
          ${rows.map(r => `<a class="card card-lg stack" href="#/knowledge/${r.id}${query ? '?' + esc(query) : ''}">
            <div class="meta">${esc(r.category)} · ${esc(r.status)} ${r.locked ? '· Restricted' : ''}</div>
            <h3>${esc(r.title)}</h3><p>${esc(r.summary)}</p>
            <div class="meta">${esc(r.industry)} · ${esc(r.pic)} · ${esc(r.project)}</div>
          </a>`).join('') || '<p>No matching knowledge items.</p>'}
        </div>
      </div>`;
    $('#knowledge-filter').onsubmit=e=>{e.preventDefault(); const q=new URLSearchParams(new FormData(e.target)); location.hash='#/knowledge?'+q.toString();};
  },
  async detail(view, id, params = {}) {
    const r = await API.get(`/api/knowledge/${id}`);
    const request = r.my_request;
    const query = new URLSearchParams(params).toString();
    const status = {
      'Draft': ['Bản nháp', 'field'], 'Pending Review': ['Chờ duyệt', 'brand'],
      'Published': ['Đã xuất bản', 'sage'], 'Needs Update': ['Cần cập nhật', 'brand'],
      'Archived': ['Đã lưu trữ', 'field'],
    }[r.status] || [r.status, 'field'];
    const facts = [
      ['Lĩnh vực', r.industry], ['Khách hàng mục tiêu', r.client_icp],
      ['Công nghệ', r.technology], ['Loại dự án', r.project_type], ['Giai đoạn', r.stage],
      ['Ngày rà soát', fmtDate(r.reviewed)], ['Cập nhật', fmtDateTime(r.updated)],
    ];
    const tags = (r.tags || '').split(/[,;\n]/).map(t => t.trim()).filter(Boolean);
    view.innerHTML = `
      ${appbar({ title: 'Knowledge Repository', back: '#/knowledge' + (query ? '?' + esc(query) : ''),
        actions: r.can_edit ? `<a class="btn" href="#/knowledge/${id}/edit" aria-label="Sửa tài liệu">${icon('edit', 18)}<span class="desktop-only">Sửa tài liệu</span></a>` : '' })}
      <div class="page stack-24">
        <section class="card detail-hero">
          <div class="detail-head">
            ${industryTile(r.industry)}
            <div class="grow">
              <div class="meta detail-category">${esc(r.category)}</div>
              <h2 class="detail-title">${esc(r.title)}</h2>
              <div class="row">${pill(...status)}${r.locked ? pill('Hạn chế truy cập', 'lilac', { icon: 'lock' }) : ''}</div>
            </div>
          </div>
          <p class="detail-intro">${esc(r.summary)}</p>
        </section>
        <div class="detail repository-detail">
          <div class="stack">
            ${r.locked ? `
              <section class="card card-lg stack">
                <div class="card-head">${tile('lock', 'lilac', 'sm')}<h3>Nội dung hạn chế</h3></div>
                ${request ? `<div class="row">${reqPill(request.status)}
                  <span class="meta">#K${request.id} · Gửi lúc ${fmtDateTime(request.created)}</span></div>
                  <div><a class="inline-link" href="#/knowledge-requests?tab=mine">Theo dõi yêu cầu ${icon('arrowRight', 16)}</a></div>`
                  : `<p class="meta">Gửi lý do để ${esc(r.pic)} hoặc Knowledge Manager duyệt quyền xem tài liệu.</p>`}
                ${request?.status !== 'pending' ? `<form id="knowledge-request" class="stack">
                  <div class="field"><label for="knowledge-reason">Lý do xin quyền</label>
                    <textarea id="knowledge-reason" name="reason" required rows="3"></textarea></div>
                  <div><button class="btn btn-cta">${icon('key', 18)}${request ? 'Gửi lại yêu cầu' : 'Gửi yêu cầu'}</button></div>
                </form>` : ''}
              </section>` : `
              <section class="card card-lg stack">
                <div class="card-head">${tile('book', 'mint', 'sm')}<h3>Nội dung tài liệu</h3></div>
                ${request?.status === 'approved' ? `<div class="row">${reqPill('approved')}
                  <a class="inline-link meta" href="#/knowledge-requests?tab=mine">Xem yêu cầu #K${request.id}</a></div>` : ''}
                ${r.content ? `<p class="detail-reading">${esc(r.content)}</p>` : '<p class="meta">Chưa có nội dung bổ sung.</p>'}
                ${r.source_url ? `<a class="detail-resource" target="_blank" rel="noopener noreferrer" href="${esc(r.source_url)}">
                  ${tile('file', 'mint', 'sm')}<span class="grow">Mở tài liệu gốc</span>${icon('external', 18)}
                </a>` : ''}
              </section>
              <section class="card card-lg stack">
                <div class="card-head">${tile('reuse', 'sage', 'sm')}<h3>Tái sử dụng và phản hồi</h3></div>
                <form id="knowledge-activity" class="stack">
                  <div class="field"><label for="knowledge-kind">Hoạt động</label>
                    <select id="knowledge-kind" name="kind"><option value="reuse">Ghi nhận tái sử dụng</option><option value="feedback">Gửi phản hồi</option></select></div>
                  <div class="field"><label for="knowledge-note">Ghi chú</label>
                    <textarea id="knowledge-note" required name="note" rows="3" placeholder="Mục đích sử dụng, dự án áp dụng hoặc nội dung phản hồi"></textarea></div>
                  <div><button class="btn">${icon('check', 18)}Lưu hoạt động</button></div>
                </form>
              </section>`}
          </div>
          <aside class="stack">
            <section class="card card-lg stack">
              <div class="card-head">${tile('folder', 'butter', 'sm')}<h3>Dự án liên quan</h3></div>
              <a class="detail-resource" href="#/uc/${r.project_id}">${industryTile(r.industry, 'sm')}
                <span class="grow">${esc(r.project)}</span>${icon('arrowRight', 18)}
              </a>
              ${r.pic ? `<div class="person detail-owner">${avatarTile(r.pic)}
                <div class="grow"><div class="meta">Người phụ trách</div><div class="name">${esc(r.pic)}</div>
                  ${r.pic_role ? `<div class="meta">${esc(r.pic_role)}</div>` : ''}</div></div>` : ''}
            </section>
            <section class="card card-lg stack">
              <div class="card-head">${tile('tag', 'lilac', 'sm')}<h3>Thông tin tài liệu</h3></div>
              <dl class="detail-facts">${facts.filter(([, value]) => value).map(([label, value]) =>
                `<div><dt>${label}</dt><dd>${esc(value)}</dd></div>`).join('')}</dl>
              ${tags.length ? `<div class="tags">${tags.map(tag).join('')}</div>` : ''}
            </section>
          </aside>
        </div>
      </div>`;

    const action = r.locked ? 'request' : 'activity';
    const form = $(r.locked ? '#knowledge-request' : '#knowledge-activity', view);
    if (!form) return;
    form.onsubmit = e => {
      e.preventDefault();
      const data = Object.fromEntries(new FormData(form));
      busy($('button', form), async () => {
        try {
          await API.post(`/api/knowledge/${id}/${action}`, data);
          form.reset();
          toast(r.locked ? 'Đã gửi yêu cầu' : 'Đã lưu hoạt động');
          if (r.locked && form.isConnected) await this.detail(view, id, params);
        } catch (err) {
          toast(err.message, true);
        }
      });
    };
  },
  async edit(view,id){const m=await API.get('/api/knowledge/meta');const r=id?await API.get('/api/knowledge/'+id):{status:'Draft',pic_id:App.user.person_id};const choices={category:m.categories,industry:m.taxonomy.industry,technology:m.taxonomy.technology,project_id:m.projects,project_type:m.types,pic_id:m.people,status:(App.user.role==='admin'||r.can_review)?m.statuses:['Draft','Pending Review']};const fields=['title','summary','category','industry','client_icp','technology','project_id','project_type','stage','tags','pic_id','status','reviewed','source_url','content'];view.innerHTML=`${appbar({title:id?'Edit knowledge':'Add knowledge'})}<div class="page"><form id="knowledge-edit" class="card card-lg stack"><label>Contribution template<select id="knowledge-template">${this.opts(Object.keys(m.templates),'','Choose template')}</select></label><div class="grid g2">${fields.map(f=>`<label>${esc(f.replaceAll('_',' '))}${choices[f]?`<select name="${f}" ${f==='technology'?'':'required'}>${this.opts(choices[f],r[f], 'Select')}</select>`:['summary','content'].includes(f)?`<textarea name="${f}" rows="5" ${f==='summary'?'required':''}>${esc(r[f]||'')}</textarea>`:`<input name="${f}" type="${f==='reviewed'?'date':f==='source_url'?'url':'text'}" value="${esc(r[f]||'')}" ${['title','stage'].includes(f)?'required':''}>`}</label>`).join('')}</div><label><input type="checkbox" name="restricted" ${r.restricted?'checked':''}> Restricted source (summary remains discoverable)</label><button class="btn btn-cta">Save knowledge item</button></form></div>`;$('#knowledge-template').onchange=e=>{if(e.target.value)$('#knowledge-edit').elements.content.value=m.templates[e.target.value];};$('#knowledge-edit').onsubmit=async e=>{e.preventDefault();const b=Object.fromEntries(new FormData(e.target));b.restricted=e.target.elements.restricted.checked?1:0;try{const saved=id?await API.put('/api/knowledge/'+id,b):await API.post('/api/knowledge',b);location.hash='#/knowledge/'+saved.id;toast('Saved');}catch(err){toast(err.message,true);}};},
  async requests(view, params = {}) {
    const rows = await API.get('/api/knowledge/requests');
    const mine = rows.filter(r => r.user_id === App.user.id);
    const pending = rows.filter(r => r.can_decide);
    const handled = rows.filter(r => r.user_id !== App.user.id && r.status !== 'pending');
    const tabs = [
      ['mine', 'key', 'Yêu cầu của tôi', mine, 'Bạn chưa gửi yêu cầu nào'],
      ['decide', 'inbox', 'Chờ tôi duyệt', pending, 'Không có yêu cầu chờ duyệt'],
    ];
    if (handled.length) tabs.push(['handled', 'check', 'Đã xử lý', handled, 'Chưa có yêu cầu đã xử lý']);
    const [tab, tabIcon, , tickets, emptyTitle] = tabs.find(([value]) => value === params.tab)
      || tabs[pending.length ? 1 : 0];
    const isMine = tab === 'mine';
    view.innerHTML = `
      ${appbar({ title: 'Knowledge Access', sub: 'PIC hoặc Knowledge Manager duyệt yêu cầu xem nội dung bị hạn chế.', back: '#/knowledge',
        actions: `<a class="btn" href="#/requests">${icon('key', 18)}Quyền dự án</a>` })}
      <div class="page">
        <div class="toolbar"><nav class="chips wrap" aria-label="Danh sách yêu cầu">
          ${tabs.map(([value, ic, label, list]) => `<a class="chip ${value === tab ? 'on' : ''}" href="#/knowledge-requests?tab=${value}"
              ${value === tab ? 'aria-current="page"' : ''}>${icon(ic, 18)}${label}<span class="count">${list.length}</span></a>`).join('')}
        </nav></div>
        <div class="list">${tickets.length ? tickets.map(r => `
          <article class="card entity knowledge-ticket">
            ${isMine ? tile('key', 'butter') : avatarTile(r.requester, '')}
            <div class="entity-body">
              <div class="entity-top"><span class="entity-id">#K${r.id} · ${esc(r.project_code)}</span>
                <span class="entity-pills">${reqPill(r.status)}</span></div>
              <h2 class="entity-title"><a class="inline-link" href="#/knowledge/${r.item_id}">${esc(r.title)}</a></h2>
              <p class="entity-desc">${esc(r.reason)}</p>
              <div class="entity-meta">
                <span>${icon('user', 18)}${isMine ? 'Người phụ trách · ' + esc(r.approver) : 'Người gửi · ' + esc(r.requester)}</span>
                <span>${icon('clock', 18)}${fmtDateTime(r.created)}</span>
                ${r.decider ? `<span>${icon('check', 18)}Đã xử lý bởi · ${esc(r.decider)}</span>` : ''}
              </div>
              ${tab === 'decide' ? `<div class="row mt-8">
                <button class="btn btn-success" data-decision="approved" data-id="${r.id}">${icon('check', 18)}Duyệt</button>
                <button class="btn btn-danger" data-decision="rejected" data-id="${r.id}">${icon('x', 18)}Từ chối</button>
              </div>` : ''}
            </div>
          </article>`).join('') : emptyState({
            iconName: tabIcon,
            title: emptyTitle,
            body: isMine ? 'Mở một tài liệu hạn chế trong Knowledge Repository để gửi yêu cầu.' : '',
            action: isMine ? '<a class="btn" href="#/knowledge">Mở Knowledge Repository</a>' : '',
          })}</div>
      </div>`;
    view.querySelectorAll('[data-decision]').forEach(button => {
      button.onclick = async () => {
        const { id, decision } = button.dataset;
        const actions = button.closest('article').querySelectorAll('button');
        actions.forEach(action => { action.disabled = true; });
        try {
          await API.post('/api/knowledge/requests/' + id, { status: decision });
          toast(decision === 'approved' ? 'Đã duyệt yêu cầu' : 'Đã từ chối yêu cầu');
          if (button.isConnected) await this.requests(view, { tab });
        } catch (err) {
          toast(err.message, true);
        } finally {
          actions.forEach(action => { action.disabled = false; });
        }
      };
    });
  },
  async analytics(view){const a=await API.get('/api/knowledge/analytics');const domains=[...new Set(a.ranking.map(r=>r.domain))];const draw=()=>{const d=$('#ranking-domain').value;const rows=a.ranking.filter(r=>r.domain===d);$('#domain-rank').innerHTML=`<table><tr><th>Rank</th><th>PIC</th><th>Role</th><th>Status</th><th>Projects</th><th>Published items</th></tr>${rows.map((r,i)=>`<tr><td>${i+1}</td><td>${esc(r.full_name)}</td><td>${esc(r.role||'')}</td><td>${esc(r.status)}</td><td>${r.projects}</td><td>${r.published_items}</td></tr>`).join('')}</table>`;};view.innerHTML=`${appbar({title:'Knowledge Analytics',sub:'Domain expertise and repository activity'})}<div class="page stack-24"><section class="card card-lg stack"><h2>Top PICs by Domain</h2><p class="meta">Ranked by distinct participated projects, then published knowledge items. Reuse is not part of the ranking.</p><label>Domain<select id="ranking-domain">${this.opts(domains,domains.includes('Banking & Finance')?'Banking & Finance':domains[0])}</select></label><div class="table-wrap" id="domain-rank"></div></section><div class="grid g2">${[['Items by category',a.categories],['Items by status',a.statuses]].map(([t,rows])=>`<section class="card card-lg stack"><h2>${t}</h2>${rows.map(r=>`<div class="row-nowrap"><span class="grow">${esc(r.label)}</span><b>${r.n}</b></div>`).join('')}</section>`).join('')}</div><section class="card card-lg"><h2>Knowledge reuse & feedback</h2><p>${a.reuse} reuse records · ${a.feedback} feedback records</p></section></div>`;$('#ranking-domain').onchange=draw;draw();}
};
