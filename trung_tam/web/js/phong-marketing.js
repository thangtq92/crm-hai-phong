'use strict';
/* Phòng Marketing, Phòng Media, Phòng Quảng cáo (phong_marketing.py): mỗi đội đi theo sáu bước, hai cổng duyệt. Việc thật nằm ở dự án Dịch vụ, màn này chỉ đếm và chỉ đường.
   Số nào chưa hỏi được thì ghi Chưa có, không thay bằng 0 */
(() => {
  const DOI = { mkt: ['Phòng Marketing', 'Từ chiến lược tới bán hàng', 'phong-marketing', ['chien-dich', 'Mở chiến dịch']], media: ['Phòng Media', 'Ảnh, video, xây kênh, video quảng cáo', 'phong-media', ['phong-media', 'Mở bảng làm video']], qc: ['Phòng Quảng cáo', 'Chọn hàng, lên camp, trực số, tính lãi thật', 'phong-quang-cao'] }, MUC = { do: 'do', vang: 'vang' };
  const tt = v => !v.nay ? 'chua' : v.nay.dang ? 'dang' : v.nay.hong ? 'loi' : v.nay.cho ? 'cho' : '';
  const noi = (v, d) => { const n = v.nay; return !d.co_so ? 'Chưa có số' : !n ? 'Chưa nạp vào dự án' : !n.bat ? 'Đang tắt' : n.dang ? `Đang làm ${fmt.so(n.dang)} việc` : n.cho ? `${fmt.so(n.cho)} việc chờ duyệt` : n.hong ? `${fmt.so(n.hong)} lượt bị dừng` : n.dat7 ? `Tuần này xong ${fmt.so(n.dat7)} việc` : n.cuoi ? `Lần gần nhất ${fmt.gio(n.cuoi)}` : 'Sẵn sàng, chưa có việc'; };
  const mat = v => html`<img class="pmk-mat" src="/tt/img/dt-${v.ma}.svg" alt="" width="72" height="72" loading="lazy">`;
  const giao = (d, v) => `/${d.da.ma}/#tro-ly-cm?skill=${v.ma}`;
  const hoSo = (d, v) => App.modal({ tieuDe: v.ten, huongDan: 'phong-marketing', than: html`<div class="pmk-hs">${mat(v)}<div><b>${v.viec}.</b><p class="mo">${noi(v, d)}</p></div></div>
    <dl class="pmk-dl"><div><dt>Nhận</dt><dd>${v.nhan}</dd></div><div><dt>Trả</dt><dd>${v.tra}</dd></div><div><dt>Không làm</dt><dd>${v.khong}</dd></div>
    ${v.buoc.length ? html`<div><dt>Bước</dt><dd>${v.buoc.map(n => d.buoc[n - 1].ten).join(', ')}</dd></div>` : ''}</dl>
    ${d.da && d.co_so ? html`<p class="pmk-nut"><a class="nut chinh" href="${v.nay ? giao(d, v) : `/${d.da.ma}/#tro-ly-cm?tab=kho`}">${icon(v.nay ? 'them' : 'dich')}<span>${v.nay ? 'Giao việc' : 'Nạp đội vào dự án'}</span></a></p>` : ''}` });
  const cong = c => html`<li class="pmk-cong ${c.cho ? 'cho' : ''}"><a ${c.dich ? html`href="${c.dich}"` : ''} title="${c.mo_ta}"><small>Cổng ${c.so}</small><b>${c.ten}</b><span>${c.cho == null ? 'Chưa có số' : c.cho ? `${fmt.so(c.cho)} ${c.don_vi}` : 'Không có việc chờ'}</span></a></li>`;
  const buoc = d => d.buoc.map(b => html`<li class="${b.dang ? 'dang' : ''}"><small>Bước ${b.so}</small><b>${b.ten}</b><span>${b.chinh ? html`<em class="so">${fmt.so(b.chinh[0])}</em> ${b.chinh[1]}` : b.ra}</span>${b.dang ? html`<i>${fmt.so(b.dang)} agent đang làm</i>` : ''}</li>${d.cong.filter(c => c.sau === b.so).map(cong)}`);
  const nghen = d => d.nghen.length ? html`<ul class="pmk-nghen">${d.nghen.map(n => html`<li><a href="${n.dich}" class="${MUC[n.muc] || ''}"><b>${n.chu}</b><span>${n.cach}</span></a></li>`)}</ul>` : html`<p class="mo">${d.co_so ? 'Không có chỗ nào đang kẹt.' : 'Chưa có số của dự án nên chưa biết.'}</p>`;
  const khach = d => html`<section class="khoi"><div class="khoi-dau"><h2>Khách để lại tin, ${d.khach.ngay} ngày</h2><a href="#khach-web">Mở danh sách</a></div><dl class="pmk-so">${[['Mới', 'moi'], ['Đã liên hệ', 'goi'], ['Hẹn trao đổi', 'hen'], ['Đã chốt', 'chot']].map(([t, k]) => html`<div><dt>${t}</dt><dd class="so">${fmt.so(d.khach.tt[k])}</dd></div>`)}</dl></section>`;
  const nganh = d => html`<section class="khoi"><div class="khoi-dau"><h2>Bán CRM theo ngành</h2><small class="mo">${d.khach.ngay} ngày qua</small></div><div class="bang the"><table><thead><tr><th>Ngành</th><th>Khách để lại tin</th><th>Đã chốt</th><th>Mã gắn vào link</th></tr></thead><tbody>${[...d.nganh].sort((a, b) => b.khach - a.khach).map(n => html`<tr>
    <td class="dau-the"><b>${n.ten}</b><small class="mo">${n.vi_du}</small></td><td data-nhan="Khách để lại tin" class="so">${fmt.so(n.khach)}</td><td data-nhan="Đã chốt" class="so">${fmt.so(n.chot)}</td><td data-nhan="Mã gắn vào link"><button type="button" class="nut pmk-ma" data-chep="utm_campaign=nganh-${n.k}">${icon('chep')}<span>nganh-${n.k}</span></button></td></tr>`)}</tbody></table></div>
    <p class="mo">Bấm mã để chép, dán vào cuối link landing khi đăng bài hay chạy quảng cáo. Khách vào từ link đó sẽ được đếm đúng ngành.</p></section>`;
  const veDoi = async (doi, el, q) => {
      const d = await api.get('/tt/api/phong-marketing', { doi, da: q.da }), viec = d.da && DOI[doi][3];
      const tab = html`<nav class="tab pmk-phong" aria-label="Các phòng cùng làm">${Object.entries(DOI).map(([k, [t, , m]]) => html`<a href="#${m}${q.da ? `?da=${encodeURIComponent(q.da)}` : ''}" ${k === doi ? html`aria-current="page"` : ''}>${t.replace('Phòng ', '')}</a>`)}</nav>`;
      ve(el, html`<div class="dau"><div><h1>${DOI[doi][0]}</h1><p>${DOI[doi][1]}</p></div>${tab}</div>
        <div class="pmk-chon">${d.du_an.length > 1 ? chon('da', d.du_an.map(x => [x.ma, x.ten]), d.da?.ma, { nhan: 'Dự án' }) : d.da ? html`<b>${d.da.ten}</b>` : ''}${viec ? html`<a class="nut" href="/${d.da.ma}/#${viec[0]}">${icon('dich')}<span>${viec[1]}</span></a>` : ''}${d.da ? html`<a class="nut chinh" href="/${d.da.ma}/#tro-ly-cm">${icon('them')}<span>Giao việc cho đội</span></a>` : ''}</div>
        ${!d.da ? html`<p class="nhac vang">${icon('canh')}<span>Chưa có dự án Dịch vụ nào để đội làm việc. <a href="#du-an">Mở màn Dự án để tạo</a></span></p>` : !d.co_so ? html`<p class="nhac vang">${icon('canh')}<span>Chưa lấy được số của dự án: ${d.loi}</span></p>` : d.thieu ? html`<p class="nhac vang">${icon('canh')}<span>${d.thieu === d.vai.length ? 'Đội chưa được nạp vào dự án này.' : `Còn thiếu ${fmt.so(d.thieu)} vai.`} <a href="/${d.da.ma}/#tro-ly-cm?tab=kho">Vào Kho bối cảnh, bấm Nhập gói</a></span></p>` : ''}
        ${doi === 'qc' && d.nghen.length ? html`<section class="khoi pmk-dau"><div class="khoi-dau"><h2>Việc cần làm trước</h2></div>${nghen(d)}</section>` : ''}
        <ol class="pmk-buoc" tabindex="0" aria-label="Sáu bước và hai cổng duyệt">${buoc(d)}</ol>
        ${doi === 'qc' ? pqcVe(d) : ''}<section class="khoi"><div class="khoi-dau"><h2>Đội ${fmt.so(d.vai.length)} agent</h2><small class="mo">Bấm vào một agent để xem việc và giao việc</small></div><ul class="pmk-doi">${d.vai.map((v, i) => html`<li><button type="button" class="${d.co_so ? tt(v) : ''}" data-pmk-vai="${i}">${mat(v)}<b>${v.ngan}</b><span>${noi(v, d)}</span></button></li>`)}</ul></section>
        <div class="pmk-hai">${d.da && doi !== 'qc' ? html`<section class="khoi"><div class="khoi-dau"><h2>Đang kẹt ở đâu</h2></div>${nghen(d)}</section>` : ''}${doi === 'mkt' ? khach(d) : ''}</div>${doi === 'mkt' ? nganh(d) : ''}`);
      on(el, 'change', '[name=da]', s => App.diToi(DOI[doi][2], { da: s.value }));
      on(el, 'click', '[data-pmk-vai]', b => hoSo(d, d.vai[+b.dataset.pmkVai]));
      on(el, 'click', '[data-chep]', b => App.lam(b, async () => { await navigator.clipboard.writeText(b.dataset.chep); App.toast('Đã chép'); }));
  };
  App.page('phong-marketing', { ten: 'Phòng Marketing', icon: 'loa', async render(el, q) { if (q.the === 'media') return location.replace('#phong-media' + (q.da ? `?da=${encodeURIComponent(q.da)}` : '')); return veDoi('mkt', el, q); } });
  App.page('phong-media', { ten: 'Phòng Media', icon: 'hop', async render(el, q) { return veDoi('media', el, q); } });
  App.page('phong-quang-cao', { ten: 'Phòng Quảng cáo', icon: 'bieudo', async render(el, q) { return veDoi('qc', el, q); } });
})();
