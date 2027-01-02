'use strict';
/* Các tấm số có hình, bấm được, dùng chung cho mọi màn (kiểu tấm: css/tam.css). Mọi hàm trả html, màn tự gắn sự kiện theo thuộc tính data của mình.
   Tam.nhom({thuoc:'data-nhom', dang, nhan, ds:[{khoa, ten, khi?, so, phu?, icon?, mau?, href?, chay?, xem?}]})   hàng ô lọc có màu; bấm ô nào thì lọc ô đó. so là số hoặc chữ đã viết sẵn; xem: ô này chỉ để xem
   Tam.luoi([tấm, tấm, ...])   xếp 1 đến 4 tấm một hàng, tự xuống hàng khi hẹp; tấm rỗng ('') tự bỏ
   Tam.tien({icon?, ten, so, phu?, cot?:[{nhan, so, chu}], duoi?:[[số, chữ, giải thích?]], href?})   tấm xanh đậm: MỘT con số chính của màn, kèm cột theo thời gian; cột cuối màu vàng
   Tam.cot({icon, ten, phu?, ds:[{khoa, ten, so, chu?}], thuoc?, dang?})   cột đứng tới 8 cột, cột cao nhất đậm
   Tam.dai({icon, ten, phu?, ds:[{khoa, ten, nhan?, so, chu?, mau?}], thuoc?, dang?, nhieu?:8})   nhan: html hiện thay tên, như logo nguồn; một dải chia phần kèm chú giải
   Tam.hang({icon, ten, phu?, ds:[{khoa, ten, phu, hinh?, href?}], thuoc?, dang?, nut?})   xếp hạng có hình, ba hạng đầu màu vàng
   Tam.the({icon, ten, phu?, nut?}, nội dung)   tấm trắng trống để đặt hình khác (BD.ngang, vòng, bậc...)
   Tam.vong({pt, so, chu, mau?})   vòng tròn một tỷ lệ (0 đến 100)      Tam.MAU: màu chia phần theo thứ tự
   mau của ô: xanh la cam troi tim do ngoc vang xam. Không có thuoc thì tấm chỉ để xem. */
const Tam = (() => {
  const MAU = ['var(--m1)', '#1f8f7a', '#e2852a', '#7d68c4', '#2d9bc7', '#c9508a', '#b08a2e', 'var(--lam-602)'], O = { xanh: 'xanh', la: 'la', do: 'do', tim: 'tim', ngoc: 'ngoc', vang: 'cam', xam: 'xam' };
  const phan = (a, b) => b > 0 ? Math.max(0, Math.min(1, a / b)) : 0;
  const chu = x => x.chu ?? (typeof x.so === 'number' ? fmt.so(x.so) : x.so);
  const dau = ({ icon: i, ten, phu = '', nut = '' }) => html`<h3>${icon(i)}<span>${ten}</span>${nut || (phu ? html`<small>${phu}</small>` : '')}</h3>`;
  const the = (o, trong_, lop = '') => html`<section class="tm-the ${lop}">${dau(o)}${trong_}</section>`;
  const khongCo = html`<p class="mo">Chưa có số.</p>`;
  /* Phần tử bấm được khi có thuoc, đường dẫn khi có href, còn lại chỉ để xem */
  const o1 = (x, { thuoc, dang }, lop, trongNut) => x.href ? html`<a class="${lop}" href="${x.href}" title="${x.giai || ''}">${trongNut}</a>`
    : thuoc && !x.xem ? html`<button type="button" class="${lop}" ${new An(thuoc)}="${x.khoa ?? ''}" aria-pressed="${String(String(x.khoa ?? '') === String(dang ?? ''))}" title="${x.giai || ''}">${trongNut}</button>` : html`<div class="${lop}" title="${x.giai || ''}">${trongNut}</div>`;
  return {
    MAU, the,
    nhom: ({ ds, nhan = '', ...o }) => html`<div class="tm-nhom" style="--n:${ds.length}" role="group" aria-label="${nhan}">${ds.map(x => { const [i, m] = loaiSo(x.ten); return o1(x, o, `tm-${x.mau || O[m]} ${x.so === 0 && x.khoa ? 'rong' : ''}`, html`<i>${icon(x.icon || i)}</i><span><small>${x.ten}${x.khi ? html`<span class="khi">, ${x.khi}</span>` : ''}</small><b class="so" ${x.chay ? html`data-chay="${x.chay}"` : ''}>${chu(x)}</b>${x.phu ? html`<small class="so">${x.phu}</small>` : ''}</span>`); })}</div>`,
    luoi: ds => { const co = ds.filter(Boolean); return co.length ? html`<div class="tm-luoi tm-${Math.min(4, co.length)}">${co}</div>` : ''; },
    tien: ({ icon: i = 'tien', ten, so, phu = '', cot = [], duoi = [], href }) => { const max = Math.max(1, ...cot.map(x => x.so)); return html`<section class="tm-the tm-tien">${dau({ icon: i, ten, nut: href ? html`<a href="${href}">Xem thêm</a>` : '' })}<p class="tm-lon"><b class="so">${so}</b>${phu ? html`<span>${phu}</span>` : ''}</p>
      ${cot.length ? html`<div class="tm-thang" role="img" aria-label="${ten}, ${cot.length} mốc gần đây">${cot.map(x => html`<i title="${x.nhan}: ${chu(x)}" style="--c:${(x.so / max * 100).toFixed(1)}%"></i>`)}</div><p class="tm-moc"><span>${cot[0].nhan}</span><span>${cot.at(-1).nhan}</span></p>` : ''}
      ${duoi.length ? html`<dl>${duoi.map(([s, t, g = '']) => html`<div title="${g}"><dd class="so">${s}</dd><dt>${t}</dt></div>`)}</dl>` : ''}</section>`; },
    cot: ({ ds, ...o }) => { const max = Math.max(0, ...ds.map(x => x.so)); return the(o, max ? html`<div class="tm-cot">${ds.map(x => o1(x, o, x.so === max ? 'nhat' : '', html`<b class="so">${chu(x)}</b><i style="height:calc((100% - 58px) * ${phan(x.so, max).toFixed(3)})"></i><span>${x.ten}</span>`))}</div>` : khongCo); },
    dai: ({ ds, nhieu = 8, ...o }) => { const co = ds.filter(x => x.so > 0), tong = co.reduce((t, x) => t + x.so, 0), m = x => x.mau || MAU[Math.min(ds.indexOf(x), MAU.length - 1)]; let hien = co.slice(0, nhieu); const dg = o.dang && co.find(x => x.khoa === o.dang); if (dg && !hien.includes(dg)) hien = [...hien.slice(0, -1), dg];
      return the(o, co.length ? html`<div class="tm-dai" aria-hidden="true">${co.map(x => html`<i title="${x.ten}" style="flex:${x.so};background:${m(x)}"></i>`)}</div><div class="tm-chu">${hien.map(x => o1(x, o, '', html`<i style="background:${m(x)}"></i><span>${x.nhan ?? x.ten}</span><b class="so">${x.chu ?? (phan(x.so, tong) * 100).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + '%'}</b>`))}</div>` : khongCo); },
    hang: ({ ds, het = false, ...o }) => the(o, ds.length ? html`<div class="tm-hang ${het ? 'het' : ''}">${ds.map((x, i) => o1(x, o, '', html`${x.hinh || ''}<span><b>${x.ten}</b><small class="so">${x.phu}</small></span><em class="so ${(x.hang ?? i + 1) < 4 ? 'dau' : ''}">${x.hang ?? i + 1}</em>`))}</div>` : khongCo),
    vong: ({ pt: p, so, chu: c = '', mau = MAU[0] }) => html`<div class="tm-vong" role="img" aria-label="${so} ${c}"><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="50"/><circle class="v" cx="60" cy="60" r="50" pathLength="100" style="stroke:${mau};stroke-dasharray:${Math.max(0, Math.min(100, p || 0))} 100"/></svg><p><b class="so">${so}</b><small>${c}</small></p></div>`,
  };
})();