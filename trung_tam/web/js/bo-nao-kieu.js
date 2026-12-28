'use strict';
/* Ba kiểu trình bày của thẻ Roadmap trên máy tính (bo-nao-duong.js gọi): Hành trình (đường đi, một chặng mở ra), Cột quý (kéo thẻ giữa các cột), Dải dự án (mỗi dự án một dải, xem cả năm).
   Mỗi kiểu là một hàm (R) trả html. R = { ma, bat, chang, hang, mo, dang }: chang từng quý, hang từng dự án hoặc từng vùng, mo các ô đang mở hết, dang chặng đang xem. Lựa chọn nhớ theo từng người trên từng máy. */
window.BNKieu = (() => {
  const DS = [['duong', 'Hành trình', 'duong', 'Đường đi cả năm, mở từng chặng'], ['cot', 'Cột quý', 'cot3', 'Kéo thẻ giữa các quý'], ['dai', 'Dải dự án', 'lan', 'So các dự án cạnh nhau']];
  const KHOA = () => 'hp-bn-roadmap-' + (App.me?.id || ''), dung = v => DS.some(d => d[0] === v) ? v : 'duong';
  const nho = v => { try { if (v) localStorage.setItem(KHOA(), v); return dung(localStorage.getItem(KHOA())); } catch { return dung(v); } };
  const tenQuy = (R, c) => c === R.chang[0] ? 'Quý này' : BN.quy(c.q, true), tronQuy = c => c.q === 'sau' ? 'Để sau' : BN.quy(c.q);
  const nut = kieu => html`<div class="bn-doan rk-chon" role="group" aria-label="Kiểu trình bày">${DS.map(([k, t, i, m]) => html`<button type="button" data-kieu="${k}" aria-pressed="${String(k === kieu)}" title="${m}">${icon(i)}${t}</button>`)}</div>`;

  /* ---- Mảnh dùng chung ---- */
  const chot = m => m.uu.chot ? html`<i class="rk-ghim" title="Bạn đã chốt quý này">${icon('ghim')}</i>` : '';
  const han = m => m.uu.han ? html`<time title="Hạn ${fmt.ngay(m.uu.han)}" class="${soNgay(BN.D.nay, m.uu.han) <= 7 ? 'gan' : ''}">${soNgay(BN.D.nay, m.uu.han) <= 45 ? BN.con(m.uu.han) : fmt.ngayNgan(m.uu.han)}</time>` : '';
  const nhanDa = (R, m) => R.ma ? html`<i class="bn-mv" style="background:${m.v.mau}"></i><span>${m.v.ten}</span>` : html`${BN.logo(m.b)}<span>${m.b.ten}</span>`;
  const the = (R, m) => html`<button type="button" class="rk-the ${m.uu.m}" data-muc="${m.k}" draggable="true"><span class="rk-tua"><b>${m.ten}</b>${chot(m)}</span><span class="rk-chan"><span class="rk-da">${nhanDa(R, m)}</span>${han(m)}${m.uu.viec ? chuDau(m.uu.viec.ai, 'be') : ''}</span></button>`;
  const gon = m => html`<button type="button" class="rk-gon ${m.uu.m}" data-muc="${m.k}" draggable="true" title="${m.ten}"><span>${m.ten}</span>${chot(m)}${m.uu.viec ? chuDau(m.uu.viec.ai, 'be') : ''}</button>`;
  const them = (o, n, tat) => html`<button type="button" class="rk-them" data-them="${o}">${tat ? 'Thu gọn' : `Xem thêm ${n} việc`}</button>`;
  const dich = (R, c) => { const k = BN.D.chang[R.ma || '*'], o = k?.[c.q], sua = k && c.q !== 'sau', ds = BN.D.okr[c.q] || [];
    return html`<div class="rk-dich">${o ? html`<b>${o.ten}</b>${o.dich ? html`<p title="${o.dich}">${o.dich}</p>` : ''}` : c.q === 'sau' ? html`<p>Chưa cần làm trong 12 tháng tới.</p>` : ''}<span class="rk-dich-nut">${o?.de ? html`<em>Đề xuất, chưa chốt</em>` : ''}${sua ? html`<button type="button" class="bn-sua" data-dich="${c.q}">${icon(o ? 'sua' : 'them')}${o ? 'Sửa đích' : 'Đặt đích'}</button>` : ''}${ds.length ? html`<a class="bn-okr" href="#muc-tieu?quy=${c.q}" title="${ds.map(m => m.ten).join('\n')}">${icon('diem')}${ds.length} mục tiêu</a>` : ''}</span></div>`; };
  const so = c => html`${c.ds.length} việc${c.gap ? html`<i class="rk-gap">${c.gap} gấp</i>` : ''}`;

  /* ---- Hành trình ---- */
  const X = (i, n) => 70 + (1060 / n) * i, Y = (p, day) => 158 - (p - day) / Math.max(1, 100 - day) * 124; /* đáy là phần đã có, đỉnh là 100% */
  const duong = R => {
    const n = R.chang.length, D = [[X(0, n), Y(R.bat, R.bat)], ...R.chang.map((c, i) => [X(i + 1, n), Y(c.toi, R.bat)])];
    const cong = ds => ds.slice(1).reduce((t, [x, y], i) => { const [a, b] = ds[i], g = (x - a) * .5; return t + `C${(a + g).toFixed(1)} ${b.toFixed(1)} ${(x - g).toFixed(1)} ${y.toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)}`; }, `M${ds[0][0].toFixed(1)} ${ds[0][1].toFixed(1)}`);
    const d = cong(D), i = Math.max(0, R.chang.findIndex(c => c.q === R.dang)), c = R.chang[i], truoc = i ? R.chang[i - 1].toi : R.bat;
    const nhom = R.hang.map(h => ({ h, k: c.ds.filter(h.thuoc) })).filter(x => x.k.length);
    return html`<div class="rk-hanh"><svg viewBox="0 0 1200 236" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="rk-nen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fb4e6" stop-opacity=".34"/><stop offset="1" stop-color="#8fb4e6" stop-opacity="0"/></linearGradient><linearGradient id="rk-net" x1="0" x2="1"><stop offset="0" stop-color="#c99d3e"/><stop offset=".3" stop-color="#4d7fc4"/><stop offset="1" stop-color="#1b3a6b"/></linearGradient></defs>
        <path d="M0 236V${D[0][1]}L${d.slice(1)}H1200V236Z" fill="url(#rk-nen)"/><path class="rk-net" d="${d}" pathLength="1"/></svg>
      <div class="rk-moc nay" style="left:${(D[0][0] / 12).toFixed(2)}%;top:${(D[0][1] / 2.36).toFixed(2)}%"><i></i><b>${R.bat}%</b><small>Hôm nay</small></div>
      ${R.chang.map((k, j) => html`<button type="button" class="rk-moc" data-tram="${k.q}" aria-pressed="${String(k === c)}" style="left:${(D[j + 1][0] / 12).toFixed(2)}%;top:${(D[j + 1][1] / 2.36).toFixed(2)}%"><i></i><b>${k.toi}%</b><small>${tenQuy(R, k)}</small></button>`)}</div>
      <div class="rk-chang"><aside><small>Chặng ${i + 1} trên ${n}</small><h2>${tronQuy(c)}</h2><p class="rk-len"><b>${truoc}%</b>${icon('phai')}<b>${c.toi}%</b></p><p class="rk-so">${so(c)}</p>${dich(R, c)}</aside>
        <div class="rk-viec">${nhom.length ? nhom.map(({ h, k }) => { const o = h.k + '|' + c.q, tat = R.mo.has(o); return html`<section><h3>${h.b ? BN.logo(h.b) : html`<i class="bn-mv" style="background:${h.mau}"></i>`}${h.ten}<small>${k.length}</small></h3>${(tat ? k : k.slice(0, 5)).map(gon)}${k.length > 5 ? them(o, k.length - 5, tat) : ''}</section>`; }) : trong('Chặng này chưa có việc', 'Mở một mục rồi chọn quý để đưa vào đây.')}</div></div>`;
  };

  /* ---- Cột quý ---- */
  const cot = R => html`<div class="rk-cot">${R.chang.map((c, i) => { const o = '*|' + c.q, tat = R.mo.has(o); return html`<section class="rk-c ${i === 0 ? 'nay' : ''} ${c.q === 'sau' ? 'sau' : ''}" data-o="${c.q}"><header><h2>${tenQuy(R, c)}</h2><span class="rk-so">${so(c)}</span><i class="rk-thanh" title="Xong chặng này thì đạt ${c.toi}%"><u style="width:${c.toi}%"></u></i><small>Xong thì đạt ${c.toi}%</small></header>${dich(R, c)}
      <div class="rk-ds">${c.ds.length ? (tat ? c.ds : c.ds.slice(0, 6)).map(m => the(R, m)) : html`<p class="rk-khong">Chưa có việc</p>`}${c.ds.length > 6 ? them(o, c.ds.length - 6, tat) : ''}</div></section>`; })}</div>`;

  /* ---- Dải dự án ---- */
  const dai = R => html`<div class="rk-dai" style="--cot:${R.chang.length}"><div class="rk-dd"></div>${R.chang.map((c, i) => html`<div class="rk-dd ${i === 0 ? 'nay' : ''}"><b>${tenQuy(R, c)}</b><span class="rk-so">${so(c)}</span></div>`)}
      ${R.hang.map(h => { const p = Math.round(h.co / Math.max(1, h.n) * 100), ten = html`${h.b ? BN.logo(h.b) : html`<i class="bn-mv" style="background:${h.mau}"></i>`}<b>${h.ten}</b>`; return html`<div class="rk-ten">${h.b ? html`<button type="button" data-da="${h.k}">${ten}</button>` : html`<span>${ten}</span>`}<i class="rk-thanh"><u style="width:${p}%"></u></i><small>${h.co}/${h.n} đã có</small></div>${R.chang.map(c => { const k = c.ds.filter(h.thuoc), o = h.k + '|' + c.q, tat = R.mo.has(o); return html`<div class="rk-o" data-o="${c.q}" data-h="${h.k}">${(tat ? k : k.slice(0, 3)).map(gon)}${k.length > 3 ? them(o, k.length - 3, tat) : ''}</div>`; })}`; })}</div>`;

  return { nho, nut, dich, tenQuy, tronQuy, so, ve: { duong, cot, dai } };
})();
