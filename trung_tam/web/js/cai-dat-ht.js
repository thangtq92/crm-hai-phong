'use strict';
/* Cài đặt hệ thống, chỉ Chủ hệ thống. Bấm là lưu ngay. Phần đã có màn riêng thì chỉ hiện tình trạng và nối sang */
(() => {
  const { congTac, loai, theoNhom } = App.tbPhan;
  const MUC = [['tb', 'Thông báo', 'Loại nào, ai nhận, mức nào', 'chuong', 'Công ty'], ['cty', 'Công ty', 'Tên, phòng ban, dự án', 'hop', 'Công ty'], ['gio', 'Giờ làm', 'Ca làm, mạng văn phòng', 'dong_ho', 'Công ty'], ['bm', 'Đăng nhập và bảo mật', 'Mật khẩu, tự đăng xuất', 'khoa', 'An toàn và dữ liệu'], ['kn', 'Kết nối', 'POS, Facebook của từng dự án', 'dich', 'An toàn và dữ liệu'], ['sl', 'Sao lưu', 'Dữ liệu và nhật ký', 'kho', 'An toàn và dữ liệu']];
  /* Mục đang có chỗ hỏng thì có chấm đỏ ngay ở danh sách mục */
  const HONG = { kn: D => D.du_an.some(d => d.bat && d.tt !== 'chay') && 'Có dự án không chạy', sl: D => D.sao.hong.length && 'Có bản sao hỏng' };
  const dong = (ten, mo, phai) => html`<div class="ch-dong"><div><b>${ten}</b>${mo ? html`<small class="mo">${mo}</small>` : ''}</div>${phai}</div>`;
  const mo = (duong, chu) => html`<a class="nut be" href="${duong}">${chu}</a>`;
  const muc = (D, k, dv) => chon(k, D.chon[k].map(v => [v, `${v} ${dv}`]), D[k], { nhan: k });
  const phan = {
    async tb(el, D) {
      const L = await api.get('/tt/api/tb/luat');
      ve(el, html`<section class="khoi tb-hop ch-luat"><h2>Loại thông báo</h2><div class="ch-hang ch-dau"><span>Loại</span><span>Mức</span><span>Bắt buộc</span><span>Bật</span></div>
        ${theoNhom(L.ds).map(([n, ds], j) => html`<details ${!dienThoai() || !j ? 'open' : ''}><summary class="tb-nhom">${n}<small>${ds.length} loại${ds.some(i => !i.bat) ? `, ${ds.filter(i => !i.bat).length} đang tắt` : ''}</small>${icon('xuong')}</summary>${ds.map(i => html`<div class="ch-hang ${i.bat ? '' : 'tat'}" data-l="${i.loai}">${loai({ ...i, mo: 'Tới: ' + i.ai })}${chon('muc', Object.entries(App.TB.MUC), i.muc, { nhan: 'Mức: ' + i.ten })}<span data-nhan="Bắt buộc">${congTac('Bắt buộc: ' + i.ten, i.bat_buoc, i.khoa, 'data-o="bat_buoc"')}</span><span data-nhan="Bật">${congTac('Bật: ' + i.ten, i.bat, i.khoa, 'data-o="bat"')}</span></div>`)}</details>`)}</section>
        <section class="khoi">${dong('Gộp thông báo giống nhau', 'Nhiều đơn từ tới sát nhau thì hiện một dòng', muc(D, 'gop', 'phút'))}${dong('Giữ thông báo cũ', 'Quá hạn thì tự xóa khỏi danh sách của mỗi người', muc(D, 'giu', 'ngày'))}
          ${dong('Tóm tắt buổi sáng', 'Quản lý nhận số dự án của mình, Chủ hệ thống nhận mọi dự án. Gửi ngày làm việc', chon('tom_tat', D.chon.tom_tat.map(v => [v, v ? `${v}:00` : 'Tắt']), D.tom_tat, { nhan: 'Tóm tắt buổi sáng' }))}</section>`);
      const luuLuat = async (i, than, tra) => { if (!await App.lam(null, async () => { await api.post('/tt/api/tb/luat', { loai: i.closest('[data-l]').dataset.l, ...than }); return true; }, 'Đã lưu')) tra(); };
      on(el, 'change', '[name=muc]', s => luuLuat(s, { muc: s.value }, () => App.lamMoi()));
      on(el, 'change', '[data-o]', c => { if (c.dataset.o === 'bat') c.closest('.ch-hang').classList.toggle('tat', !c.checked); luuLuat(c, { [c.dataset.o]: c.checked }, () => App.lamMoi()); });
    },
    cty(el, D) {
      ve(el, html`<section class="khoi">${dong('Tên công ty', 'Hiện ở trang đăng nhập và tiêu đề Trung tâm', html`<form class="ch-ten"><input name="ten_cty" value="${D.ten_cty}" maxlength="40" aria-label="Tên công ty" autocomplete="off"><button class="nut">Lưu</button></form>`)}
        ${dong('Phòng ban', `${D.phong} phòng đang dùng`, mo('#nhan-vien', 'Mở hồ sơ nhân viên'))}${dong('Dự án', D.du_an.map(d => d.ten).join(', '), mo('#du-an', 'Mở dự án'))}</section>`);
      $('.ch-ten', el).addEventListener('submit', async e => { e.preventDefault(); if (await App.lam($('button', e.target), async () => { await api.post('/tt/api/cai-dat-ht', { khoa: 'ten_cty', gia_tri: e.target.ten_cty.value }); return true; }, 'Đã lưu')) App.mo(); });
    },
    gio(el, D) {
      const gio = c => { const l = c.lich[1] || Object.values(c.lich)[0]; return l ? `${l.vao} tới ${l.ra}` : ''; };
      ve(el, html`<section class="khoi">${dong('Ca làm', D.ca.map(c => `${c.ten} ${gio(c)}`).join('. '), mo('#cham-cong?tab=ca', 'Sửa ca làm'))}
        ${dong('Phải bấm Bắt đầu mới dùng CRM', 'Trong giờ làm, trên máy tính. Không hỏi người đang nghỉ có đơn, ngày lễ', congTac('Phải bấm Bắt đầu mới dùng CRM', D.bat_buoc, false, 'data-buoc'))}
        ${dong('Ai không phải chấm công', 'Bỏ chọn “Phải chấm công hằng ngày” ở hồ sơ của người đó', mo('#nhan-vien', 'Mở hồ sơ nhân viên'))}
        ${dong('Chấm công bằng điện thoại', 'Luôn tắt, chỉ ghi nhận trên máy tính', html`<span class="tt">Tắt</span>`)}
        ${dong('Mạng văn phòng', D.mang ? `${D.mang} mạng. ${D.chi_vp ? 'Chỉ chấm được tại văn phòng' : 'Chấm ở ngoài vẫn được, có ghi lại'}` : 'Chưa khai mạng nào, mọi nơi đều tính là văn phòng', mo('#cham-cong?tab=ca', 'Mở'))}
        ${dong('Ngày lễ', D.le ? `${D.le} ngày sắp tới` : 'Chưa khai ngày lễ nào sắp tới', mo('#don-tu?tab=phep', 'Mở ngày lễ'))}</section>`);
      on(el, 'change', '[data-buoc]', async c => { const bat = c.checked; if (!await App.lam(null, async () => { await api.post('/tt/api/ns/cong/cai-dat', { viec: 'bat_buoc', bat }); return true; }, bat ? 'Đã bật, áp dụng từ lần mở CRM tới' : 'Đã tắt')) c.checked = !bat; });
    },
    bm(el, D) {
      ve(el, html`<section class="khoi">${dong('Tự đăng xuất khi không dùng', 'Rút ngắn thì áp dụng ngay cho người đang vào', muc(D, 'phien_gio', 'giờ'))}${dong('Phải đăng nhập lại sau', 'Tính từ lúc đăng nhập, dù vẫn dùng đều', muc(D, 'phien_ngay', 'ngày'))}
        ${dong('Mật khẩu tối thiểu', 'Áp dụng khi đặt mật khẩu mới. Người có vai quản trị luôn ít nhất 10 ký tự', muc(D, 'mk', 'ký tự'))}${dong('Báo khi đăng nhập ở máy lạ', 'Gửi cho chính người đó, không tắt được', html`<span class="tt tot">Luôn bật</span>`)}
        ${dong('Máy đang đăng nhập', `${D.phien} lượt đăng nhập còn hiệu lực`, html`<button type="button" class="nut be" data-may-het>Xem và đăng xuất</button>`)}</section>`);
      on(el, 'click', '[data-may-het]', () => App.mayDangVao(true));
    },
    kn(el, D) {
      ve(el, html`<section class="khoi"><p class="mo ch-mo">Khóa kết nối của mỗi dự án giữ riêng trong dự án đó.</p>${D.du_an.map(d => html`<div class="ch-dong">${ttLogo(d)}<div><b>${d.ten}</b><small class="mo">POS, Facebook và các kết nối khác</small></div><span class="tt ${!d.bat ? '' : d.tt === 'chay' ? 'tot' : 'xau'}">${!d.bat ? 'Đã tắt' : d.tt === 'chay' ? 'Đang chạy' : 'Không chạy'}</span>${d.bat ? mo(`/${d.ma}/#ket-noi`, 'Mở kết nối') : ''}</div>`)}</section>`);
    },
    sl(el, D) {
      const S = D.sao;
      ve(el, html`<section class="khoi">${dong('Tự sao lưu', `Mỗi ngày một bản cho từng dự án và Trung tâm, giữ ${D.giu_sao} ngày`, html`<span class="tt tot">Luôn bật</span>`)}
        ${dong('Kiểm tra dữ liệu và bản sao', S.kiem ? `Lần gần nhất ${fmt.gio(S.kiem)}, ${S.so} nơi` : 'Chưa kiểm lần nào', html`<span class="tt ${!S.kiem ? '' : S.hong.length ? 'xau' : 'tot'}">${!S.kiem ? 'Chưa có' : S.hong.length ? `${S.hong.length} nơi hỏng` : 'Đều tốt'}</span>`)}
        ${dong('Sức khỏe máy chủ', 'Tốc độ, ổ đĩa, từng dự án', mo('#suc-khoe', 'Mở sức khỏe'))}${dong('Lịch sử Golive', 'Từng bản đã lên: cập nhật, lỗi đã sửa, chỗ cần lưu ý', mo('#suc-khoe?the=golive', 'Xem lịch sử'))}${dong('Nhật ký', 'Giữ mãi, không tự xóa', mo('#nhat-ky', 'Mở nhật ký'))}</section>`);
    },
  };
  App.page('cai-dat-ht', {
    ten: 'Cài đặt hệ thống', icon: 'caidat',
    async render(el, q) {
      const D = await api.get('/tt/api/cai-dat-ht'), [k, ten] = MUC.find(m => m[0] === q.muc) || MUC[0];
      ve(el, html`<div class="dau"><h1>Cài đặt hệ thống</h1><a class="nut" href="#nhat-ky?q=${encodeURIComponent('Cài đặt hệ thống')}&ky=nam">${icon('dong_ho')}Ai đã đổi gì</a></div>
        <div class="ch-khung"><nav class="khoi" aria-label="Mục cài đặt">${MUC.map(([m, t, g, i, nh], j) => html`${MUC[j - 1]?.[4] === nh ? '' : html`<h2>${nh}</h2>`}<a href="#cai-dat-ht?muc=${m}" ${m === k ? html`aria-current="page"` : ''}>${icon(i)}<b>${t}</b><small>${g}</small>${HONG[m]?.(D) ? html`<em title="${HONG[m](D)}" aria-label="${HONG[m](D)}"></em>` : ''}</a>`)}</nav><div data-than aria-label="${ten}"></div></div>`);
      const than = $('[data-than]', el);
      await phan[k](than, D);
      on(than, 'change', Object.keys(D.chon).map(i => `[name=${i}]`).join(), async s => { if (await App.lam(null, async () => { await api.post('/tt/api/cai-dat-ht', { khoa: s.name, gia_tri: +s.value }); return true; }, 'Đã lưu')) { D[s.name] = +s.value; if (s.name === 'mk') App.me.mk_it = Math.max(10, +s.value); } else s.value = D[s.name]; });
    },
  });
})();
