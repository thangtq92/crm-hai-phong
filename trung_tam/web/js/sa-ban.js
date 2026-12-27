'use strict';
/* Sa bàn điều hành ở đầu màn Sức khỏe hệ thống. Tải khi mở màn (suc-khoe.js), vẽ bằng sa-ban-ve.js, đồng hồ và dòng sự kiện ở sa-ban-so.js.
   Mỗi chấm chạy là lượt gọi có thật của 5 giây vừa qua, phát lại: đông thì dày, trả lời lâu thì chấm đi chậm, hỏng thì đỏ. Không có lượt thì không có chấm.
   Một bản duy nhất, màn vẽ lại mỗi phút thì chuyển nguyên sang nên hình không bị giật. */
window.SaBan = (() => {
  const YEN = 10, DONG = 120, NHIP = 5000, bac = { nguy: 0, canh: 1, tot: 2, tat: 2 }; // dưới 10 lượt mỗi phút là đang yên
  const it = matchMedia('(prefers-reduced-motion: reduce)');
  let el, ban, ve_, so_, d = null, kiem = [], tieu = ['tot', '', ''], nut = [], datMay = null, datApi = null, oCu = 0, moc = {}, thay = false, vong = 0, hen = 0, cuoi = 0, mat = false, mo = '', gs = null;
  const chu = (n, s) => { s = String(s); if (!n) return; if (n.firstChild) { if (n.firstChild.data !== s) n.firstChild.data = s; } else n.append(s || '\u200b'); }; // chỉ đổi chữ, để phong-to.js khỏi phải quét lại màn
  const giay = ms => ms == null ? 'chưa có lượt' : `${(Math.max(10, ms) / 1000).toFixed(ms >= 1000 ? 1 : 2).replace('.', ',')} giây`;
  const cach = s => s == null ? '' : s < 60 ? 'vừa xong' : s < 3600 ? `${Math.floor(s / 60)} phút trước` : s < 172800 ? `${Math.floor(s / 3600)} giờ trước` : `${Math.floor(s / 86400)} ngày trước`;
  const tuoi = luc => luc ? Math.max(0, d.gio - luc) : null, tuChu = s => s ? Math.max(0, (new Date(d.luc) - new Date(s)) / 1000) : null;
  const byte = n => n >= 2 ** 30 ? (n / 2 ** 30).toFixed(1).replace('.', ',') + ' GB' : n >= 2 ** 20 ? fmt.so(Math.round(n / 2 ** 20)) + ' MB' : fmt.so(Math.ceil(n / 1024)) + ' KB';
  const pt = v => v == null ? '–' : `${Math.round(v)}%`;

  /* Mục kiểm nào nằm ở nút nào, để số việc ở đầu sa bàn khớp với nút đang sáng */
  const duAn = s => d.noi.find(n => n.ma !== 'trung-tam' && String(s).startsWith(n.ten + ' '))?.ma;
  const noiCua = k => /^Kết nối /.test(k.ten) ? 'api' : /^Dự án /.test(k.ten) && duAn(k.ct) ? duAn(k.ct) : /^(Sao lưu |Bản sao |Thử mở bản sao)/.test(k.ten) ? 'sao' : /^(Dữ liệu |Quyền đọc tệp)/.test(k.ten) ? 'kho' : /^(Dò mật khẩu|Gọi chức năng|Tài khoản )/.test(k.ten) ? 'nguoi'
    : /^Tốc độ /.test(k.ten) ? d.noi.find(n => 'Tốc độ ' + n.ten === k.ten && n.ma !== 'trung-tam')?.ma || 'may' : 'may';

  const noiApi = () => (d.api || []).filter(h => h.noi); // máy chủ đã xếp hệ thống xấu nhất lên đầu

  /* ---------- Từ số của máy chủ ra các nút ---------- */
  const dung = () => {
    const [tt, ...da] = d.noi, max = Math.max(60, ...da.map(n => n.phut)), kho = d.noi.filter(n => n.ghi), nang = Math.max(1, ...kho.map(n => n.db || 0)), sao = kho.map(n => tuoi(n.sao)), ghi = Math.max(0, ...kho.map(n => n.ghi)), saoMoi = Math.max(0, ...kho.map(n => n.sao || 0));
    const hanSao = s => s == null ? 'nguy' : s > 30 * 3600 ? 'nguy' : s > 27 * 3600 ? 'canh' : 'tot';
    const ds = [
      { k: 'may', loai: 'may', ten: 'Máy chủ, Trung tâm', muc: tt.muc, viec: tt.chu, song: !!tt.chu, dong: `CPU ${pt(d.may[0].so)}, RAM ${pt(d.may[1].so)}`, vong: d.may, phut: d.phut, byte: d.byte },
      ...da.map(n => ({ k: n.ma, loai: 'du_an', ten: n.ten, logo: n.logo, muc: n.muc, viec: n.chu, song: !!n.chu && n.muc !== 'tat', dong: n.muc === 'tat' ? '' : n.phut ? `${fmt.so(n.phut)} lượt/phút${n.ms == null || ban.clientWidth < 640 ? '' : ', ' + giay(n.ms)}` : ban.clientWidth < 640 ? 'Chưa có lượt' : 'Chưa có lượt gọi', cao: Math.min(1, n.phut / max), phut: n.phut, byte: n.byte, n })),
      { k: 'nguoi', loai: 'nguoi', ten: 'Người dùng', muc: 'tot', dong: d.nguoi == null ? 'Đang đếm' : d.nguoi ? `${fmt.so(d.nguoi)} người đang dùng` : 'Chưa có ai đang dùng', so: d.nguoi || 0, phut: d.phut, byte: d.byte },
      ...(noiApi().length ? [{ k: 'api', loai: 'api', ten: 'Kết nối API', muc: noiApi()[0].muc, viec: noiApi()[0].muc === 'tot' ? '' : `${noiApi()[0].ten}: ${noiApi()[0].chu.toLowerCase()}`, song: noiApi()[0].muc !== 'tot', he: noiApi().map(h => h.muc), dong: `${noiApi().length} hệ thống, ${cach(tuChu(noiApi().reduce((a, h) => h.luc > a ? h.luc : a, '')) ?? 0)}`, phut: 0, byte: 0 }] : []),
      { k: 'kho', loai: 'kho', ten: 'Kho dữ liệu', muc: 'tot', dong: kho.length ? `Ghi ${cach(tuoi(ghi))}` : 'Đang đọc', tang: kho.map(n => n.db ? n.db / nang : .4), phut: 0, byte: 0 },
      { k: 'sao', loai: 'sao', ten: 'Bản sao lưu', muc: kho.length ? sao.map(hanSao).reduce((a, m) => bac[m] < bac[a] ? m : a, 'tot') : 'tot', dong: !kho.length ? 'Đang đọc' : saoMoi ? `Mới nhất ${cach(tuoi(saoMoi))}` : 'Chưa có bản nào', tang: sao.map(hanSao), phut: 0, byte: 0 },
    ];
    /* Cảnh báo đang mở và mục kiểm chưa đạt gắn vào đúng nút. Cảnh báo là chuyện đang xảy ra nên nút có vòng báo */
    for (const o of ds) {
      const cb = d.cb.filter(c => (duAn(c.tieu) || c.nut) === o.k), km = kiem.filter(k => k.muc !== 'tot' && noiCua(k) === o.k && !cb.some(c => c.tieu.startsWith(k.ten) || k.ten === 'Dự án đang chạy' && c.tieu.endsWith('đang không chạy'))).sort((a, b) => bac[a.muc] - bac[b.muc]);
      o.kiem = km; o.cb = cb; for (const x of [...cb, ...km]) if (bac[x.muc] < bac[o.muc] || o.muc === 'tat') { if (o.muc !== 'tat') o.muc = x.muc; }
      if (!o.viec) { const so = d.may[['CPU', 'RAM', 'Ổ đĩa'].indexOf(km[0]?.ten)]?.so, x = cb[0]?.tieu.replace(/ máy chủ (đang|đã) dùng \d+%$/, ' đang cao') || (so == null ? km[0]?.ten : `${km[0].ten} đã dùng ${pt(so)}`); if (x) o.viec = x + (cb.length + km.length > 1 ? ` và ${cb.length + km.length - 1} mục nữa` : ''); }
      o.goi = !mat && (o.muc === 'nguy' || o.muc === 'canh' && (o.song || cb.length > 0)); if (mat) { o.muc = 'tat'; o.goi = false; o.viec = ''; }
    }
    return ds;
  };

  /* ---------- Xếp chỗ: rộng thì vòng quanh máy chủ, hẹp thì ba hàng ---------- */
  const xep = () => {
    const c = $('canvas', ban), W = c.clientWidth, H = c.clientHeight; if (!W || !nut.length) return;
    const hep = W < 640, dau = nut.slice(1).filter(o => o.loai === 'du_an'), duoi = ['nguoi', 'api', 'kho', 'sao'].map(k => nut.find(o => o.k === k)).filter(Boolean), S = hep ? Math.max(.5, Math.min(.62, W / 620)) : Math.max(.7, Math.min(1.75, W / 960, H / 520));
    const rai = (ds, a, b, x) => ds.forEach((o, i) => { const t = ds.length > 1 ? i / (ds.length - 1) : .5; x(o, a + (b - a) * t, t); });
    Object.assign(nut[0], { x: W / 2, y: hep ? H * .47 : H * .535 }); const l = nut[0];
    if (hep) { const le = Math.max(48, W / 8); ban.style.setProperty('--nhan', `${Math.floor(Math.min(170, W / Math.max(dau.length, duoi.length)) - 6)}px`); rai(dau, dau.length > 3 ? le : W / 6, dau.length > 3 ? W - le : W * 5 / 6, (o, x) => { o.x = x; o.y = H * .165; }); rai(duoi, le, W - le, (o, x) => { o.x = x; o.y = H * .8; }); if (dau.length === 1) dau[0].x = W / 2; }
    else { const rx = Math.min(W * .4, H * 1.02), ry = H * .3; rai(dau, 204, 336, (o, g) => { const a = g * Math.PI / 180; o.x = l.x + rx * Math.cos(a); o.y = l.y + ry * Math.sin(a); }); rai(duoi, 156, 24, (o, g) => { const a = (g === 90 ? 58 : g) * Math.PI / 180; /* ngay dưới máy chủ là nhãn của nó, đứng đó thì bị che */ o.x = l.x + rx * Math.cos(a); o.y = l.y + ry * .96 * Math.sin(a); }); }
    const day = b => b ? Math.min(1, Math.log2(1 + b / 20000) / 9) : 0; // 20 KB mỗi phút là mảnh, 10 MB là dày nhất
    const canh = nut.slice(1).map(o => ({ tu: o.k === 'sao' ? 'kho' : 'may', den: o.k, muc: mat || o.muc === 'tat' ? 'tat' : o.goi ? o.muc : 'tot', day: day(o.byte), nguoc: o.k === 'nguoi' || o.k === 'api', tinh: Math.min(10, Math.ceil(o.phut / 12)) }));
    ve_.dat({ S, nut, canh, vong: d.vong, quay: mat ? 0 : d.phut / 90, mat });
    if (gs?.[0] !== W || gs?.[1] !== H || gs[2] !== S) { gs = [W, H, S]; ban.style.setProperty('--s', S.toFixed(3)); ve_.co(W, H); }
    for (const o of nut) { const e = $(`[data-k="${o.k}"]`, ban); if (!e) continue; const nua = e.offsetWidth / 2 + 3; e.style.left = Math.max(nua, Math.min(W - nua, o.x)) + 'px'; e.style.top = o.y + (o.k === 'may' ? 74 : 21) * S + 'px'; }
  };

  /* ---------- Chữ trên sa bàn ---------- */
  const veChu = () => {
    const khoa = nut.map(o => o.k).join();
    if (ban.dataset.khoa !== khoa) {
      ban.dataset.khoa = khoa; ve($('.sb-nhan-ds', ban), nut.map(o => html`<button type="button" class="sb-nhan" data-k="${o.k}"><b>${o.logo ? html`<img src="${o.logo}" alt="">` : ''}<span>${o.ten}</span></b><small class="so">${o.dong || ' '}</small><em>${o.viec || ' '}</em></button>`)); gs = null;
    }
    for (const o of nut) { const e = $(`[data-k="${o.k}"]`, ban); e.className = `sb-nhan ${o.muc}${o.k === mo ? ' chon' : ''}`; chu($('small', e), mat ? 'Chưa rõ' : o.dong); $('small', e).hidden = !mat && !o.dong; chu($('em', e), o.viec || ''); $('em', e).hidden = !o.viec; }
    const dem = d.phut, nhip = mat ? 'Mất kết nối' : dem < YEN ? 'Đang yên' : dem < DONG ? 'Hoạt động đều' : 'Đang đông', n = $('.sb-nhip', ban);
    n.className = `sb-nhip ${mat ? 'nguy' : dem < YEN ? 'yen' : 'chay'}`; so_.so($('b', n), mat ? null : dem); chu($('span', n), nhip);
    const h = $('.sb-dau', ban), m = mat ? 'tat' : tieu[0]; if (h.dataset.m !== m) { h.dataset.m = m; h.className = `sb-dau ${m}`; ve($('i', h), icon(m === 'tot' ? 'xong' : 'canh')); }
    chu($('h2', h), mat ? 'Mất kết nối với máy chủ' : tieu[1]); chu($('p', h), mat ? `Số trên sa bàn dừng lúc ${d.luc.slice(11, 16)}` : tieu[2]);
  };

  /* ---------- Bấm vào nút: số của nút và đường sang nơi xử lý ---------- */
  const veThe = () => {
    const e = $('.sb-the', el), o = nut.find(x => x.k === mo); e.hidden = !o; if (!o) return;
    const n = o.n, tt = d.noi[0], kho = d.noi.filter(x => x.ghi), chan = d.vong.reduce((a, r) => a + r[2], 0), dong = {
      may: [['CPU', pt(d.may[0].so)], ['RAM', pt(d.may[1].so)], ['Ổ đĩa', pt(d.may[2].so)], ['Trung tâm trả lời', giay(tt.ms)], ['Mọi nơi, một phút qua', `${fmt.so(d.phut)} lượt`], ['Đã gửi đi', byte(d.byte) + ' trong một phút']],
      nguoi: [['Đang dùng', d.nguoi == null ? 'Đang đếm' : `${d.nguoi} người`], ...d.noi.filter(x => x.nguoi).map(x => [x.ten, `${x.nguoi} người`]), ['Bị từ chối, 5 phút qua', `${fmt.so(chan)} lượt`]],
      api: noiApi().map(h => [h.ten, h.muc === 'tot' ? cach(tuChu(h.luc)) || 'Chưa có lượt nào' : h.chu]),
      kho: kho.map(x => [x.ten, `${x.db ? byte(x.db) + ', ' : ''}ghi ${cach(tuoi(x.ghi))}`]), sao: kho.map(x => [x.ten, x.sao ? `${cach(tuoi(x.sao))}${x.sao_byte ? ', ' + byte(x.sao_byte) : ''}` : 'Chưa có bản nào']),
    }[o.k] || [['Một phút qua', `${fmt.so(n.phut)} lượt`], ['Năm phút qua', `${fmt.so(n.nam)} lượt`], ['Thường trả lời', giay(n.ms)], ['Lượt hỏng, một phút qua', fmt.so(n.hong)], ['Đang dùng', `${n.nguoi} người`], ['Đã gửi đi', byte(n.byte) + ' trong một phút']];
    const sang = { may: [['', 'Xem máy chủ', 'may']], nguoi: d.chu ? [['#nhat-ky', 'Xem ai đang dùng']] : [], api: [['', 'Xem từng kết nối', 'api']], kho: d.chu ? [['', 'Xem chỗ đã dùng', 'nang']] : [], sao: [['', 'Xem các mục đã kiểm', 'du_lieu']] }[o.k] || (d.chu ? [['#du-an', 'Mở mục Dự án'], [`/${o.k}/`, `Vào ${o.ten}`], ...(n.hong ? [['#so-loi', 'Mở Sổ lỗi']] : [])] : []);
    const viec = [...o.cb.map(c => ({ muc: c.muc, ten: c.tieu, lam: `Từ ${c.mo.slice(11, 16)} ${fmt.ngayNgan(c.mo)}` })), ...o.kiem.map(k => ({ ...k, lam: k.lam || k.ct }))].slice(0, 4);
    ve(e, html`<header><h3>${o.ten}</h3><button type="button" class="nut-icon" data-dong-the aria-label="Đóng">${icon('dong')}</button></header><dl>${dong.map(([a, b]) => html`<div><dt>${a}</dt><dd class="so">${b}</dd></div>`)}</dl>
      ${viec.length ? html`<ul>${viec.map(v => html`<li class="${v.muc}"><b>${v.ten}</b><small>${v.lam}</small>${v.man ? html`<a href="#${v.man}">Mở</a>` : ''}</li>`)}</ul>` : ''}${sang.length ? html`<footer>${sang.map(([h, t, toi]) => h ? html`<a class="nut be" href="${h}">${t}</a>` : html`<button type="button" class="nut be" data-toi="${toi}">${t}</button>`)}</footer>` : ''}`);
  };
  const chon = k => { mo = mo === k ? '' : k; veChu(); veThe(); };

  /* ---------- Nhận số mới: chia lượt của từng ô 5 giây thành chấm, rải đều trong 5 giây tới ---------- */
  const tha = () => {
    const nay = performance.now(), dau = d.o - 2; let k = 1;
    const o = d.noi.map(n => n.o.map((r, i) => ({ r, i: dau + i })).filter(x => oCu && x.i > oCu)), tong = o.flat().reduce((a, x) => a + x.r[0], 0);
    if (it.matches || !tong && !oCu) { oCu = d.o; return; }
    k = Math.max(1, Math.ceil(tong / 60)); $('[data-chuthich]', el).hidden = false; chu($('[data-chuthich]', el), k > 1 ? `Mỗi chấm là ${k} lượt gọi thật` : 'Mỗi chấm là một lượt gọi thật');
    o.forEach((ds, j) => { const n = d.noi[j]; for (const { r } of ds) {
      const so = Math.ceil(r[0] / k), ms = r[4] ? r[5] / r[4] : 40, lau = 1300 + 1100 * Math.log10(1 + ms / 30), co_ = 3.5 + Math.min(2.4, Math.log2(1 + r[3] / r[0] / 4000) / 2.5), hong = Math.ceil(r[1] / k);
      for (let i = 0; i < so; i++) { const luc = nay + (i + (j * .37) % 1) / so * NHIP, c = { muc: i < hong ? 'nguy' : ms > d.cham ? 'canh' : 'tot', co: co_, lau }; ve_.tha('nguoi', { ...c, dau: luc, nguoc: true }); if (n.ma !== 'trung-tam') ve_.tha(n.ma, { ...c, dau: luc + lau }); }
    } });
    oCu = d.o;
    /* Kho vừa ghi, vừa có bản sao, vừa lấy đơn POS: mỗi lần thật thả một loạt nhỏ */
    const moi = (khoa, v, f) => { if (v && moc[khoa] && moc[khoa] !== v) f(); moc[khoa] = v || moc[khoa]; }, loat = (den, so, them) => { for (let i = 0; i < so; i++) ve_.tha(den, { muc: 'tot', co: 4.2, lau: 1600, dau: nay + i * 260, ...them }); };
    for (const n of d.noi) { moi('g' + n.ma, n.ghi, () => loat('kho', 1, { dau: nay + 300 + d.noi.indexOf(n) * 500 })); moi('s' + n.ma, n.sao, () => loat('sao', 6)); } 
    /* Mỗi hệ thống bên ngoài: số lượt CRM vừa gọi thêm, hỏng thì đỏ */
    for (const h of noiApi()) { const them = h.tong - (moc['a' + h.ma] ?? h.tong), xau = h.hong > (moc['x' + h.ma] ?? h.hong); moc['a' + h.ma] = h.tong; moc['x' + h.ma] = h.hong; if (them > 0) loat('api', Math.min(6, them), { nguoc: true, muc: xau ? 'nguy' : 'tot' }); }
  };
  const lai = () => { if (!d) return; nut = dung(); veChu(); xep(); so_.dat(d, mat); if (!mat) { datMay?.(d.may); datApi?.(d); } if (mo && !$('.sb-the:hover, .sb-the:focus-within', el)) veThe(); if (!vong) khungTinh(); };
  const hoi = async () => {
    clearTimeout(hen); if (!hienRa()) return;
    try { const moi = await api._goi('/tt/api/suc-khoe/nhip'); mat = false; d = moi; lai(); tha(); chay(); } catch (e) { if (e.ma === 401) return; if (!mat && d) { mat = true; lai(); } }
    clearTimeout(hen); hen = setTimeout(hoi, mat || mangYeu() ? 15000 : d?.nguoi == null ? 1200 : NHIP);
  };

  /* ---------- Vòng vẽ: tối đa 30 hình mỗi giây, đang yên 12 hình, khuất hay ẩn thẻ thì dừng hẳn ---------- */
  const hienRa = () => el?.isConnected && !document.hidden && thay;
  const khungTinh = () => { ve_.khung(performance.now(), it.matches); };
  const buoc = t => { vong = 0; if (!hienRa() || it.matches) return; if (t - cuoi > (ve_.dangChay() ? 31 : 80)) { cuoi = t; ve_.khung(t, false); } vong = requestAnimationFrame(buoc); };
  const chay = () => { if (!vong && hienRa()) { if (it.matches) khungTinh(); else vong = requestAnimationFrame(buoc); } };
  const day = () => { if (!hienRa()) return; chay(); if (Date.now() - (d ? d.gio * 1000 : 0) > NHIP - 500) hoi(); else { clearTimeout(hen); hen = setTimeout(hoi, NHIP); } };

  const tao = () => {
    el = document.createElement('section'); el.className = 'sb'; el.dataset.khongPhong = ''; el.setAttribute('aria-label', 'Sa bàn điều hành');
    ve(el, html`<div class="sb-ban"><canvas aria-hidden="true"></canvas><div class="sb-dau"><i></i><div><h2></h2><p></p></div></div><p class="sb-nhip" title="Lượt gọi trong một phút qua, không tính ảnh và tệp giao diện"><b class="so"></b><small>lượt mỗi phút</small><span></span></p>
      <div class="sb-nhan-ds"></div><p class="sb-chu"><span data-chuthich hidden></span><span>Chấm đi chậm là trả lời lâu</span><span>Vòng quanh máy chủ là 5 phút qua</span></p></div><div class="sb-phai"></div><aside class="sb-the" hidden></aside>`);
    ban = $('.sb-ban', el); ve_ = SaBanVe($('canvas', el)); so_ = SaBanSo($('.sb-phai', el), { chu, giay, cach, it });
    on(el, 'click', '[data-k]', b => chon(b.dataset.k)); on(el, 'click', '[data-dong-the]', () => chon(mo));
    on(el, 'click', '[data-toi]', b => { const e = $(`[data-sk-noi="${b.dataset.toi}"]`); if (!e) return; const g = e.closest('details'); if (g) g.open = true; e.scrollIntoView({ behavior: it.matches ? 'auto' : 'smooth', block: 'center' }); });
    new IntersectionObserver(ds => { thay = ds.at(-1).isIntersecting; day(); }).observe(ban); new ResizeObserver(() => { if (d) { xep(); if (!vong) khungTinh(); } }).observe(ban);
    document.addEventListener('visibilitychange', day); it.addEventListener('change', () => { cancelAnimationFrame(vong); vong = 0; if (d) { xep(); chay(); } });
  };
  return {
    /* Đặt sa bàn vào host. x = {kiem: các mục kiểm, tieu: [mức, câu chính, câu phụ], may: hàm nhận CPU, RAM, ổ đĩa mỗi lần có số mới, api: hàm nhận cả nhịp để vẽ khung kết nối} */
    gan(host, x) { if (!el) tao(); kiem = x.kiem; tieu = x.tieu; datMay = x.may; datApi = x.api; host.append(el); if (d) lai(); setTimeout(() => { thay = ban.getBoundingClientRect().bottom > 0 && ban.getBoundingClientRect().top < innerHeight; day(); }, 50); },
    soDo: () => { const s = ve_.sd, m = [...s.mau].sort((a, b) => a - b); return { khung: s.khung, tb: s.tong / s.khung, p95: m[Math.floor(m.length * .95)], max: s.max, nac: ve_.nac(), dangChay: !!vong }; },
  };
})();
