'use strict';
/* Màn Tăng, tắt, lên camp. Thẻ Quyết định ở len-camp.js. Tệp này là khung màn và thẻ Tra cứu: kết quả từng camp trong kỳ, số ở api_dao_ads.py, mức đánh giá giống Phân tích Ads.
   Lời khuyên cho camp đang bật lấy từ máy chủ (khuyen), cùng luật với thẻ Quyết định. Lọc thì thay phần danh sách tại chỗ, không tải lại */
(() => {
    const MAN = 'dao-ads', TOI_DA = 200, CAO = 12; // thanh ROAS đầy ở mức 12
  const DS = [['nay', 'Hôm nay'], ['qua', 'Hôm qua'], ['3', '3 ngày'], ['', '7 ngày'], ['30', '30 ngày'], ['thang', 'Tháng này'], ['truoc', 'Tháng trước'], ['chon', 'Chọn ngày…']];
  const XEM = [['camp', 'Chiến dịch'], ['ma', 'Mã hàng'], ['page', 'Page'], ['tk', 'Tài khoản']], TT = [['bat', 'Đang bật'], ['tat', 'Đã tắt'], ['het', 'Tất cả']];
  /* Thứ tự này cũng là thứ tự hiện: đang mất tiền đứng trước. [kết quả, lớp màu] */
  const MUC = { phi: ['Không ra đơn', 'xau'], yeu: ['Yếu', 'xau'], tot: ['Tốt', 'tot'], dat: ['Đạt', 'dang'], it: ['Chi còn ít', ''] }, THU = Object.keys(MUC);
  const COT = [['viec', 'Kết quả'], ['roas', 'ROAS'], ['chi', 'Tiền chi'], ['dt', 'Doanh thu'], ['don', 'Đơn'], ['hh', 'Hoa hồng từ ads']];
  const so = v => fmt.so(Math.round(v)), rs = v => v == null ? '–' : v.toLocaleString('vi-VN', { maximumFractionDigits: v < 10 ? 2 : 1 });
  const hoaHong = o => o.chi || o.giu ? Math.round((o.giu / 1e4 * .42 - o.chi * 1.08) / 1.01) : 0, roas = o => o.chi ? o.dt / o.chi : null; /* giu: doanh số còn lại sau hoàn nhân 10.000, máy chủ tính theo tỷ lệ của từng kỳ. Cùng công thức với muc_hoan.py */
  let D = null, S = null, el = null, doi = null;

  /* ---------- Số ---------- */
  const tong = a => a.reduce((t, v) => t + v, 0);
  const them = o => Object.assign(o, { roas: roas(o), hh: hoaHong(o), muc: muc(o) });
  /* it: chưa đủ chi để kết luận. phi: chi đủ mà chưa ra đơn. yeu, dat, tot: theo ngưỡng chung của đội */
  const muc = o => { const g = D.nguong, r = roas(o); return o.chi < g.chi ? 'it' : !o.don ? 'phi' : r >= g.tot ? 'tot' : r >= g.toi_thieu ? 'dat' : 'yeu'; };
  const doc = d => { D = MS.nhoAnh(d); D.ds = d.camp.map((c, i) => them({ ...c, i, ngay: { chi: c.chi, dt: c.dt, don: c.don }, chi: tong(c.chi), dt: tong(c.dt), don: tong(c.don), giu: tong(c.giu) })); };
  const gop = k => { const m = new Map(); for (const c of D.ds) { const t = c[k] || 'Chưa rõ'; if (!m.has(t)) m.set(t, { ten: t, chi: 0, dt: 0, don: 0, giu: 0, tin_nhan: 0, camp: 0, bat: 0 }); const o = m.get(t); for (const x of ['chi', 'dt', 'don', 'giu', 'tin_nhan']) o[x] += c[x] || 0; o.camp++; o.bat += c.bat ? 1 : 0; } return [...m.values()].map(them); };
  /* ROAS của 3 ngày cuối, để biết camp đang lên hay xuống. Khoảng ngắn quá thì không so */
  const baNgay = c => { if (D.ngay.length < 5 || !c.ngay || c.tuoi <= 3) return null; const [chi, dt] = ['chi', 'dt'].map(k => tong(c.ngay[k].slice(-3))); return chi ? dt / chi : null; };
  const goi = (k, v) => { const t = D.ten_goi?.[k]?.[v]; return k === 'page' ? App.tenPage(v, '', t) : t ? `${v} (${t})` : v; }, tim1 = (k, v) => `${v} ${D.ten_goi?.[k]?.[v] || ''} ${goi(k, v)}`;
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
  const tien = (o, t) => html`<td class="phai-chu so" data-nhan="Tiền chi">${fmt.tien(o.chi)}${t || ''}</td><td class="phai-chu so" data-nhan="Doanh thu">${fmt.tien(o.dt)}</td><td class="phai-chu so" data-nhan="Đơn">${so(o.don)}</td><td class="phai-chu so bo-dd ${o.hh < 0 && !D.thieu_id ? 'kd-xau' : o.hh > 0 ? 'kd-tot' : ''}" data-nhan="Hoa hồng từ ads">${fmt.tien(o.hh)}</td>`;
  const phu = c => [c.page && goi('page', c.page), c.tk && goi('tk', c.tk), c.tuoi && `chạy ${c.tuoi} ngày`, S.tt === 'het' && (c.bat ? 'đang bật' : 'đã tắt')].filter(Boolean).join(' · ');

  /* ---------- Danh sách ---------- */
  const dauBang = ten => html`<thead><tr><th>${ten}</th>${COT.map(([k, t]) => html`<th class="${['viec', 'roas'].includes(k) ? '' : 'phai-chu'}" ${S.xep === k ? new An(`aria-sort="${S.xuoi || k === 'viec' ? 'ascending' : 'descending'}"`) : ''}><button type="button" class="ta-xep" data-xep="${k}">${t}${S.xep === k ? k === 'viec' ? '' : S.xuoi ? ' ↑' : ' ↓' : ''}</button></th>`)}</tr></thead>`;
  const theoMuc = (a, b) => THU.indexOf(a.muc) - THU.indexOf(b.muc) || (a.muc === 'tot' ? b.hh - a.hh : b.chi - a.chi);
  const xep = ds => [...ds].sort(S.xep === 'viec' ? S.xem === 'camp' ? theoMuc : (a, b) => b.chi - a.chi : (a, b) => ((b[S.xep] ?? -1) - (a[S.xep] ?? -1)) * (S.xuoi ? -1 : 1) || b.chi - a.chi);
  const hopTim = () => { const ts = bo_dau(S.tim).split(' ').filter(Boolean); return c => { const s = bo_dau([c.ten, c.ma, c.page && tim1('page', c.page), c.tk && tim1('tk', c.tk)].join(' ')); return ts.every(t => s.includes(t)); }; };
  const bo_dau = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
  /* Camp khớp mọi điều kiện trừ thẻ việc, để thẻ nào cũng đếm đúng */
  const nen = () => { const h = hopTim(); return D.ds.filter(c => (S.tt === 'het' || !!c.bat === (S.tt === 'bat')) && (!S.o || (c[S.o[0]] || 'Chưa rõ') === S.o[1]) && h(c)); };
  function ve1() {
    const laCamp = S.xem === 'camp', goc = laCamp ? nen() : gop(S.xem).filter(o => hopTim()({ ten: tim1(S.xem, o.ten) }));
    $$('[data-xem]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.xem === S.xem)));
    $$('[data-tt]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tt === S.tt)));
    $('[data-nhom-tt]', el).hidden = !laCamp;
    ve($('[data-o]', el), S.o && laCamp ? html`<button type="button" class="nut" data-bo-o title="Bỏ lọc">${XEM.find(x => x[0] === S.o[0])[1]}: ${goi(...S.o)}${icon('dong')}</button>` : '');
    ve($('[data-the]', el), laCamp ? html`<div class="ta-the" role="group" aria-label="Lọc theo kết quả">${[['', 'Tất cả', ''], ...THU.map(k => [k, ...MUC[k]])].map(([k, t, m]) => { const ds = goc.filter(c => !k || c.muc === k); return html`<button type="button" data-viec="${k}" class="${m}" aria-pressed="${String(S.viec === k)}"><span>${t}</span><b class="so">${so(ds.length)}</b><small class="so">chi ${fmt.tien(tong(ds.map(c => c.chi)))}</small></button>`; })}</div>`
      : html`<p class="mo ta-loi">Gồm cả camp đã tắt. Bấm một dòng để xem các camp bên trong.</p>`);
    const ds = xep(laCamp ? goc.filter(c => !S.viec || c.muc === S.viec) : goc), h = document.createElement('div'); h.className = 'bang the ta-bang'; $('[data-ds-camp]', el).replaceChildren(h); doi = null;
    if (!ds.length) return ve(h, laCamp && S.tt === 'bat' && !D.ds.some(c => c.bat) ? trong('Không có camp nào đang bật', 'Chọn Đã tắt hoặc Tất cả để xem camp đã chạy trong khoảng này.') : !D.ds.length ? trong('Chưa có số cho khoảng ngày này', `Số mới đủ tới ${fmt.ngay(D.ngay_du)}.`) : trong('Không có dòng nào khớp', 'Đổi điều kiện lọc hoặc chọn khoảng ngày khác.'));
    doi = App.chiaTrang(h, ds, tr => { let cu = ''; return html`<table>${dauBang(XEM.find(x => x[0] === S.xem)[1])}<tbody>${tr.map(c => {
      if (!laCamp) return html`<tr data-nhom="${c.ten}"><td class="dau-the"><button type="button" class="ta-ten">${S.xem === 'ma' && c.ten !== 'Chưa rõ' ? MS.anh(c.ten, 'be') : ''}<span><b>${S.xem === 'page' ? App.oPage(c.ten, '', D.ten_goi?.page?.[c.ten]) : goi(S.xem, c.ten)}</b><small>${so(c.camp)} camp, ${so(c.bat)} đang bật</small></span></button></td><td class="ta-viec" data-nhan="Kết quả">${nhan(c)}<small>${viSao(c)}</small></td><td data-nhan="ROAS">${thanh(c)}</td>${tien(c)}</tr>`;
      const dau = S.xep === 'viec' && !S.viec && cu !== c.muc; cu = c.muc;
      return html`${dau ? html`<tr class="ta-muc ${MUC[c.muc][1]}"><td colspan="7">${MUC[c.muc][0]}</td></tr>` : ''}<tr data-camp="${c.i}"><td class="dau-the"><button type="button" class="ta-ten" title="${c.ten}">${c.ma ? MS.anh(c.ma, 'be') : ''}<span><b>${c.ten}</b><small>${phu(c)}</small></span></button></td>
        <td class="ta-viec" data-nhan="Kết quả">${nhan(c)}<small>${viSao(c)}</small>${khuyen(c)}</td><td data-nhan="ROAS">${thanh(c)}${xu(c)}</td>${tien(c, c.bat && c.ngan_sach ? html`<small class="mo">Đặt ${fmt.tien(c.ngan_sach)}/ngày</small>` : '')}</tr>`; })}</tbody></table>`; });
  }

  /* ---------- Một camp ---------- */
  function moCamp(c) {
    const ds = D.ngay.map((n, i) => ({ ngay: n, chi: c.ngay.chi[i], dt: c.ngay.dt[i], don: c.ngay.don[i] })).filter(o => o.chi || o.dt || o.don).reverse(), dinh = Math.max(1, ...ds.map(o => Math.max(o.chi, o.dt)));
    const d = App.modal({ tieuDe: c.ten, huongDan: 'dao-ads.tra-cuu', rong: 'rong', than: html`<div class="ta-mot"><p class="ta-kl">${nhan(c)} <b>${viSao(c)}</b></p>${c.khuyen ? html`<p class="ta-khuyen-to qd-${c.khuyen.nhom}">${khuyen(c)}<span>${c.khuyen.noi}</span></p>` : ''}<p class="mo">${[c.ma, phu(c), c.bat ? 'đang bật' : 'đã tắt', c.bat && c.ngan_sach && `ngân sách ${fmt.tien(c.ngan_sach)}/ngày`].filter((x, i, a) => x && a.indexOf(x) === i).join(' · ')}</p>
      <div class="dai-so">${oSo({ ten: 'Tiền chi', so: MS.tienThe(c.chi) })}${oSo({ ten: 'Doanh thu', so: MS.tienThe(c.dt), phu: `${so(c.don)} đơn` })}${oSo({ ten: 'ROAS', so: rs(c.roas), phu: `Hòa vốn ${rs(D.hoa_von)}` })}${oSo({ ten: 'Hoa hồng từ ads', so: fmt.tien(c.hh) })}</div>
      <h3>Từng ngày</h3><p class="chu-giai"><span><i class="mau" style="background:var(--m2)"></i>Tiền chi</span><span><i class="mau" style="background:var(--m3)"></i>Doanh thu</span></p><div class="bang" data-tung></div>
      <div class="ta-nut">${DK.duoc() ? html`<button type="button" class="nut chinh" data-dk>Bật tắt, nhân bản</button>` : html`<button type="button" class="nut" data-chep>Chép tên để tìm trên Facebook</button>`}<button type="button" class="nut ${DK.duoc() ? '' : 'chinh'}" data-pt>Mở trong Phân tích Ads</button></div></div>` });
    App.chiaTrang($('[data-tung]', d), ds, tr => html`<table><thead><tr><th>Ngày</th><th class="ta-cot"></th><th class="phai-chu">Tiền chi</th><th class="phai-chu">Doanh thu</th><th class="phai-chu">Đơn</th><th class="phai-chu">ROAS</th></tr></thead><tbody>${tr.map(o => html`<tr><td class="so">${fmt.ngayNgan(o.ngay)}</td><td class="ta-cot" aria-hidden="true"><i style="width:${(o.chi / dinh * 100).toFixed(1)}%"></i><i style="width:${(o.dt / dinh * 100).toFixed(1)}%"></i></td><td class="phai-chu so">${fmt.tien(o.chi)}</td><td class="phai-chu so">${fmt.tien(o.dt)}</td><td class="phai-chu so">${so(o.don)}</td><td class="phai-chu so">${rs(roas(o))}</td></tr>`)}</tbody></table>`);
    on(d, 'click', '[data-dk]', b => DK.mo(b, { camp: c.ten, tk: c.tk }));
    on(d, 'click', '[data-chep]', () => App.chep(c.ten, 'Đã chép tên chiến dịch'));
    on(d, 'click', '[data-pt]', () => { d.close(); App.diToi('phan-tich', { ky: 'chon', tu: D.tu, den: D.den < homNay() ? D.den : homNay(), tim: c.ten.replace(/,/g, ' '), tk: c.tk, muc: 'bang' }); });
  }

  /* ---------- Cách tính, nguồn số ---------- */
  function nguon() {
    const T = them({ chi: tong(D.ds.map(c => c.chi)), dt: tong(D.ds.map(c => c.dt)), don: tong(D.ds.map(c => c.don)), giu: tong(D.ds.map(c => c.giu)) }), g = D.nguong, khop = ['chi', 'dt', 'don'].every(k => T[k] === D.tong[k]);
    return html`<details class="khoi ta-nguon"><summary>Cách tính và nguồn số</summary><dl>${[
      ['ROAS', `Doanh thu đơn đã chốt có gắn camp, chia tiền chi. Vạch đứng trên thanh là mức hòa vốn ${rs(D.hoa_von)}, dưới mức đó là tốn hơn phần ads mang về.`],
      ['Hoa hồng', `(Tổng doanh số × ${MS.conLai(D)} × 42% − tiền chi × 1,08) chia 1,01, theo tỷ lệ hoàn từng kỳ điền ở Cài đặt. Ô đầu màn bằng Dashboard và Phân tích Ads.`],
      ['Hoa hồng từ ads', `Cùng công thức, chỉ trên đơn gắn camp đó, kể cả đơn sau đó bị hoàn. Cộng mọi camp được ${fmt.tien(D.tong.hoa_hong || 0)}, thêm đơn không từ ads ${fmt.tien(D.chung.ngoai.hoa_hong || 0)} thì bằng ô đầu màn.`],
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
      const duocQd = App.co('ms_camp'), duocTra = App.co('ms_ads'), tra = duocTra && (!duocQd || q.the === 'tra-cuu'), nb = duocQd && q.the === 'nhan-ban', mau = duocQd && q.the === 'mau', nut = (k, t, chon) => html`<button type="button" data-the-man="${k}" aria-pressed="${String(chon)}">${t}</button>`; nho30 = null;
      const the = duocQd ? html`<div class="tab ta-the-man" role="group" aria-label="Phần xem">${nut('', 'Quyết định ngày mai', !tra && !nb && !mau)}${nut('nhan-ban', 'Nhân bản', nb)}${nut('mau', 'Mẫu và theo dõi', mau)}${duocTra ? nut('tra-cuu', 'Tra cứu camp', tra) : ''}</div>` : '';
      on(host, 'click', '[data-the-man]', b => App.diToi(MAN, b.dataset.theMan ? { the: b.dataset.theMan } : {}));
      if (tra) return traCuu(host, q, the);
      if (mau) {
        ve(host, html`<div class="dau"><div><h1>Tăng, tắt, lên camp</h1><p class="mo">Mẫu nào nên giữ, lời khuyên nào đã làm</p></div>${the}</div><div class="mq-man" data-mq></div>`);
        return App.mauQc($('[data-mq]', host), q);
      }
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
      let k = DS.some(x => x[0] === q.ky) || ky.RIENG[q.ky] ? q.ky : ''; if (k === 'chon' && !ky.hopLe(q.tu, q.den)) k = '';
      const [tu, den] = k === 'chon' ? [q.tu, q.den] : k === 'truoc' ? ky.khoang(k) : ['', ''];
      const [d] = await Promise.all([api.get('/api/ads/dao', tu ? { tu, den } : k ? { ky: k } : {}), App.co('ms_camp') && DK.tai()]); el = host;
      const co = (ds, v, md) => ds.some(x => x[0] === v) ? v : md, o = String(q.o || '').split('~');
      S = { xem: co(XEM, q.xem, 'camp'), tt: co(TT, q.tt, 'het'), viec: THU.includes(q.viec) ? q.viec : '', xep: co(COT, q.xep, 'viec'), xuoi: q.xuoi === '1', tim: q.tim || '', o: o.length > 1 && XEM.some(x => x[0] === o[0]) ? [o[0], o.slice(1).join('~')] : null };
      const loc = () => ({ xem: S.xem === 'camp' ? '' : S.xem, tt: S.tt === 'het' ? '' : S.tt, viec: S.viec, xep: S.xep === 'viec' ? '' : S.xep, xuoi: S.xuoi ? 1 : '', tim: S.tim, o: S.o ? S.o.join('~') : '' });
      const kyQ = () => ({ the: 'tra-cuu', ...(k === 'chon' ? { ky: k, tu, den } : { ky: k }) }), ghi = () => { MS.ghiQ(MAN, { ...kyQ(), ...loc() }); ve1(); };
      const di = (k1, a, b) => App.diToi(MAN, MS.sach({ the: 'tra-cuu', ...(k1 === 'chon' ? { ky: k1, tu: a, den: b } : { ky: k1 }), ...loc() }));
      if (!d.co_du_lieu) return ve(el, html`<div class="dau"><h1>Tăng, tắt, lên camp</h1>${the}</div>${App.ads.chuaCo}`);
      doc(d); const t = d.tong, am = d.chung.hoa_hong < 0;
      ve(el, html`<div class="dau"><div><h1>Tăng, tắt, lên camp</h1><p class="mo">${ky.chu(d.tu, d.den)}. Số đủ tới ${fmt.ngay(d.ngay_du)}${d.nap_luc ? `, nạp lúc ${fmt.gio(d.nap_luc)}` : ''}</p></div>
          ${the}</div>${thanhKy(k || '7', d.tu, d.den, { ds: ['nay', 'qua', ...Object.keys(ky.RIENG), '3', '7', '30', 'thang', 'truoc'], toiDa: TOI_DA })}
        ${k === 'nay' || (k === 'qua' && d.ngay_du < d.den) ? html`<p class="nhac">${icon('dong_ho')}<span>${k === 'nay' ? 'Hôm nay' : 'Hôm qua'} chưa đủ số, đơn còn về thêm. Chỉ để theo dõi, chưa nên tăng hay tắt theo số này.</span></p>` : ''}${d.thieu_id ? html`<p class="nhac vang">${icon('canh')}<span>Trước 09/12/2026 nhiều đơn chưa ghi ID quảng cáo, nên camp chạy những ngày đó trông xấu hơn thật.</span></p>` : ''}
        <div class="dai-so">${oSo({ ten: 'Tiền chi', so: MS.tienThe(t.chi || 0), phu: 'Mọi camp, kể cả đã tắt' })}${oSo({ ten: 'Doanh thu từ quảng cáo', so: MS.tienThe(t.dt || 0), phu: `${so(t.don || 0)} đơn đã chốt có gắn camp` })}${oSo({ ten: 'ROAS', so: rs(t.roas), phu: `Hòa vốn ${rs(d.hoa_von)}, tốt từ ${rs(d.nguong.tot)}` })}${oSo({ ten: 'Hoa hồng', so: html`<span class="${am && !d.thieu_id ? 'kd-xau' : am ? '' : 'kd-tot'}">${d.chung.hoa_hong == null ? '–' : fmt.tien(d.chung.hoa_hong)}</span>`, phu: d.chung.hoa_hong == null ? 'Chưa có chi ads' : html`Trên tổng doanh số, từ ads ${MS.tienThe(t.hoa_hong || 0)}` })}</div>
        <div class="loc ta-loc"><div class="tab" role="group" aria-label="Xem theo">${XEM.map(([i, c]) => html`<button type="button" data-xem="${i}">${c}</button>`)}</div><div class="tab" role="group" aria-label="Trạng thái camp" data-nhom-tt>${TT.map(([i, c]) => html`<button type="button" data-tt="${i}">${c}</button>`)}</div>
          <input type="search" name="tim" value="${S.tim}" placeholder="Tìm tên camp, mã hàng, Page" aria-label="Tìm tên camp, mã hàng, Page"><span data-o></span></div>
        <div data-the></div><div data-ds-camp></div>${nguon()}`);
      ve1(); App.nguonSo($('.thanh-ky', el), d.tu, d.den);
      ganKy(el, r => di(r.ky === '7' ? '' : r.ky, r.tu, r.den));
      on(el, 'click', '[data-xem]', b => { S.xem = b.dataset.xem; S.o = null; S.viec = ''; S.tim = $('[name=tim]', el).value = ''; ghi(); });
      on(el, 'click', '[data-tt]', b => { S.tt = b.dataset.tt; ghi(); }); on(el, 'click', '[data-viec]', b => { S.viec = S.viec === b.dataset.viec ? '' : b.dataset.viec; ghi(); $(`[data-viec="${b.dataset.viec}"]`, el)?.focus(); });
      on(el, 'click', '[data-bo-o]', () => { S.o = null; ghi(); }); on(el, 'input', '[name=tim]', i => { S.tim = i.value.trim(); ghi(); });
      on(el, 'click', '[data-xep]', b => { const c = b.dataset.xep; S.xuoi = c === S.xep && c !== 'viec' && !S.xuoi; S.xep = c; ghi(); $(`[data-xep="${c}"]`, el)?.focus(); });
      on(el, 'click', '[data-camp]', r => moCamp(D.ds[r.dataset.camp]));
      on(el, 'click', '[data-nhom]', r => { S.o = [S.xem, r.dataset.nhom]; S.xem = 'camp'; S.tt = 'het'; S.tim = $('[name=tim]', el).value = ''; ghi(); });
  }
})();
/* Thẻ "Mẫu và theo dõi" (App.mauQc). Bốn phần: thử mẫu có kết luận, mẫu sắp nhàm, có làm theo lời khuyên không (api_mau_qc.py), sổ thử nghiệm (api_so_thu_qc.py). Thẻ này không gửi lệnh nào sang Facebook */
(() => {
  const MAN = 'dao-ads', PHAN = [['', 'Thử mẫu'], ['nham', 'Mẫu sắp nhàm'], ['khuyen', 'Làm theo lời khuyên'], ['so', 'Sổ thử nghiệm']];
  const KQ = { chua: ['Chưa kết luận', 'chu-y'], hoa: ['Hòa', 'moi'], hon: ['Có mẫu hơn', 'tot'] }, LENH = { tang: 'Tăng', giam: 'Giảm', tat: 'Tắt', giu: 'Giữ', thu: 'Chờ thêm số' };
  const NHAM = { nham: ['Sắp nhàm', 'xau'], giam: ['Tỷ lệ bấm giảm 3 ngày', 'chu-y'], on: ['Chưa giảm liền 3 ngày', 'tot'], it: ['Ít lượt hiện', ''], thieu: ['Thiếu số', ''] }, TRA = { theo: ['Làm theo', 'tot'], khong: ['Không làm', 'chu-y'], chua: ['Chưa ghi', ''] };
  const rs = v => v == null ? '–' : v.toLocaleString('vi-VN', { maximumFractionDigits: 2 }), so = n => fmt.so(n), nhan = ([t, m]) => html`<span class="tt ${m}">${t}</span>`, chia = (a, b) => b ? a / b : null;
  const lenh = r => LENH[r.hanh_dong] + (['tang', 'giam'].includes(r.hanh_dong) && r.pt ? ` ${Math.abs(r.pt)}%` : '');
  const camp = (ten, phu) => html`<td class="dau-the mq-ten"><b title="${ten}">${ten}</b><small>${phu}</small></td>`;
  /* Bảng do máy chủ chia trang. ve1(kết quả) trả phần bảng. Trả hàm tải lại trang đang xem */
  const bang = (host, lay, ve1) => {
    let trang = 1, moi = 20, luot = 0;
    const tai = async () => { const l = ++luot, r = await lay({ trang, moi_trang: moi }); if (l !== luot) return; if (!r.ds.length && trang > 1) { trang = 1; return tai(); } ve(host, html`${phanTrang({ tong: r.tong, trang, moi })}${ve1(r)}`); }, thu = () => tai().catch(e => App.toast(e.message, 'loi'));
    host.className = 'bang the mq-bang'; on(host, 'click', '[data-trang]', b => { trang = +b.dataset.trang; thu(); }); on(host, 'change', '[name=moi]', i => { moi = +i.value; trang = 1; thu(); });
    return Object.assign(tai, { dau: () => { trang = 1; return thu(); } });
  };

  App.mauQc = async (el, q) => {
    const phan = PHAN.some(p => p[0] === q.phan) ? q.phan : '';
    ve(el, html`${dienThoai() ? html`<div class="mq-phan mq-chon">${chon('phan', PHAN, phan, { nhan: 'Phần xem' })}</div>` : html`<div class="tab gach mq-phan" role="group" aria-label="Phần xem">${PHAN.map(([k, t]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === phan)}">${t}</button>`)}</div>`}<div data-than></div>`);
    on(el, 'change', '[name=phan]', i => App.diToi(MAN, MS.sach({ the: 'mau', phan: i.value })));
    on(el, 'click', '[data-phan]', b => App.diToi(MAN, MS.sach({ the: 'mau', phan: b.dataset.phan })));
    await { '': thuMau, nham, khuyen, so: soThu }[phan]($('[data-than]', el));
  };

  /* ---------- Thử mẫu ---------- */
  async function thuMau(el) {
    ve(el, html`<div class="mq-dau"><p class="mo" data-chu></p>${App.co('ghi') ? html`<button type="button" class="nut chinh" data-tao>${icon('them')}Tạo lần thử</button>` : ''}</div><div data-thu></div>
      <section class="mq-khoi"><div class="mq-dau"><h2>Bài và mẫu</h2><div class="tab" role="group" aria-label="Lọc bài">${[['chua', 'Chưa rõ mẫu'], ['co', 'Đã rõ mẫu']].map(([k, t]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === 'chua')}">${t}</button>`)}</div><input type="search" name="tim" placeholder="Tìm tên bài, camp" aria-label="Tìm tên bài, camp"></div>
        <p class="mo">Đặt tên bài có mã hàng và số mẫu, ví dụ <b data-vd></b>, thì CRM tự nhận. Tên khác thì gắn tay ở đây.</p><div data-bai></div></section>`);
    let d, loc = 'chua', tim = '', ds = [], bai = [];
    const mot = t => { const k = t.kq, tong = k ? k.don : 0; return html`<article class="khoi mq-thu" data-id="${t.id}"><div class="mq-thu-dau"><h3>${t.ten}</h3>${t.tt === 'nhap' ? nhan(['Chưa bắt đầu', '']) : nhan(KQ[k.kq])}</div>
      <p class="${k && k.kq !== 'chua' ? 'mq-kl' : ''}">${!k ? `So ${t.cac_mau.join(', ')}. Bắt đầu rồi thì không đổi được số đơn, mẫu và bài.` : t.tt === 'chay' && !t.den ? `Bắt đầu tính từ ${fmt.ngay(t.tu)}.` : k.chu}</p>
      ${k ? html`<div class="mq-tien" role="img" aria-label="${tong} trên ${t.can_don} đơn"><i style="width:${Math.min(100, tong / t.can_don * 100).toFixed(1)}%"></i></div>
      <table class="mq-so"><thead><tr><th>Mẫu</th><th>Tiền chi</th><th>Đơn</th><th>Mỗi đơn</th><th>ROAS</th></tr></thead><tbody>${k.mau.map(m => html`<tr><td><b>${m.mau}</b></td><td class="so">${fmt.tien(m.chi)}</td><td class="so">${so(m.don)}</td><td class="so">${m.don ? fmt.tien(Math.round(m.chi / m.don)) : '–'}</td><td class="so">${rs(chia(m.dt, m.chi))}</td></tr>`)}</tbody></table>` : ''}
      <p class="mo">${[`Cần ${so(t.can_don)} đơn cho cả lần thử`, t.nhan_ra && `dễ nhận ra khi một mẫu gấp ${rs(t.nhan_ra)} lần`, t.so_bai && `${so(t.so_bai)} bài`, t.tu && `từ ${fmt.ngay(t.tu)}`, k?.chot && `đủ đơn ngày ${fmt.ngay(k.chot)}`, t.bo_ngay > 0 && `bỏ qua ${t.bo_ngay} ngày chưa có số chi`, t.tt === 'xong' && 'đã kết thúc', t.nguoi].filter(Boolean).join(' · ')}</p>
      ${t.sua && t.tt !== 'xong' ? html`<div class="nhom-nut">${t.tt === 'nhap' ? html`<button type="button" class="nut be chinh" data-bat-dau>Bắt đầu</button><button type="button" class="nut be" data-sua>Sửa</button>` : html`<button type="button" class="nut be" data-ket>Kết thúc</button>`}</div>` : ''}</article>`; };
    const taiThu = bang($('[data-thu]', el), async p => { d = await api.get('/api/mau/thu', p); ds = d.ds; $('[data-vd]', el).textContent = d.vi_du; $('[data-chu]', el).textContent = d.so_bai ? `30 ngày qua có ${so(d.so_bai)} bài chạy, ${so(d.chua_ro)} bài chưa rõ mẫu.` : 'Chưa có số từng bài quảng cáo từ Facebook.'; return d; },
      r => r.ds.length ? html`<div class="mq-luoi">${r.ds.map(mot)}</div>` : trong('Chưa có lần thử nào', 'Chọn từ 2 đến 4 mẫu, đặt trước số đơn cần có. Đủ đơn CRM mới kết luận.'));
    $('[data-thu]', el).className = '';
    const taiBai = bang($('[data-bai]', el), async p => { const r = await api.get('/api/mau/bai', { ...p, loc, tim }); bai = r.ds; return r; }, r => r.ds.length ? html`<table><thead><tr><th>Bài quảng cáo</th><th class="phai-chu">Chi 30 ngày</th><th>Mẫu</th><th></th></tr></thead><tbody>${r.ds.map((b, i) => html`<tr>${camp(b.ten || b.id, `${b.camp} · ${b.tk}`)}
      <td class="phai-chu so" data-nhan="Chi 30 ngày">${fmt.tien(b.chi)}</td><td data-nhan="Mẫu">${b.mau ? html`<b>${b.mau}</b> <small class="mo">${b.nguon === 'ten' ? 'theo tên' : 'gắn tay'}</small>` : 'Chưa rõ'}</td><td class="phai-chu">${App.co('ghi') && b.nguon !== 'ten' ? html`<button type="button" class="nut be" data-gan="${i}">${b.mau ? 'Đổi mẫu' : 'Gắn mẫu'}</button>` : ''}</td></tr>`)}</tbody></table>` : trong(loc === 'chua' ? 'Không còn bài nào chưa rõ mẫu' : 'Chưa có bài nào rõ mẫu', ''));
    await Promise.all([taiThu(), taiBai()]);
    const dsMau = () => html`<datalist id="mq-mau">${d.mau.map(m => html`<option value="${m}"></option>`)}</datalist>`;
    const hop = t => App.modal({ tieuDe: t ? 'Sửa lần thử' : 'Tạo lần thử', huongDan: 'dao-ads', than: html`<div class="luoi">${o('Tên lần thử', html`<input name="ten" maxlength="120" value="${t?.ten || ''}" autocomplete="off">`, { bat: true, ca: true })}
      ${[0, 1, 2, 3].map(i => o(`Mẫu ${i + 1}`, html`<input name="m${i}" list="mq-mau" maxlength="60" value="${t?.cac_mau[i] || ''}" autocomplete="off">`, { bat: i < 2 }))}
      ${o('Số đơn cần có, tính chung các mẫu', html`<input name="can_don" type="number" inputmode="numeric" min="${d.can_don[0]}" max="${d.can_don[1]}" value="${t?.can_don || 100}">`, { bat: true, ca: true, goi: `Với hai mẫu: ${d.goi_y.map(([n, g]) => `${n} đơn nhận ra mẫu gấp ${rs(g)} lần`).join(', ')}` })}</div>${dsMau()}`,
      luu: async f => { await api.post('/api/mau/thu/luu', { id: t?.id, ten: f.ten, can_don: +f.can_don, cac_mau: [f.m0, f.m1, f.m2, f.m3].filter(Boolean) }); App.toast('Đã lưu'); taiThu.dau(); } });
    const cua = b => ds.find(t => t.id === +b.closest('[data-id]').dataset.id);
    on(el, 'click', '[data-tao]', () => hop()); on(el, 'click', '[data-sua]', b => hop(cua(b)));
    on(el, 'click', '[data-bat-dau]', async b => { const t = cua(b); if (await App.hoi('Bắt đầu lần thử này?', { nut: 'Bắt đầu', giaiThich: `Cần ${t.can_don} đơn, tính từ ngày mai. Bắt đầu rồi thì không đổi được số đơn, mẫu và bài.` }) && await App.lam(b, () => api.post('/api/mau/thu/bat_dau', { id: t.id }), 'Đã bắt đầu')) taiThu.dau(); });
    on(el, 'click', '[data-ket]', async b => { const t = cua(b); if (await App.hoi('Kết thúc lần thử này?', { nut: 'Kết thúc', giaiThich: t.kq.kq === 'chua' ? 'Chưa đủ số nên kết quả sẽ ghi là chưa kết luận.' : t.kq.chu }) && await App.lam(b, () => api.post('/api/mau/thu/ket_thuc', { id: t.id }), 'Đã kết thúc')) taiThu.dau(); });
    on(el, 'click', '[data-loc]', b => { loc = b.dataset.loc; $$('[data-loc]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); taiBai.dau(); });
    on(el, 'change', '[name=tim]', i => { tim = i.value.trim(); taiBai.dau(); });
    on(el, 'click', '[data-gan]', b => { const r = bai[b.dataset.gan]; App.modal({ tieuDe: 'Gắn mẫu cho bài', huongDan: 'dao-ads', rong: 'nho', than: html`<p>${r.ten || r.id}</p>${o('Mẫu', html`<input name="mau" list="mq-mau" maxlength="60" value="${r.mau}" placeholder="${d.vi_du}" autocomplete="off">`, { goi: 'Để trống là bỏ gắn' })}${dsMau()}`,
      luu: async f => { await api.post('/api/mau/gan', { qc_id: r.id, mau: f.mau }); App.toast('Đã lưu'); taiThu.dau(); taiBai.dau(); } }); });
  }

  /* ---------- Mẫu sắp nhàm ---------- */
  async function nham(el) {
    ve(el, html`<p class="nhac vang">${icon('canh')}<span>Chưa có tần suất từ Facebook, nên CRM chưa kết luận được mẫu nào sắp nhàm. Dưới đây chỉ là bài có tỷ lệ bấm giảm.</span></p><div class="tab mq-phan" role="group" aria-label="Lọc theo tình trạng" data-dem></div><div data-ds></div><p class="mo">Tỷ lệ bấm là lượt bấm vào liên kết chia lượt hiện. Ngày thiếu số không tính là giảm.</p>`);
    let loc = 'giam';
    const tai = bang($('[data-ds]', el), async p => { const r = await api.get('/api/mau/nham', { ...p, loc }); ve($('[data-dem]', el), Object.entries(NHAM).filter(([k]) => k !== 'nham' || r.co_tan_suat).map(([k, [t]]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === loc)}">${t} ${dem(r.dem[k])}</button>`)); return r; },
      r => r.ds.length ? html`<table><thead><tr><th>Bài quảng cáo</th><th>Tình trạng</th>${r.ngay.map(n => html`<th class="phai-chu">${fmt.ngayNgan(n)}</th>`)}<th>Tần suất</th></tr></thead><tbody>${r.ds.map(b => html`<tr>${camp(b.ten || b.id, [b.mau, b.camp, b.tk].filter(Boolean).join(' · '))}<td data-nhan="Tình trạng">${nhan(NHAM[b.tt])}</td>
        ${b.ty_le.map((v, i) => html`<td class="phai-chu so" data-nhan="${fmt.ngayNgan(r.ngay[i])}">${v == null ? html`<span class="mo">Thiếu</span>` : rs(v) + '%'}</td>`)}<td data-nhan="Tần suất"><span class="mo">Chưa có</span></td></tr>`)}</tbody></table>` : trong('Không có bài nào ở nhóm này', r.ngay.length ? 'Xét 4 ngày gần nhất đã đủ số.' : 'Chưa có số từng bài quảng cáo từ Facebook.'));
    await tai(); on(el, 'click', '[data-loc]', b => { loc = b.dataset.loc; tai.dau(); });
  }

  /* ---------- Có làm theo lời khuyên không ---------- */
  async function khuyen(el) {
    ve(el, html`<div data-dau></div><div data-ds></div><section class="mq-khoi"><h2>Lời khuyên 30 ngày qua</h2><div data-cu></div></section>`);
    let ds = [];
    const tai = bang($('[data-ds]', el), async p => { const r = await api.get('/api/camp/theo_khuyen', p), n = r.dem; ds = r.ds;
      ve($('[data-dau]', el), html`<p class="nhac">${icon('canh')}<span><b>Chưa có lãi thật.</b> Lời khuyên lấy từ thẻ Quyết định ngày mai, dựa trên ROAS, hòa vốn và tỷ lệ hoàn${r.ngay_du ? `, số đủ tới ${fmt.ngay(r.ngay_du)}` : ''}.</span></p>
        <div class="dai-so">${oSo({ ten: 'Làm theo', so: so(n.theo), phu: `lượt trong ${r.so_ngay} ngày` })}${oSo({ ten: 'Không làm', so: so(n.khong), phu: 'có ghi lý do' })}${oSo({ ten: 'Chưa ghi', so: so(n.chua), phu: 'không rõ đã làm chưa' })}</div>`); return r; },
      r => r.ds.length ? html`<table><thead><tr><th>Chiến dịch</th><th>Lời khuyên và căn cứ</th><th class="phai-chu">3 ngày</th><th>Bạn làm gì</th></tr></thead><tbody>${r.ds.map((c, i) => html`<tr>${camp(c.camp, [c.page, c.tk].filter(Boolean).join(' · '))}
        <td class="ca-dong mq-cc"><b>${lenh(c)}</b><p>${c.noi}</p>${c.canh.map(t => html`<p class="mo">${t}</p>`)}</td><td class="phai-chu so" data-nhan="3 ngày">ROAS ${rs(c.roas3)}<small class="mo">Hòa vốn ${rs(c.hoa_von)}</small><small class="mo">${so(c.don3 || 0)} đơn, chi ${fmt.tien(c.chi3 || 0)}</small></td>
        <td class="ca-dong mq-lam">${c.da_lam ? html`${nhan(TRA.theo)}${c.da_lam_lenh !== c.hanh_dong ? html`<small>Đã làm lời khuyên trước đó: ${LENH[c.da_lam_lenh]}</small>` : ''}${nut(i, 'bo-lam', 'Bỏ dấu')}` : c.khong_lam ? html`${nhan(TRA.khong)}<small>${c.khong_lam.ly_do}${c.khong_lam.nguoi ? ` (${c.khong_lam.nguoi})` : ''}</small>${c.khong_lam.sua ? nut(i, 'bo-khong', 'Bỏ ghi') : ''}` : c.can_lam ? html`${nut(i, 'lam', 'Đã làm')}${nut(i, 'khong', 'Không làm')}` : html`<span class="mo">Không cần làm gì</span>`}</td></tr>`)}</tbody></table>` : trong(r.co_du_lieu ? 'Không có camp nào đang chạy' : 'Chưa có số quảng cáo', ''));
    const nut = (i, viec, chu) => App.co('ghi') ? html`<button type="button" class="nut be" data-viec="${viec}" data-i="${i}">${chu}</button>` : '';
    const taiCu = bang($('[data-cu]', el), p => api.get('/api/camp/theo_khuyen/lich_su', p), r => r.ds.length ? html`<table><thead><tr><th>Chiến dịch</th><th>Ngày</th><th>Lời khuyên</th><th>Trả lời</th></tr></thead><tbody>${r.ds.map(c => html`<tr>${camp(c.camp, c.tk)}<td class="so" data-nhan="Ngày">${fmt.ngayNgan(c.ngay)}</td>
      <td data-nhan="Lời khuyên"><b>${LENH[c.hanh_dong]}</b><small class="mo">${c.can_cu}</small></td><td data-nhan="Trả lời">${nhan(TRA[c.tt])}<small class="mo">${[c.vi_sao, c.nguoi].filter(Boolean).join(' · ')}</small></td></tr>`)}</tbody></table>` : trong('Chưa có lời khuyên nào được lưu', ''));
    await tai(); await taiCu();
    const lai = async () => { await tai(); await taiCu(); };
    on(el, 'click', '[data-viec]', async b => {
      const c = ds[b.dataset.i], k = { camp: c.camp, tk: c.tk, hanh_dong: c.hanh_dong }, v = b.dataset.viec;
      if (v === 'khong') return App.modal({ tieuDe: `Không ${lenh(c).toLowerCase()}`, huongDan: 'dao-ads', rong: 'nho', than: html`<p>${c.camp}</p>${o('Vì sao không làm', html`<input name="ly_do" maxlength="300" autocomplete="off">`, { bat: true })}`, luu: async f => { await api.post('/api/camp/khong_lam', { ...k, ly_do: f.ly_do }); App.toast('Đã ghi'); lai().catch(e => App.toast(e.message, 'loi')); } });
      if (await App.lam(b, () => v === 'bo-khong' ? api.post('/api/camp/khong_lam', { ...k, bo: true }) : api.post('/api/camp/da_lam', { ...k, da_lam: v === 'lam' }), 'Đã ghi')) lai().catch(e => App.toast(e.message, 'loi'));
    });
  }

  /* ---------- Sổ thử nghiệm: mỗi lần lên, nhân, tăng, giảm, tắt camp ---------- */
  async function soThu(el) {
    const LOC = [['', 'Tất cả'], ['bh', 'Cần bài học'], ['gt', 'Thiếu giả thuyết']]; let ds = [], viec = {}, loc = '';
    const giai = html`<b>ROAS ước tính sau hoàn</b>: mọi đơn đã chốt, trừ tỷ lệ hoàn của kỳ, dùng hằng ngày. <b>ROAS đơn đã giao</b>: chỉ đơn giao xong, tới chậm vài ngày, đừng dựa vào để tắt camp trong 3 ngày đầu. Ngày đếm từ ngày trọn đầu tiên sau khi làm.`;
    ve(el, html`<div data-dau></div><div class="tab mq-phan" role="group" aria-label="Lọc sổ" data-dem></div>${dienThoai() ? html`<details class="mo mq-phan"><summary>Hai loại ROAS khác nhau thế nào</summary><p>${giai}</p></details>` : html`<p class="mo mq-phan">${giai}</p>`}<div data-ds></div>`);
    const CHUA = html`<span class="mo">Chưa có số</span>`, sr = (v, phu) => v == null ? CHUA : html`${rs(v)}${phu}`;
    const dong = (ten, m) => html`<tr><td><b>${ten}</b><small class="mo">${fmt.ngayNgan(m.tu)}${m.den !== m.tu ? ` đến ${fmt.ngayNgan(m.den)}` : ''}</small></td>${!m.co ? html`<td class="mq-chua" colspan="4"><span class="mo">Chưa có số, chờ lượt lấy số quảng cáo</span></td>` : html`<td class="so">${fmt.tien(m.chi)}</td><td class="so">${m.don == null ? CHUA : so(m.don)}</td>
      <td class="so">${m.roas == null && m.chi === 0 ? html`<span class="mo">Không chi</span>` : html`${sr(m.roas_sau_hoan, '')}${m.roas == null ? '' : html`<small class="mo">Chưa trừ hoàn ${rs(m.roas)}</small>`}`}</td><td class="so">${sr(m.roas_giao, html`<small class="mo">${so(m.don_giao)}/${so(m.don)} đơn${m.giao_som ? ', còn sớm' : ''}</small>`)}</td>`}</tr>`;
    const cacMoc = t => { const chua = t.moc.filter(m => !m.co && m.den >= homNay()); return html`${t.moc.filter(m => !chua.includes(m)).map(m => dong(`Sau ${m.n} ngày`, m))}${chua.length ? html`<tr><td class="mq-chua mo" colspan="5">Chưa tới mốc: ${chua.map(m => `${m.n} ngày (hết ${fmt.ngayNgan(m.den)})`).join(', ')}</td></tr>` : ''}`; };
    const chu = (ten, v, phu) => html`<p>${v ? html`<b>${ten}:</b> ${v}${phu ? html` <small class="mo">${phu}</small>` : ''}` : html`<span class="mo">${ten}: chưa ghi</span>`}</p>`;
    const mot = (t, i) => html`<article class="khoi mq-thu"><div class="mq-thu-dau"><h3>${t.camp}</h3><span class="mq-goc">${nhan([viec[t.viec], t.con ? 'moi' : ''])}${t.sua ? html`<button type="button" class="nut be" data-ghi="${i}" aria-label="${t.gia_thuyet ? 'Ghi bài học' : 'Ghi giả thuyết'} cho ${t.camp}">${t.gia_thuyet ? 'Ghi bài học' : 'Ghi giả thuyết'}</button>` : ''}</span></div>
      <p class="mo">${[fmt.ngay(t.ngay), t.ngan_cu && t.ngan_moi ? `${fmt.tien(t.ngan_cu)} thành ${fmt.tien(t.ngan_moi)}` : t.ngan_moi && `${fmt.tien(t.ngan_moi)} mỗi ngày`, t.tk, t.nguoi, !t.con && 'đã hoàn tác hoặc bỏ dấu'].filter(Boolean).join(' · ')}</p>
      ${chu('Giả thuyết', t.gia_thuyet, t.gt_muon && 'ghi sau khi đã có số')}
      ${t.moc.length ? html`<table class="mq-so mq-moc"><thead><tr><th>Mốc</th><th>Tiền chi</th><th>Đơn</th><th>ROAS ước tính sau hoàn</th><th>ROAS đơn đã giao</th></tr></thead><tbody>${t.truoc ? dong('3 ngày trước', t.truoc) : ''}${cacMoc(t)}</tbody></table>` : html`<p class="mo">Camp mới đang tắt, chưa chi đồng nào nên chưa bắt đầu đếm ngày.</p>`}
      ${t.chen ? html`<p class="mo">Trong 7 ngày đó camp còn ${so(t.chen)} lần chỉnh khác, nên khó nói kết quả do lần này.</p>` : ''}${chu('Bài học', t.bai_hoc, t.bh_nguoi)}</article>`;
    const tai = bang($('[data-ds]', el), async p => { const r = await api.get('/api/mau/so', { ...p, loc }); ({ ds, viec } = r);
      ve($('[data-dau]', el), r.vuot.length ? html`<div class="nhac vang">${icon('canh')}<span><b>Hôm nay chi quá 150% ngân sách ngày.</b> CRM chỉ báo, không tự tắt.${r.vuot.map(v => html`<br>${App.co('ms_ads') ? html`<button type="button" class="mq-link" data-xem-camp="${v.camp}">${v.camp}</button>` : v.camp} chi ${fmt.tien(v.chi)} trên ngân sách ${fmt.tien(v.ngan_sach)}`)}</span></div>` : '');
      ve($('[data-dem]', el), LOC.map(([k, t]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === loc)}">${t} ${dem(r.dem[k])}</button>`)); return r; },
      r => r.ds.length ? html`<div class="mq-luoi">${r.ds.map(mot)}</div>` : trong(loc ? 'Không có lần nào ở nhóm này' : 'Chưa có lần nào', loc ? '' : 'Gửi lệnh Facebook từ CRM, đánh dấu Đã làm hoặc đã lên thì có dòng ở đây.'));
    $('[data-ds]', el).className = '';
    await tai(); on(el, 'click', '[data-loc]', b => { loc = b.dataset.loc; tai.dau(); });
    on(el, 'click', '[data-xem-camp]', b => App.diToi(MAN, { the: 'tra-cuu', ky: 'nay', tim: b.dataset.xemCamp }));
    on(el, 'click', '[data-ghi]', b => { const t = ds[b.dataset.ghi], oChu = (k, ten, goi) => o(ten, html`<textarea name="${k}" rows="3" maxlength="500">${t[k]}</textarea>`, { ca: true, goi });
      App.modal({ tieuDe: 'Ghi sổ thử nghiệm', huongDan: 'dao-ads', than: html`<p>${viec[t.viec]}: <b>${t.camp}</b></p><div class="luoi">${oChu('gia_thuyet', 'Giả thuyết', 'Bạn nghĩ sẽ xảy ra gì, vì sao')}${oChu('bai_hoc', 'Bài học', 'Kết quả đúng hay sai so với giả thuyết, lần sau làm gì')}</div>`,
        luu: async f => { const d = Object.fromEntries(['gia_thuyet', 'bai_hoc'].filter(k => f[k] !== t[k]).map(k => [k, f[k]])); /* chỉ gửi ô đã sửa, kèm chữ lúc mở hộp để máy chủ biết có ai vừa ghi trước không */
          if (Object.keys(d).length) await api.post('/api/mau/so/ghi', { ma: t.ma, ...d, cu: Object.fromEntries(Object.keys(d).map(k => [k, t[k]])) }); App.toast('Đã ghi'); tai().catch(e => App.toast(e.message, 'loi')); } }); });
  }
})();
