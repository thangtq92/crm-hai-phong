'use strict';
/* Gói và tính năng của khách thuê: bảng gói (tính năng nào có trong gói nào) và phần gói của từng khách. Danh sách tính năng: tinh_nang.py. API: goi_ban.py */
App.GoiThue = (() => {
  const D = '/tt/api/khach-thue/goi', SO = [['so_nguoi', 'Số người dùng', 500], ['so_du_an', 'Số dự án', 50]];
  const nhom = tn => [...new Set(tn.map(t => t.nhom))].map(n => [n, tn.filter(t => t.nhom === n)]);
  /* Bảng lương cần Chấm công: bật cái cần thì bật kèm, tắt cái gốc thì tắt theo */
  const doi = (tn, co, k, bat) => { const s = new Set(co); bat ? s.add(k) : s.delete(k); const can = tn.find(t => t.k === k).can; if (bat && can) s.add(can); if (!bat) for (const t of tn) if (t.can === k) s.delete(t.k); return tn.filter(t => s.has(t.k)).map(t => t.k); };
  const khacNhau = (a, b) => a.length !== b.length || a.some(k => !b.includes(k));

  /* ---------- Phần gói trong hộp Thêm khách, Sửa gói ---------- */
  const o_ = (S, k = {}) => {
    const g = S.goi.find(x => x.ma === k.goi) || S.goi[0];
    return html`<div class="luoi">${o('Lĩnh vực', chon('linh_vuc', S.linh_vuc.map(l => [l.k, l.ten]), k.linh_vuc || 'khac'), { goi: 'Dự án đầu tiên của khách được làm sẵn theo lĩnh vực này' })}
        ${o('Mô hình kinh doanh', chon('mo_hinh', S.mo_hinh.map(m => [m.k, m.ten]), k.mo_hinh || '', { rong: 'Chưa rõ' }), { goi: 'Chỉ để gợi ý phần nên có' })}</div><div class="gy-tam" data-gy></div>
      <div class="luoi">${o('Gói', chon('goi', S.goi.map(x => [x.ma, x.gia ? `${x.ten} · ${x.gia}` : x.ten]), g.ma), { bat: true })}
        ${o('Số người dùng', html`<input name="so_nguoi" type="number" class="so" min="1" max="500" inputmode="numeric" value="${k.so_nguoi || g.so_nguoi}">`, { bat: true, goi: 'Tính tài khoản đang mở' })}
        ${o('Số dự án', html`<input name="so_du_an" type="number" class="so" min="1" max="50" inputmode="numeric" value="${k.so_du_an || g.so_du_an}">`, { bat: true, goi: 'Tính dự án đang bật' })}</div>
      <details class="gtn-rieng" ${k.co_rieng ? 'open' : ''}><summary>Tính năng của khách này <span data-dem></span></summary><div data-tn></div></details>`;
  };
  /* Gắn vào hộp thoại: đổi gói thì số người, số dự án, tính năng về đúng mức của gói. Trả hàm lấy phần gửi đi */
  const gan = (d, S, k = {}) => {
    let co = k.tinh_nang || S.goi.find(x => x.ma === $('[name=goi]', d).value).tinh_nang;
    const g = () => S.goi.find(x => x.ma === $('[name=goi]', d).value);
    const veGy = () => ve($('[data-gy]', d), App.GoiY.tam(S, $('[name=linh_vuc]', d).value, $('[name=mo_hinh]', d).value, g(), co));
    const veTn = () => {
      veGy();
      const khac = khacNhau(co, g().tinh_nang);
      $('[data-dem]', d).textContent = `${co.length}/${S.tinh_nang.length}${khac ? ', khác gói' : ', theo gói'}`;
      ve($('[data-tn]', d), html`${khac ? html`<p class="gtn-ve"><span>Đang chỉnh riêng, khác gói ${g().ten}.</span><button type="button" class="nut be" data-ve-goi>Trả về theo gói</button></p>` : html`<p class="mo nho-chu">Bật thêm hoặc tắt bớt cho riêng khách này. Sửa gói về sau vẫn giữ phần chỉnh riêng.</p>`}
        ${nhom(S.tinh_nang).map(([n, ds]) => html`<h4>${n}</h4><div class="gtn-ds">${ds.map(t => html`<label class="cong-tac ${co.includes(t.k) !== g().tinh_nang.includes(t.k) ? 'khac' : ''}"><input type="checkbox" data-t="${t.k}" ${co.includes(t.k) ? 'checked' : ''}><span><b>${t.ten}</b><small>${t.mo_ta}</small></span></label>`)}</div>`)}`);
    };
    const doiGoi = () => { co = g().tinh_nang; for (const [t] of SO) $(`[name=${t}]`, d).value = g()[t]; veTn(); };
    on(d, 'change', '[name=goi]', doiGoi);
    on(d, 'change', '[name=linh_vuc], [name=mo_hinh]', veGy);
    on(d, 'click', '[data-gy-goi]', b => { $('[name=goi]', d).value = b.dataset.gyGoi; doiGoi(); });
    on(d, 'click', '[data-gy-them]', () => { for (const t of App.GoiY.can(S, $('[name=linh_vuc]', d).value, $('[name=mo_hinh]', d).value)) co = doi(S.tinh_nang, co, t.k, true); veTn(); $('.gtn-rieng', d).open = true; });
    on(d, 'change', '[data-t]', i => { co = doi(S.tinh_nang, co, i.dataset.t, i.checked); const k_ = i.dataset.t; veTn(); $(`[data-t="${k_}"]`, d).focus(); });
    on(d, 'click', '[data-ve-goi]', () => { co = g().tinh_nang; veTn(); });
    veTn();
    return () => ({ goi: g().ma, linh_vuc: $('[name=linh_vuc]', d).value, mo_hinh: $('[name=mo_hinh]', d).value, ...Object.fromEntries(SO.map(([t]) => [t, Math.round(+$(`[name=${t}]`, d).value) || 0])), tinh_nang: co });
  };

  /* ---------- Thẻ Gói và tính năng ---------- */
  let G = null, goc = '';
  const doiChua = () => G && JSON.stringify(G.ds) !== goc;
  const veBang = async (el, dau) => {
    const R = await api.get(D); if (!doiChua()) { G = R; goc = JSON.stringify(R.ds); }
    let xem = 0;
    const ve_ = () => {
      const ds = G.ds, dm = doiChua();
      ve(el, html`${dau}<section class="khoi gtn" style="--n:${ds.length}"><div class="gtn-tren"><p class="mo">Tích ô để tính năng có trong gói. Khách, đơn hàng, việc, lịch, sản phẩm, nhân viên, nhập và tải dữ liệu thì gói nào cũng có.</p>
          <div class="nhom-nut">${ds.length < G.toi_da ? html`<button type="button" class="nut" data-them-goi>${icon('them')}Thêm gói</button>` : ''}${dm ? html`<button type="button" class="nut" data-bo>Bỏ thay đổi</button>` : ''}<button type="button" class="nut chinh" data-luu ${dm ? '' : 'disabled'}>Lưu</button></div></div>
        <div class="tab gtn-chon" role="group" aria-label="Xem gói">${ds.map((g, i) => html`<button type="button" data-xem="${i}" aria-pressed="${String(i === xem)}">${g.ten}</button>`)}</div>
        <div class="gtn-cuon"><table class="gtn-bang"><thead><tr><th scope="col">Tính năng</th>${ds.map((g, i) => html`<th scope="col" class="${i === xem ? 'xem' : ''}"><b>${g.ten}</b><span class="gtn-gia">${g.gia || 'Chưa đặt giá'}</span><small>${g.so_nguoi} người, ${g.so_du_an} dự án</small><small>${g.khach ? `${g.khach} khách đang dùng` : g.ma ? 'Chưa có khách' : 'Gói mới, chưa lưu'}</small><button type="button" class="nut be" data-sua-goi="${i}">Sửa giá, mức</button></th>`)}</tr></thead>
          ${nhom(G.tinh_nang).map(([n, tn]) => html`<tbody><tr class="gtn-nhom"><th colspan="${ds.length + 1}" scope="rowgroup">${n}</th></tr>${tn.map(t => html`<tr><th scope="row"><b>${t.ten}</b><small>${t.mo_ta}</small></th>${ds.map((g, i) => html`<td class="${i === xem ? 'xem' : ''}"><label><input type="checkbox" data-o="${i}" data-t="${t.k}" ${g.tinh_nang.includes(t.k) ? 'checked' : ''} aria-label="${t.ten} trong gói ${g.ten}"></label></td>`)}</tr>`)}</tbody>`)}</table></div></section>`);
    };
    ve_();
    const sua = i => {
      const g = G.ds[i] || { ma: '', ten: '', gia: '', so_nguoi: 5, so_du_an: 2, khach: 0, tinh_nang: [] };
      const d = App.modal({ tieuDe: g.ten || 'Thêm gói', rong: 'nho', nut: 'Xong', than: html`<div class="luoi mot">${o('Tên gói', html`<input name="ten" maxlength="40" autocomplete="off" value="${g.ten}">`, { bat: true })}
          ${o('Giá', html`<input name="gia" maxlength="60" autocomplete="off" value="${g.gia}" placeholder="Ví dụ: 500.000đ một tháng">`, { goi: 'Chỉ để công ty mình xem, khách không thấy' })}
          ${SO.map(([t, ten, max]) => o(ten, html`<input name="${t}" type="number" class="so" min="1" max="${max}" inputmode="numeric" value="${g[t]}">`, { bat: true, goi: t === 'so_nguoi' ? 'Áp cho khách thêm mới. Khách đang dùng giữ số đã thỏa thuận' : '' }))}</div>
          ${g.ma && !g.khach && G.ds.length > 1 ? html`<button type="button" class="nut phu do-chu" data-xoa>Xóa gói này</button>` : ''}`,
        luu: async f => {
          if (f.ten.trim().length < 2) throw new Error('Nhập tên gói');
          for (const [t, ten, max] of SO) { f[t] = Math.round(+f[t]) || 0; if (f[t] < 1 || f[t] > max) throw new Error(`${ten} từ 1 đến ${max}`); }
          Object.assign(g, { ten: f.ten.trim(), gia: f.gia.trim(), so_nguoi: f.so_nguoi, so_du_an: f.so_du_an }); if (!G.ds[i]) { G.ds.push(g); xem = G.ds.length - 1; }
          ve_();
        } });
      on(d, 'click', '[data-xoa]', async b => { if (doiChua()) return App.toast('Lưu hoặc bỏ thay đổi trước', 'loi'); if (await App.hoi(`Xóa gói ${g.ten}?`, { nut: 'Xóa gói', nguy: true })) { const xong = await App.lam(b, async () => { await api.post(D + '/xoa', { ma: g.ma }); return true; }, 'Đã xóa gói'); if (xong) { G = null; d.dong(); App.lamMoi(); } } });
    };
    on(el, 'change', '[data-o]', i => { const g = G.ds[+i.dataset.o], t = i.dataset.t, c = i.dataset.o; g.tinh_nang = doi(G.tinh_nang, g.tinh_nang, t, i.checked); const x = $('.gtn-cuon', el).scrollLeft; ve_(); $('.gtn-cuon', el).scrollLeft = x; $(`[data-o="${c}"][data-t="${t}"]`, el).focus({ preventScroll: true }); });
    on(el, 'click', '[data-xem]', b => { xem = +b.dataset.xem; ve_(); });
    on(el, 'click', '[data-sua-goi]', b => sua(+b.dataset.suaGoi));
    on(el, 'click', '[data-them-goi]', () => sua(-1));
    on(el, 'click', '[data-bo]', () => { G = { ...G, ds: JSON.parse(goc) }; xem = 0; ve_(); });
    on(el, 'click', '[data-luu]', async b => {
      const cu = JSON.parse(goc), dung = G.ds.filter(g => { const c = cu.find(x => x.ma === g.ma); return g.khach && c && (c.ten !== g.ten || c.so_du_an !== g.so_du_an || khacNhau(c.tinh_nang, g.tinh_nang)); }), n = dung.reduce((t, g) => t + g.khach, 0);
      if (n && !await App.hoi(`Áp dụng cho ${n} khách đang dùng?`, { nut: 'Lưu và áp dụng', giaiThich: `Gói ${dung.map(g => g.ten).join(', ')} đang có khách. Phần mềm của họ mở lại trong vài giây để đổi menu. Dữ liệu của tính năng bị tắt vẫn giữ, bật lại là thấy.` })) return;
      const r = await App.lam(b, () => api.post(D + '/luu', { ds: G.ds.map(({ ma, ten, gia, so_nguoi, so_du_an, tinh_nang }) => ({ ma, ten, gia, so_nguoi, so_du_an, tinh_nang })) }), n ? `Đã lưu, đang áp dụng cho ${n} khách` : 'Đã lưu');
      if (r) { G = null; App.lamMoi(); }
    });
  };
  addEventListener('beforeunload', e => { if (doiChua()) e.preventDefault(); });
  return { o: o_, gan, veBang };
})();
