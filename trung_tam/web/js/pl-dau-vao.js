'use strict';
/* Đầu vào của Phòng Công nghệ: việc chưa xong từ Sổ yêu cầu, Lộ trình, Cấu trúc mã, kèm đội máy đề xuất (pl_dau_vao.py). Tự đổi theo máy chủ bằng pl-nhip.js */
const PLD = '/tt/api/phong-lap-trinh/dau-vao', PLD_NHOM = '/tt/api/phong-lap-trinh/nhom', PLD_XONG = '#so-yeu-cau?ky=7&tt=xong&kieu=yeu_cau';
const PLD_ICON = { duyet: 'dong_ho', san: 'viec', chep: 'chep', dang: 'sua', vuong: 'canh', len: 'len', sau: 'kho', ma: 'may' };
const PLD_TT = { san: 'tot', duyet: 'chu-y', chep: 'chu-y', dang: 'dang', vuong: 'xau', len: 'moi', bo: 'xau' };
const PLD_BUOC = { doc: 'Đang đọc', viet: 'Đang viết', kiem: 'Đang kiểm', day: 'Đang gửi lên', soat: 'Đang soát', loi: 'Đang hỏng', cho: 'Đang chờ' };
const pldDoi = (v, vai) => html`<span class="pld-doi">${v.doi.vai.map(m => plMat({ ma: m, buoc: vai[m].buoc }, `${vai[m].so}. ${vai[m].nguoi}, ${vai[m].ten}`))}</span>`;
const pldPham = v => v.pv ? html`${v.pv.cn.length ? html`${v.pv.cn.map((c, i) => html`${i ? ', ' : ''}${c.vung === 'loi' ? c.ten : html`<a href="#cau-truc?ma=${c.vung}&cn=${c.id}">${c.ten}</a>`}`)}<br>` : ''}<small class="mo">${fmt.so(v.pv.tep)} tệp${v.pv.goc ? `, ${v.pv.goc} tệp nhiều nơi dựa vào` : ''}</small>` : '';
const _pldCoTin = v => v.ngan !== 'dang' || v.song;
const _pldTT = v => _pldCoTin(v) ? html`<span class="tt ${PLD_TT[v.ngan] || ''}">${v.ngan === 'dang' ? 'Đang làm' : v.ngan === 'vuong' ? 'Đang vướng' : v.ngan === 'len' ? 'Chờ đưa lên' : v.ngan === 'bo' ? 'Chưa ai làm' : v.ten_tt}</span>` : html`<span class="tt pld-im">Chưa có tin từ ${fmt.gio(v.tin)}</span>`;
/* Thanh chặng: chặng đã qua tô nhạt, chặng đang đứng tô đậm. Việc để sau và việc từ cấu trúc mã chưa vào dòng chảy nên không có */
const _pldChang = (v, chinh) => { const i = chinh.findIndex(n => n.k === v.ngan); return i < 0 ? '' : html`<span class="pld-chang" role="img" aria-label="Chặng ${i + 1} trong ${chinh.length}: ${chinh[i].ten}" title="Chặng ${i + 1} trong ${chinh.length}: ${chinh[i].ten}">${chinh.map((_, k) => html`<i class="${k < i ? 'qua' : k === i ? 'nay ' + (_pldCoTin(v) ? v.ngan : 'im') : ''}"></i>`)}</span>`; };
/* Việc đã vào tay đội: chỉ hiện người và bước mà nhịp báo về. Không có nhịp thì để trống */
const _pldGiu = (v, vai) => v.lam ? html`<span class="pld-giu">${v.lam.ai ? plMat({ ma: v.lam.ai, buoc: vai[v.lam.ai]?.buoc }) : ''}<span>${v.lam.ai ? html`<b>${vai[v.lam.ai] ? `${vai[v.lam.ai].nguoi}, ${vai[v.lam.ai].ten}` : 'Leader dự án'}</b>` : ''}<small>${PLD_BUOC[v.lam.buoc] || ''}: ${v.lam.viec}</small></span></span>` : '';
const _pldDe = (v, vai) => html`${pldDoi(v, vai)}<small class="mo">Cỡ ${v.doi.ten_co.toLowerCase()}. ${v.doi.vi.join('. ')}.</small>`;
const _pldDuyet = v => v.ngan === 'duyet' && v.tt === 'moi' && v.id && !v.nv && !v.dau_hoi;
const _pldNut = v => v.ngan === 'san' && v.id ? html`<label class="pld-tick"><input type="checkbox" data-chon="${v.id}">Chọn giao</label>` : _pldDuyet(v) ? html`<button type="button" class="nut" data-duyet="${v.id}">Duyệt</button>` : html`<a class="nut" href="${v.dich}">${v.ngan === 'ma' ? 'Xem kế hoạch' : v.dau_hoi ? 'Mở để trả lời' : v.ngan === 'duyet' ? 'Mở để quyết' : 'Mở'}</a>`;
const _pldDong = (v, d, chinh, lau) => {
  const giao = ['dang', 'vuong', 'len', 'bo'].includes(v.ngan), ma = v.cac_ma.length ? 'Làm cho ' + v.cac_ma.join(', ') : v.id ? v.ma : '';
  return html`<td class="dau-the${_pldDuyet(v) ? ' pld-co-o' : ''}">${_pldDuyet(v) ? html`<label class="pld-o-chon"><input type="checkbox" data-chon-duyet="${v.id}" aria-label="Chọn ${v.ma} để duyệt"></label>` : ''}<a class="pld-ten" href="${v.dich}"><b class="yc-gon">${v.chu}</b></a><small class="pld-phu">${_pldTT(v)}${v.phien ? gdLink(v.phien, v.ngan === 'bo' ? 'Mở phiên đã giao' : undefined) : ''}<span class="mo">${ma ? ma + ', ' : ''}${v.ten_mang}</span></small>${v.ghi ? html`<small class="pld-ghi">${v.ghi}</small>` : ''}</td>
    <td data-nhan="Chặng" class="pld-o-chang">${_pldChang(v, chinh)}${v.tu ? html`<small class="mo so" data-tu="${v.tu}" data-lau="${lau[v.ngan] || ''}"></small>` : ''}</td>
    <td data-nhan="${giao ? 'Đang giữ' : 'Đội đề xuất'}" class="ca-dong">${giao ? _pldGiu(v, d.vai) : _pldDe(v, d.vai)}${v.doi.hoi ? html`<small class="pld-hoi">Phải hỏi bạn trước khi đưa lên</small>` : ''}</td>
    <td data-nhan="Phần mã liên quan">${pldPham(v)}</td><td class="pld-nut">${_pldNut(v)}</td>`;
};
/* Dải luồng: việc đi từ trái sang phải, bấm chặng nào xem chặng đó. Để sau và Từ cấu trúc mã đứng riêng ở hàng dưới, nhẹ hơn */
const _pldO = (n, dang, phu) => html`<button type="button" class="pld-o ${n.k} ${n.so ? '' : 'rong'}" data-ngan="${n.k}" aria-pressed="${n.k === dang}"><span>${icon(PLD_ICON[n.k])}${n.ten}</span><b class="so">${fmt.so(n.so)}</b><small>${phu}</small></button>`;
const _pldDai = (d, dang) => {
  const chinh = d.ngan.filter(n => n.chinh);
  return html`<div class="pld-luong" role="group" aria-label="Chặng của việc">${chinh.map(n => _pldO(n, dang, n.k === 'dang' && n.so ? d.song ? `${d.song} việc đang có tin` : 'Chưa có tin mới' : ''))}<a class="pld-o xong" href="${PLD_XONG}"><span>${icon('xong')}Xong</span><b class="so">${fmt.so(d.xong.so)}</b><small>${d.xong.ngay} ngày qua</small></a></div>`;
};
const _pldBen = (d, dang) => html`<div class="pld-ben" role="group" aria-label="Ngoài dòng chảy"><button type="button" data-ngan="het" aria-pressed="${!dang}">Tất cả <b class="so">${fmt.so(d.ngan.reduce((t, n) => t + n.so, 0))}</b></button>${d.ngan.filter(n => !n.chinh).map(n => html`<button type="button" data-ngan="${n.k}" aria-pressed="${n.k === dang}">${n.ten} <b class="so">${fmt.so(n.so)}</b></button>`)}</div>`;

const veDauVao = async (el, q) => {
  /* xem.ngan: 'tu' là để máy chủ chọn ngăn cho lần mở đầu, sau đó ghim lại để việc chuyển ngăn không kéo cả màn đi theo */
  const xem = { ngan: q.ngan || 'tu', mang: q.mang || '', trang: +q.trang || 1 }, chon_ = new Set(), duyet_ = new Set(), moc = { sv: 0, may: 0 }, sauGiao = 30;
  const url = them => { const p = new URLSearchParams(Object.entries({ ngan: xem.ngan === 'het' ? '' : xem.ngan, mang: xem.mang, trang: xem.trang, moi: soDong(), chon: [...chon_, ...duyet_].slice(0, 100).join(','), ...them }).filter(([, v]) => v !== '')); return PLD + '?' + p; };
  let d = await api._goi(url()); const g = await gdTai(), sanSang = () => d.ngan.find(n => n.k === 'san').so;
  ve(el, html`${plThe('phong-lap-trinh', 'dau-vao')}<div class="dau pld-dau"><div><h1>Đầu vào cho đội</h1><p>Đội do máy gợi ý. <span class="pld-luc so" data-luc></span></p></div>
      <a class="nut" href="#so-yeu-cau?tab=duyet">${icon('them')}<span>Thêm yêu cầu</span></a><span data-chep-lenh hidden>${gdPhu(g)}</span><span class="pld-giao" data-o-giao></span></div>
    <div data-dai></div><div data-bo-o></div><div class="pld-hang"><div data-ben></div><div data-loc></div></div><div data-doc></div><div class="pld-loat" data-loat hidden><label class="pld-tick"><input type="checkbox" data-het-duyet>Chọn cả trang</label><span class="mo so" data-so-duyet aria-live="polite"></span><button type="button" class="nut" data-bo-chon>Bỏ chọn</button><button type="button" class="nut chinh" data-duyet-loat>Duyệt</button></div><div data-ds></div>`);
  const [oGiao, oDai, oBen, oLoc, oDoc, oDs, oLuc] = ['o-giao', 'dai', 'ben', 'loc', 'doc', 'ds', 'luc'].map(k => $(`[data-${k}]`, el));
  const chuGiao = () => { const n = chon_.size ? Math.min(chon_.size, sauGiao) : d.lo.length, s = $('[data-giao-doi] span', oGiao), chu = chon_.size ? `Giao ${n} việc đã chọn` : `Giao ${n} việc cho đội`; if (s && s.textContent !== chu) s.textContent = chu; };
  /* Duyệt nhiều việc một lần. Đánh dấu giữ qua các trang; việc vừa đổi ngăn ở nơi khác thì tự rời khỏi danh sách đánh dấu */
  const veLoat = () => {
    const co = d.ds.filter(_pldDuyet), n = duyet_.size, tren = co.filter(v => duyet_.has(v.id)).length, het = $('[data-het-duyet]', el), nut = $('[data-duyet-loat]', el);
    $('[data-loat]', el).hidden = !co.length && !n;
    het.checked = !!co.length && tren === co.length; het.indeterminate = tren > 0 && tren < co.length; het.disabled = !co.length;
    $('[data-so-duyet]', el).textContent = n ? `Đã chọn ${n} việc` : ''; $('[data-bo-chon]', el).hidden = nut.hidden = !n; nut.textContent = `Duyệt ${n} việc đã chọn`;
    for (const o of $$('[data-chon-duyet]', oDs)) o.checked = duyet_.has(+o.dataset.chonDuyet);
  };
  const danhDuyet = (i, bat) => { if (!bat) duyet_.delete(i); else if (duyet_.size + chon_.size >= 100 && !duyet_.has(i)) App.toast('Mỗi lần chọn tối đa 100 việc', 'loi'); else duyet_.add(i); };
  let khung = '', tb = null;
  const ve_ = sang => {
    if (xem.ngan === 'tu') xem.ngan = d.dang_xem || 'het';
    moc.sv = Date.parse(d.luc); moc.may = Date.now();
    const dang = xem.ngan === 'het' ? '' : xem.ngan, chinh = d.ngan.filter(n => n.chinh), lau = Object.fromEntries(d.ngan.map(n => [n.k, n.lau])), con = new Set(d.chon), n = sanSang();
    for (const i of chon_) if (!con.has(i) && !d.ds.some(v => v.id === i && v.ngan === 'san')) chon_.delete(i);
    const conD = new Set(d.chon_duyet); for (const i of duyet_) if (!conD.has(i) && !d.ds.some(v => v.id === i && _pldDuyet(v))) duyet_.delete(i);
    /* Vùng nút chỉ dựng lại khi đổi kiểu nút, để con trỏ trả về đúng nút sau khi đóng hộp */
    plVa(oGiao, n ? gdNut(g, 0) : html`<button type="button" class="nut chinh" disabled>${icon('len')}<span>Chưa có việc đã duyệt</span></button>`); $('[data-chep-lenh]', el).hidden = !n; chuGiao();
    if (plVa(oDai, _pldDai(d, dang)) && !sang) requestAnimationFrame(() => { const o = $('.pld-o[aria-pressed=true]', oDai), t = o?.parentElement; if (t && t.scrollWidth > t.clientWidth) t.scrollLeft = o.offsetLeft - t.offsetLeft - (t.clientWidth - o.offsetWidth) / 2; });
    const bo = d.ngan.find(n => n.k === 'bo').so;
    plVa($('[data-bo-o]', el), bo ? html`<p class="nhac pld-bo"><span><b>${fmt.so(bo)} việc đã giao nhưng chưa ai làm.</b> CRM không thấy tin báo hay phần mã nào.${d.bo_so ? ` ${fmt.so(d.bo_so)} việc ghi trong Sổ yêu cầu thì không đưa về ở đây, phiên giữ việc phải tự ghi lại.` : ''}</span>${dang === 'bo' ? '' : html`<button type="button" class="nut" data-ngan="bo">Xem</button>`}${d.bo.length ? html`<button type="button" class="nut chinh" data-ve>Đưa ${fmt.so(d.bo.length)} việc về Sẵn sàng giao</button>` : ''}</p>` : '');
    plVa(oBen, _pldBen(d, dang));
    plVa(oLoc, d.mang.length > 1 || xem.mang ? html`<div class="loc">${chon('mang', d.mang.map(m => [m.k, `${m.ten} (${m.so})`]), xem.mang, { rong: 'Mọi mảng', nhan: 'Mảng tính năng' })}${xem.mang ? html`<button type="button" class="nut" data-bo>Bỏ lọc</button>` : ''}</div>` : '');
    plVa(oDoc, d.doc_ma ? '' : html`<p class="nhac">${icon('dong_ho')}<span>Máy đang đọc mã. Đọc xong thì phần mã liên quan tự hiện ở từng việc.</span></p>`);
    const pt = _v(phanTrang(d)), kieu = d.ds.length ? 'bang' + !!pt : 'trong' + xem.ngan;
    if (kieu !== khung) {
      khung = kieu;
      ve(oDs, d.ds.length ? html`<div class="bang the pld-bang">${phanTrang(d)}<table><thead><tr><th>Việc</th><th>Chặng</th><th>Đội</th><th>Phần mã liên quan</th><th><span class="an-chu">Việc cần làm</span></th></tr></thead><tbody></tbody></table></div>`
        : trong('Không có việc nào ở đây', xem.mang ? 'Bấm Bỏ lọc để xem mọi mảng.' : xem.ngan === 'het' ? 'Thêm yêu cầu ở Sổ yêu cầu để đội có việc.' : 'Bấm chặng khác ở trên để xem.'));
      tb = $('tbody', oDs); if (tb) $('.pld-bang', oDs)._pt = pt;
    } else if (tb && pt) plVaTrang(tb.closest('.pld-bang'), pt);
    if (tb) { plVaDong(tb, d.ds.map(v => [v.ma, _pldDong(v, d, chinh, lau)]), sang); for (const o of $$('[data-chon]', tb)) o.checked = chon_.has(+o.dataset.chon); }
    veLoat(); plGio(el, moc);
  };
  const lay = async (sang = true) => {
    const u = url(), r = (await plDoc(u)).d; if (u !== url()) return lay(sang);  /* vừa đổi ngăn, đổi trang hoặc đánh dấu thêm giữa chừng */
    if (!r.ds.length && r.tong && xem.trang > 1) { xem.trang = 1; return lay(sang); }
    d = r; ve_(sang); return d.dau;
  };
  ve_(false);
  const nhip = plHoi(el, PLD + '/nhip', { dau: d.dau, lay, bao: (tot, luc) => { plGio(el, moc); plLuc(oLuc, tot, luc); } });
  api._goi(PLD_NHOM).catch(() => {});  /* dựng sẵn chỉ mục mã để hộp Giao có nhóm ngay */
  /* Đổi ngăn, lọc, sang trang: lấy số mới tại chỗ, đường dẫn đổi theo để gửi link và tải lại đúng chỗ đang xem */
  const di = o => { Object.assign(xem, { trang: 1 }, o); const p = new URLSearchParams(Object.entries({ the: 'dau-vao', ngan: xem.ngan, mang: xem.mang, trang: xem.trang > 1 ? xem.trang : '' }).filter(([, v]) => v)); history.replaceState(history.state, '', '#phong-lap-trinh?' + p); oDs.setAttribute('aria-busy', 'true'); return lay(false).catch(() => App.toast('Chưa tải được, kiểm tra mạng rồi thử lại', 'loi')).finally(() => oDs.removeAttribute('aria-busy')); };
  on(el, 'click', '[data-ngan]', b => di({ ngan: b.dataset.ngan, mang: '' })); on(el, 'change', '[name=mang]', s => di({ mang: s.value })); on(el, 'click', '[data-bo]', () => di({ mang: '' }));
  on(el, 'click', '[data-trang]', b => di({ trang: +b.dataset.trang })); on(el, 'change', '[name=moi]', () => di({}));
  on(el, 'change', '[data-chon]', o => { chon_[o.checked ? 'add' : 'delete'](+o.dataset.chon); chuGiao(); });
  on(el, 'click', '[data-duyet]', b => App.lam(b, async () => { await api.post('/tt/api/so-yeu-cau/duyet', { viec: 'dat', ids: [+b.dataset.duyet], tt: 'hang', ly: '', lan: {} }); App.toast('Đã duyệt, việc chuyển sang Sẵn sàng giao'); await nhip.ngay(); }));
  on(el, 'change', '[data-chon-duyet]', o => { danhDuyet(+o.dataset.chonDuyet, o.checked); veLoat(); });
  on(el, 'change', '[data-het-duyet]', o => { for (const v of d.ds.filter(_pldDuyet)) danhDuyet(v.id, o.checked); veLoat(); });
  on(el, 'click', '[data-bo-chon]', () => { duyet_.clear(); veLoat(); });
  on(el, 'click', '[data-duyet-loat]', b => App.lam(b, async () => { const ids = [...duyet_]; try { await api.post('/tt/api/so-yeu-cau/duyet', { viec: 'dat', ids, tt: 'hang', ly: '', lan: {} }); } catch (e) { if (e.ma === 409) { duyet_.clear(); await lay(); } throw e; } duyet_.clear(); App.toast(`Đã duyệt ${ids.length} việc, chuyển sang Sẵn sàng giao`); await nhip.ngay(); veLoat(); }));
  const cacViec = async () => chon_.size ? [...chon_].slice(0, sauGiao) : (await api._goi(`${PLD}?ngan=san&moi=${sauGiao}`)).lo;
  on(el, 'click', '[data-giao-doi]', b => App.lam(b, async () => { gdGiao(await cacViec(), () => { chon_.clear(); return nhip.ngay(); }); }));
  /* Cách phụ: tự dán lệnh. CRM không biết đã dán chưa nên việc nằm riêng ở Đã chép lệnh */
  const chepLenh = async () => {
    const ids = await cacViec();
    App.modal({ tieuDe: 'Chép lệnh để tự dán', huongDan: 'phong-lap-trinh', rong: 'nho', nut: 'Chép lệnh', than: html`<p>Chép lệnh của <b>${ids.length} việc</b> rồi dán vào phiên Claude Code. Lệnh kèm đội đề xuất và phần mã liên quan của từng việc.</p><p>Các việc này chuyển sang Đã chép lệnh. Ảnh đi kèm thì tải ở <a href="#so-yeu-cau?tab=duyet&ngan=hang">Duyệt việc</a> trước khi chép.</p>`,
      luu: async () => { const r = await api.post(PLD, { ids }); await App.chep(r.chu, `Đã chép lệnh ${r.so} việc, dán vào Claude Code`); chon_.clear(); nhip.ngay(); } });
  };
  on(el, 'click', '[data-ve]', async b => { const ids = [...d.bo]; if (await App.hoi(`Đưa ${ids.length} việc về Sẵn sàng giao?`, { giaiThich: 'Việc trùng câu thì về cùng nhau. CRM không tự mở phiên mới. Phiên cũ còn chạy mà đọc việc trễ thì bạn nhận chuông.', nut: 'Đưa về' })) App.lam(b, async () => { const r = await api.post(PLD, { viec: 've', ids }); App.toast(`Đã đưa ${r.so} việc về Sẵn sàng giao`); await nhip.ngay(); }); });
  on(el, 'click', '[data-goi]', b => App.lam(b, chepLenh)); on(el, 'click', '[data-goi-phu]', b => gdMenuPhu(b, chepLenh));
};
