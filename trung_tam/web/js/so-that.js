/* Khối "Còn cách ngưỡng bao xa" ở màn Sức khỏe hệ thống: số thật mỗi ngày của từng dự án, 14 ngày gần nhất (so_that.py) */
App.soThat = async el => {
  let d; try { d = await api.get('/tt/api/suc-khoe/so-that'); } catch (e) { return ve(el, html`<section class="khoi"><h2>Còn cách ngưỡng bao xa</h2><p class="mo">Chưa lấy được số. ${e.message}</p></section>`); }
  if (!el.isConnected) return;
  const so = (nhan, v, don = '') => html`<td class="so" data-nhan="${nhan}">${v == null ? html`<span class="mo">Chưa đo</span>` : fmt.so(v) + don.replace(' ', '\u00a0')}</td>`, thap = n => String(n).replace('.', ',');
  const coDon = d.ds.filter(r => r.don), lon = coDon[0], nhan = d.ngay.map(n => fmt.ngayNgan(n)), pt = lon ? lon.don / d.chiu * 100 : 0;
  const ket = !d.ds.length ? '' : !lon ? 'Chưa có ngày nào có đơn trong 14 ngày qua.' : `${lon.ten} có ngày nhiều nhất ${fmt.so(lon.don)} đơn, bằng ${pt < .1 ? 'dưới 0,1' : thap(pt.toFixed(1))}% mức một dự án chịu được khi đo thử (${fmt.so(d.chiu)} đơn một ngày).${lon.gap ? ` Giờ đông nhất gấp ${thap(lon.gap)} lần trung bình.` : ''}`;
  ve(el, html`<section class="khoi sk-that"><div class="khoi-dau"><h2>Còn cách ngưỡng bao xa</h2><small class="mo">Đo mỗi đêm</small></div><p>${ket}</p>
    ${coDon.length ? html`<h3>Đơn mỗi ngày</h3><div data-cg></div><div data-hinh></div>` : ''}
    ${d.ds.length ? html`<h3>Số cao nhất trong 14 ngày</h3><div class="bang the"><table><thead><tr><th>Nơi</th>${['Đơn một ngày', 'Đơn một giờ', 'Đơn một phút', 'Lượt lưu một giờ', 'Bộ nhớ dùng', 'Dữ liệu', 'Tăng mỗi ngày'].map(t => html`<th class="so">${t}</th>`)}</tr></thead><tbody>${d.ds.map(r => html`<tr><td class="dau-the"><b>${r.ten}</b></td>${r.ma === 'trung-tam' ? ['Đơn một ngày', 'Đơn một giờ', 'Đơn một phút'].map(t => html`<td class="so sk-khong" data-nhan="${t}">–</td>`) : html`${so('Đơn một ngày', r.don)}${so('Đơn một giờ', r.don_gio)}${so('Đơn một phút', r.don_phut)}`}${so('Lượt lưu một giờ', r.ghi_gio)}${so('Bộ nhớ dùng', r.ram, ' MB')}${so('Dữ liệu', r.mb, ' MB')}${so('Tăng mỗi ngày', r.tang, ' MB')}</tr>`)}</tbody></table></div>` : trong('Chưa có số nào', d.dang ? 'CRM đang đo lần đầu, chờ một phút rồi bấm Tải số mới.' : 'Đêm nay CRM đo lần đầu.')}</section>`);
  if (!coDon.length) return;
  const loat = (coDon.length > 5 ? [...coDon.slice(0, 4), { ten: 'Các dự án khác', theo: d.ngay.map((_, i) => coDon.slice(4).reduce((a, r) => a + (r.theo[i] || 0), 0)) }] : coDon).map((r, i) => ({ ten: r.ten, so: r.theo.map(v => v || 0), mau: BD.MAU[i] }));
  ve($('[data-cg]', el), BD.chuGiai(loat)); BD.cot($('[data-hinh]', el), { nhan, loat, dang: 'so', chong: true, cao: 180, moTa: 'Đơn mỗi ngày' });
};
