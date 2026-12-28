'use strict';
/* Phần dùng chung của các màn marketing ở dự án Dịch vụ: kênh, mức đánh giá, thanh tiến độ, lịch sử, khung danh sách */
const Mk = (() => {
  const KENH = { web: ['Website, SEO', 'Web', '#2f62b5'], fb: ['Facebook', 'Fb', '#1877c9'], in: ['LinkedIn', 'in', '#0f6a8f'], yt: ['YouTube', 'Yt', '#c23a2f'], tt: ['TikTok', 'Tt', '#2b2f3a'], zalo: ['Zalo', 'Za', '#1f86d6'], mail: ['Email', '@', '#a8651a'], sk: ['Sự kiện', 'Sk', '#7552b8'], khac: ['Khác', '•••', '#64748b'] };
  const TT_BAI = ['Ý tưởng', 'Đang viết', 'Thiết kế', 'Chờ duyệt', 'Đã lên lịch', 'Đã đăng'], MAU_BAI = ['xam', 'xanh', 'tim', 'cam', 'troi', 'la'], MUC = { la: 'Đúng tiến độ', cam: 'Hơi chậm', do: 'Chậm', xam: 'Chưa đánh giá' };
  const o1 = k => { const [ten, tat, mau] = KENH[k] || KENH.khac; return html`<i class="mk-k" style="--k:${mau}" title="${ten}">${tat}</i>`; };
  const kenh = k => html`<span class="mk-kenh">${o1(k)}<span>${(KENH[k] || KENH.khac)[0]}</span></span>`;
  const ttBai = b => html`<span class="mk-tt ${MAU_BAI[b.tt]}">${TT_BAI[b.tt]}</span>`;
  const muc = (m, chu) => html`<span class="mk-muc ${m}"><i></i>${chu || MUC[m]}</span>`;
  const so = (n, dv = '') => n == null ? html`<span class="mo">Chưa nhập</span>` : html`${dv === 'đồng' ? fmt.tien(n) : n.toLocaleString('vi-VN', { maximumFractionDigits: 2 })}${dv && dv !== 'đồng' ? ' ' + dv : ''}`;
  /* pt: đã đạt; can: đáng ra phải đạt tới hôm nay (vạch đứng) */
  const thanh = (pt, m = 'xanh', can = null) => html`<span class="mk-thanh ${m}" aria-hidden="true"><i style="width:${Math.max(0, Math.min(100, pt || 0))}%"></i>${can > 0 && can < 100 ? html`<b style="left:${can}%" title="Tới hôm nay phải đạt ${can}%"></b>` : ''}</span>`;
  const ngay = s => s ? fmt.ngay(s).slice(0, 5) : '', khoang = (a, b) => a || b ? `${a ? ngay(a) : '…'} đến ${b ? fmt.ngay(b) : '…'}` : 'Chưa đặt ngày';
  const nguoi = (id, rong = 'Chưa giao') => id ? html`<span class="co-dd">${ddNV(id)}<span>${App.tenNV(id)}</span></span>` : html`<span class="dv-chua">${rong}</span>`;
  const oKenh = (co = [], name = 'kenh') => html`<fieldset class="mk-chon ca"><legend>Kênh</legend>${Object.entries(KENH).map(([k, [ten]]) => html`<label><input type="checkbox" name="${name}" data-ds value="${k}" ${co.includes(k) ? 'checked' : ''}><span>${o1(k)}${ten}</span></label>`)}</fieldset>`;
  const dsNguoi = giu => App.meta.users.filter(u => u.active || u.id === giu).map(u => [u.id, u.name]);

  /* Lịch sử và ô ghi chú ở cuối ngăn chi tiết; ganGhi gắn một lần cho cả ngăn */
  const lichSu = ds => html`<h3>Trao đổi, lịch sử</h3><div class="dv-ghi" data-ghi-chu><input maxlength="2000" autocomplete="off" placeholder="Viết ghi chú cho đội dự án" aria-label="Ghi chú"><button type="button" class="nut">Ghi</button></div>
    <ul class="dv-ls">${ds.map(b => html`<li>${b.user_id ? ddNV(b.user_id) : html`<i class="o-icon xam">${icon('nguoi')}</i>`}<div><p><b>${b.user_id ? App.tenNV(b.user_id) : 'Hệ thống'}</b> ${b.viec}<small class="mo">${fmt.gio(b.luc)}</small></p>${b.nd ? html`<p class="xuong">${b.nd}</p>` : ''}</div></li>`)}</ul>`;
  const ganGhi = (d, loai, id, lai) => {
    const ghi = () => { const i = $('[data-ghi-chu] input', d), nd = i.value.trim(); if (nd) App.lam($('[data-ghi-chu] button', d), async () => { await api.post(`/api/dv/${loai}/loi`, { id, nd }); await lai(); }, 'Đã ghi'); };
    on(d, 'click', '[data-ghi-chu] button', ghi);
    on(d, 'keydown', '[data-ghi-chu] input', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); ghi(); } });
  };
  /* Ngăn chi tiết: tải, vẽ, vẽ lại sau mỗi lần ghi */
  const ngan = async (duong, id, veCT, gan) => {
    let r; try { r = await api.get(duong, { id }); } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: r.ten, keo: true, than: html`<div class="dv-ct"></div>` }), noi = $('.dv-ct', d), xem = () => { $('h2', d).textContent = r.ten; ve(noi, veCT(r)); };
    const lai = async () => { r = await api.get(duong, { id }); xem(); App.lamMoi(); };
    xem(); gan(d, () => r, lai);
    return d;
  };
  const boMuc = async (ten, duong, id, giaiThich, sau) => { if (await App.hoi(`Bỏ "${ten}"?`, { nut: 'Bỏ', nguy: true, giaiThich })) await App.lam(null, async () => { await api.post(duong, { id }); await sau(); }, 'Đã bỏ'); };
  /* Tải lại danh sách mà hỏng (mất mạng) thì nói ngay trong vùng đó, có nút Thử lại; lượt cũ hỏng không đè lượt mới */
  const taiBao = (el, noi, tai) => {
    let luot = 0;
    const goi = () => { const l = ++luot; return tai().catch(e => { window.baoLoi?.(e); if (l === luot) ve(noi, html`<div class="khoi">${trong('Chưa tải được danh sách', e.message, html`<button type="button" class="nut" data-thu-lai>Thử lại</button>`)}</div>`); }); };
    on(el, 'click', '[data-thu-lai]', b => App.lam(b, goi));
    return goi;
  };
  /* Bộ lọc và phân trang của một màn danh sách */
  const ganLoc = (el, L, tai) => {
    const dat = o2 => { Object.assign(L, { trang: 1 }, o2); return tai(); };
    on(el, 'input', '.loc [name=q]', tre(i => dat({ q: $('.loc [name=q]', el).value.trim() })));
    on(el, 'change', '.loc select', s => dat({ [s.name]: s.value }));
    on(el, 'click', '[data-loc]', b => dat({ tt: b.dataset.loc }));
    on(el, 'click', '.phan-trang [data-trang]', b => { L.trang = +b.dataset.trang; tai(); });
    on(el, 'change', '.phan-trang [name=moi]', s => { L.moi_trang = +s.value; dat({}); });
    return dat;
  };
  return { KENH, TT_BAI, MAU_BAI, MUC, o1, kenh, ttBai, muc, so, thanh, ngay, khoang, nguoi, oKenh, dsNguoi, lichSu, ganGhi, ngan, boMuc, taiBao, ganLoc };
})();
