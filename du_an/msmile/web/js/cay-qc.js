'use strict';
/* Popup cây chiến dịch, nhóm, quảng cáo như Trình quản lý quảng cáo. App.cayQC({ goc, lay, camp, tk, nhom, qc, tenPage })
   lay(cap) trả bảng số của cấp đó trong camp, nên số ở đây cộng lại đúng bằng dòng vừa bấm. Mẫu quảng cáo: ads_cay.py */
(() => {
  Object.assign(_i, { cq_mo: 'M9 6l6 6-6 6', cq_phat: 'M8 5l11 7-11 7z', cq_ngoai: 'M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5', cq_lui: 'M15 6l-6 6 6 6', cq_nhom: 'M4 5h16v5H4zM4 14h16v5H4z', cq_camp: 'M3 7a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z' });
  const NUT = { MESSAGE_PAGE: 'Gửi tin nhắn', SHOP_NOW: 'Mua ngay', LEARN_MORE: 'Tìm hiểu thêm', ORDER_NOW: 'Đặt hàng', SIGN_UP: 'Đăng ký', CALL_NOW: 'Gọi ngay', GET_OFFER: 'Nhận ưu đãi', WHATSAPP_MESSAGE: 'Gửi tin nhắn', CONTACT_US: 'Liên hệ', BUY_NOW: 'Mua ngay', WATCH_MORE: 'Xem thêm', SUBSCRIBE: 'Đăng ký' };
  const TT = { ACTIVE: 'Đang chạy', PAUSED: 'Đã tắt', CAMPAIGN_PAUSED: 'Camp đang tắt', ADSET_PAUSED: 'Nhóm đang tắt', PENDING_REVIEW: 'Đang duyệt', IN_PROCESS: 'Đang xử lý', DISAPPROVED: 'Bị từ chối', WITH_ISSUES: 'Đang có lỗi', ARCHIVED: 'Đã lưu trữ', DELETED: 'Đã xóa', PREAPPROVED: 'Đã duyệt trước', PENDING_BILLING_INFO: 'Chờ thanh toán' };
  const KHONG = { chi: 0, don: 0, dt: 0, roas: null, tin_nhan: 0 }, CHUA = 'Chưa rõ';

  App.cayQC = async ({ goc, lay, camp, tk = '', nhom = '', qc = '', tenPage = x => x }) => {
    const { roas, tien: gon } = App.ads, so = v => Number(v || 0).toLocaleString('vi-VN');
    let S = null, F = null, dang = qc, loi = '';
    const dong = new Set();
    const d = App.modal({ tieuDe: 'Chiến dịch', huongDan: 'phan-tich', rong: 'cq-hop', than: html`<div class="cq"><div class="cq-cay" data-cay><p class="mo cq-cho">Đang lấy số…</p></div><div class="cq-xem" data-xem></div></div>` });
    const khung = $('.cq', d), oCay = $('[data-cay]', d), oXem = $('[data-xem]', d);
    ve($('header h2', d), html`<span class="cq-tieu" title="${camp}">${camp}</span>`);

    const cham = b => b == null ? '' : html`<i class="cq-cham ${b ? 'bat' : ''}" title="${b ? 'Đang chạy' : 'Đang tắt'}"></i>`;
    const kq = r => html`<span class="cq-so"><span>${gon(r.chi)}</span><span>${so(r.don)} đơn</span><b>${r.chi ? `ROAS ${roas(r.roas ?? r.dt / r.chi)}` : ''}</b></span>`;
    const anh = (a, co) => a.anh ? anhSP({ ma: a.ten, anh: [a.anh] }, co) : html`<span class="anh-sp trong-anh ${co}" aria-hidden="true">${icon(a.video ? 'cq_phat' : 'hop')}</span>`;

    /* Ghép số của CRM với mẫu của Facebook. Quảng cáo chưa tiêu tiền trong khoảng đang xem vẫn hiện, số để 0 */
    const ghep = () => {
      const qcs = new Map((S?.qc || []).map(r => [r.id, { ...r }]));
      for (const a of F?.qc || []) { const cu = qcs.get(a.id); qcs.set(a.id, { ...KHONG, ...cu, ...a, nhom: cu?.nhom && cu.nhom !== CHUA ? cu.nhom : a.nhom || CHUA, anh: cu?.anh || a.anh || '', co_mau: true }); }
      const ns = new Map(); for (const r of S?.nhom || []) ns.set(r.ten, { ...KHONG, ...r, bai: [] });
      for (const g of F?.nhom || []) ns.set(g.ten, { ...KHONG, ...ns.get(g.ten), ...g, bai: [] });
      for (const a of qcs.values()) { const t = a.nhom || CHUA; if (!ns.has(t)) ns.set(t, { ...KHONG, ten: t, bai: [] }); ns.get(t).bai.push(a); }
      const xep = (a, b) => (b.bat === true) - (a.bat === true) || b.chi - a.chi;
      return [...ns.values()].map(g => ({ ...g, bai: g.bai.sort(xep) })).sort(xep);
    };
    let cay = [];
    const moi = id => cay.flatMap(g => g.bai).find(a => a.id === id);

    const veCay = () => {
      cay = ghep(); const cuon = oCay.scrollTop, t = cay.reduce((o, g) => ({ chi: o.chi + g.chi, don: o.don + g.don, dt: o.dt + g.dt }), { ...KHONG }), bai = cay.reduce((n, g) => n + g.bai.length, 0);
      if (!dang || !moi(dang)) dang = (nhom && cay.find(g => g.ten === nhom) || cay.find(g => g.bai.length))?.bai[0]?.id || '';
      ve(oCay, html`<div class="cq-camp">${icon('cq_camp')}<div><b title="${camp}">${camp}</b><small>${[tk, `${cay.length} nhóm`, `${bai} quảng cáo`].filter(Boolean).join(' · ')}</small>${kq(t)}</div>${cham(F?.camp?.length ? F.camp.some(c => c.bat) : null)}</div>
        ${cay.map((g, i) => html`<div class="cq-nhom"><button type="button" class="cq-nhom-dau" data-nhom="${i}" aria-expanded="${String(!dong.has(g.ten))}">${icon('cq_mo')}${icon('cq_nhom')}<span><b title="${g.ten}">${g.ten}</b>${kq(g)}</span>${cham(g.bat)}</button>
          <div class="cq-bai-ds" ${dong.has(g.ten) ? html`hidden` : ''}>${g.bai.map(a => html`<button type="button" class="cq-bai" data-bai="${a.id}" aria-pressed="${String(a.id === dang)}">${anh(a, 'be')}<span><b title="${a.ten}">${a.ten}</b>${kq(a)}</span>${cham(a.bat)}</button>`)}${g.bai.length ? '' : html`<p class="mo">Chưa có quảng cáo</p>`}</div></div>`)}
        ${cay.length ? '' : trong('Chưa có nhóm nào', 'Chiến dịch này chưa có số trong khoảng đang xem.')}`);
      oCay.scrollTop = cuon;
    };
    const veXem = () => {
      const a = moi(dang); if (!a) return ve(oXem, F ? trong('Chọn một quảng cáo để xem mẫu') : html`<p class="mo cq-cho">Đang lấy mẫu từ Facebook…</p>`);
      const page = tenPage(a.page || cay.find(g => g.bai.includes(a))?.page || '') || 'Page', la = a.video || a.loai === 'VIDEO', dan = a.bai ? `https://www.facebook.com/${a.bai}` : a.video ? `https://www.facebook.com/watch/?v=${a.video}` : a.xem, act = F?.camp?.[0]?.tk_id;
      const hinh = html`${anh(a, 'lon')}${la ? html`<span class="cq-phat">${icon('cq_phat')}</span>` : ''}`, ngoai = (href, chu, lop = '') => html`<a class="nut ${lop}" href="${href}" target="_blank" rel="noopener noreferrer">${chu}${icon('cq_ngoai')}</a>`;
      ve(oXem, html`<button type="button" class="nut cq-lui" data-lui>${icon('cq_lui')}Danh sách quảng cáo</button>
        <div class="cq-doi"><article class="cq-mau"><header><span class="cq-page" aria-hidden="true">${page.trim()[0]?.toUpperCase() || 'P'}</span><div><b>${page}</b><small>Được tài trợ</small></div></header>
          ${a.chu ? html`<p class="cq-chu" data-chu>${a.chu}</p><button type="button" class="cq-them" data-them hidden>Xem thêm</button>` : html`<p class="cq-chu mo">${F ? a.co_mau ? 'Facebook không trả về chữ của mẫu này. Mở bài viết để xem.' : 'Chưa có chữ của mẫu này.' : 'Đang lấy chữ từ Facebook…'}</p>`}
          ${dan ? html`<a class="cq-hinh" href="${dan}" target="_blank" rel="noopener noreferrer" aria-label="${la ? 'Xem video' : 'Xem bài'} trên Facebook">${hinh}</a>` : html`<div class="cq-hinh">${hinh}</div>`}
          ${a.tieu_de || a.nut ? html`<footer><div><b>${a.tieu_de}</b>${a.mo_ta ? html`<small>${a.mo_ta}</small>` : ''}</div>${a.nut && a.nut !== 'NO_BUTTON' ? html`<span class="cq-cta">${NUT[a.nut] || a.nut.replace(/_/g, ' ').toLowerCase()}</span>` : ''}</footer>` : ''}</article>
        <div class="cq-ben"><h3>${a.ten}</h3>${a.tt ? html`<span class="tt ${a.bat ? 'tot' : ''}">${TT[a.tt] || a.tt}</span>` : ''}${a.so_ban > 1 ? html`<p class="mo">Mẫu này có ${a.so_ban} bản chữ, đang hiện bản đầu.</p>` : ''}
          <dl>${[['Chi phí', gon(a.chi)], ['Đơn', so(a.don)], ['Doanh thu', gon(a.dt)], ['ROAS', a.chi ? roas(a.roas ?? a.dt / a.chi) : '–'], ['Tin nhắn', so(a.tin_nhan)], ['Chi mỗi đơn', a.don ? gon(a.chi / a.don) : '–']].map(([t, v]) => html`<div><dt>${t}</dt><dd class="so">${v}</dd></div>`)}</dl>
          <div class="cq-nut">${dan ? ngoai(dan, la ? 'Mở video đang chạy' : 'Mở bài đang chạy', 'chinh') : ''}${a.xem && a.xem !== dan ? ngoai(a.xem, 'Mở bản xem trước quảng cáo') : ''}${/^\d+$/.test(a.id) ? ngoai(`https://adsmanager.facebook.com/adsmanager/manage/ads?${act ? `act=${act}&` : ''}selected_ad_ids=${a.id}`, 'Trình quản lý quảng cáo') : ''}</div>${loi ? html`<p class="nhac vang">${icon('canh')}<span>${loi}</span></p>` : ''}</div></div>`);
      const c = $('[data-chu]', oXem); if (c && c.scrollHeight > c.clientHeight + 4) $('[data-them]', oXem).hidden = false;
    };
    const veHet = () => { veCay(); veXem(); };
    /* Ảnh mẫu: hỏi cả camp một lượt, ảnh đã có trong kho thì về ngay */
    const layAnh = async () => {
      const ids = cay.flatMap(g => g.bai).filter(a => /^\d{5,30}$/.test(a.id) && !a.anh).map(a => a.id);
      for (let i = 0; i < ids.length && d.isConnected; i += 30) {
        const r = await api.post(goc + '/mau', { ids: ids.slice(i, i + 30) }).catch(() => null); if (!r || !d.isConnected) return;
        for (const ds of [S?.qc, F?.qc]) for (const a of ds || []) if (r.anh[a.id]) a.anh = r.anh[a.id];
        veHet();
      }
    };

    on(d, 'click', '[data-nhom]', b => { const g = cay[+b.dataset.nhom].ten; if (!dong.delete(g)) dong.add(g); veCay(); $(`[data-nhom="${b.dataset.nhom}"]`, d)?.focus(); });
    on(d, 'click', '[data-bai]', b => { dang = b.dataset.bai; $$('[data-bai]', oCay).forEach(x => x.setAttribute('aria-pressed', String(x === b))); veXem(); oXem.scrollTop = 0; if (dienThoai()) { khung.classList.add('mo-mau'); khung.closest('.than').scrollTop = 0; } });
    on(d, 'click', '[data-lui]', () => khung.classList.remove('mo-mau'));
    on(d, 'click', '[data-them]', b => { $('[data-chu]', oXem).classList.add('het'); b.hidden = true; });
    if (qc && dienThoai()) khung.classList.add('mo-mau');

    const crm = Promise.all([lay('nhom'), lay('qc')]).then(([a, b]) => { S = { nhom: a.ds, qc: b.ds }; }).catch(e => { S = { nhom: [], qc: [] }; loi = e.message; });
    const mau = api.post(goc + '/cay', { ten: camp, tk }).then(r => { F = r; loi = r.loi || loi; }).catch(e => { F = { qc: [], nhom: [], camp: [] }; loi = e.message; });
    crm.then(() => d.isConnected && veHet());
    await Promise.all([crm, mau]); if (!d.isConnected) return;
    veHet(); layAnh();
  };
})();
