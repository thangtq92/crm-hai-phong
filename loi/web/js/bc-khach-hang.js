'use strict';
/* Báo cáo Khách hàng. Phần đầu là các mảnh dùng chung với bc-hieu-qua.js (App.bcKhach) */
(() => {
  const IT = 'ít dữ liệu', it = n => n < App.bcKhach.itMau;
  /* Tỷ lệ chỉ nói khi đủ khách; ít thì nói số đếm */
  const oTyLe = (a, b) => it(b) ? (b ? `${fmt.so(a)}/${fmt.so(b)}` : '–') : fmt.pt(a, b);
  const doiTyLe = (n, c, a, b) => it(n[b]) || it(c[b]) ? '' : doiKy(n[a] / n[b] * 100, c[a] / c[b] * 100, { diem: true });
  const phu = (doi, chu, n) => ({ doi, phu: n != null && it(n) ? IT : chu });
  const rong = chu => html`<p class="mo bc-khach-hang-rong">${chu}</p>`;

  /* Thanh ngang, bấm vào ra đúng những khách đứng sau con số. d = {ten, so, phu?, mo?, khoa?, mau?} */
  const thanh = (ds, { loai = '', dang = 'so', max } = {}) => {
    const m = max ?? Math.max(0, ...ds.map(d => d.so));
    return html`<ul class="ngang bc-khach-hang-ngang ${ds.some(d => d.mo) ? 'hai-dong' : ''}" style="--n:${ds.length}">${ds.map(d => {
      const mo = loai && App.co('khach') && (d.dem ?? d.so) > 0;
      return html`<li class="${d.nhat ? 'nhat' : ''}"><span class="ten">${mo ? html`<button type="button" data-ds="${loai}" data-khoa="${d.khoa ?? d.ten}" data-ten="${d.ten}" title="Xem danh sách: ${d.ten}">${d.nhan ?? d.ten}</button>` : html`<span class="cat" title="${d.ten}">${d.nhan ?? d.ten}</span>`}${d.mo ? html`<small>${d.mo}</small>` : ''}</span>
        <span class="thanh" aria-hidden="true"><i style="width:${BD.phan(d.so, m).toFixed(1)}%${d.mau ? ';background:' + d.mau : ''}"></i></span>
        <b class="so">${d.chu ?? BD.chu(dang, d.so)}${d.phu ? html`<small>${d.phu}</small>` : ''}</b></li>`;
    })}</ul>`;
  };
  /* Tỷ lệ chốt theo từng nhóm khách */
  const thanhChot = (ds, loai) => thanh(ds.map(d => it(d.so)
    ? { ten: d.ten, so: 0, dem: d.so, chu: `${d.chot}/${d.so}`, phu: IT, nhat: true }
    : { ten: d.ten, so: d.chot / d.so * 100, dem: d.so, chu: fmt.pt(d.chot, d.so), phu: `${fmt.so(d.chot)}/${fmt.so(d.so)}` }), { loai, max: 100 });

  /* Bảng nhiệt tỷ lệ: đậm nhạt trải từ thấp nhất tới cao nhất đang có, dừng ở 60% để chữ tối luôn đọc rõ. o[i][j] = null | {v, chu, ghi} (v null = ít dữ liệu) */
  const nhiet = ({ hang, cot, o: oo, tu0 }) => {
    const vs = oo.flat().filter(c => c?.v != null).map(c => c.v), cao = Math.max(0, ...vs), thap = tu0 ? 0 : Math.min(...vs), k = cao - thap || 1;
    return html`<div class="nhiet bc-khach-hang-nhiet"><table><thead><tr><th></th>${cot.map(c => html`<th scope="col">${c}</th>`)}</tr></thead><tbody>${hang.map((h, i) => html`<tr><th scope="row">${h}</th>${cot.map((c, j) => {
      const x = oo[i][j], t = x?.v == null ? 0 : (x.v - thap) / k;
      return x ? html`<td class="so ${x.v == null ? 'it' : ''}" title="${x.ghi}" ${x.v == null ? '' : html`style="background:color-mix(in srgb, var(--m1) ${Math.round(6 + t * 54)}%, #fff)"`}>${x.chu}</td>` : html`<td class="chua"></td>`;
    })}</tr>`)}</tbody></table></div>`;
  };

  /* Một khối có nhiều cách xem: ds = [[khóa, tên tab, () => html hoặc () => (chỗ vẽ) => {}]] */
  const khoiTab = (host, ten, ds) => {
    let chonO = ds[0][0];
    const lai = () => {
      ve(host, html`<div class="khoi-dau">${BD.tieu(ten)}<div class="tab bc-khach-hang-tab" role="group" aria-label="${ten}">${ds.map(([k, t]) => html`<button type="button" data-xem="${k}" aria-pressed="${String(k === chonO)}">${t}</button>`)}</div></div><div data-noi-dung></div>`);
      const nd = $('[data-noi-dung]', host), kq = ds.find(d => d[0] === chonO)[2]();
      if (typeof kq === 'function') kq(nd); else ve(nd, kq);
    };
    on(host, 'click', '[data-xem]', b => { chonO = b.dataset.xem; lai(); $(`[data-xem="${chonO}"]`, host).focus({ preventScroll: true }); });
    lai();
  };

  /* Một thanh chia phần như BD.ty, nhưng ít dữ liệu thì không ghi phần trăm */
  const ty = ds => {
    const co = ds.filter(d => d.so), t = co.reduce((a, d) => a + d.so, 0);
    return html`<div class="ty" aria-hidden="true">${co.map(d => html`<i style="flex:${d.so};background:${d.mau}"></i>`)}</div>
      <div class="chu-giai">${co.map(d => html`<span><i class="mau" style="background:${d.mau}"></i>${d.ten} <b class="so">${fmt.so(d.so)}</b>${it(t) ? '' : ` (${fmt.pt(d.so, t)})`}</span>`)}</div>`;
  };

  /* Danh sách khách sau một con số */
  /* duong, q: màn khác dùng lại hộp này với API và tham số riêng; ghi = một dòng chữ đứng trên danh sách */
  function moDanhSach({ loai, khoa, ten, ghi = '', duong = '/api/bao_cao/khach_hang/ds', q }, st = {}) {
    let trang = 1, moi = soDong(), luot = 0;
    App.modal({
      tieuDe: ten, rong: 'rong', than: html`${ghi ? html`<p class="mo bc-khach-hang-ghi">${ghi}</p>` : ''}<div data-ds-khach><div class="xuong-cho"><i></i><i></i></div></div>`,
      mo: d => {
        const cho = $('[data-ds-khach]', d), loc = q || { loai, khoa, tu: st.tu, den: st.den, owner: st.owner };
        const tai = async () => {
          const l = ++luot; let r;
          try { r = await App.nap(cho, () => api.get(duong, { ...loc, trang, moi_trang: moi })); }
          catch (e) { if (l === luot) ve(cho, trong('Chưa tải được danh sách', e.message)); return; }
          if (l !== luot) return;
          ve(cho, r.tong ? html`<div class="bang the bc-khach-hang-ds">${phanTrang({ tong: r.tong, trang, moi })}<table><thead><tr><th>Khách</th><th>Trạng thái</th><th>Phụ trách</th><th>Liên hệ gần nhất</th><th class="phai-chu">Đã mua</th></tr></thead><tbody>${r.ds.map(c => html`<tr data-id="${c.id}" tabindex="0">
              <td class="dau-the"><div class="co-dd">${ddKhach(c, 'be')}<div>${tenGoi(html`<b class="cat">${c.name}</b>`, c.phone, { ten: c.name, id: c.id, dnc: c.dnc })}<small class="so">${soMang(c.phone, { ten: c.name, id: c.id, dnc: c.dnc })}</small></div></div></td>
              <td class="bc-khach-hang-tt">${nhanTT(c.status)}</td><td class="bo-dd" data-nhan="Phụ trách">${c.owner_name || 'Chưa giao'}</td>
              <td class="so" data-nhan="Liên hệ gần nhất">${c.lien_he ? fmt.ngay(c.lien_he) : 'Chưa gọi'}</td>
              <td class="phai-chu so" data-nhan="Đã mua">${c.so_lan ? html`${fmt.tien(c.tien)}<small>${c.so_lan} lần${c.dang_di ? `, ${c.dang_di} đơn đang đi` : ''}${c.cuoi ? `, gần nhất ${fmt.ngay(c.cuoi)}` : ''}</small>` : html`<span class="mo">${c.dang_di ? 'Đơn đang đi' : 'Chưa mua'}</span>`}</td></tr>`)}</tbody></table></div>` : trong('Không có khách nào'));
          $('.than', d).scrollTop = 0;
        };
        on(d, 'click', '.phan-trang [data-trang]', b => { trang = +b.dataset.trang; tai(); });
        on(d, 'change', '.phan-trang [name=moi]', s => { moi = +s.value; trang = 1; tai(); });
        on(d, 'click', 'tr[data-id]', tr => { if (!String(getSelection())) App.moKhach(+tr.dataset.id); });
        on(d, 'keydown', 'tr[data-id]', (tr, e) => { if (e.key === 'Enter' && e.target === tr) { e.preventDefault(); App.moKhach(+tr.dataset.id); } });
        tai();
      },
    });
  }
  /* kem: chữ đứng trước tên trong tiêu đề hộp, theo loại */
  const ganDs = (than, st, kem = {}) => on(than, 'click', '[data-ds]', b => {
    const { ds: loai, khoa, ten } = b.dataset;
    moDanhSach({ loai, khoa, ten: (kem[loai] || '') + ten }, st);
  });
  App.bcKhach = { itMau: 20, it, IT, oTyLe, doiTyLe, phu, rong, ty, thanh, thanhChot, nhiet, khoiTab, ganDs, moDanhSach };

  const TT_MAU = ['var(--m2)', 'var(--m1)', 'var(--m4)', 'var(--m3)', 'var(--m5)', 'var(--m0)'];
  const NHOM_HINH = { tot: ['diem', 'la'], moi: ['them', 'xanh'], nhac: ['goi', 'cam'], sap: ['canh', 'do'], nguoi: ['dong_ho', 'xam'] };
  const CHIA_KY = { ngay: 'theo ngày', tuan: 'theo tuần', thang: 'theo tháng' };

  App.baoCao('khach-hang', {
    ten: 'Khách hàng', quyen: 'bc_khach_hang',
    async ve(than, st) {
      const d = await api.get('/api/bao_cao/khach_hang', { tu: st.tu, den: st.den, owner: st.owner });
      App.bcKhach.itMau = d.it_mau;
      const { nay, cu } = d, tg = d.thoi_gian, moTatCa = App.co('khach');
      const loat = tg.loat.map((l, i) => ({ ...l, mau: BD.MAU[i] || BD.XAM })).filter(l => l.so.some(Boolean));
      const nhan = tg.dau.map(n => tg.kieu === 'thang' ? `T${+n.slice(5, 7)}/${n.slice(2, 4)}` : fmt.ngayNgan(n));
      /* Dài quá 10 dòng thì chia trang, thanh vẫn so với mục nhiều nhất */
      const dai = (ds, loai) => cho => { const max = Math.max(...ds.map(x => x.so)); App.chiaTrang(cho, ds, p => thanh(p, { loai, max })); };
      const chiaKhoi = loai => {
        const ds = d.chia[loai].map(x => ({ ten: x.ten, ...(loai === 'nguon' ? { nhan: App.oNguon(x.ten, { ds: d.chia.nguon.map(y => y.ten) }) } : {}), so: x.so, phu: it(nay.moi) ? '' : fmt.pt(x.so, nay.moi), mau: loai === 'nguon' ? loat.find(l => l.ten === x.ten)?.mau || BD.XAM : '' }));
        return ds.length > soDong() ? dai(ds, loai) : ds.length ? thanh(ds, { loai }) : rong('Chưa có khách mới trong kỳ này');
      };
      const ttTong = d.trang_thai.map((g, i) => ({ ten: g.ten, so: g.ds.reduce((t, x) => t + x[1], 0), mau: TT_MAU[i] }));
      const oTT = ([t, n]) => { const s = html`<span>${t}</span><b class="so">${fmt.so(n)}</b>`; return moTatCa ? html`<a href="#khach?${new URLSearchParams({ status: t, ...(st.owner ? { owner: st.owner } : {}) })}">${s}</a>` : html`<div>${s}</div>`; };
      /* Bỏ tháng và cột chưa có khách nào đủ ngày */
      const hang = d.quay_lai.hang.filter(h => h.o[0][0]), Q = { hang, moc: d.quay_lai.moc.filter((_, j) => hang.some(h => h.o[j][0])) };

      /* Đọc nhanh: nhóm khách nên gọi trước là nhóm nhiều người nhất trong các nhóm sắp rơi. Tên nhóm do máy chủ đặt, tìm theo tên */
      const nhac = d.nhom.find(n => /nhắc/i.test(n.ten) && n.so), nguon1 = [...d.chia.nguon].sort((a, b) => b.so - a.so)[0], lau1 = [...d.lau].sort((a, b) => b.so - a.so)[0];
      const ket = BD.ket([cu.moi >= 5 && nay.moi >= 5 ? { muc: nay.moi >= cu.moi ? 'tot' : 'xau', chu: `Khách mới ${BD.tangGiam(nay.moi, cu.moi)}`, phu: nguon1 && !it(nay.moi) ? `Nhiều nhất từ ${nguon1.ten}, ${fmt.pt(nguon1.so, nay.moi)}` : `Kỳ trước ${fmt.so(cu.moi)} khách` } : null,
        nhac ? { muc: 'y', chu: `${fmt.so(nhac.so)} khách nên nhắc mua lại`, phu: nhac.mo, nut: moTatCa ? { ds: 'nhom', khoa: nhac.khoa ?? nhac.ten, ten: nhac.ten } : null } : null,
        nay.lau ? { muc: 'y', chu: `${fmt.so(nay.lau)} khách lâu chưa ai liên hệ`, phu: `Nhiều nhất: ${lau1.ten}, ${fmt.so(lau1.so)} khách`, nut: moTatCa ? { ds: 'lau', khoa: lau1.khoa ?? lau1.ten, ten: lau1.ten } : null } : null]);
      st.soVoi(d.truoc);
      ve(than, html`${nay.moi || nay.mua_lai ? '' : st.rong('khách mới')}
        <div class="dai-so bc-khach-hang-so">
          ${oSo({ ten: 'Khách mới', so: fmt.so(nay.moi), doi: doiKy(nay.moi, cu.moi), phu: `kỳ trước ${fmt.so(cu.moi)}`, chinh: true })}
          ${oSo({ ten: 'Đã chốt đơn', so: oTyLe(nay.chot, nay.moi), ...phu(doiTyLe(nay, cu, 'chot', 'moi'), `${fmt.so(nay.chot)} khách mới`, nay.moi), giai: 'Khách mới trong kỳ đã có đơn, không tính đơn hủy, hoàn. Khách kỳ trước có nhiều thời gian hơn để mua.' })}
          ${oSo({ ten: 'Khách mua lại', so: fmt.so(nay.mua_lai), doi: doiKy(nay.mua_lai, cu.mua_lai), phu: `kỳ trước ${fmt.so(cu.mua_lai)}`, giai: 'Số khách lên đơn trong kỳ vào ngày khác ngày mua đầu. Nhiều đơn cùng ngày là một lần mua. Gồm cả đơn chưa giao xong, còn khối Số lần mua chỉ đếm đơn đã nhận' })}
          ${oSo({ ten: 'Giá trị vòng đời', so: nay.da_mua ? BD.tienGon(nay.vong_doi) : '–', doi: it(nay.da_mua) || it(cu.da_mua) ? '' : doiKy(nay.vong_doi, cu.vong_doi), phu: `${fmt.so(nay.da_mua)} khách đã mua`, giai: `Trung bình mỗi khách đã nhận hàng chi tổng cộng ${fmt.tien(nay.vong_doi)}, tính tới ${fmt.ngay(d.den)}` })}
          ${oSo({ ten: 'Lâu chưa liên hệ', so: fmt.so(nay.lau), phu: 'từ 30 ngày, tới hôm nay', giai: 'Khách còn chăm được mà 30 ngày qua không ai gọi hay nhắn' })}
        </div>
        ${ket}<div class="o-luoi bc-khach-hang">
          <section class="khoi r8"><div class="khoi-dau">${BD.tieu(`Khách mới ${tg.dau.length > 1 ? CHIA_KY[tg.kieu] : 'trong ngày'}`)}${loat.length > 1 && tg.dau.length > 1 ? BD.chuGiai(loat) : ''}</div>
            ${!nay.moi ? rong('Chưa có khách mới trong kỳ này') : tg.dau.length > 1 ? html`<div data-bieu-do></div>${BD.bangSo({ nhan, loat, dau: tg.kieu === 'tuan' ? 'Tuần từ' : tg.kieu === 'thang' ? 'Tháng' : 'Ngày' })}` : ty(loat.map(l => ({ ten: l.ten, so: l.so[0], mau: l.mau })))}</section>
          <section class="khoi r4">${BD.tieu('Nguồn khách')}<div data-nguon></div></section>
          <section class="bc-khach-hang-nhom"><div class="khoi-dau">${BD.tieu('Nhóm khách đã mua')}${moTatCa ? html`<small>Bấm vào nhóm để xem danh sách</small>` : ''}</div>${nay.da_mua ? Tam.nhom({ nhan: 'Nhóm khách đã mua', ds: d.nhom.map(n => ({ khoa: n.khoa, ten: n.ten, so: n.so, icon: NHOM_HINH[n.khoa]?.[0], mau: NHOM_HINH[n.khoa]?.[1], giai: n.mo, phu: html`${n.tien ? BD.tienGon(n.tien) : 'Chưa có'}<span class="mo-ta">${n.mo}</span>` })), ...(moTatCa ? { thuoc: 'data-nhom-mua' } : {}) }) : html`<div class="khoi">${rong('Chưa có khách nào nhận hàng')}</div>`}<p class="mo bc-khach-hang-con">Tính từ từng đơn đã giao, gồm cả khách cũ chưa chăm. Khách trong sổ đơn cũ chỉ có số tổng cũng tính là đã mua${d.chua_ro_ngay ? `, ${fmt.so(d.chua_ro_ngay)} khách sổ cũ không ghi ngày mua nên không xếp vào nhóm nào` : ''}</p></section>
          <section class="khoi r6"><div class="khoi-dau">${BD.tieu('Mua lại sau lần đầu')}<small>Theo tháng mua đầu, cộng dồn</small></div>${Q.hang.length ? html`${nhiet({
            tu0: true, hang: Q.hang.map(h => html`${h.thang.slice(5)}/${h.thang.slice(2, 4)}<small>${fmt.so(h.so)} khách</small>`), cot: Q.moc.map(n => n + ' ngày'),
            o: Q.hang.map(h => h.o.slice(0, Q.moc.length).map(([n, l], j) => n ? { v: it(n) ? null : l / n * 100, chu: it(n) ? `${l}/${n}` : fmt.pt(l, n), ghi: `Mua đầu tháng ${h.thang.slice(5)}: ${l} trong ${n} khách đã mua lại trong ${Q.moc[j]} ngày${it(n) ? ', ' + IT : ''}` } : null)),
          })}<p class="mo bc-khach-hang-con">Ô xám dạng 1/12 là ít dữ liệu, ô trống là chưa đủ ngày</p>` : rong('Chưa có khách nào mua đủ 30 ngày')}</section>
          <section class="khoi r6">${BD.tieu('Lý do chưa mua')}${d.chia.ly_do.length ? html`<div data-ly-do></div>` : rong('Chưa ghi lý do nào trong kỳ này')}</section>
          <section class="khoi r4">${BD.tieu('Số lần mua')}${nay.da_mua ? Hinh.cot(d.so_lan.map(n => ({ ...n, phu: html`${it(nay.da_mua) ? '' : html`${fmt.pt(n.so, nay.da_mua)}<br>`}${n.so ? `TB ${BD.tienGon(Math.round(n.tien / n.so))}` : ''}` })), { loai: 'so_lan' }) : rong('Chưa có khách nào nhận hàng')}</section>
          <section class="khoi r4"><div class="khoi-dau">${BD.tieu('Lâu chưa liên hệ')}<small>Tới hôm nay</small></div>${nay.lau ? Hinh.cot(d.lau.map((n, i) => ({ ...n, mau: ['#f3c892', '#eda75a', '#e2852a', '#cf4a3f'][i] })), { loai: 'lau' }) : rong('Không có khách nào bị bỏ quên')}</section>
          <section class="khoi r4 bc-khach-hang-ai" data-chan-dung></section>
          <section class="khoi"><div class="khoi-dau">${BD.tieu('Trạng thái hiện tại')}<small>${fmt.so(ttTong.reduce((t, x) => t + x.so, 0))} khách, không gồm khách cũ nhập từ tệp mà chưa chăm</small></div>
            <div class="ty" aria-hidden="true">${ttTong.filter(g => g.so).map(g => html`<i style="flex:${g.so};background:${g.mau}"></i>`)}</div>
            <div class="bc-khach-hang-tt-nhom">${d.trang_thai.map((g, i) => g.ds.length ? html`<div><h3><i class="mau" style="background:${ttTong[i].mau}"></i>${g.ten}<b class="so">${fmt.so(ttTong[i].so)}</b></h3>${g.ds.length > 1 || g.ds[0][0] !== g.ten ? g.ds.map(oTT) : ''}</div>` : '')}</div></section>
        </div>`);
      const nguon = chiaKhoi('nguon'), oN = $('[data-nguon]', than), oL = $('[data-ly-do]', than);
      if (typeof nguon === 'function') nguon(oN); else ve(oN, nguon);
      if (oL) dai(d.chia.ly_do.map(x => ({ ten: x.ten, so: x.so, mau: 'var(--m2)' })), 'ly_do')(oL);
      const bd = $('[data-bieu-do]', than);
      if (bd) BD.cot(bd, { nhan, loat, chong: true, cao: 250, moTa: 'Khách mới theo nguồn' });
      khoiTab($('[data-chan-dung]', than), 'Khách mới là ai', [...(App.meta.du_an.nhom_khach ? [['nhom_khach', App.meta.du_an.nhom_khach.ngan || App.meta.du_an.nhom_khach.ten || 'Nhóm khách', () => chiaKhoi('nhom_khach')]] : []), ['mong_muon', 'Nhu cầu', () => chiaKhoi('mong_muon')],
        ['tuoi', 'Tuổi', () => chiaKhoi('tuoi')], ['gioi', 'Giới', () => chiaKhoi('gioi')], ['khu_vuc', 'Khu vực', () => chiaKhoi('khu_vuc')]]);
      on(than, 'click', '[data-nhom-mua]', b => { const n = d.nhom.find(x => x.khoa === b.dataset.nhomMua); if (n?.so) moDanhSach({ loai: 'nhom', khoa: n.khoa, ten: n.ten, ghi: n.mo }, st); });
      ganDs(than, st, { nguon: 'Khách mới từ ', tuoi: 'Khách mới, tuổi: ', gioi: 'Khách mới, giới: ', khu_vuc: 'Khách mới ở ', nhom_khach: 'Khách mới: ', mong_muon: 'Khách mới, nhu cầu: ', ly_do: 'Chưa mua: ', lau: 'Chưa liên hệ ' });
    },
  });
})();
