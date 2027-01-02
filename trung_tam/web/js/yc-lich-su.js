'use strict';
/* Lịch sử duyệt lệnh: ai chuyển yêu cầu nào từ ngăn nào sang ngăn nào (yc_lich_su.py). Dùng YCD_NGAN, YCD_NGUON, ycTab của yc-duyet.js */
const YCLS = '/tt/api/so-yeu-cau/duyet/lich-su';
const YCLS_NGAN = m => YCD_NGAN[m] || ['xoa', 'xam'];
const ycLichSu = async (el, q) => {
  const [k, tu, den] = ky.doc(q, 'het'), trang = +q.trang || 1, d = await api.get(YCLS, { tu, den, ngan: q.ngan, tu_ngan: q.tu_ngan, nguoi: q.nguoi, nguon: q.nguon, tim: q.tim, trang, moi: soDong() });
  const di = them => App.diToi('so-yeu-cau', Object.fromEntries(Object.entries({ ...q, tab: 'ls-duyet', trang: '', ...them }).filter(([, v]) => v)));
  if (!d.ds.length && d.tong && trang > 1) return di({});
  const nhan = m => { const [i, mau] = YCLS_NGAN(m); return html`<span class="ycls-n m-${mau}">${icon(i)}${d.ten[m]}</span>`; };
  const tuNgan = r => r.tu ? nhan(r.tu) : html`<span class="mo">${r.cu ? 'Không rõ' : 'Thêm mới'}</span>`;
  const ai = r => r.boi_ten ? html`<b>${r.boi_ten}</b>` : html`<span class="mo">${r.den === 'xong' ? 'Tự chuyển theo sổ' : r.den === 'gui' && !r.boi && !r.cu ? 'Đội đọc trễ' : r.den === 'hang' && !r.boi && !r.cu ? (r.tu === 'gui' ? 'CRM tự đưa về' : 'CRM tự giao') : 'Không ghi tên'}</span>`;
  const noi = r => { const n = YCD_NGUON[r.nguon]; return n ? html`<span class="yc-noi ${n[0]}">${icon(n[1])}${n[2]}</span>` : html`<span class="mo">Không rõ</span>`; };
  const loc = tu || den || q.ngan || q.tu_ngan || q.nguoi || q.nguon || q.tim, het = Object.values(d.dem).reduce((t, n) => t + n, 0);
  ve(el, html`${plThe('so-yeu-cau', 'duyet')}<div class="dau"><h1>Sổ yêu cầu</h1>${ycTab('ls-duyet', d.cho)}</div>
    <div class="ycls-so">${Tam.nhom({ thuoc: 'data-sang', dang: q.ngan || '', nhan: 'Chuyển sang ngăn', ds: [{ khoa: '', ten: 'Tất cả lượt', icon: 'chep', mau: 'xanh', so: het }, ...['moi', 'hang', 'gui', 'xong', 'tam', 'loai', 'xoa'].map(m => ({ khoa: m, ten: d.ten[m], icon: YCLS_NGAN(m)[0], mau: YCLS_NGAN(m)[1], so: d.dem[m] }))] })}</div>
    ${thanhKy(k, tu, den, { het: true, them: html`<input type="search" name="tim" placeholder="Tìm chữ hoặc mã YC" aria-label="Tìm trong lịch sử duyệt" value="${q.tim || ''}">${chon('nguoi', d.nguoi.map(n => [n.id, n.ten]), q.nguoi, { rong: 'Mọi người', nhan: 'Người chuyển' })}${chon('tu_ngan', Object.entries(d.ten).filter(([m]) => !['xong', 'xoa'].includes(m)), q.tu_ngan, { rong: 'Từ mọi ngăn', nhan: 'Từ ngăn' })}${chon('nguon', Object.entries(YCD_NGUON).map(([m, n]) => [m, n[2]]), q.nguon, { rong: 'Mọi nơi yêu cầu', nhan: 'Nơi yêu cầu' })}` })}
    ${d.co_cu ? html`<p class="mo ycls-ghi">Ghi đủ từng lượt từ ${fmt.gio(d.tu_luc)}. Trước đó lấy lại từ nhật ký hệ thống nên có thể thiếu lượt, thiếu tên người hoặc ngăn trước.</p>` : ''}
    ${d.ds.length ? html`<div class="bang the yc-bang ycls-bang">${phanTrang({ tong: d.tong, trang, moi: d.moi })}<table><thead><tr><th>Yêu cầu</th><th>Lúc</th><th>Người chuyển</th><th>Từ ngăn, sang ngăn</th><th>Nơi yêu cầu</th></tr></thead><tbody>${d.ds.map(r => html`<tr>
      <td class="dau-the">${r.con ? html`<button type="button" class="sl-ten" data-xem="${r.ma}"><b class="yc-gon">${r.hoi}</b></button>` : html`<span class="mo">Yêu cầu đã xóa</span>`}<small class="mo so">${r.ma}</small></td><td data-nhan="Lúc" class="so">${fmt.gio(r.luc)}</td><td data-nhan="Người chuyển">${ai(r)}</td>
      <td data-nhan="Từ ngăn, sang ngăn" class="ycls-di"><div>${tuNgan(r)}<i aria-label="sang">${icon('phai')}</i>${nhan(r.den)}</div></td><td data-nhan="Nơi yêu cầu">${noi(r)}</td></tr>`)}</tbody></table></div>`
      : trong(loc ? 'Không có lượt nào khớp' : 'Chưa có lượt duyệt nào', loc ? 'Đổi hoặc bỏ bớt bộ lọc.' : 'Duyệt, lưu tạm, loại trừ hay lấy lệnh ở thẻ Duyệt việc là lượt đó hiện ở đây.')}`);
  ycGanTab(el); ganKy(el, r => di(ky.q(r.ky, r.tu, r.den)));
  on(el, 'click', '[data-sang]', b => di({ ngan: b.dataset.sang }));
  for (const n of ['tim', 'nguoi', 'tu_ngan', 'nguon']) on(el, 'change', `[name=${n}]`, s => di({ [n]: s.value.trim() }));
  on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => di({}));
  on(el, 'click', '[data-xem]', b => App.diToi('so-yeu-cau', { tab: 'duyet', ma: b.dataset.xem }));
};
