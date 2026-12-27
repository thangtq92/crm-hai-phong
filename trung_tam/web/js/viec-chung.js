'use strict';
/* Phần dùng chung của giao việc ở Trung tâm, ở chuông và ở Chat nội bộ của mọi dự án: ô gửi ảnh và link, xem ảnh, chọn nhiều người, hộp gửi kết quả, nút toàn màn hình.
   Chỉ tải khi cần, qua App.viecChung() ở loi/web/js/chuong.js. Dữ liệu: viec_nguoi.py */
(() => {
  const NANG = 1048576, url = (ma, nho) => `/tt/api/viec/anh?ma=${ma}${nho ? '&nho=1' : ''}`;
  const boDau = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase().trim();
  const tenMien = u => { try { const x = new URL(u); return x.hostname.replace(/^www\./, ''); } catch { return 'link'; } };

  const gui = async (duong, blob) => {
    let r, d; try { r = await fetch(duong, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream', 'X-CRM': '1' }, body: blob, signal: AbortSignal.timeout(60000) }); d = await r.json().catch(() => null); } catch { throw new Error(loiMang()); }
    if (!r.ok || !d) throw new Error(d?.loi || 'Chưa gửi được ảnh, thử lại'); return d;
  };
  /* Ảnh quá 1 MB thì tự thu nhỏ, chữ trong ảnh vẫn đọc rõ */
  const taiAnh = async (a, duong) => {
    let f = a.f; const b = await createImageBitmap(f).catch(() => { throw new Error('Không mở được ảnh này. Dùng ảnh JPG, PNG hoặc WebP'); }); a.r = b.width; a.c = b.height; b.close();
    if (f.size > NANG || !/(jpeg|png|webp)$/.test(f.type)) for (const canh of [2000, 1500, 1000]) { f = await thuNho(a.f, canh); if (f.size <= NANG) break; }
    const { ma } = await gui(duong, f); await gui(`${duong}?nho=${ma}`, await thuNho(a.f, 640)).catch(() => { }); a.ma = ma;
  };

  /* Ô thêm ảnh và link. o: { anh: số ảnh tối đa, link: số link tối đa (0: không nhận link), duong: nơi tải ảnh, doi() }. Trả { lay(): {anh, link}, co() } */
  const oTep = (khoi, { anh = 5, link = 20, duong = '/tt/api/viec/anh', doi } = {}) => {
    const A = [], L = [];
    ve(khoi, html`<div class="vc-tep"><div class="vc-anh" data-ds-anh hidden></div><ul class="vc-link" data-ds-link hidden></ul><div class="vc-them"><button type="button" class="nut be" data-chon-anh>${icon('anh')}Thêm ảnh <small class="so" data-so-anh></small></button>${link ? html`<span class="vc-o-link"><input type="url" inputmode="url" maxlength="1000" placeholder="Dán link file, thư mục" aria-label="Dán link" autocomplete="off"><button type="button" class="nut be" data-them-link>Thêm link</button></span>` : ''}</div><input type="file" accept="image/*" multiple hidden></div>`);
    const f = $('input[type=file]', khoi), i = $('.vc-o-link input', khoi);
    const v = that => {
      const a = $('[data-ds-anh]', khoi), l = $('[data-ds-link]', khoi); a.hidden = !A.length; l.hidden = !L.length; $('[data-so-anh]', khoi).textContent = `${A.length}/${anh}`; $('[data-chon-anh]', khoi).disabled = A.length >= anh;
      ve(a, A.map((x, k) => html`<span class="${x.hong ? 'hong' : x.ma ? '' : 'dang'}"><img src="${x.xem}" alt="Ảnh ${k + 1}"><button type="button" data-bo-anh="${k}" aria-label="Bỏ ảnh ${k + 1}">${icon('dong')}</button></span>`));
      ve(l, L.map((x, k) => html`<li>${icon('link')}<span>${x.url}</span><button type="button" class="nut-icon" data-bo-link="${k}" aria-label="Bỏ link này">${icon('dong')}</button></li>`));
      if (that) { khoi.dispatchEvent(new CustomEvent('doi-anh', { bubbles: true })); doi?.(); }
    };
    const them = ds => {
      ds = [...ds]; if (ds.some(x => x.type.startsWith('video/'))) App.toast('Video thì hãy dán link', 'loi'); ds = ds.filter(x => x.type.startsWith('image/'));
      if (A.length + ds.length > anh) { App.toast(`Tối đa ${anh} ảnh`, 'loi'); ds = ds.slice(0, anh - A.length); }
      for (const x of ds) { const a = { f: x, xem: URL.createObjectURL(x) }; A.push(a); a.cho = taiAnh(a, duong).then(() => v(), e => { a.hong = true; v(); App.toast(e.message, 'loi'); }); } if (ds.length) v(true);
    };
    const themLink = () => { const u = i?.value.trim(); if (!u) return; const ds = u.split(/\s+/), sai = ds.find(x => !/^https?:\/\/\S{3,}$/i.test(x)); if (sai) throw new Error('Link phải bắt đầu bằng https://'); if (L.length + ds.length > link) throw new Error(`Tối đa ${link} link`); ds.forEach(x => L.some(y => y.url === x) || L.push({ url: x })); i.value = ''; v(true); };
    const thuLink = () => { try { themLink(); } catch (e) { App.toast(e.message, 'loi'); } };
    on(khoi, 'click', '[data-chon-anh]', () => f.click()); f.addEventListener('change', () => { them(f.files); f.value = ''; });
    on(khoi, 'click', '[data-bo-anh]', b => { URL.revokeObjectURL(A.splice(b.dataset.boAnh, 1)[0].xem); v(true); }); on(khoi, 'click', '[data-bo-link]', b => { L.splice(b.dataset.boLink, 1); v(true); }); on(khoi, 'click', '[data-them-link]', thuLink);
    i?.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); thuLink(); } });
    const hop = khoi.closest('dialog') || khoi, dan = e => { const ds = [...(e.clipboardData || e.dataTransfer)?.files || []]; if (ds.length) { e.preventDefault(); them(ds); } };
    hop.addEventListener('paste', dan); hop.addEventListener('drop', dan); hop.addEventListener('dragover', e => { if (e.dataTransfer?.types.includes('Files')) e.preventDefault(); });
    v();
    return { co: () => !!(A.length || L.length || i?.value.trim()), async lay() { themLink(); await Promise.all(A.map(a => a.cho)); if (A.some(a => !a.ma)) throw new Error('Có ảnh chưa gửi được. Bỏ ảnh đó hoặc chọn lại'); return { anh: A.map(a => [a.ma, a.r, a.c]), link: L }; } };
  };

  /* Ảnh và link đã gửi. xoa(tệp): có được xóa tệp này không */
  const veTep = (ds, xoa) => {
    const a = ds.filter(t => t.kieu === 'anh'), l = ds.filter(t => t.kieu === 'link'), nut = (t, chu) => xoa?.(t) ? html`<button type="button" class="vc-xoa" data-xoa-tep="${t.id}" aria-label="${chu}">${icon('dong')}</button>` : '';
    return html`${a.length ? html`<div class="vc-anh">${a.map((t, i) => html`<span><button type="button" data-xem-anh="${t.id}" aria-label="Xem ảnh ${i + 1}"><img src="${url(t.nd, true)}" alt="" loading="lazy"></button>${nut(t, `Xóa ảnh ${i + 1}`)}</span>`)}</div>` : ''}${l.length ? html`<ul class="vc-link">${l.map(t => html`<li>${icon('link')}<a href="${t.nd}" target="_blank" rel="noopener noreferrer nofollow" title="${t.nd}"><b>${t.ten || tenMien(t.nd)}</b><small>${t.nd}</small></a>${nut(t, 'Xóa link')}</li>`)}</ul>` : ''}`;
  };

  /* Xem ảnh lớn. ds: [mã ảnh] */
  const xemAnh = (ds, i = 0) => {
    const d = document.createElement('dialog'); d.className = 'vc-xem'; d.setAttribute('aria-label', 'Xem ảnh');
    const v = () => ve(d, html`<header><b>Ảnh ${i + 1}/${ds.length}</b><a class="nut-icon" href="${url(ds[i])}&tai=1" download aria-label="Tải ảnh" title="Tải ảnh">${icon('tai')}</a><button type="button" class="nut-icon" data-dong aria-label="Đóng">${icon('dong')}</button></header><div><img src="${url(ds[i])}" alt="Ảnh ${i + 1}">${ds.length > 1 ? html`<button type="button" data-qua="-1" aria-label="Ảnh trước">${icon('trai')}</button><button type="button" data-qua="1" aria-label="Ảnh sau">${icon('phai')}</button>` : ''}</div>`);
    const qua = n => { i = (i + n + ds.length) % ds.length; v(); }; v(); document.body.append(d);
    on(d, 'click', '[data-dong]', () => d.close()); on(d, 'click', '[data-qua]', b => qua(+b.dataset.qua)); d.addEventListener('click', e => { if (e.target === d || e.target.matches('.vc-xem > div')) d.close(); });
    d.addEventListener('close', () => d.remove()); d.addEventListener('keydown', e => { if (ds.length > 1 && ['ArrowLeft', 'ArrowRight'].includes(e.key)) qua(e.key === 'ArrowLeft' ? -1 : 1); });
    let x = 0; d.addEventListener('touchstart', e => { x = e.touches[0].clientX; }, { passive: true }); d.addEventListener('touchend', e => { const k = e.changedTouches[0].clientX - x; if (ds.length > 1 && Math.abs(k) > 60) qua(k < 0 ? 1 : -1); });
    d.showModal();
  };

  /* Chọn nhiều: tên đã chọn hiện thành thẻ, bấm nút thì mở danh sách có ô tìm. ds: [{ k, ten, phu, hinh }]. o: { chon: Set, nut, tim, bo(): khóa hoặc các khóa không cho chọn, ca: tên nút chọn tất cả (trừ dòng có toi), mo: mở sẵn, doi() } */
  const chonNhieu = (khoi, ds, { chon: C, nut, tim = 'Tìm tên', bo, ca = '', mo = false, doi }) => {
    ve(khoi, html`<div class="vc-chon"><div class="vc-the" data-the></div><div class="vc-bang" data-bang ${mo ? '' : 'hidden'}><label class="vc-tim">${icon('tim')}<input type="search" placeholder="${tim}" aria-label="${tim}" autocomplete="off"></label><div class="vc-ds" data-ds>${ds.map(n => html`<label data-k="${n.k}" data-t="${boDau(n.ten + ' ' + (n.phu || ''))}">${n.hinh || ''}<span><b>${n.ten}</b>${n.phu ? html`<small>${n.phu}</small>` : ''}</span><input type="checkbox"></label>`)}<p class="mo" data-khong hidden>Không có ai khớp</p></div><button type="button" class="nut be vc-gon" data-gon-chon></button></div></div>`);
    const camChon = () => new Set([bo?.() ?? ''].flat().map(String)), tatCa = cam => ca ? ds.filter(n => !n.toi && !cam.has(String(n.k))).map(n => String(n.k)) : [];
    const loc = () => { const q = boDau($('[type=search]', khoi).value), cam = camChon(); let n = 0; $$('[data-k]', khoi).forEach(l => { l.hidden = cam.has(l.dataset.k) || !!q && !l.dataset.t.includes(q); n += !l.hidden; }); $('[data-khong]', khoi).hidden = !!n; };
    const v = that => {
      const cam = camChon(); cam.forEach(k => C.delete(k)); const het = tatCa(cam), du = het.length > 2 && het.every(k => C.has(k)), co = ds.filter(n => C.has(String(n.k)) && !(du && het.includes(String(n.k))));
      ve($('[data-the]', khoi), html`${du ? html`<span><span class="vc-nhom">${icon('khach')}</span><b>${ca}, ${het.length} người</b><button type="button" data-bo-ca aria-label="Bỏ ${ca}">${icon('dong')}</button></span>` : ''}${co.map(n => html`<span>${n.hinh || ''}<b>${n.ten}</b><button type="button" data-bo-ng="${n.k}" aria-label="Bỏ ${n.ten}">${icon('dong')}</button></span>`)}<button type="button" class="nut be" data-mo-chon aria-expanded="${String(!$('[data-bang]', khoi).hidden)}">${icon('them')}${nut}</button>${het.length > 1 && !du ? html`<button type="button" class="nut be" data-chon-ca>${icon('khach')}${ca}</button>` : ''}`);
      $$('[data-k]', khoi).forEach(l => { $('input', l).checked = C.has(l.dataset.k); }); ve($('[data-gon-chon]', khoi), html`${icon('xong')}${C.size ? `Xong, đã chọn ${C.size}` : 'Thu gọn'}`); loc(); if (that) { khoi.dispatchEvent(new CustomEvent('doi-anh', { bubbles: true })); doi?.(); }
    };
    on(khoi, 'click', '[data-mo-chon]', () => { const b = $('[data-bang]', khoi); b.hidden = !b.hidden; v(); if (!b.hidden && !camUng()) $('[type=search]', khoi).focus(); });
    on(khoi, 'click', '[data-gon-chon]', () => { $('[data-bang]', khoi).hidden = true; v(); $('[data-mo-chon]', khoi).focus(); });
    on(khoi, 'click', '[data-chon-ca]', () => { tatCa(camChon()).forEach(k => C.add(k)); v(true); }); on(khoi, 'click', '[data-bo-ca]', () => { tatCa(camChon()).forEach(k => C.delete(k)); v(true); });
    on(khoi, 'click', '[data-bo-ng]', b => { C.delete(b.dataset.boNg); v(true); });
    on(khoi, 'change', '[data-k] input', i => { const k = i.closest('[data-k]').dataset.k; i.checked ? C.add(k) : C.delete(k); v(true); });
    $('[type=search]', khoi).addEventListener('input', loc); khoi.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.type === 'search') { e.preventDefault(); $('[data-k]:not([hidden]) input', khoi)?.click(); } });
    v(); return { ve: v };
  };

  /* Nút chèn icon dưới một ô chữ */
  const ICON = '👍 ❤️ 😂 😊 😁 😍 🙏 👏 🎉 🔥 💯 💪 👌 🤝 😮 😢 😅 🤔 ❗ ❓ ⏰ 📌 📞 📦'.split(' ');
  const oIcon = t => {
    const h = document.createElement('div'); h.className = 'vc-icon'; ve(h, html`<button type="button" class="nut be" data-mo-icon aria-expanded="false">😊 Chèn icon</button><div hidden>${ICON.map(i => html`<button type="button" data-i="${i}" aria-label="${i}">${i}</button>`)}</div>`); t.after(h);
    h.addEventListener('pointerdown', e => { if (e.target.closest('button')) e.preventDefault(); }); /* giữ con trỏ và bàn phím ở ô chữ */
    on(h, 'click', '[data-mo-icon]', b => { const k = b.nextElementSibling; k.hidden = !k.hidden; b.setAttribute('aria-expanded', String(!k.hidden)); });
    on(h, 'click', '[data-i]', b => { t.setRangeText(b.dataset.i, t.selectionStart, t.selectionEnd, 'end'); t.dispatchEvent(new Event('input', { bubbles: true })); t.focus(); });
  };

  /* Báo xong phải kèm kết quả: ghi chú, ảnh hoặc link. o: { ten, xong_khi, tieuDe, nut, bao, link: nhận link, duong, gui({nd, anh, link}) }. Bỏ ngang thì gọi thoi() */
  const ketQua = o_ => {
    let tep, da = false;
    const d = App.modal({
      tieuDe: o_.tieuDe || 'Việc này đã xong?', nut: o_.nut || 'Đã xong', rong: 'vc-kq', than: html`<p class="vc-kq-ten"><b>${o_.ten}</b>${o_.xong_khi ? html`<small>Xong khi: ${o_.xong_khi}</small>` : ''}</p>
        ${o('Kết quả hoặc ghi chú', html`<textarea name="nd" maxlength="${o_.dai || 1000}" rows="3" placeholder="Ví dụ: đã gọi 40 khách, 6 khách đặt lại"></textarea>`)}<div data-tep></div><p class="mo nho-chu vc-nhac">Ghi một dòng kết quả, hoặc gửi ảnh${o_.link === false ? '' : ', link'}. ${o_.duyet ? 'Người giao xem rồi mới duyệt.' : 'Người giao nhận được ngay.'}</p>`,
      mo: h => { tep = oTep($('[data-tep]', h), { link: o_.link === false ? 0 : 20, duong: o_.duong }); if (!camUng()) $('textarea', h).focus(); },
      luu: async f => {
        const t = await tep.lay(); if (f.nd.length < 2 && !t.anh.length && !t.link.length) { $('textarea', d).focus(); throw new Error('Ghi kết quả hoặc gửi ảnh kết quả trước khi báo xong'); }
        await o_.gui({ nd: f.nd, ...t }); da = true; if (o_.bao) App.toast(o_.bao);
      },
    });
    d.addEventListener('close', () => { if (!da) o_.thoi?.(); }); return d;
  };

  /* Nút trên đầu hộp: [{ ten, icon, lam }]. Nút toàn màn hình nhớ lựa chọn của người dùng */
  const nutDau = (d, ds) => { const moc = $('header [data-dong]', d); for (const n of ds) { const b = document.createElement('button'); b.type = 'button'; b.className = 'nut-icon vc-dau'; b.title = n.ten; b.setAttribute('aria-label', n.ten); ve(b, icon(n.icon)); b.addEventListener('click', () => n.lam(b)); moc.before(b); } };
  const nutToan = (d, khoa) => {
    if (dienThoai()) return; let b; const dat = co => { d.classList.toggle('toan', co); b.title = co ? 'Thu nhỏ lại' : 'Xem toàn màn hình'; b.setAttribute('aria-label', b.title); b.setAttribute('aria-pressed', String(co)); ve(b, icon(co ? 'thu_nho' : 'toan_man')); };
    nutDau(d, [{ ten: 'Xem toàn màn hình', icon: 'toan_man', lam: () => { const co = !d.classList.contains('toan'); nho.dat(khoa, co ? 1 : ''); dat(co); } }]); b = $$('header .vc-dau', d).at(-1); dat(!!nho.lay(khoa));
  };
  for (const [k, v] of Object.entries({ link: 'M10 14a4 4 0 0 0 5.700 0l3-3a4 4 0 0 0-5.700-5.700l-1 1M14 10a4 4 0 0 0-5.700 0l-3 3a4 4 0 0 0 5.700 5.700l1-1', anh: 'M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 5M15.500 9.500v.1', chia: 'M14 5l6 6-6 6M20 11H10a6 6 0 0 0-6 6v2', toan_man: 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5', thu_nho: 'M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5' })) _i[k] ||= v;
  /* Kiểu chữ tải kèm, xong mới cho mở hộp. Rớt mạng thì lần sau tải lại */
  let kieu = null;
  const san = () => kieu ||= new Promise((ok, hong) => { const e = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: '/tt/css/viec-chung.css' }); e.onload = () => ok(App.VC); e.onerror = () => { kieu = null; e.remove(); hong(new Error(loiMang())); }; document.head.append(e); });
  App.VC = { san, url, oTep, veTep, xemAnh, chonNhieu, oIcon, ketQua, nutDau, nutToan };
})();
