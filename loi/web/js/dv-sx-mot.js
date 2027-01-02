'use strict';
/* Một mục sản xuất: ngăn chi tiết, hộp soạn, các bước. App.moSx(id), App.suaSx(mục|null, loại, sau), App.buocSx(mục, việc, sau) */
(() => {
  const NUT = { duyet: 'Duyệt', tra: 'Trả sửa', rut: 'Rút về để sửa', mo_lai: 'Mở lại để sửa' };
  const oLink = (name, v = '') => html`<input name="${name}" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${v}">`;
  const tenToi = s => { const sau = Sx.mot(s.loai).buoc[s.tt + 1]; return sau.kieu === 'duyet' ? 'Gửi duyệt' : `Sang bước ${sau.ten.toLowerCase()}`; };
  const buocHinh = s => { const b = Sx.mot(s.loai).buoc; return html`<ol class="dv-buoc mk-buoc">${b.map((x, i) => html`<li class="${i < s.tt || s.xong ? 'qua' : i === s.tt ? 'nay' : ''}"><i>${i < s.tt || s.xong ? icon('xong') : i + 1}</i><span>${x.ten}</span></li>`)}</ol>`; };
  const chiTiet = s => {
    const l = Sx.mot(s.loai), chu = l.cot.filter(c => c.kieu !== 'link' && s.nd[c.khoa]), link = l.cot.filter(c => c.kieu === 'link');
    return html`${buocHinh(s)}${s.tra ? html`<p class="nhac vang">${icon('canh')}<span><b>Cần sửa:</b> ${s.tra}</span></p>` : ''}
      <div class="dv-viec">${s.nut.includes('toi') ? html`<button type="button" class="nut chinh" data-buoc="toi">${tenToi(s)}</button>` : ''}${Object.keys(NUT).filter(v => s.nut.includes(v)).map(v => html`<button type="button" class="nut ${v === 'duyet' ? 'chinh' : ''}" data-buoc="${v}">${NUT[v]}</button>`)}${s.nut.includes('sua') ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>` : ''}${s.nut.includes('bo') ? html`<button type="button" class="nut-icon" data-bo aria-label="Bỏ mục này" title="Bỏ">${icon('xoa')}</button>` : ''}</div>
      <dl class="dv-tin">${Object.entries(l.nguoi).map(([k, t]) => html`<div><dt>${t}</dt><dd>${Mk.hai(s[k], s.dt[k.slice(0, -3)])}</dd></div>`)}<div><dt>Người duyệt</dt><dd>${s.duyet_id ? App.tenNV(s.duyet_id) : 'Ai có quyền duyệt cũng được'}${Mk.khach(s.dt.duyet)}</dd></div>${s.tu ? html`<div><dt>Bắt đầu</dt><dd>${fmt.ngay(s.tu)}</dd></div>` : ''}<div><dt>Hạn</dt><dd class="${s.tre ? 'qua-han' : ''}">${s.han ? fmt.ngay(s.han) : 'Chưa có'}</dd></div>${s.ngay ? html`<div><dt>Dự kiến đăng</dt><dd>${fmt.ngay(s.ngay)}</dd></div>` : ''}${s.xong ? html`<div><dt>Xong ngày</dt><dd>${fmt.ngay(s.xong_ngay)}</dd></div>` : ''}${s.khach_ten ? html`<div><dt>${Dv.khach()} duyệt</dt><dd>${s.khach_ten}, ${fmt.ngay(s.khach_ngay)}</dd></div>` : ''}${s.hm ? html`<div><dt>Hạng mục</dt><dd><button type="button" class="dv-ten" data-hm>${s.hm}</button></dd></div>` : ''}<div><dt>Mã CRM</dt><dd class="so">${s.id}</dd></div></dl>
      <h3>Tệp và link</h3><ul class="sx-link">${link.map(c => html`<li><span>${c.ten}</span>${s.nd[c.khoa] ? html`<a href="${s.nd[c.khoa]}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở</a>` : html`<small class="mo">Chưa có</small>`}</li>`)}</ul>
      ${chu.length ? html`<h3>Thông tin</h3><dl class="sx-chu">${chu.map(c => html`<div><dt>${c.ten}</dt><dd class="xuong">${s.nd[c.khoa]}</dd></div>`)}</dl>` : ''}${s.ghi_chu ? html`<h3>Ghi chú</h3><p class="xuong">${s.ghi_chu}</p>` : ''}${Mk.lichSu(s.lich_su)}`;
  };

  App.buocSx = (s, viec, sau) => {
    const l = Sx.mot(s.loai), nay = l.buoc[s.tt], toi = l.buoc[s.tt + 1], can = nay.can && l.cot.find(c => c.khoa === nay.can), khach = viec === 'duyet' && App.co('hm_khach');
    const chu = (ten, them) => o(ten, html`<textarea name="nd" rows="3" maxlength="2000"></textarea>`, them), hanSau = () => toi.kieu === 'xong' ? '' : o(`Hạn bước ${toi.ten.toLowerCase()}`, oNgay('han', ''), { goi: 'Bỏ trống thì giữ hạn đang có' });
    const than = { toi: () => html`${can ? o(can.ten, oLink('link', s.nd[can.khoa]), { bat: true }) : ''}${toi.kieu === 'xong' ? o('Ngày hoàn thành', oNgay('xong_ngay', homNay(), { max: homNay() }), { bat: true }) : hanSau()}${chu('Ghi chú')}`,
      duyet: () => html`${khach ? html`<details class="sx-khach"><summary>${Dv.khach()} đã duyệt</summary><div class="luoi mot">${o('Người duyệt phía khách', html`<input name="khach_ten" maxlength="80" autocomplete="off">`)}${o('Ngày khách duyệt', oNgay('khach_ngay', homNay(), { max: homNay() }))}${o('Bằng chứng', oLink('link'), { goi: 'Link email, tin nhắn. Không có thì ghi rõ ở ô dưới' })}</div></details>` : ''}${hanSau()}${chu('Nhận xét')}` }[viec];
    App.modal({ tieuDe: viec === 'toi' ? tenToi(s) : NUT[viec], rong: 'nho', nut: viec === 'toi' ? tenToi(s) : NUT[viec], than: html`<div class="luoi mot"><p class="mo">${s.ten}</p>${than ? than() : viec === 'rut' ? chu('Ghi chú') : chu(viec === 'tra' ? 'Cần sửa gì' : 'Vì sao mở lại', { bat: true, goi: 'Người làm sẽ thấy lời này' })}</div>`,
      luu: async f => { if (viec === 'duyet' && !f.khach_ten) { delete f.khach_ngay; delete f.link; } await api.post('/api/dv/sx/buoc', { id: s.id, viec, ...f }); App.toast('Đã lưu'); await sau(); } });
  };

  App.suaSx = async (s = null, loai = s?.loai, sau = () => App.lamMoi()) => {
    await Sx.nap(); /* luôn đọc lại để gợi ý ngành mới nhất */
    const l = Sx.mot(loai), ql = App.co('hm_giao'), c = await api.get('/api/dv/bai/chon'), x = s || { nd: {} }, ma = Dv.maMoi(), khoa = new Set(l.buoc.slice(0, x.tt || 0).map(b => b.can).filter(k => k && x.nd[k]));
    const hm = x.hm_id && !c.hm.some(h => h.id === x.hm_id) ? [{ id: x.hm_id, ten: x.hm || 'Đang chọn' }, ...c.hm] : c.hm;
    App.modal({ tieuDe: s ? 'Sửa' : `Thêm: ${l.ten}`, nut: 'Lưu', than: html`<div class="luoi">${o('Tên', html`<input name="ten" maxlength="200" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}
      ${ql ? html`${Object.entries(l.nguoi).map(([k, t]) => o(t, chon(k, Mk.dsNguoi(x[k]), x[k] || '', { rong: 'Chưa giao' })))}${o('Người duyệt', chon('duyet_id', Mk.dsNguoi(x.duyet_id).filter(u => c.nguoi_duyet.includes(u[0]) || u[0] === x.duyet_id), x.duyet_id || '', { rong: 'Ai có quyền duyệt cũng được' }))}${Mk.oKhach({ ...Object.fromEntries(Object.entries(l.nguoi).map(([k, t]) => [k.slice(0, -3), t])), duyet: 'Người duyệt' }, c.dt, x.dt)}` : ''}
      ${o('Bắt đầu', oNgay('tu', x.tu))}${o('Hạn', oNgay('han', x.han))}${loai === 'tu_lieu' ? '' : o('Dự kiến đăng', oNgay('ngay', x.ngay))}${ql && hm.length ? o('Thuộc hạng mục', chon('hm_id', hm.map(h => [h.id, h.ten]), x.hm_id || '', { rong: 'Không gắn' }), { ca: true }) : ''}
      ${l.cot.map(k => o(k.ten, k.kieu === 'dai' ? html`<textarea name="o_${k.khoa}" rows="2" maxlength="4000">${x.nd[k.khoa] || ''}</textarea>` : k.kieu === 'chon' ? chon('o_' + k.khoa, k.chon.map(c => [c, c]), x.nd[k.khoa] || '', { rong: 'Chưa chọn' }) : k.kieu === 'link' ? html`<input name="o_${k.khoa}" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${x.nd[k.khoa] || ''}" ${khoa.has(k.khoa) ? 'readonly' : ''}>` : html`<input name="o_${k.khoa}" maxlength="300" autocomplete="off" ${k.khoa === 'nganh' ? 'list=sx-nganh' : ''} value="${x.nd[k.khoa] || ''}">`, { ca: k.kieu === 'dai', goi: khoa.has(k.khoa) ? 'Đã nộp. Rút về hoặc mở lại thì sửa được' : '' }))}
      ${o('Ghi chú', html`<textarea name="ghi_chu" rows="3" maxlength="4000">${x.ghi_chu || ''}</textarea>`, { ca: true })}<datalist id="sx-nganh">${Sx.nganh().map(n => html`<option value="${n}"></option>`)}</datalist></div>`,
      luu: async f => {
        if (!f.ten) throw new Error('Nhập tên');
        const dt = Mk.docKhach(f), nd = {}; for (const k of l.cot) { nd[k.khoa] = f['o_' + k.khoa] ?? ''; delete f['o_' + k.khoa]; }
        const giu = ql ? {} : { hm_id: x.hm_id, duyet_id: x.duyet_id };
        await api.post('/api/dv/sx', { ngay: x.ngay, ...giu, ...f, ...dt, nd, ...(ql && !hm.length ? { hm_id: x.hm_id } : {}), ...(s ? { id: s.id, updated: s.updated } : { loai, ma_gui: ma }) }); App.toast('Đã lưu'); await sau();
      } });
  };

  App.moSx = async id => {
    if (!Sx.ds().length) await Sx.nap();
    return Mk.ngan('/api/dv/sx/mot', id, chiTiet, (d, s, lai) => {
      Mk.ganGhi(d, 'sx', id, lai);
      on(d, 'click', '[data-buoc]', b => App.buocSx(s(), b.dataset.buoc, lai));
      on(d, 'click', '[data-sua]', b => App.lam(b, () => App.suaSx(s(), s().loai, lai)));
      on(d, 'click', '[data-hm]', () => App.moHangMuc(s().hm_id));
      on(d, 'click', '[data-bo]', () => Mk.boMuc(s().ten, '/api/dv/sx/bo', id, 'Mục này không còn hiện ở bảng sản xuất. Nhật ký vẫn giữ.', async () => { d.dong(); await App.lamMoi(); }, s().updated));
    });
  };
})();
