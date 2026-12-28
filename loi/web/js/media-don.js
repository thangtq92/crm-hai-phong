'use strict';
/* Phòng Media, tab Đơn từ video: mỗi video ra bao nhiêu đơn, doanh thu, khách mua lại; gắn mã quảng cáo vào video. Nối theo mã trên đơn POS Cake, không đoán theo tên */
Md.coDon = () => !App.dv() && !!App.meta.du_an.ket_noi?.pancake;
Md.xemDon = () => Md.coDon() && App.co('xem_het') && (App.co('bc_hieu_qua') || App.co('mkt_tien'));
(() => {
  const LOAI = { qc: 'Mã quảng cáo', bai: 'Mã bài viết' };
  const oMa = (loai = 'qc', ma = '') => html`${o('Mã hoặc link', html`<input name="ma" maxlength="1000" autocomplete="off" value="${ma}">`, { bat: true, goi: 'Chép dãy số ở cột Mã quảng cáo trong Trình quản lý quảng cáo, hoặc dán link bài viết Facebook' })}${o('Dãy số này là', chon('loai', Object.entries(LOAI), loai))}`;

  /* Mã của một video: xem, gắn thêm, gỡ */
  Md.maVideo = async (bai, xong) => {
    let r = await api.get('/api/media/don/ma', { id: bai.id }), doi = false;
    const than = () => html`<p class="mo">Đơn nào mang một trong các mã này thì tính cho video.</p>${r.ds.length ? html`<ul class="md-ma">${r.ds.map((m, i) => html`<li><span><b class="so">${m.ma}</b><small class="mo">${LOAI[m.loai]}${m.tay ? '' : ', lấy từ link bài đã đăng'}</small></span>${m.tay && r.sua ? html`<button type="button" class="nut" data-go="${i}">Gỡ</button>` : ''}</li>`)}</ul>` : html`<p>Chưa có mã nào.</p>`}
      ${r.sua ? html`<div class="luoi mot">${oMa()}</div>` : ''}`;
    const d = App.modal({ tieuDe: `Mã quảng cáo: ${bai.ten}`, rong: 'nho', nut: 'Gắn mã', than: than(), luu: r.sua ? async f => { await api.post('/api/media/don/ma', { id: bai.id, ...f }); doi = true; App.toast('Đã gắn mã'); } : undefined });
    on(d, 'click', '[data-go]', async b => {
      const m = r.ds[+b.dataset.go];
      if (await App.hoi('Gỡ mã này khỏi video?', { nut: 'Gỡ mã', nguy: true, giaiThich: 'Đơn mang mã này sẽ về phần chưa rõ video.' })) App.lam(b, async () => { await api.post('/api/media/don/ma/bo', { loai: m.loai, ma: m.ma }); doi = true; r = await api.get('/api/media/don/ma', { id: bai.id }); ve($('.than', d), than()); }, 'Đã gỡ mã');
    });
    d.addEventListener('close', () => { if (doi) xong?.(); });
  };

  /* Mã có trên đơn mà chưa thuộc video nào */
  const maChua = async (tu, den, xong) => {
    const ganDuoc = Md.sua() || Md.duyet(), [r, v] = await Promise.all([api.get('/api/media/don/chua', { tu, den, moi: 100 }), ganDuoc ? api.get('/api/media/don/video') : { ds: [] }]); let doi = false;
    const d = App.modal({ tieuDe: 'Mã chưa gắn video', keo: true, than: html`<p class="mo">Mã có trên đơn trong kỳ, nhiều đơn nhất trước.${r.tong > r.ds.length ? ` Đang hiện ${r.ds.length} trên ${fmt.so(r.tong)} mã.` : ''}${ganDuoc && !v.ds.length ? ' Chưa có video nào đã duyệt để gắn.' : ''}</p><div class="bang the md-ma-ds" data-chua></div>` });
    if (r.ds.length) App.chiaTrang($('[data-chua]', d), r.ds, ds => html`<table><thead><tr><th>Mã</th><th class="phai-chu">Đơn</th><th class="phai-chu">Doanh thu</th>${v.ds.length ? html`<th></th>` : ''}</tr></thead><tbody>${ds.map(m => html`<tr><td class="dau-the"><b>${m.ten || m.ma}</b><small class="mo md-ma-phu">${[LOAI[m.loai] + (m.ten ? ' ' + m.ma : ''), m.camp, m.page].filter(Boolean).join(' · ')}</small></td>
      <td class="phai-chu so" data-nhan="Đơn">${fmt.so(m.don)}</td><td class="phai-chu so" data-nhan="Doanh thu">${fmt.tien(m.tien)}</td>${v.ds.length ? html`<td class="phai-chu"><button type="button" class="nut" data-gan="${m.loai}|${m.ma}">Gắn video</button></td>` : ''}</tr>`)}</tbody></table>`);
    else ve($('[data-chua]', d), trong('Không còn mã nào chưa gắn', 'Đơn còn lại ở phần chưa rõ video là đơn không mang mã quảng cáo.'));
    on(d, 'click', '[data-gan]', b => { const [loai, ma] = b.dataset.gan.split('|'); App.modal({ tieuDe: 'Gắn mã vào video', rong: 'nho', nut: 'Gắn mã', than: html`<div class="luoi mot"><p>${LOAI[loai]} <b class="so">${ma}</b></p>${o('Video', chon('id', v.ds.map(x => [x.id, x.ten]), '', { rong: 'Chọn video' }), { bat: true, goi: 'Chọn đúng video đang chạy trong quảng cáo này' })}</div>`,
      luu: async f => { if (!f.id) throw new Error('Chọn video'); await api.post('/api/media/don/ma', { id: f.id, loai, ma }); doi = true; b.disabled = true; b.textContent = 'Đã gắn'; App.toast('Đã gắn mã'); } }); });
    d.addEventListener('close', () => { if (doi) xong(); });
  };

  const muaLai = r => r.du ? html`${fmt.so(r.lai_mua)}/${fmt.so(r.du)} khách` : r.khach ? html`<span class="mo">Chưa đủ ngày</span>` : html`<span class="mo">Chưa có</span>`;
  const choLai = r => r.du && r.khach > r.du ? html`<small class="mo md-ma-phu">${fmt.so(r.khach - r.du)} khách chưa đủ ngày</small>` : '';
  const lai = (d, r) => !d.co_lai ? html`<span class="mo">Chưa có lãi</span>` : r.lai == null ? html`<span class="mo">Thiếu số ở ${fmt.so(r.lai_thieu)} đơn</span>` : fmt.tien(r.lai);
  const dang = (d, D) => { const co = d.theo_dang.filter(r => r.don || r.tien), max = Math.max(1, ...co.map(r => r.tb)); return co.length ? Tam.luoi([Tam.the({ icon: 'cot', ten: 'Loại video nào ra tiền', phu: co.some(r => r.du) ? 'trung bình mỗi video' : 'chưa đủ để kết luận' }, html`<div class="md-thang">${co.slice(0, 5).map(r => html`<div class="${r.du ? '' : 'it'}"><span><b>${D.dang[r.dang]?.ten || 'Chưa chọn dạng'}</b><em class="so">${fmt.tien(r.tb)}</em></span><i style="--r:${(r.tb / max * 100).toFixed(1)}%"></i><small class="mo">${r.so} video, ${fmt.so(r.don)} đơn${r.du ? '' : `, cần ${d.du} video và ${d.du_don} đơn mới kết luận`}</small></div>`)}</div>`)]) : ''; };

  Md.donVideo = async (host, q) => {
    const [k, tu, den] = ky.doc(q), D = Md.D, d = await api.get('/api/media/don', { tu, den, ngay: q.ngay, trang: q.trang, moi: soDong() }), coLai = 'co_lai' in d, c = d.chua, di = them => App.diToi('phong-media', Md.sach({ ...q, tab: 'don', trang: '', ...them }));
    const dong = (ten, r) => html`<tr class="dong-tong"><td class="dau-the">${ten}</td><td class="phai-chu so" data-nhan="Đơn">${fmt.so(r.don)}</td><td class="phai-chu so" data-nhan="Doanh thu">${fmt.tien(r.tien)}</td><td class="phai-chu so" data-nhan="Đơn hoàn">${fmt.so(r.hoan)}</td><td class="bo-dd"></td>${coLai ? html`<td class="bo-dd"></td>` : ''}<td class="bo-dd"></td></tr>`;
    ve(host, html`${thanhKy(k, tu, den, { them: html`<span class="md-ky">${chon('ngay', d.cac_ngay.map(n => [n, `Mua lại trong ${n} ngày`]), d.ngay, { nhan: 'Tính mua lại trong bao nhiêu ngày' })}</span>` })}
      <div class="dai-so">${oSo({ ten: 'Doanh thu từ video', so: fmt.tien(d.ro.tien), phu: `trên ${fmt.tien(d.ca_ky.tien)} cả kỳ`, chinh: true })}${oSo({ ten: 'Đơn từ video', so: fmt.so(d.ro.don), phu: `${fmt.so(d.ro.hoan)} đơn hoàn, không tính vào đây` })}
        ${oSo({ ten: `Khách mua lại trong ${d.ngay} ngày`, so: d.ro.du ? `${fmt.so(d.ro.lai_mua)}/${fmt.so(d.ro.du)}` : 'Chưa đủ ngày', phu: d.ro.khach && !d.ro.du ? 'Chọn kỳ cũ hơn để có số' : d.ro.khach > d.ro.du ? `${fmt.so(d.ro.khach - d.ro.du)} khách chưa đủ ngày` : '' })}${oSo({ ten: 'Đơn chưa rõ video', so: fmt.so(c.don), phu: fmt.tien(c.tien), icon: 'tim', mau: 'xam' })}</div>
      ${c.don || c.tien ? html`<div class="nhac md-chua"><span>Chưa rõ video: ${fmt.so(c.co_ma)} đơn có mã nhưng chưa gắn video, ${fmt.so(c.khong_ma)} đơn không mang mã${c.ngoai_pos ? `, ${fmt.so(c.ngoai_pos)} đơn không qua POS Cake` : ''}.</span>${c.co_ma ? html`<button type="button" class="nut" data-chua-gan>Xem mã chưa gắn</button>` : ''}</div>` : ''}
      ${d.ma_trung.length ? html`<p class="nhac vang">Cùng một link bài đang nằm ở nhiều video nên chưa tính cho video nào: ${d.ma_trung.join(', ')}. Gắn tay mã này vào đúng một video.</p>` : ''}
      ${d.tong ? html`${dang(d, D)}<div class="bang the">${phanTrang(d)}<table><thead><tr><th>Video</th><th class="phai-chu">Đơn</th><th class="phai-chu">Doanh thu</th><th class="phai-chu">Đơn hoàn</th><th class="phai-chu">Mua lại</th>${coLai ? html`<th class="phai-chu">Lãi</th>` : ''}<th></th></tr></thead><tbody>${d.ds.map((r, i) => html`<tr><td class="dau-the"><button type="button" class="nut-chu md-ten-kq" data-xem="${r.id}">${r.ten}</button><small class="mo">${D.dang[r.dang]?.ten || ''}</small></td>
        <td class="phai-chu so" data-nhan="Đơn">${fmt.so(r.don)}</td><td class="phai-chu so" data-nhan="Doanh thu">${fmt.tien(r.tien)}</td><td class="phai-chu so" data-nhan="Đơn hoàn">${fmt.so(r.hoan)}</td><td class="phai-chu so" data-nhan="Mua lại">${muaLai(r)}${choLai(r)}</td>${coLai ? html`<td class="phai-chu so" data-nhan="Lãi">${lai(d, r)}</td>` : ''}
        <td class="phai-chu"><button type="button" class="nut" data-ma-video="${i}">${r.ma.length} mã</button></td></tr>`)}${dong('Chưa rõ video', c)}${dong('Cả kỳ', d.ca_ky)}</tbody></table></div>` : html`<div class="khoi">${trong('Chưa video nào có mã quảng cáo', 'Mở một video đã duyệt, bấm Mã quảng cáo của video rồi dán mã. Đơn mang mã đó tự về đúng video.')}</div>`}
      ${d.chua_gan ? html`<p class="mo md-ghi-mau">${fmt.so(d.chua_gan)} video đã duyệt chưa có mã nào.</p>` : ''}
      <details class="bang-so"><summary>Cách tính</summary><ul class="md-cach"><li>Mỗi đơn chỉ tính cho một video. Xem mã quảng cáo trên đơn trước; mã đó chưa gắn video nào thì xem mã bài viết.${d.hai ? ` Kỳ này có ${fmt.so(d.hai)} đơn mang hai mã của hai video, đã tính theo mã quảng cáo.` : ''}</li><li>Đơn không nối được nằm ở Chưa rõ video, không chia đều.</li><li>Đơn, doanh thu tính như báo cáo Doanh số: theo ngày lên đơn, trừ đơn hủy và đơn hoàn.</li>
        <li>Mua lại: khách đặt thêm đơn khác ngày trong ${d.ngay} ngày kể từ đơn đầu từ video trong kỳ. Khách chưa qua hết ${d.ngay} ngày thì chưa đưa vào tỷ lệ.</li></ul></details>`);
    ganKy(host, r => di(ky.q(r.ky, r.tu, r.den)));
    on(host, 'change', '[name=ngay]', s => di({ ngay: s.value }));
    on(host, 'click', '[data-chua-gan]', b => App.lam(b, () => maChua(tu, den, () => App.lamMoi())));
    on(host, 'click', '[data-ma-video]', b => App.lam(b, () => Md.maVideo(d.ds[+b.dataset.maVideo], () => App.lamMoi())));
    return {};
  };
})();
