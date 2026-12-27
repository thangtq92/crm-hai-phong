'use strict';
/* Nhân sự: danh sách chức danh chuẩn. NS.oChuc = ô chọn trong hồ sơ, NS.hopChuc = hộp quản lý mở từ màn Nhân viên */
(() => {
  const A = '/tt/api/ns/ho-so/chuc-danh', MAU = { 1: 'vang', 2: 'xanh', 3: 'tim', 4: 'la', 5: 'ngoc' };
  const nguoi = (ds, toi = 3) => ds.length > toi + 1 ? `${ds.slice(0, toi).join(', ')} và ${ds.length - toi} người nữa` : ds.join(', ');
  const soNguoi = i => [i.so && `${i.so} người`, i.kiem && `${i.kiem} kiêm nhiệm`].filter(Boolean).join(', ');

  /* Chức danh dùng chung lên trước, rồi tới từng phòng. Tên cũ gõ tay vẫn hiện để không mất khi lưu */
  NS.oChuc = (c, name, gt = '', rong = 'Chọn chức danh') => {
    const mo = c.chuc_danh.filter(i => !i.an), op = i => html`<option value="${i.ten}" ${i.ten === gt ? 'selected' : ''}>${i.ten}</option>`, phong = c.phong.filter(p => mo.some(i => i.phong_id === p.id));
    return html`<select name="${name}" aria-label="Chức danh"><option value="">${rong}</option>${gt && !mo.some(i => i.ten === gt) ? html`<option value="${gt}" selected>${gt} (${c.chuc_danh.some(i => i.ten === gt) ? 'đã ngừng dùng' : 'chưa có trong danh sách'})</option>` : ''}
      ${mo.filter(i => !i.phong_id).map(op)}${phong.map(p => html`<optgroup label="Phòng ${p.ten}">${mo.filter(i => i.phong_id === p.id).map(op)}</optgroup>`)}</select>`;
  };

  /* Xếp các tên gõ tay: phần mềm chỉ gợi ý, người dùng xem rồi mới đổi */
  const hopGom = (D, xong) => {
    const mo = D.ds.filter(i => !i.an).map(i => [i.id, `Đổi thành ${i.ten}`]);
    App.modal({
      tieuDe: 'Xếp các tên đang gõ tay', nut: 'Lưu cách xếp', than: html`<p class="mo tt-duoi">Xem lại từng dòng rồi bấm lưu. Chưa bấm thì chưa hồ sơ nào đổi. Quyền trong CRM giữ nguyên.</p>
        <ul class="nh-ds nh-gom">${D.la.map((l, k) => html`<li><div><b>${l.ten}</b><small>${[soNguoi(l), l.phong.length && `phòng ${l.phong.join(', ')}`].filter(Boolean).join(', ')}: ${nguoi(l.nguoi)}</small></div>${chon('g' + k, [['moi', 'Giữ tên, thêm vào danh sách'], ...mo, ['', 'Để sau']], l.goi_y || 'moi', { nhan: 'Cách xếp ' + l.ten })}</li>`)}</ul>`,
      luu: async f => {
        const ds = D.la.map((l, k) => ({ ten: l.ten, sang: f['g' + k] === 'moi' ? 'moi' : +f['g' + k] })).filter(i => i.sang);
        if (!ds.length) throw new Error('Mọi dòng đang để sau. Chọn cách xếp cho ít nhất một tên');
        const kq = await api.post(A + '/gom', { ds }); App.toast(`Đã xếp chức danh cho ${kq.so} hồ sơ`); xong();
      },
    });
  };

  const hopSua = async (D, i, xong) => {
    const c = await NS.chung();
    App.modal({
      tieuDe: i ? `Sửa chức danh ${i.ten}` : 'Thêm chức danh', rong: 'nho', than: html`<div class="luoi mot">${o('Tên chức danh', html`<input name="ten" value="${i?.ten || ''}" maxlength="80" autocomplete="off" placeholder="Ví dụ: Quay phim">`, { bat: true, goi: i && i.so + i.kiem ? `${soNguoi(i)} đang giữ, đổi tên thì hồ sơ của họ đổi theo` : '' })}
        ${o('Cấp bậc', chon('cap', D.cap, i?.cap || 4))}${o('Thuộc phòng', chon('phong_id', c.phong.filter(p => !p.an || p.id === i?.phong_id).map(p => [p.id, p.ten]), i?.phong_id || '', { rong: 'Dùng chung mọi phòng' }))}
        ${i ? html`<label class="kiem"><input type="checkbox" name="an" ${i.an ? 'checked' : ''}>Ngừng dùng, không cho chọn mới</label>` : ''}</div>`,
      luu: async f => { const kq = await api.post(A, { ...f, ...(i ? { id: i.id } : {}) }); App.toast(kq.doi ? `Đã lưu, ${kq.doi} hồ sơ đổi tên theo` : 'Đã lưu chức danh'); xong(); },
    });
  };

  NS.hopChuc = async () => {
    let D = await api.get(A), doiRoi = false;
    const d = App.modal({ tieuDe: 'Chức danh', huongDan: 'nhan-vien.chuc', than: html`<div data-c></div>` }), khung = $('[data-c]', d);
    const dong = i => html`<li class="${i.an ? 'nh-bo' : ''}"><div><b>${i.ten}</b>${i.phong ? html`<span class="nh-cd-phong">${i.phong}</span>` : ''}${i.an ? NS.nhan(['Ngừng dùng', 'dung']) : ''}<small title="${i.nguoi.join(', ')}">${i.so + i.kiem ? html`${soNguoi(i)}${i.nguoi.length ? `: ${nguoi(i.nguoi)}` : ''}` : 'Chưa có ai'}</small></div><button type="button" class="nut be" data-c-sua="${i.id}" aria-label="Sửa ${i.ten}">Sửa</button></li>`;
    const hien = () => ve(khung, html`${D.la.length ? html`<div class="nhac vang nh-nhac"><span>${D.la.length} tên đang gõ tay chưa có trong danh sách</span><button type="button" class="nut be" data-c-gom>Xem và xếp</button></div>` : ''}
      <div class="nh-cd-dau"><p class="mo">${D.tong} người đang làm${D.chua ? html`, <b>${D.chua} người chưa có chức danh</b>` : ''}. Đổi chức danh không đổi quyền trong CRM.</p><button type="button" class="nut" data-c-them>${icon('them')}Thêm chức danh</button></div>
      ${D.cap.map(([k, ten]) => { const ds = D.ds.filter(i => i.cap === k); return ds.length ? html`<section class="nh-cd ${MAU[k]}"><h3><i>${k}</i>${ten}</h3><ul class="nh-ds">${ds.map(dong)}</ul></section>` : ''; })}`);
    const tai = async () => { NS.bo(); doiRoi = true; D = await api.get(A); hien(); };
    d.addEventListener('close', () => { if (doiRoi) App.lamMoi(); });
    on(d, 'click', '[data-c-sua]', b => App.lam(b, () => hopSua(D, D.ds.find(i => i.id === +b.dataset.cSua), tai)));
    on(d, 'click', '[data-c-them]', b => App.lam(b, () => hopSua(D, null, tai)));
    on(d, 'click', '[data-c-gom]', () => hopGom(D, tai));
    hien();
  };
})();
