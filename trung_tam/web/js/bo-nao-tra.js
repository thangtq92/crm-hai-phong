'use strict';
/* Bản đồ bộ não, hai thẻ: Ưu tiên (việc nào làm trước, vì sao, đã giao ai) và Tra cứu (một ô tìm mọi dự án, gõ không dấu, đọc ngay bên cạnh) */
(() => {
  /* ---------- Ưu tiên ---------- */
  let loc = 'gap';
  const LOC = { gap: ['Gấp', m => m.uu.m === 'gap', 'canh', 'do'], quan: ['Quan trọng', m => m.uu.m === 'quan', 'diem', 'cam'], han: ['Tới hạn 30 ngày', m => m.uu.han && soNgay(BN.D.nay, m.uu.han) <= 30, 'lich', 'tim'], chua: ['Chưa giao ai', m => !m.uu.viec && m.uu.m !== 'de_sau', 'nguoi', 'xanh'], giao: ['Đã giao', m => !!m.uu.viec, 'viec', 'la'], het: ['Tất cả việc', () => true, 'nao', 'xam'] };
  BN.uuTien = (el, q, veDau) => {
    const ma = q.da || '';
    const ve1 = () => {
      const het = BN.viec(ma), ds = het.filter(LOC[loc][1]);
      ve(el, html`${Tam.nhom({ thuoc: 'data-loc', dang: loc, nhan: 'Lọc việc', ds: Object.entries(LOC).map(([khoa, [ten, f, i, mau]]) => ({ khoa, ten, so: het.filter(f).length, icon: i, mau })) })}
        <section class="khoi bn-uu"><header><h2>${LOC[loc][0]}</h2><button type="button" class="nut be" data-cach>Cách xếp</button></header><div data-bang></div></section>`);
      const hop = $('[data-bang]', el);
      if (!ds.length) return ve(hop, trong(loc === 'gap' ? 'Không có việc gấp' : 'Không có việc nào', loc === 'gap' ? 'Xem tiếp nhóm Quan trọng.' : 'Chọn nhóm khác ở trên.'));
      App.chiaTrang(hop, ds, k => html`<div class="bn-bang">${k.map(m => html`<article class="${m.uu.m}"><i class="bn-vach ${m.uu.m}" aria-hidden="true"></i><button type="button" class="bn-tieu" data-muc="${m.k}"><b>${m.ten}</b><small>${ma ? '' : m.b.ten + ' · '}${m.v.ten}</small></button><p class="bn-ly-g">${m.uu.ly.slice(0, 3).map(l => html`<span>${l}</span>`)}</p><span class="bn-q ${m.uu.chot ? 'chot' : ''}" title="${m.uu.chot ? 'Đã chốt' : 'CRM gợi ý'}">${BN.quy(m.uu.chang, true)}</span>
        ${m.uu.viec ? html`<button type="button" class="bn-nguoi" data-muc="${m.k}">${chuDau(m.uu.viec.ai, 'be')}<span>${m.uu.viec.ai}<small class="${m.uu.viec.tre ? 'tre' : ''}">${m.uu.viec.tre ? 'Đang trễ' : BN.BUOC[m.uu.viec.tt]}</small></span></button>` : html`<button type="button" class="nut be" data-giao-ngay="${m.k}">Giao việc</button>`}</article>`)}</div>`);
    };
    BN.khiDoi(el, () => { veDau(); ve1(); }); ve1();
    on(el, 'click', '[data-loc]', b => { loc = b.dataset.loc; ve1(); });
    on(el, 'click', '[data-giao-ngay]', b => App.lam(b, () => BN.giao(BN.theo[b.dataset.giaoNgay])));
    on(el, 'click', '[data-cach]', () => App.modal({ tieuDe: 'CRM xếp việc nào trước thế nào', rong: 'nho', than: html`<ul class="bn-ly"><li>Có hạn hoặc đang chờ quyết: càng gần hạn càng lên đầu, quá hạn thì cao nhất.</li><li>Còn trống xếp trên đề xuất chờ duyệt.</li><li>Có rủi ro như thuế, hợp đồng, bảo mật, sao lưu thì được đẩy lên.</li><li>Liên quan nhiều mục còn dang dở, vùng còn yếu, chưa có người phụ trách cũng được đẩy lên.</li><li>Đã giao người làm thì hạ xuống, giao rồi mà trễ thì lên lại.</li></ul><p class="mo">Đây là gợi ý tính từ chữ ghi trong bản đồ. Bạn ghim Ưu tiên hoặc Để sau thì luôn theo bạn.</p>` }));
  };

  /* ---------- Tra cứu ---------- */
  let T = { tim: '', tt: '', chon: '' };
  const to = (s, tu) => { if (!tu.length) return s; const k = BN.boDau(s), cum = tu.join(' '); if (k.includes(cum)) tu = [cum]; else tu = tu.filter(w => new RegExp('(^|[^a-z0-9])' + w.replace(/[^a-z0-9]/g, '\\$&')).test(k)); const a = s.normalize('NFC').split(''), g = new Uint8Array(a.length + 1); for (const w of tu) for (let i = k.indexOf(w); i >= 0; i = k.indexOf(w, i + w.length)) g.fill(1, i, i + w.length); const ra = []; for (let i = 0; i < a.length;) { let j = i; while (j < a.length && g[j] === g[i]) j++; const c = a.slice(i, j).join(''); ra.push(g[i] ? html`<mark>${c}</mark>` : c); i = j; } return ra; };
  const quanh = (s, tu) => { const i = Math.min(...tu.map(w => BN.boDau(s).indexOf(w)).filter(n => n >= 0)); return Number.isFinite(i) && i > 90 ? '…' + s.slice(s.lastIndexOf(' ', i - 50) + 1) : s; };
  const tim = (ma, tu) => BN.trong(ma).filter(m => !T.tt || m.tt === T.tt).map(m => {
    m._t ||= BN.boDau(m.ten); m._v ||= BN.boDau(m.v.ten + ' ' + m.b.ten); m._m ||= BN.boDau(m.mo); let d = 0;
    for (const w of tu) { const x = m._t.startsWith(w) ? 12 : m._t.includes(w) ? 9 : m._v.includes(w) ? 4 : m._m.includes(w) ? 2 : 0; if (!x) return null; d += x; } if (tu.length > 1) { const c = tu.join(' '); d += m._t.includes(c) ? 20 : m._v.includes(c) ? 8 : m._m.includes(c) ? 6 : 0; } return [d, m];
  }).filter(Boolean).sort((a, b) => b[0] - a[0]).map(x => x[1]);
  BN.traCuu = (el, q, veDau) => {
    const ma = q.da || ''; 
    ve(el, html`<div class="bn-tra-dau"><label class="bn-tim">${icon('tim')}<input type="search" value="${T.tim}" placeholder="Tìm trong ${ma ? BN.D.ban.find(b => b.ma === ma).ten : 'tri thức mọi dự án'}, gõ không dấu cũng được" aria-label="Tìm tri thức" maxlength="80" enterkeyhint="search"></label>
      <div class="bn-doan" role="group" aria-label="Lọc trạng thái">${[['', 'Tất cả'], ['c', 'Đã có'], ['d', 'Đề xuất'], ['t', 'Còn trống']].map(([k, t]) => html`<button type="button" data-tt="${k}">${k ? BN.cham(k) : ''}${t}</button>`)}</div></div>
      <div class="bn-tra"><section class="khoi" data-kq aria-live="polite"></section><section class="khoi bn-doc" data-doc></section></div>`);
    const kq = $('[data-kq]', el), doc = $('[data-doc]', el);
    const veDoc = () => { const m = BN.theo[T.chon]; ve(doc, m ? BN.chiTiet(m) : html`<div class="bn-doc-trong">${icon('nao')}<b>Bấm một mục để đọc</b><p>Nội dung, nguồn và các mục liên quan hiện ở đây.</p></div>`); $$('[data-muc]', kq).forEach(b => b.classList.toggle('on', b.dataset.muc === T.chon)); };
    const dongKq = (m, tu) => html`<button type="button" class="bn-dong tra" data-muc="${m.k}">${BN.cham(m.tt)}<span><b>${to(m.ten, tu)}</b><small>${to(`${m.b.ten} · ${m.v.ten}`, tu)}</small>${m.mo ? html`<em>${to(quanh(m.mo, tu), tu)}</em>` : ''}</span></button>`;
    const veKq = () => {
      const tu = BN.boDau(T.tim).split(/\s+/).filter(Boolean); $$('[data-tt]', el).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tt === T.tt)));
      if (tu.length) { const ds = tim(ma, tu); if (ds.length) App.chiaTrang(kq, ds, k => html`${k.map(m => dongKq(m, tu))}`); else ve(kq, trong('Không thấy mục nào', 'Thử ít chữ hơn, hoặc chọn Tất cả dự án.')); }
      else { const ban = BN.D.ban.filter(b => !ma || b.ma === ma); ve(kq, html`<h2>Mục lục</h2>${ban.map(b => { const n = b.muc.filter(m => !T.tt || m.tt === T.tt).length; return n ? html`<details class="bn-ml" ${ban.length === 1 ? 'open' : ''}><summary>${BN.logo(b)}<b>${b.ten}</b><small>${n} mục</small></summary>${b.vung.map(v => { const k = v.muc.filter(m => !T.tt || m.tt === T.tt); return k.length ? html`<details><summary><i class="bn-mv" style="background:${v.mau}"></i>${v.ten}<small>${k.length}</small></summary>${k.map(m => html`<button type="button" class="bn-dong nho" data-muc="${m.k}">${BN.cham(m.tt)}<span>${m.ten}</span></button>`)}</details>` : ''; })}</details>` : ''; })}`); }
      veDoc();
    };
    const moDoc = k => { T.chon = k; if (dienThoai()) return BN.mo(k); veDoc(); doc.scrollTop = 0; };
    BN.gan(doc, { mo: moDoc, veLai: veDoc }); BN.khiDoi(el, veDau, moDoc);
    on(el, 'click', '[data-tt]', b => { T.tt = b.dataset.tt; veKq(); });
    const o1 = $('.bn-tim input', el); o1.addEventListener('input', tre(() => { T.tim = o1.value.trim(); veKq(); }, 140)); if (!dienThoai()) BN.ganXong(o1, () => { if (!$('dialog[open]')) o1.focus({ preventScroll: true }); });
    veKq();
  };
})();
