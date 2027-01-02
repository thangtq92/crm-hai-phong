'use strict';
/* Đơn hàng: danh sách, xem và cập nhật đơn, lên đơn (App.taoDon), cập nhật giao hàng (App.capNhatDon) */
/* YC-103: mọi người đang làm trong dự án, ghi tên kèm chức vụ; cả cấp quản lý gom thêm ở mục ql cuối danh sách. Chỉ màn Đơn hàng dùng nên không nằm ở core.js */
const dsNguoi = gt => [...App.meta.users.filter(u => u.active || String(u.id) === String(gt)).map(u => [u.id, `${u.name} - ${App.meta.vai_tro.find(v => v.id === u.role)?.ten.replace('Nhân viên sale', 'Sale')}` + (u.active ? '' : ' (đã khóa)')]), ...(App.meta.users.some(u => u.ql) ? [['ql', 'Tất cả quản lý']] : [])];
(() => {
  const IT_MA = 8, TEN_BT = { mau_sac: 'Màu', size: 'Size' };
  const BUOC = {
    'Chờ giao': ['Đang giao', 'Giao thành công', 'Hủy đơn'],
    'Đang giao': ['Giao thành công', 'Hủy đơn', 'Hoàn hàng'],
    'Giao thành công': ['Hoàn hàng'],
  };
  const TEN_BUOC = { 'Đang giao': 'Đã gửi hàng', 'Giao thành công': 'Đã giao', 'Hủy đơn': 'Hủy đơn', 'Hoàn hàng': 'Hoàn hàng' };
  const HINH_BUOC = { 'Đang giao': 'xe', 'Giao thành công': 'xong', 'Hủy đơn': 'dong', 'Hoàn hàng': 'lui' };
  const LY_DO = {
    'Hủy đơn': ['Khách đổi ý', 'Đặt trùng đơn', 'Không liên lạc được', 'Hết hàng'],
    'Hoàn hàng': ['Khách không nhận hàng', 'Không liên lạc được khi giao', 'Hàng lỗi, hư hỏng', 'Sai sản phẩm'],
  };
  const DUNG = ['Hủy đơn', 'Hoàn hàng'];
  const LUI = { 'Đang giao': 'Chờ giao', 'Giao thành công': 'Đang giao', 'Hủy đơn': 'Chờ giao', 'Hoàn hàng': 'Đang giao' };
  /* Mục đơn theo chặng giao, cùng mã và thứ tự với muc_don.py. Trạng thái gốc (d.status) vẫn quyết bước chuyển và tiền */
  const MUC = { cho: ['Chờ chuyển hàng', 'chu-y'], van_chuyen: ['Đang vận chuyển', 'dang'], giao: ['Đang giao hàng', 'moi'], xong: ['Đã nhận', 'tot'], van_de: ['Kiện vấn đề', 'xau'], ve: ['Đang chuyển hoàn', 'chu-y'], phan: ['Hoàn 1 phần', 'chu-y'], doi: ['Hoàn Đổi', 'chu-y'], hoan: ['Đã hoàn', 'xau'], huy: ['Đã hủy', ''] };
  const GIAI_MUC = { cho: 'Đơn đã lên, hãng chưa lấy hàng', van_chuyen: 'Hãng đã lấy hàng, đang trên đường', giao: 'Bưu tá đang đi giao tới khách', xong: 'Khách đã nhận hàng', van_de: 'Hãng báo giao chưa được, nên gọi khách ngay', ve: 'Hàng đang quay về kho', phan: 'Khách nhận một phần, trả lại một phần', doi: 'Khách trả hàng để đổi món khác. Đơn đổi gửi đi nằm ở mục theo chặng giao của nó', hoan: 'Hàng đã hoàn về', huy: 'Đơn đã hủy' };
  const MUC_CU = { 'Chờ giao': 'cho', 'Đang giao': 'van_chuyen', 'Giao thành công': 'xong', 'Hủy đơn': 'huy', 'Hoàn hàng': 'hoan' }; /* đường dẫn cũ, và đơn chưa có mã mục */
  const mucCua = d => d.muc || MUC_CU[d.status];
  /* Kết quả gọi xác nhận đơn, thẻ của đơn, kênh bán: mã giống máy chủ. Màu: vàng = chờ xử lý, xanh lá = xong, đỏ = cảnh báo */
  const GOI = { chua: ['Chưa gọi', ''], da_xac_nhan: ['Đã xác nhận', 'tot'], khong_nghe: ['Không nghe', 'chu-y'], hen_lai: ['Hẹn gọi lại', 'chu-y'], sai_so: ['Sai số', 'xau'], khach_huy: ['Khách báo hủy', 'xau'] };
  const SAO = new An('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4l2.400 5 5.600.7-4.100 3.800 1.100 5.500-5-2.800L7 19l1.100-5.500L4 9.700 9.600 9z"/></svg>');
  const HINH_GOI = { da_xac_nhan: 'xong', khong_nghe: 'goi', hen_lai: 'lich', sai_so: 'canh', khach_huy: 'dong' };
  const THE = { hoan: 'Hoàn', doi_size: 'Đổi size', doi_mau: 'Đổi mẫu', gui_lai: 'Gửi lại' };
  const KENH = { ads_fb: 'Ads Facebook', ads_khac: 'Ads khác', zalo: 'Zalo', tu_nhien: 'Tự nhiên', goi_dien: 'Gọi điện', khac: 'Khác' };
  const LOC_MOI = { kenh: 'Tất cả nguồn', page: 'Tất cả Page', goi: 'Gọi xác nhận', the: 'Thẻ đơn', hang: 'Hạng khách', rui_ro: 'Khách rủi ro', mang: 'Tất cả nhà mạng' }, NHAN_MOI = { kenh: 'Nguồn khách', page: 'Page ra đơn', goi: 'Gọi xác nhận', the: 'Thẻ đơn', hang: 'Hạng khách', rui_ro: 'Khách rủi ro', mang: 'Nhà mạng', ma_sp: 'Mã sản phẩm' };
  const XEP = ['di', 'tien', 'cod', 'so_don'];
  const LOC = ['tre', 'chua_thu'], LOC_POS = ['giao_vuong', 'so_hoan', 'de_so', 'cho_ck']; /* các cái sau chỉ dự án nối POS Cake */
  const ETA_TOI_DA = 60;
  const KHONG_HEN = 'Khách chưa đồng ý';
  const nhanDon = d => { const [ten, mau] = MUC[mucCua(d)]; return html`<span class="tt ${mau}">${ten}</span>`; };
  /* Năm nay thì bỏ năm cho gọn */
  const ngayGon = s => s?.slice(0, 4) === homNay().slice(0, 4) ? fmt.ngayNgan(s) : fmt.ngay(s);
  const spGon = d => d.hang || '';
  const tenNguon = () => App.meta.ten_nguon || {}; /* chỉ dự án có kết nối nơi bán mới có */
  const coPos = () => 'pancake' in tenNguon();
  /* ---------- Phần chỉ POS Cake có: d.pos do máy chủ gửi ---------- */
  const quanTam = p => p.dat.chon || p.nguon;
  /* Đang vướng gì ở khâu giao, để người chăm biết mà gọi */
  const vuongGiao = d => d.status !== 'Đang giao' || !d.pos ? '' : d.pos.tt_goc === 4 ? 'Đang hoàn về' : d.pos.loi_giao && !d.pos.giao_lai ? `Giao chưa được${d.pos.lan_giao ? `, đã thử ${d.pos.lan_giao} lần` : ''}` : '';
  const noiDen = (d, p) => [p.kenh, !spGon(d) && !p.dat.chon ? '' : p.nguon || d.cua_hang].filter(Boolean).join(' · ');
  const lucGon = s => s ? `${s.slice(11, 16)} ${ngayGon(s)}` : '';
  const spPos = (d, p) => html`${spGon(d) ? '' : html`<span class="tt chu-y">${p.de_so ? 'Để lại số' : 'Chưa lên hàng'}</span>${quanTam(p) ? html`<span class="don-hang-chu" title="${quanTam(p)}">${p.dat.chon ? 'Khách chọn' : 'Quan tâm'}: ${quanTam(p)}</span>` : ''}`}
    ${noiDen(d, p) ? html`<small class="don-pos-chu cat" title="${[noiDen(d, p), p.utm_camp].filter(Boolean).join('\n')}">${noiDen(d, p)}</small>` : ''}${d.note ? html`<small class="don-pos-chu cat" title="${d.note}">Ghi chú: ${d.note}</small>` : ''}`;
  const vanDon = d => d.ma_vd || d.van_chuyen ? html`<small class="so">${App.dayBat() && d.van_chuyen ? App.hinhHang(d.van_chuyen) : ''}${d.van_chuyen}<span class="don-mvd">${d.ma_vd}</span></small>` : '';
  /* Đơn chờ giao đang nằm ở bước nào bên POS Cake; đứng yên từ 2 ngày thì nhắc */
  const DUNG_LAU = 2, dungYen = p => p.buoc && p.buoc_luc ? soNgay(p.buoc_luc.slice(0, 10), homNay()) : 0;
  const buocPos = p => { const n = dungYen(p); return !p.buoc ? '' : html`${p.buoc}${n >= DUNG_LAU ? html`, <b class="qua-han">đứng ${n} ngày</b>` : p.buoc_luc ? ` từ ${lucGon(p.buoc_luc)}` : ''}`; };
  /* Hành trình hãng ghi, mới nhất trước. Ở danh sách chỉ có dòng cuối, mở hộp mới tải đủ */
  const hanhTrinh = p => {
    const ds = p.hanh_trinh || (p.hang_chu ? [{ luc: p.hang_luc, chu: p.hang_chu, noi: p.hang_noi }] : []);
    const li = e => html`<li><time class="so">${lucGon(e.luc) || 'Chưa rõ giờ'}</time><span>${e.chu}${e.noi && !e.chu.includes(e.noi) ? html`<small>${e.noi}</small>` : ''}</span></li>`;
    return ds.length ? html`<section><h3>Hành trình</h3><ol class="don-ht">${ds.slice(0, 3).map(li)}</ol>${ds.length > 3 ? html`<details><summary>Xem ${ds.length - 3} dòng cũ hơn</summary><ol class="don-ht">${ds.slice(3).map(li)}</ol></details>` : ''}</section>` : '';
  };
  const chuNhanHoan = r => `Đã nhận ${fmt.so(r.nhan)}, hoàn ${fmt.so(r.hoan)} đơn`;
  /* Số hay hoàn: chỉ nhắc, không chặn */
  const nhacHoan = (r, chuaGui) => { const nang = r?.canh_bao === 2; return r?.canh_bao ? html`<div class="nhac ${nang ? 'do' : 'vang'}">${icon('canh')}<div><b>${r.pos_canh ? 'POS Cake đang cảnh báo số này' : nang ? 'Số này hay hoàn hàng' : 'Số này từng hoàn hàng'}</b><p>${r.nhan + r.hoan ? `${chuNhanHoan(r)} (theo ${r.nguon}).` : ''}${!chuaGui ? '' : nang ? ' Nên xin khách đặt cọc trước khi gửi.' : ' Nên gọi xác nhận kỹ trước khi gửi.'}</p></div></div>` : ''; };
  /* Dòng ngắn ở danh sách đơn và hộp Đi đơn */
  /* Tỷ lệ hoàn của một số điện thoại, như cột ở POS Cake. Dùng chung cho Đơn hàng, Khách hàng, Hồ sơ khách. Chưa có đơn nào thì để trống, không báo 0%. du: kèm số đơn, vì điện thoại không rê chuột được */
  const NGUON_HOAN = { sdt: 'Nguồn: POS Cake, đếm theo số điện thoại', shop: 'Chỉ tính đơn ở cửa hàng này, theo POS Cake' };
  const giaiHoan = r => [r.tl != null ? `Đơn thành công: ${fmt.so(r.nhan)}\nĐơn hoàn: ${fmt.so(r.hoan)}\nTỷ lệ hoàn: ${r.tl}%\n${NGUON_HOAN[r.nguon]}` : '', r.pos_canh ? 'POS Cake đang cảnh báo số này' : ''].filter(Boolean).join('\n');
  App.tyLeHoan = (r, du) => {
    if (!r) return '';
    const co = r.tl != null;
    return html`<span class="tl-hoan m${r.muc}" title="${giaiHoan(r)}">${r.muc === 2 ? icon('canh') : ''}${[co && `Hoàn ${r.tl}%${du ? ` (${fmt.so(r.hoan)}/${fmt.so(r.nhan + r.hoan)} đơn)` : ''}`, r.pos_canh && (co ? 'bị báo xấu' : 'SĐT bị báo xấu')].filter(Boolean).join(', ')}</span>`;
  };
  /* Cột Tỷ lệ hoàn ở Đơn hàng: chỉ số phần trăm cho gọn, chưa có đơn nào nhận hay hoàn thì gạch ngang */
  const oHoan = r => !r ? html`<span class="mo" title="POS Cake chưa ghi số này nhận hay hoàn đơn nào">–</span>` : html`<span class="tl-hoan m${r.muc} ${r.tl != null ? 'co' : ''}" title="${giaiHoan(r)}">${r.muc === 2 ? icon('canh') : ''}${r.tl != null ? r.tl + '%' : 'Báo xấu'}</span>${r.tl == null ? '' : r.pos_canh ? html`<small>Báo xấu</small>` : r.muc === 2 ? html`<small>Hoàn nhiều</small>` : ''}`;
  App.chuSoHoan = r => !r ? '' : r.pos_canh ? 'POS Cake cảnh báo số này' : `${r.canh_bao === 2 ? 'Hay hoàn' : 'Từng hoàn'}: ${fmt.so(r.hoan)}/${fmt.so(r.nhan + r.hoan)} đơn`;
  /* Bảng thông tin trong hộp xem đơn; dòng nào trống thì bỏ */
  const bangPos = (d, p, lm, nh) => {
    const muc = (ten, ds) => { const co = ds.filter(([, v]) => v); return co.length ? html`<section><h3>${ten}</h3><dl class="don-ct">${co.map(([t, v]) => html`<div><dt>${t}</dt><dd>${v}</dd></div>`)}</dl></section>` : ''; };
    const khac = lm && lm.tong ? [`${lm.tong} đơn`, lm.nhan && `đã nhận ${lm.nhan}`, lm.hoan && `hoàn ${lm.hoan}`, lm.huy && `hủy ${lm.huy}`].filter(Boolean).join(', ') : lm ? 'Chưa có đơn nào' : '';
    return html`${nhacHoan(nh, d.status === 'Chờ giao')}${muc('Khách', [['Khách chọn', p.dat.chon], ['Địa chỉ khách ghi', p.dat.dia_chi && !khongDau(d.address).includes(khongDau(p.dat.dia_chi)) ? p.dat.dia_chi : ''], ['Tỉnh', p.tinh], ['Từng mua', khac], ['Nhận, hoàn', nh && `${chuNhanHoan(nh)}, theo ${nh.nguon}`], ['Người bán', p.nv && (d.user_name || html`${p.nv} <span class="mo">(chưa nối với tài khoản CRM)</span>`)]])}
      ${muc('Giao hàng', [['Bước', buocPos(p)], ['Hãng báo', p.hang_tt], ['Bưu tá', p.buu_ta || p.buu_ta_sdt ? html`${p.buu_ta} ${p.buu_ta_sdt ? soMang(p.buu_ta_sdt, { ten: 'bưu tá' }) : ''}` : ''], ['Gửi đi', lucGon(p.gui_luc)], ['Số lần giao', p.lan_giao], ['Giao không được', lucGon(p.loi_giao)], ['Hụt gần nhất', p.hut_ly_do ? `${lucGon(p.hut_luc)} ${p.hut_ly_do}`.trim() : ''], ['Quay về từ', lucGon(p.ve_luc)], ['Hoàn xong', lucGon(p.hoan_luc)], ['Lý do hoàn', p.ly_do_hoan], ['Thẻ', p.the.join(', ')], ['Kho', p.kho], ['Phí vận chuyển', p.phi_vc ? fmt.tien(p.phi_vc) : '']])}${hanhTrinh(p)}
      ${muc('Khách đến từ', [['Nguồn', p.nguon], ['Page', p.page], ['Kênh', p.kenh], ['Chiến dịch', p.utm_camp], ['Nội dung quảng cáo', p.utm_noi_dung], ['Marketer', p.marketer], ['Trang khách đặt', p.dat.trang && html`<a href="${p.dat.trang}" target="_blank" rel="noopener noreferrer">${p.dat.trang.replace(/^https?:\/\//, '')}</a>`]])}`;
  };
  /* "Dầu gội" đứng giữa câu thành "dầu gội", còn mã như "MS12" giữ nguyên */
  const thuong = s => /^\p{Lu}\p{Ll}/u.test(s) ? s[0].toLowerCase() + s.slice(1) : s;
  const tenDong = (d, ten) => [ten, d.mau_sac, d.size].filter(Boolean).join(' ');
  /* Ảnh nhỏ của một dòng đơn. Mã đã ngừng bán không còn trong App.meta nên máy chủ gửi kèm ảnh */
  const anhDong = (s, co = 'be') => anhSP(s.anh?.length ? s : s.ma, co);
  const coAnh = s => !!(s.anh?.length || App.meta.san_pham.find(x => x.ma === s.ma)?.anh?.length);
  /* Danh sách đơn: tối đa hai ảnh khác mã, chưa có ảnh thì chỉ để chữ */
  const anhDon = d => { const ds = (d.dong || []).filter((s, i, a) => coAnh(s) && a.findIndex(y => y.ma === s.ma) === i); return ds.length ? html`<span class="don-anh">${ds.slice(0, 2).map(s => anhDong(s))}</span>` : ''; };
  on(document, 'focusin', 'dialog [name=address]', o => App.goiDiaChi(o)); /* gợi ý phường, xã; dùng cho lên đơn, sửa đơn, đổi hàng */
  const khongDau = s => String(s || '').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase();
  const lamMoi = () => App.lamMoi();
  const khiDong = (dlg, fn) => dlg.addEventListener('close', () => fn(), { once: true });
  const soTien = i => Number(i.value.replace(/\D/g, '') || 0);
  /* Đơn đi hai chiều với nơi bán (App.donPos): các bước giao do nơi đó quyết, ở đây chỉ còn hủy lúc chưa gửi */
  const buocCua = d => d.cu || App.donKhoa(d) ? [] : App.donPos(d) ? (d.status === 'Chờ giao' ? ['Hủy đơn'] : []) : d.giu ? ['Hủy đơn'] : BUOC[d.status] || [];
  /* Đơn đổi hàng thu thiếu: đứng lại tới khi có người duyệt. Người duyệt được thì quyết ngay trong hộp này */
  const hopGiu = (d, xong) => {
    const duyet = App.co('don_giam') && d.giu.tt === 'cho';
    const quyet = async ok => { await api.post('/api/giam/duyet', { id: d.giu.phieu, ok }); App.toast(ok ? 'Đã đồng ý, đơn đi tiếp được' : 'Đã từ chối'); (xong || App.lamMoi)(); };
    const h = App.modal({ tieuDe: `Đơn đổi #${d.id} thu thiếu`, rong: 'nho', nut: duyet ? 'Đồng ý' : undefined, huy: 'Đóng', than: html`<p><b class="so">${fmt.tien(d.giu.thieu)}</b></p><p>${d.giu.ly_do}</p><p class="mo">${d.giu.chu}</p>${duyet ? html`<p><button type="button" class="nut" data-tu-choi>Từ chối</button></p>` : ''}`, luu: duyet ? () => quyet(true) : undefined });
    on(h, 'click', '[data-tu-choi]', b => App.lam(b, async () => { await quyet(false); h.dong(); }));
  };
  const DANG_DI = ['cho', 'dang', 'cho_ma'];
  const sanDi = d => d.status === 'Chờ giao' && !!spGon(d) && !d.ma_vd && !DANG_DI.includes(d.di?.tt), diDuoc = d => App.donPos(d) && sanDi(d);
  /* Dự án có chiều đẩy mà đang tắt: người bật được vẫn thấy đủ nút, bấm vào thì được chỉ chỗ bật */
  const dayTat = () => !!App.dayKhai?.() && !App.dayBat() && App.co('cd_du_lieu');
  /* Nút Lên đơn lúc đẩy đơn đang tắt: người bật được thì bật luôn, người khác thì được chỉ lên đơn ở đâu và nhờ ai (App.dayDangTat, js/dong-bo.js) */
  const lenTat = () => !!App.dayKhai?.() && !App.dayBat() && App.co('don_tao');
  const giaiLenTat = khach => App.dayDangTat('Lên đơn', () => App.taoDon(khach));
  /* Nhà mạng theo đầu số, để chọn đúng sim gọi nội mạng */
  const goiAi = d => ({ ten: d.name || d.receiver, id: d.customer_id, dnc: d.dnc });
  /* Cùng cách hiểu với bộ lọc "Chưa thu" ở máy chủ: chuyển khoản chưa vào, hoặc COD đã giao mà chưa thu về */
  const chuaThu = d => !d.paid_at && !d.cu && !DUNG.includes(d.status) && (d.pay === 'Chuyển khoản' || d.status === 'Giao thành công');
  /* Bấm nhanh hai lần: cú thứ hai rơi trúng nút xác nhận của hộp vừa trượt lên cùng chỗ, nên bỏ cú bấm đến quá sớm */
  const QUA_SOM = 450;
  const chanBamDup = (dlg = $$('dialog[open]').pop()) => {
    const luc = performance.now();
    dlg.addEventListener('click', e => { if (e.isTrusted && performance.now() - luc < QUA_SOM) { e.preventDefault(); e.stopPropagation(); } }, true);
  };
  /* 409 = màn đang cũ: báo rồi để nơi gọi tải lại như khi đã xong */
  const guiDon = async (path, du, bao) => {
    try { await api.post(path, du); App.toast(bao); } catch (e) { if (e.ma !== 409) throw e; App.toast(e.message, 'loi'); }
  };

  /* ---------- Việc làm được với một đơn, dùng chung cho danh sách và hộp xem đơn ---------- */
  const thuTien = async (d, da, xong) => {
    const cho = App.hoi(da ? `Đã thu đủ ${fmt.tien(d.total)}?` : 'Bỏ ghi nhận đã thu tiền?', {
      nut: da ? 'Đã thu đủ' : 'Bỏ ghi nhận', nguy: !da,
      giaiThich: da ? `Đơn #${d.id}, ${d.pay}.${App.co('don_lui') ? '' : ' Ghi nhận rồi thì chỉ quản lý bỏ được.'}` : `Đơn #${d.id} sẽ trở lại chưa thu ${fmt.tien(d.total)}.`,
    });
    chanBamDup();
    if (await cho && await App.lam(null, () => guiDon('/api/don/thu_tien', { id: d.id, da_thu: da }, `Đơn #${d.id}: ${da ? 'đã thu tiền' : 'đã bỏ ghi nhận thu tiền'}`))) xong();
  };
  const lamBuoc = (d, tt, xong) => tt !== 'Đang giao' ? capNhat(d, xong, tt)
    : App.lam(null, () => guiDon('/api/don/trang_thai', { id: d.id, status: tt, tu_trang_thai: d.status }, `Đơn #${d.id}: đã gửi hàng`)).then(ok => { if (ok) xong(); });
  const ghiChang = (d, m, xong) => App.lam(null, () => guiDon('/api/don/buoc_giao', { id: d.id, buoc: m, tu_trang_thai: d.status }, `Đơn #${d.id}: ${MUC[m][0]}`)).then(ok => { if (ok) xong(); });
  const guiLai = (d, xong) => App.lam(null, async () => {
    const r = await api.post('/api/dong-bo/gui_lai', { ids: [d.id] });
    if (r.bo_qua?.length) throw new Error(`Đơn #${d.id}: ${r.bo_qua[0].vi}`);
    App.toast(`Đơn #${d.id}: đang gửi lại sang ${App.meta.don_ngoai.ten}`);
  }).then(ok => { if (ok) xong(); });
  /* Một việc nên làm tiếp */
  const viecKe = d => {
    if (!App.co('don_tao') || d.pos?.de_so) return null;
    if (d.giu) return { ten: d.giu.tt === 'cho' ? App.co('don_giam') ? 'Duyệt thu thiếu' : 'Chờ duyệt' : 'Không được duyệt', lam: async xong => hopGiu(d, xong) };
    if (dayTat() && (d.nguon ? sanDi(d) : App.dayTay(d))) return { ten: d.nguon ? 'Đi đơn' : 'Đẩy đơn', lam: async () => App.dayDangTat(d.nguon ? 'Đi đơn' : 'Đẩy đơn') };
    if (App.donKhoa(d)) return null;
    /* Máy chủ sẽ không cho gửi: đưa thẳng tới hộp gọi xác nhận */
    if (d.rui_ro_gui?.chan && !d.cu) return { ten: 'Gọi xác nhận', buoc: 'Đang giao', lam: xong => App.hopChan([d.id], xong) };
    if (App.donPos(d)) {
      if (d.day?.tt === 'loi') return { ten: 'Gửi lại', lam: xong => guiLai(d, xong) };
      if (diDuoc(d)) return { ten: 'Đi đơn', lam: xong => App.diDon([d.id], xong) };
      return !d.cu && d.pay === 'Chuyển khoản' && chuaThu(d) ? { ten: 'Thu tiền', thu: true, lam: xong => thuTien(d, true, xong) } : null;
    }
    if (d.cu) return null;
    if (App.dayBat() && App.dayTay(d)) return { ten: 'Đẩy đơn', lam: xong => App.dayDon([d.id], xong) };
    const ke = buocCua(d)[0];
    if (ke && !DUNG.includes(ke)) return { ten: TEN_BUOC[ke], buoc: ke, lam: xong => lamBuoc(d, ke, xong) };
    return chuaThu(d) ? { ten: 'Thu tiền', thu: true, lam: xong => thuTien(d, true, xong) } : null;
  };
  /* Sửa được món, giá, phí, thu hộ: đơn bán còn Chờ giao, chưa giao cho hãng */
  const suaDuoc = d => App.co('don_tao') && !d.cu && !App.donKhoa(d) && d.status === 'Chờ giao' && d.loai !== 'Đổi' && !d.ma_vd && !DANG_DI.includes(d.di?.tt);
  const viecKhac = (d, xong) => {
    const khoa = App.donKhoa(d), pos = App.donPos(d), thuDuoc = !pos || d.pay === 'Chuyển khoản', ke = viecKe(d), tao = App.co('don_tao') && !d.cu && !khoa, lui = App.co('don_lui') && !d.cu && !khoa, dangGiao = ['Chờ giao', 'Đang giao'].includes(d.status);
    const buoc = tao ? buocCua(d).filter(t => t !== ke?.buoc) : [];
    /* Đơn không nối nơi bán thì không có hãng báo về: người bán tự ghi chặng */
    const chang = tao && !pos ? ({ 'Đang giao': ['giao', 'van_de', 've', 'van_chuyen'], 'Giao thành công': ['phan', 'doi', 'xong'] })[d.status]?.filter(m => m !== mucCua(d)) || [] : [];
    const muc = t => ({ ten: TEN_BUOC[t], icon: HINH_BUOC[t], do: DUNG.includes(t), lam: () => lamBuoc(d, t, xong) });
    const tat = dayTat() && khoa && !d.cu && d.status === 'Chờ giao' && !d.ma_vd && App.co('don_tao'), chi = (ten, hinh, nguy) => tat && { ten, icon: hinh, do: nguy, lam: () => App.dayDangTat(ten) };
    return [
      ...buoc.filter(t => !DUNG.includes(t)).map(muc),
      ...chang.map(m => ({ ten: `Chuyển sang ${MUC[m][0]}`, icon: { giao: 'xe', van_chuyen: 'xe', van_de: 'canh', ve: 'lui', phan: 'lui', doi: 'hai_chieu', xong: 'xong' }[m], lam: () => ghiChang(d, m, xong) })),
      pos && App.co('don_tao') && d.di && d.di.tt !== 'xong' && { ten: 'Theo dõi đi đơn', icon: 'xe', lam: () => App.xemDi([d], xong) },
      tao && thuDuoc && !d.paid_at && !DUNG.includes(d.status) && !ke?.thu && { ten: 'Ghi đã thu tiền', icon: 'tien', lam: () => thuTien(d, true, xong) },
      chi('Sửa đơn', 'sua'),
      suaDuoc(d) && { ten: 'Sửa đơn', icon: 'sua', lam: () => suaHang(d, xong) },
      tao && (pos ? d.status === 'Chờ giao' : dangGiao) && !suaDuoc(d) && { ten: 'Sửa thông tin giao', icon: 'sua', lam: () => suaDon(d, xong) },
      (pos || khoa && App.dayKhai?.()) && App.soPos && App.co('don_tao') && (d.ma_ngoai || d.day?.giong) && (d.status === 'Chờ giao' || d.day?.tt === 'loi') && { ten: `So với ${App.meta.don_ngoai.ten}`, icon: 'lap', lam: () => App.soPos([d.id], xong) },
      d.the_don && App.co('don_tao') && { ten: 'Đánh dấu: thẻ, nợ hàng, nguồn', icon: 'sua', lam: () => danhDauDon(d, xong) },
      { ten: 'Chép thông tin giao', icon: 'chep', lam: () => chepGiao(d) },
      d.nguon in tenNguon() && { ten: `Chép mã ${tenNguon()[d.nguon]}`, icon: 'chep', lam: () => App.chep(d.ma_ngoai, `Đã chép mã ${d.ma_ngoai}`) },
      ...(App.viecDon?.(d, xong) || []), /* việc riêng của dự án, vd đổi hàng */
      tao && lui && !pos && d.status === 'Giao thành công' && { ten: 'Sửa ngày nhận', icon: 'lich', lam: () => suaDon(d, xong) },
      tao && lui && thuDuoc && d.paid_at && { ten: 'Bỏ ghi nhận thu tiền', icon: 'tien', lam: () => thuTien(d, false, xong) },
      lui && !pos && LUI[d.status] && { ten: `Đưa về ${MUC[MUC_CU[LUI[d.status]]][0]}`, icon: 'lui', lam: () => suaBuoc(d, xong) },
      ...buoc.filter(t => DUNG.includes(t)).map(muc), chi('Hủy đơn', 'dong', true),
    ];
  };
  /* Tiền ghi trong tin gửi người giao: đã cọc thì chỉ ghi phần còn phải thu */
  const chuThu = d => {
    if (d.cod === undefined) return `${d.pay === 'COD' ? 'Thu khi giao' : 'Chuyển khoản'}: ${fmt.tien(d.total)}`;
    const t = thuCod(d);
    return `${t.du ? 'Thu khi giao: 0đ, khách đã CK đủ' : t.so != null ? `${t.ten === 'Thu COD' ? 'Thu khi giao' : t.ten}: ${fmt.tien(t.so)}` : `Thu khi giao: ${t.chu.toLowerCase()}`}${t.coc ? `, đã cọc ${fmt.tien(t.coc)}` : ''}${t.so == null || t.coc ? `\nTổng đơn: ${fmt.tien(d.total)}` : ''}`;
  };
  const chepGiao = async d => {
    await App.chep(`Đơn #${d.id}\nNgười nhận: ${d.receiver}\nSĐT: ${d.phone}\nĐịa chỉ: ${d.address}\nHàng: ${spGon(d)}\n${chuThu(d)}${d.note ? `\nGhi chú: ${d.note}` : ''}`, 'Đã chép thông tin giao');
  };

  /* POS Cake không có ngày hẹn giao: máy chủ ước tính bằng ngày tạo đơn + 5 (HEN_GIAO trong pancake.py). Ai đã sửa ngày thì là ngày hẹn thật */
  const UOC = ' (ước tính)', henTam = d => d.nguon === 'pancake' && d.eta === congNgay(d.created.slice(0, 10), 5) ? UOC : '';

  /* ---------- Danh sách ---------- */
  const veGiao = d => {
    if (d.pos?.de_so) return html`<span class="mo">–</span>`; /* chưa lên món thì chưa có gì để hẹn giao */
    if (d.status === 'Giao thành công') return d.delivered ? html`<span class="don-gon">Giao </span>${ngayGon(d.delivered)}<small>Đã nhận</small>` : 'Đã nhận';
    if (DUNG.includes(d.status)) return html`<span class="mo">–</span>`;
    return html`<span class="don-gon">Hẹn </span>${ngayGon(d.eta)}${henTam(d)}<small class="${d.eta < homNay() ? 'qua-han' : ''}">${hanChu(d.eta)}</small>`;
  };
  /* Đơn đang trên đường sang nơi bán, đang chờ mã vận đơn hay bị kẹt; yên ổn thì không có gì */
  const nhanPos = d => App.donPos(d) ? html`${App.nhanDay(d)}${App.nhanDi(d)}` : App.dayKhai?.() && App.dayTay(d) ? html`<span class="di-nhan"><span class="tt chu-y">Chưa đẩy</span></span>` : '';
  const coLoat = () => App.co('don_tao') || App.co('khach_xuat');
  /* Còn thu của khách bao nhiêu. da_ck: khách đã trả trước, cod: còn phải thu; null là chưa biết, không được coi là 0.
     so: số tiền kèm nhãn ten; không có so thì chu nói thay. coc: tiền cọc khi chưa trả đủ. du: đã chuyển khoản đủ */
  const thuCod = d => {
    const t = d.total, coc = Math.max(d.da_ck ?? 0, 0), con = d.cod, ck = d.pay === 'Chuyển khoản';
    if (DUNG.includes(d.status)) return { chu: 'Không thu', lop: 'mo', coc };
    if (t && coc >= t && !(con > 0)) return { chu: 'Đã CK đủ', lop: 'don-ck', du: true };
    if (d.paid_at) return ck || d.da_ck == null ? { chu: 'Đã thu', lop: 'don-ck', coc } : { ten: 'Đã thu COD', so: t - coc, lop: 'don-ck', coc };
    if (con == null || con === 0 && d.da_ck == null) return { chu: 'Chưa rõ', lop: 'mo', coc };
    if (con > 0) return { ten: 'Thu COD', so: con, lop: 'don-cod', coc, nhac: coc && con >= t ? 'COD chưa trừ cọc' : '' };
    if (t > coc) return { ten: ck ? 'Chờ CK' : 'Còn thiếu', so: t - coc, lop: 'don-cod', coc, thieu: true };
    return { ten: 'Thu COD', so: 0, lop: '', coc: 0 };
  };
  /* Khách mua mấy đơn, hạng gì, số có bị báo xấu không: nhìn một chỗ */
  const chuCanh = c => c.bao_xau ? `SĐT bị báo xấu${c.hoan ? `, hoàn ${fmt.so(c.hoan)} đơn` : ''}` : `Hoàn ${fmt.so(c.hoan)}/${fmt.so(c.hoan + (c.nhan || 0))} đơn`;
  const oHuy = d => d.hay_huy ? html`<span class="don-canh" title="Khách này hủy nhiều hơn nhận, nên gọi xác nhận kỹ">${icon('canh')}Đã hủy ${fmt.so(d.hay_huy)} đơn</span>` : '';
  const oCanh = d => d.ty_le_hoan ? '' : d.canh_bao ? html`<span class="don-canh" title="Nên gọi xác nhận kỹ hoặc xin cọc trước khi gửi">${icon('canh')}${chuCanh(d.canh_bao)}</span>` : d.so_hoan ? html`<span class="don-canh">${icon('canh')}${App.chuSoHoan(d.so_hoan)}</span>` : '';
  /* Một nhãn nói cả hạng khách và số đơn đã mua từ trước tới giờ */
  const oHang = d => { const n = d.so_don_mua, h = d.hang_kh; return n == null && !h ? '' : html`<span class="don-hk ${h?.ma || ''}" title="${d.tien_mua ? `Đã mua ${fmt.tien(d.tien_mua)}` : 'Số đơn đã mua từ trước tới giờ'}">${h?.ma === 'vip' ? SAO : ''}${[h?.ten, n ? `${fmt.so(n)} đơn` : h ? '' : 'Chưa mua lần nào'].filter(Boolean).join(', ')}</span>`; };
  const oThe = d => (d.the_don || []).length ? html`<span class="don-the-ds">${d.the_don.map(x => html`<i>${x.ten || THE[x.ma]}</i>`)}</span>` : '';
  /* Thẻ POS Cake đã thành nhãn ở cột Sản phẩm thì không nhắc lại ở cột Trạng thái */
  const theKhac = d => (d.pos?.the || []).filter(t => !(d.the_don || []).some(x => x.pos && khongDau(t).includes(khongDau(THE[x.ma]))));
  const oNo = d => d.no_hang?.co ? html`<small class="don-no" title="${d.no_hang.ghi || ''}">Nợ hàng${d.no_hang.hen ? `, hẹn ${ngayGon(d.no_hang.hen)}` : ''}</small>` : '';
  /* Từ đâu ra đơn: logo kênh, Page theo số thứ tự (không có Page thì tên kênh), quảng cáo. Mã quảng cáo dài nên chỉ hiện 4 số cuối, bấm để chép đủ */
  const oNguon = d => !d.kenh || d.kenh === 'chua_ro' && !d.page_ten && !d.quang_cao ? html`<span class="mo">${d.cua_hang || '–'}</span>`
    : html`<span class="don-kenh">${App.logo(d.kenh, d.kenh_ten || KENH[d.kenh])}${d.page_ten ? App.oPage(d.page_ten, d.page_ma) : html`<span>${d.kenh_ten || KENH[d.kenh] || 'Chưa rõ'}</span>`}</span>${d.quang_cao ? html`<button type="button" class="don-qc so" data-chep-qc title="${d.camp_ten ? d.camp_ten + '. ' : ''}ID quảng cáo ${d.quang_cao}. Bấm để chép" aria-label="Chép ID quảng cáo ${d.quang_cao}">ID …${String(d.quang_cao).slice(-4)}${icon('chep')}</button>` : ''}`;
  const oTien = d => {
    if (d.pos && !d.hang && !d.total) return html`<span class="mo">Chưa có</span>`;
    const t = thuCod(d), phu = d.cu ? 'Đơn cũ' : d.status === 'Giao thành công' && chuaThu(d) && !t.thieu ? html`<span class="qua-han">Chưa thu về</span>` : '';
    return html`<b class="${t.lop}">${t.so != null ? html`<i class="${t.ten === 'Thu COD' ? 'don-gon' : ''}">${t.ten} </i>${fmt.tien(t.so)}` : t.chu}</b>${t.coc ? html`<small class="don-ck">Đã cọc ${fmt.tien(t.coc)}</small>` : ''}${t.nhac ? html`<small class="qua-han">${t.nhac}</small>` : ''}${t.so !== d.total ? html`<small class="${t.coc ? 'don-tong' : ''}">Tổng ${fmt.tien(d.total)}</small>` : ''}${phu ? html`<small>${phu}</small>` : ''}`;
  };
  const oGiao = d => html`${d.di_luc ? html`<b class="don-di">Đi ${ngayGon(d.di_luc)}</b>` : d.di_luc === null || d.di_luc === '' ? d.status === 'Chờ giao' ? html`<span class="mo">Chưa đi</span>` : DUNG.includes(d.status) ? html`<span class="mo">–</span>` : '' : ''}${d.di_luc !== undefined && DUNG.includes(d.status) ? '' : html`<small class="don-hen">${veGiao(d)}</small>`}${d.pos || App.donPos(d) ? vanDon(d) : ''}${App.donPos(d) ? App.nhanDi(d) : ''}${d.pos?.lan_giao > 1 && !vuongGiao(d) ? html`<small>Giao ${d.pos.lan_giao} lần</small>` : ''}`;
  const choGoi = d => App.co('don_tao') && !d.cu;
  const oGoi = d => {
    if (!d.goi) return html`<span class="mo">–</span>`;
    const g = d.goi, tt = g.tt || 'chua', [ten, mau] = GOI[tt] || [g.ten, ''], can = tt === 'chua' && d.status === 'Chờ giao', chu = html`${ten || g.ten}${tt === 'khong_nghe' && g.lan > 1 ? ` (${g.lan})` : ''}`;
    if (tt === 'chua' && !can) return html`<span class="mo">–</span>`;
    return html`${choGoi(d) ? html`<button type="button" class="don-goi ${can ? 'can' : mau}" data-goi aria-haspopup="menu" title="Bấm để ghi kết quả gọi">${chu}${icon('xuong')}</button>` : html`<span class="don-goi ${can ? 'can' : mau}">${chu}</span>`}${g.luc ? html`<small class="cat" title="${[g.boi, g.ghi].filter(Boolean).join(': ')}">${lucGon(g.luc)}</small>` : ''}${App.nhanXn?.(d) ?? ''}`;
  };
  const coGoi = d => !!d.goi && ((d.goi.tt || 'chua') !== 'chua' || d.status === 'Chờ giao');
  const oSale = d => d.sale_chot || d.user_name || d.pos?.nv || '';
  /* Thẻ trên điện thoại chỉ có một dòng tin, việc gấp đứng trước. Thêm loại cảnh báo mới thì thêm vào đây */
  const tinGon = d => {
    const doi = ['Chờ giao', 'Đang giao'].includes(d.status) && !d.pos?.de_so, can = c => html`<b class="qua-han">${c}</b>`, goi = d.goi?.tt || '';
    return [
      vuongGiao(d) && can(vuongGiao(d)), doi && d.eta && d.eta < homNay() && can(hanChu(d.eta)),
      !d.ty_le_hoan && (d.canh_bao ? can(chuCanh(d.canh_bao)) : d.so_hoan && can(App.chuSoHoan(d.so_hoan))), d.hay_huy && can(`Đã hủy ${fmt.so(d.hay_huy)} đơn`),
      d.no_hang?.co && html`<b class="don-no">Nợ hàng${d.no_hang.hen ? `, hẹn ${ngayGon(d.no_hang.hen)}` : ''}</b>`,
      goi && goi !== 'chua' ? GOI[goi]?.[0] || d.goi.ten : goi && d.status === 'Chờ giao' && 'Chưa gọi', DUNG.includes(d.status) && d.reason, d.pos?.buoc && buocPos(d.pos),
      doi && d.eta >= homNay() && `Hẹn ${ngayGon(d.eta)}${henTam(d)}`, d.status === 'Giao thành công' && d.delivered && `Nhận ${ngayGon(d.delivered)}`,
    ].filter(Boolean).slice(0, 2);
  };
  const dong = d => {
    const ke = viecKe(d), sale = oSale(d);
    return html`<tr data-id="${d.id}">
      <td class="dau-the don-khach"><div class="co-dd">${coLoat() ? html`<label class="don-chon"><input type="checkbox" data-chon aria-label="Chọn đơn #${d.id}"></label>` : ''}${ddKhach(d)}<div><span class="don-ten-o">${tenGoi(html`<button type="button" class="don-chu cat" data-xem title="Xem đơn #${d.id}">${d.name}</button>`, d.phone, goiAi(d))}</span><small class="so">${soMang(d.phone, goiAi(d))}${d.dnc ? html` · <span class="qua-han">Không liên hệ</span>` : ''}</small><small class="so don-ma-o">${oHang(d)}<span title="${d.nguon in tenNguon() ? `Mã ở ${tenNguon()[d.nguon]}: ${d.ma_ngoai}` : ''}">#${d.id}, ${d.pos ? lucGon(d.created) : ngayGon(d.created)}</span></small>${oCanh(d)}${oHuy(d)}</div></div></td>
      <td class="ca-dong don-sp"><div class="don-sp-o">${anhDon(d)}<div>${d.loai === 'Đổi' ? html`<span class="tt don-doi">Đổi hàng</span> ` : ''}${spGon(d) ? html`<span class="don-hang-chu" title="${spGon(d)}">${spGon(d).replace(/ x(?=\d)/g, '\u00a0x')}</span>` : d.pos ? '' : html`<span class="mo don-hang-chu">${d.note || 'Chưa rõ sản phẩm'}</span>`}${d.pos ? spPos(d, d.pos) : ''}${oThe(d)}<small class="don-tin cat">${nhanPos(d)}${tinGon(d).map((t, i) => html`${i ? ' · ' : ''}${t}`)}</small><div class="don-xn-hep">${App.nhanXnHep?.(d) ?? ''}</div></div></div></td>
      <td class="don-nguon" data-nhan="Nguồn">${oNguon(d)}</td>
      <td class="so don-hoan-o ${d.ty_le_hoan ? '' : 'trong-o'}" data-nhan="Tỷ lệ hoàn">${oHoan(d.ty_le_hoan)}</td>
      <td class="phai-chu so don-tien-o" data-nhan="Thu COD">${oTien(d)}</td>
      <td class="so don-giao" data-nhan="Giao hàng">${oGiao(d)}</td>
      <td class="goc-the">${nhanDon(d)}${coGoi(d) ? html`<div class="don-goi-hep">${oGoi(d)}</div>` : ''}${oNo(d)}${d.pos?.buoc ? html`<small class="don-buoc-o">${buocPos(d.pos)}</small>` : d.pos?.giao_lai && d.status === 'Đang giao' ? html`<small>Đang giao lại</small>` : ''}${vuongGiao(d) && d.muc !== 've' ? html`<small class="qua-han don-vuong">${vuongGiao(d)}</small>` : d.reason && !(d.pos && !d.pos.ly_do_hoan) ? html`<small class="don-lydo cat" title="${d.reason}">${d.reason}</small>` : ''}${theKhac(d).length ? html`<small class="don-lydo cat" title="Thẻ ở POS Cake: ${d.pos.the.join(', ')}">${theKhac(d).join(', ')}</small>` : ''}</td>
      <td class="don-goi-o" data-nhan="Gọi xác nhận">${oGoi(d)}</td>
      <td class="don-nv" data-nhan="Sale chốt">${sale ? html`<span class="cat" title="${sale}${!d.user_name && d.pos?.nv ? ', chưa nối với tài khoản CRM' : ''}">${sale}</span>` : '–'}</td>
      <td class="ca-dong don-o-nut">${App.dayKhai?.() ? App.oDay(d) : ''}<div class="don-nut">${ke ? html`<button type="button" class="nut be" data-ke>${ke.ten}</button>` : ''}<button type="button" class="nut-icon" data-menu aria-haspopup="menu" aria-label="Việc khác với đơn #${d.id}" title="Việc khác">${icon('ba_cham')}</button></div></td></tr>`;
  };
  /* Máy chủ gửi "hang" là hạng khách và "the" là thẻ đơn; đổi tên để khỏi lẫn với chuỗi sản phẩm d.hang có sẵn */
  const chuan = d => { if (d.hang && typeof d.hang === 'object') { d.hang_kh = d.hang; d.hang = d.hang_sp ?? (d.dong || []).map(x => `${[x.ten || x.ma, x.mau_sac, x.size].filter(Boolean).join(' ')} x${x.so_luong}`).join(', '); } else if (d.hang_khach) d.hang_kh = d.hang_khach; if (Array.isArray(d.the)) d.the_don = d.the; return d; };

  /* ---------- Gọi xác nhận, đánh dấu ---------- */
  const ghiGoi = (d, tt, ghi, xong) => App.lam(null, async () => {
    const r = await api.post('/api/don/goi', { id: d.id, tt, ghi });
    d.goi = r?.goi || { tt, ten: GOI[tt][0], lan: tt === 'chua' ? 0 : (d.goi?.lan || 0) + 1, luc: new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 19), boi: App.me.name, ghi };
    if (r?.rui_ro_gui) d.rui_ro_gui = r.rui_ro_gui;
    d.xn = r?.xn;
  }, `Đơn #${d.id}: ${GOI[tt][0].toLowerCase()}`).then(ok => { if (ok) xong(d); });
  const hopGoi = (d, tt, xong) => App.modal({
    tieuDe: `${GOI[tt][0]}, đơn #${d.id}`, rong: 'nho', than: o('Ghi chú', html`<input name="ghi" maxlength="300" autocomplete="off" placeholder="${tt === 'hen_lai' ? 'Hẹn gọi lại lúc mấy giờ' : 'Khách nói gì'}">`),
    luu: async (dl, dlg) => { khiDong(dlg, () => ghiGoi(d, tt, dl.ghi || '', xong)); },
  });
  const menuGoi = (nut, d, xong) => App.menu(nut, [...Object.keys(HINH_GOI).map(k => ({ ten: GOI[k][0], icon: HINH_GOI[k], do: k === 'khach_huy', dang: d.goi?.tt === k, lam: () => k === 'hen_lai' || k === 'khach_huy' ? hopGoi(d, k, xong) : ghiGoi(d, k, '', xong) })),
    d.goi?.tt && d.goi.tt !== 'chua' && { ten: 'Bỏ kết quả, coi như chưa gọi', icon: 'lui', lam: () => ghiGoi(d, 'chua', '', xong) }]);
  const danhDauDon = (d, xong) => {
    const co = new Set((d.the_don || []).map(x => x.ma)), tuPos = new Set((d.the_don || []).filter(x => x.pos).map(x => x.ma)), n = d.no_hang || {}, choNo = d.status === 'Chờ giao';
    App.modal({
      tieuDe: `Đánh dấu đơn #${d.id}`, rong: 'nho', than: html`<div class="luoi mot"><div class="o"><span>Thẻ</span><div class="cac-chon don-chip-the">${Object.entries(THE).map(([k, v]) => html`<label class="the-chon"><input type="checkbox" name="the_${k}" ${co.has(k) ? 'checked' : ''} ${tuPos.has(k) ? 'disabled' : ''}><span title="${tuPos.has(k) ? 'Thẻ này đến từ nơi bán, sửa ở nơi bán' : ''}">${v}</span></label>`)}</div></div>
        ${o('Nguồn đơn', chon('kenh', Object.entries(KENH), d.kenh === 'chua_ro' ? '' : d.kenh, { rong: 'Chưa rõ' }))}
        <label class="kiem" ${choNo ? '' : 'hidden'}><input type="checkbox" name="no_hang" ${n.co ? 'checked' : ''}>Đang nợ hàng, chưa gửi đi ngay được</label>
        <div class="luoi mot" data-no ${n.co ? '' : 'hidden'}>${o('Thiếu gì', html`<input name="no_ghi" maxlength="200" autocomplete="off" value="${n.ghi || ''}" placeholder="Mã, màu, size đang hết">`)}${o('Hẹn có hàng', oNgay('no_hen', n.hen || '', { min: homNay() }))}</div>
        ${App.donPos(d) || d.pos ? html`<p class="mo nho-chu">Đánh dấu ở đây chỉ nằm trong CRM, không đổi thẻ bên POS Cake.</p>` : ''}</div>`,
      mo: dlg => on(dlg, 'change', '[name=no_hang]', i => { $('[data-no]', dlg).hidden = !i.checked; }),
      luu: async (dl, dlg) => {
        const no = $('[name=no_hang]', dlg).checked, du = { id: d.id, the: Object.keys(THE).filter(k => $(`[name=the_${k}]`, dlg).checked), ...(choNo ? { no_hang: no, no_ghi: no ? dl.no_ghi || '' : '', no_hen: no ? dl.no_hen || '' : '' } : {}) };
        if ((dl.kenh || 'chua_ro') !== (d.kenh || 'chua_ro')) du.kenh = dl.kenh || '';
        await api.post('/api/don/danh_dau', du); App.toast(`Đã đánh dấu đơn #${d.id}`); khiDong(dlg, xong);
      },
    });
  };

  /* Nút ẩn, xem phần biểu đồ đầu màn, dùng chung cho các màn Đơn và kho. Máy tính nhớ lựa chọn, điện thoại mặc định thu gọn. mac: hàm trả lời lúc đầu có mở không */
  App.gapHinh = (khoa, mac = () => true) => {
    let mo; const mo_ = () => mo ??= !dienThoai() && (nho.lay(khoa) ? nho.lay(khoa) === '1' : mac());
    return { mo: mo_, doi: () => { mo = !mo_(); if (!dienThoai()) nho.dat(khoa, mo ? '1' : '0'); }, nut: () => html`<button type="button" class="nut gap-hinh" data-gap aria-expanded="${String(mo_())}" title="${mo_() ? 'Ẩn' : 'Xem'} biểu đồ">${icon('bieudo')}<span>${mo_() ? 'Ẩn' : 'Xem'} biểu đồ</span></button>` };
  };
  /* Dòng chảy của đơn: màu, biểu tượng từng mục. Bốn mục đầu là đường đi thuận của một đơn nên có mũi tên nối */
  const CHAY = { '': ['xanh', 'don'], cho: ['vang', 'hop'], van_chuyen: ['troi', 'xe'], giao: ['ngoc', 'nguoi'], xong: ['la', 'xong'], van_de: ['do', 'canh'], ve: ['cam', 'lui'], phan: ['tim', 'lui'], doi: ['hong', 'hai_chieu'], hoan: ['do', 'kho'], huy: ['xam', 'dong'], de_so: ['xam', 'goi'] };
  const oChay = (k, ten, so, tong, dang, giai, gan) => html`<button type="button" class="tm-${CHAY[k][0]} ${so ? '' : 'khong'} ${['cho', 'van_chuyen', 'giao'].includes(k) ? 'noi' : ''}" ${gan} title="${giai}" aria-pressed="${String(dang)}"><i>${icon(CHAY[k][1])}</i><b class="so">${fmt.so(so)}</b><span>${ten}</span><em style="--c:${k && tong ? Math.min(100, so / tong * 100).toFixed(1) : 0}%"></em></button>`;
  const NGAN = { cho: 'Chờ chuyển', van_chuyen: 'Vận chuyển', giao: 'Giao hàng', van_de: 'Vấn đề', ve: 'Chuyển hoàn' };
  const gapDon = App.gapHinh('don-hinh', () => App.co('xem_het'));

  App.page('don', {
    ten: 'Đơn hàng', icon: 'don',
    async render(el, q) {
      const coNV = App.co('xem_het'), so = (s, mac) => /^[1-9]\d{0,6}$/.test(s || '') ? +s : mac;
      const loc = {
        khach: so(q.khach, ''), status: q.status in MUC ? q.status : MUC_CU[q.status] || '', loc: LOC.includes(q.loc) || coPos() && (LOC_POS.includes(q.loc) || /^buoc_(\d+|khac)$/.test(q.loc)) ? q.loc : '', q: q.q || (so(q.khach, '') ? '' : q.khach) || '',
        owner: coNV ? maSale(q.owner) : '', cua_hang: q.cua_hang || '',
        kenh: q.kenh || '', page: q.page || '', ma_sp: q.ma_sp || '', goi: q.goi in GOI ? q.goi : '', the: q.the in THE ? q.the : '', hang: q.hang || '', mang: ['viettel', 'vina', 'mobi', 'khac'].includes(q.mang) ? q.mang : '', no: q.no === '1' ? '1' : '', canh: q.canh === '1' ? '1' : '', rui_ro: ['co', 'bom', 'hoan', 'huy'].includes(q.rui_ro) ? q.rui_ro : '', ngay_theo: q.ngay_theo === 'di' ? 'di' : '', xep: XEP.includes(q.xep) ? q.xep : '', giam: q.giam === '0' ? '0' : '', ky: '', tu: '', den: '', trang: so(q.trang, 1), moi: soDong(),
      };
      /* 'het' = mọi ngày. Đường dẫn tới đơn của một khách, một đơn, một trạng thái hay việc cần xử lý mà không nói kỳ thì xem mọi ngày, còn lại là Hôm nay */
      const kyMac = l => l.khach || l.q || l.status || l.loc ? 'het' : ky.MD;
      if (q.ky === 'het') loc.ky = 'het';
      else [loc.ky, loc.tu, loc.den] = !q.ky && kyMac(loc) === 'het' ? ['het', '', ''] : ky.doc(q);
      let ds = [], luot = 0, khach = null, canLam = {}, cuoi = null, kyTruoc = null, tong = 0, chonNhieu = false, lm = null, henDay = 0, lanDay = 0;
      const PHU = ['kenh', 'page', 'ma_sp', 'goi', 'the', 'hang', 'no', 'canh', 'rui_ro', 'mang']; /* lọc theo dữ liệu mới, máy chủ cũ không có thì tự ẩn */
      const thamSo = () => { const { tu, den } = loc.ky === 'het' ? { tu: '', den: '' } : loc; return { ...Object.fromEntries(['khach', 'status', 'loc', 'q', 'owner', 'cua_hang', ...PHU, 'ngay_theo', 'xep', 'giam'].map(k => [k, loc[k]]).filter(([k, v]) => v !== '' || !PHU.includes(k) && !['ngay_theo', 'xep', 'giam'].includes(k))), tu, den }; };
      const chonDon = new Map(); /* id đơn đang chọn -> trạng thái đang thấy */
      const duong = (them = {}) => {
        const l = { ...loc, ...them }; delete l.moi;
        if (l.ky !== 'chon') l.tu = l.den = '';
        if (l.ky === kyMac(l)) l.ky = '';
        if (l.trang === 1) l.trang = '';
        const p = new URLSearchParams(Object.entries(l).filter(([, v]) => v !== '')).toString();
        return '#don' + (p ? '?' + p : '');
      };
      const cat = moi => { const h = duong(); if (h !== (location.hash || '#don')) history[moi ? 'pushState' : 'replaceState'](null, '', h); };
      /* Hàng lọc chính: ngày, tìm, sale, Page, nhà mạng, Thêm lọc. Điện thoại: ngày, nút Lọc, ô tìm; các ô chọn nằm trong tấm lọc */
      const tenLoc = (k, x) => k === 'page' ? App.tenPage(x.ten, x.ma) : x.ten;
      const chonMoi = (k, lop = '') => { const ds1 = (lm?.[k] || []).filter(x => x.so || x.ma === loc[k]); return ds1.length > 1 || loc[k] ? html`<select name="${k}" class="${lop} ${loc[k] ? 'dang-loc' : ''}" aria-label="${NHAN_MOI[k]}"><option value="">${LOC_MOI[k]}</option>${ds1.map(x => html`<option value="${x.ma}" ${k === 'page' ? html`title="${x.ten}"` : ''} ${String(x.ma) === loc[k] ? 'selected' : ''}>${tenLoc(k, x)} (${fmt.so(x.so)})</option>`)}</select>` : ''; };
      const oMa = App.locMa(() => loc.ma_sp, ma_sp => doi({ ma_sp }, false));
      const veKy = () => {
        const giu = $('.don-loc', el), o1 = document.activeElement, cu = giu.contains(o1) && o1.name ? `${o1.closest('.don-them') ? '.don-them ' : ''}[name="${o1.name}"]` : giu.contains(o1) && o1.closest('.don-ky') ? '.don-ky .ky-gon' : '';
        ve($('.don-ky', el), thanhKy(loc.ky, loc.tu, loc.den, { het: true }));
        const oOwner = lop => coNV && !loc.khach ? chon('owner', dsNguoi(loc.owner), loc.owner, { rong: 'Tất cả nhân viên', nhan: 'Nhân viên', lop: `${lop} ${loc.owner ? 'dang-loc' : ''}` }) : '';
        const oTheo = lop => lm ? chon('ngay_theo', [['di', 'Ngày đi đơn']], loc.ngay_theo, { rong: 'Ngày lên đơn', nhan: 'Tính ngày theo', lop }) : '';
        /* Hàng lọc chính chỉ giữ ô hay dùng. Mã SP nằm trong Thêm lọc, có ô Page thì Nguồn khách cũng vào đó. Tình trạng đơn chọn ở hàng ô bên dưới */
        const coPage = !!chonMoi('page');
        const cuaHang = (App.meta.cua_hang || []).length > 1 && !loc.khach ? chon('cua_hang', App.meta.cua_hang, loc.cua_hang, { rong: coPos() ? 'Tất cả nơi lên đơn' : 'Tất cả cửa hàng', nhan: coPos() ? 'Nơi lên đơn' : 'Cửa hàng', lop: loc.cua_hang && 'dang-loc' }) : '';
        ve($('.don-theo', el), oTheo('')); ve($('.don-chinh', el), html`${oOwner('')}${chonMoi('page')}${chonMoi('mang')}${coPage ? '' : chonMoi('kenh')}`);
        const PHU_LOC = ['ma_sp', ...(coPage ? ['kenh'] : []), 'rui_ro', 'goi', 'the', 'hang'], them = PHU_LOC.map(k => k === 'ma_sp' ? oMa.ve(lm?.ma_sp || []) : chonMoi(k)), dtThem = html`${oTheo('chi-dt')}${oOwner('chi-dt')}${chonMoi('page', 'chi-dt')}${chonMoi('mang', 'chi-dt')}${coPage ? '' : chonMoi('kenh', 'chi-dt')}`, soThem = [...PHU_LOC, 'cua_hang'].filter(k => loc[k]).length, soDt = soThem + [loc.ngay_theo, loc.owner, loc.page, loc.mang, !coPage && loc.kenh].filter(Boolean).length;
        oMa.truoc($('.don-them', el));
        ve($('.don-them', el), html`<h2>Lọc đơn hàng</h2>${dtThem}${them}${cuaHang}<div class="phan-trang chi-dt">${chon('moi', [10, 20, 50, 100].map(i => [i, `${i} đơn mỗi trang`]), loc.moi, { nhan: 'Số đơn mỗi trang' })}</div><div class="don-them-duoi"><button type="button" class="nut be phu" data-xoa-loc>Bỏ lọc</button>${App.co('xuat_bc') ? html`<button type="button" class="nut be phu chi-dt" data-xuat-don>Xuất Excel</button>` : ''}<button type="button" class="nut be chinh" data-xong-loc>Xong</button></div>`); oMa.sau($('.don-them', el));
        const nt = $('[data-them-loc]', el); nt.hidden = !them.some(x => x) && !cuaHang && !`${dtThem}`.trim(); nt.classList.toggle('chi-dt', !them.some(x => x) && !cuaHang);
        ve(nt, html`${icon('loc')}<span>Thêm lọc</span>${soThem ? html`<em class="don-du">${soThem}</em>` : ''}${soDt ? html`<em class="don-gon">${soDt}</em>` : ''}`); nt.classList.toggle('dang-loc', !!soDt);
        /* Điều kiện đang lọc: bấm thẻ nào bỏ thẻ đó. Việc cần làm đã sáng ở hàng dưới nên không lặp lại */
        const ten1 = k => k === 'owner' ? App.tenNV(loc.owner) : k === 'cua_hang' ? loc.cua_hang : k === 'ngay_theo' ? 'Theo ngày đi đơn' : (m => m && tenLoc(k, m))(lm?.[k]?.find(x => String(x.ma) === loc[k])) || ({ goi: GOI[loc[k]]?.[0], the: THE[loc[k]], kenh: KENH[loc[k]] })[k] || NHAN_MOI[k];
        const dang = ['ngay_theo', 'owner', 'page', 'ma_sp', 'mang', 'kenh', 'rui_ro', 'goi', 'the', 'hang', 'cua_hang'].filter(k => loc[k] && !(k === 'goi' && loc.goi === 'chua') && !(k === 'hang' && loc.hang === 'vip') && !(k === 'rui_ro' && loc.rui_ro === 'co' && loc.status === 'cho'));
        /* Mỗi mã sản phẩm một thẻ để bỏ riêng; chọn nhiều thì gộp một thẻ cho gọn */
        const cacMa = oMa.chon(), tenMa = m => oMa.ten(lm?.ma_sp?.find(x => x.ma === m) || { ten: m });
        const theLoc = dang.flatMap(k => k !== 'ma_sp' ? [[k, ten1(k)]] : cacMa.length > 4 ? [[k, `${cacMa.length} mã sản phẩm`]] : cacMa.map(m => [k, tenMa(m), m]));
        ve($('.don-dang', el), theLoc.map(([k, ten, m]) => html`<button type="button" data-bo="${k}" ${m ? html`data-ma="${m}"` : ''} aria-label="Bỏ lọc ${ten}">${ten}${icon('dong')}</button>`));
        if (cu) $(cu, giu)?.focus({ preventScroll: true });
      };
      /* Việc cần làm, một chạm là lọc. Số chưa có thì không hiện nút đó */
      const veNhanh = d => {
        const soCua = (k, ma) => (lm?.[k] || []).find(x => x.ma === ma)?.so ?? (lm?.[k] ? 0 : null);
        const NHANH = [
          ['goi', 'chua', html`Chưa gọi<i class="don-du"> xác nhận</i>`, soCua('goi', 'chua'), 'cho', 'goi', 'Đơn chưa ghi kết quả gọi xác nhận'],
          ['no', '1', 'Nợ hàng', lm?.no ?? null, 'cho', 'kho', 'Đơn chờ hàng, chưa gửi được'],
          ['loc', 'chua_thu', 'Cần thu', canLam.chua_thu, 'cho', 'tien', `COD đã giao chưa thu về, hoặc chuyển khoản chưa vào. ${coNV ? '' : 'Đơn bạn bán. '}Tính mọi ngày`, canLam.tien_chua_thu],
          ['loc', 'cho_ck', 'Chờ xác nhận chuyển khoản', canLam.cho_ck ?? null, 'cho', 'tien', `Đơn chuyển khoản còn chờ xác nhận ở POS Cake, chưa cộng doanh số nên không nằm trong Cần thu. ${coNV ? '' : 'Đơn bạn bán. '}Tính mọi ngày`, canLam.tien_cho_ck],
          ['loc', 'tre', 'Trễ hẹn' + (coPos() ? UOC : ''), canLam.tre, 'do', 'lich', 'Quá ngày hẹn mà khách chưa nhận. Tính mọi ngày'],
          ['loc', 'giao_vuong', 'Giao vướng', coPos() ? canLam.giao_vuong : null, 'do', 'xe', 'Giao chưa được hoặc đang quay về, gọi khách ngay. Tính mọi ngày'],
          lm?.rui_ro ? ['rui_ro', 'co', html`<i class="don-du">Khách </i>bom, hoàn`, canLam.rui_ro, 'do', 'canh', 'Khách bom, hoàn: đơn chưa gửi của khách từng hoàn, hay hủy, bị POS Cake báo xấu. Nên xin cọc. Tính mọi ngày'] : ['loc', 'so_hoan', 'SĐT từng hoàn', coPos() ? canLam.so_hoan : null, 'do', 'canh', 'Đơn chưa gửi của số từng hoàn hàng. Tính mọi ngày'],
          ['hang', 'vip', html`<i class="don-du">Khách </i>VIP`, lm?.hang?.some(x => x.ma === 'vip') ? soCua('hang', 'vip') : null, 'vip', 'sao', 'Khách mua nhiều đơn hoặc nhiều tiền'],
        ].filter(x => loc[x[0]] === x[1] || x[3] != null && (x[3] > 0 || x[0] === 'goi' || x[0] === 'rui_ro' || x[1] === 'chua_thu')); /* không có việc gì thì khỏi hiện nút */
        ve($('.don-dt', el), html`<div title="Cùng cách tính với Dashboard và Báo cáo. Không tính ${fmt.so(d.tinh.huy)} đơn hủy, ${fmt.so(d.tinh.hoan)} đơn hoàn, đơn cũ nhập từ tệp${d.tinh.doi ? `; ${fmt.so(d.tinh.doi)} đơn đổi chỉ góp tiền thu thêm, không đếm là đơn` : ''}. ${coNV ? 'Lọc theo người bán' : d.tinh_theo === 'ban' ? 'Doanh thu tính theo đơn bạn bán. Danh sách bên dưới là đơn của khách bạn đang phụ trách, nên số dòng có thể khác' : 'Cộng đúng các đơn đang hiện trong danh sách, kể cả đơn người khác bán cho khách của bạn'}"><span>${coNV ? 'Doanh thu' : d.tinh_theo === 'ban' ? 'Doanh thu bạn bán' : 'Tiền các đơn đang hiện'}</span><b class="so" title="${fmt.tien(d.tinh.doanh_thu)}" data-du>${BD.tienThe(d.tinh.doanh_thu)}</b><small>${loc.loc === 'de_so' ? `${fmt.so(d.tong)} lượt để lại số` : `${fmt.so(d.tinh.so_don)} đơn`}${loc.loc !== 'de_so' && d.tinh.cu ? html`, <i class="don-du">chưa gồm </i>${fmt.so(d.tinh.cu)} đơn cũ` : ''}</small></div>${coLoat() && !loc.khach ? html`<button type="button" class="nut don-bat-chon" data-chon-nhieu aria-label="Chọn nhiều đơn">Chọn</button>` : ''}${App.co('xuat_bc') && d.tong ? html`<button type="button" class="nut don-du" data-xuat-don>${icon('tai')}Xuất Excel</button>` : ''}`);
        ve($('.don-viec', el), html`${NHANH.map(([k, v, ten, n, mau, hinh, giai, tien]) => html`<button type="button" class="${mau} ${n ? '' : 'khong'}" data-nhanh="${k}" data-gt="${v}" aria-pressed="${String(loc[k] === v && (k !== 'rui_ro' || loc.status === 'cho'))}" title="${giai}. Bấm để lọc">${hinh === 'sao' ? SAO : icon(hinh)}<span>${ten}</span><b class="so">${fmt.so(n || 0)}</b>${tien ? html`<small class="so">${BD.tienGon(tien)}</small>` : ''}</button>`)}`);
      };

      /* Phần hình: tiền 14 ngày, đơn chưa xong đang dồn ở chặng nào, đơn đến từ đâu */
      const veHinh = d => {
        const h = d.hinh, mo = gapDon.mo() && !!h, coTien = mo && (d.tinh.doanh_thu || h.ngay.some(x => x.tien)); el.classList.toggle('co-hinh', !!coTien);
        const nutGap = $('[data-gap]', el); if (nutGap) { const dung = nutGap === document.activeElement; nutGap.outerHTML = String(gapDon.nut()); if (dung) $('[data-gap]', el).focus({ preventScroll: true }); }
        if (!mo) return ve($('.don-hinh', el), '');
        const max = Math.max(1, ...h.ket.map(x => x.so)), kenh = (lm?.kenh || []).filter(x => x.so_don || x.tien || x.ma === loc.kenh), chuKy = loc.ky === 'het' ? 'mọi ngày' : ky.chu(loc.tu, loc.den).toLowerCase();
        ve($('.don-hinh', el), Tam.luoi([
          coTien && Tam.tien({ ten: coNV ? 'Doanh thu' : d.tinh_theo === 'ban' ? 'Doanh thu bạn bán' : 'Tiền các đơn đang hiện', so: html`<span title="${fmt.tien(d.tinh.doanh_thu)}" data-du>${BD.tienThe(d.tinh.doanh_thu)}</span>`, phu: html`${fmt.so(d.tinh.so_don)} đơn, ${chuKy}<br>Cột: 14 ngày gần nhất, mọi nguồn${coNV || d.tinh_theo === 'ban' ? '' : ', đơn bạn bán'}`, cot: h.ngay.map(x => ({ nhan: fmt.ngayNgan(x.ngay), so: x.tien, chu: `${fmt.tien(x.tien)}, ${fmt.so(x.so)} đơn` })) }),
          h.ket.some(x => x.so) && Tam.the({ icon: 'xe', ten: 'Đơn chưa xong đang ở đâu', phu: 'mọi ngày' }, html`<div class="don-ket">${h.ket.map(x => html`<button type="button" class="tm-${CHAY[x.muc][0]}" data-ket="${x.muc}" aria-pressed="${String(loc.status === x.muc && loc.ky === 'het')}" title="${GIAI_MUC[x.muc]}. ${fmt.so(x.so)} đơn, ${fmt.so(x.tre)} đơn trễ hẹn"><span class="so"><b>${fmt.so(x.so)}</b>${x.tre ? html` <em>${fmt.so(x.tre)} trễ${coPos() ? UOC : ''}</em>` : ''}</span><i style="--c:${(x.so / max).toFixed(3)};--t:${x.so ? (x.tre / x.so * 100).toFixed(1) : 0}%"></i><small>${NGAN[x.muc]}</small></button>`)}</div>`),
          kenh.length > 1 ? Tam.dai({ icon: 'loa', ten: 'Đơn đến từ đâu', phu: chuKy, thuoc: 'data-kenh-hinh', dang: loc.kenh, nhieu: 6, ds: kenh.map(x => ({ khoa: x.ma, ten: x.ten, nhan: App.oNguon(x.ten, { ma: x.ma }), so: x.so_don, giai: `${x.ten}: ${fmt.tien(x.tien)}, ${fmt.so(x.so_don)} đơn. Không tính đơn hủy, hoàn. Bấm để lọc`, chu: html`${BD.tienThe(x.tien)}<small>${fmt.so(x.so_don)} đơn</small>` })) }) : '',
        ]));
      };

      const tai = async () => {
        const l = ++luot;
        const d = await App.nap($('.don-kq', el), () => api.get('/api/don', { ...thamSo(), trang: loc.trang, moi_trang: loc.moi, ...(gapDon.mo() && !loc.khach ? { hinh: 1 } : {}) }));
        if (l !== luot) return;
        ds = d.ds.map(chuan); lm = d.loc_moi || null; if (lm?.page) App.datPage(lm.page.map(p => p.ten)); cuoi = d; khach = d.khach; if (!loc.khach) App.nguonSo($('.don-loc', el), loc.tu, loc.den); canLam = d.can_lam; tong = d.tong; chonDon.clear();
        if (loc.trang !== d.trang) { loc.trang = d.trang; cat(); }
        const dangLoc = !!(loc.owner || loc.cua_hang || loc.q || loc.loc && loc.loc !== 'de_so' || PHU.some(k => loc[k])), tatCa = Object.values(d.muc).reduce((a, b) => a + b, 0);
        veKy(); veNhanh(d); veHinh(d);
        if (loc.no && !loc.khach || $('[data-bao-no]', el)) App.baoNo(el, { bat: !!loc.no && !loc.khach, loc: { ...thamSo(), ma_sp: '' }, ma: oMa.chon(), ky: loc.ky === 'het' ? 'mọi ngày' : ky.chu(loc.tu, loc.den).toLowerCase(), doiMa: ma_sp => doi({ ma_sp }), hetNgay: loc.ky === 'het' ? null : () => doiKy('het') }); /* báo cáo nợ hàng, chỉ khi đang lọc Nợ hàng */
        /* Đơn chờ giao đang ở bước nào bên POS Cake, mọi ngày. Chỉ hiện bước có đơn */
        const buoc = canLam.buoc || [];
        ve($('.don-cho', el), !buoc.length || loc.rui_ro || !(loc.status === 'cho' || /^buoc_/.test(loc.loc)) ? '' : html`<b>Đang ở bước</b><div class="tab" role="group" aria-label="Đơn chờ giao theo bước ở POS Cake, mọi ngày">${buoc.map(b => html`<button type="button" data-buoc="buoc_${b.ma}" aria-pressed="${String(loc.loc === `buoc_${b.ma}`)}" title="${b.lau ? `${b.lau} đơn đứng ở bước này từ ${DUNG_LAU} ngày` : 'Đơn mọi ngày. Bấm để lọc'}">${b.ten} ${dem(b.so)}${b.lau ? html` <span class="qua-han">${fmt.so(b.lau)} đứng lâu</span>` : ''}</button>`)}</div>`);
        ve($('.don-chay', el), ['', ...Object.keys(MUC)].map(t => oChay(t, t ? MUC[t][0] : 'Tất cả', t ? d.muc[t] : tatCa, tatCa, loc.loc !== 'de_so' && loc.status === t, GIAI_MUC[t] || 'Mọi đơn, mọi mục', html`data-tt="${t}"`)).concat(App.oDon ? App.oDon.ve($('.don-chay', el)) : [],
          d.de_so != null ? oChay('de_so', 'Để lại số', d.de_so, 0, loc.loc === 'de_so', 'Khách để lại số mà chưa mua: đơn ở POS Cake chưa có sản phẩm, đang chờ hoặc đã hủy', html`data-de-so`) : []));
        App.oDon?.tai($('.don-chay', el), thamSo()); /* ô riêng của dự án, đứng sau ô Đã hủy, tự lấy số */
        /* Điện thoại: tab đang chọn nằm khuất thì cuộn tới */
        requestAnimationFrame(() => { for (const t of $$('.don-chay, .don-viec', el)) { const b = $('[aria-pressed=true]', t); if (b) t.scrollLeft += b.getBoundingClientRect().left - t.getBoundingClientRect().left - (t.clientWidth - b.offsetWidth) / 2; } });
        const mocKy = loc.ky === 'nay' ? 'Hôm nay' : loc.ky === 'qua' ? 'Hôm qua' : `Từ ${fmt.ngay(loc.tu)} đến ${fmt.ngay(loc.den)}`, chiKy = !dangLoc && !loc.status && !loc.khach;
        const nutKy = html`<div class="nhom-nut don-trong-nut">${loc.ky === 'thang' ? '' : html`<button type="button" class="nut" data-xem-ky="thang">Xem Tháng này</button>`}${chiKy && canLam.cho_giao ? html`<button type="button" class="nut" data-xem-cho>Đơn chờ chuyển hàng ${dem(canLam.cho_giao)}</button>` : html`<button type="button" class="nut" data-xem-ky="het">Xem mọi ngày</button>`}${dangLoc ? html`<button type="button" class="nut" data-xoa-loc>Bỏ lọc</button>` : ''}</div>`;
        /* Cần thu đếm đơn mình bán, danh sách chỉ mở đơn của khách mình phụ trách: nói rõ phần chênh để hai số khớp */
        const cn = d.chua_thu_ban, cauThu = cn && (cn.khac || cn.nguoi_khac) ? [`Bạn bán ${fmt.so(cn.so)} đơn ${loc.loc === 'cho_ck' ? 'chờ xác nhận chuyển khoản' : 'chưa thu'}.`, cn.khac && `${fmt.so(cn.khac)} đơn bạn bán nay do người khác phụ trách, ${fmt.tien(cn.tien_khac)}, không mở được ở đây.`, cn.nguoi_khac && `Danh sách có ${fmt.so(cn.nguoi_khac)} đơn người khác bán, khách nay do bạn phụ trách.`].filter(Boolean).join(' ') : '';
        const rong = loc.ky !== 'het' ? trong(chiKy ? `${mocKy} chưa có đơn nào` : `${mocKy} không có đơn nào khớp`, chiKy ? loc.ngay_theo ? 'Đang xem theo ngày đi đơn.' : 'Đơn được xếp theo ngày tạo.' : 'Thử xem khoảng ngày rộng hơn hoặc đổi trạng thái.', nutKy)
          : loc.loc === 'tre' && !loc.status ? trong('Không có đơn nào trễ hẹn') : loc.loc === 'chua_thu' && !loc.status ? trong(cn?.khac ? 'Không có đơn chưa thu nào của khách bạn đang phụ trách' : 'Không còn đơn nào chưa thu') : loc.loc === 'cho_ck' && !loc.status ? trong(cn?.khac ? 'Không có đơn chờ xác nhận chuyển khoản nào của khách bạn đang phụ trách' : 'Không có đơn chuyển khoản nào chờ xác nhận')
            : dangLoc || loc.status ? trong('Không có đơn nào khớp', 'Thử đổi trạng thái hoặc bỏ bớt điều kiện lọc.', dangLoc ? html`<button type="button" class="nut" data-xoa-loc>Bỏ lọc</button>` : '')
              : trong(loc.khach ? 'Khách chưa có đơn nào' : 'Chưa có đơn nào', App.lenDon() ? `Bấm Lên đơn để tạo đơn đầu tiên.${App.dayBat() ? ` Đơn lên ở ${App.meta.don_ngoai.ten} cũng tự hiện ở đây.` : ''}` : App.meta.don_ngoai ? `Đơn lên ở ${App.meta.don_ngoai.ten} sẽ tự hiện ở đây.` : '');
        ve($('[data-cho-pt]', el), ds.length ? phanTrang({ tong: d.tong, trang: loc.trang, moi: loc.moi }) : '');
        const thXep = (k, ten) => html`<button type="button" class="don-xep" data-xep="${k}" aria-pressed="${String(loc.xep === k)}" title="Bấm để xếp">${ten}<i aria-hidden="true">${loc.xep === k ? loc.giam === '0' ? '▲' : '▼' : ''}</i></button>`, xepDuoc = !!lm;
        ve($('.don-kq', el), html`${cauThu ? html`<p class="nhac">${icon('canh')}<span>${cauThu}</span></p>` : ''}<div class="bang the">${ds.length ? html`<table><thead><tr><th>${coLoat() ? html`<label class="don-chon"><input type="checkbox" data-chon-trang aria-label="Chọn cả trang"></label>` : ''}Khách${xepDuoc ? html` <span class="don-th-phu">${thXep('so_don', 'Số đơn')}</span>` : ''}</th><th>Sản phẩm</th><th class="don-nguon">Nguồn</th><th class="don-hoan-o">Tỷ lệ hoàn</th><th class="phai-chu">${xepDuoc ? html`${thXep('cod', 'Thu COD')}` : 'Thu COD'}</th><th>${xepDuoc ? thXep('di', 'Giao hàng') : 'Giao hàng'}</th><th>Trạng thái</th><th class="don-goi-o">Gọi xác nhận</th><th class="don-nv">Sale chốt</th><th>${App.dayKhai?.() ? 'Đẩy đơn' : html`<span class="an-chu">Việc tiếp theo</span>`}</th></tr></thead>
          <tbody>${ds.map(dong)}</tbody></table>` : rong}</div>`);
        /* Cột không đơn nào có dữ liệu (dự án chưa nối POS) thì ẩn cho gọn */
        el.classList.toggle('khong-hoan', !ds.some(d => d.ty_le_hoan || d.pos)); el.classList.toggle('khong-goi', !ds.some(d => d.goi)); el.classList.toggle('khong-nguon', !ds.some(d => d.kenh && d.kenh !== 'chua_ro' || d.page_ten || d.quang_cao || d.cua_hang)); el.classList.toggle('khong-sale', !coNV && !ds.some(d => d.sale_chot));
        veLoat(); lanDay = 0; nghePos();
      };
      /* Đơn đang đẩy thì hỏi lại vài giây một lần, chỉ vẽ lại dòng vừa đổi; quá một phút thì thôi, việc vẫn chạy ở máy chủ */
      const nghePos = () => {
        clearTimeout(henDay);
        const cho = App.dayBat() ? ds.filter(d => ['cho', 'dang'].includes(d.day?.tt) || ['cho', 'dang'].includes(d.xn?.tt)).slice(0, 10) : [], l = luot;
        if (cho.length && lanDay++ < 15) henDay = setTimeout(async () => {
          if (!el.isConnected || l !== luot) return;
          if (!document.hidden && !$('dialog[open], .menu:popover-open')) try {
            const { ds: moi } = await api.get('/api/dong-bo/tt', { ids: cho.map(d => d.id).join(',') });
            if (l !== luot) return;
            for (const m of moi) { const d = ds.find(x => x.id === m.id), r = $(`tr[data-id="${m.id}"]`, el); if (!d || !r || JSON.stringify([d.day, d.ma_ngoai, d.xn]) === JSON.stringify([m.day, m.ma_ngoai, m.xn])) continue; Object.assign(d, { xn: undefined }, m); const k = document.createElement('tbody'); ve(k, dong(d)); r.replaceWith(k.firstElementChild); veLoat(); }
          } catch { /* mất mạng: lượt sau hỏi lại */ }
          nghePos();
        }, 4000);
      };
      /* ---- Chọn nhiều đơn ---- */
      const veLoat = () => {
        const n = chonDon.size, bat = n > 0 || chonNhieu, caTrang = ds.length > 0 && ds.every(d => chonDon.has(d.id)), tao = App.co('don_tao');
        el.classList.toggle('dang-chon', bat); el.classList.toggle('thieu-hang', !$('.don-viec', el).offsetHeight && !$('.cho-pt', el).offsetHeight); /* không có hàng lọc nhanh để thay chỗ thì thanh đứng riêng một hàng */
        for (const i of $$('[data-chon]', el)) { const r = i.closest('tr'); i.checked = chonDon.has(+r.dataset.id); r.classList.toggle('duoc-chon', i.checked); }
        const c = $('[data-chon-trang]', el); if (c) { c.checked = caTrang; c.indeterminate = n > 0 && !caTrang; }
        const nut = v => html`<button type="button" class="nut be" data-loat="${v}" ${n ? '' : 'disabled'}>${icon(HINH_LOAT[v])}<span>${TEN_LOAT[v]}</span></button>`;
        ve($('.don-loat', el), !bat ? '' : html`<div class="don-loat-dem"><b>Đã chọn ${dem(n)}</b>
            ${!caTrang ? html`<button type="button" class="don-chu-nut" data-ca-trang>Chọn cả trang</button>` : tong > n && n < 500 ? html`<button type="button" class="don-chu-nut" data-ca-loc>${tong > 500 ? 'Chọn 500 đơn đầu đang lọc' : html`Chọn cả ${dem(tong)} đơn đang lọc`}</button>` : ''}
            <button type="button" class="nut-icon" data-bo-chon aria-label="Bỏ chọn" title="Bỏ chọn">${icon('dong')}</button></div>
          <div class="don-loat-nut">${tao ? (App.dayBat() ? ['gui', 'thu', 'huy'] : ['gui', 'giao', 'thu', 'huy']).map(nut) : ''}${App.co('khach_xuat') || tao && App.co('khach_xoa') ? html`<button type="button" class="nut be" data-loat-khac aria-haspopup="menu" ${n ? '' : 'disabled'}>${icon('ba_cham')}<span>Khác</span></button>` : ''}</div>`);
      };
      const baoLoat = (viec, r, boQua) => {
        const truoc = Object.fromEntries(r.xong.map(o => [o.id, o.status])), hoan = { huy: App.co('don_lui') && !App.dayBat() && 'bo_huy', xoa: App.co('khach_xoa') && 'bo_xoa' }[viec], ids = r.xong.map(o => o.id);
        const h = $('.don-bao', el), viecChu = { gui: 'Đã gửi vận chuyển', giao: 'Đã giao', thu: 'Đã thu tiền', huy: 'Đã hủy', xoa: 'Đã xóa' }[viec];
        chonNhieu = false;
        ve(h, App.veBoQua(boQua));
        if (ids.length) {
          ve(h, html`<div class="nhac tot">${icon('xong')}<div><b>${viecChu} ${dem(ids.length)} đơn</b></div>${hoan ? html`<button type="button" class="nut be" data-hoan>Hoàn tác</button>` : ''}<button type="button" class="nut-icon" data-tat aria-label="Đóng">${icon('dong')}</button></div>${App.veBoQua(boQua)}`);
          on(h.firstElementChild, 'click', '[data-tat]', () => ve(h, ''));
          on(h.firstElementChild, 'click', '[data-hoan]', b => App.lam(b, async () => {
            const k = await api.post('/api/don/loat', { viec: hoan, ids, tu: truoc }); ve(h, ''); App.toast(`Đã khôi phục ${k.xong.length} đơn${k.bo_qua.length ? `, ${k.bo_qua.length} đơn không được: ${k.bo_qua[0].vi}` : ''}`, k.bo_qua.length ? 'loi' : 'ok'); await tai(); App.demViec();
          }));
        }
        tai().catch(e => App.toast(e.message, 'loi')); App.demViec();
      };
      /* moi: thêm một bước vào nút quay lại của trình duyệt */
      const doi = async (them, moi = true) => {
        ve($('.don-bao', el), ''); Object.assign(loc, { trang: 1 }, them); cat(moi);
        veKy();
        const l = luot + 1;
        try { await tai(); } catch (e) { if (l === luot) ve($('.don-kq', el), trong('Chưa tải được đơn hàng', e.message, html`<button type="button" class="nut" data-thu-lai>Thử lại</button>`)); }
      };

      const doiKy = k => { kyTruoc = null; const [tu, den] = k === 'het' ? ['', ''] : ky.khoang(k); return doi({ ky: k, tu, den }); };
      const veKyMac = () => { if (loc.khach) return { ky: 'het', tu: '', den: '' }; const [k, tu, den] = ky.doc({}); return { ky: k, tu, den }; };
      /* Trễ hẹn, chưa thu là việc phải xử lý nên bấm vào là xem ở mọi ngày; bấm lần nữa thì về Hôm nay */
      const locMoi = k => loc.loc === k ? { loc: '', trang: 1, ...veKyMac() } : { loc: k, status: '', q: '', ky: 'het', tu: '', den: '', trang: 1, ...Object.fromEntries(PHU.map(p => [p, ''])) };
      const nutLen = App.lenDon() || lenTat() ? html`<button type="button" class="nut chinh don-len" ${App.lenDon() ? 'data-tao' : 'data-len-tat'} aria-label="Lên đơn">${icon('them')}<span>Lên đơn</span></button>` : '';
      ve(el, html`<div class="dau"><h1>Đơn hàng</h1><div class="don-dt"></div>${nutLen}${loc.khach || dienThoai() ? '' : gapDon.nut()}</div>
        <div class="khoi don-loc"><div class="don-ky"></div><span class="don-theo"></span>${loc.khach ? '' : html`<div class="don-tim-o">${icon('tim')}<input type="search" name="q" class="don-tim" value="${loc.q}" placeholder="Tên, SĐT, mã đơn" title="Tìm trong đơn của mọi ngày" aria-label="Tìm đơn ở mọi ngày" enterkeyhint="search"></div>`}<span class="don-chinh"></span><button type="button" class="nut don-nut-them" data-them-loc aria-label="Lọc đơn hàng" aria-haspopup="dialog" aria-expanded="false"></button><div class="don-them" role="dialog" aria-label="Thêm điều kiện lọc" popover="auto"></div><div class="don-dang"></div></div>
        <div class="don-hinh"></div>
        <div class="don-thanh"><div class="don-chay" role="group" aria-label="Trạng thái đơn"></div>${loc.khach || !dienThoai() ? '' : gapDon.nut()}<div class="don-cho"></div><div class="don-viec" role="group" aria-label="Lọc nhanh việc cần làm"></div><div class="cho-pt" data-cho-pt></div></div>
        <div class="don-loat" role="toolbar" aria-label="Xử lý các đơn đã chọn"></div>
        <div class="don-bao" role="status"></div>
        <div class="don-kq"></div>`);
      el.classList.toggle('di-day', !!App.dayKhai?.());
      veKy();
      await tai();
      if (khach) { ve($('.dau', el), html`<div class="don-ten-khach"><h1>Đơn hàng của ${khach.name}</h1><b class="don-gon">${khach.name}</b></div><div class="don-dt"></div>${nutLen}<a class="nut" href="#don?ky=het">Xem mọi đơn</a>`); veNhanh(cuoi); }

      const cua = n => ds.find(d => d.id === +n.closest('tr').dataset.id);
      const oTimDon = $('.don-tim', el);
      const xoaLoc = () => { if (oTimDon) oTimDon.value = ''; const them = { q: '', owner: '', cua_hang: '', loc: '', ngay_theo: '', ...Object.fromEntries(PHU.map(k => [k, ''])) }; if (kyTruoc) Object.assign(them, kyTruoc); kyTruoc = null; doi(them); };
      /* Tìm một đơn thì tìm ở mọi ngày; xóa chữ tìm thì trở lại kỳ đang xem trước đó */
      on(el, 'input', '.don-tim', tre(i => {
        const chu = i.value.trim(), them = { q: chu };
        if (loc.q === chu) return;
        if (chu && !loc.q && loc.ky !== 'het') { kyTruoc = { ky: loc.ky, tu: loc.tu, den: loc.den }; Object.assign(them, { ky: 'het', tu: '', den: '' }); } else if (!chu && kyTruoc) { Object.assign(them, kyTruoc); kyTruoc = null; }
        doi(them, false);
      }));
      ganKy(el, r => { kyTruoc = null; doi(r); });
      const khung = $('.don-them', el), nutThem = $('[data-them-loc]', el);
      nutThem.popoverTargetElement = khung; /* bấm lại đúng nút thì đóng */
      const datCho = () => { if (dienThoai()) return; const r = nutThem.getBoundingClientRect(); khung.style.left = Math.max(8, r.right - khung.offsetWidth) + 'px'; khung.style.top = Math.max(8, Math.min(r.bottom + 6, innerHeight - khung.offsetHeight - 8)) + 'px'; };
      khung.addEventListener('toggle', e => { const mo = e.newState === 'open'; nutThem.setAttribute('aria-expanded', String(mo)); if (!mo) return khung.removeAttribute('style'); datCho(); });
      khung.addEventListener('toggle', e => { if (e.target !== khung && khung.matches(':popover-open')) datCho(); }, true); /* mở ô mã sản phẩm thì tấm cao thêm: đặt lại để không lọt khỏi màn */
      on(el, 'click', '[data-xong-loc]', () => khung.hidePopover());
      on(el, 'change', '.don-loc select:not([name=moi])', i => doi({ [i.name]: i.name === 'owner' ? maSale(i.value) : i.value }));
      on(el, 'click', '[data-bo]', b => doi({ [b.dataset.bo]: b.dataset.ma ? oMa.chon().filter(m => m !== b.dataset.ma).join(',') : '' }));
      oMa.gan(el);
      on(el, 'click', '[data-nhanh]', b => { const k = b.dataset.nhanh, v = b.dataset.gt; if (k === 'loc') { const them = locMoi(v); if (them.loc && oTimDon) oTimDon.value = ''; kyTruoc = null; return doi(them); } if (k === 'rui_ro') { const bo = loc.rui_ro === 'co' && loc.status === 'cho'; kyTruoc = null; if (oTimDon) oTimDon.value = ''; return doi(bo ? { rui_ro: '', status: '', ...veKyMac() } : { ...locMoi('rui_ro'), loc: '', rui_ro: 'co', status: 'cho' }); } doi({ [k]: loc[k] === v ? '' : v }); });
      on(el, 'click', '[data-xep]', b => { const k = b.dataset.xep; doi(loc.xep !== k ? { xep: k, giam: '' } : loc.giam !== '0' ? { giam: '0' } : { xep: '', giam: '' }, false).then(() => $(`[data-xep="${k}"]`, el)?.focus({ preventScroll: true })); });
      on(el, 'click', '[data-chep-qc]', b => App.chep(String(cua(b).quang_cao), 'Đã chép ID quảng cáo'));
      /* Ghi xong thì chỉ vẽ lại đúng dòng đó, khỏi mất chỗ đang đọc. Đang lọc theo kết quả gọi thì lấy lại danh sách */
      const veDong1 = d => { if (loc.goi) return tai(); const r = $(`tr[data-id="${d.id}"]`, el); if (!r) return; const k = document.createElement('tbody'); ve(k, dong(d)); r.replaceWith(k.firstElementChild); veLoat(); $$(`tr[data-id="${d.id}"] [data-goi]`, el).find(b => b.offsetParent)?.focus({ preventScroll: true }); };
      /* Ghi xong thì số "Chưa gọi xác nhận" đổi theo ngay, không phải tải lại cả bảng; cùng cách đếm với máy chủ */
      const doiSoGoi = (d, ma, n) => { const x = lm?.goi?.find(g => g.ma === (ma || 'chua')); if (x && (x.ma !== 'chua' || d.status === 'Chờ giao')) x.so = Math.max(0, x.so + n); };
      const bamGoi = (b, d) => { const cu = d.goi?.tt; menuGoi(b, d, () => { if (!loc.goi) { doiSoGoi(d, cu, -1); doiSoGoi(d, d.goi?.tt, 1); veNhanh(cuoi); } veDong1(d); lanDay = 0; nghePos(); }); };
      on(el, 'click', '[data-goi]', b => bamGoi(b, cua(b)));
      on(el, 'click', '[data-xuat-don]', () => { $('.don-them', el).hidePopover(); App.xuatDon(thamSo(), tong); });
      on(el, 'click', '[data-xem-ky]', b => doiKy(b.dataset.xemKy));
      on(el, 'click', '[data-xem-cho]', () => doi({ status: 'cho', loc: '', ky: 'het', tu: '', den: '' }));
      on(el, 'click', '[data-xoa-loc]', xoaLoc);
      on(el, 'click', '[data-buoc]', b => { if (oTimDon) oTimDon.value = ''; kyTruoc = null; doi(locMoi(b.dataset.buoc)); });
      on(el, 'click', '[data-tt]', b => doi({ status: b.dataset.tt, ...(loc.loc === 'de_so' ? { loc: '' } : {}) }));
      on(el, 'click', '[data-gap]', () => { gapDon.doi(); if (gapDon.mo()) return tai().catch(e => App.toast(e.message, 'loi')); veHinh(cuoi); });
      on(el, 'click', '[data-ket]', b => { const k = b.dataset.ket, bo = loc.status === k && loc.ky === 'het'; if (oTimDon) oTimDon.value = ''; kyTruoc = null; doi({ status: bo ? '' : k, loc: '', q: '', ...(bo ? veKyMac() : { ky: 'het', tu: '', den: '' }), ...Object.fromEntries(PHU.map(p => [p, ''])) }); });
      on(el, 'click', '[data-kenh-hinh]', b => doi({ kenh: loc.kenh === b.dataset.kenhHinh ? '' : b.dataset.kenhHinh }));
      on(el, 'click', '[data-de-so]', () => doi({ loc: 'de_so', status: '' }));
      on(el, 'click', '[data-trang]', async b => { await doi({ trang: +b.dataset.trang }); $('.don-thanh', el).scrollIntoView({ block: 'start' }); });
      on(el, 'change', '[name=moi]', s => doi({ moi: +s.value }));
      on(el, 'click', '[data-thu-lai]', () => doi({ trang: loc.trang }, false));
      on(el, 'click', '[data-tao]', () => App.taoDon(khach)); on(el, 'click', '[data-len-tat]', () => giaiLenTat(khach));
      const danhDau = (d, co) => { if (co) { if (chonDon.size >= 500) App.toast('Mỗi lượt tối đa 500 đơn', 'loi'); else chonDon.set(d.id, d.status); } else chonDon.delete(d.id); veLoat(); };
      on(el, 'change', '[data-chon]', i => danhDau(cua(i), i.checked));
      on(el, 'change', '[data-chon-trang]', i => { chonDon.clear(); if (i.checked) for (const d of ds) chonDon.set(d.id, d.status); veLoat(); });
      on(el, 'click', '[data-ca-trang]', () => { for (const d of ds) chonDon.set(d.id, d.status); veLoat(); });
      on(el, 'click', '[data-ca-loc]', b => App.lam(b, async () => {
        const n = luot, r = await api.get('/api/don', { ...thamSo(), chi_id: 1 });
        if (n !== luot) return; /* đã đổi bộ lọc trong lúc chờ: bỏ, kẻo chọn cả đơn không còn trên bảng */
        chonDon.clear(); for (const d of r.ds) chonDon.set(d.id, d.status); veLoat();
      }));
      on(el, 'click', '[data-chon-nhieu]', () => { chonNhieu = true; veLoat(); });
      on(el, 'click', '[data-bo-chon]', () => { chonNhieu = false; chonDon.clear(); veLoat(); });
      on(el, 'click', '[data-loat]', b => b.dataset.loat === 'gui' && App.dayBat() ? App.diDon([...chonDon.keys()], () => { chonNhieu = false; lamMoi(); }, b) : App.lam(b, () => lamLoat(b.dataset.loat, chonDon, baoLoat)));
      on(el, 'click', '[data-loat-khac]', b => App.menu(b, [
        App.dayBat() && App.co('don_tao') && { ten: `Đẩy sang ${App.meta.don_ngoai.ten}`, icon: 'len', lam: () => App.dayDon([...chonDon.keys()], () => { chonNhieu = false; lamMoi(); }) },
        App.co('khach_xuat') && { ten: 'Xuất danh sách giao hàng', icon: 'tai', lam: () => App.xuatGiao([...chonDon.keys()]) },
        App.co('don_tao') && App.co('khach_xoa') && { ten: 'Xóa đơn tạo nhầm', icon: 'xoa', do: true, lam: () => App.lam(null, () => lamLoat('xoa', chonDon, baoLoat)) },
      ]));
      on(el, 'click', '[data-ke]', async b => { b.disabled = true; try { await viecKe(cua(b)).lam(lamMoi); } finally { b.disabled = false; } });
      on(el, 'click', '[data-menu]', b => { const d = cua(b); App.menu(b, [{ ten: 'Mở hồ sơ khách', icon: 'nguoi', lam: () => App.moKhach(d.customer_id) }, dienThoai() && d.goi && choGoi(d) && { ten: 'Ghi kết quả gọi', icon: 'goi', lam: () => bamGoi(b, d) }, ...viecKhac(d, lamMoi)]); });
      on(el, 'click', 'tr[data-id]', (r, e) => { if (e.target.closest('.don-chon')) return; if (chonNhieu) { e.preventDefault(); return danhDau(cua(r), !chonDon.has(+r.dataset.id)); } if (!e.target.closest('a, button:not([data-xem])')) xemDon(cua(r)); });
    },
  });

  /* ---------- Xử lý nhiều đơn một lượt: hỏi máy chủ đơn nào làm được, rồi mới xác nhận ---------- */
  const TEN_LOAT = { gui: 'Gửi vận chuyển', giao: 'Đã giao', thu: 'Đã thu tiền', huy: 'Hủy đơn', xoa: 'Xóa đơn' };
  const HINH_LOAT = { gui: 'xe', giao: 'xong', thu: 'tien', huy: 'dong', xoa: 'xoa' };
  /* Gộp đơn bị bỏ qua theo lý do */
  const veBoQua = ds => {
    const nhom = new Map(); for (const o of ds) nhom.set(o.vi, [...(nhom.get(o.vi) || []), `#${o.id}`]);
    return ds.length ? html`<div class="nhac vang don-bo-qua">${icon('canh')}<div><b>Bỏ qua ${dem(ds.length)} đơn</b>${[...nhom].map(([vi, ma]) => html`<p>${vi}: <span class="so">${ma.slice(0, 8).join(', ')}${ma.length > 8 ? ` và ${ma.length - 8} đơn khác` : ''}</span></p>`)}${App.nutChan(ds)}</div></div>` : '';
  };
  App.veBoQua = veBoQua;
  /* Đọc mã vận đơn dán từ Excel: hai cột (mã đơn hoặc số điện thoại, mã vận đơn), hoặc một cột theo đúng thứ tự đơn đang hiện */
  const tachMa = (chu, ds) => {
    const kq = {}, lac = [], so = s => s.replace(/\D/g, ''), con = o => !kq[o.id];
    const tim = k => { const n = so(k); return ds.find(o => con(o) && String(o.id) === k.replace(/^#/, '')) || n.length >= 9 && ds.find(o => con(o) && so(o.phone).slice(-9) === n.slice(-9)); };
    chu.split(/\r?\n/).map(l => l.trim()).filter(Boolean).forEach((l, i) => {
      let c = l.split(/[\t;,]/).map(x => x.trim()).filter(Boolean);
      if (c.length < 2) { const m = l.split(/\s+/); if (m.length > 1 && tim(m[0])) c = [m[0], m.slice(1).join(' ')]; }
      const o = c.length > 1 ? tim(c[0]) : ds.find(con), ma = c.at(-1);
      if (o && ma) kq[o.id] = ma; else if (i || /\d/.test(l)) lac.push(l);
    });
    return { kq, lac };
  };
  /* chon: Map(id -> trạng thái đang thấy). xong(viec, kết quả, đơn bỏ qua) khi đã làm: đơn bỏ qua gồm cả đơn đã loại ở bước xem trước, kèm lý do */
  async function lamLoat(viec, chon, xong) {
    const gui = (them, ids) => api.post('/api/don/loat', { viec, ids, tu: Object.fromEntries(ids.map(i => [i, chon.get(i)])), ...them });
    const p = await gui({ xem: true }, [...chon.keys()]), n = p.xong.length, ten = TEN_LOAT[viec], tong = p.xong.reduce((a, o) => a + o.total, 0);
    if (!n) return App.modal({ tieuDe: ten, rong: 'nho', than: html`<p>Không có đơn nào làm được việc này.</p>${veBoQua(p.bo_qua)}` });
    const rieng = {
      gui: () => html`<div class="don-hang-vc">${o('Đơn vị vận chuyển', html`<input name="hang" maxlength="60" list="don-ds-hang" autocomplete="off" placeholder="Gõ tên, lần sau có sẵn để chọn" value="${p.hang[0] || ''}"><datalist id="don-ds-hang">${p.hang.map(h => html`<option value="${h}"></option>`)}</datalist>`, { bat: true })}
          ${p.hang.length > 1 ? html`<div class="cac-chon">${p.hang.slice(0, 5).map(h => html`<button type="button" class="nut be" data-hang>${h}</button>`)}</div>` : ''}</div>
        <div class="don-cach">${o('Dán mã vận đơn từ Excel', html`<textarea data-dan rows="2" placeholder="Mỗi dòng một mã theo thứ tự bên dưới, hoặc hai cột: mã đơn hay số điện thoại, rồi mã vận đơn"></textarea>`)}<small class="mo" data-dan-kq role="status">Không bắt buộc, ghi thêm sau cũng được.</small></div>
        <div class="don-ds-vd">${p.xong.map(o => html`<label><span><b class="cat">${o.receiver}</b><small class="so">#${o.id}, ${soMang(o.phone)}</small></span><input data-vd="${o.id}" value="${o.ma_vd}" maxlength="60" placeholder="Mã vận đơn" aria-label="Mã vận đơn của đơn #${o.id}" autocomplete="off"></label>`)}</div>`,
      giao: () => o('Ngày khách nhận hàng', oNgay('ngay', homNay(), { max: homNay() }), { goi: 'Áp cho mọi đơn trong lượt này.' }),
      thu: () => html`<p>Ghi đã thu đủ <b class="so">${fmt.tien(tong)}</b>.${App.co('don_lui') ? '' : ' Ghi rồi thì chỉ quản lý bỏ được.'}</p>`,
      huy: () => html`<div class="cac-chon don-goi-y">${LY_DO['Hủy đơn'].map(l => html`<button type="button" class="nut be" data-ly-do>${l}</button>`)}</div>${o('Lý do', html`<input name="ly_do" maxlength="500" autocomplete="off">`, { bat: true, goi: 'Lịch chăm sóc của các đơn này sẽ dừng.' })}`,
      xoa: () => html`<p>Đơn biến khỏi mọi danh sách và số liệu. Chỉ dùng cho đơn tạo nhầm, đơn thật thì nên hủy.</p><p class="so">${p.xong.slice(0, 12).map(o => `#${o.id} ${o.receiver}`).join(', ')}${n > 12 ? ` và ${n - 12} đơn khác` : ''}</p>`,
    }[viec];
    App.modal({
      tieuDe: ten, rong: viec === 'gui' ? 'don-loat-gui' : 'nho', nut: `${ten} (${fmt.so(n)})`,
      than: html`<p class="don-lam-duoc"><b>Làm được ${dem(n)} đơn</b>${p.bo_qua.length ? '' : ', không bỏ qua đơn nào'}</p>${veBoQua(p.bo_qua)}<div class="don-cach">${rieng()}</div>`,
      mo: dlg => {
        $('footer .chinh', dlg).classList.toggle('nguy', viec === 'huy' || viec === 'xoa'); $('footer [data-dong]', dlg).textContent = 'Đóng';
        on(dlg, 'click', '[data-ly-do]', b => { $('[name=ly_do]', dlg).value = b.textContent; });
        on(dlg, 'click', '[data-hang]', b => { $('[name=hang]', dlg).value = b.textContent; });
        on(dlg, 'input', '[data-dan]', t => {
          const { kq, lac } = tachMa(t.value, p.xong), k = Object.keys(kq).length;
          for (const i of $$('[data-vd]', dlg)) if (kq[i.dataset.vd]) i.value = kq[i.dataset.vd];
          $('[data-dan-kq]', dlg).textContent = !t.value.trim() ? '' : `Đã điền ${k} mã${lac.length ? `, ${lac.length} dòng không khớp đơn nào: ${lac.slice(0, 2).join(' | ')}` : ''}`;
        });
      },
      luu: async (dl, dlg) => {
        const du = { ...dl };
        if (viec === 'gui') { if (!dl.hang) { $('[name=hang]', dlg).focus(); throw new Error('Nhập đơn vị vận chuyển'); } du.ma_vd = Object.fromEntries($$('[data-vd]', dlg).filter(i => i.value.trim()).map(i => [i.dataset.vd, i.value.trim()])); }
        if (viec === 'giao' && !dl.ngay) throw new Error('Chọn ngày khách nhận hàng');
        if (viec === 'huy' && !dl.ly_do) throw new Error('Chọn lý do hủy đơn');
        const r = await gui(du, p.xong.map(o => o.id));
        khiDong(dlg, () => { xong(viec, r, [...p.bo_qua, ...r.bo_qua]); if (r.bo_qua.length) App.modal({ tieuDe: `${ten}: xong ${r.xong.length} đơn`, rong: 'nho', than: veBoQua(r.bo_qua) }); });
      },
    });
  }

  /* ---------- Xem một đơn ---------- */
  /* Gọi từ hồ sơ khách: App.xemDon({ ...don, dnc: khach.dnc }, xong). Không có nút Hồ sơ khách vì đang ở đó rồi */
  App.xemDon = (don, xong = lamMoi) => xemDon(don, xong, false);

  function xemDon(d, sau = lamMoi, coHoSo = true) {
    chuan(d);
    const dung = DUNG.includes(d.status), daNhan = d.status === 'Giao thành công';
    let ke = viecKe(d);
    const moc = [['Lên đơn', true, fmt.ngayNgan(d.created)], ['Gửi hàng', d.status !== 'Chờ giao', d.pos?.gui_luc ? fmt.ngayNgan(d.pos.gui_luc) : ''], ['Khách nhận', daNhan, daNhan ? fmt.ngayNgan(d.delivered) : `Hẹn ${fmt.ngayNgan(d.eta)}${henTam(d)}`], ['Thu tiền', !!(d.paid_at || d.cu && (!d.pos || daNhan)), d.paid_at ? fmt.ngayNgan(d.paid_at) : d.pay]];
    const tien = (t, v, lop = '') => html`<div class="${lop}"><span>${t}</span><span class="so">${v}</span></div>`;
    const nguoi = [d.created_by && `${d.nguoi_tao || App.tenNV(d.created_by)} tạo`, d.user_id && d.user_id !== d.created_by && `${d.user_name || App.tenNV(d.user_id)} phụ trách`, (d.discount || d.loai === 'Đổi') && d.duyet_boi && `${App.tenNV(d.duyet_boi)} duyệt ${d.loai === 'Đổi' ? 'thu thiếu' : 'giảm giá'}`].filter(Boolean).join(', ');
    const uuDai = d.uu_dai_ct ? JSON.parse(d.uu_dai_ct) : [], phi = d.ship + uuDai.reduce((a, u) => a + u.ship, 0); /* phí giao trước khi được miễn */
    const veDong = ds => !ds ? html`<div class="mo">Đang tải sản phẩm…</div>` : ds.length
      ? ds.map(s => tien(html`<span class="don-dong-sp">${anhDong(s)}<span>${tenDong(s, s.ten)} <span class="mo so">${s.so_luong}${s.gia ? ` × ${fmt.tien(s.gia)}` : ''}${s.tra ? `, đã trả lại ${s.tra}` : ''}</span></span></span>`, s.tang ? 'Quà tặng' : s.gia ? fmt.tien(s.so_luong * s.gia) : ''))
      : html`<div>${spGon(d) || 'Không ghi rõ sản phẩm'}</div>`;
    App.modal({
      tieuDe: `Đơn #${d.id}`, rong: 'don-xem',
      than: html`<div class="don-xem-dau">${nhanDon(d)}${d.loai === 'Đổi' ? html`<span class="tt">Đổi hàng</span>` : ''}${d.cu ? html`<span class="tt">Đơn cũ</span>` : ''}<span class="mo">Tạo ${fmt.ngay(d.created)}</span></div>
        ${d.nguon in tenNguon() ? html`<p class="mo">${tenNguon()[d.nguon]}, mã <b class="so">${d.ma_ngoai}</b>${d.cua_hang ? `, ${d.cua_hang}` : ''}${App.donKhoa(d) ? '. Cần sửa thì sửa ở đó, CRM tự cập nhật theo.' : App.donPos(d) ? `. Sửa ở CRM thì ${App.meta.don_ngoai.ten} đổi theo; bước giao và mã vận đơn do ${App.meta.don_ngoai.ten} cập nhật.` : ''}</p>` : ''}${App.dayBat() ? html`<div class="don-nhan-pos" data-nhan-pos>${nhanPos(d)}</div>` : ''}
        ${d.reason ? html`<p class="nhac ${dung ? 'do' : 'vang'}">${icon('canh')}<span>${d.reason}</span></p>` : ''}
        ${d.giu ? html`<p class="nhac vang" data-giu>${icon('khoa')}<span>${d.giu.chu}. Lý do: ${d.giu.ly_do}</span></p>` : ''}
        ${dung ? '' : html`<ol class="don-moc">${moc.map(([t, xong, phu]) => html`<li class="${xong ? 'xong' : ''}"><i>${xong ? icon('xong') : ''}</i><b>${t}</b><small class="so">${phu}</small></li>`)}</ol>`}
        <div class="don-hoa-don"><div data-dong-hang>${veDong(d.dong)}</div>
          ${uuDai.map(u => tien(`Ưu đãi: ${u.ten}`, u.tien + u.ship ? `-${fmt.tien(u.tien + u.ship)}` : 'Có quà tặng', 'don-ud'))}${d.discount ? tien('Giảm giá', `-${fmt.tien(d.discount)}`) : ''}${tien('Phí giao', phi ? fmt.tien(phi) : 'Miễn phí')}
          ${tien(html`Tổng <span class="mo">${d.pay}${d.cu || dung ? '' : d.paid_at ? ', đã thu' : ', chưa thu'}</span>`, fmt.tien(d.total), 'tong')}<div data-thu-cod hidden></div></div>
        <div class="don-nhan-hang co-dd">${d.name ? ddKhach(d) : chuDau(d.receiver)}<div>${tenGoi(html`<b>${d.receiver}</b>`, d.phone, goiAi(d))} ${soMang(d.phone, goiAi(d))} <span data-ty-le>${App.tyLeHoan(d.ty_le_hoan, true)}</span><p>${d.address}</p>${d.van_chuyen || d.ma_vd ? html`<p>${App.dayBat() && d.van_chuyen ? App.hinhHang(d.van_chuyen) : ''}${d.van_chuyen || 'Vận đơn'}${d.ma_vd ? html`: <b class="so">${d.ma_vd}</b>` : ''}</p>` : ''}${d.note ? html`<p class="mo">Ghi chú: ${d.note}</p>` : ''}</div></div><div data-don-doi hidden></div>
        ${d.pos ? html`<div class="don-pos" data-don-pos>${bangPos(d, d.pos)}</div>` : ''}
        <div class="don-xl" data-don-xl hidden></div>
        ${nguoi ? html`<div class="mo nho-chu co-dd">${ddNV(d.user_id || d.created_by)}<div>${nguoi}</div></div>` : ''}`,
      mo: dlg => {
        const xong = () => { dlg.dong(); sau(); }, f = document.createElement('footer');
        /* Gọi xác nhận, nguồn, thẻ: máy chủ có gửi thì mới hiện */
        let suKien = [];
        const veXl = () => { const h = $('[data-don-xl]', dlg); h.hidden = !d.goi; if (!d.goi) return; ve(h, html`<div class="don-xl-dau"><h3>Gọi xác nhận</h3>${oGoi(d)}</div>${App.oRuiRo(d.rui_ro_gui)}
          ${suKien.length ? html`<ol class="don-ht">${suKien.slice(0, 5).map(e => html`<li><time class="so">${lucGon(e.luc)}</time><span>${e.ten || GOI[e.tt]?.[0]}${e.ghi ? `: ${e.ghi}` : ''}${e.boi ? html`<small>${e.boi}</small>` : ''}</span></li>`)}</ol>` : ''}
          <div class="don-xl-dau"><h3>Nguồn và thẻ</h3><span class="don-xl-gt">${oNguon(d)}</span>${App.co('don_tao') ? html`<button type="button" class="nut be" data-danh-dau>Đánh dấu</button>` : ''}</div>${oThe(d)}${oNo(d)}${oCanh(d)}`); };
        const layGoi = () => d.goi && api.get('/api/don/goi', { id: d.id }).then(r => { suKien = r.ds || []; veXl(); }).catch(() => { });
        const veThuHop = () => { const h = $('[data-thu-cod]', dlg), t = thuCod(d); h.hidden = d.cod === undefined || dung && !t.coc; if (!h.hidden) ve(h, html`${t.coc ? tien('Khách đã cọc', fmt.tien(t.coc)) : ''}${dung ? '' : tien(t.so != null ? t.ten : 'Thu COD', html`<b class="${t.lop}">${t.so != null ? fmt.tien(t.so) : t.chu}</b>`)}${t.nhac ? html`<p class="qua-han">${t.nhac}</p>` : ''}`); };
        veThuHop(); veXl(); layGoi();
        on(dlg, 'click', '[data-goi]', b => menuGoi(b, d, () => { ke = viecKe(d); veChan(); veXl(); layGoi(); dlg.addEventListener('close', () => sau(), { once: true }); }));
        on(dlg, 'click', '[data-danh-dau]', () => danhDauDon(d, xong)); on(dlg, 'click', '[data-chep-qc]', () => App.chep(String(d.quang_cao), 'Đã chép ID quảng cáo'));
        api.get('/api/don/xem', { id: d.id }).then(r => {
          for (const k of ['da_ck', 'cod']) if (k in r) d[k] = r[k];
          veThuHop(); d.ty_le_hoan = r.ty_le_hoan; ve($('[data-ty-le]', dlg), App.tyLeHoan(r.ty_le_hoan, true));
          d.xn = r.xn;
          if (r.goi && !d.goi) { for (const k of ['goi', 'kenh', 'kenh_ten', 'page_ten', 'page_ma', 'quang_cao', 'camp_ten', 'no_hang', 'canh_bao']) d[k] = r[k]; if (Array.isArray(r.the)) d.the_don = r.the; veXl(); layGoi(); }
          if (r.rui_ro_gui) { d.rui_ro_gui = r.rui_ro_gui; ke = viecKe(d); veChan(); veXl(); }
          if (App.dayBat() && (r.day || r.di)) { Object.assign(d, { day: r.day, di: r.di }); ke = viecKe(d); veChan(); ve($('[data-nhan-pos]', dlg), nhanPos(d)); }
          veXl();
          ve($('[data-dong-hang]', dlg), veDong(r.dong));
          if (r.pos && d.pos) ve($('[data-don-pos]', dlg), bangPos(d, r.pos, r.lich_mua, r.nhan_hoan));
          const g = $('[data-don-doi]', dlg); g.hidden = !r.doi.length;
          ve(g, r.doi.map(e => html`<p class="don-lan-doi"><b>Đổi hàng, đơn #${e.id}</b> <span class="mo">${ngayGon(e.created)}, ${e.status.toLowerCase()}</span><br>${e.hang}${e.total ? html`, thu thêm <b class="so">${fmt.tien(e.total)}</b>` : ''}</p>`));
        }).catch(() => { if (!d.dong) ve($('[data-dong-hang]', dlg), veDong([])); });
        const rieng = (App.viecDon?.(d, xong) || []).filter(v => v.chan); /* việc riêng của dự án đáng có nút sẵn ở chân đơn */
        const veChan = () => ve(f, html`<button type="button" class="nut" data-khac aria-haspopup="menu">${icon('ba_cham')}Việc khác</button>${suaDuoc(d) ? html`<button type="button" class="nut" data-sua-don>${icon('sua')}Sửa đơn</button>` : ''}${coHoSo ? html`<button type="button" class="nut" data-ho-so>Hồ sơ khách</button>` : ''}${rieng.map((v, i) => html`<button type="button" class="nut ${ke ? '' : 'chinh'}" data-rieng="${i}">${icon(v.icon)}${v.gon || v.ten}</button>`)}${ke ? html`<button type="button" class="nut chinh" data-ke>${ke.ten}</button>` : ''}`);
        veChan(); $('form', dlg).append(f);
        on(f, 'click', '[data-khac]', b => App.menu(b, viecKhac(d, xong)));
        on(f, 'click', '[data-sua-don]', () => suaHang(d, xong));
        on(f, 'click', '[data-rieng]', b => rieng[+b.dataset.rieng].lam());
        on(f, 'click', '[data-ho-so]', () => { dlg.dong(); App.moKhach(d.customer_id); });
        on(f, 'click', '[data-ke]', async b => { b.disabled = true; try { await ke.lam(xong); } finally { b.disabled = false; } });
        ($('[data-ke]', f) || $('[data-khac]', f)).focus();
      },
    });
  }

  /* Màn khác (vd hộp Đi đơn) mở cùng hộp sửa này */
  App.suaDon = (id, xong = lamMoi) => suaHang({ id }, xong);

  async function suaHang(d, xong) {
    if (dangMo) return;
    dangMo = true;
    try {
      const [sd, len] = await Promise.all([api.get('/api/don/sua_xem', { id: d.id }), api.get('/api/don/len', { chay: 1 })]);
      d = { ...d, ...sd.d }; const x = sd.vi ? null : await layChoDon(d.customer_id);
      if (sd.vi) suaDon(d, xong, sd.vi); else formDon(x, len, xong, null, { ...sd, d });
    } catch (e) { App.toast(e.message, 'loi'); }
    finally { dangMo = false; }
  }

  function suaDon(d, xong, vi) {
    const daGiao = d.status === 'Giao thành công', taoNgay = d.created.slice(0, 10);
    let luc0 = {}; /* chữ lúc mở hộp: chỉ gửi ô vừa sửa, để không ghi đè ô người khác vừa đổi */
    App.modal({
      tieuDe: daGiao ? `Sửa ngày nhận, đơn #${d.id}` : `Sửa thông tin giao, đơn #${d.id}`, rong: daGiao ? 'nho' : '',
      than: daGiao ? o('Ngày khách nhận thực tế', oNgay('delivered', d.delivered, { min: taoNgay, max: homNay() }), { goi: 'Lịch chăm sóc sau mua sẽ tính lại từ ngày này.' })
        : html`${vi ? html`<p class="nhac vang don-cach-duoi">${icon('canh')}<span>${vi}. Ở đây chỉ sửa được thông tin giao.</span></p>` : ''}<div class="luoi">
          ${o('Người nhận', html`<input name="receiver" value="${d.receiver}" maxlength="100" autocomplete="off">`, { bat: true })}
          ${o('Số điện thoại', html`<input name="phone" value="${d.phone}" inputmode="tel" maxlength="20" autocomplete="off">`, { bat: true })}
          ${o('Địa chỉ', html`<input name="address" value="${d.address}" maxlength="400" autocomplete="off">`, { bat: true, ca: true })}
          ${o('Dự kiến giao', oNgay('eta', d.eta, { min: homNay(), max: congNgay(homNay(), ETA_TOI_DA) }), { bat: true })}
          ${o('Ghi chú giao hàng', html`<input name="note" value="${d.note_goc ?? d.note}" maxlength="500" autocomplete="off">`)}</div>`,
      mo: dlg => { luc0 = App.form($('form', dlg)); },
      luu: async (dl, dlg) => {
        if (!(daGiao ? dl.delivered : dl.eta)) throw new Error(daGiao ? 'Chọn ngày khách nhận' : 'Chọn ngày dự kiến giao');
        await guiDon('/api/don/sua', { id: d.id, ...(daGiao ? dl : Object.fromEntries(Object.entries(dl).filter(([k, v]) => v !== luc0[k]))) }, `Đã sửa đơn #${d.id}`);
        khiDong(dlg, xong);
      },
    });
  }

  function suaBuoc(d, xong) {
    App.modal({
      tieuDe: `Đưa đơn #${d.id} về ${LUI[d.status]}`, rong: 'nho', nut: `Đưa về ${LUI[d.status]}`,
      than: html`<p>Đơn đang <b>${d.status}</b>. Chỉ dùng khi bấm nhầm bước.</p>
        <div class="don-cach">${o('Lý do', html`<textarea name="ly_do" maxlength="500"></textarea>`, { bat: true })}</div>`,
      luu: async (dl, dlg) => {
        if (!dl.ly_do) { $('[name=ly_do]', dlg).focus(); throw new Error('Ghi lý do sửa lại đơn'); }
        await guiDon('/api/don/lui', { id: d.id, ly_do: dl.ly_do, tu_trang_thai: d.status }, `Đơn #${d.id} đã về ${LUI[d.status]}`);
        khiDong(dlg, xong);
      },
    });
  }

  /* ---------- Cập nhật giao hàng ---------- */
  App.capNhatDon = async (don, xong = lamMoi) => {
    /* Đơn vừa lên ở CRM, chưa kịp sang nơi bán: hỏi lại máy chủ để biết đơn này đi hai chiều */
    if (App.dayBat() && !App.donPos(don)) await App.lam(null, async () => { const { day, di } = await api.get('/api/don/xem', { id: don.id }); Object.assign(don, { day, di }); });
    return App.donKhoa(don) || App.donPos(don) ? xemDon(don, xong, false) : capNhat(don, xong);
  };

  function capNhat(don, xong, san) {
    const cac = san ? [san] : buocCua(don);
    if (!cac.length) return App.toast(`Đơn #${don.id} đã kết thúc: ${don.status}`);
    let tt = cac[0];
    const taoNgay = (don.created || homNay()).slice(0, 10);
    App.modal({
      tieuDe: cac.length > 1 ? `Cập nhật đơn #${don.id}` : `${TEN_BUOC[tt]}, đơn #${don.id}`, rong: 'nho', nut: TEN_BUOC[tt],
      than: html`<p class="don-tom"><b>${don.name || don.receiver}</b><span class="mo so">${spGon(don)}, ${fmt.tien(don.total)}</span></p>
        ${cac.length > 1 ? html`<div class="don-buoc don-cach" role="radiogroup" aria-label="Đơn đang ở bước nào">${cac.map(t => html`<label class="the-chon"><input type="radio" name="status" value="${t}" ${t === tt ? 'checked' : ''}>${TEN_BUOC[t]}</label>`)}</div>` : ''}
        <div data-khi="nhan" class="don-cach">${o('Ngày khách nhận thực tế', oNgay('ngay', homNay(), { min: taoNgay, max: homNay() }), { goi: 'Lịch chăm sóc sau mua sẽ tính từ ngày này.' })}</div>
        <div data-khi="dung" class="don-cach"><div class="cac-chon don-goi-y"></div>${o('Lý do', html`<textarea name="reason" maxlength="500"></textarea>`, { bat: true, goi: 'Lịch chăm sóc của đơn này sẽ dừng.' })}</div>`,
      mo: dlg => {
        chanBamDup(dlg);
        const nut = $('footer .chinh', dlg);
        const doi = () => {
          const dung = DUNG.includes(tt);
          $('[data-khi=nhan]', dlg).hidden = tt !== 'Giao thành công';
          $('[data-khi=dung]', dlg).hidden = !dung;
          if (dung) ve($('.don-goi-y', dlg), LY_DO[tt].map(l => html`<button type="button" class="nut be" data-ly-do>${l}</button>`));
          nut.textContent = dung ? `Xác nhận ${tt.toLowerCase()}` : TEN_BUOC[tt];
          nut.classList.toggle('nguy', dung);
          /* Nút Hủy của hộp dễ nhầm với hủy đơn */
          $('footer [data-dong]', dlg).textContent = 'Đóng';
        };
        on(dlg, 'change', '[name=status]', i => { tt = i.value; doi(); });
        on(dlg, 'click', '[data-ly-do]', b => { const r = $('[name=reason]', dlg); r.value = b.textContent; if (matchMedia('(min-width: 861px)').matches) r.focus(); });
        doi();
        if (DUNG.includes(tt)) $('.don-goi-y button', dlg).focus(); else nut.focus();
      },
      luu: async (dl, dlg) => {
        const gui = { id: don.id, status: tt, tu_trang_thai: don.status };
        if (tt === 'Giao thành công') {
          if (!dl.ngay || dl.ngay < taoNgay || dl.ngay > homNay()) throw new Error(`Ngày nhận phải từ ${fmt.ngay(taoNgay)} đến hôm nay`);
          gui.ngay = dl.ngay;
        }
        if (DUNG.includes(tt)) {
          if (!dl.reason) { $('[name=reason]', dlg).focus(); throw new Error('Ghi lý do trước khi xác nhận'); }
          gui.reason = dl.reason;
        }
        await guiDon('/api/don/trang_thai', gui, `Đơn #${don.id}: ${TEN_BUOC[tt].toLowerCase()}`);
        khiDong(dlg, xong);
      },
    });
  }

  /* ---------- Lên đơn: một màn. Khách, sản phẩm, còn lại gấp gọn; tổng tiền và nút luôn ở chân ---------- */
  let dangMo = false;
  /* khach rỗng thì chọn hoặc thêm khách ngay trên đơn */

  /* Tách tin nhắn của khách thành số, tên, địa chỉ. Chỉ là gợi ý, người bán vẫn nhìn lại */
  App.tachTin = tin => {
    const kq = { so: '', ten: '', dia_chi: '', xung_ho: '' }, tu = khongDau;
    let s = String(tin || '').normalize('NFC').replace(/\r/g, '').replace(/[\u200b\ufeff]/g, '');
    const m = s.match(/(?<!\d)(?:\+?84|0)(?:[\s.\-]?\d){9}(?!\d)/);
    if (m) { kq.so = m[0].replace(/\D/g, '').replace(/^84/, '0'); s = s.slice(0, m.index) + '\n' + s.slice(m.index + m[0].length); }
    const NHAN = /^\s*(?:họ\s*(?:và|&)?\s*tên|tên(?:\s*(?:khách|người\s*nhận|em|chị|anh|mình))?|người\s*nhận|số\s*(?:điện\s*thoại|đt)|sđt|sdt|đt|dt|điện\s*thoại|phone|tel|địa\s*chỉ(?:\s*(?:giao(?:\s*hàng)?|nhận(?:\s*hàng)?))?|đ\/?c|dc)\s*(?:là\s*|[:=\-]\s*|$)/i;
    const DC = /(?<!\p{L})(số \d|đường|phố|phường|xã|quận|huyện|tỉnh|thành phố|tp|thị xã|thị trấn|thôn|xóm|ấp|tổ \d|ngõ|ngách|hẻm|khu|chung cư|tòa|lô|hcm|tphcm|sài gòn|hà nội|kcn|q\.?\s?\d|p\.?\s?\d)(?!\p{L})/iu;
    const doan = [];
    for (const d of s.split(/\n|;/)) {
      const n = d.match(NHAN), k = n ? tu(n[0]) : '', con = d.replace(NHAN, '').replace(/^[\s,.:\-]+|[\s,:\-]+$/g, '').trim();
      if (con) doan.push({ con, loai: /dia|d\/?c/.test(k) ? 'dc' : /ten|nhan/.test(k) ? 'ten' : '' });
    }
    const laDC = t => /\d/.test(t) || DC.test(t);
    const laTen = t => !/\d/.test(t) && t.split(/\s+/).length <= 6 && t.length <= 40;
    const dc = [];
    for (const { con, loai } of doan) {
      if (loai === 'dc') { dc.push(con); continue; }
      if (loai === 'ten') { kq.ten ||= con; continue; }
      /* Tên và địa chỉ nằm chung một dòng: phần đầu trước dấu phẩy là tên */
      const [dau, ...sau] = con.split(/\s*,\s*/);
      if (!kq.ten && laTen(dau) && !DC.test(dau) && (sau.length || !dc.length || !laDC(con))) { kq.ten = dau; if (sau.length) dc.push(sau.join(', ')); }
      else dc.push(con);
    }
    const xh = kq.ten.match(/^(?:(?:cho|gửi|em là|mình là|tôi là|tên là|là)\s+)*(chị|anh|cô|chú|bác|ông|bà|em)(?=\s+\p{L})\s+/iu);
    if (xh) { const c = xh[1][0].toUpperCase() + xh[1].slice(1).toLowerCase(); kq.xung_ho = c; kq.ten = kq.ten.slice(xh[0].length); }
    kq.ten = kq.ten.replace(/^(?:(?:cho|gửi|mình là|em là|tôi là|tên là|là)\s+)+/iu, '').trim(); kq.dia_chi = dc.join(', ').replace(/\s+/g, ' ').trim();
    return kq;
  };

  /* dien = {sdt, ten, xung_ho, dia_chi, dong, chat_id}: điền sẵn từ hội thoại (chat.js), người bán xem lại rồi mới lên đơn */
  App.taoDon = async (khach, xong = lamMoi, task_id, dien) => {
    if (dangMo) return;
    if (App.meta.don_ngoai && !App.dayBat()) return App.toast(`Lên đơn ở ${App.meta.don_ngoai.ten}, CRM tự lấy về sau ít phút`);
    dangMo = true;
    try {
      /* Lấy lại giá và hồ sơ để không báo khách theo số cũ */
      const [x, len] = await Promise.all([khach ? layChoDon(khach.id) : App.taiMeta().then(() => null), api.get('/api/don/len', { chay: 1 })]);
      if (x?.chan_ban?.length) {
        App.modal({ tieuDe: 'Chưa lên đơn được', rong: 'nho', than: html`<div class="nhac do">${icon('canh')}<div>${x.chan_ban.map(l => html`<p>${l}</p>`)}</div></div>` });
      } else formDon(x, len, xong, task_id, null, dien);
      return true;
    } catch (e) { App.toast(e.message, 'loi'); }
    finally { dangMo = false; }
  };

  const layPhieu = async id => App.co('don_giam') ? null : (await api.get('/api/giam', { customer_id: id })).phieu;
  const layChoDon = async id => {
    const [x, phieu] = await Promise.all([api.get('/api/khach/xem', { id }), layPhieu(id), App.taiMeta()]);
    return { ...x, phieu };
  };

  /* sd = đơn đang sửa (trả lời của /api/don/sua_xem, kèm d là dòng ở danh sách), trống là lên đơn mới */
  function formDon(x, len, xong, task_id, sd, dien) {
    const maCu = new Set(sd?.dong.map(g => g.ma)), sangPos = App.dayBat() && (!sd || App.donPos(sd.d));
    const DV = App.meta.du_an.don_vi, BT = App.meta.du_an.bien_the, MUC = App.meta.checklist, duyetGiam = App.co('don_giam'), suaGia = App.co('cd_gia');
    const coDinh = !!x, MOT_LAN = dienThoai() ? 9 : 12, thuTu = new Map(len.chay.map((m, i) => [m, i]));
    let st = App.meta.settings, SPS, kho, gio = [], moi = null; /* moi = số điện thoại của khách sẽ được thêm cùng đơn */
    /* Mã hay bán đứng đầu */
    const napMa = () => { const v = s => thuTu.get(s.ma) ?? 999; SPS = App.meta.san_pham.slice().sort((a, b) => v(a) - v(b)); kho = new Map([...(sd?.sp || []), ...SPS].map(s => [s.ma, s])); /* mã ngừng bán đang có trong đơn vẫn sửa được */ };
    napMa();
    /* Giá của một dòng: đơn đang sửa thì giữ giá đã báo khách (g.gia), dòng mới theo giá đang bán */
    const giaG = g => g.gia ?? kho.get(g.ma).gia;
    /* Combo ở nơi bán: sale tự chọn, vì nơi đó giữ cả giá cũ lẫn giá mới. cbs = {id: số bộ}; món thuộc combo nằm trong gio, có cb, j */
    let cbDs, cbKho; const cbs = new Map();
    const napCombo = () => {
      const bo = c => c.mon.reduce((a, m) => a + m.sl, 0), v = c => Math.min(...c.mon.map(m => thuTu.get(m.ma) ?? 999));
      cbDs = (len.combo_pos || []).filter(c => [...c.mon, ...c.tang].every(m => kho.has(m.ma))).sort((a, b) => v(a) - v(b) || bo(a) - bo(b) || a.gia - b.gia);
      cbKho = new Map(cbDs.map(c => [c.id, c]));
    };
    napCombo();
    const monCombo = c => c.mon.map(m => `${m.sl} ${tenDong(m, thuong(kho.get(m.ma).ten))}`).join(', ');
    const HANG = len.hang || [], hang1 = HANG.find(h => h.id === len.mac_hang);
    const coO = (s, k) => s[k].length > 1 || !s[k].length && !App.dayBat(); /* đơn sang nơi bán thì loại chưa khai ở đó không gõ tay được */
    const combo = [...App.meta.du_an.combo, ...(len.combo || [])].filter(b => Object.keys(b.dong).every(ma => kho.has(ma)));
    const maGui = [...crypto.getRandomValues(new Uint8Array(16))].map(b => b.toString(16).padStart(2, '0')).join('');
    /* Mức giảm của sale tính chung mọi đơn trong ngày của khách */
    const mucGiam = () => Number(st.giam_toi_da_sale || 0);
    const daGiam = () => (x?.don || []).filter(d => d.id !== sd?.id && d.discount && d.created >= homNay() && !d.duyet_boi && d.status !== 'Hủy đơn').reduce((a, d) => a + d.discount, 0);
    const conGiam = () => duyetGiam ? Infinity : Math.max(sd?.don.discount || 0, mucGiam() - daGiam()); /* mức đơn đang có thì giữ được */
    const chuGiam = () => duyetGiam ? '' : !mucGiam() ? 'Muốn giảm thì nhập số tiền rồi xin quản lý duyệt'
      : `Tự giảm được ${fmt.tien(mucGiam())} mỗi khách một ngày${daGiam() ? `, hôm nay đã giảm ${fmt.tien(daGiam())}` : ''}`;
    const donTruoc = () => x?.don?.find(d => d.loai !== 'Đổi');
    const sai = k => html`<small class="don-sai" data-sai="${k}" role="alert" hidden></small>`;
    const giaCombo = b => Object.entries(b.dong).reduce((a, [ma, n]) => a + n * (kho.get(ma)?.gia || 0), 0);
    const chuCombo = b => b.gia ? `${fmt.tien(b.gia)}, bớt ${fmt.tien(b.bot)}` : fmt.tien(giaCombo(b)); /* có giá riêng = combo giảm giá quản lý tạo */
    const coBt = s => BT.some(k => s[k].length > 1);
    /* Màu, size: ít lựa chọn thì bấm thẳng, nhiều thì chọn trong danh sách, chưa khai thì gõ */
    const oBienThe = (d, i, loc = () => true) => BT.filter(loc).map(k => { const s = kho.get(d.ma), ds = sd && s[k].length && d[k] && !s[k].includes(d[k]) ? [...s[k], d[k]] : s[k], nhan = `${TEN_BT[k]} ${s.ten}`;
      return !coO(s, k) ? '' : ds.length > 1 && ds.length <= 8 ? html`<div class="don-chip" role="group" aria-label="${nhan}">${ds.map(v => html`<button type="button" data-gt="${v}" data-bt-chon="${k}" data-i="${i}" aria-pressed="${String(v === d[k])}">${v}</button>`)}</div>`
        : ds.length ? html`<select data-bt="${k}" data-i="${i}" aria-label="${nhan}"><option value="">${TEN_BT[k]}</option>${ds.map(v => html`<option ${v === d[k] ? 'selected' : ''}>${v}</option>`)}</select>`
          : html`<input data-bt="${k}" data-i="${i}" value="${d[k]}" maxlength="40" placeholder="${TEN_BT[k]} (nếu có)" aria-label="${nhan}" autocomplete="off">`; });
    const nutCombo = s => { const ds = cbDs.filter(c => c.mon.some(m => m.ma === s.ma)); return ds.length ? html`<button type="button" class="don-chu-nut don-co-combo" data-xem-combo="${s.ma}">Có ${ds.length} combo, từ ${fmt.tien(Math.min(...ds.map(c => c.gia)))}</button>` : ''; };
    const dongCombo = ([id, n]) => { const c = cbKho.get(id), t = thuong(c.ten);
      return html`<div class="don-cb">${anhSP(kho.get(c.mon[0].ma))}<div class="don-ten-sp"><b>${c.ten}</b><small class="mo so">${fmt.tien(c.gia * n)}${c.bot ? html` <s>${fmt.tien(c.le * n)}</s>` : ''}</small></div>
        <div class="don-sl"><button type="button" data-cb-sl="${id}" data-n="-1" aria-label="Bớt ${t}">−</button><output class="so" aria-label="Số bộ ${t}">${n}</output><button type="button" data-cb-sl="${id}" data-n="1" aria-label="Thêm ${t}">+</button></div>
        <ul>${gio.map((g, i) => g.cb !== id ? '' : html`<li><span>${tenDong({ mau_sac: BT.includes('mau_sac') && !choLoai(g, 'mau_sac') ? g.mau_sac : '', size: BT.includes('size') && !choLoai(g, 'size') ? g.size : '' }, kho.get(g.ma).ten)} <span class="so">x${g.so_luong}</span></span>${oTon(i)}${BT.some(k => choLoai(g, k)) ? html`<div class="don-bt">${oBienThe(g, i, k => choLoai(g, k))}</div>` : ''}</li>`)}</ul></div>`; };
    const choLoai = (g, k) => { const m = cbKho.get(g.cb)?.mon[g.j]; return !m?.[k] && kho.get(g.ma)[k].length > 1; };
    const dongHang = (d, i) => { const s = kho.get(d.ma), t = thuong(s.ten);
      return html`<div>${anhSP(s)}<div class="don-ten-sp"><b>${tenDong({ mau_sac: BT.includes('mau_sac') && s.mau_sac.length === 1 ? d.mau_sac : '', size: BT.includes('size') && s.size.length === 1 ? d.size : '' }, s.ten)}</b><small class="mo so" data-thanh="${i}"></small>${sd && duyetGiam ? html`<label class="don-don-gia">Giá một món<span class="don-o-tien"><input class="o-tien so" data-gia="${i}" inputmode="numeric" autocomplete="off" value="${fmt.so(giaG(d))}" aria-label="Giá một món ${t}"><i>đ</i></span></label>` : ''}${oTon(i)}</div>
        <div class="don-sl"><button type="button" data-sl="${i}" data-n="-1" aria-label="Bớt ${t}">−</button><output class="so" data-so="${i}" aria-label="Số lượng ${t}"></output><button type="button" data-sl="${i}" data-n="1" aria-label="Thêm ${t}">+</button></div>
        ${nutCombo(s)}${BT.some(k => coO(s, k)) ? html`<div class="don-bt">${oBienThe(d, i)}${coBt(s) ? html`<button type="button" class="don-chu-nut" data-loai-khac="${s.ma}">Thêm loại khác của mã này</button>` : ''}</div>` : ''}</div>`; };

    const oTon = i => !App.dayBat() ? '' : html`<small class="don-ton" data-ton="${i}" hidden></small>${App.choHang ? html`<button type="button" class="don-chu-nut" data-cho-hang="${i}" hidden>Ghi khách chờ</button>` : ''}`;
    App.modal({
      tieuDe: sd ? `Sửa đơn #${sd.id}` : 'Lên đơn', huongDan: 'don.len', rong: 'rong don-len-don' + (sd ? ' don-sua-don' : ''), nut: sd ? 'Lưu đơn' : 'Lên đơn',
      than: html`<nav class="don-buoc-len" aria-label="Các bước lên đơn">${[['khach', 'Khách'], ['hang', 'Sản phẩm'], ['phi', 'Phí, giảm'], ['tra', 'Trả tiền']].map(([k, t], i) => html`<button type="button" data-toi="${k}"><i>${i + 1}</i>${t}</button>`)}</nav><div class="don-b1">
        <section class="don-cot-khach" data-buoc-len="khach"><h3>Khách</h3>
          <div class="don-chon-khach"><input type="search" data-tim-khach placeholder="Số điện thoại hoặc tên khách" aria-label="Tìm khách hoặc nhập số khách mới" autocomplete="off" enterkeyhint="search"><button type="button" class="nut don-them-khach" data-them-khach>${icon('them')}Thêm khách mới</button><button type="button" class="nut don-them-khach" data-dan>${icon('chep')}Dán tin nhắn của khách</button><textarea class="don-o-dan" data-o-dan rows="3" maxlength="1000" placeholder="Dán tin nhắn có tên, số điện thoại, địa chỉ vào đây" aria-label="Tin nhắn của khách" hidden></textarea><div class="don-ds-khach" role="status"></div></div>
          <div class="don-the-khach"></div>${sai('khach')}<div class="don-nhan-hoan" role="status"></div>
          <div class="don-luoi don-dia-chi" hidden>
            <div class="don-dau-moi ca" hidden><b>Khách mới</b><button type="button" class="nut be" data-chon-cu>Chọn khách cũ</button></div>
            <div class="don-so-moi ca" hidden>${o('Số điện thoại', html`<input name="sdt_moi" type="tel" inputmode="tel" maxlength="20" autocomplete="off">${sai('sdt_moi')}`)}<div class="don-trung" role="status"></div></div>
            <div class="don-moi ca" hidden>${o('Tên khách', html`<input name="ten_moi" maxlength="100" autocomplete="off">${sai('ten_moi')}`)}${o('Xưng hô', chon('xung_ho', App.meta.xung_ho || ['Chị', 'Anh', 'Cô', 'Chú', 'Bác', 'Ông', 'Bà', 'Em'], 'Chị', { nhan: 'Xưng hô' }))}</div>
            ${o('Địa chỉ giao', html`<textarea name="address" rows="2" maxlength="400" autocomplete="off" placeholder="Số nhà, đường, phường/xã, tỉnh/thành"></textarea>${sai('address')}`, { ca: true })}</div>
        </section>
        <section class="don-cot-hang" data-buoc-len="hang"><h3>${sd ? 'Sản phẩm trong đơn' : 'Sản phẩm'}</h3><div class="don-gia-nhac"></div>
          ${sd ? html`<h3 class="don-them-mon">Thêm món khác</h3>` : ''}
          ${combo.length ? html`<div class="don-bo">${combo.map((b, i) => html`<button type="button" data-combo="${i}" aria-pressed="false"><b>${b.ten}</b><small class="so"></small></button>`)}</div>` : ''}
          ${cbDs.length ? html`<div class="tab gach don-tab" role="group" aria-label="Bán theo combo hay món lẻ">${[['combo', 'Combo'], ['le', 'Món lẻ']].map(([k, t]) => html`<button type="button" data-tab-sp="${k}">${t} <span class="so" data-dem="${k}"></span></button>`)}</div>` : ''}
          ${SPS.length > IT_MA || cbDs.length > IT_MA ? html`<input type="search" class="don-tim-ma" data-tim-ma placeholder="${cbDs.length ? 'Tìm combo hoặc sản phẩm' : 'Tìm mã hoặc tên sản phẩm'}" aria-label="Tìm sản phẩm" autocomplete="off" enterkeyhint="done">` : ''}
          <div class="don-luoi-ma" role="group" aria-label="Chạm để chọn, chạm lần nữa để bỏ"></div>${sai('sp')}
          <div class="don-da-chon" hidden><b></b><span class="so"></span></div><div class="don-hang"></div><div class="don-uu-dai" role="status" hidden></div>${sai('uu_dai')}${len.combo_bo?.length ? html`<button type="button" class="don-chu-nut" data-combo-bo>${fmt.so(len.combo_bo.length)} combo chưa bán được ở đây, xem vì sao</button>` : ''}</section>
        <div class="don-cot-tien"><section data-buoc-len="phi"><h3>Giảm giá, phí giao</h3>
          ${'hang' in len ? html`<div class="don-hang-vc" data-hang-vc></div>` : ''}
          <div class="don-tinh">
            <div><label for="don-ship">Phí giao</label><span class="don-ship"><button type="button" class="nut be" data-mien aria-pressed="false">Miễn phí</button><span class="don-o-tien"><input id="don-ship" class="o-tien so" name="ship" inputmode="numeric" placeholder="Nhập số" autocomplete="off" value="${len.ship == null ? '' : fmt.so(len.ship)}"><i>đ</i></span></span></div>${sai('ship')}
            <div><label for="don-giam">Giảm giá</label><span class="don-o-tien"><input id="don-giam" class="o-tien so" name="discount" inputmode="numeric" placeholder="0" autocomplete="off"><i>đ</i></span></div>
            <div class="don-giam" role="status">
              <p data-ra="giam"></p><button type="button" class="nut be" data-dung-phieu hidden></button><button type="button" class="nut be" data-xem-phieu hidden>Kiểm tra lại</button>
              <div class="don-xin" hidden><input maxlength="500" placeholder="Lý do xin giảm" aria-label="Lý do xin giảm" autocomplete="off" data-ly-do-giam><button type="button" class="nut" data-xin>Xin duyệt</button></div></div>${sai('da_thu')}</div></section>
        <details class="don-gap" data-buoc-len="tra"><summary><b>Thanh toán, hẹn giao</b><small data-ra="gap"></small></summary>
          <div class="don-luoi">
            <div class="o ca"><span id="don-tt-nhan">Thanh toán</span><div class="don-hai" role="radiogroup" aria-labelledby="don-tt-nhan">
              <label class="the-chon"><input type="radio" name="pay" value="COD" checked>COD</label><label class="the-chon"><input type="radio" name="pay" value="Chuyển khoản">Chuyển khoản</label></div>${sd?.khoa_tra ? html`<small class="mo">Đơn này lên từ ${App.meta.don_ngoai?.ten || 'nơi bán'}. Khách chuyển khoản thì ghi tiền ở đó, CRM tự cập nhật.</small>` : ''}</div>
            ${o('Hẹn giao', html`${oNgay('eta', congNgay(homNay(), 3), { min: sd && sd.don.eta < homNay() ? sd.don.eta : homNay(), max: congNgay(homNay(), ETA_TOI_DA) })}${sai('eta')}`)}
            ${o('Ghi chú giao hàng', html`<input name="note" maxlength="500" autocomplete="off">`)}
            ${o('Người nhận', html`<input name="receiver" maxlength="100" autocomplete="off">`)}
            ${o('SĐT người nhận', html`<input name="phone" inputmode="tel" maxlength="20" autocomplete="off">${sai('phone')}`)}
            <div class="o ca" ${sd ? 'hidden' : ''}><span>Khách đồng ý nhận chăm sóc qua</span><div class="don-hai"><select name="consent_channel" aria-label="Kênh khách muốn">${[KHONG_HEN, ...App.meta.kenh].map(k => html`<option>${k}</option>`)}</select>
              <input name="consent_time" maxlength="300" list="don-ds-gio" placeholder="Giờ nào tiện" aria-label="Giờ khách muốn" autocomplete="off"><datalist id="don-ds-gio">${['Buổi sáng', 'Buổi trưa', 'Buổi chiều', 'Buổi tối'].map(t => html`<option value="${t}"></option>`)}</datalist></div>${sai('kenh')}</div></div></details></div>
        </div>`,
      mo: dlg => {
        const f = n => $(`[name=${n}]`, dlg), ra = n => $(`[data-ra=${n}]`, dlg), chan = $('footer', dlg), nut = $('.chinh', chan);
        chan.insertAdjacentHTML('afterbegin', String(html`<p class="nhac do" role="alert" data-loi hidden></p><div class="don-xac-nhan"><label class="kiem"><input type="checkbox" data-da-doc><span>Đã đọc lại đơn, khách đồng ý</span></label><button type="button" class="nut be" data-loi-doc>Lời đọc</button></div>
          <div class="don-tong"><small data-ra="nhan"></small><b class="so" data-ra="tong"></b></div>`));
        if (sangPos) $('.don-xac-nhan', chan).insertAdjacentHTML('beforebegin', String(html`<small class="don-tu-sang">${icon('len')}${sd ? `Lưu xong ${App.meta.don_ngoai.ten} tự đổi theo` : `Lưu xong đơn tự sang ${App.meta.don_ngoai.ten}`}</small>`));
        if (sd) $('.don-xac-nhan .kiem', chan).hidden = true;
        const oTimK = $('[data-tim-khach]', dlg), dsK = $('.don-ds-khach', dlg), oTim = $('[data-tim-ma]', dlg), luoi = $('.don-luoi-ma', dlg), gap = $('.don-gap', dlg);
        /* Điện thoại: hàng bước ở đầu, bước đủ thông tin thì có dấu xong, chạm để tới */
        const BUOC_LEN = { khach: ['khach', 'sdt_moi', 'ten_moi', 'address', 'them_don'], hang: ['sp', 'gia', 'uu_dai'], phi: ['ship', 'discount', 'da_thu'], tra: ['eta', 'phone', 'kenh'] };
        on(dlg, 'click', '[data-toi]', b => { const e = $(`[data-buoc-len=${b.dataset.toi}]`, dlg); if (e === gap) gap.open = true; e.scrollIntoView({ block: 'start', behavior: 'smooth' }); });
        const oLyDo = $('[data-ly-do-giam]', dlg), oLoi = $('[data-loi]', dlg), oDoc = $('[data-da-doc]', dlg);
        let daBam = false, loiThoai = '', dangGui = false, daDoc = '', hienMa = MOT_LAN, nhacCu = null;
        const hien = (e, co) => { e.hidden = !co; };
        /* themMoi = đang nhập khách mới bằng nút; trungKhach = khách đã có đúng số vừa gõ */
        let themMoi = false, trungKhach = null;
        const oTrung = $('.don-trung', dlg), laSo = s => /^(\+?84|0)?\d{9,10}$/.test(s.replace(/[\s.-]/g, ''));

        /* Ưu đãi do quản lý tạo: máy chủ tính, ở đây chỉ hỏi và hiện trước. Không có chương trình nào đang chạy thì không hỏi */
        const KHONG_UD = { tien: 0, ship: 0, tang: [], ds: [] }, oUD = $('.don-uu-dai', dlg), quaBt = {};
        let ud = KHONG_UD, coUD = !!len.uu_dai, khoaUD = '', dangUD = false, udDaVe = '';
        const giamUD = u => u.tien + u.ship ? `-${fmt.tien(u.tien + u.ship)}` : 'Quà tặng';
        /* Đơn đang sửa: số món từng mã và combo chưa đổi thì giữ nguyên ưu đãi, quà đã báo khách, kể cả khi chương trình đã hết */
        const demMa = ds => { const m = {}; for (const g of ds) m[g.ma] = (m[g.ma] || 0) + g.so_luong; return JSON.stringify(Object.entries(m).sort()); }, chuCbs = () => JSON.stringify([...cbs].sort());
        let cbDau = '[]', boQua = false;
        const giuUD = () => !!sd && demMa(gio) === demMa(sd.dong) && chuCbs() === cbDau;
        const quaGiu = () => !sd || boQua && !sd.ud.length || !giuUD() && sd.ud.some(u => u.tang?.length) ? [] : sd.qua;
        const udCu = ship => {
          const goc = sd.ud.reduce((a, u) => a + u.ship, 0), mien = !goc ? 0 : !sd.don.ship ? ship : Math.min(goc, ship), dau = sd.ud.findIndex(u => u.ship);
          return { tien: sd.ud.reduce((a, u) => a + u.tien, 0), ship: mien, tang: [], ds: sd.ud.map((u, i) => ({ ten: u.ten, tien: u.tien, cb: cbs.size > 0, ship: i === dau ? mien : 0 })) };
        };
        const veUD = () => {
          const qg = quaGiu(), matUD = !!sd?.ud.length && !giuUD() && !cbs.size, k = JSON.stringify([ud, qg, boQua, matUD]); if (k === udDaVe) return;
          const ds = ud.ds.filter(u => !u.cb || u.ship); /* giá combo đã hiện ngay ở dòng combo */
          udDaVe = k; hien(oUD, ds.length || ud.tang.length || qg.length || boQua || matUD);
          ve(oUD, html`${ds.map(u => html`<div><span>Ưu đãi: <b>${u.ten}</b></span><b class="so">${u.cb ? 'Miễn phí giao' : giamUD(u)}</b></div>`)}${ud.tang.map(q => { const s = kho.get(q.ma); return html`<div class="don-qua">${anhSP(s || q.ma, 'be')}<span>Tặng ${s?.ten || q.ma} x${q.so_luong}</span>${BT.filter(b => s?.[b].length > 1).map(b => html`<select data-qua="${q.ma}" data-loai="${b}" aria-label="${TEN_BT[b]} quà tặng"><option value="">${TEN_BT[b]}</option>${s[b].map(v => html`<option ${quaBt[q.ma]?.[b] === v ? 'selected' : ''}>${v}</option>`)}</select>`)}</div>`; })}
            ${qg.map(q => { const s = kho.get(q.ma); return html`<div class="don-qua">${anhSP(s || q.ma, 'be')}<span>Tặng ${tenDong(q, s?.ten || q.ma)} x${q.so_luong}</span></div>`; })}${sd?.qua.length && !sd.ud.length ? html`<button type="button" class="don-chu-nut" data-bo-qua>${boQua ? 'Giữ lại quà tặng' : 'Bỏ quà tặng'}</button>` : ''}${matUD ? html`<p class="mo">Số món đã đổi nên ưu đãi cũ (${sd.ud.map(u => u.ten).join(', ')}) không còn tính</p>` : ''}`);
        };
        on(dlg, 'click', '[data-bo-qua]', () => { boQua = !boQua; capNhatForm(); });
        on(dlg, 'change', '[data-qua]', i => { (quaBt[i.dataset.qua] ||= {})[i.dataset.loai] = i.value; capNhatForm(); });
        const goiUD = tre(async k => {
          let kq = KHONG_UD;
          try { kq = await api.get('/api/don/uu_dai', JSON.parse(k)); } catch { /* mất mạng: để máy chủ báo lại tổng đúng lúc lên đơn */ }
          if (k !== khoaUD || !dlg.open) return;
          const an = oLoi.hidden; ud = kq; dangUD = false; capNhatForm(); oLoi.hidden = an; /* câu lỗi máy chủ vừa báo còn nguyên, chỉ người bán sửa đơn mới tắt */
        }, 150);
        /* Combo sale chọn: tính ngay ở đây, máy chủ tính lại lúc lên đơn. Đã chọn combo thì không cộng thêm ưu đãi tự động */
        const udCombo = ship => {
          const ds = [], tang = new Map(); let mien = false;
          for (const [id, n] of cbs) {
            const c = cbKho.get(id), s = c.ship && !mien ? ship : 0; if (c.ship) mien = true;
            for (const q of c.tang) tang.set(q.ma, (tang.get(q.ma) || 0) + q.sl * n);
            ds.push({ cb: true, ten: c.ten, tien: c.bot * n, ship: s });
          }
          return { tien: ds.reduce((a, u) => a + u.tien, 0), ship: mien ? ship : 0, tang: [...tang].map(([ma, so_luong]) => ({ ma, so_luong })), ds };
        };
        const hoiUD = d => {
          if (giuUD()) { khoaUD = ' '; dangUD = false; ud = udCu(Number(d.ship) || 0); return; }
          if (cbs.size) { khoaUD = ' '; dangUD = false; ud = udCombo(Number(d.ship) || 0); return; }
          const sl = {}; for (const g of gio) sl[g.ma] = (sl[g.ma] || 0) + g.so_luong;
          const k = coUD && gio.length && maChon().every(s => s.gia > 0) ? JSON.stringify({ dong: JSON.stringify(Object.entries(sl).map(([ma, so_luong]) => ({ ma, so_luong }))), ship: d.ship || 0, ...(sd ? { sua: sd.id } : x ? { customer_id: x.khach.id } : moi || themMoi ? { moi: 1 } : {}) }) : '';
          if (k === khoaUD) return;
          khoaUD = k; dangUD = !!k;
          if (k) goiUD(k); else ud = KHONG_UD; /* đang hỏi thì giữ số cũ để khỏi nháy */
        };
        const thieuQua = () => { for (const q of ud.tang) for (const b of BT) if (kho.get(q.ma)?.[b].length > 1 && !quaBt[q.ma]?.[b]) return `Chọn ${TEN_BT[b].toLowerCase()} cho quà tặng`; return ''; };

        const tinh = () => {
          const ten = moi || themMoi ? f('ten_moi').value.trim() : x?.khach.name || '', sdt = moi || x?.khach.phone || '';
          const d = {
            dong: gio, receiver: f('receiver').value.trim() || ten, phone: f('phone').value.trim() || sdt, address: f('address').value.replace(/\s+/g, ' ').trim(), eta: f('eta').value,
            pay: $('[name=pay]:checked', dlg)?.value ?? sd?.don.pay, note: f('note').value.trim(), discount: soTien(f('discount')), ship: f('ship').value && soTien(f('ship')), ten,
          };
          d.tam = d.dong.reduce((a, g) => a + g.so_luong * giaG(g), 0);
          d.con = Math.max(0, d.tam - ud.tien); /* tiền hàng sau ưu đãi */
          d.tong = d.con - d.discount + Math.max(0, Number(d.ship) - ud.ship);
          return d;
        };
        const maChon = () => [...new Set(gio.map(g => g.ma))].map(ma => kho.get(ma));
        const thieuBt = () => { for (const g of gio) for (const k of BT) if (!g[k] && kho.get(g.ma)[k].length) return `Chọn ${TEN_BT[k].toLowerCase()} cho ${thuong(kho.get(g.ma).ten)}`; return ''; };

        /* Giảm giá: trong mức thì thôi, quá mức thì xin duyệt ngay tại chỗ. Trả câu lỗi nếu chưa được */
        const veGiam = d => {
          const p = x?.phieu || {}, qua = gio.length && d.discount > d.con, vuot = d.discount > conGiam();
          const duDuyet = p.status === 'duyet' && p.discount >= d.discount, choDu = p.status === 'cho' && p.discount >= d.discount;
          const [mau, chu] = qua ? ['do', 'Giảm nhiều hơn tiền hàng']
            : vuot && duDuyet ? ['tot', 'Quản lý đã duyệt mức giảm này']
              : p.status === 'cho' ? ['vang', `Đang chờ quản lý duyệt giảm ${fmt.tien(p.discount)}`]
                : p.status === 'tu_choi' && vuot && d.discount >= p.discount ? ['do', `Quản lý không đồng ý giảm ${fmt.tien(p.discount)}`]
                  : vuot ? ['vang', `Giảm ${fmt.tien(d.discount)} cần quản lý duyệt`]
                    : p.status === 'duyet' ? ['tot', `Quản lý đồng ý giảm đến ${fmt.tien(p.discount)}`] : ['', chuGiam()];
          $('.don-giam', dlg).className = 'don-giam ' + mau; ra('giam').textContent = chu;
          hien($('.don-giam', dlg), chu);
          hien($('[data-xem-phieu]', dlg), p.status === 'cho' && !qua);
          const dung = $('[data-dung-phieu]', dlg); hien(dung, p.status === 'duyet' && d.discount < p.discount && !qua && p.discount <= d.con); dung.textContent = 'Giảm mức này';
          hien($('.don-xin', dlg), vuot && !duDuyet && !qua && !choDu);
          return qua ? 'Sửa lại mức giảm' : vuot && !duDuyet ? (choDu ? 'Chờ quản lý duyệt mức giảm' : 'Mức giảm này cần xin duyệt') : '';
        };
        const timLoi = (d, giam) => ({
          sdt_moi: themMoi && !moi && (trungKhach ? 'Số này đã có khách, bấm Chọn khách này' : !laSo(f('sdt_moi').value) ? 'Nhập đủ số điện thoại' : 'Số này chưa thêm được, xem lại'),
          khach: sd ? '' : !x && !moi && !themMoi ? 'Chọn khách, hoặc bấm Thêm khách mới' : x?.chan_ban?.length ? x.chan_ban[0] : '',
          them_don: f('them_don')?.checked === false && 'Xác nhận khách muốn đặt thêm đơn', ten_moi: (moi || themMoi) && !d.ten && 'Nhập tên khách', address: (x || moi || themMoi) && !d.address && 'Nhập địa chỉ',
          gia: !suaGia && maChon().some(s => !s.gia_duyet && !maCu.has(s.ma)) && 'Giá bán chưa được duyệt',
          sp: !gio.length ? 'Chạm vào sản phẩm khách mua' : gio.filter(g => giaG(g) <= 0 && g.gia0 !== 0).map(g => `${kho.get(g.ma).ten} chưa có giá bán`)[0] || thieuBt(), uu_dai: ud.tien > d.tam && gio.length ? 'Ưu đãi lớn hơn tiền hàng, sửa lại giá hoặc bỏ combo' : dangUD ? 'Đang tính ưu đãi, chờ một chút rồi bấm lại' : thieuQua(), ship: d.ship === '' && 'Nhập phí giao hoặc bấm Miễn phí', discount: giam,
          da_thu: sd?.don.paid_at && (d.tong !== sd.don.total || d.pay !== sd.don.pay) && `Đơn đã ghi thu ${fmt.tien(sd.don.total)}. Bỏ ghi nhận thu tiền trước rồi mới đổi tổng tiền, cách thanh toán`,
          eta: !d.eta ? 'Chọn ngày giao' : d.eta !== sd?.don.eta && (d.eta < homNay() || d.eta > congNgay(homNay(), ETA_TOI_DA)) && `Từ hôm nay đến ${ETA_TOI_DA} ngày tới`,
          phone: f('phone').value.trim() && !/^(\+?84|0)?\d{9,10}$/.test(d.phone.replace(/[\s.-]/g, '')) && 'Số điện thoại chưa đúng',
          kenh: f('consent_channel').value !== KHONG_HEN && !f('consent_time').value.trim() && 'Nhập giờ khách tiện nghe máy',
        });

        /* ---- Hãng vận chuyển, phí giao theo bảng phí. Sale tự gõ phí hoặc bấm Miễn phí thì giữ số đó ---- */
        const hangCu = sd && HANG.find(h => h.ten === sd.don.van_chuyen);
        let hang = sd ? hangCu : hang1, goi = sd ? null : hang1?.goi[0], phiTay = !goi;
        const veVC = () => { const e = $('[data-hang-vc]', dlg); if (e) ve(e, HANG.length ? html`<div class="don-chip" role="group" aria-label="Hãng vận chuyển">${HANG.map(h => html`<button type="button" data-hang="${h.id}" aria-pressed="${String(h === hang)}">${App.hinhHang(h.ten)} ${h.ten}</button>`)}</div>
          ${!hang ? sd?.don.van_chuyen ? html`<small class="mo">Đơn đang ghi hãng ${sd.don.van_chuyen}</small>` : html`<small class="mo">Chưa chọn hãng, chọn sau lúc đi đơn cũng được</small>` : hang.goi.length ? html`<div class="don-chip" role="group" aria-label="Dịch vụ của ${hang.ten}">${hang.goi.map((g, i) => html`<button type="button" data-goi="${i}" aria-pressed="${String(g === goi)}">${g.ten} <b class="so">${g.phi ? fmt.tien(g.phi) : 'Miễn phí'}</b>${g.mien_tu ? html`<small>Miễn phí từ ${fmt.tien(g.mien_tu)}</small>` : ''}</button>`)}</div>`
            : html`<small class="mo">${hang.ten} chưa có bảng phí, nhập phí giao ở dưới.${suaGia ? '' : ' Nhờ quản lý khai bảng phí để máy tự điền.'}</small>`}
          ${suaGia ? html`<button type="button" class="don-chu-nut" data-bang-phi>${HANG.some(h => h.goi.length) ? 'Sửa bảng phí' : 'Khai bảng phí'}</button>` : ''}` : html`<small class="mo">Chưa có hãng vận chuyển nào đang nối ở ${App.meta.don_ngoai?.ten}. Nhập phí giao bằng tay.</small>`); };
        const datHang = h => { hang = h; goi = h?.goi[0]; if (goi) phiTay = false; else { if (!phiTay) f('ship').value = ''; phiTay = true; } /* hãng này chưa khai phí: đừng để sót phí của hãng trước */ veVC(); capNhatForm(); };
        const dienPhi = () => {
          if (phiTay || !goi) return;
          const tien = Math.max(0, gio.reduce((a, g) => a + g.so_luong * giaG(g), 0) - (giuUD() ? udCu(0).tien : cbs.size ? udCombo(0).tien : ud.tien) - soTien(f('discount')));
          f('ship').value = fmt.so(goi.mien_tu && tien >= goi.mien_tu ? 0 : goi.phi);
        };
        on(dlg, 'click', '[data-hang]', b => sd && hang?.id === b.dataset.hang ? 0 : datHang(hang?.id === b.dataset.hang ? null : HANG.find(h => h.id === b.dataset.hang)));
        on(dlg, 'click', '[data-goi]', b => { goi = hang.goi[+b.dataset.goi]; phiTay = false; veVC(); capNhatForm(); });
        on(dlg, 'click', '[data-bang-phi]', b => App.bangPhi(moi => { for (const h of HANG) h.goi = moi.find(m => m.id === h.id)?.goi || []; datHang(hang); }, b));
        f('ship').addEventListener('input', () => { phiTay = true; });

        /* ---- Khách ---- */
        const veKhach = () => {
          const k = x?.khach, t = !sd && donTruoc(), dang = !sd && x?.don?.find(d => ['Chờ giao', 'Đang giao'].includes(d.status)), cu = !!f('them_don')?.checked;
          hien($('.don-chon-khach', dlg), !k && !themMoi); hien($('.don-dia-chi', dlg), k || moi || themMoi); hien($('.don-moi', dlg), moi || themMoi);
          for (const c of ['.don-dau-moi', '.don-so-moi']) hien($(c, dlg), themMoi);
          ve($('.don-the-khach', dlg), !k ? '' : html`<div class="co-dd don-the">${ddKhach(k)}<div>${tenGoi(html`<b class="cat">${k.name}</b>`, k.phone, { ten: k.name, dnc: k.dnc })}<small class="so">${soMang(k.phone, { ten: k.name, dnc: k.dnc })}</small></div>${coDinh ? '' : html`<button type="button" class="nut be" data-doi-khach>Đổi khách</button>`}</div>
            ${!sd && x.chan_ban?.length ? html`<div class="nhac do">${icon('canh')}<div>${x.chan_ban.map(l => html`<p>${l}</p>`)}</div></div>` : ''}
            ${t ? html`<div class="don-truoc"><small>Đơn gần nhất ${ngayGon(t.created)}: ${spGon(t) || `#${t.id}`}</small>${t.dong?.some(s => kho.has(s.ma)) ? html`<button type="button" class="nut be" data-mua-lai>${icon('lap')}Mua lại đơn trước</button>` : ''}</div>` : ''}
            ${dang ? html`<div class="nhac vang">${icon('canh')}<div>Đang có đơn #${dang.id} ${dang.status.toLowerCase()}.<label class="kiem"><input type="checkbox" name="them_don" ${cu ? 'checked' : ''}>Khách muốn đặt thêm đơn nữa</label>${sai('them_don')}</div></div>` : ''}`);
        };
        const datKhach = y => {
          x = y; moi = null; themMoi = false; trungKhach = null; ve(oTrung, '');
          if (y) {
            const k = y.khach, dc = y.don?.find(d => d.address)?.address;
            f('address').value = dc || ''; f('address').placeholder = k.area ? `Khu vực trong hồ sơ: ${k.area}` : 'Số nhà, đường, phường/xã, tỉnh/thành';
            const s = f('consent_channel'); if (k.consent_channel && ![...s.options].some(i => i.value === k.consent_channel)) s.add(new Option(k.consent_channel));
            s.value = k.consent === 'Đồng ý' && k.consent_channel && k.consent_time ? k.consent_channel : KHONG_HEN; f('consent_time').value = k.consent_time || '';
          }
          veKhach(); capNhatForm();
        };
        let dcDan = ''; /* địa chỉ trong tin nhắn vừa dán: khách cũ cũng giao theo địa chỉ mới này */
        const chonK = id => layChoDon(id).then(y => { napMa(); datKhach(y); if (dcDan) { f('address').value = dcDan; dcDan = ''; capNhatForm(); } if (!camUng()) (y.khach && f('address').value ? oTim || nut : f('address')).focus({ preventScroll: true }); });
        let luotK = 0;
        const veDsKhach = (r, q) => {
          moi = r.so && !r.ds.some(c => c.phone === r.so) && !r.bao ? r.so : null;
          ve(dsK, html`${q || !r.ds.length ? '' : html`<small class="mo">Vừa cập nhật gần đây</small>`}${(q ? r.ds : r.ds.slice(0, 4)).map(c => html`<button type="button" data-id="${c.id}">${ddKhach(c)}<span><b class="cat">${c.name}</b><small class="cat">${c.address || soMang(c.phone)}</small><small class="cat">${c.don_id ? `Đơn ${ngayGon(c.don_ngay)}: ${c.hang || `#${c.don_id}`}` : 'Chưa có đơn'}</small></span></button>`)}
            ${r.bao ? html`<div class="nhac do">${icon('canh')}<div>${r.bao}</div></div>` : moi ? html`<p class="don-bao-moi">Khách mới, lưu cùng lúc với đơn</p>`
              : q && !r.ds.length ? html`<p class="mo">Chưa có khách này. ${/\d{3}/.test(q) ? 'Gõ đủ số điện thoại để thêm mới.' : html`<button type="button" class="nut be" data-ten-moi>Thêm khách "${q}"</button>`}</p>` : ''}`);
          veKhach(); capNhatForm();
        };
        const timK = async () => {
          const l = ++luotK, q = oTimK.value.trim();
          try { const r = await api.get('/api/don/len', { q }); if (l === luotK && !x && !themMoi) veDsKhach(r, q); }
          catch (e) { if (l === luotK) ve(dsK, trong('Chưa tải được danh sách khách', e.message)); }
        };
        oTimK.addEventListener('input', () => { luotK++; if (moi) { moi = null; veKhach(); capNhatForm(); } });
        oTimK.addEventListener('input', tre(timK));
        oTimK.addEventListener('keydown', e => { if (e.key !== 'Enter' || e.isComposing) return; e.preventDefault(); const b = $$('[data-id]', dsK); if (b.length === 1) b[0].click(); else if (moi) f('ten_moi').focus(); });
        on(dsK, 'click', '[data-id]', b => App.lam(b, () => chonK(+b.dataset.id)));
        /* ---- Khách mới: nhập ngay trên đơn, lưu cùng lúc với đơn ---- */
        const kiemSo = async () => {
          const l = ++luotK, q = f('sdt_moi').value.trim();
          moi = null; trungKhach = null;
          if (!laSo(q)) { ve(oTrung, ''); return capNhatForm(); }
          try {
            const r = await api.get('/api/don/len', { q });
            if (l !== luotK || !themMoi) return;
            trungKhach = r.ds.find(c => c.phone === r.so) || null; moi = r.so && !trungKhach && !r.bao ? r.so : null;
            ve(oTrung, trungKhach ? html`<div class="nhac vang">${icon('canh')}<div>Số này đã có khách <b>${trungKhach.name}</b>. <button type="button" class="nut be" data-id="${trungKhach.id}">Chọn khách này</button></div></div>`
              : r.bao ? html`<div class="nhac do">${icon('canh')}<div>${r.bao}</div></div>` : '');
          } catch (e) { if (l === luotK && themMoi) ve(oTrung, html`<div class="nhac do">${icon('canh')}<div>Chưa kiểm được số này. ${e.message}</div></div>`); }
          capNhatForm();
        };
        const batMoi = () => {
          const q = oTimK.value.trim(), so = /^[+\d\s.-]+$/.test(q);
          if (q) f(so ? 'sdt_moi' : 'ten_moi').value = q;
          themMoi = true; veKhach(); kiemSo(); f(so && q ? 'ten_moi' : 'sdt_moi').focus({ preventScroll: !camUng() });
        };
        on(dlg, 'click', '[data-them-khach],[data-ten-moi]', batMoi);
        /* Dán cả tin nhắn: máy tách số, tên, địa chỉ vào từng ô. Dán vào ô tìm hay ô số cũng được */
        const dienTin = tin => {
          const t = App.tachTin(tin);
          if (!t.so && !t.dia_chi) return false;
          if (!themMoi) { oTimK.value = ''; batMoi(); }
          if (t.so) f('sdt_moi').value = t.so;
          if (t.ten) f('ten_moi').value = t.ten;
          if (t.dia_chi) f('address').value = dcDan = t.dia_chi;
          if (t.xung_ho && [...f('xung_ho').options].some(x => x.value === t.xung_ho)) f('xung_ho').value = t.xung_ho;
          kiemSo(); if (camUng()) document.activeElement?.blur();
          const thieu = [!t.so && 'số điện thoại', !t.ten && 'tên', !t.dia_chi && 'địa chỉ'].filter(Boolean);
          App.toast(thieu.length ? `Chưa thấy ${thieu.join(', ')} trong tin nhắn, nhập thêm giúp` : 'Đã điền từ tin nhắn, xem lại giúp');
          return true;
        };
        const oDan = $('[data-o-dan]', dlg), moDan = () => { oDan.hidden = false; oDan.focus(); };
        on(dlg, 'click', '[data-dan]', async () => {
          if (!oDan.hidden) return oDan.focus();
          try { const tin = await navigator.clipboard.readText(); if (dienTin(tin)) return; } catch { /* máy không cho đọc: để người bán tự dán vào ô */ }
          moDan();
        });
        oDan.addEventListener('input', tre(() => { if (dienTin(oDan.value)) { oDan.value = ''; oDan.hidden = true; } }, 400));
        for (const i of [oTimK, f('sdt_moi')]) i.addEventListener('paste', e => { const tin = e.clipboardData?.getData('text') || '', t = App.tachTin(tin); if (t.so && (t.ten || t.dia_chi) && dienTin(tin)) e.preventDefault(); });
        on(dlg, 'click', '[data-chon-cu]', () => { oTimK.value = ''; datKhach(null); timK(); if (!camUng()) oTimK.focus(); });
        on(oTrung, 'click', '[data-id]', b => App.lam(b, () => chonK(+b.dataset.id)));
        f('sdt_moi').addEventListener('input', () => { luotK++; moi = null; trungKhach = null; ve(oTrung, ''); });
        f('sdt_moi').addEventListener('input', tre(kiemSo));
        on(dlg, 'click', '[data-doi-khach]', () => { datKhach(null); f('address').value = ''; oTimK.value = ''; timK(); if (!camUng()) oTimK.focus(); });
        on(dlg, 'click', '[data-mua-lai]', () => {
          const t = donTruoc(), mua = t.dong.filter(s => !s.tang), bo = mua.filter(s => !kho.has(s.ma)).map(s => s.ten || s.ma); /* quà tặng lần trước không phải món khách mua */
          cbs.clear(); gio = [];
          const con = mua.filter(s => kho.has(s.ma)).map(s => ({ ma: s.ma, so_luong: s.so_luong, ...Object.fromEntries(['mau_sac', 'size'].map(k => [k, kho.get(s.ma)[k].length && !kho.get(s.ma)[k].includes(s[k]) ? '' : s[k] || ''])) }));
          /* Combo lần trước còn chạy và đơn còn đủ món thì lên lại đúng combo đó, theo giá bây giờ */
          let het = 0;
          for (const u of t.uu_dai_ct ? JSON.parse(t.uu_dai_ct) : []) if (String(u.id).startsWith('pos-')) {
            const c = cbKho.get(String(u.id).slice(4));
            for (let n = u.so_luong || 1; n > 0; n--) if (!c || !lapCombo(c, con)) { het++; break; }
          }
          gio.push(...con.filter(s => s.so_luong > 0));
          if (t.address) f('address').value = t.address;
          veHang(); capNhatForm(); App.toast(bo.length ? `Đã bỏ mã ngừng bán: ${bo.join(', ')}` : het ? 'Đã chép đơn trước. Combo lần trước không còn chạy nên tính giá lẻ' : 'Đã chép đơn trước', bo.length || het ? 'loi' : 'ok');
        });

        /* ---- Sản phẩm ---- */
        let tab = cbDs.length ? 'combo' : 'le';
        /* Thẻ combo: ảnh món chính kèm số món, giá, phần bớt. Bấm lần nữa thì bỏ chọn, số bộ chỉnh ở dòng bên dưới */
        const theCb = c => {
          const n = cbs.get(c.id), sl = c.mon.reduce((a, m) => a + m.sl, 0), khac = [...new Set(c.mon.map(m => m.ma))][1];
          const phu = [c.ship && 'Miễn phí giao', c.tang.length && `Tặng ${c.tang.map(m => `${m.sl} ${thuong(kho.get(m.ma).ten)}`).join(', ')}`, c.den && `Đến ${ngayGon(c.den)}`, c.dk.length && `Điều kiện: ${c.dk.join(', ')}`].filter(Boolean);
          return html`<button type="button" data-them-cb="${c.id}" class="${n ? 'co' : ''}" aria-pressed="${String(!!n)}" aria-label="${n ? 'Bỏ chọn' : 'Chọn'} ${c.ten}, ${fmt.tien(c.gia)}">
            <span class="don-cb-anh">${anhSP(kho.get(c.mon[0].ma) || c.mon[0].ma)}${khac ? anhSP(kho.get(khac), 'be') : ''}<em class="so">x${sl}</em></span>
            <span><b>${c.ten}</b><small>${monCombo(c)}</small><span class="so don-cb-gia">${fmt.tien(c.gia)}${c.bot ? html` <s>${fmt.tien(c.le)}</s>` : ''}</span>${phu.length ? html`<small>${phu.join('. ')}</small>` : ''}</span>${n ? html`<i class="so">${n}</i>` : ''}</button>`;
        };
        const veLuoi = doiTab => {
          const q = khongDau(oTim?.value.trim()), tu = q.split(/\s+/), hang = s => { const m = khongDau(s.ma); return m === q ? 0 : m.startsWith(q) ? 1 : 2; };
          const hop = SPS.filter(s => { const t = khongDau(`${s.ma} ${s.ten}`); return tu.every(w => t.includes(w)); });
          if (q) hop.sort((a, b) => hang(a) - hang(b));
          const cb = cbDs.filter(c => { const t = khongDau(`${c.ten} ${c.mon.map(m => `${m.ma} ${kho.get(m.ma).ten}`).join(' ')}`); return tu.every(w => t.includes(w)); });
          if (doiTab && q && (tab === 'combo' ? !cb.length && hop.length : !hop.length && cb.length)) tab = tab === 'combo' ? 'le' : 'combo'; /* gõ tìm mà bên này không có thì sang bên kia */
          for (const [k, n] of [['combo', cb.length], ['le', hop.length]]) { const b = $(`[data-tab-sp="${k}"]`, dlg); if (b) { b.setAttribute('aria-pressed', String(k === tab)); $('[data-dem]', b).textContent = fmt.so(n); } }
          const soCb = Math.ceil(hienMa / 2); /* thẻ combo to hơn, hiện ít để dòng đã chọn ở dưới không trôi xa */
          luoi.classList.toggle('don-luoi-cb', tab === 'combo');
          if (tab === 'combo') return ve(luoi, cb.length ? html`${cb.slice(0, soCb).map(theCb)}${cb.length > soCb ? html`<button type="button" class="don-xem-them" data-xem-them>Xem thêm ${dem(cb.length - soCb)}</button>` : ''}` : html`<small class="mo">Không có combo nào khớp</small>`);
          const co = new Map(); for (const g of gio) if (!g.cb) co.set(g.ma, (co.get(g.ma) || 0) + g.so_luong);
          ve(luoi, hop.length ? html`${hop.slice(0, hienMa).map(s => html`<button type="button" data-them-ma="${s.ma}" class="${co.has(s.ma) ? 'co' : ''}" aria-pressed="${String(co.has(s.ma))}" aria-label="${co.has(s.ma) ? 'Bỏ chọn' : 'Chọn'} ${s.ten}">${anhSP(s)}<b>${s.ten}</b><small class="so">${s.gia > 0 ? fmt.tien(s.gia) : 'Chưa có giá'}</small>${s.gia_duyet ? '' : html`<small class="don-chua-duyet">Chưa duyệt giá</small>`}${co.has(s.ma) ? html`<i class="so">${co.get(s.ma)}</i>` : ''}</button>`)}${hop.length > hienMa ? html`<button type="button" class="don-xem-them" data-xem-them>Xem thêm ${dem(hop.length - hienMa)}</button>` : ''}` : html`<small class="mo">${SPS.length ? 'Không có mã nào khớp' : 'Chưa có sản phẩm nào đang bán'}</small>`);
        };
        const veHang = () => { ve($('.don-hang', dlg), html`${[...cbs].map(dongCombo)}${gio.map((g, i) => g.cb ? '' : dongHang(g, i))}`); veLuoi(); };
        /* Thêm, bớt một bộ. Món phải chọn màu, size thì tách từng cái để mỗi cái chọn một loại */
        const canChon = m => BT.some(k => !m[k] && kho.get(m.ma)[k].length > 1);
        const themCb = c => {
          c.mon.forEach((m, j) => {
            const cu = !canChon(m) && gio.find(g => g.cb === c.id && g.j === j);
            if (cu) { cu.so_luong += m.sl; return; }
            const moi1 = n => { const g = { ma: m.ma, mau_sac: '', size: '', so_luong: n, cb: c.id, j }; for (const k of BT) g[k] = m[k] || (kho.get(m.ma)[k].length === 1 ? kho.get(m.ma)[k][0] : ''); gio.push(g); };
            if (canChon(m)) for (let i = 0; i < m.sl; i++) moi1(1); else moi1(m.sl);
          });
          cbs.set(c.id, (cbs.get(c.id) || 0) + 1);
        };
        const botCb = c => {
          c.mon.forEach((m, j) => { for (let i = gio.length - 1, n = m.sl; i >= 0 && n > 0; i--) if (gio[i].cb === c.id && gio[i].j === j) { const b = Math.min(n, gio[i].so_luong); gio[i].so_luong -= b; n -= b; if (!gio[i].so_luong) gio.splice(i, 1); } });
          const n = cbs.get(c.id) - 1; n > 0 ? cbs.set(c.id, n) : cbs.delete(c.id);
        };
        const boCb = id => { cbs.delete(id); gio = gio.filter(g => g.cb !== id); };
        /* Dựng lại một bộ từ các món rời của đơn trước. Thiếu món thì thôi */
        const lapCombo = (c, con) => {
          const thu = con.map(s => ({ ...s })), lay = [];
          for (const m of c.mon) for (let i = 0; i < m.sl; i++) { const s = thu.find(s => s.ma === m.ma && s.so_luong > 0 && BT.every(k => !m[k] || s[k] === m[k])); if (!s) return false; s.so_luong--; lay.push(s); }
          const dau = gio.length; themCb(c);
          for (const g of gio.slice(dau)) { const s = lay.find(s => s.ma === g.ma); for (const k of BT) if (!g[k]) g[k] = s[k]; lay.splice(lay.indexOf(s), g.so_luong); }
          con.forEach((s, i) => { s.so_luong = thu[i].so_luong; });
          return true;
        };
        /* Bỏ chọn cả thẻ. Bỏ nhiều món một lúc thì cho lấy lại, phòng bấm nhầm */
        const boChon = (ten, loc, id) => {
          const bo = gio.filter(loc), n = cbs.get(id), sl = bo.reduce((a, g) => a + g.so_luong, 0);
          gio = gio.filter(g => !loc(g)); cbs.delete(id); veHang(); capNhatForm();
          if (sl > 1) App.toast(`Đã bỏ ${ten}`, 'ok', { lau: 5000, nut: [['Hoàn lại', () => { if (!dlg.open || gio.some(loc)) return; if (n) cbs.set(id, n); gio.push(...bo); veHang(); capNhatForm(); }]] });
        };
        const oThe = (k, v) => $(`[data-them-${k}="${CSS.escape(v)}"]`, luoi)?.focus({ preventScroll: true });
        on(luoi, 'click', '[data-them-cb]', b => {
          const c = cbKho.get(b.dataset.themCb);
          if (cbs.has(c.id)) { boChon(c.ten, g => g.cb === c.id, c.id); return oThe('cb', c.id); }
          themCb(c); veHang(); capNhatForm();
          if (c.mon.some(canChon)) $$('.don-cb', dlg).at(-1)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
          else oThe('cb', c.id);
        });
        on(dlg, 'click', '[data-cb-sl]', b => { const c = cbKho.get(b.dataset.cbSl), n = +b.dataset.n; if (n > 0 && cbs.get(c.id) >= 99) return; n > 0 ? themCb(c) : botCb(c); veHang(); capNhatForm(); $(`[data-cb-sl="${CSS.escape(c.id)}"][data-n="${n}"]`, dlg)?.focus({ preventScroll: true }); });
        on(dlg, 'click', '[data-tab-sp]', b => { tab = b.dataset.tabSp; hienMa = MOT_LAN; veLuoi(); });
        on(dlg, 'click', '[data-xem-combo]', b => { tab = 'combo'; hienMa = MOT_LAN; if (oTim) oTim.value = kho.get(b.dataset.xemCombo).ten; veLuoi(); luoi.scrollIntoView({ block: 'center', behavior: 'smooth' }); });
        on(dlg, 'click', '[data-combo-bo]', () => App.modal({ tieuDe: `Combo chưa bán được ở đây`, rong: 'nho', than: html`<p class="mo">Các combo này đang chạy ở ${App.meta.don_ngoai.ten} nhưng thiếu thông tin. Sửa ở đó, lượt lấy về sau sẽ tự hiện cho sale.</p><ul class="don-cb-bo">${len.combo_bo.map(c => html`<li><b>${c.ten}</b><small>${c.vi}</small></li>`)}</ul>` }));
        const them = (ma, dongMoi) => {
          const s = kho.get(ma), cu = !dongMoi && gio.findLast(g => g.ma === ma && !g.cb);
          if (cu) cu.so_luong = Math.min(999, cu.so_luong + 1);
          else { const g = { ma, mau_sac: '', size: '', so_luong: 1 }; for (const k of BT) if (s[k].length === 1) g[k] = s[k][0]; gio.push(g); }
          veHang(); capNhatForm();
          /* Còn phải chọn màu, size thì đưa tới đúng dòng đó */
          if (!cu && coBt(s)) $('.don-hang', dlg).lastElementChild?.scrollIntoView({ block: 'center', behavior: 'smooth' });
          else $(`[data-them-ma="${CSS.escape(ma)}"]`, luoi)?.focus({ preventScroll: true });
        };
        on(luoi, 'click', '[data-them-ma]', b => { const ma = b.dataset.themMa, loc = g => g.ma === ma && !g.cb; if (!gio.some(loc)) return them(ma); boChon(kho.get(ma).ten, loc); oThe('ma', ma); });
        on(luoi, 'click', '[data-xem-them]', () => { hienMa += 24; veLuoi(); });
        on(dlg, 'click', '[data-loai-khac]', b => them(b.dataset.loaiKhac, true));
        oTim?.addEventListener('input', () => { hienMa = MOT_LAN; veLuoi(true); });
        oTim?.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); const b = oTim.value.trim() && $('[data-them-ma],[data-them-cb]', luoi); if (b) { b.getAttribute('aria-pressed') === 'true' ? App.toast('Đã có trong đơn, chỉnh số lượng bằng nút + và −') : b.click(); oTim.value = ''; veLuoi(); oTim.focus({ preventScroll: true }); } } });
        on(dlg, 'click', '[data-combo]', b => { if (b.getAttribute('aria-pressed') === 'true') return boChon(combo[+b.dataset.combo].ten, () => true); cbs.clear(); gio = Object.entries(combo[+b.dataset.combo].dong).map(([ma, n]) => ({ ma, mau_sac: '', size: '', so_luong: n })); veHang(); capNhatForm(); });
        /* Giá cũ chỉ giữ cho đúng số món khách đã đặt: thêm quá thì phần thêm thành dòng mới theo giá đang bán */
        const hetGiaCu = g => !duyetGiam && g.gia != null && g.gia !== kho.get(g.ma).gia && gio.reduce((a, h) => a + (h.ma === g.ma && h.gia === g.gia ? h.so_luong : 0), 0) >= sd.dong.reduce((a, h) => a + (h.ma === g.ma && h.gia === g.gia ? h.so_luong : 0), 0);
        on(dlg, 'input', '[data-gia]', i => { const g = gio[+i.dataset.gia]; g.gia = i.value.trim() ? soTien(i) : undefined; capNhatForm(); });
        on(dlg, 'click', '[data-sl]', b => { const i = +b.dataset.sl; let g = gio[i];
          if (+b.dataset.n > 0 && hetGiaCu(g)) {
            const m = gio.find(h => h.ma === g.ma && !h.cb && h.gia === undefined && BT.every(k => h[k] === g[k]));
            if (m) m.so_luong++; else gio.splice(i + 1, 0, { ma: g.ma, mau_sac: g.mau_sac, size: g.size, so_luong: 1 });
            App.toast(`Món thêm tính theo giá đang bán ${fmt.tien(kho.get(g.ma).gia)}`); veHang(); return capNhatForm();
          }
          g.so_luong = Math.min(999, g.so_luong + +b.dataset.n); if (g.so_luong < 1) { gio.splice(i, 1); veHang(); } else veLuoi(); capNhatForm(); });
        on(dlg, 'click', '[data-bt-chon]', b => { gio[+b.dataset.i][b.dataset.btChon] = b.dataset.gt; for (const n of b.parentElement.children) n.setAttribute('aria-pressed', String(n === b)); capNhatForm(); });
        for (const ev of ['input', 'change']) on(dlg, ev, '[data-bt]', i => { gio[+i.dataset.i][i.dataset.bt] = i.value.trim(); capNhatForm(); });

        /* Tồn còn bán được ở nơi bán, chỉ để người bán liệu lời: không chặn lên đơn. Không xem được thì thôi */
        const ton = new Map();
        const hoiTon = ma => {
          if (ton.has(ma)) return; ton.set(ma, null);
          api.get('/api/pos/kho/ton', { ma }).then(r => { ton.set(ma, r); if (dlg.open) veTon(); }).catch(() => { });
        };
        const veTon = () => gio.forEach((g, i) => {
          const e = $(`[data-ton="${i}"]`, dlg), nutCho = $(`[data-cho-hang="${i}"]`, dlg); if (!e) return;
          if (nutCho) nutCho.hidden = true;
          hoiTon(g.ma);
          const r = ton.get(g.ma), gon = s => String(s || '').trim().toLowerCase(), kho1 = {};
          const o = r?.co === false ? [] : (r?.o || []).filter(b => b.ban != null && (!BT.includes('mau_sac') || !g.mau_sac || gon(b.mau) === gon(g.mau_sac)) && (!BT.includes('size') || !g.size || gon(b.size) === gon(g.size)));
          e.hidden = !o.length; if (!o.length) return;
          const du = BT.every(k => g[k] || !kho.get(g.ma)[k].length), con = o.reduce((a, b) => a + b.ban, 0);
          const can = gio.filter(h => h.ma === g.ma && BT.every(k => h[k] === g[k])).reduce((a, h) => a + h.so_luong, 0);
          for (const b of o) for (const k of b.kho) kho1[k.ten] = (kho1[k.ten] || 0) + k.ban;
          const cac = Object.entries(kho1), thieu = du && con < can;
          e.classList.toggle('thieu', thieu); if (nutCho) { nutCho.hidden = !thieu; nutCho.dataset.can = can - Math.max(con, 0); }
          e.title = r.luc ? `Số ở ${App.meta.don_ngoai.ten} lúc ${lucGon(r.luc)}` : '';
          e.textContent = `${con ? `${thieu ? 'Thiếu hàng, chỉ còn' : 'Còn'} bán được ${fmt.so(con)}` : 'Hết hàng'}${du ? '' : ', tính cả các loại'}${cac.length > 1 ? ` (${cac.map(([t, n]) => `${t} ${fmt.so(n)}`).join(', ')})` : ''}${r.cu ? ', số đã cũ' : ''}`;
        });
        const veNhacGia = () => {
          const chua = (SPS.length <= IT_MA ? SPS : maChon()).filter(s => !s.gia_duyet && !(sd && !gio.some(g => g.ma === s.ma)) && !maCu.has(s.ma)).map(s => thuong(s.ten)), khoa = chua.join('|');
          if (khoa === nhacCu) return;
          nhacCu = khoa;
          const ten = `Giá ${chua.slice(0, 3).join(', ')}${chua.length > 3 ? ` và ${chua.length - 3} mã khác` : ''} chưa được duyệt`;
          ve($('.don-gia-nhac', dlg), !chua.length ? '' : html`<div class="nhac vang">${icon('canh')}<div>${suaGia ? `${ten}. Duyệt ở màn Sản phẩm để sale lên được đơn.`
            : html`${ten} nên chưa lên đơn được. Nhờ quản lý duyệt giá.<br><button type="button" class="nut be" data-xem-gia>Kiểm tra lại</button>`}</div></div>`);
        };
        /* Khách này từng nhận, hoàn mấy đơn: chỉ để liệu lời và xin cọc, không chặn. Không xem được thì thôi */
        let khoaNH = '';
        const hoiNhanHoan = () => {
          const q = !coPos() ? null : x ? { customer_id: x.khach.id } : moi ? { sdt: moi } : null, k = q ? JSON.stringify(q) : '', e = $('.don-nhan-hoan', dlg);
          if (k === khoaNH) return;
          khoaNH = k; ve(e, '');
          if (q) api.get('/api/pos/nhan_hoan', q).then(({ kq }) => { if (k === khoaNH && dlg.open && kq) ve(e, kq.canh_bao ? nhacHoan(kq, true) : html`<small class="mo">${chuNhanHoan(kq)} (theo ${kq.nguon})</small>`); }).catch(() => { });
        };
        const capNhatForm = () => {
          hoiNhanHoan();
          dienPhi(); hoiUD(tinh()); veUD();
          const d = tinh(), tenG = g => `${g.so_luong} ${tenDong(g, thuong(kho.get(g.ma).ten))}`, le = gio.filter(g => !g.cb),
            hang = [...[...cbs].map(([id, n]) => `${n} bộ ${cbKho.get(id).ten} (${gio.filter(g => g.cb === id).map(tenG).join(', ')})`), ...le.map(tenG)].join(', '), kh = x?.khach;
          gio.forEach((g, i) => { if (g.cb) return; const ban = kho.get(g.ma).gia; $(`[data-so="${i}"]`, dlg).textContent = g.so_luong; $(`[data-thanh="${i}"]`, dlg).textContent = fmt.tien(giaG(g) * g.so_luong) + (giaG(g) !== ban ? `, đang bán ${fmt.tien(ban)}/${DV}` : ''); });
          const slGio = gio.reduce((a, g) => a + g.so_luong, 0), oDaChon = $('.don-da-chon', dlg);
          hien(oDaChon, slGio); $('b', oDaChon).textContent = `${sd ? 'Trong đơn' : 'Đã chọn'} ${fmt.so(slGio)} ${DV}`; $('span', oDaChon).textContent = fmt.tien(d.con);
          if (!sd) App.banKem(dlg, gio, kho, them);
          const theoMa = {}; for (const g of gio) theoMa[g.ma] = (theoMa[g.ma] || 0) + g.so_luong;
          $$('[data-combo]', dlg).forEach((b, i) => b.setAttribute('aria-pressed', String(gio.length > 0 && !cbs.size && [...new Set([...Object.keys(theoMa), ...Object.keys(combo[i].dong)])].every(ma => (combo[i].dong[ma] || 0) === (theoMa[ma] || 0)))));
          veNhacGia(); if (App.dayBat()) veTon();
          $('[data-mien]', dlg).setAttribute('aria-pressed', String(d.ship === 0));
          f('receiver').placeholder = d.ten || 'Như tên khách'; f('phone').placeholder = moi || kh?.phone || 'Như số của khách';
          const khongHen = f('consent_channel').value === KHONG_HEN; f('consent_time').disabled = khongHen;
          ra('gap').textContent = [d.pay, `hẹn ${ngayGon(d.eta) || '?'}`].filter(Boolean).join(', ');
          ra('tong').textContent = fmt.tien(gio.length ? Math.max(0, d.tong) : 0);
          oLoi.hidden = true;
          const loi = timLoi(d, veGiam(d)), cacLoi = Object.values(loi).filter(Boolean);
          let truoc = true; /* bước trước chưa xong thì bước sau chưa đánh dấu xong */
          for (const [k, ds] of Object.entries(BUOC_LEN)) { const b = $(`[data-toi=${k}]`, dlg), con = ds.some(x => loi[x]); truoc &&= !con; b.classList.toggle('xong', truoc); b.classList.toggle('thieu', daBam && con); }
          for (const e of $$('[data-sai]', dlg)) { const t = daBam && loi[e.dataset.sai]; e.textContent = t || ''; e.hidden = !t; }
          for (const [k, t] of Object.entries(loi)) f(k)?.toggleAttribute('aria-invalid', !!(daBam && t));

          const goi = (moi ? f('xung_ho').value : kh?.xung_ho || 'Chị').toLowerCase(), Goi = goi[0].toUpperCase() + goi.slice(1);
          const [k, luc] = [f('consent_channel').value, f('consent_time').value.trim()], kenh = !khongHen && luc ? `${k}, ${luc[0].toLowerCase()}${luc.slice(1)}` : '';
          const tienChu = [`tiền hàng ${fmt.tien(cbs.size ? d.con : d.tam)}`, ...ud.ds.filter(u => !u.cb || u.ship).map(u => u.tien + u.ship ? `ưu đãi ${u.ten} giảm ${fmt.tien(u.tien + u.ship)}` : `ưu đãi ${u.ten} có quà tặng`), d.discount && `giảm ${fmt.tien(d.discount)}`, d.ship === '' ? 'phí giao [chưa nhập]' : d.ship ? `phí giao ${fmt.tien(d.ship)}` : 'miễn phí giao', `tổng thanh toán ${fmt.tien(d.tong)}`].filter(Boolean).join(', ');
          loiThoai = `Dạ, em đọc lại đơn để ${goi} kiểm tra giúp em ạ.\n`
            + `Người nhận là ${d.receiver || '[tên người nhận]'}, số điện thoại ${fmt.sdt(d.phone) || '[số điện thoại]'}.\n`
            + `Địa chỉ giao: ${d.address || '[địa chỉ]'}.\n`
            + `Đơn gồm ${hang || '[sản phẩm]'}${ud.tang.length || quaGiu().length ? `, tặng ${[...ud.tang, ...quaGiu()].map(q => `${q.so_luong} ${thuong(kho.get(q.ma)?.ten || q.ma)}`).join(', ')}` : ''}${gio.length ? `. Giá ${[...[...cbs.keys()].map(id => `${cbKho.get(id).ten} ${fmt.tien(cbKho.get(id).gia)}/bộ`), ...new Set(le.map(g => `${thuong(kho.get(g.ma).ten)} ${fmt.tien(giaG(g))}/${DV}`))].join(', ')}` : ''}.\n`
            + (gio.length ? `${tienChu[0].toUpperCase()}${tienChu.slice(1)}, ${goi} ${d.pay === 'COD' ? 'trả tiền khi nhận hàng (COD)' : 'chuyển khoản'} ạ.\n` : '')
            + `Dự kiến hàng tới ngày ${fmt.ngay(d.eta) || '[ngày giao]'}.\n`
            + (kenh ? `Sau khi ${goi} nhận hàng, em xin phép liên hệ qua ${kenh} để hướng dẫn dùng và hỏi thăm ${goi} nhé.\n` : `Sau khi nhận hàng, ${goi} có muốn em hướng dẫn và hỏi thăm qua Zalo hay gọi điện không, vào giờ nào thì tiện ạ?\n`)
            + `${Goi} xem thông tin như vậy đã đúng chưa ạ?`;
          /* Đã xác nhận rồi mà sửa đơn thì phải đọc lại với khách */
          if (oDoc.checked && daDoc !== loiThoai) { oDoc.checked = false; App.toast('Đơn vừa đổi, đọc lại với khách rồi đánh dấu lại'); }
          const sl = gio.reduce((a, g) => a + g.so_luong, 0);
          ra('nhan').textContent = sl ? `Tổng ${fmt.so(sl)} ${DV}${ud.tien + ud.ship ? `, đã bớt ${fmt.tien(ud.tien + ud.ship)}` : ''}` : 'Tổng tiền';
          if (sd) { const cu = sd.don.total; ra('nhan').textContent = Math.max(0, d.tong) === cu ? 'Tổng tiền, chưa đổi' : `Trước là ${fmt.tien(cu)}, nay`; $('.don-tong', dlg).classList.toggle('khac-cu', d.tong !== cu); }
          $('.don-xac-nhan', dlg).classList.toggle('thieu', daBam && !cacLoi.length && !oDoc.checked);
          return cacLoi;
        };
        oDoc.addEventListener('change', () => { daDoc = loiThoai; capNhatForm(); });
        on(dlg, 'click', '[data-loi-doc]', () => { const h = App.modal({ tieuDe: 'Đọc lại với khách', rong: 'nho', than: html`<p class="xuong don-loi">${loiThoai}</p><button type="button" class="nut be" data-chep>${icon('chep')}Chép lời đọc</button>` }); on(h, 'click', '[data-chep]', () => App.chep(loiThoai)); });

        /* Thiếu gì thì chỉ đúng chỗ thiếu. Chặn trước khi App.modal gửi đi */
        dlg.addEventListener('submit', e => {
          daBam = true;
          const loi = capNhatForm();
          if (!loi.length && (sd || oDoc.checked)) return;
          e.preventDefault(); e.stopPropagation();
          if (!loi.length) { App.toast('Đọc lại đơn với khách rồi đánh dấu ô xác nhận', 'loi'); oDoc.focus(); return; }
          App.toast(loi[0], 'loi');
          const s = $('.don-b1 [data-sai]:not([hidden])', dlg), giam = $('.don-giam:is(.vang,.do)', dlg);
          if (s && gap.contains(s)) gap.open = true;
          (s || giam || $('.nhac', dlg) || gap).scrollIntoView({ block: 'center' });
          if (!camUng()) $('.don-b1 [aria-invalid]', dlg)?.focus({ preventScroll: true });
        }, true);

        /* Giá, đơn đang giao và phiếu giảm có thể đổi khi form đang mở. Trả về câu báo nếu giá vừa đổi */
        const taiNguon = async () => {
          const cu = maChon();
          const cuCb = new Map([...cbs.keys()].map(id => [id, cbKho.get(id)])), [y, l] = await Promise.all([x ? layChoDon(x.khach.id) : App.taiMeta().then(() => null), 'combo_pos' in len ? api.get('/api/don/len', { chay: 1 }) : null]);
          if (y) x = y;
          if (l) { len.combo_pos = l.combo_pos || []; for (const h of HANG) h.goi = l.hang?.find(m => m.id === h.id)?.goi || h.goi; goi = hang?.goi.find(g => g.ten === goi?.ten) || hang?.goi[0]; veVC(); }
          st = App.meta.settings; napMa(); napCombo();
          const mat = [], doiCb = [];
          for (const [id, c] of cuCb) { const m = cbKho.get(id); if (!m || JSON.stringify(m.mon) !== JSON.stringify(c.mon)) { boCb(id); mat.push(c.ten); } else if (m.gia !== c.gia) doiCb.push(`${m.ten} ${fmt.tien(m.gia)}`); } coUD = true; khoaUD = ' ';
          const ngung = cu.filter(s => !kho.has(s.ma)).map(s => thuong(s.ten)), doi = cu.filter(s => kho.has(s.ma) && kho.get(s.ma).gia !== s.gia).map(s => `${thuong(s.ten)} ${fmt.tien(kho.get(s.ma).gia)}`);
          gio = gio.filter(g => kho.has(g.ma));
          veTat();
          if (mat.length) return ` Đã bỏ khỏi đơn vì combo hết hạn hoặc vừa đổi: ${mat.join(', ')}.`;
          doi.push(...doiCb);
          return ngung.length ? ` Đã bỏ khỏi đơn vì ngừng bán: ${ngung.join(', ')}.` : doi.length ? ` Giá mới: ${doi.join(', ')}. Đọc lại với khách rồi đánh dấu lại.` : '';
        };
        const veTat = () => { veHang(); $$('[data-combo] small', dlg).forEach((s, i) => { s.textContent = chuCombo(combo[i]); }); veKhach(); capNhatForm(); };
        const xemPhieu = async () => {
          const truoc = x.phieu?.status;
          x.phieu = await layPhieu(x.khach.id);
          if (truoc === 'cho' && ['duyet', 'tu_choi'].includes(x.phieu?.status)) App.toast(x.phieu.status === 'duyet' ? `Quản lý đồng ý giảm ${fmt.tien(x.phieu.discount)}` : 'Quản lý không đồng ý mức giảm', x.phieu.status === 'duyet' ? 'ok' : 'loi');
          capNhatForm();
        };
        /* Đang chờ duyệt thì tự hỏi lại, sale khỏi phải canh */
        const nhip = setInterval(() => { if (x?.phieu?.status === 'cho' && !dangGui && !document.hidden) xemPhieu().catch(() => { }); }, 15000);
        dlg.addEventListener('close', () => clearInterval(nhip));

        for (const ev of ['input', 'change']) $('form', dlg).addEventListener(ev, e => { if (!e.target.matches('[data-tim-khach],[data-tim-ma],[data-bt],[data-gia],[data-da-doc]')) capNhatForm(); });
        on(dlg, 'click', '[data-mien]', () => { const lai = tinh().ship === 0; phiTay = !(lai && goi && phiTay); if (phiTay) f('ship').value = lai ? '' : '0'; capNhatForm(); });
        on(dlg, 'click', '[data-xem-gia]', b => App.lam(b, async () => { await taiNguon(); App.toast((SPS.length <= IT_MA ? SPS : maChon()).every(s => s.gia_duyet) ? 'Giá đã được duyệt' : 'Quản lý chưa duyệt giá'); }));
        on(dlg, 'click', '[data-xem-phieu]', b => App.lam(b, async () => { await xemPhieu(); if (x.phieu?.status === 'cho') App.toast('Quản lý chưa duyệt'); }));
        on(dlg, 'click', '[data-dung-phieu]', () => { f('discount').value = fmt.so(x.phieu.discount); capNhatForm(); });
        const luuKhachMoi = async () => {
          const dc = f('address').value, r = await api.post('/api/khach/luu', { name: f('ten_moi').value.trim(), phone: moi, xung_ho: f('xung_ho').value, owner_id: App.me.id });
          datKhach(await layChoDon(r.id)); f('address').value = dc; App.toast('Đã lưu khách mới');
        };
        /* Món đang hết: ghi khách chờ. Lượt chờ gắn với khách nên khách mới được lưu ngay lúc này */
        on(dlg, 'click', '[data-cho-hang]', b => App.lam(b, async () => {
          const g = gio[+b.dataset.choHang], so_luong = Math.min(100, +b.dataset.can || 1);
          if (!x && !moi) throw new Error('Chọn khách trước khi ghi chờ');
          if (moi) await luuKhachMoi();
          await App.choHang(x.khach, { ma: g.ma, mau_sac: g.mau_sac, size: g.size, so_luong }, () => App.toast('Đã ghi khách chờ hàng', 'ok', { lau: 8000, nut: [['Bỏ món này khỏi đơn', () => { const i = gio.indexOf(g); if (i >= 0) { gio.splice(i, 1); veHang(); capNhatForm(); } }]] }));
        }));
        const xin = () => App.lam($('[data-xin]', dlg), async () => {
          const discount = soTien(f('discount')), ly_do = oLyDo.value.trim();
          if (!x && !moi) throw new Error('Chọn khách trước khi xin duyệt');
          if (!ly_do) { oLyDo.focus(); throw new Error('Ghi lý do xin giảm giá'); }
          if (moi) { /* phiếu duyệt phải gắn với khách, nên khách mới được lưu ngay lúc này */
            await luuKhachMoi();
          }
          await api.post('/api/giam/xin', { customer_id: x.khach.id, discount, ly_do });
          x.phieu = { status: 'cho', discount, ly_do }; oLyDo.value = '';
          App.toast('Đã gửi quản lý duyệt'); capNhatForm();
        });
        on(dlg, 'click', '[data-xin]', xin);
        oLyDo.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); xin(); } });
        /* Chạm chọn hàng không phải nhập chữ nên App.modal không biết là đang làm dở */
        const thuDong = dlg.thuDong;
        let dangHoi = false;
        dlg.thuDong = async () => {
          if (sd ? chuSua() === suaDau : !gio.length) return sd ? dlg.dong() : thuDong();
          if (dangHoi) return;
          dangHoi = true;
          const bo = await App.hoi(sd ? 'Bỏ phần vừa sửa?' : 'Bỏ đơn đang nhập?', { nut: sd ? 'Bỏ, không lưu' : 'Bỏ đơn', huy: 'Nhập tiếp', nguy: true, giaiThich: 'Thông tin vừa nhập sẽ mất.' });
          dangHoi = false;
          if (bo) dlg.dong();
        };
        const duSua = () => {
          const { tam, con, ten, dong, ...d } = tinh();
          return { ...d, id: sd.id, dau: sd.dau, dong: dong.map(({ cb, j, gia0, ...g }) => g), combo: giuUD() ? [] : [...cbs].map(([id, so_luong]) => ({ id, so_luong })), giu_ud: giuUD(), giu_qua: !boQua, qua: quaBt, hang: hang && hang !== hangCu ? hang.id : '' };
        };
        const chuSua = () => JSON.stringify(duSua());
        let suaDau = '';
        const guiSua = async () => {
          dangGui = true;
          try { return await api.post('/api/don/sua_hang', duSua()); }
          catch (e) {
            if (e.ma === 409) {
              const moi = await api.get('/api/don/sua_xem', { id: sd.id }).catch(() => null);
              if (moi && moi.dau !== sd.dau) { /* có người hoặc nơi bán vừa đổi đơn này */
                if (await App.hoi('Đơn này vừa được đổi', { nut: 'Mở bản mới', huy: 'Xem lại phần đang sửa', giaiThich: 'Bản bạn đang sửa đã cũ nên chưa lưu được. Mở bản mới rồi sửa lại.' })) { dlg.dong(); suaHang(sd.d, xong); }
                oLoi.textContent = e.message; oLoi.hidden = false; throw e;
              }
            }
            const them = e.ma === 409 ? await taiNguon().catch(() => '') : '';
            oLoi.textContent = e.message + (them && '.' + them); oLoi.hidden = false;
            throw e;
          } finally { dangGui = false; }
        };
        /* Đưa đơn đang có vào form. Combo còn chạy đúng mức đó thì dựng lại thành bộ, không thì để món rời và giữ ưu đãi cũ */
        const napSua = () => {
          const con = sd.dong.map(({ ma, mau_sac, size, so_luong, gia }) => ({ ma, mau_sac: mau_sac || '', size: size || '', so_luong, gia, gia0: gia })), cb = sd.ud.filter(u => String(u.id).startsWith('pos-'));
          let duoc = cb.length > 0 && cb.length === sd.ud.length;
          const dungGia = con.filter(g => g.gia === kho.get(g.ma).gia);
          for (const u of cb) {
            const c = cbKho.get(String(u.id).slice(4)), n = u.so_luong || 1;
            duoc &&= !!c && c.bot * n === u.tien;
            for (let i = 0; duoc && i < n; i++) duoc = lapCombo(c, dungGia);
          }
          if (!duoc) { cbs.clear(); gio = []; dungGia.length = 0; }
          gio.push(...(duoc ? con : sd.dong.map(({ ma, mau_sac, size, so_luong, gia }) => ({ ma, mau_sac: mau_sac || '', size: size || '', so_luong, gia, gia0: gia }))).filter(g => g.so_luong > 0));
          for (const q of sd.qua) quaBt[q.ma] = { mau_sac: q.mau_sac || '', size: q.size || '' };
          cbDau = chuCbs(); if (cbDs.length && !cbs.size) tab = 'le';
          const v = sd.don;
          for (const k of ['receiver', 'phone', 'address', 'eta', 'note']) f(k).value = v[k] || '';
          f('discount').value = v.discount ? fmt.so(v.discount) : ''; f('ship').value = fmt.so(sd.phi); phiTay = true;
          for (const r of $$('[name=pay]', dlg)) { r.checked = r.value === v.pay; r.disabled = sd.khoa_tra && !r.checked; }
          gap.open = true; $('.don-cot-khach h3', dlg).textContent = 'Khách, nơi giao';
          veHang(); capNhatForm(); suaDau = chuSua();
        };
        dlg.gui = async () => {
          if (sd) return guiSua();
          const { tam, con, ten, ...d } = tinh(), k = f('consent_channel').value;
          d.dong = d.dong.map(({ cb, j, ...g }) => g);
          const du = { ...d, combo: [...cbs].map(([id, so_luong]) => ({ id, so_luong })), hang: hang?.id || '', dich_vu: goi?.ten || '', qua: quaBt, ma_gui: maGui, task_id, chat_id: dien?.chat_id, them_don: f('them_don')?.checked, checklist: MUC.map(() => oDoc.checked) };
          if (moi) du.khach_moi = { name: ten, phone: moi, xung_ho: f('xung_ho').value }; else du.customer_id = x.khach.id;
          if (k !== KHONG_HEN) Object.assign(du, { consent: 'Đồng ý', consent_channel: k, consent_time: f('consent_time').value.trim() });
          dangGui = true;
          try { return await api.post('/api/don/tao', du); }
          catch (e) {
            const them = e.ma ? await taiNguon().catch(() => '') : '';
            oLoi.textContent = e.message + (them && '.' + them); oLoi.hidden = false;
            throw e;
          } finally { dangGui = false; }
        };
        $$('[data-combo] small', dlg).forEach((s, i) => { s.textContent = chuCombo(combo[i]); });
        veVC(); veHang();
        if (x) datKhach(x); else veDsKhach(len, '');
        const napDien = async () => {
          gio = dien.dong.filter(g => kho.has(g.ma)).map(g => ({ ma: g.ma, so_luong: g.so_luong, mau_sac: '', size: '', ...Object.fromEntries(BT.map(k => { const ds = kho.get(g.ma)[k]; return [k, ds.length === 1 ? ds[0] : ds.includes(g[k]) ? g[k] : '']; })) }));
          if (gio.length) tab = 'le';
          veHang(); if (x) return capNhatForm();
          dcDan = dien.dia_chi || '';
          if (dien.sdt) {
            const r = await api.get('/api/don/len', { q: dien.sdt }).catch(() => null), cu = r?.ds.find(c => c.phone === dien.sdt);
            if (!dlg.open || x || themMoi) return;
            if (cu) return void await chonK(cu.id);
          }
          oTimK.value = dien.sdt || ''; batMoi();
          f('ten_moi').value = dien.ten || ''; f('address').value = dcDan;
          if (dien.xung_ho && [...f('xung_ho').options].some(i => i.value === dien.xung_ho)) f('xung_ho').value = dien.xung_ho;
          capNhatForm();
        };
        if (sd) napSua();
        else if (dien) napDien().catch(e => App.toast(e.message, 'loi'));
        else if (!camUng()) (x ? oTim || $('[data-combo]', dlg) || $('[data-them-ma]', dlg) : oTimK)?.focus({ preventScroll: true });
      },
      luu: async (_, dlg) => {
        const r = await dlg.gui();
        if (sd) App.toast(!r.doi ? 'Đơn không có gì thay đổi' : `Đã sửa đơn #${r.id}${sangPos ? `, đang sang ${App.meta.don_ngoai.ten}` : ''}`);
        else App.toast(`Đã tạo đơn #${r.id}${App.dayBat() ? `, đang sang ${App.meta.don_ngoai.ten}` : ''}`);
        khiDong(dlg, xong);
      },
    });
  }
})();
