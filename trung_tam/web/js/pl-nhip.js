'use strict';
/* Màn tự đổi theo máy chủ mà không vẽ lại: hỏi dấu vài giây một lần, dấu khác mới lấy số mới, rồi chỉ thay đúng dòng đã đổi. Dùng ở thẻ Đầu vào (pl-dau-vao.js) và Duyệt việc (yc-duyet.js) */
const PL_NHIP = 3000, PL_THUA = 30000;
/* Đọc thẳng, không qua api._goi: đứt mạng thì trả lỗi ngay để màn ghi rõ số cũ từ lúc nào, không treo chờ nối lại */
const plDoc = async (url, the) => {
  const r = await fetch(url, { signal: AbortSignal.timeout(10000), cache: 'no-store', headers: the ? { 'If-None-Match': the } : {} });
  if (r.status === 304) return { cu: true };
  if (!r.ok) throw Object.assign(new Error('Chưa đọc được'), { ma: r.status });
  return { d: await r.json(), the: r.headers.get('ETag') };
};
/* nhip: đường trả {dau}. lay(): lấy số mới, vẽ, trả dấu mới (không có thì dùng dấu vừa hỏi). bao(tốt, giờ): báo dòng Cập nhật. Trả {ngay(lấy cả số), dau(d)}.
   Thẻ trình duyệt ẩn thì ngừng hẳn, mở lại hỏi ngay. Rời màn thì tự gỡ. Mất mạng thì thưa dần tới 30 giây */
const plHoi = (el, nhip, { dau, lay, bao }) => {
  let hen = 0, song = false, cho = 0, ban = false, lai = false, ep = false, hong = 0, the = '', luc = new Date();
  const go = () => { clearTimeout(hen); document.removeEventListener('visibilitychange', hoi); for (const s of ['online', 'noi-lai']) removeEventListener(s, hoi); };
  const hoi = async () => {
    clearTimeout(hen);
    if (el.isConnected) song = true; else if (song || ++cho > 1) return go();  /* lúc vẽ lần đầu, màn chưa gắn vào trang */
    if (document.hidden && !ep) return;
    if (ban) { lai = true; return; }
    ban = true;
    try {
      const r = ep ? {} : await plDoc(nhip, the);
      if (r.the) the = r.the;
      if (ep || r.d && r.d.dau !== dau) { ep = false; dau = await lay() ?? r.d?.dau; }
      hong = 0; luc = new Date(); bao(true, luc);
    } catch (e) {
      if (e.ma === 401 || e.ma === 403) { go(); return api._goi(nhip).catch(() => {}); }  /* hết phiên hoặc hết quyền: để khung chung báo */
      hong++; the = ''; bao(false, luc);
    } finally { ban = false; }
    if (lai) { lai = false; return hoi(); }
    hen = setTimeout(hoi, Math.min(PL_THUA, PL_NHIP * 1.7 ** hong));
  };
  document.addEventListener('visibilitychange', hoi); for (const s of ['online', 'noi-lai']) addEventListener(s, hoi);
  hen = setTimeout(hoi, PL_NHIP); bao(true, luc);
  return { ngay: () => { ep = true; return hoi(); } };
};

/* Vẽ lại một vùng mà con trỏ bàn phím vẫn ở nút cũ, dải đang kéo ngang vẫn ở chỗ cũ */
const _plVe = (o, s) => {
  const nut = () => [...$$('button, a, input, select', o)], n = o.contains(document.activeElement) ? nut().indexOf(document.activeElement) : -1, keo = o.firstElementChild?.scrollLeft;
  ve(o, new An(s)); if (keo) o.firstElementChild.scrollLeft = keo; if (n >= 0) nut()[n]?.focus({ preventScroll: true });
};
/* Thay một vùng khi chữ của nó khác lần trước. Trả true nếu có thay */
const plVa = (o, t) => { const s = _v(t); if (o._cu === s) return false; o._cu = s; _plVe(o, s); return true; };
/* Thanh phân trang của bảng b: chỉ thay ruột, nút phóng to cạnh nó giữ nguyên */
const plVaTrang = (b, pt) => { if (b._pt !== undefined && b._pt !== pt) ve($('.phan-trang', b), new An(new DOMParser().parseFromString(pt, 'text/html').body.firstElementChild.innerHTML)); b._pt = pt; };
/* Dòng Cập nhật: giờ thật của lần hỏi máy chủ gần nhất có trả lời */
const plLuc = (o, tot, luc) => { const g = luc.toTimeString(); o.textContent = tot ? `Cập nhật ${g.slice(0, 8)}` : `Mất kết nối, số lúc ${g.slice(0, 5)}`; o.classList.toggle('mat', !tot); };
const _plTr = (ma, s) => { const tr = document.createElement('tr'); tr.dataset.ma = ma; tr._cu = s; tr.innerHTML = s; return tr; };
const _plSang = tr => { tr.classList.remove('pld-sang'); void tr.offsetWidth; tr.classList.add('pld-sang'); tr.addEventListener('animationend', () => tr.classList.remove('pld-sang'), { once: true }); };
/* ds: [[mã, nội dung các ô]]. Dòng nào còn thì giữ nguyên phần tử cũ, nên ô đang đánh dấu, con trỏ, chỗ cuộn không mất. sang: dòng mới, dòng đổi sáng lên một nhịp */
const plVaDong = (tb, ds, sang) => {
  const cu = new Map([...tb.children].map(tr => [tr.dataset.ma, tr])), con = new Set(ds.map(([m]) => m)), dung = document.activeElement?.closest('tr'), viTri = dung && dung.parentNode === tb && !con.has(dung.dataset.ma) ? [...tb.children].indexOf(dung) : -1;
  /* Đang cuộn giữa bảng: giữ yên dòng đầu tiên còn thấy, dù phía trên thêm hay bớt dòng */
  const neo = tb.getBoundingClientRect().top < 0 && [...tb.children].find(tr => con.has(tr.dataset.ma) && tr.getBoundingClientRect().bottom > 0), y = neo && neo.getBoundingClientRect().top;
  for (const [m, tr] of cu) if (!con.has(m)) tr.remove();
  ds.forEach(([m, t], i) => {
    const s = _v(t); let tr = cu.get(m);
    if (!tr) { tr = _plTr(m, s); if (sang) _plSang(tr); }
    else if (tr._cu !== s) { tr._cu = s; _plVe(tr, s); if (sang) _plSang(tr); }
    if (tb.children[i] !== tr) tb.insertBefore(tr, tb.children[i] || null);
  });
  if (neo) { const lech = neo.getBoundingClientRect().top - y; if (Math.abs(lech) > 1) scrollBy({ top: lech, behavior: 'instant' }); }
  if (viTri >= 0) $('button, input, .pld-nut a', tb.children[Math.min(viTri, tb.children.length - 1)] || tb)?.focus({ preventScroll: true });  /* vừa bấm Duyệt bằng bàn phím: đứng tiếp ở dòng kế */
};

/* "đã 2 giờ" theo giờ máy chủ: <span data-tu="..." data-lau="24">. moc: {sv: giờ máy chủ lúc lấy số, may: Date.now() lúc đó} */
const plLau = phut => phut < 1 ? 'vừa tới' : phut < 60 ? `đã ${phut} phút` : phut < 1440 ? `đã ${Math.floor(phut / 60)} giờ` : `đã ${Math.floor(phut / 1440)} ngày`;
const plGio = (el, moc) => {
  const nay = moc.sv + Date.now() - moc.may;
  for (const o of $$('[data-tu]', el)) {
    const phut = Math.max(0, Math.floor((nay - Date.parse(o.dataset.tu)) / 60000)), lau = +o.dataset.lau && phut >= o.dataset.lau * 60, chu = plLau(phut) + (lau ? ', quá lâu' : '');
    if (o.textContent !== chu) { o.textContent = chu; o.classList.toggle('lau', !!lau); }
  }
};
