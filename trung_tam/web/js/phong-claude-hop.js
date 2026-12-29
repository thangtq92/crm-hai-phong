'use strict';
/* Biển của cảnh Phòng Claude (phong-claude-canh.js gọi): rê chuột hoặc đi bằng phím tới thì hiện thông số nhanh, bấm hoặc Enter thì mở hộp có số và từng sự vụ, mỗi dòng dẫn tới đúng chỗ. Số không có nguồn thì ghi chưa có tin (phong_viec.py) */
const PCH_TEN = { nguoi: 'Nhận việc', api: 'Kiểm', kho: 'Ghép', sao: 'Lên trang chính', may: 'Claude', ai: 'Máy chủ CRM' }, PCH_GH = /^https:\/\/github\.com\//;
const pchSo = n => n == null ? 'chưa có tin' : fmt.so(n);
/* Đường dẫn tới đúng một dòng (?ma=, ?ban=): mở luôn hộp chi tiết khi màn hiện xong. Tải lại số tại chỗ thì không bật hộp lần nữa */
let _moNgay = ''; addEventListener('hashchange', () => { _moNgay = ''; });
const moNgay = (el, fn) => { const h = location.hash; if (_moNgay === h) return; _moNgay = h; const cho = n => setTimeout(() => location.hash !== h ? 0 : el.isConnected ? fn() : n && cho(n - 1), 120); cho(30); };

/* lay(): số đang hiện; bam: xem pcCanh */
const pcHop = (ban, lay, bam) => {
  const the = Object.assign(document.createElement('div'), { className: 'pch-nhanh', id: 'pch-nhanh', hidden: true }); the.setAttribute('role', 'tooltip'); ban.append(the);
  let dang = '', neo = null, mo_ = false;
  const ten = (k, d) => k[1] !== '-' ? PCH_TEN[k] : d.phien.find(p => p.ma === k.slice(2))?.ten || 'Các phiên khác';
  const so = (k, d) => {
    if (k === 'ai') { const s = d.may_chu; return s ? [['Lượt mỗi phút', s.phut], ['Người đang dùng', s.nguoi], ['Cảnh báo', s.canh_bao]] : []; }
    if (k[1] !== '-') return (d.bien[k] || []).map(x => [x.ten, x.so]);
    const co = new Set([...ban.querySelectorAll('[data-k^="p-"]')].map(e => e.dataset.k.slice(2))), ps = k === 'p-' ? d.phien.filter(p => !co.has(p.ma)) : d.phien.filter(p => p.ma === k.slice(2));
    return [['Đang chạy', 'chay'], ['Xong', 'xong'], ['Tất cả', 'tong']].map(([t, m]) => [t, ps.reduce((a, p) => a + p[m], 0)]);
  };
  const an = () => { dang = ''; the.hidden = true; neo?.removeAttribute('aria-describedby'); neo = null; };
  const hien = (k, e) => {
    const { d, mat } = lay(); if (!d || !e) return an(); if (neo !== e) neo?.removeAttribute('aria-describedby');
    dang = k; neo = e; e.setAttribute('aria-describedby', 'pch-nhanh');
    ve(the, html`<b>${ten(k, d)}</b>${mat ? html`<p>Mất kết nối, số có thể đã cũ</p>` : k !== 'ai' && k !== 'nguoi' && k !== 'sao' && pcIm(d) ? html`<p>${pcIm(d)}</p>` : ''}<dl>${so(k, d).map(([t, n]) => html`<dt>${t}</dt><dd class="${n == null ? 'trong' : ''}">${pchSo(n)}</dd>`)}</dl><small>${k === 'ai' ? 'Bấm để mở Sức khỏe hệ thống' : 'Bấm để xem từng việc'}</small>`);
    the.hidden = false; const r = e.getBoundingClientRect(), b = ban.getBoundingClientRect(), w = the.offsetWidth, h = the.offsetHeight, tren = r.top - b.top - h - 8;
    the.style.left = Math.max(6, Math.min(b.width - w - 6, r.left - b.left + r.width / 2 - w / 2)) + 'px'; the.style.top = Math.max(6, tren >= 6 ? tren : Math.min(b.height - h - 6, r.bottom - b.top + 8)) + 'px';
  };
  const nhan = k => $(`[data-xl="${CSS.escape(k)}"]`, ban) || $(`[data-k="${CSS.escape(k)}"]`, ban);
  ban.addEventListener('focusin', e => { const b = e.target.closest('[data-k], [data-xl]'); if (b?.matches(':focus-visible')) hien(b.dataset.k || b.dataset.xl, b); }); ban.addEventListener('focusout', an);
  ban.addEventListener('pointerleave', an); ban.addEventListener('keydown', e => { if (e.key === 'Escape' && dang) { e.stopPropagation(); an(); } });

  const dong = (x, luc) => {
    const ngoai = PCH_GH.test(x.dich), ruot = html`<b>${x.chu}</b><small>${[x.phu, ngoai ? 'mở GitHub' : ''].filter(Boolean).join(', ')}</small>${x.luc ? html`<time datetime="${x.luc}" title="${fmt.gio(x.luc)}">${pcCach(pcGiay(luc, x.luc))}</time>` : ''}`;
    return html`<li class="${x.muc}">${ngoai ? html`<a href="${x.dich}" target="_blank" rel="noopener noreferrer">${ruot}</a>` : x.dich[0] === '#' ? html`<a href="${x.dich}">${ruot}</a>` : html`<div>${ruot}</div>`}</li>`;
  };
  const NUT = [['#so-yeu-cau', 'Mở Duyệt việc'], ['#suc-khoe', 'Mở Lịch sử Golive'], ['#phong-claude', 'Xem trong bảng Từng luồng'], ['https:', 'Mở phần kiểm trên GitHub']];
  const mo = async (k, nut) => {
    if (mo_) return; an(); if (k === 'ai') return bam('may_chu'); if (k === 'p-') return mo('may', nut); mo_ = true;
    const { d } = lay(), phien = k[1] === '-' ? k.slice(2) : '';
    try {
      await App.lam(nut, async () => {
        const r = await api.get(PC + '/viec', { bien: phien ? 'phien' : k, phien }), cu = r.ds.length < r.tong, im = pcIm(d);
        const h = App.modal({ tieuDe: ten(k, d), huongDan: 'phong-claude', than: html`<div class="pch"><ul class="pch-so">${r.so.map(s => html`<li>${s.dich ? html`<a href="${s.dich}"><b class="${s.so == null ? 'trong' : ''}">${pchSo(s.so)}</b><span>${s.ten}</span></a>` : html`<div><b class="${s.so == null ? 'trong' : ''}">${pchSo(s.so)}</b><span>${s.ten}</span></div>`}</li>`)}</ul>
          ${im && k !== 'nguoi' && k !== 'sao' ? html`<p class="nhac vang">${icon('dong_ho')}<span>${im}. Phần việc của Claude là số cũ.</span></p>` : ''}
          <h3>Sự vụ liên quan${r.tong ? html` <small class="so">${cu ? `${r.ds.length} trên ${fmt.so(r.tong)}` : fmt.so(r.tong)}</small>` : ''}</h3>${r.ds.length ? html`<ol class="pch-ds">${r.ds.map(x => dong(x, r.luc))}</ol>` : html`<p class="mo">Chưa có việc nào.</p>`}
          <a class="nut pch-het" href="${r.het}" ${PCH_GH.test(r.het) ? html`target="_blank" rel="noopener noreferrer"` : ''}>${NUT.find(n => r.het.startsWith(n[0]))[1]}</a></div>` });
        /* Đích nằm ngay ở màn này thì đóng hộp rồi lọc bảng, không vẽ lại cả phòng */
        on(h, 'click', 'a[href^="#phong-claude"]', (a, e) => { if (e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); const p = new URLSearchParams(a.getAttribute('href').split('?')[1]).get('phien'); h.addEventListener('close', () => setTimeout(() => p ? bam('phien', p) : bam('tat_ca')), { once: true }); h.dong(); });
        h.addEventListener('close', () => { if (nut?.isConnected && location.hash === h._hash) nut.focus({ preventScroll: true }); });
      });
    } finally { mo_ = false; }
  };
  return { mo, an, ro: (k, e) => { const n = e || nhan(k); if (k !== dang || n !== neo) hien(k, n); }, lai: () => { if (dang) neo?.isConnected ? hien(dang, neo) : an(); }, dang: () => dang };
};
