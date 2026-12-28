'use strict';
/* Cột bên phải của sa bàn điều hành: bốn đồng hồ kèm sóng, và dòng sự kiện mới nhất. Đổi số thì kim và chữ trượt nhẹ, không vẽ lại cả khối. */
window.SaBanSo = (host, { chu, giay, cach, it }) => {
  const O = [['cpu', 'CPU', 'một giờ qua'], ['ram', 'RAM', 'một giờ qua'], ['dia', 'Ổ đĩa', 'một giờ qua'], ['ms', 'Trả lời', '5 phút qua']], CUNG = 'M12 60 A46 46 0 0 1 104 60', HINH = { mo: 'khach', ban: 'len', sao: 'kho', cb: 'canh', on: 'xong' };
  ve(host, html`<div class="sb-dh-ds">${O.map(([k, ten, ky]) => { const ruot = html`<svg viewBox="0 0 116 66" aria-hidden="true"><path class="ray" d="${CUNG}" pathLength="100"/><path class="kim" d="${CUNG}" pathLength="100"/></svg><b class="so"></b><span>${ten}</span><svg class="song" viewBox="0 0 100 24" preserveAspectRatio="none" role="img" aria-label="${ten}, ${ky}"><path class="nen"/><path class="net" vector-effect="non-scaling-stroke"/></svg>`; return k === 'ram' || k === 'dia' ? html`<button type="button" class="sb-dh" data-dh="${k}" title="Xem ${ten} đang nằm ở đâu">${ruot}</button>` : html`<div class="sb-dh" data-dh="${k}">${ruot}</div>`; })}</div>
    <div class="sb-tin"><h3>Vừa diễn ra</h3><ol aria-live="off"></ol></div>`);
  const dang = new WeakMap();
  /* Chữ số trượt tới số mới trong 0,6 giây. v = null thì hiện gạch */
  const so = (n, v, viet = x => fmt.so(Math.round(x))) => {
    const cu = dang.get(n); if (cu?.v === v) return; cancelAnimationFrame(cu?.h);
    const tu = cu?.nay ?? v, o = { v, nay: v, h: 0 }; dang.set(n, o); if (v == null || tu == null || tu === v || it.matches || document.hidden) return chu(n, v == null ? '–' : viet(v));
    const t0 = performance.now(), b = t => { const p = Math.min(1, (t - t0) / 600), e = 1 - (1 - p) ** 3; o.nay = tu + (v - tu) * e; chu(n, viet(p < 1 ? o.nay : v)); if (p < 1) o.h = requestAnimationFrame(b); }; o.h = requestAnimationFrame(b);
  };
  /* Sóng: chỗ chưa có số thì đứt đoạn, không nối bừa */
  const song = (e, ds, max) => {
    const n = Math.max(2, ds.length), diem = ds.map((v, i) => v == null ? null : [i / (n - 1) * 100, 22 - Math.min(1, v / max) * 19]), doan = []; let nay = null;
    for (const p of diem) { if (!p) nay = null; else if (nay) nay.push(p); else doan.push(nay = [p]); }
    const net = d => d.length > 1 ? 'M' + d.map(p => p.map(x => x.toFixed(1)).join(' ')).join('L') : `M${Math.max(0, d[0][0] - .8)} ${d[0][1].toFixed(1)}h1.6`;
    $('.net', e).setAttribute('d', doan.map(net).join('') || 'M0 0'); $('.nen', e).setAttribute('d', doan.filter(d => d.length > 1).map(d => `${net(d)}L${d.at(-1)[0].toFixed(1)} 24L${d[0][0].toFixed(1)} 24Z`).join('') || 'M0 0');
  };
  let daCo = null;
  return {
    so,
    dat(d, mat) {
      const ms = d.ms, m4 = ms == null ? 'yen' : ms > 2000 ? 'nguy' : ms > d.cham ? 'canh' : 'tot';
      O.forEach(([k], i) => {
        const e = $(`[data-dh="${k}"]`, host), v = i < 3 ? d.may[i].so : ms, muc = mat ? 'yen' : i < 3 ? v == null ? 'yen' : d.may[i].muc : m4, ty = v == null ? 0 : i < 3 ? v : Math.min(100, Math.sqrt(v / 2000) * 100);
        e.className = `sb-dh ${muc}`; $('.kim', e).style.strokeDasharray = `${mat ? 0 : ty} 200`; so($('b', e), mat ? null : v, i < 3 ? x => Math.round(x) + '%' : x => giay(x).replace(' giây', 's'));
        const ds = i < 3 ? [...d.song.map(r => r[i]), v] : d.song_ms; song($('.song', e), ds, i < 3 ? 100 : Math.max(400, ...ds.map(x => x || 0)));
      });
      /* Dòng sự kiện: tin mới trượt vào từ trên */
      const khoa = t => t.luc + t.chu + t.noi, tin = $('.sb-tin ol', host), moi = d.tin.map(khoa), doi = moi.join('|');
      if (tin.dataset.k !== doi || !d.tin.length && !tin.firstChild) {
        tin.dataset.k = doi; ve(tin, d.tin.length ? d.tin.map(t => html`<li class="${t.muc || 'thuong'} ${daCo && !daCo.has(khoa(t)) ? 'moi' : ''}"><i>${icon(HINH[t.loai] || 'chuong')}</i><div><b>${t.chu}</b><small>${t.noi}</small></div><time data-luc="${t.luc}"> </time></li>`) : html`<li class="trong-tin">Chưa có sự kiện nào trong hai ngày qua</li>`);
        if (d.nguoi != null) daCo = new Set(moi);
      }
      for (const n of $$('time', tin)) chu(n, cach(Math.max(0, (new Date(d.luc) - new Date(n.dataset.luc)) / 1000)).replace(' trước', ''));
    },
  };
};
