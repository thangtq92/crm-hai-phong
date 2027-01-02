'use strict';
/* Kế hoạch theo cả hợp đồng, năm, quý, tháng, tuần, ngày (DvXem.ky, DvXem.kyLoc) và hộp Danh mục (App.danhMuc). Máy chủ chia kỳ và đếm số, màn chỉ xếp dòng: /api/dv/ke-ky, /api/dv/danh-muc */
(() => {
  const LOAI = [['hd', 'Cả hợp đồng'], ['nam', 'Năm'], ['quy', 'Quý'], ['thang', 'Tháng'], ['tuan', 'Tuần'], ['ngay', 'Ngày']], TEN_CON = { nam: 'Theo năm', quy: 'Theo quý', thang: 'Theo tháng', tuan: 'Theo tuần', ngay: 'Theo ngày' };
  const S = { loai: LOAI.some(l => l[0] === nho.lay('dv-ky-loai')) ? nho.lay('dv-ky-loai') : 'thang', ky: '', chia: nho.lay('dv-ky-chia') === 'con' ? 'con' : 'nhom', ngay: '' }; /* ngay: ngày đang chọn trong tuần, '' là cả tuần */
  const dem = x => html`<small class="so">${x.xong}/${x.tong} xong${x.tre ? html`, <b class="qua-han">${x.tre} trễ</b>` : ''}</small>`;
  const thanh = x => html`<span class="kk-thanh" aria-hidden="true"><i style="width:${x.tong ? Math.round(x.xong / x.tong * 100) : 0}%"></i></span>`;

  /* con: việc nằm ở tầng mấy dưới việc trên cùng, 0 là việc trên cùng */
  const dong = (h, con, chaTen) => html`<tr data-dv-mo="${h.id}" class="${con ? 'kk-con' : ''} ${h.nen ? 'kk-nen' : ''}" ${con ? html`style="--tang:${+con}"` : ''}><td class="dau-the"><button type="button" class="dv-ten">${h.ten}</button><span class="dv-dau">${Dv.dau(h, true)}</span>${chaTen ? html`<small class="mo">Thuộc: ${chaTen}</small>` : ''}${h.nen ? html`<small class="mo">Hạn ngoài kỳ này, không đếm</small>` : ''}</td><td data-nhan="Người làm">${Dv.lam(h)}</td>
    <td data-nhan="Người duyệt" class="${h.duyet_id ? '' : 'bo-dd'}">${h.duyet_id ? App.tenNV(h.duyet_id) : html`<span class="mo">Ai có quyền</span>`}</td><td data-nhan="Hạn">${Dv.han(h)}</td><td data-nhan="Trạng thái">${Dv.nhan(h)}</td></tr>`;
  const dau = (ten, x) => html`<tr class="kk-dau"><th colspan="5"><b>${ten}</b>${dem(x)}${thanh(x)}</th></tr>`;
  const bang = than => html`<div class="bang the"><table class="dv-bang kk-bang"><thead><tr><th>Công việc</th><th>Người làm</th><th>Người duyệt</th><th>Hạn</th><th>Trạng thái</th></tr></thead><tbody>${than}</tbody></table></div>`;

  const cumNhom = (n, dong) => html`${dau(n.ten ? (n.cha ? `${n.cha} / ${n.ten}` : n.ten) : 'Chưa xếp danh mục', n)}${dong}`;
  const theoNhom = d => {
    const co = new Map(d.ds.map(h => [h.id, h])), goc = d.ds.filter(h => !co.has(h.cha_id)), con = new Map();
    for (const h of d.ds) if (co.has(h.cha_id)) con.set(h.cha_id, [...(con.get(h.cha_id) || []), h]);
    const cay = (h, tang, qua) => qua.has(h.id) ? '' : html`${dong(h, tang)}${(con.get(h.id) || []).map(c => cay(c, tang + 1, new Set([...qua, h.id])))}`;
    return d.nhom.map(n => {
      const ds = goc.filter(h => (h.nhom || '') === n.ten); /* cả nhánh đi theo danh mục của việc trên cùng, giống cách máy chủ đếm */
      return cumNhom(n, ds.map(h => cay(h, 0, new Set())));
    });
  };
  const theoCon = d => { const co = new Map(d.ds.map(h => [h.id, h])); return d.con.filter(c => c.tong).map(c => html`${dau(c.ten, c)}${d.ds.filter(h => !h.nen && h.han >= c.tu && h.han <= c.den).map(h => dong(h, false, co.get(h.cha_id)?.ten))}`); };

  /* Một ngày trong tuần: chỉ việc tới hạn ngày đó, xếp theo danh mục của việc trên cùng. ds: đủ dòng của ngày, kèm các việc phía trên để biết tên */
  const demDs = ds => ({ tong: ds.length, xong: ds.filter(h => h.tt === 3).length, tre: ds.filter(h => h.tre).length });
  const motNgay = (d, ds, ngay, chia) => {
    const co = new Map(ds.map(h => [h.id, h])), viec = ds.filter(h => !h.nen && h.han === ngay), dongNgay = h => dong(h, false, co.get(h.cha_id)?.ten);
    if (chia === 'con') return html`${dau(d.con.find(c => c.ma === ngay).ten, demDs(viec))}${viec.map(dongNgay)}`;
    const goc = h => { const qua = new Set(); while (co.has(h.cha_id) && !qua.has(h.id)) { qua.add(h.id); h = co.get(h.cha_id); } return h.nhom || ''; }, theo = Map.groupBy ? Map.groupBy(viec, goc) : viec.reduce((m, h) => m.set(goc(h), [...(m.get(goc(h)) || []), h]), new Map());
    return d.nhom.filter(n => theo.has(n.ten)).map(n => cumNhom({ ...n, ...demDs(theo.get(n.ten)) }, theo.get(n.ten).map(dongNgay)));
  };

  const so = n => n == null ? '–' : fmt.so(n);
  const hopDong = (x, rieng) => !x ? '' : html`<section class="kk-hd"><h2>Đối chiếu hợp đồng</h2>${!x.co ? html`<p class="mo">Chưa có hợp đồng nào đang hiệu lực. <a href="#hop-dong">Mở Hợp đồng</a></p>` : html`
    <p class="mo">${x.tong ? `${x.tong} điều khoản phải làm trong kỳ, ${x.chua_viec ? `${x.chua_viec} điều khoản chưa có việc nào.` : 'điều khoản nào cũng có việc.'}` : 'Kỳ này không có điều khoản nào phải làm.'} ${rieng ? 'Chỉ tính điều khoản của hợp đồng này và phụ lục, không theo bộ lọc.' : 'Tính trên cả dự án, không theo bộ lọc.'}</p>
    ${x.dk.length ? html`<div class="bang the"><table class="dv-bang"><thead><tr><th>Điều khoản</th><th>Việc trong kỳ</th><th>Cam kết</th><th>Đã giao</th><th>Nghiệm thu</th></tr></thead><tbody>${x.dk.map(k => html`<tr><td class="dau-the"><b>${[k.so, k.ten].filter(Boolean).join(' ')}</b><small class="mo">${[k.hd, k.chu_ky].filter(Boolean).join(', ')}</small></td>
      <td data-nhan="Việc trong kỳ">${k.tong ? html`${k.xong}/${k.tong} xong` : html`<em class="dv-uu vuong">Chưa có việc</em>`}</td><td data-nhan="Cam kết" class="${k.o ? '' : 'bo-dd'}">${k.o ? html`${so(k.o.cam)} ${k.don_vi}<small class="mo">${k.o.ten}</small>` : html`<span class="mo">Không có số</span>`}</td><td data-nhan="Đã giao" class="${k.o ? '' : 'bo-dd'}">${k.o ? so(k.o.giao) : ''}</td><td data-nhan="Nghiệm thu" class="${k.o ? '' : 'bo-dd'}">${k.o ? so(k.o.nhan) : ''}</td></tr>`)}</tbody></table></div>${x.tong > x.dk.length ? html`<p class="mo">Còn ${x.tong - x.dk.length} điều khoản, xem ở màn Hợp đồng.</p>` : ''}` : ''}
    ${x.chua_gan ? html`<p class="nhac vang">${icon('canh')}<span><b>${x.chua_gan} việc trong kỳ chưa gắn điều khoản:</b> ${x.ngoai.map((h, i) => html`${i ? ', ' : ''}<button type="button" class="kk-lien" data-dv-mo="${h.id}">${h.ten}</button>`)}${x.chua_gan > x.ngoai.length ? ` và ${x.chua_gan - x.ngoai.length} việc khác` : ''}. Có thể là việc ngoài hợp đồng.</span></p>` : ''}`}</section>`;

  const cacLoai = () => LOAI.filter(l => l[0] !== 'hd' || App.co('hop-dong'));
  DvXem.kyLoc = () => (!cacLoai().some(l => l[0] === S.loai) ? { loai: S.loai = 'thang' } : { loai: S.loai, ...(S.ky ? { ky: S.ky } : {}) });
  const cau = (x, noi) => html`<b class="so">${x.tong}</b> việc tới hạn ${noi}, <b class="so">${x.xong}</b> đã xong, <b class="so ${x.tre ? 'qua-han' : ''}">${x.tre}</b> trễ`;
  let luot = 0;
  DvXem.ky = (el, d, { tai, loc }) => {
    S.ky = d.ky; if (d.loai !== 'tuan' || !d.con.some(c => c.ma === S.ngay)) S.ngay = '';
    const motKy = d.loai === 'ngay', hd = d.loai === 'hd', trongHd = hd && !d.ky;
    ve(el, html`<div class="dv-ky"><div class="kk-chon"><div class="tab" role="group" aria-label="Loại kỳ">${cacLoai().map(([k, t]) => html`<button type="button" data-kk-loai="${k}" aria-pressed="${String(k === d.loai)}">${t}</button>`)}</div>
      ${trongHd ? '' : html`${hd ? html`<div class="kk-hd-chon">${d.cac_hd.length > 1 ? chon('kk_hd', d.cac_hd.map(h => [h.ma, h.ten]), d.ky, { nhan: 'Hợp đồng' }) : html`<b>${d.ten}</b>`}<small class="mo">${fmt.ngay(d.tu)} đến ${fmt.ngay(d.den)}</small></div>` : html`<div class="mk-thang"><button type="button" class="nut-icon" data-kk-ky="${d.truoc}" aria-label="Kỳ trước">${icon('trai')}</button>${motKy ? oNgay('kk_ngay', d.ky, { min: '2000-01-01', max: '2099-12-31', nhan: 'Chọn ngày' }) : html`<b>${d.ten}</b>`}<button type="button" class="nut-icon" data-kk-ky="${d.sau}" aria-label="Kỳ sau">${icon('phai')}</button>${d.ky === d.nay ? '' : html`<button type="button" class="nut" data-kk-ky="${d.nay}">${motKy ? 'Hôm nay' : 'Về kỳ này'}</button>`}</div>`}
      ${motKy ? '' : chon('kk_chia', [['nhom', 'Theo danh mục'], ['con', TEN_CON[d.con_loai]]], S.chia, { nhan: 'Chia theo' })}`}</div>${trongHd ? html`${trong('Chưa có hợp đồng nào đang hiệu lực', 'Thêm hợp đồng, ghi ngày bắt đầu, ngày hết rồi chuyển sang Hiệu lực.')}<p><a class="nut chinh" href="#hop-dong">Mở Hợp đồng</a></p></div>` : html`
      ${d.thieu_den ? html`<p class="nhac vang">${icon('canh')}<span>Hợp đồng này chưa có ngày hết, đang tính tới ${fmt.ngay(d.den)}, việc sau ngày đó chưa hiện. <a href="#hop-dong">Mở Hợp đồng để bổ sung</a></span></p>` : ''}
      ${d.con_loai === 'ngay' && !motKy ? '' : html`<p class="kk-tong" role="status"></p>`}
      ${motKy ? '' : html`<div class="kk-cac ${d.con_loai === 'ngay' ? 'kk-tuan' : ''}" ${d.con_loai === 'ngay' ? html`role="group" aria-label="Chọn ngày trong tuần"` : ''}>${d.con.map(c => { const trong_o = html`<b>${d.con_loai === 'ngay' ? html`<span>${c.ten.split(', ')[0]}</span><span>${c.ten.split(', ')[1]}</span>` : c.ten}</b>${c.tong ? dem(c) : html`<small class="mo">Chưa có việc</small>`}${thanh(c)}`; return d.con_loai === 'ngay' ? html`<button type="button" class="tm-the kk-o ${c.nay ? 'nay' : ''}" data-kk-ngay="${c.ma}" aria-pressed="${String(c.ma === S.ngay)}">${trong_o}</button>` : html`<button type="button" class="tm-the kk-o ${c.nay ? 'nay' : ''}" data-kk-toi="${c.ma}">${trong_o}</button>`; })}</div>`}${d.con_loai === 'ngay' && !motKy ? html`<p class="kk-tong" role="status"></p>` : '' /* dưới bảy ô, để bấm ngày thì các ô không xê dịch */}
      <div data-kk-than></div>
      ${d.keo.length ? html`<details class="kk-keo"><summary>${icon('dong_ho')}<b>${d.keo.length}${d.keo.length === 60 ? ' trở lên' : ''} việc đang làm, hạn ở kỳ sau</b>${icon('xuong')}</summary>${bang(d.keo.map(h => dong(h)))}</details>` : ''}
      <p class="mo kk-ghi">${hd ? 'Gồm mọi việc của dự án tới hạn trong thời hạn hợp đồng. ' : ''}Việc tính vào kỳ theo ngày tới hạn. Việc đã bắt đầu mà hạn ở kỳ sau được liệt kê riêng, không cộng vào số của kỳ này.${d.khong_han ? html` <a href="#ke-hoach?tt=khong_han">${d.khong_han} việc chưa có hạn</a> nên không nằm ở kỳ nào.` : ''}</p>${hopDong(d.hd, hd)}</div>`}`);
    const kh = $('.dv-ky', el), than = $('[data-kk-than]', kh);
    /* Chỉ vẽ lại bảng và dòng tổng. Tuần quá dài nên bị cắt thì xin máy chủ đúng ngày đó, bảng cũ ở yên tới khi có */
    const veThan = (n, x = d) => {
      const c = n && d.con.find(k => k.ma === n), nhieu = x.thieu ? html`<p class="nhac">${icon('canh')}<span>${n ? 'Ngày' : 'Kỳ'} này còn ${x.thieu} việc chưa hiện vì quá dài. ${n ? 'Lọc bớt để xem đủ.' : 'Chọn kỳ ngắn hơn hoặc lọc bớt.'} Các con số vẫn đủ.</span></p>` : '';
      ve($('.kk-tong', kh), c ? html`<span>${cau(c, c.ten)}</span><button type="button" class="nut" data-kk-ngay="">Cả tuần</button>` : html`<span>${cau(d.so, motKy ? 'trong ngày' : 'trong kỳ')}</span>`);
      ve(than, html`${c ? c.tong ? bang(motNgay(x, x.ds, n, S.chia)) : trong('Ngày này chưa có việc nào tới hạn', 'Chọn ngày khác hoặc bấm Cả tuần.') : d.ds.length ? bang(S.chia === 'con' && !motKy ? theoCon(d) : theoNhom(d)) : trong(motKy ? 'Ngày này chưa có việc nào tới hạn' : 'Kỳ này chưa có việc nào tới hạn', 'Đặt hạn cho hạng mục thì việc hiện ở đúng kỳ.')}${nhieu}`);
      const keo = $('.kk-keo', kh); if (keo) keo.hidden = !!n;
    };
    const chonNgay = async n => {
      const l = ++luot; S.ngay = n; $$('.kk-tuan [data-kk-ngay]', kh).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.kkNgay === n)));
      if (!n || !d.thieu || !d.con.find(c => c.ma === n).tong) return veThan(n);
      let x; try { x = await App.nap(than, () => api.get('/api/dv/ke-ky', { ...loc, loai: 'ngay', ky: n })); } catch (e) { if (l === luot) { App.toast(e.message, 'loi'); chonNgay(''); } return; }
      if (l === luot && kh.isConnected) veThan(n, x);
    };
    if (!trongHd) { veThan(d.thieu ? '' : S.ngay); if (S.ngay && d.thieu) chonNgay(S.ngay); }
    on(kh, 'click', '[data-kk-ngay]', b => { const n = b.dataset.kkNgay === S.ngay ? '' : b.dataset.kkNgay, tuNut = !b.dataset.kkNgay && S.ngay; chonNgay(n); if (tuNut) $(`.kk-tuan [data-kk-ngay="${tuNut}"]`, kh)?.focus({ preventScroll: true }); });
    on(kh, 'change', '[name=kk_ngay]', i => { if (DvKy.hopLe(i.value)) toi('ngay', i.value); });
    const toi = (loai, ky) => { luot++; S.loai = loai; S.ky = ky; nho.dat('dv-ky-loai', loai); return tai(); };
    on(kh, 'click', '[data-kk-loai]', b => toi(b.dataset.kkLoai, b.dataset.kkLoai === 'ngay' ? S.ngay : ''));
    on(kh, 'click', '[data-kk-ky]', b => toi(S.loai, b.dataset.kkKy));
    on(kh, 'click', '[data-kk-toi]', b => toi(d.con_loai, b.dataset.kkToi));
    on(kh, 'change', '[name=kk_hd]', s => toi('hd', s.value));
    on(kh, 'change', '[name=kk_chia]', s => { S.chia = s.value; nho.dat('dv-ky-chia', S.chia); chonNgay(S.ngay); });
  };

  /* ---------- Danh mục: thêm, đổi tên, xếp thứ tự, bỏ ---------- */
  App.danhMuc = async () => {
    const dung = x => [x.so && `${x.so} hạng mục`, x.yc && `${x.yc} yêu cầu`].filter(Boolean).join(', ');
    let k; try { k = await api.get('/api/dv/danh-muc'); } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: 'Danh mục công việc', than: html`<div class="kk-dm"></div>` }), noi = $('.kk-dm', d), tim = id => k.ds.find(x => x.id === +id);
    const goc = id => k.ds.filter(x => !x.cha_id && x.id !== id), nutI = (thuoc, id, i, ten, tat) => html`<button type="button" class="nut-icon" data-${thuoc}="${id}" aria-label="${ten}" title="${ten}" ${tat ? 'disabled' : ''}>${icon(i)}</button>`;
    const veDs = () => ve(noi, html`<p class="mo">Mỗi danh mục có thể chia thêm một cấp. Đổi tên ở đây thì hạng mục đang dùng cũng đổi theo.</p>${k.ds.length ? html`<ul class="dv-gd-sua">${k.ds.map(x => { const cung = k.ds.filter(y => y.cha_id === x.cha_id), i = cung.indexOf(x); return html`<li class="${x.cha_id ? 'con' : ''}"><div><b>${x.ten}</b><small class="mo">${dung(x) || 'Chưa dùng'}</small></div>${nutI('len', x.id, 'xuong', `Đưa ${x.ten} lên`, !i)}${nutI('xuong', x.id, 'xuong', `Đưa ${x.ten} xuống`, i === cung.length - 1)}${nutI('sua', x.id, 'sua', `Sửa ${x.ten}`)}${nutI('xoa', x.id, 'xoa', `Bỏ ${x.ten}`)}</li>`; })}</ul>` : html`<p class="mo">Chưa có danh mục nào.</p>`}
      ${k.la.length ? html`<h3>Đang dùng nhưng chưa có trong danh mục</h3><ul class="dv-gd-sua">${k.la.map((x, i) => html`<li><div><b>${x.ten}</b><small class="mo">${x.so} hạng mục</small></div><button type="button" class="nut" data-la="${i}">Đưa vào</button></li>`)}</ul>` : ''}<button type="button" class="nut chinh" data-moi>${icon('them')}Thêm danh mục</button>`);
    const lai = async () => { k = await api.get('/api/dv/danh-muc'); veDs(); App.lamMoi(); };
    const sua = x => { const ma = Dv.maMoi(), coCon = x && k.ds.some(y => y.cha_id === x.id); App.modal({ tieuDe: x ? 'Sửa danh mục' : 'Thêm danh mục', rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot">${o('Tên danh mục', html`<input name="ten" maxlength="40" autocomplete="off" value="${x?.ten || ''}">`, { bat: true })}${coCon ? '' : o('Nằm trong', chon('cha_id', goc(x?.id).map(y => [y.id, y.ten]), x?.cha_id || '', { rong: 'Danh mục chính' }))}</div>`,
      luu: async f => { await api.post('/api/dv/danh-muc', { ...f, ...(x ? { id: x.id } : { ma_gui: ma }) }); App.toast('Đã lưu'); await lai(); } }); };
    veDs();
    on(d, 'click', '[data-moi]', () => sua());
    on(d, 'click', '[data-sua]', b => sua(tim(b.dataset.sua)));
    on(d, 'click', '[data-la]', b => App.lam(b, async () => { await api.post('/api/dv/danh-muc', { ten: k.la[+b.dataset.la].ten }); await lai(); }, 'Đã đưa vào danh mục'));
    for (const v of ['len', 'xuong']) on(d, 'click', `[data-${v}]`, b => App.lam(b, async () => { await api.post('/api/dv/danh-muc/xep', { id: +b.dataset[v], len: v === 'len' }); await lai(); }));
    on(d, 'click', '[data-xoa]', b => { const x = tim(b.dataset.xoa); App.modal({ tieuDe: `Bỏ danh mục ${x.ten}?`, rong: 'nho', nut: 'Bỏ danh mục', than: html`<div class="luoi mot">${dung(x) ? o(`Chuyển ${dung(x)} sang`, chon('sang', [...k.ds.filter(y => y.id !== x.id).map(y => [y.id, y.ten]), ['0', 'Để chưa xếp loại']], '', { rong: 'Chọn danh mục nhận' }), { bat: true }) : html`<p class="mo">Chưa có hạng mục, yêu cầu nào dùng danh mục này.</p>`}</div>`,
      luu: async f => { if (dung(x) && !f.sang) throw new Error('Chọn danh mục nhận'); await api.post('/api/dv/danh-muc/bo', { id: x.id, sang: f.sang || '' }); App.toast('Đã bỏ danh mục'); await lai(); } }); });
  };
})();
