'use strict';
/* Nhớ bối cảnh 3D, dùng chung cho Văn phòng (vp-boi-canh.js) và Bản đồ bộ não (bo-nao-canh.js).
   Mở màn thì theo thứ tự: cảnh vừa chọn trong lượt mở này, cảnh mặc định của người dùng (lưu ở máy chủ, máy nào cũng có), cảnh máy này nhớ từ trước, cảnh gốc.
   Chưa đặt mặc định thì chọn cảnh nào máy nhớ cảnh đó như cũ. */
window.CanhNho ||= (noi, khoa, ds, goc) => {
  _i.ghim ??= 'M9 4h6l-1 6 3 3H7l3-3zM12 13v7'; let luot = null; const co = m => ds().some(c => c.ma === m), ai = () => App.me?.id;
  const may = (v, k = khoa()) => { try { if (v != null) localStorage.setItem(k, v); return localStorage.getItem(k); } catch { return null; } };
  const macDinh = () => { const m = App.me?.canh?.[noi]; return co(m) ? m : ''; };
  const nho = {
    macDinh, nay: () => [luot?.ai === ai() && luot.ma, macDinh() !== may(null, khoa() + '-hong') && macDinh(), may()].find(co) || goc,
    chon(ma) { luot = { ai: ai(), ma }; if (!macDinh()) may(ma); if (may(null, khoa() + '-hong') === ma) may('', khoa() + '-hong'); },
    /* Máy này không vẽ nổi cảnh ma: về cảnh gốc, lần sau khỏi thử lại. Mặc định của người dùng vẫn giữ cho máy khác; tự tay chọn lại cảnh đó thì thử lại */
    hong(ma) { may(ma, khoa() + '-hong'); luot = { ai: ai(), ma: goc }; if (!macDinh()) may(goc); },
    async dat(ma) { const r = await api.post('/tt/api/toi/boi-canh', { noi, ma }); App.me.canh = r.canh; },
    /* Nút trên từng cảnh trong bảng chọn */
    nut: c => { const m = c.ma === macDinh(), t = m ? 'Đang là mặc định' : 'Đặt làm mặc định'; return html`<button type="button" class="canh-md" data-md="${c.ma}" aria-pressed="${String(m)}" aria-label="${t}: ${c.ten}" data-ten="${t}">${icon('ghim')}<span>${m ? 'Mặc định' : 'Đặt mặc định'}</span></button>`; },
    /* Bấm nút đó: lưu, rồi mở luôn cảnh ấy bằng doi(mã) */
    async bam(b, doi) {
      const ma = b.dataset.md, ten = ds().find(c => c.ma === ma).ten, nay = nho.nay(); if (ma === macDinh()) return; b.disabled = true;
      try { await nho.dat(ma); } catch (e) { b.disabled = false; App.toast(e.message, 'loi'); return; }
      App.toast(`Từ nay mở lên là ${ten}, ở mọi máy của bạn`); if (ma !== nay) await doi(ma);
    },
  };
  return nho;
};
