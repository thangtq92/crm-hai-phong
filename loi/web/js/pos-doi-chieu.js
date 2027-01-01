'use strict';
/* Đối chiếu POS: đọc thẳng đơn ở POS Cake rồi so từng đơn, từng món với CRM. Bấm số nào ra đúng các đơn tạo nên số đó. Hộp một đơn: pos-dc-don.js */
(() => {
  const G = '/api/pos/doi_chieu', TOI_DA = 31;
  const LOAI = [['thieu_crm', 'Thiếu ở CRM'], ['thieu_pos', 'Thiếu ở POS'], ['tien', 'Khác tiền'], ['tt', 'Khác trạng thái'], ['vd', 'Khác mã vận đơn'], ['mon', 'Khác món hàng'], ['chua_sang', 'Chưa sang POS'], ['chua_doc', 'Chưa đọc được']];
  const KEM = [['cho', 'Đang chờ đồng bộ'], ['giu', 'Đơn cũ giữ số CRM'], ['phu', 'Khác thông tin phụ'], ['luat', 'Khác nhưng đúng luật']];
  const TEN = Object.fromEntries([...LOAI, ...KEM]), LA_KEM = new Set(KEM.map(k => k[0]));
  const HINH = { '': ['hai_ben', 'xanh'], thieu_crm: ['tai', 'do'], thieu_pos: ['len', 'do'], tien: ['tien', 'cam'], tt: ['xe', 'tim'], vd: ['chep', 'troi'], mon: ['hop', 'vang'], chua_sang: ['lap', 'ngoc'], chua_doc: ['canh', 'xam'], cho: ['dong_ho', 'xam'], giu: ['khoa', 'xam'], phu: ['nguoi', 'xam'], luat: ['khoa', 'xam'] };
  const RIENG = { xoa: 'đã xóa ở POS trước khi CRM lấy', huy_khong_so: 'đã hủy, không có số điện thoại', bo_qua: 'đã bấm Bỏ qua ở màn Kết nối', truoc_noi: 'lên trước ngày CRM bắt đầu lấy', thuan: 'chỉ có trong CRM, không thuộc POS Cake', khac_ngay: 'ghi khác ngày giữa hai bên' };
  const XL = { moi: ['Chưa xử lý', 'xau'], dang: ['Đang xử lý', 'dang'], nhan: ['Chấp nhận lệch', ''], khop: ['Đã khớp', 'tot'] };
  const O = { so_don: 'Số đơn', tien: 'Tổng tiền đơn', ship: 'Phí giao', giao_tien: 'Tiền đã giao thành công', so_mon: 'Tổng số món' };
  const LOC = ['loai', 'muc', 'cau', 'o', 'rieng', 'hang', 'ngay'];
  const don = n => fmt.so(n) + ' đơn', cau = s => String(s || '').trim().replace(/\.+$/, ''), tt = t => t === 'Giao thành công' ? 'Đã giao' : t, laTien = o => /tien|ship/.test(o);
  const mauLoai = k => k === 'cho' ? 'dang' : LA_KEM.has(k) ? '' : k === 'chua_sang' || k === 'chua_doc' ? 'chu-y' : 'xau';
  const nhanLoai = r => r.loai.length ? r.loai.map(k => html`<span class="tt ${mauLoai(k)}">${TEN[k]}</span> `) : r.rieng ? html`<span class="tt">Để riêng</span>` : r.luat?.length ? html`<span class="tt">${TEN.luat}</span>` : html`<span class="tt tot">Khớp</span>`;
  const nhanXl = x => x ? html`<span class="tt ${XL[x.tt][1]}">${XL[x.tt][0]}</span>` : '';
  const baoLau = s => { const n = soNgay(s.slice(0, 10), homNay()); return n > 0 ? `lệch ${fmt.so(n)} ngày` : 'lệch từ hôm nay'; };
  const co = (n, dang) => `${n > 0 ? '+' : '-'}${dang(Math.abs(n))}`;
  window.PDC = { G, TEN, XL, nhanLoai, nhanXl, baoLau, tt, cau, co };

  /* ---------- Bảng tổng: bấm một dòng ra các đơn ---------- */
  const bangTong = ({ pos: p, crm: c }, dang) => {
    const d = (o, ten, a, b, f, con) => html`<tr class="${con ? 'con' : ''} ${a === b ? '' : 'khac'}"><th scope="row"><button type="button" data-o="${o}" aria-pressed="${String(dang === o)}">${ten}</button>${a === b ? '' : html`<small class="pdc-lech so">${co(b - a, f)}</small>`}</th><td class="phai-chu so">${f(a)}</td><td class="phai-chu so">${f(b)}</td><td class="phai-chu so">${a === b ? html`<span class="mo">0</span>` : html`<b class="pdc-lech">${co(b - a, f)}</b>`}</td></tr>`;
    return html`<div class="bang pdc-tong"><table><thead><tr><th>Mục</th><th class="phai-chu">POS Cake</th><th class="phai-chu">CRM</th><th class="phai-chu">Chênh lệch</th></tr></thead><tbody>${d('so_don', O.so_don, p.so_don, c.so_don, fmt.so)}
      ${Object.keys({ ...p.tt, ...c.tt }).filter(t => p.tt[t] || c.tt[t]).map(t => d('tt:' + t, tt(t), p.tt[t] || 0, c.tt[t] || 0, fmt.so, true))}${['tien', 'ship', 'giao_tien', 'so_mon'].map(o => d(o, O[o], p[o], c[o], laTien(o) ? fmt.tien : fmt.so))}</tbody></table></div>`;
  };

  /* ---------- Vì sao tổng tiền chênh: từ số POS Cake đi tới số CRM ---------- */
  const cauNoi = (d, dang) => { const max = Math.max(1, ...d.cau.map(x => Math.abs(x.tien))); return html`<section class="khoi"><div class="khoi-dau">${BD.tieu('Vì sao tổng tiền chênh')}</div>
    <div class="pdc-cau"><p><span>Tổng tiền ở POS Cake</span><b class="so">${fmt.tien(d.tong.pos.tien)}</b></p>${d.cau.map(x => html`<button type="button" data-cau="${x.ma}" aria-pressed="${String(dang === x.ma)}"><span>${x.ten}<small>${don(x.so_don)}</small></span><b class="so ${x.tien < 0 ? 'am' : 'duong'}">${x.tien ? co(x.tien, fmt.tien) : '0'}</b><i class="${x.tien < 0 ? 'am' : 'duong'}" style="--r:${(Math.abs(x.tien) / max * 100).toFixed(1)}%"></i></button>`)}
    <p class="cuoi"><span>Tổng tiền ở CRM</span><b class="so">${fmt.tien(d.tong.crm.tien)}</b></p></div></section>`; };

  /* ---------- Lệch ở mục nào ---------- */
  const mucLech = (d, dang) => { const ds = (d.muc || []).filter(m => m.lech || m.luat || m.cho); return ds.length ? html`<section class="khoi"><div class="khoi-dau">${BD.tieu('Lệch ở mục nào')}<button type="button" class="nut phu be" data-xem-muc>Xem cả ${d.muc.length} mục</button></div>
    <div class="pdc-muc">${ds.map(m => html`<button type="button" class="${m.lech && m.nhom !== 'phu' ? 'lech' : ''}" data-muc="${m.ma}" aria-pressed="${String(dang === m.ma)}">${m.ten}<b class="so">${fmt.so(m.lech || m.luat || m.cho)}</b>${m.lech ? '' : html`<small>${m.luat ? 'đúng luật' : 'đang chờ'}</small>`}${m.lech && m.nhom === 'phu' ? html`<small>không tính lệch</small>` : ''}</button>`)}</div></section>` : ''; };
  const hopMuc = d => App.modal({ tieuDe: `Đã so ${d.muc.length} mục ở mỗi đơn`, than: html`<p class="mo">Đếm trên các đơn có ở cả hai bên. Chưa so được là khi một bên không ghi mục đó, hoặc đơn có món chưa ghép mã.</p>
    <div class="bang pdc-bmuc"><table><thead><tr><th>Mục</th><th class="phai-chu">Khớp</th><th class="phai-chu">Lệch</th><th class="phai-chu">Chưa so được</th></tr></thead><tbody>${d.muc.map(m => html`<tr><td>${m.ten}${m.luat ? html`<small class="mo">${don(m.luat)} khác nhưng đúng luật</small>` : ''}${m.cho ? html`<small class="mo">${don(m.cho)} đang chờ đồng bộ</small>` : ''}</td><td class="phai-chu so">${fmt.so(m.khop)}</td><td class="phai-chu so">${m.lech ? html`<b class="pdc-lech">${fmt.so(m.lech)}</b>` : html`<span class="mo">0</span>`}</td><td class="phai-chu so">${m.khong ? fmt.so(m.khong) : html`<span class="mo">0</span>`}</td></tr>`)}</tbody></table></div>
    <p class="nhac pdc-chua">${icon('canh')}<span><b>Chưa so:</b> ${d.chua_so.join(', ')}. Người phụ trách, mã quảng cáo khác nhau thì nêu riêng, không tính là lệch.</span></p>` });

  /* ---------- Dải 30 ngày ---------- */
  const DAI = { khop: 'khớp', lech: 'còn đơn lệch', nhan: 'chỉ còn đơn đã chấp nhận lệch', trong: 'không có đơn', chua: 'chưa so' };
  const dai30 = (ds, tu, den) => ds?.some(x => x.tt !== 'chua') ? html`<section class="khoi"><div class="khoi-dau">${BD.tieu(`${ds.length} ngày gần nhất`)}<small>Tự so lại mỗi đêm</small></div><div class="pdc-dai">${ds.map(x => html`<button type="button" class="${x.tt} ${x.ngay >= tu && x.ngay <= den ? 'dang' : ''}" data-ngay-dai="${x.ngay}" aria-label="${fmt.ngay(x.ngay)}: ${DAI[x.tt]}${x.mo ? `, ${don(x.mo)}` : ''}" title="${fmt.ngay(x.ngay)}: ${DAI[x.tt]}${x.mo ? `, ${don(x.mo)}` : ''}">${x.mo ? html`<b class="so">${x.mo > 99 ? '99+' : x.mo}</b>` : ''}</button>`)}</div>
    <p class="pdc-dai-chu"><span class="so">${fmt.ngayNgan(ds[0].ngay)}</span>${['khop', 'lech', 'nhan', 'chua'].filter(t => ds.some(x => x.tt === t)).map(t => html`<span><i class="${t}"></i>${{ khop: 'Khớp', lech: 'Còn lệch', nhan: 'Đã chấp nhận', chua: 'Chưa so' }[t]}</span>`)}<span class="so">Hôm nay</span></p></section>` : '';

  /* ---------- Bảng theo ngày, theo mã hàng, danh sách đơn ---------- */
  const bangNgay = ds => html`<div class="bang the"><table><thead><tr><th>Ngày</th><th class="phai-chu">Đơn POS</th><th class="phai-chu">Đơn CRM</th><th class="phai-chu">Tiền POS</th><th class="phai-chu">Tiền CRM</th><th>Kết quả</th></tr></thead><tbody>${ds.map(r => html`<tr>
    <td class="dau-the so">${fmt.ngay(r.ngay)}</td><td class="phai-chu so" data-nhan="Đơn POS">${fmt.so(r.pos.so_don)}</td><td class="phai-chu so" data-nhan="Đơn CRM">${fmt.so(r.crm.so_don)}</td>
    <td class="phai-chu so" data-nhan="Tiền POS">${fmt.tien(r.pos.tien)}</td><td class="phai-chu so" data-nhan="Tiền CRM">${fmt.tien(r.crm.tien)}</td>
    <td class="goc-the">${r.lech ? html`<button type="button" class="tt xau pdc-bam" data-ngay="${r.ngay}">${don(r.lech)} lệch</button>` : r.pos.so_don === r.crm.so_don && r.pos.tien === r.crm.tien ? html`<span class="tt tot">Khớp</span>` : html`<span class="tt chu-y">Đang chờ hoặc giữ số cũ</span>`}</td></tr>`)}</tbody></table></div>`;
  const bangHang = h => html`${phanTrang({ tong: h.tong, trang: h.trang, moi: h.moi })}<table><thead><tr><th>Mã hàng</th><th class="phai-chu">Bán ở POS Cake</th><th class="phai-chu">Bán ở CRM</th><th class="phai-chu">Chênh lệch</th><th><span class="an-chu">Việc</span></th></tr></thead><tbody>${h.ds.map(r => html`<tr>
    <td class="dau-the"><b>${r.ma || r.ten}</b>${r.loai ? html` <span class="mo">${r.loai}</span>` : ''}<small class="mo">${r.kieu === 'chua_ghep' ? 'Món chưa ghép mã với CRM' : r.kieu === 'khong_theo' ? 'CRM không theo dõi món này' : r.ma ? r.ten : ''}</small></td>
    <td class="phai-chu so" data-nhan="POS Cake">${fmt.so(r.pos)}</td><td class="phai-chu so" data-nhan="CRM">${fmt.so(r.crm)}</td><td class="phai-chu so goc-the">${r.lech ? html`<b class="pdc-lech">${co(r.lech, fmt.so)}</b>` : html`<span class="mo">0</span>`}</td>
    <td class="ca-dong">${r.don ? html`<button type="button" class="nut be" data-hang="${r.khoa}" data-ten="${[r.ma || r.ten, r.loai].filter(Boolean).join(' ')}">Xem ${don(r.don)}</button>` : ''}</td></tr>`)}</tbody></table>`;
  const phia = (b, kia, khac) => {
    if (!b) return html`<span class="pdc-khong">Không có</span>`;
    if (b.tt === 'Chưa đọc được') return 'Có đơn, chưa đọc được';
    const o1 = (k, t, khop = false) => khac.includes(k) && !khop ? html`<mark>${t}</mark>` : t;
    return html`<span class="so">${o1('tien', fmt.tien(b.tong), b.tong === kia?.tong)}</span><small>${o1('tt', tt(b.tt))}, ${o1('mon', fmt.so(b.so_mon) + ' món')}</small>${khac.includes('vd') ? html`<small class="so">${o1('vd', b.ma_vd || 'Chưa có mã vận đơn')}</small>` : ''}`;
  };
  const bangDon = ds => html`<table><thead><tr><th>Đơn</th><th>Lệch ở đâu</th><th>Ở POS Cake</th><th>Trong CRM</th><th>Xử lý</th></tr></thead><tbody>${ds.map(r => html`<tr>
    <td class="dau-the"><button type="button" class="pdc-mo so" data-don="${r.khoa}">${r.id ? `#${r.id}` : `POS ${r.ma_pos}`}</button><small class="so mo">${r.id && r.ma_pos ? `POS ${r.ma_pos}, ` : ''}${fmt.ngayNgan(r.ngay)}</small></td>
    <td class="ca-dong pdc-loai">${nhanLoai(r)}<p>${cau(r.o_dau || r.ly_do)}.</p></td>
    <td class="pdc-phia" data-nhan="Ở POS Cake">${phia(r.pos, r.crm, r.khac)}</td><td class="pdc-phia" data-nhan="Trong CRM">${phia(r.crm, r.pos, r.khac)}</td>
    <td class="goc-the pdc-xl">${r.xl ? html`${nhanXl(r.xl)}<small class="mo">${r.xl.tt === 'moi' || !r.xl.nguoi ? baoLau(r.xl.lan_dau) : App.tenNV(r.xl.nguoi)}</small>` : ''}</td></tr>`)}</tbody></table>`;

  App.page('pos-doi-chieu', {
    ten: 'Đối chiếu POS', icon: 'hai_ben', nhom: 'Số liệu', kem: ['xem_het'],
    get quyen() { return App.co('xem_het') ? ['bc_hieu_qua'] : []; }, /* cần cả hai quyền */
    render(el, q) {
      const [k, tu, den] = ky.doc(q), S = { ky: k, tu, den, trang: +q.trang || 1, moi: soDong(), xl: q.xl || '', ...Object.fromEntries(LOC.map(i => [i, q[i] || ''])) };
      if (S.loai && !TEN[S.loai]) S.loai = '';
      let d = null, luot = 0, tenLoc = '', H = null;
      ve(el, html`<div class="pdc"><div class="dau"><div><h1>Đối chiếu POS</h1><p data-luc>So từng đơn, từng món ở POS Cake với CRM</p></div>${App.co('xuat_bc') ? html`<button type="button" class="nut" data-xuat hidden>${icon('tai')}Xuất Excel</button>` : ''}<button type="button" class="nut" data-doc-lai>${icon('lap')}Đọc lại</button></div>
        ${thanhKy(k, tu, den, { toiDa: TOI_DA })}<div data-than>${App.xuong()}</div></div>`);
      const than = $('[data-than]', el), nutLai = $('.dau [data-doc-lai]', el), nutXuat = $('[data-xuat]', el), dangLoc = () => LOC.some(i => S[i]) || !!S.xl;
      const thamSo = () => ({ tu: S.tu, den: S.den, xl: S.xl, ...Object.fromEntries(LOC.map(i => [i, S[i]])) }), chuoi = o => new URLSearchParams(Object.entries(o).filter(([, v]) => v !== '' && v != null));
      const ghiDuong = () => {
        const h = '#pos-doi-chieu?' + chuoi({ ...thamSo(), ...ky.q(S.ky, S.tu, S.den), trang: S.trang > 1 ? S.trang : '' });
        if (el.isConnected && location.hash.startsWith('#pos-doi-chieu') && h !== location.hash) history.replaceState(history.state, '', h);
      };

      /* ---------- Kết luận trên cùng ---------- */
      const ketLuan = () => {
        const { cho, giu } = d.dem, t = d.tong, kem = [cho && `${don(cho)} vừa đổi đang chờ đồng bộ`, giu && `${don(giu)} cũ giữ số riêng của CRM`].filter(Boolean).join(', ');
        const so = d.muc ? html`<small>Đã so ${d.muc.length} mục ở mỗi đơn. Chưa so: ${d.chua_so.join(', ')}. <button type="button" class="pdc-chu-nut" data-xem-muc>Xem từng mục</button></small>` : '';
        if (!t.pos.so_don && !t.crm.so_don) return html`<div class="pdc-kl">${icon('lich')}<div><b>Khoảng ngày này chưa có đơn nào</b><span>${ky.chu(d.tu, d.den)}</span></div></div>`;
        const tong = Math.max(t.pos.so_don, t.crm.so_don), khop = Math.max(0, tong - d.so_lech), chenh = t.crm.tien - t.pos.tien, x = d.xl;
        if (d.so_lech) return html`<div class="pdc-kl xau" role="status">${Tam.vong({ pt: khop / tong * 100, so: Math.floor(khop / tong * 100) + '%', chu: 'khớp', mau: '#1c9a6c' })}<div><b>${don(d.so_lech)} lệch trong ${don(tong)}</b><span>${chenh ? `CRM ${chenh < 0 ? 'thiếu' : 'nhiều hơn'} ${fmt.tien(Math.abs(chenh))} so với POS Cake. ` : 'Tổng tiền hai bên bằng nhau. '}${x ? [x.moi && `${fmt.so(x.moi)} chưa xử lý`, x.dang && `${fmt.so(x.dang)} đang xử lý`, x.nhan && `${fmt.so(x.nhan)} đã chấp nhận lệch`].filter(Boolean).join(', ') + '.' : ''}${kem ? ` Ngoài ra ${kem}, không tính là lệch.` : ''}</span>${so}</div></div>`;
        return html`<div class="pdc-kl tot" role="status">${icon('xong')}<div><b>${kem ? 'Không có đơn lệch' : `Khớp cả ${don(t.pos.so_don)}, ${fmt.tien(t.pos.tien)}`}</b>${kem ? html`<span>Còn ${kem}.</span>` : ''}${so}</div></div>`;
      };
      const deRieng = () => {
        const r = Object.entries({ ...d.rieng, thuan: d.thuan.so, khac_ngay: d.khac_ngay }).filter(([, n]) => n), k = d.dem_them || {};
        return html`<section class="pdc-rieng">${r.length || k.phu || k.luat ? html`<p class="mo">Để riêng, không tính là lệch:</p><div class="pdc-muc">${r.map(([i, n]) => html`<button type="button" data-rieng="${i}" aria-pressed="${String(S.rieng === i)}"><b class="so">${fmt.so(n)}</b>${RIENG[i]}${i === 'truoc_noi' && d.tu_ngay ? ` (${fmt.ngay(d.tu_ngay)})` : ''}</button>`)}${['phu', 'luat'].filter(i => k[i]).map(i => html`<button type="button" data-loai="${i}" aria-pressed="${String(S.loai === i)}"><b class="so">${fmt.so(k[i])}</b>${i === 'phu' ? 'khác người phụ trách, quảng cáo' : 'khác nhưng đúng luật'}</button>`)}</div>` : ''}
          <p class="mo">Ngày tính theo lúc đơn lên ở POS Cake. Số đơn đếm mọi đơn, gồm cả đơn hủy, đơn hoàn. Tổng tiền, phí giao, số món không tính đơn hủy, đơn hoàn.</p></section>`;
      };

      /* ---------- Danh sách đơn ---------- */
      const moTaLoc = () => {
        const mucTen = d.muc?.find(m => m.ma === S.muc)?.ten, cauTen = d.cau?.find(c => c.ma === S.cau)?.ten, t = d.tong_loc, f = laTien(S.o) ? fmt.tien : fmt.so;
        const ten = S.o ? `Các đơn tạo nên ${S.o.startsWith('tt:') ? `số đơn ${tt(S.o.slice(3))}` : O[S.o]}` : S.muc ? `Đơn khác ${mucTen || ''}` : S.cau ? cauTen || 'Đơn làm chênh tiền' : S.rieng ? `Đơn ${RIENG[S.rieng] || ''}` : S.hang ? `Đơn có ${tenLoc || S.hang.split('|')[0]}` : S.ngay ? `Đơn lệch ngày ${fmt.ngay(S.ngay)}` : '';
        return ten && html`<p class="pdc-loc"><span><b>${ten}</b>${t ? t.tien != null ? `, cộng lại ${co(t.tien, fmt.tien)}` : `: POS Cake ${f(t.pos)}, CRM ${f(t.crm)}` : ''}</span><button type="button" class="nut be" data-bo-loc>${icon('dong')}Bỏ lọc</button></p>`;
      };
      const veDs = () => {
        const h = $('[data-ds]', than), cuon = $('.tm-nhom', h)?.scrollLeft || 0; if (!h) return;
        h.hidden = !d.so_lech && !dangLoc() && !d.ds.length && !d.dem.cho && !d.dem.giu; if (h.hidden) return ve(h, '');
        const dem = { ...d.dem, ...d.dem_them }, tab = [...LOAI, ...KEM].filter(([i]) => i !== 'luat' && i !== 'phu' && dem[i] || i === S.loai), x = d.xl, coXl = x && x.dang + x.nhan > 0 || S.xl;
        ve(h, html`<div class="khoi-dau">${BD.tieu(dangLoc() && !S.loai && !S.xl ? 'Danh sách đơn' : 'Đơn lệch')}${coXl ? html`<div class="pdc-xl-loc" role="group" aria-label="Tình trạng xử lý">${[['', 'Tất cả'], ['moi', 'Chưa xử lý'], ['dang', 'Đang xử lý'], ['nhan', 'Chấp nhận']].filter(([i]) => !i || x[i] || S.xl === i).map(([i, t]) => html`<button type="button" data-xl="${i}" aria-pressed="${String(S.xl === i || !i && S.xl === 'mo')}">${t}${i ? html` <b class="so">${fmt.so(x[i])}</b>` : ''}</button>`)}</div>` : ''}</div>
          ${tab.length ? Tam.nhom({ thuoc: 'data-loai', dang: LOC.some(i => i !== 'loai' && S[i]) ? '-' : S.loai, nhan: 'Loại lệch', ds: [['', 'Tất cả'], ...tab].map(([i, t]) => ({ khoa: i, ten: t, so: i ? dem[i] || 0 : d.so_lech, phu: i ? LA_KEM.has(i) ? 'không tính là lệch' : '' : 'đơn lệch', icon: HINH[i][0], mau: HINH[i][1] })) }) : ''}${moTaLoc()}
          <div class="bang the pdc-bang">${d.ds.length ? html`${phanTrang({ tong: d.tong_ds, trang: d.trang, moi: S.moi })}${bangDon(d.ds)}` : html`<p class="pdc-rong mo">${dangLoc() ? 'Không có đơn nào ở phần đang chọn.' : 'Không có đơn lệch.'}</p>`}</div>`);
        const t = $('.tm-nhom', h); if (t) t.scrollLeft = cuon;
      };
      /* Đánh dấu số đang chọn mà không vẽ lại cả màn */
      const danhDau = () => { for (const i of ['o', 'cau', 'muc', 'rieng']) $$(`[data-${i}]`, than).forEach(b => b.setAttribute('aria-pressed', String(b.dataset[i] === S[i]))); $$('.pdc-rieng [data-loai]', than).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.loai === S.loai))); };

      const taiHang = async (tat = H?.tat, trang = 1) => {
        const h = $('[data-hang-bang]', than); if (!h) return;
        try { const r = await App.nap(h, () => api.get(`${G}/hang?` + chuoi({ tu: S.tu, den: S.den, trang, moi_trang: S.moi, tat: tat ? 1 : '' }))); if (!h.isConnected) return; H = { ...r, tat, moi: S.moi }; ve(h, r.ds.length ? bangHang(H) : html`<p class="pdc-rong mo">${r.dang ? 'Kết quả đã cũ, bấm Đọc lại.' : 'Không có mã nào lệch.'}</p>`); }
        catch (e) { App.toast(e.message, 'loi'); }
      };
      const veHang = () => { const g = d.hang; if (!g?.so) return '';
        return html`<section class="khoi pdc-hang"><div class="khoi-dau">${BD.tieu('Số bán theo mã hàng')}<small>${g.lech ? `${fmt.so(g.lech)} trong ${fmt.so(g.so)} mã lệch, dễ làm lệch tồn kho` : `Cả ${fmt.so(g.so)} mã bán ra bằng nhau ở hai bên`}</small><button type="button" class="nut phu be" data-hang-het>${`Xem cả ${fmt.so(g.so)} mã`}</button></div><div class="bang the" data-hang-bang ${g.lech ? '' : 'hidden'}></div></section>`; };

      const veHet = () => {
        $('[data-luc]', el).textContent = `Đọc thẳng từ POS Cake lúc ${fmt.gio(d.luc)}`; if (nutXuat) nutXuat.hidden = !d.tong_ds;
        const muc = mucLech(d, S.muc), ben = [d.cau?.length ? cauNoi(d, S.cau) : muc, dai30(d.dai, S.tu, S.den)].filter(Boolean), coDon = d.tong.pos.so_don || d.tong.crm.so_don;
        ve(than, html`${ketLuan()}${d.keo_loi ? html`<p class="nhac vang">${icon('canh')}<span>CRM đang không lấy được đơn từ POS Cake: ${cau(d.keo_loi)}.${App.duocVao('ket-noi') ? html` <a href="#ket-noi">Mở Kết nối</a>` : ''}</span></p>` : ''}
          <div class="pdc-luoi ${ben.length && coDon ? '' : 'mot'}">${coDon ? html`<div class="pdc-ben"><section class="khoi"><div class="khoi-dau">${BD.tieu('Tổng hai bên')}<small>Bấm một dòng để xem các đơn</small></div>${bangTong(d.tong, S.o)}</section>${d.cau?.length ? muc : ''}</div>` : ''}${ben.length ? html`<div class="pdc-ben">${ben}</div>` : ''}</div>
          <section class="pdc-ds" data-ds></section>${coDon ? veHang() : ''}${d.ngay.length > 1 ? html`<section class="khoi pdc-ngay"><div class="khoi-dau">${BD.tieu('Theo ngày')}</div><div data-ngay-bang></div></section>` : ''}${deRieng()}`);
        veDs(); H = null;
        if (d.ngay.length > 1) App.chiaTrang($('[data-ngay-bang]', than), d.ngay, bangNgay);
        if (d.hang?.lech) taiHang(false);
      };

      /* ---------- Tải: máy chủ đọc POS Cake ở nền, hỏi lại tới khi xong ---------- */
      const goi = lai => api._layMoi(G + '?' + new URLSearchParams({ ...thamSo(), trang: S.trang, moi_trang: S.moi, ...(lai ? { lai: 1 } : {}) }));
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
          d = r; S.trang = r.trang; if (chiDs) { veDs(); danhDau(); if (nutXuat) nutXuat.hidden = !d.tong_ds; } else veHet(); ghiDuong();
        } catch (e) {
          if (!con()) return;
          if (chiDs) return App.toast(e.message, 'loi');
          d = null; ve(than, html`<div class="khoi">${trong('Chưa đối chiếu được', e.message, html`<button type="button" class="nut" data-doc-lai>Đọc lại</button>`)}</div>`); ghiDuong();
        } finally { if (l === luot) nutLai.disabled = false; }
      };
      const doiDs = async (them, cuon) => { Object.assign(S, { trang: 1 }, them); await tai({ chiDs: true }); if (cuon && dangLoc()) $('[data-ds]', than)?.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); };
      const sachLoc = () => Object.fromEntries([...LOC, 'xl'].map(i => [i, ''])), chonLoc = (i, v) => doiDs({ ...sachLoc(), [i]: S[i] === v ? '' : v }, true);

      ganKy(el, r => { Object.assign(S, r, sachLoc(), { trang: 1 }); datKy(el, S.ky, S.tu, S.den); tai(); });
      on(el, 'click', '[data-doc-lai]', () => tai({ lai: true }));
      for (const i of ['o', 'cau', 'muc', 'rieng', 'ngay']) on(el, 'click', `[data-${i}]`, b => chonLoc(i, b.dataset[i]));
      on(el, 'click', '.pdc-ds [data-loai]', b => doiDs({ ...sachLoc(), xl: S.xl, loai: b.dataset.loai }));
      on(el, 'click', '.pdc-rieng [data-loai]', b => chonLoc('loai', b.dataset.loai));
      on(el, 'click', '[data-hang]', b => { tenLoc = b.dataset.ten; chonLoc('hang', b.dataset.hang); });
      on(el, 'click', '[data-xl]', b => doiDs({ xl: b.dataset.xl }));
      on(el, 'click', '[data-bo-loc]', () => doiDs(sachLoc()));
      on(el, 'click', '[data-xem-muc]', () => hopMuc(d));
      on(el, 'click', '[data-hang-het]', b => { const h = $('[data-hang-bang]', than), tat = !H?.tat; h.hidden = false; b.textContent = tat ? d.hang.lech ? 'Chỉ xem mã lệch' : 'Thu gọn' : `Xem cả ${fmt.so(d.hang.so)} mã`; if (!tat && !d.hang.lech) { h.hidden = true; H = null; } else taiHang(tat); });
      on(el, 'click', '[data-ngay-dai]', b => { const n = b.dataset.ngayDai; Object.assign(S, sachLoc(), { ky: n === homNay() ? 'nay' : 'chon', tu: n, den: n, trang: 1 }); datKy(el, S.ky, n, n); scrollTo({ top: 0 }); tai(); });
      on(el, 'click', '.pdc-ds .phan-trang [data-trang]', b => doiDs({ trang: +b.dataset.trang }));
      on(el, 'change', '.pdc-ds .phan-trang [name=moi]', s => doiDs({ moi: +s.value }));
      on(el, 'click', '.pdc-hang .phan-trang [data-trang]', b => taiHang(H.tat, +b.dataset.trang));
      on(el, 'change', '.pdc-hang .phan-trang [name=moi]', s => { S.moi = +s.value; taiHang(H.tat); });
      on(el, 'click', '[data-don]', b => PDC.moDon(b.dataset.don, { tu: S.tu, den: S.den, doi: () => d && tai() }));
      on(el, 'click', '[data-xuat]', b => App.lam(b, () => xuatTep(`${G}/xuat?` + chuoi(thamSo()), `doi-chieu-pos-${S.tu}-${S.den}`)));
      setTimeout(tai); /* màn hiện khung trước, số về sau; el phải nằm trong trang rồi mới hỏi */
    },
  });
  const xuatTep = async (p, ten) => {
    const r = await fetch(GOC + p, { headers: { 'X-CRM': '1' } }); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).loi || 'Chưa xuất được tệp');
    const a = document.createElement('a'); a.href = URL.createObjectURL(await r.blob()); a.download = ten + '.xlsx'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    App.toast(`Đã tải ${ten}.xlsx`);
  };
})();
