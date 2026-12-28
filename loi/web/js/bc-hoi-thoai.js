'use strict';
/* Báo cáo Hội thoại: cuộc gọi, tin nhắn, ghi chú, phiếu chấm, sự cố. Số do bc_hoi_thoai.py tính, tệp này chỉ vẽ */
(() => {
  const pt = (a, b) => b ? a / b * 100 : null, chuPt = v => v == null ? '–' : Math.round(v) + '%';
  const tenGon = t => String(t).replace(/\s*\(mẫu\)$/, '');
  const THU = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'];
  /* Lý do chưa mua -> câu tương ứng trong mục Xử lý từ chối của Sổ tay (kich_ban.tu_choi, mục "ly_do" của từng câu) */
  const cachXuLy = ten => (App.meta.kich_ban.tu_choi || []).filter(t => [t.ly_do].flat().includes(ten));
  const MUC_SC = { 'Nặng': 'xau', 'Vừa': 'chu-y', 'Nhẹ': '' };
  const lk = (id, ten) => App.co('khach') ? html`<button type="button" class="bc-hoi-thoai-lk" data-khach="${id}">${tenGon(ten)}</button>` : html`<b>${tenGon(ten)}</b>`;

  App.baoCao('hoi-thoai', {
    ten: 'Hội thoại', quyen: 'bc_hoi_thoai',
    async ve(than, st) {
      const d = await api.get('/api/bao_cao/hoi_thoai', { tu: st.tu, den: st.den, owner: st.owner }), n = d.nay, c = d.truoc, g = d.ghi_chu, g2 = d.ghi_chu_truoc;
      than.classList.add('bc-hoi-thoai');
      if (!n.lan && !d.su_co.length && !d.tieu_chi.so && !d.chu_de.length) { ve(than, html`${st.rong('cuộc gọi hay tin nhắn nào')}<section class="khoi">${trong('Chưa có cuộc gọi hay tin nhắn nào', 'Kết quả ghi sau mỗi lần liên hệ khách sẽ hiện ở đây.')}</section>`); return; }
      const oPt = (ten, a, b, a2, b2, giai) => oSo({ ten, so: chuPt(pt(a, b)), giai, doi: b ? doiKy(pt(a, b), pt(a2, b2), { diem: true }) : '', phu: b ? `${fmt.so(a)}/${fmt.so(b)}` : 'Chưa có' });
      /* Đọc nhanh: lý do cản nhiều nhất, khách nhắc khó chịu chưa có phiếu, tiêu chí yếu nhất */
      const lyDo1 = [...d.ly_do].sort((a, b) => b.khach - a.khach)[0], tc = d.tieu_chi, yeu = tc.so >= 3 ? tc.pt.map((v, i) => ({ v, i })).reduce((m, x) => x.v < m.v ? x : m) : null;
      const ket = BD.ket([d.chua_phieu.length ? { muc: 'xau', chu: `${fmt.so(d.chua_phieu.length)} khách kêu khó chịu chưa có phiếu sự cố`, phu: 'Mở hồ sơ xem lại, cần thì lập phiếu', nut: { 'chua-phieu': '' } } : null,
        lyDo1?.khach >= 5 ? { muc: 'y', chu: `Tập trả lời lý do "${lyDo1.ten}"`, phu: `${fmt.so(lyDo1.khach)} khách nêu, ${fmt.pt(lyDo1.chot, lyDo1.khach)} đã mua. Bấm xem câu trả lời`, nut: { ly: lyDo1.ten } } : null,
        yeu ? { muc: 'y', chu: `Cần luyện: ${App.meta.kich_ban.cham_diem[yeu.i]?.ten || 'tiêu chí ' + (yeu.i + 1)}`, phu: `Chỉ đạt ${chuPt(yeu.v)}, thấp nhất trong ${tc.pt.length} tiêu chí`, href: App.duocVao('cham-diem') ? '#cham-diem' : '' } : null]);
      ve(than, html`<div class="dai-so">
          ${oSo({ ten: 'Lần liên hệ', so: fmt.so(n.lan), chinh: true, doi: doiKy(n.lan, c.lan), phu: `${fmt.so(n.khach)} khách`, giai: 'Cuộc gọi và tin nhắn đã ghi kết quả' })}
          ${oPt('Nói chuyện được', n.noi, n.lan, c.noi, c.lan, 'Lần liên hệ mà khách nói chuyện hoặc hẹn gọi lại')}
          ${oPt('Khách nghe máy', n.nghe, n.goi, c.nghe, c.goi, 'Cuộc gọi có người bắt máy, chia cho mọi cuộc gọi')}
          ${oPt('Ghi chú đủ ý', g.vua + g.dai, g.can, g2.vua + g2.dai, g2.can, `Lần nói chuyện có ghi chú từ ${g.tu_ro} từ trở lên, không kể chữ phần mềm tự thêm`)}
          ${oSo({ ten: 'Khách báo sự cố', so: fmt.so(n.su_co), phu: `Kỳ trước ${fmt.so(c.su_co)}${d.su_co.some(s => s.status === 'Đang xử lý') ? `, ${d.su_co.filter(s => s.status === 'Đang xử lý').length} đang xử lý` : ''}`, giai: 'Phiếu sự cố lập trong kỳ' })}</div>
        ${ket}<div class="o-luoi">
          <section class="khoi r12"><div class="khoi-dau">${BD.tieu(`Liên hệ ${st.tu === st.den ? 'trong ngày' : d.buoc === 7 ? 'theo tuần' : 'theo ngày'}`)}<div data-cg></div></div><div data-ve-ngay></div></section>
          <section class="khoi r7"><div class="khoi-dau">${BD.tieu('Giờ nào dễ gặp khách')}<div class="tab" role="group" aria-label="Xem số"><button type="button" data-gio="nghe" aria-pressed="true">Nghe máy</button><button type="button" data-gio="lan" aria-pressed="false">Số lần</button></div></div><div data-ve-gio></div></section>
          <section class="khoi r5"><div class="khoi-dau">${BD.tieu('Kết quả')}${chon('kenh', [...new Set(d.kenh.map(k => k.kenh))], '', { rong: 'Tất cả kênh', nhan: 'Kênh' })}</div><div data-ve-kq></div></section>
          <section class="khoi r7"><div class="khoi-dau">${BD.tieu('Lý do khách chần chừ')}<div class="chu-giai"><span><i class="mau bc-hoi-thoai-da"></i>Đã mua</span><span><i class="mau bc-hoi-thoai-chua"></i>Chưa mua</span></div></div><div data-ve-ly></div></section>
          <section class="khoi r5"><div class="khoi-dau">${BD.tieu('Khách hay nhắc')}<small>Đếm trong ghi chú</small></div><div data-ve-cd></div></section>
          <section class="khoi r6"><div class="khoi-dau">${BD.tieu('Tiêu chí hay mất điểm')}${d.tieu_chi.so ? html`<small>${fmt.so(d.tieu_chi.so)} phiếu${d.tieu_chi.so < 3 ? ', còn ít' : ''}</small>` : ''}</div>${tieuChi(d.tieu_chi)}</section>
          <section class="khoi r6">${BD.tieu('Ghi chú sau khi nói chuyện')}${ghiChu(d)}</section>
          <section class="khoi r12">${BD.tieu('Sự cố khách nhắc tới')}${d.chua_phieu.length ? html`<button type="button" class="nhac vang bc-hoi-thoai-nhac" data-chua-phieu>${icon('canh')}<span><b>${fmt.so(d.chua_phieu.length)} khách</b> nhắc khó chịu, kích ứng trong ghi chú mà chưa có phiếu sự cố</span>${icon('phai')}</button>` : ''}<div data-ve-sc></div></section></div>`);

      /* Biểu đồ chính */
      const loat = [{ ten: 'Nói chuyện được', so: d.theo_ngay.map(x => x.noi) }, { ten: 'Chưa nói chuyện được', so: d.theo_ngay.map(x => x.lan - x.noi), mau: 'var(--m0)' }], bd = { nhan: d.theo_ngay.map(x => fmt.ngayNgan(x.tu)), loat, dang: 'so', chong: true, cao: 230 }, o = $('[data-ve-ngay]', than);
      if (st.tu === st.den) ve(o, n.lan ? BD.ty(loat.map(l => ({ ten: l.ten, so: l.so[0], mau: l.mau }))) : html`<p class="mo">Chưa có lần liên hệ nào.</p>`); /* một ngày thì biểu đồ chỉ có một cột */
      else { ve($('[data-cg]', than), BD.chuGiai(loat)); ve(o, html`<div></div>${BD.bangSo({ ...bd, dau: d.buoc === 7 ? 'Tuần từ' : 'Ngày' })}`); BD.cot(o.firstElementChild, bd); }

      veGio(than, d.gio, 'nghe');
      on(than, 'click', '[data-gio]', b => { $$('[data-gio]', than).forEach(x => x.setAttribute('aria-pressed', String(x === b))); veGio(than, d.gio, b.dataset.gio); });

      const ketQua = kenh => {
        const kq = {}; for (const k of d.kenh) if (!kenh || k.kenh === kenh) kq[k.kq] = (kq[k.kq] || 0) + k.n;
        const ds = Object.entries(kq).sort((a, b) => b[1] - a[1]), t = ds.reduce((a, x) => a + x[1], 0);
        ve($('[data-ve-kq]', than), ds.length ? Hinh.chia(ds.map(([ten, so]) => ({ ten, so, phu: fmt.pt(so, t) }))) : html`<p class="mo">Chưa có.</p>`);
      };
      ketQua(''); on(than, 'change', '[name=kenh]', s => ketQua(s.value));

      const ly = $('[data-ve-ly]', than), maxLy = Math.max(0, ...d.ly_do.map(x => x.khach));
      if (d.ly_do.length) App.chiaTrang(ly, d.ly_do, tr => html`<ul class="bc-hoi-thoai-ds">${tr.map(x => html`<li><button type="button" data-ly="${x.ten}"><span class="ten cat">${x.ten}</span><span class="bc-vach hai" aria-hidden="true"><i style="width:${BD.phan(x.khach, maxLy).toFixed(1)}%"><i style="width:${BD.phan(x.chot, x.khach).toFixed(1)}%"></i></i></span><b class="so">${fmt.so(x.khach)}<small> khách</small></b><small class="so phu" title="${fmt.so(x.chot)}/${fmt.so(x.khach)} khách đã có đơn">${fmt.pt(x.chot, x.khach)} đã mua</small></button></li>`)}</ul>
        ${d.chua_ghi_ly_do ? html`<p class="mo nho-chu">Còn ${fmt.so(d.chua_ghi_ly_do)} khách chưa mua mà chưa ghi lý do.</p>` : ''}`);
      else ve(ly, html`<p class="mo">${d.chua_ghi_ly_do ? `${fmt.so(d.chua_ghi_ly_do)} khách chưa mua nhưng chưa ai ghi lý do.` : 'Chưa có lý do nào được ghi.'}</p>`);
      on(than, 'click', '[data-ly]', b => moLyDo(d.ly_do.find(x => x.ten === b.dataset.ly)));

      const cd = $('[data-ve-cd]', than), maxCd = Math.max(0, ...d.chu_de.map(x => x.khach));
      if (d.chu_de.length) ve(cd, html`<div class="bc-hoi-thoai-the">${d.chu_de.map(x => html`<button type="button" data-cd="${x.ten}" style="--k:${(x.khach / maxCd).toFixed(3)}" title="${fmt.so(x.khach)} khách, kỳ trước ${fmt.so(x.truoc)}">${x.ten} <b class="so">${fmt.so(x.khach)}</b></button>`)}</div><p class="mo nho-chu">Chữ càng to càng nhiều khách nhắc. Bấm để xem ghi chú.</p>`);
      else ve(cd, html`<p class="mo">Ghi chú trong kỳ chưa nhắc tới chủ đề nào.</p>`);
      on(than, 'click', '[data-cd]', b => { const x = d.chu_de.find(y => y.ten === b.dataset.cd); moGhiChu(x.ten, x.vi_du, x.vi_du.length ? `${fmt.so(x.khach)} khách, kỳ trước ${fmt.so(x.truoc)}. Ghi chú gần đây:` : `${fmt.so(x.khach)} khách, kỳ trước ${fmt.so(x.truoc)}. Các khách này đã chuyển cho người khác.`); });

      if (d.nv.length > 1 && g.can) App.chiaTrang($('[data-ve-nv]', than), d.nv, tr => html`<div class="bang bc-hoi-thoai-nv"><table><thead><tr><th>Nhân viên</th><th class="phai-chu">Liên hệ</th><th class="phai-chu">Nói chuyện được</th><th class="phai-chu">Ghi đủ ý</th></tr></thead><tbody>${tr.map(n => html`<tr><td><div class="co-dd">${ddNV(n.id)}<span class="cat">${tenGon(n.name)}</span></div></td><td class="phai-chu so">${fmt.so(n.lan)}</td><td class="phai-chu so">${chuPt(pt(n.noi, n.lan))}</td><td class="phai-chu so">${chuPt(pt(n.ghi_ro, n.ghi_can))}</td></tr>`)}</tbody></table></div>`);
      const sc = $('[data-ve-sc]', than);
      if (d.su_co.length) App.chiaTrang(sc, d.su_co, tr => html`<div class="bang the bc-hoi-thoai-sc"><table><thead><tr><th>Khách</th><th>Sản phẩm</th><th>Khách nói</th><th>Mức</th><th>Ngày</th><th>Trạng thái</th></tr></thead><tbody>${tr.map(s => html`<tr><td class="dau-the">${lk(s.customer_id, s.name)}</td><td data-nhan="Sản phẩm">${s.product}</td>
        <td class="ca-dong">${s.description}</td><td data-nhan="Mức"><span class="tt ${MUC_SC[s.severity] || ''}">${s.severity}</span></td><td class="so bo-dd">${fmt.ngayNgan(s.created)}</td><td class="goc-the"><span class="tt ${s.status === 'Đang xử lý' ? 'dang' : 'tot'}">${s.status}</span></td></tr>`)}</tbody></table></div>`);
      else ve(sc, html`<p class="mo">Kỳ này không có phiếu sự cố nào.</p>`);
      on(than, 'click', '[data-chua-phieu]', () => moGhiChu('Nhắc khó chịu, chưa có phiếu sự cố', d.chua_phieu, 'Mở hồ sơ khách để xem lại, cần thì lập phiếu sự cố.'));
      on(than, 'click', '[data-khach]', b => App.moKhach(+b.dataset.khach));
    },
  });

  function veGio(than, ds, kieu) {
    const o = $('[data-ve-gio]', than), IT = 5;
    if (!ds.length) { ve(o, html`<p class="mo">Chưa có lần liên hệ nào.</p>`); return; }
    const gio = ds.map(x => x.gio), a = Math.min(...gio), cot = Array.from({ length: Math.max(...gio) - a + 1 }, (_, i) => a + i), tim = (i, j) => ds.find(x => x.thu === i && x.gio === cot[j]);
    /* Ô dưới 5 cuộc gọi thì để trống, tránh 1/1 thành 100% */
    const so = THU.map((_, i) => cot.map((_, j) => { const x = tim(i, j); return !x ? 0 : kieu === 'lan' ? x.lan : x.goi >= IT ? Math.round(x.nghe / x.goi * 100) : 0; }));
    const tong = cot.map(g => ds.filter(x => x.gio === g).reduce((t, x) => ({ g, lan: t.lan + x.lan, goi: t.goi + x.goi, nghe: t.nghe + x.nghe }), { g, lan: 0, goi: 0, nghe: 0 }));
    const nhat = kieu === 'lan' ? tong.reduce((p, x) => x.lan > p.lan ? x : p) : tong.filter(x => x.goi >= 20).reduce((p, x) => !p || x.nghe / x.goi > p.nghe / p.goi ? x : p, null);
    ve(o, html`<p class="bc-hoi-thoai-cau">${!nhat ? 'Còn ít cuộc gọi, chưa rõ giờ nào dễ gặp hơn.' : kieu === 'lan' ? html`Gọi, nhắn nhiều nhất lúc <b>${nhat.g} giờ</b>, ${fmt.so(nhat.lan)} lần` : html`Dễ gặp nhất lúc <b>${nhat.g} giờ</b>, ${fmt.pt(nhat.nghe, nhat.goi)} cuộc gọi có người nghe`}</p>
      ${BD.nhiet({ hang: THU, cot: cot.map(g => g + 'h'), so, dang: 'so', ghi: (i, j) => { const x = tim(i, j); return !x ? 'chưa gọi' : `${fmt.so(x.lan)} lần liên hệ, ${fmt.so(x.nghe)}/${fmt.so(x.goi)} cuộc nghe máy`; } })}
      ${kieu === 'nghe' ? html`<p class="mo nho-chu">Số là % cuộc gọi có người nghe. Ô trống: dưới ${IT} cuộc.</p>` : ''}`);
  }

  const tieuChi = t => {
    if (!t.so) return html`<p class="mo">Kỳ này chưa có phiếu chấm đủ.</p>`;
    const ten = App.meta.kich_ban.cham_diem, ds = t.pt.map((v, i) => ({ v, i, cu: t.truoc[i] })).sort((a, b) => a.v - b.v);
    const dong = x => html`<li title="${ten[x.i]?.chuan || ''}"><span class="ten">${ten[x.i]?.ten || 'Tiêu chí ' + (x.i + 1)}</span>${BD.vach(x.v, 100, x.v < 70 ? 'var(--m2)' : '')}<b class="so">${chuPt(x.v)}</b><span class="lech">${t.so_truoc ? doiKy(x.v, x.cu, { diem: true }) : ''}</span></li>`;
    return html`<ul class="bc-hoi-thoai-tc">${ds.slice(0, 5).map(dong)}</ul><details class="bang-so"><summary>Xem đủ ${ds.length} tiêu chí</summary><ul class="bc-hoi-thoai-tc">${ds.slice(5).map(dong)}</ul></details>`;
  };

  function ghiChu({ ghi_chu: g }) {
    if (!g.can) return html`<p class="mo">Chưa có lần nói chuyện nào cần ghi chú.</p>`;
    return html`${BD.ty([{ ten: `Từ ${g.tu_dai} từ`, so: g.dai, mau: 'var(--m3)' }, { ten: `${g.tu_ro} đến ${g.tu_dai - 1} từ`, so: g.vua, mau: 'var(--m1)' }, { ten: `Dưới ${g.tu_ro} từ`, so: g.ngan, mau: 'var(--m2)' }, { ten: 'Bỏ trống', so: g.trong, mau: 'var(--m5)' }])}
      <div data-ve-nv></div>`;
  }

  function moLyDo(x) {
    const ds = cachXuLy(x.ten);
    App.modal({ tieuDe: x.ten, than: html`<p class="mo">${fmt.so(x.khach)} khách nêu lý do này, ${fmt.so(x.chot)} khách đã mua.</p>
      ${ds.length ? ds.map(t => html`<section class="bc-hoi-thoai-xl"><h3>Khách nói: ${t.khach_noi}</h3><p class="loi">${App.dienLoi(t.loi)}</p><p><b>Bước tiếp:</b> ${t.tiep}</p></section>`) : html`<p>Sổ tay chưa có câu trả lời riêng cho lý do này.</p>`}` });
  }

  function moGhiChu(tieu, ds, mo) {
    const h = App.modal({ tieuDe: tieu, than: html`<p class="mo">${mo}</p><div data-ds></div>` });
    if (ds.length) App.chiaTrang($('[data-ds]', h), ds, tr => html`<ul class="bc-hoi-thoai-gc">${tr.map(v => html`<li><div>${lk(v.id, v.name)}<small class="mo so">${fmt.ngayNgan(v.created)}</small></div><p>${v.chu}</p></li>`)}</ul>`);
    on(h, 'click', '[data-khach]', b => { h.dong(); App.moKhach(+b.dataset.khach); });
  }
})();
