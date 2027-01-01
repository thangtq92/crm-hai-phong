'use strict';
/* Phần riêng của Phòng Quảng cáo (phong_quang_cao.py): quảng cáo từng dự án bán hàng và luật rút từ Msmile. phong-marketing.js gọi pqcDuAn(d) ở bước 5, pqcLuat(d) ở bước 6.
   Chỉ đọc. Chưa có số thì ghi rõ vì sao, không thay bằng 0 */
const pqcDuAn = d => {
  const thap = v => v == null ? 'Chưa có' : fmt.so(Math.round(v * 100) / 100);
  const lech = (a, b) => { const p = a != null && b ? Math.round((a / b - 1) * 100) : null; return p == null ? '' : html`<small class="mo">${p ? `${p > 0 ? 'Tăng' : 'Giảm'} ${fmt.so(Math.abs(p))}% so với 7 ngày trước` : 'Bằng 7 ngày trước'}</small>`; };
  const o = (nhan, so, phu = '') => html`<div><dt>${nhan}</dt><dd><b class="so">${so}</b>${phu}</dd></div>`;
  const thieu = q => q.cu ? 'Số đã cũ' : q.du < 7 ? 'Thiếu ngày' : '', lai = (a, q) => thieu(q) ? html`<em class="pqc-nhan vang">${thieu(q)}</em>` : a.roas == null || !a.hoa_von ? '' : a.roas < a.hoa_von ? html`<em class="pqc-nhan do">Dưới hòa vốn</em>` : html`<em class="pqc-nhan la">Trên hòa vốn</em>`;
  const viec = q => { const v = q.viec, n = v.nhom; return html`<div class="pqc-viec"><p><b>${fmt.so(v.chay)} camp đang chạy</b><small class="mo">Số đủ tới ${fmt.ngay(v.ngay_du)}${q.cu ? ', đã cũ' : ''}</small></p>
    ${q.cu ? html`<p class="mo">Lấy số mới trước khi quyết tăng hay tắt.</p>` : html`<ul>${[['do', n.cat, 'Tắt, giảm'], ['la', n.tang, 'Tăng'], ['vang', n.canh, 'Để ý'], ['', n.giu + n.cho, 'Giữ, chờ số'], ['', v.da_lam, 'Đã làm']].map(([m, s, t]) => html`<li class="${s ? m : ''}"><b class="so">${fmt.so(s)}</b><span>${t}</span></li>`)}</ul>`}
    <a class="nut" href="${q.dich_viec}">${icon('dich')}<span>Xem từng camp</span></a></div>`; };
  const the = q => { const a = q.nay, t = q.du === 7 && q.du_truoc === 7 ? q.truoc : null; return html`<article class="khoi pqc-da"><div class="khoi-dau"><h3>${q.ten}</h3>${lai(a, q)}</div>
    ${q.du < 7 ? html`<p class="mo">Mới có tiền chi của ${q.du} trên 7 ngày tới ${fmt.ngay(q.den)}, nên chưa so với hòa vốn.</p>` : ''}
    <dl class="pqc-so">${o('Tiền quảng cáo', fmt.tien(a.chi), lech(a.chi, t?.chi))}${o('Bán từ quảng cáo', fmt.tien(a.dt), lech(a.dt, t?.dt))}${o('Đơn', fmt.so(a.don), a.don ? html`<small class="mo">${fmt.tien(Math.round(a.chi / a.don))} một đơn</small>` : '')}${o('ROAS', thap(a.roas), html`<small class="mo">${a.hoa_von ? `Hòa vốn ${thap(a.hoa_von)}` : 'Chưa biết mức hòa vốn'}</small>`)}</dl>
    ${q.viec ? viec(q) : html`<p class="mo">Dự án này chưa có luật tăng, tắt từng camp.</p>`}<p class="pqc-chan"><small class="mo">${fmt.ngay(q.tu)} đến ${fmt.ngay(q.den)}. ${q.nguon}</small><a href="${q.dich}">Mở số chi tiết</a></p></article>`; };
  const co = d.qc.filter(q => q.nay), chua = d.qc.filter(q => !q.nay);
  return html`<section class="pqc"><div class="khoi-dau"><h2>Quảng cáo từng dự án</h2><small class="mo">7 ngày tới ngày cuối có tiền chi</small></div>
    ${co.length ? html`<div class="pqc-luoi">${co.map(the)}</div>` : html`<p class="mo">Chưa dự án nào có số quảng cáo trong 7 ngày qua.</p>`}
    ${chua.length ? html`<p class="mo">Chưa có số: ${chua.map(q => `${q.ten} (${(q.loi || 'chưa có tiền chi trong 40 ngày qua').toLowerCase()})`).join(', ')}.</p>` : ''}</section>`;
};
const pqcLuat = d => html`<section class="khoi"><div class="khoi-dau"><h2>Luật rút từ số bán thật</h2><small class="mo">Cả đội theo, mỗi luật có người giữ</small></div><ol class="pqc-luat">${d.bai_hoc.map(b => html`<li><img class="pqc-mat" src="/tt/img/dt-${b.vai}.svg" alt="" width="36" height="36" loading="lazy"><div><b>${b.luat}</b><span>${b.vi_sao}</span><small>${d.vai.find(v => v.ma === b.vai)?.ngan || ''} giữ</small></div></li>`)}</ol></section>`;
