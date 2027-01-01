'use strict';
/* Phòng Công nghệ 5D, phần 4: sân khấu. Năm chiều: ba chiều không gian, thời gian (trục phát lại), dữ liệu (ba lớp Việc, Khối lượng, Chất lượng).
   Hai cách xem: "Đang chạy" theo số Claude báo và cổng duyệt thật; "Mô phỏng" theo kịch bản mẫu ở pl-kich-ban.js. */
(() => {
  const VP = window.VP, PL = window.PL, yen = matchMedia('(prefers-reduced-motion: reduce)').matches, NHANH = 1.35, P2 = Math.PI * 2;
  const mauVai = v => PL.MAU[v.buoc[0] || 'truong'], mac = v => VP.dongPhuc('pm', !!v.nu, new Date().getMonth() + 1); // đồng phục Hải Phong theo mùa, như Văn phòng
  const phut = p => p < 60 ? `${p} phút` : `${Math.floor(p / 60)} giờ ${p % 60} phút`;

  PL.san = (cho, d0, { BUOC_CHU }) => {
    let D = d0, SAN = null, chet = false, lop = 'viec', chon = null, g = 0, phat = false, toc = 1, truoc = 0, canhCu = -1, veTruc = 0, latLuc = 0;
    const ban = () => D.vai.some(v => v.nay.dang), S = { mo: !ban() }; // chưa ai làm gì thì mở mô phỏng, luôn ghi rõ là mô phỏng
    const canh = () => PL.CANH[PL.canhLuc(g)], vaiCua = ma => D.vai.find(v => v.ma === ma), cong = so => D.cong.find(c => c.so === so);
    const goc = document.createElement('div'); goc.className = 'bd-san vp-san pl-san';
    ve(goc, html`<div class="vp-cho" role="status"><i></i><p data-i="cho">Đang mở phòng</p></div>
      <div class="vp-trai pl-trai"><p class="pl-che" data-i="che"></p><b class="pl-dau" data-i="dau"></b><p class="pl-chu" data-i="chu"></p><div class="pl-buoc" data-i="buoc"></div></div>
      <div class="bd-phai"><div class="pl-chon" role="group" aria-label="Cách xem"><button type="button" data-che="that">Đang chạy</button><button type="button" data-che="mo">Mô phỏng</button></div>
        <div class="pl-chon pl-lop" role="group" aria-label="Lớp dữ liệu"><button type="button" data-lop="viec">Việc</button><button type="button" data-lop="luong">Khối lượng</button><button type="button" data-lop="chat">Chất lượng</button></div>
        <button type="button" class="bd-v" data-g="toan">Toàn cảnh</button></div>
      <aside class="vp-the pl-the" data-i="the" hidden></aside>
      <div class="bd-duoi vp-duoi"><button type="button" class="bd-chay" data-phat aria-label="Chạy mô phỏng"></button><div class="pl-truc" data-i="truc"></div><button type="button" class="bd-v pl-toc" data-toc>1x</button></div>`);
    ve(cho, ''); cho.append(goc); const o = k => $(`[data-i=${k}]`, goc);

    /* ---------- Ai đang ở đâu, làm gì ---------- */
    function trangThai(v) {
      if (S.mo) { const c = canh(), l = c.lam[v.ma]; return l ? { o: l[0], viec: l[1], tt: c.loi === v.ma ? 'loi' : 'on', so: 1 } : { o: v.phong, viec: 'Sẵn sàng', tt: 'cho', so: 0 }; }
      const n = v.nay, r = n.ds.find(x => x.loai === 'hong') || n.ds.find(x => x.loai === 'dang') || n.ds.find(x => x.loai === 'cho'), so = n.dang + n.cho + n.hong;
      if (v.ma === 'truong' && !n.dang) { const c = cong(2).cho ? cong(2) : cong(1).cho ? cong(1) : null; if (c) return { o: c.phong, viec: c.so === 2 ? `Chờ bạn duyệt bản ${D.golive.cho}` : `Chờ bạn duyệt ${c.cho} yêu cầu`, tt: 'doi', so }; }
      return r ? { o: v.phong, viec: plhViec(r), tt: r.loai === 'dang' && (r.suy || r.may) ? 'doan' : r.loai === 'hong' ? 'loi' : r.loai === 'dang' ? 'on' : 'doi', so } : { o: v.phong, viec: n.im ? 'Mất tin, phiên đã im' : plhLan(v), tt: 'cho', so };
    }
    function chuLop(v, t) {
      if (lop === 'viec') return t.viec; const n = v.nay, b = D.bay_ngay;
      if (lop === 'luong') return S.mo ? t.so ? 'Đang giữ 1 việc' : 'Đang rảnh' : [...plhPhan(n).map(([k, , t]) => `${k} ${t}`), n.xong && `${n.xong} xong trong 24 giờ`].filter(Boolean).join(', ') || 'Không giữ việc nào';
      if (!S.mo && v.ma === 'kiem-thu' && b.dat != null) return `7 ngày: ${b.dat} lượt đạt, ${b.hong} hỏng`; if (!S.mo && v.ma === 'dua-len' && b.ban != null) return `7 ngày: ${b.ban} bản đã lên`; return v.xong[0];
    }
    const bayGio = () => S.mo ? canh().b : Math.max(0, ...D.buoc.filter(b => b.dang).map(b => b.so)), doiCong = so => S.mo ? canh().c === so : cong(so).cho > 0;
    const xongBuoc = so => S.mo && (canh().b > so || canh().b === so && !!canh().c), chayBuoc = so => S.mo ? canh().b === so && !canh().c : D.buoc[so - 1].dang > 0;

    /* ---------- Chữ trên sân khấu ---------- */
    function moc() {
      o('che').className = 'pl-che ' + (S.mo ? 'mo' : 'that'); o('che').textContent = S.mo ? 'Mô phỏng bằng việc mẫu' : D.cu ? 'Số thật, chưa có tin mới' : 'Số thật lúc này'; const lam = D.vai.filter(v => plhChac(v.nay)).length, mo_ = D.vai.some(v => v.nay.dang);
      o('dau').textContent = S.mo ? PL.VIEC_MAU : lam ? `${lam} agent đang làm` : cong(2).cho ? `Bản ${D.golive.cho} chờ bạn duyệt` : cong(1).cho ? `${cong(1).cho} yêu cầu chờ bạn duyệt` : mo_ ? 'Có việc đang chạy, chưa chắc ai làm' : 'Chưa có việc đang chạy'; o('chu').textContent = S.mo ? canh().chu : lam || mo_ ? '' : 'Giao việc ở thẻ Đầu vào. Bấm Mô phỏng để xem cách đội phối hợp.';
      const dong = []; for (const b of D.buoc) { const c = D.cong.find(x => x.sau === b.so), tt = xongBuoc(b.so) ? 'xong' : chayBuoc(b.so) ? 'chay' : ''; dong.push(html`<button type="button" class="${tt}" data-ph="${b.phong}" style="--m:${PL.MAU[b.so]}"><i>${tt === 'xong' ? '✓' : b.so}</i><span>${b.ten}</span><em>${S.mo ? '' : b.dang || ''}</em></button>`); if (c) dong.push(html`<button type="button" class="pl-cong ${doiCong(c.so) ? 'chay' : S.mo && canh().b > b.so ? 'xong' : ''}" data-ph="${c.phong}" style="--m:${PL.MAU.truong}"><i></i><span>${c.ten}</span><em>${doiCong(c.so) ? S.mo ? 'chờ bạn' : c.cho : ''}</em></button>`); }
      ve(o('buoc'), dong); for (const b of $$('[data-che]', goc)) b.setAttribute('aria-pressed', String((b.dataset.che === 'mo') === S.mo)); for (const b of $$('[data-lop]', goc)) b.setAttribute('aria-pressed', String(b.dataset.lop === lop));
      SAN?.tenPhong(p => { const c = p.c && doiCong(p.c); return html`<i class="pl-cham ${c ? 'doi' : ''}" style="--m:${PL.MAU[p.b || 'truong']}"></i>${p.b ? `${p.b}. ` : ''}${p.ten}${c ? html`<b>${S.mo ? 'chờ bạn' : cong(p.c).cho}</b>` : !S.mo && p.b && D.buoc[p.b - 1].dang ? html`<b>${D.buoc[p.b - 1].dang}</b>` : ''}`; });
    }
    function trucVe() { ve(o('truc'), PL.TRUC.map((t, i) => html`<button type="button" class="pl-doan ${t.c ? 'pl-cong' : ''}" data-tu="${t.tu}" style="flex:${t.s};--m:${PL.MAU[t.c || !t.b || t.b > 5 ? 'truong' : t.b]}" title="${t.c ? cong(t.c).ten : t.b === 6 ? 'Báo cáo' : t.b ? D.buoc[t.b - 1].ten : 'Giao việc'}"><i><u></u></i><span>${t.c ? 'Cổng ' + t.c : t.b === 6 ? 'Báo cáo' : t.b ? html`<b>${t.b}</b> <em>${D.buoc[t.b - 1].ten}</em>` : 'Nhận'}</span></button>`)); }
    const nutPhat = () => { ve($('[data-phat]', goc), phat ? html`<svg viewBox="0 0 16 16"><path d="M3 2h4v12H3zM9 2h4v12H9z"/></svg>` : html`<svg viewBox="0 0 16 16"><path d="M4 2l10 6-10 6z"/></svg>`); $('[data-phat]', goc).setAttribute('aria-label', phat ? 'Dừng mô phỏng' : 'Chạy mô phỏng'); };
    const chayTruc = () => { for (const [i, b] of $$('.pl-doan', goc).entries()) { const t = PL.TRUC[i]; $('u', b).style.transform = `scaleX(${S.mo ? Math.max(0, Math.min(1, (g - t.tu) / t.s)).toFixed(3) : 0})`; b.classList.toggle('nay', S.mo && g >= t.tu && g < t.tu + t.s); } };

    /* ---------- Thẻ một agent, một bước, một cổng ---------- */
    const x = html`<button type="button" class="vp-x" data-dong-the aria-label="Đóng">×</button>`, li = ds => html`<ul class="vp-dau">${ds.map(t => html`<li>${t}</li>`)}</ul>`, huy = v => html`<img class="dd pl-mat" style="--m:${mauVai(v)}" src="/tt/img/dt-${v.ma}.svg" alt="">`;
    const TTC = { on: 'Đang làm', loi: 'Đang sửa lỗi', doi: 'Đang chờ', doan: 'Chưa chắc', cho: 'Sẵn sàng nhận việc' };
    function than(v, gon) {
      const t = trangThai(v); return html`<div class="vp-td">${huy(v)}<div><b>${v.nguoi}, ${v.ten}</b><small>${v.buoc.length ? v.buoc.map(b => `Bước ${b}, ${D.buoc[b - 1].ten.toLowerCase()}`).join('. ') : 'Điều phối cả năm bước'}</small></div></div><p class="vp-tt ${t.tt === 'cho' ? '' : 'co'}"><b>${t.tt === 'cho' && !S.mo ? 'Không có việc đang chạy' : TTC[t.tt]}</b>${t.tt === 'cho' ? S.mo ? '' : `. ${t.viec}` : `. ${t.viec}`}</p><p>${v.viec}.</p>
        <dl class="pl-vao"><div><dt>Nhận vào</dt><dd>${v.nhan}</dd></div><div><dt>Trả ra</dt><dd>${v.tra}</dd></div></dl>${gon ? '' : html`<h4>Thế nào là xong</h4>${li(v.xong)}<h4>Không được làm</h4><p class="pl-khong">${v.khong}</p>${v.nay.ds.length ? html`<h4>Việc đang giữ, số thật</h4><ul class="vp-viec">${v.nay.ds.map(r => html`<li><span>${r.ten}${r.ghi ? `. ${r.ghi}` : ''}</span><time>${r.may ? 'Chưa có tin xong' : r.loai === 'im' ? 'Mất tin' : r.loai === 'cho' ? 'Đang chờ' : BUOC_CHU[r.buoc] || ''}, ${phut(r.phut)}</time></li>`)}</ul>${v.nay.ds.some(r => r.suy) ? html`<p class="mo2">Người làm được suy ra từ bước và tên việc.</p>` : ''}` : ''}`}`;
    }
    function veThe() {
      const h = o('the'); h.hidden = !chon; goc.classList.toggle('co-the', !!chon); if (!chon) return; const v = vaiCua(chon);
      if (v) { ve(h, html`${x}${than(v)}<p class="bd-nut"><button type="button" class="bd-v" data-theo>Đi theo</button></p>`); return; }
      const p = PL.PHONG.find(q => q.id === chon), c = D.cong.find(q => q.phong === chon), b = D.buoc.find(q => q.phong === chon), trong_ = D.vai.filter(q => trangThai(q).o === chon);
      ve(h, html`${x}<h3>${c ? `Cổng ${c.so}. ${c.ten}` : b ? `Bước ${b.so}. ${b.ten}` : p.ten}</h3><p>${c ? c.mo_ta + '.' : b ? `Xong bước này có: ${b.ra.toLowerCase()}.` : 'Nơi chia việc, ghép kết quả và báo cáo cho bạn.'}</p>${c ? html`<p class="bd-nut"><a class="bd-v" href="${c.dich}">${c.cho ? c.so === 2 ? `Mở bản ${D.golive.cho} để duyệt` : `Mở ${c.cho} yêu cầu đang chờ` : 'Mở nơi duyệt'}</a></p>` : ''}
        ${trong_.length ? html`<h4>Đang ở đây<em class="so">${trong_.length}</em></h4><ul class="vp-ng">${trong_.map(v => html`<li><button type="button" data-mo-vai="${v.ma}">${huy(v)}<span><b>${v.nguoi}, ${v.ten}</b><small>${trangThai(v).viec}</small></span></button></li>`)}</ul>` : ''}`);
    }
    function mo(id, theo) { chon = id; SAN?.re(null); if (SAN) { if (!id || vaiCua(id)) SAN.chon(id, !!theo); else SAN.phong(id); } veThe(); }

    /* ---------- Đưa trạng thái vào sân khấu ---------- */
    let tivi = -1;
    function capNhat() {
      moc(); chayTruc(); if (chon) veThe(); if (!SAN) return;
      SAN.luat.dat(D.vai.map(v => ({ id: v.ma, ph: v.phong, o: trangThai(v).o, nu: v.nu, that: true, mac: mac(v) }))); SAN.moiNhan(); const b = bayGio(); if (b !== tivi) { tivi = b; const m = SAN._may, gl = m.gl; gl.deleteTexture(m.tx.uAnh); m.tx.uAnh = m.hoa(PL.anhMan(PL.ANH, b), { muot: 1, mip: 1, a: 1 }); m.doi(); }
    }
    function nhay(t) { g = Math.max(0, Math.min(PL.DAI - .01, t)); canhCu = PL.canhLuc(g); capNhat(); }
    function doiCach(moPhong, chay) { S.mo = moPhong; phat = moPhong && chay; if (moPhong && g >= PL.DAI - .1) g = 0; goc.classList.toggle('mo-phong', moPhong); canhCu = PL.canhLuc(g); nutPhat(); capNhat(); }

    /* ---------- Đường việc đi trên sàn: vẽ bằng nét phẳng đè lên hình 3D ---------- */
    const nen = document.createElement('canvas'), n2 = nen.getContext('2d'); nen.className = 'pl-duong'; nen.setAttribute('aria-hidden', 'true');
    const DOAN = PL.DUONG.map(({ b, d }) => { const q = [d[0]]; for (let i = 1; i < d.length; i++) { const [a, c] = [d[i - 1], d[i]], n = Math.max(1, Math.round(Math.hypot(c[0] - a[0], c[1] - a[1]) / .4)); for (let k = 1; k <= n; k++) q.push([a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n]); } return { b, q }; });
    function veDuong(t) {
      const m = SAN._may, w = goc.clientWidth, h = goc.clientHeight, r = Math.min(devicePixelRatio || 1, 2); if (!m.vp || !w) return; if (nen.width !== Math.round(w * r) || nen.height !== Math.round(h * r)) { nen.width = Math.round(w * r); nen.height = Math.round(h * r); }
      n2.setTransform(r, 0, 0, r, 0, 0); n2.clearRect(0, 0, w, h); n2.lineCap = n2.lineJoin = 'round'; const to = Math.max(1.6, Math.min(6, 90 / m.may.d));
      /* Phòng đang có việc: viền sáng và nền nhẹ theo màu của bước */
      for (const p of PL.PHONG) if (p.b ? chayBuoc(p.b) : p.c && doiCong(p.c)) { const [x0, z0, x1, z1] = p.o, e = .22; n2.beginPath(); [[x0 + e, z0 + e], [x1 - e, z0 + e], [x1 - e, z1 - e], [x0 + e, z1 - e]].forEach(([a, c], i) => { const k = m.chieu(a, .03, c); i ? n2.lineTo(...k) : n2.moveTo(...k); }); n2.closePath(); n2.fillStyle = n2.strokeStyle = PL.MAU[p.b || 'truong']; n2.globalAlpha = .1; n2.fill(); n2.globalAlpha = .85; n2.lineWidth = to * .8; n2.stroke(); }
      for (const { b, q } of DOAN) {
        const px = q.map(([a, c]) => m.chieu(a, .03, c)), chay = chayBuoc(b), xong = xongBuoc(b); n2.beginPath(); px.forEach(([a, c], i) => i ? n2.lineTo(a, c) : n2.moveTo(a, c)); n2.strokeStyle = PL.MAU[b]; n2.globalAlpha = chay ? .95 : xong ? .7 : .3; n2.lineWidth = to * (chay ? 1.7 : 1.2); n2.stroke();
        if (chay && !yen) { n2.fillStyle = '#fff'; for (let k = 0; k < 4; k++) { const s = (t / 4200 + k / 4) % 1 * (px.length - 1), i = s | 0, f = s - i, a = px[i], c = px[Math.min(px.length - 1, i + 1)]; n2.globalAlpha = Math.sin(Math.PI * s / (px.length - 1)) * .95; n2.beginPath(); n2.arc(a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f, to * 1.15, 0, P2); n2.fill(); } }
      } n2.globalAlpha = 1;
    }
    function vong(t) {
      if (chet) return; if (!goc.isConnected) { chet = true; return; } requestAnimationFrame(vong); if (document.hidden || SAN.khuat) { truoc = t; return; } const dt = Math.min(.1, (t - (truoc || t)) / 1000); truoc = t; if (t - latLuc > 300) { latLuc = t; const w = goc.getBoundingClientRect().right - 6; for (const e of $$('.vp-n', goc)) { const s = e.lastElementChild; if (s) e.toggleAttribute('data-lat', e.getBoundingClientRect().left + 10 + s.offsetWidth > w); } } /* sát mép phải thì lật nhãn sang trái */ if (!S.mo || !phat) return;
      g += dt * toc; if (g >= PL.DAI) { g = PL.DAI - .01; phat = false; nutPhat(); } const i = PL.canhLuc(g); if (i !== canhCu) { canhCu = i; capNhat(); } else if (t - veTruc > 120) { veTruc = t; chayTruc(); }
    }

    /* ---------- Bấm ---------- */
    on(goc, 'click', '[data-che]', b => doiCach(b.dataset.che === 'mo', !yen)); on(goc, 'click', '[data-lop]', b => { lop = b.dataset.lop; moc(); SAN?.moiNhan(); }); on(goc, 'click', '[data-ph]', b => mo(b.dataset.ph)); on(goc, 'click', '[data-mo-vai]', b => mo(b.dataset.moVai, 1)); on(goc, 'click', '[data-dong-the]', () => mo(null)); on(goc, 'click', '[data-theo]', () => mo(chon, 1));
    on(goc, 'click', '[data-phat]', () => { if (!S.mo) return doiCach(true, true); if (g >= PL.DAI - .1) g = 0; phat = !phat; nutPhat(); nhay(g); }); on(goc, 'click', '[data-tu]', b => { if (!S.mo) doiCach(true, false); nhay(+b.dataset.tu + .01); }); on(goc, 'click', '[data-toc]', b => { toc = toc === 1 ? 2 : 1; b.textContent = toc + 'x'; });
    on(goc, 'click', '[data-g]', () => { mo(null); SAN?.toan(); });
    trucVe(); nutPhat(); moc(); chayTruc();
    const nhan = p => { const v = vaiCua(p.id), t = trangThai(v); return { ten: `${v.goi}, ${v.ngan}`, viec: p.duong ? `Đang sang ${PL.PHONG.find(q => q.id === p.o).ten}` : chuLop(v, t), mat: huy(v), tt: t.tt, khoa: S.mo + lop }; };
    const re = (id, h) => { h.classList.add('nho'); h.classList.remove('hep'); ve(h, than(vaiCua(id), 1)); return true; };
    const nha = { canh: PL.canh ||= PL.dungCanh(), PHONG: PL.PHONG, ten: 'Phòng Công nghệ nhìn từ trên cao', anh: { san: PL.ANH.san, dinh: PL.ANH.dinh, man: PL.anhMan(PL.ANH, bayGio()) } };
    const mo3d = VP.San(goc, { chon: id => mo(id), phong: id => mo(id), nhan, the: re, sauVe: t => { if (SAN && !chet) veDuong(t); }, hong: () => { chet = true; goc.remove(); } }, c => { o('cho').textContent = c; }, nha).then(s => {
      SAN = s; $('canvas', goc).after(nen); const b0 = s.luat.buoc.bind(s.luat); s.luat.buoc = dt => b0(dt * NHANH * toc); capNhat(); requestAnimationFrame(() => goc.classList.add('xong')); if (S.mo) doiCach(true, !yen); requestAnimationFrame(vong);
    });
    return { mo: id => mo(id, 1), mo3d, dat(d) { D = d; capNhat(); }, _xem: () => ({ g, S, SAN }), _nhay: nhay };
  };
})();
