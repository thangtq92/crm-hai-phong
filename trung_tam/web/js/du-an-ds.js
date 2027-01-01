'use strict';
/* Màn Dự án, phần danh sách: ô đếm bấm để lọc, tìm, xem dạng thẻ hoặc bảng, tắt bật. du-an.js gọi App.DaDs(el, q, logo).
   Việc cần xử lý lấy từ lần gom số gần nhất (api.du-an/ds: viec, dich_vu, luc), bấm vào là mở đúng danh sách trong dự án. */
App.DaDs = (() => {
  const D = '/tt/api/du-an/', Dv = App.DaDv, KHOA_XEM = 'du-an-xem';
  const TT = { chay: ['tot', 'Đang chạy'], dang_mo: ['chu-y', 'Đang mở'], loi: ['xau', 'Gặp lỗi'], tat: ['', 'Đã tắt'], thieu: ['xau', 'Thiếu tệp'] };
  const NHANH = [['khach', 'Khách'], ['don', 'Đơn'], ['bao-cao', 'Báo cáo']];
  /* [khóa, chữ, màu, màn trong dự án] */
  const VIEC = [['qua_han', 'việc quá hạn', 'do', 'viec?muc=qua_han'], ['su_co_mo', 'sự cố đang mở', 'do', 'viec?kind=su_co'], ['chua_giao_ai', 'khách chưa giao ai', 'vang', 'khach?owner=0']];
  const VIEC_DV = [['tre', 'hạng mục trễ hạn', 'do', 'ke-hoach?tt=tre'], ['cho_hp', 'chờ Hải Phong duyệt', 'vang', 'cho-duyet'], ['chua_giao', 'chưa giao người làm', 'vang', 'ke-hoach?tt=mo&lam=chua']];
  const LOC = { chay: d => d.trang_thai === 'chay', can: d => can(d), tat: d => !['chay', 'dang_mo'].includes(d.trang_thai) };
  const dv = d => d.loai === 'dich_vu', hong = d => ['loi', 'thieu'].includes(d.trang_thai), mo = d => d.trang_thai === 'chay' && d.vao;
  const cacViec = d => d.trang_thai === 'tat' ? [] : (dv(d) ? VIEC_DV : VIEC).map(([k, chu, mau, man]) => ({ so: (dv(d) ? d.dich_vu : d.viec)?.[k] || 0, chu, mau, man })).filter(v => v.so);
  const can = d => hong(d) || cacViec(d).length > 0;
  const biet = d => dv(d) ? !!d.dich_vu?.tong : Object.keys(d.viec || {}).length > 0;
  const khongDau = s => String(s).normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase();
  let ds = [], tn = [], san = [];
  /* Tính năng có sẵn mã mà chưa bật (api_da_tinh_nang.py). Bật rồi thì thành lối vào nhanh trên thẻ */
  const tnCua = (d, co) => tn.filter(t => t.ma_da === d.ma && t.co === co);
  const tnMoi = d => d.trang_thai === 'chay' ? tnCua(d, false).map(t => html`<p class="nhac da-tn">${icon('them')}<span>Có màn <b>${t.ten}</b>, chưa bật.</span><button type="button" class="nut be" data-tn="${d.ma}:${t.ma}">Xem và bật</button></p>`) : '';
  const tnBat = t => App.modal({ tieuDe: `Bật màn ${t.ten} cho ${t.ten_da}`, nut: 'Bật', huongDan: 'du-an', than: html`<p>${t.mo_ta}</p><p><b>Ai thấy:</b> ${t.ai_thay}</p>
      <details open><summary>Thêm ${t.vai.length} vai trò, chưa gán cho ai</summary><ul>${t.vai.map(v => html`<li><b>${v.ten}</b>: ${v.mo_ta}. Quyền: ${v.quyen.join(', ')}.</li>`)}</ul></details><details><summary>Thêm ${t.quyen.length} quyền</summary><ul>${t.quyen.map(([a, b]) => html`<li><b>${a}</b>: ${b}.</li>`)}</ul></details>
      <p class="mo">${t.ten_da} ngắt vài giây để mở lại, các dự án khác vẫn chạy. Không mở được thì CRM tự trả thiết lập cũ.</p>${o('Mật khẩu của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true })}`,
    luu: async f => { await api._goi(D + 'tinh-nang', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ ma_da: t.ma_da, ma: t.ma, phien: t.phien, mat_khau: f.mat_khau }), signal: AbortSignal.timeout(150000) }); App.toast(`Đã bật màn ${t.ten}. Vào ${t.ten_da} để dùng`); App.lamMoi(); } });

  const viec = d => { const v = cacViec(d), luc = d.luc ? `Số lúc ${fmt.gio(d.luc)}` : '';
    if (d.loi && d.trang_thai === 'loi') return html`<p class="nhac do">${icon('canh')}<span>${d.loi}</span></p>`;
    if (v.length) return html`<div class="da-viec" title="${luc}">${v.map(x => { const nd = html`<b class="so">${fmt.so(x.so)}</b> ${x.chu}`; return mo(d) ? html`<a class="${x.mau}" href="/${d.ma}/#${x.man}">${nd}</a>` : html`<span class="${x.mau}">${nd}</span>`; })}</div>`;
    return d.trang_thai === 'chay' ? html`<div class="da-viec" title="${luc}">${biet(d) ? html`<span class="tot">${icon('xong')}Không có việc tồn</span>` : html`<span>Chưa có số việc</span>`}</div>` : ''; };
  const pt = d => d.dich_vu?.tong ? Math.round(d.dich_vu.xong / d.dich_vu.tong * 100) : 0;
  const so = d => dv(d) ? html`<b class="so">${Dv.xong(d)}</b> hạng mục xong` : html`<b class="so" data-chay="khach-${d.ma}">${d.khach == null ? '–' : fmt.so(d.khach)}</b> khách`;
  const nguoi = d => html`<a href="#nhan-su" title="Mở màn Tài khoản để xem ai vào được dự án nào"><b class="so">${fmt.so(d.nguoi || 0)}</b> người</a>`;
  const nutVao = d => mo(d) ? html`<a class="nut chinh" href="/${d.ma}/">Vào${icon('phai')}</a>` : d.trang_thai === 'chay' ? html`<a class="nut" href="#nhan-su?id=${App.me.id}" title="Bạn chưa có hồ sơ trong dự án này">Cho tôi vào</a>` : !d.bat ? html`<button type="button" class="nut chinh" data-bat="${d.ma}">Bật lại</button>` : '';
  const nutTL = d => d.trang_thai !== 'thieu' ? html`<a class="nut-icon" data-tl href="#du-an?xem=sua&ma=${d.ma}" title="Thiết lập" aria-label="Thiết lập ${d.ten}">${icon('caidat')}</a>` : '';
  const nutThem = d => html`<button type="button" class="nut-icon" data-them="${d.ma}" aria-label="Thao tác khác với ${d.ten}">${icon('ba_cham')}</button>`;
  const nhan = d => { const [mau, chu] = TT[d.trang_thai] || TT.tat; return html`<span class="tt ${mau}">${chu}</span>`; };

  const the = (d, logo) => html`<article class="khoi da-the ${(TT[d.trang_thai] || TT.tat)[0] || 'tat'}"><div class="da-the-dau">${logo(d)}<div><h2 title="${d.ten}">${d.ten}</h2>${nhan(d)}</div>${nutThem(d)}</div>
    <p class="mo da-mota" title="${d.mo_ta}">${d.mo_ta || 'Chưa có mô tả'}</p>
    <div class="da-dem"><p>${so(d)}</p><p>${nguoi(d)}</p></div>${dv(d) && d.dich_vu?.tong ? html`<span class="da-tien" role="img" aria-label="Xong ${pt(d)}%"><i style="width:${pt(d)}%"></i></span>` : ''}
    ${viec(d)}${tnMoi(d)}
    <div class="nhom-nut">${nutVao(d)}${mo(d) ? html`<nav aria-label="Mở nhanh ${d.ten}">${(dv(d) ? Dv.NHANH : NHANH).map(([m, t]) => html`<a href="/${d.ma}/#${m}">${t}</a>`)}${tnCua(d, true).map(t => html`<a href="/${d.ma}/#${t.ma}">${t.ten}</a>`)}</nav>` : ''}${nutTL(d)}</div></article>`;
  const bang = (cac, logo) => html`<table><thead><tr><th>Dự án</th><th>Tình trạng</th><th>Quy mô</th><th>Người</th><th>Cần xử lý</th><th><span class="an-chu">Thao tác</span></th></tr></thead><tbody>${cac.map(d => html`<tr class="${d.bat ? '' : 'da-mo'}"><td><div class="da-hang">${logo(d)}<div><b>${d.ten}</b><small class="cat" title="${d.mo_ta}">${d.mo_ta || (dv(d) ? 'Dịch vụ' : 'Bán lẻ')}</small></div></div></td><td>${nhan(d)}</td><td class="da-quy">${so(d)}</td><td class="da-quy">${nguoi(d)}</td><td>${viec(d)}${tnMoi(d)}</td><td><div class="da-nut">${nutVao(d)}${nutThem(d)}</div></td></tr>`)}</tbody></table>`;

  /* Dự án đội đã soạn đủ ô, còn chờ người bấm tạo */
  const tnSan = () => san.map(s => html`<p class="nhac da-tn">${icon('them')}<span>Đã soạn sẵn dự án <b>${s.ten}</b>: ${s.giai_doan.length} giai đoạn, ${s.hang_muc.length} hạng mục.</span><button type="button" class="nut be" data-san="${s.ma}">Xem và tạo</button></p>`);
  const tnTao = s => App.modal({ tieuDe: `Tạo dự án ${s.ten}`, nut: 'Tạo dự án', huongDan: 'du-an', than: html`<p>${s.mo_ta}. Loại <b>Dịch vụ</b>, đường dẫn <b>${location.host}/${s.ma}/</b>. Hai mục này tạo xong không đổi được, phần còn lại sửa lúc nào cũng được.</p>
      ${s.giai_doan.map((g, i) => html`<h3>${g.ten}</h3><ul>${s.hang_muc.filter(h => h.gd === i).map(h => html`<li>${h.ten} <small class="mo">${h.nhom}</small></li>`)}</ul>`)}<p class="mo">Bạn là quản lý. Hạn làm và người làm thêm sau trong dự án. Mất khoảng 10 giây.</p>`,
    luu: async () => { await api._goi(D + 'tao', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ ...s, nguoi: [], quan_ly: App.me.id, kem_toi: true }), signal: AbortSignal.timeout(150000) }); App.toast(`Đã tạo ${s.ten}`); App.lamMoi(); } });

  async function batTat(nut, ma, bat) {
    const ten = ds.find(d => d.ma === ma).ten;
    if (!bat && !await App.hoi(`Tắt ${ten}?`, { nut: 'Tắt dự án', nguy: true, giaiThich: 'Nhân viên không vào được cho tới khi bật lại. Dữ liệu vẫn giữ nguyên.' })) return;
    /* Mở dự án có thể mất hơn 15 giây nên tự đặt hạn chờ */
    await App.lam(nut, () => api._goi(D + 'bat', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CRM': '1' }, body: JSON.stringify({ ma, bat }), signal: AbortSignal.timeout(150000) }), bat ? `Đã mở ${ten}` : `Đã tắt ${ten}`);
    App.lamMoi();
  }

  /* Lọc ngay trên máy vì máy chủ đã trả đủ danh sách. Bộ lọc nằm trên đường dẫn nên tải lại trang vẫn giữ */
  return async (el, q, logo) => {
    const [r, tn_] = await Promise.all([api.get(D + 'ds'), api.get(D + 'tinh-nang').catch(() => ({ ds: [] }))]), goi = r.goi; ds = r.ds; tn = tn_.ds; san = tn_.san || [];
    if (goi && !ds.length) { await App.DaNhanh.ve(el); return ds; }
    const het = goi && goi.du_an >= goi.so_du_an, S = { nhom: LOC[q.nhom] ? q.nhom : '', tim: q.tim || '', loai: q.loai || '' }, hang = d => hong(d) ? 0 : d.trang_thai === 'tat' ? 2 : 1;
    const sap = [...ds].sort((a, b) => hang(a) - hang(b)), nhieuLoai = new Set(ds.map(d => d.loai)).size > 1, tatCa = ds.reduce((a, d) => a + (d.khach || 0), 0);
    const dangBang = () => !dienThoai() && nho.lay(KHOA_XEM) === 'bang', dem = k => ds.filter(LOC[k]).length;
    ve(el, html`<div class="dau da-ds"><div><h1>Dự án</h1><p>${ds.length ? `${dem('chay')} trong ${ds.length} dự án đang chạy, ${fmt.so(tatCa)} khách mua hàng` : ''}</p></div>
      ${goi ? html`<button type="button" class="nut chinh" data-nhanh ${het ? 'disabled' : ''}>${icon('them')}Tạo dự án</button>` : html`<a class="nut chinh" href="#du-an?xem=tao">${icon('them')}Tạo dự án</a>`}</div>${goi ? App.DaNhanh.goi(goi) : ''}${tnSan()}
      ${ds.length ? html`${ds.length > 1 ? html`<div data-nhom-da></div>
        <div class="loc da-loc"><input type="search" name="tim" value="${S.tim}" maxlength="60" placeholder="Tìm dự án" aria-label="Tìm dự án" autocomplete="off">${nhieuLoai ? chon('loai', [['ban_le', 'Bán lẻ'], ['dich_vu', 'Dịch vụ']], S.loai, { rong: 'Tất cả loại', nhan: 'Loại dự án' }) : ''}
          <div class="tab da-kx" role="group" aria-label="Kiểu xem">${[['the', 'Thẻ'], ['bang', 'Bảng']].map(([k, t]) => html`<button type="button" data-kx="${k}" aria-pressed="${String((k === 'bang') === dangBang())}">${t}</button>`)}</div></div>` : ''}<div data-ds></div>`
        : html`<div class="khoi">${trong('Chưa có dự án nào', 'Tạo dự án đầu tiên, mất khoảng 3 phút.', html`<a class="nut chinh" href="#du-an?xem=tao">${icon('them')}Tạo dự án</a>`)}</div>`}`);
    let doi;
    const locLai = lanDau => {
      const tim = khongDau(S.tim.trim()), cac = sap.filter(d => (!S.nhom || LOC[S.nhom](d)) && (!S.loai || d.loai === S.loai) && (!tim || khongDau(`${d.ten} ${d.ma} ${d.mo_ta}`).includes(tim))), host = $('[data-ds]', el), o = $('[data-nhom-da]', el);
      if (o) ve(o, Tam.nhom({ thuoc: 'data-loc-da', dang: S.nhom, nhan: 'Lọc theo tình trạng', ds: [{ khoa: '', ten: 'Tất cả', so: ds.length, icon: 'hop', mau: 'xanh' }, { khoa: 'chay', ten: 'Đang chạy', so: dem('chay'), icon: 'xong', mau: 'la' },
        { khoa: 'can', ten: 'Cần xử lý', so: dem('can'), icon: 'canh', mau: 'do' }, { khoa: 'tat', ten: 'Tắt, gặp lỗi', so: dem('tat'), icon: 'khoa', mau: 'xam' }] }));
      const ve1 = p => !p.length ? html`<div class="khoi">${trong('Không có dự án nào khớp', '', html`<button type="button" class="nut" data-bo-loc>Xem tất cả</button>`)}</div>` : dangBang() ? html`<div class="bang da-bang">${bang(p, logo)}</div>` : html`<div class="da-luoi">${p.map(d => the(d, logo))}</div>`;
      if (doi) doi(cac); else if (host) doi = App.chiaTrang(host, cac, ve1, 20);
      if (lanDau) return; /* chưa ai bấm gì; người dùng có thể đã sang màn khác trong lúc chờ số, sửa đường dẫn là lệch màn */
      const u = new URLSearchParams(Object.entries(S).filter(([, v]) => v)).toString(); history.replaceState(history.state, '', '#du-an' + (u && '?' + u));
    };
    if (ds.length) locLai(true);
    const oTim = $('[name=tim]', el); if (oTim) oTim.oninput = tre(() => { if (!oTim.isConnected) return; S.tim = oTim.value; locLai(); }, 120);
    const oLoai = $('[name=loai]', el); if (oLoai) oLoai.onchange = () => { S.loai = oLoai.value; locLai(); };
    el.onclick = e => {
      const g = s => e.target.closest(s), nh = g('[data-nhanh]'), b = g('[data-bat]'), t = g('[data-them]'), l = g('[data-loc-da]'), kx = g('[data-kx]');
      if (nh) return App.lam(nh, () => App.DaNhanh.hop());
      if (l) { S.nhom = S.nhom === l.dataset.locDa ? '' : l.dataset.locDa; return locLai(); }
      if (g('[data-bo-loc]')) { Object.assign(S, { nhom: '', tim: '', loai: '' }); if (oTim) oTim.value = ''; if (oLoai) oLoai.value = ''; return locLai(); }
      if (kx) { nho.dat(KHOA_XEM, kx.dataset.kx); $$('[data-kx]', el).forEach(x => x.setAttribute('aria-pressed', String(x === kx))); return locLai(); }
      const sn = g('[data-san]'); if (sn) return tnTao(san.find(s => s.ma === sn.dataset.san));
      const n = g('[data-tn]'); if (n) return tnBat(tn.find(t => `${t.ma_da}:${t.ma}` === n.dataset.tn));
      if (b) batTat(b, b.dataset.bat, true);
      if (t) {
        const d = ds.find(x => x.ma === t.dataset.them);
        App.menu(t, [d.trang_thai !== 'thieu' && { ten: 'Thiết lập', icon: 'caidat', lam: () => App.diToi('du-an', { xem: 'sua', ma: d.ma }) }, d.bat ? { ten: 'Tắt dự án', icon: 'khoa', do: true, lam: () => batTat(t, d.ma, false) } : { ten: 'Bật dự án', icon: 'lap', lam: () => batTat(t, d.ma, true) },
          d.bat && d.trang_thai !== 'thieu' && { ten: 'Mở lại', icon: 'lap', lam: () => batTat(t, d.ma, true) }]);
      }
    };
    return ds;
  };
})();
