'use strict';
/* Xưởng ấn phẩm: đặt ảnh, landing page, báo cáo, slide. Bốn thợ ở trên, danh sách đơn ở dưới. Dữ liệu /api/dv/ap, duyệt và gửi sang Claude đi qua /api/dv/tc/luot.
   Đường dẫn: #an-pham?id=12 mở thẳng một đơn, #an-pham?dat=landing mở sẵn hộp đặt đúng loại, ?tt=cho lọc sẵn.
   Trung tâm mở cùng màn này ở Phòng Marketing, Phòng Media: Ap.man(el, q, '/<mã dự án>'). Mọi đường dữ liệu đi qua Ap.u(), mọi link màn đi qua Ap.den(), tên người lấy ở /tong, nên không dùng App.meta ở ba tệp này.
   Ap.T() tình hình bốn thợ, Ap.loai(mã), Ap.hinh(mã loại), Ap.nhan(tình trạng), Ap.links(ds, to), Ap.lai() tải lại màn đang mở; Ap.dat và Ap.themKhuon ở dv-an-pham-dat.js, Ap.mo ở dv-an-pham-mot.js */
const Ap = (() => {
  const TT = { cho_ai: ['Chờ làm', 'troi'], dang: ['Đang làm', 'xanh'], cho_duyet: ['Chờ duyệt', 'cam'], dat: ['Đạt', 'la'], hong: ['Bị dừng', 'do'], huy: ['Đã hủy', 'xam'] };
  const HINH = { anh: 'M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 5M15 9v.1', landing: 'M4 4h16v16H4zM4 8h16M8 12h8M10 16h4', bao_cao: 'M4 20h16M7 16v-5M12 16V6M17 16v-8', slide: 'M3 5h18M5 5v10h14V5M12 15v3M9 21l3-3 3 3' };
  let tong = null, goc = '', taiNap = 0;
  const nguoi = id => tong.nguoi.find(u => u.id === id);
  const mien = url => { try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return ''; } };
  return {
    T: () => tong, hinh: ma => new An(`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${HINH[ma] || HINH.anh}"/></svg>`), loai: ma => tong.loai.find(l => l.ma === ma), lai: async () => { },
    dat_goc: g => { if (g !== goc) { goc = g; tong = null; } }, goc: () => goc, u: d => goc + d, den: d => `${goc ? goc + '/' : ''}#${d}`, hd: () => goc ? 'phong-marketing' : 'an-pham',
    nguoi: (id, rong = 'Chưa có') => id ? html`<span class="co-dd">${chuDau(nguoi(id)?.name || 'Người cũ')}<span>${nguoi(id)?.name || 'Người cũ'}</span></span>` : html`<span class="dv-chua">${rong}</span>`,
    dsNguoi: giu => tong.nguoi.filter(u => u.active || u.id === giu).map(u => [u.id, u.name]), ma: () => crypto.randomUUID?.() || Date.now().toString(36) + Math.random().toString(36).slice(2),
    /* Đổi dự án lúc lượt cũ chưa về thì bỏ kết quả của lượt cũ */
    async nap() { const l = ++taiNap, t = await api.get(goc + '/api/dv/ap/tong'); if (l === taiNap) tong = t; return t; },
    nhan: t => TT[t] ? html`<span class="tc-chip cham ${TT[t][1]}">${TT[t][0]}</span>` : '',
    links: (ds, to = false) => html`<ul class="ap-links ${to ? 'to' : ''}">${ds.map(d => html`<li><a href="${d.url}" target="_blank" rel="noopener noreferrer">${icon('ra')}<span><b>${d.ten}</b><small>${mien(d.url)}</small></span></a></li>`)}</ul>`,
  };
})();
(() => {
  const LOC = [['', 'Tất cả', 'tong', 'cot', 'xanh'], ['dang', 'Đang làm', 'dang', 'sua', 'troi'], ['cho', 'Chờ duyệt', 'cho', 'dong_ho', 'cam'], ['dat', 'Đạt', 'dat', 'xong', 'la'], ['hong', 'Bị dừng', 'hong', 'dong', 'do'], ['tre', 'Trễ', 'tre', 'canh', 'do'], ['khuon', 'Khuôn', 'khuon', 'ghim', 'tim']];
  const gio = g => g == null ? '' : g < 1 ? 'dưới 1 giờ' : g < 48 ? `${fmt.so(Math.round(g))} giờ` : `${fmt.so(Math.round(g / 24))} ngày`;
  const tho = (l, dang, q, ngay) => html`<article class="ap-tho ${l.co ? '' : 'thieu'}" data-khoa="tho-${l.ma}"><header><i class="tc-hinh">${Ap.hinh(l.ma)}</i><button type="button" data-tho="${l.ma}" aria-pressed="${String(dang === l.ma)}" title="Lọc danh sách theo ${l.ten}">${l.ten}</button></header>
    <p class="ap-ta">${l.ta}</p>
    ${l.co ? html`<dl>${[['Đang làm', l.so.dang], ['Chờ duyệt', l.so.cho], ['Bị dừng', l.so.hong]].map(([t, n]) => html`<div class="${n ? '' : 'rong'} ${t === 'Bị dừng' && n ? 'xau' : ''}"><dd class="so">${fmt.so(n || 0)}</dd><dt>${t}</dt></div>`)}</dl>
      <p class="ap-do">${l.so.dat ? html`<b>${fmt.so(l.so.dat)} bài đạt</b> cả dự án, trong ${ngay} ngày. ${Math.round(l.so.ngay1 / l.so.dat * 100)}% đạt ngay vòng đầu${l.so.gio == null ? '' : `, trung bình ${gio(l.so.gio)}`}.` : 'Chưa có bài nào'}</p>
      ${q.dat ? html`<button type="button" class="nut" data-dat="${l.ma}">${icon('them')}Đặt</button>` : ''}` : html`<p class="ap-do"><b>Chưa có thợ</b></p>${q.ql ? html`<a class="nut" href="${Ap.den('tro-ly-cm?tab=kho')}">Nhập gói</a>` : ''}`}</article>`;
  const nhac = (d, them) => d.tu_gui && !them ? '' : html`<p class="nhac vang ap-nhac">${icon('canh')}<span>${d.tu_gui ? '' : html`${d.ly_do.replace(/\.$/, '')}${them ? ', phải chép tay lệnh.' : '. Đơn vẫn đặt được, phải chép tay lệnh sang Claude.'}${d.quyen.ql ? html` <a href="${Ap.den('tro-ly-cm?tab=cong&cach=phien')}">Nối với Claude</a>` : ''}`}${d.tu_gui || !them ? '' : d.quyen.ql ? '. ' : ' '}${them || ''}</span></p>`;
  const the = a => html`<article class="ap-don" data-mo="${a.id}"><p class="ap-dau"><span class="ap-loai">${Ap.hinh(a.loai)}${Ap.loai(a.loai).ten}</span>${Ap.nhan(a.tt)}${a.tre ? html`<em class="mk-co do">Trễ</em>` : ''}${a.la_khuon ? html`<em class="mk-co">Khuôn</em>` : ''}</p>
    <div class="ap-ten"><button type="button" class="dv-ten">${a.ten}</button>${Tc.diem(a.diem, { nang: a.loi_nang })}</div>
    ${a.link.length ? html`${Ap.links(a.link.slice(0, 2))}${a.link.length > 2 ? html`<p class="mo ap-con">Còn ${a.link.length - 2} link, mở đơn để xem</p>` : ''}` : html`<p class="mo ap-con">Chưa có sản phẩm</p>`}
    <footer>${a.phu_id ? chuDau(a.ten_phu || '?', 'be') : ''}<span>${a.ten_phu || 'Chưa có người đứng tên'}</span>${a.vong > 1 ? html`<span>Vòng ${a.vong}</span>` : ''}${a.han ? html`<span class="ap-han ${a.tre ? 'qua-han' : ''}">${a.tre ? hanChu(a.han) : `Hạn ${fmt.ngay(a.han).slice(0, 5)}`}</span>` : ''}</footer></article>`;

  /* goc: '' ở trong dự án, '/<mã>' khi mở từ Trung tâm. nut: chỗ đặt nút Đặt ấn phẩm khi màn ngoài đã có hàng nút, lúc đó không vẽ tên màn. them: câu nhắc của màn ngoài, ghép chung một dòng */
  Ap.man = async (el, q, goc = '', { nut, them } = {}) => {
    Ap.dat_goc(goc);
    const L = { tt: LOC.some(x => x[0] === q.tt) ? q.tt : '', loai: '', cua: '', q: '', trang: 1, moi_trang: soDong() };
    let T = await Ap.nap(), d, luot = 0;
    if (Ap.loai(q.loai)) L.loai = q.loai;
    const nutDat = T.quyen.dat ? html`<button type="button" class="nut chinh" data-dat="">${icon('them')}Đặt ấn phẩm</button>` : '';
    if (nut) { ve(nut, nutDat); nut.onclick = e => { if (e.target.closest('[data-dat]')) Ap.dat({ loai: '' }); }; }
    ve(el, html`${nut ? html`<h2 class="an-chu">Xưởng ấn phẩm</h2>` : html`<div class="dau"><h1>Xưởng ấn phẩm</h1><div class="nhom-nut">${nutDat}</div></div>`}
      <div data-nhac></div><section class="ap-tho-luoi" aria-label="Các thợ" data-tho-luoi></section><div class="dv-tt-dau" data-o></div>
      <div class="loc dv-loc"><input type="search" name="q" placeholder="Tìm tên ấn phẩm" aria-label="Tìm" enterkeyhint="search">${chon('loai', T.loai.map(l => [l.ma, l.ten]), L.loai, { rong: 'Mọi loại', nhan: 'Loại' })}${chon('cua', [['toi', 'Của tôi']], '', { rong: 'Của mọi người', nhan: 'Của ai' })}</div><div data-noi></div>`);
    const noi = $('[data-noi]', el), veTho = () => { veEm($('[data-nhac]', el), nhac(T, them)); veEm($('[data-tho-luoi]', el), html`${T.loai.map(l => tho(l, L.loai, T.quyen, T.ngay))}`); };
    const themKhuon = () => L.tt === 'khuon' && T.quyen.khuon ? html`<button type="button" class="nut" data-them-khuon>${icon('them')}Thêm khuôn bằng link</button>` : '';
    const rong = () => L.tt === 'khuon' && !L.q && !L.loai && !L.cua ? trong('Chưa có khuôn nào', 'Mở một ấn phẩm đã đạt rồi bấm Dùng làm khuôn. Đơn sau sẽ làm theo đúng kiểu đó.', themKhuon())
      : L.tt || L.q || L.loai || L.cua ? trong('Không có ấn phẩm nào khớp', 'Bỏ bớt bộ lọc để thấy thêm.', html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>`)
        : trong('Chưa có ấn phẩm nào', T.quyen.dat ? 'Bấm Đặt ấn phẩm, ghi tên sản phẩm và vài dòng mô tả. AI điền giúp phần còn lại.' : 'Ấn phẩm của bạn sẽ hiện ở đây.');
    const veDs = () => veEm(noi, html`<div class="ap-thanh">${phanTrang({ tong: d.tong, trang: d.trang, moi: d.moi_trang })}${d.ds.length ? themKhuon() : ''}</div>${d.ds.length ? html`<div class="ap-luoi">${d.ds.map(the)}</div>` : html`<div class="khoi">${rong()}</div>`}`);
    const tai = async () => {
      const l = ++luot, r = await Tc.taiCham(noi, () => App.nap(noi, () => api.get(Ap.u('/api/dv/ap'), L)), Tc.cho('the', 6));
      if (l !== luot) return; d = r;
      veEm($('[data-o]', el), Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Tình trạng', ds: LOC.map(([khoa, ten, so, ic, mau]) => ({ khoa, ten, so: d.so[so], icon: ic, mau: mau === 'do' && !d.so[so] ? 'xam' : mau })) }));
      veDs();
    };
    const taiLai = Mk.taiBao(el, noi, tai), dat = Mk.ganLoc(el, L, () => { veTho(); return taiLai(); });
    Ap.lai = async () => { if (!el.isConnected) return; await Promise.all([Ap.nap().then(t => { T = t; veTho(); }).catch(() => { }), taiLai()]); };
    on(el, 'click', '[data-tho]', b => { const k = L.loai === b.dataset.tho ? '' : b.dataset.tho; $('[name=loai]', el).value = k; dat({ loai: k }); });
    on(el, 'click', '[data-bo-loc]', () => { $('[name=q]', el).value = ''; for (const n of ['loai', 'cua']) $(`[name=${n}]`, el).value = ''; dat({ tt: '', loai: '', cua: '', q: '' }); });
    on(el, 'click', '[data-dat]', b => Ap.dat({ loai: b.dataset.dat }));
    on(el, 'click', '[data-them-khuon]', () => Ap.themKhuon(L.loai));
    on(el, 'click', '[data-mo]', (b, e) => { if (!e.target.closest('a')) App.lam(null, () => Ap.mo(+b.dataset.mo)); });
    veTho(); await tai();
    /* Mở bằng link: đợi màn gắn vào trang rồi mới mở hộp, và bỏ mã đơn khỏi địa chỉ để vẽ lại màn thì không mở thêm lần nữa */
    if (q.id || q.dat) setTimeout(() => {
      const h = location.hash, con = h.replace(/([?&])(id|dat)=[^&]*/g, '$1').replace(/&{2,}/g, '&').replace(/\?&+/, '?').replace(/[?&]+$/, '');
      if (!el.isConnected || con === h) return;
      history.replaceState(history.state, '', con);
      if (q.id) App.lam(null, () => Ap.mo(+q.id)); else Ap.dat({ loai: q.dat });
    });
  };
  if (document.documentElement.dataset.ma !== 'tt') App.page('an-pham', { ten: 'Xưởng ấn phẩm', tenMenu: 'Ấn phẩm', icon: 'bang_mau', quyen: ['lich-noi-dung'], render: (el, q) => Ap.man(el, q) });
})();
