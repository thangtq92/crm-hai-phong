'use strict';
/* Chat nội bộ: màn chính. Danh sách bên trái, cuộc trò chuyện ở giữa, chủ đề bên phải. Dữ liệu luôn mới nhờ NB.nghe nên mở lại màn là thấy ngay.
   Đường dẫn: #chat-nb?p=<cuộc trò chuyện>&tin=<nhảy tới tin>&cd=<tin gốc của chủ đề>, hoặc ?x=cd|viec|tb */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V, goi = NB.goi;
  let goc = null, taiDau = null, o1 = null, o2 = null, dinh1 = true, moiTu = 0, chuaLuc = 0, nhay = 0, dangTai = false, xx = '', cua = 'toi', trangX = 1, choNap = null;
  const choGui = NB.L.cho, hung = new Set(), dangLay = new Map(); /* tin của mình đang gửi hoặc gửi hỏng, theo khóa; các lượt đang tải tin cần hứng thêm tin vừa tới; phòng đang tải trang đầu */
  const MO = 40, HIEN = 160, GIU_PHONG = 14, GIU_TIN = 1000; /* vẽ 40 tin khi mở, nhiều nhất chừng 160 tin trên trang; nhớ sẵn 14 phòng */
  const G = s => $(s, goc), hienMan = () => !!goc?.isConnected && !document.hidden, saukhi = fn => setTimeout(fn), chinh = t => !t.goc_id || t.ca_nhom, so = t => typeof t.id === 'number';
  const loi = e => App.toast(e.message, 'loi');

  /* ---------- Dữ liệu ---------- */
  /* Lần đầu: nhận lượt hỏi đã gửi đi cùng lúc với tải tệp (NB.som), kèm các tin đã tới trong lúc chờ */
  const hoiDau = () => { const s = NB.som; s?.thoi(); choNap = s ? s.cho : []; return s ? s.hoi : goi('phong'); };
  const napDau = () => taiDau ||= hoiDau().then(r => { S.toi = r.toi; S.nhanh = r.nhanh; S.ht = r.ht; S.da = r.da; S.daAi = r.da_ai; S.khen = r.khen; S.nv++; S.nguoi = new Map(r.nguoi.map(n => [n.id, n])); S.phong = new Map(r.phong.map(p => [p.id, p])); NB.on = new Set(r.on); NB.datSo(r.so); NB.tuMoc(r.stt); const c = choNap || []; choNap = null; c.filter(x => x.stt > r.stt && !x.lai).forEach(nhanDot); NB.L.napCho(); }).catch(e => { taiDau = null; choNap = null; throw e; });
  /* Ghép tin mới hoặc vừa đổi vào danh sách đang cầm: trùng mã hoặc trùng khóa gửi thì thay chỗ, chưa có thì thêm vào cuối (trước các tin đang gửi) */
  const ghep = (ds, t) => {
    const k = ds.findIndex(x => x.id === t.id || t.khoa && x.khoa === t.khoa && x.tk_id === t.tk_id); if (k >= 0) { if (ds[k].stt > t.stt) return; /* bản đang cầm mới hơn */ if (ds[k].khoa) t.khoa = ds[k].khoa; ds[k] = t; return; }
    let i = ds.length; while (i && ds[i - 1].id > t.id) i--; ds.splice(i, 0, t);
  };
  const daToi = t => { if (t.khoa && t.tk_id === S.toi) NB.L.xong(t.khoa); };
  const nhan1 = t => {
    const d = S.tin.get(t.p), c = S.cd.get(t.goc_id || t.id); daToi(t);
    if (t.xoa) for (const x of [...d?.ds || [], ...c?.ds || []]) if (x.trich?.id === t.id && !x.trich.xoa) { x.trich = { id: t.id, tk_id: t.tk_id, xoa: 1 }; x._s = (x._s || 0) + 1; } /* tin gốc bị thu hồi: đoạn trích cũng mất chữ */
    if (t.an) { if (d) d.ds = d.ds.filter(x => x.id !== t.id); if (c) c.goc.id === t.id ? c.goc = t : c.ds = c.ds.filter(x => x.id !== t.id); S.chon?.ids.delete(t.id); return NB.veChon(); } /* đã xóa ở phía mình, có khi từ máy khác */
    if (d && chinh(t) && (d.ds.some(x => x.id === t.id) || !d.sau && (!d.ds.length || t.id > d.ds[0].id || !d.truoc))) ghep(d.ds, t);
    if (c) { if (c.goc.id !== t.id) ghep(c.ds, t); else if (!(c.goc.stt > t.stt)) c.goc = t; }
  };
  /* Tải một đoạn tin hay một chủ đề. Tin về bằng đường chờ trong lúc tải được giữ lại, ghi xong thì ghép vào, để không sót */
  const tai = async (duong, ghi) => { const moi = []; hung.add(moi); try { const r = await goi(duong); r.ds.forEach(daToi); if (ghi(r) !== false) moi.forEach(nhan1); return r; } finally { hung.delete(moi); } };
  const taiTin = (pid, them = '') => tai(`tin?p=${pid}${them}`, r => { S.tin.set(pid, r); });
  /* Trang đầu của một phòng: đang tải sẵn thì chờ chung lượt đó */
  const layPhong = (pid, san) => { if (!dangLay.has(pid)) dangLay.set(pid, taiTin(pid, san ? '&truoc_nap=1' : '').finally(() => dangLay.delete(pid))); return dangLay.get(pid); };
  const taiSan = pid => { if (pid && !S.tin.has(pid) && S.phong.has(pid) && !mangYeu()) layPhong(pid, true).catch(() => { }); };
  /* Rời phòng thì chỉ giữ đoạn cuối; quá 14 phòng thì bỏ phòng lâu không mở */
  const donPhong = pid => {
    const cu = S.tin.get(S.p); if (cu && S.p !== pid) { if (cu.sau) S.tin.delete(S.p); else { if (cu.ds.length > 80) { cu.ds.splice(0, cu.ds.length - 80); cu.truoc = true; } cu.a = cu.b = 0; } }
    const d = S.tin.get(pid); if (d) { S.tin.delete(pid); S.tin.set(pid, d); } for (const k of S.tin.keys()) if (S.tin.size > GIU_PHONG && k !== pid && k !== S.p) S.tin.delete(k);
  };
  const taiCd = id => tai('chu-de?goc=' + id, r => { S.cd.set(r.goc.id, r); });
  const dangGui = (pid, goc_) => [...choGui.values()].filter(t => t.p === pid && (goc_ ? t.goc_id === goc_ : chinh(t)));
  NB.nhanTin = (ds, ve_ = true) => {
    for (const h of hung) h.push(...ds);
    ds.forEach(nhan1);
    if (ve_) { veTin(); veCd(); }
  };
  const nhanDot = r => {
    choNap?.push(r); if (!S.toi) return;
    if (r.lai) { taiDau = null; S.tin.clear(); S.cd.clear(); return void napDau().then(() => { if (hienMan()) ap(docHash(), true); else NB.veDs(); }).catch(() => { }); }
    for (const [i, ten] of Object.entries(r.ten || {})) if (!S.nguoi.has(+i)) { S.nv++; S.nguoi.set(+i, { id: +i, ten }); }
    for (const p of r.phong || []) { if (p.tv.some(v => !S.nguoi.has(v[0]))) { taiDau = null; napDau().then(NB.veDs).catch(() => { }); } S.phong.set(p.id, p); }
    for (const i of r.ra || []) { S.phong.delete(i); S.tin.delete(i); if (S.p === i && goc?.isConnected) { App.toast('Bạn không còn ở trong cuộc trò chuyện này'); den({}); } }
    if (r.tin) NB.nhanTin(r.tin, false);
    if (!goc?.isConnected) return;
    if (r.phong || r.ra || r.tin) { NB.veDs(); vePhongDau(); veTin(); veCd(); if (['cd', 'viec'].includes(xx) && r.tin) veXem(true); } else { NB.veOn(); vePhongDau(); }
    xemRoi(); xemCd();
  };
  NB.nghe.add(nhanDot);
  NB.L.datVe(() => { veTin(); veCd(); });
  NB.dangXem = t => hienMan() && S.p === t.p && (chinh(t) || S.goc === t.goc_id);

  /* ---------- Đường dẫn ---------- */
  const docHash = () => Object.fromEntries(new URLSearchParams(location.hash.split('?')[1]));
  const den = NB.den = ({ p, tin, cd, x } = {}) => {
    const k = new URLSearchParams(Object.entries({ x, p, tin, cd }).filter(e => e[1])).toString(), h = '#chat-nb' + (k ? '?' + k : '');
    if (App.hien !== NB.MAN || !goc?.isConnected) return App.diToi(NB.MAN, Object.fromEntries(new URLSearchParams(k)));
    /* Điện thoại: đi sâu thêm một lớp thì thêm một mục lịch sử, để nút Lùi của máy quay ra đúng từng lớp. Máy tính: thay tại chỗ */
    const sau = o => (o.p || o.x ? 1 : 0) + (o.cd ? 1 : 0);
    if (location.hash !== h) dienThoai() && sau({ p, x, cd }) > sau(docHash()) ? history.pushState({ nb: 1 }, '', h) : history.replaceState(history.state, '', h);
    ap({ p, tin, cd, x });
  };
  const lui = () => { if (history.state?.nb) return history.back(); const c = docHash(); den(c.cd ? { p: c.p } : {}); };
  /* Phòng mở được ở đây: mình còn ở trong đó và phòng thuộc dự án đang mở. Phòng khác thì khung giữa chỉ có câu báo, không có chỗ để vẽ tin */
  const moDuoc = pid => { const p = S.phong.get(pid); return !!p && NB.trong(p); };
  const ap = (c, lai) => {
    const p = +c.p || 0, duoc = moDuoc(p), x = ['cd', 'viec', 'tb'].includes(c.x) ? c.x : '';
    if (p !== S.p || (+c.cd || 0) !== S.goc) NB.thoiChon();
    const doiPhong = lai || p !== S.p || x !== xx || duoc && !G('[data-tins]'); if (doiPhong) donPhong(p); S.p = p; xx = x; goc.classList.toggle('vua-lui', goc.classList.contains('mo-p') && !p && !x); goc.classList.toggle('mo-p', !!(p || x));
    if (doiPhong) { o1 = null; if (p) moPhong(p, +c.tin); else x ? veXem() : veTrong(); } else if (duoc && +c.tin) nhayToi(+c.tin); else if (duoc) saukhi(() => { if (dinh1) cuoi1(); });
    moCd(duoc ? +c.cd || 0 : 0); NB.veDs();
  };

  /* ---------- Cuộc trò chuyện ---------- */
  const veTrong = () => { S.p = 0; ve(G('[data-giua]'), html`<div class="cnb-trong">${icon('chat')}<b>Chọn một cuộc trò chuyện để bắt đầu</b><p>Nhắn riêng từng người, lập nhóm theo dự án, giao việc có hạn ngay trong chat.</p><div class="nhom-nut"><button type="button" class="nut chinh" data-tao>${icon('them')}Tạo nhóm</button><button type="button" class="nut" data-rieng>Nhắn riêng</button></div></div>`); };
  const dauPhong = p => { const k = V.kia(p), on_ = p.tv.filter(v => NB.on.has(v[0])).length; return html`<button type="button" class="nut-icon cnb-lui" data-lui aria-label="Quay lại danh sách">${icon('trai')}</button><button type="button" class="cnb-dau-ten" data-tt>${V.ddPhong(p)}<span><b>${V.tenPhong(p)}</b><small class="${NB.aiSoan(p.id) ? 'soan' : ''}">${NB.aiSoan(p.id) || (p.kieu === 'nhom' ? `${V.demTv(p)}, ${on_} đang mở CRM` : k === S.toi ? 'Chỉ mình bạn thấy' : NB.on.has(k) ? 'Đang mở CRM' : V.ng(k).phong || 'Chưa mở CRM')}</small></span></button>${p.ngoai ? V.nhanNgoai(p) : ''}
    <button type="button" class="nut-icon" data-tim-trong title="Tìm trong cuộc trò chuyện này" aria-label="Tìm trong cuộc trò chuyện này">${icon('tim')}</button><button type="button" class="nut-icon" data-tt title="Thông tin" aria-label="Thông tin cuộc trò chuyện">${icon('ba_cham')}</button>`; };
  const vePhongDau = NB.vePhong = () => { const p = S.phong.get(S.p), h = goc && G('[data-phong-dau]'); if (p && h) { const s = String(dauPhong(p)); if (h._s !== s) { ve(h, dauPhong(p)); h._s = s; } const g = G('[data-ghim-tin]'), m = String(NB.veGhim(p)); if (g && g._s !== m) { ve(g, NB.veGhim(p)); g._s = m; } } };
  const cuoi1 = NB.xuongCuoi = () => { const c = G('[data-cuon]'), d = S.tin.get(S.p); if (d && !d.sau && d.b) { datCua(d, d.ds.length - MO, d.ds.length); dinh1 = true; veTin(); } if (c) { c.scrollTop = c.scrollHeight; dinh1 = true; nutXuong(); xemRoi(); } };
  const nutXuong = () => { const b = G('[data-xuong]'), n = S.phong.get(S.p)?.chua || 0; if (!b) return; b.hidden = dinh1; b.classList.toggle('moi', !!n); const e = $('span', b), c = n ? `${n > 99 ? '99+' : n} tin mới` : ''; if (e.textContent !== c) e.textContent = c; };
  /* Phần tin đang vẽ: d.a mã tin đầu, d.b mã tin cuối (0: tới hết) */
  const viTri = d => { let i = d.a ? d.ds.findIndex(t => so(t) && t.id >= d.a) : 0; const j = d.b ? d.ds.findLastIndex(t => t.id <= d.b) + 1 : d.ds.length; return [Math.max(0, i), j || d.ds.length]; };
  const datCua = (d, i, j) => { i = Math.max(0, i); d.a = i ? d.ds[i].id : 0; d.b = j >= d.ds.length ? 0 : d.ds[j - 1].id; };
  /* Vẽ lại mà giữ nguyên chỗ đang đọc: nhớ một dòng đang nhìn thấy, vẽ xong kéo nó về đúng chỗ cũ */
  const giuCho = fn => {
    const c = G('[data-cuon]'), o = G('[data-tins]'), m = c && [...o.children].find(e => e.classList.contains('cnb-tin') && e.offsetTop + e.offsetHeight > c.scrollTop), k = m?._k, y = m?.getBoundingClientRect().top;
    fn(); const e = k && [...o.children].find(x => x._k === k); if (e) { const l = e.getBoundingClientRect().top - y; if (Math.abs(l) > .5) c.scrollTop += l; }
  };
  /* Cuộn tới gần đầu hoặc cuối phần đang vẽ: vẽ thêm từ phần đã có, sắp hết thì tải trước từ máy chủ */
  const truot = pid => {
    const d = S.tin.get(pid), c = G('[data-cuon]'); if (!d || S.p !== pid || !c?.isConnected) return; const [i, j] = viTri(d), n = d.ds.length;
    if (c.scrollTop < 700) { if (i > 0) { const k = Math.max(0, i - MO); datCua(d, k, Math.min(j, k + HIEN)); dinh1 = dinh1 && !d.b; giuCho(veTin); } if (i <= MO && d.truoc) themTin(pid, 'truoc'); }
    else if (c.scrollHeight - c.scrollTop - c.clientHeight < 700 && (d.b || d.sau)) { if (j < n) { const k = Math.min(n, j + MO); datCua(d, Math.max(i, k - HIEN), k); giuCho(veTin); } if (n - j <= MO && d.sau) themTin(pid, 'sau'); }
  };
  /* Mở phòng: vẽ 40 tin cuối, lùi thêm để vạch Tin chưa đọc nằm trong phần vẽ */
  const cuaDau = pid => { const d = S.tin.get(pid), n = d.ds.length, v = moiTu ? d.ds.findIndex(t => so(t) && t.id > moiTu) : -1; datCua(d, Math.min(n - MO, v < 0 ? n : v - 8), n); };
  /* Nhiều tin chưa đọc hơn số đang có: nút nhảy tới tin chưa đọc đầu tiên */
  const nutLen = () => { const b = G('[data-len]'), d = S.tin.get(S.p); if (!b) return; const n = chuaLuc; b.hidden = !(moiTu && n > 0 && d?.truoc && d.ds.find(so)?.id > moiTu); if (!b.hidden) ve(b, html`${icon('xuong')}${n > 99 ? '99+' : n} tin chưa đọc`); };
  const toiChuaDoc = async () => { const pid = S.p, m = moiTu; if (!m) return; try { await tai(`tin?p=${pid}&quanh=${m}`, r => { S.tin.set(pid, r); }); if (S.p !== pid) return; dinh1 = false; veTin(); const v = G('.cnb-vach'), c = G('[data-cuon]'); if (v) c.scrollTop = Math.max(0, v.offsetTop - 70); nutXuong(); } catch (e) { loi(e); } };
  const moPhong = async (pid, tin) => {
    let p = S.phong.get(pid);
    if (p && !NB.trong(p)) { ve(G('[data-giua]'), html`<header class="cnb-dau"><button type="button" class="nut-icon cnb-lui" data-lui aria-label="Quay lại danh sách">${icon('trai')}</button></header>${trong('Nhóm này không thuộc dự án đang mở', 'Để không lộ việc giữa các dự án, nhóm chỉ mở được ở đúng dự án hoặc ở Trung tâm.', html`<button type="button" class="nut chinh" data-o-tt="${pid}">Mở ở Trung tâm</button>`)}`); return; }
    if (!p) { ve(G('[data-giua]'), html`<header class="cnb-dau"><button type="button" class="nut-icon cnb-lui" data-lui aria-label="Quay lại danh sách">${icon('trai')}</button></header>${trong('Không mở được cuộc trò chuyện này', 'Cuộc trò chuyện đã đóng, hoặc bạn không còn ở trong đó.')}`); return; }
    moiTu = p.chua ? p.doc_den || 1 : 0; /* phòng nhắn riêng chưa đọc lần nào: mốc 0 vẫn phải có vạch */ chuaLuc = p.chua; dinh1 = true; nhay = 0;
    ve(G('[data-giua]'), html`<header class="cnb-dau" data-phong-dau></header><div data-ghim-tin></div><div class="cnb-cuon" data-cuon tabindex="-1"><div class="cnb-dau-dong" data-dau-dong></div><div class="cnb-dong-tin" data-tins role="log" aria-label="Tin nhắn"></div></div><button type="button" class="cnb-len" data-len hidden></button><button type="button" class="cnb-xuong" data-xuong hidden aria-label="Xuống tin mới nhất">${icon('xuong')}<span></span></button><div data-soan></div>`); vePhongDau();
    const kia = V.kia(p), c = G('[data-cuon]');
    o1 = NB.soan(G('[data-soan]'), { ma: 'p' + pid, ai: () => S.phong.get(pid)?.tv.map(v => v[0]) || [], nhom: p.kieu === 'nhom', goi: camUng() ? 'Nhắn tin' : `Nhắn ${p.kieu === 'nhom' ? 'vào ' + p.ten : kia === S.toi ? 'cho chính mình' : 'cho ' + V.ten(kia)}`, ngung: p.kieu === 'rieng' && V.ng(kia).nghi ? 'Người này không còn dùng CRM nên không nhận được tin.' : '',
      gui: m => gui(pid, 0, m), sua: suaTin, suaCuoi: () => cuoiCuaToi(S.tin.get(pid)?.ds), go: () => NB.baoSoan(pid), viec: (nd, ai, xong) => NB.hopViec(S.phong.get(pid), nd, ai, xong) });
    let khungCho = 0; c.addEventListener('scroll', () => { if (khungCho) return; khungCho = requestAnimationFrame(() => { khungCho = 0; if (!c.isConnected) return; const d = S.tin.get(pid), cu = dinh1; dinh1 = c.scrollHeight - c.scrollTop - c.clientHeight < 60 && !d?.sau && !d?.b; if (cu !== dinh1) nutXuong(); if (dinh1) xemRoi(); truot(pid); }); }, { passive: true });
    new ResizeObserver(() => { if (dinh1 && c.isConnected) c.scrollTop = c.scrollHeight; }).observe(c);
    if (!tin && S.tin.get(pid)?.sau) S.tin.delete(pid); /* lần trước đang xem đoạn cũ: mở lại thì về tin mới nhất */
    if (tin) return nhayToi(tin);
    if (S.tin.has(pid)) { cuaDau(pid); veTin(); } else { ve(G('[data-dau-dong]'), html`<p class="mo cnb-khong">Đang tải tin</p>`); veTin(); try { await layPhong(pid); if (S.p !== pid) return; cuaDau(pid); veTin(); } catch (e) { if (S.p === pid) ve(G('[data-dau-dong]'), trong('Chưa tải được tin', e.message, html`<button type="button" class="nut" data-tai-tin>Thử lại</button>`)); return; } }
    saukhi(() => { if (S.p !== pid) return; const v = G('.cnb-vach'); if (v) { c.scrollTop = Math.max(0, v.offsetTop - 90); dinh1 = c.scrollHeight - c.scrollTop - c.clientHeight < 60; nutXuong(); xemRoi(); } else cuoi1(); nutLen(); o1?.nhin(); if (camUng() && !nho.lay('cnb-goi-y')) { nho.dat('cnb-goi-y', '1'); App.toast('Kéo tin sang phải để trả lời, chạm giữ để xem thêm lệnh', 'ok', { lau: 4000 }); } });
  };
  const themTin = async (pid, huong) => {
    const d = S.tin.get(pid); if (dangTai || !d) return; const cai = d.ds.filter(so), moc = huong === 'truoc' ? cai[0] : cai.at(-1); if (!moc) return;
    dangTai = true;
    try {
      await tai(`tin?p=${pid}&${huong}=${moc.id}`, r => {
        if (S.tin.get(pid) !== d) return false; const [i, j] = viTri(d), dau = d.ds[i], cuoi = d.ds[j - 1], co = new Set(d.ds.map(t => t.id)), them = r.ds.filter(t => !co.has(t.id));
        if (huong === 'truoc') { d.ds.unshift(...them); d.truoc = r.truoc; if (dau) d.a = dau.id; if (d.ds.length > GIU_TIN && d.ds.length - j - them.length > 200) { d.ds.length = Math.max(j + them.length + 100, 600); d.sau = true; } }
        else { d.ds.push(...them); d.sau = r.sau; if (cuoi) d.b = cuoi.id; if (d.ds.length > GIU_TIN && i > 200) { d.ds.splice(0, i - 100); d.truoc = true; } if (!d.sau && d.ds.at(-1) === cuoi) d.b = 0; }
      });
      if (S.tin.get(pid) === d && S.p === pid) { giuCho(veTin); nutLen(); saukhi(() => truot(pid)); }
    } catch (e) { loi(e); await new Promise(x => setTimeout(x, 3000)); } finally { dangTai = false; }
  };
  const nhayToi = async id => {
    const pid = S.p, thay = () => G(`[data-tins] [data-tin="${id}"]`), sang = () => saukhi(() => { const h = thay(); if (!h) return; h.scrollIntoView({ block: 'center' }); h.classList.remove('sang'); void h.offsetWidth; h.classList.add('sang'); dinh1 = false; nutXuong(); });
    const d = S.tin.get(pid), vt = d ? d.ds.findIndex(t => t.id === id) : -1; if (vt >= 0) { const [i, j] = viTri(d); if (vt < i || vt >= j) datCua(d, vt - 40, vt + 40); veTin(); return sang(); }
    try {
      const r = await tai(`tin?p=${pid}&quanh=${id}`, r => { if (!r.ds.some(t => t.id === id)) return false; S.tin.set(pid, r); }); if (S.p !== pid) return;
      if (r.ds.some(t => t.id === id)) { veTin(); return sang(); }
      const c = await taiCd(id); if (S.p !== pid) return; if (!S.tin.has(pid)) await layPhong(pid); veTin(); saukhi(cuoi1); nhay = id; den({ p: pid, cd: c.goc.id }); /* tin nằm trong một chủ đề */
    } catch (e) { loi(e); if (!S.tin.has(pid)) { await layPhong(pid).catch(() => { }); if (S.p !== pid) return; if (S.tin.has(pid)) { veTin(); saukhi(cuoi1); } else ve(G('[data-dau-dong]'), trong('Chưa tải được tin', e.message, html`<button type="button" class="nut" data-tai-tin>Thử lại</button>`)); } }
  };
  const veTin = () => {
    const p = S.phong.get(S.p), d = S.tin.get(S.p), o = goc && G('[data-tins]'), cho = p && o ? dangGui(p.id) : []; if (!p || !o) return;
    if (!d) return V.khop(o, V.dongTin(cho)); /* chưa tải được phòng mà đã gửi: vẫn thấy tin mình đang gửi */
    const c = G('[data-cuon]'); let [i, j] = viTri(d); if (dinh1 && !d.b && j - i > HIEN) { datCua(d, i = j - MO * 2, j); }
    const cat = !!d.b || d.sau, dau = i ? '' : d.truoc ? html`<p class="mo cnb-khong">Đang tải tin cũ hơn</p>` : html`<div class="cnb-mo-dau">${V.ddPhong(p, 'lon')}<b>${V.tenPhong(p)}</b><p class="mo">${p.kieu === 'nhom' ? p.mo_ta || 'Đây là lúc bắt đầu của nhóm.' : V.kia(p) === S.toi ? 'Chỗ ghi chú riêng, chỉ mình bạn thấy.' : 'Chỉ hai người thấy các tin ở đây.'}</p></div>`, od = G('[data-dau-dong]');
    if (od._s !== String(dau)) { ve(od, dau); od._s = String(dau); }
    V.khop(o, V.dongTin([...d.ds.slice(i, j), ...(cat ? [] : cho)], { doc: cat ? [] : p.tv, moiTu, rieng: p.kieu !== 'nhom' }));
    if (dinh1 && !cat) { c.scrollTop = c.scrollHeight; xemRoi(); } else nutXuong();
  };
  /* Đã xem: chỉ khi thật sự đang nhìn cuối cuộc trò chuyện */
  const xemRoi = tre(() => {
    const p = S.phong.get(S.p), d = S.tin.get(S.p), t = d?.ds.filter(so).at(-1); if (!p || !t || d.sau || d.b || !dinh1 || !hienMan() || !document.hasFocus() || t.id <= p.doc_den) return;
    const cu = [p.doc_den, p.chua, p.nhac]; p.doc_den = t.id; chuaLuc = 0; p.chua = p.nhac = 0; NB.veDs(); goi('xem', { p: p.id, den: t.id }).then(r => { NB.datSo(r.so); NB.veDs(); App.TB?.tai(); }).catch(() => { [p.doc_den, p.chua, p.nhac] = cu; NB.veDs(); }); /* chưa báo được: để lại số, lượt nhận tin sau báo lại */
  }, 250);

  /* ---------- Gửi, thả icon ---------- */
  const _bay = () => { const n = new Date(); return `${_iso(n)}T${n.toTimeString().slice(0, 8)}`; };
  const gui = (pid, goc_, { nd, anh, xem, caNhom, trich, khan }) => {
    const khoa = NB.khoa(), t = { id: 'c' + khoa, khoa, p: pid, tk_id: S.toi, kieu: 'tin', nd, luc: _bay(), cho: 'dang', ...(xem.length ? { anh: xem } : {}), ...(trich ? { trich } : {}), ...(khan ? { khan: 1 } : {}), ...(goc_ ? { goc_id: goc_, ca_nhom: caNhom ? 1 : 0, roi: () => S.goc && xemCd() } : {}) };
    t.than = { p: pid, nd, anh, khoa, ...(trich ? { trich: trich.id } : {}), ...(khan ? { khan: true } : {}), ...(goc_ ? { goc: goc_, ca_nhom: caNhom } : {}) };
    const them = () => { veTin(); veCd(!!goc_); if (!goc_) cuoi1(); }; moiTu = 0; NB.L.them(t); nutLen();
    if (!goc_ && S.tin.get(pid)?.sau) taiTin(pid).then(() => { dinh1 = true; them(); }, them); else them();
  };
  const suaTin = async (id, nd) => { const r = await goi('sua', { id, nd }); NB.nhanTin([r.tin]); };
  const cuoiCuaToi = ds => ds?.filter(t => so(t) && t.tk_id === S.toi && !t.xoa && ['tin', 'viec'].includes(t.kieu) && !t.chuyen).at(-1);
  const thaIcon = (t, i) => {
    const cu = t.icon, ai = cu?.[i] || [], co = !ai.includes(S.toi), m = {}; /* mỗi người một icon trên một tin: thả icon khác là thay icon cũ */
    for (const [k, a] of Object.entries({ ...cu, [i]: ai })) { const con = a.filter(n => n !== S.toi); if (co && k === i) con.push(S.toi); if (con.length) m[k] = con; }
    t.icon = Object.keys(m).length ? m : undefined; t._s = (t._s || 0) + 1; veTin(); veCd(); goi('icon', { id: t.id, icon: i, co }).then(r => NB.nhanTin([r.tin])).catch(e => { t.icon = cu; t._s++; veTin(); veCd(); loi(e); });
  };

  /* ---------- Chủ đề ---------- */
  let dinh2 = true;
  const moCd = async id => {
    const b = G('[data-ben]'); if (S.goc === id && (!id || b.childElementCount)) return; S.goc = id; o2 = null; goc.classList.toggle('mo-cd', !!id); if (!id) return void ve(b, '');
    const p = S.phong.get(S.p); if (!p) return; dinh2 = true;
    ve(b, html`<header class="cnb-dau"><button type="button" class="nut-icon cnb-lui" data-dong-cd aria-label="Quay lại">${icon('trai')}</button><div class="cnb-dau-ten"><span><b>Chủ đề</b><small>${V.tenPhong(p)}</small></span></div><button type="button" class="nut-icon cnb-chi-may" data-dong-cd aria-label="Đóng chủ đề">${icon('dong')}</button></header><div class="cnb-cuon" data-cuon2><div class="cnb-dong-tin" data-tins2></div></div><div data-soan2></div>`);
    const c = G('[data-cuon2]'); c.addEventListener('scroll', () => { dinh2 = c.scrollHeight - c.scrollTop - c.clientHeight < 60; if (dinh2) xemCd(); }, { passive: true }); new ResizeObserver(() => { if (dinh2 && c.isConnected) c.scrollTop = c.scrollHeight; }).observe(c);
    if (!S.cd.has(id)) try { const r = await taiCd(id); if (S.goc !== id) return; if (r.goc.id !== id) return den({ p: S.p, cd: r.goc.id }); } catch (e) { if (S.goc !== id) return; loi(e); return den({ p: S.p }); }
    const g = S.cd.get(id).goc, kia = V.kia(p);
    o2 = NB.soan(G('[data-soan2]'), { ma: 'c' + id, ai: () => S.phong.get(p.id)?.tv.map(v => v[0]) || [], nhom: p.kieu === 'nhom', goi: 'Trả lời trong chủ đề', ngung: g.xoa ? 'Tin gốc đã thu hồi nên không trả lời thêm được.' : p.kieu === 'rieng' && V.ng(kia).nghi ? 'Người này không còn dùng CRM nên không nhận được tin.' : '',
      gui: m => gui(p.id, id, m), sua: suaTin, suaCuoi: () => cuoiCuaToi(S.cd.get(id)?.ds), go: () => NB.baoSoan(p.id), them: html`<label class="cnb-ca-nhom" title="Trả lời hiện cả ở cuộc trò chuyện chính"><input type="checkbox" name="ca_nhom">${p.kieu === 'nhom' ? 'Gửi cả vào nhóm' : 'Gửi cả ra ngoài'}</label>` });
    veCd(true); const n = nhay; nhay = 0; saukhi(() => { o2?.nhin(); const h = n && G(`[data-tins2] [data-tin="${n}"]`); if (h) { h.scrollIntoView({ block: 'center' }); h.classList.add('sang'); } });
  };
  const veCd = xuong => {
    const c = S.cd.get(S.goc), o = goc && G('[data-tins2]'), k = goc && G('[data-cuon2]'); if (!c || !o) return;
    const doc = Object.entries(c.goc.tl?.doc || {}).map(([i, d]) => [+i, 0, d, d, c.goc.tl.thu?.indexOf(+i) ?? 0]), n = c.ds.filter(t => !t.xoa).length;
    V.khop(o, [...V.dongTin([c.goc], { noi: 'cd' }).slice(-1), ['vach', html`<div class="cnb-so-tl"><span>${n ? n + ' trả lời' : 'Chưa có trả lời'}</span></div>`], ...V.dongTin([...c.ds, ...dangGui(c.goc.p, c.goc.id)], { noi: 'cd', doc })]);
    if (xuong) dinh2 = true; if (dinh2) { k.scrollTop = k.scrollHeight; xemCd(); }
  };
  const xemCd = tre(() => {
    const c = S.cd.get(S.goc), t = c?.ds.filter(so).at(-1), d = c?.goc.tl?.doc; if (!t || !d || !(S.toi in d) || d[S.toi] >= t.id || !dinh2 || !hienMan() || !document.hasFocus()) return;
    const cu = d[S.toi]; d[S.toi] = t.id; goi('xem', { goc: c.goc.id, den: t.id }).then(r => { NB.datSo(r.so); NB.veDs(); }).catch(() => { d[S.toi] = cu; });
  }, 250);

  /* ---------- Chủ đề của tôi, việc được giao, thông báo CRM ---------- */
  /* Hộp giao việc, phiếu việc nằm ở gói Mục tiêu và việc của Trung tâm; đang ở trong dự án thì sang đó mở */
  const moMT = (b, lam, q) => App.lam(b, async () => { const g = App.pages['muc-tieu']?._sau; if (g) await taiJs(g); App.MT ? lam(App.MT) : App.TB.di('muc-tieu?tab=toi&' + q); });
  NB.viecMoi = () => xx === 'viec' && veXem(true);
  const veXem = async giu => {
    const x = xx, g = G('[data-giua]'), dau = (ten, them = '') => html`<header class="cnb-dau"><button type="button" class="nut-icon cnb-lui" data-lui aria-label="Quay lại danh sách">${icon('trai')}</button><div class="cnb-dau-ten"><span><b>${ten}</b></span></div>${them}</header>`;
    if (!giu) trangX = 1; const muc = cua + trangX, cu = () => xx !== x || muc !== cua + trangX, /* đã bấm sang mục, trang khác: bỏ lượt về muộn */ TEN = { cd: 'Chủ đề của tôi', viec: 'Việc được giao', tb: 'Thông báo CRM' }[x];
    if (!giu) ve(g, html`${dau(TEN)}<div class="cnb-cuon"><p class="mo cnb-khong">Đang tải</p></div>`);
    try {
      if (x === 'cd') {
        const r = await goi(`chu-de-cua-toi?da=${NB.MA}&trang=${trangX}`); if (cu()) return; const y = $('.cnb-cuon', g)?.scrollTop || 0;
        ve(g, html`${dau(TEN)}<div class="cnb-cuon"><div class="cnb-the-ds">${r.ds.length ? r.ds.map(({ goc: t, cuoi, chua }) => { const p = S.phong.get(t.p); return p ? html`<button type="button" class="cnb-the ${chua ? 'moi' : ''}" data-mo-cd="${t.id}" data-tp="${t.p}"><small>${V.tenPhong(p)}</small><span class="cnb-the-goc">${V.dd(t.tk_id)}<span><b>${V.ten(t.tk_id)}</b><span>${V.gon(t)}</span></span></span><span class="cnb-the-tl">${V.dd(cuoi.tk_id, 'be')}<span><b>${cuoi.tk_id === S.toi ? 'Bạn' : V.ten(cuoi.tk_id)}</b> ${V.gon(cuoi)}</span><time>${V.luc(cuoi.luc)}</time></span><em>${chua ? `${chua} trả lời mới` : `${t.tl?.n || 0} trả lời`}</em></button>` : ''; }) : trong('Chưa có chủ đề nào', 'Bấm nút Chủ đề ở một tin để bàn riêng về tin đó, cả nhóm vẫn theo dõi được.')}</div>${trangX > 1 || r.con ? html`<div class="cnb-qua-trang"><button type="button" class="nut be" data-qua="-1" ${trangX > 1 ? '' : 'disabled'}>Trang trước</button><button type="button" class="nut be" data-qua="1" ${r.con ? '' : 'disabled'}>Trang sau</button></div>` : ''}</div>`); $('.cnb-cuon', g).scrollTop = y;
      } else if (x === 'viec') {
        const moi = soDong(), [r, ph] = await Promise.all([goi(`viec?cua=${cua === 'giao' ? 'giao' : 'toi'}&xong=${cua === 'xong' ? 1 : 0}&trang=${trangX}&moi=${moi}&da=${NB.MA}`), App.TB.goi(`viec/gon?cua=${cua === 'giao' ? 'giao' : 'toi'}${cua === 'xong' ? '&xong=1' : ''}`)]); if (cu()) return; const y = $('.cnb-cuon', g)?.scrollTop || 0; S.viec = r.ds = r.ds.filter(t => t.viec);
        ve(g, html`${dau(TEN, ph.quan_ly ? html`<button type="button" class="nut chinh cnb-nut-giao" data-giao-viec>${icon('them')}Giao việc</button>` : '')}<div class="cnb-cuon"><div class="cnb-loc-viec"><div class="tab" role="group" aria-label="Lọc việc">${[['toi', 'Tôi cần làm'], ['giao', 'Tôi giao'], ['xong', 'Đã xong']].map(([k, t]) => html`<button type="button" data-cua="${k}" aria-pressed="${String(k === cua)}">${t}</button>`)}</div>${phanTrang({ tong: r.tong, trang: trangX, moi })}</div>${trangX === 1 && ph.ds.length ? html`<h2 class="cnb-muc-viec">Phiếu việc <small>${ph.tong}</small></h2><div class="cnb-the-ds">${ph.ds.map(V.phieu)}${ph.tong > ph.ds.length ? html`<button type="button" class="nut" data-het-phieu>Xem đủ ${ph.tong} phiếu việc</button>` : ''}</div>${r.ds.length ? html`<h2 class="cnb-muc-viec">Giao nhanh trong chat <small>${r.tong}</small></h2>` : ''}` : ''}<div class="cnb-the-ds">${r.ds.length ? r.ds.map(t => { const p = S.phong.get(t.p); return p ? html`<div class="cnb-the" data-tin="${t.id}"><small>${V.ten(t.viec.boi)} giao trong ${p.kieu === 'nhom' ? p.ten : 'tin nhắn riêng'}, ${V.luc(t.luc)}<button type="button" data-toi-tin="${t.id}" data-tp="${t.p}">Mở trong chat</button></small>${V.theViec(t)}</div>` : ''; }) : ph.ds.length ? '' : trong(cua === 'toi' ? 'Bạn không còn việc nào' : cua === 'giao' ? 'Bạn chưa giao việc nào còn dở' : 'Chưa có việc nào xong', ph.quan_ly ? 'Bấm Giao việc ở góc trên, hoặc nút Giao việc ở ô soạn tin.' : 'Việc được giao sẽ hiện ở đây và ở chuông.')}</div></div>`); $('.cnb-cuon', g).scrollTop = y;
      } else if (x === 'tb') {
        const moi = 20, r = await App.TB.goi(`tb?loc=tat&moi=${moi}&trang=${trangX}`); if (cu()) return; S.tb = r.ds;
        ve(g, html`${dau(TEN, r.chua ? html`<button type="button" class="nut be" data-doc-het>Đánh dấu đã đọc</button>` : '')}<div class="cnb-cuon">${r.tong > moi ? html`<div class="cnb-loc-viec">${phanTrang({ tong: r.tong, trang: trangX, moi, coTrang: [20] })}</div>` : ''}<div class="cnb-tb" data-tb>${r.ds.length ? App.TB.nhom(r.ds) : trong('Chưa có thông báo nào', 'Khách mới, đơn vướng, việc cần làm từ CRM sẽ hiện ở đây.')}</div></div>`); App.TB.dat(r); App.TB.gan($('[data-tb]', g), () => S.tb, roi => roi || veXem(true));
      }
    } catch (e) { if (xx === x && !giu) ve($('.cnb-cuon', g), trong('Chưa tải được', e.message, html`<button type="button" class="nut" data-lai-x>Thử lại</button>`)); }
  };

  /* ---------- Bấm vào tin ---------- */
  const tinO = el => { const h = el.closest('[data-tin]'), k = h?.dataset.tin; if (!k) return null; const hop = t => String(t.id) === k; return S.tin.get(S.p)?.ds.find(hop) || S.cd.get(S.goc)?.ds.find(hop) || [S.cd.get(S.goc)?.goc].find(t => t && hop(t)) || [...choGui.values()].find(hop) || S.viec?.find(hop); };
  NB.o = { goc: () => goc, xx: () => xx, thaIcon, sua: (t, noi) => (noi === 'cd' ? o2 : o1)?.sua(t), trich: (t, noi) => (noi === 'cd' ? o2 : o1)?.trich(t), boNhap: id => { o1?.bo(id); o2?.bo(id); }, veLai: () => { veTin(); veCd(); } };

  const dung = () => {
    goc = document.createElement('div'); goc.className = 'cnb';
    ve(goc, html`<aside class="cnb-ds" aria-label="Các cuộc trò chuyện"><header class="cnb-dau"><h1>Chat nội bộ</h1><button type="button" class="nut-icon" data-cai title="Cách báo tin" aria-label="Cách báo tin">${icon('caidat')}</button><button type="button" class="nut-icon" data-tao-moi title="Tạo mới" aria-label="Tạo mới">${icon('them')}</button></header><div class="cnb-chon-tim">${icon('tim')}<input type="search" data-tim placeholder="Tìm người, nhóm, tin" title="Phím tắt: Ctrl + K" aria-label="Tìm người, nhóm, tin nhắn" autocomplete="off"></div><div class="cnb-cuon" data-ds></div></aside><section class="cnb-giua" data-giua aria-label="Cuộc trò chuyện"></section><aside class="cnb-ben" data-ben aria-label="Chủ đề"></aside>`);
    const bam = (sel, fn) => on(goc, 'click', sel, fn), nhomO = b => b.closest('[data-ben]') ? 'cd' : 'phong';
    bam('[data-p]', b => den({ p: +b.dataset.p })); let reChuot = 0; goc.addEventListener('pointerover', e => { const b = e.target.closest('[data-ds] [data-p]'); clearTimeout(reChuot); if (b) reChuot = setTimeout(() => taiSan(+b.dataset.p), e.pointerType === 'touch' ? 0 : 90); }); /* sắp mở: tải trước */ bam('[data-x]', b => den({ x: b.dataset.x })); bam('[data-lui]', lui); bam('[data-dong-cd]', () => dienThoai() ? lui() : den({ p: S.p }));
    bam('[data-nguoi]', b => App.lam(b, () => NB.moRieng(+b.dataset.nguoi))); bam('[data-tao]', () => NB.hopNhom()); bam('[data-rieng]', () => NB.hopNguoi());
    bam('[data-tao-moi]', b => App.menu(b, [{ ten: 'Nhắn riêng', icon: 'chat', lam: () => NB.hopNguoi() }, { ten: 'Tạo nhóm', icon: 'nb_nhom', lam: () => NB.hopNhom() }]));
    bam('[data-o-tt]', b => NB.oTT(+b.dataset.oTt));
    bam('[data-cai]', b => App.menu(b, [{ ten: NB.baoMay() ? 'Tắt báo tin ra màn hình máy này' : 'Bật báo tin ra màn hình máy này', icon: 'chuong', lam: async () => { if (NB.baoMay()) { NB.baoMay(false); return App.toast('Đã tắt báo ra màn hình'); } if (!window.Notification) return App.toast('Trình duyệt này không báo ra màn hình được', 'loi'); if (await Notification.requestPermission() !== 'granted') return App.toast('Trình duyệt đang chặn thông báo. Bấm biểu tượng ổ khóa cạnh địa chỉ web để mở', 'loi'); NB.baoMay(true); App.toast('Đã bật. Có tin riêng hoặc nhắc tên lúc bạn ở cửa sổ khác thì máy báo'); } }]));
    bam('[data-toi-tin]', b => den({ p: +b.dataset.tp, tin: +b.dataset.toiTin })); bam('[data-mo-cd]', b => den({ p: +b.dataset.tp, cd: +b.dataset.moCd }));
    bam('[data-tt]', () => NB.hopTin(S.p)); bam('[data-len]', toiChuaDoc); bam('[data-toi-trich]', b => den({ p: S.p, tin: +b.dataset.toiTrich })); bam('[data-xuong]', async () => { const p = S.p; if (S.tin.get(p)?.sau) try { await taiTin(p); dinh1 = true; if (S.p === p) veTin(); } catch (e) { return loi(e); } cuoi1(); }); bam('[data-tai-tin]', () => moPhong(S.p)); bam('[data-lai-x]', () => veXem());
    bam('[data-tim-trong]', () => { const p = S.phong.get(S.p), d = App.modal({ tieuDe: 'Tìm trong ' + V.tenPhong(p), than: html`<div class="cnb-chon"><div class="cnb-chon-tim">${icon('tim')}<input type="search" placeholder="Gõ chữ cần tìm, không cần dấu" aria-label="Tìm" autocomplete="off"></div><div class="cnb-chon-ds cao" data-kq></div></div>` }); let l = 0;
      d.addEventListener('keydown', e => { if (e.key === 'Enter') e.preventDefault(); }); on(d, 'input', '[type=search]', tre(async i => { const n = ++l; if (!i) return; try { const r = await goi(`tim?p=${p.id}&q=${encodeURIComponent(i.value)}`); if (n === l) ve($('[data-kq]', d), r.ds.length ? r.ds.map(t => html`<button type="button" class="cnb-p" data-t="${t.id}">${V.dd(t.tk_id)}<span class="cnb-p-ten"><b>${V.ten(t.tk_id)}</b><small>${V.gon(t)}</small></span><span class="cnb-p-phai"><time>${V.luc(t.luc)}</time></span></button>`) : i.value.trim().length > 1 ? html`<p class="mo cnb-khong">Không có tin nào khớp</p>` : ''); } catch (e) { loi(e); } }, 300)); on(d, 'click', '[data-t]', b => { d.dong(); den({ p: p.id, tin: +b.dataset.t }); }); });
    bam('[data-cua]', b => { cua = b.dataset.cua; trangX = 1; veXem(true); }); bam('.phan-trang [data-trang]', b => { trangX = +b.dataset.trang; veXem(true); }); on(goc, 'change', '.phan-trang [name=moi]', s => { nho.dat('dong', s.value); trangX = 1; veXem(true); }); bam('[data-qua]', b => { trangX += +b.dataset.qua; veXem(true); }); bam('[data-doc-het]', b => App.lam(b, async () => { App.TB.dat(await App.TB.goi('tb/doc', { het: true })); await veXem(true); }));
    goc.addEventListener('error', e => { if (e.target.matches?.('.cnb-lk img')) e.target.remove(); }, true); /* ảnh thẻ link không còn thì thẻ chỉ có chữ */
    /* tinO trống: danh sách tin vừa bị bỏ để tải lại, dòng cũ còn trên màn thêm một nhịp */ bam('[data-tin] [data-icon]', b => { const t = tinO(b); if (t) thaIcon(t, b.dataset.icon); }); bam('[data-anh]', b => { const t = tinO(b); if (t && so(t)) NB.hopAnh(t, +b.dataset.anh); });
    /* Tin dài, việc giao nhiều người: mở ra, thu lại; nhớ để lần vẽ sau vẫn giữ */
    on(goc, 'click', '[data-mo-rong]', b => { const k = b.dataset.moRong, mo = !S.mo.has(k); mo ? S.mo.add(k) : S.mo.delete(k); const h = b.closest('[data-gon]'); h.classList.toggle('mo', mo); b.setAttribute('aria-expanded', String(mo)); $('span', b).textContent = mo ? 'Thu gọn' : b.dataset.chu; });
    on(goc, 'click', '[data-phieu]', b => { const t = tinO(b), nguoi = b.dataset.phieu; if (t) moMT(b, mt => mt.tuChat(t.id, +nguoi), `tuchat=${t.id}&nguoi=${nguoi}`); });
    on(goc, 'click', '[data-mo-phieu]', b => moMT(b, mt => mt.moViec(+b.dataset.moPhieu), 'viec=' + b.dataset.moPhieu)); on(goc, 'click', '[data-het-phieu]', () => App.TB.di(cua === 'giao' ? 'muc-tieu?tab=giao&giao=' + S.toi : 'muc-tieu?tab=toi')); on(goc, 'click', '[data-giao-viec]', b => moMT(b, mt => mt.giao({}), 'tao=0'));
    on(goc, 'change', '[data-viec]', async i => {
      const t = tinO(i), nguoi = +i.dataset.viec, gui = async kq => { const r = await goi('viec/xong', { id: t.id, nguoi, xong: !!kq, ...(kq ? { kq: kq.nd, anh: kq.anh } : {}) }); NB.nhanTin([r.tin]); if (xx === 'viec') setTimeout(() => xx === 'viec' && veXem(true), 500); };
      if (!t) { i.checked = !i.checked; return; }
      if (!i.checked) return App.lam(i, () => gui()).then(ok => { if (!ok) i.checked = true; });
      /* Tích xong thì phải gửi kết quả; bỏ ngang thì ô trở lại chưa tích */
      i.checked = false; try { await App.viecChung(); } catch (e) { return loi(e); }
      App.VC.ketQua({ ten: NB.chuThuong(t.nd, V.ten), tieuDe: nguoi === S.toi ? '' : `Đánh dấu xong giúp ${V.ten(nguoi)}?`, link: false, dai: 500, duong: '/tt/api/tc/anh', bao: 'Đã xong', gui });
    });
    bam('[data-lam]', b => {
      const t = tinO(b), l = b.dataset.lam; if (!t) return;
      if (l === 'icon') return NB.chonIcon(b, i => thaIcon(t, i)); if (l === 'trich') return NB.o.trich(t, nhomO(b)); if (l === 'tl') return den({ p: t.p, cd: t.goc_id || t.id }); if (l === 'chuyen') return NB.hopChuyen([t]); if (l === 'ai-xem') return NB.hopXem(t, S.phong.get(t.p));
      if (l === 'them') return NB.moLenh(t, nhomO(b), b); if (l === 'mo-ht') { const c = JSON.parse(t.chuyen); return c.viec ? den({ p: t.p, tin: c.viec }) : App.TB.di(c.duong); }
      if (l === 'nhan-viec' || l === 'khong-nhan') { /* việc đội AI giao cho tôi: máy chủ kiểm đúng người, nv_ai_nhan.py */
        const { id, nut } = JSON.parse(t.chuyen).ca, gui = async k => { NB.nhanTin((await api.post('/tt/api/doi-ai/nhan', { id, ...k })).tin); App.toast(k.nhan ? 'Đã ghi là bạn nhận' : 'Đã báo Chủ hệ thống'); };
        if (l === 'nhan-viec') return App.lam(b, () => gui({ nhan: true }));
        return App.modal({ tieuDe: nut === 3 ? 'Trả lại việc này' : 'Không nhận việc này', rong: 'nho', nut: 'Gửi', than: o('Lý do', html`<input name="ly" maxlength="200" minlength="3" required autocomplete="off" placeholder="Ví dụ: tuần này tôi nghỉ">`, { bat: true, goi: 'Chủ hệ thống nhận lý do này để chọn người khác' }), luu: f => gui({ nhan: false, ly: f.ly }) });
      }
      if (l === 'gui-lai') return NB.L.guiLai1(t); if (l === 'bo') { NB.L.xong(t.khoa); veTin(); veCd(); }
    });
    NB.ganCuChi(goc, { tinO, nhomO }); NB.ganDs(goc);
    NB.ganChon(goc); bam('[data-ghim-het]', () => NB.hopGhim(S.phong.get(S.p)));
    /* Kéo ảnh thả vào */
    goc.addEventListener('dragover', e => { if (e.dataTransfer?.types.includes('Files') && e.target.closest('[data-giua], [data-ben]') && S.p) { e.preventDefault(); goc.classList.add('keo-anh'); } }); goc.addEventListener('dragleave', e => { if (!goc.contains(e.relatedTarget)) goc.classList.remove('keo-anh'); });
    goc.addEventListener('drop', e => { goc.classList.remove('keo-anh'); if (!e.dataTransfer?.files.length) return; e.preventDefault(); (e.target.closest('[data-ben]') ? o2 : o1)?.them(e.dataTransfer.files); });
    goc.addEventListener('keydown', e => { if (e.key === 'Escape' && S.chon && !$('dialog[open]')) return NB.thoiChon(); if (e.key === 'Escape' && S.goc && !e.defaultPrevented && !$('dialog[open]')) den({ p: S.p }); });
  };
  for (const ev of ['focus', 'visibilitychange']) (ev === 'focus' ? window : document).addEventListener(ev, () => { if (hienMan()) { xemRoi(); xemCd(); } });

  /* Rảnh thì tải sẵn vài phòng đầu danh sách, để bấm vào là thấy ngay */
  const sanPhong = async () => { if (mangYeu()) return; for (const p of [...S.phong.values()].filter(NB.trong).sort((a, b) => !!b.chua - !!a.chua || (b.cuoi_luc || '').localeCompare(a.cuoi_luc || '')).slice(0, 4)) { if (!hienMan()) return; if (!S.tin.has(p.id)) await layPhong(p.id, true).catch(() => { }); } };
  NB.napDau = napDau;
  NB.man = async (el, c) => {
    setTimeout(sanPhong, 1200); await napDau(); if (!goc) dung();
    const cu = ['[data-ds]', '[data-cuon]', '[data-cuon2]'].map(s => [G(s), G(s)?.scrollTop]); el.append(goc);
    ap(c, !G('[data-giua]').childElementCount); saukhi(() => { for (const [k, y] of cu) if (k?.isConnected) k.scrollTop = k.matches('[data-cuon]') && dinh1 || k.matches('[data-cuon2]') && dinh2 ? k.scrollHeight : y; xemRoi(); });
  };
})();
