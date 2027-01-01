'use strict';
/* Form Sổ yêu cầu, một bộ trường cho mọi nơi: nhân viên gửi (yc-nv.js), người giao việc thêm và sửa (yc-sua.js). Tiêu đề, mô tả, loại, mức ưu tiên, ảnh */
(() => {
  const MAU = { 1: 'do', 2: 'cam', 3: 'xanh', 4: 'mo' }, HINH = { gop_y: 'chat', sua: 'canh', de_xuat: 'them', khac: 'chep' };
  const chonMot = (nhan, ten, ds, gt, lop, bat) => html`<div class="o ca" role="radiogroup" aria-label="${nhan}"><span>${nhan}${bat ? html`<b class="bat"> *</b>` : ''}</span><div class="ycn-chon ${lop}">${ds.map(([k, t, l, hinh]) => html`<label class="${l || ''}"><input type="radio" name="${ten}" value="${k}" ${String(k) === String(gt ?? '') ? 'checked' : ''}>${hinh ? icon(hinh) : ''}<span>${t}</span></label>`)}</div></div>`;
  /* o_: { tieuDe, nut, ten: {loai, uu}, r: yêu cầu đang sửa, cu: việc có từ trước, được để trống tiêu đề và loại, tieu, mo: số ký tự tối đa, nhanUu, dan: câu nhắc dưới mô tả,
     duong: nơi tải ảnh, trống thì không có ô ảnh, anh: số ảnh tối đa, them: phần thêm cuối form, luu({ tieu, mo, loai, uu, anh, bo }, form) } */
  App.ycForm = async o_ => {
    await App.viecChung();
    const r = o_.r, co = o_.duong && r?.anh || [], bo = new Set(); let tep;
    return App.modal({ tieuDe: o_.tieuDe, nut: o_.nut, huongDan: 'yeu-cau', keo: true, than: html`<div class="luoi mot ycn-form">
      ${o('Tiêu đề', html`<input name="tieu" maxlength="${o_.tieu || 120}" ${o_.cu ? '' : 'required'} autocomplete="off" placeholder="Ví dụ: Thêm nút lọc theo ngày ở màn Đơn hàng" value="${r?.tieu || ''}">`, { bat: !o_.cu })}
      ${chonMot('Loại yêu cầu', 'loai', Object.entries(o_.ten.loai).map(([k, t]) => [k, t, '', HINH[k]]), r ? r.loai : '', 'ycn-loai', !o_.cu)}
      ${o('Mô tả', html`<textarea name="mo" rows="5" maxlength="${o_.mo || 1800}" placeholder="Ở màn nào, đang ra sao, bạn muốn thế nào">${r ? r.mo : ''}</textarea>`, { goi: `${o_.dan ? o_.dan + ' ' : ''}Đừng ghi mật khẩu, khóa.` })}
      ${chonMot(o_.nhanUu || 'Mức ưu tiên', 'uu', Object.entries(o_.ten.uu).map(([k, t]) => [k, t, MAU[k]]), r ? r.xin || r.uu : 3, 'ycn-uu')}
      ${o_.duong ? html`<div class="o ca"><span>Ảnh màn hình</span>${co.length ? html`<div class="vc-anh ycn-co">${co.map((a, k) => html`<span><img src="${o_.duong}?ma=${a.ma}&nho=1" alt="Ảnh đã gửi ${k + 1}"><button type="button" class="vc-xoa" data-ycn-bo="${a.id}" aria-label="Bỏ ảnh đã gửi ${k + 1}">${icon('dong')}</button></span>`)}</div>` : ''}<div data-ycn-tep></div><small>Chọn, kéo thả hoặc dán ảnh vừa chụp.</small></div>` : ''}${o_.them || ''}</div>`,
      mo: h => {
        if (o_.duong) tep = App.VC.oTep($('[data-ycn-tep]', h), { anh: o_.anh || 5, link: 0, duong: o_.duong });
        on(h, 'click', '[data-ycn-bo]', b => { bo.add(+b.dataset.ycnBo); b.closest('span').remove(); h.dispatchEvent(new CustomEvent('doi-anh')); });
        if (!camUng()) $('[name=tieu]', h).focus();
      },
      luu: async (f, h) => {
        const tieu = (f.tieu || '').trim(); if (!o_.cu && tieu.length < 3) { $('[name=tieu]', h).focus(); throw new Error('Nhập tiêu đề, từ 3 ký tự'); }
        if (!o_.cu && !f.loai) { $('[name=loai]', h).focus(); throw new Error('Chọn loại yêu cầu'); }
        const t = tep ? await tep.lay() : { anh: [] };
        return o_.luu({ tieu, mo: f.mo || '', loai: f.loai || '', uu: +f.uu, anh: t.anh, bo: [...bo] }, f);
      } });
  };
})();
