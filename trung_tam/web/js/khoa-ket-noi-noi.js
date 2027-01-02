'use strict';
/* Khóa CRM cấp đang nằm ở đâu, máy nào vừa gọi, bị từ chối thì sửa thế nào (khoa_noi_dung.py). Dùng ở Kết nối và khóa và hộp Giao cho đội */
const KKN_TK = { qt: 'Tài khoản chính (qt)', lc: 'Tài khoản thứ hai (lc)', th: 'Tài khoản thứ ba (th)' };
/* khóa đi ở dòng tiêu đề riêng, vì mỗi địa chỉ chỉ gắn được một Authorization */
const KKN_DONG = { phong_claude: 'X-Nhip-Key', xem_tu_xa: 'X-Xem-Key' };
/* lý do máy chủ ghi: [tên ngắn, vì sao, cách sửa] */
const KKN_LD = {
  tot: ['Dùng được'], giu_cho: ['Chưa gắn khóa', 'Môi trường cloud này chưa gắn khóa cho địa chỉ CRM.', 'gan'], khong: ['Không gửi khóa', 'Máy gọi vào mà không kèm khóa nào.', 'gan'],
  cu: ['Còn cầm khóa cũ', 'Khóa đã đổi trong CRM nhưng nơi này chưa thay.', 'gan'], het: ['Khóa hết hạn', 'Khóa đã quá 90 ngày.', 'gan'], nham: ['Dán nhầm khóa', 'Nơi này đang gắn một khóa khác của CRM.', 'gan'],
  dang: ['Khóa sai dạng', 'Khóa bị thiếu chữ hoặc thừa dấu cách lúc dán.', 'gan'], la: ['Khóa lạ', 'Khóa này không phải do CRM đang dùng tạo ra.', 'gan'], chua: ['CRM chưa có khóa', 'Khóa đã bị bỏ trong CRM.', 'gan'], lap: ['Gửi hai khóa', 'Khóa được gắn hai lần. Vào Network secrets, bấm bút chì ở dòng CRM, bỏ bớt tiêu đề bị lặp rồi dán lại các khóa còn lại.', ''],
  cam: ['Địa chỉ bị chặn', 'Khóa đúng nhưng địa chỉ máy nằm trong danh sách chặn tay.', 'cua'], don: ['Gọi dồn dập', 'Khóa đúng nhưng gọi quá nhanh. Chờ một phút là dùng lại được.', ''] };
const kknHinh = d => new An(`<svg class="icon" viewBox="0 0 24 24"><path d="${d}"/></svg>`), KKN_HINH = { cloud: kknHinh('M7 18a4 4 0 01-.6-7.950 5.500 5.500 0 0110.700-1A4.500 4.500 0 0117 18z'), may: kknHinh('M4 5h16v11H4zM9 20h6M12 16v4') };
const kknAi = r => r.may ? [r.ten || (r.may === 'cloud' ? 'Môi trường cloud chưa đặt tên' : 'Máy tính'), KKN_TK[r.tk] || 'chưa khai tài khoản'] : ['Máy không khai tên', r.ip];
const kknLau = (luc, nay) => { const g = (new Date(nay) - new Date(luc)) / 1000; return g < 60 ? 'vừa xong' : g < 3600 ? `${Math.floor(g / 60)} phút trước` : g < 86400 ? `${Math.floor(g / 3600)} giờ trước` : fmt.gio(luc); };
/* Một dòng để chép: nhãn, giá trị, nút. Trang của Claude mở ở thẻ khác nên phải chép từng ô */
const kknChep = (ten, gt) => html`<li><small>${ten}</small><code>${gt}</code><button type="button" class="nut be" data-kkn-chep="${gt}" aria-label="Chép ${ten}">${icon('chep')}</button></li>`;
/* Claude chỉ cho một bí mật mỗi địa chỉ: có sẵn dòng CRM thì thêm tiêu đề vào dòng đó, thêm bí mật mới sẽ bị báo trùng. Chỉ dẫn này dùng ở mọi chỗ gắn khóa */
const KKN_MO = 'Mở một phiên đang chạy ở môi trường đó, bấm hình đám mây trên thanh tiêu đề, bấm Edit (Chỉnh sửa).';
const kknGan = () => html`<p>Vào Network secrets (Thông tin bí mật mạng), xem đã có dòng <b>${location.hostname}</b> chưa.</p><p><b>Chưa có:</b> bấm Add secret (Thêm bí mật), dán từng ô.</p><p><b>Có rồi:</b> bấm bút chì, giữ các tiêu đề đang có, thêm tiêu đề dưới đây. Claude xóa trống giá trị cũ nên phải dán lại đủ mọi khóa.</p>`;
const kknNgoai = (d, chu) => html`<a class="nut be" href="${d}" target="_blank" rel="noopener noreferrer">${chu}</a>`;
const kknSua = (r, k) => {
  const cach = KKN_LD[r.kq]?.[2];
  if (cach === 'cua') return html`<p class="kkn-sua-gon"><a class="nut" href="#cai-dat-ht">Mở danh sách chặn</a></p>`;
  if (cach !== 'gan') return '';
  const [dong, dau] = KKN_DONG[k.ma] ? [KKN_DONG[k.ma], ''] : ['Authorization', 'Bearer'];
  const sua = html`<ol class="kkn-sua">
    <li><b>Lấy khóa</b><p>${k.co ? 'Còn giữ khóa thì dùng lại. Mất rồi thì đổi khóa mới, mọi nơi đang dùng phải thay theo.' : 'Tạo khóa rồi chép. Khóa chỉ hiện một lần.'}${r.la ? ' Việc này nằm ở nút ba chấm của dòng khóa.' : ''}</p>${r.la ? '' : html`<button type="button" class="nut be" data-kkn-tao="${k.ma}">${k.co ? 'Đổi khóa' : 'Tạo khóa'}</button>`}</li>
    <li><b>Mở đúng môi trường</b><p>Đăng nhập Claude bằng ${KKN_TK[r.tk] || 'tài khoản chạy lịch'}. Xem lịch dùng môi trường nào, rồi mở cài đặt. ${KKN_MO}</p><span>${kknNgoai('https://claude.ai/code/routines', 'Xem lịch')} ${kknNgoai('https://claude.ai/code', 'Mở môi trường')}</span></li>
    <li><b>Gắn khóa</b>${kknGan()}<p>Ô Value (Giá trị) là khóa ở bước 1.</p><ul>${kknChep('Website', location.hostname)}${kknChep('Header', dong)}${dau ? kknChep('Prefix', dau) : html`<li><small>Prefix</small><span>để trống</span></li>`}${r.ten && r.tk ? '' : kknChep('Biến tên', 'CRM_NOI=Đội làm việc')}</ul></li>
    <li><b>Thử lại</b><p>Mở phiên mới ở môi trường đó, dán câu thử. Được thì màn này tự chuyển xanh.</p><button type="button" class="nut be" data-kkn-thu="${k.ma}">${icon('chep')}<span>Chép câu thử</span></button></li></ol>`;
  return r.la ? html`<details><summary>Đúng là máy của tôi, xem cách gắn khóa</summary>${sua}</details>` : sua; /* máy chưa xác minh: không mời tạo khóa */
};
const kknNoi = (k, nay) => {
  const v = k.vuong, la = r => v && r.kq === v.kq && r.luc === v.luc;
  if (!k.noi.length) return k.co ? html`<p class="mo kkn-trong">Chưa thấy máy nào dùng khóa này.</p>` : '';
  /* chỗ hỏng lên đầu; mỗi dòng là một đường nối: khóa, dây xanh liền hay đỏ đứt, máy */
  return html`<ul class="kkn-noi">${[...k.noi].sort((a, b) => la(b) - la(a)).map(r => { const [a, b] = kknAi(r), tot = r.kq === 'tot', gan = kknLau(r.luc, nay); return html`<li class="${tot ? 'tot' : la(r) ? r.la ? '' : 'xau' : 'cu'}">
    <div class="kkn-day" aria-hidden="true"><i>${icon('khoa')}</i><s></s><i>${KKN_HINH[r.may === 'cloud' ? 'cloud' : 'may']}</i></div>
    <div class="kkn-ten"><b>${a}</b><small>${b}${r.nuoc ? `, ${r.nuoc}` : ''}${r.la ? ', chưa xác minh' : ''}</small></div>
    <div class="kkn-luc"><span class="tt ${tot ? 'tot' : la(r) && !r.la ? 'xau' : ''}">${KKN_LD[r.kq]?.[0] || 'Bị từ chối'}</span><small title="${fmt.gio(r.luc)}"><span data-kkn-luc="${r.luc}">${gan}</span>${r.phien ? html` · <a href="https://claude.ai/code/${r.phien}" target="_blank" rel="noopener noreferrer">mở phiên</a>` : ''}</small></div>
    ${la(r) ? html`<div class="kkn-vi${r.la ? ' kkn-la' : ''}"><p>${KKN_LD[r.kq]?.[1] || ''}${r.tot_luc ? ` Dùng được gần nhất ${kknLau(r.tot_luc, nay)}.` : ''}${r.la ? ' CRM chưa xác minh được máy này. Không phải máy của bạn thì bỏ qua, đừng đổi khóa.' : ''}</p>${kknSua(r, k)}</div>` : ''}</li>`; })}</ul>`;
};
/* Dải đầu màn: khóa nào đang có máy bị từ chối, bấm là tới chỗ sửa */
const kknDau = cap => cap.filter(k => k.vuong && !k.vuong.la).map(k => html`<div class="nhac do kkn-dau" role="status">${icon('canh')}<div><b>${kknAi(k.vuong)[0]} chưa dùng được ${k.ten.toLowerCase()}</b><p>${KKN_LD[k.vuong.kq]?.[1] || 'CRM đã từ chối lượt gọi.'}</p></div><button type="button" class="nut" data-kkn-toi="${k.ma}">Sửa ngay</button></div>`);
/* Cuộn tới một chỗ trên màn, máy đặt giảm chuyển động thì nhảy thẳng */
const kknToi = n => n.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
const kknThu = el => {
  on(el, 'click', '[data-kkn-thu]', b => App.chep(`Chạy lệnh python3 -X utf8 -B ban-cat/${b.dataset.kknThu === 'xem_tu_xa' ? 'doc_so_loi' : 'doc_yeu_cau'}.py --thu rồi báo tôi kết quả. Không sửa gì.`, 'Đã chép câu thử, dán vào phiên mới'));
  on(el, 'click', '[data-kkn-chep]', b => App.chep(b.dataset.kknChep, 'Đã chép'));
  on(el, 'click', '[data-kkn-tao]', b => $(`[data-cap="${b.dataset.kknTao}"] [data-tao]`, el)?.click());
  on(el, 'click', '[data-kkn-toi]', b => { const k = $(`[data-khoa="${b.dataset.kknToi}"]`, el), n = $('.kkn-o-dau', k); k.closest('details').open = true; if (n) n.open = true; kknToi(k); });
};
