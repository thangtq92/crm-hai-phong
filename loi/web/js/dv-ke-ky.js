'use strict';
/* Kế hoạch theo cả hợp đồng, năm, quý, tháng, tuần (DvXem.ky, DvXem.kyLoc) và hộp Danh mục (App.danhMuc). Máy chủ chia kỳ và đếm số, màn chỉ xếp dòng: /api/dv/ke-ky, /api/dv/danh-muc */
(() => {
  const LOAI = [['hd', 'Cả hợp đồng'], ['nam', 'Năm'], ['quy', 'Quý'], ['thang', 'Tháng'], ['tuan', 'Tuần']], TEN_CON = { nam: 'Theo năm', quy: 'Theo quý', thang: 'Theo tháng', tuan: 'Theo tuần', ngay: 'Theo ngày' };
  const S = { loai: LOAI.some(l => l[0] === nho.lay('dv-ky-loai')) ? nho.lay('dv-ky-loai') : 'thang', ky: '', chia: nho.lay('dv-ky-chia') === 'con' ? 'con' : 'nhom' };
  const dem = x => html`<small class="so">${x.xong}/${x.tong} xong${x.tre ? html`, <b class="qua-han">${x.tre} trễ</b>` : ''}</small>`;
  const thanh = x => html`<span class="kk-thanh" aria-hidden="true"><i style="width:${x.tong ? Math.round(x.xong / x.tong * 100) : 0}%"></i></span>`;

  /* con: việc nằm ở tầng mấy dưới việc trên cùng, 0 là việc trên cùng */
  const dong = (h, con, chaTen) => html`<tr data-dv-mo="${h.id}" class="${con ? 'kk-con' : ''} ${h.nen ? 'kk-nen' : ''}" ${con ? html`style="--tang:${+con}"` : ''}><td class="dau-the"><button type="button" class="dv-ten">${h.ten}</button><span class="dv-dau">${Dv.dau(h, true)}</span>${chaTen ? html`<small class="mo">Thuộc: ${chaTen}</small>` : ''}${h.nen ? html`<small class="mo">Hạn ngoài kỳ này, không đếm</small>` : ''}</td><td data-nhan="Người làm">${Dv.lam(h)}</td>
    <td data-nhan="Người duyệt" class="${h.duyet_id ? '' : 'bo-dd'}">${h.duyet_id ? App.tenNV(h.duyet_id) : html`<span class="mo">Ai có quyền</span>`}</td><td data-nhan="Hạn">${Dv.han(h)}</td><td data-nhan="Trạng thái">${Dv.nhan(h)}</td></tr>`;
  const dau = (ten, x) => html`<tr class="kk-dau"><th colspan="5"><b>${ten}</b>${dem(x)}${thanh(x)}</th></tr>`;
  const bang = than => html`<div class="bang the"><table class="dv-bang kk-bang"><thead><tr><th>Công việc</th><th>Người làm</th><th>Người duyệt</th><th>Hạn</th><th>Trạng thái</th></tr></thead><tbody>${than}</tbody></table></div>`;

  const theoNhom = d => {
    const co = new Map(d.ds.map(h => [h.id, h])), goc = d.ds.filter(h => !co.has(h.cha_id)), con = new Map();
    for (const h of d.ds) if (co.has(h.cha_id)) con.set(h.cha_id, [...(con.get(h.cha_id) || []), h]);
    const cay = (h, tang, qua) => qua.has(h.id) ? '' : html`${dong(h, tang)}${(con.get(h.id) || []).map(c => cay(c, tang + 1, new Set([...qua, h.id])))}`;
    return d.nhom.map(n => {
      const ds = goc.filter(h => (h.nhom || '') === n.ten); /* cả nhánh đi theo danh mục của việc trên cùng, giống cách máy chủ đếm */
      return html`${dau(n.ten ? (n.cha ? `${n.cha} / ${n.ten}` : n.ten) : 'Chưa xếp danh mục', n)}${ds.map(h => cay(h, 0, new Set()))}`;
    });
  };
  const theoCon = d => { const co = new Map(d.ds.map(h => [h.id, h])); return d.con.filter(c => c.tong).map(c => html`${dau(c.ten, c)}${d.ds.filter(h => !h.nen && h.han >= c.tu && h.han <= c.den).map(h => dong(h, false, co.get(h.cha_id)?.ten))}`); };

  const so = n => n == null ? '–' : fmt.so(n);
  const hopDong = (x, rieng) => !x ? '' : html`<section class="kk-hd"><h2>Đối chiếu hợp đồng</h2>${!x.co ? html`<p class="mo">Chưa có hợp đồng nào đang hiệu lực. <a href="#hop-dong">Mở Hợp đồng</a></p>` : html`
    <p class="mo">${x.tong ? `${x.tong} điều khoản phải làm trong kỳ, ${x.chua_viec ? `${x.chua_viec} điều khoản chưa có việc nào.` : 'điều khoản nào cũng có việc.'}` : 'Kỳ này không có điều khoản nào phải làm.'} ${rieng ? 'Chỉ tính điều khoản của hợp đồng này và phụ lục, không theo bộ lọc.' : 'Tính trên cả dự án, không theo bộ lọc.'}</p>
    ${x.dk.length ? html`<div class="bang the"><table class="dv-bang"><thead><tr><th>Điều khoản</th><th>Việc trong kỳ</th><th>Cam kết</th><th>Đã giao</th><th>Nghiệm thu</th></tr></thead><tbody>${x.dk.map(k => html`<tr><td class="dau-the"><b>${[k.so, k.ten].filter(Boolean).join(' ')}</b><small class="mo">${[k.hd, k.chu_ky].filter(Boolean).join(', ')}</small></td>
      <td data-nhan="Việc trong kỳ">${k.tong ? html`${k.xong}/${k.tong} xong` : html`<em class="dv-uu vuong">Chưa có việc</em>`}</td><td data-nhan="Cam kết" class="${k.o ? '' : 'bo-dd'}">${k.o ? html`${so(k.o.cam)} ${k.don_vi}<small class="mo">${k.o.ten}</small>` : html`<span class="mo">Không có số</span>`}</td><td data-nhan="Đã giao" class="${k.o ? '' : 'bo-dd'}">${k.o ? so(k.o.giao) : ''}</td><td data-nhan="Nghiệm thu" class="${k.o ? '' : 'bo-dd'}">${k.o ? so(k.o.nhan) : ''}</td></tr>`)}</tbody></table></div>${x.tong > x.dk.length ? html`<p class="mo">Còn ${x.tong - x.dk.length} điều khoản, xem ở màn Hợp đồng.</p>` : ''}` : ''}
    ${x.chua_gan ? html`<p class="nhac vang">${icon('canh')}<span><b>${x.chua_gan} việc trong kỳ chưa gắn điều khoản:</b> ${x.ngoai.map((h, i) => html`${i ? ', ' : ''}<button type="button" class="kk-lien" data-dv-mo="${h.id}">${h.ten}</button>`)}${x.chua_gan > x.ngoai.length ? ` và ${x.chua_gan - x.ngoai.length} việc khác` : ''}. Có thể là việc ngoài hợp đồng.</span></p>` : ''}`}</section>`;

  const cacLoai = () => LOAI.filter(l => l[0] !== 'hd' || App.co('hop-dong'));
  DvXem.kyLoc = () => (!cacLoai().some(l => l[0] === S.loai) ? { loai: S.loai = 'thang' } : { loai: S.loai, ...(S.ky ? { ky: S.ky } : {}) });
  DvXem.ky = (el, d, { tai }) => {
    S.ky = d.ky;
    const hd = d.loai === 'hd', trongHd = hd && !d.ky;
    ve(el, html`<div class="dv-ky"><div class="kk-chon"><div class="tab" role="group" aria-label="Loại kỳ">${cacLoai().map(([k, t]) => html`<button type="button" data-kk-loai="${k}" aria-pressed="${String(k === d.loai)}">${t}</button>`)}</div>
      ${trongHd ? '' : html`${hd ? html`<div class="kk-hd-chon">${d.cac_hd.length > 1 ? chon('kk_hd', d.cac_hd.map(h => [h.ma, h.ten]), d.ky, { nhan: 'Hợp đồng' }) : html`<b>${d.ten}</b>`}<small class="mo">${fmt.ngay(d.tu)} đến ${fmt.ngay(d.den)}</small></div>` : html`<div class="mk-thang"><button type="button" class="nut-icon" data-kk-ky="${d.truoc}" aria-label="Kỳ trước">${icon('trai')}</button><b>${d.ten}</b><button type="button" class="nut-icon" data-kk-ky="${d.sau}" aria-label="Kỳ sau">${icon('phai')}</button>${d.ky === d.nay ? '' : html`<button type="button" class="nut" data-kk-ky="${d.nay}">Về kỳ này</button>`}</div>`}
      ${chon('kk_chia', [['nhom', 'Theo danh mục'], ['con', TEN_CON[d.con_loai]]], S.chia, { nhan: 'Chia theo' })}`}</div>${trongHd ? html`${trong('Chưa có hợp đồng nào đang hiệu lực', 'Thêm hợp đồng, ghi ngày bắt đầu, ngày hết rồi chuyển sang Hiệu lực.')}<p><a class="nut chinh" href="#hop-dong">Mở Hợp đồng</a></p></div>` : html`
      ${d.thieu_den ? html`<p class="nhac vang">${icon('canh')}<span>Hợp đồng này chưa có ngày hết, đang tính tới ${fmt.ngay(d.den)}, việc sau ngày đó chưa hiện. <a href="#hop-dong">Mở Hợp đồng để bổ sung</a></span></p>` : ''}
      <p class="kk-tong"><b class="so">${d.so.tong}</b> việc tới hạn trong kỳ, <b class="so">${d.so.xong}</b> đã xong, <b class="so ${d.so.tre ? 'qua-han' : ''}">${d.so.tre}</b> trễ</p>
      <div class="kk-cac">${d.con.map(c => { const trong_o = html`<b>${c.ten}</b>${c.tong ? dem(c) : html`<small class="mo">Chưa có việc</small>`}${thanh(c)}`; return d.con_loai === 'ngay' ? html`<div class="tm-the kk-o ${c.nay ? 'nay' : ''}">${trong_o}</div>` : html`<button type="button" class="tm-the kk-o ${c.nay ? 'nay' : ''}" data-kk-toi="${c.ma}">${trong_o}</button>`; })}</div>
      ${d.ds.length ? bang(S.chia === 'con' ? theoCon(d) : theoNhom(d)) : trong('Kỳ này chưa có việc nào tới hạn', 'Đặt hạn cho hạng mục thì việc hiện ở đúng kỳ.')}
      ${d.thieu ? html`<p class="nhac">${icon('canh')}<span>Kỳ này còn ${d.thieu} việc chưa hiện vì quá dài. Chọn kỳ ngắn hơn hoặc lọc bớt. Các con số vẫn đủ.</span></p>` : ''}
      ${d.keo.length ? html`<details class="kk-keo"><summary>${icon('dong_ho')}<b>${d.keo.length}${d.keo.length === 60 ? ' trở lên' : ''} việc đang làm, hạn ở kỳ sau</b>${icon('xuong')}</summary>${bang(d.keo.map(h => dong(h)))}</details>` : ''}
      <p class="mo kk-ghi">${hd ? 'Gồm mọi việc của dự án tới hạn trong thời hạn hợp đồng. ' : ''}Việc tính vào kỳ theo ngày tới hạn. Việc đã bắt đầu mà hạn ở kỳ sau được liệt kê riêng, không cộng vào số của kỳ này.${d.khong_han ? html` <a href="#ke-hoach?tt=khong_han">${d.khong_han} việc chưa có hạn</a> nên không nằm ở kỳ nào.` : ''}</p>${hopDong(d.hd, hd)}</div>`}`);
    const kh = $('.dv-ky', el), toi = (loai, ky) => { S.loai = loai; S.ky = ky; nho.dat('dv-ky-loai', loai); return tai(); };
    on(kh, 'click', '[data-kk-loai]', b => toi(b.dataset.kkLoai, ''));
    on(kh, 'click', '[data-kk-ky]', b => toi(S.loai, b.dataset.kkKy));
    on(kh, 'click', '[data-kk-toi]', b => toi(d.con_loai, b.dataset.kkToi));
    on(kh, 'change', '[name=kk_hd]', s => toi('hd', s.value));
    on(kh, 'change', '[name=kk_chia]', s => { S.chia = s.value; nho.dat('dv-ky-chia', S.chia); DvXem.ky(el, d, { tai }); });
  };

  /* ---------- Danh mục: thêm, đổi tên, xếp thứ tự, bỏ ---------- */
  App.danhMuc = async () => {
    let k; try { k = await api.get('/api/dv/danh-muc'); } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: 'Danh mục công việc', than: html`<div class="kk-dm"></div>` }), noi = $('.kk-dm', d), tim = id => k.ds.find(x => x.id === +id);
    const goc = id => k.ds.filter(x => !x.cha_id && x.id !== id), nutI = (thuoc, id, i, ten, tat) => html`<button type="button" class="nut-icon" data-${thuoc}="${id}" aria-label="${ten}" title="${ten}" ${tat ? 'disabled' : ''}>${icon(i)}</button>`;
    const veDs = () => ve(noi, html`<p class="mo">Mỗi danh mục có thể chia thêm một cấp. Đổi tên ở đây thì hạng mục đang dùng cũng đổi theo.</p>${k.ds.length ? html`<ul class="dv-gd-sua">${k.ds.map(x => { const cung = k.ds.filter(y => y.cha_id === x.cha_id), i = cung.indexOf(x); return html`<li class="${x.cha_id ? 'con' : ''}"><div><b>${x.ten}</b><small class="mo">${x.so ? `${x.so} hạng mục` : 'Chưa dùng'}</small></div>${nutI('len', x.id, 'xuong', `Đưa ${x.ten} lên`, !i)}${nutI('xuong', x.id, 'xuong', `Đưa ${x.ten} xuống`, i === cung.length - 1)}${nutI('sua', x.id, 'sua', `Sửa ${x.ten}`)}${nutI('xoa', x.id, 'xoa', `Bỏ ${x.ten}`)}</li>`; })}</ul>` : html`<p class="mo">Chưa có danh mục nào.</p>`}
      ${k.la.length ? html`<h3>Đang dùng nhưng chưa có trong danh mục</h3><ul class="dv-gd-sua">${k.la.map((x, i) => html`<li><div><b>${x.ten}</b><small class="mo">${x.so} hạng mục</small></div><button type="button" class="nut" data-la="${i}">Đưa vào</button></li>`)}</ul>` : ''}<button type="button" class="nut chinh" data-moi>${icon('them')}Thêm danh mục</button>`);
    const lai = async () => { k = await api.get('/api/dv/danh-muc'); veDs(); App.lamMoi(); };
    const sua = x => { const ma = Dv.maMoi(), coCon = x && k.ds.some(y => y.cha_id === x.id); App.modal({ tieuDe: x ? 'Sửa danh mục' : 'Thêm danh mục', rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot">${o('Tên danh mục', html`<input name="ten" maxlength="40" autocomplete="off" value="${x?.ten || ''}">`, { bat: true })}${coCon ? '' : o('Nằm trong', chon('cha_id', goc(x?.id).map(y => [y.id, y.ten]), x?.cha_id || '', { rong: 'Danh mục chính' }))}</div>`,
      luu: async f => { await api.post('/api/dv/danh-muc', { ...f, ...(x ? { id: x.id } : { ma_gui: ma }) }); App.toast('Đã lưu'); await lai(); } }); };
    veDs();
    on(d, 'click', '[data-moi]', () => sua());
    on(d, 'click', '[data-sua]', b => sua(tim(b.dataset.sua)));
    on(d, 'click', '[data-la]', b => App.lam(b, async () => { await api.post('/api/dv/danh-muc', { ten: k.la[+b.dataset.la].ten }); await lai(); }, 'Đã đưa vào danh mục'));
    for (const v of ['len', 'xuong']) on(d, 'click', `[data-${v}]`, b => App.lam(b, async () => { await api.post('/api/dv/danh-muc/xep', { id: +b.dataset[v], len: v === 'len' }); await lai(); }));
    on(d, 'click', '[data-xoa]', b => { const x = tim(b.dataset.xoa); App.modal({ tieuDe: `Bỏ danh mục ${x.ten}?`, rong: 'nho', nut: 'Bỏ danh mục', than: html`<div class="luoi mot">${x.so ? o(`Chuyển ${x.so} hạng mục sang`, chon('sang', [...k.ds.filter(y => y.id !== x.id).map(y => [y.id, y.ten]), ['0', 'Để chưa xếp loại']], '', { rong: 'Chọn danh mục nhận' }), { bat: true }) : html`<p class="mo">Chưa có hạng mục nào dùng danh mục này.</p>`}</div>`,
      luu: async f => { if (x.so && !f.sang) throw new Error('Chọn danh mục nhận'); await api.post('/api/dv/danh-muc/bo', { id: x.id, sang: f.sang || '' }); App.toast('Đã bỏ danh mục'); await lai(); } }); });
  };
})();
