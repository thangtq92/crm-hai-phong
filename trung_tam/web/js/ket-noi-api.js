'use strict';
/* Khung Kết nối với hệ thống khác ở màn Sức khỏe hệ thống. Số đi cùng nhịp 5 giây của sa bàn (d.api), mỗi lượt là lượt gọi API có thật do dự án tự đếm. */
window.KetNoiApi = (() => {
  const HE = { pancake: ['hop', '#1c9a6c'], facebook: ['loa', '#2f6fd6'], chat: ['chat', '#7a5fd0'], claude: ['diem', '#c8693a'], sheet: ['bieudo', '#2b8a4b'], drive: ['kho', '#b07a12'] };
  const NHAN = { nguy: 'Cần nối lại', canh: 'Cần xem', tot: 'Đang đồng bộ', tat: 'Chưa nối' };
  let cu = '', cuEl = null;
  const giay = ms => ms == null ? '–' : `${(Math.max(10, ms) / 1000).toFixed(ms >= 1000 ? 1 : 2).replace('.', ',')} giây`;
  const cach = (luc, nay) => { if (!luc) return 'Chưa có lượt nào'; const s = Math.max(0, (new Date(nay) - new Date(luc)) / 1000); return s < 60 ? 'vừa xong' : s < 3600 ? `${Math.floor(s / 60)} phút trước` : s < 172800 ? `${Math.floor(s / 3600)} giờ trước` : `${Math.floor(s / 86400)} ngày trước`; };
  const cot = h => { const max = Math.max(1, ...h.cot.map(c => c[0])); return html`<div class="kn-cot" role="img" aria-label="${`24 giờ qua: ${fmt.so(h.lan)} lượt gọi, ${fmt.so(h.hong)} lượt hỏng`}">${h.cot.map(([n, x], i) => html`<i title="${`${23 - i ? `${23 - i} giờ trước` : 'Giờ này'}: ${fmt.so(n)} lượt${x ? `, ${fmt.so(x)} hỏng` : ''}`}" style="height:${n ? Math.max(8, n / max * 100) : 4}%" class="${n ? '' : 'khong'}">${x ? html`<u style="height:${Math.max(12, x / n * 100)}%"></u>` : ''}</i>`)}</div>`; };
  const the = (h, nay, chu) => { const [ic, mau] = HE[h.ma] || ['hop', '#5b6f8c'], noi = h.ds.filter(d => d.noi); return html`<article class="kn-the ${h.muc}"><header><i style="background:${mau}">${icon(ic)}</i><div><h3>${h.ten}</h3><small>${h.viec}</small></div><span class="kn-tt">${NHAN[h.muc]}</span></header>
    <p class="kn-luc"><b>${h.luc ? 'Đồng bộ ' + cach(h.luc, nay) : 'Chưa có lượt nào'}</b></p>
    ${h.dem ? html`${cot(h)}<dl><div><dt>Lượt gọi 24 giờ</dt><dd class="so">${fmt.so(h.lan)}</dd></div><div class="${h.hong ? 'xau' : ''}"><dt>Lượt hỏng</dt><dd class="so">${fmt.so(h.hong)}</dd></div><div><dt>Chờ trả lời</dt><dd class="so">${giay(h.ms)}</dd></div></dl>` : ''}
    <ul>${noi.map(d => html`<li class="${d.muc}"><div><b>${d.ten}</b><small>${d.muc === 'tot' ? cach(d.luc, nay) : d.ct || d.chu}</small></div>${d.dong.length ? html`<p>${d.dong.map(([t, v]) => html`<span>${t} <b class="so">${v}</b></span>`)}</p>` : ''}${chu ? html`<a href="${d.duong}">Mở</a>` : ''}</li>`)}</ul>
    ${h.xau ? html`<p class="kn-xau">Lỗi gần nhất ${cach(h.xau.luc, nay)}: ${h.xau.chu}</p>` : ''}</article>`; };
  return {
    cach,
    ve(host, d) {
      if (!host) return; const ds = d.api || [], phut = d.luc.slice(0, 16), khoa = phut + JSON.stringify(ds); if (khoa === cu && cuEl === host) return; cu = khoa; cuEl = host;
      const noi = ds.filter(h => h.noi), chua = ds.filter(h => !h.noi), xau = noi.filter(h => h.muc !== 'tot').length;
      host.hidden = !ds.length; if (!ds.length) return;
      ve(host, html`<div class="khoi-dau"><div><h2>Kết nối với hệ thống khác</h2><small class="mo">${noi.length ? `${noi.length} hệ thống đang nối${xau ? `, ${xau} cần xem` : ', đều bình thường'}` : 'Chưa nối hệ thống nào'}</small></div></div>
        ${noi.length ? html`<div class="kn-ds">${noi.map(h => the(h, d.luc, d.chu))}</div>` : ''}
        ${chua.length ? html`<p class="kn-chua"><span>Chưa nối</span>${chua.map(h => d.chu ? html`<a href="${h.ds[0].duong}" title="${h.viec}">${h.ten}</a>` : html`<span class="kn-ten">${h.ten}</span>`)}</p>` : ''}`);
    },
  };
})();