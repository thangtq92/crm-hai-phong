'use strict';
/* Hoàn hàng: trên là đơn cần gọi cứu ngay, thẻ thứ hai là tỷ lệ hoàn theo ngày gửi hàng (chỉ quản lý và marketing) */
(() => {
  const KQ = ['Đã gọi, giao lại', 'Khách không nhận', 'Không nghe máy'];
  const pt = n => Number(n || 0).toLocaleString('vi-VN', { maximumFractionDigits: 2 }) + '%';
  const muc = n => n >= 15 ? 'do' : n >= 10 ? 'cam' : n >= 5 ? 'vang' : '';
  const theTyLe = d => !d.don ? html`<span class="mo">–</span>` : d.mau_nho ? html`<span class="mo">${pt(d.pt)}</span>` : html`<span class="hh-pt ${muc(d.pt)}">${pt(d.pt)}</span>`;

  /* ---- Cần gọi cứu ---- */
  const nguoi = d => d.khach ? html`<button type="button" class="hh-ten" data-khach="${d.khach.id}">${d.khach.name}</button>` : d.ten ? html`<b>${d.ten}</b>` : html`<span class="mo">Chưa dò ra khách</span>`;
  const hinhNguoi = d => d.khach ? ddKhach(d.khach) : d.ten ? chuDau(d.ten) : '';
  const aiGhi = d => d.cuu_luc ? `${d.cuu_ten || 'Không rõ'}, ${fmt.gio(d.cuu_luc)}` : '';
  const oAi = d => d.cuu_luc ? MS.oNguoi(d.cuu_boi ? ddNV(d.cuu_boi) : '', aiGhi(d)) : '';
  const oKetQua = d => !App.co('khach') || !App.co('ghi')
    ? html`${d.cuu_tt ? html`<b>${d.cuu_tt}</b><small>${aiGhi(d)}</small>` : html`<span class="mo">Chưa gọi</span>`}`
    : html`<div class="tab" role="group" aria-label="Kết quả gọi">${KQ.map(k => html`<button type="button" data-kq="${k}" aria-pressed="${String(d.cuu_tt === k)}">${k}</button>`)}</div>
      <div class="hh-ghi"><input data-ghi value="${d.cuu_ghi}" maxlength="500" placeholder="Ghi chú: hẹn giao lại, lý do…" aria-label="Ghi chú cuộc gọi" autocomplete="off"><small class="mo" data-ai aria-live="polite">${oAi(d)}</small></div>`;
  const xong = d => d.cuu_tt && d.cuu_tt !== 'Không nghe máy';
  const bangCuu = ds => html`<table><thead><tr>${!App.co('khach') ? '' : html`<th>Khách</th>`}<th>Hàng</th><th>Tỉnh</th><th class="phai-chu">Thu hộ</th><th>Tình trạng</th><th>Kết quả gọi</th></tr></thead>
      <tbody>${ds.map(d => html`<tr data-vd="${d.ma_vd}" class="${xong(d) ? 'hh-xong' : ''}">
        ${!App.co('khach') ? '' : html`<td class="dau-the"><span class="ms-ma">${hinhNguoi(d)}<span>${nguoi(d)}${d.sdt ? html`<button type="button" class="hh-sdt so" data-chep="${d.sdt}" title="Bấm để chép số">${fmt.sdt(d.sdt)}</button>` : ''}</span></span></td>`}
        <td class="hh-hang" data-nhan="Hàng">${MS.oMa(d.ma || ' ', html`${d.noi_dung || d.ma || 'Chưa rõ'}<small class="so">${d.ma_vd}</small>`)}</td><td data-nhan="Tỉnh">${d.tinh || '–'}</td><td class="phai-chu so" data-nhan="Thu hộ"><b>${fmt.tien(d.cod)}</b></td>
        <td data-nhan="Tình trạng"><span class="tt ${/chuyển hoàn/i.test(d.tt) ? 'xau' : 'chu-y'}">${d.tt}</span><small class="so">Gửi ${fmt.ngay(d.ngay)}</small></td><td class="hh-kq ca-dong">${oKetQua(d)}</td></tr>`)}</tbody></table>`;

  /* ---- Tỷ lệ hoàn ---- */
  const THEO = [['ma', 'Theo mã', 'Mã'], ['page', 'Theo Page', 'Page'], ['tk', 'Theo tài khoản', 'Tài khoản'], ['tinh', 'Theo tỉnh', 'Tỉnh']];
  const bangTyLe = (k, cot, ds) => html`<div class="hh-cuon"><table class="hh-bang"><thead><tr><th>${cot}</th><th class="phai-chu">Đơn</th><th class="phai-chu">Giá trị hàng</th><th class="phai-chu">Tiền hoàn</th><th class="phai-chu">Tỷ lệ hoàn</th></tr></thead>
    <tbody>${ds.map(d => html`<tr><td>${k === 'ma' && d.khoa !== 'Chưa rõ' ? MS.oMa(d.khoa) : d.khoa}${d.mau_nho ? html` <span class="hh-nho">mẫu nhỏ</span>` : ''}</td><td class="phai-chu so">${fmt.so(d.don)}</td><td class="phai-chu so">${fmt.tien(d.cod)}</td><td class="phai-chu so">${fmt.tien(d.chenh)}</td><td class="phai-chu so">${theTyLe(d)}</td></tr>`)}</tbody></table></div>`;
  const phanTyLe = d => {
    const t = d.tong, tongTT = d.theo_tt.reduce((a, x) => a + x.so, 0);
    if (!t.don) return html`<section class="khoi">${trong(tongTT ? `${fmt.so(tongTT)} đơn gửi trong khoảng này chưa có kết quả` : 'Khoảng này chưa có vận đơn', d.moi_nhat ? `Đơn cần vài ngày mới biết giao được hay hoàn. Ngày gửi gần nhất đã có kết quả là ${fmt.ngay(d.moi_nhat)}.` : 'Bấm Nạp vận đơn, chọn tệp xuất từ phần mềm vận chuyển.', d.moi_nhat ? MS.nutXem(d.moi_nhat <= homNay() ? d.moi_nhat : '') : '')}</section>`;
    const so = [['Tỷ lệ hoàn', theTyLe(t), t.mau_nho ? 'Mẫu nhỏ, chưa kết luận được' : 'Tiền hoàn chia giá trị hàng'], ['Đơn đã có kết quả', fmt.so(t.don), `${fmt.so(t.dang_di)} đơn đang đi, chưa tính`], ['Đơn hoàn', fmt.so(t.bom + t.tra_het), `${fmt.so(t.bom)} chuyển hoàn, ${fmt.so(t.tra_het)} mở xem rồi trả hết`],
      ['Giá trị hàng', fmt.tien(t.cod), 'Tiền thu hộ của đơn đã có kết quả'], ['Tiền hoàn', fmt.tien(t.chenh), 'Đơn chuyển hoàn tính thực thu 0đ']];
    return html`<dl class="hh-so">${so.map(([ten, n, nho]) => html`<div><dt>${ten}</dt><dd><b class="so">${n}</b><small>${nho}</small></dd></div>`)}</dl>
      <p class="hh-chu mo">Đơn hoàn gồm: đơn chuyển hoàn (đăng ký, đang chuyển, đã ký nhận) và đơn giao thành công nhưng khách trả lại hết, chỉ thu tối đa 30.000đ.${t.doi ? ` Không tính ${fmt.so(t.doi)} đơn đổi, thu hàng về.` : ''}${t.mot_phan ? ` ${fmt.so(t.mot_phan)} đơn khách chỉ nhận một phần, bớt ${fmt.tien(t.tra_bot)}, không tính là hoàn.` : ''}</p>
      <p class="hh-chu mo">Màu tỷ lệ hoàn: <span class="hh-pt vang">từ 5%</span> <span class="hh-pt cam">từ 10%</span> <span class="hh-pt do">từ 15%</span> Dưới 5 đơn là mẫu nhỏ, không tô màu.</p>
      <div class="hh-luoi">${THEO.map(([k, ten]) => html`<section class="khoi"><h2>${ten} ${dem(d['theo_' + k].length)}</h2><div data-theo="${k}">${d['theo_' + k].length ? '' : html`<p class="mo">Chưa có số liệu.</p>`}</div></section>`)}</div>
      <section class="khoi hh-tt"><h2>Tình trạng vận đơn</h2><ul>${d.theo_tt.map(x => html`<li>${x.ten} ${dem(x.so)}</li>`)}</ul></section>`;
  };

  /* ---- Nạp tệp vận đơn: chọn tệp, xem trước, rồi mới ghi ---- */
  const xemTep = m => html`<dl class="hh-so hh-nap">${[['Đơn trong tệp', fmt.so(m.so), `${fmt.ngay(m.tu)} đến ${fmt.ngay(m.den)}`], ['Đơn mới', fmt.so(m.moi), 'CRM chưa có'], ['Đổi trạng thái, số tiền', fmt.so(m.doi), `${fmt.so(m.giu)} đơn giữ nguyên`],
      ['Tỷ lệ hoàn của tệp', pt(m.hoan.pt), `${fmt.so(m.hoan.so)} đơn hoàn trên ${fmt.so(m.hoan.don)}`]].map(([ten, n, nho]) => html`<div><dt>${ten}</dt><dd><b class="so">${n}</b><small>${nho}</small></dd></div>`)}</dl>
    <ul class="hh-ttt">${m.tt.map(x => html`<li>${x.ten} ${dem(x.so)}</li>`)}</ul>
    ${m.co_khach != null ? html`<p class="mo">${fmt.so(m.co_khach)} đơn có số điện thoại trùng khách trong CRM, sẽ nối vào hồ sơ khách đó.</p>` : ''}
    ${m.canh_bao.map(c => html`<p class="nhac vang">${icon('canh')}<span>${c}</span></p>`)}`;
  function napVD(xong) {
    let tep = null, luot = 0;
    App.modal({
      tieuDe: 'Nạp vận đơn', nut: 'Nạp vào CRM',
      than: html`<label class="nap-tha"><input type="file" accept=".xlsx" class="bc-an" aria-label="Chọn tệp vận đơn">${icon('len')}<b data-ten>Chọn tệp vận đơn (.xlsx)</b><span class="mo">Tệp xuất từ phần mềm vận chuyển, để nguyên không cần sửa. Nạp lại không bị nhân đôi.</span></label><div class="hh-xem" aria-live="polite"></div>`,
      mo: d => on(d, 'change', 'input[type=file]', async i => {
        const f = i.files[0], h = $('.hh-xem', d), l = ++luot; tep = null;
        if (!f) return;
        $('[data-ten]', d).textContent = f.name;
        if (!/\.xlsx$/i.test(f.name)) return ve(h, html`<p class="nhac do" role="alert">${icon('canh')}<span>Tệp này không phải .xlsx.</span></p>`);
        if (f.size > 12e6) return ve(h, html`<p class="nhac do" role="alert">${icon('canh')}<span>Tệp lớn hơn 12 MB. Xuất ít ngày hơn rồi thử lại.</span></p>`);
        ve(h, html`<p class="mo" role="status">Đang đọc tệp…</p>`);
        try { const m = await api.upload('/api/nap_vd/xem', f); if (l === luot) { tep = f; ve(h, xemTep(m)); } }
        catch (e) { if (l === luot) ve(h, html`<p class="nhac do" role="alert">${icon('canh')}<span>${e.message}</span></p>`); }
      }),
      luu: async () => {
        if (!tep) throw new Error('Chọn tệp vận đơn trước');
        const m = await api.upload('/api/nap_vd/luu', tep);
        App.toast(`Đã nạp ${fmt.so(m.so)} đơn: ${fmt.so(m.moi)} mới, ${fmt.so(m.doi)} đổi`);
        xong();
      },
    });
  }

  if (App.pages['pos-hoan']) App.pages['pos-hoan'].ten = 'Hoàn theo POS Cake'; /* khỏi lẫn với màn Hoàn hàng theo vận đơn */
  App.page('hoan-hang', {
    thanhKhach: true, ten: 'Hoàn hàng', icon: 'hoan', nhom: 'Khách và đơn', quyen: ['ms_hoan'],
    async render(el, q) {
      const coTyLe = App.co('ms_hoan_ty_le'), tyLe = coTyLe && q.the === 'ty-le', st = {};
      const dau = html`<div class="dau"><h1>Hoàn hàng</h1>${App.co('ms_nap') ? html`<button type="button" class="nut" data-nap-vd>${icon('len')}Nạp vận đơn</button>` : ''}${coTyLe ? html`<div class="tab" role="group" aria-label="Phần xem"><button type="button" data-the="" aria-pressed="${String(!tyLe)}">Cần gọi ngay</button><button type="button" data-the="ty-le" aria-pressed="${String(tyLe)}">Tỷ lệ hoàn</button></div>` : ''}</div>`;
      on(el, 'click', '[data-nap-vd]', () => napVD(() => App.lamMoi()));
      on(el, 'click', '[data-the]', b => App.diToi('hoan-hang', b.dataset.the ? { the: b.dataset.the } : {}));

      if (tyLe) {
        [st.ky, st.tu, st.den] = ky.doc(q);
        ve(el, html`${dau}${thanhKy(st.ky, st.tu, st.den)}<p class="mo hh-chu">Tính theo ngày gửi hàng.</p><div class="hh-than" data-than></div>`);
        const than = $('.hh-than', el);
        let luot = 0;
        const tai = async () => {
          const l = ++luot;
          try {
            const d = await App.nap(than, () => api.get('/api/hoan/tong', { tu: st.tu, den: st.den })); if (l !== luot) return;
            ve(than, phanTyLe(d));
            for (const [k, , cot] of THEO) { const h = $(`[data-theo="${k}"]`, than); if (h && d['theo_' + k].length) App.chiaTrang(h, d['theo_' + k], x => bangTyLe(k, cot, x)); }
          } catch (e) { if (l === luot) ve(than, html`<section class="khoi">${trong('Chưa tải được tỷ lệ hoàn', e.message, html`<button type="button" class="nut" data-lai>Thử lại</button>`)}</section>`); }
        };
        const doi = r => { Object.assign(st, r); datKy(el, st.ky, st.tu, st.den); MS.ghiQ('hoan-hang', { the: 'ty-le', ...ky.q(st.ky, st.tu, st.den) }); tai(); };
        ganKy(el, doi); MS.ganXem(el, doi); on(el, 'click', '[data-lai]', tai);
        return tai();
      }

      const cuu = await api.get('/api/hoan/can_cuu'), ds = new Map(cuu.ds.map(d => [d.ma_vd, d]));
      const demChu = () => {
        const con = cuu.ds.filter(d => !xong(d)), tien = con.reduce((a, d) => a + d.cod, 0);
        return con.length ? `${fmt.so(con.length)} đơn cần gọi, ${fmt.tien(tien)} thu hộ.` : cuu.ds.length ? 'Đã gọi hết đơn cần cứu.' : '';
      };
      ve(el, html`${dau}<p class="mo hh-chu"><b data-dem aria-live="polite">${demChu()}</b> Đơn đang chuyển hoàn hoặc giao lỗi, gửi trong ${cuu.so_ngay} ngày gần nhất.</p>
        ${cuu.ds.length ? html`<div class="bang the hh-cuu" data-cuu></div>` : html`<section class="khoi">${trong('Không có đơn nào cần gọi cứu', 'Khi hãng vận chuyển báo chuyển hoàn hoặc giao lỗi, đơn sẽ hiện ở đây.')}</section>`}`);
      if (cuu.ds.length) App.chiaTrang($('[data-cuu]', el), cuu.ds, bangCuu);

      on(el, 'click', '[data-khach]', b => App.moKhach(+b.dataset.khach));
      on(el, 'click', '[data-chep]', b => App.chep(b.dataset.chep));

      /* Lưu lần lượt theo từng dòng: rời ô ghi chú rồi bấm kết quả thì hai lần lưu không vượt nhau */
      const hang = new Map();
      const luu = (tr, doi) => {
        const d = ds.get(tr.dataset.vd), viec = (hang.get(d.ma_vd) || Promise.resolve()).then(async () => {
          const moi = { cuu_tt: d.cuu_tt, cuu_ghi: d.cuu_ghi, ...doi() };
          if (moi.cuu_tt === d.cuu_tt && moi.cuu_ghi === d.cuu_ghi) return;
          try {
            const r = await api.post('/api/hoan/cuu', { ma_vd: d.ma_vd, ...moi });
            Object.assign(d, { cuu_tt: r.cuu_tt, cuu_ghi: r.cuu_ghi, cuu_ten: r.cuu_ten, cuu_boi: r.cuu_boi, cuu_luc: r.cuu_luc });
            App.toast('Đã lưu');
          } catch (e) { App.toast(e.message, 'loi'); }
          $$('[data-kq]', tr).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.kq === d.cuu_tt)));
          ve($('[data-ai]', tr), oAi(d));
          tr.classList.toggle('hh-xong', !!xong(d));
          $('[data-dem]', el).textContent = demChu();
        });
        hang.set(d.ma_vd, viec);
      };
      const ghi = tr => $('[data-ghi]', tr).value.trim();
      on(el, 'click', '[data-kq]', b => { const tr = b.closest('tr'), bo = b.getAttribute('aria-pressed') === 'true'; luu(tr, () => ({ cuu_tt: bo ? '' : b.dataset.kq, cuu_ghi: ghi(tr) })); });
      on(el, 'change', '[data-ghi]', i => { const tr = i.closest('tr'); luu(tr, () => ({ cuu_ghi: ghi(tr) })); });
    },
  });
})();
