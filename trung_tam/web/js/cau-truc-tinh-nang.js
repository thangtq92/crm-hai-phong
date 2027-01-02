'use strict';
/* Cấu trúc mã, cách xem So dự án: hàng là tính năng, cột là dự án, mỗi ô đang bật, đang tắt hay chưa có. Bấm một hàng để đọc lý do của từng dự án. Số từ ct_tinh_nang.py */
const CTN_TT = { bat: ['Bật', 'tot'], tat: ['Tắt', 'chu-y'], khong: ['Chưa có', ''] };
const CTN_LOC = [['', 'Tất cả'], ['tat', 'Có chỗ đang tắt'], ['lech', 'Cùng loại mà chưa đều']];
/* Hai dự án cùng loại mà một bên bật, một bên không */
const ctnLech = (r, da) => ['bl', 'dv'].some(l => new Set(da.flatMap((d, i) => d.loai === l ? [r.o[i][0] === 'bat'] : [])).size > 1);

const ctTinhNang = async (noi, _d, q, di) => {
  const d = await api.get(CTM + '/tinh-nang', { moi: 200 }), loai = ['bl', 'dv'].includes(q.loai) ? q.loai : '', loc = CTN_LOC.some(([k]) => k === q.loc) ? q.loc : '';
  const cot = d.du_an.map((a, i) => ({ ...a, i })).filter(a => !loai || a.loai === loai), tran = s => String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
  const hop = r => cot.some(a => r.o[a.i][0] !== 'khong') && (loc === 'tat' ? cot.some(a => r.o[a.i][0] === 'tat') : loc !== 'lech' || ctnLech({ o: cot.map(a => r.o[a.i]) }, cot));
  const chip = ([k]) => html`<span class="tt ${CTN_TT[k][1]} ctn-${k}">${CTN_TT[k][0]}</span>`, di2 = o => di({ xem: 'tinh-nang', loai, loc, ...o });
  ve(noi, html`<div class="ctn-da">${cot.map(a => html`<section class="khoi"><h2>${a.ten}</h2><p><b class="so">${fmt.so(a.bat)}</b> đang bật</p><small class="mo">${a.tat ? `${fmt.so(a.tat)} đang tắt, ` : ''}${fmt.so(a.khong)} chưa có${a.chay ? '' : '. Cả dự án đang dừng'}</small></section>`)}</div>
    <div class="ctn-loc"><div class="tab" role="group" aria-label="Loại dự án">${[['', 'Mọi dự án'], ['bl', 'Bán hàng'], ['dv', 'Dịch vụ']].map(([k, t]) => html`<button type="button" data-ctn-loai="${k}" aria-pressed="${String(k === loai)}">${t}</button>`)}</div>
      <div class="tab" role="group" aria-label="Lọc tính năng">${CTN_LOC.map(([k, t]) => html`<button type="button" data-ctn-loc="${k}" aria-pressed="${String(k === loc)}">${t}</button>`)}</div>
      <input type="search" data-ctn-tim placeholder="Tìm tính năng, không cần dấu" aria-label="Tìm tính năng" autocomplete="off"></div>
    <p class="mo" data-ctn-dem aria-live="polite"></p><div data-ctn-bang></div>
    <p class="mo">Lấy từ thiết lập đang dùng của từng dự án, không ai nhập tay. Bật là màn có trong dự án; ai mở được còn tùy vai trò. Khóa nối thật đã dán chưa thì xem ở màn Kết nối của dự án.</p>`);
  const o = $('[data-ctn-tim]', noi), bang = $('[data-ctn-bang]', noi);
  const veBang = () => {
    const tu = tran(o.value).split(/\s+/).filter(Boolean), ds = d.ds.filter(r => hop(r) && tu.every(t => tran(`${r.ten} ${r.mo} ${r.nhom}`).includes(t))), nhom = [...new Set(ds.map(r => r.nhom))];
    $('[data-ctn-dem]', noi).textContent = `${fmt.so(ds.length)} tính năng. Bấm vào một hàng để đọc lý do.${d.tong > d.ds.length ? ` Đang xem ${fmt.so(d.ds.length)} trong ${fmt.so(d.tong)}.` : ''}`;
    ve(bang, !ds.length ? trong('Không có tính năng nào khớp', 'Thử bỏ bớt bộ lọc hoặc gõ ngắn hơn.') : html`<div class="bang ctn-khung"><table class="ctn"><thead><tr><th scope="col">Tính năng</th>${cot.map(a => html`<th scope="col">${a.ten}</th>`)}</tr></thead>
      ${nhom.map(n => html`<tbody><tr class="ctn-nhom"><th colspan="${cot.length + 1}" scope="rowgroup">${n}</th></tr>${ds.filter(r => r.nhom === n).map(r => html`<tr data-ctn="${r.ma}"><th scope="row"><button type="button" aria-expanded="false"><b>${r.ten}</b><small>${r.mo}</small></button></th>${cot.map(a => html`<td data-nhan="${a.ten}">${chip(r.o[a.i])}<small>${r.o[a.i][1]}</small></td>`)}</tr>`)}</tbody>`)}</table></div>`);
  };
  veBang(); o.addEventListener('input', veBang);
  on(noi, 'click', '[data-ctn-loai]', b => di2({ loai: b.dataset.ctnLoai })); on(noi, 'click', '[data-ctn-loc]', b => di2({ loc: b.dataset.ctnLoc }));
  on(noi, 'click', 'tr[data-ctn]', r => { const mo = r.classList.toggle('mo-ra'); $('button', r).setAttribute('aria-expanded', String(mo)); });
};
