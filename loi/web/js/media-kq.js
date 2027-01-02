'use strict';
/* Phòng Media, phần video đã làm: phiên bản và góp ý theo giây (trong ngăn kéo), duyệt kèm nguồn hình nhạc giọng, đưa vào lịch đăng, nhập số, tab Kết quả */
(() => {
  const TT = [['Chờ xem', 'vang'], ['Đã duyệt', 'la'], ['Yêu cầu sửa', 'do']];
  const moc = g => g == null ? 'Cả video' : `${Math.floor(g / 60)}:${String(Math.floor(g % 60)).padStart(2, '0')}${g % 1 ? ',' + Math.round(g % 1 * 10) : ''}`;
  const pt = n => n == null ? '' : `${String(n).replace('.', ',')}%`, so = n => n == null ? '' : fmt.so(n);
  const docAnh = b => new Promise((r, e) => { const f = new FileReader(); f.onload = () => r(f.result); f.onerror = () => e(new Error('Không đọc được ảnh này')); f.readAsDataURL(b); });
  const oBia = html`<label class="o ca"><span>Ảnh bìa</span><input type="file" accept="image/jpeg,image/png,image/webp" data-bia><small>Không bắt buộc. Chụp một khung hình đẹp để nhìn bảng là nhận ra video</small></label>`;
  const SO = [['xem', 'Lượt xem', so], ['giu3', 'Còn xem sau 3 giây', pt], ['xem_het', 'Xem hết', pt], ['bam', 'Lượt bấm', so], ['tin', 'Tin nhắn', so], ['don', 'Đơn', so], ['chi', 'Tiền chi', n => n == null ? '' : fmt.tien(n)]];

  /* ---------- Hộp nhập ---------- */
  const nhanVideo = (id, xong) => App.modal({ tieuDe: 'Nhận video về', rong: 'nho', nut: 'Gửi người duyệt', than: html`<div class="luoi mot">${o('Link video', html`<input type="url" name="link" inputmode="url" autocomplete="off" placeholder="https://">`, { bat: true, goi: 'Link Drive, YouTube hoặc TikTok. Mở quyền xem cho người duyệt trước khi dán' })}${oBia}${o('Ghi chú cho người duyệt', html`<textarea name="ghi_chu" rows="2" maxlength="1000"></textarea>`)}</div>`,
    luu: async (f, d) => { const t = $('[data-bia]', d).files[0]; await api.post('/api/media/kq', { id, link: f.link, ghi_chu: f.ghi_chu, bia: t ? await docAnh(await thuNho(t, 640)) : '' }); await xong(); App.toast('Đã nhận video, đang chờ duyệt'); } });

  const nhapSo = (k, xong) => App.modal({ tieuDe: 'Nhập số sau khi đăng', nut: 'Lưu số', than: html`<p class="mo">Lấy số ở trang thống kê của kênh. Ô nào chưa có thì để trống, đừng ghi 0.</p><div class="luoi">
      ${SO.map(([f, t]) => o(['giu3', 'xem_het'].includes(f) ? t + ' (%)' : f === 'chi' ? t + ' (đồng)' : t, html`<input name="${f}" inputmode="${['giu3', 'xem_het'].includes(f) ? 'decimal' : 'numeric'}" autocomplete="off" value="${k[f] == null ? '' : String(k[f]).replace('.', ',')}">`, { bat: f === 'xem' }))}
      ${o('Link bài đã đăng', html`<input type="url" name="link_dang" inputmode="url" autocomplete="off" value="${k.link_dang || ''}">`, { ca: true })}</div>`, luu: async f => { await api.post('/api/media/kq/so', { id: k.id, ...f }); await xong(); App.toast('Đã lưu số'); } });

  const duyet = (k, D, xong) => App.modal({ tieuDe: `Duyệt phiên bản ${k.phien}`, nut: 'Duyệt video', than: html`<p class="mo">Trả lời đủ để video đăng lên không bị gỡ hay khiếu nại bản quyền.</p><div class="luoi mot md-nguon">${Object.entries(D.nguon).map(([n, [t, ds]]) => o(t, chon('n_' + n, Object.entries(ds), '', { rong: 'Chọn' }), { bat: true }))}
      <label class="o-tick"><input type="checkbox" name="that"><span>Lời khách và số liệu trong video là thật, có nguồn</span></label></div>`,
    luu: async f => { const kq = await api.post('/api/media/kq/duyet', { id: k.id, nguon: { ...Object.fromEntries(Object.keys(D.nguon).map(n => [n, f['n_' + n]])), that: f.that } }); await xong(); App.toast(kq.nhac ? `Đã duyệt video. ${kq.nhac}` : 'Đã duyệt video', 'ok', kq.nhac ? { lau: 8000 } : {}); } });

  const traVe = (k, xong, do_ = '') => App.modal({ tieuDe: 'Yêu cầu sửa', rong: 'nho', nut: 'Gửi yêu cầu sửa', than: html`${k.gop.length ? html`<p class="mo">Gửi kèm ${k.gop.length} góp ý đã ghi. Phần mềm soạn sẵn lệnh sửa.</p>` : ''}${o('Điều cần sửa', html`<textarea name="nd" rows="3" maxlength="500">${do_}</textarea>`, { bat: !k.gop.length })}`,
    luu: async f => { const r = await api.post('/api/media/kq/sua', { id: k.id, nd: f.nd }); await xong(); App.toast(r.tt === 'cho_duyet_chi' ? 'Đã trả lại. Lệnh sửa tốn tiền nên đang chờ duyệt chi' : 'Đã trả lại, lệnh sửa nằm trong Hàng đợi'); } });

  const duaLich = async (k, b, xong) => {
    const r = await api.get('/api/media/kq/kenh');
    if (!r.duoc) return App.toast('Bạn chưa được mở màn lịch nội dung. Nhờ quản lý mở quyền', 'loi');
    const hop = r.ds.filter(c => c.nen === Md.D.kenh[b.kenh]?.nen);
    App.modal({ tieuDe: 'Đưa vào lịch đăng', nut: 'Đưa vào lịch', than: html`<div class="luoi">${App.dv() ? '' : html`<fieldset class="md-lieu ca"><legend>Đăng ở kênh nào</legend>${r.ds.length ? r.ds.map(c => html`<label><input type="checkbox" name="kenh" data-ds value="${c.id}" ${hop.length === 1 && hop[0] === c ? 'checked' : ''}><span>${c.ten}</span></label>`) : html`<p class="mo">Chưa có kênh nào đang chạy. Thêm kênh ở màn Nội dung và kênh trước.</p>`}</fieldset>`}
      ${o('Ngày đăng', oNgay('ngay', b.han && b.han >= homNay() ? b.han : homNay(), { min: homNay() }))}${o('Giờ đăng', html`<input type="time" name="gio" value="19:00">`)}${o('Chữ đăng kèm', html`<textarea name="caption" rows="4" maxlength="5000" placeholder="Viết cùng một nỗi đau với video"></textarea>`, { ca: true, goi: 'Bài vào lịch ở trạng thái nháp, vẫn phải duyệt bên lịch nội dung rồi mới đăng' })}</div>`,
      luu: async f => { await api.post('/api/media/kq/lich', { id: k.id, ...f }); await xong(); App.toast('Đã đưa vào lịch đăng'); } });
  };
  Md.nhapSo = nhapSo;

  /* ---------- Phần Video trong ngăn kéo ---------- */
  Md.kqNut = (x, D) => {
    const b = x.bai, k = x.kq[0], chay = x.lenh.find(l => ['cho_duyet_chi', 'cho_tram', 'dang_lam'].includes(l.tt));
    if (b.buoc === 3 && x.sua && chay?.tt === 'dang_lam' && chay.cach === 'chep') return html`<button type="button" class="nut chinh" data-nhan-video>Nhận video về</button>`;
    if (b.buoc === 4) return x.duyet && k?.tt === 0 ? html`<button type="button" class="nut" data-kq-sua>Yêu cầu sửa</button>${x.duyet_kq ? html`<button type="button" class="nut chinh" data-kq-duyet>Duyệt video</button>` : html`<span class="mo">Bạn làm video này nên người duyệt khác sẽ duyệt</span>`}` : html`<span class="mo">Đang chờ người duyệt</span>`;
    if (b.buoc >= 5 && x.sua && k) return html`${b.buoc === 5 && !k.lich_id ? html`<button type="button" class="nut" data-kq-so>Nhập số</button><button type="button" class="nut chinh" data-kq-lich>Đưa vào lịch đăng</button>` : html`<button type="button" class="nut ${b.buoc === 5 ? 'chinh' : ''}" data-kq-so>${b.buoc === 5 ? 'Nhập số sau khi đăng' : 'Sửa số'}</button>`}`;
    return '';
  };
  Md.kqPhan = (x, D) => !x.kq.length ? html`${trong('Chưa có video nào', x.bai.buoc < 3 ? 'Duyệt kịch bản rồi mới tới bước làm video.' : 'Dựng xong thì dán link video vào đây để người duyệt xem.', x.bai.buoc === 3 && x.sua ? html`<div class="md-nuts"><button type="button" class="nut" data-nhan-video>${icon('them')}Dán link video</button></div>` : '')}` : html`${x.kq.map((k, i) => html`<section class="khoi md-kq" data-kq="${k.id}">
      <header><b>Phiên bản ${k.phien}</b><em class="md-tag ${TT[k.tt][1]}">${TT[k.tt][0]}</em>${k.lich_id ? html`<em class="md-tag xanh">${k.lich_tu ? 'Đã tạo bài nháp' : 'Đã vào lịch đăng'}</em>` : ''}<span class="mo">${k.boi ? App.tenNV(k.boi) : 'Trạm dựng'}, ${fmt.gio(k.created)}</span></header>
      <div class="md-kq-than">${Md.bia(k)}<div><p>${k.link ? Md.link(k.link, 'Mở video', 'nut') : html`<span class="mo">Mới có ảnh bìa, chưa có link video</span>`}</p>${k.ghi_chu ? html`<p>${k.ghi_chu}</p>` : ''}
        ${k.tt === 1 && k.so_luc ? html`<dl class="md-so">${SO.filter(([f]) => k[f] != null).map(([f, t, v]) => html`<div><dd class="so">${v(k[f])}</dd><dt>${t}</dt></div>`)}</dl>` : ''}
        ${k.tt === 1 && x.duyet && (!k.lich_id || k.lich_tu) && !k.so_luc && x.bai.buoc === 5 ? html`<button type="button" class="nut-chu" data-kq-mo>Rút lời duyệt</button>` : ''}${k.tt === 1 && Md.coDon() ? html`<button type="button" class="nut-chu" data-ma-qc>Mã quảng cáo của video</button>` : ''}</div></div>
      ${k.gop.length || (i === 0 && k.tt === 0) ? html`<div class="md-gop"><h3>Góp ý theo giây</h3>${k.gop.length ? html`<ul>${k.gop.map(g => html`<li><b class="so">${moc(g.giay)}</b><span>${g.nd}</span><small class="mo">${g.boi ? App.tenNV(g.boi) : ''}</small>${k.tt === 0 && (g.boi === App.me.id || x.duyet) ? html`<button type="button" class="nut-icon" data-bo-gop="${g.id}" aria-label="Xóa góp ý">${icon('dong')}</button>` : ''}</li>`)}</ul>` : ''}
        ${i === 0 && k.tt === 0 ? html`<div class="md-gop-moi"><input name="g_giay" inputmode="decimal" autocomplete="off" placeholder="0:12" aria-label="Ở giây thứ mấy"><input name="g_nd" maxlength="500" autocomplete="off" placeholder="Cần sửa gì ở đoạn này" aria-label="Điều cần sửa"><button type="button" class="nut" data-gop>Thêm</button></div>` : ''}</div>` : ''}</section>`)}`;
  Md.kqGan = (d, lay, tai) => {
    const k = () => lay().kq[0], nap = f => async (...a) => { const D = await Md.nap(); return f(D, ...a); };
    on(d, 'click', '[data-nhan-video]', () => nhanVideo(lay().bai.id, tai)); on(d, 'click', '[data-ma-qc]', b => App.lam(b, () => Md.maVideo(lay().bai)));
    on(d, 'click', '[data-kq-duyet]', nap(D => duyet(k(), D, tai))); on(d, 'click', '[data-kq-sua]', () => traVe(k(), tai, $('[name=g_nd]', d)?.value || ''));
    on(d, 'click', '[data-kq-lich]', b => App.lam(b, () => duaLich(k(), lay().bai, tai))); on(d, 'click', '[data-kq-so]', () => nhapSo(k(), tai));
    on(d, 'click', '[data-kq-mo]', async b => { if (await App.hoi('Rút lời duyệt video này?', { nut: 'Rút lời duyệt', giaiThich: k().lich_tu ? 'Video quay lại cột Duyệt video. Bài nháp CRM vừa tạo ở Lịch nội dung được bỏ theo, trừ khi đã có người sửa.' : 'Video quay lại cột Duyệt video để xem lại.' })) App.lam(b, async () => { await api.post('/api/media/kq/mo_lai', { id: k().id }); await tai(); }); });
    const gop = b => App.lam(b, async () => { const h = b.closest('.md-gop'); await api.post('/api/media/kq/gop', { id: k().id, giay: $('[name=g_giay]', h).value, nd: $('[name=g_nd]', h).value }); await tai(); $('[name=g_giay]', d)?.focus(); });
    on(d, 'click', '[data-gop]', gop); on(d, 'keydown', '.md-gop-moi input', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); gop($('[data-gop]', d)); } });
    on(d, 'click', '[data-bo-gop]', b => App.lam(b, async () => { await api.post('/api/media/kq/gop/bo', { id: +b.dataset.boGop }); await tai(); }));
  };

  /* ---------- Tab Kết quả ---------- */
  const thangThe = (ds, [ma, ten, hinh], t) => { const max = Math.max(1, ...ds.map(r => r.giu3 || 0)); return Tam.the({ icon: hinh, ten, phu: ds.some(r => r.du) ? 'theo phần trăm còn xem sau 3 giây' : 'chưa đủ để kết luận' }, ds.length ? html`<div class="md-thang">${ds.slice(0, 5).map(r => html`<div class="${r.du ? '' : 'it'}"><span><b>${r.ten}</b><em class="so">${r.giu3 == null ? 'Chưa có số' : pt(r.giu3)}</em></span><i style="--r:${((r.giu3 || 0) / max * 100).toFixed(1)}%"></i><small class="mo">${r.so} video${r.du ? '' : `, cần ${t.du} mới kết luận`}${r.xem != null ? `, trung bình ${fmt.so(Math.round(r.xem))} lượt xem` : ''}${r.tin ? `, ${fmt.so(r.tin)} tin nhắn` : ''}</small></div>`)}</div>` : html`<p class="mo">Chưa có số.</p>`); };
  Md.ketQua = async (host, q) => {
    const D = Md.D, d = await api.get('/api/media/kq', { tt: q.tt, trang: q.trang, moi: soDong() }), t = d.thang, tong = d.dem.cho_so + d.dem.co_so;
    ve(host, !tong ? html`<div class="khoi">${trong('Chưa có video nào được duyệt', 'Video duyệt xong hiện ở đây. Đăng vài ngày thì nhập số để biết kiểu video nào đang thắng.')}</div>` : html`
      ${Tam.nhom({ thuoc: 'data-tt', dang: q.tt, nhan: 'Lọc video đã duyệt', ds: [{ khoa: '', ten: 'Video đã duyệt', so: tong, icon: 'xong', mau: 'troi' }, { khoa: 'cho_so', ten: 'Chờ nhập số', so: d.dem.cho_so, icon: 'dong_ho', mau: 'cam' }, { khoa: 'co_so', ten: 'Đã có số', so: d.dem.co_so, icon: 'bieudo', mau: 'la' }] })}
      ${t.so ? html`${t.mau ? html`<p class="mo md-ghi-mau">Đang tính trên dữ liệu mẫu vì chưa có số thật.</p>` : ''}${Tam.luoi([['mo', 'Mở đầu nào giữ người xem', 'loa'], ['dang', 'Dạng video nào thắng', 'cot'], ['skill', 'Cách làm nào thắng', 'may']].map(c => thangThe(t[c[0]], c, t)))}` : ''}
      <div class="bang the">${phanTrang(d)}<table><thead><tr><th>Video</th><th class="phai-chu">Lượt xem</th><th class="phai-chu">Còn xem sau 3 giây</th><th class="phai-chu">Xem hết</th><th class="phai-chu">Tin nhắn</th><th class="phai-chu">Đơn</th><th class="phai-chu">Tiền chi</th><th></th></tr></thead><tbody>${d.ds.map((k, i) => html`<tr data-id="${k.id}"><td class="dau-the"><button type="button" class="nut-chu md-ten-kq" data-xem="${k.bai_id}">${k.ten}</button><small class="mo">${[D.dang[k.dang]?.ten, D.kenh[k.kenh]?.ten, D.mo_dau[k.mo]].filter(Boolean).join(' · ')}</small></td>
        ${k.so_luc ? ['xem', 'giu3', 'xem_het', 'tin', 'don', 'chi'].map(f => { const [, ten, v] = SO.find(s => s[0] === f); return html`<td class="phai-chu so" data-nhan="${ten}">${k[f] == null ? html`<span class="mo">Chưa có</span>` : v(k[f])}</td>`; }) : html`<td colspan="6" class="mo">${k.lich_id ? 'Đã vào lịch đăng, chờ nhập số' : 'Đã duyệt, chưa đưa vào lịch đăng'}</td>`}
        <td class="phai-chu">${Md.sua() || Md.duyet() ? html`<button type="button" class="nut" data-so="${i}">${k.so_luc ? 'Sửa số' : 'Nhập số'}</button>` : ''}</td></tr>`)}</tbody></table></div>`);
    on(host, 'click', '[data-so]', b => nhapSo(d.ds[+b.dataset.so], () => App.lamMoi()));
    return {};
  };
})();
