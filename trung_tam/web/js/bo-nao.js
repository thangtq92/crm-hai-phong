'use strict';
/* Bản đồ bộ não: khung màn, chọn dự án, bốn thẻ và thẻ Toàn cảnh (não 3D ở bo-nao-hinh.js, bo-nao-canh.js và bo-nao-3d.js, chỉ tải khi mở thẻ này). Ưu tiên và Tra cứu ở bo-nao-tra.js, Roadmap ở bo-nao-duong.js, phần chung ở bo-nao-the.js.
   Đường dẫn: ?da= dự án (trống là tất cả), ?xem= uu-tien | roadmap | tra-cuu, ?muc=<bản đồ>/<mục> mở sẵn một mục. */
(() => {
  const A = BN.A, THE = [['', 'Toàn cảnh', 'nao'], ['uu-tien', 'Ưu tiên', 'canh'], ['roadmap', 'Roadmap', 'duong'], ['tra-cuu', 'Tra cứu', 'tim']];
  const cach = luc => { if (!luc) return 'chưa có'; const p = Math.round((Date.now() - new Date(luc)) / 6e4); return p < 1 ? 'vừa xong' : p < 60 ? `${p} phút trước` : p < 1440 ? `${Math.round(p / 60)} giờ trước` : fmt.gio(luc); };
  let naoCu = null;

  /* ---------- Toàn cảnh ---------- */
  const toanCanh = (el, q, veDau) => {
    let canh = null, phat = 0, luot = 0; /* luot: chọn bối cảnh liên tiếp thì chỉ lượt cuối được áp */
    const ma = q.da || '', b = ma && BN.D.ban.find(x => x.ma === ma), het = BN.trong(ma), n = BN.D.ban.length, nua = Math.ceil(n / 2);
    /* Tất cả: mỗi vùng não là một dự án. Một dự án: mỗi vùng là một mảng tri thức của dự án đó */
    const V = b ? b.vung.map(v => ({ id: v.id, ten: v.ten, x: v.x, y: v.y, mau: v.mau, muc: v.muc })) : BN.D.ban.map((x, i) => { const t = i < nua, k = t ? i : i - nua, tong = t ? nua : n - nua; return { id: x.ma, ten: x.ten, x: t ? .27 : .73, y: tong === 1 ? .5 : .19 + .62 * k / (tong - 1), mau: BN.MAU[i % BN.MAU.length], muc: x.muc, b: x }; });
    const NG = [...new Set(het.map(m => m.ngay).filter(Boolean))].sort(), coMoc = NG.length > 2; let moc = NG.length, vung = '';
    const co = m => moc >= NG.length || !m.ngay || m.ngay <= NG[moc], dem = (ds, t) => ds.filter(m => m.tt === t && co(m)).length, gap = ds => ds.filter(m => m.uu?.m === 'gap').length;
    const xep = [...V].sort((a, c) => a.y - c.y), ben = { t: xep.filter(v => v.x < .5), p: xep.filter(v => v.x >= .5) }, so = Object.fromEntries([...ben.t, ...ben.p].map((v, i) => [v.id, i + 1]));
    const the = v => { const g = gap(v.muc); return html`<button type="button" class="bn-nh" data-vung="${v.id}" style="--m:${v.mau}"><i class="bn-so">${so[v.id]}</i><b>${v.ten}</b>${g ? html`<em title="${g} việc gấp">${g} gấp</em>` : ''}<span class="bn-ti" data-ti="${v.id}"></span></button>`; };
    ve(el, html`<div class="bn-tc"><section class="bn-san" aria-label="Bộ não ${b ? b.ten : 'các dự án'}">
        <header>${b && n > 1 ? html`<button type="button" class="nut-icon" data-da="" aria-label="Về tất cả dự án" title="Về tất cả dự án">${icon('trai')}</button>` : ''}<div><h2>${b ? b.ten : 'Tất cả dự án'}</h2><p data-so></p></div>
          <div class="bn-nut"><button type="button" class="chu" data-bcanh aria-expanded="false" title="Đổi bối cảnh" aria-label="Bối cảnh">${icon('hinh')}Bối cảnh</button><button type="button" data-xoay="-0.45" aria-label="Xoay sang trái" title="Xoay sang trái">${icon('trai')}</button><button type="button" data-ve0 aria-label="Về góc nhìn đầu" title="Về góc nhìn đầu">${icon('lap')}</button><button type="button" data-xoay="0.45" aria-label="Xoay sang phải" title="Xoay sang phải">${icon('phai')}</button></div></header>
        <div class="bn-khung"><div class="bn-cot">${ben.t.map(the)}</div><div class="bn-canh"></div><div class="bn-cot p">${ben.p.map(the)}</div><svg class="bn-day" aria-hidden="true"></svg></div>
        <footer>${coMoc ? html`<div class="bn-moc"><button type="button" data-phat aria-label="Xem tri thức lớn dần theo thời gian" title="Xem tri thức lớn dần theo thời gian"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5l11 7-11 7z"/></svg></button><input type="range" min="0" max="${NG.length}" value="${NG.length}" aria-label="Xem tri thức tới ngày"><span data-moc></span></div>` : ''}<p class="bn-cg"><span><i class="bn-cham c"></i>Đã có</span><span><i class="bn-cham d"></i>Đề xuất</span><span><i class="bn-cham t"></i>Còn trống</span><span class="dam">Vùng rõ màu: đã có nhiều</span></p></footer></section>
      <aside class="khoi bn-ben ${b?.tom ? 'truoc' : ''}" aria-live="polite"></aside></div>`);
    const san = $('.bn-san', el), khung = $('.bn-khung', san), day = $('.bn-day', san), hop = $('.bn-ben', el);

    const veSo = () => {
      const c = dem(het, 'c'), t = het.length; $('[data-so]', san).textContent = `${t} mục, ${Math.round(c / Math.max(1, t) * 100)}% đã có` + (b ? '' : `, ${n} bản đồ`);
      for (const v of V) ve($(`[data-ti="${CSS.escape(v.id)}"]`, san), html`${['c', 'd', 't'].map(k => { const s = dem(v.muc, k); return s ? html`<u class="${k}" style="flex:${s}"></u>` : ''; })}<small>${dem(v.muc, 'c')}/${v.muc.length}</small>`);
      canh?.dat(V.map(v => ({ id: v.id, x: v.x, y: v.y, mau: v.mau, pt: Math.min(1, dem(v.muc, 'c') / Math.max(1, v.muc.length) / .85), muc: v.muc.map(m => ({ k: m.k, ten: m.ten, tt: m.tt, gap: m.uu?.m === 'gap', an: !co(m), noi: m.noi.map(i => m.b.ma + '/' + i) })) })));
      if (coMoc) $('[data-moc]', san).textContent = moc >= NG.length ? 'Tới hôm nay' : 'Tới ' + fmt.ngay(NG[moc]);
    };
    const veBen = () => {
      const v = b && V.find(x => x.id === vung);
      if (v) { const HG = { gap: 0, quan: 1, thuong: 2, de_sau: 3 }, ds = [...v.muc].sort((x, y) => (HG[x.uu?.m] ?? 5) - (HG[y.uu?.m] ?? 5) || (y.uu?.d || 0) - (x.uu?.d || 0)); ve(hop, html`<header><button type="button" class="nut-icon" data-lui aria-label="Về việc nên làm trước">${icon('trai')}</button><div><h2>${v.ten}</h2><p class="mo">${b.vung.find(x => x.id === vung).mo}</p></div></header>${ds.map(m => BN.dong(m, { da: false, vung: false }))}`); }
      else if (b?.tom) ve(hop, BN.docTruoc(b));
      else {
        const viec = BN.viec(ma), g = gap(viec), gan = viec.filter(m => m.uu.han && soNgay(BN.D.nay, m.uu.han) <= 7).length, chua = viec.filter(m => m.uu.m === 'gap' && !m.uu.viec).length;
        ve(hop, viec.length ? html`<header><div><h2>Nên làm trước</h2><p class="mo">${g ? html`<b>${g} việc gấp</b>${gan ? `, ${gan} tới hạn trong 7 ngày` : ''}${chua ? `, ${chua} chưa giao` : ''}` : 'Không có việc gấp. Dưới đây là việc quan trọng nhất.'}</p></div></header>${viec.slice(0, 7).map(m => BN.dong(m, { da: !b, vung: !!b }))}<button type="button" class="nut bn-het" data-xem="uu-tien">Xem cả ${viec.length} việc${icon('phai')}</button>` : trong('Bản đồ này đã đầy', 'Không còn mục nào trống hay chờ duyệt.'));
      }
      $$('[data-vung]', san).forEach(x => x.setAttribute('aria-pressed', String(x.dataset.vung === vung)));
    };
    const chon = i => { if (!b) return canh?.bay ? canh.bay(i, () => BN.di({ da: i })) : BN.di({ da: i }); vung = vung === i ? '' : i; canh?.hien({ chon: vung }); veBen(); hop.scrollTop = 0; if (vung && dienThoai()) hop.scrollIntoView({ behavior: 'smooth', block: 'start' }); };

    /* Đường nối từ thẻ tên tới đúng vùng trên não */
    const neo = ds => {
      const dt = dienThoai(), g = $('.bn-canh', khung), gx = g.offsetLeft, gy = g.offsetTop, h = [];
      for (const d of ds) {
        const v = V.find(x => x.id === d.id), t = $(`.bn-nh[data-vung="${CSS.escape(d.id)}"]`, khung), x = gx + d.x, y = gy + d.y, on = d.id === vung;
        if (dt) h.push(`<g class="so"><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="12" style="fill:${v.mau}"/><text x="${x.toFixed(1)}" y="${(y + 4.5).toFixed(1)}">${so[d.id]}</text></g>`);
        else { const trai = v.x < .5, x0 = t.parentElement.offsetLeft + t.offsetLeft + (trai ? t.offsetWidth : 0), y0 = t.parentElement.offsetTop + t.offsetTop + t.offsetHeight / 2, xg = x0 + (trai ? 1 : -1) * Math.max(6, Math.min(26, Math.abs(x - x0) * .4)); const duong = `M${x0} ${y0.toFixed(1)}H${xg}L${x.toFixed(1)} ${y.toFixed(1)}`; h.push(`<path class="vien" d="${duong}"/><path class="${on ? 'on' : ''}" d="${duong}" style="stroke:${v.mau}"/><circle class="${on ? 'on' : ''}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="5" style="fill:${v.mau}"/>`); }
      }
      if (h.length) day.innerHTML = h.join(''); day.style.opacity = h.length ? 1 : 0;
    };
    veSo(); veBen(); /* chữ và việc hiện trước, não tải sau */
    const mauSan = ma => { for (const c of window.NaoBoiCanh.DS) san.classList.toggle('canh-' + c.ma, c.ma === ma); };
    const BC = () => window.NaoBoiCanh, tam = b && { id: b.ma, i: BN.D.ban.indexOf(b), mau: BN.MAU[BN.D.ban.indexOf(b) % BN.MAU.length], pt: b.muc.filter(m => m.tt === 'c').length / Math.max(1, b.muc.length) };
    const phang = () => { naoCu = canh = null; san.classList.add('phang'); day.replaceChildren(); };
    /* Cảnh vũ trụ hỏng hoặc mất hình thì về cảnh ban đầu; cảnh cũ cũng hỏng thì còn danh sách */
    const veMacDinh = doMang => { const m = BC().nho(); if (doMang === true || m === BC().MAC_DINH) BC().nho(BC().MAC_DINH); else BC().hong(m); App.toast('Máy này chưa vẽ được bối cảnh đó, đã về Mây sớm', 'loi'); return moNao(); };
    const moNao = async () => {
      const l = ++luot, ma = BC().nho(), vu = BC().lay(ma).vu; try { await BC().nap(ma); } catch (e) { if (l !== luot) return; if (vu) return veMacDinh(true); throw e; } if (l !== luot || !san.isConnected) return;
      const goi = { canh: ma, tam, chon, neo, giua: () => dienThoai() ? 1 : 1 - 2 * $('.bn-cot', khung).offsetWidth / khung.offsetWidth, khoang: () => { const r = $('.bn-canh', khung).getBoundingClientRect(), d = dienThoai() ? $('.bn-cot', khung) : $('footer', san); return [$('header', san).getBoundingClientRect().bottom - r.top, r.bottom - d.getBoundingClientRect().top]; }, muc: k => BN.moTai(k), re: i => $$('.bn-nh', khung).forEach(x => x.classList.toggle('re', x.dataset.vung === i)), mat: () => { if (vu) { naoCu = canh = null; veMacDinh(); } else phang(); } };
      mauSan(ma); try { naoCu = canh = BC().dung(naoCu, $('.bn-canh', khung), goi); } catch (e) { window.baoLoi?.(e); naoCu = canh = null; $('.bn-canh', khung).replaceChildren(); if (vu) return veMacDinh(); }
      san.classList.toggle('phang', !canh); veSo(); canh?.xong?.(); if (vung) canh?.hien({ chon: vung });
    };
    /* Đổi bối cảnh: cùng loại máy vẽ thì đổi tại chỗ, khác loại thì dựng lại */
    const doiCanh = async ma => { const c = BC().lay(ma); if (!canh || !!canh.vu !== !!c.vu) return moNao(); const l = ++luot; try { await canh.doiCanh(ma); if (l !== luot) return; mauSan(ma); if (vung) canh.hien({ chon: vung }); } catch (e) { if (l !== luot) return; window.baoLoi?.(e); naoCu.huy(); naoCu = canh = null; veMacDinh(); } };
    Promise.all([taiJs('/tt/js/bo-nao-hinh.js'), taiJs('/tt/js/ten-nhanh.js').catch(() => { }), taiJs('/tt/js/canh-nho.js').then(() => taiJs('/tt/js/bo-nao-canh.js'))]).then(() => new Promise(xong => BN.ganXong(san, xong))).then(() => { BC().chon(san, $('[data-bcanh]', san), doiCanh); return moNao(); }).catch(e => { window.baoLoi?.(e); san.classList.add('phang'); });
    BN.khiDoi(el, () => { veDau(); for (const v of V) { const x = $(`.bn-nh[data-vung="${CSS.escape(v.id)}"]`, khung), g = gap(v.muc); let e = $('em', x); if (!g) e?.remove(); else { if (!e) { e = document.createElement('em'); $('b', x).after(e); } e.textContent = `${g} gấp`; } } veBen(); });
    on(el, 'click', '[data-vung]', x => chon(x.dataset.vung)); on(el, 'click', '[data-lui]', () => chon(vung)); on(el, 'click', '[data-xoay]', x => canh?.xoay(+x.dataset.xoay, 0)); on(el, 'click', '[data-ve0]', () => canh?.ve0());
    for (const [e, i] of [['mouseover', 1], ['mouseout', 0]]) on(khung, e, '.bn-nh', x => canh?.re(i ? x.dataset.vung : ''));
    if (coMoc) {
      const keo = $('.bn-moc input', san), dung = () => { clearInterval(phat); phat = 0; $('[data-phat]', san)?.setAttribute('aria-pressed', 'false'); };
      keo.addEventListener('input', () => { dung(); moc = +keo.value; veSo(); });
      on(san, 'click', '[data-phat]', x => { if (phat) return dung(); if (moc >= NG.length) moc = 0; keo.value = moc; veSo(); x.setAttribute('aria-pressed', 'true'); phat = setInterval(() => { if (!san.isConnected || moc >= NG.length) return dung(); keo.value = ++moc; veSo(); }, Math.max(220, 6000 / NG.length)); });
    }
  };

  /* ---------- Khung màn ---------- */
  App.page('bo-nao', {
    ten: 'Bản đồ bộ não', icon: 'nao',
    async render(el, q) {
      let hen = 0; for (const t of ['ten-nhanh', 'canh-nho']) taiJs(`/tt/js/${t}.js`).catch(() => { }); // tên hiện ngay ở mọi thẻ của màn; tải cùng lúc với số liệu nên không phải chờ thêm
      if (!(BN.giu && BN.D)) BN.nap(await api.get(A + '/het')); BN.giu = false; const G = BN.D;
      const capNhat = async n => { n.disabled = true; try { Object.assign(G, await api.post(A + '/cap-nhat', {})); App.toast('Đã ghi yêu cầu. Claude đọc bản mới ở lượt gần nhất, màn này tự đổi khi xong'); } catch (e) { App.toast(e.message, 'loi'); n.disabled = false; } };
      if (!G.ban.length) {
        ve(el, html`<div class="bn"><div class="dau"><h1>Bản đồ bộ não</h1></div><div class="khoi">${trong('Chưa có bản đồ nào', 'Bấm Cập nhật từ Claude để đưa bản đồ bộ não các dự án lên đây.', html`<button type="button" class="nut chinh" data-cap>${icon('tai')}Cập nhật từ Claude</button>`)}</div></div>`);
        on(el.firstElementChild, 'click', '[data-cap]', capNhat); return;
      }
      if (q.muc && !BN.theo[q.muc] && q.da) q.muc = `${q.da}/${q.muc}`; /* link kiểu cũ */
      if (!G.ban.some(b => b.ma === q.da)) q.da = ''; if (G.ban.length === 1) q.da = G.ban[0].ma; if (!THE.some(t => t[0] === q.xem)) q.xem = '';
      ve(el, html`<div class="bn"><div class="dau bn-dau"><h1>Bản đồ bộ não</h1><div class="bn-nguon" data-nguon></div></div>
        <div class="bn-thanh"><div class="bn-the" role="tablist" aria-label="Cách xem">${THE.map(([k, t, i]) => html`<button type="button" role="tab" data-xem="${k}" aria-selected="${String(k === q.xem)}">${icon(i)}${t}${k === 'uu-tien' ? html`<b data-gap></b>` : ''}</button>`)}</div>
          ${G.ban.length > 1 ? html`<label class="bn-chon"><span class="an-chu">Chọn dự án</span><select>${[['', 'Tất cả dự án'], ...G.ban.map(b => [b.ma, b.ten])].map(([v, t]) => html`<option value="${v}" ${v === q.da ? 'selected' : ''}>${t}</option>`)}</select></label>` : ''}</div>
        <div class="bn-than"></div></div>`);
      const goc = el.firstElementChild, than = $('.bn-than', goc), link = q.da && G.ban.find(b => b.ma === q.da).link;
      const veDau = () => { const n = BN.viec(q.da).filter(m => m.uu.m === 'gap').length; $('[data-gap]', goc).textContent = n || ''; };
      const veNguon = () => ve($('[data-nguon]', goc), html`<span class="bn-kn ${G.cho ? 'cho' : ''}"><i aria-hidden="true"></i>${G.cho ? `Đang chờ Claude đọc, gửi ${cach(G.yc_luc)}` : `Claude đọc ${cach(G.xem_luc)}`}</span><button type="button" class="nut" data-cap ${G.cho ? 'disabled' : ''}>${icon('tai')}${G.cho ? 'Đã gửi yêu cầu' : 'Cập nhật từ Claude'}</button>${q.da ? html`<button type="button" class="nut-icon" data-them-nut aria-label="Thêm" title="Lịch sử, bản gốc">${icon('ba_cham')}</button>` : ''}`);
      const hoiLai = () => { clearInterval(hen); if (G.cho) hen = setInterval(async () => { if (!goc.isConnected) return clearInterval(hen); if (document.hidden) return; try { const m = await api.get(A); if (!m.cho && !$('dialog[open]')) { clearInterval(hen); App.toast('Bản đồ bộ não đã được cập nhật'); App._ve(true); } } catch { } }, 60000); };
      on(goc, 'click', '[data-cap]', async b => { await capNhat(b); veNguon(); hoiLai(); });
      on(goc, 'click', '[data-them-nut]', b => App.menu(b, [{ ten: 'Lịch sử cập nhật', icon: 'dong_ho', lam: () => lichSu(q.da) }, link && { ten: 'Mở bản gốc trên Claude', icon: 'phai', lam: () => window.open(link, '_blank', 'noopener') }]));
      on(goc, 'click', '[data-xem]', b => b.dataset.xem !== q.xem && BN.di({ da: q.da, xem: b.dataset.xem })); on(goc, 'click', '[data-da]', b => BN.di({ da: b.dataset.da, xem: q.xem }));
      on(goc, 'change', '.bn-chon select', s => BN.di({ da: s.value, xem: q.xem })); on(goc, 'click', '.bn-than [data-muc]', b => { if (b.closest('.bn-ct')) return; BN.moTai(b.dataset.muc); });
      veDau(); veNguon(); hoiLai();
      ({ '': toanCanh, 'uu-tien': BN.uuTien, roadmap: BN.roadmap, 'tra-cuu': BN.traCuu })[q.xem](than, q, veDau);
      if (q.muc && BN._da !== location.hash) { BN._da = location.hash; BN.ganXong(goc, () => BN.moTai(q.muc)); }
    },
  });
  const lichSu = async ma => { const b = BN.D.ban.find(x => x.ma === ma); let r; try { r = await api.get(A + '/xem', { ma }); } catch (e) { return App.toast(e.message, 'loi'); }
    App.modal({ tieuDe: `Lịch sử cập nhật, ${b.ten}`, rong: 'nho', than: html`<ul class="bn-su">${r.lan.map(l => html`<li><b>${fmt.gio(l.luc)}</b><span>${l.them || l.doi || l.bot ? [l.them && `thêm ${l.them}`, l.doi && `sửa ${l.doi}`, l.bot && `bớt ${l.bot}`].filter(Boolean).join(', ') + ' mục' : 'Không có mục nào đổi'}</span></li>`)}</ul><p class="mo">${b.chan}</p>` }); };
})();
