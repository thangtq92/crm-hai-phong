'use strict';
/* Phòng Media: bảng Sản xuất (video nào đang ở bước nào), Kế hoạch, Kho mẫu. Thêm video ở media-them.js, ngăn kéo một video ở media-xem.js, video đã làm và tab Kết quả ở media-kq.js */
const Md = {
  D: null, COT: 6, /* cột của bảng, từ Đề bài tới Đăng và đo; video đã có số nằm ở tab Kết quả */
  async nap() { return Md.D ||= await api.get('/api/media/chon'); },
  sua: () => App.co('media_ghi'), duyet: () => App.co('media_duyet'),
  link: (u, chu = 'Mở link', lop = 'md-link') => /^https?:\/\//i.test(u || '') ? html`<a class="${lop}" href="${u}" target="_blank" rel="noopener noreferrer">${icon('ra')}${chu}</a>` : '',
  bia: t => t.bia ? html`<img class="md-bia" src="${GOC}/api/media/anh?ma=${encodeURIComponent(t.bia)}" alt="" loading="lazy">` : '',
  sach: q => Object.fromEntries(Object.entries(q).filter(([, v]) => v !== '' && v != null)),
};
(() => {
  const MAN = 'phong-media', MAU = ['#2f62b5', '#7d68c4', '#e2852a', '#1f8f7a', '#c9508a', '#2d9bc7'], CUA_MAU = { minh: 'la', doi_thu: 'do', tham_khao: 'xanh' };
  const di = (q, them) => App.diToi(MAN, Md.sach({ ...q, ...them }));
  const han = t => !t.han ? html`<span class="mo">Chưa đặt hạn</span>` : html`<span class="${t.tre ? 'md-tre' : ''}">${t.tre ? 'Trễ, đăng ' : 'Đăng '}${fmt.ngayNgan(t.han)}</span>`;
  const tag = (chu, mau = '') => html`<em class="md-tag ${mau}">${chu}</em>`, BUOC_KE = ['Làm tiếp đề bài', 'Viết rồi gửi duyệt', 'Chờ duyệt kịch bản', 'Đưa vào hàng đợi', 'Chờ duyệt video'];
  const lam = l => l.tt === 'cho_duyet_chi' ? tag('Chờ duyệt chi', 'vang') : l.tt === 'cho_tram' ? tag('Chờ trạm lấy') : l.tt === 'hong' ? tag('Trạm báo hỏng', 'do') : l.tt === 'dang_lam' ? tag(`${l.viec === 'sua' ? 'Đang sửa' : 'Đang dựng'}${l.phan_tram ? ` ${l.phan_tram}%` : ''}`, 'la') : tag(BUOC_KE[3]);
  /* Nhãn nói việc kế tiếp của thẻ, nhìn là biết kẹt ở đâu */
  const ke = t => t.tra && !(t.buoc === 3 && t.lenh) ? tag('Bị trả lại', 'do') : t.buoc === 5 ? t.lich ? tag('Chờ nhập số') : tag('Đưa vào lịch đăng', 'vang') : t.buoc === 3 && t.lenh ? lam(t.lenh) : tag(BUOC_KE[t.buoc], [2, 4].includes(t.buoc) ? 'vang' : '');
  const the = t => html`<button type="button" class="md-the ${t.tre ? 'tre' : ''}" data-xem="${t.id}">${Md.bia(t)}<b>${t.ten}</b>
    <span class="md-phu">${[Md.D.kenh[t.kenh]?.ten?.split(' ')[0], t.kho, t.giay ? t.giay + ' giây' : '', t.loat_id ? 'video ' + t.loat_so : ''].filter(Boolean).join(' · ') || 'Bản nháp'}</span>${ke(t)}
    <span class="md-chan">${han(t)}${ddNV(t.giu_id)}</span></button>`;

  const bang = async (host, q) => {
    const d = await api.get('/api/media/bang', { q: q.q, nguoi: q.nguoi, can: q.can, loat: q.loat }), cot = d.cot.slice(0, Md.COT), tong = cot.reduce((a, c) => a + c.so, 0), loc = q.q || q.nguoi || q.can || q.loat;
    ve(host, html`${tong || loc ? html`${Tam.nhom({ thuoc: 'data-can', dang: q.can, nhan: 'Lọc video', ds: [{ khoa: '', ten: 'Đang làm', so: d.o.tong, icon: 'cot', mau: 'troi' }, { khoa: 'tre', ten: 'Trễ kế hoạch', so: d.o.tre, icon: 'dong_ho', mau: 'do' }, { khoa: 'duyet', ten: 'Chờ duyệt', so: d.o.duyet, icon: 'xong', mau: 'vang' }, { khoa: 'chi', ten: 'Chờ duyệt chi', so: d.o.chi, icon: 'tien', mau: 'cam' }, { khoa: 'tram', ten: 'Trong hàng đợi', so: d.o.tram, icon: 'may', mau: 'la' }] })}
      <div class="loc"><input type="search" name="q" value="${q.q || ''}" placeholder="Tìm video, sản phẩm" aria-label="Tìm video">${nvChon('nguoi', +q.nguoi || '', { rong: 'Mọi người giữ', nhan: 'Người giữ' })}${q.loat ? html`<button type="button" class="nut" data-bo-loat>${icon('dong')}Đang xem một loạt</button>` : ''}${Md.duyet() ? html`<button type="button" class="nut md-nut-tram" data-mo-tram>${icon('may')}Trạm dựng</button>` : ''}</div>` : ''}
      ${tong ? html`<div class="md-bang">${cot.map((c, i) => html`<section class="md-cot" style="--m:${MAU[i]}"><h2><span>${c.ten}</span><b class="so">${c.so}</b></h2><div class="md-ds" data-cot="${c.buoc}">${c.ds.map(the)}</div>
        ${c.ds.length < c.so ? html`<button type="button" class="nut md-them-the" data-nua="${c.buoc}">Xem thêm ${c.so - c.ds.length}</button>` : ''}${c.so ? '' : html`<p class="mo md-rong-cot">Không có video</p>`}</section>`)}</div>`
        : html`<div class="khoi">${loc ? trong('Không có video nào khớp', 'Bỏ bớt điều kiện lọc.') : trong('Chưa có video nào', 'Dán một video hoặc kịch bản mẫu, trả lời vài câu, phần mềm gợi ý dạng video và dựng khung kịch bản.', html`<div class="md-nuts">${Md.sua() ? html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm video</button>` : ''}${Md.duyet() ? html`<button type="button" class="nut" data-mau-thu>Xem thử với dữ liệu mẫu</button>` : ''}</div>`)}</div>`}`);
    on(host, 'click', '[data-nua]', b => App.lam(b, async () => {
      const ds = $(`[data-cot="${b.dataset.nua}"]`, host), r = await api.get('/api/media/bang', { q: q.q, nguoi: q.nguoi, can: q.can, loat: q.loat, cot: b.dataset.nua, tu: ds.children.length });
      ds.insertAdjacentHTML('beforeend', html`${r.ds.map(the)}`.toString()); const con = cot[+b.dataset.nua].so - ds.children.length; if (con > 0 && r.ds.length) b.textContent = `Xem thêm ${con}`; else b.remove();
    }));
    return { mau: cot.some(c => c.ds.some(t => t.mau)) };
  };

  const TAT = { kich_ban: 'Viết', duyet_kb: 'Duyệt', quay: 'Quay', dung: 'Dựng', duyet: 'Xem lại', dang: 'Đăng' };
  const keHoach = async (host, q) => {
    const d = await api.get('/api/media/dong', { q: q.q, trang: q.trang, moi: soDong() }), nay = homNay();
    const tu = d.ds.flatMap(t => t.ke.map(k => k.tu)).concat(nay).sort()[0], den = d.ds.map(t => t.han).concat(congNgay(nay, 7)).sort().at(-1), dai = Math.max(1, soNgay(tu, den) + 1), cho = n => soNgay(tu, n) / dai * 100;
    ve(host, html`${d.ds.length ? html`${phanTrang(d)}<div class="khoi md-lich"><div class="md-truc"><span>${tu < nay ? fmt.ngayNgan(tu) : 'Hôm nay'}</span>${tu < nay ? html`<i style="left:${cho(nay)}%">Hôm nay</i>` : ''}<span>${fmt.ngayNgan(den)}</span></div>
      ${d.ds.map(t => html`<button type="button" class="md-hang" data-xem="${t.id}"><span class="md-hang-ten"><b>${t.ten}</b><small class="${t.tre ? 'md-tre' : 'mo'}">${Md.D.buoc[t.buoc]}, ${t.tre ? 'trễ, ' : ''}đăng ${fmt.ngayNgan(t.han)}</small></span>
        <span class="md-duong"><u style="left:${cho(nay)}%"></u>${t.ke.map(k => html`<i class="${k.xong ? 'xong' : k.den < nay ? 'tre' : ''}" title="${k.ten}: ${fmt.ngayNgan(k.tu)} đến ${fmt.ngayNgan(k.den)}, ${k.ten_vai}" style="left:${cho(k.tu)}%;width:${Math.max(1.5, (soNgay(k.tu, k.den) + 1) / dai * 100)}%;">${TAT[k.buoc] || k.ten}</i>`)}</span></button>`)}
      <p class="md-chu"><span><i class="xong"></i>Đã xong</span><span><i></i>Sắp làm</span><span><i class="tre"></i>Trễ</span></p></div>` : html`<div class="khoi">${trong('Chưa có kế hoạch', 'Đặt hạn đăng cho video, phần mềm tự tính lùi từng bước.')}</div>`}`);
    return {};
  };

  const khoMau = async (host, q) => {
    const d = await api.get('/api/media/mau', { q: q.q, cua: q.cua, trang: q.trang, moi: soDong() }), tong = Object.values(d.dem).reduce((a, b) => a + b, 0);
    ve(host, html`${tong ? Tam.nhom({ thuoc: 'data-cua', dang: q.cua, nhan: 'Mẫu của ai', ds: [{ khoa: '', ten: 'Tất cả mẫu', so: tong, icon: 'kho', mau: 'troi' }, ...Object.entries(Md.D.cua).map(([k, t]) => ({ khoa: k, ten: t, so: d.dem[k] || 0, icon: { minh: 'nguoi', doi_thu: 'dich', tham_khao: 'tim' }[k], mau: CUA_MAU[k] }))] }) : ''}
      <div class="loc"><input type="search" name="q" value="${q.q || ''}" placeholder="Tìm mẫu, đối thủ" aria-label="Tìm mẫu">${Md.sua() ? html`<button type="button" class="nut" data-them-mau>${icon('them')}Thêm mẫu</button>` : ''}</div>${phanTrang(d)}
      ${d.ds.length ? html`<div class="md-kho">${d.ds.map(m => html`<button type="button" class="khoi md-mau" data-mau="${m.id}">${Md.bia(m)}<span class="md-mau-dau"><em class="md-tag ${CUA_MAU[m.cua]}">${m.doi_thu || Md.D.cua[m.cua]}</em>${m.dang ? html`<small class="mo">${Md.D.dang[m.dang]?.ten || ''}</small>` : ''}</span><b>${m.ten}</b>${m.hoc.length ? html`<ul>${m.hoc.map(h => html`<li>${h}</li>`)}</ul>` : html`<span class="mo">Chưa ghi điểm học được</span>`}<small class="mo">Dùng cho ${m.dung} video</small></button>`)}</div>`
        : html`<div class="khoi">${trong(q.q || q.cua ? 'Không có mẫu nào khớp' : 'Kho mẫu đang trống', 'Dán link video của đối thủ, hoặc dán lời kịch bản hay để cả đội học theo.')}</div>`}`);
    return {};
  };

  App.page(MAN, {
    ten: 'Phòng Media', icon: 'loa',
    async render(el, q) {
      await Md.nap();
      const VE = { bang, 'ke-hoach': keHoach, mau: khoMau, 'ket-qua': Md.ketQua }, tab = VE[q.tab] ? q.tab : 'bang';
      ve(el, html`<div class="dau md-dau"><div><h1>Phòng Media</h1><p>Từ mẫu tham khảo tới kịch bản, video, lịch đăng và số đo</p></div>${Md.sua() ? html`<button type="button" class="nut chinh" data-them>${icon('them')}Thêm video</button>` : ''}</div>
        <div class="tab gach" role="group" aria-label="Phần của Phòng Media">${[['bang', 'Sản xuất'], ['ke-hoach', 'Kế hoạch'], ['mau', 'Kho mẫu'], ['ket-qua', 'Kết quả']].map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div><div data-than></div>`);
      const host = $('[data-than]', el), r = await VE[tab](host, q);
      if (r.mau && Md.duyet()) host.insertAdjacentHTML('beforeend', html`<p class="mo md-ghi-mau">Đang có dữ liệu mẫu. <button type="button" class="nut-chu" data-xoa-mau>Xóa dữ liệu mẫu</button></p>`.toString());
      on(el, 'click', '[data-tab]', b => App.diToi(MAN, b.dataset.tab === 'bang' ? {} : { tab: b.dataset.tab }));
      on(el, 'click', '[data-them]', () => Md.them()); on(el, 'click', '[data-them-mau]', () => Md.suaMau());
      on(el, 'click', '[data-mo-tram]', b => App.lam(b, () => Md.tram())); on(el, 'click', '[data-bo-loat]', () => di(q, { loat: '' }));
      on(el, 'click', '[data-xem]', b => Md.xem(+b.dataset.xem)); on(el, 'click', '[data-mau]', b => Md.xemMau(+b.dataset.mau));
      on(el, 'click', '[data-can]', b => di(q, { can: b.dataset.can })); on(el, 'click', '[data-tt]', b => di(q, { tt: b.dataset.tt, trang: '' })); on(el, 'click', '[data-cua]', b => di(q, { cua: b.dataset.cua, trang: '' }));
      on(el, 'change', '[name=q]', i => di(q, { q: i.value.trim(), trang: '' })); on(el, 'change', '[name=nguoi]', s => di(q, { nguoi: s.value }));
      on(el, 'click', '.phan-trang [data-trang]', b => di(q, { trang: b.dataset.trang })); on(el, 'change', '.phan-trang [name=moi]', () => { if (q.trang) di(q, { trang: '' }); else App.lamMoi(); });
      on(el, 'click', '[data-mau-thu]', b => App.lam(b, async () => { await api.post('/api/media/mau_thu', {}); App.lamMoi(); }, 'Đã thêm dữ liệu mẫu'));
      on(el, 'click', '[data-xoa-mau]', async b => { if (await App.hoi('Xóa dữ liệu mẫu của Phòng Media?', { nut: 'Xóa', nguy: true, giaiThich: 'Chỉ xóa video và mẫu có chữ (mẫu). Dữ liệu thật giữ nguyên.' })) App.lam(b, async () => { await api.post('/api/media/mau_thu', { xoa: true }); App.lamMoi(); }, 'Đã xóa dữ liệu mẫu'); });
    },
  });
})();
