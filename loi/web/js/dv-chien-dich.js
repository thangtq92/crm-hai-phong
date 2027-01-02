'use strict';
/* Chiến dịch: mục tiêu, kênh, thời gian, chỉ số cần đạt, ngân sách. Ngân sách chỉ người lập kế hoạch thấy (máy chủ không gửi cho người khác) */
(() => {
  const TT = ['Chuẩn bị', 'Đang chạy', 'Tạm dừng', 'Kết thúc'], MAU = ['xam', 'la', 'cam', 'xanh'];
  const nhan = c => html`<span class="mk-tt ${MAU[c.tt]}">${TT[c.tt]}</span>`;
  const kpi1 = k => { const pt = k.muc && k.thuc != null ? k.thuc / k.muc * 100 : 0; return html`<li><span>${k.ten}</span><b class="so">${k.thuc == null ? '–' : fmt.so(k.thuc)}<small>/ ${k.muc == null ? 'chưa đặt' : fmt.so(k.muc)}</small></b>${Mk.thanh(pt, k.muc && k.thuc != null ? pt >= 100 ? 'la' : 'xanh' : 'xam')}</li>`; };
  const tien = c => !('ngan_sach' in c) ? '' : c.ngan_sach == null && c.da_chi == null ? html`<p class="mk-tien mo">Chưa nhập ngân sách</p>` : html`<p class="mk-tien">${icon('tien')}<span>Đã chi <b class="so">${c.da_chi == null ? 'chưa nhập' : fmt.tien(c.da_chi)}</b>${c.ngan_sach ? html` trên <span class="so">${fmt.tien(c.ngan_sach)}</span>` : ''}</span>${c.ngan_sach && c.da_chi != null ? html`<em class="so ${c.da_chi > c.ngan_sach ? 'qua-han' : ''}">${fmt.pt(c.da_chi, c.ngan_sach)}</em>` : ''}</p>`;
  const the = c => html`<article class="tm-the mk-cd m-${c.muc_do}" data-mo="${c.id}"><header><div class="mk-kenhs">${c.kenh.map(Mk.o1)}</div>${nhan(c)}</header>
    <button type="button" class="dv-ten">${c.ten}</button>${c.muc_tieu ? html`<p class="mo mk-2dong">${c.muc_tieu}</p>` : ''}
    <div class="mk-tg"><span>${Mk.khoang(c.tu, c.den)}</span>${c.thoi_gian != null && c.tt < 3 ? html`<small class="so">${c.tt === 1 ? `đã qua ${c.thoi_gian}%` : ''}</small>` : ''}${Mk.thanh(c.tt === 3 ? 100 : c.tt === 0 ? 0 : c.thoi_gian, 'xam')}</div>
    ${c.kpi.length ? html`<ul class="mk-kpi">${c.kpi.slice(0, 3).map(kpi1)}</ul>` : html`<p class="mo">Chưa đặt chỉ số cần đạt.</p>`}
    ${c.ly_do ? html`<p class="mk-lydo ${c.muc_do}"><i></i>${c.ly_do}</p>` : ''}${tien(c)}
    <footer>${Mk.nguoi(c.lam_id, 'Chưa có người phụ trách')}<span class="so" title="Hạng mục đã xong">${icon('viec')}${c.hm_xong}/${c.hm}</span><span class="so" title="Bài đã đăng">${icon('lich')}${c.bai_dang}/${c.bai}</span></footer></article>`;

  App.page('chien-dich', {
    ten: 'Chiến dịch', icon: 'loa',
    async render(el, q) {
      const L = { q: '', tt: q.tt || 'mo', kenh: '', tg: DvKy.doc('chien-dich', q), trang: 1, moi_trang: 12 }; let d;
      ve(el, html`<div class="dau"><div><h1>Chiến dịch</h1></div>${App.co('hm_giao') ? html`<div class="nhom-nut"><button type="button" class="nut" data-mau>${icon('chep')}Dùng mẫu</button><button type="button" class="nut chinh" data-them>${icon('them')}Thêm chiến dịch</button></div>` : ''}</div>
        <div data-o></div><div data-tien></div><div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm chiến dịch" aria-label="Tìm chiến dịch" enterkeyhint="search">${DvKy.o('chien-dich', L.tg)}${chon('kenh', Object.entries(Mk.KENH).map(([k, v]) => [k, v[0]]), '', { rong: 'Tất cả kênh', nhan: 'Kênh' })}</div>${DvKy.dong('chien-dich')}<div data-ds></div>`);
      const noi = $('[data-ds]', el);
      const tai = async () => {
        d = await App.nap(noi, () => api.get('/api/dv/cd', L)); const s = d.so, t = d.tien; DvKy.cap(el, 'chien-dich', L.tg, 'thời gian chạy');
        veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Trạng thái', ds: [{ khoa: 'mo', ten: 'Còn mở', so: s.tat_ca - s.het, icon: 'dich', mau: 'xanh' }, { khoa: 1, ten: 'Đang chạy', so: s.chay, icon: 'len', mau: 'la' }, { khoa: 0, ten: 'Chuẩn bị', so: s.chuan_bi, icon: 'dong_ho', mau: 'cam' }, { khoa: 2, ten: 'Tạm dừng', so: s.dung, icon: 'khoa', mau: 'xam' }, { khoa: 3, ten: 'Kết thúc', so: s.het, icon: 'xong', mau: 'tim' }] }));
        ve($('[data-tien]', el), t && (t.ngan_sach != null || t.da_chi != null) ? html`<section class="tm-the mk-ns"><div><small>Ngân sách các chiến dịch còn mở</small><b class="so">${t.ngan_sach == null ? 'Chưa nhập' : fmt.tien(t.ngan_sach)}</b></div><div><small>Đã chi</small><b class="so">${t.da_chi == null ? 'Chưa nhập' : fmt.tien(t.da_chi)}</b>${t.chi_ngoai ? html`<small>Trong đó ${fmt.tien(t.chi_ngoai)} ở chiến dịch không có ngân sách</small>` : ''}</div><div class="mk-ns-thanh">${t.ngan_sach ? html`<small><span>Đã dùng ${fmt.pt(t.chi_co_ns, t.ngan_sach)}</span>${t.chua_nhap ? html`<span>${t.chua_nhap} chiến dịch chưa nhập ngân sách</span>` : ''}</small>${Mk.thanh(t.chi_co_ns / t.ngan_sach * 100, t.chi_co_ns > t.ngan_sach ? 'do' : 'la')}` : ''}</div></section>` : '');
        const loc = L.q || L.kenh || L.tg || L.tt !== 'mo';
        veEm(noi, d.ds.length ? html`${d.tong > 12 ? phanTrang({ ...d, coTrang: [12, 24, 48] }) : ''}<div class="mk-luoi">${d.ds.map(the)}</div>` : trong(loc ? 'Không có chiến dịch nào khớp' : 'Chưa có chiến dịch nào', loc ? 'Đổi hoặc bỏ bớt bộ lọc.' : App.co('hm_giao') ? 'Thêm chiến dịch, hoặc bấm Dùng mẫu để lấy kế hoạch có sẵn.' : 'Khi bạn phụ trách chiến dịch hoặc có bài trong đó, chiến dịch hiện ở đây.'));
      };
      Mk.ganLoc(el, L, Mk.taiBao(el, noi, tai));
      on(el, 'click', '[data-mo]', c => App.lam(c, () => mo(+c.dataset.mo)));
      on(el, 'click', '[data-them]', () => sua());
      on(el, 'click', '[data-mau]', b => App.lam(b, () => App.keMau()));
      await tai();
      if (q.mo) setTimeout(() => { history.replaceState(history.state, '', '#chien-dich'); mo(+q.mo); });
    },
  });

  const chiTiet = c => html`<div class="dv-viec">${nhan(c)}${c.ly_do ? Mk.muc(c.muc_do, c.ly_do) : ''}</div>
    <div class="dv-viec">${c.ghi_so ? html`<button type="button" class="nut chinh" data-so>${icon('bieudo')}Cập nhật kết quả</button>` : ''}${c.sua ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button><button type="button" class="nut-icon" data-bo aria-label="Bỏ chiến dịch" title="Bỏ chiến dịch">${icon('xoa')}</button>` : ''}</div>
    ${c.muc_tieu ? html`<p class="xuong">${c.muc_tieu}</p>` : ''}
    <dl class="dv-tin"><div><dt>Thời gian</dt><dd>${Mk.khoang(c.tu, c.den)}</dd></div><div><dt>Phụ trách</dt><dd>${Mk.nguoi(c.lam_id)}</dd></div>${'ngan_sach' in c ? html`<div><dt>Ngân sách</dt><dd class="so">${c.ngan_sach == null ? html`<span class="mo">Chưa nhập</span>` : fmt.tien(c.ngan_sach)}</dd></div><div><dt>Đã chi</dt><dd class="so">${c.da_chi == null ? html`<span class="mo">Chưa nhập</span>` : fmt.tien(c.da_chi)}</dd></div>` : ''}<div><dt>Kênh</dt><dd class="mk-kenhs">${c.kenh.length ? c.kenh.map(Mk.o1) : 'Chưa chọn'}</dd></div></dl>
    <h3>Chỉ số</h3>${c.kpi.length ? html`<ul class="mk-kpi to">${c.kpi.map(kpi1)}</ul>` : html`<p class="mo">Chưa đặt chỉ số. Đặt chỉ số thì mới biết chiến dịch có đạt hay không.</p>`}
    <h3>Hạng mục <small class="mo so">${c.hm_xong}/${c.hm} xong</small></h3>${c.ds_hm.length ? html`<ul class="dv-gon">${c.ds_hm.map(h => html`<li data-hm="${h.id}"><div><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${h.lam_id ? App.tenNV(h.lam_id) : h.lam_ngoai || 'Chưa giao'}${h.han ? `, hạn ${Mk.ngay(h.han)}` : ''}</small></div><span>${Dv.nhan(h)}</span></li>`)}</ul>` : html`<p class="mo">Chưa gắn hạng mục nào. Chọn chiến dịch khi thêm hoặc sửa hạng mục.</p>`}
    <h3>Bài nội dung <small class="mo so">${c.bai_dang}/${c.bai} đã đăng</small>${App.duocVao('lich-noi-dung') && App.co('ghi') ? html`<button type="button" class="nut mk-nho" data-bai-moi>${icon('them')}Thêm bài</button>` : ''}</h3>${c.ds_bai.length ? html`<ul class="dv-gon">${c.ds_bai.map(b => html`<li data-bai="${b.id}"><div class="mk-dong">${Mk.o1(b.kenh)}<div><button type="button" class="dv-ten">${b.ten}</button><small class="mo">${b.ngay ? Mk.ngay(b.ngay) : 'Chưa có ngày'}${b.viet_id ? `, ${App.tenNV(b.viet_id)}` : ''}</small></div></div><span>${Mk.ttBai(b)}</span></li>`)}</ul>` : html`<p class="mo">Chưa có bài nào.</p>`}
    ${c.ghi_chu ? html`<h3>Ghi chú</h3><p class="xuong">${c.ghi_chu}</p>` : ''}${Mk.lichSu(c.lich_su)}`;
  const mo = id => Mk.ngan('/api/dv/cd/mot', id, chiTiet, (d, c, lai) => {
    Mk.ganGhi(d, 'cd', id, lai);
    on(d, 'click', '[data-sua]', () => sua(c(), lai));
    on(d, 'click', '[data-so]', () => ketQua(c(), lai));
    on(d, 'click', '[data-bo]', () => Mk.boMuc(c().ten, '/api/dv/cd/bo', id, 'Hạng mục và bài của chiến dịch vẫn còn, chỉ không gắn vào chiến dịch nữa.', async () => { d.dong(); await App.lamMoi(); }, c().updated));
    on(d, 'click', '[data-hm]', b => App.moHangMuc(+b.dataset.hm));
    on(d, 'click', '[data-bai]', b => App.duocVao('lich-noi-dung') && App.lam(b, () => App.moBai(+b.dataset.bai)));
    on(d, 'click', '[data-bai-moi]', b => App.lam(b, () => App.suaBai(null, { cd_id: id }, lai)));
  });

  const ketQua = (c, sau) => App.modal({ tieuDe: 'Cập nhật kết quả', rong: 'nho', nut: 'Lưu', than: html`<div class="luoi mot"><p class="mo">Nhập số cộng dồn từ đầu chiến dịch tới hôm nay. Chưa có số thì để trống.</p>${c.kpi.map(k => o(`${k.ten}${k.don_vi ? `, ${k.don_vi}` : ''}`, html`<input name="k${k.id}" inputmode="decimal" maxlength="16" autocomplete="off" value="${k.thuc == null ? '' : fmt.so(k.thuc)}">`, { goi: k.muc == null ? 'Chưa đặt mục tiêu' : `Mục tiêu ${fmt.so(k.muc)}` }))}${c.kpi.length ? '' : html`<p>Chiến dịch chưa có chỉ số nào. Bấm Sửa để thêm.</p>`}${c.sua ? o('Đã chi, đồng', html`<input name="da_chi" inputmode="numeric" maxlength="16" autocomplete="off" value="${c.da_chi == null ? '' : fmt.so(c.da_chi)}">`) : ''}</div>`,
    luu: async f => { await api.post('/api/dv/cd/so', { id: c.id, kpi: c.kpi.map(k => ({ id: k.id, thuc: f['k' + k.id] })), ...(c.sua ? { da_chi: f.da_chi } : {}) }); App.toast('Đã lưu'); await sau(); } });

  const dongKpi = (k = {}) => html`<div class="mk-sua-kpi"><input data-k="ten" maxlength="80" autocomplete="off" placeholder="Tên chỉ số" aria-label="Tên chỉ số" value="${k.ten || ''}"><input data-k="don_vi" maxlength="20" autocomplete="off" placeholder="Đơn vị" aria-label="Đơn vị" value="${k.don_vi || ''}"><input data-k="muc" inputmode="decimal" maxlength="16" autocomplete="off" placeholder="Mục tiêu" aria-label="Mục tiêu" value="${k.muc == null ? '' : fmt.so(k.muc)}"><input type="hidden" data-k="thuc" value="${k.thuc ?? ''}"><button type="button" class="nut-icon" data-bo-kpi aria-label="Bỏ chỉ số này">${icon('dong')}</button></div>`;
  const sua = (c = null, sau = () => App.lamMoi()) => {
    const x = c || { kenh: [], kpi: [{}], tt: 0 }, ma = Dv.maMoi(), so = v => v == null ? '' : fmt.so(v);
    App.modal({ tieuDe: c ? 'Sửa chiến dịch' : 'Thêm chiến dịch', nut: c ? 'Lưu' : 'Thêm chiến dịch', than: html`<div class="luoi">${o('Tên chiến dịch', html`<input name="ten" maxlength="160" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}
      ${o('Mục tiêu', html`<textarea name="muc_tieu" rows="2" maxlength="1000">${x.muc_tieu || ''}</textarea>`, { ca: true, goi: 'Xong chiến dịch thì điều gì phải khác đi' })}${Mk.oKenh(x.kenh)}
      ${o('Bắt đầu', oNgay('tu', x.tu))}${o('Kết thúc', oNgay('den', x.den))}${o('Người phụ trách', chon('lam_id', Mk.dsNguoi(x.lam_id), x.lam_id || '', { rong: 'Chưa giao' }))}${o('Trạng thái', chon('tt', TT.map((t, i) => [i, t]), x.tt))}
      <div class="ca" data-kpis><b class="mk-nhan">Chỉ số cần đạt</b><div>${x.kpi.map(dongKpi)}</div><button type="button" class="nut mk-nho" data-them-kpi>${icon('them')}Thêm chỉ số</button></div>
      ${o('Ngân sách kế hoạch, đồng', html`<input name="ngan_sach" inputmode="numeric" maxlength="16" autocomplete="off" value="${so(x.ngan_sach)}">`, { goi: 'Chưa rõ thì để trống. Chỉ người lập kế hoạch thấy' })}${o('Đã chi, đồng', html`<input name="da_chi" inputmode="numeric" maxlength="16" autocomplete="off" value="${so(x.da_chi)}">`)}
      ${o('Ghi chú', html`<textarea name="ghi_chu" rows="2" maxlength="4000">${x.ghi_chu || ''}</textarea>`, { ca: true })}</div>`,
      mo: d => { on(d, 'click', '[data-them-kpi]', () => { const hop = $('[data-kpis] > div', d); if (hop.children.length >= 8) return App.toast('Tối đa 8 chỉ số', 'loi'); const t = document.createElement('div'); ve(t, dongKpi()); hop.append(t.firstElementChild); hop.lastElementChild.querySelector('input').focus(); }); on(d, 'click', '[data-bo-kpi]', b => b.closest('.mk-sua-kpi').remove()); },
      luu: async (f, d) => { const kpi = $$('.mk-sua-kpi', d).map(r => Object.fromEntries($$('[data-k]', r).map(i => [i.dataset.k, i.value.trim()]))); await api.post('/api/dv/cd', { ...f, kpi, ...(c ? { id: c.id, updated: c.updated } : { ma_gui: ma }) }); App.toast(c ? 'Đã lưu' : 'Đã thêm chiến dịch'); await sau(); } });
  };
})();
