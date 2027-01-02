'use strict';
/* Phòng Công nghệ, mở ra là bước Giao việc (Điều phối). Thẻ Đội agent 5D: đội 14 agent và Leader dự án làm việc theo năm bước, hai cổng duyệt. Số từ GET /tt/api/phong-lap-trinh (phong_lap_trinh.py).
   Tệp nhỏ này nằm trong trang; phần 3D (vp-*.js của Văn phòng và pl-*.js) chỉ tải khi mở màn. Máy không vẽ được 3D thì bảng việc bên dưới vẫn đủ. */
(() => {
  const URL_ = '/tt/api/phong-lap-trinh', NHIP = 20000, HONG = 'Chưa tải được phòng 3D. Kiểm tra mạng rồi thử lại', DA = window._vpTep ||= {};
  const the = (t, them) => new Promise((ok, hong) => { const e = Object.assign(document.createElement(t), them); e.onload = ok; e.onerror = () => { e.remove(); hong(new Error(HONG)); }; document.head.append(e); });
  const js = t => DA[t] ||= the('script', { src: `/tt/js/${t}.js`, async: false }).catch(e => { delete DA[t]; throw e; }), css = t => $(`link[href^="/tt/css/${t}.css"]`) ? Promise.resolve() : the('link', { rel: 'stylesheet', href: `/tt/css/${t}.css` });
  const anh = u => new Promise((ok, hong) => { const e = new Image(); e.onload = () => ok(e); e.onerror = () => hong(new Error(HONG)); e.src = '/tt/img/' + u; });
  window.PLT = { js, css, anh }; // Văn phòng Agent (van-phong-ai.js) tải phần 3D bằng cùng cách
  const TEP = ['ten-nhanh', 'canh-nho', 'vp-hinh', 'vp-do', 'vp-thiet-bi', 'vp-mat-bang', 'vp-to', 'vp-canh', 'vp-nguoi', 'vp-dang', 'vp-nhan-dien', 'vp-anh', 'vp-luat', 'vp-boi-canh', 'vp-san', 'pl-mat-bang', 'pl-kich-ban', 'pl-anh', 'pl-san'];
  let tai = null;
  const taiHet = () => tai ||= Promise.all([Promise.all(['pl-san.jpg', 'pl-dinh.png', 'logo-trang.png', 'vp-logo.png'].map(anh)), css('ban-do').then(() => css('van-phong')).then(() => css('phong-lap-trinh')), ...TEP.map(js)]).then(([[san, dinh, logo, nd]]) => { window.PL.ANH = window.VP.logoRieng({ san, dinh, logo, nd }); }).catch(e => { tai = null; throw e; });
  const BUOC_CHU = { doc: 'Đang đọc', viet: 'Đang viết', kiem: 'Đang kiểm', day: 'Đang gửi lên', soat: 'Đang soát', loi: 'Đang hỏng', cho: 'Đang chờ' };
  const MUC = { do: 'do', vang: 'vang', '': '' };

  /* Quân số máy tính theo khối lượng (pl_dinh_bien.py): thêm người khi dồn việc, không có việc thì không gọi */
  const chiaViec = d => { const can = d.vai.filter(v => v.quan.nguoi && v.ma !== 'truong').sort((a, b) => b.quan.viec - a.quan.viec), nghi = d.vai.filter(v => !v.quan.nguoi), max = Math.max(1, ...can.map(v => v.quan.viec));
    return html`${can.length ? html`<ul class="pl-quan">${can.map(v => html`<li><button type="button" class="pl-ten" data-vai="${v.ma}">${plMat(v)}<b>${v.nguoi}, ${v.ten}</b></button><span class="pl-qv"><i style="transform:scaleX(${(v.quan.viec / max).toFixed(3)})"></i></span><span class="pl-qn"><b>${fmt.so(v.quan.nguoi)} người</b>${v.quan.nguoi > 1 ? html`<span class="tt chu-y">Thêm ${v.quan.nguoi - 1}</span>` : ''}</span><small class="mo">${v.quan.vi}${v.quan.phut == null ? '' : `. Mỗi việc khoảng ${fmt.so(v.quan.phut)} phút`}</small></li>`)}</ul>` : html`<p class="mo">Chưa có việc nào sẵn sàng giao. Duyệt việc xong thì máy tính ngay cần mấy người.</p>`}
      ${can.length && nghi.length ? html`<p class="mo pl-nghi">Chưa cần gọi, để đỡ tốn: ${nghi.map(v => `${v.goi} (${v.ngan})`).join(', ')}.</p>` : ''}`; };

  const nghen = d => d.nghen.length ? html`<ul class="pl-nghen">${d.nghen.map(n => html`<li><a href="${n.dich}" class="${MUC[n.muc]}"><b>${n.chu}</b><span>${n.cach}</span></a></li>`)}</ul>` : html`<p class="mo">Không có chỗ nào đang kẹt.</p>`;
  const o7 = (ten, v) => html`<div><dt>${ten}</dt><dd class="so">${v == null ? 'Chưa có' : fmt.so(v)}</dd></div>`;

  App.page('phong-lap-trinh', {
    ten: 'Phòng Công nghệ', icon: 'may',
    async render(el, q) {
      if (q.the === 'dau-vao') return css('phong-lap-trinh').then(() => veDauVao(el, q));
      if (q.the === 'bao-cao' || q.the === 'kinh-nghiem') return Promise.all([css('phong-lap-trinh').then(() => css('pl-bao-cao')), taiJs('/tt/js/pl-bao-cao.js')]).then(() => (q.the === 'bao-cao' ? veBaoCao : veKinhNghiem)(el, q));
      if (q.the === 'dieu-phoi' || !q.the && !q.xem) return Promise.all([css('phong-lap-trinh').then(() => css('pl-dieu-phoi')), taiJs('/tt/js/pl-dieu-phoi.js')]).then(() => veDieuPhoi(el));
      if (q.the === 'kiem-dem') return Promise.all([css('phong-lap-trinh').then(() => css('pl-kiem-dem')), taiJs('/tt/js/pl-kiem-dem.js')]).then(() => veKiemDem(el, q));
      if (q.the === 'doi-bc') return Promise.all([css('phong-lap-trinh').then(() => css('pl-doi-bc')), taiJs('/tt/js/pl-doi-bc.js'), taiJs('/tt/js/pl-ai-noi.js'), taiJs('/tt/js/pl-phu-trach.js')]).then(() => veDoiBC(el, q));
      if (q.the === 'chi-phi') return Promise.all([css('phong-lap-trinh').then(() => css('pl-chi-phi')), taiJs('/tt/js/pl-chi-phi.js')]).then(() => veChiPhi(el, q));
      if (q.the === 'github') return Promise.all([css('phong-lap-trinh'), css('cau-truc'), plTaiTheo(['cau-truc-5d-ve', 'cau-truc-5d-canh', 'cau-truc-5d-san', 'luong-canh', 'pl-github-canh', 'pl-github'])]).then(() => veGitHub(el, q));
      if (q.the === 'ban-do') return Promise.all([css('phong-lap-trinh').then(() => css('cau-truc')).then(() => css('pl-ban-do')), plTaiTheo(['cau-truc-5d-ve', 'cau-truc-5d-canh', 'luong-canh', 'pl-ban-do-canh', 'pl-ban-do'])]).then(() => veBanDo(el, q));
      const nap = Promise.all([css('phong-lap-trinh').then(() => css('pl-doi')), taiJs('/tt/js/pl-doi.js')]);
      let [d] = await Promise.all([api._goi(URL_), nap]), hen = 0, S = null, song = false, cu = '';
      ve(el, html`${plThe('phong-lap-trinh', 'doi')}<div class="dau"><div><h1>Đội agent</h1><p data-luc></p></div><a class="nut chinh" href="#phong-lap-trinh?the=dau-vao">${icon('chep')}<span>Giao việc cho đội</span></a></div>
        <div data-san><div class="khung-cho" style="height:min(70vh,620px)"></div></div>
        <section class="khoi pl-gap"><div class="khoi-dau"><h2>Gặp cả đội</h2><small class="mo">Bấm một agent để đọc báo cáo và giao việc</small></div><ul class="plh-doi" data-doi></ul><div data-luat></div></section>
        <div class="pl-hai"><section class="khoi"><div class="khoi-dau"><h2>Đang kẹt ở đâu, gỡ thế nào</h2></div><div data-nghen></div></section>
        <section class="khoi"><div class="khoi-dau"><h2>7 ngày qua</h2></div><dl class="pl-7" data-bay></dl></section></div>
        <section class="khoi"><div class="khoi-dau"><h2>Chia việc theo khối lượng</h2><small class="mo" data-quan-tom></small></div><div data-quan></div></section>
        <section class="khoi" data-vao hidden></section>
        <section class="khoi"><div class="khoi-dau"><h2>Việc của từng agent</h2></div><div data-chua></div><div data-bang></div></section>`);
      const ve_ = () => { $('[data-luc]', el).textContent = d.bao_luc ? d.cu ? `Đội báo việc lần cuối ${fmt.gio(d.bao_luc)}` : 'Đội đang báo việc về' : 'Đội chưa báo việc về đây'; ve($('[data-nghen]', el), nghen(d)); ve($('[data-bay]', el), html`${o7('Lượt kiểm đạt', d.bay_ngay.dat)}${o7('Lượt kiểm hỏng', d.bay_ngay.hong)}${o7('Phần đã ghép', d.bay_ngay.ghep)}${o7('Bản đã lên', d.bay_ngay.ban)}`); const moi = JSON.stringify([d.vai, d.chua_giao, d.bang_chung]); if (moi !== cu) { cu = moi; ve($('[data-doi]', el), plhDoi(d)); if (!$('[data-luat]', el).firstElementChild) ve($('[data-luat]', el), plhLuat(d)); const oc = $('[data-chua]', el); ve(oc, plhChua(d, $('details', oc)?.open, !!$('.het', oc))); ve($('[data-bang]', el), plhBang(d)); ve($('[data-quan]', el), chiaViec(d)); $('[data-quan-tom]', el).textContent = `Tính cả ${fmt.so(d.quan_so.sap)} việc sẵn sàng giao, mỗi người tối đa ${d.quan_so.moi} việc${d.vai.some(v => v.quan.phut != null) ? '' : '. Chưa đủ số để ước thời gian'}`; } S?.dat(d); };
      const don = () => { clearTimeout(hen); document.removeEventListener('visibilitychange', hoi); };
      const hoi = async () => { clearTimeout(hen); if (song && !el.isConnected) return don(); if (document.hidden) return; try { d = await api._goi(URL_); ve_(); } catch (e) { if (e.ma === 401 || e.ma === 403) return don(); } clearTimeout(hen); hen = setTimeout(hoi, NHIP); };
      ve_(); hen = setTimeout(() => { song = true; hoi(); }, NHIP); document.addEventListener('visibilitychange', hoi);
      const moPhong = ma => { if (S) { S.mo(ma); $('[data-san]', el).scrollIntoView({ block: 'nearest', behavior: 'smooth' }); } };
      on(el, 'click', '[data-chua-them]', b => { const o = b.closest('details'); o.classList.add('het'); $('.them a', o).focus(); }); on(el, 'click', '[data-vai]', b => moPhong(b.dataset.vai)); on(el, 'click', '[data-ho-so]', b => plhHoSo(d, b.dataset.hoSo, { moPhong }));
      /* Việc vào đội tiếp theo: việc chưa ai làm, đứng đầu danh sách Đầu vào. Chưa lấy được thì ẩn khối, phần còn lại vẫn đủ */
      const veVao = async () => {
        const r = (await plDoc(URL_ + '/dau-vao?ngan=tu&moi=4')).d, ds = r.ds.filter(v => ['san', 'duyet', 'ma', 'chep'].includes(v.ngan)), o = $('[data-vao]', el), link = n => html`<a href="#phong-lap-trinh?the=dau-vao&ngan=${n.k}">${n.ten} <b class="so">${fmt.so(n.so)}</b></a>`;
        o.hidden = false; if (!o.firstElementChild) ve(o, html`<div class="khoi-dau"><h2>Việc vào đội tiếp theo</h2><small class="mo so pld-luc" data-vao-luc></small></div><div data-vao-ds></div>`);
        plVa($('[data-vao-ds]', o), html`<p class="pld-tom">${r.ngan.filter(n => n.chinh).map(link)}</p>${ds.length ? html`<ul class="pld-ke">${ds.map(v => html`<li><a href="${v.dich}"><b class="yc-gon">${v.chu}</b><small class="mo">${v.ten_tt}, ${v.ten_mang}</small></a>${pldDoi(v, r.vai)}</li>`)}</ul>` : html`<p class="mo">Không còn việc nào chờ đội nhận.</p>`}`);
        return r.dau;
      };
      /* Hỏi dấu 3 giây một lần, có việc đổi chặng thì cả khối này lẫn phần còn lại của màn đổi theo ngay, không chờ nhịp 20 giây */
      const nhipVao = dau => plHoi(el, URL_ + '/dau-vao/nhip', { dau, lay: async () => { const k = await veVao(); hoi(); return k; }, bao: (tot, luc) => { const o = $('[data-vao-luc]', el); if (o) plLuc(o, tot, luc); } });
      veVao().then(nhipVao, () => nhipVao(''));
      const cho = $('[data-san]', el);
      /* Không chờ phần 3D: bảng việc hiện trước, phòng 3D hiện khi tải xong */
      taiHet().then(() => { if (!cho.isConnected && song) return; S = window.PL.san(cho, d, { BUOC_CHU, che: q.xem }); return S.mo3d; }).catch(e => { ve(cho, html`<p class="nhac vang">${icon('canh')}<span>${e.message}</span></p>`); S = null; });
    },
  });
})();
