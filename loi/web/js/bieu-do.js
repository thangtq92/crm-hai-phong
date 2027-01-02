'use strict';
/* Biểu đồ dùng chung, tự vẽ bằng SVG. Mọi hàm nhận số liệu đã tính sẵn, tự co theo bề rộng, có ô chú thích khi rê chuột, chạm hoặc dùng phím mũi tên.
   BD.cot(host, {nhan:['01/12'], loat:[{ten,so:[..],mau?}], dang:'tien'|'so'|'pt', chong:false, cao:220})   cột đứng, nhiều loạt thì đứng cạnh nhau hoặc chồng
   BD.duong(host, {nhan, loat:[{ten,so,truoc?:true}], dang, cao})   đường; truoc = nét đứt màu xám (kỳ trước); so null = ngắt
   BD.ngang([{ten,so,phu?,mau?,href?}], {dang, max?})   trả html: thanh ngang xếp hạng
   BD.ty([{ten,so,mau?}], {dang})   trả html: một thanh chia phần kèm chú giải và tỷ lệ
   BD.nhiet({hang:[..], cot:[..], so:[[..]], dang, ghi?})   trả html: bảng nhiệt, đậm = nhiều
   BD.tia([..], {rong,cao})   trả html: đường nhỏ không trục cho ô số
   thieu: [[tên nguồn chưa đủ số] theo từng mốc], bỏ trống được: mốc đó có khung nét đứt và câu ghi tên, ô null không coi là 0. Dùng cho cot, duong. Màn nào dùng thì tự khai kiểu [data-hut] (mẫu: tong-quan.css)
   BD.bangSo({nhan, loat, dang, dau:'Ngày'})   trả html: "Xem bảng số" mở ra được, đặt dưới biểu đồ
   BD.tieu('Tên khối', {phu})   trả html: tên khối kèm icon theo việc          BD.ket([{muc, chu, phu, href}])   trả html: ba câu đọc nhanh đầu báo cáo
   BD.oVach(chữ, số, max)   trả html: ô bảng có thanh so sánh
   BD.chuGiai(loat)   trả html chú giải màu (cần khi từ 2 loạt) */
const BD = (() => {
  const MAU = ['var(--m1)', 'var(--m2)', 'var(--m3)', 'var(--m4)', 'var(--m5)'], XAM = 'var(--m0)';
  const mau = (l, i) => l.mau || (l.truoc ? XAM : MAU[i] || XAM);
  const phan = (a, b) => b > 0 ? Math.max(0, Math.min(100, a / b * 100)) : 0;
  const tienGon = (n, max = Math.abs(n)) => {
    const [chia, dv] = max >= 1e9 ? [1e9, ' tỷ'] : max >= 1e6 ? [1e6, 'tr'] : max >= 1e4 ? [1e3, 'k'] : [1, 'đ'];
    return n ? (n / chia).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + dv : '0';
  };
  const tienThe = n => n ? tienGon(n) : '0đ'; /* số lớn trên thẻ, số đủ ghi ở giai */
  const DANG = { tien: fmt.tien, so: fmt.so, pt: n => (n ?? 0).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + '%' };
  const chu = (dang, n) => n == null ? '–' : (DANG[dang] || dang || fmt.so)(n);
  const gon = (dang, n, max) => dang === 'tien' ? tienGon(n, max) : dang === 'pt' ? fmt.so(n) + '%' : typeof dang === 'function' ? dang(n) : fmt.so(n);
  /* Vạch chia tròn số cho trục */
  const truc = (max, nguyen) => {
    if (!(max > 0)) return [0, 1];
    const tho = max / 4, mu = 10 ** Math.floor(Math.log10(tho)); let buoc = [1, 2, 5, 10].find(k => k * mu >= tho) * mu;
    if (nguyen) buoc = Math.max(1, Math.round(buoc));
    const vs = []; for (let i = 0; i <= Math.ceil(max / buoc - 1e-9); i++) vs.push(i * buoc);
    return vs;
  };
  const vach = (a, max, m) => html`<span class="bc-vach" aria-hidden="true"><i style="width:${phan(a, max).toFixed(1)}%${m ? ';background:' + m : ''}"></i></span>`;
  const oMau = (l, i) => html`<i class="mau ${l.truoc ? 'net' : ''}" style="${l.truoc ? 'border-color' : 'background'}:${mau(l, i)}"></i>`;
  const chuGiai = loat => html`<div class="chu-giai">${loat.map((l, i) => html`<span>${oMau(l, i)}${l.ten}</span>`)}</div>`;

  /* Khung chung cho cột và đường: trục, vùng chạm, ô chú thích, bàn phím */
  function khung(host, { nhan, loat, dang = 'so', cao = 220, chong = false, moTa = '', thieu = [] }, veHinh) {
    const n = nhan.length, tong = i => loat.reduce((t, l) => t + (l.so[i] || 0), 0);
    const max = Math.max(0, ...(chong ? nhan.map((_, i) => tong(i)) : loat.flatMap(l => l.so.map(v => v || 0))));
    const vs = truc(max, dang === 'so'), dinh = vs.at(-1), tren = 10, duoi = 24, goc = cao; let day = cao - duoi;
    ve(host, html`<div class="bd"><div data-ve></div><div class="bd-tip" hidden></div></div>`);
    const boc = host.firstElementChild, noi = $('[data-ve]', boc), tip = $('.bd-tip', boc);
    let rongCu = 0, dangO = -1, trai = 0, bang = 0; const dien = Dong.vuaCham();
    const y = v => day - (v / dinh) * (day - tren);
    const dung = rong => {
      trai = Math.max(...vs.map(v => gon(dang, v, dinh).length)) * 7 + 10; bang = (rong - trai) / n;
      const x = i => trai + bang * (i + .5), cach = Math.max(1, Math.ceil((Math.max(...nhan.map(t => String(t).length)) * 6.6 + 12) / bang));
      ve(noi, html`<svg width="${rong}" height="${cao}" tabindex="0" role="img" aria-label="${moTa || loat.map(l => l.ten).join(', ')}. Dùng phím mũi tên trái, phải để xem từng mốc">
        ${vs.map(v => html`<line class="ke" x1="${trai}" x2="${rong}" y1="${y(v)}" y2="${y(v)}"/><text x="${trai - 8}" y="${y(v) + 4}" text-anchor="end">${gon(dang, v, dinh)}</text>`)}
        ${nhan.map((_, i) => html`<rect class="vung" data-i="${i}" x="${trai + bang * i}" y="0" width="${bang}" height="${day}"/>`)}
        ${thieu.map((t, i) => t.length ? html`<path data-hut d="M${trai + bang * i} ${tren}h${bang}V${day}h${-bang}z"/>` : '')}<g pointer-events="none">${veHinh({ x, y, bang, day, trai, rong, dien: dien && !rongCu })}</g>
        ${nhan.map((t, i) => i % cach === 0 && x(i) < rong - 8 ? html`<text x="${x(i) + 18 > rong ? rong : x(i)}" y="${cao - 6}" text-anchor="${x(i) + 18 > rong ? 'end' : 'middle'}">${t}</text>` : '')}</svg>`);
    };
    const hien = i => {
      if (i < 0 || i >= n) return;
      const hut = thieu[i]?.join(', ');
      $$('.vung', noi).forEach((r, k) => r.classList.toggle('dang', k === i)); dangO = i;
      ve(tip, html`<b>${nhan[i]}</b>${loat.map((l, k) => html`<div>${oMau(l, k)}<span>${l.ten}</span><b class="so">${chu(dang, l.so[i])}</b></div>`)}${hut || chong && loat.length > 1 ? html`<div><span>Tổng${hut ? ', chưa đủ số của ' + hut : ''}</span><b class="so">${chu(dang, hut && loat.every(l => l.so[i] == null) ? null : tong(i))}</b></div>` : ''}`);
      tip.hidden = false;
      const giua = trai + bang * (i + .5), w = tip.offsetWidth;
      tip.style.left = Math.max(0, Math.min(host.clientWidth - w, giua + 14 + w <= host.clientWidth ? giua + 14 : giua - 14 - w)) + 'px';
    };
    const an = () => { tip.hidden = true; dangO = -1; $$('.vung.dang', noi).forEach(r => r.classList.remove('dang')); };
    on(noi, 'pointerover', '.vung', r => hien(+r.dataset.i));
    on(noi, 'click', '.vung', r => hien(+r.dataset.i));
    noi.addEventListener('pointerleave', an); noi.addEventListener('focusout', an);
    noi.addEventListener('keydown', e => {
      const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (d) { e.preventDefault(); hien(dangO < 0 ? (d > 0 ? 0 : n - 1) : Math.max(0, Math.min(n - 1, dangO + d))); }
      if (e.key === 'Escape') an();
    });
    new ResizeObserver(() => { const r = Math.floor(host.clientWidth), k = host.closest('.dang-phong'), c = k ? Math.max(goc, Math.round(innerHeight * .62 / Math.min(2, $$('.bd', k).length))) : goc; if (r > 100 && (r !== rongCu || c !== cao)) { cao = c; day = c - duoi; an(); dung(r); rongCu = r; } }).observe(host);
  }

  const cot = (host, o) => khung(host, o, ({ x, y, bang, day, dien }) => {
    const L = o.loat.length, k = o.chong ? 1 : L, w = Math.max(1, Math.min(26, (bang * .72 - (k - 1) * 2) / k));
    return o.nhan.map((_, i) => {
      let chan = day;
      return o.loat.map((l, j) => {
        const v = l.so[i] || 0; if (v <= 0) return '';
        const h = Math.max(2, day - y(v)), le = o.chong ? x(i) - w / 2 : x(i) - (k * w + (k - 1) * 2) / 2 + j * (w + 2), ben = o.chong ? chan : day, r = Math.min(3, w / 2, h);
        if (o.chong) chan -= h;
        return html`<path class="${dien ? 'moc' : ''}" style="--thu:${Math.min(i, 30)};fill:${mau(l, j)};stroke:var(--mat);stroke-width:${o.chong ? 1 : 0}" d="M${le} ${ben}V${ben - h + r}q0 ${-r} ${r} ${-r}h${w - 2 * r}q${r} 0 ${r} ${r}V${ben}z"/>`;
      });
    });
  });

  const duong = (host, o) => khung(host, o, ({ x, y, day, dien }) => o.loat.map((l, j) => {
    let d = '', bat = true, cuoi = null;
    l.so.forEach((v, i) => { if (v == null) { bat = true; return; } d += `${bat ? 'M' : 'L'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`; bat = false; cuoi = [x(i), y(v)]; });
    const dac = !j && !l.truoc && l.so.length > 1 && l.so.every(v => v != null);
    return html`${dac ? html`<path class="${dien ? 'vung-mo' : ''}" d="${d}V${day}H${x(0).toFixed(1)}z" style="fill:${mau(l, j)};fill-opacity:.09"/>` : ''}<path class="${dien && !l.truoc ? 'net-ve' : ''}" ${l.truoc ? '' : html`pathLength="1"`} d="${d}" style="fill:none;stroke:${mau(l, j)};stroke-width:2;stroke-linejoin:round${l.truoc ? ';stroke-dasharray:5 5' : ''}"/>${cuoi && !l.truoc ? html`<circle cx="${cuoi[0]}" cy="${cuoi[1]}" r="4" style="fill:${mau(l, j)};stroke:var(--mat);stroke-width:2"/>` : ''}`;
  }));

  const ngang = (ds, { dang = 'so', max } = {}) => {
    const m = max ?? Math.max(0, ...ds.map(d => d.so || 0));
    return html`<ul class="ngang" style="--n:${ds.length}">${ds.map(d => html`<li><span class="cat" title="${d.ten}">${d.href ? html`<a href="${d.href}">${d.nhan ?? d.ten}</a>` : d.nhan ?? d.ten}</span><span class="thanh" aria-hidden="true"><i style="width:${phan(d.so, m).toFixed(1)}%${d.mau ? ';background:' + d.mau : ''}"></i></span><b class="so">${chu(dang, d.so)}${d.phu != null && d.phu !== '' ? html`<small>${d.phu}</small>` : ''}</b></li>`)}</ul>`;
  };
  const ty = (ds, { dang = 'so' } = {}) => {
    const co = ds.filter(d => d.so > 0), t = co.reduce((a, d) => a + d.so, 0), m = d => mau(d, ds.indexOf(d));
    return html`<div class="ty" aria-hidden="true">${co.map(d => html`<i style="flex:${d.so};background:${m(d)}" title="${d.ten}"></i>`)}</div>
      <div class="chu-giai">${co.map(d => html`<span><i class="mau" style="background:${m(d)}"></i>${d.ten} <b class="so">${chu(dang, d.so)}</b> (${fmt.pt(d.so, t)})</span>`)}</div>`;
  };
  const nhiet = ({ hang, cot, so, dang = 'so', ghi }) => {
    const max = Math.max(0, ...so.flat().map(v => v || 0));
    return html`<div class="nhiet"><table><thead><tr><th></th>${cot.map(c => html`<th scope="col">${c}</th>`)}</tr></thead><tbody>${hang.map((h, i) => html`<tr><th scope="row">${h}</th>${cot.map((c, j) => {
      const v = so[i]?.[j], t = max && v ? v / max : 0;
      return html`<td class="so" title="${h}, ${c}: ${ghi ? ghi(i, j, v) : chu(dang, v)}" style="background:${v ? `color-mix(in srgb, var(--m1) ${Math.round(6 + t * 54)}%, #fff)` : 'var(--nen)'}">${v ? gon(dang, v, max) : ''}</td>`;
    })}</tr>`)}</tbody></table></div>`;
  };
  const tia = (ds, { rong = 120, cao = 28 } = {}) => {
    const max = Math.max(...ds, 0), min = Math.min(...ds, 0), k = max - min || 1, d = ds.map((v, i) => `${i ? 'L' : 'M'}${(i / Math.max(1, ds.length - 1) * (rong - 4) + 2).toFixed(1)} ${(cao - 3 - (v - min) / k * (cao - 6)).toFixed(1)}`).join('');
    return html`<svg class="tia" viewBox="0 0 ${rong} ${cao}" width="100%" height="${cao}" preserveAspectRatio="none" aria-hidden="true"><path d="${d}" style="fill:none;stroke:currentColor;stroke-width:1.8;vector-effect:non-scaling-stroke"/></svg>`;
  };
  const bangSo = ({ nhan, loat, dang = 'so', dau = '' }) => html`<details class="bang-so"><summary>Xem bảng số</summary><div class="bang" style="max-height:280px;overflow:auto"><table><thead><tr><th>${dau}</th>${loat.map(l => html`<th class="phai-chu">${l.ten}</th>`)}</tr></thead>
    <tbody>${nhan.map((t, i) => html`<tr><td>${t}</td>${loat.map(l => html`<td class="phai-chu so">${chu(dang, l.so[i])}</td>`)}</tr>`)}</tbody></table></div></details>`;
  /* ---------- Mảnh dùng chung cho mọi báo cáo ---------- */
  /* Khối nói về việc gì thì icon và nền theo việc đó, cùng bảng màu với ô số (LOAI_SO trong core.js). Xét từ trên xuống */
  const LOAI_KHOI = [[/phễu|từ khách mới/, 'loc', 'xanh'], [/sự cố|cần xử lý|để ý|lệch/, 'canh', 'do'], [/hủy|hoàn/, 'lui', 'do'], [/mua lại|quay lại|mua gì tiếp/, 'hai_chieu', 'ngoc'], [/lý do|chần chừ|hay nhắc|ghi chú/, 'chat', 'vang'],
    [/chưa thu/, 'lich', 'vang'], [/nguồn|từ đâu|quảng cáo|chiến dịch/, 'loa', 'tim'], [/doanh thu|doanh số|tiền|giảm giá/, 'tien', 'la'], [/giờ|thứ nào|nhanh hay chậm|lịch/, 'lich', 'vang'], [/vận chuyển|đơn lớn/, 'xe', 'xanh'],
    [/món|sản phẩm|bán ra|màu|size|mua bộ/, 'hop', 'vang'], [/xếp hạng|tỷ lệ|điểm|trung bình đội/, 'diem', 'tim'], [/gọi|liên hệ|nên chăm|hẹn|sau bán/, 'goi', 'ngoc'], [/nên làm|cần biết/, 'viec', 'xanh'], [/cửa hàng|hai bên|pos/, 'hai_ben', 'xanh'], [/khách|nhân viên|người|đội/, 'khach', 'xanh']];
  /* Tên khối kèm icon. ten = chữ để đọc; than = html thay chữ (vd: có đường dẫn); phu = chữ nhỏ đi kèm */
  const tieu = (ten, { phu = '', than, icon: i, mau: m, giai = '' } = {}) => {
    const [, i0, m0] = LOAI_KHOI.find(([re]) => re.test(String(ten).toLowerCase())) || [0, 'bieudo', 'xanh'];
    return html`<h2 class="h-khoi" title="${giai}"><i class="o-icon ${m || m0}" aria-hidden="true">${icon(i || i0)}</i><span>${than ?? ten}${phu ? html` <small>${phu}</small>` : ''}</span></h2>`;
  };
  /* Đọc nhanh: tối đa ba câu kết luận đặt đầu báo cáo, câu xấu và việc phải làm đứng trước. ds = [{muc: 'tot'|'xau'|'y'|'tin', chu, phu, href, nut}], bỏ qua mục rỗng.
     nut = thuộc tính data cho nút, vd {ds: 'nguon', khoa: 'Zalo'}; không có href, nut thì chỉ để đọc */
  const KET = { xau: ['canh', 'do', 'Cần xem'], y: ['viec', 'vang', 'Nên làm'], tot: ['xong', 'la', 'Tốt'], tin: ['bieudo', 'xanh', 'Đáng chú ý'] };
  const ket = ds => {
    const co = ds.filter(Boolean).sort((a, b) => Object.keys(KET).indexOf(a.muc) - Object.keys(KET).indexOf(b.muc)).slice(0, 3); if (!co.length) return '';
    return html`<section class="ket n${co.length}" aria-label="Đọc nhanh">${co.map(k => {
      const [i, m, ten] = KET[k.muc], bam = k.href || k.nut, than = html`<i class="o-icon ${m}" aria-hidden="true">${icon(i)}</i><span><em>${ten}</em><b>${k.chu}</b>${k.phu ? html`<small>${k.phu}</small>` : ''}</span>${bam ? icon('phai') : ''}`;
      return k.href ? html`<a href="${k.href}">${than}</a>` : k.nut ? html`<button type="button" ${Object.entries(k.nut).map(([t, v]) => html` data-${t}="${v}"`)}>${than}</button>` : html`<div>${than}</div>`;
    })}</section>`;
  };
  /* Tăng giảm viết thành chữ để ghép vào câu: "tăng 26%". Kỳ trước bằng 0 thì trả rỗng */
  const tangGiam = (nay, truoc) => { if (!truoc) return ''; const d = Math.round((nay - truoc) / truoc * 100); return d ? `${d > 0 ? 'tăng' : 'giảm'} ${fmt.so(Math.abs(d))}%` : 'không đổi'; };
  /* Doanh thu đổi vì số đơn hay vì giá trị mỗi đơn. a, b = {doanh_thu, so_don}. Dưới 5 đơn thì không kết luận */
  const viSao = (a, b, href = '', ten = 'Doanh thu') => {
    if (!(a.so_don >= 5 && b.so_don >= 5 && a.doanh_thu && b.doanh_thu)) return null;
    const t = tangGiam(a.doanh_thu, b.doanh_thu), len = a.doanh_thu >= b.doanh_thu;
    return { muc: t === 'không đổi' ? 'tin' : len ? 'tot' : 'xau', chu: `${ten} ${t}`, phu: `Số đơn ${tangGiam(a.so_don, b.so_don)}, tiền mỗi đơn ${tangGiam(a.doanh_thu / a.so_don, b.doanh_thu / b.so_don)}`, href };
  };
  /* Số trong ô bảng kèm thanh nhỏ bên dưới để so các dòng bằng mắt */
  const oVach = (chu_, a, max, giai = '') => html`<span class="o-vach" title="${giai}">${chu_}<i aria-hidden="true"><i style="width:${phan(a, max).toFixed(1)}%"></i></i></span>`;
  return { tieu, ket, tangGiam, viSao, oVach, MAU, XAM, phan, vach, truc, tienGon, tienThe, chu, chuGiai, cot, duong, ngang, ty, nhiet, tia, bangSo };
})();
