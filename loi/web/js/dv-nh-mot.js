'use strict';
/* Một kênh LinkedIn lãnh đạo: ngăn chi tiết, hộp sửa hồ sơ, các bước duyệt, nhập kết quả bài. App.moNh(id), App.suaNh(kênh|null, sau), App.nhapSoNh(bài, sau) */
(() => {
  const NUT = { gui: 'Gửi chủ kênh duyệt', duyet: 'Ghi chủ kênh đã duyệt', tra: 'Chủ kênh muốn sửa', tiep: 'Mở lại kênh', dung: 'Tạm dừng' }, THU = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật'];
  const SO = [['hien', 'Lượt hiển thị'], ['tuong', 'Tương tác'], ['binh', 'Bình luận'], ['chia', 'Chia sẻ'], ['bam', 'Bấm link']];
  const lich = k => [k.thu.map(i => THU[i]).join(', '), k.gio].filter(Boolean).join(', lúc ') || 'Chưa đặt', tenChu = k => k.chu_id ? App.tenNV(k.chu_id) : k.chu || '';
  const chiTiet = k => html`<div class="nh-dau">${Nh.tt(k)}<small class="mo">${k.ma}, ${Nh.LOP[k.lop]}</small></div>${k.tra ? html`<p class="nhac vang">${icon('canh')}<span><b>Chủ kênh muốn sửa:</b> ${k.tra}</span></p>` : ''}${Nh.canh(k.nhip.canh)}
    <div class="dv-viec">${Object.keys(NUT).filter(v => k.nut.includes(v)).map(v => html`<button type="button" class="nut ${v === 'gui' || v === 'duyet' ? 'chinh' : ''}" data-buoc="${v}">${NUT[v]}</button>`)}${k.nut.includes('sua') ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>` : ''}${k.link ? html`<a class="nut" href="${k.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở kênh</a>` : ''}${k.nut.includes('bo') ? html`<button type="button" class="nut-icon" data-bo aria-label="Bỏ kênh" title="Bỏ kênh">${icon('xoa')}</button>` : ''}</div>
    <h3>Hồ sơ kênh</h3><dl class="sx-chu">${[['Dòng tiêu đề', k.tieu_de], ['Giọng điệu', k.giong], ['Nội dung chính', k.chu_de], ['Không được đăng', k.rao]].map(([t, v]) => html`<div><dt>${t}</dt><dd class="xuong">${v || html`<span class="mo">Chưa ghi</span>`}</dd></div>`)}</dl>
    <dl class="dv-tin"><div><dt>Chủ kênh</dt><dd>${tenChu(k) || 'Chưa ghi'}${k.chuc ? html`<small class="mo">${k.chuc}</small>` : ''}</dd></div><div><dt>Nhịp đăng</dt><dd>${Nh.nhip(k)}</dd></div><div><dt>Lịch đăng</dt><dd>${lich(k)}</dd></div><div><dt>Người viết</dt><dd>${Mk.nguoi(k.viet_id)}</dd></div><div><dt>Người duyệt bài</dt><dd>${k.duyet_id ? App.tenNV(k.duyet_id) : 'Ai có quyền duyệt cũng được'}</dd></div>${k.ky_ten ? html`<div><dt>Đã duyệt hồ sơ</dt><dd>${k.ky_ten}, ${fmt.ngay(k.ky_ngay)}${k.ky_nd ? html`<small class="mo">${k.ky_nd}</small>` : ''}${k.ky_link ? html`<a href="${k.ky_link}" target="_blank" rel="noopener noreferrer">Xem bằng chứng</a>` : ''}</dd></div>` : ''}</dl>
    <h3>Cơ cấu nội dung</h3>${Nh.thanhTuyen(k.tuyen)}<h3>Nhịp đăng tháng này</h3>${Nh.oTuan(k.nhip.tuan)}
    <h3>Bài gần đây</h3>${k.bai.length ? html`<ul class="dv-gon">${k.bai.map(b => html`<li data-bai="${b.id}"><div><button type="button" class="dv-ten">${b.ten}</button><small class="mo">${b.ngay ? fmt.ngay(b.ngay) : 'Chưa có ngày'}</small></div><span>${Mk.ttBai(b)}</span></li>`)}</ul>` : html`<p class="mo">Chưa có bài nào.</p>`}
    <div class="dv-viec">${App.co('ghi') ? html`<button type="button" class="nut" data-viet>${icon('them')}Thêm bài cho kênh</button>` : ''}<a class="nut" href="#lich-noi-dung?nh=${k.id}">Xem ở Lịch nội dung</a></div>${Mk.lichSu(k.lich_su)}`;

  const buoc = async (k, viec, sau) => {
    const gui = f => api.post('/api/dv/nh/buoc', { id: k.id, updated: k.updated, viec, ...f });
    if (viec === 'gui' || viec === 'tiep') return App.lam(null, async () => { await gui({}); await sau(); }, viec === 'gui' ? 'Đã chuyển sang chờ duyệt' : 'Đã mở lại');
    if (viec === 'dung') { if (await App.hoi(`Tạm dừng "${k.ten}"?`, { nut: 'Tạm dừng', giaiThich: 'Kênh không bị nhắc thiếu bài nữa. Bài đã có vẫn giữ nguyên.' })) await App.lam(null, async () => { await gui({}); await sau(); }, 'Đã tạm dừng'); return; }
    App.modal({ tieuDe: NUT[viec], rong: 'nho', nut: viec === 'duyet' ? 'Ghi đã duyệt' : 'Lưu', than: html`<div class="luoi mot"><p class="mo">${k.ten}</p>${viec === 'duyet' ? html`${o('Người đã duyệt', html`<input name="ky_ten" maxlength="80" autocomplete="off" value="${tenChu(k)}">`, { bat: true })}${o('Ngày duyệt', oNgay('ky_ngay', homNay(), { max: homNay() }), { bat: true })}${o('Link bằng chứng', html`<input name="ky_link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://">`, { goi: 'Email, tin nhắn xác nhận. Không có link thì ghi ở ô dưới' })}${o('Hoặc ghi xác nhận ở đâu', html`<textarea name="nd" rows="2" maxlength="1000"></textarea>`)}` : o('Chủ kênh muốn sửa gì', html`<textarea name="nd" rows="3" maxlength="1000"></textarea>`, { bat: true })}</div>`,
      luu: async f => { await gui(f); App.toast('Đã lưu'); await sau(); } });
  };

  const dongTuyen = (t = {}) => html`<div class="nh-sua-tuyen"><input type="hidden" data-k="id" value="${t.id || ''}"><input data-k="ten" maxlength="120" autocomplete="off" placeholder="Tên tuyến" aria-label="Tên tuyến" value="${t.ten || ''}"><input data-k="tl" inputmode="numeric" maxlength="3" autocomplete="off" placeholder="%" aria-label="Tỷ lệ phần trăm" value="${t.tl || ''}"><button type="button" class="nut-icon" data-bo-tuyen aria-label="Bỏ tuyến này">${icon('dong')}</button></div>`;
  App.suaNh = async (k = null, sau = () => App.lamMoi()) => {
    const c = await api.get('/api/dv/bai/chon'), x = k || { lop: 2, tu_bai: 1, den_bai: 1, thu: [], tuyen: [] }, ma = Dv.maMoi(), dai = (ten, name, rows, max, them = {}) => o(ten, html`<textarea name="${name}" rows="${rows}" maxlength="${max}">${x[name] || ''}</textarea>`, { ca: true, ...them });
    const khach = x.chu_dt && !c.dt.some(p => p.id === x.chu_dt) ? [{ id: x.chu_dt, ten: x.chu }, ...c.dt] : c.dt, soBai = (name, nhan) => o(nhan, html`<input name="${name}" type="number" inputmode="numeric" min="0" max="14" value="${x[name]}">`);
    App.modal({ tieuDe: k ? 'Sửa kênh' : 'Thêm kênh lãnh đạo', nut: k ? 'Lưu' : 'Thêm kênh', than: html`<div class="luoi">${k?.ky_ten ? html`<p class="nhac ca">${icon('canh')}<span>Đổi dòng tiêu đề, giọng điệu hoặc phần không được đăng thì chủ kênh phải duyệt lại.</span></p>` : ''}
      ${o('Tên kênh', html`<input name="ten" maxlength="120" autocomplete="off" value="${x.ten || ''}">`, { bat: true })}${o('Mã kênh', html`<input name="ma" maxlength="20" autocomplete="off" value="${x.ma || ''}">`, { bat: true, goi: 'Ngắn, dễ nhớ, không trùng' })}${o('Lớp kênh', chon('lop', Object.entries(Nh.LOP), x.lop))}${o('Link kênh', html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${x.link || ''}">`)}
      ${o('Chủ kênh', chon('chu', [...Mk.dsNguoi(x.chu_id), ...Mk.locKhach(khach)], x.chu_dt ? 'k' + x.chu_dt : x.chu_id || '', { rong: 'Người khác, ghi tên' }))}${o('Tên chủ kênh', html`<input name="chu_ten" maxlength="80" autocomplete="off" value="${x.chu_ten || ''}">`, { goi: 'Khi người đó không có trong danh sách' })}${o('Chức danh', html`<input name="chuc" maxlength="120" autocomplete="off" value="${x.chuc || ''}">`, { ca: true })}
      ${dai('Dòng tiêu đề hồ sơ', 'tieu_de', 2, 300, { goi: 'Dòng chữ ngay dưới tên trên LinkedIn' })}${dai('Giọng điệu', 'giong', 2, 1000)}${dai('Nội dung chính', 'chu_de', 2, 2000)}${dai('Không được đăng', 'rao', 2, 2000, { goi: 'Hiện ngay trong hộp soạn bài' })}
      ${soBai('tu_bai', 'Số bài mỗi tuần, từ')}${soBai('den_bai', 'Số bài mỗi tuần, đến')}<fieldset class="mk-chon ca"><legend>Ngày đăng trong tuần</legend>${THU.map((t, i) => html`<label><input type="checkbox" name="thu" data-ds value="${i}" ${x.thu.includes(i) ? 'checked' : ''}><span>${t}</span></label>`)}</fieldset>${o('Giờ đăng', html`<input type="time" name="gio" value="${x.gio || ''}">`)}
      ${o('Người viết mặc định', chon('viet_id', Mk.dsNguoi(x.viet_id), x.viet_id || '', { rong: 'Chưa giao' }))}${o('Người duyệt mặc định', chon('duyet_id', Mk.dsNguoi(x.duyet_id).filter(u => c.nguoi_duyet.includes(u[0]) || u[0] === x.duyet_id), x.duyet_id || '', { rong: 'Ai có quyền duyệt cũng được' }))}
      <fieldset class="nh-tuyens ca"><legend>Cơ cấu nội dung</legend><div data-tuyens>${(x.tuyen.length ? x.tuyen : [{}]).map(dongTuyen)}</div><div class="dv-viec"><button type="button" class="nut mk-nho" data-them-tuyen>${icon('them')}Thêm tuyến</button><span data-tong role="status"></span></div></fieldset></div>`,
      mo: d => {
        const hop = $('[data-tuyens]', d), cong = () => { const t = $$('[data-k=tl]', hop).reduce((s, i) => s + (+i.value || 0), 0); const n = $('[data-tong]', d); n.textContent = t ? `Tổng ${t}%${t === 100 ? '' : ', phải đúng 100%'}` : 'Để trống nếu chưa chốt'; n.className = t && t !== 100 ? 'qua-han' : 'mo'; }; cong();
        const n = $('[name=chu]', d), t = $('[name=chu_ten]', d), an = () => { t.closest('.o').hidden = !!n.value; }; an(); n.addEventListener('change', an);
        on(d, 'input', '[data-k=tl]', cong); on(d, 'click', '[data-bo-tuyen]', b => { b.closest('.nh-sua-tuyen').remove(); cong(); });
        on(d, 'click', '[data-them-tuyen]', () => { if (hop.children.length >= 12) return App.toast('Tối đa 12 tuyến', 'loi'); const tam = document.createElement('div'); ve(tam, dongTuyen()); hop.append(tam.firstElementChild); $('[data-k=ten]', hop.lastElementChild).focus(); });
      },
      luu: async (f, d) => { const tuyen = $$('.nh-sua-tuyen', d).map(r => Object.fromEntries($$('[data-k]', r).map(i => [i.dataset.k, i.value.trim()]))).filter(t => t.ten || t.tl); await api.post('/api/dv/nh', { ...f, tuyen, ...(k ? { id: k.id, updated: k.updated } : { ma_gui: ma }) }); App.toast(k ? 'Đã lưu' : 'Đã thêm kênh'); await sau(); } });
  };

  App.moNh = id => Mk.ngan('/api/dv/nh/mot', id, chiTiet, (d, k, lai) => {
    Mk.ganGhi(d, 'nh', id, lai);
    on(d, 'click', '[data-buoc]', b => buoc(k(), b.dataset.buoc, lai));
    on(d, 'click', '[data-sua]', b => App.lam(b, () => App.suaNh(k(), lai)));
    on(d, 'click', '[data-bai]', b => { d.dong(); App.moBai(+b.dataset.bai); });
    on(d, 'click', '[data-viet]', b => App.lam(b, () => App.suaBai(null, { kenh: 'in', nh_id: id }, lai)));
    on(d, 'click', 'a[href^="#"]', () => d.dong());
    on(d, 'click', '[data-bo]', () => Mk.boMuc(k().ten, '/api/dv/nh/bo', id, 'Bài đang làm vẫn còn trong Lịch nội dung nhưng không gắn kênh này nữa.', async () => { d.dong(); await App.lamMoi(); }, k().updated));
  });

  App.nhapSoNh = (b, sau) => App.modal({ tieuDe: b.so_ngay ? 'Sửa kết quả' : 'Nhập kết quả', rong: 'nho', than: html`<div class="luoi"><p class="mo ca">${b.ten}. Ô nào chưa có số thì để trống.${b.so_ngay ? ` Số đang có lấy ngày ${fmt.ngay(b.so_ngay)}.` : ''}</p>${SO.map(([k, t]) => o(t, html`<input name="${k}" inputmode="numeric" maxlength="13" autocomplete="off" value="${b[k] == null ? '' : fmt.so(b[k])}">`))}${o('Ngày lấy số', oNgay('ngay', homNay(), { min: b.dang_ngay, max: homNay() }), { bat: true })}</div>`,
    luu: async f => {
      const them = b.so_ngay && f.ngay < b.so_ngay ? { van_ghi: await App.hoi('Ghi đè bằng số cũ hơn?', { nut: 'Vẫn ghi', giaiThich: `CRM đang giữ số lấy ngày ${fmt.ngay(b.so_ngay)}, mới hơn ngày bạn chọn.` }) } : {};
      if (them.van_ghi === false) throw new Error('Chưa lưu. Chọn lại ngày lấy số');
      await api.post('/api/dv/nh/so', { id: b.id, ...f, ...them, ...(b.so_updated ? { updated: b.so_updated } : {}) }); App.toast('Đã lưu kết quả'); await sau();
    } });
})();
