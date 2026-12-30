'use strict';
/* Màn Kinh doanh: Luồng (marketing sang kinh doanh sang sau bán), Bàn giao, Cơ hội, Khách, Phân tích. Ngăn cơ hội ở kd-co-hoi.js, hồ sơ khách ở kd-khach.js, phân tích ở kd-phan-tich.js */
(() => {
  const TAB = [['luong', 'Luồng việc'], ['giao', 'Bàn giao'], ['co-hoi', 'Cơ hội'], ['khach', 'Khách 360'], ['phan-tich', 'Phân tích']];
  const CHANG = { nuoi: ['Marketing nuôi', 'loa', 'xanh', '#khach-muc-tieu'], giao: ['Chờ kinh doanh nhận', 'chuong', 'cam', '#kinh-doanh?tab=giao'], ban: ['Đang bán', 'dich', 'tim', '#kinh-doanh?tab=co-hoi'], chot: ['Đã thắng', 'xong', 'la', '#kinh-doanh?tab=co-hoi&tt=thang'], sau: ['Sau bán', 'may', 'ngoc', '#kinh-doanh?tab=khach&loc=da_mua'] };
  const thieu = ds => ds.length ? html`<span class="mo">Còn thiếu: ${ds.map(t => t[0].toLowerCase() + t.slice(1)).join('; ')}</span>` : html`<em class="mk-co kd-du">Đủ chín</em>`;

  /* Hộp bàn giao, dùng ở tab Bàn giao và hồ sơ khách */
  App.giaoKd = (kh, sau) => { const ma = Dv.maMoi(); App.modal({ tieuDe: `Bàn giao ${kh.ten}`, nut: 'Bàn giao', than: html`<div class="luoi mot">${kh.thieu.length ? html`<p class="nhac vang">${icon('canh')}<span><b>Khách chưa đủ chín.</b> ${kh.thieu.join('; ')} là phần chưa có. Vẫn bàn giao được nếu khách đang cần gấp, kinh doanh sẽ thấy phần còn thiếu.</span></p>` : ''}
      ${o('Dự án, thiết bị khách cần', Kd.oChu('ten', '', 200, { goi: 'Ví dụ: Cổng trục 50 tấn cho bãi container' }), { bat: true })}${o('Tóm tắt cho kinh doanh', Kd.oDai('tom_tat', kh.nhu_cau || '', 3000, 5), { bat: true, goi: 'Khách cần gì, đã nói chuyện với ai, tới đâu' })}${o('Người nhận', chon('den_id', Mk.dsNguoi(), '', { rong: 'Để quản lý kinh doanh chia' }), { goi: `Kinh doanh phải trả lời trong ${Kd.k().ngay_nhan} ngày làm việc` })}</div>`,
    luu: async f => { if (!f.ten) throw new Error('Nhập dự án hoặc thiết bị khách cần'); if (f.tom_tat.length < 10) throw new Error('Tóm tắt rõ hơn để kinh doanh hiểu'); await Kd.gui('/giao', { ...f, abm_id: kh.id, ma_gui: ma }); App.toast('Đã bàn giao'); await sau(); } }); };

  const manLuong = async el => {
    const d = await api.get('/api/dv/kd/luong');
    ve(el, html`<ol class="kd-luong">${d.chang.map((c, i) => { const [ten, ic, mau, href] = CHANG[c.khoa]; const trong_ = html`<i>${icon(ic)}</i><small>${i + 1}. ${ten}</small><b class="so">${fmt.so(c.so)}</b><span>${c.phu}</span>`; return html`<li class="tm-${mau}">${c.khoa === 'nuoi' && !App.co('chien-dich') ? html`<div>${trong_}</div>` : html`<a href="${href}">${trong_}</a>`}</li>`; })}</ol>
      <section class="khoi"><h2>Việc chờ bạn</h2>${d.viec.length ? html`<ul class="kd-viec">${d.viec.map(v => html`<li><button type="button" ${v.ch_id ? html`data-ch="${v.ch_id}"` : html`data-toi-giao`}><em class="mk-co ${v.m === 'xam' ? '' : v.m}">${v.loai}</em><span><b>${v.ten}</b><small>${v.nd}</small></span><time class="${v.m === 'do' ? 'qua-han' : 'mo'}">${v.ngay ? fmt.ngay(v.ngay) : ''}</time></button></li>`)}</ul>` : trong('Không có việc nào đang chờ bạn', 'Phiếu bàn giao, việc tiếp theo, báo giá chờ duyệt và tài liệu cần làm sẽ hiện ở đây.')}</section>
      <details class="kd-cach"><summary>${icon('xuong')}Hai phòng phối hợp thế nào</summary><ol><li><b>Marketing nuôi khách</b> ở màn Khách mục tiêu tới khi đủ năm điều: biết nhu cầu, biết ít nhất 3 vai quyết định, khách đã trả lời, đã chấm điểm, biết tiêu chuẩn.</li><li><b>Bàn giao</b> kèm tóm tắt. Kinh doanh nhận hoặc trả lại trong ${Kd.k().ngay_nhan} ngày làm việc. Trả lại phải ghi thiếu gì.</li><li><b>Kinh doanh theo cơ hội</b>. Sang báo giá, đấu thầu, thắng thì giai đoạn ở Khách mục tiêu tự đổi theo.</li><li><b>Cần tài liệu</b> thì nhờ marketing ngay trong cơ hội, có người làm và ngày cần.</li><li><b>Thắng hay thua đều ghi lý do</b>. Phân tích gom lại để marketing biết nên tìm khách nào, viết gì.</li></ol></details>`);
    on(el, 'click', '[data-ch]', b => App.lam(b, () => App.moCoHoi(+b.dataset.ch)));
    on(el, 'click', '[data-toi-giao]', () => { location.hash = '#kinh-doanh?tab=giao'; });
  };

  const manGiao = async (el, q) => {
    const L = { tt: q.tt || '0', trang: 1, moi_trang: soDong() }, k = Kd.k();
    ve(el, html`<div class="dv-tt-dau" data-o></div><div data-noi></div><div data-san></div>`);
    const noi = $('[data-noi]', el); let d;
    const the = g => html`<article class="khoi kd-giao"><header><div><small class="mo">${hangK(g.hang)} ${g.nuoc}</small><h3><a href="#kinh-doanh?tab=khach&id=${g.abm_id}">${g.khach}</a></h3></div><span class="mk-tt ${Kd.MAU_G[g.tt]}">${k.giao[g.tt]}</span></header><p><b>${g.ten}</b></p><p class="xuong">${g.tom_tat}</p>${g.thieu.length ? html`<p>${thieu(g.thieu)}</p>` : ''}
      ${g.tt === 2 ? html`<p class="nhac vang">${icon('canh')}<span><b>${k.tra[g.ma_tra]}.</b> ${g.ly_do}</span></p>` : ''}<footer><span>${Mk.nguoi(g.boi, 'Marketing')}${icon('phai')}${Mk.nguoi(g.den_id, 'Chưa chia')}</span><small class="${g.qua ? 'qua-han' : 'mo'}">${g.tt ? fmt.gio(g.xong_luc) : `Trả lời trước hết ngày ${fmt.ngay(g.han)}`}</small></footer>
      ${g.nut.length || g.ch_id ? html`<div class="dv-viec">${g.nut.includes('nhan') ? html`<button type="button" class="nut chinh" data-nhan="${g.id}">Nhận, mở cơ hội</button>` : ''}${g.nut.includes('tra') ? html`<button type="button" class="nut" data-tra="${g.id}">Trả lại</button>` : ''}${g.nut.includes('chia') ? html`<button type="button" class="nut" data-chia="${g.id}">Chia người</button>` : ''}${g.nut.includes('rut') ? html`<button type="button" class="nut" data-rut="${g.id}">Rút phiếu</button>` : ''}${g.ch_id ? html`<button type="button" class="nut" data-ch="${g.ch_id}">Mở cơ hội</button>` : ''}</div>` : ''}</article>`;
    const tai = async () => {
      d = await App.nap(noi, () => api.get('/api/dv/kd/giao', L));
      veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Tình trạng phiếu', ds: k.giao.map((t, i) => ({ khoa: String(i), ten: t, so: d.so[i], icon: ['dong_ho', 'xong', 'lui', 'xoa'][i], mau: ['cam', 'la', 'do', 'xam'][i] })) }));
      veEm(noi, d.ds.length ? html`${phanTrang(d)}<div class="kd-luoi">${d.ds.map(the)}</div>` : html`<div class="khoi">${trong('Không có phiếu nào', L.tt === '0' ? 'Marketing bàn giao thì phiếu hiện ở đây.' : '')}</div>`);
      veEm($('[data-san]', el), d.san_sang.length ? html`<section class="khoi kd-san"><h2>Khách marketing đang nuôi</h2><p class="mo">Xếp khách gần đủ điều kiện lên trước.</p><ul>${d.san_sang.map(s => html`<li><div><b><a href="#kinh-doanh?tab=khach&id=${s.id}">${s.ten}</a></b><small>${thieu(s.thieu)}</small></div>${s.giao ? html`<button type="button" class="nut ${s.thieu.length ? '' : 'chinh'}" data-giao="${s.id}">Bàn giao</button>` : ''}</li>`)}</ul></section>` : '');
    };
    const goi = Mk.taiBao(el, noi, tai), tim = i => d.ds.find(g => g.id === +i), tra = (g, b) => Kd.gui('/giao/tra-loi', { id: g.id, ...b });
    Mk.ganLoc(el, L, goi);
    on(el, 'click', '[data-ch]', b => App.lam(b, () => App.moCoHoi(+b.dataset.ch)));
    on(el, 'click', '[data-giao]', b => App.giaoKd(d.san_sang.find(s => s.id === +b.dataset.giao), goi));
    on(el, 'click', '[data-nhan]', b => App.lam(b, async () => { const r = await tra(tim(b.dataset.nhan), { viec: 'nhan' }); await goi(); App.moCoHoi(r.ch_id); }, 'Đã nhận, cơ hội đã mở'));
    on(el, 'click', '[data-rut]', b => App.lam(b, async () => { if (await App.hoi('Rút phiếu bàn giao này?', { nut: 'Rút phiếu' })) { await tra(tim(b.dataset.rut), { viec: 'rut' }); await goi(); } }));
    on(el, 'click', '[data-chia]', b => { const g = tim(b.dataset.chia); App.modal({ tieuDe: 'Chia người nhận', rong: 'nho', than: html`<div class="luoi mot">${o('Người nhận', chon('den_id', Mk.dsNguoi(g.den_id), g.den_id || '', { rong: 'Chọn người' }), { bat: true })}</div>`, luu: async f => { await tra(g, { viec: 'chia', ...f }); App.toast('Đã chia'); await goi(); } }); });
    on(el, 'click', '[data-tra]', b => { const g = tim(b.dataset.tra); App.modal({ tieuDe: `Trả lại ${g.khach}`, rong: 'nho', nut: 'Trả lại', than: html`<div class="luoi mot">${o('Vì sao', chon('ma_tra', Kd.doi(k.tra), '', { rong: 'Chọn lý do' }), { bat: true })}${o('Marketing cần làm thêm gì', Kd.oDai('ly_do', '', 1000), { bat: true })}</div>`, luu: async f => { if (!f.ma_tra) throw new Error('Chọn lý do'); await tra(g, { viec: 'tra', ...f }); App.toast('Đã trả lại marketing'); await goi(); } }); });
    await goi();
  };
  const hangK = h => h ? html`Hạng ${h}.` : '';

  const manCoHoi = async (el, q) => {
    const k = Kd.k(), L = { q: '', ai: q.ai || '', kieu_mua: '', tt: q.tt || 'mo', trang: 1, moi_trang: soDong() }; let xem = q.tt ? 'ds' : nho.lay('kd-xem') === 'ds' ? 'ds' : 'bang', d, luot = 0;
    ve(el, html`<div class="dv-tt-dau" data-o></div><div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm cơ hội, khách, thiết bị, đối thủ" aria-label="Tìm cơ hội" enterkeyhint="search">${chon('xem', [['bang', 'Theo bước'], ['ds', 'Bảng']], xem, { nhan: 'Cách xem' })}${chon('ai', [['toi', 'Của tôi'], ['-', 'Chưa có người'], ...Mk.dsNguoi()], L.ai, { rong: 'Mọi người phụ trách', nhan: 'Người phụ trách' })}${chon('kieu_mua', Kd.doi(k.kieu_mua), '', { rong: 'Mọi cách mua', nhan: 'Cách mua' })}</div><div data-noi></div>`);
    const noi = $('[data-noi]', el), t = k.quyen.tien;
    const phu = h => [h.thiet_bi, h.tai && `${Kd.so1(h.tai)} tấn`, h.so_luong && `${h.so_luong} bộ`].filter(Boolean).join(', ');
    const the = h => html`<article class="dv-the kd-the" data-mo="${h.id}"><small class="mo">${h.khach}</small><button type="button" class="dv-ten">${h.ten}</button>${t ? html`<b>${Kd.giaTri(h)}</b>` : ''}<p>${Kd.canh(h.canh, 1)}</p><footer>${h.lam_id ? ddNV(h.lam_id) : ''}<span class="mo">${h.lam_id ? App.tenNV(h.lam_id) : 'Chưa có người'}</span><small class="so mo">${h.chot_ngay ? 'chốt ' + fmt.ngayNgan(h.chot_ngay) : ''}</small></footer></article>`;
    const VE = {
      bang: () => html`<div class="dv-kb kd-kb">${d.cot.map((c, i) => html`<section><h3 class="m-${Kd.MAU[i]}"><i></i>${k.buoc[i]}<span class="so">${c.so}</span></h3>${t ? html`<p class="kd-tong"><b class="so">${Kd.gon(c.vnd) || '0đ'}</b>${c.chua ? html`<small class="mo">${c.chua} chưa có giá</small>` : ''}</p>` : ''}<div>${c.ds.map(the)}${c.so ? '' : html`<p class="mo">Trống</p>`}</div>${c.so > c.ds.length ? html`<p class="mo">Còn ${c.so - c.ds.length}, xem ở Bảng.</p>` : ''}</section>`)}</div>`,
      ds: () => html`<div class="bang the">${phanTrang(d)}${d.ds.length ? html`<table class="dv-bang kd-bang"><thead><tr><th>Cơ hội</th><th>Bước</th>${t ? html`<th>Giá trị</th>` : ''}<th>Phụ trách</th><th>Hạn nộp</th><th>Dự kiến chốt</th><th>Việc tiếp theo</th></tr></thead><tbody>${d.ds.map(h => html`<tr data-mo="${h.id}"><td class="dau-the"><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${[h.ma, h.khach, phu(h)].filter(Boolean).join(', ')}</small><span class="dv-dau">${Kd.canh(h.canh)}</span></td><td data-nhan="Bước">${Kd.buoc(h.buoc)}</td>${t ? html`<td data-nhan="Giá trị">${Kd.giaTri(h)}</td>` : ''}<td data-nhan="Phụ trách">${Mk.nguoi(h.lam_id)}</td><td data-nhan="Hạn nộp" class="bo-dd">${Kd.ngay(h.han_nop)}</td><td data-nhan="Dự kiến chốt" class="bo-dd">${Kd.ngay(h.chot_ngay)}</td><td data-nhan="Việc tiếp theo">${h.tiep ? html`${fmt.ngay(h.tiep_ngay)}<small class="mo">${h.tiep}</small>` : html`<span class="mo">${h.buoc > 3 ? '' : 'Chưa có'}</span>`}</td></tr>`)}</tbody></table>` : trong('Không có cơ hội nào khớp', 'Nhận phiếu bàn giao từ marketing, hoặc bấm Thêm cơ hội.')}</div>`,
    };
    const tai = async () => {
      const l = ++luot, { tt, trang, moi_trang, ...loc } = L; let bang, ds;
      await App.nap(noi, async () => { [ds, bang] = await Promise.all([api.get('/api/dv/kd/ch', xem === 'ds' ? L : { ...loc, moi_trang: 1 }), xem === 'bang' ? api.get('/api/dv/kd/ch/bang', loc) : null]); return ds; });
      if (l !== luot) return; d = bang || ds; const s = ds.so, O = (khoa, ten, so, ic, mau) => ({ khoa, ten, so, icon: ic, mau: so ? mau : 'xam' });
      veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: xem === 'ds' ? L.tt : '', nhan: 'Tình trạng', ds: [O('mo', 'Đang mở', s.mo, 'dich', 'xanh'), O('nop', 'Sắp tới hạn nộp', s.nop, 'dong_ho', 'do'), O('viec', 'Thiếu, quá việc tiếp theo', s.viec, 'canh', 'do'), O('im', '14 ngày im lặng', s.im, 'chat', 'cam'), O('thang', 'Thắng', s.thang, 'xong', 'la'), O('thua', 'Thua', s.thua, 'dong', 'xam')] }));
      veEm(noi, VE[xem]());
    };
    const goi = Mk.taiBao(el, noi, tai), doiXem = v => { xem = v; nho.dat('kd-xem', v); $('[name=xem]', el).value = v; ve(noi, ''); };
    on(el, 'click', '[data-loc]', () => { if (xem !== 'ds') doiXem('ds'); });
    on(el, 'change', '[name=xem]', s => doiXem(s.value));
    Mk.ganLoc(el, L, () => { delete L.xem; return goi(); });
    on(el, 'click', '[data-mo]', b => App.lam(b, () => App.moCoHoi(+b.dataset.mo)));
    await goi();
  };

  App.page('kinh-doanh', {
    ten: 'Kinh doanh', icon: 'dich', nhom: 'Kinh doanh', quyen: ['kinh-doanh'],
    async render(el, q) {
      await Kd.nap();
      const tab = TAB.some(t => t[0] === q.tab) ? q.tab : 'luong', ghi = Kd.k().quyen.ghi;
      const nut = tab === 'khach' && !q.id ? html`<button type="button" class="nut chinh" data-them-khach>${icon('them')}Thêm khách</button>` : tab === 'co-hoi' ? html`<button type="button" class="nut chinh" data-them-ch>${icon('them')}Thêm cơ hội</button>` : '';
      ve(el, html`<div class="dau"><div><h1>Kinh doanh</h1></div><div class="nhom-nut">${ghi ? nut : ''}</div></div><nav class="tab gach" aria-label="Phần">${TAB.map(([m, t]) => html`<button type="button" data-tab="${m}" aria-pressed="${String(m === tab)}">${t}</button>`)}</nav><div data-tab-noi></div>`);
      on(el, 'click', '[data-tab]', b => { location.hash = '#kinh-doanh?tab=' + b.dataset.tab; });
      on(el, 'click', '[data-them-ch]', b => App.lam(b, () => App.suaCoHoi()));
      on(el, 'click', '[data-them-khach]', () => App.themKhachB2b());
      const noi = $('[data-tab-noi]', el);
      await ({ luong: manLuong, giao: manGiao, 'co-hoi': manCoHoi, khach: App.manKhach360, 'phan-tich': App.manPhanTich })[tab](noi, q);
      if (q.ch) setTimeout(() => { history.replaceState(history.state, '', '#kinh-doanh?tab=' + tab); App.moCoHoi(+q.ch); });
    },
  });
})();
