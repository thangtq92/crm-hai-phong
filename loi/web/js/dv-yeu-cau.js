'use strict';
/* Yêu cầu của khách: danh sách, ngăn chi tiết, hộp nhận. Yc.tab(noi, q) vẽ tab Yêu cầu của màn Phối hợp; App.moYeuCau(id), App.themYeuCau() màn khác gọi được.
   Nút nào hiện do máy chủ quyết (y.nut), màn không tự đoán quyền. */
const Yc = (() => {
  const TT = ['Chờ trả lời', 'Chờ bổ sung', 'Đã nhận', 'Từ chối', 'Xong'], MAU = ['cam', 'tim', 'xanh', 'xam', 'la'], PV = { trong: 'Trong phạm vi', ngoai: 'Ngoài phạm vi' };
  const NUT = { nhan: ['Nhận', 'xong'], hoi: ['Hỏi thêm', 'chat'], tu_choi: ['Từ chối', 'dong'], bo_sung: ['Ghi bổ sung', 'sua'], xong: ['Xong, báo khách', 'xong'], doi_hen: ['Đổi ngày hẹn', 'lich'], mo_lai: ['Mở lại', 'lap'] };
  const LOC = { qua: 'Quá hạn trả lời', bao: 'Chưa báo khách', hen: 'Quá ngày hẹn', ngoai: 'Làm không tính phí', ngoai90: 'Làm không tính phí, 90 ngày qua', khong_dk: 'Chưa gắn điều khoản', 3: 'Từ chối', 4: 'Xong' };
  const tt = y => html`<span class="mk-tt ${MAU[y.tt]}">${TT[y.tt]}</span>`, ngan = s => s ? fmt.ngay(s).slice(0, 5) : '';
  /* Một câu ngắn: còn phải làm gì với yêu cầu này */
  const nho = y => y.tt === 0 ? y.qua ? html`<small class="qua-han">Trễ ${soNgay(y.tra_han, homNay())} ngày</small>` : html`<small class="mo">Trả lời trước ${ngan(y.tra_han)}</small>` : y.bao ? html`<small class="ph-bao">Cần báo khách</small>` : y.tre ? html`<small class="qua-han">Quá ngày hẹn</small>` : '';
  const uu = y => y.uu ? html`<em class="dv-uu u${y.uu}">${Dv.UU[y.uu]}</em>` : '', thieu = html`<span class="mo">Chưa có</span>`;
  const ngoai = y => y.pham_vi === 'ngoai' ? html`<em class="mk-co cam">${y.dk_id ? 'Theo phụ lục' : 'Không tính phí'}</em>` : '';

  /* ---------- Danh sách ---------- */
  const bang = ds => html`<table class="dv-bang yc-bang"><thead><tr><th>Yêu cầu</th><th>Người gửi</th><th>Khách mong</th><th>Mình hẹn</th><th>Người xử lý</th><th>Trạng thái</th></tr></thead><tbody>${ds.map(y => html`<tr data-yc="${y.id}"><td class="dau-the"><button type="button" class="dv-ten">${y.ten}</button><span class="dv-dau">${uu(y)}${ngoai(y)}${y.nhom ? html`<small class="mo">${y.nhom}</small>` : ''}</span></td>
    <td data-nhan="Người gửi">${y.dt || thieu}</td><td data-nhan="Khách mong" class="${y.mong ? 'co-mong' : 'bo-dd'}">${y.mong ? fmt.ngay(y.mong) : html`<span class="mo">Không ghi</span>`}</td><td data-nhan="Mình hẹn" class="${y.hen ? 'co-hen' : 'bo-dd'}">${y.hen ? html`<span class="${y.tre ? 'qua-han' : ''}">${fmt.ngay(y.hen)}</span>` : html`<span class="mo">Chưa hẹn</span>`}</td><td data-nhan="Người xử lý">${Mk.nguoi(y.xl_id)}</td><td class="yc-tt">${tt(y)}${nho(y)}</td></tr>`)}</tbody></table>`;
  const tab = async (noi, q) => {
    const L = { q: '', tt: q.tt || 'mo', nhom: '', tg: DvKy.doc('yeu-cau', q), trang: 1, moi_trang: soDong() }; let d;
    ve(noi, html`<div data-o></div><div class="loc dv-loc yc-loc"><input type="search" name="q" placeholder="Tìm yêu cầu" aria-label="Tìm yêu cầu" enterkeyhint="search">${DvKy.o('yeu-cau', L.tg)}<span data-nhom></span><span data-dang></span></div>${DvKy.dong('yeu-cau')}<div class="bang the" data-ds></div>`);
    const cho = $('[data-ds]', noi), tai = async () => {
      d = await App.nap(cho, () => api.get('/api/dv/yc', L)); const s = d.so, co = L.q || L.nhom || L.tg; DvKy.cap(noi, 'yeu-cau', L.tg, 'ngày hẹn với khách');
      veEm($('[data-o]', noi), Tam.nhom({ thuoc: 'data-loc', dang: L.tt, nhan: 'Tình trạng', ds: [{ khoa: 'mo', ten: 'Đang mở', so: s.mo, icon: 'viec', mau: 'xanh', phu: 'chưa khép lại' }, { khoa: 'tra', ten: 'Chờ mình trả lời', so: s.tra, icon: 'chat', mau: s.qua ? 'do' : s.tra ? 'cam' : 'xam', phu: s.qua ? `${s.qua} đã quá hạn` : 'còn trong hạn' }, { khoa: '1', ten: 'Chờ khách bổ sung', so: s.hoi, icon: 'khach', mau: 'tim', phu: 'mình đã hỏi' }, { khoa: '2', ten: 'Đã nhận', so: s.nhan, icon: 'dong_ho', mau: s.bao ? 'cam' : 'troi', phu: s.bao ? `${s.bao} cần báo khách` : 'đang làm' }, { khoa: 'khep', ten: 'Đã khép', so: s.khep, icon: 'xong', mau: 'la', phu: s.ngoai ? `${s.ngoai} làm thêm miễn phí` : 'xong, từ chối' }] }));
      ve($('[data-nhom]', noi), d.nhom.length > 1 ? chon('nhom', d.nhom, L.nhom, { rong: 'Tất cả loại việc', nhan: 'Loại việc' }) : '');
      ve($('[data-dang]', noi), LOC[L.tt] ? html`<button type="button" class="nut" data-loc="mo">${LOC[L.tt]}${icon('dong')}</button>` : '');
      veEm(cho, html`${phanTrang(d)}${d.ds.length ? bang(d.ds) : trong(co || L.tt !== 'mo' ? 'Không có yêu cầu nào khớp' : 'Không có yêu cầu nào đang mở', co ? '' : 'Khách nhắn, gọi hay gửi mail nhờ việc gì thì ghi vào đây, để có người trả lời và có ngày hẹn.', !co && L.tt === 'mo' && App.co('ghi') ? html`<button type="button" class="nut" data-them-yc>${icon('them')}Ghi yêu cầu đầu tiên</button>` : '')}`);
    };
    Mk.ganLoc(noi, L, tai);
    on(noi, 'click', '[data-yc]', r => mo(+r.dataset.yc));
    on(noi, 'click', '[data-them-yc]', () => sua());
    await tai();
    if (q.mo) setTimeout(() => { history.replaceState(history.state, '', '#phoi-hop?tab=yc'); mo(+q.mo); });
  };

  /* ---------- Ngăn chi tiết ---------- */
  const viec = h => html`<li data-hm="${h.id}"><span><button type="button" class="dv-ten">${h.ten}</button><small class="mo">${h.lam_id ? App.tenNV(h.lam_id) : h.lam_ngoai || 'Chưa giao'}${h.han ? `, hạn ${fmt.ngay(h.han)}` : ''}</small></span><span class="dv-tt t${h.tt}">${['Đang làm', 'Chờ duyệt', 'Chờ khách', 'Xong'][h.tt]}</span></li>`;
  const chinh = (y, v) => v === (y.tt === 1 ? 'bo_sung' : 'nhan') || v === 'xong' && y.bao;
  const nutBuoc = y => y.nut.filter(v => NUT[v] && (v !== 'xong' || y.bao || !y.viec.length)).map(v => html`<button type="button" class="nut ${chinh(y, v) ? 'chinh' : ''}" data-buoc="${v}">${icon(NUT[v][1])}${NUT[v][0]}</button>`);
  /* Một nút thì nằm cùng hàng với trạng thái, từ hai nút mới thành hàng riêng */
  const chiTiet = (y, n = nutBuoc(y)) => html`<div class="dv-viec yc-dau">${tt(y)}${uu(y)}${ngoai(y)}${nho(y)}<span>${n.length === 1 ? n : ''}${y.nut.includes('sua') ? html`<button type="button" class="nut-icon" data-sua aria-label="Sửa yêu cầu" title="Sửa">${icon('sua')}</button>` : ''}${y.nut.includes('bo') ? html`<button type="button" class="nut-icon" data-bo aria-label="Bỏ yêu cầu" title="Bỏ">${icon('xoa')}</button>` : ''}</span></div>
    ${n.length > 1 ? html`<div class="dv-viec yc-nut">${n}</div>` : ''}
    ${y.cham_mong ? html`<p class="nhac vang">${icon('canh')}<span>Mình hẹn ${fmt.ngay(y.hen)}, muộn hơn ngày khách mong (${fmt.ngay(y.mong)}). Nhớ nói rõ với khách.</span></p>` : ''}
    <dl class="dv-tin"><div><dt>Người gửi</dt><dd>${y.dt || 'Chưa ghi'}${y.dt_chuc ? html`<small class="mo">${y.dt_chuc}</small>` : ''}</dd></div><div><dt>Người xử lý</dt><dd>${Mk.nguoi(y.xl_id)}</dd></div><div><dt>Khách mong có</dt><dd>${y.mong ? fmt.ngay(y.mong) : 'Không ghi'}</dd></div><div><dt>Mình hẹn</dt><dd class="${y.tre ? 'qua-han' : ''}">${y.hen ? fmt.ngay(y.hen) : 'Chưa hẹn'}</dd></div>
      ${y.nhom ? html`<div><dt>Loại việc</dt><dd>${y.nhom}</dd></div>` : ''}${y.pham_vi ? html`<div><dt>${PV[y.pham_vi]}</dt><dd>${y.dk ? html`${y.dk.so} ${y.dk.ten}<small class="mo">${y.dk.hd}</small>` : y.pham_vi === 'ngoai' ? 'Làm thêm, không tính phí' : 'Chưa gắn điều khoản'}</dd></div>` : ''}</dl>
    ${y.nd || y.link ? html`<h3>Khách cần gì</h3>${y.nd ? html`<p class="xuong">${y.nd}</p>` : ''}${y.link ? html`<a class="nut dv-link" href="${y.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở link khách gửi</a>` : ''}` : ''}
    ${y.tra_loi ? html`<h3 class="yc-tra">Mình đã trả lời<button type="button" class="nut mk-nho" data-chep>${icon('chep')}Chép</button></h3><p class="xuong">${y.tra_loi}</p>` : ''}
    ${y.viec.length ? html`<h3>Việc thực hiện</h3><ul class="ph-viec">${y.viec.map(viec)}</ul>` : ''}${y.goi_y && y.tt < 2 ? html`<p class="mo">Theo ma trận việc. ${y.goi_y}.</p>` : ''}${Mk.lichSu(y.lich_su)}`;
  const mo = id => Mk.ngan('/api/dv/yc/mot', id, chiTiet, (d, y, lai) => {
    Mk.ganGhi(d, 'yc', id, lai);
    on(d, 'click', '[data-buoc]', b => buoc(y(), b.dataset.buoc, lai));
    on(d, 'click', '[data-hm]', h => { d.dong(); Dv.mo(+h.dataset.hm); });
    on(d, 'click', '[data-chep]', () => App.chep(y().tra_loi, 'Đã chép lời trả lời'));
    on(d, 'click', '[data-sua]', () => sua(y(), lai));
    on(d, 'click', '[data-bo]', () => Mk.boMuc(y().ten, '/api/dv/yc/bo', id, 'Yêu cầu không còn hiện. Không làm thì bấm Từ chối để khách biết lý do, đừng bỏ.', async () => { d.dong(); await App.lamMoi(); }, y().updated));
  });

  /* ---------- Một bước ---------- */
  const gui = (y, viec, f, sau) => api.post('/api/dv/yc/buoc', { ...f, id: y.id, updated: y.updated, viec }).then(async () => { App.toast('Đã lưu'); await sau(); });
  const buoc = (y, viec, sau) => {
    if (viec === 'nhan') return nhan(y, sau);
    const han = y.viec.filter(h => h.tt < 3).map(h => h.han).sort().pop();
    const chu = { hoi: ['Cần khách bổ sung gì', 'Đồng hồ trả lời dừng lại, chạy tiếp khi khách bổ sung'], bo_sung: ['Khách bổ sung gì', 'Nối vào yêu cầu, lời cũ giữ nguyên'], tu_choi: ['Lý do, viết để gửi khách', 'Ngoài hợp đồng thì nói rõ cần phụ lục'], xong: ['Lời báo khách', y.viec.length ? '' : 'Hạng mục đã bị bỏ, ghi vì sao vẫn tính là xong'], doi_hen: ['Lý do, viết để báo khách', ''], mo_lai: ['Vì sao mở lại', '']}[viec], ma = Dv.maMoi();
    App.modal({ tieuDe: NUT[viec][0], rong: 'nho', nut: viec === 'xong' ? 'Khép yêu cầu' : NUT[viec][0], than: html`<div class="luoi mot"><p class="mo">${y.ten}</p>${viec === 'doi_hen' ? o('Ngày hẹn mới', oNgay('hen', y.hen >= homNay() ? y.hen : '', { min: homNay() }), { bat: true, goi: han ? `Việc đang làm có hạn tới ${fmt.ngay(han)}. Hẹn sớm hơn thì đổi hạn của việc trước` : '' }) : ''}${o(chu[0], html`<textarea name="nd" rows="3" maxlength="2000"></textarea>`, { bat: viec !== 'xong' || !y.viec.length, goi: chu[1] })}${viec === 'bo_sung' ? o('Link', html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://">`) : ''}</div>`, luu: f => gui(y, viec, { ...f, ma_gui: ma }, sau) });
  };

  /* Hộp nhận: phạm vi, ngày hẹn, việc thực hiện, việc nào nhường chỗ khi gấp. Chỉ hiện ô cần điền theo lựa chọn */
  const nhan = async (y, sau) => {
    let c; try { c = await api.get('/api/dv/yc/chon'); } catch (e) { return App.toast(e.message, 'loi'); }
    const ma = Dv.maMoi(), pl = c.dk.filter(k => k.loai === 'pl'), tenDk = k => [k.id, [k.so, k.ten].filter(Boolean).join(' ') + ` (${k.hd})`], gap = y.uu === 2, viecLui = c.hm.filter(h => h.ben === 'hp' && h.tt < 2 && h.han).slice(0, 40), nguoi = Mk.dsNguoi(y.xl_id);
    const radio = (name, ds, gt) => html`<div class="mk-chon ca yc-chon" role="radiogroup">${ds.map(([k, t]) => html`<label><input type="radio" name="${name}" value="${k}" ${k === gt ? 'checked' : ''}><span>${t}</span></label>`)}</div>`;
    App.modal({ tieuDe: 'Nhận yêu cầu', nut: 'Nhận', than: html`<div class="luoi yc-nhan"><p class="ca"><b>${y.ten}</b></p>
      <div class="ca o"><span>Việc này trong hay ngoài hợp đồng?<b class="bat"> *</b></span>${radio('pham_vi', Object.entries(PV), '')}</div>
      <div class="ca" data-khi="trong">${c.dk.length ? o('Theo điều khoản nào', chon('dk_trong', c.dk.map(tenDk), '', { rong: 'Chưa rõ điều khoản' }), { goi: 'Gắn đúng điều khoản thì biết đã dùng bao nhiêu khối lượng' }) : html`<p class="mo">Chưa có điều khoản phạm vi nào đang hiệu lực. Thêm ở màn Hợp đồng để đối chiếu được.</p>`}</div>
      <div class="ca yc-ngoai" data-khi="ngoai">${pl.length ? o('Theo phụ lục nào', chon('dk_ngoai', pl.map(tenDk), '', { rong: 'Chưa có phụ lục cho việc này' })) : html`<p class="nhac vang">${icon('canh')}<span>Chưa có phụ lục nào đang hiệu lực. Thống nhất phụ lục với khách trước khi làm${c.lam_them ? ', hoặc xác nhận làm thêm bên dưới' : ''}.</span></p>`}
        ${c.lam_them ? html`<div data-mien><label class="kiem"><input type="checkbox" name="lam_them"><span>Làm thêm, không tính phí</span></label>${o('Vì sao không tính phí', html`<input name="ly_do" maxlength="500" autocomplete="off">`, { bat: true })}</div>` : html`<p class="mo">Muốn làm thêm không tính phí thì nhờ người có quyền duyệt nhận yêu cầu này.</p>`}</div>
      ${o('Ngày mình hẹn khách', oNgay('hen', '', { min: homNay() }), { bat: true, ca: true, goi: `${y.mong ? `Khách mong có ngày ${fmt.ngay(y.mong)}. ` : ''}Đây là ngày mình cam kết` })}
      ${radio('cach', [['moi', 'Hạng mục mới'], ['co', 'Hạng mục có sẵn']], 'moi')}
      <div class="ca luoi yc-doi" data-cach="moi">${o('Người làm', chon('lam_id', nguoi, '', { rong: 'Giao sau' }))}${o('Hạn làm xong', oNgay('han', '', { min: homNay() }), { goi: 'Để trống thì bằng ngày hẹn' })}${o('Người duyệt', chon('duyet_id', nguoi.filter(([i]) => c.nguoi_duyet.includes(i)), '', { rong: 'Ai có quyền' }))}${c.gd.length ? o('Giai đoạn', chon('gd_id', c.gd.map(g => [g.id, g.ten]), '', { rong: 'Chưa xếp' })) : ''}
        <div class="ca"><label class="kiem"><input type="checkbox" name="khach_duyet" checked><span>${Dv.khach()} phải duyệt kết quả</span></label>${c.chia ? html`<label class="kiem"><input type="checkbox" name="chia"><span>Cho khách theo dõi việc này ở cổng đối tác</span></label>` : ''}</div></div>
      <div class="ca" data-cach="co">${o('Hạng mục', chon('hm_id', c.hm.filter(h => h.tt < 3).map(h => [h.id, h.ten + (h.han ? ` (hạn ${fmt.ngay(h.han).slice(0, 5)})` : '')]), '', { rong: 'Chọn hạng mục' }))}</div>
      ${gap ? html`<fieldset class="ca yc-lui"><legend>Yêu cầu gấp: việc nào nhường chỗ?</legend><label class="kiem"><input type="checkbox" name="khong_anh_huong"><span>Không ảnh hưởng việc nào</span></label>${viecLui.length ? html`<div data-lui><div class="yc-ds-lui">${viecLui.map(h => html`<label class="kiem"><input type="checkbox" name="lui_ids" data-ds value="${h.id}"><span>${h.ten}<small class="mo">${h.lam_id ? App.tenNV(h.lam_id) : 'Chưa giao'}, hạn ${fmt.ngay(h.han)}</small></span></label>`)}</div>${o('Lùi mấy ngày', html`<input name="lui_ngay" type="number" min="1" max="60" value="2" inputmode="numeric">`)}</div>` : ''}</fieldset>` : ''}
      ${o('Lời trả lời khách', html`<textarea name="nd" rows="2" maxlength="2000" placeholder="Đã nhận, sẽ gửi trước ngày hẹn"></textarea>`, { ca: true })}</div>`,
      mo: d => {
        const xem = () => { const f = App.form($('form', d)); $$('[data-khi]', d).forEach(k => { k.hidden = k.dataset.khi !== f.pham_vi; }); $$('[data-cach]', d).forEach(k => { k.hidden = k.dataset.cach !== f.cach; });
          const m = $('[data-mien]', d); if (m) { m.hidden = !!f.dk_ngoai; $('.o', m).hidden = !f.lam_them; } const l = $('[data-lui]', d); if (l) l.hidden = f.khong_anh_huong; };
        xem(); on(d, 'change', '[name]', xem);
      },
      luu: f => {
        if (f.cach === 'co' && !f.hm_id) throw new Error('Chọn hạng mục để gắn');
        const { dk_trong, dk_ngoai, cach, hm_id, lui_ids, lui_ngay, lam_id, han, duyet_id, gd_id, khach_duyet, chia, ...con } = f, lui = !f.khong_anh_huong && lui_ids?.length ? { lui_ids, lui_ngay } : {}, dk_id = f.pham_vi === 'ngoai' ? dk_ngoai : dk_trong;
        return gui(y, 'nhan', { ...con, ...lui, dk_id, ma_gui: ma, lam_them: f.pham_vi === 'ngoai' && !dk_id && !!f.lam_them, ...(cach === 'co' ? { hm_id } : { hm: { lam_id, han, duyet_id, gd_id, khach_duyet, chia: !!chia } }) }, sau);
      } });
  };

  /* ---------- Ghi, sửa ---------- */
  const sua = async (y = null, sau = () => App.lamMoi()) => {
    let c; try { c = await api.get('/api/dv/yc/nhap'); } catch (e) { return App.toast(e.message, 'loi'); }
    const x = y || {}, ma = Dv.maMoi(), khoa = y?.khach_gui, ds = x.dt_id && !c.dt.some(p => p.id === x.dt_id) ? [{ id: x.dt_id, ten: x.dt || 'Người đã bỏ' }, ...c.dt] : c.dt;
    App.modal({ tieuDe: y ? 'Sửa yêu cầu' : 'Ghi yêu cầu của khách', nut: 'Lưu', than: html`<div class="luoi yc-doi">${khoa ? html`<p class="nhac ca">${icon('khoa')}<span><b>${x.ten}</b><br>Khách tự gửi nên lời khách giữ nguyên. Cần thêm gì thì viết ở ghi chú.</span></p>` : html`${o('Cần làm gì', html`<input name="ten" maxlength="160" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}${o('Nội dung khách nói', html`<textarea name="nd" rows="3" maxlength="4000">${x.nd || ''}</textarea>`, { ca: true, goi: 'Chép đúng lời khách, đừng diễn giải' })}
      ${o('Người gửi', chon('dt_id', ds.map(p => [p.id, p.ten]), x.dt_id || '', { rong: 'Chưa rõ ai' }))}${o('Khách mong có', oNgay('mong', x.mong))}`}
      ${o('Loại việc', html`<input name="nhom" maxlength="40" autocomplete="off" list="yc-nhom" value="${x.nhom || ''}"><datalist id="yc-nhom">${c.nhom.map(n => html`<option value="${n}"></option>`)}</datalist>`)}${o('Mức gấp', chon('uu', Dv.UU.map((t, i) => [i, t]), x.uu || 0))}${App.co('hm_giao') ? o('Người xử lý', chon('xl_id', Mk.dsNguoi(x.xl_id), x.xl_id || '', { rong: 'Chưa giao' })) : ''}${khoa ? '' : o('Link', html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${x.link || ''}">`)}</div>`,
      luu: async f => { const r = await api.post('/api/dv/yc', { ...f, ...(y ? { id: y.id, updated: y.updated } : { ma_gui: ma }) }); App.toast(y ? 'Đã lưu' : 'Đã ghi. Trả lời khách trong 1 ngày làm việc'); await sau(r); } });
  };
  return { tab, mo, sua };
})();
App.moYeuCau = Yc.mo;
App.themYeuCau = () => Yc.sua();
