'use strict';
/* Thông báo của tôi (Đã nhận, Cách nhận), và hộp Máy đang đăng nhập. Phần vẽ một tin nằm ở chuong.js (App.TB) */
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
      <aside class="khoi"><h2>Nhận ở đâu</h2><p>Tin hiện ở chuông góc trên, cả ở Trung tâm và trong từng dự án. Tin gấp và việc cần làm còn hiện một dòng báo nhỏ khi bạn đang mở CRM.</p>${TB.RA.co() ? html`<label class="cong-tac tb-ra"><input type="checkbox" data-ra-may ${TB.RA.bat() ? 'checked' : ''}><span>Báo ra góc màn hình máy tính<small class="mo">Khi bạn đang ở thẻ hoặc phần mềm khác. CRM cần còn mở ở một thẻ.</small></span></label>` : ''}<p class="mo">Tắt hẳn CRM thì chưa báo ra điện thoại được.</p>
        <button type="button" class="nut" data-may-vao>${icon('khoa')}Máy đang đăng nhập</button></aside></div>`);
    on(el, 'change', '[data-loai]', async c => { const bat = c.checked; if (!await App.lam(null, async () => { await api.post('/tt/api/tb/cach', { loai: c.dataset.loai, bat }); return true; }, bat ? 'Đã bật' : 'Đã tắt, bạn sẽ không nhận loại này')) c.checked = !bat; });
    on(el, 'change', '[data-ra-may]', async c => {
      if (!c.checked) return nho.dat('bao-may', '0');
      const p = await Notification.requestPermission().catch(() => 'denied'); nho.dat('bao-may', p === 'granted' ? '1' : '0');
      if (p === 'granted') return App.toast('Đã bật trên máy này');
      c.checked = false; App.toast('Trình duyệt đang chặn. Bấm biểu tượng bên trái địa chỉ web, cho phép Thông báo, rồi bật lại', 'loi');
    });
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
})();
