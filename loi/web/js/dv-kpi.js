'use strict';
/* Chỉ số theo tuần, tháng, quý, năm. Số nhập một lần mỗi tuần ở kỳ Tháng hoặc Tuần, các kỳ khác tự cộng (dv_ky.py). Kỳ Tháng là mặc định: đặt chỉ số, mục tiêu tháng.
   Mở thẳng: #kpi?ky=quy&moc=2026-Q4&chon=<tên chỉ số> */
(() => {
  const CACH = { cong: 'Cộng các tuần', cuoi: 'Lấy số tuần mới nhất', tb: 'Trung bình các tuần', bai_hen: 'CRM đếm bài đăng đúng hẹn', bai_dang: 'CRM đếm bài đã đăng' };
  const thangChu = t => `Tháng ${+t.slice(5)}/${t.slice(0, 4)}`, lech = (t, n) => { const [y, m] = t.split('-').map(Number), x = new Date(y, m - 1 + n, 1); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}`; };
  const dang = k => v => v == null ? '–' : k.don_vi === 'đồng' ? fmt.tien(v) : v.toLocaleString('vi-VN', { maximumFractionDigits: 1 });
  /* Sáu cột nhỏ, cột cuối là tháng đang xem; tháng không có số thì để gạch mờ */
  const cot6 = x => { const s = x.xu_huong || [], max = Math.max(...s.filter(v => v != null), 0) || 1; return html`<span class="mk-cot6" aria-hidden="true">${s.map(v => html`<i class="${v == null ? 'rong' : ''}" style="height:${v == null ? 2 : Math.max(3, Math.round(v / max * 28))}px"></i>`)}</span>`; };
  const KY = [['tuan', 'Tuần'], ['thang', 'Tháng'], ['quy', 'Quý'], ['nam', 'Năm']], tenKy = k => KY.find(x => x[0] === k)[1].toLowerCase();
  const LOAI = { cam_ket: ['Cam kết hợp đồng', 'Cam kết', 'điều đã ký với khách'], muc_tieu: ['Mục tiêu tăng trưởng', 'Mục tiêu', 'đích đội tự đặt'], theo_doi: ['Chỉ theo dõi', 'Theo dõi', 'không chấm đạt hay chậm'] };
  const TU = { suy: 'suy từ mục tiêu tháng, theo số ngày', thang: 'bằng mục tiêu tháng', cong: 'cộng từ mục tiêu từng tháng', dat: '' };
  const coLoai = k => k.loai === 'muc_tieu' ? '' : html`<em class="mk-co ky-${k.loai}">${LOAI[k.loai][1]}</em>`;
  /* Kỳ chứa một ngày, để đổi Tháng sang Quý vẫn đứng ở cùng thời gian */
  const kyCua = (loai, ngay) => { const [y, m, d] = ngay.split('-').map(Number); return { tuan: `${ngay.slice(0, 7)}-T${Math.min(5, Math.ceil(d / 7))}`, thang: ngay.slice(0, 7), quy: `${y}-Q${Math.ceil(m / 3)}`, nam: String(y) }[loai]; };
  /* Thanh trên cùng: chọn kỳ và lùi, tiến, một hàng cả trên điện thoại */
  const thanhKy = (ky, ten, ngan, ghi = '') => html`<div class="tab" role="group" aria-label="Xem theo">${KY.map(([k, t]) => html`<button type="button" data-ky="${k}" aria-pressed="${String(k === ky)}">${t}</button>`)}</div>
    <div class="ky-moc"><button type="button" class="nut-icon" data-lui="-1" aria-label="${KY.find(x => x[0] === ky)[1]} trước">${icon('trai')}</button><b><span>${ten}</span><span>${ngan}</span></b><button type="button" class="nut-icon" data-lui="1" aria-label="${KY.find(x => x[0] === ky)[1]} sau">${icon('phai')}</button></div>${ghi ? html`<small class="mo">${ghi}</small>` : ''}`;

  /* Chi tiết nằm dưới bảng (điện thoại, màn hẹp) thì cuộn tới, nằm cạnh bảng thì đứng yên */
  const toiCT = el => { const c = $('[data-ct]', el); if (c.getBoundingClientRect().top > innerHeight * .6) c.scrollIntoView({ behavior: 'smooth', block: 'start' }); };

  /* ---------- Phần chung của ngăn chi tiết ---------- */
  const chamLien = (k, ky) => k.do_lien > 1 ? html`<div class="nhac do">${icon('canh')}<span>Chậm hai ${tenKy(ky)} liền</span>${k.vd ? html`<button type="button" class="nut mk-nho" data-xem-vd="${k.vd}">Xem vấn đề</button>` : App.co('ghi') && App.co('rui-ro') ? html`<button type="button" class="nut mk-nho" data-ghi-vd>Ghi thành vấn đề</button>` : ''}</div>` : '';
  const toiNay = k => k.can && k.can < 100 && k.muc_do !== 'xam' && k.dat < 100 && k.dat !== k.can ? html`<small class="mo">Đạt ${k.dat}%, tới nay phải đạt ${k.can}%</small>` : '';
  const thieuChu = t => html`<em class="dv-chua">${t}</em>`;
  const hoSo = (k, sua) => { const h = k.ho_so || {}; return html`<div class="ky-hs"><h4>Hồ sơ chỉ số${sua ? html`<button type="button" class="nut mk-nho" data-ho-so>${k.ho_so ? 'Sửa' : 'Lập hồ sơ'}</button>` : ''}</h4><dl>
      <div><dt>Loại</dt><dd>${LOAI[k.loai][0]}</dd></div><div><dt>Cách tính</dt><dd>${h.cong_thuc || thieuChu('Chưa ghi')}</dd></div>
      <div><dt>Lấy số từ</dt><dd>${h.nguon || (k.tu_dem ? 'CRM tự đếm bài đã đăng' : thieuChu('Chưa ghi'))}</dd></div><div><dt>Bên giữ số</dt><dd>${h.ben === 'khach' ? 'Phía khách' : 'Bên mình'}${k.nhap_id && !k.tu_dem ? `, ${App.tenNV(k.nhap_id)} nhập` : k.tu_dem ? '' : html`, ${thieuChu('chưa có người nhập')}`}</dd></div>
      ${k.loai === 'cam_ket' && 'dk' in h ? html`<div><dt>Điều khoản</dt><dd>${h.dk ? html`${h.dk}${h.dk_con ? '' : html` ${thieuChu('(không còn hiệu lực)')}`}` : thieuChu('Chưa gắn')}</dd></div>` : ''}${'chia' in h ? html`<div><dt>Khách xem</dt><dd>${h.chia ? 'Đang chia' : 'Không, chỉ nội bộ'}</dd></div>` : ''}
      ${k.doi_muc ? html`<div><dt>${k.doi_muc.viec}</dt><dd>${k.doi_muc.nd}<small class="mo">${fmt.ngay(k.doi_muc.luc.slice(0, 10))}${k.doi_muc.lan > 1 ? `, đã đổi ${k.doi_muc.lan} lần` : ''}</small></dd></div>` : ''}</dl></div>`; };
  const ganChung = (el, dang, tenK, sau) => {
    on(el, 'click', '[data-xem-vd]', b => App.diToi('rui-ro', { mo: b.dataset.xemVd }));
    on(el, 'click', '[data-ghi-vd]', () => ghiVanDe(dang(), tenK(), sau));
    on(el, 'click', '[data-ho-so]', () => suaHoSo(dang(), sau));
  };

  App.page('kpi', {
    ten: 'Chỉ số', icon: 'bieudo',
    async render(el, q) {
      if (KY.some(x => x[0] === q.ky && x[0] !== 'thang')) return veKy(el, q);
      if (/^\d{4}-\d\d$/.test(q.moc || '')) q.thang = q.moc;
      let thang = /^\d{4}-\d\d$/.test(q.thang || '') ? q.thang : homNay().slice(0, 7), d, chonId = 0, loc = '';
      ve(el, html`<div class="dau"><h1>Chỉ số</h1><div class="nhom-nut" data-nut></div></div><div class="ky-thanh" data-thang></div><div data-o></div><div class="mk-kpi-man" data-noi></div>`);
      const noi = $('[data-noi]', el), tuanChu = t => `${t === 1 ? 1 : (t - 1) * 7 + 1}–${d.ngay_cuoi[t - 1]}`;
      const bieuDo = k => {
        if (!k) return;
        const n = d.so_tuan, qua = Array.from({ length: n }, (_, i) => k.so[i + 1] ?? null); let t = 0; const cong = k.cach === 'cong' || k.tu_dem, that = cong ? qua.map(v => v == null ? null : t += v) : qua;
        const kh = k.muc ? { ten: cong ? 'Phải đạt' : 'Mục tiêu', truoc: true, so: d.ngay_cuoi.map(c => cong ? Math.round(k.muc * c / d.ngay_cuoi.at(-1)) : k.muc) } : null;
        const nhan = d.ngay_cuoi.map((_, i) => tuanChu(i + 1)), loat = [{ ten: cong ? 'Đã đạt, cộng dồn' : 'Kết quả', so: that }, ...(kh ? [kh] : [])];
        const noiVe = $('[data-ve-kpi]', el); if (!noiVe) return;
        ve(noiVe, html`<div class="ky-ve"><div><h4>Trong tháng</h4>${loat.length > 1 ? BD.chuGiai(loat) : ''}<div data-h1></div></div><div><h4>6 tháng gần đây</h4><div data-h2></div></div></div>${BD.bangSo({ nhan, loat, dang: dang(k), dau: 'Ngày trong tháng' })}`);
        BD.duong($('[data-h1]', noiVe), { nhan, loat, dang: dang(k), cao: 170, moTa: `${k.ten} theo tuần` });
        BD.cot($('[data-h2]', noiVe), { nhan: d.thang_ds.map(x => `T${+x.slice(5)}`), loat: [{ ten: k.ten, so: (k.xu_huong || []).map(v => v ?? null) }], dang: dang(k), cao: 170, moTa: `${k.ten} sáu tháng gần đây` });
      };
      const chiTiet = k => k ? html`<section class="tm-the mk-kpi-ct"><h3>${icon('bieudo')}<span>${k.ten}</span>${d.sua ? html`<button type="button" class="nut-icon" data-viec="${k.id}" aria-label="Thao tác với ${k.ten}">${icon('ba_cham')}</button>` : ''}</h3>
        <div class="mk-kpi-so"><div><small>Đã đạt</small><b class="so">${Mk.so(k.thuc, k.don_vi)}</b></div><div><small>${k.nguoc ? 'Không vượt quá' : 'Mục tiêu'}</small><b class="so">${k.muc == null ? html`<span class="mo">Chưa đặt</span>` : Mk.so(k.muc, k.don_vi)}</b></div></div>
        <p class="ky-mucdo">${Mk.muc(k.muc_do, k.chu)}${toiNay(k)}</p>${chamLien(k, 'thang')}${k.thieu.length ? html`<p class="nhac vang">${icon('canh')}<span>Chưa nhập tuần ${k.thieu.map(tuanChu).join(', ')}</span></p>` : ''}
        <div data-ve-kpi></div>${hoSo(k, d.sua)}</section>` : '';
      const veDs = () => {
        const ds = d.ds.filter(k => !loc || k.muc_do === loc), k = d.ds.find(x => x.id === chonId) || ds[0] || d.ds[0];
        ve(noi, d.ds.length ? html`<div class="bang the"><table class="dv-bang mk-kpi-bang"><thead><tr><th>Chỉ số</th><th class="phai-chu">Đã đạt</th><th class="phai-chu">Mục tiêu</th><th>So với mục tiêu</th><th>Đánh giá</th><th>6 tháng</th></tr></thead><tbody>${ds.map(x => html`<tr data-chon="${x.id}" class="${x.id === k?.id ? 'dang' : ''}"><td class="dau-the"><button type="button" class="dv-ten">${x.ten}</button>${coLoai(x)}${x.thieu.length ? html`<small class="qua-han">Thiếu ${x.thieu.length} tuần</small>` : x.tu_dem ? html`<small class="mo">CRM tự đếm</small>` : ''}</td><td class="phai-chu so" data-nhan="Đã đạt">${Mk.so(x.thuc, x.don_vi)}</td><td class="phai-chu so" data-nhan="Mục tiêu">${x.muc == null ? html`<span class="mo">Chưa đặt</span>` : Mk.so(x.muc, x.don_vi)}</td><td data-nhan="So với mục tiêu" class="${x.dat == null ? 'ky-rong' : ''}"><span class="mk-dat">${Mk.thanh(x.dat, x.muc_do === 'xam' ? 'xanh' : x.muc_do, x.can)}<b class="so">${x.dat == null ? '–' : x.dat + '%'}</b></span></td><td data-nhan="Đánh giá" class="${x.muc == null ? 'ky-rong' : ''}">${Mk.muc(x.muc_do, x.chu)}</td><td class="bo-dd">${cot6(x)}</td></tr>`)}</tbody></table>${ds.length ? '' : html`<p class="mo mk-rong">Không có chỉ số nào ở mức này.</p>`}</div><div data-ct>${chiTiet(k)}</div>`
          : html`<div class="mk-ca">${trong(`${thangChu(thang)} chưa có chỉ số nào`, d.sua ? 'Lấy bộ chỉ số có sẵn cho marketing dịch vụ, rồi đặt mục tiêu của dự án.' : 'Người lập kế hoạch đặt chỉ số thì sẽ hiện ở đây.', d.sua ? html`<div class="nhom-nut"><button type="button" class="nut chinh" data-chep="mau">Lấy bộ có sẵn</button>${d.co_truoc ? html`<button type="button" class="nut" data-chep="truoc">Chép tháng trước</button>` : ''}</div>` : '')}</div>`);
        bieuDo(k);
      };
      const tai = async () => {
        d = await App.nap(noi, () => api.get('/api/dv/kpi', { thang })); const dem1 = m => d.ds.filter(k => k.muc_do === m).length;
        ve($('[data-thang]', el), thanhKy('thang', thangChu(thang), `T${+thang.slice(5)}/${thang.slice(0, 4)}`, thang === d.nay.slice(0, 7) ? `Đánh giá tính tới hết tuần đã qua (${d.tuan_xong}/${d.so_tuan} tuần)` : ''));
        if (q.chon) { chonId = d.ds.find(k => k.ten === q.chon)?.id || 0; q.chon = ''; }
        ve($('[data-nut]', el), html`${d.sua ? html`<button type="button" class="nut" data-them aria-label="Thêm chỉ số">${icon('them')}<span>Thêm<span class="ky-pc"> chỉ số</span></span></button>` : ''}${d.nhap.length && thang <= d.nay.slice(0, 7) ? html`<button type="button" class="nut chinh" data-nhap>${icon('sua')}Nhập số tuần</button>` : ''}`);
        veEm($('[data-o]', el), d.ds.length ? Tam.nhom({ thuoc: 'data-muc', dang: loc, nhan: 'Đánh giá', ds: [{ khoa: '', ten: 'Tất cả chỉ số', so: d.ds.length, icon: 'dich', mau: 'xanh' }, { khoa: 'la', ten: 'Đúng tiến độ', so: dem1('la'), icon: 'xong', mau: 'la' }, { khoa: 'cam', ten: 'Hơi chậm', so: dem1('cam'), icon: 'dong_ho', mau: 'cam' }, { khoa: 'do', ten: 'Chậm', so: dem1('do'), icon: 'canh', mau: dem1('do') ? 'do' : 'xam' }, { khoa: 'xam', ten: 'Chưa đánh giá', so: dem1('xam'), icon: 'lich', mau: 'xam' }] }) : '');
        veDs();
      };
      const sau = () => el.isConnected ? tai() : App.lamMoi();  /* lưu xong vẫn đứng ở chỉ số đang xem */
      on(el, 'click', '[data-ky]', b => { if (b.dataset.ky !== 'thang') App.diToi('kpi', { ky: b.dataset.ky, moc: thang === homNay().slice(0, 7) ? (b.dataset.ky === 'tuan' ? '' : kyCua(b.dataset.ky, homNay())) : kyCua(b.dataset.ky, thang + '-01') }); });
      ganChung(el, () => d.ds.find(k => k.id === chonId) || d.ds.filter(k => !loc || k.muc_do === loc)[0] || d.ds[0], () => thangChu(thang), sau);
      on(el, 'click', '[data-lui]', b => { thang = lech(thang, +b.dataset.lui); loc = ''; tai(); });
      on(el, 'click', '[data-muc]', b => { loc = b.dataset.muc; $$('[data-muc]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); veDs(); });
      on(el, 'click', '[data-chon]', r => { chonId = +r.dataset.chon; veDs(); toiCT(el); });
      on(el, 'click', '[data-chep]', b => App.lam(b, async () => { const r = await api.post('/api/dv/kpi/chep', { thang, tu: b.dataset.chep }); App.toast(`Đã thêm ${r.so} chỉ số`); await tai(); }));
      on(el, 'click', '[data-them]', () => sua(null, thang, d, sau));
      on(el, 'click', '[data-nhap]', () => nhap(d, thang, tuanChu, 0, sau));
      on(el, 'click', '[data-viec]', b => { const k = d.ds.find(x => x.id === +b.dataset.viec); App.menu(b, [{ ten: 'Sửa, đặt mục tiêu', icon: 'sua', lam: () => sua(k, thang, d, sau) }, { ten: 'Sửa hồ sơ chỉ số', icon: 'viec', lam: () => suaHoSo(k, sau) }, { ten: 'Bỏ chỉ số', icon: 'xoa', do: true, lam: () => Mk.boMuc(k.ten, '/api/dv/kpi/bo', k.id, 'Chỉ bỏ ở tháng này, tháng khác giữ nguyên.', () => App.lamMoi(), k.updated) }]); });
      await tai();
    },
  });

  /* ---------- Kỳ tuần, quý, năm: chỉ xem và đặt mục tiêu kỳ, số vẫn nhập theo tuần ---------- */
  async function veKy(el, q) {
    const L = { loai: q.ky, ky: q.moc || '', nhom: '', trang: 1, moi_trang: soDong() }; let d, chonTen = q.chon || '';
    ve(el, html`<div class="dau"><h1>Chỉ số</h1><div class="nhom-nut" data-nut></div></div><div class="ky-thanh" data-thanh></div><div data-o></div><div class="mk-kpi-man" data-noi></div>`);
    const noi = $('[data-noi]', el), dangXem = () => d.ds.find(k => k.ten === chonTen) || d.ds[0], ky = L.loai, oChu = x => { const a = (x.tuan - 1) * 7 + 1; return `${a} đến ${Math.min(a + 6, new Date(+x.thang.slice(0, 4), +x.thang.slice(5), 0).getDate())}/${+x.thang.slice(5)}`; };
    const cot = k => { const s = k.xu_huong, max = Math.max(...s.filter(v => v != null), 0) || 1; return html`<span class="mk-cot6" aria-hidden="true">${s.map(v => html`<i class="${v == null ? 'rong' : ''}" style="height:${v == null ? 2 : Math.max(3, Math.round(v / max * 28))}px"></i>`)}</span>`; };
    const mucO = k => k.muc == null ? html`<span class="mo">Chưa đặt</span>` : Mk.so(k.muc, k.don_vi);
    const nhacSo = k => { const ds = [k.thieu.length ? html`<span>Chưa nhập số: ${k.thieu.slice(0, 3).map(oChu).join(', ')}${k.thieu.length > 3 ? ` và ${k.thieu.length - 3} tuần khác` : ''}. Kết quả đang thấp hơn thật.</span>` : '', k.vang.length ? html`<span>Chưa có chỉ số này ở ${k.vang.length > 3 ? `${k.vang.length} tháng` : 'tháng ' + k.vang.map(t => +t.slice(5)).join(', ')}, nên ${tenKy(ky)} này chưa đủ số.</span>` : '',
      k.lech ? html`<span>Cộng mục tiêu các ${ky === 'nam' ? 'quý' : 'tháng'} được ${Mk.so(k.lech.tong, k.don_vi)}${k.lech.chua ? ` (còn ${k.lech.chua} ${ky === 'nam' ? 'quý' : 'tháng'} chưa đặt)` : ''}, ${k.lech.tong < k.lech.muc ? 'thấp hơn' : 'cao hơn'} mục tiêu ${tenKy(ky)}. Sửa lại một trong hai cho khớp.</span>` : ''].filter(Boolean); return ds.length ? html`<div class="nhac vang">${icon('canh')}<div class="ky-nhac">${ds}</div></div>` : ''; };
    const chiTiet = k => html`<section class="tm-the mk-kpi-ct"><h3>${icon('bieudo')}<span>${k.ten}</span>${d.sua ? html`<button type="button" class="nut-icon" data-viec aria-label="Thao tác với ${k.ten}">${icon('ba_cham')}</button>` : ''}</h3>
      <div class="mk-kpi-so"><div><small>Kết quả</small><b class="so">${Mk.so(k.thuc, k.don_vi)}</b></div><div><small>${k.nguoc ? 'Không vượt quá' : 'Mục tiêu'}</small><b class="so">${mucO(k)}</b>${TU[k.muc_tu] ? html`<small>${TU[k.muc_tu]}</small>` : ''}</div></div>
      <p class="ky-mucdo">${Mk.muc(k.muc_do, k.chu)}${toiNay(k)}</p>${chamLien(k, ky)}${nhacSo(k)}
      <div data-ve-ky></div>${hoSo(k, d.sua)}</section>`;
    const bieuDo = k => {
      const h = $('[data-ve-ky]', el), dg = dang(k), gan = `${d.ky_ds.length} ${tenKy(ky)} gần đây`, xu = { nhan: d.ky_ds.map(x => x.ten), loat: [{ ten: k.ten, so: k.xu_huong }], dang: dg, cao: 170, moTa: `${k.ten}, ${gan}` };
      const loat = [{ ten: 'Kết quả', so: k.phan.map(p => p.thuc) }, ...(k.phan.some(p => p.muc) ? [{ ten: k.nguoc ? 'Không vượt quá' : 'Mục tiêu', mau: 'var(--m0)', so: k.phan.map(p => p.muc) }] : [])], con = { nhan: k.phan.map(p => p.ten), loat, dang: dg, cao: 170, moTa: `${k.ten} từng ${ky === 'nam' ? 'quý' : 'tháng'}` };
      ve(h, html`<div class="ky-ve">${k.phan.length ? html`<div><h4>Từng ${ky === 'nam' ? 'quý' : 'tháng'}</h4>${loat.length > 1 ? BD.chuGiai(loat) : ''}<div data-h1></div></div>` : ''}<div><h4>${gan}</h4>${ky === 'tuan' && k.cach !== 'cuoi' && k.cach !== 'tb' ? html`<small class="mo">Tuần cuối tháng chỉ có 1 đến 3 ngày nên cột thấp</small>` : ''}<div data-h2></div></div></div>${BD.bangSo({ ...xu, dau: KY.find(x => x[0] === ky)[1] })}`);
      if (k.phan.length) BD.cot($('[data-h1]', h), con);
      BD.cot($('[data-h2]', h), xu);
    };
    const dong = (x, k) => html`<tr data-chon="${x.ten}" class="${x === k ? 'dang' : ''}"><td class="dau-the"><button type="button" class="dv-ten">${x.ten}</button>${x.do_lien > 1 ? html`<small class="qua-han">Chậm hai ${tenKy(ky)} liền</small>` : x.thieu.length ? html`<small class="dv-tra">Thiếu số ${x.thieu.length} tuần</small>` : x.vang.length ? html`<small class="mo">Mới có ${{ quy: 3, nam: 12 }[ky] - x.vang.length} tháng có chỉ số</small>` : ''}</td>
      <td class="phai-chu so" data-nhan="Kết quả">${Mk.so(x.thuc, x.don_vi)}</td><td class="phai-chu so" data-nhan="Mục tiêu">${mucO(x)}</td><td data-nhan="So với mục tiêu" class="${x.dat == null ? 'ky-rong' : ''}"><span class="mk-dat">${Mk.thanh(x.dat, x.muc_do === 'xam' ? 'xanh' : x.muc_do, x.can)}<b class="so">${x.dat == null ? '–' : x.dat + '%'}</b></span></td><td data-nhan="Đánh giá" class="${x.muc == null ? 'ky-rong' : ''}">${Mk.muc(x.muc_do, x.chu)}</td><td class="bo-dd">${cot(x)}</td></tr>`;
    const veDs = () => {
      const k = dangXem();
      ve(noi, k ? html`<div class="bang the">${phanTrang(d)}<table class="dv-bang mk-kpi-bang ky-bang"><thead><tr><th>Chỉ số</th><th class="phai-chu">Kết quả</th><th class="phai-chu">Mục tiêu</th><th>So với mục tiêu</th><th>Đánh giá</th><th>${d.ky_ds.length} ${tenKy(ky)}</th></tr></thead>
        <tbody>${Object.entries(LOAI).map(([l, [ten, , y]]) => { const ds = d.ds.filter(x => x.loai === l); return ds.length ? html`<tr class="ky-nhom"><td colspan="6"><b>${ten}</b> <small>${y}</small></td></tr>${ds.map(x => dong(x, k))}` : ''; })}</tbody></table></div><div data-ct>${chiTiet(k)}</div>`
        : html`<div class="mk-ca">${L.nhom ? trong('Không có chỉ số nào ở nhóm này', '') : trong(`${d.ten} chưa có chỉ số nào`, 'Chỉ số và mục tiêu đặt theo từng tháng, các kỳ khác tự cộng lại.', html`<button type="button" class="nut chinh" data-ky="thang">Mở kỳ Tháng</button>`)}</div>`);
      if (k) bieuDo(k);
    };
    const tai = async () => {
      d = await App.nap(noi, () => api.get('/api/dv/ky', L)); L.ky = d.ky; L.trang = d.trang;
      const s = d.so, lien = Object.values(s).reduce((t, x) => t + x.lien, 0), cham = l => s[l].tong - s[l].xam, o1 = (l, ic) => ({ khoa: l, ten: LOAI[l][0], so: cham(l) ? `${s[l].la}/${cham(l)}` : s[l].tong, icon: ic, mau: s[l].do ? 'do' : s[l].cam ? 'cam' : cham(l) ? 'la' : 'xam', phu: !s[l].tong ? 'chưa có' : cham(l) ? `đúng tiến độ${s[l].xam ? `, ${s[l].xam} chưa chấm` : ''}` : 'chưa đánh giá' });
      const ngan = ky === 'quy' ? `Q${d.ky.slice(-1)}/${d.ky.slice(0, 4)}` : d.ky_ds.at(-1).ten;
      ve($('[data-thanh]', el), thanhKy(ky, d.ten, ngan, d.ngay_qua && d.ngay_qua < d.so_ngay ? `Đã qua ${d.ngay_qua}/${d.so_ngay} ngày` : d.ngay_qua ? '' : 'Chưa tới kỳ này'));
      ve($('[data-nut]', el), ky === 'tuan' && d.nhap && d.tu <= d.nay ? html`<button type="button" class="nut chinh" data-nhap>${icon('sua')}Nhập số tuần</button>` : '');
      veEm($('[data-o]', el), Object.values(s).some(x => x.tong) ? Tam.nhom({ thuoc: 'data-nhom', dang: L.nhom, nhan: 'Loại chỉ số', ds: [o1('cam_ket', 'dich'), o1('muc_tieu', 'bieudo'), { khoa: 'theo_doi', ten: LOAI.theo_doi[0], so: s.theo_doi.tong, icon: 'tim', mau: 'xam', phu: 'không chấm' }, { khoa: 'lien', ten: `Chậm hai ${tenKy(ky)} liền`, so: lien, icon: 'canh', mau: lien ? 'do' : 'xam', phu: lien ? 'cần ghi thành vấn đề' : 'không có' }] }) : '');
      veDs();
    };
    const dat = x => { Object.assign(L, { trang: 1 }, x); return tai(); }, doi = moc => { L.ky = moc; history.replaceState(history.state, '', `#kpi?ky=${ky}&moc=${moc}`); return dat({}); };
    const sau = ten => { if (typeof ten === 'string') chonTen = ten; return el.isConnected ? tai() : App.lamMoi(); };
    on(el, 'click', '[data-ky]', b => { const l = b.dataset.ky; if (l !== ky) App.diToi('kpi', { ky: l, moc: d.tu <= d.nay && d.nay <= d.den && l === 'tuan' ? '' : kyCua(l, d.nay < d.tu ? d.tu : d.nay < d.den ? d.nay : d.den) }); });
    on(el, 'click', '[data-lui]', b => doi(+b.dataset.lui < 0 ? d.truoc : d.sau));
    on(el, 'click', '[data-nhom]', b => dat({ nhom: L.nhom === b.dataset.nhom ? '' : b.dataset.nhom }));
    on(el, 'click', '[data-chon]', r => { chonTen = r.dataset.chon; veDs(); toiCT(el); });
    on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); }); on(el, 'change', '.phan-trang [name=moi]', s => dat({ moi_trang: +s.value }));
    on(el, 'click', '[data-nhap]', b => App.lam(b, async () => { const th = d.ky.slice(0, 7), t = await api.get('/api/dv/kpi', { thang: th }); nhap(t, th, i => `${(i - 1) * 7 + 1}–${t.ngay_cuoi[i - 1]}`, +d.ky.slice(-1), sau); }));
    on(el, 'click', '[data-viec]', b => { const k = dangXem(); App.menu(b, [ky !== 'tuan' && { ten: `Đặt mục tiêu ${tenKy(ky)}`, icon: 'dich', lam: () => datMuc(k, d, sau) }, { ten: 'Sửa hồ sơ chỉ số', icon: 'sua', lam: () => suaHoSo(k, sau) }, { ten: 'Đổi tên ở mọi tháng', icon: 'lap', lam: () => doiTen(k, sau) }]); });
    ganChung(el, dangXem, () => d.ten, sau);
    await tai();
  }

  function datMuc(k, d, sau) {
    const con = k.phan.map(p => p.muc), du = con.length && con.every(Boolean) && k.cach !== 'cuoi' && k.cach !== 'tb', t = con.reduce((a, b) => a + (b || 0), 0);
    App.modal({ tieuDe: `Mục tiêu ${d.ten.toLowerCase()}`, rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot">${o(`${k.ten}${k.don_vi ? `, ${k.don_vi}` : ''}`, html`<input name="muc" inputmode="decimal" maxlength="16" autocomplete="off" value="${k.muc_tu === 'dat' ? k.muc.toLocaleString('vi-VN') : ''}">`, { goi: `${du ? `Cộng mục tiêu từng ${d.loai === 'nam' ? 'quý' : 'tháng'} được ${fmt.so(t)}. ` : ''}Để trống thì ${du ? 'dùng số cộng đó' : 'coi như chưa đặt'}.` })}</div>`,
      luu: async f => { await Dv.khiLech(api.post('/api/dv/ky/muc', { ten: k.ten, ky: d.ky, muc: f.muc, cu: k.muc_tu === 'dat' ? k.muc : null }), sau); App.toast('Đã lưu mục tiêu'); await sau(); } });
  }

  async function suaHoSo(k, sau) {
    const h = k.ho_so || { loai: 'muc_tieu', ben: 'hp', updated: '' }, coDk = App.co('hop-dong'), dk = coDk ? (await api.get('/api/dv/ky/dk').catch(() => ({ ds: [] }))).ds : [], ma = Dv.maMoi();
    const ds = h.dk_id && !dk.some(x => x.id === h.dk_id) ? [{ id: h.dk_id, ten: `${h.dk} (không còn hiệu lực)` }, ...dk] : dk;
    App.modal({ tieuDe: 'Hồ sơ chỉ số', nut: 'Lưu', than: html`<div class="luoi"><p class="ca mo">${k.ten}. Dùng chung cho mọi tháng.</p>${o('Loại', chon('loai', Object.entries(LOAI).map(([v, [t]]) => [v, t]), h.loai), { goi: 'Cam kết là điều đã ký. Mục tiêu là đích tự đặt' })}${o('Bên giữ số', chon('ben', [['hp', 'Bên mình'], ['khach', 'Phía khách']], h.ben))}
      ${coDk ? html`<div class="ca" data-o-dk>${o('Điều khoản trong hợp đồng', chon('dk_id', ds.map(x => [x.id, x.hd ? `${x.ten} (${x.hd})` : x.ten]), h.dk_id || '', { rong: 'Chưa gắn' }), { goi: dk.length ? '' : 'Chưa có hợp đồng nào đang hiệu lực có điều khoản để gắn' })}</div>` : ''}
      ${o('Cách tính', html`<textarea name="cong_thuc" rows="2" maxlength="500" placeholder="Đếm cái gì, bỏ cái gì">${h.cong_thuc || ''}</textarea>`, { ca: true })}${o('Lấy số từ đâu', html`<input name="nguon" maxlength="300" autocomplete="off" value="${h.nguon || ''}" placeholder="Tên công cụ, báo cáo hoặc người gửi số">`, { ca: true })}
      ${App.co('dt_moi') && 'chia' in (k.ho_so || { chia: 0 }) ? html`<label class="kiem ca"><input type="checkbox" name="chia" ${h.chia ? 'checked' : ''}><span>Cho khách xem chỉ số này ở cổng đối tác</span></label>` : ''}</div>`,
      mo: m => { const an = () => { const x = $('[data-o-dk]', m); if (x) x.hidden = $('[name=loai]', m).value !== 'cam_ket'; }; an(); on(m, 'change', '[name=loai]', an); },
      luu: async f => { await Dv.khiLech(api.post('/api/dv/ky/ho-so', { ...f, ten: k.ten, updated: h.updated, ma_gui: ma }), sau); App.toast('Đã lưu hồ sơ'); await sau(); } });
  }

  /* Đổi tên thì đổi ở mọi tháng, để xu hướng không đứt. Người dùng thôi thì ném lỗi, hộp vẫn mở */
  async function hoiTen(cu, moi) {
    const x = await api.get('/api/dv/ky/ten', { ten: cu, moi }), thangSo = t => `${+t.slice(5)}/${t.slice(0, 4)}`;
    if (x.trung.length) throw new Error(`Tháng ${thangSo(x.trung.at(-1))} đã có sẵn "${moi}". Chọn tên khác`);
    const dong = x.gop.length ? await App.hoi(`Gộp vào "${moi}"?`, { nut: 'Gộp hai chỉ số', giaiThich: `"${moi}" đang có ở ${x.gop.length} tháng khác. Gộp xong hai chỉ số thành một, không tách lại được.` })
      : x.thang < 2 || await App.hoi('Đổi tên ở mọi tháng?', { nut: `Đổi ở ${x.thang} tháng`, giaiThich: `"${cu}" đang có ở ${x.thang} tháng. Đổi cùng lúc thì biểu đồ và mục tiêu quý không bị đứt.` });
    if (!dong) throw new Error('Chưa đổi tên. Chọn tên khác hoặc bấm Hủy');
  }
  function doiTen(k, sau) {
    App.modal({ tieuDe: 'Đổi tên chỉ số', rong: 'nho', nut: 'Đổi tên', than: html`<div class="luoi mot">${o('Tên mới', html`<input name="ten" maxlength="80" autocomplete="off" value="${k.ten}">`, { bat: true, goi: 'Đổi ở mọi tháng cùng lúc' })}</div>`,
      luu: async f => { const moi = f.ten.trim(); if (!moi) throw new Error('Nhập tên mới'); if (moi === k.ten) return; await hoiTen(k.ten, moi); await api.post('/api/dv/ky/ten', { ten: k.ten, moi, gop: true }); App.toast('Đã đổi tên'); await sau(moi); } });
  }

  function ghiVanDe(k, tenK, sau) {
    const ql = App.co('hm_giao'), ma = Dv.maMoi(), so = n => dang(k)(n) + (k.don_vi && k.don_vi !== 'đồng' ? ' ' + k.don_vi : '');
    App.modal({ tieuDe: 'Ghi thành vấn đề', nut: 'Ghi vấn đề', than: html`<div class="luoi"><p class="ca mo">${k.ten}, ${tenK.toLowerCase()}: ${so(k.thuc)} trên mục tiêu ${so(k.muc)}.</p>${o('Vì sao chậm, xử lý thế nào', html`<textarea name="cach" rows="3" maxlength="2000"></textarea>`, { ca: true, bat: true })}${ql ? o('Người xử lý', chon('xl_id', Mk.dsNguoi(), '', { rong: 'Chưa giao' })) : ''}${o('Hạn xử lý', oNgay('han', ''))}</div>`,
      luu: async f => { if (!f.cach.trim()) throw new Error('Ghi vì sao chậm hoặc cách xử lý'); await api.post('/api/dv/rr', { ...f, ...(ql ? {} : { xl_id: App.me.id }), loai: 'vd', ten: `Chỉ số chậm: ${k.ten}`, kha: 5, anh: k.loai === 'cam_ket' ? 5 : 4, mo_ta: `${tenK}: ${so(k.thuc)} trên mục tiêu ${so(k.muc)}. ${k.chu}.`, ma_gui: ma }); App.toast('Đã ghi vào Rủi ro và vấn đề'); await sau(); } });
  }

  function sua(k, thang, d, sau) {
    const x = k || { cach: 'cong' }, ma = Dv.maMoi();
    App.modal({ tieuDe: k ? 'Sửa chỉ số' : 'Thêm chỉ số', nut: k ? 'Lưu' : 'Thêm chỉ số', than: html`<div class="luoi">${o('Tên chỉ số', html`<input name="ten" maxlength="80" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}${o('Mục tiêu tháng', html`<input name="muc" inputmode="decimal" maxlength="16" autocomplete="off" value="${x.muc == null ? '' : fmt.so(x.muc)}">`, { goi: 'Chưa chốt thì để trống' })}${o('Đơn vị', html`<input name="don_vi" maxlength="20" autocomplete="off" value="${x.don_vi || ''}">`, { goi: 'Ví dụ lượt, khách, đồng' })}
      ${o('Cách tính số cả tháng', chon('cach', Object.entries(CACH), x.cach))}${o('Người nhập số', chon('nhap_id', Mk.dsNguoi(x.nhap_id), x.nhap_id || '', { rong: 'Người lập kế hoạch' }))}<label class="kiem ca"><input type="checkbox" name="nguoc" ${x.nguoc ? 'checked' : ''}><span>Càng thấp càng tốt, ví dụ chi phí mỗi khách</span></label>
      ${!k && d.co_truoc ? html`<p class="ca mo">Muốn lấy cả bộ của tháng trước: <button type="button" class="nut mk-nho" data-truoc>Chép tháng trước</button></p>` : ''}${k ? '' : html`<p class="ca mo">Hoặc <button type="button" class="nut mk-nho" data-co-san>Lấy bộ có sẵn</button></p>`}</div>`,
      mo: h => { for (const [s, tu] of [['[data-truoc]', 'truoc'], ['[data-co-san]', 'mau']]) on(h, 'click', s, b => App.lam(b, async () => { const r = await api.post('/api/dv/kpi/chep', { thang, tu }); App.toast(`Đã thêm ${r.so} chỉ số`); h.dong(); await App.lamMoi(); })); },
      luu: async f => {
        const doi = k && f.ten.trim() !== k.ten; if (doi) await hoiTen(k.ten, f.ten.trim());
        await Dv.khiLech(api.post('/api/dv/kpi', { ...f, thang, ...(k ? { id: k.id, updated: k.updated, ...(doi ? { moi_thang: true, gop: true } : {}) } : { ma_gui: ma }) }), sau); App.toast('Đã lưu'); await sau(); } });
  }

  function nhap(d, thang, tuanChu, chonTuan, sau) {
    const nay = d.nay.slice(0, 7), toi = thang < nay ? d.so_tuan : Math.min(d.so_tuan, Math.ceil(+d.nay.slice(8) / 7)), ds = d.ds.filter(k => d.nhap.includes(k.id)), thieu = chonTuan || Array.from({ length: toi }, (_, i) => i + 1).find(t => ds.some(k => k.so[t] == null)) || toi;
    const thay = (k, t) => k.so[t] == null ? '' : k.so[t].toLocaleString('vi-VN');
    const oSo = t => html`${ds.map(k => o(`${k.ten}${k.don_vi ? `, ${k.don_vi}` : ''}`, html`<input name="s${k.id}" inputmode="decimal" maxlength="16" autocomplete="off" value="${thay(k, t)}">`, { goi: k.cach === 'cuoi' ? 'Số tại cuối tuần' : k.cach === 'tb' ? 'Trung bình của tuần' : '' }))}`;
    App.modal({ tieuDe: 'Nhập số tuần', nut: 'Lưu số', than: html`<div class="luoi mot">${o('Tuần', chon('tuan', Array.from({ length: toi }, (_, i) => [i + 1, `Ngày ${tuanChu(i + 1)}`]), thieu))}<p class="mo">Nhập số riêng của tuần này, không cộng dồn. Chưa có số thì để trống.</p></div><div class="luoi" data-o-so>${oSo(thieu)}</div>`,
      mo: h => on(h, 'change', '[name=tuan]', s => ve($('[data-o-so]', h), oSo(+s.value))),
      /* Chỉ gửi ô đã đổi, kèm số đang thấy: người khác vừa nhập thì máy chủ báo, không đè mất số của họ */
      luu: async f => {
        const t = +f.tuan, doi = ds.filter(k => f['s' + k.id].trim() !== thay(k, t)); if (!doi.length) return App.toast('Chưa đổi số nào');
        await Dv.khiLech(api.post('/api/dv/kpi/so', { thang, tuan: t, so: Object.fromEntries(doi.map(k => [k.id, f['s' + k.id]])), cu: Object.fromEntries(doi.map(k => [k.id, k.so[t] ?? null])) }), sau); App.toast('Đã lưu số'); await sau(); } });
  }
})();
