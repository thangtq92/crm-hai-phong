'use strict';
/* Hai bảng tra của Khách mục tiêu và hộp nhập từ Excel. App.manTraAbm(chỗ vẽ, 'td'|'tc'), App.suaTraAbm(loại, dòng|null), App.nhapAbm() */
(() => {
  const cot = l => Abm.doi(Abm.k()['cot_' + l]), TEN = { td: 'Vai trò', tc: 'Tiêu chuẩn' };
  App.manTraAbm = async (el, loai) => {
    const L = { q: '', trang: 1, moi_trang: 20 }; let d;
    ve(el, html`<div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm trong bảng" aria-label="Tìm" enterkeyhint="search"></div><div data-noi></div>`);
    const noi = $('[data-noi]', el), tai = async () => {
      d = await App.nap(noi, () => api.get('/api/dv/abm/tra', { loai, ...L }));
      veEm(noi, d.ds.length ? html`${phanTrang(d)}<div class="abm-tra">${d.ds.map(r => html`<article class="khoi"><header><h3>${r.ten}</h3>${loai === 'td' ? html`<span class="mk-tt xanh">${Abm.k().vai[r.vai]}</span>` : r.tinh_trang ? html`<span class="mk-tt">${r.tinh_trang}</span>` : ''}${d.sua ? html`<button type="button" class="nut-icon" data-sua-tra="${r.id}" aria-label="Sửa ${r.ten}" title="Sửa">${icon('sua')}</button><button type="button" class="nut-icon" data-bo-tra="${r.id}" aria-label="Bỏ ${r.ten}" title="Bỏ">${icon('xoa')}</button>` : ''}</header><dl class="sx-chu">${cot(loai).filter(([c]) => r[c] && c !== 'tinh_trang').map(([c, t]) => html`<div><dt>${t}</dt><dd class="xuong">${r[c]}</dd></div>`)}</dl></article>`)}</div>`
        : trong(L.q ? 'Không có dòng nào khớp' : 'Bảng còn trống', L.q ? 'Đổi chữ tìm.' : d.sua ? 'Bấm Thêm dòng, hoặc Nhập từ Excel.' : 'Người lập kế hoạch chưa ghi phần này.'));
    };
    const tim = b => d.ds.find(r => r.id === +(b.dataset.suaTra || b.dataset.boTra));
    Mk.ganLoc(el, L, Mk.taiBao(el, noi, tai));
    on(el, 'click', '[data-sua-tra]', b => App.suaTraAbm(loai, tim(b)));
    on(el, 'click', '[data-bo-tra]', async b => { const r = tim(b); if (await App.hoi(`Bỏ "${r.ten}"?`, { nut: 'Bỏ', nguy: true, giaiThich: 'Dòng này không còn hiện ở bảng và ở ngăn chi tiết của khách.' })) await App.lam(null, async () => { await api.post('/api/dv/abm/tra/bo', { loai, id: r.id, updated: r.updated }); await tai(); }, 'Đã bỏ'); });
    await tai();
  };

  App.suaTraAbm = (loai, r = null) => {
    const x = r || {}, ma = Dv.maMoi(), NGAN = { thi_truong: 300, tinh_trang: 120 };
    App.modal({ tieuDe: r ? 'Sửa dòng' : loai === 'td' ? 'Thêm thông điệp' : 'Thêm tiêu chuẩn', than: html`<div class="luoi">${o(TEN[loai], html`<input name="ten" maxlength="300" autocomplete="off" value="${x.ten || ''}">`, { bat: true, ca: loai === 'tc' })}${loai === 'td' ? o('Thuộc vai', chon('vai', Abm.doi(Abm.k().vai), x.vai || 'kt'), { bat: true }) : ''}${cot(loai).map(([c, t]) => o(t, NGAN[c] ? html`<input name="${c}" maxlength="${NGAN[c]}" autocomplete="off" value="${x[c] || ''}">` : html`<textarea name="${c}" rows="3" maxlength="4000">${x[c] || ''}</textarea>`, { ca: !NGAN[c] }))}</div>`,
      luu: async f => { if (!f.ten) throw new Error(`Nhập ${TEN[loai].toLowerCase()}`); await api.post('/api/dv/abm/tra', { loai, ...f, ...(r ? { id: r.id, updated: r.updated } : { ma_gui: ma }) }); App.toast('Đã lưu'); await App.lamMoi(); } });
  };

  /* Nhập: máy chủ đọc tệp và nói trước từng dòng sẽ mới, đổi gì, hay lỗi; bấm nhập thì gửi lại từng loạt để ghi */
  App.nhapAbm = () => {
    const HIEN = 8, ma = Dv.maMoi(); let x = null, luot = 0, lan = 0;
    const nhieu = (ds, ve1) => html`<ul class="dv-gon">${ds.slice(0, HIEN).map(ve1)}</ul>${ds.length > HIEN ? html`<details class="dv-nhap-them"><summary>Xem thêm ${ds.length - HIEN} dòng</summary><ul class="dv-gon">${ds.slice(HIEN).map(ve1)}</ul></details>` : ''}`;
    const NHAN = { moi: ['la', 'Mới'], sua: ['xanh', 'Có thay đổi'], loi: ['cam', 'Không nhập'] };
    const dong = r => html`<li><div><b>${r.v.ten || r.v.ma || 'Không có tên'}</b><small class="mo">Dòng ${r.hang}${r.v.ma ? `, ${r.v.ma}` : ''}</small>${r.loi ? html`<small class="dv-tra">${r.loi}</small>` : ''}${r.doi.map(k => html`<small class="dv-doi"><b>${k.muc}:</b> <s>${k.cu || 'trống'}</s> → ${k.moi || 'trống'}</small>`)}${r.canh.map(c => html`<small class="mo">${c}</small>`)}</div><span class="mk-tt ${NHAN[r.kieu][0]}">${NHAN[r.kieu][1]}</span></li>`;
    const mot = b => { const chep = b.cot.filter(c => !c.muc).map(c => c.ten); return html`<section class="abm-nhap"><h3><label class="cong-tac"><input type="checkbox" data-bang="${b.ma}" ${b.moi || b.sua ? 'checked' : ''}><span>${b.ten}</span></label></h3><div class="dv-nx-so"><span><b class="so">${b.moi}</b> mới</span><span><b class="so">${b.sua}</b> có thay đổi</span><span><b class="so">${b.giu}</b> đã có, giống hệt</span>${b.loi ? html`<span><b class="so">${b.loi}</b> lỗi</span>` : ''}</div>${chep.length ? html`<p class="mo">Cột chưa hiểu${b.ma === 'kh' ? ', chép vào ghi chú của khách mới' : ', không nhập'}: ${chep.join(', ')}.</p>` : ''}${['loi', 'sua', 'moi'].map(k => { const ds = b.dong.filter(r => r.kieu === k); return ds.length ? nhieu(ds, dong) : ''; })}</section>`; };
    App.modal({ tieuDe: 'Nhập khách mục tiêu', rong: 'rong', nut: 'Nhập vào CRM', than: html`<div class="luoi">${o('Tệp Excel hoặc CSV', html`<input type="file" data-tep accept=".xlsx,.csv">`, { ca: true, bat: true, goi: 'Tối đa 500 khách. Tệp có thể gồm ba trang tính: danh sách khách, thông điệp theo vai trò, tiêu chuẩn theo thị trường. Khách khớp theo cột mã nên nhập lại không bị trùng' })}</div><div class="dv-nhap-xem" data-xem></div>`,
      mo: d => on(d, 'change', '[data-tep]', async i => {
        const f = i.files[0], noi = $('[data-xem]', d), l = ++luot; x = null; ve(noi, ''); if (!f) return; ve(noi, html`<p class="mo">Đang đọc tệp</p>`);
        try { const kq = await api.tep('/api/dv/abm/nhap/xem', f); if (l !== luot) return; x = kq; ve(noi, html`${x.bang.some(b => b.sua) ? html`<label class="cong-tac dv-nhap-cn"><input type="checkbox" data-cap-nhat><span>Cập nhật dòng đã có<small class="mo">Đổi theo tệp. Ô trống không xóa gì. Không bật thì dòng có thay đổi được giữ nguyên</small></span></label>` : ''}${x.bang.map(mot)}`); }
        catch (e) { if (l === luot) ve(noi, html`<p class="nhac do">${icon('canh')}<span>${e.message}</span></p>`); }
      }),
      luu: async (f, d) => {
        if (!x) throw new Error('Chọn tệp trước');
        const cn = !!$('[data-cap-nhat]', d)?.checked, viec = x.bang.filter(b => $(`[data-bang="${b.ma}"]`, d).checked).map(b => [b.ma, b.dong.filter(r => r.kieu === 'moi' || cn && r.kieu === 'sua').map(r => r.v)]).filter(v => v[1].length), tong = { moi: 0, cap_nhat: 0 };
        if (!viec.length) throw new Error(x.bang.some(b => b.sua) && !cn ? 'Không có dòng mới. Muốn đổi theo tệp thì bật Cập nhật dòng đã có' : 'Không có dòng nào cần nhập');
        for (const [bang, ds] of viec) for (let i = 0; i < ds.length; i += x.loat) { const r = await api.post('/api/dv/abm/nhap', { bang, ds: ds.slice(i, i + x.loat), cap_nhat: cn, ma_gui: `${ma}-${lan++}` }); tong.moi += r.moi; tong.cap_nhat += r.cap_nhat; }
        App.toast(`Đã nhập ${tong.moi} dòng mới${tong.cap_nhat ? `, cập nhật ${tong.cap_nhat} dòng` : ''}`); await App.lamMoi();
      } });
  };
})();
