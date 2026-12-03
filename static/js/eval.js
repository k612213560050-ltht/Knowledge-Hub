// Module đánh giá: bấm giờ tìm kiếm, ghi kết quả, so sánh với cách làm hiện tại (baseline)
const Eval = {
  KEY: 'kms_eval_run',
  state: null,
  timer: null,
  ROLES: ['Sales', 'Presales', 'PM', 'BA', 'SA', 'Dev', 'Khác'],

  active() { return !!this.state; },
  restore() { this.state = store.get(this.KEY); this.renderBar(); },
  save() { if (this.state) store.set(this.KEY, this.state); else store.del(this.KEY); },
  clear(silent) { this.state = null; this.save(); this.renderBar(); if (!silent) App.route(); },

  start(task) {
    modal(`<h2>Bắt đầu task</h2>
      <p class="meta mb-16">${esc(task.title)} · đồng hồ chạy ngay khi bấm Bắt đầu. Người test tìm bằng hệ thống, chọn thẻ phù hợp rồi bấm "Nộp kết quả".</p>
      <div class="grid g2">
        <div class="field"><label for="ev-p">Mã người tham gia</label><input id="ev-p" placeholder="P01"></div>
        <div class="field"><label for="ev-r">Vai trò</label><select id="ev-r">${options(this.ROLES, 'Sales')}</select></div>
      </div>
      <div class="sheet-actions"><button class="btn" data-close>Hủy</button><button class="btn btn-cta" id="ev-go">${icon('play', 20)}Bắt đầu</button></div>`,
    (m, close) => {
      $('#ev-go', m).addEventListener('click', (ev) => busy(ev.currentTarget, async () => {
        try {
          const r = await API.post('/api/eval/runs', { task_id: task.id, participant: $('#ev-p', m).value, participant_role: $('#ev-r', m).value });
          this.state = { run_id: r.run_id, task: r.task, started: Date.now(), found: [] };
          this.save();
          close();
          this.renderBar();
          location.hash = '#/knowledge/projects';
          this.showScenario();
        } catch (e) { toast(e.message, true); }
      }));
    });
  },

  showScenario() {
    if (!this.state) return;
    const t = this.state.task;
    modal(`<div class="row-nowrap mb-12">${tile('timer', 'butter', 'sm')}<h2>Tình huống</h2></div>
      <p class="text-16 prose">${nl2br(t.scenario)}</p>
      <p class="meta mt-12">Cần tìm đúng ít nhất ${t.required_count} thẻ. Bấm "Chọn" trên thẻ phù hợp.</p>
      <div class="sheet-actions"><button class="btn btn-cta" data-close>Bắt đầu tìm ${icon('arrowRight', 20)}</button></div>`);
  },

  toggle(code) {
    const f = this.state.found;
    const i = f.indexOf(code);
    if (i >= 0) f.splice(i, 1); else f.push(code);
    this.save();
    this.renderBar();
    $$(`[data-eval-code="${code}"]`).forEach((el) => this.decorateOne(el));
  },

  decorateOne(el) {
    if (!this.state) { el.innerHTML = ''; return; }
    const code = el.dataset.evalCode;
    const on = this.state.found.includes(code);
    el.innerHTML = `<button type="button" class="chip sm ${on ? 'on' : ''}">${icon(on ? 'check' : 'plus', 16)}${on ? 'Đã chọn' : 'Chọn'}</button>`;
    el.firstChild.addEventListener('click', (e) => { e.preventDefault(); e.stopPropagation(); this.toggle(code); });
  },

  decorate(root) { $$('[data-eval-code]', root).forEach((el) => this.decorateOne(el)); },

  renderBar() {
    let bar = $('#eval-bar');
    clearInterval(this.timer);
    if (!this.state) {
      if (bar) bar.remove();
      document.body.classList.remove('eval-active');
      return;
    }
    if (!bar) {
      bar = document.createElement('div');
      bar.id = 'eval-bar';
      bar.className = 'eval-bar';
      document.body.appendChild(bar);
    }
    document.body.classList.add('eval-active');
    const s = this.state;
    bar.setAttribute('role', 'region');
    bar.setAttribute('aria-label', 'Đang chạy lượt test');
    bar.innerHTML = `
      <span class="timer" id="ev-timer" aria-hidden="true">0s</span>
      <div class="grow">
        <div class="task-name">${esc(s.task.title)}</div>
        <div class="meta ellipsis">Đã chọn ${s.found.length} thẻ<span class="desktop-inline">${s.found.length ? ': ' + s.found.map((c) => '#' + esc(c)).join(', ') : ''}</span></div>
      </div>
      <button class="btn icon-btn btn-ghost" id="ev-scn" title="Xem đề" aria-label="Xem đề">${icon('file', 20)}</button>
      <button class="btn icon-btn btn-ghost" id="ev-cancel" title="Hủy lượt" aria-label="Hủy lượt">${icon('x', 20)}</button>
      <button class="btn btn-cta" id="ev-finish">${icon('check', 20)}Nộp<span class="desktop-inline">&nbsp;kết quả</span></button>`;
    const tick = () => { const el = $('#ev-timer'); if (el) el.textContent = fmtSec((Date.now() - s.started) / 1000); };
    tick();
    this.timer = setInterval(tick, 1000);
    $('#ev-scn').addEventListener('click', () => this.showScenario());
    $('#ev-cancel').addEventListener('click', () => {
      modal(`<h2>Hủy lượt test?</h2><p class="meta">Lượt này sẽ không được tính vào kết quả.</p>
        <div class="sheet-actions"><button class="btn" data-close>Tiếp tục test</button><button class="btn btn-danger" id="ev-x">Hủy lượt</button></div>`,
      (m, close) => { $('#ev-x', m).addEventListener('click', () => { close(); this.clear(); }); });
    });
    $('#ev-finish').addEventListener('click', () => this.finish());
  },

  finish() {
    const s = this.state;
    const elapsed = (Date.now() - s.started) / 1000;
    let rating = 0;
    modal(`<h2>Nộp kết quả</h2>
      <div class="compare mt-12 mb-16">
        <div class="side"><div class="meta">Thời gian</div><div class="big">${fmtSec(elapsed)}</div></div>
        <div class="side"><div class="meta">Thẻ đã chọn</div><div class="big">${s.found.length}</div></div>
      </div>
      ${s.found.length ? `<div class="tags mb-16">${s.found.map((c) => tag('#' + c)).join('')}</div>` : ''}
      <div class="field"><span class="label">Các thẻ tìm được có liên quan đến tình huống không?</span>
        <div class="scale" id="ev-stars" role="radiogroup" aria-label="Độ liên quan từ 1 đến 5">${[1, 2, 3, 4, 5].map((n) => `<button type="button" data-n="${n}" role="radio" aria-checked="false">${n}</button>`).join('')}</div>
        <div class="row meta"><span>1 · Không liên quan</span><span class="spacer"></span><span>5 · Rất liên quan</span></div></div>
      <div class="field mt-12"><label for="ev-note">Ghi chú / khó khăn gặp phải</label><textarea id="ev-note" rows="2"></textarea></div>
      <div class="sheet-actions"><button class="btn" data-close>Quay lại</button><button class="btn btn-cta" id="ev-submit">Nộp ${icon('arrowRight', 20)}</button></div>`,
    (m, close) => {
      $$('#ev-stars button', m).forEach((b) => b.addEventListener('click', () => {
        rating = Number(b.dataset.n);
        $$('#ev-stars button', m).forEach((x) => { const on = Number(x.dataset.n) === rating; x.classList.toggle('on', on); x.setAttribute('aria-checked', on); });
      }));
      $('#ev-submit', m).addEventListener('click', (ev) => busy(ev.currentTarget, async () => {
        try {
          const r = await API.post(`/api/eval/runs/${s.run_id}/finish`, { found_codes: s.found, relevance: rating || null, note: $('#ev-note', m).value });
          close();
          this.state = null; this.save(); this.renderBar();
          modal(`<div class="empty empty-tight"><div class="ring tone-${r.success ? 'sage' : 'butter'}" aria-hidden="true">${icon(r.success ? 'check' : 'alert', 32)}</div>
              <h3>${r.success ? 'Hoàn thành task' : 'Chưa tìm đủ thẻ đúng'}</h3>
              <p>Thời gian ${fmtSec(r.duration_sec)} · đúng ${r.correct_count} thẻ</p></div>
            <div class="sheet-actions"><a class="btn btn-cta" href="#/eval" data-close>Xem kết quả</a></div>`);
        } catch (e) {
          toast(e.message, true);
          if (e.status === 404 || e.status === 400) { close(); this.clear(); }
        }
      }));
    });
  },

  // ================= TRANG ĐÁNH GIÁ =================
  async page(view) {
    const isAdmin = App.user.role === 'admin';
    const [tasks, res] = await Promise.all([API.get('/api/eval/tasks'), API.get('/api/eval/results')]);
    const pct = (v) => (v === null || v === undefined ? '—' : v + '%');
    const side = (r, m, win) => `<div class="side ${win ? 'win' : ''}">
      <div class="meta">${m === 'manual' ? 'Cách hiện tại' : 'Knowledge Hub'} · ${r[m].n} lượt</div>
      <div class="big">${fmtSec(r[m].avg_time)}</div>
      <div class="meta">Thành công ${pct(r[m].success_rate)} · liên quan ${r[m].avg_relevance ?? '—'}/5</div></div>`;
    view.innerHTML = `
      ${appbar({ title: 'Đánh giá hệ thống', sub: 'So sánh cách hiện tại (OneDrive + Jira + hỏi nhau) với Knowledge Hub.',
        actions: isAdmin ? `<a class="btn" href="/api/eval/export.csv">${icon('file', 20)}<span class="desktop-only">Xuất CSV</span></a>` : '' })}
      <div class="page stack-24">
        <div class="callout">${tile('checklist', 'butter')}
          <div><h2 class="text-16">Quy trình test đề xuất</h2>
            <p class="meta callout-body prose">1. Người test làm task bằng cách hiện tại, người điều phối bấm giờ và nhập ở "Nhập baseline".
            2. Cùng người đó làm task tương đương bằng hệ thống (bấm Bắt đầu). Đảo thứ tự giữa các người test để giảm hiệu ứng học.
            3. Sau cùng, người test điền phiếu SUS.</p></div></div>

        <section>
          <div class="section-head"><h2>Task tìm kiếm</h2></div>
          <div class="list">${tasks.tasks.length ? tasks.tasks.map((t) => `
            <article class="card entity">${tile('search', toneFor(t.title))}
              <div class="entity-body">
                <div class="entity-top"><span class="entity-id">#T${t.id}</span><span class="entity-pills">${pill('Cần đúng ' + t.required_count + ' thẻ', 'field', { noDot: true })}</span></div>
                <h3 class="entity-title">${esc(t.title)}</h3>
                <p class="entity-desc">${esc(t.scenario)}</p>
                <div class="entity-foot">${isAdmin ? `<span class="meta">Đáp án: ${esc((t.expected_codes || []).map((c) => '#' + c).join(', '))}</span>` : ''}<span class="spacer"></span>
                  <button class="btn" data-start="${t.id}" ${Eval.active() ? 'disabled' : ''}>${icon('play', 20)}Bắt đầu</button></div>
              </div></article>`).join('') : emptyState({ iconName: 'timer', title: 'Chưa có task', body: 'Knowledge Manager thêm task ở cuối trang.' })}</div>
        </section>

        <section>
          <div class="section-head"><h2>Kết quả tổng hợp</h2><span class="meta">Tỷ lệ thành công = lượt tìm đủ thẻ đúng / tổng lượt</span></div>
          <div class="grid g3">${res.summary.map((r) => {
            const m = r.manual.avg_time, sy = r.system.avg_time;
            return `<div class="card card-lg stack">
              <div class="row-nowrap"><h3 class="grow">${esc(r.title)}</h3>${r.time_reduction_pct !== null ? pill((r.time_reduction_pct >= 0 ? '−' : '+') + Math.abs(r.time_reduction_pct) + '% thời gian', r.time_reduction_pct >= 0 ? 'sage' : 'pink') : ''}</div>
              <div class="compare">${side(r, 'manual', false)}${side(r, 'system', m !== null && sy !== null && sy < m)}</div></div>`;
          }).join('')}</div>
        </section>

        ${isAdmin ? `
        <div class="grid g2">
          <form class="form-block" id="manual-form">
            <div class="form-block-head">${tile('clock', 'mint', 'sm')}<div><h2 class="text-16">Nhập baseline</h2><p>Kết quả khi tìm bằng cách hiện tại.</p></div></div>
            <div class="stack">
              <div class="field"><label for="mf-task">Task</label><select id="mf-task" name="task_id">${options(tasks.tasks.map((t) => [t.id, t.title]))}</select></div>
              <div class="grid g2"><div class="field"><label for="mf-p">Người tham gia</label><input id="mf-p" name="participant" placeholder="P01"></div>
                <div class="field"><label for="mf-r">Vai trò</label><select id="mf-r" name="participant_role">${options(this.ROLES)}</select></div></div>
              <div class="grid g2"><div class="field"><label for="mf-d">Thời gian (giây)</label><input id="mf-d" name="duration_sec" type="number" min="0" required></div>
                <div class="field"><label for="mf-c">Mã thẻ tương ứng tìm được</label><input id="mf-c" name="found_codes" placeholder="UC-002, UC-003"></div></div>
              <div class="grid g2"><div class="field"><label for="mf-rel">Độ liên quan (1–5)</label><input id="mf-rel" name="relevance" type="number" min="1" max="5"></div>
                <div class="field"><label for="mf-n">Ghi chú</label><input id="mf-n" name="note" placeholder="Ví dụ: hỏi 2 người, mở 6 thư mục"></div></div>
              <div><button class="btn">${icon('check', 20)}Lưu baseline</button></div>
            </div>
          </form>
          <form class="form-block" id="task-form">
            <div class="form-block-head">${tile('plus', 'lilac', 'sm')}<div><h2 class="text-16">Thêm task</h2><p>Tình huống tra cứu thật mà sales hay gặp.</p></div></div>
            <div class="stack">
              <div class="field"><label for="tf-t">Tiêu đề</label><input id="tf-t" name="title" required></div>
              <div class="field"><label for="tf-s">Tình huống (đọc cho người test)</label><textarea id="tf-s" name="scenario" required></textarea></div>
              <div class="grid g2"><div class="field"><label for="tf-e">Đáp án tham chiếu</label><input id="tf-e" name="expected_codes" placeholder="UC-001, UC-005"></div>
                <div class="field"><label for="tf-r">Cần đúng tối thiểu</label><input id="tf-r" name="required_count" type="number" min="1" value="1"></div></div>
              <div><button class="btn">${icon('plus', 20)}Thêm task</button></div>
            </div>
          </form>
        </div>` : ''}

        <section class="card card-lg">
          <div class="section-head"><h2 class="text-16">${isAdmin ? 'Tất cả lượt test' : 'Lượt test của tôi'}</h2></div>
          ${res.runs.length ? `<div class="table-wrap"><table><tr><th>#</th><th>Task</th><th>Cách</th><th>Người</th><th class="num">Thời gian</th><th>Thẻ</th><th>Kết quả</th><th class="num">Liên quan</th><th>Ghi chú</th></tr>
            ${res.runs.map((r) => `<tr><td class="meta">${r.id}</td><td>${esc(r.task_title)}</td><td>${r.method === 'manual' ? pill('Baseline', 'field') : pill('Hệ thống', 'mint')}</td>
              <td>${esc(r.participant || '')}<div class="meta">${esc(r.participant_role || '')}</div></td><td class="num">${fmtSec(r.duration_sec)}</td>
              <td class="meta">${esc(r.found_codes.map((c) => '#' + c).join(', '))}</td><td>${r.success ? pill('Đạt · ' + r.correct_count, 'sage') : pill('Chưa đạt · ' + (r.correct_count ?? 0), 'pink')}</td>
              <td class="num">${r.relevance ?? '—'}</td><td class="meta">${esc(r.note || '')}</td></tr>`).join('')}</table></div>`
            : '<p class="meta">Chưa có lượt test nào.</p>'}
        </section>
      </div>`;

    $$('[data-start]').forEach((b) => b.addEventListener('click', () => this.start(tasks.tasks.find((t) => String(t.id) === b.dataset.start))));
    const mf = $('#manual-form');
    if (mf) mf.addEventListener('submit', async (e) => {
      e.preventDefault();
      await busy(e.submitter, async () => {
        try { await API.post('/api/eval/manual-runs', Object.fromEntries(new FormData(mf))); toast('Đã lưu baseline'); this.page(view); } catch (err) { toast(err.message, true); }
      });
    });
    const tf = $('#task-form');
    if (tf) tf.addEventListener('submit', async (e) => {
      e.preventDefault();
      await busy(e.submitter, async () => {
        try { await API.post('/api/eval/tasks', Object.fromEntries(new FormData(tf))); toast('Đã thêm task'); this.page(view); } catch (err) { toast(err.message, true); }
      });
    });
  },
};
