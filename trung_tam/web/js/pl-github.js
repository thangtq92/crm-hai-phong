'use strict';
/* Thẻ Luồng GitHub của Phòng phát triển hệ thống: ai vừa đẩy gì, GitHub kiểm tới đâu, phần nào vào bản chính, máy chủ thật nhận bản nào. Số từ pl_github.py, tự đổi bằng plHoi, hình ở pl-github-canh.js */
const GHU = '/tt/api/phong-lap-trinh/github', GH_VUA = 10, GH_BUOC = 1600; /* phút còn vẽ hạt chạy sau khi việc xảy ra; mili giây mỗi bước khi chạy lại */
const GH_LOAI = { day: ['Gửi lên', '#ffb45c', '#c06a10', 'dang'], dat: ['Kiểm đạt', '#35b58a', '#1d8a63', 'tot'], hong: ['Kiểm hỏng', '#ef5148', '#cf3029', 'xau'], ghep: ['Vào bản chính', '#5d9bf0', '#2f62b5', 'xanh'], len: ['Máy chủ nhận', '#7fe0b8', '#1d8a63', 'moi'] };
const GH_MAY = { yen: 'Đang chạy bình thường', dang_len: 'Đang đưa bản mới lên', vuong: 'Đang vướng', cho_duyet: 'Có bản mới chờ duyệt' };
const ghCau = v => v.loai === 'len' ? v.chu : v.loai === 'ghep' ? v.chu || 'Bản chính vừa đổi' : `${ghTen(v.nhanh)}${v.chu ? ': ' + v.chu : ''}`;
const veGitHub = async (el, q) => {
  let d = await api.get(GHU), moc = { sv: Date.parse(d.luc), may: Date.now() }, S = null, chay = 0, buoc = null, hen = 0;
  const ma = GH_CANH[q.canh] ? q.canh : GH_CANH[nho.lay('gh_canh')] ? nho.lay('gh_canh') : 'cang', C = GH_CANH[ma], im = matchMedia('(prefers-reduced-motion: reduce)').matches;
  ve(el, html`${plThe('phong-lap-trinh', 'github')}<div class="dau"><div><h1>Luồng vận hành trên GitHub</h1><p data-gh-luc></p></div><a class="nut" href="${d.kho}/actions" target="_blank" rel="noopener">${icon('dich')}<span>Mở GitHub</span></a></div>
    <ul class="gh-tom" data-gh-tom></ul>
    <section class="khoi c5"><div class="c5-dau"><div class="tab" role="group" aria-label="Bối cảnh">${Object.entries(GH_CANH).map(([k, c]) => html`<button type="button" data-gh-canh="${k}" aria-pressed="${k === ma}">${c.ten}</button>`)}</div><p class="mo">${C.ta}</p></div>
      <div class="c5-khung ${C.chuToi ? 'c5-sang' : ''}" style="background:${C.nen}"><canvas tabindex="0" role="img" aria-label="${C.ten}: đường đi của việc từ tài khoản lên GitHub rồi tới máy chủ thật. Bảng bên dưới có đủ thông tin. Dùng phím mũi tên để xoay, cộng trừ để phóng."></canvas><div class="c5-nhan" aria-hidden="true"></div>
        <div class="c5-nut"><button type="button" data-c5="gan" aria-label="Lại gần">${icon('them')}</button><button type="button" data-c5="xa" aria-label="Ra xa"><span aria-hidden="true">−</span></button><button type="button" data-c5="xoay" aria-label="Tự xoay" aria-pressed="${!im}">${icon('lap')}</button><button type="button" data-c5="dau" aria-label="Về góc nhìn đầu">${icon('lui')}</button></div>
        <ul class="c5-chu">${['moi', 'dang', 'dat', 'hong', 'gop'].map(k => html`<li><i style="background:${GH_TT[k][1]}"></i>${GH_TT[k][0]}</li>`)}</ul></div>
      <div class="gh-lai"><button type="button" class="nut" data-gh-lai></button><p data-gh-dang aria-live="polite"></p></div>
      <div class="c5-tin" data-c5-tin aria-live="polite"></div></section>
    <div class="gh-hai"><section class="khoi"><div class="khoi-dau"><h2>Vừa xảy ra</h2></div><ol class="gh-vua" data-gh-vua></ol></section>
      <section class="khoi"><div class="khoi-dau"><h2>Từng phần việc</h2></div><div data-gh-bang></div></section></div>`);
  const dong = () => { const nay = moc.sv + Date.now() - moc.may, ra = buoc ? [] : d.vua.filter(v => nay - Date.parse(v.luc) < GH_VUA * 6e4).slice(0, 8);
    const ds = (buoc ? [buoc] : ra).map(v => ({ tu: v.tu, den: v.den, mau: GH_LOAI[v.loai][1], mauDam: GH_LOAI[v.loai][2], nhip: buoc ? .55 : .3 }));
    if (!buoc) { d.nhanh.filter(n => n.tt === 'dang' && !ra.some(v => v.tu === n.id)).forEach(n => ds.push({ tu: n.id, den: 'kiem', mau: GH_TT.dang[1], mauDam: '#c06a10' })); if (d.may.tt === 'dang_len') ds.push({ tu: 'chinh', den: 'may', mau: GH_LOAI.len[1], mauDam: GH_LOAI.len[2] }); }
    return ds; };
  const tin = (o, chon) => {
    const c = chon?.nut, n = d.nhanh.find(x => x.id === c), tk = d.tk.find(x => x.id === c), so = k => d.nhanh.filter(x => x.tk === tk?.ma && x.tt === k).length;
    if (n) return ve(o, html`<p><b>${ghTen(n.ma)}</b> <span class="tt ${{ dat: 'tot', hong: 'xau', dang: 'chu-y', gop: 'xanh' }[n.tt] || ''}">${GH_TT[n.tt][0]}</span><br>${d.tk.find(t => t.ma === n.tk).ten} đẩy lúc ${fmt.gio(n.luc)}.${n.chu ? ` ${n.chu}.` : ''}${n.hon ? ` Hơn bản chính ${fmt.so(n.hon)} lần sửa` + (n.kem ? `, chưa lấy ${fmt.so(n.kem)} lần sửa mới của bản chính.` : ', đã lấy đủ bản chính mới nhất.') : ''}</p><a class="nut be" href="${d.kho}/tree/viec/${n.ma}" target="_blank" rel="noopener">Xem trên GitHub</a>`);
    if (tk) return ve(o, html`<p><b>${tk.ten} (${tk.ma})</b><br>${d.nhanh.some(x => x.tk === tk.ma) ? `Đang kiểm ${so('dang')}, kiểm đạt ${so('dat')}, kiểm hỏng ${so('hong')}, đã vào bản chính ${so('gop')}.` : 'Không đẩy phần nào trong 3 ngày qua.'}</p>`);
    if (c === 'kiem') return ve(o, html`<p><b>GitHub kiểm</b><br>${d.kiem ? `Đang kiểm ${d.kiem} phần việc.` : 'Đang rảnh, không có phần nào phải kiểm.'}</p>`);
    if (c === 'chinh') return ve(o, html`<p><b>Bản chính</b> <span class="tt ${d.chinh.du ? 'tot' : 'chu-y'}">${d.chinh.du ? 'Đã kiểm đủ' : 'Chưa có dấu kiểm đủ'}</span><br>${d.chinh.chu ? `${d.chinh.chu}. ` : ''}${d.chinh.luc ? `Đổi lúc ${fmt.gio(d.chinh.luc)}.` : ''}</p>`);
    if (c === 'may') return ve(o, html`<p><b>Máy chủ thật</b> <span class="tt ${d.may.tt === 'vuong' ? 'xau' : d.may.tt === 'yen' ? 'tot' : 'chu-y'}">${GH_MAY[d.may.tt]}</span><br>${ghMay()}${d.may.vuong ? ` ${d.may.vuong}` : ''}</p><a class="nut be" href="#suc-khoe?the=golive">Lịch sử Golive</a>`);
    ve(o, html`<p class="mo">Bấm vào một vật để xem nó là gì và nối với đâu. Hạt sáng là việc xảy ra trong ${GH_VUA} phút qua hoặc đang chạy; không có hạt nghĩa là đang yên.</p>`);
  };
  const ghMay = () => `${d.may.ban ? `Đang chạy bản ${d.may.ban}${d.may.luc ? `, lên lúc ${fmt.gio(d.may.luc)}` : ''}. ` : ''}${!d.may.ma ? '' : d.may.khop ? 'Đúng bằng bản chính trên GitHub.' : 'Khác bản chính trên GitHub: có phần chưa lên.'}`;
  const nut = () => { const b = $('[data-gh-lai]', el), n = lai().length; b.disabled = !n && !chay; ve(b, html`${icon(chay ? 'xoa' : 'lap')}<span>${chay ? 'Dừng' : 'Chạy lại 24 giờ qua'}</span>`); if (!chay) ve($('[data-gh-dang]', el), html`<span class="mo">${n ? `${n} việc trong 24 giờ, xem lại theo đúng thứ tự đã xảy ra.` : 'Không có việc nào trong 24 giờ qua.'}</span>`); };
  const lai = () => d.vua.filter(v => moc.sv + Date.now() - moc.may - Date.parse(v.luc) < 864e5).reverse();
  const veSo = () => {
    const gop = d.nhanh.filter(n => n.tt === 'gop'), ds = [...d.nhanh.filter(n => n.tt !== 'gop'), ...gop.slice(0, 5)], con = gop.length - 5; /* phần đã xong chỉ kê vài dòng, đủ hết ở trên hình */
    const dem = k => d.nhanh.filter(n => n.tt === k).length;
    plVa($('[data-gh-tom]', el), html`<li><small>Đang kiểm</small><b class="so">${d.kiem}</b></li><li><small>Đạt, chờ vào bản chính</small><b class="so">${dem('dat')}</b></li><li class="${dem('hong') ? 'xau' : ''}"><small>Kiểm hỏng</small><b class="so">${dem('hong')}</b></li><li><small>Đã vào bản chính, 24 giờ</small><b class="so">${dem('gop')}</b></li><li class="${d.may.tt === 'vuong' ? 'xau' : ''}"><small>Máy chủ thật</small><b>${d.may.ban ? `Bản ${d.may.ban}` : 'Chưa rõ'}</b><em>${d.may.ma ? d.may.khop ? 'Đúng bản chính' : 'Còn phần chưa lên' : GH_MAY[d.may.tt]}</em></li>`);
    plVa($('[data-gh-vua]', el), d.vua.length ? html`${d.vua.slice(0, 10).map(v => html`<li><span class="tt ${GH_LOAI[v.loai][3]}">${GH_LOAI[v.loai][0]}</span><p>${v.loai === 'day' ? html`<b>${v.nhanh.slice(0, 2)}</b> ` : ''}${ghGon(ghCau(v), 110)}</p><time class="mo so" datetime="${v.luc}">${fmt.gio(v.luc)}</time></li>`)}` : html`<li class="mo">Chưa có việc nào trong 3 ngày qua.</li>`);
    plVa($('[data-gh-bang]', el), d.nhanh.length ? html`<div class="bang the"><table><thead><tr><th>Phần việc</th><th>Tình trạng</th><th>Đẩy lúc</th><th>So với bản chính</th></tr></thead><tbody>${ds.map(n => html`<tr><td class="dau-the"><button type="button" class="gh-ten" data-gh-chon="${n.id}"><b>${ghTen(n.ma)}</b><small class="mo">${d.tk.find(t => t.ma === n.tk).ten} (${n.tk})</small></button></td><td data-nhan="Tình trạng"><span class="tt ${{ dat: 'tot', hong: 'xau', dang: 'chu-y', gop: 'xanh' }[n.tt] || ''}">${GH_TT[n.tt][0]}</span></td><td data-nhan="Đẩy lúc" class="so">${fmt.gio(n.luc)}</td><td data-nhan="So với bản chính">${n.tt === 'gop' ? 'Đã vào đủ' : n.hon == null ? 'Chưa so' : n.kem ? `Phải lấy thêm ${fmt.so(n.kem)} lần sửa` : 'Đã lấy đủ'}</td></tr>`)}</tbody></table></div>${con > 0 ? html`<p class="mo">Còn ${con} phần đã vào bản chính trong 24 giờ, xem ở hình phía trên.</p>` : ''}` : trong(d.doc ? 'Không có phần việc nào trong 3 ngày qua' : 'Chưa đọc GitHub lần nào', d.doc ? 'Có tài khoản đẩy phần mới lên thì hiện ở đây sau chừng 15 giây.' : 'Máy chủ thật tự đọc sau vài giây. Máy chạy thử thì không tự gọi ra ngoài.'));
    nut();
  };
  const luc = (tot, g) => { const o = $('[data-gh-luc]', el); if (!o) return; o.classList.toggle('mat', !tot || !!d.loi); o.textContent = !tot ? `Mất kết nối tới CRM, số lúc ${g.toTimeString().slice(0, 5)}` : d.loi ? `${d.loi}. ${d.doc ? `Đang xem số lúc ${fmt.gio(d.doc)}` : ''}` : d.doc ? `Đọc GitHub lúc ${d.doc.slice(11, 19)}, tự đọc lại 15 giây một lần${d.kiem_luc ? `. Kết quả kiểm lấy lúc ${d.kiem_luc.slice(11, 16)}` : ''}` : 'Chưa đọc GitHub lần nào'; };
  const dung = () => { clearTimeout(hen); chay = 0; buoc = null; S?.dung(); nut(); };
  const di = ds => { if (!el.isConnected) return; const v = ds[chay - 1]; if (!v) return dung(); chay++; buoc = v; S?.dung(); ve($('[data-gh-dang]', el), html`<b class="so">${fmt.gio(v.luc)}</b> <span class="tt ${GH_LOAI[v.loai][3]}">${GH_LOAI[v.loai][0]}</span> ${ghGon(ghCau(v), 90)}`); hen = setTimeout(di, GH_BUOC, ds); };
  veSo(); luc(true, new Date());
  S = c5San(el, { lam: chon => C.lam(d, chon, dong()), nhan: canh => canh.nhan, tin });
  on(el, 'click', '[data-gh-canh]', b => { nho.dat('gh_canh', b.dataset.ghCanh); App.diToi('phong-lap-trinh', { the: 'github', canh: b.dataset.ghCanh }); });
  on(el, 'click', '[data-gh-lai]', () => { if (chay) return dung(); const ds = lai(); if (!ds.length) return; S?.chon(null); chay = 1; nut(); di(ds); });
  on(el, 'click', '[data-gh-chon]', b => { if (chay) dung(); S?.chon({ nut: b.dataset.ghChon }); $('.c5-khung', el).scrollIntoView({ block: 'nearest', behavior: im ? 'auto' : 'smooth' }); });
  let hinh = '';
  plHoi(el, GHU + '/nhip', { dau: d.dau, bao: luc, lay: async () => {
    d = (await plDoc(GHU)).d; moc = { sv: Date.parse(d.luc), may: Date.now() }; const v = JSON.stringify([d.nhanh, d.tk, d.may, d.chinh, dong()]); veSo();
    if (S && !chay && v !== hinh) { hinh = v; const c = S.dang()?.nut; if (c?.startsWith('n:') && !d.nhanh.some(n => n.id === c)) S.chon(null); else S.dung(); }
    return d.dau; } });
};
