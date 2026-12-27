'use strict';
/* Bản đồ bộ não từng dự án: não 3D (bo-nao-3d.js, chỉ tải khi mở màn) cùng bảng chi tiết. Năm chiều: ngang, dọc, sâu, trạng thái (màu), thời gian (thanh kéo).
   Máy không vẽ được 3D thì tự sang dạng Danh sách, đủ nội dung như bản 3D. */
(() => {
  const A = '/tt/api/bo-nao', TT = { c: 'Đã có', d: 'Đề xuất, chờ duyệt', t: 'Còn trống' };
  const khongDau = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd');
  const cham = t => html`<i class="bn-cham ${t}" aria-hidden="true"></i>`;
  const cach = luc => { if (!luc) return 'chưa có'; const p = Math.round((Date.now() - new Date(luc)) / 6e4); return p < 1 ? 'vừa xong' : p < 60 ? `${p} phút trước` : p < 1440 ? `${Math.round(p / 60)} giờ trước` : fmt.gio(luc); };
  let canh = null, hen = 0;

  App.page('bo-nao', {
    ten: 'Bản đồ bộ não', icon: 'nao',
    async render(el, q) {
      canh?.huy(); canh = null; clearInterval(hen);
      const [ds0] = await Promise.all([api.get(A), taiJs('/tt/js/bo-nao-3d.js').catch(() => { })]); let G = ds0;
      if (!G.ds.length) {
        ve(el, html`<div class="dau"><h1>Bản đồ bộ não</h1></div><div class="khoi">${trong('Chưa có bản đồ nào', 'Bấm Cập nhật từ Claude để đưa bản đồ bộ não các dự án lên đây.', html`<button type="button" class="nut chinh" data-cap>${icon('tai')}Cập nhật từ Claude</button>`)}</div>`);
        on(el.firstElementChild.parentElement, 'click', '[data-cap]', async b => { b.disabled = true; try { await api.post(A + '/cap-nhat', {}); App.toast('Đã ghi yêu cầu'); } catch (e) { App.toast(e.message, 'loi'); } }); return;
      }
      const ma = G.ds.some(d => d.ma === q.da) ? q.da : G.ds[0].ma, B = await api.get(A + '/xem', { ma });
      const MUC = B.vung.flatMap(v => v.muc.map(m => ({ ...m, v }))), theo = Object.fromEntries(MUC.map(m => [m.id, m])), noi = Object.fromEntries(MUC.map(m => [m.id, new Set(m.noi)]));
      for (const m of MUC) for (const n of m.noi) noi[n].add(m.id);
      const NG = [...new Set(MUC.map(m => m.ngay).filter(Boolean))].sort(), moi = MUC.filter(m => m.them_luc || m.doi_luc), S = { vung: '', muc: theo[q.muc] ? q.muc : '', tt: '', tim: '', moc: NG.length, dang: localStorage.getItem('bn:dang') === 'ds' ? 'ds' : '3d' };
      if (S.muc) S.vung = theo[S.muc].v.id;
      const coMoc = NG.length > 2, dat = m => (!S.tt || (S.tt === 'moi' ? moi.includes(m) : m.tt === S.tt)) && (!S.tim || S.tim.split(/\s+/).every(w => (m._k ||= khongDau([m.ten, m.mo, m.v.ten].join(' '))).includes(w))) && (S.moc >= NG.length || !m.ngay || m.ngay <= NG[S.moc]);
      const dem = t => MUC.filter(m => t === 'moi' ? moi.includes(m) : m.tt === t).length, ptc = d => Math.round(d.dem.c / Math.max(1, d.dem.c + d.dem.d + d.dem.t) * 100);

      ve(el, html`<div class="bn"><div class="dau bn-dau"><h1>Bản đồ bộ não</h1><div class="bn-nguon" data-nguon></div></div>
        <div class="bn-da" role="group" aria-label="Chọn bản đồ">${G.ds.map(d => html`<button type="button" data-da="${d.ma}" aria-pressed="${d.ma === ma}">${d.logo ? html`<img src="${d.logo}" alt="">` : html`<span class="bn-chu">${icon('nao')}</span>`}<span><b>${d.ten}</b><small>${d.dem.c + d.dem.d + d.dem.t} mục, ${ptc(d)}% đã có</small></span><i class="bn-ti" aria-hidden="true">${['c', 'd', 't'].map(t => html`<u class="${t}" style="flex:${d.dem[t]}"></u>`)}</i></button>`)}</div>
        <div class="bn-loc"><label class="bn-tim">${icon('tim')}<input type="search" placeholder="Tìm trong ${B.ten}" aria-label="Tìm trong bản đồ" maxlength="60"></label>
          <div class="bn-tt" role="group" aria-label="Lọc theo trạng thái">${[['', 'Tất cả', MUC.length], ...Object.entries(TT).map(([k, t]) => [k, t, dem(k)]), ...(moi.length ? [['moi', 'Mới đổi', moi.length]] : [])].map(([k, t, n]) => html`<button type="button" data-tt="${k}">${k ? cham(k) : ''}${t}<b>${n}</b></button>`)}</div>
          <div class="bn-dang" role="group" aria-label="Cách xem"><button type="button" data-dang="3d">${icon('nao')}Bộ não</button><button type="button" data-dang="ds">${icon('viec')}Danh sách</button></div></div>
        <div class="bn-than"><section class="bn-san" aria-label="Bộ não 3D của ${B.ten}"><div class="bn-canh"></div>
            <div class="bn-ten"><b>${B.ten}</b><span data-so></span></div>
            <div class="bn-nut"><button type="button" data-gan="0.8" aria-label="Phóng to" title="Phóng to">${icon('them')}</button><button type="button" data-gan="1.25" aria-label="Thu nhỏ" title="Thu nhỏ"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14"/></svg></button><button type="button" data-tren aria-label="Nhìn từ trên xuống" title="Nhìn từ trên xuống">${icon('dich')}</button><button type="button" data-quay aria-label="Tự xoay" title="Bật, tắt tự xoay">${icon('lap')}</button></div>
            ${coMoc ? html`<div class="bn-moc"><button type="button" data-phat aria-label="Xem bộ não lớn dần theo thời gian" title="Xem bộ não lớn dần theo thời gian"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg></button><input type="range" min="0" max="${NG.length}" value="${NG.length}" step="1" aria-label="Xem tri thức có tới ngày"><span data-moc></span></div>` : ''}</section>
          <aside class="bn-ben" aria-live="polite"></aside></div>
        <div class="bn-ds" hidden></div>
        <p class="mo bn-chan">Nội bộ. ${B.chan} Màu cho biết trạng thái: vàng đặc là đã có, vòng xanh là đề xuất chờ duyệt, vòng đứt màu cam là còn trống. Mốc thời gian lấy theo ngày ghi trong từng mục.</p></div>`);
      const goc = $('.bn', el), ben = $('.bn-ben', goc);

      /* ---- Bảng chi tiết ---- */
      const the = (m, co) => html`<article class="bn-the ${m.id === S.muc ? 'on' : ''}" data-the="${m.id}"><h3><button type="button" data-muc="${m.id}">${cham(m.tt)}<span>${m.ten}</span></button></h3>
        <p>${m.mo}</p><div class="bn-meta"><span class="bn-nhan-tt ${m.tt}">${TT[m.tt]}</span>${m.them_luc ? html`<span class="bn-moi">Mới thêm ${fmt.ngayNgan(m.them_luc)}</span>` : m.doi_luc ? html`<span class="bn-moi">${m.tt_cu ? `Từ "${TT[m.tt_cu]}"` : 'Vừa sửa'} ${fmt.ngayNgan(m.doi_luc)}</span>` : ''}${co ? html`<span>${m.v.ten}</span>` : ''}${m.link ? html`<a href="${m.link}" target="_blank" rel="noopener noreferrer">Mở nguồn${icon('phai')}</a>` : ''}</div>
        ${m.id === S.muc && noi[m.id].size ? html`<div class="bn-noi"><small>Nối với</small>${[...noi[m.id]].map(i => html`<button type="button" data-muc="${i}">${cham(theo[i].tt)}${theo[i].ten}</button>`)}</div>` : ''}</article>`;
      const dau = (t, mo, lui) => html`<header>${lui ? html`<button type="button" class="nut-icon" data-lui aria-label="Về toàn bộ não">${icon('trai')}</button>` : ''}<div><h2>${t}</h2>${mo ? html`<p class="mo">${mo}</p>` : ''}</div></header>`;
      const veBen = () => {
        const loc = MUC.filter(dat), v = B.vung.find(x => x.id === S.vung); let h;
        if (v) { const k = loc.filter(m => m.v === v); h = html`${dau(v.ten, v.mo, true)}${k.length ? k.map(m => the(m)) : trong('Vùng này không có mục hợp bộ lọc', 'Chọn Tất cả để xem đủ.')}`; }
        else if (S.tim || S.tt) h = html`${dau(`${loc.length} mục`, S.tt ? TT[S.tt] || 'Thêm hoặc sửa từ các lần cập nhật' : 'Gõ không dấu cũng được')}${loc.length ? loc.slice(0, 60).map(m => the(m, true)) : trong('Không thấy mục nào', 'Thử từ ngắn hơn.')}`;
        else {
          const bi = B.vung.map(x => ({ x, n: x.muc.length, c: x.muc.filter(m => m.tt === 'c').length }));
          h = html`${dau('Toàn cảnh', 'Bấm một vùng để bay vào trong.')}<div class="bn-vung">${bi.map(({ x, n, c }) => html`<button type="button" data-vung="${x.id}"><b>${x.ten}</b><span>${c}/${n}</span><i aria-hidden="true">${['c', 'd', 't'].map(t => html`<u class="${t}" style="flex:${x.muc.filter(m => m.tt === t).length}"></u>`)}</i></button>`)}</div>
            ${B.quyet.length ? html`<h2 class="bn-h">Cần quyết</h2>${B.quyet.map(k => html`<article class="bn-the"><h3>${k.muc ? html`<button type="button" data-muc="${k.muc}"><span>${k.hoi}</span></button>` : k.hoi}</h3><p><b>Nếu chậm:</b> ${k.cham}</p><p><b>Đề xuất:</b> ${k.khuyen}</p><div class="bn-meta"><span class="bn-nhan-tt t">Trước ${k.han}</span></div></article>`)}`
              : html`<h2 class="bn-h">Còn trống, nên chốt</h2>${MUC.filter(m => m.tt === 't').slice(0, 6).map(m => the(m, true))}`}`;
        }
        ve(ben, h);
      };
      const veDs = () => { const loc = new Set(MUC.filter(dat)); ve($('.bn-ds', goc), html`${B.vung.map(v => { const k = MUC.filter(m => m.v === v && loc.has(m)); return k.length ? html`<section class="khoi"><h2>${v.ten}</h2><p class="mo">${v.mo}</p>${k.map(m => the(m))}</section>` : ''; })}${loc.size ? '' : html`<div class="khoi">${trong('Không thấy mục nào', 'Đổi bộ lọc hoặc thử từ ngắn hơn.')}</div>`}`); };
      const veLai = cuon => {
        const ds = S.dang === 'ds' || !canh, loc = MUC.filter(dat); goc.classList.toggle('la-ds', ds); $('.bn-than', goc).hidden = ds; $('.bn-ds', goc).hidden = !ds;
        $$('[data-tt]', goc).forEach(b => b.setAttribute('aria-pressed', b.dataset.tt === S.tt)); $$('[data-dang]', goc).forEach(b => b.setAttribute('aria-pressed', b.dataset.dang === (ds ? 'ds' : '3d')));
        $('[data-so]', goc).textContent = loc.length === MUC.length ? `${MUC.length} mục, ${MUC.reduce((s, m) => s + noi[m.id].size, 0) / 2} liên kết` : `Đang hiện ${loc.length} trên ${MUC.length} mục`;
        if (coMoc) $('[data-moc]', goc).textContent = S.moc >= NG.length ? 'Tới hôm nay' : 'Tới ' + fmt.ngay(NG[S.moc]);
        canh?.hien({ vung: S.vung, muc: S.muc, thay: loc.length === MUC.length ? null : new Set(loc.map(m => m.id)) });
        ds ? veDs() : veBen(); if (cuon) { const t = $(`[data-the="${CSS.escape(S.muc)}"]`, ds ? goc : ben); ds || dienThoai() ? (t || ben).scrollIntoView({ block: ds ? 'center' : 'nearest', behavior: 'smooth' }) : t ? ben.scrollTo({ top: t.offsetTop - 70, behavior: 'smooth' }) : ben.scrollTo({ top: 0 }); }
      };
      const chonVung = i => { S.vung = i; S.muc = ''; veLai(true); }, chonMuc = i => { if (!theo[i]) return; if (!dat(theo[i])) { S.tt = S.tim = ''; S.moc = NG.length; $('.bn-tim input', goc).value = ''; if (coMoc) $('.bn-moc input', goc).value = S.moc; } S.muc = S.muc === i ? '' : i; S.vung = theo[i].v.id; veLai(true); };
      try { canh = window.NaoCanh?.($('.bn-canh', goc), { chonVung, chonMuc, mat: () => { canh = null; if (goc.isConnected) veLai(); } }) || null; canh?.dat(B); } catch (e) { console.error(e); canh = null; $('.bn-canh', goc).replaceChildren(); }
      if (!canh) $('[data-dang="3d"]', goc).hidden = true;

      /* ---- Cập nhật từ Claude ---- */
      const veNguon = () => ve($('[data-nguon]', goc), html`<span class="bn-kn ${G.cho ? 'cho' : ''}"><i aria-hidden="true"></i>${G.cho ? `Đang chờ Claude đọc, gửi ${cach(G.yc_luc)}` : `Claude đọc ${cach(G.xem_luc)}`}</span>${B.link ? html`<a class="nut" href="${B.link}" target="_blank" rel="noopener noreferrer">Bản gốc</a>` : ''}<button type="button" class="nut" data-su>${icon('dong_ho')}Lịch sử</button><button type="button" class="nut chinh" data-cap ${G.cho ? 'disabled' : ''}>${icon('tai')}${G.cho ? 'Đã gửi yêu cầu' : 'Cập nhật từ Claude'}</button>`);
      const hoiLai = () => { clearInterval(hen); if (G.cho) hen = setInterval(async () => { if (!goc.isConnected) return clearInterval(hen); if (document.hidden) return; try { const m = await api.get(A); if (!m.cho) { clearInterval(hen); App.toast('Bản đồ bộ não đã được cập nhật'); return App._ve(true); } G = m; veNguon(); } catch { } }, 60000); };
      on(goc, 'click', '[data-cap]', async b => { b.disabled = true; try { G = { ...G, ...await api.post(A + '/cap-nhat', {}) }; App.toast('Đã ghi yêu cầu. Claude đọc bản mới ở lượt gần nhất, màn này tự đổi khi xong'); } catch (e) { App.toast(e.message, 'loi'); } veNguon(); hoiLai(); });
      on(goc, 'click', '[data-su]', () => App.modal({ tieuDe: `Lịch sử cập nhật, ${B.ten}`, rong: 'nho', than: html`<ul class="bn-su">${B.lan.map(l => html`<li><b>${fmt.gio(l.luc)}</b><span>${l.them || l.doi || l.bot ? [l.them && `thêm ${l.them}`, l.doi && `sửa ${l.doi}`, l.bot && `bớt ${l.bot}`].filter(Boolean).join(', ') + ' mục' : 'Nạp bản đồ, không có mục nào đổi'}</span></li>`)}</ul><p class="mo">CRM đọc các trang Bản đồ bộ não trên Claude của công ty, theo lịch trong giờ làm việc hoặc khi có người bấm Cập nhật từ Claude.</p>` }));

      on(goc, 'click', '[data-da]', b => App.diToi('bo-nao', { da: b.dataset.da })); on(goc, 'click', '[data-vung]', b => chonVung(b.dataset.vung)); on(goc, 'click', '[data-lui]', () => chonVung('')); on(goc, 'click', '[data-muc]', b => { if (!b.closest('.bn-nhan')) chonMuc(b.dataset.muc); });
      on(goc, 'click', '[data-tt]', b => { S.tt = b.dataset.tt; S.vung = S.muc = ''; veLai(); }); on(goc, 'click', '[data-dang]', b => { S.dang = b.dataset.dang; localStorage.setItem('bn:dang', S.dang); veLai(); });
      on(goc, 'click', '[data-gan]', b => canh?.gan(+b.dataset.gan)); on(goc, 'click', '[data-tren]', () => canh?.thang()); on(goc, 'click', '[data-quay]', b => b.setAttribute('aria-pressed', !!canh?.quay()));
      $('[data-quay]', goc).setAttribute('aria-pressed', !!canh?.dangQuay());
      let cho = 0; $('.bn-tim input', goc).addEventListener('input', e => { clearTimeout(cho); cho = setTimeout(() => { S.tim = khongDau(e.target.value.trim()); S.vung = S.muc = ''; veLai(); }, 160); });
      if (coMoc) {
        const keo = $('.bn-moc input', goc); let phat = 0; const dung = () => { clearInterval(phat); phat = 0; $('[data-phat]', goc)?.setAttribute('aria-pressed', 'false'); };
        keo.addEventListener('input', () => { dung(); S.moc = +keo.value; veLai(); });
        on(goc, 'click', '[data-phat]', b => { if (phat) return dung(); S.vung = S.muc = ''; if (S.moc >= NG.length) S.moc = 0; keo.value = S.moc; veLai(); b.setAttribute('aria-pressed', 'true'); phat = setInterval(() => { if (!goc.isConnected || S.moc >= NG.length) return dung(); keo.value = ++S.moc; veLai(); }, Math.max(260, 7000 / NG.length)); });
      }
      veNguon(); hoiLai(); veLai(!!S.muc);
    },
  });
})();
