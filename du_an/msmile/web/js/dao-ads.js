'use strict';
/* Màn Tăng, tắt, lên camp. Thẻ Quyết định ở len-camp.js. Tệp này là khung màn và thẻ Tra cứu: kết quả từng camp trong kỳ, số ở api_dao_ads.py, mức đánh giá giống Phân tích Ads.
   Lời khuyên cho camp đang bật lấy từ máy chủ (khuyen), cùng luật với thẻ Quyết định. Lọc thì thay phần danh sách tại chỗ, không tải lại */
(() => {
  _i.dao_ads ??= 'M12 4v16M4 9l4-4 4 4M12 15l4 4 4-4';
  const MAN = 'dao-ads', TOI_DA = 200, CAO = 12; // thanh ROAS đầy ở mức 12
  const DS = [['nay', 'Hôm nay'], ['qua', 'Hôm qua'], ['3', '3 ngày'], ['', '7 ngày'], ['30', '30 ngày'], ['thang', 'Tháng này'], ['truoc', 'Tháng trước'], ['chon', 'Chọn ngày…']], NHANH = ['nay', 'qua', '3', '', '30', 'thang'];
  const XEM = [['camp', 'Chiến dịch'], ['ma', 'Mã hàng'], ['page', 'Page'], ['tk', 'Tài khoản']], TT = [['bat', 'Đang bật'], ['tat', 'Đã tắt'], ['het', 'Tất cả']];
  /* Thứ tự này cũng là thứ tự hiện: đang mất tiền đứng trước. [kết quả, lớp màu] */
  const MUC = { phi: ['Không ra đơn', 'xau'], yeu: ['Yếu', 'xau'], tot: ['Tốt', 'tot'], dat: ['Đạt', 'dang'], it: ['Chi còn ít', ''] }, THU = Object.keys(MUC);
  const COT = [['viec', 'Kết quả'], ['roas', 'ROAS'], ['chi', 'Tiền chi'], ['dt', 'Doanh thu'], ['don', 'Đơn'], ['hh', 'Hoa hồng ước tính']];
  const so = v => fmt.so(Math.round(v)), rs = v => v == null ? '–' : v.toLocaleString('vi-VN', { maximumFractionDigits: v < 10 ? 2 : 1 });
  const hoaHong = o => o.chi || o.dt ? Math.round((o.dt * .82 * .42 - o.chi * 1.08) / 1.01) : 0, roas = o => o.chi ? o.dt / o.chi : null; // cùng công thức với api_phan_tich.py
  let D = null, S = null, el = null, doi = null;

  /* ---------- Số ---------- */
  const tong = a => a.reduce((t, v) => t + v, 0);
  const them = o => Object.assign(o, { roas: roas(o), hh: hoaHong(o), muc: muc(o) });
  /* it: chưa đủ chi để kết luận. phi: chi đủ mà chưa ra đơn. yeu, dat, tot: theo ngưỡng chung của đội */
  const muc = o => { const g = D.nguong, r = roas(o); return o.chi < g.chi ? 'it' : !o.don ? 'phi' : r >= g.tot ? 'tot' : r >= g.toi_thieu ? 'dat' : 'yeu'; };
  const doc = d => { D = MS.nhoAnh(d); D.ds = d.camp.map((c, i) => them({ ...c, i, ngay: { chi: c.chi, dt: c.dt, don: c.don }, chi: tong(c.chi), dt: tong(c.dt), don: tong(c.don) })); };
  const gop = k => { const m = new Map(); for (const c of D.ds) { const t = c[k] || 'Chưa rõ'; if (!m.has(t)) m.set(t, { ten: t, chi: 0, dt: 0, don: 0, tin_nhan: 0, camp: 0, bat: 0 }); const o = m.get(t); for (const x of ['chi', 'dt', 'don', 'tin_nhan']) o[x] += c[x] || 0; o.camp++; o.bat += c.bat ? 1 : 0; } return [...m.values()].map(them); };
  /* ROAS của 3 ngày cuối, để biết camp đang lên hay xuống. Khoảng ngắn quá thì không so */
  const baNgay = c => { if (D.ngay.length < 5 || !c.ngay || c.tuoi <= 3) return null; const [chi, dt] = ['chi', 'dt'].map(k => tong(c.ngay[k].slice(-3))); return chi ? dt / chi : null; };
  const goi = (k, v) => { const t = D.ten_goi?.[k]?.[v]; return !t ? v : k === 'tk' ? `${v} (${t})` : `${v} ${t}`; };
  const viSao = c => {
    if (!c.chi) return c.don ? `Không chi trong khoảng này, vẫn có ${so(c.don)} đơn` : 'Khoảng này chưa chi';
    if (c.muc === 'it') return `Mới chi dưới ${fmt.tien(D.nguong.chi)}, chưa kết luận`;
    if (c.muc === 'phi') return D.thieu_id ? 'Có thể do đơn cũ thiếu ID quảng cáo' : c.tin_nhan ? `Có ${so(c.tin_nhan)} tin nhắn chưa chốt: xem tư vấn, giá, mẫu` : 'Chưa có tin nhắn: xem nội dung, đối tượng';
    if (c.muc === 'yeu') return c.roas < D.hoa_von ? D.thieu_id ? 'Dưới hòa vốn, có thể do đơn cũ thiếu ID' : 'Dưới hòa vốn, đang lỗ' : `Còn lãi nhưng dưới mức ${rs(D.nguong.toi_thieu)} của đội`;
    if (c.ngay && !c.bat) return c.muc === 'tot' ? 'Đã tắt, ROAS tốt' : 'Đã tắt, có lãi';
    const b = baNgay(c);
    if (c.muc === 'tot') return b != null && b < D.nguong.tot ? `3 ngày cuối giảm còn ${rs(b)}` : 'ROAS tốt';
    return b != null && b < D.nguong.toi_thieu ? `Có lãi, nhưng 3 ngày cuối còn ${rs(b)}: theo dõi sát` : 'Có lãi, đạt mức của đội';
  };

  /* ---------- Vẽ một ô ---------- */
  const nhan = c => html`<span class="tt ${MUC[c.muc][1]}">${MUC[c.muc][0]}</span>`;
  const VIEC = { tat: 'Tắt', giam: 'Giảm', tang: 'Tăng', giu: 'Giữ', thu: 'Chờ thêm số' };
  const khuyen = c => { const k = c.khuyen; return k ? html`<small class="ta-khuyen qd-${k.nhom}" title="${k.noi}">Nên làm: ${k.nhom === 'canh' ? 'không tăng' : VIEC[k.hanh_dong].toLowerCase()}${['tang', 'giam'].includes(k.hanh_dong) ? ` ${Math.abs(k.pt)}%` : ''}</small>` : ''; };
  const thanh = o => html`<div class="ta-r ${o.muc} ${o.roas >= D.hoa_von ? 'lai' : ''}"><b class="so">${rs(o.roas)}</b><span aria-hidden="true"><i style="width:${Math.min(100, (o.roas || 0) / CAO * 100).toFixed(1)}%"></i><em style="left:${(D.hoa_von / CAO * 100).toFixed(1)}%"></em></span></div>`;
  const xu = c => { const b = baNgay(c); if (b == null || !c.roas) return ''; const l = b / c.roas - 1; return Math.abs(l) <= .1 ? '' : html`<small class="${l > 0 ? 'kd-tot' : 'kd-xau'}" title="ROAS 3 ngày cuối của khoảng, so với cả khoảng">3 ngày cuối ${rs(b)}${l > 0 ? ' ▲' : ' ▼'}</small>`; };
  const tien = (o, t) => html`<td class="phai-chu so" data-nhan="Tiền chi">${fmt.tien(o.chi)}${t || ''}</td><td class="phai-chu so" data-nhan="Doanh thu">${fmt.tien(o.dt)}</td><td class="phai-chu so" data-nhan="Đơn">${so(o.don)}</td><td class="phai-chu so ${o.hh < 0 && !D.thieu_id ? 'kd-xau' : o.hh > 0 ? 'kd-tot' : ''}" data-nhan="Hoa hồng ước tính">${fmt.tien(o.hh)}</td>`;
  const phu = c => [c.page && goi('page', c.page), c.tk && goi('tk', c.tk), c.tuoi && `chạy ${c.tuoi} ngày`, S.tt === 'het' && (c.bat ? 'đang bật' : 'đã tắt')].filter(Boolean).join(' · ');

  /* ---------- Danh sách ---------- */
  const dauBang = ten => html`<thead><tr><th>${ten}</th>${COT.map(([k, t]) => html`<th class="${['viec', 'roas'].includes(k) ? '' : 'phai-chu'}" ${S.xep === k ? new An(`aria-sort="${S.xuoi || k === 'viec' ? 'ascending' : 'descending'}"`) : ''}><button type="button" class="ta-xep" data-xep="${k}">${t}${S.xep === k ? k === 'viec' ? '' : S.xuoi ? ' ↑' : ' ↓' : ''}</button></th>`)}</tr></thead>`;
  const theoMuc = (a, b) => THU.indexOf(a.muc) - THU.indexOf(b.muc) || (a.muc === 'tot' ? b.hh - a.hh : b.chi - a.chi);
  const xep = ds => [...ds].sort(S.xep === 'viec' ? S.xem === 'camp' ? theoMuc : (a, b) => b.chi - a.chi : (a, b) => ((b[S.xep] ?? -1) - (a[S.xep] ?? -1)) * (S.xuoi ? -1 : 1) || b.chi - a.chi);
  const hopTim = () => { const ts = bo_dau(S.tim).split(' ').filter(Boolean); return c => { const s = bo_dau([c.ten, c.ma, c.page && goi('page', c.page), c.tk && goi('tk', c.tk)].join(' ')); return ts.every(t => s.includes(t)); }; };
  const bo_dau = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
  /* Camp khớp mọi điều kiện trừ thẻ việc, để thẻ nào cũng đếm đúng */
  const nen = () => { const h = hopTim(); return D.ds.filter(c => (S.tt === 'het' || !!c.bat === (S.tt === 'bat')) && (!S.o || (c[S.o[0]] || 'Chưa rõ') === S.o[1]) && h(c)); };
  function ve1() {
    const laCamp = S.xem === 'camp', goc = laCamp ? nen() : gop(S.xem).filter(o => hopTim()({ ten: goi(S.xem, o.ten) }));
    $$('[data-xem]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.xem === S.xem)));
    $$('[data-tt]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tt === S.tt)));
    $('[data-nhom-tt]', el).hidden = !laCamp;
    ve($('[data-o]', el), S.o && laCamp ? html`<button type="button" class="nut" data-bo-o title="Bỏ lọc">${XEM.find(x => x[0] === S.o[0])[1]}: ${goi(...S.o)}${icon('dong')}</button>` : '');
    ve($('[data-the]', el), laCamp ? html`<div class="ta-the" role="group" aria-label="Lọc theo kết quả">${[['', 'Tất cả', ''], ...THU.map(k => [k, ...MUC[k]])].map(([k, t, m]) => { const ds = goc.filter(c => !k || c.muc === k); return html`<button type="button" data-viec="${k}" class="${m}" aria-pressed="${String(S.viec === k)}"><span>${t}</span><b class="so">${so(ds.length)}</b><small class="so">chi ${fmt.tien(tong(ds.map(c => c.chi)))}</small></button>`; })}</div>`
      : html`<p class="mo ta-loi">Gồm cả camp đã tắt. Bấm một dòng để xem các camp bên trong.</p>`);
    const ds = xep(laCamp ? goc.filter(c => !S.viec || c.muc === S.viec) : goc), h = document.createElement('div'); h.className = 'bang the ta-bang'; $('[data-ds]', el).replaceChildren(h); doi = null;
    if (!ds.length) return ve(h, laCamp && S.tt === 'bat' && !D.ds.some(c => c.bat) ? trong('Không có camp nào đang bật', 'Chọn Đã tắt hoặc Tất cả để xem camp đã chạy trong khoảng này.') : !D.ds.length ? trong('Chưa có số cho khoảng ngày này', `Số mới đủ tới ${fmt.ngay(D.ngay_du)}.`) : trong('Không có dòng nào khớp', 'Đổi điều kiện lọc hoặc chọn khoảng ngày khác.'));
    doi = App.chiaTrang(h, ds, tr => { let cu = ''; return html`<table>${dauBang(XEM.find(x => x[0] === S.xem)[1])}<tbody>${tr.map(c => {
      if (!laCamp) return html`<tr data-nhom="${c.ten}"><td class="dau-the"><button type="button" class="ta-ten">${S.xem === 'ma' && c.ten !== 'Chưa rõ' ? MS.anh(c.ten, 'be') : ''}<span><b>${goi(S.xem, c.ten)}</b><small>${so(c.camp)} camp, ${so(c.bat)} đang bật</small></span></button></td><td class="ta-viec" data-nhan="Kết quả">${nhan(c)}<small>${viSao(c)}</small></td><td data-nhan="ROAS">${thanh(c)}</td>${tien(c)}</tr>`;
      const dau = S.xep === 'viec' && !S.viec && cu !== c.muc; cu = c.muc;
      return html`${dau ? html`<tr class="ta-muc ${MUC[c.muc][1]}"><td colspan="7">${MUC[c.muc][0]}</td></tr>` : ''}<tr data-camp="${c.i}"><td class="dau-the"><button type="button" class="ta-ten" title="${c.ten}">${c.ma ? MS.anh(c.ma, 'be') : ''}<span><b>${c.ten}</b><small>${phu(c)}</small></span></button></td>
        <td class="ta-viec" data-nhan="Kết quả">${nhan(c)}<small>${viSao(c)}</small>${khuyen(c)}</td><td data-nhan="ROAS">${thanh(c)}${xu(c)}</td>${tien(c, c.bat && c.ngan_sach ? html`<small class="mo">Đặt ${fmt.tien(c.ngan_sach)}/ngày</small>` : '')}</tr>`; })}</tbody></table>`; });
  }

  /* ---------- Một camp ---------- */
  function moCamp(c) {
    const ds = D.ngay.map((n, i) => ({ ngay: n, chi: c.ngay.chi[i], dt: c.ngay.dt[i], don: c.ngay.don[i] })).filter(o => o.chi || o.dt || o.don).reverse(), dinh = Math.max(1, ...ds.map(o => Math.max(o.chi, o.dt)));
    const d = App.modal({ tieuDe: c.ten, rong: 'rong', than: html`<div class="ta-mot"><p class="ta-kl">${nhan(c)} <b>${viSao(c)}</b></p>${c.khuyen ? html`<p class="ta-khuyen-to qd-${c.khuyen.nhom}">${khuyen(c)}<span>${c.khuyen.noi}</span></p>` : ''}<p class="mo">${[c.ma, phu(c), c.bat ? 'đang bật' : 'đã tắt', c.bat && c.ngan_sach && `ngân sách ${fmt.tien(c.ngan_sach)}/ngày`].filter((x, i, a) => x && a.indexOf(x) === i).join(' · ')}</p>
      <div class="dai-so">${oSo({ ten: 'Tiền chi', so: fmt.tien(c.chi) })}${oSo({ ten: 'Doanh thu', so: fmt.tien(c.dt), phu: `${so(c.don)} đơn` })}${oSo({ ten: 'ROAS', so: rs(c.roas), phu: `Hòa vốn ${rs(D.hoa_von)}` })}${oSo({ ten: 'Hoa hồng ước tính', so: fmt.tien(c.hh) })}</div>
      <h3>Từng ngày</h3><p class="chu-giai"><span><i class="mau" style="background:var(--m2)"></i>Tiền chi</span><span><i class="mau" style="background:var(--m3)"></i>Doanh thu</span></p><div class="bang" data-tung></div>
      <div class="ta-nut">${DK.duoc() ? html`<button type="button" class="nut chinh" data-dk>Bật tắt, nhân bản</button>` : html`<button type="button" class="nut" data-chep>Chép tên để tìm trên Facebook</button>`}<button type="button" class="nut ${DK.duoc() ? '' : 'chinh'}" data-pt>Mở trong Phân tích Ads</button></div></div>` });
    App.chiaTrang($('[data-tung]', d), ds, tr => html`<table><thead><tr><th>Ngày</th><th class="ta-cot"></th><th class="phai-chu">Tiền chi</th><th class="phai-chu">Doanh thu</th><th class="phai-chu">Đơn</th><th class="phai-chu">ROAS</th></tr></thead><tbody>${tr.map(o => html`<tr><td class="so">${fmt.ngayNgan(o.ngay)}</td><td class="ta-cot" aria-hidden="true"><i style="width:${(o.chi / dinh * 100).toFixed(1)}%"></i><i style="width:${(o.dt / dinh * 100).toFixed(1)}%"></i></td><td class="phai-chu so">${fmt.tien(o.chi)}</td><td class="phai-chu so">${fmt.tien(o.dt)}</td><td class="phai-chu so">${so(o.don)}</td><td class="phai-chu so">${rs(roas(o))}</td></tr>`)}</tbody></table>`);
    on(d, 'click', '[data-dk]', b => DK.mo(b, { camp: c.ten, tk: c.tk }));
    on(d, 'click', '[data-chep]', () => App.chep(c.ten, 'Đã chép tên chiến dịch'));
    on(d, 'click', '[data-pt]', () => { d.close(); App.diToi('phan-tich', { ky: 'chon', tu: D.tu, den: D.den < homNay() ? D.den : homNay(), tim: c.ten.replace(/,/g, ' '), tk: c.tk }); });
  }

  /* ---------- Cách tính, nguồn số ---------- */
  function nguon() {
    const T = them({ chi: tong(D.ds.map(c => c.chi)), dt: tong(D.ds.map(c => c.dt)), don: tong(D.ds.map(c => c.don)) }), g = D.nguong, khop = ['chi', 'dt', 'don'].every(k => T[k] === D.tong[k]);
    return html`<details class="khoi ta-nguon"><summary>Cách tính và nguồn số</summary><dl>${[
      ['ROAS', `Doanh thu đơn đã chốt có gắn camp, chia tiền chi. Vạch đứng trên thanh là mức hòa vốn ${rs(D.hoa_von)}, dưới mức đó hoa hồng ước tính bị âm.`],
      ['Hoa hồng ước tính', '(Doanh thu × 82% × 42% − tiền chi × 1,08) chia 1,01, đúng công thức của Phân tích Ads. Chưa trừ đơn hoàn thật.'],
      ['Tốt, Đạt, Yếu', `ROAS của cả kỳ: tốt từ ${rs(g.tot)}, đạt từ ${rs(g.toi_thieu)}, thấp hơn là yếu. Chi dưới ${fmt.tien(g.chi)} thì chưa kết luận.`],
      ['Nên làm', 'Lấy từ thẻ Quyết định ngày mai: tính trên 3 ngày gần nhất, có trừ hoàn hàng. Vì vậy camp ROAS tốt vẫn có thể không nên tăng.'],
      ['Đơn chưa tính', `${so(D.khac?.don || 0)} đơn (${fmt.tien(D.khac?.dt || 0)}) không gắn camp nào, ${so(D.sai_id?.don || 0)} đơn (${fmt.tien(D.sai_id?.dt || 0)}) có ID nhưng không tìm ra camp.`],
      ['Đối chiếu', khop ? 'Cộng từng camp đúng bằng tổng của màn Phân tích Ads.' : 'Cộng từng camp đang lệch với tổng của màn Phân tích Ads, hãy báo người phụ trách phần mềm.']].map(([a, b]) => html`<dt>${a}</dt><dd>${b}</dd>`)}</dl><p class="mo">Màn này chỉ gợi ý. Bật, tắt, đổi ngân sách vẫn do người phụ trách làm trên Facebook.</p></details>`;
  }

  /* Bấm tên camp ở thẻ Quyết định: mở số từng ngày, 30 ngày gần nhất */
  let nho30 = null;
  const moTu = (nut, ten, tk) => App.lam(nut, async () => {
    nho30 ??= api.get('/api/ads/dao', { ky: '30' }).catch(e => { nho30 = null; throw e; });
    doc(await nho30); S ??= { tt: '' };
    const c = D.ds.find(x => x.ten === ten && x.tk === tk); if (!c) throw new Error('Camp này chưa có số trong 30 ngày gần nhất');
    moCamp(c);
  });

  App.page(MAN, {
    ten: 'Tăng, tắt, lên camp', icon: 'dao_ads', nhom: 'Marketing', quyen: ['ms_ads', 'ms_camp'],
    async render(host, q) {
      const duocQd = App.co('ms_camp'), duocTra = App.co('ms_ads'), tra = duocTra && (!duocQd || q.the === 'tra-cuu'), nb = duocQd && q.the === 'nhan-ban', nut = (k, t, chon) => html`<button type="button" data-the-man="${k}" aria-pressed="${String(chon)}">${t}</button>`; nho30 = null;
      const the = duocQd ? html`<div class="tab ta-the-man" role="group" aria-label="Phần xem">${nut('', 'Quyết định ngày mai', !tra && !nb)}${nut('nhan-ban', 'Nhân bản', nb)}${duocTra ? nut('tra-cuu', 'Tra cứu camp', tra) : ''}</div>` : '';
      on(host, 'click', '[data-the-man]', b => App.diToi(MAN, b.dataset.theMan ? { the: b.dataset.theMan } : {}));
      if (tra) return traCuu(host, q, the);
      if (nb) {
        ve(host, html`<div class="dau"><div><h1>Tăng, tắt, lên camp</h1><p class="mo">Chọn camp, nhóm, bài cần nhân, rồi chọn cách nhân</p></div>${the}</div><div data-nb></div>`);
        return App.nhanBan($('[data-nb]', host), q);
      }
      const m = /^\d{4}-\d\d-\d\d$/.test(q.ngay || '') ? q.ngay : congNgay(homNay(), 1);
      ve(host, html`<div class="dau"><div><h1>Tăng, tắt, lên camp</h1><p class="mo">Việc cho ${thuNgay(m)}</p></div>${the}</div><div data-qd></div>`);
      await App.quyetDinh($('[data-qd]', host), q, { moCamp: duocTra ? moTu : null });
    },
  });
  async function traCuu(host, q, the) {
      let k = DS.some(x => x[0] === q.ky) ? q.ky : ''; if (k === 'chon' && !ky.hopLe(q.tu, q.den)) k = '';
      const [tu, den] = k === 'chon' ? [q.tu, q.den] : k === 'truoc' ? ky.khoang(k) : ['', ''];
      const [d] = await Promise.all([api.get('/api/ads/dao', tu ? { tu, den } : k ? { ky: k } : {}), App.co('ms_camp') && DK.tai()]); el = host;
      const co = (ds, v, md) => ds.some(x => x[0] === v) ? v : md, o = String(q.o || '').split('~');
      S = { xem: co(XEM, q.xem, 'camp'), tt: co(TT, q.tt, 'het'), viec: THU.includes(q.viec) ? q.viec : '', xep: co(COT, q.xep, 'viec'), xuoi: q.xuoi === '1', tim: q.tim || '', o: o.length > 1 && XEM.some(x => x[0] === o[0]) ? [o[0], o.slice(1).join('~')] : null };
      const loc = () => ({ xem: S.xem === 'camp' ? '' : S.xem, tt: S.tt === 'het' ? '' : S.tt, viec: S.viec, xep: S.xep === 'viec' ? '' : S.xep, xuoi: S.xuoi ? 1 : '', tim: S.tim, o: S.o ? S.o.join('~') : '' });
      const kyQ = () => ({ the: 'tra-cuu', ...(k === 'chon' ? { ky: k, tu, den } : { ky: k }) }), ghi = () => { MS.ghiQ(MAN, { ...kyQ(), ...loc() }); ve1(); };
      const di = (k1, a, b) => App.diToi(MAN, MS.sach({ the: 'tra-cuu', ...(k1 === 'chon' ? { ky: k1, tu: a, den: b } : { ky: k1 }), ...loc() }));
      const doiKy1 = k1 => k1 === 'chon' ? hopKy(d.tu || homNay(), d.den || homNay(), (a, b) => { if (soNgay(a, b) >= TOI_DA) throw new Error(`Chọn tối đa ${TOI_DA} ngày`); di('chon', a, b); }) : di(k1);
      if (!d.co_du_lieu) return ve(el, html`<div class="dau"><h1>Tăng, tắt, lên camp</h1>${the}</div>${App.ads.chuaCo}`);
      doc(d); const t = d.tong, am = t.hoa_hong < 0;
      ve(el, html`<div class="dau"><div><h1>Tăng, tắt, lên camp</h1><p class="mo">${ky.chu(d.tu, d.den)}. Số đủ tới ${fmt.ngay(d.ngay_du)}${d.nap_luc ? `, nạp lúc ${fmt.gio(d.nap_luc)}` : ''}</p></div>
          ${the}</div><div class="loc ta-ky"><div class="tab" role="group" aria-label="Khoảng ngày">${DS.filter(x => NHANH.includes(x[0])).map(([i, c]) => html`<button type="button" data-ky="${i}" aria-pressed="${String(i === k)}">${c}</button>`)}</div>${chon('ky', DS.filter(x => !NHANH.includes(x[0])).map(([i, c]) => [i, i === 'chon' && k === i ? ky.chu(d.tu, d.den) : c]), NHANH.includes(k) ? '' : k, { rong: 'Kỳ khác', nhan: 'Kỳ khác' })}</div>
        ${k === 'nay' || (k === 'qua' && d.ngay_du < d.den) ? html`<p class="nhac">${icon('dong_ho')}<span>${k === 'nay' ? 'Hôm nay' : 'Hôm qua'} chưa đủ số, đơn còn về thêm. Chỉ để theo dõi, chưa nên tăng hay tắt theo số này.</span></p>` : ''}${d.thieu_id ? html`<p class="nhac vang">${icon('canh')}<span>Trước 09/12/2026 nhiều đơn chưa ghi ID quảng cáo, nên camp chạy những ngày đó trông xấu hơn thật.</span></p>` : ''}
        <div class="dai-so">${oSo({ ten: 'Tiền chi', so: fmt.tien(t.chi || 0), phu: 'Mọi camp, kể cả đã tắt' })}${oSo({ ten: 'Doanh thu từ quảng cáo', so: fmt.tien(t.dt || 0), phu: `${so(t.don || 0)} đơn đã chốt có gắn camp` })}${oSo({ ten: 'ROAS', so: rs(t.roas), phu: `Hòa vốn ${rs(d.hoa_von)}, tốt từ ${rs(d.nguong.tot)}` })}${oSo({ ten: 'Hoa hồng ước tính', so: html`<span class="${am && !d.thieu_id ? 'kd-xau' : am ? '' : 'kd-tot'}">${fmt.tien(t.hoa_hong || 0)}</span>`, phu: am ? d.thieu_id ? 'Chưa đủ ID đơn để kết luận' : 'Đang lỗ' : 'Đang lãi, chưa trừ đơn hoàn' })}</div>
        <div class="loc ta-loc"><div class="tab" role="group" aria-label="Xem theo">${XEM.map(([i, c]) => html`<button type="button" data-xem="${i}">${c}</button>`)}</div><div class="tab" role="group" aria-label="Trạng thái camp" data-nhom-tt>${TT.map(([i, c]) => html`<button type="button" data-tt="${i}">${c}</button>`)}</div>
          <input type="search" name="tim" value="${S.tim}" placeholder="Tìm tên camp, mã hàng, Page" aria-label="Tìm tên camp, mã hàng, Page"><span data-o></span></div>
        <div data-the></div><div data-ds></div>${nguon()}`);
      ve1();
      on(el, 'click', '.ta-ky [data-ky]', b => doiKy1(b.dataset.ky)); on(el, 'change', '.ta-ky select', s => { const v = s.value; s.value = NHANH.includes(k) ? '' : k; if (v) doiKy1(v); });
      on(el, 'click', '[data-xem]', b => { S.xem = b.dataset.xem; S.o = null; S.viec = ''; S.tim = $('[name=tim]', el).value = ''; ghi(); });
      on(el, 'click', '[data-tt]', b => { S.tt = b.dataset.tt; ghi(); }); on(el, 'click', '[data-viec]', b => { S.viec = S.viec === b.dataset.viec ? '' : b.dataset.viec; ghi(); $(`[data-viec="${b.dataset.viec}"]`, el)?.focus(); });
      on(el, 'click', '[data-bo-o]', () => { S.o = null; ghi(); }); on(el, 'input', '[name=tim]', i => { S.tim = i.value.trim(); ghi(); });
      on(el, 'click', '[data-xep]', b => { const c = b.dataset.xep; S.xuoi = c === S.xep && c !== 'viec' && !S.xuoi; S.xep = c; ghi(); $(`[data-xep="${c}"]`, el)?.focus(); });
      on(el, 'click', '[data-camp]', r => moCamp(D.ds[r.dataset.camp]));
      on(el, 'click', '[data-nhom]', r => { S.o = [S.xem, r.dataset.nhom]; S.xem = 'camp'; S.tt = 'het'; S.tim = $('[name=tim]', el).value = ''; ghi(); });
  }
})();
