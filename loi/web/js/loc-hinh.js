'use strict';
/* Hình trong bộ lọc, tự có ở mọi màn, không màn nào phải khai gì. Kiểu và luật xếp thanh công cụ ở css/loc-hinh.css.
   Ô <select> trong thanh lọc vẫn là ô thật (tên, giá trị, sự kiện change như cũ). Phần này chỉ thêm hai thứ:
   1. Hình của lựa chọn đang chọn nằm ngay trong ô (nền của ô, biến --lh).
   2. Bấm vào ô thì mở danh sách có hình thay cho danh sách trơn của trình duyệt. Dài quá 8 dòng thì có ô tìm.
   Hình đoán theo tên ô và chữ của lựa chọn: người có ảnh đại diện, kênh, hãng, nhà mạng có huy hiệu, trạng thái có biểu tượng.
   Hãng và nhà mạng dùng chữ viết tắt trên màu gợi nhớ như huy hiệu ở di-don.js, không dùng logo của hãng.
   Không muốn có hình: đặt data-khong-hinh ở ô hoặc khối bọc. Ô nằm ngoài các thanh quen thuộc mà muốn có: đặt data-co-hinh.
   App.hinhLoc(nhãn ô, chữ lựa chọn, giá trị) trả thẻ ảnh để nơi khác dùng lại. App.bietNguoi([{ten, anh, gioi}]) báo ảnh của người khi màn không có App.meta.users. */
(() => {
  const gon = s => String(s ?? '').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase().replace(/\s+/g, ' ').trim();
  const boSo = s => String(s ?? '').replace(/\s*\([\d.,\s]+\)\s*$/, '').trim();
  const bam = s => [...s].reduce((a, c) => a + c.codePointAt(0), 0);

  /* ---------- Vẽ hình thành một tấm SVG nhỏ, dùng được cả làm nền ô lẫn thẻ ảnh ---------- */
  const MAU = { xanh: ['var(--lam-933)', 'var(--chinh-2)'], la: ['#e0f3e8', '#1f6b41'], do: ['#fdecea', '#b3261e'], cam: ['#fdf0dc', '#96590a'], tim: ['#ece7f8', '#5a3fa0'], ngoc: ['#dcf1ee', '#0b6b62'], troi: ['#e0f1fb', '#0b5f91'], xam: ['var(--xam-933)', 'var(--xam-402)'] };
  const VONG = ['xanh', 'ngoc', 'tim', 'cam', 'troi', 'la'], NGUOI = [['var(--chinh-nhat)', 'var(--chinh)'], ['#faf1da', '#75550f'], ['#dff2ec', '#0b5f4e'], ['#fbe9e4', '#96402a'], ['#ece7f8', '#5a3fa0']];
  const THEM = { bon_o: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z', dong_ho: 'M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16M12 8v4l3 2',
    song: 'M5 20v-4M10 20v-8M15 20V8M20 20V4', tiem: 'M4 10v10h16V10M3 10l2-6h14l2 6zM10 20v-6h4v6', co: 'M6 21V4h11l-2.500 4L17 12H6', gui: 'M4 12l16-8-6 16-3-7zM11 13l9-9', the: 'M4 4h8l8 8-8 8-8-8zM8 8v.1', cau: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M3 12h18M12 3c4 4 4 14 0 18M12 3c-4 4-4 14 0 18',
    mu: 'M4 18h16M4 15L3 7l5 3.500L12 5l4 5.500L21 7l-1 8z', thu: 'M4 6h16v12H4zM4 7l8 6 8-6', tron: 'M12 20a8 8 0 1 0 0-16 8 8 0 0 0 0 16', dung: 'M8 5v14M16 5v14', phat: 'M8 5l11 7-11 7z',
  };
  const _goc = getComputedStyle(document.documentElement); /* hình là ảnh rời nên không đọc được biến màu của trang: thay sẵn thành giá trị */
  const svg = than => 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">${than}</svg>`.replace(/var\((--[\w-]+)\)/g, (_, t) => _goc.getPropertyValue(t).trim()));
  const net = (ten, mau = 'xanh') => { const [nen, chu] = MAU[mau]; return svg(`<rect width="24" height="24" rx="7" fill="${nen}"/><path transform="translate(4.500 4.500) scale(.625)" d="${THEM[ten] || _i[ten] || _i.loc}" fill="none" stroke="${chu}" stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round"/>`); };
  const chu = (t, nen, mau = '#fff', tron = false) => svg(`<rect width="24" height="24" rx="${tron ? 12 : 6}" fill="${nen}"/><text x="12" y="${t.length > 3 ? 14.800 : t.length > 1 ? 15.600 : 16.800}" text-anchor="middle" font-family="Segoe UI,Roboto,Arial,sans-serif" font-weight="700" font-size="${[0, 13.500, 10.500, 8.500, 7.200][t.length] || 6}" fill="${mau}">${esc(t)}</text>`);
  const huyHieu = (nen, than) => svg(`<rect width="24" height="24" rx="6" fill="${nen}"/>${than}`);

  /* ---------- Kênh, sàn, hãng, nhà mạng. Xét từ trên xuống, khớp đầu tiên thắng ---------- */
  const KENH = [
    [/shopee/, () => huyHieu('#d73211', '<path d="M6 9h12l-1 10H7zM9 9a3 3.500 0 0 1 6 0" fill="none" stroke="#fff" stroke-width="1.700" stroke-linejoin="round"/>')],
    [/tik ?tok/, () => huyHieu('#161823', '<path d="M13 5v9.500a2.800 2.800 0 1 1-2.800-2.800M13 5c.3 2.600 2 4 4.300 4.200" fill="none" stroke="#fff" stroke-width="2.200" stroke-linecap="round"/>')],
    [/instagram/, () => huyHieu('#b3357a', '<rect x="5.500" y="5.500" width="13" height="13" rx="4" fill="none" stroke="#fff" stroke-width="1.700"/><circle cx="12" cy="12" r="3" fill="none" stroke="#fff" stroke-width="1.700"/><circle cx="15.800" cy="8.200" r="1" fill="#fff"/>')],
    [/messenger/, () => huyHieu('#1666d8', '<path d="M12 5c-4.200 0-7 2.800-7 6.300 0 2 1 3.600 2.500 4.700V19l2.500-1.400c4.900 1.200 9-1.800 9-6.300C19 7.800 16.200 5 12 5z" fill="#fff"/>')],
    [/face ?book|\bfb\b|\bmeta\b/, () => svg('<rect width="24" height="24" rx="6" fill="#1666d8"/><path d="M13.200 20v-6.800h2.300l.4-2.700h-2.700V8.900c0-.9.4-1.500 1.600-1.500H16V5.100c-3.400-.6-5.600.6-5.600 3.500v1.900H8v2.700h2.400V20z" fill="#fff"/>')],
    [/zalo/, () => chu('Zalo', '#0b63d6')],
    [/you ?tube/, () => huyHieu('#c4161c', '<path d="M9.500 7.500l7 4.500-7 4.500z" fill="#fff"/>')],
    [/google/, () => svg('<rect x=".5" y=".5" width="23" height="23" rx="6" fill="#fff" stroke="#c2ccdb"/><g fill="none" stroke-width="2.800"><path d="M16.600 8.200A6 6 0 0 0 6.700 9.200" stroke="#ea4335"/><path d="M6.700 9.200a6 6 0 0 0 0 5.600" stroke="#fbbc05"/><path d="M6.700 14.800a6 6 0 0 0 9.300 1.700" stroke="#34a853"/><path d="M16 16.500a6 6 0 0 0 2-4.500h-6" stroke="#4285f4"/></g>')],
    [/linkedin/, () => chu('in', '#0a5ea8')], [/lazada/, () => chu('Laz', '#101566')], [/\btiki\b/, () => chu('tiki', '#0b62d6')], [/pancake|pos cake/, () => chu('P', '#0b6b74')],
    [/website|\bweb\b|\bseo\b|landing/, () => net('cau', 'troi')], [/e-?mail/, () => net('thu', 'cam')], [/hotline|goi dien|dien thoai|telesale/, () => net('goi', 'la')], [/gioi thieu/, () => net('khach', 'tim')], [/tu nhien/, () => net('khach', 'la')], [/su kien/, () => net('lich', 'tim')], [/ads|quang cao/, () => net('loa', 'cam')],
  ];
  const HANG = [[/\bj\s?(&|n|and)?\s?t\b|\bjnt\b/, 'J&T', '#c4161c'], [/viettel|\bvtp\b/, 'VTP', '#a50034'], [/tiet kiem|ghtk/, 'GHTK', '#00693c'], [/giao hang nhanh|\bghn/, 'GHN', '#b84300'], [/vn ?post|vietnam post|buu dien|\bems\b/, 'VNP', '#ffc423', '#12336b'], [/ninja/, 'NJV', '#54101b'], [/\bbest\b/, 'BEST', '#0a4da2'], [/\bspx\b|shopee/, 'SPX', '#c8320c'], [/\bgrab/, 'Grab', '#00702f'], [/ahamove/, 'AHA', '#a34a00']];
  const MANG1 = [[/viettel/, 'VT', '#c8102e'], [/vina/, 'VN', '#0072b8'], [/mobi/, 'MB', '#0a5fb4']];

  /* ---------- Trạng thái và lựa chọn thường: chữ → biểu tượng, màu. Câu phủ định đứng trước ---------- */
  const TT = [
    [/chua giao|chua phan|chua chia/, 'nguoi', 'xam'], [/chua goi/, 'goi', 'cam'], [/chua ro|chua ghi|chua xep|khong ghi|chua gan|^khac$|mang khac/, 'ba_cham', 'xam'], [/chua (thu|tra)|\bno\b/, 'tien', 'do'], [/chua /, 'dong_ho', 'xam'],
    [/khong nghe|\bnho\b/, 'goi', 'cam'], [/huy|tu choi|khong nhu cau|khong dat|khong mua|da rut|da khoa|\bbom\b|\bboom\b/, 'dong', 'do'], [/khieu nai|sai so|that bai|su co|van de|rui ro|loi\b|het hang|mat hang/, 'canh', 'do'],
    [/hoan thanh/, 'xong', 'la'], [/hoan|tra hang|gui lai/, 'lui', 'cam'], [/doi (size|mau|hang)/, 'lap', 'tim'], [/tre|qua han|cham/, 'dong_ho', 'do'], [/dang tat|ngung|da dung|tam dung|ngu dong/, 'dung', 'xam'],
    [/cho duyet/, 'dong_ho', 'cam'], [/cho (giao|hang|chuyen)/, 'hop', 'cam'], [/hen (goi|lai)|sap toi|len lich|den ky/, 'lich', 'cam'], [/\bcho\b/, 'dong_ho', 'cam'], [/van chuyen|dang giao|dang di|da gui|di don/, 'xe', 'troi'],
    [/giao thanh cong|da nhan|da giao|thanh cong|da xac nhan|da duyet|da chot|da mua|\bxong\b|da dang|du cong|dung tien do|dang ban|con hang/, 'xong', 'la'], [/dang (bat|chay|lam)/, 'phat', 'la'],
    [/\bvip\b/, 'mu', 'cam'], [/trung thanh|than thiet|mua lai|khach quen|^quen$/, 'tim_yeu', 'do'], [/data moi|^moi\b|khach moi|them moi/, 'them', 'xanh'], [/tu van|khai thac|lien he|nhan tin|\btin\b/, 'chat', 'xanh'], [/follow|theo doi|cskh|cham soc/, 'lap', 'ngoc'], [/y tuong/, 'nao', 'tim'], [/dang viet|soan|nhap/, 'sua', 'xanh'], [/thiet ke/, 'hai_ben', 'tim'],
    [/gap|khan|cao\b/, 'co', 'do'], [/lam them/, 'them', 'ngoc'], [/nghi phep|nghi /, 'lich', 'la'], [/muon|ve som/, 'dong_ho', 'cam'], [/quan ly|truong|giam doc|quan tri|lanh dao/, 'mu', 'cam'],
    [/ban do/, 'ban_do', 'ngoc'], [/bang so|bang viec/, 'cot', 'xanh'], [/danh sach|dang lam/, 'viec', 'xanh'], [/nguon so/, 'kho', 'tim'], [/hom nay|\btuan\b|\bthang\b|\bngay\b|\bnam\b/, 'lich', 'troi'],
  ];
  const XEP = [[/tien|doanh|chi\b|gia|mua nhieu|cod|roas|loi nhuan/, 'tien', 'la'], [/moi|cu nhat|gan nhat|ngay|toi truoc|lau/, 'dong_ho', 'troi'], [/ten|a den|z den|a-z/, 'chep', 'tim'], [/viec|lich/, 'viec', 'xanh'], [/hoan/, 'lui', 'cam'], [/ban|nhieu|cao|don/, 'bieudo', 'xanh'], [/ton|kho|het/, 'kho', 'cam']];
  /* Loại ô lọc, đoán theo nhãn, dòng đầu và tên ô: [mẫu, loại, biểu tượng dòng "Tất cả", màu] */
  const LOAI = [
    [/^(xep|sap xep)|\bxep (theo|viec|the)|cach xep/, 'xep', 'hai_chieu', 'xanh'], [/tinh ngay|ngay len don|\bngay qua|thang|\bquy\b|\bky\b|khoang thoi gian|tinh trong|mua dau trong|thoi gian/, 'lich', 'lich', 'troi'], [/vai tro/, 'vai', 'mu', 'cam'],
    [/nhan vien|\bnguoi\b|\bsale\b|ca doi|phu trach|\bowner\b/, 'nguoi', 'khach', 'xanh'], [/nha mang/, 'mang', 'song', 'ngoc'], [/rui ro|van de/, 'rui', 'canh', 'cam'], [/hang khach|nhom khach|\bkhach\b(?!.*nguon)(?<!nguon khach)/, 'khach', 'khach', 'tim'],
    [/cua hang|noi len don|gian hang/, 'tiem', 'tiem', 'ngoc'], [/\bpage\b|fanpage/, 'page', 'co', 'xanh'], [/tai khoan/, 'tk', 'the', 'tim'], [/hang van chuyen|van chuyen|tat ca hang\b/, 'hang', 'xe', 'troi'], [/kenh|nguon/, 'kenh', 'loa', 'cam'],
    [/ma sp|san pham|\bmon\b|ma hang|\bma\b$/, 'sp', 'hop', 'cam'], [/du an/, 'da', 'hop', 'xanh'], [/phong\b/, 'phong', 'van_phong', 'tim'], [/hop dong|dieu khoan/, 'hd', 'chep', 'xanh'], [/giai doan|\bchang\b|chien dich/, 'gd', 'co', 'tim'], [/goi xac nhan/, 'goi', 'goi', 'xanh'],
    [/trang thai|tinh trang/, 'tt', 'bon_o', 'xanh'], [/uu tien|muc gap/, 'uu', 'co', 'cam'], [/loai|the don|nhom|\bnhan\b/, 'loai', 'the', 'tim'], [/bao cao/, 'bc', 'bieudo', 'xanh'], [/ben lam|hai ben/, 'ben', 'hai_ben', 'ngoc'],
  ];
  const tim1 = (ds, t) => ds.find(x => x[0].test(t));
  const loaiO = nhan => tim1(LOAI, nhan) || [null, 'khac', 'loc', 'xam'];

  /* ---------- Ảnh thật (nhân viên, sản phẩm): cắt gọn thành tròn hoặc vuông bo một lần rồi nhớ. Chưa tải xong thì dùng tạm hình vẽ ---------- */
  const _anh = new Map();
  const anhThat = (ma, tron, tam_) => {
    const u = anhUrl(ma), k = +tron + u, co = _anh.get(k); if (co) return co; if (co === undefined) {
      _anh.set(k, null); const i = new Image();
      i.onload = () => { const c = document.createElement('canvas'), n = c.width = c.height = 64, v = c.getContext('2d'), s = Math.min(i.naturalWidth, i.naturalHeight); v.beginPath(); tron ? v.arc(32, 32, 32, 0, 7) : v.roundRect ? v.roundRect(0, 0, n, n, 14) : v.rect(0, 0, n, n); v.clip(); v.drawImage(i, (i.naturalWidth - s) / 2, (i.naturalHeight - s) / 2, s, s, 0, 0, n, n); const moi = c.toDataURL('image/png'); _anh.set(k, moi); for (const m of $$('img.lh-hinh')) if (m.dataset.cho === k) m.src = moi; hen(); };
      i.src = u;
    }
    return { cho: k, tam: tam_ };
  };
  const _nguoi = new Map(); App.bietNguoi = ds => { for (const n of ds || []) if (n?.ten && (n.anh || n.gioi)) _nguoi.set(gon(n.ten), n); };
  const nguoi = (ten, id) => {
    const bo = s => s.replace(/\(.*?\)/g, ''), t = gon(ten), u = App.meta?.users?.find(x => String(x.id) === String(id) && t.startsWith(gon(x.name))) || _nguoi.get(t) || _nguoi.get(gon(bo(ten))) || {}, tu = bo(u.name || ten).trim().split(/\s+/), [nen, mau] = NGUOI[bam(tu.join('')) % 5];
    const ve1 = u.gioi && _hinhGioi[u.gioi] ? svg(`<clipPath id="a"><circle cx="12" cy="12" r="12"/></clipPath><g clip-path="url(#a)"><rect width="24" height="24" fill="${nen}"/><g transform="scale(.6)" fill="${mau}">${_hinhGioi[u.gioi].replace('class="mat"', 'fill="#fff"')}</g></g>`) : chu((tu.at(-1)?.[0] || '?').toUpperCase(), nen, mau, true);
    return u.anh ? anhThat(u.anh, true, ve1) : ve1;
  };
  const theChu = t => { const tu = t.replace(/[^\p{L}\p{N}\s]/gu, ' ').trim().split(/\s+/), [nen, mau] = MAU[VONG[bam(t) % VONG.length]]; return chu(((tu[0]?.[0] || '?') + (tu.length > 1 ? tu.at(-1)[0] : '')).toUpperCase(), nen, mau); };

  /* Hình của một lựa chọn. Trả chuỗi ảnh, hoặc {cho, tam} khi ảnh thật còn đang tải */
  const _nho = new Map();
  const tinh = (nhan, chuLC, v) => {
    const [, loai, bt, mau] = loaiO(nhan), t = gon(chuLC), rong = v === '' || v == null;
    if (loai === 'xep') { const x = tim1(XEP, t); return x ? net(x[1], x[2]) : net(bt, mau); }
    if (loai === 'lich' || rong) return net(bt, mau);
    if (loai === 'nguoi') return /^chua |^doi ngoai|^toi$|cua toi/.test(t) ? net('nguoi', /toi/.test(t) ? 'xanh' : 'xam') : nguoi(chuLC, v);
    if (loai === 'mang') { const x = tim1(MANG1, t); return x ? chu(x[1], x[2], '#fff', true) : net('song', 'xam'); }
    if (loai === 'hang') { const x = tim1(HANG, t); return x ? chu(x[1], x[2], x[3]) : /^chua/.test(t) ? net('xe', 'xam') : theChu(chuLC); }
    if (loai === 'sp') { const p = App.meta?.san_pham?.find(x => x.ma === v || x.ten === chuLC); return p?.anh?.[0] ? anhThat(p.anh[0], false, net('hop', 'cam')) : net('hop', 'cam'); }
    if (['kenh', 'page', 'tiem', 'tk', 'khac', 'loai'].includes(loai)) { const x = tim1(KENH, t) || loai === 'kenh' && tim1(KENH, gon(v)); if (x) return x[1](); }
    const x = tim1(TT, t); if (x) return net(x[1], x[2]);
    if (['page', 'tiem', 'tk', 'da', 'phong'].includes(loai)) return theChu(chuLC);
    return net(bt === 'loc' || bt === 'bon_o' ? 'tron' : bt, VONG[bam(t) % VONG.length]);
  };
  const hinh = (nhan, chuLC, v) => { chuLC = boSo(chuLC); const k = nhan + '|' + chuLC + '|' + v, co = _nho.get(k); if (co) return co; const h = tinh(nhan, chuLC, v); if (typeof h === 'string') { if (_nho.size > 3000) _nho.clear(); _nho.set(k, h); } return h; };
  const theAnh = h => html`<img class="lh-hinh" src="${h.tam || h}" ${h.cho ? html`data-cho="${h.cho}"` : ''} alt="" width="24" height="24">`;
  App.hinhLoc = (nhan, chuLC, v = chuLC) => theAnh(hinh(gon(nhan), chuLC, v));

  /* ---------- Ô nào là ô lọc ---------- */
  const THANH = '.loc, .thanh-ky, .loc-tam, .don-loc, .don-them, .sp-loc, .sl-loc, .tq-loc, .gt-loc, .hq-loc, .khach-cong-cu, .tien-trinh-loc, .tc-dau, .bd-loc, .dv-loc, .dv-gom, .bn-chon, .mt-thanh-cu, .ns-thang, [data-co-hinh]';
  const tatCa = s => /^(tat ca|ca (hai|doi)|moi (ngay|nguoi)|bat ky)/.test(gon(s.options[0]?.text));
  const laLoc = s => !s.multiple && s.size < 2 && !s.closest('.phan-trang, table, [data-khong-hinh]') && (!!s.closest(THANH) || tatCa(s) || !!s.closest('dialog') && [...s.closest('dialog').querySelectorAll('select')].some(tatCa));
  /* Tên ô chỉ dùng khi ô không có nhãn chữ nào: nhãn, chữ của label bọc ngoài, rồi dòng "Tất cả ..." */
  const nhanO = s => { const o1 = s.closest('.o')?.querySelector(':scope > span'), dau = s.options[0]; return gon([s.getAttribute('aria-label') || o1?.textContent || '', dau?.value === '' || tatCa(s) ? dau.text : '', s.name === 'owner' ? 'owner' : ''].join(' ')); };
  const laRong = (s, x) => x.value === '' && x.index === 0 && loaiO(nhanO(s))[1] !== 'xep' ? '' : x.value === '' ? boSo(x.text) : x.value;
  const datO = s => {
    const x = s.selectedOptions[0]; if (!x) return;
    const h = hinh(nhanO(s), x.text, laRong(s, x)), u = h.tam || h; if (s._lh === u) return;
    s._lh = u; s.style.setProperty('--lh', `url("${u}")`); s.classList.add('co-hinh');
  };
  /* Nút chọn nhanh trong bộ lọc (dãy tab, ô thẻ chỉ có chữ) cũng có hình, nằm ở nền nút. Cả dãy phải nhận ra hết mới gắn, không gắn hình vô nghĩa cho đủ */
  const quen = b => { const t = gon(boSo(b.textContent)); return /^tat ca/.test(t) || !!tim1(TT, t); };
  const datNut = b => {
    if (b._lh === b.textContent || b.querySelector('svg, img, .dd, i') || ![...b.parentElement.children].every(quen)) return;
    b._lh = b.textContent; const t = boSo(b._lh.trim()), h = hinh('trang thai', t, /^tat ca/.test(gon(t)) ? '' : t); b.style.setProperty('--lh', `url("${h}")`); b.classList.add('co-hinh-nut');
  };
  const NUT = `:is(${THANH}) .tab:not(.gach) button, dialog .cac-chon .the-chon`;
  let dangMo = null, vuaDong = [null, 0]; /* danh sách đang mở: _o là ô của nó, _ds là các lựa chọn lúc mở */
  const soiO = () => {
    if (dangMo && !(dangMo._o.isConnected && dangMo._ds.length === dangMo._o.options.length && dangMo._ds.every((x, i) => x === dangMo._o.options[i]))) dangMo.hidePopover(); /* màn vừa vẽ lại: danh sách cũ mà còn thì bấm vào là mất lựa chọn hoặc chọn nhầm */
    for (const s of $$('select')) if (s._lh || laLoc(s)) datO(s);
    for (const b of $$(NUT)) if (!b.closest('[data-khong-hinh]') && (b.tagName === 'BUTTON' || [...b.closest('dialog').querySelectorAll('select')].some(tatCa))) datNut(b);
  };
  let cho = 0; const hen = () => { cho ||= requestAnimationFrame(() => { cho = 0; soiO(); }); };
  new MutationObserver(hen).observe(document.body, { childList: true, subtree: true });
  hen(); /* tải sau trang thì ô lọc có thể đã đứng sẵn */
  document.addEventListener('change', e => { if (e.target._lh) datO(e.target); hen(); }, true);

  /* ---------- Danh sách chọn có hình ---------- */
  const mo = (s, phim) => {
    if (s.disabled || vuaDong[0] === s && performance.now() - vuaDong[1] < 250) return; /* bấm lại đúng ô đang mở thì chỉ đóng */
    if (dangMo) { const lai = dangMo._o === s; dangMo.hidePopover(); if (lai) return; } /* chạm: touchend tới trước lúc trình duyệt tự đóng */
    const m = document.createElement('div'), nhan = nhanO(s), ds = [...s.options], ten = s.getAttribute('aria-label') || s.closest('.o')?.querySelector(':scope > span')?.textContent || 'Chọn', nhieu = ds.length > 8;
    m.className = 'menu lh-ds'; m.popover = 'auto'; m._o = s; m._ds = ds;
    const dong1 = x => html`<button type="button" role="option" data-i="${x.index}" aria-selected="${String(x.selected)}" ${x.disabled ? 'disabled' : ''}>${theAnh(hinh(nhan, x.text, laRong(s, x)))}<span>${x.text}</span>${x.selected ? icon('xong') : ''}</button>`;
    ve(m, html`<b class="lh-ten">${ten}</b>${nhieu ? html`<label class="lh-tim">${icon('tim')}<input type="search" placeholder="Tìm nhanh" aria-label="Tìm trong ${ten}" autocomplete="off"></label>` : ''}<div class="lh-cac" role="listbox" aria-label="${ten}">${[...s.children].map(c => c.tagName === 'OPTGROUP' ? html`<div role="group" aria-label="${c.label}"><small>${c.label}</small>${[...c.children].filter(x => !x.hidden).map(dong1)}</div>` : c.hidden ? '' : dong1(c))}</div><p class="lh-khong" hidden>Không có lựa chọn nào khớp</p>`);
    (s.closest('[popover]') || s.closest('dialog') || document.body).append(m); m.showPopover(); dangMo = m; s.setAttribute('aria-expanded', 'true');
    if (!dienThoai()) {
      const r = s.getBoundingClientRect(), duoi = innerHeight - r.bottom - 14, len = duoi < 220 && r.top > duoi;
      m.style.minWidth = Math.max(220, r.width) + 'px'; m.style.maxHeight = Math.min(420, len ? r.top - 14 : duoi) + 'px';
      m.style.left = Math.max(8, Math.min(innerWidth - m.offsetWidth - 8, r.left)) + 'px'; m.style.top = (len ? r.top - m.offsetHeight - 6 : r.bottom + 6) + 'px';
    }
    const cac = () => $$('[role=option]', m).filter(b => !b.hidden && !b.disabled), dang = $('[aria-selected=true]', m) || cac()[0], oTim = $('input', m);
    dang?.scrollIntoView({ block: 'nearest' }); (oTim && !camUng() ? oTim : phim || !camUng() ? dang : null)?.focus({ preventScroll: true });
    m.addEventListener('beforetoggle', e => { if (e.newState === 'closed') { vuaDong = [s, performance.now()]; _ghiDong(); } }); /* toggle tới sau click nên không kịp chặn. _ghiDong (core.js): chạm ra ngoài chỉ đóng, không bấm trúng thứ phía sau */
    m.addEventListener('toggle', e => { if (e.newState !== 'closed') return; if (dangMo === m) dangMo = null; s.removeAttribute('aria-expanded'); m.remove(); });
    on(m, 'click', '[data-i]', (b, e) => { e.stopPropagation(); const moi = s.options[b.dataset.i], doi = moi && !moi.selected; m.hidePopover(); s.focus({ preventScroll: true }); if (doi) { s.selectedIndex = moi.index; for (const k of ['input', 'change']) s.dispatchEvent(Object.assign(new Event(k, { bubbles: true }), { nguoiChon: true })); } });
    for (const k of ['input', 'change']) m.addEventListener(k, e => e.stopPropagation()); /* gõ tìm ở đây không được lọt ra thành lọc của màn */
    oTim?.addEventListener('input', () => { const t = gon(oTim.value); for (const b of $$('[role=option]', m)) b.hidden = !gon(b.textContent).includes(t); for (const g of $$('[role=group]', m)) g.hidden = !$('[role=option]:not([hidden])', g); $('.lh-khong', m).hidden = cac().length > 0; });
    m.addEventListener('keydown', e => {
      e.stopPropagation(); const d = cac(), i = d.indexOf(document.activeElement);
      if (e.key === 'Escape' || e.key === 'Tab') { if (e.key === 'Escape') e.preventDefault(); m.hidePopover(); s.focus({ preventScroll: true }); return; }
      if (e.key === 'Enter' && e.target === oTim) { e.preventDefault(); if (oTim.value) d[0]?.click(); return; }
      const toi = { ArrowDown: d[i + 1] || d[0], ArrowUp: i > 0 ? d[i - 1] : oTim || d.at(-1), Home: e.target !== oTim && d[0], End: e.target !== oTim && d.at(-1) }[e.key] || (e.key.length === 1 && e.key !== ' ' && e.target !== oTim && [...d.slice(i + 1), ...d].find(b => gon(b.textContent).startsWith(gon(e.key))));
      if (toi) { e.preventDefault(); toi.focus(); }
    });
  };
  /* Chặn danh sách trơn của trình duyệt. Chuột: chặn ở mousedown, mở ở click. Chạm: mở lúc nhấc tay, nếu ngón không vuốt */
  const oCua = e => { const s = e.target.closest?.('select'); return s?._lh ? s : null; };
  document.addEventListener('mousedown', e => { const s = oCua(e); if (s && !e.button) { e.preventDefault(); s.focus({ preventScroll: true }); } });
  document.addEventListener('click', e => { const s = oCua(e); if (s && e.detail) mo(s); });
  let cham = null;
  document.addEventListener('touchstart', e => { const s = oCua(e); cham = s && e.touches.length === 1 ? [s, e.touches[0].clientX, e.touches[0].clientY] : null; }, { passive: true });
  document.addEventListener('touchend', e => { const c = e.changedTouches[0]; if (!cham || oCua(e) !== cham[0] || Math.hypot(c.clientX - cham[1], c.clientY - cham[2]) > 10 || !e.cancelable) return; e.preventDefault(); mo(cham[0]); }, { passive: false });
  document.addEventListener('keydown', e => { const s = oCua(e); if (s && !e.ctrlKey && !e.metaKey && [' ', 'Enter', 'ArrowDown', 'ArrowUp'].includes(e.key)) { e.preventDefault(); mo(s, true); } });
  addEventListener('hashchange', () => dangMo?.hidePopover());
})();
