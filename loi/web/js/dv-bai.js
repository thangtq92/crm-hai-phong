'use strict';
/* Một bài nội dung: ngăn chi tiết, hộp soạn, các bước duyệt, chép sang kênh khác. Màn khác mở bằng App.moBai(id), App.suaBai(bài|null, {điền sẵn}, sau) */
(() => {
  const NUT = { gui: ['Gửi duyệt', 'chinh'], duyet: ['Duyệt', 'chinh'], dang: ['Đã đăng', 'chinh'], tra: ['Trả sửa', ''], rut: ['Rút về để sửa', ''], mo_lai: ['Mở lại', ''] };
  const buocHinh = b => html`<ol class="dv-buoc mk-buoc">${Mk.TT_BAI.map((t, i) => html`<li class="${i < b.tt || b.tt === 5 ? 'qua' : i === b.tt ? 'nay' : ''}"><i>${i < b.tt || b.tt === 5 ? icon('xong') : i + 1}</i><span>${t}</span></li>`)}</ol>`;
  const nutBuoc = b => ['gui', 'duyet', 'dang', 'tra', 'rut', 'mo_lai'].filter(v => b.nut.includes(v)).map(v => html`<button type="button" class="nut ${NUT[v][1]}" data-buoc="${v}">${NUT[v][0]}</button>`);
  /* Bài thuộc kênh lãnh đạo: nhắc khi hồ sơ kênh chưa duyệt, hiện giọng điệu và rào chắn của kênh */
  const canhKenh = k => html`<p class="nhac vang">${icon('canh')}<span>Hồ sơ kênh <b>${k.ten}</b> chưa được chủ kênh duyệt. Bài vẫn duyệt được, nhưng nên hỏi lại chủ kênh trước.</span></p>`;
  const luatKenh = k => k && (k.giong || k.rao) ? html`<div class="nhac">${icon('loa')}<div>${k.giong ? html`<p><b>Giọng điệu:</b> ${k.giong}</p>` : ''}${k.rao ? html`<p><b>Không được đăng:</b> ${k.rao}</p>` : ''}</div></div>` : '';
  /* Chỗ đặt ảnh trong chữ bài web viết là ![](anh:mã): đổi thành chữ người đọc hiểu, ds là ảnh của bài theo thứ tự */
  const chuAnh = (nd, ds = []) => nd.replace(/!\[[^\[\]\n]*\]\(anh:([0-9a-f]{24})\)/g, (_, ma) => { const i = ds.findIndex(a => a.ma === ma); return i < 0 ? '[Ảnh]' : `[Ảnh số ${i + 1}]`; });
  const chiTiet = b => html`${buocHinh(b)}
    ${b.tra ? html`<p class="nhac vang">${icon('canh')}<span><b>Cần sửa:</b> ${b.tra}</span></p>` : ''}${b.tre ? html`<p class="nhac vang">${icon('canh')}<span>Đã quá ngày đăng ${fmt.ngay(b.ngay)}.</span></p>` : b.gap ? html`<p class="nhac vang">${icon('dong_ho')}<span>${hanChu(b.ngay)} là đăng mà bài chưa duyệt.</span></p>` : ''}
    ${b.cam.length ? html`<p class="nhac vang">${icon('canh')}<span>Có câu cấm trong bài: ${b.cam.map((c, i) => html`${i ? ', ' : ''}<b>${c}</b>`)}</span></p>` : ''}
    ${b.khoa_duyet ? html`<p class="nhac">${icon('khoa')}<span>${b.khoa_duyet}.</span></p>` : ''}
    ${b.nh && b.nh.tt !== 2 && b.tt < 5 ? canhKenh(b.nh) : ''}
    <div class="dv-viec">${nutBuoc(b)}${b.nut.includes('sua') ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>` : ''}${b.nut.includes('nhan') ? html`<button type="button" class="nut" data-nhan>${icon('chep')}Chép sang kênh khác</button>` : ''}${b.kenh === 'web' && App.duocVao('website') ? html`<button type="button" class="nut" data-len-web>${icon('may')}Lên website</button>` : ''}${b.nut.includes('bo') ? html`<button type="button" class="nut-icon" data-bo aria-label="Bỏ bài" title="Bỏ bài">${icon('xoa')}</button>` : ''}</div>
    ${b.nut.includes('chuyen') ? html`<div class="mk-chuyen" role="group" aria-label="Đang ở bước">${[0, 1, 2].map(i => html`<button type="button" data-toi="${i}" aria-pressed="${String(i === b.tt)}">${Mk.TT_BAI[i]}</button>`)}</div>` : ''}
    <dl class="dv-tin"><div><dt>Kênh</dt><dd>${Mk.kenh(b.kenh)}</dd></div><div><dt>${b.tt === 5 ? 'Đăng ngày' : 'Ngày giờ đăng'}</dt><dd>${b.tt === 5 ? fmt.ngay(b.dang_ngay) : b.ngay ? `${fmt.ngay(b.ngay)}${b.gio ? ` ${b.gio}` : ''}` : 'Chưa đặt'}</dd></div><div><dt>Người viết</dt><dd>${Mk.hai(b.viet_id, b.dt.viet)}</dd></div><div><dt>Người duyệt</dt><dd>${b.duyet_id ? App.tenNV(b.duyet_id) : 'Ai có quyền duyệt cũng được'}${Mk.khach(b.dt.duyet)}</dd></div>${b.nh ? html`<div><dt>Kênh lãnh đạo</dt><dd>${b.nh.ten}${b.nh.tuyen ? html`<small class="mo">${b.nh.tuyen}</small>` : ''}</dd></div>` : ''}${b.cd ? html`<div><dt>Chiến dịch</dt><dd>${b.cd}</dd></div>` : ''}${b.hm ? html`<div><dt>Hạng mục</dt><dd><button type="button" class="dv-ten" data-hm>${b.hm}</button></dd></div>` : ''}<div><dt>Mã CRM</dt><dd class="so">${b.id}</dd></div></dl>
    ${b.link || b.thiet_ke ? html`<div class="dv-viec">${b.link ? html`<a class="nut" href="${b.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở bài đã đăng</a>` : ''}${b.thiet_ke ? html`<a class="nut" href="${b.thiet_ke}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở thiết kế</a>` : ''}</div>` : ''}
    ${luatKenh(b.nh)}<h3>Nội dung ${b.nd ? html`<button type="button" class="nut mk-nho" data-chep>${icon('chep')}Chép chữ</button>` : ''}</h3>${b.nd ? html`<div class="mk-chu xuong">${chuAnh(b.nd)}</div>` : html`<p class="mo">Chưa viết.</p>`}${b.ghi_chu ? html`<h3>Ghi chú</h3><p class="xuong">${b.ghi_chu}</p>` : ''}
    ${b.kenh_khac.length ? html`<h3>Cùng bài ở kênh khác</h3><ul class="dv-gon">${b.kenh_khac.map(k => html`<li data-khac="${k.id}"><div>${Mk.kenh(k.kenh)}</div><span>${Mk.ttBai(k)}</span></li>`)}</ul>` : ''}${Mk.lichSu(b.lich_su)}`;

  /* Bài website: duyệt là chốt đúng bản sẽ lên web, nên hộp duyệt bày cả chữ bài lẫn phần cho Google. dau của b lấy từ trước: ai sửa xen vào thì máy chủ chặn bằng 409 */
  const docWeb = (b, r, cm) => { const w = r.web, thieu = (r.cham?.ds || []).filter(x => x.muc === 'chan' && !x.dat); return html`<p>Đọc bản này trước khi duyệt. Duyệt xong thì đúng bản này được đưa lên website.</p>
    ${thieu.length ? html`<p class="nhac vang">${icon('canh')}<span>Duyệt được nhưng chưa đưa lên web được, chưa đạt: ${thieu.map(x => x.ten.toLowerCase()).join('; ')}.</span></p>` : ''}
    <dl class="dv-tin"><div><dt>Tiêu đề trên Google</dt><dd>${w.tieu_de || b.ten}</dd></div><div><dt>Mô tả</dt><dd>${w.mo_ta || 'Chưa viết'}</dd></div><div><dt>Đường dẫn</dt><dd>${w.duong_dan || 'Tự lấy theo tên bài'}</dd></div><div><dt>Từ khóa chính</dt><dd>${w.tu_khoa || 'Chưa chọn'}</dd></div><div><dt>Chuyên mục</dt><dd>${w.chuyen_muc.length ? w.chuyen_muc.map(i => cm.find(c => c.id === i)?.ten || `Mã ${i}`).join(', ') : 'Chuyên mục mặc định của website'}</dd></div></dl>${b.nd ? html`<div class="mk-chu xuong" tabindex="0" role="region" aria-label="Nội dung bài">${chuAnh(b.nd, r.anh.ds)}</div>` : html`<p class="mo">Bài chưa có nội dung.</p>`}${r.anh.ds.length ? html`<h3>Ảnh của bài</h3><ul class="wb-anh">${r.anh.ds.map((a, i) => html`<li><img src="${GOC}/api/dv/web/anh?id=${b.id}&ma=${a.ma}" alt="${a.alt || `Ảnh số ${i + 1}`}"><div><b>Ảnh số ${i + 1}</b><p class="mo">${[a.dai_dien && 'Ảnh đại diện', a.trong_bai && 'Nằm trong bài', !a.dai_dien && !a.trong_bai && 'Không gửi lên web'].filter(Boolean).join(', ')}</p><p class="mo">${a.alt || 'Chưa có chữ thay thế'}</p></div></li>`)}</ul>` : ''}`; };
  const buoc = async (b, viec, sau, doc = sau) => {
    let web = ''; if (viec === 'duyet' && b.kenh === 'web') try { const r = await api.get('/api/dv/web/bai', { id: b.id }); web = docWeb(b, r, r.web.chuyen_muc.length ? (await api.get('/api/dv/web/chuyen-muc').catch(() => ({ ds: [] }))).ds : []); } catch (e) { return App.toast(e.message, 'loi'); }
    const gui = f => api.post('/api/dv/bai/buoc', { id: b.id, viec, ...f });
    if (viec === 'gui') return App.lam(null, async () => { await gui({}); await sau(); }, 'Đã gửi duyệt');
    if (viec === 'rut') { if (await App.hoi(`Rút "${b.ten}" về để sửa?`, { nut: 'Rút về', giaiThich: 'Bài ra khỏi hàng chờ duyệt, sửa xong thì gửi lại.' })) await App.lam(null, async () => { await gui({}); await sau(); }, 'Đã rút về'); return; }
    const than = { duyet: () => html`${o('Ngày đăng', oNgay('ngay', b.ngay), { bat: true })}${o('Giờ đăng', html`<input type="time" name="gio" value="${b.gio}">`)}`, dang: () => html`${o('Link bài đã đăng', html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${b.link}">`)}${o('Ngày đăng', oNgay('dang_ngay', homNay(), { max: homNay() }), { bat: true })}${o('Hoặc ghi đã đăng ở đâu', html`<input name="nd" maxlength="500" autocomplete="off">`, { goi: 'Dùng khi kênh không có link, ví dụ sự kiện, email' })}` }[viec]
      || (() => o(viec === 'tra' ? 'Cần sửa gì' : 'Vì sao mở lại', html`<textarea name="nd" rows="3" maxlength="2000"></textarea>`, { bat: true, goi: 'Người viết sẽ thấy lời này' }));
    App.modal({ tieuDe: { duyet: 'Duyệt và lên lịch', dang: 'Ghi đã đăng', tra: 'Trả sửa', mo_lai: 'Mở lại để sửa' }[viec], rong: web ? '' : 'nho', nut: { duyet: 'Duyệt', dang: 'Ghi đã đăng', tra: 'Trả sửa', mo_lai: 'Mở lại' }[viec], than: html`<div class="luoi mot"><p class="${web ? '' : 'mo'}">${web ? html`<b>${b.ten}</b>` : b.ten}</p>${web}${viec === 'duyet' && b.nh && b.nh.tt !== 2 ? canhKenh(b.nh) : ''}${than()}</div>`, luu: async f => {
      try { await gui(web && b.dau ? { ...f, dau: b.dau } : f); } catch (e) {
        if (b.kenh !== 'web' || e.ma !== 409 || !['duyet', 'mo_lai'].includes(viec)) throw e;
        if (viec === 'mo_lai') return App.toast(e.message, 'loi', { nut: [['Mở phần website', () => App.moBaiWeb(b.id)]], lau: 12000 });
        setTimeout(async () => { await doc(); App.toast(e.message, 'loi', { lau: 8000 }); }); return; /* bài vừa bị sửa: đóng hộp, mở bản mới để đọc lại. Báo sau cùng để câu báo nổi trên ngăn */
      }
      App.toast('Đã lưu'); await sau();
    } });
  };

  const chep = (b, sau) => { const co = [b.kenh, ...b.kenh_khac.map(k => k.kenh)]; App.modal({ tieuDe: 'Chép sang kênh khác', nut: 'Chép', than: html`<div class="luoi"><p class="mo ca">Bản mới ở bước Đang viết để bạn sửa cho hợp từng kênh. Kênh đã có bài này thì không hiện.</p><fieldset class="mk-chon ca"><legend>Chép sang</legend>${Object.entries(Mk.KENH).filter(([k]) => !co.includes(k)).map(([k, [ten]]) => html`<label><input type="checkbox" name="kenh" data-ds value="${k}"><span>${Mk.o1(k)}${ten}</span></label>`)}</fieldset>${o('Ngày đăng', oNgay('ngay', b.ngay))}</div>`,
    luu: async f => { const r = await api.post('/api/dv/bai/nhan-ban', { id: b.id, ...f }); App.toast(`Đã chép sang ${r.so} kênh`); await sau(); } }); };

  const mo = id => Mk.ngan('/api/dv/bai/mot', id, chiTiet, (d, b, lai) => {
    Mk.ganGhi(d, 'bai', id, lai);
    on(d, 'click', '[data-buoc]', n => buoc(b(), n.dataset.buoc, lai));
    on(d, 'click', '[data-toi]', n => App.lam(n, async () => { await api.post('/api/dv/bai/buoc', { id, viec: 'chuyen', toi: +n.dataset.toi }); await lai(); }));
    on(d, 'click', '[data-sua]', n => App.lam(n, () => sua(b(), {}, lai)));
    on(d, 'click', '[data-nhan]', () => chep(b(), lai));
    on(d, 'click', '[data-len-web]', () => { d.dong(); App.moBaiWeb(id); });
    on(d, 'click', '[data-chep]', () => App.chep(chuAnh(b().nd), 'Đã chép chữ bài'));
    on(d, 'click', '[data-hm]', () => App.moHangMuc(b().hm_id));
    on(d, 'click', '[data-khac]', n => { d.dong(); mo(+n.dataset.khac); });
    on(d, 'click', '[data-bo]', () => Mk.boMuc(b().ten, '/api/dv/bai/bo', id, 'Bài không còn trong lịch nội dung. Nhật ký vẫn giữ.', async () => { d.dong(); await App.lamMoi(); }, b().updated));
  });

  /* Ô Kênh lãnh đạo và Tuyến, chỉ hiện khi kênh là LinkedIn. Chọn kênh thì điền người viết, người duyệt, giờ nếu đang trống */
  const oNh = (c, x, khoa) => { const ds = x.nh_id && !c.nh.some(k => k.id === x.nh_id) ? [{ id: x.nh_id, ten: x.nh?.ten || 'Kênh đang chọn', giu: true }, ...c.nh] : c.nh; return !ds.length ? '' : html`<div class="luoi ca nh-chon" data-nh ${x.kenh === 'in' ? '' : 'hidden'}>${khoa && x.nh_id ? o('Kênh lãnh đạo', html`<input value="${ds.find(k => k.id === x.nh_id).ten}" readonly><input type="hidden" name="nh_id" value="${x.nh_id}">`) : o('Kênh lãnh đạo', chon('nh_id', ds.map(k => [k.id, k.ten]), x.nh_id || '', { rong: 'Không thuộc kênh nào' }))}${o('Tuyến nội dung', html`<select name="tuyen_id"></select>`)}<div class="ca nh-nhac" data-luat></div></div>`; };
  const ganNh = (d, c, x, moi) => {
    const hop = $('[data-nh]', d); if (!hop) return; const n = $('[name=nh_id]', hop), v = k => $(`[name=${k}]`, d), kenh = v('kenh'); let macDinh = moi;
    const xem = dien => {
      const k = c.nh.find(m => m.id === +n.value), t = $('[name=tuyen_id]', hop), giu = +n.value === x.nh_id && x.tuyen_id, ds = [...(giu && !k?.tuyen.some(m => m.id === giu) ? [{ id: giu, ten: x.nh?.tuyen || 'Tuyến đang chọn' }] : []), ...(k?.tuyen || [])];
      ve(t, html`<option value="">Chưa chọn</option>${ds.map(m => html`<option value="${m.id}">${m.ten}${m.tl ? ` (${m.tl}%)` : ''}</option>`)}`); t.value = giu || ''; t.closest('.o').hidden = !n.value;
      ve($('[data-luat]', hop), html`${k && k.tt !== 2 ? canhKenh(k) : ''}${luatKenh(k || (giu || +n.value === x.nh_id ? x.nh : null))}`);
      if (!dien || !k) return; const w = v('viet_id'), y = v('duyet_id'), g = v('gio');
      if (w && k.viet_id && (!w.value || macDinh)) w.value = k.viet_id; if (y && !y.value && k.duyet_id && String(k.duyet_id) !== w?.value) y.value = k.duyet_id; if (g && !g.value) g.value = k.gio;
    };
    v('viet_id')?.addEventListener('change', () => { macDinh = false; }); n.addEventListener('change', () => xem(true)); kenh.addEventListener('change', () => { hop.hidden = kenh.value !== 'in'; }); xem(moi);
  };

  const sua = async (b = null, dat = {}, sau = () => App.lamMoi()) => {
    let c; try { c = await api.get('/api/dv/bai/chon'); } catch (e) { return App.toast(e.message, 'loi'); }
    const x = b || { kenh: 'fb', viet_id: App.me.id, ...dat }, ma = Dv.maMoi(), khoa = b && b.tt >= 3, them = (ds, id, ten) => id && !ds.some(m => m.id === id) ? [{ id, ten: ten || 'Đang chọn' }, ...ds] : ds, dis = khoa ? html`readonly` : '';
    App.modal({ tieuDe: b ? 'Sửa bài' : 'Thêm bài', nut: b ? 'Lưu' : 'Thêm bài', than: html`<div class="luoi">${khoa ? html`<p class="nhac ca">${icon('khoa')}<span>Bài ${b.tt === 3 ? 'đang chờ duyệt' : 'đã duyệt'} nên chỉ đổi được ngày, người và chỗ gắn. Muốn sửa chữ thì ${b.tt === 3 ? 'rút về' : 'mở lại'} trước.</span></p>` : ''}
      ${o('Tên bài', html`<input name="ten" maxlength="200" autocomplete="off" value="${x.ten || ''}" ${dis}>`, { ca: true, bat: true })}${o('Kênh', khoa ? html`<input value="${Mk.KENH[x.kenh][0]}" readonly><input type="hidden" name="kenh" value="${x.kenh}">` : chon('kenh', Object.entries(Mk.KENH).map(([k, v]) => [k, v[0]]), x.kenh))}${o('Chiến dịch', chon('cd_id', them(c.cd, x.cd_id, x.cd).map(m => [m.id, m.ten]), x.cd_id || '', { rong: 'Không thuộc chiến dịch nào' }))}
      ${oNh(c, x, khoa)}${o('Ngày đăng', oNgay('ngay', x.ngay))}${o('Giờ đăng', html`<input type="time" name="gio" value="${x.gio || ''}">`)}
      ${c.xem_het ? html`${o('Người viết', chon('viet_id', Mk.dsNguoi(x.viet_id), x.viet_id || '', { rong: 'Chưa giao' }))}${o('Người duyệt', chon('duyet_id', Mk.dsNguoi(x.duyet_id).filter(u => c.nguoi_duyet.includes(u[0])), x.duyet_id || '', { rong: 'Ai có quyền duyệt cũng được' }))}${Mk.oKhach({ viet: 'Viết bài', duyet: 'Duyệt bài' }, c.dt, x.dt)}` : ''}
      ${o('Nội dung', html`<textarea name="nd" rows="8" maxlength="20000" ${dis}>${x.nd || ''}</textarea>`, { ca: true })}${o('Link thiết kế, ảnh, video', html`<input name="thiet_ke" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${x.thiet_ke || ''}" ${dis}>`, { ca: true })}
      ${o('Thuộc hạng mục', chon('hm_id', them(c.hm, x.hm_id, x.hm).map(m => [m.id, m.ten]), x.hm_id || '', { rong: 'Không gắn' }), { ca: true })}${o('Ghi chú', html`<textarea name="ghi_chu" rows="2" maxlength="2000">${x.ghi_chu || ''}</textarea>`, { ca: true })}</div>`,
      mo: d => ganNh(d, c, x, !b),
      luu: async f => { const dt = Mk.docKhach(f); await api.post('/api/dv/bai', { ...f, ...dt, ...(b ? { id: b.id, updated: b.updated } : { ma_gui: ma }) }); App.toast(b ? 'Đã lưu' : 'Đã thêm bài'); await sau(); } });
  };
  App.moBai = mo; App.suaBai = sua;
  App.buocBai = async (id, viec, sau) => { try { await buoc(await api.get('/api/dv/bai/mot', { id }), viec, sau, async () => { await sau?.(); await mo(id); }); } catch (e) { App.toast(e.message, 'loi'); } };
})();
