'use strict';
/* Chat nội bộ: ô soạn tin (nhắc tên, icon, ảnh, sửa tin). Cuộc trò chuyện và chủ đề dùng chung một ô: NB.soan(khoi, {...}) */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V, ANH_NANG = 1048576, ANH_TIN = 6;
  const khoa = () => [...crypto.getRandomValues(new Uint8Array(12))].map(b => b.toString(16).padStart(2, '0')).join('');

  /* Bảng icon nhỏ cạnh nút */
  NB.chonIcon = (nut, fn) => {
    const h = document.createElement('div'); h.className = 'cnb-bang-icon'; h.popover = 'auto'; h.setAttribute('role', 'dialog'); h.setAttribute('aria-label', 'Chọn icon');
    ve(h, V.ICON.map(i => html`<button type="button" data-i="${i}" aria-label="${i}">${i}</button>`)); (nut.closest('dialog') || document.body).append(h); h.showPopover();
    const r = nut.getBoundingClientRect(), w = h.offsetWidth, c = h.offsetHeight;
    h.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.right - w)) + 'px'; h.style.top = (r.top > c + 12 ? r.top - c - 6 : Math.min(innerHeight - c - 8, r.bottom + 6)) + 'px';
    h.addEventListener('toggle', e => { if (e.newState === 'closed') h.remove(); }); if (!camUng()) $('button', h).focus({ preventScroll: true });
    on(h, 'click', '[data-i]', b => { h.hidePopover(); fn(b.dataset.i); });
  };

  /* @Tên trong ô soạn <-> <@id> trong tin. Tên dài xét trước để "An" không ăn mất "An Nhiên" */
  const thoat = t => t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const sangMa = (chu, ai, chon) => {
    const m = new Map([['Tất cả', 'all']]), trung = new Set();
    for (const i of ai) { const t = V.ten(i); if (m.has(t)) trung.add(t); m.set(t, i); }
    for (const t of trung) m.delete(t); for (const [t, i] of chon) m.set(t, i);
    const ds = [...m.keys()].sort((a, b) => b.length - a.length).map(thoat);
    return chu.replace(new RegExp(`(?<![\\p{L}\\d])@(${ds.join('|')})(?![\\p{L}\\d])`, 'gu'), (_, t) => `<@${m.get(t)}>`);
  };
  const sangTen = (nd, chon) => nd.replace(/<@(\d+|all)>/g, (_, i) => { const t = i === 'all' ? 'Tất cả' : V.ten(+i); chon.set(t, i === 'all' ? i : +i); return '@' + t; });

  /* Kiểm ảnh trước khi gửi: không nhận video, ảnh nặng thì tự nén. Trả ảnh dùng được */
  const locAnh = async (ds, con) => {
    const kq = []; ds = [...ds];
    if (ds.some(f => f.type.startsWith('video/') || /\.(mp4|mov|avi|mkv|webm|m4v|3gp)$/i.test(f.name))) App.toast('Chat không gửi được video. Hãy dán link video vào tin', 'loi');
    else if (ds.some(f => !f.type.startsWith('image/'))) App.toast('Chat chỉ gửi được ảnh và link', 'loi');
    ds = ds.filter(f => f.type.startsWith('image/'));
    if (ds.length > con) { App.toast(`Mỗi tin tối đa ${ANH_TIN} ảnh`, 'loi'); ds = ds.slice(0, con); }
    for (let f of ds) try {
      f = await nenAnh(f);
      if (f.size > ANH_NANG) throw new Error('Ảnh này không thu nhỏ được xuống dưới 1 MB'); kq.push(f);
    } catch (e) { App.toast(e.message, 'loi'); }
    return kq;
  };
  const doAnh = a => a.kt ||= createImageBitmap(a.f).then(b => { a.r = b.width; a.c = b.height; b.close(); }, () => { throw new Error('Không mở được ảnh này. Dùng ảnh JPG, PNG hoặc WebP'); });
  const taiAnh = async a => {
    await doAnh(a);
    const { ma } = await NB.goi('anh', a.f, 60000); await NB.goi('anh?nho=' + ma, await thuNho(a.f, 640), 60000).catch(() => { }); a.ma = ma; /* thiếu bản nhỏ thì máy chủ dùng bản lớn */
  };

  /* Ảnh của một tin đã bấm gửi: chờ tải xong, ảnh nào hỏng thì tải lại */
  const anhXong = ds => Promise.all(ds.map(async a => { await a.cho; if (!a.ma) await taiAnh(a); return [a.ma, a.r, a.c]; }));

  /* o: { ma: mã nháp, ai(): id người nhắc được, goi: chữ mờ, nhom: có nhắc cả nhóm, gui({nd, anh, xem, caNhom, trich, khan}), sua(id, nd), suaCuoi(), viec(nd, ai), them: html ở chân, ngung: chữ báo không nhắn được, go(): đang gõ } */
  NB.soan = (khoi, o) => {
    if (o.ngung) return ve(khoi, html`<p class="cnb-ngung">${o.ngung}</p>`), { nhin() { }, sua() { }, them() { }, bo() { }, trich() { } };
    const cu = NB.L.nhap(o.ma);
    let dangSua = null, goi = null, dang = 0, khan = false;
    ve(khoi, html`<div class="cnb-soan"><div class="cnb-goi" data-goi-ten hidden role="listbox" aria-label="Chọn người"></div><div class="cnb-dang-sua" data-dang-sua hidden>${icon('sua')}<b>Đang sửa tin</b><button type="button" data-bo-sua>Bỏ sửa</button></div>
      <div class="cnb-khan" data-dang-khan hidden>${icon('canh')}<span><b>Tin khẩn</b>, kêu ngay cả khi người nhận đã hết ca${o.nhom ? '. Nhắc tên người cần xem' : ''}</span><button type="button" data-bo-khan>Bỏ</button></div><div class="cnb-dang-tl" data-dang-tl hidden></div><div class="cnb-soan-anh" data-anh-cho hidden></div>
      <div class="cnb-hang-soan"><button type="button" data-icon-them title="Chèn icon" aria-label="Chèn icon">${icon('nb_cuoi')}</button>
      <textarea rows="1" maxlength="20000" placeholder="${o.goi}" aria-label="${o.goi}" enterkeyhint="${camUng() ? 'enter' : 'send'}"></textarea>
      ${o.ai().length > 1 ? html`<button type="button" class="cnb-phu" data-nhac title="Nhắc tên" aria-label="Nhắc tên">${icon('nb_a')}</button><button type="button" class="cnb-phu" data-khan aria-pressed="false" title="Tin khẩn: kêu ngay cả khi người nhận đã hết ca" aria-label="Đánh dấu tin khẩn">${icon('canh')}</button>` : ''}${o.viec ? html`<button type="button" class="cnb-phu" data-viec-them title="Giao việc, có người nhận và hạn" aria-label="Giao việc">${icon('viec')}<span>Giao việc</span></button>` : ''}
      <button type="button" data-anh-them title="Gửi ảnh, dán hoặc kéo thả vào cũng được" aria-label="Gửi ảnh">${icon('nb_anh')}</button><button type="button" class="cnb-gui" data-gui title="${camUng() ? 'Gửi' : 'Gửi (Enter). Xuống dòng: Shift + Enter'}" aria-label="Gửi">${icon('nb_gui')}</button></div>${o.them || ''}
      <input type="file" accept="image/*" multiple hidden></div>`);
    const h = $('.cnb-soan', khoi), t = $('textarea', h), f = $('input[type=file]', h), gt = $('[data-goi-ten]', h), nutGui = $('[data-gui]', h);
    const cao = () => { t.style.height = 'auto'; t.style.height = Math.min(t.scrollHeight, dienThoai() ? 124 : 180) + 'px'; };
    const nut = () => { const co = !!(t.value.trim() || (!dangSua && cu.anh.length)); nutGui.disabled = !co; h.classList.toggle('co-chu', co); };
    const luu = () => { if (!dangSua && cu.chu !== t.value) { cu.chu = t.value; NB.L.ghiNhap(o.ma); } cao(); nut(); };
    const datKhan = v => { khan = v; $('[data-dang-khan]', h).hidden = !v; $('[data-khan]', h)?.setAttribute('aria-pressed', String(v)); };
    /* Trả lời kèm đoạn trích: k = { id, tk_id, nd, kieu, so, ma } */
    const veTrich = () => { const e = $('[data-dang-tl]', h), k = cu.trich; e.hidden = !k || !!dangSua; ve(e, k ? html`${icon('nb_tl')}<span><b>Trả lời ${k.tk_id === S.toi ? 'chính bạn' : k.tk_id ? V.ten(k.tk_id) : 'CRM'}</b><span>${V.chuTrich(k)}</span></span><button type="button" data-bo-tl aria-label="Bỏ trả lời">${icon('dong')}</button>` : ''); };
    const trich = tin => { cu.trich = tin ? { id: tin.id, tk_id: tin.tk_id, kieu: tin.kieu, nd: String(tin.nd || '').slice(0, 300), so: tin.anh?.length || 0, ma: tin.anh?.[0]?.[0] || '' } : null; NB.L.ghiNhap(o.ma); if (dangSua) thoiSua(); veTrich(); if (tin) t.focus(); };
    const veAnh = () => { const k = $('[data-anh-cho]', h); k.hidden = !cu.anh.length || !!dangSua; ve(k, cu.anh.map((a, i) => html`<span class="${a.hong ? 'hong' : a.ma ? '' : 'dang'}"><img src="${a.xem}" alt=""><button type="button" data-bo-anh="${i}" aria-label="Bỏ ảnh này">${icon('dong')}</button></span>`)); nut(); };
    const chen = chu => { const a = t.selectionStart; t.setRangeText(chu, a, t.selectionEnd, 'end'); luu(); t.focus(); };
    const themAnh = async ds => {
      if (dangSua) return App.toast('Sửa xong tin này rồi hãy gửi ảnh', 'loi');
      for (const x of await locAnh(ds, ANH_TIN - cu.anh.length)) { const a = { f: x, xem: URL.createObjectURL(x) }; cu.anh.push(a); a.cho = taiAnh(a).then(veAnh, e => { a.hong = true; veAnh(); App.toast(e.message, 'loi'); }); }
      veAnh(); if (!camUng()) t.focus();
    };

    /* ---------- Nhắc tên ---------- */
    const dongGoi = () => { goi = null; gt.hidden = true; t.removeAttribute('aria-activedescendant'); };
    const xemGoi = () => {
      const truoc = t.value.slice(0, t.selectionStart), m = truoc.match(/(?:^|[\s(])@([^\n@]{0,30})$/u); if (!m) return dongGoi();
      const q = V.boDau(m[1]), ai = o.ai().filter(i => i !== S.toi && (!V.ng(i).nghi || V.laAi(i))).map(i => [i, V.ten(i)]);
      const ds = [...(o.nhom ? [['all', 'Tất cả']] : []), ...ai].filter(([i, n]) => V.boDau(`${n} ${V.ng(i).chuc || ''}`).split(' ').some((_, k, a) => a.slice(k).join(' ').startsWith(q))).slice(0, 8);
      if (!ds.length) return dongGoi();
      goi = { ds, tu: t.selectionStart - m[1].length - 1, i: 0 }; veGoi();
    };
    const veGoi = () => { gt.hidden = false; ve(gt, goi.ds.map(([i, n], k) => html`<button type="button" role="option" id="cnb-g${k}" data-g="${k}" aria-selected="${String(k === goi.i)}">${i === 'all' ? html`<span class="dd be">${icon('khach')}</span>` : V.dd(i, 'be')}<b>${n}</b><small>${i === 'all' ? 'Báo cho cả nhóm' : V.ng(i).chuc ? `AI, ${V.ng(i).chuc}` : V.ng(i).phong || ''}</small></button>`)); t.setAttribute('aria-activedescendant', 'cnb-g' + goi.i); };
    const chonTen = k => { const [i, n] = goi.ds[k]; cu.chon.set(n, i); t.setRangeText('@' + n + ' ', goi.tu, t.selectionStart, 'end'); dongGoi(); luu(); t.focus(); };

    /* ---------- Gửi, sửa ---------- */
    const thoiSua = () => { dangSua = null; $('[data-dang-sua]', h).hidden = true; t.value = cu.chu; veAnh(); veTrich(); luu(); };
    const gui = async () => {
      const chu = t.value.trim(); if (dang || !(chu || (!dangSua && cu.anh.length))) return;
      const nd = sangMa(chu, o.ai(), cu.chon); dongGoi();
      if (nd.length > 20000) return App.toast('Tin dài quá 20.000 chữ, chia làm nhiều tin', 'loi');
      if (dangSua) { const id = dangSua; dang = 1; if (await App.lam(nutGui, () => o.sua(id, nd))) thoiSua(); dang = 0; nut(); return; }
      if (cu.anh.some(a => a.hong)) return App.toast('Có ảnh chưa gửi được. Bỏ ảnh đó hoặc chọn lại', 'loi');
      if (khan && o.nhom && !/<@(\d+|all)>/.test(nd) && !cu.trich) return App.toast('Tin khẩn trong nhóm phải nhắc tên người cần xem ngay', 'loi');
      /* Dọn ô soạn trước rồi mới chờ ảnh, để chữ gõ tiếp trong lúc chờ không bị mất */
      const lay = cu.anh, chonCu = cu.chon, tlCu = cu.trich, khanCu = khan, c = $('[name=ca_nhom]', h), caNhom = !!c?.checked; if (c) c.checked = false;
      const datO = () => { NB.L.ghiNhap(o.ma); if (h.isConnected && !dangSua) { t.value = cu.chu; veAnh(); veTrich(); luu(); t.focus(); } };
      cu.chu = ''; cu.anh = []; cu.chon = new Map(); cu.trich = null; datKhan(false); datO();
      try { await Promise.all(lay.map(doAnh)); } catch (e) { cu.chu = [chu, cu.chu].filter(Boolean).join('\n'); cu.anh = [...lay, ...cu.anh]; cu.chon = new Map([...chonCu, ...cu.chon]); cu.trich ||= tlCu; datKhan(khanCu); datO(); return App.toast(e.message, 'loi'); }
      o.gui({ nd, anh: lay.length ? () => anhXong(lay) : [], xem: lay.map(a => [a.xem, a.r, a.c]), caNhom, trich: tlCu, khan: khanCu });
    };
    const sua = tin => { dangSua = tin.id; datKhan(false); t.value = sangTen(tin.nd || '', cu.chon); $('[data-dang-sua]', h).hidden = false; veAnh(); veTrich(); cao(); nut(); t.focus(); t.setSelectionRange(t.value.length, t.value.length); };

    t.addEventListener('input', () => { luu(); xemGoi(); if (!dangSua && t.value.trim()) o.go?.(); }); t.addEventListener('click', xemGoi); t.addEventListener('blur', () => setTimeout(dongGoi, 180));
    t.addEventListener('keydown', e => {
      if (e.isComposing) return;
      if (goi && ['ArrowDown', 'ArrowUp'].includes(e.key)) { e.preventDefault(); goi.i = (goi.i + (e.key === 'ArrowDown' ? 1 : goi.ds.length - 1)) % goi.ds.length; return veGoi(); }
      if (goi && ['Enter', 'Tab'].includes(e.key)) { e.preventDefault(); return chonTen(goi.i); }
      if (e.key === 'Escape' && (goi || dangSua || cu.trich)) { e.preventDefault(); e.stopPropagation(); return goi ? dongGoi() : dangSua ? thoiSua() : trich(null); }
      if (e.key === 'Enter' && !e.shiftKey && !camUng()) { e.preventDefault(); return gui(); }
      if (e.key === 'ArrowUp' && !t.value && !dangSua) { const c = o.suaCuoi?.(); if (c) { e.preventDefault(); sua(c); } }
    });
    t.addEventListener('paste', e => { const a = [...e.clipboardData?.files || []]; if (a.length && !e.clipboardData.getData('text/plain')) { e.preventDefault(); themAnh(a); } });
    f.addEventListener('change', () => { const ds = [...f.files]; f.value = ''; themAnh(ds); });
    /* Giữ bàn phím điện thoại khi bấm các nút của ô soạn */
    h.addEventListener('pointerdown', e => { if (e.target.closest('[data-gui], [data-g], [data-nhac]')) e.preventDefault(); });
    on(h, 'click', '[data-g]', b => chonTen(+b.dataset.g)); on(h, 'click', '[data-gui]', gui); on(h, 'click', '[data-bo-sua]', thoiSua); on(h, 'click', '[data-bo-tl]', () => trich(null));
    on(h, 'click', '[data-khan]', () => { if (dangSua) return App.toast('Sửa xong tin này rồi hãy gửi tin khẩn', 'loi'); datKhan(!khan); t.focus(); }); on(h, 'click', '[data-bo-khan]', () => { datKhan(false); t.focus(); });
    on(h, 'click', '[data-anh-them]', () => f.click()); on(h, 'click', '[data-icon-them]', b => NB.chonIcon(b, chen));
    on(h, 'click', '[data-nhac]', () => { const a = t.value.slice(0, t.selectionStart); chen(a && !/\s$/.test(a) ? ' @' : '@'); xemGoi(); });
    on(h, 'click', '[data-bo-anh]', b => { const [a] = cu.anh.splice(+b.dataset.boAnh, 1); URL.revokeObjectURL(a.xem); veAnh(); });
    on(h, 'click', '[data-viec-them]', () => { const nd = sangMa(t.value.trim(), o.ai(), cu.chon), ai = nd.includes('<@all>') ? o.ai().filter(i => i !== S.toi) : [...nd.matchAll(/<@(\d+)>/g)].map(m => +m[1]); o.viec(nd.replace(/<@(\d+|all)>/g, '').replace(/[^\S\n]+/g, ' ').trim(), ai, () => { cu.chu = ''; if (h.isConnected && !dangSua) { t.value = ''; luu(); } }); });
    t.value = cu.chu; veAnh(); veTrich(); setTimeout(() => { cao(); nut(); });
    return { nhin: () => { if (!camUng()) t.focus({ preventScroll: true }); }, sua, trich, them: themAnh, bo: id => { if (dangSua === id) thoiSua(); if (cu.trich?.id === id) trich(null); } };
  };
  NB.khoa = khoa;
  /* Hộp có nút gửi: bấm lại đúng nội dung cũ thì cùng một khóa (không thành hai tin), sửa nội dung thì khóa mới */
  NB.khoaTheo = () => { let k, c; return v => { const s = JSON.stringify(v); if (s !== c) { c = s; k = khoa(); } return { ...v, khoa: k }; }; };
})();
