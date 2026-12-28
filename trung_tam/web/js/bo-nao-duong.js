'use strict';
/* Bản đồ bộ não, thẻ Roadmap: số từng chặng, đặt đích, kéo thẻ sang quý khác. Máy tính có ba kiểu trình bày ở bo-nao-kieu.js; điện thoại chọn chặng rồi xem danh sách */
(() => {
  let mo = new Set(), dang = '';
  /* Số của từng chặng: việc, xong hết thì bản đồ đầy tới bao nhiêu */
  const tinh = ma => {
    const het = BN.trong(ma), quy = [...BN.D.quy, 'sau']; let co = het.filter(m => m.tt === 'c' || m.uu?.m === 'xong').length; const bat = Math.round(co / Math.max(1, het.length) * 100);
    const chang = quy.map(q => { const ds = BN.viec(ma).filter(m => m.uu.chang === q), moi = ds.filter(m => m.tt !== 'c').length; co += moi; return { q, ds, gap: ds.filter(m => m.uu.m === 'gap').length, giao: ds.filter(m => m.uu.viec).length, toi: q === 'sau' ? 100 : Math.floor(co / Math.max(1, het.length) * 100) }; });
    return { bat, chang };
  };
  const datDich = (q, ma) => { const c = BN.D.chang[ma || '*'][q] || { ten: '', dich: '' }; App.modal({ tieuDe: `Chặng ${BN.quy(q).toLowerCase()}`, rong: 'nho', than: html`<div class="luoi">${o('Tên chặng', html`<input name="ten" maxlength="80" value="${c.ten}" placeholder="Ví dụ: Vững nền" autocomplete="off">`, { ca: true, bat: true })}${o('Hết chặng thì phải có gì', html`<textarea name="dich" rows="4" maxlength="500" placeholder="Điều nhìn vào là biết đã tới đích">${c.dich}</textarea>`, { ca: true, goi: 'Xóa trắng cả hai ô thì về đề xuất ban đầu.' })}</div>`,
    luu: async f => { const r = await api.post(BN.A + '/chang', { ma: ma || '*', quy: q, ten: f.ten, dich: f.dich }); BN.D.chang[r.ma] = r.chang; App.toast('Đã lưu chặng'); BN.doi(); } }); };

  BN.roadmap = (el, q, veDau) => {
    const ma = q.da || '', K = window.BNKieu;
    const ve1 = () => {
      const { bat, chang } = tinh(ma), hang = ma ? BN.D.ban.find(b => b.ma === ma).vung.map(v => ({ k: v.id, ten: v.ten, mau: v.mau, co: v.muc.filter(m => m.tt === 'c').length, n: v.muc.length, thuoc: m => m.v === v })) : BN.D.ban.map(b => ({ k: b.ma, ten: b.ten, b, co: b.muc.filter(m => m.tt === 'c').length, n: b.muc.length, thuoc: m => m.b === b }));
      const cac = chang.flatMap(c => c.ds), dem = f => cac.filter(f).length; if (!chang.some(c => c.q === dang)) dang = (chang.find(c => c.ds.length) || chang[0]).q;
      const kieu = K.nho(), R = { ma, bat, chang, hang, mo, dang }, cho = chang.filter(c => c.q !== 'sau');
      /* Thanh tiến độ: phần đã có, rồi từng quý góp thêm bao nhiêu */
      const thanh = html`<div class="rk-tien" role="img" aria-label="Đã có ${bat}%, ${cho.map(c => `hết ${BN.quy(c.q)} đạt ${c.toi}%`).join(', ')}"><u class="co" style="width:${bat}%"></u>${cho.map((c, i) => html`<u class="q${i}" style="width:${Math.max(0, c.toi - (i ? cho[i - 1].toi : bat))}%" title="${BN.quy(c.q)}: đạt ${c.toi}%"></u>`)}</div>`;
      if (dienThoai()) {
        const c = chang.find(i => i.q === dang);
        ve(el, html`<section class="khoi rk-dt"><p><b>${bat}%</b> đã có, còn <b>${cac.length}</b> việc</p>${thanh}<div class="rk-tabs" role="group" aria-label="Chọn chặng">${chang.map(k => html`<button type="button" data-tram="${k.q}" aria-pressed="${String(k === c)}"><b>${K.tenQuy(R, k)}</b><small>${k.ds.length} việc</small></button>`)}</div></section>
          <section class="khoi bn-rd-c"><h2>${K.tronQuy(c)}</h2><p class="rk-so">${K.so(c)}<span>Xong thì đạt ${c.toi}%</span></p>${K.dich(R, c)}${c.ds.length ? hang.map(h => { const k = c.ds.filter(h.thuoc); return k.length ? html`<h3>${h.b ? BN.logo(h.b) : html`<i class="bn-mv" style="background:${h.mau}"></i>`}${h.ten}<small>${k.length}</small></h3>${k.map(m => BN.dong(m, { da: false, vung: !ma }))}` : ''; }) : trong('Chặng này chưa có việc', 'Mở một mục rồi chọn quý để đưa vào đây.')}</section>`);
        BN.ganXong(el, () => { const t = $('[data-tram][aria-pressed=true]', el), h = t?.parentElement; if (h) h.scrollLeft = t.offsetLeft - (h.clientWidth - t.offsetWidth) / 2; }); return;
      }
      ve(el, html`<section class="khoi rk"><header class="rk-dau"><dl><div><dt>Đã có</dt><dd>${bat}%</dd></div><div><dt>Còn lại</dt><dd>${cac.length} việc</dd></div><div class="${dem(m => m.uu.m === 'gap') ? 'gap' : ''}"><dt>Gấp</dt><dd>${dem(m => m.uu.m === 'gap')}</dd></div><div><dt>Đã giao</dt><dd>${dem(m => m.uu.viec)}</dd></div><div><dt>Đã chốt quý</dt><dd>${dem(m => m.uu.chot)}</dd></div></dl>${K.nut(kieu)}</header>${thanh}
        ${K.ve[kieu](R)}<p class="rk-cg">${kieu === 'duong' ? 'Bấm một mốc trên đường để xem việc của chặng đó.' : 'Kéo thẻ sang quý khác để chốt.'} Việc có hình ghim là quý bạn đã chốt, còn lại do CRM gợi ý.</p></section>`);
    };
    BN.khiDoi(el, () => { veDau(); ve1(); }); ve1();
    on(el, 'click', '[data-tram]', b => { dang = b.dataset.tram; ve1(); $(`[data-tram="${dang}"]`, el)?.focus({ preventScroll: true }); }); on(el, 'click', '[data-kieu]', b => { K.nho(b.dataset.kieu); ve1(); $('.rk-chon [aria-pressed=true]', el)?.focus({ preventScroll: true }); }); on(el, 'click', '[data-dich]', b => datDich(b.dataset.dich, ma));
    on(el, 'click', '[data-them]', b => { const k = b.dataset.them; mo.has(k) ? mo.delete(k) : mo.add(k); ve1(); });
    /* Kéo thẻ sang quý khác */
    let keo = ''; const tat = () => $$('.nhan', el).forEach(x => x.classList.remove('nhan')), oDuoc = e => { const c = e.target.closest?.('[data-o]'), m = BN.theo[keo]; return c && m && (!c.dataset.h || c.dataset.h === (ma ? m.v.id : m.b.ma)) ? c : null; };
    on(el, 'dragstart', '.rk-the,.rk-gon', (b, e) => { keo = b.dataset.muc; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', BN.theo[keo].ten); b.classList.add('keo-di'); const m = BN.theo[keo]; $$('[data-o]', el).filter(x => !x.dataset.h || x.dataset.h === (ma ? m.v.id : m.b.ma)).forEach(x => x.classList.add('cho')); });
    el.addEventListener('dragend', () => { keo = ''; tat(); $$('.keo-di,.cho', el).forEach(x => x.classList.remove('keo-di', 'cho')); });
    el.addEventListener('dragover', e => { const c = oDuoc(e); tat(); if (c) { e.preventDefault(); c.classList.add('nhan'); } });
    el.addEventListener('drop', e => { const c = oDuoc(e), m = BN.theo[keo]; if (!c) return; e.preventDefault(); if (m.uu.chang !== c.dataset.o || !m.uu.chot) BN.luu(m, { chang: c.dataset.o }, `Đã chốt ${BN.quy(c.dataset.o).toLowerCase()}`); });
  };
})();
