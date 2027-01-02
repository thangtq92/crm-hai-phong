'use strict';
/* Cài đặt hệ thống, chỉ Chủ hệ thống. Bấm là lưu ngay. Phần đã có màn riêng thì chỉ hiện tình trạng và nối sang */
(() => {
  const { congTac, theoNhom } = App.tbPhan;
  const MUC = [['tb', 'Thông báo', 'Loại nào, ai nhận, mức nào', 'chuong', 'Công ty'], ['cty', 'Công ty', 'Tên, phòng ban, dự án', 'hop', 'Công ty'], ['tt', 'Trang của tôi', 'Câu của ngày, tin tức, lời khen, hỏi thăm', 'nguoi', 'Công ty'], ['tl', 'Trợ lý', 'Nhắc việc, báo cáo cuối ngày', 'viec', 'Công ty'], ['gio', 'Giờ làm', 'Ca làm, mạng văn phòng', 'dong_ho', 'Công ty'], ['bm', 'Đăng nhập và bảo mật', 'Mật khẩu, chặn truy cập lạ', 'khoa', 'An toàn và dữ liệu'], ['kn', 'Kết nối', 'POS, Facebook của từng dự án', 'dich', 'An toàn và dữ liệu'], ['sl', 'Sao lưu', 'Google Drive, dữ liệu mẫu', 'kho', 'An toàn và dữ liệu'], ['dl', 'Tải dữ liệu', 'Khách, đơn, việc dạng Excel', 'tai', 'An toàn và dữ liệu']];
  /* Mục đang có chỗ hỏng thì có chấm đỏ ngay ở danh sách mục */
  const mucCo = () => MUC.filter(m => m[0] !== 'sl' || !App.me.khach); /* khách thuê: máy chủ lo sao lưu */
  const HONG = { kn: D => D.du_an.some(d => d.bat && d.tt !== 'chay') && 'Có dự án không chạy', sl: D => D.sao.hong.length && 'Có bản sao hỏng' };
  const dong = (ten, mo, phai) => html`<div class="ch-dong"><div><b>${ten}</b>${mo ? html`<small class="mo">${mo}</small>` : ''}</div>${phai}</div>`;
  const mo = (duong, chu) => html`<a class="nut be" href="${duong}">${chu}</a>`;
  const muc = (D, k, dv) => chon(k, D.chon[k].map(v => [v, `${v} ${dv}`]), D[k], { nhan: k });
  const phan = {
    async tb(el, D) {
      const L = (await api.get('/tt/api/tb/luat')).ds, nhom = theoNhom(L), S = { loc: 'het', tim: '', mo: new Set(dienThoai() ? [] : nhom.map(n => n[0])) }; /* điện thoại: nhóm gập sẵn, bấm tên nhóm mới bung */
      const LOC = [['het', 'Tất cả', () => true], ['gap', 'Gấp', i => i.muc === 'gap'], ['buoc', 'Bắt buộc', i => i.bat_buoc], ['tat', 'Đang tắt', i => !i.bat]];
      const MUC_TB = Object.entries(App.TB.MUC), sua = i => !i.khoa;
      const o1 = (ten, goi, vao) => html`<label title="${goi}"><span>${ten}</span>${vao}</label>`;
      ve(el, html`<section class="khoi ch-chung">${o1('Gộp tin giống nhau', 'Nhiều đơn từ tới sát nhau thì hiện một dòng', muc(D, 'gop', 'phút'))}${o1('Giữ tin cũ', 'Quá hạn thì tự xóa khỏi danh sách của mỗi người', muc(D, 'giu', 'ngày'))}
          ${o1('Tóm tắt buổi sáng', 'Quản lý nhận số dự án của mình, Chủ hệ thống nhận mọi dự án. Gửi ngày làm việc', chon('tom_tat', D.chon.tom_tat.map(v => [v, v ? `${v}:00` : 'Tắt']), D.tom_tat, { nhan: 'Tóm tắt buổi sáng' }))}</section>
        <div class="ch-thanh"><div class="tab" role="group" aria-label="Lọc loại thông báo" data-loc-tb></div><input type="search" name="tim-tb" placeholder="Tìm loại thông báo, người nhận" aria-label="Tìm loại thông báo"><small class="mo">${icon('khoa')}Bắt buộc: người nhận không tự tắt được</small></div><div class="ch-cot" data-cot></div>`);
      const dongL = i => html`<div class="ch-l ${i.bat ? '' : 'tat'}" data-l="${i.loai}" title="${[i.mo, 'Tới: ' + i.ai].filter(Boolean).join('. ')}"><span class="tb-i ${i.mau}">${icon(i.icon)}</span><div><b>${i.ten}</b><small>${i.ai}</small></div>
        <span class="ch-muc ${i.muc}">${chon('muc', MUC_TB, i.muc, { nhan: 'Mức: ' + i.ten })}</span><label class="ch-khoa" title="Bắt buộc: người nhận không tự tắt được"><input type="checkbox" data-o="bat_buoc" aria-label="Bắt buộc: ${i.ten}" ${i.bat_buoc ? 'checked' : ''} ${i.khoa ? 'disabled' : ''}>${icon('khoa')}</label>${congTac('Bật: ' + i.ten, i.bat, i.khoa, 'data-o="bat"')}</div>`;
      const veL = () => {
        const g = App.boDau(S.tim), hop = i => LOC.find(l => l[0] === S.loc)[2](i) && (!g || App.boDau(`${i.ten} ${i.ai} ${i.nhom}`).includes(g));
        ve($('[data-loc-tb]', el), LOC.map(([k, t, f]) => html`<button type="button" data-loc="${k}" aria-pressed="${String(k === S.loc)}">${t} <span class="so">${L.filter(f).length}</span></button>`));
        const ds = nhom.map(([n, c]) => [n, c.filter(hop), c]).filter(x => x[1].length);
        ve($('[data-cot]', el), ds.length ? ds.map(([n, c, ca]) => { const mo = g || S.loc !== 'het' || S.mo.has(n), gap = ca.filter(i => i.muc === 'gap').length, tat = ca.filter(i => !i.bat).length; return html`<section class="khoi ch-nhom" data-n="${n}"><header><h3><button type="button" data-gap-n aria-expanded="${String(Boolean(mo))}">${icon('xuong')}<span>${n}</span><small>${ca.length} loại${gap ? `, ${gap} gấp` : ''}${tat ? `, ${tat} tắt` : ''}</small></button></h3>${mo && ca.length > 1 ? html`<select name="ca-nhom" aria-label="Đổi mức cả nhóm ${n}"><option value="">Đổi cả nhóm</option>${MUC_TB.map(([v, t]) => html`<option value="${v}">${t}</option>`)}</select>` : ''}${ca.some(sua) ? congTac(`Bật cả nhóm ${n}`, ca.filter(sua).every(i => i.bat), false, 'data-ca') : ''}</header>${mo ? c.map(dongL) : ''}</section>`; }) : html`<div class="khoi">${trong('Không có loại nào khớp', 'Thử chữ khác hoặc bấm Tất cả.')}</div>`);
      };
      veL();
      const luu = async (than, dat, chu = 'Đã lưu') => { if (await App.lam(null, async () => { await api.post('/tt/api/tb/luat', than); return true; }, chu)) dat(); veL(); };
      on(el, 'click', '[data-gap-n]', b => { const n = b.closest('[data-n]').dataset.n; if (!S.mo.delete(n)) S.mo.add(n); veL(); });
      on(el, 'click', '[data-loc]', b => { S.loc = b.dataset.loc; veL(); }); $('[name=tim-tb]', el).addEventListener('input', e => { S.tim = e.target.value; veL(); });
      on(el, 'change', '[name=muc]', s => { const i = L.find(x => x.loai === s.closest('[data-l]').dataset.l), v = s.value; luu({ loai: i.loai, muc: v }, () => { i.muc = v; }); });
      on(el, 'change', '[data-o]', c => { const i = L.find(x => x.loai === c.closest('[data-l]').dataset.l), k = c.dataset.o, v = c.checked; luu({ loai: i.loai, [k]: v }, () => { i[k] = v; }); });
      const cua = x => nhom.find(n => n[0] === x.closest('[data-n]').dataset.n)[1];
      on(el, 'change', '[name=ca-nhom]', s => { const ds = cua(s), v = s.value; if (v) luu({ ds: ds.map(i => i.loai), muc: v }, () => ds.forEach(i => { i.muc = v; }), `Đã đổi mức ${ds.length} loại`); });
      on(el, 'change', '[data-ca]', c => { const ds = cua(c).filter(sua), v = c.checked; luu({ ds: ds.map(i => i.loai), bat: v }, () => ds.forEach(i => { i.bat = v; }), `Đã ${v ? 'bật' : 'tắt'} ${ds.length} loại`); });
    },
    cty(el, D) {
      ve(el, html`<section class="khoi">${dong('Tên công ty', 'Hiện ở trang đăng nhập và tiêu đề Trung tâm', html`<form class="ch-ten"><input name="ten_cty" value="${D.ten_cty}" maxlength="40" aria-label="Tên công ty" autocomplete="off"><button class="nut">Lưu</button></form>`)}
        ${dong('Phòng ban', `${D.phong} phòng đang dùng`, mo('#nhan-vien', 'Mở hồ sơ nhân viên'))}${dong('Dự án', D.du_an.map(d => d.ten).join(', '), mo('#du-an', 'Mở dự án'))}</section>`);
      $('.ch-ten', el).addEventListener('submit', async e => { e.preventDefault(); if (await App.lam($('button', e.target), async () => { await api.post('/tt/api/cai-dat-ht', { khoa: 'ten_cty', gia_tri: e.target.ten_cty.value }); return true; }, 'Đã lưu')) App.mo(); });
    },
    gio(el, D) {
      const gio = c => { const l = c.lich[1] || Object.values(c.lich)[0]; return l ? `${l.vao} tới ${l.ra}` : ''; };
      ve(el, html`<section class="khoi">${dong('Ca làm', D.ca.map(c => `${c.ten} ${gio(c)}`).join('. '), mo('#cham-cong?tab=ca', 'Sửa ca làm'))}
        ${dong('Nhắc điểm danh khi dùng CRM trong giờ làm', 'Chưa bấm Bắt đầu thì hiện lời nhắc nhỏ ở góc màn, trên máy tính. Không chặn ai dùng CRM', html`<label class="ch-phut">Sau <input type="number" name="nhac-dd-phut" inputmode="numeric" min="5" max="120" value="${D.nhac_dd_phut}" aria-label="Nhắc sau bao nhiêu phút dùng CRM"> phút</label>${congTac('Nhắc điểm danh khi dùng CRM trong giờ làm', D.nhac_dd_bat, false, 'data-nhac-dd')}`)}
        ${dong('Để yên chuông ngoài ca', 'Tin nội bộ tới lúc nghỉ không kêu, đầu ca sau báo gộp một lần. Tin khẩn, khách, đơn, sự cố vẫn kêu ngay', congTac('Để yên chuông ngoài ca', D.gio_nghi, false, 'data-gio-nghi'))}
        ${dong('Nhắc khi lâu không thao tác', 'Đang trong ca mà lặng quá lâu thì báo chuông và gửi email từ Bộ phận Nhân sự', mo('#cham-cong?tab=ca', 'Mở'))}
        ${dong('Ai không phải chấm công', 'Bỏ chọn “Phải chấm công hằng ngày” ở hồ sơ của người đó', mo('#nhan-vien', 'Mở hồ sơ nhân viên'))}
        ${dong('Chấm công bằng điện thoại', 'Luôn tắt, chỉ ghi nhận trên máy tính', html`<span class="tt">Tắt</span>`)}
        ${dong('Mạng văn phòng', D.mang ? `${D.mang} mạng. ${D.chi_vp ? 'Chỉ chấm được tại văn phòng' : 'Chấm ở ngoài vẫn được, có ghi lại'}` : 'Chưa khai mạng nào, mọi nơi đều tính là văn phòng', mo('#cham-cong?tab=ca', 'Mở'))}
        ${dong('Ngày lễ', D.le ? `${D.le} ngày sắp tới` : 'Chưa khai ngày lễ nào sắp tới', mo('#don-tu?tab=phep', 'Mở ngày lễ'))}</section>`);
      const luuNhac = (bat, phut, bao) => App.lam(null, async () => { await api.post('/tt/api/ns/cong/cai-dat', { viec: 'nhac_dd', bat, phut }); D.nhac_dd_bat = bat; D.nhac_dd_phut = phut; }, bao);
      on(el, 'change', '[data-nhac-dd]', async c => { const bat = c.checked; if (!await luuNhac(bat, D.nhac_dd_phut, bat ? 'Đã bật nhắc điểm danh' : 'Đã tắt nhắc điểm danh')) c.checked = !bat; });
      on(el, 'change', '[name=nhac-dd-phut]', async i => { if (!await luuNhac(D.nhac_dd_bat, i.value === '' ? 0 : +i.value, 'Đã lưu số phút')) i.value = D.nhac_dd_phut; });
      on(el, 'change', '[data-gio-nghi]', async c => { const bat = c.checked; if (await App.lam(null, async () => { await api.post('/tt/api/cai-dat-ht', { khoa: 'gio_nghi', gia_tri: +bat }); return true; }, bat ? 'Đã bật, ngoài ca chuông để yên' : 'Đã tắt, mọi tin kêu ngay')) D.gio_nghi = +bat; else c.checked = !bat; });
    },
    async bm(el, D) {
      ve(el, html`<section class="khoi">${dong('Tự đăng xuất khi không dùng', 'Rút ngắn thì áp dụng ngay cho người đang vào', muc(D, 'phien_gio', 'giờ'))}${dong('Phải đăng nhập lại sau', 'Tính từ lúc đăng nhập, dù vẫn dùng đều', muc(D, 'phien_ngay', 'ngày'))}
        ${dong('Mật khẩu tối thiểu', 'Áp dụng khi đặt mật khẩu mới. Người có vai quản trị luôn ít nhất 10 ký tự', muc(D, 'mk', 'ký tự'))}${dong('Báo khi đăng nhập ở máy lạ', 'Gửi cho chính người đó, không tắt được', html`<span class="tt tot">Luôn bật</span>`)}
        ${dong('Xem trước link trong Chat nội bộ', 'Máy chủ mở link nhân viên gửi để lấy tiêu đề, mô tả, ảnh. Tắt thì link mới không có thẻ', congTac('Xem trước link trong Chat nội bộ', D.xem_link, false, 'data-xem-link'))}
        ${dong('Máy đang đăng nhập', `${D.phien} lượt đăng nhập còn hiệu lực`, html`<button type="button" class="nut be" data-may-het>Xem và đăng xuất</button>`)}</section><section class="khoi" data-cua-vao></section>`);
      on(el, 'change', '[data-xem-link]', async c => { const bat = c.checked; if (await App.lam(null, () => api.post('/tt/api/cai-dat-ht', { khoa: 'xem_link', gia_tri: +bat }), bat ? 'Đã bật' : 'Đã tắt')) D.xem_link = +bat; else c.checked = !bat; });
      on(el, 'click', '[data-may-het]', () => App.mayDangVao(true));
      await App.caiDatCuaVao($('[data-cua-vao]', el), D, { dong }); /* chờ vẽ xong để ô Tìm cài đặt thấy các dòng này */
    },
    kn(el, D) {
      ve(el, html`<section class="khoi"><p class="mo ch-mo">Khóa kết nối của mỗi dự án giữ riêng trong dự án đó.</p>${D.du_an.map(d => html`<div class="ch-dong">${ttLogo(d)}<div><b>${d.ten}</b><small class="mo">POS, Facebook và các kết nối khác</small></div><span class="tt ${!d.bat ? '' : d.tt === 'chay' ? 'tot' : 'xau'}">${!d.bat ? 'Đã tắt' : d.tt === 'chay' ? 'Đang chạy' : 'Không chạy'}</span>${d.bat ? mo(`/${d.ma}/#ket-noi`, 'Mở kết nối') : ''}</div>`)}</section>`);
    },
    tt: el => App.caiDatTrangToi(el, dong),
    tl: el => App.caiDatTroLy(el, dong),
    sl: (el, D) => App.saoLuu(el, D, { dong, mo, muc }),
    dl: (el, D) => App.goiRoiDi(el, D, { dong }),
  };
  /* Ô Tìm cài đặt: lần đầu bấm vào thì vẽ thử mọi mục ở ngoài trang để lấy tên từng dòng, nên thêm dòng cài đặt mới là tìm được ngay, không phải khai lại */
  let _chiTiet = '', _muc = null;
  const lapMuc = async D => {
    const ds = [];
    for (const [k, t] of mucCo()) {
      const x = document.createElement('div');
      try { await phan[k](x, D); } catch { continue; }
      $$('.ch-dong, .ch-l, .ch-chung label', x).forEach(i => { const b = $(i.matches('.ch-l, .ch-dong') ? 'b' : 'span', i)?.textContent.trim(); if (b) ds.push({ k, t, b, tim: App.boDau(`${b} ${i.textContent} ${t}`) }); });
    }
    return ds;
  };
  const timCaiDat = (el, D) => {
    const o_ = $('[name=tim-cd]', el), k = $('[data-thay]', el);
    const hien = async () => {
      const g = App.boDau(o_.value); k.hidden = !g; if (!g) return;
      _muc ||= lapMuc(D); const ds = (await _muc).filter(i => i.tim.includes(g)).sort((a, b) => App.boDau(b.b).includes(g) - App.boDau(a.b).includes(g)).slice(0, 8);
      if (App.boDau(o_.value) === g) ve(k, ds.length ? ds.map(i => html`<button type="button" data-toi-muc="${i.k}" data-b="${i.b}"><b>${i.b}</b><small>${i.t}</small></button>`) : html`<p class="mo">Không thấy cài đặt nào</p>`);
    };
    o_.addEventListener('focus', () => { _muc ||= lapMuc(D); }, { once: true }); o_.addEventListener('input', hien);
    o_.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); $('button', k)?.click(); } });
    on(k, 'click', '[data-toi-muc]', b => { _chiTiet = b.dataset.b; const dich = '#cai-dat-ht?muc=' + b.dataset.toiMuc; if (location.hash === dich) App.lamMoi(); else location.hash = dich; });
  };
  App.page('cai-dat-ht', {
    ten: 'Cài đặt hệ thống', icon: 'caidat',
    async render(el, q) {
      const D = await api.get('/tt/api/cai-dat-ht'), [k, ten] = mucCo().find(m => m[0] === q.muc) || MUC[0];
      ve(el, html`<div class="dau"><h1>Cài đặt hệ thống</h1><a class="nut" href="#nhat-ky?q=${encodeURIComponent('Cài đặt hệ thống')}&ky=nam">${icon('dong_ho')}Ai đã đổi gì</a></div>
        <div class="ch-khung"><nav class="khoi" aria-label="Mục cài đặt"><div class="ch-tim"><input type="search" name="tim-cd" placeholder="Tìm cài đặt" aria-label="Tìm cài đặt" autocomplete="off"><div data-thay hidden></div></div>${mucCo().map(([m, t, g, i, nh], j) => html`${MUC[j - 1]?.[4] === nh ? '' : html`<h2>${nh}</h2>`}<a href="#cai-dat-ht?muc=${m}" title="${g}" ${m === k ? html`aria-current="page"` : ''}>${icon(i)}<b>${t}</b>${HONG[m]?.(D) ? html`<em title="${HONG[m](D)}" aria-label="${HONG[m](D)}"></em>` : ''}</a>`)}</nav><div data-than class="${['sl', 'tl'].includes(k) ? 'ch-hai' : ''}" aria-label="${ten}"></div></div>`);
      timCaiDat(el, D);
      const than = $('[data-than]', el);
      await phan[k](than, D);
      const nav = $('.ch-khung nav', el), cuon = f => setTimeout(() => el.isConnected && f()); /* lúc này màn chưa gắn vào trang, cuộn ngay thì không ăn */
      if (dienThoai()) cuon(() => { nav.scrollLeft = $('[aria-current]', nav).offsetLeft - 60; });
      if (_chiTiet) { const c = _chiTiet; _chiTiet = ''; const x = $$('.ch-dong, .ch-l, .ch-chung label', than).find(i => $('b, span', i)?.textContent.trim() === c); if (x) { cuon(() => x.scrollIntoView({ block: 'center' })); x.classList.add('ch-sang'); } }
      on(than, 'change', Object.keys(D.chon).map(i => `[name=${i}]`).join(), async s => { if (await App.lam(null, async () => { await api.post('/tt/api/cai-dat-ht', { khoa: s.name, gia_tri: +s.value }); return true; }, 'Đã lưu')) { D[s.name] = +s.value; if (s.name === 'mk') App.me.mk_it = Math.max(10, +s.value); } else s.value = D[s.name]; });
    },
  });
})();
