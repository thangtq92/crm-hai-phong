'use strict';
/* Thu nhỏ dần ảnh cũ quá cỡ (loi/crm/nen_anh.py). Chỉ chạy ở máy tính của người có quyền Sao lưu, dữ liệu, lúc trang đang mở mà không ai bấm gì; mỗi lần một tấm, nghỉ giữa các tấm */
{
  let cuoi = Date.now(), dang = false; const NGHI = 6000, YEN = 30000;
  for (const s of ['pointerdown', 'keydown', 'wheel']) addEventListener(s, () => { cuoi = Date.now(); }, { passive: true, capture: true });
  const cho = ms => new Promise(r => setTimeout(r, ms));
  App.gonAnh = async () => {
    if (dang || navigator.connection?.saveData) return; dang = true;
    try {
      for (let ds = [], tong = 0; tong < 60;) {
        while (document.hidden || Date.now() - cuoi < YEN) await cho(5000);
        if (!App.me) return;
        if (!ds.length) { ds = (await api._goi('/api/anh/nang')).ds; if (!ds.length) return nho.dat('anh-gon', homNay()); }
        const ma = ds.shift(); tong++;
        const r = await fetch(anhUrl(ma, false)); if (!r.ok) continue;
        const goc = await r.blob(), n = await nenAnh(goc).catch(() => null);
        /* Không nén được thì vẫn gửi bản gốc lên để máy chủ biết mà thôi hỏi tấm này; quá nặng thì chỉ gửi phần đầu */
        await api.tep('/api/anh/gon?ma=' + ma, n && n.size < goc.size ? n : goc.slice(0, 1000)); await cho(NGHI);
      }
    } catch { /* mất mạng hay hết phiên: hôm khác làm tiếp */ } finally { dang = false; }
  };
}
