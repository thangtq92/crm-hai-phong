'use strict';
/* Dãy thẻ của Phòng Lập Trình: phòng 3D và mọi thứ làm đầu vào cho đội. Mỗi thẻ là một màn riêng, đường dẫn cũ vẫn mở đúng. Thẻ nào người xem không được vào thì không hiện */
const PL_THE = [['phong-lap-trinh', '', 'Phòng 5D'], ['phong-lap-trinh', 'dieu-phoi', 'Điều phối'], ['phong-lap-trinh', 'dau-vao', 'Đầu vào'], ['phong-lap-trinh', 'github', 'Luồng GitHub'], ['so-yeu-cau', '', 'Sổ yêu cầu'], ['lo-trinh', '', 'Lộ trình'], ['cau-truc', '', 'Cấu trúc mã']];
const plThe = (man, the = '') => { const ds = PL_THE.filter(([m]) => App.duocVao(m)); return ds.length < 2 ? '' : html`<nav class="tab pl-the-day" aria-label="Phòng Lập Trình">${ds.map(([m, t, ten]) => html`<a href="#${m}${t ? '?the=' + t : ''}" ${m === man && t === the ? html`aria-current="page"` : ''}>${ten}</a>`)}</nav>`; };
/* Gương mặt của từng agent: img/dt-<mã agent>.svg, viền theo màu bước. Tên agent đứng ngay cạnh thì để chú trống */
const plMat = (v, ten = '') => html`<img class="pl-mat b${v.buoc?.[0] ?? v.buoc ?? 0}" src="/tt/img/dt-${v.ma}.svg" alt="${ten}" ${ten ? html`title="${ten}"` : ''} width="44" height="44">`;
