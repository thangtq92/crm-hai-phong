'use strict';
/* Bản đồ bộ não, thẻ Roadmap: đường đi từ hôm nay qua từng quý, tên và đích mỗi chặng, việc của chặng theo dự án (hoặc theo vùng). Máy tính kéo thẻ sang quý khác; điện thoại chọn chặng rồi xem danh sách */
(() => {
  const TOI = 3; let mo = new Set(), quyDt = '';
  /* Số của từng chặng: việc, xong hết thì bản đồ đầy tới bao nhiêu */
  const tinh = ma => {
    const het = BN.trong(ma), quy = [...BN.D.quy, 'sau']; let co = het.filter(m => m.tt === 'c' || m.uu?.m === 'xong').length; const bat = Math.round(co / Math.max(1, het.length) * 100);
    const chang = quy.map(q => { const ds = BN.viec(ma).filter(m => m.uu.chang === q), moi = ds.filter(m => m.tt !== 'c').length; co += moi; return { q, ds, gap: ds.filter(m => m.uu.m === 'gap').length, giao: ds.filter(m => m.uu.viec).length, toi: q === 'sau' ? 100 : Math.floor(co / Math.max(1, het.length) * 100) }; });
    return { bat, chang };
  };
  const the = m => html`<button type="button" class="bn-rt ${m.uu.m} ${m.uu.chot ? 'chot' : ''}" data-muc="${m.k}" draggable="true" title="${m.ten}${m.uu.chot ? '' : '. CRM gợi ý quý này'}"><i class="bn-vach ${m.uu.m}" aria-hidden="true"></i><span>${m.ten}</span>${m.uu.viec ? chuDau(m.uu.viec.ai, 'be') : ''}</button>`;
  const dich = (c, q, ma) => { const k = BN.D.chang[ma || '*'], o = k?.[q], sua = k && q !== 'sau'; return html`${o ? html`<b class="bn-dt">${o.ten}</b>${o.dich ? html`<p title="${o.dich}">${o.dich}</p>` : ''}${o.de ? html`<em>Đề xuất, chưa chốt</em>` : ''}` : q === 'sau' ? html`<p>Chưa cần làm trong 12 tháng tới</p>` : ''}${sua ? html`<button type="button" class="bn-sua" data-dich="${q}">${icon(o ? 'sua' : 'them')}${o ? 'Sửa' : 'Đặt đích'}</button>` : ''}`; };
  const okr = q => { const ds = BN.D.okr[q] || []; return ds.length ? html`<a class="bn-okr" href="#muc-tieu?quy=${q}" title="${ds.map(m => m.ten).join('\n')}">${icon('diem')}${ds.length} mục tiêu${ds.some(m => m.p != null) ? `, ${Math.round(ds.reduce((t, m) => t + (m.p || 0), 0) / ds.length)}%` : ''}</a>` : ''; };
  const tram = (c, i, dang) => html`<${new An(dang === undefined ? 'div' : 'button type="button" data-tram="' + c.q + '" aria-pressed="' + (dang === c.q) + '"')} class="bn-tram ${i === 0 ? 'nay' : ''}"><i aria-hidden="true"></i><strong>${i === 0 ? 'Quý này' : BN.quy(c.q, true)}</strong><small>${c.ds.length} việc${c.gap ? html`, <b>${c.gap} gấp</b>` : ''}</small><span>${!c.ds.length ? '' : c.q === 'sau' ? 'Đi hết: 100%' : `Xong thì đạt ${c.toi}%`}</span></${new An(dang === undefined ? 'div' : 'button')}>`;

  const datDich = (q, ma) => { const c = BN.D.chang[ma || '*'][q] || { ten: '', dich: '' }; App.modal({ tieuDe: `Chặng ${BN.quy(q).toLowerCase()}`, rong: 'nho', than: html`<div class="luoi">${o('Tên chặng', html`<input name="ten" maxlength="80" value="${c.ten}" placeholder="Ví dụ: Vững nền" autocomplete="off">`, { ca: true, bat: true })}${o('Hết chặng thì phải có gì', html`<textarea name="dich" rows="4" maxlength="500" placeholder="Điều nhìn vào là biết đã tới đích">${c.dich}</textarea>`, { ca: true, goi: 'Xóa trắng cả hai ô thì về đề xuất ban đầu.' })}</div>`,
    luu: async f => { const r = await api.post(BN.A + '/chang', { ma: ma || '*', quy: q, ten: f.ten, dich: f.dich }); BN.D.chang[r.ma] = r.chang; App.toast('Đã lưu chặng'); BN.doi(); } }); };

  BN.roadmap = (el, q, veDau) => {
    const ma = q.da || '';
    const ve1 = () => {
      const { bat, chang } = tinh(ma), hang = ma ? BN.D.ban.find(b => b.ma === ma).vung.map(v => ({ k: v.id, ten: v.ten, mau: v.mau, co: v.muc.filter(m => m.tt === 'c').length, n: v.muc.length, thuoc: m => m.v === v })) : BN.D.ban.map(b => ({ k: b.ma, ten: b.ten, b, co: b.muc.filter(m => m.tt === 'c').length, n: b.muc.length, thuoc: m => m.b === b }));
      const chot = chang.reduce((t, c) => t + c.ds.filter(m => m.uu.chot).length, 0), tong = chang.reduce((t, c) => t + c.ds.length, 0);
      if (dienThoai()) {
        if (!chang.some(c => c.q === quyDt)) quyDt = (chang.find(c => c.ds.length) || chang[0]).q; const c = chang.find(i => i.q === quyDt);
        ve(el, html`<section class="khoi bn-rd dt"><p class="bn-vt">Đang ở <b>${bat}%</b> hành trình, còn ${tong} việc</p><div class="bn-duong" role="group" aria-label="Chọn chặng">${chang.map((i, n) => tram(i, n, quyDt))}</div></section>
          <section class="khoi bn-rd-c"><h2>${BN.quy(c.q)}</h2><div class="bn-dich">${dich(c, c.q, ma)}${okr(c.q)}</div>${c.ds.length ? hang.map(h => { const k = c.ds.filter(h.thuoc); return k.length ? html`<h3>${h.b ? BN.logo(h.b) : html`<i class="bn-mv" style="background:${h.mau}"></i>`}${h.ten}<small>${k.length}</small></h3>${k.map(m => BN.dong(m, { da: false, vung: !ma }))}` : ''; }) : trong('Chặng này chưa có việc', 'Mở một mục rồi chọn quý để đưa vào đây.')}</section>`);
        BN.ganXong(el, () => { const t = $('[data-tram][aria-pressed=true]', el), h = t?.parentElement; if (h) h.scrollLeft = t.offsetLeft - (h.clientWidth - t.offsetWidth) / 2; }); return;
      }
      ve(el, html`<section class="khoi bn-rd" style="--cot:${chang.length}"><header class="bn-rd-dau"><p class="bn-vt"><b>${bat}%</b> mục trên bản đồ đã có, còn <b>${tong}</b> việc để đi hết hành trình</p><p class="bn-cg"><span class="g">Viền đứt: CRM gợi ý</span><span class="c">Viền liền: đã chốt (${chot})</span><span>Kéo thẻ sang quý khác để chốt</span></p></header>
        <div class="bn-luoi"><div class="bn-goc"><b>${bat}%</b><small>hôm nay</small></div><div class="bn-duong">${chang.map((c, i) => tram(c, i))}</div>
        <div class="bn-ten">Đích của chặng</div>${chang.map(c => html`<div class="bn-dich">${dich(c, c.q, ma)}${okr(c.q)}</div>`)}
        ${hang.map(h => html`<div class="bn-ten">${ma ? html`<span><i class="bn-mv" style="background:${h.mau}"></i><b>${h.ten}</b></span>` : html`<button type="button" data-da="${h.k}">${BN.logo(h.b)}<b>${h.ten}</b></button>`}<small>${h.co}/${h.n} đã có</small></div>${chang.map(c => { const k = c.ds.filter(h.thuoc), o = h.k + '|' + c.q, tat = mo.has(o); return html`<div class="bn-o" data-o="${c.q}" data-h="${h.k}">${(tat ? k : k.slice(0, TOI)).map(the)}${k.length > TOI ? html`<button type="button" class="bn-them" data-them="${o}">${tat ? 'Thu gọn' : `Thêm ${k.length - TOI} việc`}</button>` : ''}</div>`; })}`)}</div></section>`);
    };
    BN.khiDoi(el, () => { veDau(); ve1(); }); ve1();
    on(el, 'click', '[data-tram]', b => { quyDt = b.dataset.tram; ve1(); }); on(el, 'click', '[data-dich]', b => datDich(b.dataset.dich, ma));
    on(el, 'click', '[data-them]', b => { const k = b.dataset.them; mo.has(k) ? mo.delete(k) : mo.add(k); ve1(); });
    /* Kéo thẻ sang quý khác */
    let keo = ''; const tat = () => $$('.bn-o.nhan', el).forEach(x => x.classList.remove('nhan')), oDuoc = e => { const c = e.target.closest?.('.bn-o'), m = BN.theo[keo]; return c && m && c.dataset.h === (ma ? m.v.id : m.b.ma) ? c : null; };
    on(el, 'dragstart', '.bn-rt', (b, e) => { keo = b.dataset.muc; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', b.title); b.classList.add('keo-di'); const m = BN.theo[keo]; $$(`.bn-o[data-h="${CSS.escape(ma ? m.v.id : m.b.ma)}"]`, el).forEach(x => x.classList.add('cho')); });
    el.addEventListener('dragend', () => { keo = ''; tat(); $$('.keo-di,.cho', el).forEach(x => x.classList.remove('keo-di', 'cho')); });
    el.addEventListener('dragover', e => { const c = oDuoc(e); tat(); if (c) { e.preventDefault(); c.classList.add('nhan'); } });
    el.addEventListener('drop', e => { const c = oDuoc(e), m = BN.theo[keo]; if (!c) return; e.preventDefault(); if (m.uu.chang !== c.dataset.o || !m.uu.chot) BN.luu(m, { chang: c.dataset.o }, `Đã chốt ${BN.quy(c.dataset.o).toLowerCase()}`); });
  };
})();
