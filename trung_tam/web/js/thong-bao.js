'use strict';
/* Thông báo của tôi (Đã nhận, Cách nhận), Gửi thông báo, và hộp Máy đang đăng nhập. Phần vẽ một tin nằm ở chuong.js (App.TB) */
(() => {
  const TB = App.TB, congTac = (t, bat, khoa, thuoc) => html`<label class="cong-tac" title="${khoa ? 'Bắt buộc, không tắt được' : ''}"><input type="checkbox" ${new An(thuoc)} aria-label="${t}" ${bat ? 'checked' : ''} ${khoa ? 'disabled' : ''}></label>`;
  const loai = i => html`<div class="tb-loai"><span class="tb-i ${i.mau}">${icon(i.icon)}</span><div><b>${i.ten}</b>${i.mo ? html`<small class="mo">${i.mo}</small>` : ''}</div></div>`;
  const theoNhom = ds => [...new Set(ds.map(i => i.nhom))].map(n => [n, ds.filter(i => i.nhom === n)]);
  App.tbPhan = { congTac, loai, theoNhom };

  /* ---------- Máy đang đăng nhập ---------- */
  App.mayDangVao = async (het = false) => {
    let ds; try { ds = (await api.get('/tt/api/phien', het ? { het: 1 } : {})).ds; } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: het ? 'Máy đang đăng nhập của mọi người' : 'Máy đang đăng nhập', huongDan: 'cai-dat-ht.bm', than: html`<div data-may></div>` });
    const veMay = () => ve($('[data-may]', d), html`<p class="mo">Thấy máy lạ thì đăng xuất máy đó rồi đổi mật khẩu ngay.</p><ul class="tb-may">${ds.map(p => html`<li><span class="tb-i ${p.nay ? 'tot' : ''}">${icon(p.nay ? 'xong' : 'may')}</span><div><b>${het ? p.ten : p.may || 'Máy chưa rõ'}</b><small class="mo">${het ? (p.may || 'Máy chưa rõ') + ', ' : ''}vào ${TB.khi(p.vao).toLowerCase()}${p.ip ? `, mạng ${p.ip}` : ''}</small></div>${p.nay ? html`<span class="tt tot">Máy này</span>` : html`<button type="button" class="nut be" data-ra="${p.id}">Đăng xuất</button>`}</li>`)}</ul>
      <div class="tb-may-nut">${!het && ds.length > 1 ? html`<button type="button" class="nut" data-khac>Đăng xuất mọi máy khác</button>` : ''}${het ? '' : html`<button type="button" class="nut" data-mk>${icon('khoa')}Đổi mật khẩu</button>`}</div>`);
    veMay();
    on(d, 'click', '[data-ra]', async b => { if (await App.lam(b, async () => { await api.post('/tt/api/phien/ra', { id: b.dataset.ra }); return true; }, 'Đã đăng xuất máy đó')) { ds = ds.filter(p => p.id !== b.dataset.ra); veMay(); } });
    on(d, 'click', '[data-khac]', async b => { if (await App.lam(b, async () => { await api.post('/tt/api/phien/ra', { khac: true }); return true; }, 'Đã đăng xuất các máy khác')) { ds = ds.filter(p => p.nay); veMay(); } });
    on(d, 'click', '[data-mk]', () => { d.dong(); App.doiMatKhau(); });
  };

  /* ---------- Thông báo của tôi ---------- */
  const daNhan = async (el, q) => {
    const loc = q.loc === 'chua' ? 'chua' : 'tat', trang = +q.trang || 1, moi = soDong(), D = await api.get('/tt/api/tb', { loc, trang, moi });
    const di = them => App.diToi('thong-bao', Object.fromEntries(Object.entries({ loc: q.loc, ...them }).filter(([, v]) => v)));
    TB.dat(D);
    ve(el, html`<section class="khoi tb-hop"><div class="tb-dau"><div class="tab" role="group" aria-label="Lọc">${[['tat', 'Tất cả'], ['chua', 'Chưa đọc']].map(([k, t]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === loc)}">${t}${k === 'chua' && D.chua ? ` (${D.chua})` : ''}</button>`)}</div>
        ${D.chua ? html`<button type="button" class="nut" data-het title="Đánh dấu đã đọc hết">${icon('xong')}Đã đọc hết</button>` : ''}</div>
      ${D.ds.length ? html`${phanTrang({ tong: D.tong, trang, moi })}${TB.nhom(D.ds)}` : trong(loc === 'chua' ? 'Bạn đã đọc hết' : 'Chưa có thông báo nào', 'Việc mới sẽ hiện ở đây và ở chuông góc trên.')}</section>`);
    TB.gan(el, () => D.ds, roi => roi || App.lamMoi());
    on(el, 'click', '[data-loc]', b => di({ loc: b.dataset.loc === 'chua' ? 'chua' : '' }));
    on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => di({ trang: '' }));
    on(el, 'click', '[data-het]', b => App.lam(b, async () => { const r = await api.post('/tt/api/tb/doc', { het: true }); TB.dat(r); if (r.chua) App.toast(`Còn ${r.chua} thông báo cần bạn bấm Đã đọc từng tin`); App.lamMoi(); }));
  };
  const cachNhan = async el => {
    const D = await api.get('/tt/api/tb/cach');
    ve(el, html`<div class="tb-hai"><section class="khoi tb-hop">${theoNhom(D.ds).map(([n, ds]) => html`<h3 class="tb-nhom">${n}</h3>${ds.map(i => html`<div class="tb-cach">${loai(i)}<span class="tt ${i.bat_buoc ? 'chu-y' : 'an-tt'}">${i.bat_buoc ? 'Bắt buộc' : ''}</span>${congTac(i.ten, i.bat, i.bat_buoc, `data-loai="${i.loai}"`)}</div>`)}`)}</section>
      <aside class="khoi"><h2>Nhận ở đâu</h2><p>Tin hiện ở chuông góc trên, cả ở Trung tâm và trong từng dự án. Tin gấp và việc cần làm còn hiện một dòng báo nhỏ khi bạn đang mở CRM.</p><p class="mo">Báo ra máy tính và điện thoại khi không mở CRM sẽ có ở đợt sau.</p>
        <button type="button" class="nut" data-may-vao>${icon('khoa')}Máy đang đăng nhập</button></aside></div>`);
    on(el, 'change', '[data-loai]', async c => { const bat = c.checked; if (!await App.lam(null, async () => { await api.post('/tt/api/tb/cach', { loai: c.dataset.loai, bat }); return true; }, bat ? 'Đã bật' : 'Đã tắt, bạn sẽ không nhận loại này')) c.checked = !bat; });
    on(el, 'click', '[data-may-vao]', () => App.mayDangVao());
  };
  App.page('thong-bao', {
    ten: 'Thông báo của tôi', icon: 'chuong',
    async render(el, q) {
      const tab = q.tab === 'cach' ? 'cach' : 'nhan';
      ve(el, html`<div class="dau"><h1>Thông báo của tôi</h1></div><div class="tab gach">${[['nhan', 'Đã nhận'], ['cach', 'Cách nhận']].map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div><div data-than></div>`);
      on(el, 'click', '[data-tab]', b => App.diToi('thong-bao', b.dataset.tab === 'cach' ? { tab: 'cach' } : {}));
      await (tab === 'cach' ? cachNhan : daNhan)($('[data-than]', el), q);
      if (q.may) { history.replaceState(null, '', location.pathname + location.search + '#thong-bao'); App.mayDangVao(); }
    },
  });

  /* ---------- Gửi thông báo ---------- */
  const PV = [['cong-ty', 'Cả công ty'], ['du-an', 'Dự án'], ['phong', 'Phòng'], ['nguoi', 'Người']];
  const luc = s => `${s.slice(11, 16)} ${fmt.ngayNgan(s)}`;
  App.page('gui-tb', {
    ten: 'Gửi thông báo', icon: 'loa',
    async render(el, q) {
      const trang = +q.trang || 1, moi = soDong(), D = await api.get('/tt/api/gui-tb', { trang, moi }), mai = new Date(D.gio); mai.setDate(mai.getDate() + 1);
      let pv = 'cong-ty', chonDs = new Set();
      ve(el, html`<div class="dau"><h1>Gửi thông báo</h1></div><div class="tb-gui"><form class="khoi" novalidate><h2>Tin mới</h2>
          <div class="tab" role="group" aria-label="Gửi cho">${PV.map(([k, t]) => html`<button type="button" data-pv="${k}" aria-pressed="${String(k === pv)}">${t}</button>`)}</div><div class="tb-chip" data-noi></div>
          <div class="luoi mot">${o('Tiêu đề', html`<input name="tieu" maxlength="120" autocomplete="off" placeholder="Ví dụ: Họp toàn công ty 14:00">`, { bat: true })}${o('Nội dung', html`<textarea name="nd" maxlength="1000" rows="4"></textarea>`)}${o('Link đính kèm', html`<input name="link" maxlength="500" inputmode="url" autocomplete="off" placeholder="https://">`)}
          <label class="cong-tac"><input type="checkbox" name="xac_nhan"><span>Cần xác nhận đã đọc<small class="mo">Người nhận phải bấm Đã đọc, bạn thấy ai chưa đọc</small></span></label>
          <div class="tb-hen">${o('Lúc gửi', chon('kieu', [['', 'Gửi ngay'], ['mai', 'Sáng mai 8:00'], ['gio', 'Chọn ngày giờ']]))}<div data-gio hidden>${o('Ngày giờ', html`<input type="datetime-local" name="gio" min="${D.gio}">`)}</div></div></div>
          <div class="tb-nut"><button type="button" class="nut" data-thu>Gửi thử cho tôi</button><button type="submit" class="nut chinh">Gửi</button></div></form>
        <section class="khoi tb-hop"><h2>Đã gửi ${dem(D.tong)}</h2>${D.ds.length ? html`${phanTrang({ tong: D.tong, trang, moi })}<ul class="tb-da">${D.ds.map(i => html`<li><div><b>${i.tieu}</b><small class="mo">${i.cho}${i.nguoi_gui && D.ds.some(k => k.nguoi_gui !== i.nguoi_gui) ? `, ${i.nguoi_gui} gửi` : ''}${i.gui_luc ? `, ${luc(i.gui_luc)}` : ''}</small></div>
            ${i.gui_luc ? html`<div class="tb-doc-so"><span class="so">${i.da_doc}/${i.tong} đã đọc</span><i><u class="${i.da_doc >= i.tong ? 'du' : ''}" style="width:${i.tong ? Math.round(i.da_doc / i.tong * 100) : 0}%"></u></i></div><div class="tb-da-nut"><button type="button" class="nut be" data-ai="${i.id}">Xem ai</button>${i.da_doc < i.tong ? html`<button type="button" class="nut be" data-nhac="${i.id}">Nhắc</button>` : ''}</div>`
              : html`<span class="tt chu-y">Hẹn ${luc(i.hen)}</span><div class="tb-da-nut"><button type="button" class="nut be" data-huy="${i.id}">Hủy</button></div>`}</li>`)}</ul>` : trong('Chưa gửi thông báo nào', 'Tin đã gửi sẽ hiện ở đây, kèm số người đã đọc.')}</section></div>`);
      const f = $('form', el), nutGui = $('[type=submit]', f);
      const nguoi = () => pv === 'cong-ty' ? D.cong_ty : new Set(D.chon[pv].filter(i => chonDs.has(i.id)).flatMap(i => i.ai).filter(i => i !== D.toi)).size;
      const capNhat = () => { const n = nguoi(), hen = f.kieu.value; nutGui.disabled = !n; nutGui.textContent = !n ? (pv !== 'cong-ty' && !chonDs.size ? 'Chọn nơi nhận' : 'Chưa có ai nhận') : `${hen ? 'Hẹn gửi' : 'Gửi'} cho ${n} người`; $('[data-gio]', f).hidden = hen !== 'gio'; };
      const veNoi = () => { ve($('[data-noi]', f), pv === 'cong-ty' ? '' : D.chon[pv].filter(i => pv !== 'nguoi' || i.id !== D.toi).map(i => html`<button type="button" data-chon="${i.id}" aria-pressed="${String(chonDs.has(i.id))}" ${i.ai.length ? '' : html`disabled title="Chưa có ai có tài khoản"`}>${pv === 'nguoi' ? chuDau(i.ten, 'be', i) : ''}${i.ten}${pv === 'nguoi' ? '' : html`<span class="so mo">${i.ai.length}</span>`}</button>`)); capNhat(); };
      const goi = thu => {
        const r = App.form(f), mai8 = `${_iso(mai)}T08:00`;
        if (!thu && r.kieu === 'gio' && !r.gio) throw new Error('Chọn ngày giờ gửi');
        return api.post('/tt/api/gui-tb', { pham_vi: pv, chon: [...chonDs], tieu: r.tieu, nd: r.nd, link: r.link, xac_nhan: f.xac_nhan.checked, hen: thu || !r.kieu ? '' : r.kieu === 'mai' ? mai8 : r.gio, ...(thu ? { thu: true } : {}) });
      };
      veNoi();
      on(f, 'click', '[data-pv]', b => { pv = b.dataset.pv; chonDs = new Set(); $$('[data-pv]', f).forEach(i => i.setAttribute('aria-pressed', String(i === b))); veNoi(); });
      on(f, 'click', '[data-chon]', b => { const id = pv === 'du-an' ? b.dataset.chon : +b.dataset.chon, co = !chonDs.has(id); co ? chonDs.add(id) : chonDs.delete(id); b.setAttribute('aria-pressed', String(co)); capNhat(); });
      on(f, 'change', '[name=kieu]', capNhat);
      on(f, 'click', '[data-thu]', b => App.lam(b, async () => { await goi(true); await TB.tai(); }, 'Đã gửi thử, bấm chuông để xem'));
      f.addEventListener('submit', async e => {
        e.preventDefault(); const n = nguoi(), hen = f.kieu.value;
        if (f.tieu.value.trim().length < 3) { App.toast('Nhập tiêu đề thông báo', 'loi'); return f.tieu.focus(); }
        if (n > 1 && !await App.hoi(`${hen ? 'Hẹn gửi' : 'Gửi'} cho ${n} người?`, { nut: hen ? 'Hẹn gửi' : 'Gửi', giaiThich: hen ? 'Trước giờ hẹn bạn vẫn hủy được.' : 'Đã gửi thì không rút lại được.' })) return;
        if (await App.lam(nutGui, async () => { await goi(); return true; }, hen ? 'Đã hẹn giờ gửi' : 'Đã gửi')) App.lamMoi(); else capNhat();
      });
      on(el, 'click', '[data-trang]', b => App.diToi('gui-tb', { trang: b.dataset.trang })); on(el, 'change', '.phan-trang [name=moi]', () => { App.diToi('gui-tb', {}); if (!q.trang) App.lamMoi(); });
      on(el, 'click', '[data-nhac]', async b => { if (await App.lam(b, async () => { const r = await api.post('/tt/api/gui-tb/nhac', { id: +b.dataset.nhac }); App.toast(`Đã nhắc ${r.nguoi} người chưa đọc`); return true; })) App.lamMoi(); });
      on(el, 'click', '[data-huy]', async b => { if (await App.hoi('Hủy thông báo hẹn giờ này?', { nut: 'Hủy thông báo', nguy: true }) && await App.lam(b, async () => { await api.post('/tt/api/gui-tb/huy', { id: +b.dataset.huy }); return true; }, 'Đã hủy')) App.lamMoi(); });
      on(el, 'click', '[data-ai]', b => App.lam(b, async () => {
        const r = await api.get('/tt/api/gui-tb/ai', { id: b.dataset.ai }), chua = r.ds.filter(i => !i.doc).length;
        App.modal({ tieuDe: r.tieu, huongDan: 'gui-tb', than: html`${r.nd ? html`<p class="tb-nd">${r.nd}</p>` : ''}${r.link ? html`<p class="tb-nd mo">${r.link}</p>` : ''}<h3 class="tb-h3">${chua ? `${chua} người chưa đọc` : 'Mọi người đã đọc'}</h3><ul class="tb-may">${r.ds.map(i => html`<li>${chuDau(i.ten, 'be', i)}<div><b>${i.ten}</b></div>${i.doc ? html`<span class="mo so">Đọc ${luc(i.doc)}</span>` : html`<span class="tt chu-y">Chưa đọc</span>`}</li>`)}</ul>` });
      }));
    },
  });
})();
