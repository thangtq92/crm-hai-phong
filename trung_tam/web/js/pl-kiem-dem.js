'use strict';
/* Lỗi soi ban đêm (kiem_dem.py): agent kiểm soát thu thập, Trưởng dự án soát năm điều. Lỗi ở vài màn chỉ để đọc thì CRM tự giao (kd_tu_giao.py, tắt được ở đây), còn lại chủ dự án duyệt mới thành việc. Màn này không sửa gì của dự án */
const PLK = '/tt/api/phong-lap-trinh/kiem-dem', PLK_O = { chu: ['viec', 'cam'], thu: ['lap', 'xanh'], theo_doi: ['dich', 'tim'], viec: ['xong', 'la'], bo: ['dong', 'xanh'], het: ['xong', 'la'] };
const plkGio = s => s ? s.slice(11, 16) : '', plkNgay = s => `${s.slice(8, 10)}/${s.slice(5, 7)}`;
const plkCho = c => c.tep ? `${c.tep}${c.dong ? ` dòng ${c.dong}` : ''}` : c.duong || c.vet || '';
const plkDuAn = (d, v, dang) => { const [chu, lop] = v.loi ? [v.loi, 'xau'] : v.luot2 ? [`Soi xong lúc ${plkGio(v.luot2)}`, 'tot'] : v.luot1 ? [`Lượt một lúc ${plkGio(v.luot1)}, chưa có lượt hai`, 'chu-y'] : [d.ngay ? 'Đêm gần nhất chưa soi' : 'Chưa soi đêm nào', ''];
  return html`<button type="button" class="plk-da ${lop}" data-plk-ma="${v.ma}" aria-pressed="${String(dang === v.ma)}"><b>${v.ten}</b><small>${chu}</small>${v.cho ? html`<span class="tt chu-y">${fmt.so(v.cho)} chờ duyệt</span>` : ''}</button>`; };
const plkTu = t => html`<section class="khoi plk-tu"><label class="cong-tac"><input type="checkbox" data-plk-tu ${t.bat ? 'checked' : ''}><span><b>CRM tự giao việc sửa lỗi: ${t.bat ? 'đang bật' : 'đang tắt'}</b></span></label>
  <p class="mo">${t.bat ? `Chỉ lỗi ở vài màn chỉ để đọc (Tin tức, Việc mẫu) tự thành việc, tối đa ${t.moi_dem} việc mỗi đêm. Mọi lỗi khác chờ bạn duyệt. Đội sửa xong cũng chờ bạn duyệt mới lên bản.` : 'Mọi vấn đề đều chờ bạn duyệt mới thành việc.'}${t.chay ? '' : ' Máy này là máy thử nên không tự giao.'}</p>
  ${t.ngay ? html`<p>Đêm ${plkNgay(t.ngay)}: ${t.viec.length ? html`đã tự giao ${fmt.so(t.viec.length)} việc, ${t.viec.map((m, i) => html`${i ? ', ' : ''}<a href="#so-yeu-cau?tab=duyet&ma=${m}">${m}</a>`)}` : 'không tự giao việc nào'}. Đang có ${fmt.so(t.mo)} việc tự giao chưa xong.</p>` : html`<p>Chưa tự giao đêm nào.</p>`}</section>`;
const plkMuc = (r, tt) => html`<article class="khoi plk-muc ${r.muc}"><header>${tt === 'chu' ? html`<label class="plk-chon"><input type="checkbox" data-plk-chon="${r.id}" aria-label="Chọn: ${r.tieu}"></label>` : ''}<div><h3>${r.tieu}</h3><p class="mo">${r.ten}. Thấy ${fmt.so(r.dem)} đêm, từ ${plkNgay(r.dau)}, gần nhất ${plkNgay(r.cuoi)}</p></div><span class="tt ${r.muc === 'nguy' ? 'xau' : 'chu-y'}">${r.muc === 'nguy' ? 'Nặng' : 'Cần sửa'}</span></header>
  ${r.ly ? html`<p class="nhac vang">${icon('canh')}<span>${r.ly}</span></p>` : ''}${tt === 'chu' && r.tu_ly ? html`<p class="mo plk-ly">Chưa tự giao: ${r.tu_ly}.</p>` : ''}
  <div class="plk-hai"><section><h4>Bằng chứng</h4><ul>${r.bang.map(b => html`<li>${b}</li>`)}</ul>${plkCho(r.cho) ? html`<h4>Chỗ cần xem</h4><p class="plk-ma">${plkCho(r.cho)}</p>` : ''}<h4>Hướng xử lý</h4><ul>${r.pa.b.map(b => html`<li>${b}</li>`)}</ul></section>
    <section><h4>Trưởng dự án soát${r.soat_luc ? ` lúc ${plkGio(r.soat_luc)} ngày ${plkNgay(r.soat_luc)}` : ''}</h4>${r.soat.length ? html`<ul class="plk-soat">${r.soat.map(s => html`<li class="${s.dat ? 'dat' : 'thieu'}">${icon(s.dat ? 'xong' : 'canh')}<span><b>${s.ten}</b><small>${s.dat ? '' : 'Chưa đạt. '}${s.ct}</small></span></li>`)}</ul>` : html`<p class="mo">Chưa soát lại.</p>`}</section></div>
  <footer>${tt === 'viec' && r.tu ? html`<span class="tt tot">CRM tự giao</span>` : ''}${tt === 'chu' ? html`<button type="button" class="nut chinh" data-plk-duyet="${r.id}">Duyệt, tạo việc</button>` : ''}${tt === 'chu' || tt === 'theo_doi' ? html`<button type="button" class="nut be" data-plk-bo="${r.id}">Bỏ qua</button>` : ''}${tt === 'bo' ? html`<button type="button" class="nut be" data-plk-lai="${r.id}">Mở lại</button>` : ''}${r.yc ? html`<a class="nut be" href="#so-yeu-cau?tab=duyet&ma=${r.yc}">Mở ${r.yc}</a>` : ''}</footer></article>`;

const veKiemDem = async (el, q) => {
  const tt = q.tt || 'chu', d = await api.get(PLK, { tt, ma: q.ma, trang: q.trang, moi: soDong() }), di = them => App.diToi('phong-lap-trinh', Object.fromEntries(Object.entries({ ...q, trang: '', ...them }).filter(([, v]) => v !== '' && v != null)));
  const gui = b => api.post(PLK, b), chon_ = () => $$('[data-plk-chon]:checked', el).map(i => +i.dataset.plkChon);
  ve(el, html`${plThe('phong-lap-trinh', 'kiem-dem')}<div class="dau"><div><h1>Lỗi soi ban đêm</h1><p>Mỗi dự án được soi hai lượt trong khung ${d.khung[0]}h tới ${d.khung[1]}h, chỉ đọc số đo. ${d.tu_giao.bat ? 'Lỗi ở vài màn chỉ để đọc thì CRM tự giao cho đội, còn lại chờ bạn duyệt.' : 'Bạn duyệt thì vấn đề mới thành việc cho đội.'}</p></div></div>
    ${plkTu(d.tu_giao)}
    <div class="plk-ds">${d.du_an.map(v => plkDuAn(d, v, q.ma))}</div>
    ${Tam.nhom({ thuoc: 'data-plk-tt', dang: tt, nhan: 'Tình trạng', ds: Object.entries(d.ten_tt).map(([k, ten]) => ({ khoa: k, ten, icon: PLK_O[k][0], mau: PLK_O[k][1], so: d.dem[k] })) })}
    ${tt === 'chu' && d.ds.length > 1 ? html`<div class="plk-thanh"><button type="button" class="nut be" data-plk-het>Chọn cả trang</button><button type="button" class="nut chinh" data-plk-nhieu disabled>Duyệt các mục đã chọn</button></div>` : ''}
    ${d.ds.length ? html`${d.ds.map(r => plkMuc(r, tt))}${phanTrang({ tong: d.tong, trang: d.trang, moi: d.moi })}` : trong(tt === 'chu' ? d.ngay ? 'Không có vấn đề nào chờ bạn duyệt' : 'Chưa qua đêm soi nào' : 'Không có mục nào')}
    <p class="mo plk-chan">Năm điều soát do máy đối chiếu bằng số đo, chưa đọc hiểu mã. Chỗ sửa chính xác do người nhận việc xác định khi bắt đầu làm.</p>`);
  const dem = () => { const n = chon_().length, b = $('[data-plk-nhieu]', el); if (b) { b.disabled = !n; b.textContent = n ? `Duyệt ${n} mục đã chọn` : 'Duyệt các mục đã chọn'; } };
  const duyet = async (b, ids) => { if (await App.hoi(ids.length > 1 ? `Tạo ${ids.length} việc cho đội?` : 'Tạo việc này cho đội?', { nut: 'Duyệt, tạo việc', giaiThich: 'Việc vào ngăn Chờ đội nhận ở Duyệt việc, đội được phép bắt đầu làm.' })) App.lam(b, async () => { await gui({ viec: 'duyet', ids }); App.lamMoi(); }, 'Đã tạo việc'); };
  on(el, 'click', '[data-plk-ma]', b => di({ ma: q.ma === b.dataset.plkMa ? '' : b.dataset.plkMa }));
  on(el, 'click', '[data-plk-tt]', b => di({ tt: b.dataset.plkTt }));
  on(el, 'change', '[data-plk-tu]', async i => { const bat = i.checked; i.disabled = true; try { await gui({ viec: 'tu_giao', bat }); App.toast(bat ? 'Đã bật tự giao việc' : 'Đã tắt, mọi việc chờ bạn duyệt'); App.lamMoi(); } catch (e) { i.checked = !bat; i.disabled = false; App.toast(e.message, 'loi'); } });
  on(el, 'change', '[data-plk-chon]', dem);
  on(el, 'click', '[data-plk-het]', () => { $$('[data-plk-chon]', el).forEach(i => { i.checked = true; }); dem(); });
  on(el, 'click', '[data-plk-nhieu]', b => duyet(b, chon_()));
  on(el, 'click', '[data-plk-duyet]', b => duyet(b, [+b.dataset.plkDuyet]));
  on(el, 'click', '[data-plk-bo]', b => App.modal({ tieuDe: 'Bỏ qua vấn đề này', rong: 'nho', nut: 'Bỏ qua', than: html`<label class="o"><span>Lý do</span><textarea name="ly" rows="3" minlength="3" maxlength="300" required></textarea></label><p class="mo">Chỉ báo lại khi vấn đề nặng hơn bây giờ.</p>`, luu: async f => { await gui({ viec: 'bo', ids: [+b.dataset.plkBo], ly: f.ly }); App.lamMoi(); } }));
  on(el, 'click', '[data-plk-lai]', b => App.lam(b, async () => { await gui({ viec: 'mo_lai', ids: [+b.dataset.plkLai] }); App.lamMoi(); }, 'Đêm sau sẽ soát lại'));
  on(el, 'change', '[name=moi]', () => di({}));
  on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang }));
};
