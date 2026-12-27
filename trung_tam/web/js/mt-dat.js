'use strict';
/* Hộp Đặt mục tiêu (mục tiêu và 2 tới 4 kết quả một lần) và hộp Nhập số */
(() => {
  /* "1.200" là một nghìn hai, "1,9" và "1.9" đều là một phẩy chín. Rỗng hoặc sai thì null */
  const docSo = s => { s = String(s ?? '').trim().replace(/\s|%/g, ''); if (/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(s)) s = s.replace(/\./g, ''); s = s.replace(',', '.'); return /^-?\d+(\.\d+)?$/.test(s) ? +s : null; };
  const raSo = v => v == null ? '' : Number(v).toLocaleString('vi-VN', { maximumFractionDigits: 3 });
  MT.docSo = docSo;

  /* mau: mục tiêu điền sẵn từ tab Mẫu, chưa có mã nên lưu thành mục tiêu mới */
  MT.dat = (D, m, mau) => {
    const ng = [...D.nguoi]; for (const n of [m?.ai, ...(m?.kq || []).map(k => k.ai)]) if (n && !ng.some(i => i.id === n.id)) ng.push(n);
    const chonNg = (name, gt) => chon(name, ng.map(n => [n.id, n.ten + (n.chuc ? `, ${n.chuc}` : '')]), gt, { rong: 'Chọn người' });
    const duAn = [...(D.moi_du_an && D.du_an.length > 1 ? [['*', 'Mọi dự án']] : []), ...D.du_an.map(d => [d.ma, d.ten])];
    let so = 0;
    const motO = (k = {}) => { const g = D.nguon.find(n => n.khoa === k.nguon), i = ++so, tay = !k.nguon || !g;
      return html`<fieldset class="mt-o" data-o="${k.id || ''}" data-cu="${k.an ? '1' : ''}"><legend>Kết quả <span data-stt></span></legend><button type="button" class="nut-icon" data-bo-o aria-label="Bỏ kết quả này">${icon('xoa')}</button>
        <div class="luoi">${o('Lấy số từ đâu', chon(`nguon${i}`, [...D.nguon.map(n => [n.khoa, n.ten]), ...(k.nguon && !g ? [[k.nguon, k.nguon_ten]] : []), ['', 'Nhập tay']], k.id || mau ? k.nguon ?? '' : D.nguon[i - 1]?.khoa ?? ''))}
          <div data-da>${o('Dự án', chon(`ma${i}`, k.nguon && !duAn.some(d => d[0] === (k.ma || '*')) ? [...duAn, [k.ma || '*', k.du_an || 'Mọi dự án']] : duAn, k.nguon ? k.ma || '*' : ''))}</div><div data-dv>${o('Đơn vị', html`<input name="dv${i}" maxlength="16" placeholder="video, bài, %" value="${tay ? k.dv || '' : ''}">`)}</div>
          ${o('Tên kết quả', html`<input name="ten${i}" maxlength="120" value="${k.ten || ''}" autocomplete="off">`, { ca: true })}
          ${o(html`Đầu quý <em data-dvi></em>`, html`<input name="dau${i}" inputmode="decimal" value="${raSo(k.dau)}" ${k.an ? 'placeholder="Giữ số cũ"' : ''}>`)}${o(html`Đích cuối quý <em data-dvi></em>`, html`<input name="dich${i}" inputmode="decimal" value="${raSo(k.dich)}" ${k.an ? 'placeholder="Giữ số cũ"' : ''}>`)}
          ${o('Người đứng tên', chonNg(`ai${i}`, k.ai?.id), { ca: true })}</div><p class="nho-chu mo" data-goi></p></fieldset>`; };
    const d = App.modal({
      tieuDe: m ? 'Sửa mục tiêu' : `Mục tiêu ${MT.chuQuy(D.quy).toLowerCase()}`, rong: 'rong', nut: m ? 'Lưu' : 'Đặt mục tiêu',
      than: html`<div class="luoi">${o('Mục tiêu', html`<input name="ten" maxlength="120" value="${(m || mau)?.ten || ''}" autocomplete="off" placeholder="Ví dụ: Bán được nhiều hơn cho khách đã mua">`, { bat: true, goi: 'Nói điều muốn đạt, chưa cần con số' })}${o('Người chịu trách nhiệm', chonNg('ai', m?.ai?.id), { bat: true })}</div>
        <div data-cac-o>${mau ? html`<p class="mt-tra mt-nhac">Số trong mẫu là ví dụ. Mức đầu quý CRM điền theo số thật nếu có, bạn sửa đích cho hợp với mình.</p>` : ''}${(m || mau) ? (m || mau).kq.map(k => motO(k)) : [motO(), motO()]}</div><button type="button" class="nut mt-them-o" data-them-o>${icon('them')}Thêm kết quả</button><p class="nho-chu mo mt-ghi">Phần trăm tính theo con số kết quả, không theo số việc đã làm. Điểm mục tiêu không tính vào lương.</p>`,
      luu: async f => {
        const kq = $$('.mt-o', d).map((h, i) => { const l = t => $(`[name^=${t}]`, h).value.trim(), an = h.dataset.cu && !l('dau') && !l('dich'), nguon = l('nguon');
          const v = { ...(h.dataset.o ? { id: +h.dataset.o } : {}), ten: l('ten'), nguon, ma: nguon && l('ma') !== '*' ? l('ma') : '', dv: l('dv'), ai: +l('ai'), dau: an ? null : docSo(l('dau')), dich: an ? null : docSo(l('dich')) };
          if (!an && (v.dau == null || v.dich == null)) { $(`[name^=${v.dau == null ? 'dau' : 'dich'}]`, h).focus(); throw new Error(`Kết quả ${i + 1}: nhập ${v.dau == null ? 'mức đầu quý' : 'đích'} bằng số`); }
          if (!v.ai) throw new Error(`Kết quả ${i + 1}: chọn người đứng tên`);
          return v; });
        if (!f.ai) throw new Error('Chọn người chịu trách nhiệm mục tiêu');
        await api.post('/tt/api/muc-tieu', { ...(m ? { id: m.id } : {}), quy: D.quy, ten: f.ten, ai: +f.ai, kq });
        App.toast(m ? 'Đã lưu mục tiêu' : 'Đã đặt mục tiêu'); App.diToi('muc-tieu', { tab: 'muc-tieu', quy: D.quy }); App.lamMoi();
      },
    });
    const danh = () => { const ds = $$('.mt-o', d); ds.forEach((h, i) => { $('[data-stt]', h).textContent = i + 1; $('[data-bo-o]', h).hidden = ds.length <= 2; }); $('[data-them-o]', d).hidden = ds.length >= 4; };
    /* Đổi nguồn: điền tên, đơn vị, và mức đầu quý lấy từ quý trước */
    const nguonDoi = async (h, tuDien) => {
      const n = D.nguon.find(i => i.khoa === $('[name^=nguon]', h).value), ten = $('[name^=ten]', h), dau = $('[name^=dau]', h), goi = $('[data-goi]', h), ma = $('[name^=ma]', h);
      $('[data-da]', h).hidden = !$('[name^=nguon]', h).value; $('[data-dv]', h).hidden = !!$('[name^=nguon]', h).value;
      $$('[data-dvi]', h).forEach(e => { e.textContent = n ? `(${n.dv})` : ''; }); goi.textContent = n ? n.mo + '.' : ''; if (!n || !tuDien) return;
      if (!ten.value || D.nguon.some(i => i.ten === ten.value)) ten.value = n.ten; if (!ma.value) return;
      const luot = h._luot = (h._luot || 0) + 1; let r; if (n.cong) dau.value = '0'; else dau.value = '';
      try { r = await api.get('/tt/api/muc-tieu/so', { nguon: n.khoa, ma: ma.value === '*' ? '' : ma.value, quy: D.quy }); } catch { return; }
      if (luot !== h._luot || !h.isConnected) return;
      const co = r.truoc ?? r.nay; if (!n.cong && !dau.value && co != null) dau.value = raSo(co);
      goi.textContent = `${n.mo}. ${r.truoc != null ? `Quý trước: ${MT.so(r.truoc, n.dv)}. ` : ''}${r.nay != null ? `${n.cong ? 'Quý này tới nay' : 'Đang ở'}: ${MT.so(r.nay, n.dv)}.` : r.truoc == null ? 'Chưa có số cũ để tham khảo.' : ''}`;
    };
    on(d, 'click', '[data-them-o]', () => { const h = document.createElement('div'); ve(h, motO()); const c = h.firstElementChild; $('[data-cac-o]', d).append(c); danh(); nguonDoi(c, true); $('select', c).focus(); });
    on(d, 'click', '[data-bo-o]', b => { b.closest('.mt-o').remove(); danh(); });
    on(d, 'change', '[name^=nguon], [name^=ma]', s => nguonDoi(s.closest('.mt-o'), true));
    danh(); $$('.mt-o', d).forEach(h => { const ten = $('[name^=ten]', h).value; nguonDoi(h, !m); if (mau) $('[name^=ten]', h).value = ten; });
  };

  MT.nhapSo = k => App.modal({
    tieuDe: 'Nhập số mới nhất', rong: 'nho', nut: 'Lưu số',
    than: html`<p class="mt-hop-ten"><b>${k.ten}</b><br><span class="mo">${MT.tuDen(k)}${k.nay != null ? `. Lần trước ${MT.so(k.nay, k.dv)}` : ''}</span></p>${o(`Đang ở${k.dv ? ` (${k.dv})` : ''}`, html`<input name="gt" inputmode="decimal" value="${raSo(k.nay)}">`, { goi: 'Nhập tổng từ đầu quý tới nay, không phải số của riêng tuần này' })}`,
    luu: async f => { const v = docSo(f.gt); if (v == null) throw new Error('Nhập một con số'); await api.post('/tt/api/muc-tieu/nhap', { id: k.id, gia_tri: v }); App.toast('Đã lưu số'); App.lamMoi(); },
  });
})();
