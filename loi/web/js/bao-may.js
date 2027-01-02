'use strict';
/* Báo tin cho dễ thấy, dùng chung cho Trung tâm và mọi dự án: tiếng "ting ting", thẻ báo nổi trong trang, thông báo ra màn hình điện thoại, máy tính.
   App.BM: ting(khoa, thử, trầm), trầm là tiếng riêng của tin cập nhật phần mềm, the(tin), bat(), tat(), dang(), co(), dangKy(). chuong.js, trao-doi.js, diem-danh.js gọi vào đây.
   Đã đóng CRM vẫn báo được là nhờ sw.js (trình duyệt đánh thức, sw.js tự hỏi /tt/api/tb/day). Khóa nhớ theo máy, chung cho mọi dự án */
(() => {
  const TT = document.documentElement.dataset.ma === 'tt', goi = (d, than) => TT ? than ? api.post('/tt/api/' + d, than) : api._goi('/tt/api/' + d) : trungTam(d, than);
  const nhoM = (k, v) => { try { return v === undefined ? localStorage.getItem('hp-' + k) : localStorage.setItem('hp-' + k, v); } catch { return null; } };
  const iPhone = /iPhone|iPad|iPod/.test(navigator.userAgent) || navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1, daCai = matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;

  /* ---------- Tiếng ting ting ---------- */
  let am = null;
  const mo = () => { try { am ||= new (window.AudioContext || window.webkitAudioContext)(); if (am.state === 'suspended') am.resume().catch(() => { }); } catch { /* máy không phát được tiếng */ } };
  for (const k of ['pointerdown', 'keydown']) addEventListener(k, mo, { capture: true, passive: true }); /* trình duyệt chỉ cho kêu sau khi người dùng chạm vào trang */
  const not = (f, t, to) => { for (const [k, v, dai] of [[1, to, .9], [2.76, to * .32, .45], [5.4, to * .12, .2]]) { const o_ = am.createOscillator(), g = am.createGain(); o_.frequency.value = f * k; g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(v, t + .008); g.gain.exponentialRampToValueAtTime(.0001, t + dai); o_.connect(g).connect(am.destination); o_.start(t); o_.stop(t + dai + .05); } };
  /* khoa: mã của tin. Mở nhiều thẻ thì chỉ một thẻ kêu, một tin chỉ kêu một lần. tram: tin cập nhật phần mềm, ba nốt trầm chậm đi xuống, khác hẳn hai tiếng ting cao của việc, khách, đơn */
  const ting = (khoa = '', thu = false, tram) => {
    if (!thu && nhoM('tieng') === '0') return false;
    if (!am || am.state !== 'running') return false;
    const [cu, luc] = (nhoM('ting') || '').split('|'); if (!thu && (Date.now() - (+luc || 0) < 1200 || khoa && cu === String(khoa))) return false;
    nhoM('ting', `${khoa}|${Date.now()}`); const t = am.currentTime + .02; (tram ? [[587, 0], [440, .28], [330, .56]] : [[1318.5, 0], [1760, .19]]).forEach(([f, s]) => not(f, t + s, .34)); return true;
  };

  /* ---------- Thẻ báo nổi trong trang ---------- */
  let hop = null;
  const noi = () => { if (!hop?.isConnected) { hop = document.createElement('section'); hop.className = 'bm-hop'; hop.popover = 'manual'; hop.setAttribute('aria-label', 'Thông báo mới'); document.body.append(hop); } if (hop.matches(':popover-open')) hop.hidePopover(); hop.showPopover(); return hop; }; /* mở lại để luôn nằm trên hộp thoại */
  const bo = t => { if (!t.isConnected || t.classList.contains('di')) return; t.classList.add('di'); setTimeout(() => { t.remove(); if (hop && !hop.children.length && hop.matches(':popover-open')) hop.hidePopover(); }, 180); };
  /* {khoa, tieu, nd, noi, icon, mau, gap, lau (giây, 0 là giữ tới khi bấm), mo: việc làm khi bấm tiêu đề, nut: [[tên, việc]], anh (html thay biểu tượng)} */
  const the = n => {
    const h = noi(); for (const c of $$('[data-bm]', h)) if (c.dataset.bm === String(n.khoa)) c.remove(); while (h.children.length > 2) h.firstChild.remove();
    const t = document.createElement('article'); t.className = `bm-the ${n.gap ? 'gap' : ''}`; t.dataset.bm = n.khoa; t.setAttribute('role', n.gap ? 'alert' : 'status');
    ve(t, html`<span class="bm-i ${n.mau || ''}">${n.anh || icon(n.icon || 'chuong')}</span><div><small>${n.noi || 'CRM'}</small><b>${n.mo ? html`<button type="button" class="tb-ten" data-mo>${n.tieu}</button>` : n.tieu}</b>${n.nd ? html`<p>${n.nd}</p>` : ''}</div><button type="button" class="nut-icon bm-x" data-dong aria-label="Đóng">${icon('dong')}</button>
      ${n.nut?.length ? html`<footer>${n.nut.map(([ten], i) => html`<button type="button" class="nut ${i ? '' : 'chinh'}" data-n="${i}">${ten}</button>`)}</footer>` : ''}`);
    on(t, 'click', '[data-dong]', () => bo(t)); on(t, 'click', '[data-mo]', () => { bo(t); n.mo(); }); on(t, 'click', '[data-n]', b => { bo(t); n.nut[b.dataset.n][1]?.(); }); h.append(t);
    if (n.lau !== 0) { let het = 0; const hen = () => { clearTimeout(het); het = setTimeout(() => bo(t), (n.lau || 12) * 1000); }; hen(); t.addEventListener('pointerenter', () => clearTimeout(het)); t.addEventListener('pointerleave', hen); }
    return () => bo(t);
  };

  /* ---------- Thông báo ra màn hình ---------- */
  const co = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;
  let day = false; /* máy này đang nhận được tin đẩy */
  const dang = () => co() && Notification.permission === 'granted' && nhoM('bao') !== '0';
  const byte = s => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)), bang = (a, b) => a && a.byteLength === b.length && new Uint8Array(a).every((x, i) => x === b[i]);
  const dangKy = async () => {
    if (!dang()) return false;
    const r = await navigator.serviceWorker.register('/sw.js', { scope: '/' }), khoa = byte((await goi('tb/may')).khoa); await navigator.serviceWorker.ready.catch(() => { });
    let s = await r.pushManager.getSubscription(); if (s && !bang(s.options.applicationServerKey, khoa)) { await s.unsubscribe(); s = null; }
    s ||= await r.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: khoa }); await goi('tb/may', { dau: s.endpoint }); return day = true;
  };
  const CHAN = 'Trình duyệt đang chặn thông báo của CRM. Bấm biểu tượng ổ khóa cạnh địa chỉ web, mở Thông báo rồi thử lại';
  const bat = async () => {
    mo(); if (!co()) throw new Error(iPhone && !daCai ? 'Trên iPhone: bấm nút Chia sẻ của Safari, chọn Thêm vào Màn hình chính, rồi mở CRM từ biểu tượng đó' : 'Trình duyệt này chưa báo ra màn hình được. Dùng Chrome, Edge hoặc Cốc Cốc bản mới');
    if (await Notification.requestPermission() !== 'granted') throw new Error(CHAN); nhoM('bao', '1');
    try { await dangKy(); } catch (e) { if (e?.name === 'AbortError' || e?.name === 'NotAllowedError') throw new Error('Trình duyệt chưa nối được dịch vụ báo tin. CRM còn mở thì vẫn báo; thử bật lại sau ít phút'); throw e; }
  };
  const tat = async () => { nhoM('bao', '0'); day = false; const s = await (await navigator.serviceWorker?.getRegistration('/'))?.pushManager.getSubscription(); if (s) { await goi('tb/may/bo', { dau: s.endpoint }).catch(() => { }); await s.unsubscribe(); } };

  /* Tin từ sw.js: có tin mới thì hỏi ngay, khỏi chờ nhịp; bấm vào thông báo thì mở đúng chỗ */
  navigator.serviceWorker?.addEventListener('message', e => { if (e.data?.hp === 'moi') App.TB?.tai(); else if (e.data?.hp === 'mo' && /^\/(?!\/)/.test(e.data.mo)) location.assign(e.data.mo); });
  /* Mở từ thông báo (?tb=<mã>): tin đó coi như đã đọc. Nhớ mã ngay lúc tải tệp vì Trung tâm dọn phần sau dấu ? trước khi gọi tới đây */
  let tb = +new URL(location.href).searchParams.get('tb');
  const tuTin = () => { const i = tb, u = new URL(location.href); if (!i) return; tb = 0; u.searchParams.delete('tb'); history.replaceState(history.state, '', u.pathname + u.search + u.hash); goi('tb/doc', { id: i }).then(r => App.TB?.dat(r)).catch(() => { }); };

  /* ---------- Mời bật, mỗi máy một lần, Để sau thì bảy ngày nữa mới hỏi lại ---------- */
  const moi = () => {
    if (Date.now() - (+nhoM('moi-bao') || 0) < 7 * 864e5 || $('dialog[open],.tb-bang')) return; const sau = () => nhoM('moi-bao', String(Date.now()));
    if (co() && Notification.permission === 'default') the({ khoa: 'moi', icon: 'chuong', noi: 'Thông báo', tieu: `Bật thông báo trên ${dienThoai() ? 'điện thoại' : 'máy tính'} này`, nd: 'Có việc mới thì kêu ting ting và hiện lên màn hình, kể cả khi đã đóng CRM.', lau: 0, nut: [['Bật', async () => { sau(); if (await App.lam(null, bat)) { the({ khoa: 'xong', icon: 'xong', noi: 'Thông báo', tieu: 'Đã bật trên máy này', nd: 'Từ giờ có việc mới là bạn thấy ngay.', lau: 6 }); ting('', true); } }], ['Để sau', sau]] });
    else if (iPhone && !daCai && !co()) the({ khoa: 'moi', icon: 'chuong', noi: 'Thông báo', tieu: 'Nhận thông báo trên iPhone', nd: 'Bấm nút Chia sẻ của Safari, chọn Thêm vào Màn hình chính. Mở CRM từ biểu tượng đó rồi bật thông báo.', lau: 0, nut: [['Đã hiểu', sau]] });
  };
  /* chuong.js gọi khi đã đăng nhập */
  let lan = 0; const vao = () => { tuTin(); if (lan++) return; setTimeout(() => { if (!App.me) { lan = 0; return; } dang() ? dangKy().catch(() => { }) : moi(); }, 3500); };
  App.BM = { ting, the, bat, tat, dang, co, vao, dangKy, nhoM, day: () => day, iPhone: iPhone && !daCai };
})();
