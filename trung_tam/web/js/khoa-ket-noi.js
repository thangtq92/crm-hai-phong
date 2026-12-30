'use strict';
/* Kết nối và khóa (khoa_ket_noi.py): xem mọi khóa ở một chỗ, thử, đổi, bỏ. Khóa đã lưu không bao giờ hiện lại */
App.page('khoa-ket-noi', {
  ten: 'Kết nối và khóa', icon: 'khoa',
  async render(el) {
    const G = '/tt/api/khoa-ket-noi', d = await api.get(G), CHU = { nguy: 'Cần đổi khóa', canh: 'Cần xem', tot: 'Đang dùng', tat: 'Chưa nối' }, MAU = { nguy: 'xau', canh: 'chu-y', tot: 'tot', tat: '' };
    const lau = luc => { const s = (new Date(d.luc) - new Date(luc)) / 1000; return s < 60 ? 'vừa xong' : s < 3600 ? `${Math.floor(s / 60)} phút trước` : s < 172800 ? `${Math.floor(s / 3600)} giờ trước` : `${Math.floor(s / 86400)} ngày trước`; };
    const moi = d.ds.flatMap(h => h.ds.map(n => ({ ...n, he: h }))), xau = moi.filter(n => ['nguy', 'canh'].includes(n.muc)), capXau = d.cap.filter(k => ['nguy', 'canh'].includes(k.muc) || k.vuong), noi = moi.filter(n => n.noi || n.co).length;
    const hinh = ma => KKN_BUOC[ma] || ['khoa', '#5b6f8c', 'Khóa', '', [], ''];
    const phu = n => [n.ct && n.muc !== 'tot' ? n.ct : n.co && !n.noi ? 'Có khóa, chưa bật' : n.chu, n.luc && `chạy ${lau(n.luc)}`, n.duoi && `đuôi khóa ${n.duoi}`, n.co && n.doi && `${n.doi.ai || 'Tài khoản đã xóa'} đổi ${lau(n.doi.luc)}`].filter(Boolean).join(', ');
    const dong = (h, n) => html`<li class="${n.muc}"><div><b>${n.ten}</b><small>${phu(n)}</small></div><span class="kkn-nut">${n.dat ? html`${n.co ? html`<button type="button" class="nut be" data-viec="thu" data-he="${h.ma}" data-da="${n.ma}">Thử</button>` : ''}<button type="button" class="nut be" data-viec="luu" data-he="${h.ma}" data-da="${n.ma}">${n.co ? 'Đổi khóa' : 'Dán khóa'}</button>${n.co ? html`<button type="button" class="nut be phu" data-viec="bo" data-he="${h.ma}" data-da="${n.ma}">Bỏ</button>` : ''}` : ''}${n.duong && (!n.dat || n.co && !n.noi) ? html`<a class="nut be" href="${n.duong}">${n.dat ? 'Mở để bật' : 'Mở chỗ cài'}</a>` : ''}</span></li>`;
    const the = h => { const [ic, mau] = hinh(h.ma), muc = ['nguy', 'canh', 'tot'].find(m => h.ds.some(n => n.muc === m)) || 'tat'; return html`<article class="khoi kkn-the"><header><i style="background:${mau}">${icon(ic)}</i><div><h3>${h.ten}</h3><small>${h.viec}</small></div><span class="tt ${MAU[muc]}">${muc === 'tat' && h.ds.some(n => n.co) ? 'Chưa bật' : CHU[muc]}</span></header><ul>${h.ds.map(n => dong(h, n))}</ul><button type="button" class="nut be phu kkn-cach" data-cach="${h.ma}">Cách lấy khóa</button></article>`; };
    const CAP = { xem_tu_xa: KHOA_XEM, yc_tu_xa: YCD_KHOA, phong_claude: PC_KHOA };
    ve(el, html`<div class="dau"><div><h1>Kết nối và khóa</h1><p>${xau.length || capXau.length ? `${xau.length + capXau.length} chỗ cần xem trong ${noi} kết nối` : `${noi} kết nối, đều bình thường`}</p></div></div>
      <div data-kkn-dau></div><p class="nhac kkn-giu">${icon('khoa')}<span>Khóa nằm trên máy chủ, đã lưu là không ai xem lại được. Đừng gửi khóa qua chat, Zalo, email. Nghi lộ thì đổi ngay ở đây rồi xóa khóa cũ ở trang bên kia.</span></p>
      ${d.tat.length ? html`<p class="nhac vang">${icon('canh')}<span>${d.tat.join(', ')} chưa trả lời nên chưa hiện khóa. Mở lại dự án rồi tải lại màn này.</span></p>` : ''}
      <h2>Khóa CRM dùng để gọi ra ngoài</h2><div class="kkn-ds">${d.ds.map(the)}</div>
      ${d.cap.length ? html`<h2>Khóa CRM cấp cho máy khác gọi vào</h2><p class="mo">Mỗi khóa chỉ mở đúng một việc, dùng 90 ngày. CRM báo trước khi hết hạn.</p><div class="kkn-lay"><small data-noi-luc></small><button type="button" class="nut be" data-noi-lai>Lấy trạng thái mới</button></div>${d.cap.map(k => html`<div class="kkn-cap" data-cap="${k.ma}"></div>${k.muc === 'canh' ? html`<p class="kkn-het">Còn ${k.con} ngày. Tạo khóa mới rồi dán vào chỗ đang dùng.</p>` : k.muc === 'nguy' ? html`<p class="kkn-het">Đã hết hạn ngày ${fmt.ngay(k.het)}. Tạo khóa mới nếu còn cần.</p>` : ''}<div data-noi="${k.ma}"></div>`)}<h2>Thông số phần mềm</h2><p class="mo">Địa chỉ CRM dùng khi chạy. Đổi ở đây, không phải sửa mã.</p><section class="khoi kkn-the"><ul data-ch></ul></section>` : ''}`);
    d.cap.forEach(k => veKhoaXem($(`[data-cap="${k.ma}"]`, el), CAP[k.ma]));
    /* Nơi đang dùng từng khóa: hỏi lại 20 giây một lần khi đang mở màn. Không đổi thì không vẽ lại, khỏi đóng phần đang đọc */
    const cu = {}, veNoi = r => { let doi = false; for (const k of r.cap) { const v = JSON.stringify([k.noi, k.vuong, k.co]); if (cu[k.ma] !== v) { cu[k.ma] = v; ve($(`[data-noi="${k.ma}"]`, el), kknNoi(k, r.luc)); doi = true; } } if (doi) ve($('[data-kkn-dau]', el), kknDau(r.cap)); for (const s of $$('[data-kkn-luc]', el)) s.textContent = kknLau(s.dataset.kknLuc, r.luc); $('[data-noi-luc]', el).textContent = `Cập nhật lúc ${r.luc.slice(11, 16)}. Tên máy, tài khoản do máy gọi tự khai.`; };
    const taiNoi = async () => veNoi(await api.get(G + '/noi'));
    if (d.cap.length) { veNoi(d); kknThu(el); on(el, 'click', '[data-noi-lai]', b => App.lam(b, taiNoi)); const hen = setInterval(() => { if (!el.isConnected || !$('[data-noi-luc]', el)) return clearInterval(hen); if (!document.hidden) taiNoi().catch(() => {}); }, 20000); }

    /* Thông số phần mềm (cau_hinh.py): chỉ người duyệt bản, cùng người thấy khóa CRM cấp */
    const oCh = $('[data-ch]', el); let ch = [];
    const taiCh = async () => { ch = (await api.get('/tt/api/cau-hinh')).ds; ve(oCh, html`${ch.map(c => html`<li><div><b>${c.ten}</b><small>${c.viec}. ${c.gia_tri}${c.da_doi ? ', đã đổi' : ''}</small></div><span class="kkn-nut"><a class="nut be" href="${c.gia_tri}" target="_blank" rel="noopener noreferrer">Mở</a><button type="button" class="nut be" data-ch-doi="${c.ma}">Đổi</button></span></li>`)}`); };
    if (oCh) taiCh().catch(e => ve(oCh, html`<li class="mo">${e.message}</li>`));
    on(el, 'click', '[data-ch-doi]', b => { const c = ch.find(x => x.ma === b.dataset.chDoi); App.modal({ tieuDe: c.ten, rong: 'nho', huongDan: 'khoa-ket-noi', than: html`<div class="luoi mot">${o('Địa chỉ', html`<input type="url" name="gia_tri" maxlength="500" autocomplete="off" spellcheck="false" value="${c.gia_tri}">`, { goi: 'Xóa trắng rồi lưu để về giá trị sẵn có' })}${oMk}</div>`, luu: async f => { await api.post('/tt/api/cau-hinh', { ma: c.ma, gia_tri: f.gia_tri, mat_khau: f.mat_khau }); App.toast('Đã lưu'); await taiCh(); } }); });

    const buoc = ma => { const [, , , , ds, nho] = hinh(ma); return html`<ol class="kkn-buoc">${ds.map(b => html`<li>${b}</li>`)}</ol>${nho ? html`<p class="mo">${nho}</p>` : ''}`; };
    const oMk = o('Mật khẩu CRM của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Nhập lại để chắc là bạn' });
    const gui = (h, n, viec, them) => api.post(G, { ma: h.ma, du_an: n.ma, viec, ...them }, { signal: AbortSignal.timeout(60000) });
    on(el, 'click', '[data-cach]', b => { const h = d.ds.find(x => x.ma === b.dataset.cach); App.modal({ tieuDe: `Cách lấy khóa ${h.ten}`, huongDan: 'khoa-ket-noi', rong: 'nho', than: buoc(h.ma) }); });
    on(el, 'click', '[data-viec]', b => {
      const h = d.ds.find(x => x.ma === b.dataset.he), n = h.ds.find(x => x.ma === b.dataset.da), [, , tenO, goi] = hinh(h.ma);
      if (b.dataset.viec === 'thu') { let r; return App.lam(b, async () => { r = await gui(h, n, 'thu'); }).then(ok => ok && App.toast(`${h.ten}, ${n.ten}: ${r.chu}`)); }
      if (b.dataset.viec === 'bo') return App.modal({ tieuDe: `Bỏ khóa ${h.ten}, ${n.ten}`, rong: 'nho', nut: 'Bỏ khóa', than: html`<p>CRM thôi dùng ${h.ten} ở ${n.ten} ngay. Số đã lấy về vẫn còn. Muốn khóa hết hiệu lực hẳn thì xóa cả ở trang bên kia.</p>${oMk}`, luu: async f => { await gui(h, n, 'bo', { mat_khau: f.mat_khau }); App.toast('Đã bỏ khóa'); App.lamMoi(); } });
      App.modal({ tieuDe: `${n.co ? 'Đổi' : 'Dán'} khóa ${h.ten}, ${n.ten}`, huongDan: 'khoa-ket-noi', nut: 'Thử và lưu', than: html`${buoc(h.ma)}<div class="luoi mot">${o(tenO, html`<input type="password" name="khoa" class="o-khoa" autocomplete="off" spellcheck="false" autocapitalize="none" data-1p-ignore data-lpignore="true" maxlength="2000" placeholder="${goi}" required>`, { bat: true, goi: n.co ? 'Khóa mới thử không được thì khóa cũ vẫn dùng tiếp' : 'CRM thử khóa trước, dùng được mới lưu' })}${oMk}</div>`,
        luu: async f => { const r = await gui(h, n, 'luu', { khoa: f.khoa, mat_khau: f.mat_khau }); App.toast(`Đã lưu. ${r.chu}`); App.lamMoi(); } });
    });
  },
});
