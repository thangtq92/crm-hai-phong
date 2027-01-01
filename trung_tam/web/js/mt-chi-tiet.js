'use strict';
/* Chi tiết theo sát một mục tiêu: đường lên đích phía trên, từng kết quả (vạch nhịp, mỗi ngày còn cần, ước tính cuối kỳ, đường thực tế so kế hoạch, dải tháng, chậm ở đâu), phần chia xuống, việc, phiếu rà.
   Và khối "Mục tiêu của tôi" ở tab Việc của tôi. Dữ liệu: mt_cay.py, mt_nguoc.py */
(() => {
  const U = '/tt/api/muc-tieu';
  const duongLen = (D, m) => { const kq = []; let c = m; while (c?.cha_id && kq.length < 6) { c = D.ds.find(i => i.id === c.cha_id); if (c) kq.unshift(c); } return kq; };
  /* Câu ngắn nói đích là gì, đúng theo kiểu của chỉ số */
  MT.tuDen = k => k.an ? 'Con số chỉ người của dự án thấy' : k.giu ? `${k.giu === 1 ? 'Không quá' : 'Không dưới'} ${MT.so(k.dich, k.dv)}` : k.cong ? `Đích ${MT.so(k.dich, k.dv)}${k.dau > 0 ? `, kỳ trước ${MT.so(k.dau, k.dv)}` : ''}` : `Từ ${MT.so(k.dau, k.dv)} ${k.dich < k.dau ? 'xuống' : 'lên'} đích ${MT.so(k.dich, k.dv)}`;

  const baSo = (b, dv) => { if (!b) return ''; const tl = b.moi && b.can ? b.can / b.moi : 0;
    return html`<dl class="mt-ba"><div><dt>Mỗi ngày còn cần</dt><dd class="so">${b.can == null ? 'Đã hết kỳ' : b.can ? MT.so(b.can, dv) : 'Đã đủ đích'}</dd>${tl > 1.05 ? html`<small class="xau">gấp ${MT.viet(tl)} lần hiện nay</small>` : ''}</div><div><dt>Đang được mỗi ngày</dt><dd class="so">${b.moi == null ? 'chưa đủ số' : MT.so(b.moi, dv)}</dd><small>28 ngày qua</small></div>
      <div><dt>Ước tính cuối kỳ</dt><dd class="so">${b.du == null ? 'chưa tính được' : MT.so(b.du, dv)}</dd>${b.du_p == null ? '' : html`<small class="${b.du_p >= 98 ? 'tot' : b.du_p >= 80 ? '' : 'xau'}">bằng ${b.du_p}% đích</small>`}</div></dl>`; };
  const dai = (ds, dv) => ds.length ? html`<ol class="mt-dai">${ds.map(i => { const p = i.da == null || !i.dich ? 0 : Math.min(100, Math.round(i.da * 100 / i.dich)); return html`<li class="${i.tt} ${i.tt === 'qua' && i.da != null ? i.da >= i.dich ? 'dat' : 'hut' : ''}"><b>${MT.tenKy(i.ky)}</b><span><i style="width:${p}%"></i></span><small class="so">${i.da == null ? 'đích ' : `${MT.so(i.da, dv)} / `}${MT.so(i.dich, dv)}</small></li>`; })}</ol>` : '';
  const chia = ds => ds.map(c => { const thieu = !c.an && c.thieu > c.dich * .02; return html`<p class="mt-chia ${thieu ? 'thieu' : ''}">${icon('khach')}<span>Chia thành ${c.so} phần cho ${c.ten}${c.an ? '' : html`, cộng lại <b class="so">${MT.so(c.tong, c.dv)}</b>${thieu ? html`, còn thiếu <b class="so">${MT.so(c.thieu, c.dv)}</b>` : c.tong > c.dich * 1.02 ? `, dư ${MT.so(c.tong - c.dich, c.dv)}` : ', vừa đủ'}`}</span></p>`; });
  const motKq = (k, c, i, dang) => html`<li class="mt-k ${k.muc}" data-k="${k.id}"><div class="mt-k-dau"><b>${k.ten}</b><strong class="so">${k.an ? k.p == null ? '–' : k.p + '%' : k.nay == null ? '' : MT.so(k.nay, k.dv)}</strong></div>
      ${k.giu ? '' : MT.thanh(k.p, k.muc, k.nhip)}<div class="mt-k-phu"><small>${MT.tuDen(k)}. ${MT.nguon(k)}</small>${MT.nhan(k.muc)}</div>
      ${k.loi && k.muc !== 'sau' ? html`<p class="mt-loi nho-chu">${icon('canh')}${k.loi}</p>` : ''}${c && dang && k.nay != null ? baSo(c.bao, k.dv) : ''}${chia(k.chia)}
      ${c ? html`<details ${i ? '' : 'open'} data-ve><summary>Diễn biến${c.dai.length ? ' và từng mốc' : ''}</summary><div class="mt-bd" data-bd></div>${dai(c.dai, k.dv)}</details>` : ''}
      <div class="mt-k-nut">${MT.mat(k.ai)}<span>${k.ai?.ten || ''}</span>${c?.xich ? html`<button type="button" class="nut be" data-xich="${k.id}" aria-expanded="false">Chậm ở đâu</button>` : ''}${k.nhap && dang ? html`<button type="button" class="nut be" data-nhap="${k.id}">${icon('sua')}Nhập số</button>` : ''}${MT.quanLy() ? html`<button type="button" class="nut be" data-giao-kq="${k.id}">${icon('them')}Giao việc</button>` : ''}</div><div data-xich-than hidden></div></li>`;
  const phieu = ds => ds.length ? html`<section><h3>Phiếu rà gần đây</h3><ul class="mt-phieu-ra">${ds.slice(0, 4).map(r => html`<li class="${MT.TIN[r.tin][2]}"><i></i><div><p><b>${r.ai?.ten || ''}</b> <time>tuần ${fmt.ngayNgan(r.tuan)}</time></p>${r.an ? html`<small>Lời ghi chỉ người của dự án thấy</small>` : html`${r.vuong ? html`<p>Vướng: ${r.vuong}</p>` : ''}${r.toi ? html`<p>Tuần tới: ${r.toi}</p>` : ''}`}</div></li>`)}</ul></section>` : '';

  /* Thẻ ghi đủ số việc, ở đây chỉ kể 12 việc đầu và việc mình được xem: nói rõ phần còn lại */
  const conViec = C => { const con = C.viec_tong - C.viec.length, cau = [con > 0 && `Còn ${fmt.so(con)} việc nữa ở tab Bảng việc`, C.viec_khac > 0 && `Có thêm ${fmt.so(C.viec_khac)} việc của người khác, chỉ quản lý của họ thấy`].filter(Boolean); return cau.length ? html`<p class="mo nho-chu">${cau.join('. ')}.</p>` : ''; };

  MT.veChiTiet = async (h, D, m) => {
    const luot = h._luot = (h._luot || 0) + 1, len = duongLen(D, m), con = D.ds.filter(i => i.cha_id === m.id), sua = D.sua && !MT.quaKy(D), dang = m.muc !== 'sau'; h._m = m;
    const ra = C => ve(h, html`${len.length ? html`<nav class="mt-duong" aria-label="Góp vào">${len.map(c => html`<button type="button" data-toi="${c.id}">${c.ten}</button>${icon('phai')}`)}<b>${m.ten}</b></nav>` : ''}
      <header class="mt-ct-dau"><div>${MT.nhanCap(m)}<h2>${m.ten}</h2><p>${MT.mat(m.ai)}<span>${m.ai?.ten || ''} chịu trách nhiệm</span>${MT.nhan(m.muc)}</p>${m.vi_sao ? html`<p class="mo nho-chu">Vì sao: ${m.vi_sao}</p>` : ''}</div>${sua ? html`<button type="button" class="nut-icon" data-them-mt aria-label="Sửa, chia xuống, bỏ mục tiêu">${icon('ba_cham')}</button>` : ''}</header>
      <ul class="mt-ks">${m.kq.map((k, i) => motKq(k, C?.kq.find(c => c.id === k.id), i, dang))}</ul>
      ${con.length || sua && m.cap !== 'ng' ? html`<section><h3>Chia xuống ${con.length ? dem(con.length) : ''}${sua && m.cap !== 'ng' ? html`<button type="button" class="nut-chu" data-chia>${con.length ? 'Chia thêm' : 'Chia cho phòng, người'}</button>` : ''}</h3>${con.length ? html`<ul class="mt-con-ds">${con.map(c => html`<li><button type="button" data-toi="${c.id}">${MT.mat(c.ai)}<span><b>${c.ten}</b><small>${c.phong || c.ai?.ten || ''}</small></span><strong class="so ${c.muc}">${c.p == null ? '–' : c.p + '%'}</strong></button></li>`)}</ul>` : ''}</section>` : ''}
      ${C ? html`<section><h3>Việc đang làm</h3>${C.viec.length ? html`<ul class="mt-con">${C.viec.map(MT.dongViec)}</ul>${conViec(C)}` : html`<p class="mo nho-chu">${m.kq.some(k => k.viec.mo) ? 'Việc đang mở là của người khác, chỉ quản lý của họ thấy.' : 'Chưa có việc nào cho mục tiêu này.'}</p>`}</section>${phieu(C.ra)}` : html`<p class="mo nho-chu" data-cho>Đang lấy diễn biến…</p>`}`);
    if (!h._gan) ganNut(h); ra(null); let C; try { C = await api.get(U + '/mot', { id: m.id }); } catch (e) { const p = $('[data-cho]', h); if (p && luot === h._luot) p.textContent = e.message; return; }
    if (luot !== h._luot || !h.isConnected) return; ra(C);
    const bieu = dt => { const k = m.kq.find(i => i.id === +dt.closest('[data-k]').dataset.k), c = C.kq.find(i => i.id === k.id), noi = $('[data-bd]', dt); if (!dt.open || noi.childElementCount || !c) return;
      BD.duong(noi, { nhan: c.duong.ngay.map(n => fmt.ngayNgan(n)), cao: 150, dang: k.dv === '%' ? 'pt' : 'so', moTa: `${k.ten}: thực tế so với kế hoạch`, loat: [{ ten: 'Thực tế', so: c.duong.that }, { ten: k.giu ? 'Giới hạn' : 'Kế hoạch', so: c.duong.ke, truoc: true }] }); };
    $$('[data-ve]', h).forEach(d => { bieu(d); d.addEventListener('toggle', () => bieu(d)); });
  };
  const ganNut = h => {
    h._gan = true; const tim = id => h._m.kq.find(k => k.id === +id), sau = f => { h.closest('dialog.keo')?.dong(); f(); };
    on(h, 'click', '[data-toi]', b => MT.chonMt(+b.dataset.toi)); on(h, 'click', '[data-viec]', b => MT.moViec(+b.dataset.viec));
    on(h, 'click', '[data-nhap]', b => MT.nhapSo(tim(b.dataset.nhap))); on(h, 'click', '[data-giao-kq]', b => MT.giao({ kq_id: +b.dataset.giaoKq, kq_ten: tim(b.dataset.giaoKq).ten, ai: tim(b.dataset.giaoKq).ai?.id }));
    on(h, 'click', '[data-chia]', () => sau(() => MT.moDat(h._m.quy, null, { cha: h._m })));
    on(h, 'click', '[data-them-mt]', b => { const x = h._m; App.menu(b, [{ ten: 'Sửa mục tiêu', icon: 'sua', lam: () => sau(() => MT.moDat(x.quy, x)) }, { ten: 'Bỏ mục tiêu', icon: 'xoa', do: true, lam: async () => { if (await App.hoi(`Bỏ mục tiêu "${x.ten}"?`, { nut: 'Bỏ mục tiêu', nguy: true, giaiThich: 'Việc đã giao và các mục tiêu bên dưới vẫn còn, chuyển lên góp vào mục tiêu phía trên.' }) && await App.lam(null, () => api.post(U + '/bo', { id: x.id }), 'Đã bỏ mục tiêu')) sau(App.lamMoi); } }]); });
    on(h, 'click', '[data-xich]', async b => { const t = $('[data-xich-than]', b.closest('[data-k]')), mo = t.hidden; t.hidden = !mo; b.setAttribute('aria-expanded', String(mo)); if (!mo || t.childElementCount) return; ve(t, html`<p class="mo nho-chu">Đang so từng mắt xích…</p>`);
      try { ve(t, matXich(await api.get(U + '/mat-xich', { id: b.dataset.xich }))); } catch (e) { ve(t, html`<p class="nho-chu">${e.message}</p>`); } });
  };
  /* So từng mắt xích: khách, tỷ lệ chốt, giá trị đơn, hoàn. Hụt nhiều nhất đứng đầu */
  const KHUYEN = { khach_ngay: 'Xem lại quảng cáo và nguồn khách trước.', chot: 'Nghe lại cuộc gọi, tin nhắn: khách có vào mà chưa thành đơn.', gia_moi: 'Thêm combo hoặc món mua kèm cho đơn đầu.', hoan: 'Gọi xác nhận trước khi gửi, xem lý do hoàn.', cu_ngay: 'Gọi lại khách đã mua, đúng ngày hẹn.', gia_cu: 'Mời khách cũ mua combo.' };
  const matXich = r => { const hut = r.ds.filter(i => i.lech <= -5); return !r.ds.length ? html`<p class="mo nho-chu">${r.loi || 'Kỳ này chưa đủ số để so từng mắt xích.'}</p>` : html`<div class="mt-xich"><p>${hut.length ? html`Hụt nhiều nhất: <b>${hut[0].ten.toLowerCase()}</b>. ${KHUYEN[hut[0].khoa]}` : 'Không mắt xích nào hụt quá 5%.'}</p><ul>${r.ds.map(i => html`<li class="${i.lech <= -20 ? 'nguy' : i.lech <= -5 ? 'cham' : 'kip'}"><span>${i.ten}</span><b class="so">${MT.soDv(i.that, i.dv)}</b><small class="so">${r.moc === 'dinh' ? 'định' : 'trước'} ${MT.soDv(i.ke, i.dv)}</small></li>`)}</ul><small class="mo">${r.moc === 'dinh' ? 'So với mức đã định lúc đặt mục tiêu.' : 'So với 90 ngày trước kỳ này.'}</small></div>`; };

  /* ---------- Mục tiêu của tôi ---------- */
  MT.veCuaToi = async h => {
    const D = await api.get(U + '/cua-toi'), ra = D.ds.filter(m => m.chua_ra).length;
    ve(h, html`<h2>Mục tiêu của tôi</h2>${ra ? html`<button type="button" class="nut mt-ra-nhac" data-ra>${icon('lich')}Rà ${ra} mục tiêu, hạn ${D.ra.han}</button>` : ''}${D.ds.length ? D.ds.map(m => html`<article class="mt-mt"><button type="button" class="mt-mt-ten" data-di="${m.id}">${m.ten}</button>${m.duong.length ? html`<small>Góp vào: ${m.duong.map(d => d.ten).join(', rồi tới ')}</small>` : ''}${m.vi_sao ? html`<small>${m.vi_sao}</small>` : ''}
        <ul>${m.kq.map(k => html`<li><p><span>${k.ten}</span><strong class="so">${k.an ? k.p == null ? '–' : k.p + '%' : k.nay == null ? `đích ${MT.so(k.dich, k.dv)}` : `${MT.so(k.nay, k.dv)} / ${MT.so(k.dich, k.dv)}`}</strong></p>${k.giu ? '' : MT.thanh(k.p, k.muc, k.nhip)}<p class="mt-mt-can">${k.nay == null && !k.an ? html`<span>Chưa có số, CRM lấy lại trong ít phút</span>` : k.bao?.can ? html`<span>Mỗi ngày cần <b class="so">${MT.so(k.bao.can, k.dv)}</b></span>` : ''}${k.viec_toi ? html`<span>${k.viec_toi} việc của bạn góp vào đây</span>` : ''}${k.nhap ? html`<button type="button" class="nut be" data-nhap="${k.id}">${icon('sua')}Nhập số</button>` : ''}</p></li>`)}</ul></article>`) : html`<p class="mo">Quý này bạn chưa đứng tên mục tiêu nào. Hỏi quản lý xem việc của bạn góp vào mục tiêu nào.</p>`}`);
    on(h, 'click', '[data-ra]', () => MT.ra()); on(h, 'click', '[data-di]', b => App.diToi('muc-tieu', { tab: 'muc-tieu', mt: b.dataset.di }));
    on(h, 'click', '[data-nhap]', b => MT.nhapSo(D.ds.flatMap(m => m.kq).find(k => k.id === +b.dataset.nhap)));
  };
})();
