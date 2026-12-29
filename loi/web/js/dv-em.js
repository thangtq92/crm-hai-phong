'use strict';
/* Vẽ lại êm: veEm(khối, html`...`) thay cho ve(khối, html`...`) ở các màn của dự án Dịch vụ.
   So bản mới với bản đang hiện rồi chỉ thêm, bớt, sửa đúng chỗ khác nhau. Dòng không đổi thì đứng yên, nên không chớp, không mất chỗ cuộn, ô đang mở, nút đang đứng.
   Dòng, thẻ được nhận ra bằng data-khoa, data-dv-mo, data-mo, data-id, data-nguoi, data-gap, data-loc, data-cot, id. Không có khóa thì khớp theo thứ tự cùng loại thẻ.
   Thứ do tệp khác gắn thêm (nút phóng to, nút xem mẫu, thanh cuộn trên, hình trong ô lọc) được giữ nguyên.
   Chỉ dùng cho khối nghe sự kiện bằng on(khối, ...). Phần tử con tự gắn addEventListener riêng thì vẫn dùng ve. */
const veEm = (() => {
  const THEM = '[data-phong], [data-xem-mau], .cuon-tren', LOP = ['dang-phong', 'lon-the', 'co-hinh', 'co-hinh-nut', 'co-cuon', 'hien-dan', 'vua-doi', 'dv-vao'], KHOA = ['khoa', 'dvMo', 'mo', 'id', 'nguoi', 'gap', 'loc', 'cot', 'locTt'];
  const phanTu = n => n.nodeType === 1, laThem = n => phanTu(n) && n.matches(THEM);
  const khoa = n => { if (!phanTu(n)) return ''; if (n.id) return n.tagName + '#' + n.id; for (const k of KHOA) if (k in n.dataset) return `${n.tagName}|${k}|${n.dataset[k]}`; return n.name ? `${n.tagName}@${n.name}|${n.type === 'radio' ? n.value : ''}` : ''; };
  const lop = (cu, moi) => {
    const giu = LOP.filter(l => cu.classList.contains(l)), can = [...moi.classList].filter(l => !(l === 'the' && giu.includes('lon-the'))), chu = [...can, ...giu.filter(l => !can.includes(l))].join(' ');
    if (cu.className !== chu && typeof cu.className === 'string') cu.className = chu;
  };
  const thuocTinh = (cu, moi) => {
    if (!(cu instanceof HTMLElement)) { for (const a of moi.attributes) if (cu.getAttribute(a.name) !== a.value) cu.setAttribute(a.name, a.value); return; }
    lop(cu, moi);
    if (cu.tagName !== 'SELECT') {
      for (const a of moi.attributes) if (a.name !== 'class' && cu.getAttribute(a.name) !== a.value) cu.setAttribute(a.name, a.value);
      for (const a of [...cu.attributes]) if (!moi.hasAttribute(a.name) && !['class', 'style', 'popover'].includes(a.name)) cu.removeAttribute(a.name);
      if (cu.hasAttribute('style') && !moi.hasAttribute('style')) cu.removeAttribute('style');
    }
    if (cu.tagName === 'INPUT' && cu !== document.activeElement) { if (/^(checkbox|radio)$/.test(cu.type)) cu.checked = moi.hasAttribute('checked'); else if (cu.type !== 'file' && cu.value !== (moi.getAttribute('value') || '')) cu.value = moi.getAttribute('value') || ''; }
  };
  const boChon = s => s.innerHTML.replace(/ selected(="")?/g, '');
  const mot = (cu, moi) => {
    if (cu.nodeType !== 1) { if (cu.data !== moi.data) cu.data = moi.data; return; }
    thuocTinh(cu, moi);
    if (cu.tagName === 'TEXTAREA') { if (cu !== document.activeElement) cu.value = moi.value; return; }
    if (cu.tagName === 'SELECT') { const v = moi.value; if (boChon(cu) !== boChon(moi)) cu.innerHTML = moi.innerHTML; if (cu.value !== v) cu.value = v; return; }
    con(cu, moi);
  };
  let hienNhe = false;
  const con = (cha, moi) => {
    const cu = [...cha.childNodes].filter(n => !laThem(n)), theo = new Map(), dung = new Set();
    for (const n of cu) { const k = khoa(n); if (k && !theo.has(k)) theo.set(k, n); }
    let i = 0; const ke = () => { while (i < cu.length && dung.has(cu[i])) i++; return cu[i]; };
    const canKhoa = new Set([...moi.childNodes].map(khoa).filter(Boolean));
    let truoc = null; /* phần tử vừa đặt xong */
    for (const n of [...moi.childNodes]) {
      const k = khoa(n); let c = k ? theo.get(k) : null;
      if (c && dung.has(c)) c = null;
      if (!k) { ke(); for (let j = i; j < cu.length; j++) { const x = cu[j]; if (dung.has(x) || x.nodeType !== n.nodeType || x.nodeName !== n.nodeName || khoa(x)) continue; c = x; break; } }
      const dich = truoc ? truoc.nextSibling : cha.firstChild; let cho = dich; while (cho && laThem(cho)) cho = cho.nextSibling;
      const cuoi = () => { let x = truoc ? truoc.nextSibling : cha.firstChild; while (x && laThem(x) && (!truoc || x.matches('.cuon-tren'))) x = x.nextSibling; return x; }; /* chỗ chèn: nút gắn thêm ở cuối vẫn nằm cuối */
      if (c) { dung.add(c); mot(c, n); if (c !== cho) { /* thứ đứng chắn phía trước sắp bị bỏ thì bỏ luôn, khỏi phải dời */
        while (cho && cho !== c && !dung.has(cho) && !(khoa(cho) && canKhoa.has(khoa(cho))) && khoa(cho)) { const bo = cho; cho = cho.nextSibling; while (cho && laThem(cho)) cho = cho.nextSibling; dung.add(bo); bo.remove(); }
        if (c !== cho) cha.insertBefore(c, cuoi()); } }
      else { c = document.importNode(n, true); cha.insertBefore(c, cuoi()); if (hienNhe && c.nodeName === 'TR') c.classList.add('dv-vao'); }
      truoc = c;
    }
    for (const n of cu) if (!dung.has(n)) n.remove();
  };
  /* vao: dòng mới hiện dần rất nhanh, dùng khi mở một nhóm */
  return (el, t, { vao = false } = {}) => {
    const m = document.createElement('template'); m.innerHTML = _v(t);
    if (!el.firstElementChild) return ve(el, t);
    tieuDiem.nho(el); hienNhe = vao; con(el, m.content); hienNhe = false; tieuDiem.tra();
    if (vao) setTimeout(() => $$('.dv-vao', el).forEach(r => r.classList.remove('dv-vao')), 400);
    return el;
  };
})();
