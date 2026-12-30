'use strict';
/* Gợi ý địa chỉ giao trong lúc gõ: phường, xã, tỉnh theo tên mới (từ 1/7/2025) và tên cũ, kèm dòng tách số nhà đường với phường xã tỉnh.
   Ô vẫn là một dòng chữ như trước nên POS Cake và máy chủ không phải đổi gì; chỉ khi bấm chọn mới thay phần cuối của ô.
   Dữ liệu ở dia-chi-du-lieu.js, chỉ tải khi có người chạm vào ô địa chỉ, không gửi chữ đang gõ đi đâu.
   moi: [tỉnh, 'PTên|XTên']  cu: [tỉnh cũ, số thứ tự tỉnh mới, 'QTên:PTên=vị trí ở tỉnh mới,...|...;...'], chữ đầu của tên là loại. */
(() => {
  const TOI_DA = 4, IT_NHAT = 3, TOI_DA_CHU = 400;
  const LOAI = { P: 'Phường ', X: 'Xã ', T: 'Thị trấn ', D: 'Đặc khu ' }, HUYEN = { Q: 'Quận ', H: 'Huyện ', F: 'TP. ', S: 'Thị xã ' };
  const TAT = { hn: 'ha noi', hanoi: 'ha noi', hcm: 'ho chi minh', tphcm: 'ho chi minh', hcmc: 'ho chi minh', sg: 'ho chi minh', saigon: 'ho chi minh', hp: 'hai phong', dn: 'da nang' };
  const khongDau = s => s.normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase();
  const gonTen = s => khongDau(s).replace(/[^a-z0-9]+/g, ' ').trim();
  const tinhHien = t => t === 'Hồ Chí Minh' ? 'TP. Hồ Chí Minh' : t;
  let KHO = null;

  function dung() {
    const { moi, cu } = window.DIA_CHI, ds = [];
    const noi = moi.map(([tinh, chu]) => chu.split('|').map(w => {
      const x = { ten: LOAI[w[0]] + w.slice(1), tinh, moi: true, w: gonTen(w.slice(1)), h: '', t: gonTen(tinh) };
      x.chu = `${x.ten}, ${tinhHien(tinh)}`; ds.push(x); return x;
    }));
    for (const [tinh, i, chu] of cu) for (const kh of chu.split(';')) {
      const [h, px] = kh.split(':'), huyen = HUYEN[h[0]] + h.slice(1), gh = gonTen(h.slice(1));
      for (const p of px.split('|')) {
        const [w, s] = p.split('='), ten = LOAI[w[0]] + w.slice(1);
        ds.push({ ten, tinh, moi: false, w: gonTen(w.slice(1)), h: gh, t: gonTen(tinh), chu: `${ten}, ${huyen}, ${tinhHien(tinh)}`, nay: (s || '').split(',').filter(Boolean).map(n => noi[i][+n]) });
      }
    }
    for (const x of ds) x.khoa = x.h ? [`${x.w} ${x.h} ${x.t}`, `${x.w} ${x.t}`] : [`${x.w} ${x.t}`];
    return ds;
  }

  /* Cắt câu thành từng chữ kèm chỗ đứng, bỏ chữ chỉ loại (phường, quận, TP...). Gõ không dấu thì "xa", "quan" có thể là tên nên thử cả hai cách */
  const BO = new Set(['phường', 'xã', 'quận', 'huyện', 'tỉnh', 'phuong', 'huyen', 'p', 'q', 'tp', 'tx', 'tt']), BO_THEM = new Set([...BO, 'h', 'x', 'xa', 'quan', 'tinh']);
  const DOI = new Set(['thành phố', 'thanh pho', 'thị xã', 'thi xa', 'thị trấn', 'thi tran', 'đặc khu', 'dac khu']);
  function catChu(s, bo) {
    const tho = [...s.toLowerCase().matchAll(/[\p{L}\p{M}\p{N}]+/gu)].flatMap(m => {
      const so = m[0].match(/^([pq])(\d+)$/); /* P5, Q10 */
      return so ? [{ c: so[1], i: m.index }, { c: so[2], i: m.index + 1 }] : [{ c: m[0], i: m.index }];
    });
    const ra = [];
    for (let n = 0, loai = -1; n < tho.length; n++) {
      const { c, i } = tho[n], doi = DOI.has(`${c} ${tho[n + 1]?.c}`);
      if (doi || bo.has(c)) { if (loai < 0) loai = i; if (doi) n++; continue; }
      const sauPhay = !n || /[,;\n]/.test(s.slice(tho[n - 1].i, i)), co = loai >= 0;
      for (const k of (TAT[khongDau(c)] || khongDau(c)).split(' ')) ra.push({ k, i: co ? loai : i, co, moc: co || sauPhay });
      loai = -1;
    }
    return ra;
  }

  /* Đoạn cuối dài nhất của câu khớp với tên một phường, xã. Một chữ thì phải đứng sau dấu phẩy hay chữ phường, xã, kẻo mỗi chữ của tên đường đều bật gợi ý.
     Phường tên số phải có chữ phường đứng trước, kẻo số nhà thành phường */
  function timDuoi(s, hop) {
    for (const bo of [BO, BO_THEM]) {
      const cs = catChu(s, bo);
      for (let n = Math.min(cs.length, 14); n; n--) {
        const dau = cs[cs.length - n], q = cs.slice(-n).map(x => x.k).join(' '), laSo = /^\d/.test(dau.k);
        if ((q.length < IT_NHAT && !(laSo && dau.co)) || (n === 1 && !dau.moc) || (laSo && !dau.co)) continue;
        const ds = KHO.filter(x => hop(x, q));
        if (ds.length) return { ds, tu: s.slice(0, dau.i).search(/(?<![\p{L}\p{N}])xa\s+$|$/iu), q }; /* gõ không dấu "xa quan son": chữ xa thuộc về tên xã */
      }
    }
    return null;
  }

  App.timDiaChi = chu => {
    KHO ||= dung();
    const s = chu.normalize('NFC'), r = timDuoi(s, (x, q) => x.khoa.some(k => k.startsWith(q)));
    if (!r) return { tu: s.length, ds: [] };
    const xep = [...r.ds].sort((a, b) => !(a.w === r.q || r.q.startsWith(`${a.w} `)) - !(b.w === r.q || r.q.startsWith(`${b.w} `))); /* đúng cả tên đứng trước */
    const moi = xep.filter(x => x.moi).slice(0, TOI_DA), cu = xep.filter(x => !x.moi).slice(0, TOI_DA);
    return { tu: r.tu, ds: [...new Set([...moi, ...cu, ...(cu[0]?.nay || []).slice(0, TOI_DA)])] }; /* gõ tên cũ thì chọn được luôn tên mới của nó */
  };

  /* Câu đã đủ phường, xã và tỉnh thì tách làm hai phần, chưa đủ thì null */
  App.tachDiaChi = chu => {
    KHO ||= dung();
    const s = chu.normalize('NFC').trim(), r = timDuoi(s, (x, q) => x.khoa.includes(q));
    return r && { nha: s.slice(0, r.tu).replace(/[\s,;-]+$/, ''), noi: s.slice(r.tu) };
  };

  const nayLa = x => x.nay.length ? `, nay là ${x.nay.map(y => y.ten).join(' hoặc ')}, ${tinhHien(x.nay[0].tinh)}` : '';
  let so = 0;
  App.goiDiaChi = o => {
    if (o._dc) return o._dc();
    const cha = o.closest('label') || o.parentElement, id = `dc-${++so}`, hop = document.createElement('div');
    hop.className = 'dc-hop'; hop.hidden = true; cha.after(hop); hop.parentElement.classList.add('dc-cha');
    o.setAttribute('aria-autocomplete', 'list'); o.setAttribute('aria-controls', id);
    let ds = [], tu = 0, chon = -1, vuaChon = '';
    const boDanh = () => { chon = -1; o.removeAttribute('aria-activedescendant'); };
    const dong = () => { hop.hidden = true; boDanh(); };
    const danh = n => {
      chon = n;
      $$('[role=option]', hop).forEach((b, i) => b.setAttribute('aria-selected', i === n));
      o.setAttribute('aria-activedescendant', `${id}-${n}`); $(`#${id}-${n}`, hop).scrollIntoView({ block: 'nearest' });
    };
    const veLai = o._dc = () => {
      const s = o.value.normalize('NFC'), t = App.tachDiaChi(s), r = s === vuaChon ? { ds: [], tu: 0 } : App.timDiaChi(s);
      ds = r.ds; tu = r.tu; boDanh();
      if (document.activeElement !== o || (!ds.length && !t)) return dong();
      ve(hop, html`${t ? html`<dl class="dc-tach"><dt>Số nhà, đường</dt><dd>${t.nha || html`<span class="dc-thieu">Chưa có</span>`}</dd><dt>Phường xã, tỉnh</dt><dd>${t.noi}</dd></dl>` : ''}
        <div role="listbox" id="${id}" aria-label="Gợi ý địa chỉ">${ds.map((x, i) => html`<button type="button" role="option" tabindex="-1" aria-selected="false" id="${id}-${i}" data-dc="${i}"><span>${x.chu}</span><small>${x.moi ? 'Địa chỉ mới' : `Địa chỉ cũ${nayLa(x)}`}</small></button>`)}</div>`);
      hop.style.top = `${cha.offsetTop + cha.offsetHeight + 4}px`; hop.style.left = `${cha.offsetLeft}px`; hop.style.width = `${cha.offsetWidth}px`;
      hop.hidden = false;
      let k = hop.parentElement; while (k && !/auto|scroll/.test(getComputedStyle(k).overflowY)) k = k.parentElement;
      if (k && hop.getBoundingClientRect().bottom > Math.min(k.getBoundingClientRect().bottom, visualViewport?.height || innerHeight)) cha.scrollIntoView({ block: 'start' }); /* hộp bị thanh dưới hay bàn phím che thì kéo ô lên */
    };
    const lay = i => {
      const nha = o.value.normalize('NFC').slice(0, tu).replace(/[\s,;]+$/, ''), moi = `${nha}${nha ? ', ' : ''}${ds[i].chu}`;
      if (moi.length > TOI_DA_CHU) return App.toast('Địa chỉ dài quá 400 chữ, bớt phần số nhà, đường', 'loi');
      vuaChon = o.value = moi;
      if (!nha) o.setSelectionRange(0, 0); /* chưa có số nhà thì đưa con trỏ về đầu để gõ tiếp */
      o.dispatchEvent(new Event('input', { bubbles: true }));
    };
    o.addEventListener('input', veLai);
    o.addEventListener('blur', dong);
    o.addEventListener('keydown', e => {
      if (hop.hidden || e.isComposing) return;
      const xuong = e.key === 'ArrowDown';
      if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); dong(); }
      else if (ds.length && (xuong || e.key === 'ArrowUp')) { e.preventDefault(); danh(chon < 0 ? (xuong ? 0 : ds.length - 1) : (chon + (xuong ? 1 : -1) + ds.length) % ds.length); }
      else if (e.key === 'Enter' && chon >= 0) { e.preventDefault(); e.stopPropagation(); lay(chon); }
    });
    hop.addEventListener('mousedown', e => e.preventDefault()); /* giữ con trỏ ở ô, không thì hộp đóng trước khi bấm trúng */
    on(hop, 'click', '[data-dc]', b => lay(+b.dataset.dc));
    veLai();
  };
})();
