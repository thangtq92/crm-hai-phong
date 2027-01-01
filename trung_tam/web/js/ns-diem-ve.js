'use strict';
/* Điểm và thứ hạng, phần vẽ dùng chung: huy hiệu bậc, vòng điểm, hình mạng tám mặt, dòng tiêu chí. Số liệu: /tt/api/ns/diem (NHAN-SU.md mảng 8) */
const DG = (() => {
  const API = '/tt/api/ns/diem', di = q => App.diToi('thu-hang', NS.sach(q));
  /* Mức màu của một điểm: tốt, khá, cần chú ý, yếu */
  const mau = d => d == null ? 'rong' : d >= 80 ? 'tot' : d >= 65 ? 'kha' : d >= 50 ? 'vua' : 'yeu';
  const MAU_XEP = ['tot', 'tot', 'dang', 'chu-y', 'xau'], so = d => d == null ? '–' : d.toLocaleString('vi-VN', { maximumFractionDigits: 1 });
  const loai = (D, i) => i == null ? NS.nhan(['Chưa đủ dữ liệu', 'dung']) : NS.nhan([D.xep_loai[i], MAU_XEP[i]]);
  /* Huy hiệu: khiên có số bậc, số sao bằng số bậc */
  const huy = (bac, ten = '', co = '') => html`<span class="dg-huy dg-b${bac} ${co}" title="Bậc ${bac}${ten ? ': ' + ten : ''}"><svg viewBox="0 0 48 54" aria-hidden="true"><path class="n" d="M24 2l19 7v17c0 13-8 21-19 26C13 47 5 39 5 26V9z"/><path class="t" d="M24 7l14.500 5.300V26c0 10-6 16.500-14.500 20.700C15.500 42.500 9.500 36 9.500 26V12.300z"/><text x="24" y="33" text-anchor="middle">${bac}</text></svg><span class="an-chu">Bậc ${bac}</span></span>`;
  const vong = (d, chu) => html`<div class="dg-vong dg-m-${mau(d)}"><svg viewBox="0 0 120 120" aria-hidden="true"><circle class="n" cx="60" cy="60" r="52"/><circle class="v" cx="60" cy="60" r="52" pathLength="100" stroke-dasharray="${Math.max(0, Math.min(100, d || 0))} 100" transform="rotate(-90 60 60)"/></svg><div><b class="so">${so(d)}</b><small>${chu}</small></div></div>`;
  const dong = s => s.split(' ').reduce((a, c) => { const l = a.length - 1; if (l >= 0 && (a[l] + ' ' + c).length <= 13) a[l] += ' ' + c; else a.push(c); return a; }, []);
  /* Hình mạng: mỗi cánh một tiêu chí. Mặt chưa có số thì cánh đó nét đứt, không kéo hình về 0 */
  const mang = tc => {
    const n = tc.length; if (n < 3) return '';
    const R = 112, X = 215, Y = 158, g = i => -Math.PI / 2 + i * 2 * Math.PI / n, p = (i, r) => [X + Math.cos(g(i)) * r, Y + Math.sin(g(i)) * r].map(v => v.toFixed(1));
    const da = r => tc.map((_, i) => p(i, r).join(',')).join(' '), co = tc.map((k, i) => k.diem == null ? null : p(i, Math.max(4, k.diem / 100 * R))).filter(Boolean);
    return html`<div class="bd dg-mang"><svg viewBox="0 0 430 322" role="img" aria-label="${tc.map(k => `${k.ten}: ${k.diem == null ? 'chưa có số' : k.diem}`).join('; ')}">${[1, .75, .5, .25].map(v => html`<polygon class="l" points="${da(R * v)}"/>`)}
      ${tc.map((k, i) => html`<line class="${k.diem == null ? 'dut' : 'l'}" x1="${X}" y1="${Y}" x2="${p(i, R)[0]}" y2="${p(i, R)[1]}"/>`)}${co.length > 2 ? html`<polygon class="h" points="${co.map(c => c.join(',')).join(' ')}"/>` : ''}${co.map(c => html`<circle class="c" cx="${c[0]}" cy="${c[1]}" r="4"/>`)}
      ${tc.map((k, i) => { const [x, y] = p(i, R + 15).map(Number), ds = dong(k.ten), lech = Math.cos(g(i)); return html`<text x="${x}" y="${(y + 4 - (ds.length - 1) * 7 * (1 - Math.sin(g(i)))).toFixed(1)}" text-anchor="${lech > .2 ? 'start' : lech < -.2 ? 'end' : 'middle'}">${ds.map((s, j) => html`<tspan x="${x}" dy="${j ? 14 : 0}">${s}</tspan>`)}</text>`; })}</svg></div>`;
  };
  /* Một dòng tiêu chí: tên, thanh, điểm, điểm từ đâu ra. nut: nút chỉnh của người quản lý */
  const tieuChi = (k, nut = '') => html`<li class="dg-tc dg-m-${mau(k.diem)}" data-tc="${k.ma}"><i class="dg-i" aria-hidden="true">${icon(k.icon)}</i><div class="dg-than"><p><b>${k.ten}</b><small title="Chiếm ${k.ts} phần trăm điểm tổng">${k.ts}%</small><strong class="so">${so(k.diem)}</strong></p>
      <div class="dg-thanh" aria-hidden="true"><u style="width:${k.diem || 0}%"></u></div><small class="mo" title="${k.mo_ta}">${k.chu}${k.sua ? html`. <em>${k.boi || 'Quản lý'} ${k.sua > 0 ? 'cộng' : 'trừ'} ${Math.abs(k.sua)}: ${k.ly_do}</em>` : k.tay && k.boi ? html`. <em>${k.boi} chấm</em>` : ''}</small></div>${nut}</li>`;
  /* Đường lên bậc kế: mỗi chấm một tháng đạt điểm */
  const duong = l => !l ? html`<p>Đã ở bậc cao nhất.</p>` : html`<p>Lên <b>${l.ten}</b>: giữ từ <b class="so">${l.diem}</b> điểm trong ${l.thang} tháng liền.</p><div class="dg-cham" role="img" aria-label="Đã đạt ${l.da} trên ${l.thang} tháng">${Array.from({ length: l.thang }, (_, i) => html`<i class="${i < l.da ? 'dat' : ''}">${i < l.da ? icon('xong') : i + 1}</i>`)}</div><small class="mo">${l.du ? 'Đã đủ điều kiện, chờ Chủ hệ thống xếp bậc.' : `Đã đạt ${l.da}/${l.thang} tháng, tính theo các tháng đã chốt.`}</small>`;
  const doi = (nay, truoc) => { if (nay == null || truoc == null) return ''; const d = Math.round((nay - truoc) * 10) / 10; return html`<span class="dg-doi ${d > 0 ? 'len' : d < 0 ? 'xuong' : ''}">${d ? `${d > 0 ? 'Tăng' : 'Giảm'} ${so(Math.abs(d))}` : 'Giữ nguyên'} so với tháng trước</span>`; };
  return { API, di, mau, so, loai, huy, vong, mang, tieuChi, duong, doi };
})();
