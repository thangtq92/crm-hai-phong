'use strict';
/* Trợ lý chuyên môn, chạy cả chuỗi bước (dv_tc_chuoi.py).
   Ở phiếu: Tc.chuoiO(s) ô chọn, chuoiGan gắn việc bật tắt, chuoiThan phần thêm vào gói gửi, chuoiCan các ô phải điền, chuoiUoc gói để ước giá.
   Ở màn một lượt: Tc.chuoiThe(r) dòng cho thấy đang ở bước nào, chuoiSang(r) nút mở bước chuỗi đang đứng, chuoiBai(r) bài sắp thành nháp (tab Chờ duyệt cũng dùng), chuoiNut gắn nút Dừng chuỗi, Làm tiếp. */
(() => {
  const cua = s => Tc.d().chuoi?.[s.ma], bat = f => !!$('[name=chuoi]', f)?.checked;
  Tc.chuoiO = s => { const c = cua(s); return c ? html`<div class="tc-chuoi-o"><label class="kiem"><input type="checkbox" name="chuoi"><span>Làm cả chuỗi, chỉ dừng ở bước cần duyệt</span></label><small class="mo">${c.buoc.map(b => b.ten + (b.cong ? ' (người duyệt)' : '')).join(', rồi ')}. Bước nào máy soát thấy lỗi thì dừng chờ người.</small><div class="tc-chuoi-them" data-chuoi-them hidden></div></div>` : ''; };
  Tc.chuoiThan = f => bat(f) ? { chuoi: true } : {};
  Tc.chuoiCan = (s, b) => b.chuoi ? cua(s).o : s.dau_vao || [];
  Tc.chuoiUoc = (s, b) => { if (!b.chuoi) return b; const c = cua(s), dau = new Set(c.o.filter(x => x.dau).map(x => x.k)), { chuoi, ...con } = b; return { ...con, skill: c.skill, dau_vao: Object.fromEntries(Object.entries(b.dau_vao).filter(([k]) => dau.has(k))) }; };
  Tc.chuoiGan = (f, s, cu, oMot, doi) => {
    const c = cua(s), hop = $('[name=chuoi]', f); if (!hop) return;
    const rieng = new Set((s.dau_vao || []).map(x => x.k)), can = new Set(c.o.map(x => x.k)), them = c.o.filter(x => !rieng.has(x.k)), noi = $('[data-chuoi-them]', f);
    /* Ô chỉ Leader có thì các bước không đọc: ẩn đi để khỏi điền uổng. Ô của bước sau thì hiện thêm */
    const xep = () => { noi.hidden = !hop.checked || !them.length; $$('[data-vao]', noi).forEach(t => { t.closest('.o').hidden = !hop.checked; }); $$('[data-vao]', f).filter(t => rieng.has(t.dataset.vao)).forEach(t => { t.closest('.o').hidden = hop.checked && !can.has(t.dataset.vao); }); };
    ve(noi, html`${them.map(x => oMot(x, cu[x.k]))}`); xep(); hop.addEventListener('change', () => { xep(); doi(); });
  };

  /* ---------- Màn một lượt ---------- */
  const mau = b => b.tt === 'qua' || b.tt === 'dat' ? 'xong' : b.tt === 'hong' ? 'hong' : b.tt === 'tra_lai' ? '' : b.luot ? 'dang' : '';
  Tc.chuoiBai = r => { const b = r.chuoi?.bai; return b ? html`<details class="tc-ctx tc-chuoi-bai"><summary>${icon('sua')}<span>Bài sẽ thành nháp khi bấm Đạt: <b>${b.ten}</b></span>${icon('xuong')}</summary><div class="tc-bai">${TcChu.md(b.md)}</div></details>` : ''; };
  /* Đang xem lượt của bước khác với bước chuỗi đang đứng: nút nằm ngay dưới tên lượt để điện thoại thấy không phải cuộn */
  Tc.chuoiSang = r => { const c = r.chuoi, nay = c?.ds[c.buoc - 1]; return c && c.tt !== 'dung' && nay.luot && nay.luot !== r.luot.id ? html`<button type="button" class="nut chinh tc-sang" data-chuoi-mo="${nay.luot}">${c.tt === 'xong' ? 'Mở bước cuối' : 'Chuỗi đang ở bước'} ${nay.ten}${icon('phai')}</button>` : ''; };
  Tc.chuoiThe = r => {
    const c = r.chuoi; if (!c) return ''; const nay = c.ds[c.buoc - 1], dau = c.tt === 'xong' ? (c.ly ? 'Chuỗi đã duyệt, chưa có bài nháp' : 'Chuỗi đã xong') : c.tt === 'dung' ? 'Chuỗi đã dừng' : `Chuỗi đang ở bước ${c.buoc} trên ${c.tong}: ${nay.ten}`;
    return html`<section class="khoi tc-chuoi" aria-label="Chuỗi bước"><header><div><h3>${dau}</h3>${c.ly ? html`<p role="status">${c.ly}</p>` : ''}</div><div class="nhom-nut">${c.tiep ? html`<button type="button" class="nut chinh" data-chuoi-tiep>Làm tiếp</button>` : ''}${c.dung ? html`<button type="button" class="nut" data-chuoi-dung>Dừng chuỗi</button>` : ''}</div></header>
      <ol>${c.ds.map((b, i) => html`<li class="${mau(b)}" ${i + 1 === c.day ? html`aria-current="step"` : ''}>${b.luot ? html`<button type="button" data-chuoi-mo="${b.luot}">${b.ten}</button>` : html`<span>${b.ten}</span>`}${b.cong ? html`<small>${b.cong}</small>` : ''}</li>`)}</ol>
      ${Tc.chuoiBai(r)}</section>`;
  };
  Tc.chuoiNut = (el, r, lai) => {
    on(el, 'click', '[data-chuoi-mo]', b => { if (+b.dataset.chuoiMo !== r().luot.id) Tc.moLuot(+b.dataset.chuoiMo); });
    on(el, 'click', '[data-chuoi-dung]', async b => { if (await App.hoi('Dừng chuỗi này?', { nut: 'Dừng chuỗi', huy: 'Để chạy tiếp', nguy: true, giaiThich: 'Bước đang làm vẫn chạy nốt rồi chờ duyệt. Các bước sau không tự mở nữa.' })) App.lam(b, async () => { await Tc.post('/chuoi/dung', { id: r().luot.id }); await lai(); }, 'Đã dừng chuỗi'); });
    on(el, 'click', '[data-chuoi-tiep]', b => {
      const id = r().luot.id, t = r().chuoi.thieu, di = async dau_vao => { const k = await Tc.post('/chuoi/tiep', { id, dau_vao }); await Tc.moLuot(k.id); };
      if (!t.length) return App.lam(b, () => di({}), 'Đã mở bước sau');
      App.modal({ tieuDe: 'Bước sau còn thiếu thông tin', rong: 'nho', nut: 'Làm tiếp', than: html`<div class="luoi mot">${t.map(x => o(x.ten, html`<textarea name="o_${x.k}" rows="2" maxlength="20000"></textarea>`, { bat: true }))}</div>`, luu: async f => { const v = Object.fromEntries(t.map(x => [x.k, String(f['o_' + x.k] || '').trim()])); if (Object.values(v).some(x => !x)) throw new Error('Điền đủ các ô rồi bấm Làm tiếp'); await di(v); } });
    });
  };
})();
