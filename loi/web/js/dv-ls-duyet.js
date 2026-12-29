'use strict';
/* Lịch sử duyệt: thẻ thứ ba của màn Chờ duyệt. Máy chủ: crm/dv_ls_duyet.py. Mỗi dòng là một lần có người duyệt hoặc trả sửa.
   DvLsDuyet.gan(el, q) vẽ vào phần dưới hàng thẻ của màn. Không có số thì ghi "Chưa có", không ghi 0 */
const DvLsDuyet = (() => {
  const KQ = { duyet: ['Duyệt', 'la'], tra: ['Trả sửa', 'cam'], khach_duyet: ['Khách duyệt', 'la'], khach_tra: ['Khách trả sửa', 'cam'] };
  const cho = p => p == null ? 'Chưa có' : p < 1 ? 'Dưới 1 phút' : p < 60 ? `${p} phút` : p < 1440 ? `${fmt.so(Math.round(p / 6) / 10)} giờ` : `${fmt.so(Math.round(p / 144) / 10)} ngày`;
  const tiLe = n => n.ti_le == null ? 'Chưa có' : n.ti_le + '%';
  /* Hạng mục mở ngay tại đây; bài, mục sản xuất mở ngăn của nó; báo cáo và bài học chỉ mở tới màn */
  const MO = { hm: id => Dv.mo(id), bai: id => App.moBai(id), sx: id => App.moSx(id), bct: () => App.diToi('bao-cao-tuan'), bh: () => App.diToi('tri-thuc', { tab: 'bh' }) };

  const theSo = (d, kq) => {
    const { tk } = d, n = tk.noi_bo, k = tk.khach, khach = Dv.khach();
    return html`<div class="lsd-so">${Tam.nhom({ thuoc: 'data-kq', dang: kq, nhan: 'Kết quả', ds: [
      { khoa: '', ten: 'Tổng lượt', so: tk.tong, icon: 'cot', mau: 'xanh', phu: k.so ? `${khach} ${fmt.so(k.so)} lượt` : 'trong bộ lọc này' },
      { khoa: 'dat', ten: 'Đã duyệt', so: tk.duyet + tk.khach_duyet, icon: 'xong', mau: 'la', phu: tk.khach_duyet ? `${khach} duyệt ${fmt.so(tk.khach_duyet)}` : 'lượt' },
      { khoa: 'sua', ten: 'Trả sửa', so: tk.tra + tk.khach_tra, icon: 'lap', mau: tk.tra + tk.khach_tra ? 'cam' : 'xam', phu: tk.khach_tra ? `${khach} trả ${fmt.so(tk.khach_tra)}` : 'lượt' }] })}${Tam.nhom({ nhan: 'Chất lượng và tốc độ', ds: [
      { ten: 'Duyệt ngay lần đầu', so: tiLe(n), icon: 'dich', mau: 'tim', phu: n.dau ? `${fmt.so(n.dat)} trên ${fmt.so(n.dau)} việc` : 'chưa có việc nào xong lần đầu', giai: 'Số việc được duyệt ngay ở lần gửi đầu, chia cho số việc đã có kết quả lần đầu. Không tính phần khách duyệt.' },
      { ten: 'Chờ trung bình', so: cho(n.cho), icon: 'dong_ho', mau: 'troi', phu: n.co_cho ? `${fmt.so(n.co_cho)} lượt có giờ gửi${k.cho == null ? '' : `, ${khach} ${cho(k.cho)}`}` : 'chưa có lượt nào có giờ gửi', giai: 'Từ lúc gửi duyệt tới lúc có kết quả, tính cả đêm và ngày nghỉ.' }] })}</div>`;
  };
  const bangNguoi = ds => ds.length ? html`<details class="tm-the lsd-nguoi" ${(nho.lay('lsd-nguoi') || (innerWidth > 860 ? '1' : '0')) === '1' ? 'open' : ''}><summary><b>Theo người duyệt</b>${icon('xuong')}</summary><div class="bang the"><table><thead><tr><th>Người duyệt</th><th class="phai-chu">Lượt</th><th class="phai-chu">Duyệt</th><th class="phai-chu">Trả sửa</th><th class="phai-chu">Duyệt lần đầu</th><th class="phai-chu">Chờ trung bình</th></tr></thead>
    <tbody>${ds.map(n => html`<tr><td class="dau-the"><button type="button" class="dv-ten" data-loc-duyet="${n.khach ? 'khach' : n.ai}" title="Chỉ xem lượt của người này">${n.khach ? Dv.khach() : html`<span class="co-dd">${ddNV(n.ai)}<span>${App.tenNV(n.ai)}</span></span>`}</button></td><td class="phai-chu" data-nhan="Lượt">${fmt.so(n.so)}</td><td class="phai-chu" data-nhan="Duyệt">${fmt.so(n.duyet)}</td><td class="phai-chu" data-nhan="Trả sửa">${fmt.so(n.tra)}</td><td class="phai-chu" data-nhan="Duyệt lần đầu">${n.khach ? html`<span class="mo">Không tính</span>` : tiLe(n)}</td><td class="phai-chu" data-nhan="Chờ trung bình">${cho(n.cho)}</td></tr>`)}</tbody></table></div></details>` : '';
  const ai = r => r.kq.startsWith('khach') ? html`<span><b>${r.khach || Dv.khach()}</b>${r.ai ? html`<small class="mo">${App.tenNV(r.ai)} ghi lại</small>` : html`<small class="mo">Bấm trên cổng đối tác</small>`}</span>` : r.ai ? html`<span class="co-dd">${ddNV(r.ai)}<span>${App.tenNV(r.ai)}</span></span>` : html`<span class="mo">Không ghi tên</span>`;
  const lam = r => r.lam.length ? html`<small class="mo">Làm: ${r.lam.slice(0, 2).map(i => App.tenNV(i)).join(', ')}${r.lam.length > 2 ? ` và ${r.lam.length - 2} người` : ''}</small>` : r.lam_ngoai ? html`<small class="mo">Làm: ${r.lam_ngoai}</small>` : '';
  const dong = (r, d) => html`<tr data-ls="${r.loai}-${r.doi}"><td class="dau-the"><button type="button" class="dv-ten">${r.ten}</button>${lam(r)}</td><td class="lsd-gon" data-nhan="Lúc">${fmt.gio(r.luc)}</td><td data-nhan="Loại">${d.loai[r.loai]}${r.cap ? html`<small class="mo">${r.cap}</small>` : ''}</td>
    <td data-nhan="Người duyệt">${ai(r)}</td><td data-nhan="Kết quả"><span class="mk-tt ${KQ[r.kq][1]}">${KQ[r.kq][0]}</span>${r.dau && r.kq === 'duyet' ? html`<small class="mo">Ngay lần đầu</small>` : ''}</td><td class="lsd-gon" data-nhan="Đã chờ">${r.cho == null ? html`<span class="mo" title="Không có dấu lần gửi duyệt">Chưa có</span>` : cho(r.cho)}</td><td class="lsd-nd ${r.nd ? '' : 'bo-dd'}" data-nhan="${r.kq.endsWith('tra') ? 'Lý do trả' : 'Ghi chú'}">${r.nd ? html`<span title="${r.nd}">${r.nd}</span>` : ''}</td></tr>`;

  const gan = async (el, q) => {
    const L = { q: '', tg: DvKy.doc('ls-duyet', q), duyet: q.duyet || '', lam: q.lam || '', kq: q.kq || '', loai: q.loai || '', trang: 1, moi_trang: soDong() }, xemHet = App.co('xem_het');
    let d, luot = 0;
    ve(el, html`<div data-so></div><div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm tên việc, lý do" aria-label="Tìm" enterkeyhint="search">${DvKy.o('ls-duyet', L.tg)}
      ${chon('duyet', [], '', { rong: 'Mọi người duyệt', nhan: 'Người duyệt' })}${xemHet ? chon('lam', [['toi', 'Tôi làm'], ...Mk.dsNguoi(+L.lam)], L.lam, { rong: 'Mọi người làm', nhan: 'Người làm' }) : ''}
      ${chon('kq', [['dat', 'Đã duyệt'], ['sua', 'Trả sửa'], ['duyet', 'Hải Phong duyệt'], ['tra', 'Hải Phong trả sửa'], ['khach_duyet', `${Dv.khach()} duyệt`], ['khach_tra', `${Dv.khach()} trả sửa`]], L.kq, { rong: 'Mọi kết quả', nhan: 'Kết quả' })}${chon('loai', [], '', { rong: 'Mọi loại', nhan: 'Loại' })}</div>${DvKy.dong('ls-duyet')}<div data-nguoi></div><div data-bang></div>`);
    const noi = $('[data-bang]', el), oChon = (ten, rong, ds) => { const s = $(`[name=${ten}]`, el), k = JSON.stringify(ds); if (s.dataset.k !== k) { ve(s, html`<option value="">${rong}</option>${ds.map(([v, t]) => html`<option value="${v}">${t}</option>`)}`); s.dataset.k = k; } s.value = L[ten]; };
    const dangLoc = () => L.q || L.tg || L.duyet || L.lam || L.kq || L.loai;
    const tai = async () => {
      const l = ++luot, r = await App.nap(noi, () => api.get('/api/dv/ls-duyet', Object.fromEntries(Object.entries(L).filter(x => x[1] !== '')))); if (l !== luot) return; d = r;
      DvKy.cap(el, 'ls-duyet', L.tg, 'lúc duyệt');
      const ds = [...d.nguoi_duyet.filter(i => i !== App.me.id).map(i => [i, App.tenNV(i)])];
      oChon('duyet', 'Mọi người duyệt', [['toi', 'Tôi duyệt'], ['khach', `${Dv.khach()} duyệt`], ...ds]); oChon('loai', 'Mọi loại', Object.entries(d.loai)); $('[name=kq]', el).value = L.kq;
      ve($('[data-so]', el), theSo(d, L.kq)); ve($('[data-nguoi]', el), bangNguoi(d.nguoi));
      ve(noi, html`<div class="bang the lsd">${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang"><thead><tr><th>Việc</th><th>Lúc</th><th>Loại, cấp duyệt</th><th>Người duyệt</th><th>Kết quả</th><th>Đã chờ</th><th>Lý do, ghi chú</th></tr></thead><tbody>${d.ds.map(r => dong(r, d))}</tbody></table>`
        : trong(dangLoc() ? 'Không có lượt duyệt nào khớp' : 'Chưa có lượt duyệt nào', dangLoc() ? 'Đổi hoặc bỏ bớt bộ lọc.' : 'Có người duyệt hoặc trả sửa là lượt đó hiện ở đây.')}</div>`);
    };
    const goi = Mk.taiBao(el, noi, tai), dat = Mk.ganLoc(el, L, goi);
    on(el, 'click', '[data-kq]', b => dat({ kq: b.dataset.kq }));
    on(el, 'click', '[data-loc-duyet]', b => { const v = +b.dataset.locDuyet === App.me.id ? 'toi' : b.dataset.locDuyet; dat({ duyet: L.duyet === v ? '' : v }); });
    on(el, 'click', '[data-ls]', t => { const [k, id] = t.dataset.ls.split('-'); MO[k](+id); });
    el.addEventListener('toggle', e => { if (e.target.matches('.lsd-nguoi')) nho.dat('lsd-nguoi', e.target.open ? '1' : '0'); }, true);
    await goi();
  };
  return { gan };
})();
