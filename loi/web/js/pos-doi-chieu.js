'use strict';
/* Đối chiếu POS: đọc thẳng đơn ở POS Cake rồi so từng đơn với CRM, chỉ ra đúng đơn lệch và lệch chỗ nào */
(() => {
  const G = '/api/pos/doi_chieu', TOI_DA = 31;
  const LOAI = [['thieu_crm', 'Thiếu ở CRM'], ['thieu_pos', 'Thiếu ở POS'], ['tien', 'Khác tiền'], ['tt', 'Khác trạng thái'], ['vd', 'Khác mã vận đơn'], ['mon', 'Khác số món'], ['chua_sang', 'Chưa sang POS'], ['chua_doc', 'Chưa đọc được']];
  const KEM = [['cho', 'Đang chờ đồng bộ'], ['giu', 'Đơn cũ giữ số CRM']];
  const TEN = Object.fromEntries([...LOAI, ...KEM]), coLoai = k => k in TEN;
  const HINH = { '': ['hai_ben', 'xanh'], thieu_crm: ['tai', 'do'], thieu_pos: ['len', 'do'], tien: ['tien', 'cam'], tt: ['xe', 'tim'], vd: ['chep', 'troi'], mon: ['hop', 'vang'], chua_sang: ['lap', 'ngoc'], chua_doc: ['canh', 'xam'], cho: ['dong_ho', 'xam'], giu: ['khoa', 'xam'] };
  const RIENG = { xoa: 'đã xóa ở POS trước khi CRM lấy', huy_khong_so: 'đã hủy, không có số điện thoại', bo_qua: 'đã bấm Bỏ qua ở màn Kết nối', truoc_noi: 'lên trước ngày CRM bắt đầu lấy' };
  const don = n => fmt.so(n) + ' đơn', cau = s => String(s || '').trim().replace(/\.+$/, '');

  const chenh = (a, b, dang) => b === a ? html`<span class="mo">0</span>` : html`<b class="pdc-lech">${b > a ? '+' : '-'}${dang(Math.abs(b - a))}</b>`;
  const dongTong = (ten, a, b, dang, con = false) => html`<tr class="${con ? 'con' : ''}"><th scope="row">${ten}</th><td class="phai-chu so" data-nhan="POS Cake">${dang(a)}</td><td class="phai-chu so" data-nhan="CRM">${dang(b)}</td><td class="phai-chu so" data-nhan="Chênh lệch">${chenh(a, b, dang)}</td></tr>`;
  const bangTong = ({ pos: p, crm: c }) => html`<div class="bang pdc-tong"><table><thead><tr><th>Mục</th><th class="phai-chu">POS Cake</th><th class="phai-chu">CRM</th><th class="phai-chu">Chênh lệch</th></tr></thead><tbody>
    ${dongTong('Số đơn', p.so_don, c.so_don, fmt.so)}${Object.keys({ ...p.tt, ...c.tt }).filter(t => p.tt[t] || c.tt[t]).map(t => dongTong(t === 'Giao thành công' ? 'Đã giao' : t, p.tt[t] || 0, c.tt[t] || 0, fmt.so, true))}
    ${dongTong('Tổng tiền đơn', p.tien, c.tien, fmt.tien)}${dongTong('Phí giao', p.ship, c.ship, fmt.tien)}${dongTong('Tiền đã giao thành công', p.giao_tien, c.giao_tien, fmt.tien)}${dongTong('Tổng số món', p.so_mon, c.so_mon, fmt.so)}</tbody></table></div>`;

  const bangNgay = ds => html`<div class="bang the"><table><thead><tr><th>Ngày</th><th class="phai-chu">Đơn POS</th><th class="phai-chu">Đơn CRM</th><th class="phai-chu">Tiền POS</th><th class="phai-chu">Tiền CRM</th><th>Kết quả</th></tr></thead><tbody>${ds.map(r => html`<tr>
    <td class="dau-the so">${fmt.ngay(r.ngay)}</td><td class="phai-chu so" data-nhan="Đơn POS">${fmt.so(r.pos.so_don)}</td><td class="phai-chu so" data-nhan="Đơn CRM">${fmt.so(r.crm.so_don)}</td>
    <td class="phai-chu so" data-nhan="Tiền POS">${fmt.tien(r.pos.tien)}</td><td class="phai-chu so" data-nhan="Tiền CRM">${fmt.tien(r.crm.tien)}</td>
    <td class="goc-the">${r.lech ? html`<span class="tt xau">${don(r.lech)} lệch</span>` : r.pos.so_don === r.crm.so_don && r.pos.tien === r.crm.tien ? html`<span class="tt tot">Khớp</span>` : html`<span class="tt chu-y">Đang chờ hoặc giữ số cũ</span>`}</td></tr>`)}</tbody></table></div>`;

  /* Một phía của đơn: ô nào khác thì in đậm */
  const phia = (b, kia, khac) => {
    if (!b) return html`<span class="pdc-khong">Không có</span>`;
    if (b.tt === 'Chưa đọc được') return 'Có đơn, chưa đọc được';
    const o1 = (k, t, khop = false) => khac.includes(k) && !khop ? html`<mark>${t}</mark>` : t;
    return html`<span class="so">${o1('tien', fmt.tien(b.tong), b.tong === kia?.tong)}</span> ${o1('tt', b.tt === 'Giao thành công' ? 'Đã giao' : b.tt)}
      <small class="so">${o1('mon', fmt.so(b.so_mon) + ' món')}, ${o1('tien', 'phí giao ' + fmt.tien(b.ship), b.ship === kia?.ship)}</small><small class="so">${b.ma_vd ? o1('vd', 'Mã vận đơn ' + b.ma_vd) : o1('vd', 'Chưa có mã vận đơn')}</small>`;
  };
  const mau = k => k === 'cho' ? 'dang' : k === 'giu' ? '' : k === 'chua_sang' || k === 'chua_doc' ? 'chu-y' : 'xau';
  const bangLech = (d, lay) => html`<table><thead><tr><th>Đơn</th><th>Lệch gì</th><th>Ở POS Cake</th><th>Trong CRM</th>${lay ? html`<th><span class="an-chu">Việc</span></th>` : ''}</tr></thead><tbody>${d.ds.map(r => html`<tr>
    <td class="dau-the">${r.id ? App.duocVao('don') ? html`<a class="so" href="#don?ky=het&amp;q=${r.id}">#${r.id}</a>` : html`<b class="so">#${r.id}</b>` : html`<b>Chưa có ở CRM</b>`}<small class="so">${r.ma_pos ? `POS Cake: ${r.ma_pos}` : 'Chưa có ở POS Cake'}</small><small class="so">${fmt.ngay(r.ngay)}</small></td>
    <td class="ca-dong pdc-loai">${r.loai.map(k => html`<span class="tt ${mau(k)}">${TEN[k]}</span> `)}${r.ly_do ? html`<p>${cau(r.ly_do)}.</p>` : ''}</td>
    <td class="pdc-phia" data-nhan="Ở POS Cake">${phia(r.pos, r.crm, r.khac)}</td><td class="pdc-phia" data-nhan="Trong CRM">${phia(r.crm, r.pos, r.khac)}</td>
    ${lay ? html`<td class="ca-dong">${r.lay ? html`<button type="button" class="nut be" data-lay="${r.id}">${icon('tai')}Lấy bản POS về</button>` : ''}</td>` : ''}</tr>`)}</tbody></table>`;

  App.page('pos-doi-chieu', {
    ten: 'Đối chiếu POS', icon: 'hai_ben', nhom: 'Số liệu', kem: ['xem_het'],
    get quyen() { return App.co('xem_het') ? ['bc_hieu_qua'] : []; }, /* cần cả hai quyền */
    render(el, q) {
      const [k, tu, den] = ky.doc(q), S = { ky: k, tu, den, loai: coLoai(q.loai) ? q.loai : '', trang: +q.trang || 1, moi: soDong() };
      let d = null, luot = 0;
      ve(el, html`<div class="pdc"><div class="dau"><div><h1>Đối chiếu POS</h1><p data-luc>So từng đơn ở POS Cake với CRM</p></div><button type="button" class="nut" data-doc-lai>${icon('lap')}Đọc lại</button></div>
        ${thanhKy(k, tu, den)}<div data-than>${App.xuong()}</div></div>`);
      const than = $('[data-than]', el), nutLai = $('[data-doc-lai]', el);

      const ghiDuong = () => {
        const p = new URLSearchParams(Object.entries({ ...ky.q(S.ky, S.tu, S.den), loai: S.loai, trang: S.trang > 1 ? S.trang : '' }).filter(([, v]) => v)), h = '#pos-doi-chieu?' + p;
        if (el.isConnected && location.hash.startsWith('#pos-doi-chieu') && h !== location.hash) history.replaceState(history.state, '', h);
      };

      /* ---------- Kết luận trên cùng ---------- */
      const ketLuan = () => {
        const { cho, giu } = d.dem, t = d.tong, kem = [cho && `${don(cho)} vừa đổi đang chờ đồng bộ`, giu && `${don(giu)} cũ giữ số riêng của CRM`].filter(Boolean).join(', ');
        if (!t.pos.so_don && !t.crm.so_don) return html`<div class="pdc-kl">${icon('lich')}<div><b>Khoảng ngày này chưa có đơn nào</b><span>${ky.chu(d.tu, d.den)}</span></div></div>`;
        const tong = Math.max(t.pos.so_don, t.crm.so_don), khop = Math.max(0, tong - d.so_lech);
        if (d.so_lech) return html`<div class="pdc-kl xau" role="status">${Tam.vong({ pt: khop / tong * 100, so: Math.floor(khop / tong * 100) + '%', chu: 'khớp', mau: '#1c9a6c' })}<div><b>${don(d.so_lech)} lệch trong ${don(tong)}</b><span>Xem từng đơn ở phần Đơn lệch bên dưới${kem ? `. Ngoài ra ${kem}, không tính là lệch` : ''}.</span></div></div>`;
        return html`<div class="pdc-kl tot" role="status">${icon('xong')}<div><b>${kem ? 'Không có đơn lệch' : 'Khớp hoàn toàn'}</b><span>${kem ? `Còn ${kem}.` : `${don(t.pos.so_don)}, ${fmt.tien(t.pos.tien)}, hai bên giống nhau từng đơn.`}</span></div></div>`;
      };
      const ghiChu = () => {
        const r = Object.entries(d.rieng).filter(([, n]) => n), ds = [];
        ds.push(`Ngày tính theo lúc đơn lên ở POS Cake. Tổng tiền, phí giao, số món không tính đơn hủy, đơn hoàn.`);
        if (r.length) ds.push(`POS Cake trả ${don(d.doc)}, trong đó để riêng, không đem so: ${r.map(([i, n]) => `${don(n)} ${RIENG[i]}${i === 'truoc_noi' && d.tu_ngay ? ` (${fmt.ngay(d.tu_ngay)})` : ''}`).join(', ')}.`);
        if (d.thuan.so) ds.push(`${don(d.thuan.so)} chỉ có trong CRM, không thuộc POS Cake (${fmt.tien(d.thuan.tien)}), không tính là lệch.`);
        if (d.khac_ngay) ds.push(`${don(d.khac_ngay)} có ngày ghi trong CRM khác ngày ở POS Cake, nên số theo ngày ở báo cáo khác có thể chênh.`);
        return html`<ul class="pdc-chu mo">${ds.map(t => html`<li>${t}</li>`)}</ul>`;
      };

      const veDs = () => {
        const h = $('[data-ds]', than), cuon = $('.tm-nhom', h)?.scrollLeft || 0; if (!h) return;
        const tab = [...LOAI, ...KEM].filter(([i]) => d.dem[i] || i === S.loai), coLay = d.lay_duoc && d.ds.some(r => r.lay);
        ve(h, html`<div class="khoi-dau">${BD.tieu('Đơn lệch')}</div>${tab.length ? Tam.nhom({ thuoc: 'data-loai', dang: S.loai, nhan: 'Loại lệch', ds: [['', 'Tất cả'], ...tab].map(([i, t]) => ({ khoa: i, ten: t, so: i ? d.dem[i] || 0 : d.so_lech, phu: i ? KEM.some(k => k[0] === i) ? 'không tính là lệch' : '' : 'đơn lệch', icon: HINH[i][0], mau: HINH[i][1] })) }) : ''}
          ${S.loai === 'thieu_crm' && d.ds.length && App.duocVao('ket-noi') ? html`<p class="nhac">${icon('tai')}<span>Đơn thiếu ở CRM: mở <a href="#ket-noi">Kết nối</a>, bấm nút ba chấm rồi chọn Đối chiếu lại 7 ngày để CRM lấy bù.</span></p>` : ''}
          <div class="bang the pdc-bang">${d.ds.length ? html`${phanTrang({ tong: d.tong_ds, trang: d.trang, moi: S.moi })}${bangLech(d, coLay)}` : trong(S.loai ? 'Không có đơn nào thuộc loại này' : 'Không có đơn nào lệch', S.loai ? '' : 'Đơn nào khác nhau giữa hai bên sẽ hiện ở đây.')}</div>`);
        const t = $('.tm-nhom', h); if (t) t.scrollLeft = cuon;
      };
      const veHet = () => {
        $('[data-luc]', el).textContent = `Đọc thẳng từ POS Cake lúc ${fmt.gio(d.luc)}`;
        ve(than, html`${ketLuan()}${d.keo_loi ? html`<p class="nhac vang">${icon('canh')}<span>CRM đang không lấy được đơn từ POS Cake: ${cau(d.keo_loi)}.${App.duocVao('ket-noi') ? html` <a href="#ket-noi">Mở Kết nối</a>` : ''}</span></p>` : ''}
          <section class="khoi"><div class="khoi-dau">${BD.tieu('Tổng hai bên')}<small>${ky.chu(d.tu, d.den)}</small></div>${bangTong(d.tong)}${ghiChu()}</section>
          <section class="pdc-ds" data-ds></section>${d.ngay.length > 1 ? html`<section class="khoi"><div class="khoi-dau">${BD.tieu('Theo ngày')}</div><div data-ngay></div></section>` : ''}`);
        veDs();
        if (d.ngay.length > 1) App.chiaTrang($('[data-ngay]', than), d.ngay, bangNgay);
      };

      /* ---------- Tải: máy chủ đọc POS Cake ở nền, hỏi lại tới khi xong ---------- */
      const goi = lai => api._layMoi(G + '?' + new URLSearchParams({ tu: S.tu, den: S.den, loai: S.loai, trang: S.trang, moi_trang: S.moi, ...(lai ? { lai: 1 } : {}) }));
      const baoDoc = r => ve(than, html`<div class="pdc-doc" role="status"><b>Đang đọc đơn ở POS Cake</b><progress ${r.so_tong ? html`max="${r.so_tong}" value="${r.da_doc}"` : ''}></progress><span class="so mo">${r.so_tong ? `${fmt.so(r.da_doc)} trong ${don(r.so_tong)}` : 'Chờ ít giây'}</span></div>`);
      const tai = async ({ lai = false, chiDs = false } = {}) => {
        const l = ++luot, con = () => l === luot && el.isConnected;
        nutLai.disabled = !chiDs;
        try {
          if (soNgay(S.tu, S.den) >= TOI_DA) throw new Error(`Mỗi lần đối chiếu được tối đa ${TOI_DA} ngày. Chọn khoảng ngắn hơn`);
          let r = await (d && !lai ? App.nap(chiDs ? $('[data-ds]', than) || than : than, () => goi(lai)) : goi(lai)), cho = 400;
          while (con() && r.dang) {
            chiDs = false; nutLai.disabled = true; baoDoc(r);
            await new Promise(x => setTimeout(x, cho)); cho = Math.min(cho + 300, 1500);
            if (con()) r = await goi(false);
          }
          if (!con()) return;
          if (!r.noi) { d = null; return ve(than, html`<div class="khoi">${trong('Chưa nối POS Cake', 'Kết nối đang tắt nên chưa đọc được đơn để so.', App.duocVao('ket-noi') ? html`<a class="nut chinh" href="#ket-noi">Mở Kết nối</a>` : '')}</div>`); }
          d = r; S.trang = r.trang; chiDs ? veDs() : veHet(); ghiDuong();
        } catch (e) {
          if (!con()) return;
          if (chiDs) return App.toast(e.message, 'loi');
          d = null; ve(than, html`<div class="khoi">${trong('Chưa đối chiếu được', e.message, html`<button type="button" class="nut" data-doc-lai>Đọc lại</button>`)}</div>`); ghiDuong();
        } finally { if (l === luot) nutLai.disabled = false; }
      };
      const doiDs = them => { Object.assign(S, { trang: 1 }, them); tai({ chiDs: true }); };

      ganKy(el, r => { Object.assign(S, r, { trang: 1, loai: '' }); datKy(el, S.ky, S.tu, S.den); tai(); });
      on(el, 'click', '[data-doc-lai]', () => tai({ lai: true }));
      on(el, 'click', '[data-loai]', b => doiDs({ loai: b.dataset.loai }));
      on(el, 'click', '.pdc-ds .phan-trang [data-trang]', b => doiDs({ trang: +b.dataset.trang }));
      on(el, 'change', '.pdc-ds .phan-trang [name=moi]', s => doiDs({ moi: +s.value }));
      on(el, 'click', '[data-lay]', async b => {
        const id = +b.dataset.lay;
        if (!await App.hoi(`Lấy bản POS về cho đơn #${id}?`, { nut: 'Lấy bản POS về', nguy: true, giaiThich: 'Đơn trong CRM sẽ đổi theo POS Cake: tiền, trạng thái, mã vận đơn, món, người nhận. Nội dung cũ trong CRM sẽ mất.' })) return;
        let r; if (!await App.lam(b, async () => { r = await api.post('/api/dong-bo/lay', { ids: [id] }, { signal: AbortSignal.timeout(90000) }); })) return;
        if (r.bo_qua?.length) return App.toast(`Chưa lấy được: ${cau(r.bo_qua[0].vi)}`, 'loi');
        App.toast(`Đã lấy bản POS về cho đơn #${id}`); tai({ lai: true });
      });
      setTimeout(tai); /* màn hiện khung trước, số về sau; el phải nằm trong trang rồi mới hỏi */
    },
  });
})();
