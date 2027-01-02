'use strict';
/* Phần vẽ chung của màn Kiểm tra dữ liệu: trong từng dự án (kiem-so.js) và ở Trung tâm (trung_tam/web/js/kiem-so.js).
   KS.man(el, q, n): n = { id, lay(), chay(), dong(p, trang, bo), bo(p, khoa, ly_do), boLai(p, khoa), ngoai(p) }
   Riêng Trung tâm thêm: tieu (tên màn), tren(het, d, loc) thay hai hàng ô và tấm ở đầu, duoi(d) cuối màn, nhan(p, d) chữ cạnh tên phép, viec(p, d) hiện khi mở phép. Có tren thì q.tt lọc danh sách: khop, lech, chua, viec.
   lay() trả { ds, dang, duoc_bo, han_bo, luc }. Mỗi phép: { ma, ten, nhom, muc, tt, so, tien, bo, doi, luc, loi, vi_sao, cach_sua, duong } và nếu ở Trung tâm: { da, ten_da }.
   tt: dat, co, chua_nguon, hong. Hai loại sau so = null, không bao giờ hiện thành 0.
   Riêng phép so giữa các nơi ở Trung tâm có thêm tt cho: mới thấy lệch, đang chờ đồng bộ; số dòng ở p.cho, không nằm trong p.so */
const KS = {
  NHOM: { khop: 'Giữa các nơi', tien: 'Tiền và đơn', kho: 'Kho và giá', khach: 'Khách và chăm sóc', pos: 'Đồng bộ POS', qc: 'Quảng cáo', ns: 'Nhân sự, lương', quyen: 'Phân quyền', cau_hinh: 'Cấu hình thiếu', dung: 'Chưa ai dùng' },
  NGAN: { khach: 'Khách hàng', ns: 'Nhân sự', cau_hinh: 'Cấu hình' }, /* tên ngắn trên ô lọc */
  HINH: { khop: 'hai_ben', tien: 'tien', kho: 'kho', khach: 'khach', pos: 'hai_chieu', qc: 'loa', ns: 'nguoi', quyen: 'khoa', cau_hinh: 'caidat', dung: 'dong_ho' },
  MAU: { nguy: 'do', canh: 'vang', goi_y: 'xanh' }, /* màu ô nhóm và ô hình của phép: theo việc nặng nhất ở đó */
  MUC: [['nguy', 'Cần xử lý ngay', 'xau'], ['canh', 'Cần chú ý', 'chu-y'], ['goi_y', 'Gợi ý', 'moi']],
  mo: new Map(), /* phép đang mở: khóa -> { trang, bo }. Giữ lại khi màn tự làm mới */
  khoa: p => (p.da || '') + ':' + p.ma,
  xep: ds => [...ds].sort((a, b) => (b.tien || 0) - (a.tien || 0) || (b.so || 0) - (a.so || 0)),
  cong: (ds, k) => ds.reduce((t, p) => t + (p[k] || 0), 0),
  /* Chỉ hiện đường dẫn khi người xem vào được màn đó */
  vaoDuoc: d => !!d && App.duocVao(d.slice(1).split('?')[0]),

  /* Mức nặng nhất trong một nhóm phép */
  nang: ds => KS.MUC.find(([m]) => ds.some(p => p.muc === m))?.[0],
  tienGon: n => n ? BD.tienGon(n) : '',

  /* Hàng ô nhóm có vấn đề, nhóm nặng nhất đứng trước. Trên sáu ô thì chia hai hàng */
  oNhom(co, chonN) {
    const ds = Object.keys(KS.NHOM).map(k => [k, co.filter(p => p.nhom === k)]).filter(([k, l]) => l.length || k === chonN), bac = l => { const i = KS.MUC.findIndex(([m]) => m === KS.nang(l)); return i < 0 ? 9 : i; };
    if (!ds.length) return '';
    ds.sort((a, b) => bac(a[1]) - bac(b[1]) || KS.cong(b[1], 'tien') - KS.cong(a[1], 'tien') || KS.cong(b[1], 'so') - KS.cong(a[1], 'so'));
    const phu = l => [`${fmt.so(l.length)} phép`, KS.tienGon(KS.cong(l, 'tien'))].filter(Boolean).join(', '), o1 = (khoa, ten, l, icon_, mau) => ({ khoa, ten, so: KS.cong(l, 'so'), phu: phu(l), icon: icon_, mau });
    const o_ = [o1('', 'Tất cả', co, 'dich', 'xam'), ...ds.map(([k, l]) => o1(k, KS.NGAN[k] || KS.NHOM[k], l, KS.HINH[k], KS.MAU[KS.nang(l)] || 'xam'))];
    return html`<div class="${o_.length > 6 ? `ks-hai-hang ks-n${Math.ceil(o_.length / 2)}` : ''}">${Tam.nhom({ thuoc: 'data-nhom', dang: chonN, nhan: 'Nhóm phép kiểm, số lớn là số dòng cần xem', ds: o_ })}</div>`;
  },

  /* Hàng tấm: tiền liên quan, nằm ở nhóm nào, việc nào vừa tăng */
  tam(co, ds, chonN) {
    if (!co.length) return '';
    const tien = KS.cong(ds, 'tien'), dong = l => fmt.so(KS.cong(l, 'so')), muc = m => ds.filter(p => p.muc === m), nhom = Object.keys(KS.NHOM).map(k => ({ khoa: k, ten: KS.NGAN[k] || KS.NHOM[k], so: KS.cong(co.filter(p => p.nhom === k), 'tien') })).filter(x => x.so > 0).sort((a, b) => b.so - a.so);
    const tang = ds.filter(p => p.doi > 0).sort((a, b) => b.doi - a.doi).slice(0, 4), max = Math.max(...tang.map(p => p.doi));
    return Tam.luoi([
      Tam.tien({ icon: tien ? 'tien' : 'dich', ten: tien ? 'Số tiền liên quan' : 'Số dòng cần xem', so: tien ? fmt.tien(tien) : dong(ds), phu: tien ? 'Đơn dính hai phép được cộng hai lần' : '', duoi: [[dong(muc('nguy')), 'dòng xử lý ngay'], [dong(muc('canh')), 'dòng cần chú ý'], [fmt.so(ds.length), 'phép có vấn đề']] }),
      nhom.length > 1 ? Tam.dai({ icon: 'bieudo', ten: 'Tiền nằm ở nhóm nào', thuoc: 'data-nhom', dang: chonN, ds: nhom.map((x, i) => ({ ...x, chu: BD.tienGon(x.so), mau: Tam.MAU[i] })) }) : '',
      tang.length ? Tam.the({ icon: 'canh', ten: 'Vừa tăng', phu: 'so với hôm trước' }, html`<div class="ks-tang-ds">${tang.map(p => html`<button type="button" data-toi="${KS.khoa(p)}"><span>${p.ten}${p.ten_da ? html` <small>${p.ten_da}</small>` : ''}</span><b class="so">+${fmt.so(p.doi)}</b><i style="width:${(p.doi / max * 100).toFixed(1)}%"></i></button>`)}</div>`) : '',
    ]);
  },

  dauPhep(p, max, nhan = '') {
    const mo = KS.mo.has(KS.khoa(p));
    return html`<button type="button" class="ks-dau" data-phep="${KS.khoa(p)}" aria-expanded="${String(mo)}">
      <i class="ks-hinh ks-${p.muc}">${icon(KS.HINH[p.nhom] || 'dich')}</i><span class="ks-ten"><b>${p.ten}</b><small>${p.ten_da ? html`<i class="ks-da">${p.ten_da}</i>` : ''}${KS.NHOM[p.nhom] || ''}${p.doi ? html`, <em class="${p.doi > 0 ? 'ks-tang' : 'ks-giam'}">${p.doi > 0 ? 'thêm' : 'bớt'} ${fmt.so(Math.abs(p.doi))} so với hôm trước</em>` : ''}${nhan}</small></span>
      <span class="ks-so so"><b>${fmt.so(p.tt === 'cho' ? p.cho : p.so)}</b><small>${p.tien ? fmt.tien(p.tien) : 'dòng'}</small>${p.tien && max ? html`<i class="ks-vach ks-${p.muc}" aria-hidden="true"><i style="width:${(p.tien / max * 100).toFixed(1)}%"></i></i>` : ''}</span>${icon('xuong')}</button>`;
  },

  bang(p, d, st, duocBo) {
    const coTien = d.ds.some(r => r.tien), coChu = d.ds.some(r => r.chu_ten);
    if (!d.ds.length) return trong(st.bo ? 'Không còn dòng nào đang bỏ qua' : 'Không còn dòng nào ở đây');
    return html`<div class="bang the">${phanTrang({ tong: d.tong, trang: d.trang, moi: d.moi_trang, coTrang: [d.moi_trang] })}<table>
      <thead><tr><th>Chỗ cần xem</th>${coChu ? html`<th>Phụ trách</th>` : ''}${coTien ? html`<th class="phai-chu">Số tiền</th>` : ''}<th>${st.bo ? 'Lý do bỏ qua' : 'Thấy từ'}</th><th><span class="an-chu">Việc làm được</span></th></tr></thead>
      <tbody>${d.ds.map(r => html`<tr><td class="dau-the ks-cho"><b>${r.ten}</b>${r.ct ? html`<small>${r.ct}</small>` : ''}${r.cho ? html`<small>Đang chờ đồng bộ, chưa tính là sai</small>` : ''}</td>
        ${coChu ? html`<td data-nhan="Phụ trách">${r.chu_ten || 'Chưa có ai'}</td>` : ''}${coTien ? html`<td class="phai-chu so" data-nhan="Số tiền">${r.tien ? fmt.tien(r.tien) : '–'}</td>` : ''}
        ${st.bo ? html`<td class="ca-dong ks-cho" data-nhan="Lý do bỏ qua">${r.bo_ly_do}<small>${[r.bo_boi, `tới ${fmt.ngay(r.bo_den)}`].filter(Boolean).join(', ')}</small></td>` : html`<td class="so" data-nhan="Thấy từ">${fmt.ngay(r.lan_dau)}</td>`}
        <td class="ca-dong"><div class="nhom-nut ks-nut">${KS.vaoDuoc(r.duong) ? html`<a class="nut be" href="${r.duong}">Mở để sửa</a>` : ''}${!duocBo ? '' : st.bo ? html`<button type="button" class="nut be" data-bo-lai="${r.khoa}">Báo lại</button>` : html`<button type="button" class="nut be phu" data-bo="${r.khoa}">Đúng là vậy</button>`}</div></td></tr>`)}</tbody></table></div>`;
  },

  async man(el, q, n) {
    let d = await n.lay(), het = [];
    const di = them => App.diToi(n.id, Object.fromEntries(Object.entries({ ...q, ma: '', ...them }).filter(([, v]) => v)));
    if (q.ma) { const p = d.ds.find(x => x.ma === q.ma && (!q.da || (x.da || 'tt') === q.da) && (x.tt === 'co' || x.tt === 'cho')); if (p && !KS.mo.has(KS.khoa(p))) KS.mo.set(KS.khoa(p), { trang: 1, bo: false }); }
    ve(el, html`<div class="ks"></div>`);
    const goc = $('.ks', el), tim = k => het.find(p => KS.khoa(p) === k), cua = b => tim(b.closest('[data-khoi]').dataset.khoi);

    /* Phần mở ra của một phép: việc cần làm, rồi các dòng. Phép của dự án khác thì chỉ có lối sang dự án */
    const veThan = async p => {
      const k = KS.khoa(p), st = KS.mo.get(k), h = $(`[data-khoi="${CSS.escape(k)}"] .ks-than`, goc); if (!h || !st) return;
      const ngoai = n.ngoai?.(p), dau = html`${n.viec?.(p, d) || ''}${p.vi_sao || p.cach_sua ? html`<div class="ks-lam"><p>${p.vi_sao || ''}</p>${p.cach_sua ? html`<p><b>Cách sửa:</b> ${p.cach_sua}</p>` : ''}</div>` : ''}`;
      if (ngoai != null) return ve(h, html`${dau}${ngoai ? html`<a class="nut" href="${ngoai}">Xem ${fmt.so(p.so)} dòng ở ${p.ten_da}</a>` : html`<p class="mo">Bạn chưa được mở dự án này nên chỉ thấy số tổng.</p>`}`);
      if (!h.childElementCount) ve(h, html`${dau}<p class="mo" aria-busy="true">Đang lấy các dòng</p>`);
      try {
        const r = await n.dong(p, st.trang, st.bo); if (!h.isConnected || KS.mo.get(k) !== st) return;
        ve(h, html`${dau}${p.con_nua ? html`<p class="nhac vang">Có ${fmt.so(p.so)} dòng, ở đây giữ ${fmt.so(r.tong)} dòng đầu. Sửa bớt rồi bấm Kiểm lại để thấy phần còn lại.</p>` : ''}
          ${p.bo ? html`<div class="tab ks-tab" role="group" aria-label="Loại dòng"><button type="button" data-xem="" aria-pressed="${String(!st.bo)}">Cần xem ${dem(p.so)}</button><button type="button" data-xem="1" aria-pressed="${String(st.bo)}">Đang bỏ qua ${dem(p.bo)}</button></div>` : ''}${KS.bang(p, r, st, d.duoc_bo)}`);
      } catch (e) { if (h.isConnected) ve(h, html`${dau}<p class="nhac do">${e.message}</p>`); }
    };

    const ve1 = () => {
      het = d.ds.filter(p => !q.da || (p.da || 'tt') === q.da);
      const co = het.filter(p => p.tt === 'co'), nhom = Object.keys(KS.NHOM).filter(k => het.some(p => p.nhom === k)), chonN = nhom.includes(q.nhom) ? q.nhom : '', ds = chonN ? het.filter(p => p.nhom === chonN) : het;
      const cua = tt => ds.filter(p => p.tt === tt && p.luc !== ''), chua = ds.filter(p => p.luc === ''), dat = cua('dat'), hong = cua('hong'), nguon = cua('chua_nguon'), cho = cua('cho');
      const dang = d.dang, coDs = ds.filter(p => p.tt === 'co'), max = Math.max(0, ...coDs.map(p => p.tien || 0));
      const veHong = l => l.length ? html`<section class="khoi ks-khoi"><div class="ks-tieu"><h2>${fmt.so(l.length)} phép bị hỏng, chưa biết đúng hay sai</h2></div>${l.map(p => html`<div class="ks-yen"><span class="ks-ten"><b>${p.ten}</b><small>${p.ten_da ? html`<i class="ks-da">${p.ten_da}</i>` : ''}${p.loi || 'Chưa kiểm được, xem lý do trong dự án'}</small></span><span class="tt xau">Kiểm hỏng</span></div>`)}</section>` : '';
      const loc = n.tren ? q.tt : '', hien = k => !loc || loc === k;
      const daKiem = het.some(p => p.luc !== '');
      ve(goc, html`<div class="dau"><div><h1>${n.tieu || 'Kiểm tra dữ liệu'}</h1><p>${dang ? 'Đang kiểm lại, số sẽ tự cập nhật' : d.luc ? `Kiểm gần nhất ${fmt.gio(d.luc)}` : 'Chưa kiểm lần nào'}</p></div>
          ${d.duoc_bo ? html`<button type="button" class="nut chinh" data-chay ${dang ? 'disabled' : ''}>${icon('lap')}<span>${dang ? `Đang kiểm ${dang.tong ? `${dang.xong}/${dang.tong}` : ''}` : 'Kiểm lại'}</span></button>` : ''}</div>
        ${n.tren ? n.tren(ds, d, { ...q, nhom: chonN }) : daKiem ? html`${KS.oNhom(co, chonN)}${KS.tam(co, coDs, chonN)}` : ''}
        ${!hien('lech') ? '' : KS.MUC.map(([m, ten, lop]) => { const l = KS.xep(ds.filter(p => p.tt === 'co' && p.muc === m)); return l.length ? html`<section class="khoi ks-khoi"><div class="ks-tieu"><h2>${ten}</h2><span class="tt ${lop}">${fmt.so(l.length)} phép</span></div>
          ${l.map(p => html`<div class="ks-phep" data-khoi="${KS.khoa(p)}">${KS.dauPhep(p, max, n.nhan?.(p, d))}<div class="ks-than" ${KS.mo.has(KS.khoa(p)) ? '' : 'hidden'}></div></div>`)}</section>` : ''; })}
        ${hien('chua') && cho.length ? html`<section class="khoi ks-khoi"><div class="ks-tieu"><h2>Đang chờ đồng bộ</h2><span class="tt chu-y">${fmt.so(cho.length)} phép</span></div>${cho.map(p => html`<div class="ks-phep" data-khoi="${KS.khoa(p)}">${KS.dauPhep(p, 0, n.nhan?.(p, d))}<div class="ks-than" ${KS.mo.has(KS.khoa(p)) ? '' : 'hidden'}></div></div>`)}</section>` : ''}
        ${hien('lech') && daKiem && !ds.some(p => p.tt === 'co') && (dat.length || loc) ? html`<section class="khoi">${trong('Không thấy chỗ nào bất thường', hong.length || nguon.length || cho.length ? 'Chỉ tính các phép đã kiểm được. Xem thêm phần chưa kiểm được bên dưới.' : '')}</section>` : ''}
        ${hien('chua') ? veHong(hong) : ''}
        ${hien('chua') && chua.length ? html`<section class="khoi">${trong(`${fmt.so(chua.length)} phép chưa kiểm lần nào`, d.duoc_bo ? 'Bấm Kiểm lại để chạy ngay, hoặc chờ lượt tự chạy sau 3 giờ sáng.' : 'CRM tự kiểm sau 3 giờ sáng mỗi ngày.')}${loc ? html`<ul class="ks-ds">${chua.map(p => html`<li>${p.ten} <small>${p.ten_da || ''}</small></li>`)}</ul>` : ''}</section>` : ''}
        ${hien('chua') && nguon.length ? html`<details class="khoi ks-dat" ${loc ? 'open' : ''}><summary><span class="tt">${fmt.so(nguon.length)} phép chưa có nguồn số để kiểm</span>${icon('xuong')}</summary><ul>${nguon.map(p => html`<li>${p.ten} <small>${[p.ten_da, p.loi || 'Chưa nối nơi có số này'].filter(Boolean).join(', ')}</small></li>`)}</ul></details>` : ''}
        ${hien('khop') && dat.length ? html`<details class="khoi ks-dat" ${loc ? 'open' : ''}><summary><span class="tt tot">${fmt.so(dat.length)} phép đạt</span>${icon('xuong')}</summary><ul>${dat.map(p => html`<li>${p.ten}${p.ten_da ? html` <small>${p.ten_da}</small>` : ''}${p.bo ? html` <small>đang bỏ qua ${fmt.so(p.bo)} dòng</small> ${p.da ? '' : html`<button type="button" class="nut be phu" data-xem-bo="${KS.khoa(p)}">Xem</button>`}` : ''}</li>`)}</ul></details>` : ''}
        ${n.duoi?.(d, q) || ''}`);
      het.filter(p => (p.tt === 'co' || p.tt === 'cho') && KS.mo.has(KS.khoa(p))).forEach(veThan);
    };
    const tai = async () => { const m = await n.lay(); if (goc.isConnected) { d = m; ve1(); } };
    const theoDoi = async () => { while (d.dang && goc.isConnected) { await new Promise(r => setTimeout(r, 1500)); if (!goc.isConnected) return; try { await tai(); } catch { return; } } };
    ve1(); theoDoi();

    on(goc, 'click', '[data-phep]', b => {
      const k = b.dataset.phep, h = b.nextElementSibling, mo = !KS.mo.has(k);
      if (mo) KS.mo.set(k, { trang: 1, bo: false }); else KS.mo.delete(k);
      b.setAttribute('aria-expanded', String(mo)); h.hidden = !mo; if (mo) veThan(tim(k));
    });
    on(goc, 'click', '[data-nhom]', b => di({ nhom: b.dataset.nhom === q.nhom ? '' : b.dataset.nhom }));
    on(goc, 'click', '[data-tt]', b => di({ tt: b.dataset.tt === q.tt ? '' : b.dataset.tt }));
    on(goc, 'click', '[data-bo-loc]', () => di({ tt: '', da: '', nhom: '' }));
    on(goc, 'click', '[data-da]', b => di({ da: b.dataset.da === q.da ? '' : b.dataset.da }));
    on(goc, 'click', '[data-toi]', b => { const h = $(`[data-khoi="${CSS.escape(b.dataset.toi)}"]`, goc), n1 = h && $('.ks-dau', h); if (!n1) return; if (n1.getAttribute('aria-expanded') !== 'true') n1.click(); h.scrollIntoView({ block: 'center', behavior: 'smooth' }); });
    on(goc, 'click', '.phan-trang [data-trang]', b => { const p = cua(b); KS.mo.set(KS.khoa(p), { ...KS.mo.get(KS.khoa(p)), trang: +b.dataset.trang }); veThan(p); });
    on(goc, 'click', '[data-xem]', b => { const p = cua(b); KS.mo.set(KS.khoa(p), { trang: 1, bo: !!b.dataset.xem }); veThan(p); });
    on(goc, 'click', '[data-chay]', b => App.lam(b, async () => { await n.chay(); await tai(); theoDoi(); }));
    const boLai = (b, p) => App.lam(b, async () => { await n.boLai(p, b.dataset.boLai); await tai(); }, 'Dòng này sẽ được báo lại');
    on(goc, 'click', '[data-bo-lai]', b => boLai(b, cua(b)));
    /* Phép đã đạt vì mọi dòng đều được bỏ qua: vẫn xem và gỡ được */
    on(goc, 'click', '[data-xem-bo]', async b => {
      const p = tim(b.dataset.xemBo); let r; if (!await App.lam(b, async () => { r = await n.dong(p, 1, true); })) return;
      const m = App.modal({ tieuDe: p.ten, rong: 'rong', than: html`<div class="ks">${KS.bang(p, r, { bo: true }, d.duoc_bo)}</div>` });
      on(m, 'click', '[data-bo-lai]', async x => { if (await boLai(x, p)) m.close(); });
      on(m, 'click', '.phan-trang [data-trang]', x => App.lam(x, async () => ve($('.ks', m), KS.bang(p, await n.dong(p, +x.dataset.trang, true), { bo: true }, d.duoc_bo))));
    });
    on(goc, 'click', '[data-bo]', b => {
      const p = cua(b);
      App.modal({ tieuDe: 'Đúng là vậy, đừng báo nữa', rong: 'nho', nut: 'Lưu lý do', than: html`<p class="ks-bo"><b>${$('.dau-the b', b.closest('tr')).textContent}</b><br><span class="mo">${p.ten}</span></p>
        ${o('Vì sao đúng', html`<textarea name="ly_do" rows="3" maxlength="300"></textarea>`, { goi: `Có hiệu lực ${d.han_bo || 90} ngày. Số thay đổi thì sẽ báo lại`, bat: true })}`,
        luu: async f => { if (f.ly_do.length < 3) throw new Error('Ghi lý do vì sao dòng này là đúng'); await n.bo(p, b.dataset.bo, f.ly_do); App.toast('Đã ghi lý do, dòng này thôi báo'); await tai(); } });
    });
  },
};
