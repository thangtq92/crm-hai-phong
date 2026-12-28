'use strict';
/* Chat nội bộ: màn chính. Danh sách bên trái, cuộc trò chuyện ở giữa, chủ đề bên phải. Dữ liệu luôn mới nhờ NB.nghe nên mở lại màn là thấy ngay.
   Đường dẫn: #chat-nb?p=<cuộc trò chuyện>&tin=<nhảy tới tin>&cd=<tin gốc của chủ đề>, hoặc ?x=cd|viec|tb */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V, goi = NB.goi;
  let goc = null, taiDau = null, o1 = null, o2 = null, dinh1 = true, moiTu = 0, nhay = 0, dangTai = false, xx = '', cua = 'toi', trangX = 1, q = '', luotTim = 0, choNap = null;
  const choGui = new Map(), hung = new Set(); /* tin của mình đang gửi hoặc gửi hỏng, theo khóa; các lượt đang tải tin cần hứng thêm tin vừa tới */
  const G = s => $(s, goc), hienMan = () => !!goc?.isConnected && !document.hidden, saukhi = fn => setTimeout(fn), chinh = t => !t.goc_id || t.ca_nhom, so = t => typeof t.id === 'number';
  const loi = e => App.toast(e.message, 'loi');

  /* ---------- Dữ liệu ---------- */
  const napDau = () => taiDau ||= (choNap = [], goi('phong')).then(r => { S.toi = r.toi; S.nhanh = r.nhanh; S.ht = r.ht; S.da = r.da; S.daAi = r.da_ai; S.nguoi = new Map(r.nguoi.map(n => [n.id, n])); S.phong = new Map(r.phong.map(p => [p.id, p])); NB.on = new Set(r.on); NB.datSo(r.so); const c = choNap || []; choNap = null; c.filter(x => x.stt > r.stt && !x.lai).forEach(nhanDot); }).catch(e => { taiDau = null; choNap = null; throw e; });
  /* Ghép tin mới hoặc vừa đổi vào danh sách đang cầm: trùng mã hoặc trùng khóa gửi thì thay chỗ, chưa có thì thêm vào cuối (trước các tin đang gửi) */
  const ghep = (ds, t) => {
    const k = ds.findIndex(x => x.id === t.id || t.khoa && x.khoa === t.khoa && x.tk_id === t.tk_id); if (k >= 0) { if (ds[k].stt > t.stt) return; /* bản đang cầm mới hơn */ if (ds[k].khoa) t.khoa = ds[k].khoa; ds[k] = t; return; }
    let i = ds.length; while (i && ds[i - 1].id > t.id) i--; ds.splice(i, 0, t);
  };
  const daToi = t => { if (t.khoa && t.tk_id === S.toi) choGui.delete(t.khoa); };
  const nhan1 = t => {
    const d = S.tin.get(t.p), c = S.cd.get(t.goc_id || t.id); daToi(t);
    if (t.an) { if (d) d.ds = d.ds.filter(x => x.id !== t.id); if (c) c.goc.id === t.id ? c.goc = t : c.ds = c.ds.filter(x => x.id !== t.id); S.chon?.ids.delete(t.id); return NB.veChon(); } /* đã xóa ở phía mình, có khi từ máy khác */
    if (d && chinh(t) && (d.ds.some(x => x.id === t.id) || !d.sau && (!d.ds.length || t.id > d.ds[0].id || !d.truoc))) ghep(d.ds, t);
    if (c) { if (c.goc.id !== t.id) ghep(c.ds, t); else if (!(c.goc.stt > t.stt)) c.goc = t; }
  };
  /* Tải một đoạn tin hay một chủ đề. Tin về bằng đường chờ trong lúc tải được giữ lại, ghi xong thì ghép vào, để không sót */
  const tai = async (duong, ghi) => { const moi = []; hung.add(moi); try { const r = await goi(duong); r.ds.forEach(daToi); if (ghi(r) !== false) moi.forEach(nhan1); return r; } finally { hung.delete(moi); } };
  const taiTin = (pid, them = '') => tai(`tin?p=${pid}${them}`, r => { S.tin.set(pid, r); });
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
    for (const [i, ten] of Object.entries(r.ten || {})) if (!S.nguoi.has(+i)) S.nguoi.set(+i, { id: +i, ten });
    for (const p of r.phong || []) { if (p.tv.some(v => !S.nguoi.has(v[0]))) { taiDau = null; napDau().then(NB.veDs).catch(() => { }); } S.phong.set(p.id, p); }
    for (const i of r.ra || []) { S.phong.delete(i); S.tin.delete(i); if (S.p === i && goc?.isConnected) { App.toast('Bạn không còn ở trong cuộc trò chuyện này'); den({}); } }
    if (r.tin) NB.nhanTin(r.tin, false);
    if (!goc?.isConnected) return;
    if (r.phong || r.ra || r.tin) { NB.veDs(); vePhongDau(); veTin(); veCd(); if (['cd', 'viec'].includes(xx) && r.tin) veXem(true); } else veOn();
  };
  NB.nghe.add(nhanDot);
  addEventListener('beforeunload', e => { if (choGui.size) e.preventDefault(); }); /* còn tin chưa gửi được: trình duyệt hỏi lại trước khi đóng */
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
  const ap = (c, lai) => {
    const p = +c.p || 0, x = ['cd', 'viec', 'tb'].includes(c.x) ? c.x : '';
    if (p !== S.p || (+c.cd || 0) !== S.goc) NB.thoiChon();
    const doiPhong = lai || p !== S.p || x !== xx; S.p = p; xx = x; goc.classList.toggle('mo-p', !!(p || x));
    if (doiPhong) { o1 = null; if (p) moPhong(p, +c.tin); else x ? veXem() : veTrong(); } else if (p && +c.tin) nhayToi(+c.tin); else if (p) saukhi(() => { if (dinh1) cuoi1(); });
    moCd(+c.cd || 0); NB.veDs();
  };

  /* ---------- Danh sách bên trái ---------- */
  const muc = (x, i, ten, n, do_) => html`<button type="button" class="cnb-muc" data-x="${x}" ${xx === x ? html`aria-current="true"` : ''}>${icon(i)}<b>${ten}</b>${n ? html`<em class="${do_ ? 'do' : ''}">${n > 99 ? '99+' : n}</em>` : ''}</button>`;
  NB.veDs = () => {
    if (!goc || q) return;
    const s = NB.so(), het = [...S.phong.values()], kin = het.filter(p => !NB.trong(p)), chuaKin = kin.reduce((n, p) => n + (p.tat ? p.nhac : p.chua), 0), ds = het.filter(p => NB.trong(p) && (p.kieu === 'nhom' || p.cuoi || p.id === S.p)).sort((a, b) => (b.cuoi_luc || b.tao).localeCompare(a.cuoi_luc || a.tao)), ghim = ds.filter(p => p.ghim), nhom = ds.filter(p => !p.ghim && p.kieu === 'nhom'), rieng = ds.filter(p => !p.ghim && p.kieu !== 'nhom');
    const khuc = (ten, d, nut) => d.length || nut ? html`<div class="cnb-khuc"><h2>${ten}</h2>${nut || ''}</div>${d.map(V.dongPhong)}` : '';
    const o = G('[data-ds]'), y = o.scrollTop;
    ve(o, html`<div class="cnb-mucs">${muc('cd', 'nb_chu_de', 'Chủ đề', s.chu_de, true)}${muc('viec', 'viec', 'Việc được giao', s.viec)}${muc('tb', 'chuong', 'Thông báo CRM', 0)}</div>${khuc('Đã ghim', ghim)}
      ${khuc('Nhóm', nhom, html`<button type="button" data-tao title="Tạo nhóm" aria-label="Tạo nhóm">${icon('them')}</button>`)}${nhom.length + ghim.length ? '' : html`<button type="button" class="cnb-goi-tao" data-tao>${icon('them')}Tạo nhóm đầu tiên</button>`}${kin.length ? html`<button type="button" class="cnb-goi-tao" data-o-tt title="Nhóm ngoài dự án này chỉ hiện ở Trung tâm">${icon('khoa')}Nhóm ngoài dự án này${chuaKin ? html`<b>${chuaKin} tin mới</b>` : ''}</button>` : ''}
      ${khuc('Nhắn riêng', rieng, html`<button type="button" data-rieng title="Nhắn cho một người" aria-label="Nhắn cho một người">${icon('them')}</button>`)}${rieng.length ? '' : NB.dongNguoi([...S.nguoi.values()].filter(n => !n.nghi && n.id !== S.toi).slice(0, 30))}`);
    o.scrollTop = y;
  };
  const veOn = () => { for (const b of $$('[data-ds] [data-p]', goc)) { const p = S.phong.get(+b.dataset.p); if (p?.kieu === 'rieng') $('.cnb-on', b)?.classList.toggle('co', NB.on.has(V.kia(p))); } vePhongDau(); };
  const tim = async () => {
    const luot = ++luotTim, o = G('[data-ds]'), k = V.boDau(q); if (!k) { q = ''; return NB.veDs(); }
    const ph = [...S.phong.values()].filter(p => p.kieu === 'nhom' && NB.trong(p) && V.boDau(p.ten).includes(k)), ng = [...S.nguoi.values()].filter(n => !n.nghi && V.boDau(n.ten).includes(k)).slice(0, 20);
    const v = tin => ve(o, html`${ph.length ? html`<div class="cnb-khuc"><h2>Nhóm</h2></div>${ph.map(V.dongPhong)}` : ''}${ng.length ? html`<div class="cnb-khuc"><h2>Người</h2></div>${NB.dongNguoi(ng)}` : ''}<div class="cnb-khuc"><h2>Tin nhắn</h2></div>${!tin ? html`<p class="mo cnb-khong">Đang tìm</p>` : tin.length ? tin.map(t => { const p = S.phong.get(t.p); return p ? html`<button type="button" class="cnb-p" data-toi="${t.id}" data-tp="${t.p}">${V.dd(t.tk_id)}<span class="cnb-p-ten"><b>${V.ten(t.tk_id)}${p.kieu === 'nhom' ? html` <small>trong ${p.ten}</small>` : ''}</b><small>${V.gon(t)}</small></span><span class="cnb-p-phai"><time>${V.luc(t.luc)}</time></span></button>` : ''; }) : html`<p class="mo cnb-khong">Không có tin nào khớp</p>`}`);
    v(null); if (k.length < 2) return v([]);
    try { const r = await goi(`tim?da=${NB.MA}&q=${encodeURIComponent(q)}`); if (luot === luotTim && q) v(r.ds); } catch (e) { loi(e); }
  };

  /* ---------- Cuộc trò chuyện ---------- */
  const veTrong = () => { S.p = 0; ve(G('[data-giua]'), html`<div class="cnb-trong">${icon('chat')}<b>Chọn một cuộc trò chuyện để bắt đầu</b><p>Nhắn riêng từng người, lập nhóm theo dự án, giao việc có hạn ngay trong chat.</p><div class="nhom-nut"><button type="button" class="nut chinh" data-tao>${icon('them')}Tạo nhóm</button><button type="button" class="nut" data-rieng>Nhắn riêng</button></div></div>`); };
  const dauPhong = p => { const k = V.kia(p), on_ = p.tv.filter(v => NB.on.has(v[0])).length; return html`<button type="button" class="nut-icon cnb-lui" data-lui aria-label="Quay lại danh sách">${icon('trai')}</button><button type="button" class="cnb-dau-ten" data-tt>${V.ddPhong(p)}<span><b>${V.tenPhong(p)}</b><small>${p.kieu === 'nhom' ? `${p.tv.length} người, ${on_} đang mở CRM` : k === S.toi ? 'Chỉ mình bạn thấy' : NB.on.has(k) ? 'Đang mở CRM' : V.ng(k).phong || 'Chưa mở CRM'}</small></span></button>
    <button type="button" class="nut-icon" data-tim-trong title="Tìm trong cuộc trò chuyện này" aria-label="Tìm trong cuộc trò chuyện này">${icon('tim')}</button><button type="button" class="nut-icon" data-tt title="Thông tin" aria-label="Thông tin cuộc trò chuyện">${icon('ba_cham')}</button>`; };
  const vePhongDau = NB.vePhong = () => { const p = S.phong.get(S.p), h = goc && G('[data-phong-dau]'); if (p && h) { const s = String(dauPhong(p)); if (h._s !== s) { ve(h, dauPhong(p)); h._s = s; } const g = G('[data-ghim-tin]'), m = String(NB.veGhim(p)); if (g && g._s !== m) { ve(g, NB.veGhim(p)); g._s = m; } } };
  const cuoi1 = NB.xuongCuoi = () => { const c = G('[data-cuon]'); if (c) { c.scrollTop = c.scrollHeight; dinh1 = true; nutXuong(); xemRoi(); } };
  const nutXuong = moi => { const b = G('[data-xuong]'), d = S.tin.get(S.p); if (!b) return; b.hidden = dinh1 && !d?.sau; if (moi && !b.hidden) b.classList.add('moi'); if (b.hidden) b.classList.remove('moi'); };
  const moPhong = async (pid, tin) => {
    let p = S.phong.get(pid);
    if (p && !NB.trong(p)) { ve(G('[data-giua]'), html`<header class="cnb-dau"><button type="button" class="nut-icon cnb-lui" data-lui aria-label="Quay lại danh sách">${icon('trai')}</button></header>${trong('Nhóm này không thuộc dự án đang mở', 'Để không lộ việc giữa các dự án, nhóm chỉ mở được ở đúng dự án hoặc ở Trung tâm.', html`<button type="button" class="nut chinh" data-o-tt="${pid}">Mở ở Trung tâm</button>`)}`); return; }
    if (!p) { ve(G('[data-giua]'), html`<header class="cnb-dau"><button type="button" class="nut-icon cnb-lui" data-lui aria-label="Quay lại danh sách">${icon('trai')}</button></header>${trong('Không mở được cuộc trò chuyện này', 'Cuộc trò chuyện đã đóng, hoặc bạn không còn ở trong đó.')}`); return; }
    moiTu = p.chua ? p.doc_den : 0; dinh1 = true; nhay = 0;
    ve(G('[data-giua]'), html`<header class="cnb-dau" data-phong-dau></header><div data-ghim-tin></div><div class="cnb-cuon" data-cuon tabindex="-1"><div class="cnb-dau-dong" data-dau-dong></div><div class="cnb-dong-tin" data-tins role="log" aria-label="Tin nhắn"></div></div><button type="button" class="cnb-xuong" data-xuong hidden>${icon('xuong')}<span>Tin mới nhất</span></button><div data-soan></div>`); vePhongDau();
    const kia = V.kia(p), c = G('[data-cuon]');
    o1 = NB.soan(G('[data-soan]'), { ma: 'p' + pid, ai: () => S.phong.get(pid)?.tv.map(v => v[0]) || [], nhom: p.kieu === 'nhom', goi: camUng() ? 'Nhắn tin' : `Nhắn ${p.kieu === 'nhom' ? 'vào ' + p.ten : kia === S.toi ? 'cho chính mình' : 'cho ' + V.ten(kia)}`, ngung: p.kieu === 'rieng' && V.ng(kia).nghi ? 'Người này không còn dùng CRM nên không nhận được tin.' : '',
      gui: m => gui(pid, 0, m), sua: suaTin, suaCuoi: () => cuoiCuaToi(S.tin.get(pid)?.ds), viec: (nd, ai, xong) => NB.hopViec(S.phong.get(pid), nd, ai, xong) });
    c.addEventListener('scroll', () => { const d = S.tin.get(pid), cu = dinh1; dinh1 = c.scrollHeight - c.scrollTop - c.clientHeight < 60; if (cu !== dinh1) nutXuong(); if (dinh1) xemRoi(); if (c.scrollTop < 240 && d?.truoc) themTin(pid, 'truoc'); if (d?.sau && c.scrollHeight - c.scrollTop - c.clientHeight < 240) themTin(pid, 'sau'); }, { passive: true });
    new ResizeObserver(() => { if (dinh1 && c.isConnected) c.scrollTop = c.scrollHeight; }).observe(c);
    if (!tin && S.tin.get(pid)?.sau) S.tin.delete(pid); /* lần trước đang xem đoạn cũ: mở lại thì về tin mới nhất */
    if (tin) return nhayToi(tin);
    if (S.tin.has(pid)) veTin(); else { ve(G('[data-dau-dong]'), html`<p class="mo cnb-khong">Đang tải tin</p>`); veTin(); try { await taiTin(pid); if (S.p !== pid) return; veTin(); } catch (e) { if (S.p === pid) ve(G('[data-dau-dong]'), trong('Chưa tải được tin', e.message, html`<button type="button" class="nut" data-tai-tin>Thử lại</button>`)); return; } }
    saukhi(() => { if (S.p !== pid) return; const v = G('.cnb-vach'); if (v) { c.scrollTop = Math.max(0, v.offsetTop - 90); dinh1 = c.scrollHeight - c.scrollTop - c.clientHeight < 60; nutXuong(); xemRoi(); } else cuoi1(); o1?.nhin(); if (camUng() && !nho.lay('cnb-goi-y')) { nho.dat('cnb-goi-y', '1'); App.toast('Chạm giữ một tin để trả lời, ghim, chọn nhiều', 'ok', { lau: 4000 }); } });
  };
  const themTin = async (pid, huong) => {
    const d = S.tin.get(pid), c = G('[data-cuon]'); if (dangTai || !d) return; const cai = d.ds.filter(so), moc = huong === 'truoc' ? cai[0] : cai.at(-1); if (!moc) return;
    dangTai = true;
    try { await tai(`tin?p=${pid}&${huong}=${moc.id}`, r => { if (S.tin.get(pid) !== d) return false; if (huong === 'truoc') { const co = new Set(d.ds.map(t => t.id)); d.ds.unshift(...r.ds.filter(t => !co.has(t.id))); d.truoc = r.truoc; } else { d.sau = r.sau; r.ds.forEach(t => ghep(d.ds, t)); } }); if (S.tin.get(pid) !== d) return;
      if (S.p === pid && c?.isConnected) { const day = c.scrollHeight - c.scrollTop; dinh1 = false; veTin(); if (huong === 'truoc') c.scrollTop = c.scrollHeight - day; } } catch (e) { loi(e); await new Promise(x => setTimeout(x, 3000)); } finally { dangTai = false; }
  };
  const nhayToi = async id => {
    const pid = S.p, thay = () => G(`[data-tins] [data-tin="${id}"]`), sang = () => saukhi(() => { const h = thay(); if (!h) return; h.scrollIntoView({ block: 'center' }); h.classList.remove('sang'); void h.offsetWidth; h.classList.add('sang'); dinh1 = false; nutXuong(); xemRoi(); });
    const d = S.tin.get(pid); if (d?.ds.some(t => t.id === id)) { veTin(); return sang(); }
    try {
      const r = await tai(`tin?p=${pid}&quanh=${id}`, r => { if (!r.ds.some(t => t.id === id)) return false; S.tin.set(pid, r); }); if (S.p !== pid) return;
      if (r.ds.some(t => t.id === id)) { veTin(); return sang(); }
      const c = await taiCd(id); if (S.p !== pid) return; if (!S.tin.has(pid)) await taiTin(pid); veTin(); saukhi(cuoi1); nhay = id; den({ p: pid, cd: c.goc.id }); /* tin nằm trong một chủ đề */
    } catch (e) { loi(e); if (!S.tin.has(pid)) { await taiTin(pid).catch(() => { }); if (S.p !== pid) return; if (S.tin.has(pid)) { veTin(); saukhi(cuoi1); } else ve(G('[data-dau-dong]'), trong('Chưa tải được tin', e.message, html`<button type="button" class="nut" data-tai-tin>Thử lại</button>`)); } }
  };
  const veTin = () => {
    const p = S.phong.get(S.p), d = S.tin.get(S.p), o = goc && G('[data-tins]'), cho = p && o ? dangGui(p.id) : []; if (!p || !o) return;
    if (!d) return V.khop(o, V.dongTin(cho)); /* chưa tải được phòng mà đã gửi: vẫn thấy tin mình đang gửi */
    const c = G('[data-cuon]'), n = o.childElementCount, cuoiCu = o.lastElementChild?._k;
    ve(G('[data-dau-dong]'), d.truoc ? html`<p class="mo cnb-khong">Kéo lên để xem tin cũ hơn</p>` : html`<div class="cnb-mo-dau">${V.ddPhong(p, 'lon')}<b>${V.tenPhong(p)}</b><p class="mo">${p.kieu === 'nhom' ? p.mo_ta || 'Đây là lúc bắt đầu của nhóm.' : V.kia(p) === S.toi ? 'Chỗ ghi chú riêng, chỉ mình bạn thấy.' : 'Chỉ hai người thấy các tin ở đây.'}</p></div>`);
    V.khop(o, V.dongTin([...d.ds, ...cho], { doc: d.sau ? [] : p.tv, moiTu }));
    const moi = n && cuoiCu !== o.lastElementChild?._k; if (dinh1 && !d.sau) { c.scrollTop = c.scrollHeight; xemRoi(); } else nutXuong(moi);
  };
  /* Đã xem: chỉ khi thật sự đang nhìn cuối cuộc trò chuyện */
  const xemRoi = tre(() => {
    const p = S.phong.get(S.p), d = S.tin.get(S.p), t = d?.ds.filter(so).at(-1); if (!p || !t || d.sau || !dinh1 || !hienMan() || !document.hasFocus() || t.id <= p.doc_den) return;
    p.doc_den = t.id; p.chua = p.nhac = 0; NB.veDs(); goi('xem', { p: p.id, den: t.id }).then(r => { NB.datSo(r.so); NB.veDs(); App.TB?.tai(); }).catch(() => { p.doc_den = 0; });
  }, 250);

  /* ---------- Gửi, thả icon ---------- */
  const _bay = () => { const n = new Date(); return `${_iso(n)}T${n.toTimeString().slice(0, 8)}`; };
  const day = async (t, than) => {
    try { if (typeof than.anh === 'function') than.anh = await than.anh(); const r = await goi('gui', than, 30000); NB.nhanTin([r.tin]); if (than.goc) S.goc && xemCd(); }
    catch (e) { t.cho = 'loi'; t.vi = e.message; veTin(); veCd(); }
  };
  const gui = (pid, goc_, { nd, anh, xem, caNhom }) => {
    const khoa = NB.khoa(), t = { id: 'c' + khoa, khoa, p: pid, tk_id: S.toi, kieu: 'tin', nd, luc: _bay(), cho: 'dang', ...(xem.length ? { anh: xem } : {}), ...(goc_ ? { goc_id: goc_, ca_nhom: caNhom ? 1 : 0 } : {}) };
    t.than = { p: pid, nd, anh, khoa, ...(goc_ ? { goc: goc_, ca_nhom: caNhom } : {}) };
    const them = () => { veTin(); veCd(!!goc_); if (!goc_) cuoi1(); }; choGui.set(khoa, t);
    if (!goc_ && S.tin.get(pid)?.sau) taiTin(pid).then(them, them); else them();
    moiTu = 0; day(t, t.than);
  };
  const suaTin = async (id, nd) => { const r = await goi('sua', { id, nd }); NB.nhanTin([r.tin]); };
  const cuoiCuaToi = ds => ds?.filter(t => so(t) && t.tk_id === S.toi && !t.xoa && ['tin', 'viec'].includes(t.kieu) && !t.chuyen).at(-1);
  const thaIcon = (t, i) => {
    const cu = t.icon, ai = cu?.[i] || [], co = !ai.includes(S.toi), m = {}; /* mỗi người một icon trên một tin: thả icon khác là thay icon cũ */
    for (const [k, a] of Object.entries({ ...cu, [i]: ai })) { const con = a.filter(n => n !== S.toi); if (co && k === i) con.push(S.toi); if (con.length) m[k] = con; }
    t.icon = Object.keys(m).length ? m : undefined; veTin(); veCd(); goi('icon', { id: t.id, icon: i, co }).then(r => NB.nhanTin([r.tin])).catch(e => { t.icon = cu; veTin(); veCd(); loi(e); });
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
      gui: m => gui(p.id, id, m), sua: suaTin, suaCuoi: () => cuoiCuaToi(S.cd.get(id)?.ds), them: html`<label class="cnb-ca-nhom" title="Trả lời hiện cả ở cuộc trò chuyện chính"><input type="checkbox" name="ca_nhom">${p.kieu === 'nhom' ? 'Gửi cả vào nhóm' : 'Gửi cả ra ngoài'}</label>` });
    veCd(true); const n = nhay; nhay = 0; saukhi(() => { o2?.nhin(); const h = n && G(`[data-tins2] [data-tin="${n}"]`); if (h) { h.scrollIntoView({ block: 'center' }); h.classList.add('sang'); } });
  };
  const veCd = xuong => {
    const c = S.cd.get(S.goc), o = goc && G('[data-tins2]'), k = goc && G('[data-cuon2]'); if (!c || !o) return;
    const doc = Object.entries(c.goc.tl?.doc || {}).map(([i, d]) => [+i, 0, d, d]), n = c.ds.filter(t => !t.xoa).length;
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
    if (!giu) trangX = 1; const TEN = { cd: 'Chủ đề của tôi', viec: 'Việc được giao', tb: 'Thông báo CRM' }[x];
    if (!giu) ve(g, html`${dau(TEN)}<div class="cnb-cuon"><p class="mo cnb-khong">Đang tải</p></div>`);
    try {
      if (x === 'cd') {
        const r = await goi(`chu-de-cua-toi?da=${NB.MA}&trang=${trangX}`); if (xx !== x) return; const y = $('.cnb-cuon', g)?.scrollTop || 0;
        ve(g, html`${dau(TEN)}<div class="cnb-cuon"><div class="cnb-the-ds">${r.ds.length ? r.ds.map(({ goc: t, cuoi, chua }) => { const p = S.phong.get(t.p); return p ? html`<button type="button" class="cnb-the ${chua ? 'moi' : ''}" data-mo-cd="${t.id}" data-tp="${t.p}"><small>${V.tenPhong(p)}</small><span class="cnb-the-goc">${V.dd(t.tk_id)}<span><b>${V.ten(t.tk_id)}</b><span>${V.gon(t)}</span></span></span><span class="cnb-the-tl">${V.dd(cuoi.tk_id, 'be')}<span><b>${cuoi.tk_id === S.toi ? 'Bạn' : V.ten(cuoi.tk_id)}</b> ${V.gon(cuoi)}</span><time>${V.luc(cuoi.luc)}</time></span><em>${chua ? `${chua} trả lời mới` : `${t.tl?.n || 0} trả lời`}</em></button>` : ''; }) : trong('Chưa có chủ đề nào', 'Bấm nút Trả lời ở một tin để bàn riêng về tin đó, cả nhóm vẫn theo dõi được.')}</div>${trangX > 1 || r.con ? html`<div class="cnb-qua-trang"><button type="button" class="nut be" data-qua="-1" ${trangX > 1 ? '' : 'disabled'}>Trang trước</button><button type="button" class="nut be" data-qua="1" ${r.con ? '' : 'disabled'}>Trang sau</button></div>` : ''}</div>`); $('.cnb-cuon', g).scrollTop = y;
      } else if (x === 'viec') {
        const moi = soDong(), [r, ph] = await Promise.all([goi(`viec?cua=${cua === 'giao' ? 'giao' : 'toi'}&xong=${cua === 'xong' ? 1 : 0}&trang=${trangX}&moi=${moi}&da=${NB.MA}`), App.TB.goi(`viec/gon?cua=${cua === 'giao' ? 'giao' : 'toi'}${cua === 'xong' ? '&xong=1' : ''}`)]); if (xx !== x) return; const y = $('.cnb-cuon', g)?.scrollTop || 0; S.viec = r.ds = r.ds.filter(t => t.viec);
        ve(g, html`${dau(TEN, ph.quan_ly ? html`<button type="button" class="nut chinh cnb-nut-giao" data-giao-viec>${icon('them')}Giao việc</button>` : '')}<div class="cnb-cuon"><div class="cnb-loc-viec"><div class="tab" role="group" aria-label="Lọc việc">${[['toi', 'Tôi cần làm'], ['giao', 'Tôi giao'], ['xong', 'Đã xong']].map(([k, t]) => html`<button type="button" data-cua="${k}" aria-pressed="${String(k === cua)}">${t}</button>`)}</div>${phanTrang({ tong: r.tong, trang: trangX, moi })}</div>${trangX === 1 && ph.ds.length ? html`<h2 class="cnb-muc-viec">Phiếu việc <small>${ph.tong}</small></h2><div class="cnb-the-ds">${ph.ds.map(V.phieu)}${ph.tong > ph.ds.length ? html`<button type="button" class="nut" data-het-phieu>Xem đủ ${ph.tong} phiếu việc</button>` : ''}</div>${r.ds.length ? html`<h2 class="cnb-muc-viec">Giao nhanh trong chat <small>${r.tong}</small></h2>` : ''}` : ''}<div class="cnb-the-ds">${r.ds.length ? r.ds.map(t => { const p = S.phong.get(t.p); return p ? html`<div class="cnb-the" data-tin="${t.id}"><small>${V.ten(t.viec.boi)} giao trong ${p.kieu === 'nhom' ? p.ten : 'tin nhắn riêng'}, ${V.luc(t.luc)}<button type="button" data-toi="${t.id}" data-tp="${t.p}">Mở trong chat</button></small>${V.theViec(t)}</div>` : ''; }) : ph.ds.length ? '' : trong(cua === 'toi' ? 'Bạn không còn việc nào' : cua === 'giao' ? 'Bạn chưa giao việc nào còn dở' : 'Chưa có việc nào xong', ph.quan_ly ? 'Bấm Giao việc ở góc trên, hoặc nút Giao việc ở ô soạn tin.' : 'Việc được giao sẽ hiện ở đây và ở chuông.')}</div></div>`); $('.cnb-cuon', g).scrollTop = y;
      } else if (x === 'tb') {
        const moi = 20, r = await App.TB.goi(`tb?loc=tat&moi=${moi}&trang=${trangX}`); if (xx !== x) return; S.tb = r.ds;
        ve(g, html`${dau(TEN, r.chua ? html`<button type="button" class="nut be" data-doc-het>Đánh dấu đã đọc</button>` : '')}<div class="cnb-cuon">${r.tong > moi ? html`<div class="cnb-loc-viec">${phanTrang({ tong: r.tong, trang: trangX, moi, coTrang: [20] })}</div>` : ''}<div class="cnb-tb" data-tb>${r.ds.length ? App.TB.nhom(r.ds) : trong('Chưa có thông báo nào', 'Khách mới, đơn vướng, việc cần làm từ CRM sẽ hiện ở đây.')}</div></div>`); App.TB.dat(r); App.TB.gan($('[data-tb]', g), () => S.tb, roi => roi || veXem(true));
      }
    } catch (e) { if (xx === x && !giu) ve($('.cnb-cuon', g), trong('Chưa tải được', e.message, html`<button type="button" class="nut" data-lai-x>Thử lại</button>`)); }
  };

  /* ---------- Bấm vào tin ---------- */
  const tinO = el => { const h = el.closest('[data-tin]'), k = h?.dataset.tin; if (!k) return null; const hop = t => String(t.id) === k; return S.tin.get(S.p)?.ds.find(hop) || S.cd.get(S.goc)?.ds.find(hop) || [S.cd.get(S.goc)?.goc].find(t => t && hop(t)) || [...choGui.values()].find(hop) || S.viec?.find(hop); };
  NB.o = { goc: () => goc, thaIcon, sua: (t, noi) => (noi === 'cd' ? o2 : o1)?.sua(t), boNhap: id => { o1?.bo(id); o2?.bo(id); }, veLai: () => { veTin(); veCd(); } };

  const dung = () => {
    goc = document.createElement('div'); goc.className = 'cnb';
    ve(goc, html`<aside class="cnb-ds" aria-label="Các cuộc trò chuyện"><header class="cnb-dau"><h1>Chat nội bộ</h1><button type="button" class="nut-icon" data-cai title="Cách báo tin" aria-label="Cách báo tin">${icon('caidat')}</button><button type="button" class="nut-icon" data-tao-moi title="Tạo mới" aria-label="Tạo mới">${icon('them')}</button></header><div class="cnb-chon-tim">${icon('tim')}<input type="search" data-tim placeholder="Tìm người, nhóm, tin nhắn" aria-label="Tìm người, nhóm, tin nhắn" autocomplete="off"></div><div class="cnb-cuon" data-ds></div></aside><section class="cnb-giua" data-giua aria-label="Cuộc trò chuyện"></section><aside class="cnb-ben" data-ben aria-label="Chủ đề"></aside>`);
    const bam = (sel, fn) => on(goc, 'click', sel, fn), nhomO = b => b.closest('[data-ben]') ? 'cd' : 'phong';
    bam('[data-p]', b => den({ p: +b.dataset.p })); bam('[data-x]', b => den({ x: b.dataset.x })); bam('[data-lui]', lui); bam('[data-dong-cd]', () => dienThoai() ? lui() : den({ p: S.p }));
    bam('[data-nguoi]', b => App.lam(b, () => NB.moRieng(+b.dataset.nguoi))); bam('[data-tao]', () => NB.hopNhom()); bam('[data-rieng]', () => NB.hopNguoi());
    bam('[data-tao-moi]', b => App.menu(b, [{ ten: 'Nhắn riêng', icon: 'chat', lam: () => NB.hopNguoi() }, { ten: 'Tạo nhóm', icon: 'nb_nhom', lam: () => NB.hopNhom() }]));
    bam('[data-o-tt]', b => NB.oTT(+b.dataset.oTt));
    bam('[data-cai]', b => App.menu(b, [{ ten: NB.baoMay() ? 'Tắt báo tin ra màn hình máy này' : 'Bật báo tin ra màn hình máy này', icon: 'chuong', lam: async () => { if (NB.baoMay()) { NB.baoMay(false); return App.toast('Đã tắt báo ra màn hình'); } if (!window.Notification) return App.toast('Trình duyệt này không báo ra màn hình được', 'loi'); if (await Notification.requestPermission() !== 'granted') return App.toast('Trình duyệt đang chặn thông báo. Bấm biểu tượng ổ khóa cạnh địa chỉ web để mở', 'loi'); NB.baoMay(true); App.toast('Đã bật. Có tin riêng hoặc nhắc tên lúc bạn ở cửa sổ khác thì máy báo'); } }]));
    bam('[data-toi]', b => den({ p: +b.dataset.tp, tin: +b.dataset.toi })); bam('[data-mo-cd]', b => den({ p: +b.dataset.tp, cd: +b.dataset.moCd }));
    bam('[data-tt]', () => NB.hopTin(S.p)); bam('[data-xuong]', async () => { const p = S.p; if (S.tin.get(p)?.sau) try { await taiTin(p); dinh1 = true; if (S.p === p) veTin(); } catch (e) { return loi(e); } cuoi1(); }); bam('[data-tai-tin]', () => moPhong(S.p)); bam('[data-lai-x]', () => veXem());
    bam('[data-tim-trong]', () => { const p = S.phong.get(S.p), d = App.modal({ tieuDe: 'Tìm trong ' + V.tenPhong(p), than: html`<div class="cnb-chon"><div class="cnb-chon-tim">${icon('tim')}<input type="search" placeholder="Gõ chữ cần tìm, không cần dấu" aria-label="Tìm" autocomplete="off"></div><div class="cnb-chon-ds cao" data-kq></div></div>` }); let l = 0;
      d.addEventListener('keydown', e => { if (e.key === 'Enter') e.preventDefault(); }); on(d, 'input', '[type=search]', tre(async i => { const n = ++l; if (!i) return; try { const r = await goi(`tim?p=${p.id}&q=${encodeURIComponent(i.value)}`); if (n === l) ve($('[data-kq]', d), r.ds.length ? r.ds.map(t => html`<button type="button" class="cnb-p" data-t="${t.id}">${V.dd(t.tk_id)}<span class="cnb-p-ten"><b>${V.ten(t.tk_id)}</b><small>${V.gon(t)}</small></span><span class="cnb-p-phai"><time>${V.luc(t.luc)}</time></span></button>`) : i.value.trim().length > 1 ? html`<p class="mo cnb-khong">Không có tin nào khớp</p>` : ''); } catch (e) { loi(e); } }, 300)); on(d, 'click', '[data-t]', b => { d.dong(); den({ p: p.id, tin: +b.dataset.t }); }); });
    on(goc, 'input', '[data-tim]', tre(i => { const o = i || G('[data-tim]'); q = o.value.trim(); tim(); }, 220));
    bam('[data-cua]', b => { cua = b.dataset.cua; trangX = 1; veXem(true); }); bam('.phan-trang [data-trang]', b => { trangX = +b.dataset.trang; veXem(true); }); on(goc, 'change', '.phan-trang [name=moi]', s => { nho.dat('dong', s.value); trangX = 1; veXem(true); }); bam('[data-qua]', b => { trangX += +b.dataset.qua; veXem(true); }); bam('[data-doc-het]', b => App.lam(b, async () => { App.TB.dat(await App.TB.goi('tb/doc', { het: true })); await veXem(true); }));
    bam('[data-tin] [data-icon]', b => thaIcon(tinO(b), b.dataset.icon)); bam('[data-anh]', b => { const t = tinO(b); if (t && so(t)) NB.hopAnh(t, +b.dataset.anh); });
    /* Tin dài, việc giao nhiều người: mở ra, thu lại; nhớ để lần vẽ sau vẫn giữ */
    on(goc, 'click', '[data-mo-rong]', b => { const k = b.dataset.moRong, mo = !S.mo.has(k); mo ? S.mo.add(k) : S.mo.delete(k); const h = b.closest('[data-gon]'); h.classList.toggle('mo', mo); b.setAttribute('aria-expanded', String(mo)); $('span', b).textContent = mo ? 'Thu gọn' : b.dataset.chu; });
    on(goc, 'click', '[data-phieu]', b => { const t = tinO(b), nguoi = b.dataset.phieu; moMT(b, mt => mt.tuChat(t.id, +nguoi), `tuchat=${t.id}&nguoi=${nguoi}`); });
    on(goc, 'click', '[data-mo-phieu]', b => moMT(b, mt => mt.moViec(+b.dataset.moPhieu), 'viec=' + b.dataset.moPhieu)); on(goc, 'click', '[data-het-phieu]', () => App.TB.di(cua === 'giao' ? 'muc-tieu?tab=giao&giao=' + S.toi : 'muc-tieu?tab=toi')); on(goc, 'click', '[data-giao-viec]', b => moMT(b, mt => mt.giao({}), 'tao=0'));
    on(goc, 'change', '[data-viec]', async i => {
      const t = tinO(i), nguoi = +i.dataset.viec, gui = async kq => { const r = await goi('viec/xong', { id: t.id, nguoi, xong: !!kq, ...(kq ? { kq: kq.nd, anh: kq.anh } : {}) }); NB.nhanTin([r.tin]); if (xx === 'viec') setTimeout(() => xx === 'viec' && veXem(true), 500); };
      if (!i.checked) return App.lam(i, () => gui()).then(ok => { if (!ok) i.checked = true; });
      /* Tích xong thì phải gửi kết quả; bỏ ngang thì ô trở lại chưa tích */
      i.checked = false; try { await App.viecChung(); } catch (e) { return loi(e); }
      App.VC.ketQua({ ten: NB.chuThuong(t.nd, V.ten), tieuDe: nguoi === S.toi ? '' : `Đánh dấu xong giúp ${V.ten(nguoi)}?`, link: false, dai: 500, duong: '/tt/api/tc/anh', bao: 'Đã xong', gui });
    });
    bam('[data-lam]', b => {
      const t = tinO(b), l = b.dataset.lam; if (!t) return;
      if (l === 'icon') return NB.chonIcon(b, i => thaIcon(t, i)); if (l === 'tl') return den({ p: t.p, cd: t.goc_id || t.id }); if (l === 'chuyen') return NB.hopChuyen([t]); if (l === 'ai-xem') return NB.hopXem(t, S.phong.get(t.p));
      if (l === 'them') return NB.moLenh(t, nhomO(b), b); if (l === 'mo-ht') { const c = JSON.parse(t.chuyen); return c.viec ? den({ p: t.p, tin: c.viec }) : App.TB.di(c.duong); }
      if (l === 'gui-lai') { t.cho = 'dang'; veTin(); veCd(); return day(t, t.than); } if (l === 'bo') { choGui.delete(t.khoa); veTin(); veCd(); }
    });
    /* Điện thoại: chạm giữ một tin để mở bảng lệnh */
    let hen = 0, x0 = 0, y0 = 0; const thoi = () => clearTimeout(hen);
    goc.addEventListener('touchstart', e => { thoi(); const h = e.target.closest('.cnb-tin'); if (!h || S.chon || e.touches.length > 1 || e.target.closest('a, input, label')) return; [x0, y0] = [e.touches[0].clientX, e.touches[0].clientY]; hen = setTimeout(() => { const t = tinO(h); if (!t || t.an || !so(t)) return; navigator.vibrate?.(12); document.activeElement?.blur(); NB.moLenh(t, nhomO(h)); }, 430); }, { passive: true });
    goc.addEventListener('touchmove', e => { if (Math.hypot(e.touches[0].clientX - x0, e.touches[0].clientY - y0) > 10) thoi(); }, { passive: true }); for (const ev of ['touchend', 'touchcancel']) goc.addEventListener(ev, thoi, { passive: true });
    goc.addEventListener('contextmenu', e => { if (camUng() && e.target.closest('.cnb-tin') && !e.target.closest('a')) return e.preventDefault();
      const h = e.target.closest('.cnb-tin'), t = !camUng() && !S.chon && h && !e.target.closest('a, img, input') && String(getSelection()) === '' && tinO(h); if (!t || t.an || !so(t)) return; e.preventDefault(); NB.moLenh(t, nhomO(h), { x: e.clientX, y: e.clientY }); }); /* máy tính: bấm phải. Đang bôi chữ thì để menu của trình duyệt */
    /* Máy tính: thanh thả icon, trả lời nằm sát cạnh tin; hết chỗ thì nằm ngay trên góc tin */
    let tinCong = null;
    const canhCong = e => {
      const h = e.target.closest('.cnb-tin'); if (h === tinCong) return; tinCong = h;
      const c = h && $(':scope > .cnb-cong', h), ds = c ? $$(':scope > .cnb-than :is(.cnb-nd, .cnb-anh button, .cnb-viec, .cnb-xoa, .cnb-ph, .nut)', h).map(x => x.getBoundingClientRect()).filter(r => r.width) : []; if (!ds.length) return;
      const k = h.getBoundingClientRect(), w = c.offsetWidth, cao = c.offsetHeight, minh = h.classList.contains('minh'), trai = Math.min(...ds.map(r => r.left)) - k.left, phai = Math.max(...ds.map(r => r.right)) - k.left, tren = ds[0].top - k.top;
      const x = minh ? trai - w - 6 : phai + 6, vua = x >= 6 && x + w <= k.width - 6;
      c.style.right = 'auto'; c.style.left = Math.max(6, Math.min(vua ? x : minh ? trai : phai - w, k.width - w - 6)) + 'px'; c.style.top = (vua ? tren + (Math.min(ds[0].height, 44) - cao) / 2 : tren - cao + 8) + 'px';
    };
    goc.addEventListener('mouseover', canhCong); goc.addEventListener('focusin', canhCong);
    NB.ganChon(goc); bam('[data-ghim-het]', () => NB.hopGhim(S.phong.get(S.p)));
    /* Kéo ảnh thả vào */
    goc.addEventListener('dragover', e => { if (e.dataTransfer?.types.includes('Files') && e.target.closest('[data-giua], [data-ben]') && S.p) { e.preventDefault(); goc.classList.add('keo-anh'); } }); goc.addEventListener('dragleave', e => { if (!goc.contains(e.relatedTarget)) goc.classList.remove('keo-anh'); });
    goc.addEventListener('drop', e => { goc.classList.remove('keo-anh'); if (!e.dataTransfer?.files.length) return; e.preventDefault(); (e.target.closest('[data-ben]') ? o2 : o1)?.them(e.dataTransfer.files); });
    goc.addEventListener('keydown', e => { if (e.key === 'Escape' && S.chon && !$('dialog[open]')) return NB.thoiChon(); if (e.key === 'Escape' && S.goc && !e.defaultPrevented && !$('dialog[open]')) den({ p: S.p }); });
  };
  for (const ev of ['focus', 'visibilitychange']) (ev === 'focus' ? window : document).addEventListener(ev, () => { if (hienMan()) { xemRoi(); xemCd(); } });

  NB.man = async (el, c) => {
    await napDau(); if (!goc) dung();
    const cu = ['[data-ds]', '[data-cuon]', '[data-cuon2]'].map(s => [G(s), G(s)?.scrollTop]); el.append(goc);
    ap(c, !G('[data-giua]').childElementCount); saukhi(() => { for (const [k, y] of cu) if (k?.isConnected) k.scrollTop = k.matches('[data-cuon]') && dinh1 || k.matches('[data-cuon2]') && dinh2 ? k.scrollHeight : y; xemRoi(); });
  };
})();
