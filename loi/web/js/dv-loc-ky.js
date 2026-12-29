'use strict';
/* Ô lọc Thời gian dùng chung cho các bảng của dự án Dịch vụ. Máy chủ: crm/dv_loc_ky.py, tham số tg.
   Mã kỳ tg: 2026-12-29 | 2026-W53 | 2026-12 | 2026-Q4 | 2026 | 2026-12-01..2026-12-15, rỗng là mọi lúc.
   Gắn vào một màn: L.tg = DvKy.doc(màn, q); đặt ${DvKy.o(màn, L.tg)} trong thanh .loc, ${DvKy.dong(màn)} ngay dưới; sau mỗi lần tải gọi DvKy.cap(el, màn, L.tg, 'hạn').
   Ô là <select name="tg"> thật nên màn nghe change như các ô khác. Mũi tên, hộp chọn kỳ, nhớ trên máy do tệp này lo. */
const DvKy = (() => {
  const LOAI = [['ngay', 'Ngày'], ['tuan', 'Tuần'], ['thang', 'Tháng'], ['quy', 'Quý'], ['nam', 'Năm']], NAY = { ngay: 'Hôm nay', tuan: 'Tuần này', thang: 'Tháng này', quy: 'Quý này', nam: 'Năm này' };
  const hai = n => String(n).padStart(2, '0'), thu = s => (new Date(s + 'T00:00').getDay() + 6) % 7, laNgay = s => /^20\d\d-\d\d-\d\d$/.test(s) && congNgay(s, 0) === s;
  /* Mã của kỳ chứa ngày s. Tuần theo ISO: thứ Hai tới Chủ nhật, thuộc năm có ngày thứ Năm */
  const ma = (k, s) => { if (k === 'tuan') { const n = congNgay(s, 3 - thu(s)), y = n.slice(0, 4); return `${y}-W${hai(Math.floor(soNgay(y + '-01-01', n) / 7) + 1)}`; } return { ngay: s, thang: s.slice(0, 7), quy: `${s.slice(0, 4)}-Q${Math.ceil(+s.slice(5, 7) / 3)}`, nam: s.slice(0, 4) }[k]; };
  const loai = t => t.includes('..') ? 'khoang' : t.includes('W') ? 'tuan' : t.includes('Q') ? 'quy' : { 10: 'ngay', 7: 'thang', 4: 'nam' }[t.length];
  const khoang = t => {
    const k = loai(t), y = t.slice(0, 4), cuoiThang = m => congNgay(_iso(new Date(+y, m, 1)), -1);
    if (k === 'khoang') return t.split('..');
    if (k === 'ngay') return [t, t];
    if (k === 'tuan') { const a = congNgay(y + '-01-04', (+t.slice(6) - 1) * 7 - thu(y + '-01-04')); return [a, congNgay(a, 6)]; }
    if (k === 'quy') { const q = +t.slice(6); return [`${y}-${hai(q * 3 - 2)}-01`, cuoiThang(q * 3)]; }
    return k === 'thang' ? [t + '-01', cuoiThang(+t.slice(5))] : [y + '-01-01', y + '-12-31'];
  };
  const hopLe = t => {
    if (typeof t !== 'string' || !/^20\d\d(-W\d\d|-Q[1-4]|-\d\d|-\d\d-\d\d(\.\.20\d\d-\d\d-\d\d)?)?$/.test(t)) return false;
    if (t.includes('..')) { const [a, b] = t.split('..'); return laNgay(a) && laNgay(b) && a <= b; }
    return ma(loai(t), khoang(t)[0]) === t;
  };
  const ten = t => {
    const k = loai(t), [a, b] = khoang(t), n = s => fmt.ngay(s).slice(0, 5);
    return { ngay: () => thuNgay(t), tuan: () => `Tuần ${+t.slice(6)}, ${n(a)} đến ${n(b)}`, thang: () => `Tháng ${+t.slice(5)}/${t.slice(0, 4)}`, quy: () => `Quý ${t.slice(6)}/${t.slice(0, 4)}`, nam: () => `Năm ${t}`, khoang: () => `${fmt.ngay(a)} đến ${fmt.ngay(b)}` }[k]();
  };
  const canh = (t, n) => ma(loai(t), congNgay(khoang(t)[n < 0 ? 0 : 1], n));

  /* Nhớ theo màn: kỳ đang chạy thì nhớ là "tuần này", sang tuần sau vẫn đúng; kỳ khác thì nhớ đúng kỳ đó.
     TAM giữ lựa chọn khi màn tự vẽ lại sau mỗi lần ghi, bỏ khi đổi đường dẫn: đường dẫn có sẵn bộ lọc thì không bị thời gian đã nhớ chen vào */
  const TAM = new Map(); addEventListener('hashchange', () => TAM.clear());
  const luu = (man, t) => { const k = t && loai(t); TAM.set(man, [location.hash, t]); nho.dat('dv-tg-' + man, t && NAY[k] && ma(k, homNay()) === t ? k : t); };
  const KHONG_LOC = ['tab', 'xem', 'loai', 'mo', 'hm'];
  const doc = (man, q = {}) => {
    const tam = TAM.get(man); if (tam && tam[0] === location.hash) return tam[1];
    if ('ky' in q) return hopLe(q.ky) ? q.ky : '';
    if (Object.keys(q).some(k => !KHONG_LOC.includes(k))) return '';
    const cu = nho.lay('dv-tg-' + man) || ''; return NAY[cu] ? ma(cu, homNay()) : hopLe(cu) ? cu : '';
  };

  const cacO = t => { const ds = LOAI.map(([k]) => [ma(k, homNay()), NAY[k]]); return html`<option value="">Mọi lúc</option>${ds.map(([v, c]) => html`<option value="${v}">${c}</option>`)}${t && !ds.some(x => x[0] === t) ? html`<option value="${t}">${ten(t)}</option>` : ''}<option value="chon">Chọn kỳ khác</option>`; };
  const dat = (s, t) => { const v = t + '|' + homNay(); if (s.dataset.ve !== v) { ve(s, cacO(t)); s.dataset.ve = v; } s.value = s.dataset.tg = t; };
  const o1 = (man, t) => html`<select name="tg" data-dv-ky="${man}" data-tg="${t}" aria-label="Thời gian">${new An(String(cacO(t)).replace(`value="${t}"`, `value="${t}" selected`))}</select>`;
  const dong = man => html`<div class="ky-dong" data-ky-dong="${man}" hidden></div>`;
  /* theo: đang lọc theo ngày gì. ngoai: số việc chưa có hạn bị bỏ ra ngoài. an: cách xem đã tự có kỳ, ẩn cả ô lẫn dòng */
  const cap = (el, man, t, theo, { ngoai = 0, an = false } = {}) => {
    const s = $(`select[data-dv-ky="${man}"]`, el), d = $(`[data-ky-dong="${man}"]`, el); if (!s || !d) return;
    dat(s, t); s.hidden = an; d.hidden = an || !t; if (d.hidden) return ve(d, '');
    const mui = loai(t) !== 'khoang';
    ve(d, html`<span class="ky-ten">${mui ? html`<button type="button" class="nut-icon" data-ky-di="-1" aria-label="Kỳ trước" title="Kỳ trước">${icon('trai')}</button>` : ''}<b>${ten(t)}</b>${mui ? html`<button type="button" class="nut-icon" data-ky-di="1" aria-label="Kỳ sau" title="Kỳ sau">${icon('phai')}</button>` : ''}</span><span class="mo">Đang lọc theo ${theo}</span><button type="button" class="ky-lien" data-ky-bo>Xem mọi lúc</button>${ngoai ? html`<span class="ky-ngoai">${fmt.so(ngoai)} việc chưa có hạn không nằm trong kỳ này <button type="button" class="ky-lien" data-ky-ngoai>Xem</button></span>` : ''}`);
  };

  const doi = (s, t) => { dat(s, t); s.dispatchEvent(new Event('change', { bubbles: true })); };
  const moChon = s => {
    const t = s.dataset.tg, k = t ? loai(t) : 'thang', [a, b] = t ? khoang(t) : [homNay(), homNay()], doc1 = d => { const v = n => $(`[name=${n}]`, d).value, l = v('loai'); return l === 'khoang' ? `${v('tu')}..${v('den')}` : v('ngay') && ma(l, v('ngay')); };
    App.modal({ tieuDe: 'Chọn thời gian', rong: 'nho', nut: 'Xem', than: html`<div class="luoi mot" data-khong-hinh>${o('Xem theo', chon('loai', [...LOAI, ['khoang', 'Từ ngày, đến ngày']], k))}${o('Một ngày trong kỳ', oNgay('ngay', a, { min: '2000-01-01', max: '2099-12-31' }))}${o('Từ ngày', oNgay('tu', a, { min: '2000-01-01', max: '2099-12-31' }))}${o('Đến ngày', oNgay('den', b, { min: '2000-01-01', max: '2099-12-31' }))}<p class="ky-xem" role="status"></p></div>`,
      mo: d => { const xem = () => { const kh = $('[name=loai]', d).value === 'khoang', v = doc1(d); for (const [n, an] of [['ngay', kh], ['tu', !kh], ['den', !kh]]) $(`[name=${n}]`, d).closest('.o').hidden = an; $('.ky-xem', d).textContent = hopLe(v) ? ten(v) : kh ? 'Từ ngày phải trước hoặc bằng đến ngày' : 'Chọn một ngày'; }; xem(); for (const e of ['input', 'change']) d.addEventListener(e, xem); },
      luu: async (f, d) => { const v = doc1(d); if (!hopLe(v)) throw new Error(f.loai === 'khoang' ? 'Từ ngày phải trước hoặc bằng đến ngày' : 'Chọn một ngày trong kỳ muốn xem'); doi($(`select[data-dv-ky="${s.dataset.dvKy}"]`) || s, v); } });
  };
  /* Nghe ở pha bắt để chạy trước màn: "Chọn kỳ khác" không phải một kỳ nên không cho lọt xuống màn */
  document.addEventListener('change', e => {
    const s = e.target; if (!s.matches?.('select[data-dv-ky]')) return;
    if (s.value === 'chon') { e.stopPropagation(); s.value = s.dataset.tg; return moChon(s); }
    s.dataset.tg = s.value; luu(s.dataset.dvKy, s.value);
  }, true);
  document.addEventListener('click', e => {
    const b = e.target.closest?.('[data-ky-di], [data-ky-bo]'), s = b && $(`select[data-dv-ky="${b.closest('[data-ky-dong]').dataset.kyDong}"]`); if (!s) return;
    const t = 'kyBo' in b.dataset ? '' : canh(s.dataset.tg, +b.dataset.kyDi); if (!t || hopLe(t)) doi(s, t);
  });
  return { doc, o: o1, dong, cap, luu, ma, khoang, ten, canh, hopLe };
})();
