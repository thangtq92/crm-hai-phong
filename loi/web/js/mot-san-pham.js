'use strict';
/* Trang một sản phẩm: bán, tồn, hoàn, quảng cáo, lãi, khách chê. Mỗi phần bằng đúng số ở báo cáo gốc, phần không có quyền thì không hiện */
(() => {
  const tr = n => BD.tienGon(n), DAU = 'Chưa có số trong kỳ này.';
  const khoi = (ten, than, { phu = '', goc = '', lop = 'r6' } = {}) => html`<section class="khoi ${lop}"><div class="khoi-dau"><h2>${ten}</h2>${goc || (phu ? html`<small>${phu}</small>` : '')}</div>${than}</section>`;
  const link = (man, chu, q = {}) => App.duocVao(man) ? html`<a class="mo" href="#${man}${Object.keys(q).length ? '?' + new URLSearchParams(q) : ''}">${chu}</a>` : '';
  const dl = ds => html`<dl class="msp-dl">${ds.filter(Boolean).map(([t, v]) => html`<div><dt>${t}</dt><dd class="so">${v}</dd></div>`)}</dl>`;
  const giaTon = t => t.o.filter(x => x.ban != null);

  App.page('mot-san-pham', {
    ngoaiMenu: true, ten: 'Một sản phẩm', icon: 'hop', quyen: ['bc_san_pham', 'bc_doanh_so', 'cd_gia', 'don'],
    async render(el, q) {
      const [k, tu, den] = ky.doc({ ky: '30', ...q }), ds = (await api.get('/api/bao_cao/mot_ma/chon')).ds, ma = q.ma || ds[0]?.ma;
      const di = them => App.diToi('mot-san-pham', Object.fromEntries(Object.entries({ ...q, ma, ky: k, ...them }).filter(([, v]) => v)));
      if (!ma) return ve(el, html`<div class="dau"><h1>Một sản phẩm</h1></div>${trong('Chưa có sản phẩm nào', 'Thêm sản phẩm ở màn Sản phẩm trước.')}`);
      const d = await api.get('/api/bao_cao/mot_ma', { ma, tu, den }), { sp, ban, ton, hoan, ads, lai, che } = d, DV = App.meta.du_an.don_vi || 'món', kyQ = { ky: 'chon', tu, den };
      const o1 = [
        ban && oSo({ ten: 'Đã bán', so: `${fmt.so(ban.mon)} ${DV}`, chinh: true, doi: d.thieu ? '' : doiKy(ban.mon, ban.truoc.mon), phu: `${fmt.so(ban.don)} đơn`, icon: 'hop' }),
        ban && oSo({ ten: 'Tiền hàng', so: fmt.tien(ban.tien), doi: d.thieu ? '' : doiKy(ban.tien, ban.truoc.tien), phu: 'đã trừ giảm giá, chưa gồm phí giao' }),
        ton?.co && !ton.chua_nhap && oSo({ ten: 'Tồn bán được', so: fmt.so(ton.ban), phu: ton.no ? `nợ khách ${fmt.so(ton.no)}` : ton.ngay != null ? `đủ bán khoảng ${fmt.so(ton.ngay)} ngày` : 'số lúc này, không theo kỳ' }),
        hoan && oSo({ ten: 'Tỷ lệ hoàn', so: hoan.don ? fmt.pt(hoan.hoan, hoan.don) : '–', phu: hoan.don ? `${fmt.so(hoan.hoan)} trong ${fmt.so(hoan.don)} đơn đã xong${hoan.it ? ', còn ít đơn' : ''}` : 'chưa có đơn kết thúc', icon: 'lui', mau: 'do' }),
        ads?.co && ads.tien && oSo({ ten: 'Chi quảng cáo', so: fmt.tien(ads.chi), phu: ads.roas != null ? `ROAS ${fmt.so(ads.roas)}` : 'chưa có chi' }),
        lai && oSo({ ten: 'Lãi trước quảng cáo', so: lai.lai == null ? 'Chưa tính được' : fmt.tien(lai.lai), phu: lai.don_thieu ? `${fmt.so(lai.don_thieu)} đơn thiếu món hoặc giá vốn` : lai.tl_lai != null ? `${fmt.so(lai.tl_lai)}% doanh số` : '', icon: 'tien', mau: 'la' }),
        che && oSo({ ten: 'Khách báo sự cố', so: fmt.so(che.so), phu: che.so ? `${fmt.so(che.nang)} nặng, ${fmt.so(che.dang_mo)} đang xử lý` : '' })].filter(Boolean);
      const mau = ban && ['mau_sac', 'size'].filter(b => ban.bien_the[b]?.some(r => r.ten !== 'Chưa ghi'));
      ve(el, html`<div class="dau"><div class="co-dd msp-ten">${anhSP(sp.ma)}<div><h1>${sp.ten}</h1><p>${[sp.ma !== sp.ten && sp.ma, sp.nhom, sp.gia ? fmt.tien(sp.gia) : 'Chưa có giá', sp.gia_von > 0 && `giá vốn ${fmt.tien(sp.gia_von)}`, !sp.dang_ban && 'ngừng bán'].filter(Boolean).join(', ')}</p></div></div>
          <div class="msp-chon">${chon('ma', ds.map(s => [s.ma, s.ten || s.ma]), sp.ma, { nhan: 'Đổi sản phẩm' })}</div></div>
        ${thanhKy(k, tu, den)}${d.cua_toi ? html`<p class="mo">Số bán tính theo đơn bạn bán, sự cố theo khách bạn phụ trách. Số tồn là của cả kho.</p>` : ''}
        ${o1.length ? html`<div class="dai-so">${o1}</div>` : ''}
        <div class="o-luoi">
        ${ban ? khoi('Bán ra từng ngày', ban.mon ? html`<div data-ngay></div>` : html`<p class="mo">${DAU}</p>`, { lop: 'r12', goc: link('bao-cao', 'Báo cáo Sản phẩm', { muc: 'san-pham', ...kyQ }) }) : ''}
        ${ton ? khoi('Tồn kho', !ton.co ? html`<p class="mo">Mã này chưa có số tồn từ POS Cake.</p>` : ton.chua_nhap ? html`<p class="mo">POS Cake chưa nhập tồn nên chưa biết còn hay hết.</p>` : html`${dl([['Còn bán được', fmt.so(ton.ban)], ['Đang có trong kho', fmt.so(ton.that)], ton.ve && ['Đang hoàn về', fmt.so(ton.ve)], ton.no && ['Nợ khách', fmt.so(ton.no)]])}
            ${giaTon(ton).length > 1 ? BD.ngang(giaTon(ton).slice(0, 12).map(x => ({ ten: [x.mau, x.size].filter(Boolean).join(' ') || 'Không ghi màu, size', so: Math.max(0, x.ban) }))) : ''}${ton.cu ? html`<p class="mo">Số lấy lúc ${fmt.gio(ton.luc)}, có thể đã cũ.</p>` : ''}`, { goc: link('pos-kho', 'Màn Tồn kho', { q: sp.ma }) }) : ''}
        ${mau?.length ? khoi(mau.length > 1 ? 'Màu, size bán ra' : mau[0] === 'size' ? 'Size bán ra' : 'Màu bán ra', mau.map(b => BD.ngang(ban.bien_the[b].map(r => ({ ten: r.ten, so: r.mon }))))) : ''}
        ${hoan ? khoi('Vì sao hoàn', hoan.ly_do.length ? BD.ngang(hoan.ly_do.slice(0, 8).map(r => ({ ten: r.ten, so: r.so }))) : html`<p class="mo">${hoan.don ? 'Chưa có đơn nào hoàn trong kỳ này.' : DAU}</p>`, { goc: App.duocVao('bao-cao') ? link('bao-cao', 'Báo cáo Hàng hoàn', { muc: 'pos-hoan', ...kyQ }) : link('pos-hoan', 'Màn Hàng hoàn', kyQ) }) : ''}
        ${che ? khoi('Khách chê gì', che.so ? html`${BD.ngang(che.loai.map(r => ({ ten: r.ten, so: r.so })))}<ul class="msp-loi">${che.loi.map(r => html`<li><p>${r.chu}</p><small class="mo">${fmt.ngay(r.ngay)}, mức ${r.muc.toLowerCase()}${r.lo ? `, lô ${r.lo}` : ''}</small></li>`)}</ul>` : html`<p class="mo">Không có khách nào báo sự cố trong kỳ này.</p>`, { goc: link('so-khieu-nai', 'Sổ khiếu nại') }) : ''}
        ${ads ? khoi('Quảng cáo', !ads.co ? html`<p class="mo">Kỳ này chưa có quảng cáo nào ghi cho mã này.</p>` : html`${dl([ads.tien && ['Đã chi', fmt.tien(ads.chi)], ads.tien && ['Doanh thu từ quảng cáo', fmt.tien(ads.dt)], ['Đơn từ quảng cáo', fmt.so(ads.don)], ads.tien && ads.roas != null && ['ROAS', fmt.so(ads.roas)]])}
            ${ads.camp?.length ? html`<ul class="msp-loi">${ads.camp.map(c => html`<li><p>${c.ten}</p><small class="mo">${ads.tien ? `Chi ${tr(c.chi)}, thu ${tr(c.dt)}, ` : ''}${fmt.so(c.don)} đơn</small></li>`)}</ul>` : ''}`, { goc: link(ads.man, App.pages[ads.man]?.ten || '') }) : ''}
        ${lai ? khoi('Lãi trước quảng cáo', html`${dl([['Doanh số', fmt.tien(lai.tien)], ['Giá vốn', lai.von == null ? 'Còn thiếu' : fmt.tien(lai.von)], lai.phi != null && ['Phí trả hãng', fmt.tien(lai.phi)], ['Còn lại', lai.lai == null ? 'Chưa tính được' : fmt.tien(lai.lai)]])}<p class="mo">Doanh số ở đây gồm phí giao thu của khách, như Báo cáo tùy chỉnh. Chưa trừ quảng cáo, lương.${lai.don_thieu ? ` ${fmt.so(lai.don_thieu)} đơn thiếu món, món chưa nối mã hoặc chưa có giá vốn nên chưa tính được lãi.` : ''}</p>`) : ''}</div>`);
      const n = $('[data-ngay]', el);
      if (n) { const nhieu = ban.ngay.length > 45, tuan = []; for (const [g, m] of ban.ngay) { const i = nhieu ? Math.floor(tuan.dem / 7 || 0) : tuan.length; tuan.dem = (tuan.dem || 0) + 1; (tuan[i] ||= [g, 0])[1] += m; }
        BD.cot(n, { nhan: tuan.map(t => fmt.ngayNgan(t[0])), loat: [{ ten: nhieu ? 'Bán ra trong tuần' : 'Bán ra', so: tuan.map(t => t[1]) }], dang: 'so', cao: 200 }); }
      ganKy(el, r => di({ ...ky.q(r.ky, r.tu, r.den), ma: sp.ma, tu: r.ky === 'chon' ? r.tu : '', den: r.ky === 'chon' ? r.den : '' }));
      on(el, 'change', '[name=ma]', s => di({ ma: s.value }));
    },
  });
})();
