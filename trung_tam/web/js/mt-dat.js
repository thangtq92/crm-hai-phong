'use strict';
/* Hộp Đặt, Đề xuất, Chia xuống mục tiêu (mục tiêu và 1 tới 4 kết quả một lần, CRM soi lại trước khi lưu) và hộp Nhập số */
(() => {
  /* "1.200" là một nghìn hai, "1,9" và "1.9" đều là một phẩy chín. Rỗng hoặc sai thì null */
  const docSo = s => { s = String(s ?? '').trim().replace(/\s|%/g, ''); if (/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(s)) s = s.replace(/\./g, ''); s = s.replace(',', '.'); return /^-?\d+(\.\d+)?$/.test(s) ? +s : null; };
  const raSo = v => v == null ? '' : Number(v).toLocaleString('vi-VN', { maximumFractionDigits: 3 });
  MT.docSo = docSo;

  /* cha: đang chia mục tiêu này xuống. mau: điền sẵn từ tab Mẫu */
  MT.moDat = async (quy, m, { cha, mau } = {}) => {
    let D; try { D = await api.get('/tt/api/muc-tieu/dat', quy ? { quy } : {}); } catch (e) { return App.toast(e.message, 'loi'); }
    if (mau && D.cha.filter(c => c.cap === 'cty' && c.quy === D.quy).length >= 3) return App.toast('Quý này đã đủ 3 mục tiêu công ty. Bỏ bớt một mục tiêu trước', 'loi');
    if (mau) { const co = new Set(D.nguon.map(n => n.khoa)); mau = { ...mau, kq: mau.kq.map(k => co.has(k.nguon) ? k : { ...k, nguon: '' }) }; }
    if (cha) mau = { ten: '', cap: cha.cap === 'cty' ? 'da' : cha.cap === 'da' ? 'ph' : 'ng', ma: cha.ma, cha_id: cha.id, chia: true, kq: cha.kq.filter(k => !k.giu && !k.an).slice(0, 1).map(k => ({ ten: k.ten, nguon: k.nguon, ma: k.ma, dv: k.dv, dau: k.cong ? 0 : k.dau })) };
    MT.dat(D, m, mau);
  };
  const KIEU = [['0', 'Đạt tới đích'], ['1', 'Giữ không quá'], ['2', 'Giữ không dưới']];
  /* mau: mục tiêu điền sẵn, chưa có mã nên lưu thành mục tiêu mới */
  MT.dat = (D, m, mau) => {
    const goc = m || mau || {}, dx = D.sua === false, caps = [...(dx ? [] : [['cty', 'Cả công ty'], ...(D.du_an.length + D.du_an_dv.length ? [['da', 'Một dự án']] : [])]), ['ph', 'Một phòng'], ['ng', 'Một người']];
    const ng = [...D.nguoi]; for (const n of [m?.ai, ...(m?.kq || []).map(k => k.ai)]) if (n && !ng.some(i => i.id === n.id)) ng.push(n);
    const chonNg = (name, gt) => chon(name, ng.map(n => [n.id, n.ten + (n.chuc ? `, ${n.chuc}` : '')]), gt, { rong: 'Chọn người' });
    const cacDa = [...D.du_an, ...D.du_an_dv].map(d => [d.ma, d.ten]), dsDa = n => n?.loai === 'dich_vu' ? D.du_an_dv.map(d => [d.ma, d.ten]) : [...(D.moi_du_an && D.du_an.length > 1 ? [['*', 'Mọi dự án']] : []), ...D.du_an.map(d => [d.ma, d.ten])];
    const soTien = (v, dv) => v == null ? '' : MT.laTien(dv) && !MT.nhamDong(v, dv) ? MT.tienChu(v) : raSo(v);
    let so = 0;
    const motO = (k = {}) => { const g = D.nguon.find(n => n.khoa === k.nguon), i = ++so, tay = !k.nguon || !g, duAn = dsDa(g);
      return html`<fieldset class="mt-o" data-o="${k.id || ''}" data-cu="${k.an ? '1' : ''}"><legend>Kết quả <span data-stt></span></legend><button type="button" class="nut-icon" data-bo-o aria-label="Bỏ kết quả này">${icon('xoa')}</button>
        <div class="luoi">${o('Lấy số từ đâu', chon(`nguon${i}`, [...D.nguon.map(n => [n.khoa, n.ten]), ...(k.nguon && !g ? [[k.nguon, k.nguon_ten]] : []), ['', 'Nhập tay']], k.id || mau ? k.nguon ?? '' : D.nguon[i - 1]?.khoa ?? ''))}
          <div data-da>${o('Dự án', chon(`ma${i}`, k.nguon && !duAn.some(d => d[0] === (k.ma || '*')) ? [...duAn, [k.ma || '*', k.du_an || 'Mọi dự án']] : duAn, k.nguon ? k.ma || '*' : ''))}</div><div data-dv>${o('Đơn vị', html`<input name="dv${i}" maxlength="16" placeholder="video, bài, %" value="${tay ? k.dv || '' : ''}">`)}</div>
          ${o('Tên kết quả', html`<input name="ten${i}" maxlength="120" value="${k.ten || ''}" autocomplete="off">`, { ca: true })}
          <div data-dau>${o(html`Đầu kỳ <em data-dvi></em>`, html`<input name="dau${i}" value="${soTien(k.dau, k.dv)}" ${k.an ? 'placeholder="Giữ số cũ"' : ''}>`)}</div>${o(html`Đích cuối kỳ <em data-dvi></em>`, html`<input name="dich${i}" value="${soTien(k.dich, k.dv)}" ${k.an ? 'placeholder="Giữ số cũ"' : ''}>`)}
          ${o('Kiểu đích', chon(`giu${i}`, KIEU, String(k.giu || 0)))}${o('Người đứng tên', chonNg(`ai${i}`, k.ai?.id))}</div><p class="mt-hieu nho-chu" data-hieu hidden></p><p class="nho-chu mo" data-goi></p></fieldset>`; };
    const d = App.modal({
      tieuDe: m ? 'Sửa mục tiêu' : mau?.chia ? 'Chia mục tiêu xuống' : `${dx ? 'Đề xuất mục tiêu' : 'Mục tiêu'} ${MT.chuQuy(D.quy).toLowerCase()}`, rong: 'rong', nut: dx ? 'Gửi đề xuất' : m ? 'Lưu' : 'Đặt mục tiêu',
      than: html`<div class="luoi">${o('Mục tiêu', html`<input name="ten" maxlength="120" value="${goc.ten || ''}" autocomplete="off" placeholder="Ví dụ: Bán được nhiều hơn cho khách đã mua">`, { bat: true })}${o('Người chịu trách nhiệm', chonNg('ai', m?.ai?.id), { bat: true })}
          ${o('Mục tiêu này của ai', chon('cap', caps, goc.cap || caps[0][0]))}<div data-cap="da">${o('Dự án', chon('cap_ma', cacDa, goc.ma || ''))}</div><div data-cap="ph">${o('Phòng', chon('cap_ph', D.phong.map(p => [p.id, p.ten]), goc.phong_id || ''))}</div>
          <div data-cha>${o('Góp vào mục tiêu', chon('cha_id', D.cha.filter(c => c.id !== m?.id).map(c => [c.id, `${MT.laNam(c.quy) ? 'Cả năm: ' : ''}${c.ten}`]), goc.cha_id || '', { rong: 'Không góp vào mục tiêu nào' }))}</div>${o('Vì sao quan trọng', html`<input name="vi_sao" maxlength="200" value="${goc.vi_sao || ''}" autocomplete="off" placeholder="Một câu để người làm hiểu">`, { ca: true })}</div>
        <div data-cac-o>${mau && !mau.chia ? html`<p class="mt-tra mt-nhac">Số trong mẫu là ví dụ. Mức đầu quý CRM điền theo số thật nếu có, bạn sửa đích cho hợp với mình.</p>` : ''}${(m || mau) ? (m || mau).kq.map(k => motO(k)) : [motO(), motO()]}</div><div data-soi></div><button type="button" class="nut mt-them-o" data-them-o>${icon('them')}Thêm kết quả</button><p class="nho-chu mo mt-ghi">Phần trăm tính theo con số kết quả, không theo số việc đã làm. Điểm mục tiêu không tính vào lương. <span data-rieng>CRM chỉ cộng phần người này, phòng này làm ra, với số nào tách được.</span></p>`,
      luu: async f => {
        const kq = $$('.mt-o', d).map((h, i) => { const l = t => $(`[name^=${t}]`, h).value.trim(), an = h.dataset.cu && !l('dau') && !l('dich'), nguon = l('nguon');
          const v = { ...(h.dataset.o ? { id: +h.dataset.o } : {}), ten: l('ten'), nguon, ma: nguon && l('ma') !== '*' ? l('ma') : '', dv: l('dv'), ai: +l('ai'), giu: +l('giu'), dau: an ? null : so1(h, 'dau'), dich: an ? null : so1(h, 'dich') };
          if (!an && v.dau == null && !l('dau') && nguonCua(h)?.cong) v.dau = 0; if (!an && v.dau == null && v.giu) v.dau = v.dich;
          if (!an && (v.dau == null || v.dich == null)) { $(`[name^=${v.dau == null ? 'dau' : 'dich'}]`, h).focus(); throw new Error(`Kết quả ${i + 1}: nhập ${v.dau == null ? 'mức đầu kỳ' : 'đích'} bằng số`); }
          if (!v.id && ['ph', 'ng'].includes(f.cap) && nguonCua(h)?.rieng) v.rieng = true; /* mục tiêu của phòng, của người chỉ tính phần họ làm ra */
          if (!v.ai) throw new Error(`Kết quả ${i + 1}: chọn người đứng tên`);
          return v; });
        if (!f.ai) throw new Error('Chọn người chịu trách nhiệm mục tiêu');
        const gui = { ...(m ? { id: m.id, ban: m.ban } : {}), quy: m?.quy || D.quy, ten: f.ten, ai: +f.ai, cap: f.cap, ma: f.cap === 'da' ? f.cap_ma : '', phong_id: f.cap === 'ph' ? +f.cap_ph || null : null, cha_id: +f.cha_id || null, vi_sao: f.vi_sao, kq };
        /* Soi lần đầu: có điều nên xem thì hiện ra, bấm lần nữa mới lưu. Soi không được thì vẫn lưu */
        if (!d._soi) { let r = []; try { r = (await api.post('/tt/api/muc-tieu/kiem', gui)).ds; } catch { } d._soi = true;
          if (r.length) { ve($('[data-soi]', d), html`<div class="mt-soi"><b>${icon('canh')}CRM thấy ${r.length} điều nên xem lại</b><ul>${r.map(c => html`<li><b>${c.chu}</b><small>${c.vi}</small></li>`)}</ul></div>`); $('[data-soi]', d).scrollIntoView({ block: 'nearest' }); throw new Error(`Có ${r.length} điều nên xem lại. Sửa, hoặc bấm lần nữa để vẫn lưu`); } }
        await api.post('/tt/api/muc-tieu' + (dx ? '/de-xuat' : ''), gui); App.toast(dx ? 'Đã gửi đề xuất, chờ duyệt' : m ? 'Đã lưu mục tiêu' : 'Đã đặt mục tiêu'); App.diToi('muc-tieu', { tab: 'muc-tieu', quy: D.quy }); App.lamMoi();
      },
    });
    const nguonCua = h => D.nguon.find(n => n.khoa === $('[name^=nguon]', h).value), dvCua = h => nguonCua(h)?.dv ?? $('[name^=dv]', h).value, so1 = (h, t) => { const v = $(`[name^=${t}]`, h).value; return MT.laTien(dvCua(h)) ? MT.docTien(v) : docSo(v); };
    const hieu = h => { const p = $('[data-hieu]', h), t = MT.laTien(dvCua(h)), v = so1(h, 'dich'), co = $('[name^=dich]', h).value.trim(); p.hidden = !t; if (t) { p.textContent = !co ? 'Gõ 840tr, 0,84 tỷ hay 840.000.000 đều được' : v == null ? 'Chưa đọc được đích. Gõ như 840tr hoặc 0,84 tỷ' : MT.nhamDong(v, 'triệu') ? `${MT.tienChu(v)}: quá lớn, xem lại` : `CRM hiểu đích là ${MT.tienChu(v)} (${raSo(v * 1e6)}đ)`; p.classList.toggle('sai', !!co && (v == null || MT.nhamDong(v, 'triệu'))); } };
    const capDoi = () => { const c = $('[name=cap]', d).value; $$('[data-cap]', d).forEach(e => { e.hidden = e.dataset.cap !== c; }); $('[data-rieng]', d).hidden = !['ph', 'ng'].includes(c); danh(); };
    const danh = () => { const ds = $$('.mt-o', d); ds.forEach((h, i) => { $('[data-stt]', h).textContent = i + 1; $('[data-bo-o]', h).hidden = ds.length <= ($('[name=cap]', d).value === 'cty' && !$('[name=cha_id]', d).value ? 2 : 1); }); $('[data-them-o]', d).hidden = ds.length >= 4; };
    /* Đổi nguồn: điền tên, đơn vị, và mức đầu quý lấy từ quý trước */
    const nguonDoi = async (h, tuDien) => {
      const n = D.nguon.find(i => i.khoa === $('[name^=nguon]', h).value), ten = $('[name^=ten]', h), dau = $('[name^=dau]', h), goi = $('[data-goi]', h), ma = $('[name^=ma]', h);
      $('[data-da]', h).hidden = !$('[name^=nguon]', h).value; $('[data-dv]', h).hidden = !!$('[name^=nguon]', h).value;
      $$('[data-dvi]', h).forEach(e => { e.textContent = n ? `(${n.dv})` : ''; }); goi.textContent = n ? n.mo + '.' : ''; $('[data-dau]', h).hidden = !!n?.cong; hieu(h); if (!n || !tuDien) return;
      if (ma.dataset.loai !== n.loai) { const cu = ma.value; ve(ma, dsDa(n).map(([k, t]) => html`<option value="${k}">${t}</option>`)); if (dsDa(n).some(i => i[0] === cu)) ma.value = cu; ma.dataset.loai = n.loai; }
      if (!ten.value || D.nguon.some(i => i.ten === ten.value)) ten.value = n.ten; if (!ma.value) return;
      const luot = h._luot = (h._luot || 0) + 1; let r; dau.value = n.cong ? '0' : '';
      try { r = await api.get('/tt/api/muc-tieu/so', { nguon: n.khoa, ma: ma.value === '*' ? '' : ma.value, quy: m?.quy || D.quy }); } catch { return; }
      if (luot !== h._luot || !h.isConnected) return;
      const co = r.truoc ?? r.nay; if (!n.cong && !dau.value && co != null) dau.value = raSo(co);
      goi.textContent = `${n.mo}. ${r.truoc != null ? `Kỳ trước: ${MT.so(r.truoc, n.dv)}. ` : ''}${r.nay != null ? `${n.cong ? 'Kỳ này tới nay' : 'Đang ở'}: ${MT.so(r.nay, n.dv)}.` : r.truoc == null ? 'Chưa có số cũ để tham khảo.' : ''}`;
    };
    on(d, 'click', '[data-them-o]', () => { const h = document.createElement('div'); ve(h, motO()); const c = h.firstElementChild; $('[data-cac-o]', d).append(c); danh(); nguonDoi(c, true); $('select', c).focus(); });
    on(d, 'click', '[data-bo-o]', b => { b.closest('.mt-o').remove(); danh(); });
    on(d, 'change', '[name^=nguon], [name^=ma]', s => nguonDoi(s.closest('.mt-o'), true));
    on(d, 'change', '[name=cap], [name=cha_id]', capDoi); d.addEventListener('input', e => { const h = e.target.closest('.mt-o'); if (h) hieu(h); d._soi = false; ve($('[data-soi]', d), ''); });
    capDoi(); $$('.mt-o', d).forEach(h => { const ten = $('[name^=ten]', h).value; nguonDoi(h, !m); if (mau) $('[name^=ten]', h).value = ten; });
  };

  MT.nhapSo = k => App.modal({
    tieuDe: 'Nhập số mới nhất', rong: 'nho', nut: 'Lưu số',
    than: html`<p class="mt-hop-ten"><b>${k.ten}</b><br><span class="mo">${MT.tuDen(k)}${k.nay != null ? `. Lần trước ${MT.so(k.nay, k.dv)}` : ''}</span></p>${o(`Đang ở${k.dv ? ` (${k.dv})` : ''}`, html`<input name="gt" value="${raSo(k.nay)}">`, { goi: 'Nhập tổng từ đầu kỳ tới nay, không phải số của riêng tuần này' })}`,
    luu: async f => { const v = MT.laTien(k.dv) ? MT.docTien(f.gt) : docSo(f.gt); if (v == null) throw new Error('Nhập một con số'); await api.post('/tt/api/muc-tieu/nhap', { id: k.id, gia_tri: v }); App.toast('Đã lưu số'); App.lamMoi(); },
  });
})();
