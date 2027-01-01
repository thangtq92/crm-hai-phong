'use strict';
/* Website, tab Sức khỏe web: bốn điểm, so với lần đo trước, việc phải sửa, từng trang. Đang đo thì tự hỏi lại mỗi 3 giây; thẻ trình duyệt ẩn, rời màn hoặc sang tab khác thì ngừng. */
(() => {
  const NHIP = 3000, NGHIA = { toc_do: 'Trang mở nhanh hay chậm', seo: 'Google có đọc đúng bài không', ai: 'ChatGPT, Gemini có vào đọc được không', truy_cap: 'Người mắt kém, máy yếu có dùng được không' };
  const giay = ms => ms == null ? 'Chưa đo được' : ms < 100 ? 'dưới 0,1 giây' : `${(ms / 1000).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} giây`;
  const nang = kb => kb == null ? 'Chưa đo được' : kb >= 1024 ? `${(kb / 1024).toLocaleString('vi-VN', { maximumFractionDigits: 1 })} MB` : `${fmt.so(Math.round(kb))} KB`;
  const so2 = (n, c) => n == null ? html`<small class="mo">Chưa đo được</small>` : c == null ? '' : n === c ? html`<small class="mo">như lần trước</small>` : html`<small class="wb-hon ${n > c ? 'la' : 'do'}">${n > c ? 'tăng' : 'giảm'} ${Math.abs(n - c)} điểm</small>`;
  const tienDo = d => html`<section class="khoi wb-dang-do" role="status" data-khoa="dang"><div><b>${d.tong ? `Đang đo trang ${Math.min(d.xong + 1, d.tong)} trên ${d.tong}` : 'Đang tìm các trang để đo'}</b><p class="mo">CRM mở từng trang như người xem thường và nghỉ giữa các lượt để web không chậm. Bạn rời màn cũng được.</p></div>${Mk.thanh(d.tong ? d.xong / d.tong * 100 : 3)}</section>`;
  const trang = (t, i) => html`<details class="wb-trang" data-khoa="tr-${i}"><summary><span class="wb-ten-tr"><b>${t.tieu_de || (t.ms == null ? 'Trang không mở được' : 'Trang chưa có tiêu đề')}</b><small class="mo">${t.duong}</small></span><span class="wb-so-tr so ${t.ms > 1500 ? 'wb-do' : ''}">${giay(t.ms)}</span><span class="wb-so-tr so bo-dd">${t.ms == null ? '' : nang(t.kb)}</span>${t.loi.length ? html`<span class="tc-chip cam">${t.loi.length} chỗ sửa</span>` : html`<span class="tc-chip la">Ổn</span>`}${icon('xuong')}</summary>
      <div>${t.loi.length ? html`<ul class="wb-loi">${t.loi.map(l => html`<li><b>${l.ten}</b><p>${l.cach}</p></li>`)}</ul>` : html`<p class="mo">Trang này không có gì phải sửa.</p>`}<p class="mo so">${t.ms == null ? 'Lượt này CRM không mở được trang.' : html`Máy chủ trả lời sau ${giay(t.ms)}${t.kb == null ? '' : `, nội dung nặng ${nang(t.kb)}`}.`}</p></div></details>`;
  const hong = d => !d.dang && d.loi ? html`<div class="nhac do wb-hong" role="alert" data-khoa="hong">${icon('canh')}<div><b>Lượt đo gần nhất chưa xong</b><p>${d.loi}</p></div></div>` : '';
  const than = d => {
    const T = Wb.T(), m = d.moi, q = T.quyen.do && T.noi.co, truoc = m && [...(d.cu || [])].filter(c => c.luc < m.luc).sort((a, b) => a.luc < b.luc ? 1 : -1), cu = truoc?.[0], ds = m ? [...m.trang].sort((a, b) => (a.ms != null) - (b.ms != null) || b.loi.length - a.loi.length || b.ms - a.ms) : [], viec = m ? Wb.xepViec(m.viec) : [];
    if (!m) return html`${hong(d)}${d.dang ? tienDo(d) : html`<div class="khoi">${T.noi.co ? trong('Chưa đo website lần nào', 'Một lượt đo mất vài phút. CRM chỉ mở xem tối đa 20 trang, không sửa gì.', q ? html`<button type="button" class="nut chinh" data-do>${icon('dong_ho')}Đo ngay</button>` : html`<p>Nhờ quản lý dự án bấm đo.</p>`) : trong('Chưa nối website', 'Nối xong mới biết phải đo trang nào.', T.quyen.noi ? html`<button type="button" class="nut chinh" data-noi>Nối website</button>` : html`<p>Nhờ Chủ hệ thống nối.</p>`)}</div>`}`;
    return html`<div class="wb-do-dau"><p class="mo">Đo lúc ${fmt.gio(m.luc)}, ${m.trang.length} trang${cu ? `. So với lần đo ${fmt.ngay(cu.luc)}` : ''}</p>${q ? html`<button type="button" class="nut" data-do ${d.dang ? 'disabled' : ''}>${icon('lap')}${d.dang ? 'Đang đo' : 'Đo lại'}</button>` : ''}</div>${hong(d)}${d.dang ? tienDo(d) : ''}
      <div class="wb-bon" data-khoa="bon">${Wb.DIEM.map(([ma, ten]) => html`<section class="khoi">${Wb.vong(m.diem[ma])}<div><h3>${ten}</h3><p class="mo">${NGHIA[ma]}</p>${so2(m.diem[ma], cu?.diem[ma])}</div></section>`)}</div>
      <section class="khoi" data-khoa="viec"><h2>Việc nên sửa</h2>${viec.length ? html`<ul class="wb-viec">${viec.map(v => html`<li data-khoa="v-${v.ma}"><div><p class="wb-dau-viec"><span class="tc-chip ${(Wb.MUC[v.muc] || Wb.MUC.xanh)[1]}">${(Wb.MUC[v.muc] || Wb.MUC.xanh)[0]}</span>${Wb.nguoi(v.nguoi)}</p><b>${v.ten}${v.so > 1 ? ` (${fmt.so(v.so)} chỗ)` : ''}</b><p class="mo">${v.cach}</p></div></li>`)}</ul>` : Wb.DIEM.some(x => m.diem[x[0]] == null) ? html`<p class="mo">Lượt này chưa đo được đủ nên chưa biết còn gì phải sửa. Đo lại khi website mở được.</p>` : html`<p class="wb-het-loi">${icon('xong')}Không có gì phải sửa.</p>`}</section>
      <section class="khoi" data-khoa="trang"><h2>Từng trang</h2><p class="mo wb-chi-dan">Trang nhiều chỗ sửa đứng trước. Bấm vào để xem cách sửa.</p><div class="wb-ds-trang">${ds.map(trang)}</div></section>
      ${truoc.length ? html`<section class="khoi" data-khoa="cu"><h2>Các lần đo</h2><div class="bang wb-cu"><table><thead><tr><th>Ngày</th>${Wb.DIEM.map(x => html`<th class="phai-chu">${x[1]}</th>`)}</tr></thead><tbody>${[m, ...truoc.slice(0, 9)].map(c => html`<tr><td class="so">${fmt.ngay(c.luc)}</td>${Wb.DIEM.map(x => html`<td class="so phai-chu">${c.diem[x[0]] ?? html`<small class="mo">Chưa đo được</small>`}</td>`)}</tr>`)}</tbody></table></div></section>` : ''}`;
  };
  Wb.TAB.do = {
    ten: 'Sức khỏe web',
    async dung(k) {
      let d, hen = 0;
      const xem = () => veEm(k, than(d));
      const tiep = () => { clearTimeout(hen); if (d?.dang) hen = setTimeout(async () => {
        if (!k.isConnected || k.hidden) return; if (document.hidden) return tiep();
        try { d = await api.get(Wb.G + '/do'); xem(); if (!d.dang) { Wb.nap().then(() => $('[data-wb-tam="tong"]')?._ve?.()).catch(() => { }); App.toast(d.loi ? 'Lượt đo chưa xong' : 'Đo xong', d.loi ? 'loi' : 'ok'); } } catch { /* mạng chập chờn: nhịp sau hỏi lại */ } tiep();
      }, NHIP); };
      k._tai = async () => { d = await Wb.cho(k, 4, () => api.get(Wb.G + '/do')); xem(); tiep(); };
      on(k, 'click', '[data-do]', b => App.lam(b, async () => { await api.post(Wb.G + '/do'); await k._tai(); }));
      await k._tai();
    },
    hien: k => k._tai(), lai: k => k._tai?.(),
  };
})();
