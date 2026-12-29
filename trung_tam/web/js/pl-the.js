'use strict';
/* Dãy thẻ của Phòng Lập Trình: phòng 3D và mọi thứ làm đầu vào cho đội. Mỗi thẻ là một màn riêng, đường dẫn cũ vẫn mở đúng. Thẻ nào người xem không được vào thì không hiện */
const PL_THE = [['phong-lap-trinh', '', 'Phòng 5D'], ['phong-lap-trinh', 'dau-vao', 'Đầu vào'], ['so-yeu-cau', '', 'Sổ yêu cầu'], ['lo-trinh', '', 'Lộ trình'], ['cau-truc', '', 'Cấu trúc mã']];
const plThe = (man, the = '') => { const ds = PL_THE.filter(([m]) => App.duocVao(m)); return ds.length < 2 ? '' : html`<nav class="tab pl-the-day" aria-label="Phòng Lập Trình">${ds.map(([m, t, ten]) => html`<a href="#${m}${t ? '?the=' + t : ''}" ${m === man && t === the ? html`aria-current="page"` : ''}>${ten}</a>`)}</nav>`; };
