'use strict';
/* Thông báo của tôi (Đã nhận, Cách nhận), và hộp Máy đang đăng nhập. Phần vẽ một tin nằm ở chuong.js (App.TB) */
(() => {
  const TB = App.TB, congTac = (t, bat, khoa, thuoc) => html`<label class="cong-tac" title="${khoa ? 'Bắt buộc, không tắt được' : ''}"><input type="checkbox" ${new An(thuoc)} aria-label="${t}" ${bat ? 'checked' : ''} ${khoa ? 'disabled' : ''}></label>`;
  const loai = i => html`<div class="tb-loai"><span class="tb-i ${i.mau}">${icon(i.icon)}</span><div><b>${i.ten}</b>${i.mo || i.im ? html`<small class="mo">${[i.mo, i.im && 'Để im ngoài ca'].filter(Boolean).join('. ')}</small>` : ''}</div></div>`;
  const theoNhom = ds => [...new Set(ds.map(i => i.nhom))].map(n => [n, ds.filter(i => i.nhom === n)]);
  App.tbPhan = { congTac, loai, theoNhom };
  App.boDau = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase().trim();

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
    let trang = +q.trang || 1; const loc = TB.LOC.some(l => l[0] === q.loc) ? q.loc : 'tat', moi = soDong(), lay = t => api.get('/tt/api/tb', { loc, trang: t, moi });
    let D = await lay(trang); if (!D.ds.length && D.tong) D = await lay(trang = Math.ceil(D.tong / moi)); /* đọc hết trang cuối của bộ lọc: lùi về trang còn tin */
    const di = them => App.diToi('thong-bao', Object.fromEntries(Object.entries({ loc: q.loc, ...them }).filter(([, v]) => v)));
    TB.dat(D);
    ve(el, html`<section class="khoi tb-hop"><div class="tb-dau"><div class="tab" role="group" aria-label="Lọc">${TB.LOC.map(([k, t]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === loc)}">${t}${TB.so(k, D)}</button>`)}</div>
        ${D.chua ? html`<button type="button" class="nut" data-het title="Đánh dấu đã đọc hết">${icon('xong')}Đã đọc hết</button>` : ''}</div>
      ${D.ds.length ? html`${phanTrang({ tong: D.tong, trang, moi })}${TB.nhom(D.ds)}` : trong(TB.HET[loc], 'Việc mới sẽ hiện ở đây và ở chuông góc trên.')}</section>`);
    /* Tin đã đọc ở nơi khác (bảng chuông, thẻ khác, vừa mở link): vẽ lại để danh sách khớp số trên chuông. Chờ một nhịp vì bấm đọc ngay ở đây thì màn đã tự vẽ lại */
    TB.khop = r => { if (r.chua < D.chua) setTimeout(() => { if (el.isConnected && !document.hidden && location.hash.startsWith('#thong-bao') && !$('dialog[open],.menu')) App.lamMoi(); }, 300); };
    TB.gan(el, () => D.ds, roi => roi || App.lamMoi());
    on(el, 'click', '[data-loc]', b => di({ loc: b.dataset.loc === 'tat' ? '' : b.dataset.loc }));
    on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => di({ trang: '' }));
    on(el, 'click', '[data-het]', b => App.lam(b, async () => { const r = await api.post('/tt/api/tb/doc', { het: true }); TB.dat(r); if (r.chua) App.toast(`Còn ${r.chua} thông báo cần bạn bấm Đã đọc từng tin`); App.lamMoi(); }));
  };
  const cachNhan = async el => {
    const D = await api.get('/tt/api/tb/cach');
    ve(el, html`<div class="tb-hai"><section class="khoi tb-hop">${theoNhom(D.ds).map(([n, ds]) => html`<h3 class="tb-nhom">${n}</h3>${ds.map(i => html`<div class="tb-cach">${loai(i)}<span class="tt ${i.bat_buoc ? 'chu-y' : 'an-tt'}">${i.bat_buoc ? 'Bắt buộc' : ''}</span>${congTac(i.ten, i.bat, i.bat_buoc, `data-loai="${i.loai}"`)}</div>`)}`)}</section>
      <aside class="khoi"><h2>Nhận ở đâu</h2><p>Có tin mới thì CRM kêu ting ting và hiện thẻ báo ở góc trên. Tin gấp nằm lại tới khi bạn bấm.</p>
        <p>Hết ca thì các loại ghi Để im ngoài ca vẫn vào chuông nhưng không kêu, đầu ca sau CRM báo gộp một lần. Tin gấp, tin khẩn và mọi loại còn lại vẫn kêu ngay.</p>
        <label class="cong-tac tb-ra"><input type="checkbox" data-tieng ${App.BM.nhoM('tieng') === '0' ? '' : 'checked'}><span>Kêu ting ting trên máy này<small class="mo">Khi CRM đang mở</small></span></label>
        ${App.BM.iPhone ? html`<p class="nhac">${icon('chuong')}<span>Muốn iPhone báo cả khi đóng CRM: bấm nút Chia sẻ của Safari, chọn Thêm vào Màn hình chính, mở CRM từ biểu tượng đó rồi vào lại đây để bật.</span></p>` : html`<label class="cong-tac tb-ra"><input type="checkbox" data-ra-may ${App.BM.dang() ? 'checked' : ''}><span>Hiện lên màn hình ${dienThoai() ? 'điện thoại' : 'máy tính'} này<small class="mo">Kể cả khi đang ở phần mềm khác hoặc đã đóng CRM. Mỗi máy bật một lần. Tin để biết thì chỉ nằm ở chuông</small></span></label>`}
        <button type="button" class="nut" data-thu>${icon('chuong')}Báo thử</button>
        <button type="button" class="nut" data-may-vao>${icon('khoa')}Máy đang đăng nhập</button></aside></div>`);
    on(el, 'change', '[data-loai]', async c => { const bat = c.checked; if (!await App.lam(null, async () => { await api.post('/tt/api/tb/cach', { loai: c.dataset.loai, bat }); return true; }, bat ? 'Đã bật' : 'Đã tắt, bạn sẽ không nhận loại này')) c.checked = !bat; });
    on(el, 'change', '[data-tieng]', c => { App.BM.nhoM('tieng', c.checked ? '1' : '0'); if (c.checked) App.BM.ting('', true); });
    on(el, 'change', '[data-ra-may]', async c => { const bat = c.checked; if (!await App.lam(null, async () => { await (bat ? App.BM.bat() : App.BM.tat()); return true; }, bat ? 'Đã bật trên máy này' : 'Đã tắt trên máy này')) c.checked = !bat; });
    on(el, 'click', '[data-thu]', b => App.lam(b, async () => { App.BM.ting('', true); if (!App.BM.day()) return App.BM.the({ khoa: 'thu', noi: 'Thông báo', tieu: 'Tin mới sẽ hiện như thế này', nd: 'Bật Hiện lên màn hình để thấy cả khi đã đóng CRM.', lau: 8 }); await api.post('/tt/api/tb/may/thu', {}); App.toast('5 giây nữa có tin thử. Khóa màn hình hoặc sang cửa sổ khác để xem', 'ok', { lau: 5000 }); }));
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
