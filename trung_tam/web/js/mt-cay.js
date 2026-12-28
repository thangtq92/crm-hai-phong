'use strict';
/* Tab Mục tiêu: chọn kỳ, bốn ô lọc, việc cần xử lý, đề xuất chờ duyệt, cây mục tiêu bấm mở được. Chi tiết ở mt-chi-tiet.js, theo sát tuần ở mt-ra.js, hộp đặt ở mt-dat.js. Dữ liệu: mt_cay.py */
(() => {
  const U = '/tt/api/muc-tieu', gap = new Set();
  let D, S = { loc: '', chon: 0, xem: 'cay' };
  const con = id => D.ds.filter(m => m.cha_id === id), laCan = m => D.can.some(c => c.mt === m.id), LOC = { cham: m => ['cham', 'nguy'].includes(m.muc), can: laCan, ra: m => m.chua_ra, toi: m => m.cua === 'toi' };
  const hop = m => !S.loc || LOC[S.loc](m) || con(m.id).some(hop);

  /* ---------- Đầu màn ---------- */
  const dauMan = () => { const nam = MT.laNam(D.quy), truoc = MT.quaKy(D), conN = Math.max(0, soNgay(homNay(), D.den) + 1), chua = D.nhip === 0 && homNay() < D.tu;
    return html`<div class="mt-dau"><div class="ns-thang"><button type="button" class="nut-icon" data-quy="-1" aria-label="Kỳ trước">${icon('trai')}</button><b class="so">${MT.chuQuy(D.quy)}</b><button type="button" class="nut-icon" data-quy="1" aria-label="Kỳ sau">${icon('phai')}</button></div>
      <button type="button" class="nut be mt-nam" data-nam aria-pressed="${String(nam)}">${nam ? 'Xem theo quý' : 'Cả năm'}</button>
      <p class="mt-nhip">${chua ? `Bắt đầu ${fmt.ngay(D.tu)}` : truoc ? 'Đã xong' : html`Đã qua <b class="so">${D.nhip}%</b>, còn <b class="so">${conN}</b> ngày`}</p>
      <div class="tab mt-xem" role="group" aria-label="Cách xem">${[['cay', 'Cây mục tiêu'], ['tuan', 'Theo tuần']].map(([k, t]) => html`<button type="button" data-xem="${k}" aria-pressed="${String(S.xem === k)}">${t}</button>`)}</div>
      ${!truoc && (D.sua || D.de_xuat) ? html`<button type="button" class="nut" data-dat>${icon('them')}${D.sua ? 'Đặt mục tiêu' : 'Đề xuất mục tiêu'}</button>` : ''}</div>`; };
  const oLoc = () => { const dem = k => D.ds.filter(LOC[k]).length; return Tam.nhom({ thuoc: 'data-loc', dang: S.loc, nhan: 'Lọc mục tiêu', ds: [
    { khoa: 'toi', ten: 'Của tôi', icon: 'nguoi', mau: 'xanh', so: dem('toi'), phu: 'đứng tên hoặc có việc' }, { khoa: 'cham', ten: 'Chậm nhịp', icon: 'dong_ho', mau: 'cam', so: dem('cham'), phu: `trên ${D.ds.length} mục tiêu` },
    { khoa: 'can', ten: 'Cần xử lý', icon: 'canh', mau: 'do', so: D.ds.filter(laCan).length, phu: 'CRM thấy chỗ chưa ổn' }, { khoa: 'ra', ten: 'Chưa rà tuần này', icon: 'lich', mau: 'tim', so: dem('ra'), phu: `hạn ${D.ra.han}` }] }); };

  /* ---------- Cần xử lý ---------- */
  const NUT = { sua_dv: c => `Sửa thành ${MT.tienChu(c.dung)}`, sua: () => 'Sửa', them: () => 'Thêm vào', giao: () => 'Giao việc', chia: () => 'Chia tiếp', ra: () => 'Rà ngay', xem: () => 'Xem' };
  const theCan = () => { const ds = D.can.filter(c => S.loc !== 'can' || D.ds.some(m => m.id === c.mt)), nhom = [...new Set(ds.map(c => c.mt))], hien = S.het ? nhom : nhom.slice(0, 2); if (!ds.length) return '';
    return html`<section class="khoi mt-can"><h2>${icon('canh')}Cần xử lý ${dem(ds.length)}</h2>${hien.map(id => { const cua = ds.filter(c => c.mt === id), ca = S.het ? cua : cua.slice(0, 1); return html`<div class="mt-can-nhom"><button type="button" class="mt-can-ten" data-chon="${id}">${cua[0].ten}</button><ul>${ca.map(c => html`<li class="${c.nang >= 2 ? 'nang' : ''}"><span><b>${c.chu}</b><small>${c.vi}</small></span>${NUT[c.viec] ? html`<button type="button" class="nut be" data-lam="${D.can.indexOf(c)}">${NUT[c.viec](c)}</button>` : ''}</li>`)}</ul></div>`; })}
      ${!S.het && (nhom.length > 2 || ds.length > hien.reduce((t, id) => t + Math.min(1, ds.filter(c => c.mt === id).length), 0)) ? html`<button type="button" class="nut-chu" data-het-can>Xem hết ${ds.length} điều</button>` : ''}</section>`; };

  /* ---------- Đề xuất ---------- */
  const theCho = () => D.cho.length ? html`<section class="khoi mt-cho"><h2>${icon('hop')}Đề xuất mục tiêu ${dem(D.cho.length)}</h2>${D.cho.map(d => html`<article><header>${MT.mat(d.gui)}<div><b>${d.ten}</b><small>${d.gui?.ten || ''} đề xuất, ${MT.nhanCap(d)} ${MT.chuQuy(d.quy).toLowerCase()}</small></div>${d.tt === 'tra' ? html`<span class="tt xau">Bị trả lại</span>` : d.duyet ? '' : html`<span class="tt chu-y">Chờ duyệt</span>`}</header>
      ${d.tra ? html`<p class="mt-tra">${d.tra}</p>` : ''}<ul>${d.kq.map(k => html`<li><span>${k.ten}</span><b class="so">${k.an ? 'Số được giấu' : `${k.giu === 1 ? 'không quá ' : k.giu === 2 ? 'không dưới ' : ''}${MT.so(k.dich, k.dv)}`}</b></li>`)}</ul>${d.con.length ? html`<p class="nho-chu mo">Đã chia cho ${d.con.length} người</p>` : ''}
      <footer>${d.duyet ? d.kq.some(k => k.an) ? html`<p class="nho-chu mo">Có số của dự án bạn không thuộc, nhờ Chủ hệ thống duyệt.</p>` : html`<button type="button" class="nut chinh be" data-duyet="${d.id}">${icon('xong')}Duyệt</button><button type="button" class="nut be" data-tra="${d.id}">Trả lại</button>` : d.cua_toi ? html`<button type="button" class="nut be" data-sua-dx="${d.id}">${icon('sua')}Sửa</button><button type="button" class="nut be" data-rut="${d.id}">Rút lại</button>` : ''}</footer></article>`)}</section>` : '';

  /* ---------- Cây ---------- */
  const viecCua = m => m.kq.reduce((t, k) => ({ mo: t.mo + k.viec.mo, tre: t.tre + k.viec.tre }), { mo: 0, tre: 0 });
  const nut = m => { const c = con(m.id).filter(hop), dong = gap.has(m.id) && !S.loc, v = viecCua(m);
    return html`<li class="mt-nut-cay ${m.cap}">${c.length ? html`<button type="button" class="mt-mo" data-gap="${m.id}" aria-expanded="${String(!dong)}" aria-label="${dong ? 'Mở' : 'Gập'} ${c.length} mục tiêu bên dưới">${icon('xuong')}</button>` : html`<i class="mt-mo"></i>`}
      <button type="button" class="mt-the ${S.chon === m.id ? 'dang' : ''} ${S.loc && !LOC[S.loc](m) ? 'nhat' : ''}" data-chon="${m.id}"><span class="mt-the-dau">${MT.nhanCap(m)}${m.cua === 'toi' ? html`<em>Của tôi</em>` : ''}${m.quy === D.nay || m.ra ? MT.chamTin(m.ra) : ''}</span><b>${m.ten}</b>
        <span class="mt-the-so">${MT.thanh(m.p, m.muc, m.kq.find(k => !k.giu)?.nhip ?? D.nhip)}<strong class="so ${m.muc}">${m.p == null ? '–' : m.p + '%'}</strong></span>
        <small>${MT.mat(m.ai)}<span>${m.ai?.ten || 'Chưa có người'}</span>${v.mo ? html`<i class="${v.tre ? 'mt-tre' : ''}">${v.mo} việc${v.tre ? `, ${v.tre} trễ` : ''}</i>` : ''}${m.chua_ra ? html`<i>chưa rà</i>` : ''}</small></button>
      ${c.length && !dong ? html`<ul>${c.map(nut)}</ul>` : ''}</li>`; };
  const cay = () => { const goc = con(null).filter(hop); return goc.length ? html`<ul class="mt-cay">${goc.map(nut)}</ul>` : html`<div class="khoi">${trong('Không có mục tiêu nào khớp ô đang chọn', 'Bấm lại ô đó để xem tất cả.')}</div>`; };
  const trongRong = () => { const dat = !MT.quaKy(D) && (D.sua || D.de_xuat); return html`<section class="khoi mt-rong"><div><h2>${MT.chuQuy(D.quy)} chưa có mục tiêu</h2><p class="mo">${dat ? 'Đặt tối đa 3 mục tiêu. Mỗi mục tiêu có 2 tới 4 kết quả đo bằng số.' : 'Người quản lý đặt xong thì mục tiêu hiện ở đây.'}</p>${dat ? html`<button type="button" class="nut chinh" data-dat>${icon('them')}${D.sua ? 'Đặt mục tiêu đầu tiên' : 'Đề xuất mục tiêu'}</button>` : ''}</div>
      <ol>${[['Muốn đạt gì', 'Doanh số, khách mua lại, hạng mục nghiệm thu'], ['Đo bằng gì', 'Một số cuối, một số dẫn tới nó, một giới hạn chất lượng'], ['Chia cho ai', 'Từng dự án, phòng, người, cộng lại đủ đích'], ['Rà mỗi tuần', 'Ba câu ngắn, thấy ngay chỗ vướng']].map(([a, b]) => html`<li><b>${a}</b><small>${b}</small></li>`)}</ol><p class="mt-mau-link"><button type="button" class="nut-chu" data-xem-mau>Xem mẫu làm theo</button></p></section>`; };

  const veThan = el => {
    const h = $('[data-cay-than]', el), rong = !D.ds.length;
    ve(h, html`${rong ? '' : oLoc()}${theCho()}${theCan()}${rong ? trongRong() : S.xem === 'tuan' ? html`<div data-tuan></div>` : html`<div class="mt-doi"><div>${cay()}</div><aside class="khoi mt-ct" data-ct></aside></div>`}`);
    if (S.xem === 'tuan' && !rong) return MT.veTuan($('[data-tuan]', h), D, S.loc ? m => LOC[S.loc](m) : null);
    if (!rong && matchMedia('(min-width: 1181px)').matches) { const m = D.ds.find(i => i.id === S.chon); if (m) MT.veChiTiet($('[data-ct]', h), D, m); }
  };
  const chon = (el, id) => { const m = D.ds.find(i => i.id === id); if (!m) return; S.chon = id;
    if (matchMedia('(min-width: 1181px)').matches && S.xem === 'cay') { $$('.mt-the', el).forEach(b => b.classList.toggle('dang', +b.dataset.chon === id)); MT.veChiTiet($('[data-ct]', el), D, m); }
    else App.modal({ tieuDe: MT.CAP[m.cap][0] === 'Cá nhân' ? 'Mục tiêu cá nhân' : 'Chi tiết mục tiêu', keo: true, rong: 'mt-keo', than: html`<div class="mt-ct"></div>`, mo: d => MT.veChiTiet($('.mt-ct', d), D, m) }); };
  MT.chonMt = id => { const d = $('dialog.mt-keo[open]'); if (d) d.dong(); const el = $('[data-cay]'); if (el) chon(el, id); };

  /* ---------- Bấm ---------- */
  const lamCan = async (el, b, c) => { const m = D.ds.find(i => i.id === c.mt), k = m?.kq.find(i => i.id === c.kq);
    if (c.viec === 'sua_dv') return await App.lam(b, () => api.post(U + '/sua-don-vi', { id: c.kq }), `Đã sửa "${k?.ten || ''}" thành ${MT.tienChu(c.dung)}`) && App.lamMoi();
    if (c.viec === 'ra') return MT.ra(); if (c.viec === 'giao') return MT.giao({ kq_id: m.kq[0]?.id, kq_ten: m.kq[0]?.ten, ai: m.kq[0]?.ai?.id }); if (c.viec === 'xem') return chon(el, c.mt);
    MT.moDat(m.quy, c.viec === 'chia' ? null : m, c.viec === 'chia' ? { cha: m } : {}); };
  const traLai = id => App.modal({ tieuDe: 'Trả lại đề xuất', rong: 'nho', nut: 'Trả lại', than: o('Cần sửa gì', html`<textarea name="ly_do" rows="3" maxlength="300" placeholder="Ví dụ: đích còn thấp hơn nhịp đang chạy"></textarea>`), luu: async f => { await api.post(U + '/duyet', { id, dong_y: false, ly_do: f.ly_do }); App.toast('Đã trả lại, người đề xuất thấy ngay'); App.lamMoi(); } });
  MT.veCay = async (el, q) => {
    D = await api.get(U + '/cay', q.quy ? { quy: q.quy } : {}); if (S.quy !== D.quy) S = { loc: '', chon: 0, xem: S.xem, quy: D.quy };
    if (q.xem) S.xem = q.xem === 'tuan' ? 'tuan' : 'cay'; if (+q.mt) S.chon = +q.mt;
    if (!D.ds.some(m => m.id === S.chon)) S.chon = (D.ds.find(m => m.id === D.can[0]?.mt) || D.ds.find(m => m.cua === 'toi' && m.quy === D.quy) || D.ds.find(m => m.quy === D.quy) || D.ds[0])?.id || 0;
    ve(el, html`<div data-cay>${dauMan()}<div class="mt-than" data-cay-than></div></div>`); veThan(el);
    const di = o => App.diToi('muc-tieu', { tab: 'muc-tieu', quy: D.quy, ...o });
    on(el, 'click', '[data-quy]', b => di({ quy: MT.congQuy(D.quy, +b.dataset.quy) }));
    on(el, 'click', '[data-nam]', () => di({ quy: MT.laNam(D.quy) ? (D.nay.slice(0, 4) === D.quy.slice(0, 4) ? D.nay : D.quy.slice(0, 5) + '1') : D.quy.slice(0, 5) + '0' }));
    on(el, 'click', '[data-xem]', b => { S.xem = b.dataset.xem; $$('[data-xem]', el).forEach(i => i.setAttribute('aria-pressed', String(i === b))); veThan(el); });
    on(el, 'click', '[data-loc]', b => { S.loc = S.loc === b.dataset.loc ? '' : b.dataset.loc; veThan(el); });
    on(el, 'click', '[data-dat]', () => MT.moDat(D.quy)); on(el, 'click', '[data-xem-mau]', () => App.diToi('muc-tieu', { tab: 'mau' }));
    on(el, 'click', '[data-het-can]', () => { S.het = true; veThan(el); }); on(el, 'click', '[data-lam]', b => lamCan(el, b, D.can[+b.dataset.lam]));
    on(el, 'click', '[data-gap]', b => { const id = +b.dataset.gap; gap.has(id) ? gap.delete(id) : gap.add(id); veThan(el); $(`[data-gap="${id}"]`, el)?.focus(); });
    on(el, 'click', '[data-chon]', b => chon(el, +b.dataset.chon));
    on(el, 'click', '[data-duyet]', async b => { if (await App.lam(b, () => api.post(U + '/duyet', { id: +b.dataset.duyet, dong_y: true }), 'Đã duyệt, mục tiêu có hiệu lực')) App.lamMoi(); }); on(el, 'click', '[data-tra]', b => traLai(+b.dataset.tra));
    on(el, 'click', '[data-sua-dx]', b => { const d = D.cho.find(i => i.id === +b.dataset.suaDx); MT.moDat(d.quy, d); });
    on(el, 'click', '[data-rut]', async b => { if (await App.hoi('Rút đề xuất này?', { nut: 'Rút lại', nguy: true, giaiThich: 'Người duyệt sẽ không thấy đề xuất nữa.' }) && await App.lam(b, () => api.post(U + '/rut', { id: +b.dataset.rut }), 'Đã rút đề xuất')) App.lamMoi(); });
    if (q.ra) { history.replaceState(history.state, '', '#muc-tieu?tab=muc-tieu'); setTimeout(() => MT.ra()); } else if (+q.mt && !matchMedia('(min-width: 1181px)').matches) setTimeout(() => chon(el, +q.mt));
  };
})();
