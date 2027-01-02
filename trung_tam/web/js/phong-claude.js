'use strict';
/* Màn Phòng Claude: mở ra là thấy Claude đang làm gì, việc nào tới bước nào, cái gì chờ mình, bản nào sắp lên. Số lấy từ /tt/api/phong-claude (phong_claude.py).
   Cảnh ở phong-claude-canh.js, hộp sự vụ của từng biển ở phong-claude-hop.js, bảng luồng ở phong-claude-bang.js. Hỏi lại 15 giây một lần, thẻ trình duyệt bị ẩn thì nghỉ. */
const PC = '/tt/api/phong-claude', PC_NHIP = 15000;
const PC_KHOA = { D: PC + '/khoa', ten: 'Khóa báo tiến độ', mo: 'Để Claude báo việc đang làm về màn này', tao: 'Claude dùng khóa này để báo tiến độ về đây. Khóa chỉ ghi được tiến độ, không đọc và không sửa được gì khác.', bo: 'Claude không báo tiến độ về đây được nữa.', dong: 'X-Nhip-Key' };
let _pcTai = null;
/* Bộ vẽ phòng máy chỉ tải khi mở màn. Hỏng thì bảng luồng vẫn dùng được */
const pcTai = () => _pcTai ||= Promise.all([$('link[href^="/tt/css/sa-ban.css"]') || new Promise((ok, hong) => { const e = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: '/tt/css/sa-ban.css', onload: ok, onerror: () => { e.remove(); hong(new Error(loiMang())); } }); document.head.append(e); }),
  ...['sa-ban-ve', 'sa-ban-so', innerWidth < 700 ? 'pm-doc' : 'pm-ngang'].map(t => taiJs(`/tt/js/${t}.js`)), taiJs('/tt/js/canh-nho.js').then(() => taiJs('/tt/js/sa-ban-canh.js'))]).then(() => true, () => { _pcTai = null; return false; });

App.page('phong-claude', {
  ten: 'Phòng Claude', icon: 'may',
  async render(el, q) {
    let [d, co] = await Promise.all([api._goi(PC), pcTai()]), hen = 0, dangHoi = false, mat = false, luc = Date.now(), daHien = false, coKhoa = null;
    ve(el, html`${plThe('phong-claude')}<div class="dau"><div><h1>Phòng Claude</h1><p data-luc></p></div><button type="button" class="nut-icon" data-lai aria-label="Lấy số mới" title="Lấy số mới">${icon('lap')}</button></div>
      <div data-im></div><div data-canh>${co ? '' : html`<p class="mo">Chưa tải được hình phòng máy. Bảng bên dưới vẫn đủ số.</p>`}</div><section class="pc-o-bang" data-bang-luong></section><div data-o-khoa></div>`);
    const bang = pcBang($('[data-bang-luong]', el)), bam = (v, x) => ({
      phien: () => bang.loc({ phien: x }), buoc: () => bang.loc({ buoc: x }), tat_ca: () => bang.loc({ buoc: 'chay' }), yeu_cau: () => App.diToi('so-yeu-cau', { tab: 'duyet' }), golive: () => App.diToi('suc-khoe', { the: 'golive' }), may_chu: () => App.diToi('suc-khoe'),
      cho: () => d.chang.golive.cho ? bam('golive') : d.chang.yeu_cau.moi || !d.tom.cho_ban ? bam('yeu_cau') : App.diToi('so-yeu-cau', { tt: 'cho_ban' }) })[v]();
    const canh = co && pcCanh($('[data-canh]', el), bam);
    const veLuc = () => { const s = Math.round((Date.now() - luc) / 1000); $('[data-luc]', el).textContent = mat ? 'Mất kết nối, đang thử lại' : s < 10 ? 'Vừa cập nhật' : `Cập nhật ${s < 60 ? `${s} giây` : `${Math.floor(s / 60)} phút`} trước`; };
    const ve_ = () => {
      const im = pcIm(d), o_ = $('[data-im]', el); canh?.dat(d, mat); bang.dat(d); veLuc();
      const chu = !im || mat ? '' : !d.khoa.co ? 'tao' : im; if (o_.dataset.k !== chu) { o_.dataset.k = chu; ve(o_, !chu ? '' : chu === 'tao' ? huongDan() : html`<p class="nhac vang">${icon('dong_ho')}<span><b>${im}.</b> Phần yêu cầu và bản đang chạy vẫn là số thật lúc này, phần việc của Claude là số cũ.</span></p>`); }
      if (coKhoa !== d.khoa.co) { coKhoa = d.khoa.co; veKhoaXem($('[data-o-khoa]', el), PC_KHOA); }
    };
    const huongDan = () => html`<section class="khoi pc-hd"><h2>${d.bao_luc ? pcIm(d) : 'Nối Claude vào phòng này'}</h2><ol><li>Bấm Tạo khóa, nhập mật khẩu của bạn.</li><li>Chép khóa, gắn vào môi trường Claude theo các bước hiện trong hộp. Đừng dán vào chat.</li><li>Claude tự báo về, hình sáng lên sau vài phút.</li></ol><button type="button" class="nut chinh" data-tao-khoa>${icon('khoa')}<span>Tạo khóa</span></button></section>`;
    const hoi = async () => {
      clearTimeout(hen); if (daHien && !el.isConnected) return don(); if (document.hidden || dangHoi) return; dangHoi = true;
      try { d = await api._goi(PC); mat = false; luc = Date.now(); ve_(); } catch (e) { if (e.ma === 401 || e.ma === 403) return don(); if (!mat) { mat = true; canh?.dat(d, true); } veLuc(); } finally { dangHoi = false; }
      clearTimeout(hen); hen = setTimeout(hoi, PC_NHIP);
    };
    const thay = () => { if (daHien && !el.isConnected) return don(); if (document.hidden) return clearTimeout(hen); canh?.chay(); hoi(); }, dem = setInterval(() => { if (daHien && !el.isConnected) return don(); if (!document.hidden) veLuc(); }, 5000);
    const don = () => { clearTimeout(hen); clearInterval(dem); document.removeEventListener('visibilitychange', thay); };
    document.addEventListener('visibilitychange', thay); hen = setTimeout(hoi, PC_NHIP); setTimeout(() => { daHien = true; }, 3000);
    on(el, 'click', '[data-lai]', b => App.lam(b, hoi)); on(el, 'click', '[data-tao-khoa]', () => { const n = $('[data-o-khoa] [data-tao]', el); n ? n.click() : App.toast('Chưa lấy được phần khóa, tải lại trang rồi thử lại', 'loi'); });
    ve_(); if (q.phien && d.phien.some(p => p.ma === q.phien)) moNgay(el, () => bang.loc({ phien: q.phien }));
  },
});
