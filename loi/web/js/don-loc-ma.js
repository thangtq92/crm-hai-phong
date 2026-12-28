'use strict';
/* Ô chọn nhiều mã sản phẩm trong Thêm lọc của màn Đơn hàng: ô tìm, mỗi mã một ô tích, bấm lại là bỏ. Chỉ hiện mã, tên đầy đủ nằm ở chú thích khi rê chuột.
   App.locMa(lay, doi): lay() trả chuỗi mã đang chọn cách nhau dấu phẩy, doi(chuỗi) lọc lại. Trả { ve(ds), giu(khung), gan(el) } */
App.locMa = (lay, doi) => {
  const khongDau = s => String(s || '').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase();
  let mo = false, chu = '', cuon = 0, dangO = null;
  const chon = () => lay().split(',').filter(Boolean), ten = x => x.gon || x.ten;
  const locTheoChu = khoi => {
    const tu = khongDau(chu).split(/\s+/).filter(Boolean); let n = 0;
    $$('[data-tim]', khoi).forEach(d => { const co = tu.every(t => d.dataset.tim.includes(t)); d.hidden = !co; n += co; });
    $('.dlm-khong', khoi).hidden = !!n;
  };
  return {
    chon, ten,
    ve(ds) {
      const co = new Set(chon());
      if (ds.length < 2 && !co.size) return '';
      return html`<details class="dlm ${co.size ? 'dang-loc' : ''}" ${mo ? html`open` : ''}><summary><span>${co.size ? (co.size === 1 ? ten(ds.find(x => co.has(x.ma)) || { ten: [...co][0] }) : `Đang chọn ${co.size} mã`) : 'Tất cả mã SP'}</span>${icon('xuong')}</summary>
        <div class="dlm-tim"><input type="search" data-tim-ma-loc value="${chu}" placeholder="Tìm mã" aria-label="Tìm mã sản phẩm" autocomplete="off" enterkeyhint="search">${co.size ? html`<button type="button" class="nut be phu" data-bo-ma-het>Bỏ chọn</button>` : ''}</div>
        <div class="dlm-ds" role="group" aria-label="Mã sản phẩm">${ds.map(x => html`<label data-tim="${khongDau(`${x.ma} ${x.ten}`)}" title="${x.ten}"><input type="checkbox" data-ma-loc value="${x.ma}" ${co.has(x.ma) ? 'checked' : ''}><b>${ten(x)}</b><span class="so">${fmt.so(x.so)}</span></label>`)}<p class="mo dlm-khong" hidden>Không có mã nào khớp</p></div></details>`;
    },
    /* Lọc xong thì cả tấm vẽ lại: nhớ chỗ đang cuộn và ô đang bấm trước khi vẽ, trả lại sau khi vẽ */
    truoc(khung) {
      const o1 = document.activeElement; cuon = $('.dlm-ds', khung)?.scrollTop || 0;
      dangO = !khung.contains(o1) ? null : o1.matches('[data-ma-loc]') ? { ma: o1.value } : o1.matches('[data-tim-ma-loc]') ? { tu: o1.selectionStart } : null;
    },
    sau(khung) {
      const khoi = $('.dlm', khung); if (!khoi) return;
      locTheoChu(khoi); $('.dlm-ds', khoi).scrollTop = cuon;
      if (dangO?.ma) $$('[data-ma-loc]', khoi).find(i => i.value === dangO.ma)?.focus({ preventScroll: true });
      else if (dangO) { const i = $('[data-tim-ma-loc]', khoi); i.focus({ preventScroll: true }); i.setSelectionRange(dangO.tu, dangO.tu); }
    },
    gan(el) {
      on(el, 'click', '.dlm > summary', s => { mo = !s.parentElement.open; });
      on(el, 'input', '[data-tim-ma-loc]', i => { chu = i.value; locTheoChu(i.closest('.dlm')); });
      on(el, 'change', '[data-ma-loc]', i => { const co = new Set(chon()); i.checked ? co.add(i.value) : co.delete(i.value); doi([...co].join(',')); });
      on(el, 'click', '[data-bo-ma-het]', () => doi(''));
    },
  };
};
