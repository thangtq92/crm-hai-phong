'use strict';
/* Màn Trợ lý chuyên môn: khung và các tab. Mỗi tab dựng một lần rồi giữ nguyên trong trang, đổi tab chỉ ẩn hiện nên không tải lại, không mất chỗ cuộn hay chữ đang gõ.
   Đường dẫn: #tro-ly-cm?tab=luot, ?luot=12 (hoặc ?id=12, link từ Trung tâm) mở thẳng một lượt, ?skill=ma&hm=3 mở phiếu của một skill gắn với hạng mục 3. */
(() => {
  const THU = ['dung', 'luot', 'duyet', 'kho', 'skill', 'cong'];
  let E, dang = 'dung', cho = null, cuon = {};
  const duong = (tab, q = {}) => { const p = new URLSearchParams({ ...(tab === 'dung' || q.luot ? {} : { tab }), ...q }).toString(); return '#tro-ly-cm' + (p ? '?' + p : ''); };
  const khung = ma => $(`[data-tam-tab="${ma}"]`, E), coTab = ma => THU.includes(ma) && (!Tc.TAB[ma].khi || Tc.TAB[ma].khi());
  Tc.veDem = n => { if (!E) return; const d = Tc.d().dem || {}; for (const [ma, so] of [['luot', d.dang], ['duyet', n ?? d.cho_duyet]]) { const e = $(`[data-tab="${ma}"] em`, E); if (e) { e.textContent = so || ''; e.hidden = !so; } } };
  const danh = () => $$('[data-tab]', E).forEach(b => { b.setAttribute('aria-selected', String(b.dataset.tab === dang)); b.tabIndex = b.dataset.tab === dang ? 0 : -1; });
  const hien = async (ma, q = {}) => {
    const t = Tc.TAB[ma], k = khung(ma); for (const x of THU) { const y = khung(x); if (y) y.hidden = x !== ma; } dang = ma; danh();
    const b = $(`[data-tab="${ma}"]`, E), h = b.parentElement; if (h.scrollWidth > h.clientWidth) h.scrollTo({ left: b.offsetLeft - h.offsetLeft - (h.clientWidth - b.offsetWidth) / 2, behavior: document.documentElement.classList.contains('nhe') ? 'auto' : 'smooth' });
    try { if (!k._dung) { k._dung = true; await t.dung(k, q); } else { if (q.skill && ma === 'dung') t.mo(q.skill, q); await t.hien?.(q); } }
    catch (e) { window.baoLoi?.(e); k._dung = false; const m = khung(ma).cloneNode(false); khung(ma).replaceWith(m); m._dung = false; ve(m, html`<div class="khoi">${Tc.loi(e)}</div>`); $('[data-tc-lai]', m)?.addEventListener('click', () => { const s = m.cloneNode(false); m.replaceWith(s); hien(ma, q); }); }
  };
  Tc.sangTab = async (ma, q = {}) => {
    if (!coTab(ma)) return; if (ma === dang && ma !== 'luot' && !q.skill) return; cuon[dang] = scrollY; const cu = dang; history.replaceState(history.state, '', duong(ma, q)); const k = khung(ma); await hien(ma, q);
    if (cu !== ma) { scrollTo(0, cuon[ma] || 0); k.classList.remove('tc-hien'); void k.offsetWidth; k.classList.add('tc-hien'); }
  };
  /* Mở một lượt thì thêm một chỗ vào lịch sử, nút Lùi của máy đưa về đúng danh sách */
  Tc.moLuot = async id => { cuon[dang] = scrollY; history.pushState({}, '', duong('luot', { luot: id })); await hien('luot', { luot: id }); scrollTo(0, 0); };
  Tc.veDs = async () => { history.replaceState(history.state, '', duong('luot')); await hien('luot', {}); scrollTo(0, cuon.luot || 0); };

  App.page('tro-ly-cm', {
    ten: 'Trợ lý chuyên môn', icon: 'diem', quyen: ['lich-noi-dung'],
    async render(el, q) {
      await Tc.nap(); E = el; Tc.dongLuot?.();
      if (/^\d+$/.test(q.id || '') && !q.luot) q = { luot: q.id };
      const ma = q.luot ? 'luot' : coTab(q.tab) ? q.tab : 'dung', cac = THU.filter(coTab);
      ve(el, html`<div class="dau"><h1>Trợ lý chuyên môn</h1>${App.duAn?.tong_quan && App.duAn.nhan_su ? html`<a class="nut" href="/admin#phong-marketing?da=${document.documentElement.dataset.ma}">${icon('dich')}<span>Các phòng AI</span></a>` : ''}</div><div class="tab gach tc-tabs" role="tablist" aria-label="Phần">${cac.map(m => html`<button type="button" role="tab" id="tc-tab-${m}" data-tab="${m}" aria-controls="tc-tam-${m}">${Tc.TAB[m].ten}<em class="so" hidden></em></button>`)}</div>${cac.map(m => html`<section role="tabpanel" id="tc-tam-${m}" data-tam-tab="${m}" aria-labelledby="tc-tab-${m}" hidden></section>`)}`);
      on(el, 'click', '[data-tab]', b => Tc.sangTab(b.dataset.tab));
      on(el, 'keydown', '[data-tab]', (b, e) => { const n = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!n) return; e.preventDefault(); const ds = $$('[data-tab]', el), t = ds[(ds.indexOf(b) + n + ds.length) % ds.length]; t.focus(); Tc.sangTab(t.dataset.tab); });
      Tc.veDem(); await hien(ma, q);
      /* Số trên tab: có lượt đang chạy thì hỏi mỗi 15 giây */
      clearInterval(cho); cho = setInterval(async () => { if (!el.isConnected) return clearInterval(cho); if (!document.hidden && Tc.d().dem?.dang) { await Tc.nap().catch(() => { }); Tc.veDem(); } }, 15000);
    },
  });
})();
