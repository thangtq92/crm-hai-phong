'use strict';
/* Máy chủ đang lên bản mới hoặc đứt nối vài giây: hiện một dải nhỏ, cả trang chung một vòng hỏi thăm, sống lại thì các lệnh ĐỌC đang chờ tự gọi lại.
   Lệnh GHI không bao giờ tự gửi lại: nơi gọi báo lỗi như thường, chữ đang nhập còn nguyên, người dùng xem lại rồi tự bấm.
   Phải nằm ở gói đầu của cả dự án lẫn Trung tâm: lúc cần tới thì máy chủ không tải gì về được nữa. */
const NoiLai = (() => {
  const LUU = 'chưa chắc đã lưu. Xem đã có chưa rồi hãy bấm lại'; /* sổ chống ghi trùng (mot_lan.py) nằm trong bộ nhớ máy chủ, mở lại là quên, nên không được hứa là bấm lại không bị trùng */
  let luc = 0, mang, ghi, dai; const cho = new Set(), noi = new Set(), nghi = ms => new Promise(x => setTimeout(x, ms));
  const tham = u => u.startsWith('/tt/') || document.documentElement.dataset.ma === 'tt' ? '/tt/api/nhip' : GOC + '/api/nhip';
  /* 502, 503, 504 không kèm lời của phần mềm là cổng vào không gọi được máy chủ. Kèm lời thì chỉ tính hai câu lúc dự án mở lại (dang_tat ở trung_tam/may_chu.py);
     dự án bị tắt hẳn, POS hay Facebook bận cũng trả 50x nhưng không phải chuyện này */
  const ngat = (ma, chu) => { if (ma < 502 || ma > 504) return false; try { chu = JSON.parse(chu).loi; } catch { chu = ''; } return !chu || /^Dự án (đang mở lại|vừa ngắt)/.test(chu); };
  const song = async u => { try { const r = await fetch(u, { cache: 'no-store', signal: AbortSignal.timeout(6000) }); return !ngat(r.status, r.ok || await r.text()); } catch { return false; } };
  const veDai = () => {
    if (!dai) { dai = document.createElement('div'); dai.className = 'noi-lai'; dai.setAttribute('role', 'status'); dai.popover = 'manual'; document.body.append(dai); }
    const chu = navigator.onLine === false ? 'Máy đang mất mạng, có mạng là tự nối lại' : Date.now() - luc > 60000 ? 'CRM chưa trở lại, vẫn đang tự nối. Quá 5 phút thì báo quản trị' : (mang ? 'Chưa nối được với CRM' : 'CRM đang lên bản mới') + ', tự nối lại sau vài giây';
    if (dai.textContent !== chu) dai.textContent = chu;
    const h = $$('dialog[open]').length; if (dai.h !== h) { dai.h = h; dai.togglePopover?.(false); dai.togglePopover?.(true); } /* luôn nổi trên hộp đang mở */
  };
  /* Lần hỏi đầu sau 0,7 giây, nối lại được ngay thì không hiện dải cho đỡ nháy */
  const vong = async () => {
    for (let c = 700; ; c = Math.min(8000, c * 1.3 + 500)) { await nghi(c); if ((await Promise.all([...noi].map(song))).every(Boolean)) break; veDai(); }
    if (dai && ghi) App.toast('Đã nối lại. Thao tác vừa rồi ' + LUU, 'ok', { lau: 9000 });
    const ds = [...cho]; cho.clear(); noi.clear(); luc = 0; ghi = false; dai?.remove(); dai = null;
    await nghi(Math.random() * 1200); /* cả công ty cùng chờ: gọi lại lệch nhau cho máy chủ vừa mở đỡ dồn */
    for (const f of ds) f(true);
    dispatchEvent(new Event('noi-lai')); if (!$('dialog[open]') && $('#trang [data-thu-lai]')) App.lamMoi();
  };
  /* Vừa gặp máy chủ ngắt ở đường u. m: đứt nối chứ không phải 50x; g: đó là lệnh ghi */
  const bao = (u, m = false, g = false) => { noi.add(tham(u)); mang = m && (mang || !luc); ghi ||= g; if (!luc) { luc = Date.now(); vong(); } };
  /* true: đã sống lại. Quá 90 giây thì false để nơi gọi báo lỗi, dải vẫn ở đó và vẫn hỏi tiếp */
  const doi = (u, m) => new Promise(x => { cho.add(x); bao(u, m); setTimeout(() => cho.delete(x) && x(false), 90000); });
  /* Thay cho fetch. tuy() trả tùy chọn mới mỗi lần gọi, vì giờ chờ phải tính lại. Có method là lệnh ghi: gọi đúng một lần */
  const tai = async (u, tuy) => {
    for (let lan = 3; ; lan--) {
      const o = tuy(); let r, l;
      try { r = await fetch(u, o); if (r.ok || !ngat(r.status, await r.clone().text())) return r; } catch (e) { l = e; if (navigator.onLine === false || /Timeout|Abort/.test(e.name)) throw e; }
      if (o.method) bao(u, !!l, true); else if (lan && await doi(u, !!l)) continue;
      if (l) throw l; return r;
    }
  };
  const con = () => song(tham(GOC));
  /* Mở lại trang lúc máy chủ đang ngắt thì chỉ thấy trang trắng của trình duyệt và mất chữ đang nhập: chờ sống lại đã */
  const taiTrang = async () => { while (!await con()) await doi(GOC); location.reload(); };
  return { tai, bao, doi, ngat, con, taiTrang, CAU: g => 'CRM đang lên bản mới, ' + (g ? LUU : 'chưa tải được. Bấm Thử lại sau ít giây') };
})();
