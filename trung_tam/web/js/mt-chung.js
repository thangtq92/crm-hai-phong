'use strict';
/* Phần dùng chung của mục tiêu: đọc và viết số tiền, ô nhập tiền có dòng "CRM hiểu là", tên kỳ, chia mốc, thanh nhịp. Đọc tiền phải cho cùng kết quả với mt_tien.py (kiem/mt_tinh_kiem.py đối chiếu) */
(() => {
  const DV = { ty: 1000, ti: 1000, trieu: 1, tr: 1, nghin: .001, ngan: .001, k: .001, dong: 1e-6, d: 1e-6, vnd: 1e-6 }, LON = 1e6;
  const SO = '\\d+(?:[.,]\\d+)*', TEN = Object.keys(DV).sort((a, b) => b.length - a.length).join('|'), CA = new RegExp(`^(${SO})(?:(${TEN})(\\d{1,3})?)?((?:${SO})(?:${TEN}))?$`);
  const khongDau = t => String(t ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase(), lam6 = v => Math.round(v * 1e6) / 1e6;
  const doc1 = s => { for (const n of ['\\.', ',']) if (new RegExp(`^[1-9]\\d{0,2}(${n}\\d{3})+([.,]\\d+)?$`).test(s)) s = s.replace(new RegExp(n, 'g'), ''); s = s.replace(/,/g, '.'); return /^\d+(\.\d+)?$/.test(s) ? +s : null; };
  /* "840tr", "0,84 tỷ", "840.000.000" đều là 840 (triệu). Không đọc được thì null */
  MT.docTien = t => {
    const s = khongDau(t).replace(/\s+/g, '').replace(/(trieu|tr|ty|ti|nghin|ngan|k)(\d*)(dong|vnd|d)$/, '$1$2'), m = CA.exec(s), v = m ? doc1(m[1]) : null;
    if (v == null) return null; if (!m[2]) return m[4] ? null : lam6(v >= 1e6 ? v / 1e6 : v);
    let kq = v * DV[m[2]] + (m[3] ? +('0.' + m[3]) * DV[m[2]] : 0); if (m[4]) { const sau = MT.docTien(m[4]); if (sau == null) return null; kq += sau; } return lam6(kq);
  };
  const viet = (v, le = 1) => Number(v).toLocaleString('vi-VN', { maximumFractionDigits: le });
  MT.viet = viet; MT.laTien = dv => ['trieu', 'tr', 'trieu dong', 'trd'].includes(khongDau(dv).trim());
  MT.tienChu = v => { const a = Math.abs(v); return a >= 1000 ? viet(v / 1000, 2) + ' tỷ' : a >= 1 || !v ? viet(v) + ' triệu' : viet(v * 1000, 0) + ' nghìn'; };
  MT.nhamDong = (v, dv) => v != null && MT.laTien(dv) && Math.abs(v) >= LON;
  /* Tiền của một đơn, một khách tính bằng đồng */
  MT.dongChu = v => v == null ? 'chưa có' : v >= 1e6 ? viet(v / 1e6, 2) + ' triệu' : v >= 1e3 ? viet(v / 1e3, 0) + ' nghìn' : viet(v, 0) + 'đ';
  MT.soDv = (v, dv) => dv === 'đ' ? MT.dongChu(v) : MT.so(v, dv);

  /* Ô số. Tiền thì gõ kiểu nào cũng được, dòng nhỏ bên dưới nói CRM hiểu là bao nhiêu */
  const hieu = (t, v) => !t.trim() ? 'Gõ 840tr, 0,84 tỷ hay 840.000.000 đều được' : v == null ? 'Chưa đọc được số này. Gõ như 840tr hoặc 0,84 tỷ' : v >= LON ? `${MT.tienChu(v)}: quá lớn, xem lại` : `CRM hiểu: ${MT.tienChu(v)}${v >= 1 ? ` (${viet(v * 1e6, 0)}đ)` : ''}`;
  MT.oSo = (thuoc, v, dv, { rong = '', nhan = 'Đích', cam = false, hien = true } = {}) => { const t = MT.laTien(dv), s = v == null ? '' : t && !MT.nhamDong(v, dv) ? MT.tienChu(v) : viet(v, 3);
    return html`<span class="mt-oso"><input ${new An(thuoc)} name="so" inputmode="${t ? 'text' : 'decimal'}" data-dv="${dv}" value="${s}" placeholder="${rong}" aria-label="${nhan}" autocomplete="off" ${cam ? 'disabled' : ''}>${t ? '' : html`<em>${dv}</em>`}${t && hien ? html`<small data-hieu>${hieu(s, v)}</small>` : ''}</span>`; };
  MT.docO = i => MT.laTien(i.dataset.dv) ? MT.docTien(i.value) : MT.docSo(i.value);
  MT.ngheO = (h, doi) => { h.addEventListener('input', e => { const i = e.target; if (!i.matches('.mt-oso input')) return; const v = MT.docO(i), g = i.parentElement.querySelector('[data-hieu]'); if (g) { g.textContent = hieu(i.value, v); g.classList.toggle('sai', !!i.value.trim() && (v == null || v >= LON)); } i.classList.toggle('sai', !!i.value.trim() && v == null); doi?.(i, v); }); };

  /* Kỳ: '2027-1' quý, '2027-0' năm, '2027-01' tháng */
  MT.tenKy = k => k.length === 7 ? `Tháng ${+k.slice(5)}` : +k[5] ? `Quý ${k[5]}` : `Năm ${k.slice(0, 4)}`;
  MT.chiaMoc = (ngay, dich) => { const ky = Object.keys(ngay), tong = ky.reduce((t, k) => t + ngay[k], 0) || 1, le = dich >= 100 ? 1 : 10, kq = {}; let con = dich; ky.forEach((k, i) => { kq[k] = i < ky.length - 1 ? Math.round(dich * ngay[k] / tong * le) / le : Math.round(con * 1000) / 1000; con -= kq[k]; }); return kq; };

  MT.CAP = { cty: ['Công ty', 'van_phong'], da: ['Dự án', 'hop'], ph: ['Phòng', 'khach'], ng: ['Cá nhân', 'nguoi'] };
  MT.nhanCap = m => html`<span class="mt-cap ${m.cap}">${icon(MT.CAP[m.cap][1])}${MT.laNam(m.quy) ? 'Cả năm' : m.cap === 'da' ? m.du_an || 'Dự án' : m.cap === 'ph' ? m.phong || 'Phòng' : MT.CAP[m.cap][0]}</span>`;
  MT.TIN = { 1: ['Đỏ', 'Khó đạt, cần giúp', 'nguy'], 2: ['Vàng', 'Có thể trượt', 'cham'], 3: ['Xanh', 'Tự tin đạt', 'kip'] };
  /* Bốn chấm tự tin của bốn tuần gần nhất, tuần này ở cuối */
  MT.chamTin = ds => html`<span class="mt-tin" role="img" aria-label="Mức tự tin 4 tuần: ${(ds || [0, 0, 0, 0]).map(t => t ? MT.TIN[t][0].toLowerCase() : 'chưa rà').join(', ')}">${(ds || [0, 0, 0, 0]).map(t => html`<i class="${t ? MT.TIN[t][2] : ''}"></i>`)}</span>`;
})();
