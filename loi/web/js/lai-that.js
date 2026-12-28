'use strict';
/* Lãi thật: lãi từng đơn đã có kết quả, và hàng chậm bán còn giảm được bao nhiêu. Chỉ xem. Số do lai_don.py, api_lai.py tính */
(() => {
  const TEN = { tien_thu: 'tiền thu', tien_tra: 'tiền trả lại khách', gia_von: 'giá vốn', phi_giao: 'phí giao', phi_hoan: 'phí hoàn' };
  const VI = { gia_von: 'Thiếu giá vốn nên không gợi ý', gia_ban: 'Chưa có giá bán nên không gợi ý', sat_von: 'Giá bán đã sát hoặc dưới giá vốn, không nên giảm' };
  const duong = q => Object.fromEntries(Object.entries(q).filter(([, v]) => v));
  const co = (v, khoan) => v == null ? html`<span class="lt-thieu">Thiếu ${TEN[khoan]}</span>` : v ? fmt.tien(v) : html`<span class="mo">–</span>`;
  const lai = v => html`<b class="${v < 0 ? 'lt-lo' : 'lt-lai'}">${fmt.tien(v)}</b>`;
  const giai = (ten, than) => html`<details class="lt-giai"><summary>${ten}</summary><ul>${than.map(t => html`<li>${t}</li>`)}</ul></details>`;

  App.page('lai-that', {
    ten: 'Lãi thật', icon: 'tien', nhom: 'Số liệu', quyen: ['cd_gia'],
    async render(el, q) {
      const coDon = App.co('xem_het'), tab = q.tab === 'cham' || !coDon ? 'cham' : '';
      ve(el, html`<div class="dau"><div><h1>Lãi thật</h1><p>${tab ? 'Hàng chậm bán còn giảm được bao nhiêu mà chưa lỗ vốn' : 'Mỗi đơn còn lại bao nhiêu tiền'}</p></div></div>
        ${coDon ? html`<div class="tab gach" role="group" aria-label="Phần">${[['', 'Lãi theo đơn'], ['cham', 'Hàng chậm bán']].map(([k, t]) => html`<button type="button" data-phan="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div>` : ''}<div data-than></div>`);
      on(el, 'click', '[data-phan]', b => App.diToi('lai-that', duong({ tab: b.dataset.phan })));
      await (tab ? veCham : veDon)($('[data-than]', el), q);
    },
  });

  /* ---------- Lãi theo đơn ---------- */
  const dongDon = r => html`<tr><td class="dau-the so">${r.kh ? html`<button type="button" class="lt-ma" data-khach="${r.kh}">${r.ma}</button>` : r.ma}<small>${fmt.gio(r.luc)}${r.ban ? '' : ', đơn đổi'}</small></td><td data-nhan="Mua gì" class="lt-hang">${r.hang || '–'}</td>
    <td class="phai-chu so" data-nhan="Tiền thu">${r.hoan ? html`<span class="mo">Đơn hoàn</span>` : co(r.thu, 'tien_thu')}</td><td class="phai-chu so" data-nhan="Giá vốn">${co(r.von, 'gia_von')}</td><td class="phai-chu so" data-nhan="Phí giao">${co(r.phi_giao, 'phi_giao')}</td><td class="phai-chu so" data-nhan="Phí hoàn">${co(r.phi_hoan, 'phi_hoan')}</td>
    <td class="goc-the phai-chu so">${r.lai == null ? html`<span class="tt chu-y">Chưa tính được</span>${r.thieu.includes('tien_tra') ? html`<small>thiếu ${TEN.tien_tra}</small>` : ''}` : lai(r.lai)}</td></tr>`;

  async function veDon(el, q) {
    let [k, tu, den] = ky.doc(q, '30'), loc = q.loc || '', moi = soDong(), luot = 0;
    ve(el, html`${thanhKy(k, tu, den)}<p class="nhac vang lt-nhac">${icon('canh')}<span><b>Chưa trừ quảng cáo, chưa trừ hoa hồng.</b> Hai khoản này chưa có số cho từng đơn nên lãi thật còn thấp hơn số dưới đây.</span></p><div data-kq></div>`);
    const host = $('[data-kq]', el);
    const veKq = d => {
      const a = d.du, b = d.thieu;
      const o = [{ khoa: '', ten: 'Đơn đã có kết quả', so: a.so + b.so, icon: 'don', mau: 'xanh' }, { khoa: 'du', ten: 'Đủ khoản', so: a.so, icon: 'xong', mau: 'la' }, { khoa: 'thieu', ten: 'Thiếu khoản', so: b.so, icon: 'canh', mau: 'vang' },
        { khoa: 'lo', ten: 'Đơn lỗ', so: a.lo, icon: 'lui', mau: 'do' }, { khoa: 'hoan', ten: 'Đơn hoàn', so: d.hoan, icon: 'lui', mau: 'tim' }];
      const khoan = Object.entries(b.khoan).filter(([x, n]) => n || x === loc);
      ve(host, html`<section class="lt-tong" aria-label="Tổng của các đơn đủ khoản"><h2>${fmt.so(a.so)} đơn đủ khoản</h2><div class="dai-so">
          ${oSo({ ten: 'Tiền thu', so: fmt.tien(a.thu), giai: 'Tiền của các đơn đã giao xong' })}${oSo({ ten: 'Giá vốn', so: fmt.tien(a.von), icon: 'hop', mau: 'vang' })}${oSo({ ten: 'Phí giao', so: fmt.tien(a.phi_giao), icon: 'xe', mau: 'xanh' })}
          ${oSo({ ten: 'Phí đơn hoàn', so: fmt.tien(a.phi_hoan), icon: 'lui', mau: 'do', phu: `${fmt.so(a.hoan)} đơn hoàn` })}${oSo({ ten: 'Lãi trước quảng cáo, hoa hồng', so: fmt.tien(a.lai), icon: 'tien', mau: 'la', chinh: true })}</div>
          ${b.so ? html`<p class="lt-rieng">${icon('canh')}<span><b>${fmt.so(b.so)} đơn thiếu khoản</b> không nằm trong các số trên. Tiền thu đã biết của nhóm này: <b class="so">${fmt.tien(b.thu)}</b>.</span></p>` : ''}
          ${d.cho ? html`<p class="mo">${fmt.so(d.cho)} đơn chưa giao xong nên chưa tính.</p>` : ''}</section>
        ${Tam.nhom({ thuoc: 'data-loc', dang: loc, nhan: 'Lọc đơn', ds: o })}
        ${khoan.length ? html`<div class="lt-khoan" role="group" aria-label="Lọc theo khoản thiếu"><span>Đang thiếu</span>${khoan.map(([x, n]) => html`<button type="button" class="nut be" data-loc="${x}" aria-pressed="${String(x === loc)}">${TEN[x]} <b class="so">${fmt.so(n)}</b></button>`)}</div>` : ''}
        ${d.ds.length ? html`<div class="bang the lt-bang">${phanTrang({ tong: d.tong, trang: d.trang, moi })}<table><thead><tr><th>Đơn</th><th>Mua gì</th><th class="phai-chu">Tiền thu</th><th class="phai-chu">Giá vốn</th><th class="phai-chu">Phí giao</th><th class="phai-chu">Phí hoàn</th><th class="phai-chu">Lãi</th></tr></thead><tbody>${d.ds.map(dongDon)}</tbody></table></div>`
          : html`<div class="bang">${trong(loc ? 'Không có đơn nào trong mục này' : 'Chưa có đơn nào giao xong hay hoàn về', loc ? '' : 'Tính theo ngày lên đơn. Thử xem khoảng ngày dài hơn.')}</div>`}
        ${giai('Số này tính thế nào', ['Lãi là tiền thu trừ giá vốn, trừ phí trả hãng giao. Đơn hoàn không có tiền thu, chỉ mất phí.', 'Tính theo ngày lên đơn, chỉ lấy đơn đã giao xong hoặc đã hoàn. Đơn hủy không tính.', 'Tiền thu là tiền của đơn đã giao xong, chưa chắc hãng đã chuyển về.', 'Hàng hoàn coi như về kho bán lại được. Hàng hỏng, mất thì lỗ nhiều hơn.', 'Giá vốn lấy theo giá đang khai ở màn Sản phẩm. Giá vốn bằng 0 coi là chưa khai.', 'Đơn khách trả lại một phần chưa rõ đã trả bao nhiêu tiền nên xếp vào thiếu khoản.'])}`);
    };
    const tai = trang => { const l = ++luot; return App.nap(host, async () => { const d = await api.get('/api/lai/don', duong({ tu, den, loc, trang, moi_trang: moi })); if (l === luot) veKq(d); }); };
    const lai1 = trang => tai(trang).catch(e => App.toast(e.message, 'loi'));
    ganKy(el, n => { k = n.ky; tu = n.tu; den = n.den; datKy(el, k, tu, den); lai1(1); });
    on(host, 'click', '[data-loc]', b => { loc = b.dataset.loc; lai1(1); });
    on(host, 'click', '[data-khach]', b => App.moKhach(+b.dataset.khach));
    on(host, 'click', '[data-trang]', b => lai1(+b.dataset.trang)); on(host, 'change', '[name=moi]', s => { moi = +s.value; lai1(1); });
    await tai(1);
  }

  /* ---------- Hàng chậm bán ---------- */
  const dongCham = r => html`<tr><td class="dau-the"><span class="lt-sp">${anhSP(r.ma)}<span><b>${r.ten}</b><small>${r.ma}</small></span></span></td>
    <td class="phai-chu so" data-nhan="Còn trong kho">${fmt.so(r.ton)}<small>${r.ngay == null ? '14 ngày không bán được' : `còn bán ${r.ngay > 365 ? 'hơn 1 năm' : `khoảng ${fmt.so(r.ngay)} ngày`}`}</small></td>
    <td class="phai-chu so" data-nhan="Giá bán">${r.gia ? fmt.tien(r.gia) : html`<span class="lt-thieu">Chưa có</span>`}</td><td class="phai-chu so" data-nhan="Giá vốn">${co(r.von, 'gia_von')}</td><td class="phai-chu so" data-nhan="Vốn đang nằm">${r.nam == null ? html`<span class="mo">Chưa rõ</span>` : fmt.tien(r.nam)}</td>
    <td class="phai-chu so" data-nhan="Giảm nhiều nhất">${r.giam.pt ? html`<b>${fmt.so(r.giam.pt)}%</b><small>còn ${fmt.tien(r.giam.gia)}, hơn vốn ${fmt.tien(r.giam.con)}</small>` : html`<span class="mo">${VI[r.giam.vi]}</span>`}</td></tr>`;

  async function veCham(el, q) {
    let loc = q.loc || '', moi = soDong(), luot = 0;
    ve(el, html`<p class="nhac lt-nhac">${icon('tien')}<span><b>Chỉ để tham khảo, không đổi giá.</b> Mức giảm mới so với giá vốn, chưa trừ phí giao, quảng cáo, hoa hồng. Trừ thêm các khoản đó thì giảm sát mức này là lỗ.</span></p><div data-kq></div>`);
    const host = $('[data-kq]', el);
    const veKq = d => {
      if (!d.co || d.chua_nhap || !d.du_ngay) return ve(host, html`<div class="bang">${trong(d.co && !d.chua_nhap ? 'Chưa đủ 3 ngày có đơn để biết hàng nào chậm' : 'Chưa có số tồn kho', d.chua_nhap ? 'Cửa hàng chưa nhập tồn ở POS Cake. Nhập rồi thì số tự về đây.' : d.co ? '' : 'Bật kết nối POS Cake thì số tồn tự về đây.')}</div>`);
      ve(host, html`${d.cu ? html`<p class="nhac vang lt-nhac">${icon('canh')}<span>Số tồn lấy lúc ${fmt.gio(d.luc)}, có thể đã cũ.</span></p>` : ''}
        ${Tam.nhom({ thuoc: 'data-loc', dang: loc, nhan: 'Lọc mã hàng', ds: [{ khoa: '', ten: 'Mã chậm bán', so: d.dem.tat_ca, icon: 'hop', mau: 'vang' }, { khoa: 'goi_y', ten: 'Còn giảm được', so: d.dem.goi_y, icon: 'xong', mau: 'la' }, { khoa: 'khong', ten: 'Không gợi ý', so: d.dem.khong, icon: 'canh', mau: 'do' }] })}
        ${d.nam ? html`<p class="lt-nam">Vốn đang nằm ở hàng chậm bán: <b class="so">${fmt.tien(d.nam)}</b>${d.thieu_von ? `, chưa kể ${fmt.so(d.thieu_von)} mã thiếu giá vốn` : ''}.</p>` : ''}
        ${d.ds.length ? html`<div class="bang the lt-bang">${phanTrang({ tong: d.tong, trang: d.trang, moi })}<table><thead><tr><th>Sản phẩm</th><th class="phai-chu">Còn trong kho</th><th class="phai-chu">Giá bán</th><th class="phai-chu">Giá vốn</th><th class="phai-chu">Vốn đang nằm</th><th class="phai-chu">Giảm nhiều nhất</th></tr></thead><tbody>${d.ds.map(dongCham)}</tbody></table></div>` : html`<div class="bang">${trong('Không có mã nào trong mục này')}</div>`}
        ${giai('Thế nào là chậm bán', ['Còn hàng mà 14 ngày qua không bán được cái nào, hoặc bán như hiện nay thì hơn 90 ngày mới hết. Giống màn Tồn kho.', 'Mức giảm là số phần trăm chẵn lớn nhất mà giá bán vẫn cao hơn giá vốn.'])}`);
    };
    const tai = trang => { const l = ++luot; return App.nap(host, async () => { const d = await api.get('/api/lai/cham', duong({ loc, trang, moi_trang: moi })); if (l === luot) veKq(d); }); };
    const lai1 = trang => tai(trang).catch(e => App.toast(e.message, 'loi'));
    on(host, 'click', '[data-loc]', b => { loc = b.dataset.loc; lai1(1); });
    on(host, 'click', '[data-trang]', b => lai1(+b.dataset.trang)); on(host, 'change', '[name=moi]', s => { moi = +s.value; lai1(1); });
    await tai(1);
  }
})();
