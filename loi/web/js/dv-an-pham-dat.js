'use strict';
/* Xưởng ấn phẩm: hộp đặt đơn, hộp thêm khuôn bằng link. Ap.dat({loai, ten, de, vao:{khóa: chữ}, khuon_id, phu_id}) mở hộp điền sẵn. */
(() => {
  const DAI = 20000, NANG = 2e6; /* chữ một ô đầu vào, bằng trần của máy chủ; byte của tệp CSV */
  const DT = /(?:^|\D)(?:0|\+?84)[35789](?:[ .]?\d){8}(?!\d)/;
  const bao = el => { const e = new Event('input', { bubbles: true }); e.nguoiChon = true; el.dispatchEvent(e); };
  const noiChu = (o1, chu) => {
    const moi = (o1.value.trim() ? o1.value.trim() + '\n\n' : '') + chu.trim();
    if (moi.length > DAI) throw new Error(`Ô này chứa tối đa ${fmt.so(DAI)} chữ, đang có ${fmt.so(moi.length)}. Bớt cột, bớt dòng rồi thử lại`);
    o1.value = moi; bao(o1);
  };
  const docCsv = async tep => {
    if (!/\.(csv|txt)$/i.test(tep.name)) throw new Error('Chỉ nhận tệp .csv hoặc .txt. Trong Excel chọn Lưu thành, kiểu CSV UTF-8');
    if (tep.size > NANG) throw new Error('Tệp quá lớn. Bớt cột, bớt dòng rồi thử lại');
    const b = new Uint8Array(await tep.arrayBuffer()), u16 = b[0] === 255 && b[1] === 254;
    let chu; try { chu = new TextDecoder(u16 ? 'utf-16le' : 'utf-8', { fatal: true }).decode(b); } catch { throw new Error('Không đọc được chữ trong tệp. Trong Excel chọn Lưu thành, kiểu CSV UTF-8'); }
    if (!chu.trim()) throw new Error('Tệp này trống');
    return chu;
  };
  const oLoai = (ds, dang) => html`<fieldset class="ap-chon"><legend>Bạn cần gì?</legend>${ds.map(l => html`<label><input type="radio" name="loai" value="${l.ma}" ${l.ma === dang ? 'checked' : ''} ${l.co ? '' : 'disabled'}><span>${Ap.hinh(l.ma)}<b>${l.ten}</b><small>${l.co ? l.ta : 'Chưa có thợ'}</small></span></label>`)}</fieldset>`;
  const oVao = (k, v, so) => html`<div class="ap-vao">${o(k.ten, html`<textarea name="o_${k.k}" rows="2" maxlength="${DAI}">${v}</textarea>`, { bat: k.bat_buoc, goi: k.goi_y })}
    ${k.k === 'so_lieu' ? html`<div class="nhom-nut">${so ? html`<button type="button" class="nut be" data-lay-so>${icon('bieudo')}Lấy chỉ số của dự án</button>` : ''}<button type="button" class="nut be" data-chon-tep>${icon('len')}Chọn tệp CSV</button><input type="file" accept=".csv,.txt" hidden data-tep></div><p class="mo">Bỏ tên, số điện thoại khách trước khi gửi</p>` : ''}</div>`;

  Ap.dat = (x = {}) => {
    const T = Ap.T(), q = T.quyen, san = T.loai.filter(l => l.co), ma = Dv.maMoi();
    if (!q.dat) return App.toast('Bạn chỉ xem được, chưa có quyền đặt', 'loi');
    if (!san.length) return App.toast(q.ql ? 'Dự án chưa có thợ nào. Bấm Nhập gói ở một thẻ thợ trước' : 'Dự án chưa có thợ nào. Nhờ quản lý dự án nhập gói', 'loi');
    if (x.loai && !san.some(l => l.ma === x.loai)) App.toast(`Thợ ${Ap.loai(x.loai)?.ten.toLowerCase() || 'này'} chưa có trong dự án, chọn loại khác`, 'loi');
    const dau = san.some(l => l.ma === x.loai) ? x.loai : san[0].ma, giu = { ...x.vao };
    let khuon = x.khuon_id || '';
    const rieng = l => html`${l.viec_mau.length ? html`<div class="ap-mau" role="group" aria-label="Đề bài mẫu"><small class="mo">Bấm để lấy mẫu</small>${l.viec_mau.slice(0, 3).map(m => html`<button type="button" data-mau="${m}">${m}</button>`)}</div>` : ''}${l.dau_vao.map(k => oVao(k, giu[k.k] || '', q.so))}
      ${l.khuon.length ? html`<div class="ap-vao">${o('Làm theo khuôn', chon('khuon_id', l.khuon.map(k => [k.id, k.ten]), khuon, { rong: 'Không theo khuôn nào' }))}<div data-khuon></div></div>` : ''}`;
    App.modal({
      tieuDe: 'Đặt ấn phẩm', nut: 'Gửi cho thợ', huongDan: 'an-pham',
      than: html`<div class="ap-dat">${oLoai(T.loai, dau)}${o('Tên ấn phẩm', html`<input name="ten" maxlength="150" autocomplete="off" placeholder="Ví dụ: Ảnh ưu đãi tháng này" value="${x.ten || ''}">`, { bat: true })}
        ${o('Đề bài', html`<textarea name="de" rows="4" maxlength="2500" placeholder="Ai xem, xem xong phải làm gì">${x.de || ''}</textarea>`, { bat: true })}<div class="ap-rieng" data-rieng></div>
        <div class="luoi">${q.giao ? o('Người đứng tên', chon('phu_id', Mk.dsNguoi(x.phu_id), x.phu_id || App.me.id)) : ''}${o('Cần xong trước', oNgay('han', '', { min: homNay() }))}</div></div>`,
      mo: d => {
        const loai = () => Ap.loai($('[name=loai]:checked', d).value), noi = $('[data-rieng]', d), soLieu = () => $('[name=o_so_lieu]', d);
        const veKhuon = () => { const n = $('[data-khuon]', d), k = loai().khuon.find(i => i.id === +khuon); if (n) ve(n, k ? html`<div class="ap-khuon">${k.link.length ? html`<a href="${k.link[0].url}" target="_blank" rel="noopener noreferrer">${icon('ra')}Xem khuôn</a>` : ''}${k.giu ? html`<p><b>Phải giữ:</b> ${k.giu}</p>` : ''}</div>` : ''); };
        const doi = () => { if (!loai().khuon.some(k => k.id === +khuon)) khuon = ''; ve(noi, rieng(loai())); veKhuon(); };
        doi();
        on(d, 'change', '[name=loai]', () => { for (const t of $$('[name^=o_]', noi)) giu[t.name.slice(2)] = t.value; doi(); });
        on(d, 'change', '[name=khuon_id]', s => { khuon = s.value; veKhuon(); });
        on(d, 'click', '[data-mau]', b => { const t = $('[name=de]', d); t.value = (t.value.trim() ? t.value.trim() + '\n' : '') + b.dataset.mau; bao(t); t.focus(); });
        on(d, 'click', '[data-lay-so]', b => App.lam(b, async () => { const r = await api.get('/api/dv/ap/so', { thang: 6 }); if (!r.dong) return App.toast('Dự án chưa có chỉ số nào trong 6 tháng gần đây', 'loi'); noiChu(soLieu(), r.chu); App.toast(`Đã lấy ${fmt.so(r.dong)} dòng chỉ số`); }));
        on(d, 'click', '[data-chon-tep]', () => $('[data-tep]', d).click());
        on(d, 'change', '[data-tep]', i => { const tep = i.files[0]; i.value = ''; if (tep) App.lam($('[data-chon-tep]', d), async () => { const chu = await docCsv(tep); if (DT.test(chu) && !await App.hoi('Tệp có vẻ chứa số điện thoại', { nut: 'Vẫn dùng tệp này', huy: 'Chọn tệp khác', nguy: true, giaiThich: 'Nội dung này sẽ gửi cho AI. Xóa cột tên, số điện thoại khách rồi chọn lại.' })) return; noiChu(soLieu(), chu); App.toast('Đã đọc tệp'); }); });
      },
      luu: async (f, d) => {
        const l = Ap.loai(f.loai), thieu = (ten, cau) => { $(`[name="${ten}"]`, d)?.focus(); throw new Error(cau); }, vao = {};
        if (!f.ten) thieu('ten', 'Đặt tên cho ấn phẩm');
        if (f.de.length < 10) thieu('de', 'Ghi đề bài: ai xem, xem xong phải làm gì');
        for (const k of l.dau_vao) { const v = f['o_' + k.k]; if (v) vao[k.k] = v; else if (k.bat_buoc) thieu('o_' + k.k, `Còn thiếu: ${k.ten}`); }
        const r = await api.post('/api/dv/ap', { loai: f.loai, ten: f.ten, de: f.de, dau_vao: vao, han: f.han, ...(f.khuon_id ? { khuon_id: +f.khuon_id } : {}), ...(f.phu_id ? { phu_id: +f.phu_id } : {}), ma_gui: ma });
        App.toast('Đã gửi cho thợ'); Ap.lai(); setTimeout(() => App.lam(null, () => Ap.mo(r.id)));
      },
    });
  };

  Ap.themKhuon = (loai = '') => {
    const ma = Dv.maMoi();
    App.modal({
      tieuDe: 'Thêm khuôn bằng link', rong: 'nho', nut: 'Thêm khuôn',
      than: html`<div class="luoi mot">${o('Loại', chon('loai', Ap.T().loai.map(l => [l.ma, l.ten]), loai))}${o('Tên khuôn', html`<input name="ten" maxlength="150" autocomplete="off">`, { bat: true })}${o('Link', html`<input name="url" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://">`, { bat: true, goi: 'Link mở được để thợ xem và làm theo' })}${o('Phải giữ', html`<textarea name="giu" rows="3" maxlength="500" placeholder="Ví dụ: chữ to, nền sáng, một nút duy nhất"></textarea>`)}</div>`,
      luu: async f => { if (!f.ten) throw new Error('Đặt tên cho khuôn'); if (!/^https:\/\//.test(f.url)) throw new Error('Dán link của khuôn, bắt đầu bằng https://'); await api.post('/api/dv/ap/khuon', { ...f, ma_gui: ma }); App.toast('Đã thêm khuôn'); await Ap.lai(); },
    });
  };
})();
