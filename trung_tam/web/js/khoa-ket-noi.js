'use strict';
/* Kết nối và khóa (khoa_ket_noi.py): mỗi khóa một dòng, xếp theo bốn nhóm máy chủ đã chia (khoa_xep.py). Thử, đổi, bỏ ngay tại dòng. Khóa đã lưu không bao giờ hiện lại */
const KKN_NHOM = {
  lam: ['Cần làm ngay', 'canh', 'do', 'Hỏng, hết hạn, bị từ chối, hoặc còn không quá 14 ngày.', 'Không khóa nào phải làm gì lúc này.'],
  chay: ['Đang chạy', 'xong', 'la', 'Đang dùng tốt. Giữ nguyên.', 'Chưa có khóa nào đang chạy.'],
  bo: ['Có thể bỏ', 'xoa', 'vang', 'Có khóa nhưng không dùng tới. Bỏ bớt cho đỡ lộ.', 'Không có khóa thừa.'],
  trong: ['Chưa nối', 'khoa', 'xanh', 'Chưa có khóa. Không cần thì cứ để vậy.', 'Mọi kết nối đều đã có khóa.'],
};
App.page('khoa-ket-noi', {
  ten: 'Kết nối và khóa', icon: 'khoa',
  async render(el) {
    const G = '/tt/api/khoa-ket-noi', d = await api.get(G), CAP = { xem_tu_xa: KHOA_XEM, yc_tu_xa: YCD_KHOA, phong_claude: PC_KHOA };
    const hinh = ma => KKN_BUOC[ma] || ['khoa', '#5b6f8c', 'Khóa', '', [], ''];
    /* Một danh sách phẳng: khóa gọi ra ngoài (h: kết nối, n: dự án) và khóa cấp cho máy khác (cap) */
    const ds = [...d.ds.flatMap(h => h.ds.map(n => ({ ...n, h, n, tieu: n.page ? `${h.ten}, ${n.page}` : h.ten, noiO: n.ten, viec: n.viec || h.viec }))), ...d.cap.map(k => ({ ...k, cap: k, h: k, la: true, tieu: k.ten, noiO: 'Trung tâm' }))].map((r, i) => ({ ...r, i }));
    const cua = nhom => ds.filter(r => r.nhom === nhom), giu = ds.length - cua('trong').length;
    const NUT = r => ({ thu: 'Thử', luu: r.co ? 'Đổi khóa' : 'Dán khóa', bo: 'Bỏ', tao: r.het ? 'Đổi khóa' : 'Tạo khóa', sua: 'Xem cách sửa', mo: r.dat && r.co && !r.noi ? 'Mở để bật' : 'Mở chỗ cài' });
    const nutChinh = r => { const lop = r.nhom === 'lam' ? 'nut be chinh' : 'nut be', ten = NUT(r)[r.nut]; return !ten ? '' : r.nut === 'mo' ? html`<a class="${lop}" href="${r.duong}">${ten}</a>` : html`<button type="button" class="${lop}" data-viec="${r.nut}" data-i="${r.i}">${ten}</button>`; };
    const them = r => { const t = NUT(r); return r.la ? [['tao', 'khoa', t.tao], r.het && ['bo', 'xoa', 'Bỏ', true]] : [r.dat && r.co && ['thu', 'lap', t.thu], r.dat && ['luu', 'khoa', t.luu], r.duong && ['mo', 'caidat', t.mo], KKN_BUOC[r.h.ma] && ['cach', 'tim', 'Cách lấy khóa'], r.dat && r.co && ['bo', 'xoa', 'Bỏ', true]]; };
    const cacMuc = r => them(r).filter(m => m && m[0] !== r.nut);
    const luc = v => v ? html`<span data-kkn-luc="${v}" title="${fmt.gio(v)}">${kknLau(v, d.luc)}</span>` : 'Chưa có số';
    const han = r => !r.han ? html`<small>Bên kia không báo hạn cho CRM</small>` : r.tt === 'Đã hết hạn' || r.han.con < 0 ? html`Hết hạn ${fmt.ngay(r.han.ngay)}` : html`Còn ${r.han.con} ngày <small>tới ${fmt.ngay(r.han.ngay)}</small>`;
    const cau = r => r.nhom === 'lam' ? html`<p class="kkn-cau">${r.ct && r.ct !== r.tt ? `${r.ct.replace(/\.$/, '')}. ` : ''}<b>${r.can_lam}</b></p>` : r.ly_do && r.nhom !== 'trong' ? html`<p class="kkn-cau">${r.ly_do}.</p>` : '';
    const mau = r => r.nhom === 'lam' ? r.muc === 'canh' && (!r.vuong || r.vuong.la) ? 'chu-y' : 'xau' : r.nhom === 'chay' ? 'tot' : '';
    const dong = r => { const [ic, nen] = hinh(r.h.ma); return html`<li class="kkn-k kkn-nh-${r.nhom}" data-khoa="${r.la ? r.ma : ''}">
      <div class="kkn-ai"><i style="background:${nen}">${icon(ic)}</i><div><b>${r.tieu}</b><small>${r.noiO}${r.duoi ? `, đuôi ${r.duoi}` : ''}</small><small>${r.chieu === 'vao' ? 'Máy khác gọi vào CRM' : 'CRM gọi ra ngoài'}</small></div></div>
      <div class="kkn-de"><p><small>Dùng để</small>${r.viec}</p>${cau(r)}${r.mat ? html`<p class="kkn-mat">Bỏ thì: ${r.mat}.</p>` : ''}</div>
      <div class="kkn-tt"><span class="tt ${mau(r)}">${r.tt}</span></div>
      ${r.nhom === 'trong' ? '' : html`<p class="kkn-o"><small>Chạy lần cuối</small><span data-chay="${r.la ? r.ma : ''}">${luc(r.chay)}</span></p><p class="kkn-o"><small>Hạn</small>${han(r)}</p>`}
      <div class="kkn-nut">${nutChinh(r)}${cacMuc(r).length ? html`<button type="button" class="nut-icon" data-them="${r.i}" aria-haspopup="menu" aria-label="Việc khác với ${r.tieu}, ${r.noiO}" title="Việc khác">${icon('ba_cham')}</button>` : ''}</div>
      ${r.la ? html`<div data-cap="${r.ma}" hidden></div><details class="kkn-o-dau" ${r.noi.length ? '' : 'hidden'}><summary>${r.het ? 'Nơi đang dùng khóa này' : 'Máy đang gọi vào'}</summary><div data-noi="${r.ma}"></div><p class="mo">Tên máy, tài khoản do máy gọi tự khai.</p></details>` : ''}</li>`; };
    ve(el, html`<div class="dau"><div><h1>Kết nối và khóa</h1><p>CRM đang giữ ${giu} khóa. ${cua('lam').length ? `${cua('lam').length} khóa cần làm ngay.` : 'Không khóa nào phải làm gì lúc này.'}</p></div><div class="kkn-lay"><small>Cập nhật lúc <span data-noi-luc>${d.luc.slice(11, 16)}</span></small><button type="button" class="nut be" data-noi-lai>Lấy trạng thái mới</button></div></div>
      <div class="dai-so kkn-so">${Object.entries(KKN_NHOM).map(([ma, [ten, ic, m]]) => html`<button type="button" class="o-so" data-toi="${ma}"><i class="o-icon ${ma === 'lam' && !cua(ma).length ? 'xam' : m}">${icon(ic)}</i><span class="ten">${ten}</span><b class="so">${cua(ma).length}</b></button>`)}</div>
      <div data-kkn-dau></div>${d.tat.length ? html`<p class="nhac vang kkn-giu">${icon('canh')}<span>${d.tat.join(', ')} chưa trả lời nên chưa hiện khóa, chưa tính vào bốn số trên. Mở lại dự án rồi bấm Lấy trạng thái mới.</span></p>` : ''}
      ${Object.entries(KKN_NHOM).map(([ma, [ten, , , mo, rong]]) => html`<details class="khoi kkn-nhom" data-nhom="${ma}" ${ma === 'trong' ? '' : 'open'}><summary><h2>${ten} <span class="so">${cua(ma).length}</span></h2><small>${mo}</small>${icon('xuong')}</summary>${cua(ma).length ? html`<ul>${cua(ma).map(dong)}</ul>` : html`<p class="mo kkn-rong">${rong}</p>`}</details>`)}
      <p class="nhac kkn-giu" data-giu>${icon('khoa')}<span>Khóa nằm trên máy chủ, đã lưu là không ai xem lại được. Đừng gửi khóa qua chat, Zalo, email. Nghi lộ thì đổi ngay ở đây rồi xóa khóa cũ ở trang bên kia.</span></p>
      ${d.cap.length ? html`<section class="khoi kkn-the"><h2>Thông số phần mềm</h2><p class="mo">Địa chỉ CRM dùng khi chạy. Đổi ở đây, không phải sửa mã.</p><ul data-ch></ul></section>` : ''}`);
    d.cap.forEach(k => veKhoaXem($(`[data-cap="${k.ma}"]`, el), CAP[k.ma]));
    on(el, 'click', '[data-toi]', b => { const n = $(`[data-nhom="${b.dataset.toi}"]`, el); n.open = true; kknToi(n); $('summary', n).focus({ preventScroll: true }); });
    on(el, 'click', '[data-noi-lai]', b => App.lam(b, () => App.lamMoi()));
    el.addEventListener('khoa-doi', () => App.lamMoi()); /* vừa tạo hoặc bỏ khóa CRM cấp: dòng có thể đã sang nhóm khác */

    /* Nơi đang dùng từng khóa: hỏi lại 20 giây một lần khi đang mở màn. Không đổi thì không vẽ lại, khỏi đóng phần đang đọc. Khóa sang nhóm khác thì lấy lại cả màn, trừ khi đang mở hộp */
    const cu = {}, xep = k => [k.nhom, k.tt, k.can_lam, k.het].join('|'), dau = Object.fromEntries(d.cap.map(k => [k.ma, xep(k)]));
    const veNoi = r => {
      if (r.cap.some(k => dau[k.ma] !== xep(k)) && !$('dialog[open]')) return App.lamMoi();
      let doi = false;
      for (const k of r.cap) { const v = JSON.stringify([k.noi, k.vuong, k.co]), o = $(`[data-noi="${k.ma}"]`, el); if (cu[k.ma] !== v) { cu[k.ma] = v; ve(o, kknNoi(k, r.luc)); o.closest('details').hidden = !k.noi.length; doi = true; } const oLuc = $(`[data-chay="${k.ma}"]`, el); if (oLuc) ve(oLuc, luc(k.chay)); } /* chưa có khóa thì dòng không có ô này */
      if (doi) ve($('[data-kkn-dau]', el), kknDau(r.cap.filter(k => k.nhom === 'lam')));
      for (const s of $$('[data-kkn-luc]', el)) s.textContent = kknLau(s.dataset.kknLuc, r.luc);
      $('[data-noi-luc]', el).textContent = r.luc.slice(11, 16);
    };
    if (d.cap.length) { veNoi(d); kknThu(el); const hen = setInterval(() => { if (!el.isConnected || !$('[data-noi-luc]', el)) return clearInterval(hen); if (!document.hidden) api.get(G + '/noi').then(veNoi).catch(() => {}); }, 20000); }

    /* Thông số phần mềm (cau_hinh.py): chỉ người duyệt bản, cùng người thấy khóa CRM cấp */
    const oCh = $('[data-ch]', el); let ch = [];
    const taiCh = async () => { ch = (await api.get('/tt/api/cau-hinh')).ds; ve(oCh, html`${ch.map(c => html`<li><div><b>${c.ten}</b><small>${c.viec}. ${c.gia_tri}${c.da_doi ? ', đã đổi' : ''}</small></div><span class="kkn-nut"><a class="nut be" href="${c.gia_tri}" target="_blank" rel="noopener noreferrer">Mở</a><button type="button" class="nut be" data-ch-doi="${c.ma}">Đổi</button></span></li>`)}`); };
    if (oCh) taiCh().catch(e => ve(oCh, html`<li class="mo">${e.message}</li>`));
    on(el, 'click', '[data-ch-doi]', b => { const c = ch.find(x => x.ma === b.dataset.chDoi); App.modal({ tieuDe: c.ten, rong: 'nho', huongDan: 'khoa-ket-noi', than: html`<div class="luoi mot">${o('Địa chỉ', html`<input type="url" name="gia_tri" maxlength="500" autocomplete="off" spellcheck="false" value="${c.gia_tri}">`, { goi: 'Xóa trắng rồi lưu để về giá trị sẵn có' })}${oMk}</div>`, luu: async f => { await api.post('/tt/api/cau-hinh', { ma: c.ma, gia_tri: f.gia_tri, mat_khau: f.mat_khau }); App.toast('Đã lưu'); await taiCh(); } }); });

    const buoc = ma => { const [, , , , ds, nho] = hinh(ma); return html`<ol class="kkn-buoc">${ds.map(b => html`<li>${b}</li>`)}</ol>${nho ? html`<p class="mo">${nho}</p>` : ''}`; };
    const oMk = o('Mật khẩu CRM của bạn', html`<input type="password" name="mat_khau" autocomplete="current-password" maxlength="200" required>`, { bat: true, goi: 'Nhập lại để chắc là bạn' });
    const gui = (h, n, viec, them) => api.post(G, { ma: h.ma, du_an: n.ma, viec, ...them }, { signal: AbortSignal.timeout(60000) });
    const lam = (r, viec, b) => {
      const { h, n } = r, [, , tenO, goi] = hinh(h.ma);
      if (viec === 'mo') { location.href = r.duong; return; }
      if (viec === 'sua') { const o = $('.kkn-o-dau', b.closest('li')); o.open = true; return kknToi(o); }
      if (r.la) return $(`[data-cap="${r.ma}"] [data-${viec}]`, el)?.click(); /* hộp tạo, bỏ khóa CRM cấp nằm ở xem-tu-xa.js */
      if (viec === 'cach') return App.modal({ tieuDe: `Cách lấy khóa ${h.ten}`, huongDan: 'khoa-ket-noi', rong: 'nho', than: buoc(h.ma) });
      if (viec === 'thu') { let kq; return App.lam(b, async () => { kq = await gui(h, n, 'thu'); }).then(ok => { if (ok) { App.toast(`${h.ten}, ${n.ten}: ${kq.chu}`); if (r.nhom === 'lam') App.lamMoi(); } }); }
      if (viec === 'bo') return App.modal({ tieuDe: `Bỏ khóa ${h.ten}, ${n.ten}`, rong: 'nho', nut: 'Bỏ khóa', than: html`<p>CRM thôi dùng ${h.ten} ở ${n.ten} ngay. Bỏ thì: ${r.mat}. Muốn khóa hết hiệu lực hẳn thì xóa cả ở trang bên kia.</p>${oMk}`, luu: async f => { await gui(h, n, 'bo', { mat_khau: f.mat_khau }); App.toast('Đã bỏ khóa'); App.lamMoi(); } });
      App.modal({ tieuDe: `${n.co ? 'Đổi' : 'Dán'} khóa ${h.ten}, ${n.ten}`, huongDan: 'khoa-ket-noi', nut: 'Thử và lưu', than: html`${n.co && n.doi ? html`<p class="mo">${n.doi.ai || 'Tài khoản đã xóa'} đổi khóa này ${kknLau(n.doi.luc, d.luc)}.</p>` : ''}${buoc(h.ma)}<div class="luoi mot">${o(tenO, html`<input type="password" name="khoa" class="o-khoa" autocomplete="off" spellcheck="false" autocapitalize="none" data-1p-ignore data-lpignore="true" maxlength="2000" placeholder="${goi}" required>`, { bat: true, goi: n.co ? 'Khóa mới thử không được thì khóa cũ vẫn dùng tiếp' : 'CRM thử khóa trước, dùng được mới lưu' })}${oMk}</div>`,
        luu: async f => { const kq = await gui(h, n, 'luu', { khoa: f.khoa, mat_khau: f.mat_khau }); App.toast(`Đã lưu. ${kq.chu}`); App.lamMoi(); } });
    };
    on(el, 'click', '[data-viec]', b => lam(ds[b.dataset.i], b.dataset.viec, b));
    on(el, 'click', '[data-them]', b => { const r = ds[b.dataset.them]; App.menu(b, cacMuc(r).map(([viec, ic, ten, do_]) => ({ ten, icon: ic, do: do_, lam: () => lam(r, viec, b) }))); });
  },
});
