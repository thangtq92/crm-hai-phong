'use strict';
/* Chỉ số tháng: mục tiêu, nhập kết quả từng tuần, so với tiến độ thời gian, biểu đồ xu hướng */
(() => {
  const CACH = { cong: 'Cộng các tuần', cuoi: 'Lấy số tuần mới nhất', tb: 'Trung bình các tuần', bai_hen: 'CRM đếm bài đăng đúng hẹn', bai_dang: 'CRM đếm bài đã đăng' };
  const thangChu = t => `Tháng ${+t.slice(5)}/${t.slice(0, 4)}`, lech = (t, n) => { const [y, m] = t.split('-').map(Number), x = new Date(y, m - 1 + n, 1); return `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}`; };
  const dang = k => v => v == null ? '–' : k.don_vi === 'đồng' ? fmt.tien(v) : v.toLocaleString('vi-VN', { maximumFractionDigits: 1 });
  /* Sáu cột nhỏ, cột cuối là tháng đang xem; tháng không có số thì để gạch mờ */
  const cot6 = x => { const s = x.xu_huong || [], max = Math.max(...s.filter(v => v != null), 0) || 1; return html`<span class="mk-cot6" aria-hidden="true">${s.map(v => html`<i class="${v == null ? 'rong' : ''}" style="height:${v == null ? 2 : Math.max(3, Math.round(v / max * 28))}px"></i>`)}</span>`; };
  App.page('kpi', {
    ten: 'Chỉ số', icon: 'bieudo',
    async render(el, q) {
      let thang = /^\d{4}-\d\d$/.test(q.thang || '') ? q.thang : homNay().slice(0, 7), d, chonId = 0, loc = '';
      ve(el, html`<div class="dau"><h1>Chỉ số</h1><div class="nhom-nut" data-nut></div></div><div class="mk-thang" data-thang></div><div data-o></div><div class="mk-kpi-man" data-noi></div>`);
      const noi = $('[data-noi]', el), tuanChu = t => `${t === 1 ? 1 : (t - 1) * 7 + 1}–${d.ngay_cuoi[t - 1]}`;
      const bieuDo = k => {
        if (!k) return;
        const n = d.so_tuan, qua = Array.from({ length: n }, (_, i) => k.so[i + 1] ?? null); let t = 0; const cong = k.cach === 'cong' || k.tu_dem, that = cong ? qua.map(v => v == null ? null : t += v) : qua;
        const kh = k.muc ? { ten: cong ? 'Phải đạt' : 'Mục tiêu', truoc: true, so: d.ngay_cuoi.map(c => cong ? Math.round(k.muc * c / d.ngay_cuoi.at(-1)) : k.muc) } : null;
        const nhan = d.ngay_cuoi.map((_, i) => tuanChu(i + 1)), loat = [{ ten: cong ? 'Đã đạt, cộng dồn' : 'Kết quả', so: that }, ...(kh ? [kh] : [])];
        const noiVe = $('[data-ve-kpi]', el); if (!noiVe) return;
        ve(noiVe, html`${loat.length > 1 ? BD.chuGiai(loat) : ''}<div data-h1></div><h4>6 tháng gần đây</h4><div data-h2></div>${BD.bangSo({ nhan, loat, dang: dang(k), dau: 'Ngày trong tháng' })}`);
        BD.duong($('[data-h1]', noiVe), { nhan, loat, dang: dang(k), cao: 210, moTa: `${k.ten} theo tuần` });
        BD.cot($('[data-h2]', noiVe), { nhan: d.thang_ds.map(x => `T${+x.slice(5)}`), loat: [{ ten: k.ten, so: (k.xu_huong || []).map(v => v ?? null) }], dang: dang(k), cao: 150, moTa: `${k.ten} sáu tháng gần đây` });
      };
      const chiTiet = k => k ? html`<section class="tm-the mk-kpi-ct"><h3>${icon('bieudo')}<span>${k.ten}</span>${d.sua ? html`<button type="button" class="nut-icon" data-viec="${k.id}" aria-label="Thao tác với ${k.ten}">${icon('ba_cham')}</button>` : ''}</h3>
        <div class="mk-kpi-so"><div><small>Đã đạt</small><b class="so">${Mk.so(k.thuc, k.don_vi)}</b></div><div><small>${k.nguoc ? 'Không vượt quá' : 'Mục tiêu'}</small><b class="so">${k.muc == null ? html`<span class="mo">Chưa đặt</span>` : Mk.so(k.muc, k.don_vi)}</b></div></div>
        <p>${Mk.muc(k.muc_do, k.chu)}${k.can && k.muc_do !== 'xam' && k.dat < 100 ? html`<small class="mo">đạt ${k.dat}%, tới nay phải đạt ${k.can}%</small>` : ''}</p>${k.thieu.length ? html`<p class="nhac vang">${icon('canh')}<span>Chưa nhập tuần ${k.thieu.map(tuanChu).join(', ')}</span></p>` : ''}
        <div data-ve-kpi></div><small class="mo">${CACH[k.cach]}${k.nhap_id && !k.tu_dem ? `. ${App.tenNV(k.nhap_id)} nhập số` : ''}</small></section>` : '';
      const veDs = () => {
        const ds = d.ds.filter(k => !loc || k.muc_do === loc), k = d.ds.find(x => x.id === chonId) || ds[0] || d.ds[0];
        ve(noi, d.ds.length ? html`<div class="bang the"><table class="dv-bang mk-kpi-bang"><thead><tr><th>Chỉ số</th><th class="phai-chu">Đã đạt</th><th class="phai-chu">Mục tiêu</th><th>So với mục tiêu</th><th>Đánh giá</th><th>6 tháng</th></tr></thead><tbody>${ds.map(x => html`<tr data-chon="${x.id}" class="${x.id === k?.id ? 'dang' : ''}"><td class="dau-the"><button type="button" class="dv-ten">${x.ten}</button>${x.thieu.length ? html`<small class="qua-han">Thiếu ${x.thieu.length} tuần</small>` : x.tu_dem ? html`<small class="mo">CRM tự đếm</small>` : ''}</td><td class="phai-chu so" data-nhan="Đã đạt">${Mk.so(x.thuc, x.don_vi)}</td><td class="phai-chu so" data-nhan="Mục tiêu">${x.muc == null ? html`<span class="mo">Chưa đặt</span>` : Mk.so(x.muc, x.don_vi)}</td><td data-nhan="So với mục tiêu"><span class="mk-dat">${Mk.thanh(x.dat, x.muc_do === 'xam' ? 'xanh' : x.muc_do, x.can)}<b class="so">${x.dat == null ? '–' : x.dat + '%'}</b></span></td><td data-nhan="Đánh giá">${Mk.muc(x.muc_do, x.chu)}</td><td class="bo-dd">${cot6(x)}</td></tr>`)}</tbody></table>${ds.length ? '' : html`<p class="mo mk-rong">Không có chỉ số nào ở mức này.</p>`}</div><div data-ct>${chiTiet(k)}</div>`
          : html`<div class="mk-ca">${trong(`${thangChu(thang)} chưa có chỉ số nào`, d.sua ? 'Lấy bộ chỉ số có sẵn cho marketing dịch vụ, rồi đặt mục tiêu của dự án.' : 'Người lập kế hoạch đặt chỉ số thì sẽ hiện ở đây.', d.sua ? html`<div class="nhom-nut"><button type="button" class="nut chinh" data-chep="mau">Lấy bộ có sẵn</button>${d.co_truoc ? html`<button type="button" class="nut" data-chep="truoc">Chép tháng trước</button>` : ''}</div>` : '')}</div>`);
        bieuDo(k);
      };
      const tai = async () => {
        d = await App.nap(noi, () => api.get('/api/dv/kpi', { thang })); const dem1 = m => d.ds.filter(k => k.muc_do === m).length;
        ve($('[data-thang]', el), html`<button type="button" class="nut-icon" data-lui="-1" aria-label="Tháng trước">${icon('trai')}</button><b>${thangChu(thang)}</b><button type="button" class="nut-icon" data-lui="1" aria-label="Tháng sau">${icon('phai')}</button>${thang === d.nay.slice(0, 7) ? html`<small class="mo">Đánh giá tính tới hết tuần đã qua (${d.tuan_xong}/${d.so_tuan} tuần)</small>` : ''}`);
        ve($('[data-nut]', el), html`${d.sua ? html`<button type="button" class="nut" data-them>${icon('them')}Thêm chỉ số</button>` : ''}${d.nhap.length && thang <= d.nay.slice(0, 7) ? html`<button type="button" class="nut chinh" data-nhap>${icon('sua')}Nhập số tuần</button>` : ''}`);
        ve($('[data-o]', el), d.ds.length ? Tam.nhom({ thuoc: 'data-muc', dang: loc, nhan: 'Đánh giá', ds: [{ khoa: '', ten: 'Tất cả chỉ số', so: d.ds.length, icon: 'dich', mau: 'xanh' }, { khoa: 'la', ten: 'Đúng tiến độ', so: dem1('la'), icon: 'xong', mau: 'la' }, { khoa: 'cam', ten: 'Hơi chậm', so: dem1('cam'), icon: 'dong_ho', mau: 'cam' }, { khoa: 'do', ten: 'Chậm', so: dem1('do'), icon: 'canh', mau: dem1('do') ? 'do' : 'xam' }, { khoa: 'xam', ten: 'Chưa đánh giá', so: dem1('xam'), icon: 'lich', mau: 'xam' }] }) : '');
        veDs();
      };
      on(el, 'click', '[data-lui]', b => { thang = lech(thang, +b.dataset.lui); loc = ''; tai(); });
      on(el, 'click', '[data-muc]', b => { loc = b.dataset.muc; $$('[data-muc]', el).forEach(x => x.setAttribute('aria-pressed', String(x === b))); veDs(); });
      on(el, 'click', '[data-chon]', r => { chonId = +r.dataset.chon; veDs(); if (dienThoai()) $('[data-ct]', el).scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      on(el, 'click', '[data-chep]', b => App.lam(b, async () => { const r = await api.post('/api/dv/kpi/chep', { thang, tu: b.dataset.chep }); App.toast(`Đã thêm ${r.so} chỉ số`); await tai(); }));
      on(el, 'click', '[data-them]', () => sua(null, thang, d));
      on(el, 'click', '[data-nhap]', () => nhap(d, thang, tuanChu));
      on(el, 'click', '[data-viec]', b => { const k = d.ds.find(x => x.id === +b.dataset.viec); App.menu(b, [{ ten: 'Sửa, đặt mục tiêu', icon: 'sua', lam: () => sua(k, thang, d) }, { ten: 'Bỏ chỉ số', icon: 'xoa', do: true, lam: () => Mk.boMuc(k.ten, '/api/dv/kpi/bo', k.id, 'Chỉ bỏ ở tháng này, tháng khác giữ nguyên.', () => App.lamMoi()) }]); });
      await tai();
    },
  });

  function sua(k, thang, d) {
    const x = k || { cach: 'cong' }, ma = Dv.maMoi();
    App.modal({ tieuDe: k ? 'Sửa chỉ số' : 'Thêm chỉ số', nut: k ? 'Lưu' : 'Thêm chỉ số', than: html`<div class="luoi">${o('Tên chỉ số', html`<input name="ten" maxlength="80" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}${o('Mục tiêu tháng', html`<input name="muc" inputmode="decimal" maxlength="16" autocomplete="off" value="${x.muc == null ? '' : fmt.so(x.muc)}">`, { goi: 'Chưa chốt thì để trống' })}${o('Đơn vị', html`<input name="don_vi" maxlength="20" autocomplete="off" value="${x.don_vi || ''}">`, { goi: 'Ví dụ lượt, khách, đồng' })}
      ${o('Cách tính số cả tháng', chon('cach', Object.entries(CACH), x.cach))}${o('Người nhập số', chon('nhap_id', Mk.dsNguoi(x.nhap_id), x.nhap_id || '', { rong: 'Người lập kế hoạch' }))}<label class="kiem ca"><input type="checkbox" name="nguoc" ${x.nguoc ? 'checked' : ''}><span>Càng thấp càng tốt, ví dụ chi phí mỗi khách</span></label>
      ${!k && d.co_truoc ? html`<p class="ca mo">Muốn lấy cả bộ của tháng trước: <button type="button" class="nut mk-nho" data-truoc>Chép tháng trước</button></p>` : ''}${k ? '' : html`<p class="ca mo">Hoặc <button type="button" class="nut mk-nho" data-co-san>Lấy bộ có sẵn</button></p>`}</div>`,
      mo: h => { for (const [s, tu] of [['[data-truoc]', 'truoc'], ['[data-co-san]', 'mau']]) on(h, 'click', s, b => App.lam(b, async () => { const r = await api.post('/api/dv/kpi/chep', { thang, tu }); App.toast(`Đã thêm ${r.so} chỉ số`); h.dong(); await App.lamMoi(); })); },
      luu: async f => { await api.post('/api/dv/kpi', { ...f, thang, ...(k ? { id: k.id, updated: k.updated } : { ma_gui: ma }) }); App.toast('Đã lưu'); await App.lamMoi(); } });
  }

  function nhap(d, thang, tuanChu) {
    const nay = d.nay.slice(0, 7), toi = thang < nay ? d.so_tuan : Math.min(d.so_tuan, Math.ceil(+d.nay.slice(8) / 7)), ds = d.ds.filter(k => d.nhap.includes(k.id)), thieu = Array.from({ length: toi }, (_, i) => i + 1).find(t => ds.some(k => k.so[t] == null)) || toi;
    const oSo = t => html`${ds.map(k => o(`${k.ten}${k.don_vi ? `, ${k.don_vi}` : ''}`, html`<input name="s${k.id}" inputmode="decimal" maxlength="16" autocomplete="off" value="${k.so[t] == null ? '' : k.so[t].toLocaleString('vi-VN')}">`, { goi: k.cach === 'cuoi' ? 'Số tại cuối tuần' : k.cach === 'tb' ? 'Trung bình của tuần' : '' }))}`;
    App.modal({ tieuDe: 'Nhập số tuần', nut: 'Lưu số', than: html`<div class="luoi mot">${o('Tuần', chon('tuan', Array.from({ length: toi }, (_, i) => [i + 1, `Ngày ${tuanChu(i + 1)}`]), thieu))}<p class="mo">Nhập số riêng của tuần này, không cộng dồn. Chưa có số thì để trống.</p></div><div class="luoi" data-o-so>${oSo(thieu)}</div>`,
      mo: h => on(h, 'change', '[name=tuan]', s => ve($('[data-o-so]', h), oSo(+s.value))),
      luu: async f => { await api.post('/api/dv/kpi/so', { thang, tuan: +f.tuan, so: Object.fromEntries(ds.map(k => [k.id, f['s' + k.id]])) }); App.toast('Đã lưu số'); await App.lamMoi(); } });
  }
})();
