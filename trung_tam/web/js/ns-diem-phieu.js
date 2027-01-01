'use strict';
/* Phiếu điểm một người, mở trong ngăn kéo: xem từng mặt, chỉnh có lý do, nhận xét, trả lời đề nghị, xếp bậc. DG.moPhieu(D, nv) với D là kết quả GET /tt/api/ns/diem */
(() => {
  const nhanXet = P => { const p = P.phieu; return html`${p.nx ? html`<blockquote class="dg-trich"><p class="xuong">${p.nx}</p><small class="mo">${p.nx_ten}, ${fmt.ngay(p.nx_luc.slice(0, 10))}</small></blockquote>` : ''}
      ${p.hoi ? html`<blockquote class="dg-trich hoi"><b>Đề nghị xem lại</b><p class="xuong">${p.hoi}</p>${p.tra ? html`<hr><p class="xuong">${p.tra}</p><small class="mo">${p.tra_ten}, ${fmt.ngay(p.tra_luc.slice(0, 10))}</small>` : html`<small class="mo">Chờ quản lý trả lời</small>`}</blockquote>` : ''}`; };
  DG.nhanXet = nhanXet;
  const nutChinh = (P, k) => P.cham && (k.tay || k.may != null) ? html`<button type="button" class="nut be" data-chinh="${k.ma}">${k.tay ? 'Chấm' : 'Chỉnh'}</button>` : '';
  const than = (D, P) => html`<div class="dg-pd">${NS.nguoi(P.nv)}${DG.huy(P.bac.bac, D.bac[P.bac.bac - 1].ten)}</div>
    <div class="dg-pd2">${DG.vong(P.tong, P.hang ? `Hạng ${P.hang}/${P.so_hang}` : 'Chưa xếp hạng')}<div><p>${DG.loai(D, P.xep)}</p><p class="mo nho-chu">${P.chot ? `Đã chốt ${fmt.ngay(P.chot.slice(0, 10))}` : 'Tạm tính, chưa chốt'}</p>${P.du ? '' : html`<p class="mo nho-chu">Mới có số của ${P.phan}% trọng số, cần 60%.</p>`}</div></div>
    <ul class="dg-ds">${P.tc.map(k => DG.tieuChi(k, nutChinh(P, k)))}</ul>
    <h3>Nhận xét</h3>${nhanXet(P)}
    ${P.viet ? html`<div class="dg-o" data-nx><textarea name="nd" rows="4" maxlength="1000" aria-label="Nhận xét cho ${P.nv.ten}">${P.phieu.nx || P.nhap}</textarea><div><small class="mo">${P.phieu.nx ? 'Sửa rồi gửi lại, người này được báo.' : 'CRM viết nháp từ điểm. Bạn sửa rồi gửi, người này mới thấy.'}</small><button type="button" class="nut chinh">Gửi nhận xét</button></div></div>` : ''}
    ${P.viet && P.phieu.hoi && !P.phieu.tra ? html`<div class="dg-o" data-tra><textarea name="nd" rows="3" maxlength="1000" placeholder="Trả lời đề nghị xem lại" aria-label="Trả lời đề nghị"></textarea><div><span></span><button type="button" class="nut chinh">Trả lời</button></div></div>` : ''}
    <h3>Bậc</h3><div class="dg-len">${DG.duong(P.len)}</div>
    ${D.chu ? html`<div class="dg-o dg-bac" data-bac>${o('Xếp bậc', chon('bac', D.bac.map((b, i) => [i + 1, `${i + 1}. ${b.ten}`]), P.len?.du ? P.len.bac : P.bac.bac))}${o('Lý do', html`<input name="ly_do" maxlength="300" autocomplete="off">`)}<button type="button" class="nut">Lưu bậc</button></div>` : ''}
    ${P.doi.length ? html`<ul class="dg-su">${P.doi.map(b => html`<li><span class="so">${fmt.ngay(b.tu)}</span> Bậc ${b.bac}, ${D.bac[b.bac - 1]?.ten || ''}${b.ly_do ? `. ${b.ly_do}` : ''}</li>`)}</ul>` : ''}`;

  DG.moPhieu = async (D, nv) => {
    const lay = () => api.get(DG.API + '/phieu', { thang: D.thang, nv });
    let P = await lay(), doi = false;
    const d = App.modal({ tieuDe: `Phiếu điểm ${NS.chuThang(D.thang).toLowerCase()}`, keo: true, rong: 'dg-keo', than: than(D, P) });
    d.addEventListener('close', () => { if (doi) setTimeout(App.lamMoi); });
    const khung = $('.than', d), nap = async () => { doi = true; P = await lay(); const c = khung.scrollTop; ve(khung, than(D, P)); khung.scrollTop = c; };
    const gui = (b, duong, dl, chu) => App.lam(b, async () => { await api.post(DG.API + duong, dl); App.toast(chu); await nap(); });
    on(d, 'click', '[data-chinh]', b => {
      const k = P.tc.find(x => x.ma === b.dataset.chinh), li = b.closest('li'), cu = $('.dg-sua', li); if (cu) { cu.remove(); return; }
      const f = document.createElement('div'); f.className = 'dg-sua';
      ve(f, html`${o(k.tay ? 'Điểm 0 tới 100' : `Cộng hoặc trừ, tới ${P.chinh_toi_da}`, html`<input type="number" name="diem" inputmode="numeric" min="${k.tay ? 0 : -P.chinh_toi_da}" max="${k.tay ? 100 : P.chinh_toi_da}" step="1" value="${k.tay ? k.diem ?? '' : k.sua ?? ''}">`)}${o('Lý do, nhân viên đọc được', html`<input name="ly_do" maxlength="300" autocomplete="off" value="${k.ly_do || ''}">`)}
        <div>${k.sua || k.tay && k.diem != null ? html`<button type="button" class="nut be" data-bo>Bỏ phần này</button>` : ''}<button type="button" class="nut be chinh" data-luu>Lưu</button></div>`);
      li.append(f); $('input', f).focus();
      const luu = (nut, bo) => { const v = $('[name=diem]', f).value; if (!bo && v === '') return App.toast('Nhập số điểm', 'loi'); gui(nut, '/chinh', { thang: D.thang, nv, tc: k.ma, diem: bo ? null : +v, ly_do: $('[name=ly_do]', f).value }, bo ? 'Đã bỏ phần chỉnh' : 'Đã lưu'); };
      on(f, 'click', '[data-luu]', n => luu(n)); on(f, 'click', '[data-bo]', n => luu(n, true));
      f.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); luu($('[data-luu]', f)); } });
    });
    /* Ngăn kéo đã là một form nên mỗi ô dưới đây là một khối, nút tự bắt theo khối */
    on(d, 'click', '.dg-o button', (b, e) => {
      e.preventDefault(); const f = b.closest('.dg-o'), v = n => $(`[name=${n}]`, f).value;
      if ('nx' in f.dataset) gui(b, '/nhan-xet', { thang: D.thang, nv, nd: v('nd') }, 'Đã gửi nhận xét');
      else if ('tra' in f.dataset) gui(b, '/tra', { thang: D.thang, nv, nd: v('nd') }, 'Đã trả lời');
      else gui(b, '/bac', { nv, bac: +v('bac'), ly_do: v('ly_do') }, 'Đã lưu bậc');
    });
  };
})();
