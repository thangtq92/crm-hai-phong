'use strict';
/* Phòng Công nghệ: sáu bước nối nhau, bước nào cũng nằm trên cùng một dãy. Trong một bước có nhiều màn thì hiện thêm hàng thẻ nhỏ. Mỗi thẻ là một màn riêng, đường dẫn cũ vẫn mở đúng. Thẻ nào người xem không được vào thì không hiện */
const PL_BUOC = [
  ['Kế hoạch', 'Làm gì trước', [['dac-ta', '', 'Đặc tả sản phẩm'], ['dac-ta', 'ke-hoach', 'Kế hoạch'], ['dac-ta', 'hoi-dong', 'Hội đồng phản biện'], ['lo-trinh', '', 'Lộ trình'], ['phong-lap-trinh', 'dau-vao', 'Việc chờ làm'], ['so-yeu-cau', 'duyet', 'Duyệt việc'], ['phong-lap-trinh', 'kiem-dem', 'Lỗi soi ban đêm'], ['cau-truc', '', 'Cấu trúc mã']]],
  ['Giao việc', 'Ai làm, thứ tự nào', [['phong-lap-trinh', 'dieu-phoi', 'Điều phối']]],
  ['Thực hiện', 'Đang làm tới đâu', [['phong-lap-trinh', 'doi', 'Đội agent'], ['phong-lap-trinh', 'ban-do', 'Bản đồ 5D'], ['phong-claude', '', 'Phòng Claude']]],
  ['Lên bản', 'Kiểm rồi đưa lên', [['phong-lap-trinh', 'github', 'Luồng GitHub'], ['suc-khoe', 'golive', 'Lịch sử Golive']]],
  ['Báo cáo', 'Kết quả, chỗ vướng', [['phong-lap-trinh', 'bao-cao', 'Từng người làm'], ['phong-lap-trinh', 'doi-bc', 'Đội AI'], ['phong-lap-trinh', 'chi-phi', 'Chi phí'], ['so-yeu-cau', '', 'Sổ yêu cầu']]],
  ['Kinh nghiệm', 'Không lặp lại lỗi', [['phong-lap-trinh', 'kinh-nghiem', 'Bài học']]]];
const plDuong = ([m, t]) => `#${m}${t ? (m === 'so-yeu-cau' ? '?tab=' : '?the=') + t : ''}`;
const plThe = (man, the = '') => {
  const ds = PL_BUOC.map(([ten, mo, con]) => [ten, mo, con.filter(c => App.duocVao(c[0]))]), day = c => c[0] === man && c[1] === the, nay = ds.find(b => b[2].some(day));
  if (ds.flatMap(b => b[2]).length < 2) return '';
  return html`<nav class="pl-sau" aria-label="Sáu bước của Phòng Công nghệ">${ds.map(([ten, mo, con], i) => con.length ? html`<a href="${plDuong(con[0])}" ${ds[i] === nay ? html`aria-current="step"` : ''}><i class="so">${i + 1}</i><span><b>${ten}</b><small>${mo}</small></span></a>` : '')}</nav>${nay && nay[2].length > 1 ? html`<nav class="tab pl-the-day" aria-label="${nay[0]}">${nay[2].map(c => html`<a href="${plDuong(c)}" ${day(c) ? html`aria-current="page"` : ''}>${c[2]}</a>`)}</nav>` : ''}`; };
/* Gương mặt của từng agent: img/dt-<mã agent>.svg, viền theo màu bước. Tên agent đứng ngay cạnh thì để chú trống */
const plMat = (v, ten = '') => html`<img class="pl-mat b${v.buoc?.[0] ?? v.buoc ?? 0}" src="/tt/img/dt-${v.ma}.svg" alt="${ten}" ${ten ? html`title="${ten}"` : ''} width="44" height="44">`;
/* Các tệp vẽ dùng hàm của nhau ngay lúc nạp nên phải chạy đúng thứ tự. Báo trước để trình duyệt tải cùng lúc, rồi cho chạy lần lượt */
const plTaiTheo = ds => { const u = ds.map(t => `/tt/js/${t}.js`); document.head.append(...u.map(href => Object.assign(document.createElement('link'), { rel: 'preload', as: 'script', href }))); return u.reduce((p, x) => p.then(() => taiJs(x)), Promise.resolve()); };
