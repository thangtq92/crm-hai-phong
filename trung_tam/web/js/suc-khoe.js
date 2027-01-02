'use strict';
/* Tên dễ hiểu cho từng chức năng, theo phần đầu của đường dẫn. Chức năng mới chưa có tên thì hiện đường dẫn */
const SK_TEN = { ngay_dau: 'Năm việc ngày đầu', tuan_dau: 'Kết quả tuần đầu', ghim: 'Menu ghim', nhan_dien: 'Bộ nhận diện', 'cau-truc': 'Cấu trúc mã', 'on-dinh': 'Báo cáo ổn định', cau_chot: 'Câu hay đi cùng đơn chốt', khen: 'Lời khen', lai: 'Lãi thật', 'nguoi-moi': 'Đón người mới', tu_lam: 'CRM làm thay', ban_giao: 'Bàn giao ca', 'cho-hang': 'Khách chờ hàng', 'cho-khach': 'Khách chờ trả lời', 'phong-claude': 'Phòng Claude', 'phong-lap-trinh': 'Phòng Công nghệ', 'phong-marketing': 'Marketing, Media, Quảng cáo', 'noi-chuyen': 'Nói chuyện riêng', 'hoi-tham': 'Hỏi thăm hằng tháng', 'so-yeu-cau': 'Sổ yêu cầu', 'lo-trinh': 'Lộ trình phần mềm', 'len-ban': 'Duyệt bản mới', chat: 'Tin nhắn khách', don: 'Đơn hàng', khach: 'Khách hàng', viec: 'Việc cần làm', dashboard: 'Dashboard', bao_cao: 'Báo cáo', cham_lai_khach_hang: 'Chăm lại khách hàng', cham_lai: 'Hiệu quả chăm lại', ban_do: 'Bản đồ giao hàng', 'ban-do': 'Bản đồ giao hàng', 'van-phong': 'Văn phòng', van_phong: 'Văn phòng', khai_thac: 'Khai thác khách', ads: 'Quảng cáo', camp: 'Chiến dịch', mkt: 'Marketing', media: 'Phòng Media', san_pham: 'Sản phẩm', pos: 'POS Cake', hoan: 'Hoàn hàng', su_co: 'Sự cố', uu_dai: 'Ưu đãi', chia_khach: 'Chia khách', nhan_vien: 'Nhân viên', cai_dat: 'Cài đặt', nhat_ky: 'Nhật ký', nhap: 'Nhập dữ liệu', nhap_sheet: 'Nạp Google Sheet', xuat: 'Xuất tệp', anh: 'Ảnh', sao_luu: 'Sao lưu', ns: 'Nhân sự', 'nhan-su': 'Tài khoản', 'du-an': 'Dự án', 'tong-quan': 'Tổng quan', 'nhat-ky': 'Nhật ký', 'so-loi': 'Sổ lỗi', 'khoa-ket-noi': 'Kết nối và khóa', 'cau-hinh': 'Thông số phần mềm', 'suc-khoe': 'Sức khỏe hệ thống', vao: 'Đăng nhập', me: 'Mở dự án', toi: 'Mở trang chính', 'cua-toi': 'Danh sách dự án của tôi',
  'doi-ai': 'Báo cáo đội AI', bang: 'Bảng khách', 'roi-di': 'Tải trọn dữ liệu', 'bo-nao': 'Bản đồ bộ não', cai: 'Cài đặt lần đầu', 'cai-dat-ht': 'Cài đặt hệ thống', 'cham-ngon': 'Câu của ngày', 'cua-vao': 'Chặn truy cập lạ', diem: 'Chấm điểm nhân viên', 'doi-mk': 'Đổi mật khẩu', 'doi-tac': 'Cổng đối tác', dung: 'Đếm lượt dùng', dv: 'Dự án dịch vụ', giam: 'Duyệt giảm giá', golive: 'Lịch sử Golive', 'dieu-hanh': 'Điều hành', 'gui-tb': 'Gửi thông báo', 'hieu-nang': 'Hiệu năng', 'khach-thue': 'Khách thuê', 'gioi-thieu': 'Đối tác giới thiệu', 'khach-web': 'Khách từ landing', 'kiem-so': 'Số liệu', kiem_so: 'Kiểm tra dữ liệu', mau: 'Dữ liệu mẫu', 'muc-tieu': 'Mục tiêu', 'bao-sang': 'Báo cáo sáng', nap_ads: 'Nạp số quảng cáo', nap_khach: 'Nạp khách', nap_vd: 'Nạp vận đơn', nguon_so: 'Nguồn số', nhip: 'Hỏi việc mới', phien: 'Phiên đăng nhập', quy_trinh: 'Quy trình chăm lại', ra: 'Đăng xuất', 'sao-luu': 'Sao lưu', sau_mua: 'Chăm sau mua', 'su-co': 'Báo sự cố', tb: 'Thông báo', tc: 'Chat nội bộ', thu: 'Hộp thư gửi', 'tin-tuc': 'Tin tức ngoài giờ', 'toan-canh': 'Tổng quan 360', 'trang-toi': 'Trang của tôi', 'tro-ly': 'Trợ lý Văn phòng', tuy_chon: 'Tùy chọn hiển thị', vai_tro: 'Phân quyền', 'vinh-danh': 'Bảng vinh danh' };
/* Lệnh gọi sang nơi khác: ghi rõ đang chờ ai, để không nhầm là CRM chậm */
const SK_RIENG = { '/api/chat/gui': 'Gửi tin cho khách (chờ Pancake)', '/api/chat/len_anh': 'Đưa ảnh lên Pancake (chờ Pancake)', '/api/chat/the': 'Gắn thẻ hội thoại (chờ Pancake)', '/api/chat/doc': 'Đánh dấu đã đọc (chờ Pancake)', '/api/chat/tai': 'Tải tin mới (chờ Pancake)', '/api/chat/ghi_chu': 'Ghi chú hội thoại (chờ Pancake)', '/api/chat/cai/tai_khoan': 'Nối tài khoản Pancake (chờ Pancake)', '/api/chat/doc_ai': 'AI đọc hội thoại (chờ Claude)', '/api/suc-khoe/kiem': 'Kiểm lại toàn bộ dữ liệu' };
const skTen = d => { const [m, p] = d.split(/ (.*)/); if (SK_RIENG[p]) return SK_RIENG[p]; const t = SK_TEN[(p.match(/^\/api\/([^/]+)/) || [])[1]]; return (t || (p === '/' ? 'Trang khung' : p)) + (m === 'POST' ? ', lưu' : ''); };
/* Sa bàn điều hành chỉ tải khi mở màn này. Tải hỏng thì phần còn lại của màn vẫn dùng được */
let _skSaBan = null;
const skTaiSaBan = () => _skSaBan ||= Promise.all([(() => { const k = innerWidth < 700 ? 'doc' : 'ngang'; new Image().src = `/tt/img/phong-${k}-tot.webp`; return taiJs(`/tt/js/pm-${k}.js`); })(), /* ảnh phòng máy tải cùng lúc với mã, khỏi chờ nhau */ new Promise((ok, hong) => { const e = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: '/tt/css/sa-ban.css', onload: ok, onerror: () => { e.remove(); hong(new Error(loiMang())); } }); document.head.append(e); }), ...['sa-ban', 'sa-ban-ve', 'sa-ban-so', 'sa-ban-ai', 'ket-noi-api'].map(t => taiJs(`/tt/js/${t}.js`)), taiJs('/tt/js/canh-nho.js').then(() => taiJs('/tt/js/sa-ban-canh.js'))]).then(() => { SaBan.som(); return true; }, () => { _skSaBan = null; return false; });
/* Máy tính: hai nút Làm mới cache, Tăng tốc nằm ở thanh trên cùng, chỉ hiện ở màn này (suc-khoe.css). Bấm thì chạy việc của màn đang mở */
const skNutTren = (el, cache, tt) => {
  el._nut = { cache, tt }; const t = $('.tren .nut-tai-lai'); if (!t || $('.tren .sk-tren')) return;
  const o = document.createElement('div'); o.className = 'sk-tren'; t.before(o);
  ve(o, html`<button type="button" class="nut" data-tang-toc title="Tăng tốc">${icon('dong_ho')}<span>Tăng tốc</span></button><button type="button" class="nut" data-cache title="Làm mới cache">${icon('lap')}<span>Làm mới cache</span></button>`);
  const goi = k => b => $('#trang > .trang-suc-khoe')?._nut?.[k](b); on(o, 'click', '[data-cache]', goi('cache')); on(o, 'click', '[data-tang-toc]', goi('tt'));
};
/* Sức khỏe hệ thống: câu kết luận kèm việc cần làm, hình phòng máy, bốn số chính, rồi năm nhóm số đo và phần kỹ thuật gập sẵn (khung ở suc-khoe-viec.js) */
/* Dải tab trên cùng: Số đo (mọi thẻ đang có) và Tri thức hỏi AI (tri-thuc.js, chỉ tải khi mở). Chỉ người xem được Sổ yêu cầu mới thấy, máy chủ kiểm lại */
const skTab = (el, dang) => {
  if (!App.duocVao('so-yeu-cau') || $('.sk-tab', el)) return; const t = document.createElement('div'); t.className = 'sk-tab'; $('.dau', el).after(t);
  ve(t, html`<nav class="tab gach" aria-label="Phần của Sức khỏe hệ thống">${[['', 'Số đo'], ['tri-thuc', 'Tri thức hỏi AI']].map(([k, ten]) => html`<button type="button" data-sk-tab="${k}" aria-pressed="${String(k === dang)}">${ten}</button>`)}</nav>`);
  on(t, 'click', '[data-sk-tab]', b => App.diToi('suc-khoe', b.dataset.skTab ? { the: b.dataset.skTab } : {}));
};
App.page('suc-khoe', {
  ten: 'Sức khỏe hệ thống', icon: 'may',
  async render(el, q) {
    if (q.the === 'tri-thuc') { await taiJs('/tt/js/tri-thuc.js'); await veTriThuc(el, q); return skTab(el, 'tri-thuc'); }
    if (q.the === 'golive') { await veGolive(el, q); return skTab(el, ''); } if (q.the === 'ma') { const { the, ...con } = q; return location.replace('#cau-truc' + (Object.keys(con).length ? '?' + new URLSearchParams(con) : '')); } /* Cấu trúc mã đã sang Phòng Công nghệ, đường dẫn cũ vẫn mở đúng */ if (q.the === 'on-dinh') { await veOnDinh(el, q); return skTab(el, ''); }
    const ky_ = ['7', '30'].includes(q.ky) ? q.ky : '1', [d, coSaBan] = await Promise.all([api.get('/tt/api/suc-khoe', { ky: ky_ }), skTaiSaBan()]);
    const di = them => App.diToi('suc-khoe', Object.fromEntries(Object.entries({ ...q, trang: '', ...them }).filter(([, v]) => v)));
    const MUC = SK_MUC, bac = SK_BAC;
    const ms = n => n == null ? '–' : `${(n / 1000).toFixed(n >= 1000 ? 1 : 2).replace('.', ',')} giây`;
    const cua = k => d.kiem.filter(x => x.nhom === k), nang = ds => ds.reduce((a, x) => bac[x.muc] < bac[a] ? x.muc : a, 'tot');
    const nhan = d.moc.map(m => d.gio ? m.slice(11, 13) + 'h' : m.slice(8, 10) + '/' + m.slice(5, 7));
    const bangCham = ds => html`<table><thead><tr><th>Chỗ mở</th><th>Dự án</th><th class="so">Số lượt</th><th class="so">Thường mất</th><th class="so">Lúc chậm</th><th class="so">Lâu nhất</th></tr></thead><tbody>${ds.map(r => html`<tr><td class="dau-the sk-duong">${skTen(r.duong)}${skTen(r.duong) === r.duong ? '' : html`<small class="mo sl-nho">${r.duong}</small>`}${r.hong ? html`<small class="qua-han">${fmt.so(r.hong)} lượt hỏng</small>` : ''}</td><td data-nhan="Dự án">${r.ten}</td>
      <td class="so" data-nhan="Số lượt">${fmt.so(r.lan)}</td><td class="so" data-nhan="Thường mất">${ms(r.p50)}</td><td class="so ${r.p95 > d.cham ? 'sk-cham' : ''}" data-nhan="Lúc chậm">${ms(r.p95)}</td><td class="so" data-nhan="Lâu nhất">${ms(r.lau)}</td></tr>`)}</tbody></table>`;
    const may = d.may, thanh = (ten, n, phu) => n == null ? '' : html`<div class="sk-may ${n > 90 ? 'nguy' : n > 75 ? 'canh' : 'tot'}" data-tuc="${ten}"><p><b>${ten}</b><span class="so">${fmt.so(Math.round(n))}%</span></p><i><u style="width:${Math.min(100, n)}%"></u></i><small>${phu}</small></div>`;
    const gb = n => fmt.so(Math.round(n / 102.4) / 10) + ' GB';
    /* Bộ nhớ đệm: ba số chính rồi bảng từng nơi */
    const veCache = ds => {
      const t = ds.reduce((o, r) => { for (const k of Object.keys(o)) o[k] += r[k] || 0; return o; }, { trung: 0, tinh: 0, muc: 0, ham_trung: 0, ham_tinh: 0, ham_muc: 0, tep_dau: 0, tep_sau: 0, tep_goc: 0 });
      const tl = r => { const a = r.trung + r.ham_trung, b = a + r.tinh + r.ham_tinh; return b ? Math.floor(a / b * 100) + '%' : '–'; }, kb = n => fmt.so(Math.round(n / 1024)) + ' KB', giam = r => r.tep_goc ? Math.round(100 - (r.tep_dau + r.tep_sau) / r.tep_goc * 100) + '%' : '–', nang_ = Math.max(...ds.map(r => r.tep_dau));
      return html`<section class="khoi sk-cache"><div class="khoi-dau"><div><h2>Bộ nhớ đệm (cache)</h2><small class="mo">Tính từ lần khởi động gần nhất</small></div><button type="button" class="nut" data-cache>${icon('lap')}Làm mới cache</button><button type="button" class="nut chinh" data-tang-toc>${icon('dong_ho')}Tăng tốc</button></div>
        <div class="sk-tt" data-kq-tt aria-live="polite"><p class="mo">Tăng tốc làm bốn việc: tính sẵn màn hay mở, trả RAM thừa, nén bản sao lưu, gộp nhật ký ghi. Xong sẽ hiện số trước và sau. Không xóa dữ liệu, không ai bị ngắt.</p></div>
        <div class="sk-ba"><div><b class="so">${tl(t)}</b><span>Lấy ngay từ cache</span><small>${fmt.so(t.trung + t.ham_trung)} lượt khỏi tính lại</small></div><div><b class="so">${fmt.so(t.muc + t.ham_muc)}</b><span>Kết quả đang nhớ</span><small>Tự bỏ khi dữ liệu đổi</small></div><div><b class="so">${kb(nang_)}</b><span>Nặng nhất khi mở lần đầu</span><small>Lần sau dùng bản đã lưu trên máy</small></div><div><b class="so">${giam(t)}</b><span>Tệp nhẹ đi nhờ nén</span><small>${kb(t.tep_goc)} còn ${kb(t.tep_dau + t.tep_sau)}</small></div></div>
        <div class="bang the"><table><thead><tr><th>Nơi</th><th class="so">Lấy từ cache</th><th class="so">Đang nhớ</th><th class="so">Tải lần đầu</th><th class="so">Tải khi mở màn</th><th class="so">Giảm nhờ nén</th></tr></thead><tbody>${ds.map(r => html`<tr><td class="dau-the">${r.ten}</td><td class="so" data-nhan="Lấy từ cache">${tl(r)}</td><td class="so" data-nhan="Đang nhớ">${fmt.so(r.muc + r.ham_muc)}</td><td class="so" data-nhan="Tải lần đầu">${kb(r.tep_dau)}</td><td class="so" data-nhan="Tải khi mở màn">${r.tep_sau ? kb(r.tep_sau) : '–'}</td><td class="so" data-nhan="Giảm nhờ nén">${giam(r)}</td></tr>`)}</tbody></table></div></section>`;
    };
    /* Chất lượng mã: mỗi phép một dòng, bấm mở mới thấy các chỗ */
    const veMa = m => html`<section class="khoi sk-ma"><div class="khoi-dau"><h2>Chất lượng mã</h2><small class="mo">${m.ds.length ? `Đọc ${fmt.so(m.tep)} tệp, ${fmt.so(m.dong)} dòng` : ''}</small></div>${m.ds.length ? m.ds.map(p => html`<details><summary><span class="nhan ${p.muc}">${MUC[p.muc][0]}</span><b>${p.ten}</b><span class="so">${p.so ? fmt.so(p.so) + ' chỗ' : ''}</span></summary>
        <p>${p.ct}.${p.lam ? ' ' + p.lam : ''}</p>${p.cho.length ? html`<ul>${p.cho.map(c => html`<li>${c}</li>`)}</ul>` : ''}${p.so > p.cho.length ? html`<small class="mo">Còn ${fmt.so(p.so - p.cho.length)} chỗ nữa</small>` : ''}</details>`) : trong('Chưa đọc mã lần nào', 'Tự đọc sau khi mở máy vài phút. Bấm Kiểm lại để đọc sớm hơn.')}</section>`;
    const gs = d.gs, byte = n => n >= 2 ** 30 ? (n / 2 ** 30).toFixed(1).replace('.', ',') + ' GB' : n >= 2 ** 20 ? fmt.so(Math.round(n / 2 ** 20)) + ' MB' : fmt.so(Math.ceil(n / 1024)) + ' KB';
    const luc = s => `${s.slice(11, 16)} ${fmt.ngayNgan(s.slice(0, 10))}`, dai = p => p < 1 ? 'dưới 1 phút' : p < 60 ? `${p} phút` : p < 1440 ? `${Math.floor(p / 60)} giờ${p % 60 ? ` ${p % 60} phút` : ''}` : `${Math.floor(p / 1440)} ngày${Math.floor(p % 1440 / 60) ? ` ${Math.floor(p % 1440 / 60)} giờ` : ''}`;
    const phut = (a, b) => Math.max(0, Math.round((new Date(b) - new Date(a)) / 60000)), dangMo = gs.cb.filter(x => !x.dong), daXong = gs.cb.filter(x => x.dong), xemCb = q.cb === 'xong' ? 'xong' : 'mo';
    const viec = skGopViec(d.kiem, dangMo), ket = skKetLuan(viec, d.kiem);
    /* Bốn số để nhìn là biết: web có đứng không, ai vào, gửi đi bao nhiêu, bản sao mới nhất */
    const cong = i => gs.luu.reduce((a, r) => a + r[i], 0), KY = { 1: '24 giờ qua', 7: '7 ngày qua', 30: '30 ngày qua' }[ky_], ch = gs.chay;
    const so4 = html`<section class="khoi sk-so"><div class="sk-ba"><div><b class="so">${ch ? String(ch.pt).replace('.', ',') + '%' : '–'}</b><span>Thời gian web chạy</span><small>${ch ? `Đo từ ${fmt.ngayNgan(ch.tu.slice(0, 10))}. ${ch.lan ? `Dừng ${ch.lan} lần, cộng ${dai(ch.phut)}` : 'Chưa dừng lần nào'}` : 'Bắt đầu đo sau ít phút'}</small></div>
      <button type="button" data-so="tot"><b class="so">${fmt.so(cong(0) + cong(1))}</b><span>Lượt trả lời tốt${icon('phai')}</span><small>${KY}, ${fmt.so(cong(3))} lượt hỏng</small></button><button type="button" data-so="tu_choi"><b class="so">${fmt.so(cong(2))}</b><span>Lượt bị từ chối${icon('phai')}</span><small>Chưa đăng nhập, sai quyền, dò đường dẫn</small></button><button type="button" data-so="gui"><b class="so">${byte(cong(4))}</b><span>Dữ liệu đã gửi đi${icon('phai')}</span><small>${KY}</small></button></div></section>`;
    const bangCb = ds => html`<table><thead><tr><th>Cảnh báo</th><th>Mức</th><th>Bắt đầu</th><th>Kéo dài</th><th>Người lo</th>${d.chu ? html`<th></th>` : ''}</tr></thead><tbody>${ds.map(r => html`<tr><td class="dau-the">${r.tieu}${r.ct ? html`<small class="mo sl-nho">${r.ct}</small>` : ''}${r.ghi ? html`<small class="sl-nho">Ghi chú: ${r.ghi}</small>` : ''}</td><td data-nhan="Mức"><span class="tt ${r.muc === 'nguy' ? 'xau' : 'chu-y'}">${MUC[r.muc][0]}</span></td><td data-nhan="Bắt đầu">${luc(r.mo)}</td><td data-nhan="Kéo dài">${dai(phut(r.mo, r.dong || d.luc))}</td><td data-nhan="Người lo">${r.nhan || (r.dong ? 'Tự hết' : 'Chưa có')}</td>${d.chu ? html`<td>${r.dong ? '' : html`<button type="button" class="nut be" data-nhan-cb="${r.id}">${r.nhan ? 'Sửa ghi chú' : 'Tôi lo việc này'}</button>`}</td>` : ''}</tr>`)}</tbody></table>`;
    const veNang = () => {
      const n = gs.nang; if (!n || !n.noi) return '';
      const LOAI = [['db', 'Dữ liệu', BD.MAU[0]], ['media', 'Ảnh, tệp', BD.MAU[2]], ['sao', 'Bản sao lưu', BD.MAU[4]], ['log', 'Nhật ký máy', BD.XAM]], tong = r => LOAI.reduce((a, [k]) => a + r[k], 0), lon = Math.max(1, ...n.noi.map(tong)), t = n.noi.reduce((a, r) => a + tong(r), 0), sao = n.noi.filter(r => r.ban_sao), to = Math.max(1, ...n.bang.map(r => r.byte));
      return html`<div class="sk-hai"><section class="khoi" data-sk-noi="nang"><div class="khoi-dau"><h2>Chỗ đã dùng</h2><small class="mo">${byte(t + n.ma)}, đo lúc ${luc(n.luc)}</small></div>${BD.chuGiai(LOAI.map(([, ten, mau]) => ({ ten, mau })))}
          <ul class="sk-nang">${[...n.noi].sort((a, b) => tong(b) - tong(a)).map(r => html`<li><p><b>${d.ten[r.ma] || r.ma}</b><span class="so">${byte(tong(r))}</span></p><i style="width:${Math.max(2, tong(r) / lon * 100)}%">${LOAI.filter(([k]) => r[k]).map(([k, ten, mau]) => html`<u style="flex:${r[k]};background:${mau}" title="${ten} ${byte(r[k])}"></u>`)}</i><small>${LOAI.filter(([k]) => r[k]).map(([k, ten]) => `${ten} ${byte(r[k])}`).join(', ')}</small></li>`)}</ul>
          ${sao.length ? html`<h3>Bản sao lưu mới nhất</h3><div class="bang the"><table><thead><tr><th>Nơi</th><th>Lúc</th><th class="so">Nặng</th><th class="so">Đang giữ</th><th>Mã kiểm</th></tr></thead><tbody>${sao.map(r => html`<tr><td class="dau-the">${d.ten[r.ma] || r.ma}</td><td data-nhan="Lúc">${luc(r.ban_sao.luc)}</td><td class="so" data-nhan="Nặng">${byte(r.ban_sao.byte)}</td><td class="so" data-nhan="Đang giữ">${r.ban_sao.so} bản</td><td data-nhan="Mã kiểm"><code title="${r.ban_sao.sha}">${r.ban_sao.sha.slice(0, 12)}</code></td></tr>`)}</tbody></table></div>` : ''}</section>
        <section class="khoi"><h2>Bảng dữ liệu nặng nhất</h2>${n.bang.length ? html`<ul class="sk-nang">${n.bang.map(r => html`<li><p><b>${r.bang}</b><span class="so">${byte(r.byte)}</span></p><i style="width:${Math.max(2, r.byte / to * 100)}%"><u style="flex:1;background:${BD.MAU[0]}"></u></i><small>${d.ten[r.ma] || r.ma}</small></li>`)}</ul>` : trong('Máy này chưa đo được', 'Trên máy chủ chính sẽ có số.')}</section></div>`;
    };
    const muc_ = k => html`<div class="sk-kiem"><h3>Đã kiểm ${cua(k).length} mục</h3><ul>${cua(k).map(x => html`<li><span class="nhan ${x.muc}">${MUC[x.muc][0]}</span><b>${x.ten}</b><span class="mo">${x.ct}</span></li>`)}</ul></div>`;
    const them = (ten, ds) => html`<details class="sk-them"><summary>${ten}</summary><ul>${ds}</ul></details>`, nhanTot = (ok, a, b) => html`<span class="nhan ${ok ? 'tot' : 'nguy'}">${ok ? a : b}</span>`;
    /* Dòng số chính cạnh tên nhóm: đọc được mà không phải mở */
    const p95 = Math.max(0, ...d.theo_ma.filter(r => r.lan >= 20).map(r => r.p95)), sao = cua('du_lieu').filter(x => x.ten.startsWith('Sao lưu ')).sort((a, b) => bac[a.muc] - bac[b.muc])[0], soMay = (a, b, c) => ['CPU', 'RAM', 'Ổ đĩa'].map((t, i) => [t, [a, b, c][i]]).filter(x => x[1] != null).map(([t, n]) => `${t} ${Math.round(n)}%`).join(', ');
    const DONG = { toc_do: d.tong.lan ? `${p95 ? `Lúc chậm chờ ${ms(p95)}, ` : ''}${fmt.so(d.tong.lan)} lượt, ${d.tong.hong ? fmt.so(d.tong.hong) + ' lượt hỏng' : 'không lượt nào hỏng'}${d.tong.hong_tep ? `, thêm ${fmt.so(d.tong.hong_tep)} lượt tải tệp giao diện hỏng` : ''}` : 'Chưa có số đo', bao_mat: `${fmt.so(cong(2))} lượt bị từ chối, ${KY}`, du_lieu: sao ? `${sao.ten}: ${sao.ct.charAt(0).toLowerCase() + sao.ct.slice(1)}` : 'Chưa kiểm bản sao lưu', may_chu: may ? soMay(may.cpu, may.ram, may.dia) : 'Chưa có số đo', van_hanh: cua('van_hanh').find(x => x.ten === 'Dự án đang chạy')?.ct || '' };
    const THAN = {
      toc_do: () => html`<section class="khoi"><div class="khoi-dau"><h2>Thời gian chờ mở màn</h2></div>${d.tong.lan ? html`<div data-cg></div><div data-toc></div>` : trong('Chưa có số đo', 'CRM bắt đầu đo từ khi có bản này.')}</section>
        <div data-hieu-nang></div>${d.chu ? html`<div data-so-that></div>` : ''}<section class="khoi sk-vao"><div class="khoi-dau"><h2>Lượt truy cập</h2><small class="mo">Tính cả ảnh và tệp giao diện</small></div>${cong(0) + cong(2) + cong(3) ? html`<div data-cgl></div><div data-luu></div>` : trong('Chưa có số đo', 'Bắt đầu đếm từ khi có bản này.')}</section>
        ${d.chu ? html`<section class="khoi"><h2>Chỗ chậm nhất</h2><div class="bang the" data-bang></div></section>` : ''}`,
      bao_mat: () => html`${d.chu ? html`<section class="khoi sk-bm" data-bao-mat></section>` : ''}`,
      du_lieu: veNang,
      may_chu: () => html`<section class="khoi" data-sk-noi="may"><div class="khoi-dau"><h2>Máy chủ đang dùng</h2><small class="mo">${coSaBan ? 'Số ngay lúc này' : 'Số một phút trước'}</small></div>${may ? html`<div class="sk-ds-may">${thanh('CPU', may.cpu, `${may.them.nhan} nhân`)}${thanh('RAM', may.ram, `Tổng ${gb(may.them.ram_tong)}`)}${thanh('Ổ đĩa', may.dia, `Còn ${fmt.so(may.them.dia_con)} GB`)}</div>
          <div data-cgm></div><div data-may></div>` : trong('Chưa có số đo', 'Chờ khoảng 5 phút.')}</section>${d.chu ? html`<div data-o-dau></div>` : ''}`,
      van_hanh: () => html`<section class="khoi kn" data-sk-noi="api" hidden></section>`,
    }, CUOI = {
      bao_mat: () => html`${d.thu ? them(`Các cách tấn công đã thử, ${fmt.ngay(d.thu.ngay)}`, d.thu.ds.map(x => html`<li>${nhanTot(x.ok, 'Chặn được', 'Lọt')}<span>${x.ten}</span></li>`)) : ''}${gs.tieu_de.length ? them('Lớp bảo vệ trên trình duyệt', gs.tieu_de.map(x => html`<li>${nhanTot(x.co, 'Đang bật', 'Thiếu')}<b>${x.ten}</b><span class="mo">${x.y}</span></li>`)) : ''}`,
      van_hanh: () => ch && ch.ds.length ? them('Các lần web dừng', ch.ds.map(x => html`<li><b>${luc(x.tu)}</b><span>${dai(phut(x.tu, x.den))}</span><span class="mo">${x.vi}</span></li>`)) : '',
    };
    const oNhom = ([k, ten, ic]) => { const ds = cua(k), xau = viec.filter(x => x.nhom === k), n = xau.length; return skNhom({ k, ten, icon: ic, muc: ds.length || n ? nang(xau) : '', so: DONG[k], nhan: n ? `${n} việc cần xem` : ds.length ? 'Tốt' : 'Chưa đủ số' }, html`${THAN[k]()}${ds.length ? muc_(k) : ''}${CUOI[k]?.() || ''}`); };
    ve(el, html`<p class="sk-mat" role="alert" hidden></p><div class="dau"><div><h1>Sức khỏe hệ thống</h1><p class="mo"><span data-tuoi>Vừa cập nhật</span>${d.ban ? `, bản ${d.ban}` : ''}. ${d.kiem_luc ? `Kiểm dữ liệu xong lúc ${luc(d.kiem_luc)}` : 'Chưa kiểm dữ liệu lần nào'}${d.kiem_dang ? ', đang kiểm lại' : ''}</p></div>
        <div class="sk-nut"><button type="button" class="nut-icon" data-moi aria-label="Tải số mới" title="Tải số mới">${icon('lap')}</button><button type="button" class="nut-icon" data-xuat aria-label="Xuất số liệu" title="Xuất số liệu">${icon('tai')}</button>${d.chu ? html`<button type="button" class="nut" data-kiem>Kiểm lại</button>` : ''}</div></div>${d.kiem_hong ? html`<p class="sk-mat" role="alert">Lượt kiểm lại lúc ${luc(d.kiem_hong)} bị hỏng, chưa có số mới. Bấm Kiểm lại để thử lần nữa.</p>` : ''}${d.chu ? skThe('') : ''}
      ${skViec({ viec, ket, xong: daXong, xemXong: xemCb === 'xong', chu: d.chu, luc: d.luc, khi: luc, dai, phut })}
      ${skNhom({ k: 'phong', ten: 'Hình phòng máy', icon: 'may', so: 'Đường đi của từng lượt dùng, ngay lúc này', mo: !dienThoai() }, html`<div data-sa-ban>${coSaBan ? '' : html`<p class="mo">Chưa tải được hình. Bấm Tải số mới để thử lại.</p>`}</div>`)}
      <div class="sk-muc"><h2>Số đo</h2><div class="tab sk-ky" role="group" aria-label="Khoảng thời gian">${[['1', '24 giờ'], ['7', '7 ngày'], ['30', '30 ngày']].map(([k, t]) => html`<button type="button" data-ky="${k}" aria-pressed="${k === ky_}">${t}</button>`)}</div></div>
      ${so4}
      <div class="sk-ds-g">${SK_NHOM.map(oNhom)}${d.chu ? skNhom({ k: 'ky_thuat', ten: 'Chi tiết kỹ thuật', icon: 'caidat', so: d.ma ? 'Cải tiến mỗi ngày, bộ nhớ đệm, chất lượng mã' : 'Cải tiến mỗi ngày, bộ nhớ đệm' }, html`<div data-cai-tien></div>${d.cache.length ? veCache(d.cache) : ''}${d.ma ? veMa(d.ma) : ''}`) : ''}</div>`);
    if (d.tong.lan) {
      const loat = [{ ten: 'Thường mất', so: d.p50, mau: BD.MAU[0] }, { ten: 'Lúc chậm (95 trong 100 lượt nhanh hơn mức này)', so: d.p95, mau: BD.MAU[4] }];
      ve($('[data-cg]', el), BD.chuGiai(loat)); BD.duong($('[data-toc]', el), { nhan, loat, dang: ms, cao: 220, moTa: 'Thời gian chờ mở màn' });
    }
    if (may && d.ram.filter(v => v != null).length > 1) {
      const loat = [{ ten: 'CPU', so: d.cpu, mau: BD.MAU[0] }, { ten: 'RAM', so: d.ram, mau: BD.MAU[2] }];
      ve($('[data-cgm]', el), BD.chuGiai(loat)); BD.duong($('[data-may]', el), { nhan, loat, dang: 'pt', cao: 130, moTa: 'CPU, RAM' });
    }
    if ($('[data-luu]', el)) {
      const loat = [{ ten: 'Trả lời tốt', so: gs.luu.map(r => r[0] + r[1]), mau: BD.MAU[0] }, { ten: 'Bị từ chối', so: gs.luu.map(r => r[2]), mau: BD.MAU[2] }, { ten: 'Bị hỏng', so: gs.luu.map(r => r[3]), mau: BD.MAU[4] }];
      ve($('[data-cgl]', el), BD.chuGiai(loat)); BD.cot($('[data-luu]', el), { nhan, loat, dang: 'so', chong: true, cao: 180, moTa: 'Lượt truy cập' });
    }
    const inHet = skGanNhom(el, { toc_do: () => { App.hieuNang($('[data-hieu-nang]', el)); if (d.chu) App.soThat($('[data-so-that]', el)); }, ...(d.chu ? { bao_mat: () => App.baoMat($('[data-bao-mat]', el)), may_chu: () => ODau.khoi($('[data-o-dau]', el)), ky_thuat: () => App.caiTien($('[data-cai-tien]', el)) } : {}) });
    if ($('[data-bang-cb]', el)) App.chiaTrang($('[data-bang-cb]', el), daXong, bangCb);
    if (coSaBan) SaBan.gan($('[data-sa-ban]', el), { kiem: d.kiem, tieu: ket, api: so => KetNoiApi.ve($('.kn', el), so), may: ds => { const g = $('[data-g=may_chu] [data-g-so]', el); if (g) g.textContent = soMay(...ds.map(x => x.so)) || g.textContent; ['CPU', 'RAM', 'Ổ đĩa'].forEach((ten, i) => { // cùng một số với đồng hồ trên sa bàn
      const e = $(`[data-tuc="${ten}"]`, el), { so, muc } = ds[i]; if (!e || so == null) return;
      e.className = `sk-may ${muc}`; $('.so', e).firstChild.data = Math.round(so) + '%'; $('u', e).style.width = Math.min(100, so) + '%';
    }); } });
    /* Số cũ dần: ghi rõ cập nhật bao lâu trước. Mỗi 30 giây hỏi máy chủ còn sống không, mỗi phút tự tải số mới nếu người xem không đang mở gì */
    const dau = Date.now(), nhip = setInterval(async () => {
      if (!el.isConnected || App.hien !== 'suc-khoe' || !$('[data-tuoi]', el)) return clearInterval(nhip);
      const s = Math.round((Date.now() - dau) / 1000); $('[data-tuoi]', el).textContent = s < 10 ? 'Vừa cập nhật' : `Cập nhật ${s < 60 ? s + ' giây' : Math.floor(s / 60) + ' phút'} trước`;
      if (document.hidden || s % 30 > 4 || !(s >= 30)) return;
      const song = await fetch('/healthz', { cache: 'no-store', signal: AbortSignal.timeout(8000) }).then(r => r.ok ? '' : 'Có dự án đang không chạy.', () => 'Mất kết nối với máy chủ. Số bên dưới là số cũ.'), mat = $('.sk-mat', el);
      if (!mat) return; mat.hidden = !song; mat.textContent = song;
      if (song || s < 60 || $('dialog[open]')) return;
      /* Đang mở mục con hay bôi chữ thì để yên, trừ khi vừa có cảnh báo gấp chưa nằm trên màn */
      if (($('.sk-g details[open]', el) || String(getSelection())) && !await api._goi('/tt/api/suc-khoe/nhip').then(r => skNguyMoi(dangMo, r.cb), () => false)) return;
      if (!el.isConnected || $('dialog[open]')) return;
      clearInterval(nhip); App.lamMoi();
    }, 5000);
    const taiCsv = () => {
      const cot = ['Lúc', 'Lượt mở màn', 'Thường mất (ms)', 'Lúc chậm (ms)', 'CPU %', 'RAM %', 'Ổ đĩa %', 'Trả lời tốt', 'Bị từ chối', 'Bị hỏng', 'Gửi đi (MB)'], so = v => v == null ? '' : String(v).replace('.', ',');
      const s = '\uFEFF' + [cot, ...d.moc.map((m, i) => [d.gio ? m.slice(0, 10) + ' ' + m.slice(11, 13) + ':00' : m, d.lan[i], d.p50[i], d.p95[i], d.cpu[i], d.ram[i], d.dia[i], gs.luu[i][0] + gs.luu[i][1], gs.luu[i][2], gs.luu[i][3], (gs.luu[i][4] / 2 ** 20).toFixed(1)].map((v, j) => j ? so(v) : v))].map(h => h.join('\t')).join('\r\n');
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([Uint16Array.from(s, c => c.charCodeAt(0))], { type: 'text/csv' }));
      a.download = `suc-khoe-${ky_ === '1' ? '24-gio' : ky_ + '-ngay'}-${d.luc.slice(0, 10)}.csv`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); App.toast('Đã tải ' + a.download);
    };
    skDoiThe(el); skTab(el, '');
    on(el, 'click', '[data-dh="ram"], [data-dh="dia"]', b => ODau.moRa(b.dataset.dh));
    on(el, 'click', '[data-so]', b => skBang(b.dataset.so, ky_, d.chu));
    on(el, 'click', '[data-moi]', () => App.lamMoi());
    on(el, 'click', '[data-cb]', b => di({ cb: b.dataset.cb === 'xong' ? 'xong' : '' }));
    on(el, 'click', '[data-xuat]', () => {
      const m = App.modal({ tieuDe: `Xuất số liệu ${KY}`, huongDan: 'suc-khoe', rong: 'nho', than: html`<p class="mo">Đổi khoảng thời gian ở mục Số đo nếu cần tuần hoặc tháng.</p><div class="sk-xuat"><button type="button" class="nut" data-csv>${icon('tai')}Tệp CSV, mở bằng Excel</button><button type="button" class="nut" data-in>${icon('chep')}In hoặc lưu PDF</button></div>` });
      on(m, 'click', '[data-csv]', () => { m.close(); taiCsv(); }); on(m, 'click', '[data-in]', () => { m.close(); inHet(); });
    });
    on(el, 'click', '[data-nhan-cb]', b => {
      const r = gs.cb.find(x => x.id === +b.dataset.nhanCb);
      App.modal({ tieuDe: 'Nhận xử lý cảnh báo', huongDan: 'suc-khoe', rong: 'nho', nut: 'Lưu', than: html`<p><b>${r.tieu}</b></p><label class="o"><span>Ghi chú (không bắt buộc)</span><textarea name="ghi" rows="3" maxlength="300" placeholder="Đang làm gì, bao giờ xong">${r.ghi}</textarea></label>`, luu: async dl => { await api.post('/tt/api/suc-khoe/nhan', { id: r.id, ghi: dl.ghi || '' }); App.toast('Đã ghi tên bạn'); App.lamMoi(); } });
    });
    on(el, 'click', '[data-nguong]', () => App.modal({ tieuDe: 'Mức cảnh báo', huongDan: 'suc-khoe', nut: 'Lưu', than: html`<p class="mo">Mức nguy kêu chuông Chủ hệ thống. Mức nên xem chỉ hiện ở màn này.</p><div class="sk-ng"><p class="sk-ng-dau"><span></span><span>Nên xem</span><span>Nguy</span></p>${gs.nguong.map(g => html`<div><p><b>${g.ten}</b><small class="mo">${g.don}${g.phut > 1 ? `, ${g.phut} phút liền` : ''}</small></p>${['canh', 'nguy'].map(k => html`<input type="number" inputmode="numeric" name="${g.khoa}_${k}" value="${g[k]}" min="${g.it}" max="${g.nhieu}" required aria-label="${g.ten}, mức ${k === 'canh' ? 'nên xem' : 'nguy'}">`)}</div>`)}</div>`,
      luu: async dl => { await api.post('/tt/api/suc-khoe/nguong', Object.fromEntries(gs.nguong.map(g => [g.khoa, [+dl[g.khoa + '_canh'], +dl[g.khoa + '_nguy']]]))); App.toast('Đã lưu mức cảnh báo'); App.lamMoi(); } }));
    const bang = $('[data-bang]', el);
    if (bang) d.duong.length ? App.chiaTrang(bang, d.duong, bangCham) : ve(bang, trong('Chưa có số đo'));
    on(el, 'click', '[data-ky]', b => di({ ky: b.dataset.ky === '1' ? '' : b.dataset.ky }));
    on(el, 'click', '[data-an-nhe]', b => skAnNhe(el, b));
    const lamCache = async b => {
      let r; if (!await App.lam(b, async () => { r = await api.post('/tt/api/suc-khoe/cache', {}); })) return;
      App.toast(r.hong.length ? `Đã làm mới ${r.xong} nơi. ${r.hong.join('. ')}` : `Đã làm mới cache ở ${r.xong} nơi`, r.hong.length ? 'loi' : 'ok'); App.lamMoi();
    };
    /* Tăng tốc chạy nền ở máy chủ, màn hỏi tiến độ. Rời màn rồi quay lại vẫn thấy lượt đang chạy */
    const oTT = $('[data-kq-tt]', el), nutTT = $('[data-tang-toc]', el);
    const veTT = r => {
      $$('[data-tang-toc]').concat(nutTT).forEach(b => { b.disabled = r.dang; });
      if (r.dang) return ve(oTT, html`<p><b>Đang tăng tốc${r.noi ? ': ' + r.noi : ''}</b> <span class="so mo">${r.xong}/${r.tong}</span></p><i class="sk-tt-thanh"><u style="width:${Math.max(4, r.xong / r.tong * 100)}%"></u></i>`);
      if (!r.kq) return;
      const giay = n => n >= 1000 ? fmt.so(Math.round(n / 100) / 10) + ' giây' : fmt.so(n) + ' ms', mb = n => fmt.so(Math.round(n / 104857.6) / 10) + ' MB', cap = (a, b, f) => a === b ? f(b) : html`${f(a)} → <b>${f(b)}</b>`;
      ve(oTT, html`<p>${icon('xong')}<b>${r.tu ? 'CRM vừa tự tăng tốc' : 'Đã tăng tốc xong'}</b> <span class="mo">lúc ${r.luc.slice(11, 16)}</span></p>${r.bon?.length ? ODau.bon(r.bon) : ''}${r.khuyen.map(t => html`<p class="nhac vang">${icon('canh')}<span>${t}</span></p>`)}<details class="od-noi"><summary>Xem từng nơi</summary><div class="bang the"><table><thead><tr><th>Nơi</th><th class="so">Màn tính sẵn</th><th class="so">Mở các màn đó mất</th><th class="so">Nhật ký ghi</th><th class="so">RAM</th></tr></thead><tbody>${r.kq.map(k => html`<tr><td class="dau-the">${k.ten}</td>${k.loi ? html`<td colspan="4" class="qua-han">${k.loi}</td>` : html`<td class="so" data-nhan="Màn tính sẵn">${k.man || '–'}</td><td class="so" data-nhan="Mở các màn đó mất">${k.man ? cap(k.truoc, k.sau, giay) : '–'}</td><td class="so" data-nhan="Nhật ký ghi">${cap(k.wal[0], k.wal[1], mb)}</td><td class="so" data-nhan="RAM">${k.ram[0] == null ? '–' : cap(k.ram[0], k.ram[1], n => fmt.so(n) + ' MB')}</td>`}</tr>`)}</tbody></table></div></details>`);
    };
    const hoiTT = async () => { do { const r = await api.get('/tt/api/suc-khoe/tang-toc').catch(() => null); if (r) veTT(r); if (r && !r.dang) return; await new Promise(k => setTimeout(k, 1000)); } while (oTT.isConnected); }; // lúc mới gọi, khối này chưa được gắn vào trang nên chỉ xét sau lượt hỏi đầu
    if (oTT) hoiTT();
    const lamTT = async b => { let r; if (await App.lam(b, async () => { r = await api.post('/tt/api/suc-khoe/tang-toc', {}); })) { veTT(r); hoiTT(); $('[data-g=ky_thuat]', el).open = true; $('.sk-cache', el).scrollIntoView({ behavior: 'smooth', block: 'center' }); } };
    on(el, 'click', '[data-cache]', lamCache); on(el, 'click', '[data-tang-toc]', lamTT);
    if (d.cache.length) skNutTren(el, lamCache, lamTT);
    on(el, 'click', '[data-kiem]', async b => { if (await App.lam(b, async () => { App.toast((await api.post('/tt/api/suc-khoe/kiem', {})).dang ? 'Dữ liệu nhiều nên còn kiểm tiếp. Một phút nữa mở lại màn này' : 'Đã kiểm lại'); })) App.lamMoi(); });
  },
});
