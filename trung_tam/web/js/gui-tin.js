'use strict';
/* Gửi thông báo, giao việc: soạn, đã gửi. Tab Theo dõi ở theo-doi-tin.js. Dữ liệu: trung_tam/gui_tin.py */
const GT = { luc: s => `${s.slice(11, 16)} ${fmt.ngayNgan(s)}`, di: q => App.diToi('gui-tb', Object.fromEntries(Object.entries(q).filter(([, v]) => v))) };
(() => {
  const boDau = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase().trim();
  const PV = [['nguoi', 'Người'], ['phong', 'Phòng'], ['du-an', 'Dự án'], ['cong-ty', 'Cả công ty']];
  const MUC = [['gap', 'Gấp', 'Kêu cả khi người nhận đã hết ca. Sau 30 phút ai chưa xem thì CRM nhắc lại và báo bạn'], ['lam', 'Cần làm', 'Hiện dòng báo khi đang mở CRM. Ai đã hết ca thì đầu ca sau mới kêu'], ['biet', 'Để biết', 'Chỉ hiện ở chuông']];
  const the = (thuoc, ds, dang) => ds.map(([k, t, g = '']) => html`<button type="button" ${new An(thuoc)}="${k}" aria-pressed="${String(k === dang)}" title="${g}">${t}</button>`);

  /* ---------- Soạn ---------- */
  const soan = async (el, D) => {
    const thu6 = (() => { const t = congNgay(homNay(), (5 - new Date(homNay() + 'T00:00').getDay() + 7) % 7); return t; })();
    const HAN = [[homNay(), 'Hôm nay'], [congNgay(homNay(), 1), 'Ngày mai'], [thu6, 'Thứ Sáu'], [congNgay(homNay(), 7), 'Sau 7 ngày']].filter(([n], i, ds) => ds.findIndex(x => x[0] === n) === i);
    const duocGiao = new Set(D.giao), S = { kieu: 'tin', pv: 'nguoi', chon: new Set(), muc: 'lam', tim: '' };
    /* Người hay gửi lên đầu, máy này tự nhớ. Phần ít dùng (link, hẹn giờ, xác nhận) nằm gọn một hàng, bấm mới mở */
    const hay = (() => { try { return JSON.parse(nho.lay('gt-hay') || '{}'); } catch { return {}; } })(), nguoiXep = [...D.chon.nguoi].sort((x, y) => (hay[y.id] || 0) - (hay[x.id] || 0));
    const nutChon = (ten, chu, goi, bat) => html`<label class="gt-tich" title="${goi}"><input type="checkbox" name="${ten}" ${bat ? 'checked' : ''}><span>${chu}</span></label>`;
    ve(el, html`<div class="gt-hai"><form class="khoi gt-soan" novalidate>
        <div class="gt-noi"><div class="tab gt-kieu" role="group" aria-label="Loại">${[['tin', 'loa', 'Gửi tin', 'Báo cho mọi người biết'], ['viec', 'viec', 'Giao việc', D.giao.length ? 'Có hạn, theo dõi tới khi xong' : 'Bạn chưa quản lý ai trong Hồ sơ nhân viên']].map(([k, i, t, g]) => html`<button type="button" data-kieu="${k}" aria-pressed="${String(k === S.kieu)}" title="${g}" ${k === 'viec' && !D.giao.length ? 'disabled' : ''}>${icon(i)}${t}</button>`)}</div>
          <span class="gt-cho">cho</span><div class="tab" role="group" aria-label="Gửi cho">${the('data-pv', PV, S.pv)}</div><input type="search" name="tim" placeholder="Tìm tên" aria-label="Tìm tên người nhận"><button type="button" class="nut be" data-het></button></div><div class="tb-chip" data-noi></div>
        <div class="luoi mot"><div data-tieu></div>
          ${o('Nội dung', html`<textarea name="nd" maxlength="1000" rows="3"></textarea>`)}
          <div data-cho="viec" hidden><div class="gt-han">${o('Thế nào là xong', html`<input name="xong_khi" maxlength="200" autocomplete="off" placeholder="Điều nhìn vào là biết xong hay chưa">`, { bat: true })}${o('Hạn', oNgay('han', thu6, { min: homNay() }), { bat: true })}</div><div class="tb-chip gt-nhanh">${the('data-han', HAN, thu6)}</div></div>
          <div class="gt-tuy"><div class="tab" role="group" aria-label="Mức báo">${the('data-muc', MUC, S.muc)}</div>
            <div data-cho="tin">${nutChon('xac_nhan', 'Cần xác nhận đã đọc', 'Người nhận phải bấm Đã đọc')}</div><div data-cho="viec" hidden>${nutChon('uu', 'Ưu tiên của tuần', 'Mỗi người tối đa 3 việc ưu tiên mỗi tuần')}${nutChon('duyet', 'Xong thì chờ duyệt', 'Tắt thì người làm tự đánh dấu xong', true)}</div>
            ${nutChon('co_link', 'Đính kèm link', 'Màn CRM, Google Sheet, Drive')}${chon('luc', [['', 'Gửi ngay'], ['mai', 'Sáng mai 8:00'], ['gio', 'Chọn ngày giờ']], '', { nhan: 'Lúc gửi' })}
            <div data-gio hidden><input type="datetime-local" name="gio" min="${D.gio}" aria-label="Ngày giờ gửi"></div><div data-lap hidden>${chon('lap', [['', 'Không lặp'], ['ngay', 'Mỗi ngày, trừ Chủ nhật'], ['tuan', 'Mỗi tuần']], '', { nhan: 'Lặp lại' })}</div></div>
          <div data-link hidden><input name="link" maxlength="500" inputmode="url" autocomplete="off" placeholder="Dán link màn CRM, Google Sheet, Drive" aria-label="Link đính kèm"></div></div>
        <div class="tb-nut"><small class="mo" data-muc-chu></small><button type="button" class="nut" data-luu-mau title="Lưu làm mẫu"><span>Lưu<span class="gt-dai"> làm</span> mẫu</span></button><button type="button" class="nut" data-thu title="Gửi thử cho tôi"><span>Gửi thử<span class="gt-dai"> cho tôi</span></span></button><button type="submit" class="nut chinh">Gửi</button></div></form>
      <aside class="gt-ben"><section class="khoi"><h2>Người nhận sẽ thấy</h2><div class="gt-xem" data-xem></div></section>
        <section class="khoi gt-m ${D.mau.length ? '' : 'trong-m'}"><h2>Mẫu hay dùng</h2>${D.mau.length ? html`<ul class="gt-mau">${D.mau.map(m => html`<li><button type="button" data-mau="${m.id}"><span class="tb-i ${m.kieu === 'viec' ? 'xanh' : 'tia'}">${icon(m.kieu === 'viec' ? 'viec' : 'loa')}</span><span><b>${m.ten}</b><small class="mo">${m.tieu}</small></span></button><button type="button" class="nut-icon" data-xoa-mau="${m.id}" aria-label="Xóa mẫu ${m.ten}">${icon('xoa')}</button></li>`)}</ul>` : html`<p class="mo">Soạn xong bấm Lưu làm mẫu, lần sau bấm một cái là có sẵn chữ.</p>`}</section></aside></div>`);
    const f = $('form', el), nutGui = $('[type=submit]', f), laViec = () => S.kieu === 'viec';
    const duoc = i => i !== D.toi && (!laViec() || duocGiao.has(i));
    const aiNhan = () => [...new Set(S.pv === 'cong-ty' ? D.chon.nguoi.map(i => i.id) : D.chon[S.pv].filter(i => S.chon.has(i.id)).flatMap(i => i.ai))].filter(duoc);
    const nhan = (nhom, b) => $$(`[data-${nhom}]`, f).forEach(i => i.setAttribute('aria-pressed', String(i === b)));
    const xem = () => {
      const tieu = f.tieu.value.trim(), nd = f.nd.value.trim(), v = laViec();
      ve($('[data-xem]', el), html`<div class="tb-dong moi"><span class="tb-i ${S.muc === 'gap' ? 'do' : v ? 'xanh' : 'tia'}">${icon(v ? 'viec' : 'loa')}</span><div><b>${v ? `Bạn có việc mới, hạn ${f.han.value ? fmt.ngayNgan(f.han.value) : '…'}` : tieu || 'Tiêu đề tin'}</b>${v || nd ? html`<p>${v ? (tieu || 'Việc cần làm') + (nd ? '\n' + nd : '') : nd}</p>` : ''}</div>
        <div class="tb-lam" inert><small>${v ? App.me.ten : 'Công ty'} · Vừa xong</small>${(v ? ['Xem việc'] : [f.xac_nhan.checked ? 'Đã đọc' : '', f.co_link.checked && f.link.value ? 'Mở link' : '', 'Hỏi lại'].filter(Boolean)).map((t, i) => html`<span class="nut be ${i ? '' : 'chinh'}">${t}</span>`)}</div></div>${v ? html`<p class="mo nho-chu">Bấm Xem việc thì thấy đủ nội dung, thế nào là xong. Nút nhận việc, hỏi lại, xin lùi hạn nằm trong đó.</p>` : ''}`);
      const n = aiNhan().length, hen = f.luc.value;
      nutGui.disabled = !n; nutGui.textContent = !n ? (S.pv !== 'cong-ty' && !S.chon.size ? 'Chọn người nhận' : laViec() ? 'Không ai trong đây do bạn quản lý' : 'Chưa có ai nhận') : `${hen ? 'Hẹn ' : ''}${v ? hen ? 'giao' : 'Giao' : hen ? 'gửi' : 'Gửi'} cho ${n} người`;
      $('[data-gio]', f).hidden = hen !== 'gio'; $('[data-link]', f).hidden = !f.co_link.checked; $('[data-lap]', f).hidden = !hen; $('[data-thu]', f).hidden = v; $('[data-muc-chu]', f).textContent = MUC.find(m => m[0] === S.muc)[2];
      $$('[data-han]', f).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.han === f.han.value)));
    };
    const dsNoi = () => S.pv === 'cong-ty' ? [] : D.chon[S.pv].filter(i => S.pv === 'nguoi' ? duoc(i.id) && (!S.tim || boDau(i.ten).includes(boDau(S.tim))) : i.ai.some(duoc));
    const veNoi = () => {
      f.tim.hidden = S.pv !== 'nguoi' || D.chon.nguoi.length < 9; const g = boDau(S.tim), ds = dsNoi(), co = ds.filter(i => S.chon.has(i.id)).length, h = $('[data-het]', f);
      h.hidden = ds.length < 2; h.textContent = co === ds.length ? 'Bỏ chọn hết' : `Chọn hết ${ds.length}`;
      ve($('[data-noi]', f), S.pv === 'cong-ty' ? '' : (S.pv === 'nguoi' ? nguoiXep : D.chon[S.pv]).filter(i => S.pv !== 'nguoi' || duoc(i.id) && (!g || boDau(i.ten).includes(g) || S.chon.has(i.id))).map(i => { const n = i.ai.filter(duoc).length; return html`<button type="button" data-chon="${i.id}" aria-pressed="${String(S.chon.has(i.id))}" ${n ? '' : html`disabled title="Không có ai nhận được"`}>${S.pv === 'nguoi' ? chuDau(i.ten, 'be', i) : ''}${i.ten}${S.pv === 'nguoi' ? '' : html`<span class="so mo">${n}</span>`}</button>`; }));
    };
    const doiKieu = k => {
      S.kieu = k; const cu = f.tieu?.value || ''; $$('[data-kieu]', f).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.kieu === k))); $$('[data-cho]', f).forEach(d => { d.hidden = d.dataset.cho !== k; });
      ve($('[data-tieu]', f), o(k === 'viec' ? 'Việc cần làm' : 'Tiêu đề', html`<input name="tieu" maxlength="120" autocomplete="off" value="${cu}" placeholder="${k === 'viec' ? 'Ví dụ: Gọi lại 40 khách mua cách đây 60 ngày' : 'Ví dụ: Họp toàn công ty 14:00'}">`, { bat: true }));
      if (k === 'viec' && S.pv === 'nguoi') S.chon = new Set([...S.chon].filter(duoc)); veNoi(); xem();
    };
    const than = thu => {
      const r = App.form(f), hen = thu || !r.luc ? '' : r.luc === 'mai' ? `${congNgay(homNay(), 1)}T08:00` : r.gio;
      if (!thu && r.luc === 'gio' && !r.gio) throw new Error('Chọn ngày giờ gửi');
      return { kieu: S.kieu, muc: S.muc, tieu: r.tieu, nd: r.nd, link: f.co_link.checked ? r.link : '', xac_nhan: f.xac_nhan.checked, ...(thu ? { thu: true, kieu: 'tin' } : { pham_vi: S.pv, chon: [...S.chon], hen, lap: hen ? r.lap : '' }), ...(laViec() ? { xong_khi: r.xong_khi, han: f.han.value, uu: f.uu.checked, duyet: f.duyet.checked } : {}) };
    };
    doiKieu('tin');
    f.addEventListener('input', e => { if (e.target.name === 'tim') { S.tim = e.target.value.trim(); return veNoi(); } xem(); }); f.addEventListener('change', xem);
    on(f, 'click', '[data-kieu]', b => doiKieu(b.dataset.kieu));
    on(f, 'click', '[data-pv]', b => { S.pv = b.dataset.pv; S.chon = new Set(); nhan('pv', b); veNoi(); xem(); });
    on(f, 'click', '[data-chon]', b => { const id = S.pv === 'du-an' ? b.dataset.chon : +b.dataset.chon, co = !S.chon.has(id); co ? S.chon.add(id) : S.chon.delete(id); b.setAttribute('aria-pressed', String(co)); veNoi(); xem(); });
    on(f, 'click', '[data-het]', () => { const ds = dsNoi(), het = ds.every(i => S.chon.has(i.id)); ds.forEach(i => S.chon[het ? 'delete' : 'add'](i.id)); veNoi(); xem(); });
    f.co_link.addEventListener('change', () => { if (f.co_link.checked) setTimeout(() => f.link.focus()); });
    on(f, 'click', '[data-muc]', b => { S.muc = b.dataset.muc; nhan('muc', b); xem(); });
    on(f, 'click', '[data-han]', b => { f.han.value = b.dataset.han; f.han.dispatchEvent(new Event('change', { bubbles: true })); });
    on(f, 'click', '[data-thu]', b => App.lam(b, async () => { await api.post('/tt/api/gui-tb', than(true)); await App.TB.tai(); }, 'Đã gửi thử, bấm chuông để xem'));
    on(f, 'click', '[data-luu-mau]', () => App.modal({ tieuDe: 'Lưu làm mẫu', rong: 'nho', nut: 'Lưu mẫu', than: o('Tên mẫu', html`<input name="ten" maxlength="60" autocomplete="off" value="${f.tieu.value.slice(0, 60)}">`, { bat: true, goi: 'Lưu chữ và cách báo, không lưu người nhận. Trùng tên thì thay mẫu cũ.' }), luu: async r => { await api.post('/tt/api/gui-tb/mau', { ...than(true), kieu: S.kieu, ten: r.ten, so_ngay: laViec() ? Math.max(0, soNgay(homNay(), f.han.value)) : 3 }); App.toast('Đã lưu mẫu'); D.mau = (await api.get('/tt/api/gui-tb')).mau; const giu = Object.fromEntries(new FormData(f)); await soan(el, D); const m = $('form', el); $(`[data-kieu="${S.kieu}"]`, m).click(); for (const k of ['tieu', 'nd', 'link', 'xong_khi']) m[k].value = giu[k] || ''; m.co_link.checked = !!giu.link; m.dispatchEvent(new Event('input')); } }));
    on(el, 'click', '[data-mau]', b => { const m = D.mau.find(i => i.id === +b.dataset.mau); if (m.kieu === 'viec' && !D.giao.length) return App.toast('Mẫu này là giao việc, bạn chưa quản lý ai', 'loi'); doiKieu(m.kieu); for (const k of ['tieu', 'nd', 'link', 'xong_khi']) f[k].value = m[k] || ''; f.co_link.checked = !!m.link; f.xac_nhan.checked = m.xac_nhan; f.han.value = congNgay(homNay(), m.so_ngay); f.han.dispatchEvent(new Event('change', { bubbles: true })); $(`[data-muc="${m.muc}"]`, f).click(); f.scrollIntoView({ block: 'nearest' }); });
    on(el, 'click', '[data-xoa-mau]', async b => { if (await App.hoi('Xóa mẫu này?', { nut: 'Xóa mẫu', nguy: true }) && await App.lam(b, async () => { await api.post('/tt/api/gui-tb/mau', { id: +b.dataset.xoaMau, xoa: true }); return true; }, 'Đã xóa mẫu')) b.closest('li').remove(); });
    f.addEventListener('submit', async e => {
      e.preventDefault(); const n = aiNhan().length, hen = f.luc.value, v = laViec();
      for (const [k, t] of [['tieu', v ? 'Ghi việc cần làm' : 'Nhập tiêu đề thông báo'], ...(v ? [['xong_khi', 'Ghi thế nào là xong']] : [])]) if (f[k].value.trim().length < 3) { App.toast(t, 'loi'); return f[k].focus(); }
      if (n > 1 && !await App.hoi(`${nutGui.textContent}?`, { nut: hen ? 'Hẹn giờ' : v ? 'Giao việc' : 'Gửi', giaiThich: hen ? 'Trước giờ hẹn bạn vẫn hủy được.' : v ? 'Mỗi người nhận một việc riêng, hủy từng việc được khi chưa xong.' : 'Đã gửi thì không rút lại được.' })) return;
      const r = await App.lam(nutGui, () => api.post('/tt/api/gui-tb', than(false))); if (!r) return xem();
      if (S.pv === 'nguoi') { S.chon.forEach(i => { hay[i] = (hay[i] || 0) + 1; }); nho.dat('gt-hay', JSON.stringify(hay)); }
      App.toast(`${hen ? 'Đã hẹn giờ' : v ? 'Đã giao' : 'Đã gửi'} cho ${r.nguoi} người${r.ha ? `. ${r.ha} người đã đủ 3 việc ưu tiên nên nhận ở mức bình thường` : ''}${r.bo ? `. ${r.bo} người không do bạn quản lý nên không được giao` : ''}`);
      GT.di({ tab: hen ? 'da-gui' : 'theo-doi' });
    });
  };

  /* ---------- Đã gửi ---------- */
  const daGui = (el, D, q) => {
    const trang = +q.trang || 1, moi = soDong(), khac = D.ds.some(k => k.nguoi_gui !== D.ds[0].nguoi_gui);
    const vach = i => { const p = n => i.tong ? n / i.tong * 100 : 0, lam = i.kieu === 'viec' ? i.xong : i.da_doc; return html`<div class="gt-vach"><span class="so">${i.da_xem}/${i.tong} đã xem</span><span class="so">${lam}/${i.tong} ${i.kieu === 'viec' ? 'đã xong' : 'đã đọc'}${i.tre ? html`, <em>${i.tre} trễ</em>` : ''}</span><i><u style="width:${p(i.da_xem)}%"></u><b style="width:${p(lam)}%"></b></i></div>`; };
    ve(el, html`<section class="khoi tb-hop">${D.ds.length ? html`${phanTrang({ tong: D.tong, trang, moi })}<ul class="tb-da gt-da">${D.ds.map(i => html`<li><span class="tb-i ${i.muc === 'gap' ? 'do' : i.kieu === 'viec' ? 'xanh' : 'tia'}">${icon(i.kieu === 'viec' ? 'viec' : 'loa')}</span><div><b>${i.tieu}</b><small class="mo">${i.cho}${khac && i.nguoi_gui ? `, ${i.nguoi_gui} gửi` : ''}${i.gui_luc ? `, ${GT.luc(i.gui_luc)}` : ''}${i.lap && !i.gui_luc ? `, lặp mỗi ${i.lap === 'ngay' ? 'ngày' : 'tuần'}` : ''}</small></div>
        ${i.gui_luc ? html`${vach(i)}<div class="tb-da-nut">${(i.kieu === 'viec' ? i.xong : i.da_doc) < i.tong ? html`<button type="button" class="nut be" data-nhac="${i.id}">Nhắc</button>` : ''}<button type="button" class="nut be" data-ai="${i.id}">Theo dõi</button></div>` : html`<span class="tt chu-y">Hẹn ${GT.luc(i.hen)}</span><div class="tb-da-nut"><button type="button" class="nut be" data-huy="${i.id}">Hủy</button></div>`}</li>`)}</ul>` : trong('Chưa gửi tin nào', 'Tin và việc đã gửi sẽ hiện ở đây, kèm số người đã xem, đã xong.')}</section>`);
    on(el, 'click', '[data-trang]', b => GT.di({ tab: 'da-gui', trang: b.dataset.trang })); on(el, 'change', '.phan-trang [name=moi]', () => { GT.di({ tab: 'da-gui' }); if (!q.trang) App.lamMoi(); });
    on(el, 'click', '[data-ai]', b => GT.di({ tab: 'theo-doi', id: b.dataset.ai }));
    on(el, 'click', '[data-nhac]', async b => { if (await App.lam(b, async () => { const r = await api.post('/tt/api/gui-tb/nhac', { id: +b.dataset.nhac }); App.toast(`Đã nhắc ${r.nguoi} người`); return true; })) App.lamMoi(); });
    on(el, 'click', '[data-huy]', async b => { if (await App.hoi('Hủy lần gửi hẹn giờ này?', { nut: 'Hủy lần gửi', nguy: true, giaiThich: 'Nếu đang lặp lại thì các lần sau cũng dừng.' }) && await App.lam(b, async () => { await api.post('/tt/api/gui-tb/huy', { id: +b.dataset.huy }); return true; }, 'Đã hủy')) App.lamMoi(); });
  };

  App.page('gui-tb', {
    ten: 'Gửi thông báo, giao việc', tenMenu: 'Gửi tin, giao việc', icon: 'loa',
    async render(el, q) {
      const tab = ['da-gui', 'theo-doi'].includes(q.tab) ? q.tab : 'soan', D = tab === 'theo-doi' ? null : await api.get('/tt/api/gui-tb', { trang: +q.trang || 1, moi: soDong() });
      ve(el, html`<div class="dau"><h1>Gửi thông báo, giao việc</h1></div><div class="tab gach">${[['soan', 'Soạn'], ['da-gui', 'Đã gửi'], ['theo-doi', 'Theo dõi']].map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${t}${k === 'da-gui' && D?.tong ? ` (${D.tong})` : ''}</button>`)}</div><div data-than></div>`);
      on(el, 'click', '[data-tab]', b => GT.di({ tab: b.dataset.tab === 'soan' ? '' : b.dataset.tab }));
      const than = $('[data-than]', el);
      await (tab === 'soan' ? soan(than, D) : tab === 'da-gui' ? daGui(than, D, q) : GT.theoDoi(than, q));
    },
  });
})();
