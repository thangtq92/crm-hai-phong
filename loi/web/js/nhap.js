'use strict';
/* Khung Google Sheet dùng chung mọi dự án: dán link, xem trước, nạp, lịch tự lấy. Máy chủ: crm/google_sheet.py
   App.oSheet(khung, { loai, tt (trạng thái từ GET /api/nhap_sheet), xem(kq, link) (bỏ trống = xem trước ngay trong khung), xong(tt), goi (chữ nhỏ dưới ô link) }) */
(() => {
  const goi = (viec, b) => api.post('/api/nhap_sheet/' + viec, b);
  const LICH = [['', 'Tắt'], ['ngay', 'Mỗi ngày'], ['gio', 'Mỗi giờ']];
  const so0 = n => n ? html`<b>${fmt.so(n)}</b>` : html`<span class="mo">0</span>`;
  const bangMuc = (muc, mo) => {
    const nhac = muc.flatMap(m => (m.canh_bao || []).map(c => [m.ten, c])), hong = muc.filter(m => m.loi);
    return html`<div class="bang the sh-muc"><table><thead><tr><th>Bảng</th><th class="phai-chu">Mới</th><th class="phai-chu">Cập nhật</th><th class="phai-chu">Giữ nguyên</th><th class="phai-chu">Bỏ qua</th></tr></thead>
      <tbody>${muc.filter(m => !m.loi).map(m => html`<tr><td class="dau-the"><b>${m.ten}</b></td><td class="phai-chu so" data-nhan="Mới">${so0(m.moi)}</td><td class="phai-chu so" data-nhan="Cập nhật">${so0(m.doi)}</td><td class="phai-chu so" data-nhan="Giữ nguyên">${so0(m.giu)}</td><td class="phai-chu so" data-nhan="Bỏ qua">${so0(m.bo)}</td></tr>`)}</tbody></table></div>
      ${hong.map(m => html`<div class="nhac do">${icon('canh')}<span><b>${m.ten}:</b> ${m.loi}</span></div>`)}
      ${nhac.length ? html`<details class="sh-ghi" ${mo ? 'open' : ''}><summary>Vì sao bỏ qua, điều nên xem lại ${dem(nhac.length)}</summary><ul>${nhac.map(([t, c]) => html`<li><b>${t}:</b> ${c}</li>`)}</ul></details>` : ''}`;
  };

  App.oSheet = (el, { loai, tt, xem, xong, goi: goiY = '' }) => {
    const lich = loai !== 'khach' || App.co('khach_giao'); // người đặt được lịch và nối Sheet
    let ban = false, ma = '', link = '', kieu = '';
    const veLink = () => ve(el, html`<div class="sh-o"><label class="o"><span>Link Google Sheet</span><input type="url" data-sh-o inputmode="url" autocomplete="off" spellcheck="false" placeholder="https://docs.google.com/spreadsheets/..." value="${link}"></label>
        <button type="button" class="nut chinh" data-sh-xem>Kiểm tra và nạp</button>${tt.da_noi ? html`<button type="button" class="nut phu" data-sh-lui>Quay lại</button>` : ''}</div>
      ${goiY ? html`<p class="mo sh-goi">${goiY}</p>` : ''}<div class="nhac do" role="alert" data-sh-loi hidden>${icon('canh')}<span></span></div>
      <div class="nhac vang">${icon('canh')}<span>Dán link thường thì Sheet phải mở cho <b>Bất kỳ ai có đường liên kết</b>: ai cầm link cũng xem được tên, số điện thoại khách trong đó.</span></div>
      ${lich ? html`<details class="sh-rieng"><summary>${icon('khoa')}<span><b>Giữ Sheet riêng tư</b><small>Nên dùng khi Sheet có thông tin khách. Làm một lần, khoảng 3 phút</small></span></summary><ol>
        <li><b>Chép đoạn mã</b><span>Trong mã có khóa riêng của CRM, đừng gửi cho người khác.</span><button type="button" class="nut" data-sh-chep>${icon('chep')}Chép mã</button></li>
        <li><b>Dán vào Sheet</b><span>Mở Sheet, bấm Tiện ích mở rộng, Apps Script. Xóa chữ có sẵn, dán mã, bấm lưu.</span></li>
        <li><b>Triển khai rồi dán link vào ô ở trên</b><span>Bấm Triển khai, Tùy chọn triển khai mới, loại Ứng dụng web. Thực thi bằng: Tôi. Ai có quyền truy cập: Bất kỳ ai. Đồng ý cấp quyền, rồi chép link kết thúc bằng /exec.</span></li></ol></details>` : ''}`);
    const veXem = kq => ve(el, html`<div class="sh-dau"><div><h2>Xem trước</h2><p class="cat mo">${kq.ten}</p></div></div>${bangMuc(kq.muc, true)}
      <div class="sh-lich"><span>Tự lấy mới</span>${chon('lich', LICH, tt.da_noi ? tt.bat : 'ngay', { nhan: 'Tự lấy mới' })}<small class="mo">Từ lần sau CRM tự nạp phần mới, không hỏi lại.</small></div>
      <div class="nhac do" role="alert" data-sh-loi hidden>${icon('canh')}<span></span></div>
      <div class="nhom-nut"><button type="button" class="nut chinh" data-sh-nap ${kq.muc.every(m => m.loi) ? 'disabled' : ''}>Nạp vào CRM</button><button type="button" class="nut" data-sh-lui>Hủy</button></div>`);
    const veTT = () => {
      if (!tt.da_noi) return veLink();
      const coMoi = tt.kiem_luc && tt.kiem_luc === tt.doi_luc;
      ve(el, html`<div class="sh-dau"><div><h2>Google Sheet</h2><p class="cat" title="${tt.ten}">${tt.ten}</p><span class="tt ${tt.kieu === 'rieng' ? 'tot' : 'chu-y'}">${tt.kieu === 'rieng' ? 'Sheet riêng tư' : 'Ai có link cũng xem được'}</span></div>
          <div class="nhom-nut"><button type="button" class="nut chinh" data-sh-moi>${icon('lap')}Lấy mới ngay</button>${lich ? html`<button type="button" class="nut" data-sh-khac aria-haspopup="menu">Khác${icon('xuong')}</button>` : ''}</div></div>
        ${tt.loi ? html`<div class="nhac do" role="alert">${icon('canh')}<span>${tt.loi}. ${tt.bat ? 'CRM sẽ tự thử lại.' : ''}</span></div>` : ''}
        ${lich ? html`<div class="sh-lich"><span>Tự lấy mới</span><div class="tab" role="group" aria-label="Tự lấy mới">${LICH.map(([k, t]) => html`<button type="button" data-sh-lich="${k}" aria-pressed="${String(k === tt.bat)}">${t}</button>`)}</div></div>` : ''}
        <h3>Lần nạp gần nhất</h3><p class="mo sh-goi">${tt.kiem_luc ? `Kiểm lúc ${fmt.gio(tt.kiem_luc)}. ` : ''}${tt.loi ? '' : coMoi ? 'Có số mới:' : 'Không có gì mới. '}${!coMoi && tt.doi_luc ? `Lần có số mới: ${fmt.gio(tt.doi_luc)}` : ''}</p>${tt.muc.length ? bangMuc(tt.muc) : ''}`);
    };
    const bao = s => { const b = $('[data-sh-loi]', el); if (!b) return App.toast(s, 'loi'); b.hidden = !s; $('span', b).textContent = s; };
    /* Khóa nút, đổi chữ trên nút, giữ nguyên phần còn lại để không nháy */
    const chay = async (nut, chu, fn) => {
      if (ban) return;
      const cu = nut.innerHTML; ban = true; nut.disabled = true; nut.textContent = chu; if ($('[data-sh-loi]', el)) bao('');
      try { await fn(); } catch (e) { if (nut.isConnected) { nut.disabled = false; nut.innerHTML = cu; } bao(e.message); if (/riêng tư/.test(e.message) && $('.sh-rieng', el)) $('.sh-rieng', el).open = true; }
      finally { ban = false; }
    };
    /* Bài Sheet ghi Đã đăng mà chưa ai duyệt trong CRM: máy chủ chưa đưa vào, hỏi rồi mới nạp lượt nữa */
    const hoiCu = async s => {
      const n = (s.vua_nap || []).reduce((t, m) => t + (m.da_dang || 0), 0);
      if (!n || !await App.hoi(`Đưa ${fmt.so(n)} bài cũ vào Chờ duyệt?`, { nut: 'Đưa vào Chờ duyệt', giaiThich: 'Sheet ghi các bài này đã đăng nhưng chưa ai duyệt trong CRM. Không đưa vào thì bài để nguyên, lần sau bấm lấy mới CRM hỏi lại.' })) return;
      dat(await goi('nap', { loai, da_dang: 'cho_duyet' })); App.toast(`Đã đưa ${fmt.so(n)} bài vào Chờ duyệt`);
    };
    const dat = s => { tt = s; veTT(); xong?.(s); };
    const kiem = () => { link = $('[data-sh-o]', el).value.trim(); if (!link) return bao('Dán link Google Sheet vào ô trên'); return chay($('[data-sh-xem]', el), 'Đang đọc Sheet...', async () => { const kq = await goi('xem', { loai, link }); kieu = kq.kieu; if (el.isConnected) xem ? xem(kq, link) : veXem(kq); }); };
    on(el, 'click', '[data-sh-xem]', kiem);
    on(el, 'keydown', '[data-sh-o]', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); kiem(); } });
    on(el, 'click', '[data-sh-lui]', () => { if (!ban) veTT(); });
    on(el, 'click', '[data-sh-chep]', b => chay(b, 'Đang lấy mã...', async () => { ma ||= (await goi('ma', { loai })).ma; await App.chep(ma, 'Đã chép mã'); ve(b, html`${icon('xong')}Đã chép, bấm để chép lại`); b.disabled = false; }));
    on(el, 'click', '[data-sh-nap]', b => chay(b, 'Đang nạp...', async () => { const s = await goi('nap', { loai, link, bat: $('[name=lich]', el).value }); link = ma = ''; dat(s); App.toast(kieu === 'cong_khai' && !s.bat ? 'Đã nạp xong. Nên tắt chia sẻ công khai của Sheet' : 'Đã nạp xong'); await hoiCu(s); }));
    on(el, 'click', '[data-sh-moi]', b => chay(b, 'Đang lấy...', async () => {
      try { const s = await goi('nap', { loai }), n = s.vua_nap.reduce((t, m) => t + m.moi + m.doi, 0); dat(s); App.toast(s.loi ? 'Có bảng chưa lấy được' : n ? `Đã lấy ${fmt.so(n)} dòng mới hoặc vừa đổi` : 'Sheet không có gì mới', s.loi ? 'loi' : undefined); await hoiCu(s); }
      catch (e) { try { tt = await api.get('/api/nhap_sheet', { loai }); veTT(); } catch { /* báo lỗi gốc là đủ */ } if (!tt.loi) throw e; }
    }));
    on(el, 'click', '[data-sh-lich]', b => { if (b.getAttribute('aria-pressed') !== 'true') App.lam(b, async () => { tt = await goi('lich', { loai, bat: b.dataset.shLich }); veTT(); }, 'Đã lưu'); });
    on(el, 'click', '[data-sh-khac]', b => App.menu(b, [{ ten: 'Đổi sang Sheet khác', icon: 'sua', lam: veLink }, { ten: 'Ngắt Sheet này', icon: 'xoa', do: true, lam: async () => {
      if (await App.hoi('Ngắt Google Sheet?', { nut: 'Ngắt', nguy: true, giaiThich: 'CRM thôi tự lấy từ Sheet này. Dữ liệu đã nạp vẫn giữ nguyên.' })) try { dat(await goi('ngat', { loai })); } catch (e) { App.toast(e.message, 'loi'); }
    } }]));
    veTT();
  };
})();

/* Hộp nhập khách từ Excel hoặc Google Sheet, 3 bước: chọn tệp, kiểm tra, nhập. App.nhapKhach(xong?) */
(() => {
  const LOAI = { moi: ['Khách mới', 'tot'], trung: ['Trùng', 'chu-y'], loi: ['Lỗi', 'xau'] };
  const cacCot = () => ['Họ tên', 'Xưng hô', 'Khu vực', 'Tuổi', 'Nguồn', 'Chiến dịch', 'Nội dung quảng cáo', ...hoSo.hien().filter(t => t.nhap).map(t => t.ten), 'Ghi chú', 'Trạng thái', 'Ngày nhận hàng', 'Sản phẩm đã mua', 'Tổng tiền'];
  const GOI = 1000; // số dòng gửi mỗi lượt

  App.nhapKhach = xong => {
    const giao = App.co('khach_giao');
    let buoc = 1, tep = '', dl = null, loc = '', ban = false, chonLai = {}; // chonLai: lựa chọn ở bước 3, giữ khi quay lại bước 2
    let nguon = 'tep'; // bước 1 đang chọn: tep | sheet
    let link = ''; // khác rỗng: đang nhập từ Google Sheet, máy chủ tự nạp từ link chứ không gửi từng gói
    const ttSheet = api.get('/api/nhap_sheet', { loai: 'khach' });
    let ke = null, dung = false, soNhap = 0, boQua = 0; // ke: các gói còn phải gửi, null = chưa bắt đầu
    const d = App.modal({ tieuDe: 'Nhập khách', rong: 'nhap-hop', than: '' });
    const than = $('.than', d), chan = document.createElement('footer'), thuoc = document.createElement('ol');
    thuoc.className = 'nhap-buoc'; than.before(thuoc); $('form', d).append(chan);
    const dem = k => dl.dong.filter(x => x.tt === k).length;
    const sangBuoc = n => {
      buoc = n; than.scrollTop = 0;
      ve(thuoc, ['Chọn nguồn', 'Kiểm tra', 'Nhập'].map((t, i) => html`<li class="${i + 1 < n ? 'xong' : ''}" ${i + 1 === n ? html`aria-current="step"` : ''}><b>${i + 1 < n ? icon('xong') : i + 1}</b>${t}</li>`));
    };

    const daMua = x => x.delivered && x.delivered <= homNay() && !x.tu_choi;
    const conLai = () => ke.reduce((n, g) => n + g.dong.length, 0);
    const chiaGoi = moi_ngay => {
      const ds = dl.dong.filter(x => x.tt === 'moi');
      return Array.from({ length: Math.ceil(ds.length / GOI) }, (_, i) => ({ dong: ds.slice(i * GOI, (i + 1) * GOI), moi_ngay }));
    };
    /* Đang nhập mà bấm đóng thì dừng sau gói đang gửi; còn dở thì hỏi lại */
    d.thuDong = async () => {
      if (ban && dl) { dung = true; return; }
      if (!ke || await App.hoi('Đóng khi chưa nhập hết?', { nut: 'Đóng', huy: 'Nhập tiếp', nguy: true, giaiThich: `Còn ${fmt.so(conLai())} dòng chưa nhập. Chọn lại tệp này để nhập tiếp, số đã có sẽ được bỏ qua.` })) d.dong();
    };
    d.addEventListener('close', () => { if (soNhap) (xong || App.lamMoi)(); });

    /* ---------- Bước 1 ---------- */
    const doiNguon = k => { nguon = k; $$('[data-lay-tu]', than).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.layTu === k))); $$('[data-phan-nguon]', than).forEach(s => { s.hidden = s.dataset.phanNguon !== k; }); };
    const buoc1 = (loi = '') => {
      dl = ke = null; link = ''; chonLai = {}; sangBuoc(1);
      ve(than, html`<div class="tab nhap-nguon" role="group" aria-label="Lấy khách từ đâu">${[['tep', 'Tệp Excel'], ['sheet', 'Google Sheet']].map(([k, t]) => html`<button type="button" data-lay-tu="${k}">${t}</button>`)}</div><section data-phan-nguon="tep"><label class="nhap-keo"><input type="file" accept=".xlsx,.csv" class="an-chu"><span class="nhap-vong">${icon('len')}</span><b>Chọn tệp Excel</b><span class="mo nhap-goi-keo">hoặc kéo tệp thả vào đây</span></label>
        <div class="nhac do" role="alert" ${loi ? '' : 'hidden'}>${icon('canh')}<span>${loi}</span></div>
        <div class="nhap-chuan"><p>Tệp chỉ cần có cột <b>Số điện thoại</b>.</p><a class="nut be" href="/api/nhap/mau" download>${icon('tai')}Tải tệp mẫu</a></div>
        <details class="nhap-chi-tiet"><summary>Các cột nhận được</summary><p class="mo">${cacCot().join(', ')}. Dòng đầu là tên cột. Tệp .xlsx hoặc .csv, tối đa 12 MB, 5.000 dòng.</p></details></section>
        <section class="nhap-sheet" data-phan-nguon="sheet"><div data-sheet></div></section>`);
      doiNguon(nguon);
      const oS = $('[data-sheet]', than);
      ttSheet.then(tt => App.oSheet(oS, { loai: 'khach', tt, xem: (kq, l) => { link = l; tep = kq.ten; dl = kq; loc = ''; buoc2(); }, xong: s => { Object.assign(tt, s); if (s.vua_nap) soNhap += s.vua_nap[0].moi; } }), e => { oS.textContent = e.message; });
      ve(chan, html`<button type="button" class="nut" data-dong>Hủy</button>`);
      if (nguon === 'tep') $('input', than).focus({ preventScroll: true });
    };

    const doc = async f => {
      if (!f || ban) return;
      if (!/\.(xlsx|csv)$/i.test(f.name)) return buoc1(/\.xls$/i.test(f.name) ? 'Tệp .xls đời cũ chưa đọc được. Mở bằng Excel, lưu lại thành .xlsx rồi chọn lại.' : 'Chỉ nhận tệp .xlsx hoặc .csv.');
      if (f.size > 12e6) return buoc1('Tệp lớn hơn 12 MB. Hãy tách thành nhiều tệp nhỏ.');
      ban = true; tep = f.name;
      ve(than, html`<div class="nhap-doi" role="status"><progress></progress><span>Đang đọc ${tep}</span></div>`); ve(chan, '');
      try {
        const kq = await api.upload('/api/nhap/xem', f);
        if (!kq.dong?.length) throw new Error('Tệp không có dòng khách nào.');
        dl = kq; loc = '';
        if (d.isConnected) buoc2();
      } catch (e) { if (d.isConnected) buoc1(e.message); }
      finally { ban = false; }
    };

    /* ---------- Bước 2 ---------- */
    let doiBang;
    const buoc2 = () => {
      sangBuoc(2);
      const cho = dl.dong.filter(x => x.tt === 'moi'), moi = cho.length, tuChoi = cho.filter(x => x.tu_choi).length, mua = cho.filter(daMua).length;
      ve(than, html`<div class="nhap-tep"><b class="cat" title="${tep}">${tep}</b><button type="button" class="nut be phu" data-lai>Chọn lại</button></div>
        <div class="nhap-dem" role="group" aria-label="Lọc dòng">${Object.entries(LOAI).map(([k, [t, m]]) => html`<button type="button" class="${m}" data-loc="${k}" ${dem(k) ? '' : 'disabled'}><b class="so">${fmt.so(dem(k))}</b><span>${t}</span></button>`)}</div>
        ${moi ? '' : html`<div class="nhac vang">${icon('canh')}<span>Không có khách mới để nhập. Lý do ghi ở từng dòng.</span></div>`}
        ${tuChoi || mua ? html`<ul class="nhap-y">${tuChoi ? html`<li><b>${fmt.so(tuChoi)} khách từ chối:</b> lưu lại để không ai gọi nhầm</li>` : ''}${mua ? html`<li><b>${fmt.so(mua)} khách đã mua:</b> vào lịch chăm sóc, không gọi như khách mới</li>` : ''}</ul>` : ''}
        <div class="bang the nhap-xem" data-bang></div>
        ${dl.bo_cot?.length ? html`<details class="nhap-chi-tiet"><summary>${dl.bo_cot.length} cột trong tệp không dùng đến</summary><p class="mo">${dl.bo_cot.join(', ')}</p></details>` : ''}`);
      ve(chan, html`<button type="button" class="nut" data-dong>Hủy</button><button type="button" class="nut chinh" data-tiep ${moi ? '' : 'disabled'}>${moi ? `Tiếp tục với ${fmt.so(moi)} khách` : 'Không có khách mới'}</button>`);
      doiBang = App.chiaTrang($('[data-bang]', than), locDong(), bang1, 10);
      danhDau();
      $(moi ? '[data-tiep]' : '[data-lai]', d).focus({ preventScroll: true });
    };
    const locDong = () => dl.dong.filter(x => !loc || x.tt === loc);
    const danhDau = () => $$('[data-loc]', than).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.loc === loc)));
    const ghi = x => x.ly_do || (x.tt !== 'moi' ? '' : x.tu_choi ? 'Từ chối, không gọi' : daMua(x) ? `Đã nhận hàng ${fmt.ngay(x.delivered)}` : '');
    const bang1 = ds => html`<table><thead><tr><th class="nhap-c-hang">Dòng</th><th>Khách</th><th class="nhap-c-kq">Kết quả</th><th class="nhap-c-khu">Khu vực</th><th class="nhap-c-nguon">Nguồn</th><th>Ghi chú</th></tr></thead>
      <tbody>${ds.map(x => html`<tr><td class="so mo bo-dd">${x.hang}</td><td class="dau-the"><b class="cat">${x.name || 'Chưa có tên'}</b><small class="so">${soMang(x.phone) || 'Không có số'}</small></td>
        <td class="ca-dong"><span class="tt ${LOAI[x.tt]?.[1] || ''}">${x.tt === 'moi' ? 'Mới' : LOAI[x.tt]?.[0] || x.tt}</span>${ghi(x) ? html`<small>${ghi(x)}</small>` : ''}</td>
        <td class="bo-dd"><div class="cat" title="${x.area}">${x.area}</div></td><td class="bo-dd"><div class="cat" title="${x.source}">${x.source}</div></td><td class="bo-dd"><div class="cat" title="${x.note}">${x.note}</div></td></tr>`)}</tbody></table>`;

    /* ---------- Bước 3 ---------- */
    const buoc3 = () => {
      sangBuoc(3);
      const moi = dem('moi'), thieuNguon = dl.dong.filter(x => x.tt === 'moi' && !x.source).length;
      const nv = App.meta.users.filter(u => u.active && (u.sale || u.role === 'quanly')), coSale = nv.some(u => u.role === 'sale'); /* chọn sẵn đúng vai trò Sale; trưởng nhóm, CSKH thì tự tích thêm */
      const daChon = u => chonLai.chia_deu ? chonLai.chia_deu.includes(String(u.id)) : coSale ? u.role === 'sale' : u.id === App.me.id;
      ve(than, html`<div class="nhap-tom"><b class="so">${fmt.so(moi)}</b><span>khách mới${giao ? '' : ', do bạn phụ trách'}</span></div>
        ${giao ? html`<fieldset class="nhap-nguoi"><legend>Chia đều cho</legend><div class="cac-chon">${nv.map(u => html`<label class="the-chon"><input type="checkbox" name="chia_deu" data-ds value="${u.id}" ${daChon(u) ? 'checked' : ''}>${u.name}</label>`)}</div><small class="mo" data-y></small></fieldset>` : ''}
        ${giao || thieuNguon ? html`<div class="luoi">${giao ? o('Mỗi người gọi mỗi ngày', html`<input type="number" name="moi_ngay" min="1" max="1000" step="1" inputmode="numeric" placeholder="Gọi hết trong hôm nay" value="${chonLai.moi_ngay || ''}">`, { goi: 'Số khách mới, phần còn lại xếp sang ngày sau' }) : ''}
          ${thieuNguon ? o(`Nguồn cho ${fmt.so(thieuNguon)} dòng còn trống`, chon('source', App.meta.nguon, chonLai.source, { rong: 'Để trống' })) : ''}
          ${giao && link ? o('Tự lấy khách mới từ Sheet này', chon('bat', [['ngay', 'Mỗi ngày'], ['gio', 'Mỗi giờ']], chonLai.bat, { rong: 'Không, chỉ lần này' }), { goi: 'Khách mới được chia và xếp lịch gọi như trên' }) : ''}</div>` : ''}
        <div class="nhap-chay" role="status" hidden><progress></progress><span class="so"></span></div><div class="nhac do" role="alert" data-bao hidden>${icon('canh')}<span></span></div>`);
      ve(chan, html`<button type="button" class="nut" data-lui>Quay lại</button><button type="button" class="nut chinh" data-nhap>Nhập ${fmt.so(moi)} khách</button>`);
      kiemNguoi();
      $('[data-nhap]', chan).focus({ preventScroll: true });
    };
    const kiemNguoi = () => {
      const c = $('[data-y]', than); if (!c) return;
      const n = $$('[name=chia_deu]:checked', than).length;
      c.textContent = !n ? 'Chọn ít nhất một người' : n > 1 ? 'Ai đang ít khách hơn thì nhận nhiều hơn' : '';
      $('[data-nhap]', chan).disabled = !n;
    };
    const bao = s => { const b = $('[data-bao]', than); b.hidden = !s; $('span', b).textContent = s; if (s) b.scrollIntoView({ block: 'nearest' }); };

    const nhap = async b => {
      if (ban) return;
      const f = App.form($('form', d)), chay = $('.nhap-chay', than), lui = $('[data-lui], [data-dong]', chan), moiNgay = Number(f.moi_ngay || 0);
      if (!Number.isInteger(moiNgay) || moiNgay < 0 || moiNgay > 1000) { $('[name=moi_ngay]', than).focus(); return bao('Số khách mỗi ngày từ 1 đến 1.000'); }
      if (link) return nhapSheet(b, { chia_deu: giao ? f.chia_deu.map(Number) : [App.me.id], moi_ngay: moiNgay, source: f.source || '' }, f.bat || '');
      ke ||= chiaGoi(moiNgay);
      const tong = dem('moi'), oNhap = $$('input, select', than);
      ban = true; dung = false; bao(''); b.hidden = true; chay.hidden = false;
      delete lui.dataset.lui; lui.dataset.dong = ''; lui.textContent = 'Dừng';
      oNhap.forEach(i => { i.disabled = true; });
      let hong = '';
      try {
        while (ke.length && !dung) {
          const da = tong - conLai();
          $('progress', chay).max = tong; $('progress', chay).value = da;
          $('span', chay).textContent = `Đã nhập ${fmt.so(da)} trong ${fmt.so(tong)}`;
          const kq = await api.post('/api/nhap/luu', { ...ke[0], chia_deu: giao ? f.chia_deu.map(Number) : [App.me.id], source: f.source || '' });
          soNhap += kq.so; boQua += kq.bo_qua; ke.shift();
        }
      } catch (e) { hong = e.message; }
      ban = false;
      if (!ke.length) {
        ke = null; d.dong();
        return App.toast(`Đã nhập ${fmt.so(soNhap)} khách` + (boQua ? `, bỏ qua ${fmt.so(boQua)} dòng đã có số` : ''));
      }
      const con = conLai(), daGui = con < tong;
      bao((daGui ? `Đã nhập ${fmt.so(soNhap)} khách, còn ${fmt.so(con)} dòng. ` : '') + hong);
      b.hidden = false; chay.hidden = true;
      if (daGui) { b.textContent = `Nhập tiếp ${fmt.so(con)} dòng`; lui.textContent = 'Đóng'; }
      else { ke = null; delete lui.dataset.dong; lui.dataset.lui = ''; lui.textContent = 'Quay lại'; }
      /* Đã nhập một phần thì giữ nguyên mức mỗi ngày để lịch gọi không bị dồn */
      oNhap.forEach(i => { i.disabled = daGui && i.name === 'moi_ngay'; });
    };

    const nhapSheet = async (b, tuy, bat) => {
      const chay = $('.nhap-chay', than), khoa = v => { ban = v; b.disabled = v; $('[data-lui]', chan).disabled = v; chay.hidden = !v; $$('input, select', than).forEach(i => { i.disabled = v; }); };
      khoa(true); bao(''); $('span', chay).textContent = 'Đang nhập. Sheet dài có thể mất một phút';
      try {
        const kq = await api.post('/api/nhap_sheet/nap', { loai: 'khach', link, tuy, bat, mot_lan: !bat });
        soNhap += kq.vua_nap[0].moi; d.dong();
        App.toast(`Đã nhập ${fmt.so(kq.vua_nap[0].moi)} khách` + (bat ? `, từ nay tự lấy ${bat === 'gio' ? 'mỗi giờ' : 'mỗi ngày'}` : ''));
      } catch (e) { khoa(false); kiemNguoi(); bao(e.message); }
    };

    on(d, 'click', '[data-lay-tu]', b => doiNguon(b.dataset.layTu));
    on(d, 'click', '[data-lai]', () => { if (!ban) buoc1(); });
    on(d, 'click', '[data-tiep]', () => buoc3());
    on(d, 'click', '[data-lui]', () => { if (!ban) { chonLai = App.form($('form', d)); buoc2(); } });
    on(d, 'click', '[data-loc]', b => { loc = loc === b.dataset.loc ? '' : b.dataset.loc; danhDau(); doiBang(locDong()); });
    on(d, 'click', '[data-nhap]', nhap);
    on(d, 'change', '[name=chia_deu]', kiemNguoi);
    on(d, 'change', 'input[type=file]', i => doc(i.files[0]));
    /* Thả lệch ra ngoài ô vẫn nhận, tránh trình duyệt mở tệp đè lên phần mềm */
    d.addEventListener('dragover', e => { e.preventDefault(); $('.nhap-keo', d)?.classList.add('dang'); });
    d.addEventListener('dragleave', e => { if (!d.contains(e.relatedTarget)) $('.nhap-keo', d)?.classList.remove('dang'); });
    d.addEventListener('drop', e => { e.preventDefault(); $('.nhap-keo', d)?.classList.remove('dang'); if (buoc === 1) { nguon = 'tep'; doc(e.dataTransfer.files[0]); } });
    buoc1();
    return d;
  };
})();
