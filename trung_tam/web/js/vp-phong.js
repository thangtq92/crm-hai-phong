'use strict';
/* Màn Văn phòng, phần 11: mỗi người đang ở phòng nào và phòng nào thì thấy số gì. Phòng đang ở suy từ màn CRM đang mở; không thao tác trên CRM thì ở phòng chờ.
   Số bán hàng chỉ thuộc phòng Sale. Phòng khác có số của phòng đó và việc được giao. Khung màn (vp-khung.js) gọi vào đây. */
(() => {
  const VP = window.VP, gon = v => BD.tienGon(v), so = v => v == null ? '–' : fmt.so(v), ten = id => VP.PHONG.find(p => p.id === id).ten;
  /* Màn nào là việc của phòng nào. Màn không có ở đây (chấm công, thông báo, báo cáo, tổng quan...) thì người đó ngồi ở phòng mình */
  const MAN = Object.fromEntries(Object.entries({
    sale: 'viec khach don cham-lai cham-lai-khach-hang chia-khach lich tien-trinh tin-nhan tro-ly cham-diem khai-thac',
    mkt: 'mkt-noi-dung phong-media mkt-nghien-cuu mkt-quang-cao dao-ads phan-tich ads-pos', vh: 'pos-kho pos-hoan hoan-hang ban-do pos-doi-chieu nhan-vien bang-cong bang-luong', it: 'suc-khoe so-loi dong-bo ket-noi kiem-so nhat-ky cai-dat-ht du-an nhan-su nap-so-lieu',
  }).flatMap(([p, m]) => m.split(' ').map(i => [i, p])));
  const HOP = 6; // chỗ ngồi ở Phòng họp dự án

  /* ds: [{p, co, man}] (man: mã màn đang mở). Ghi p.o là phòng đang ở */
  const xep = ds => { const chat = ds.filter(d => d.co && d.man === 'chat-nb'); for (const { p, co, man } of ds) { const i = chat.findIndex(d => d.p === p); p.o = !co ? 'tra' : i >= 0 && chat.length > 1 ? i < HOP ? 'hop2' : 'hop1' : MAN[man] || p.ph; } };
  const phongCua = p => p._ph ||= new Set([p.ph, ...(p.kiem || []).map(VP.phongCua).filter(Boolean)]), laSale = p => phongCua(p).has('sale');

  /* Con số của phòng, cộng theo dự án đang lọc: [[tên, số đã viết, chữ ngắn trên nhãn phòng]] */
  function soPhong(ph, D, da) {
    const ds = D.du_an.filter((a, i) => da < 0 || i === da).map(a => a.so || {}), ton = ds.map(a => a.ton).filter(Boolean), ads = ds.map(a => a.ads).filter(Boolean), C = D.chung, cong = (d, k) => d.reduce((t, a) => t + (a[k] || 0), 0), kq = [];
    if (ph === 'mkt' && ads.length) { const chi = cong(ads, 'chi'), dt = ads.every(a => a.dt != null) ? cong(ads, 'dt') : null; kq.push(['Đã chi quảng cáo', gon(chi), chi ? `chi ${gon(chi)}` : '']); if (ads.every(a => a.don != null)) kq.push(['Đơn từ quảng cáo', so(cong(ads, 'don'))]); if (chi && dt != null) kq.push(['Doanh thu trên mỗi đồng chi', (dt / chi).toFixed(2).replace('.', ',')]); }
    if (ph === 'vh') { if (ton.length) { const c = cong(ton, 'cho_giao'); kq.push(['Đơn chờ giao', so(c), c ? `${so(c)} chờ giao` : ''], ['Đơn đang giao', so(cong(ton, 'dang_giao'))], ['Sự cố đang xử lý', so(cong(ton, 'su_co'))], ['Đơn chưa thu tiền', so(cong(ton, 'chua_thu'))]); if (cong(ton, 'cho_ck')) kq.push(['Chờ xác nhận chuyển khoản', so(cong(ton, 'cho_ck'))]); } if (C) kq.push(['Đơn từ chờ duyệt', so(C.don_tu)]); }
    if (ph === 'it' && C?.loi != null) kq.push(['Lỗi phần mềm chưa sửa', so(C.loi), C.loi ? `${so(C.loi)} lỗi` : '']);
    if (ph === 'gd' && C) kq.push(['Việc chờ bạn duyệt', so(C.cho_duyet)], ['Đơn từ chờ duyệt', so(C.don_tu), C.don_tu ? `${so(C.don_tu)} chờ duyệt` : '']);
    return kq;
  }
  const viecCua = p => (p.giao?.so || 0) + (p.giao?.chat?.so || 0), treCua = p => (p.giao?.tre || 0) + (p.giao?.chat?.tre || 0), thay = p => p.giao_xong != null; // không được thấy việc của người đó thì để gạch, không viết 0
  const hang = ds => ds.map(([t, v]) => html`<p class="vp-hang"><span>${t}</span><b class="so">${v}</b></p>`);

  /* ---------- Thẻ của người ngoài phòng Sale ---------- */
  const o4 = (p, D) => html`<dl>${D.nay ? html`<div><dt>Việc đang giữ</dt><dd>${thay(p) ? so(viecCua(p)) : '–'}</dd></div><div><dt>Trễ hạn</dt><dd class="${treCua(p) ? 'tre' : ''}">${thay(p) ? so(treCua(p)) : '–'}</dd></div>` : ''}<div><dt>${D.nay ? 'Xong hôm nay' : 'Xong trong ngày'}</dt><dd>${thay(p) ? so(p.giao_xong.nay) : '–'}</dd></div><div><dt>Vào ca</dt><dd>${p.vao || '–'}</dd></div></dl>`;
  function bay(p, thanh) { const x = p.giao_xong; return x ? html`<h4>Việc được giao, 7 ngày</h4>${thanh('Nộp đúng hạn', x.dung, x.han, 'việc tới hạn', null)}${hang([['Đã xong', so(x.bay)], ...(x.thieu ? [['Chờ duyệt, ngày nộp', `Chưa có số (${so(x.thieu)} việc)`]] : [])])}<p class="mo2">Đúng hạn đếm việc người khác giao tới hạn trong 7 ngày, không tính việc tự giao. Đã xong đếm mọi việc xong trong 7 ngày.</p>` : ''; }
  const cuaPhong = (p, D, da) => { const s = soPhong(p.ph, D, da); return s.length ? html`<h4>Số của phòng ${ten(p.ph)}</h4>${hang(s)}` : ''; };
  /* Màn vừa mở trong ngày: chỉ Chủ hệ thống có dữ liệu này */
  const vuaMo = (p, luc, phut) => { const ds = p.man.filter(m => phut(m[0]) <= luc).slice(-5).reverse(); return ds.length ? html`<h4>Vừa mở</h4><ul>${ds.map(m => html`<li><time>${m[0].slice(0, 5)}</time><span>${m[1]}<small>${m[2]}</small></span></li>`)}</ul>` : ''; };

  /* ---------- Thẻ của một phòng ---------- */
  function thePhong(ph, { D, da, N, trangThai, kim }) {
    const m = D.mo_ta[ph] || { mo_ta: '', viec: [] }, s = kim == null ? soPhong(ph, D, da) : [], o = N.filter(p => p.o === ph), nha = N.filter(p => p.ph === ph), nut = (ds, chu) => html`<ul class="vp-ng">${ds.map(p => html`<li><button type="button" data-nguoi="${p.id}">${chuDau(p.ten, '', p)}<span><b>${p.ten}</b><small>${chu(p)}</small></span></button></li>`)}</ul>`;
    const khach = o.filter(p => p.ph !== ph), minh = o.filter(p => p.ph === ph), di = nha.filter(p => p.o !== ph && p.o !== 'tra'), cho = nha.filter(p => p.o === 'tra' && ph !== 'tra'), chung = ph === 'tra' || ph[0] === 'h';
    return html`<h3>${ph === 'tra' ? 'Phòng chờ, không sẵn sàng làm việc' : ph[0] === 'h' ? ten(ph) : `Phòng ${ten(ph)}`}</h3><p>${m.mo_ta}</p>${m.viec.length ? html`<ul class="vp-dau">${m.viec.map(v => html`<li>${v}</li>`)}</ul>` : ''}
      ${s.length ? html`<h4>${D.nay ? 'Số của phòng lúc này' : 'Số của phòng ngày ' + fmt.ngay(D.ngay)}</h4>${hang(s)}` : ''}
      ${chung ? o.length ? html`<h4>${ph === 'tra' ? 'Đang chờ' : 'Đang ở đây'}<em class="so">${o.length}</em></h4>${nut(o, p => `${ten(p.ph)}. ${trangThai(p)}`)}` : html`<p class="mo2">${ph === 'tra' ? 'Mọi người đều đang làm việc.' : 'Lúc này không có ai.'}</p>` : html`
        ${minh.length ? html`<h4>Đang làm ở phòng<em class="so">${minh.length}</em></h4>${nut(minh, trangThai)}` : ''}${khach.length ? html`<h4>Sang phối hợp<em class="so">${khach.length}</em></h4>${nut(khach, p => `${ten(p.ph)}. ${trangThai(p)}`)}` : ''}
        ${di.length ? html`<h4>Đang ở phòng khác<em class="so">${di.length}</em></h4>${nut(di, trangThai)}` : ''}${cho.length ? html`<h4>Chưa sẵn sàng<em class="so">${cho.length}</em></h4>${nut(cho, trangThai)}` : ''}${nha.length + khach.length ? '' : html`<p class="mo2">Phòng này chưa có nhân viên nào trong hồ sơ.</p>`}`}
      ${App.la('chu', 'lanh_dao') ? html`<button type="button" class="bd-v" data-sua-phong="${ph}">Sửa mô tả</button>` : ''}`;
  }
  function suaPhong(ph, D, xong) {
    const m = D.mo_ta[ph], gui = async o => { D.mo_ta = (await api.post('/tt/api/van-phong/phong', { ph, ...o })).phong; xong(); };
    const d = App.modal({ tieuDe: `Mô tả công việc, ${ten(ph)}`, nut: 'Lưu', than: html`${o('Phòng này làm gì', html`<input name="mo_ta" value="${m.mo_ta}" maxlength="200">`, { bat: true })}${o('Đầu việc', html`<textarea name="viec" rows="8">${m.viec.join('\n')}</textarea>`, { goi: 'Mỗi dòng một việc, tối đa 8 dòng' })}${m.sua ? html`<button type="button" class="nut" data-ve-mau>Về mẫu có sẵn</button>` : ''}`,
      luu: async f => { await gui({ mo_ta: f.mo_ta, viec: f.viec.split('\n').map(v => v.trim()).filter(Boolean) }); App.toast('Đã lưu mô tả'); } });
    on(d, 'click', '[data-ve-mau]', b => App.lam(b, async () => { await gui({ mau: true }); d.dong(); }, 'Đã về mẫu có sẵn'));
  }
  /* ---------- Bảng số của phòng khác Sale ---------- */
  const COT = [['giu', 'Việc đang giữ', p => p.giao_xong ? viecCua(p) : null, 1], ['tre', 'Trễ hạn', p => p.giao_xong ? treCua(p) : null, 1], ['nay', 'Xong trong ngày', p => p.giao_xong?.nay], ['bay', 'Xong 7 ngày', p => p.giao_xong?.bay], ['dung', 'Đúng hạn 7 ngày', p => p.giao_xong?.han ? p.giao_xong.dung / p.giao_xong.han : null, 0, v => Math.round(v * 100) + '%']];
  const cot = D => COT.filter(c => D.nay || !c[3]).map(([k, t, gt, , viet]) => ({ k, t, gt, viet: p => { const v = gt(p); return v == null ? '–' : viet ? viet(v) : fmt.so(v); } }));

  VP.P = { ten, xep, laSale, soPhong, viecCua, treCua, thay, o4, bay, cuaPhong, vuaMo, thePhong, suaPhong, cot, hang };
})();
