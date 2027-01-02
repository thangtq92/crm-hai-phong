'use strict';
/* Chat nội bộ: vẽ một tin, một phòng; dữ liệu đang cầm (NB.S). Không gọi máy chủ ở tệp này */
(() => {
  const NB = App.NB;
  Object.assign(_i, {
    nb_nhom: 'M9 4L7 20M17 4l-2 16M4 9h16M3 15h16', nb_cuoi: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M8.500 14.500a4.500 4.500 0 0 0 7 0M9 9.500v.1M15 9.500v.1', nb_chu_de: 'M4 4h16v11H9l-5 4zM8 8.500h8M8 11.500h5',
    nb_tl: 'M10 6L4 12l6 6M4 12h9a7 7 0 0 1 7 7', nb_chuyen: 'M14 5l6 6-6 6M20 11H10a6 6 0 0 0-6 6v2', nb_ghim: 'M9 4h6l-1 6 3 3v2H7v-2l3-3zM12 15v6', nb_anh: 'M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 5M15.500 9.500v.1', nb_a: 'M16 8v5a2.500 2.500 0 0 0 5 0v-1a9 9 0 1 0-4 7.500M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8',
    nb_gui: 'M4 12l16-8-6 16-3-7zM11 13l9-9', nb_tat: 'M6 16V11a6 6 0 0 1 9-5.200M18 11v5l2 2H8M10 21h4M4 4l16 16', nb_mat: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6',
  });
  const S = NB.S = { phong: new Map(), nguoi: new Map(), tin: new Map(), cd: new Map(), nhanh: [], ht: [], da: [], daAi: {}, mo: new Set(), toi: 0, p: 0, goc: 0, nv: 0 }; /* nv: tăng mỗi lần danh sách người đổi, để vẽ lại tên */
  const NHANH = ['👀'], NGHIA = { '👀': 'Đã xem, đã nhận' }, ICON = '👍 ❤️ 😂 😮 😢 🙏 👏 🎉 🔥 👀 💯 💪 🚀 ⭐ 👌 🤝 😍 😊 😁 😅 🤔 😴 😡 👎 ❌ ❗ ❓ ⏰ 📌 📞 📦 💰 🎁 🌸 ☕ 🍻'.split(' ');
  const boDau = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase().trim();
  const ng = i => S.nguoi.get(i) || { id: i, ten: 'Người đã xóa' }, ten = i => i ? ng(i).ten : 'CRM', dd = (i, co = '') => ng(i).ai ? html`<img class="dd cnb-dai ${co}" src="/tt/img/dt-${ng(i).ai}.svg" alt="" loading="lazy">` : i ? chuDau(ng(i).ten, co, ng(i)) : html`<span class="dd cnb-may ${co}">${icon('chuong')}</span>`;
  const kia = p => p.tv.find(v => v[0] !== S.toi)?.[0] || S.toi;
  /* Nhân sự AI (nv_ai.py) và người. Phòng nào có AI thì ghi rõ cả hai, phòng toàn người thì không cần */
  const laAi = i => !!ng(i).ai, coAi = p => !!p?.tv.some(v => laAi(v[0])), nhanLoai = i => !i ? '' : laAi(i) ? html`<span class="cnb-loai ai">AI${ng(i).chuc ? `, ${ng(i).chuc}` : ''}</span>` : html`<span class="cnb-loai">Người</span>`;
  const demTv = p => { const a = p.tv.filter(v => laAi(v[0])).length; return `${p.tv.length - a} người${a ? `, ${a} AI` : ''}`; };
  const tenDa = p => p.da ? (p.da_ten || p.da) : '';
  const tenPhong = p => p.kieu === 'nhom' ? p.ten : kia(p) === S.toi ? 'Ghi chú của tôi' : ten(kia(p));
  const mauNhom = p => `k${p.id % 5}`;
  const ddPhong = (p, co = '') => p.kieu === 'nhom' ? html`<span class="cnb-dn ${mauNhom(p)} ${co}">${icon('nb_nhom')}</span>` : html`<span class="cnb-on ${NB.on.has(kia(p)) ? 'co' : ''}">${dd(kia(p), co)}</span>`;
  const gio = s => s.slice(11, 16), ngay = s => { const d = s.slice(0, 10); return d === homNay() ? 'Hôm nay' : d === congNgay(homNay(), -1) ? 'Hôm qua' : `${thuNgay(d)}, ${d.slice(0, 4) === homNay().slice(0, 4) ? fmt.ngayNgan(d) : fmt.ngay(d)}`; };
  const luc = s => !s ? '' : s.slice(0, 10) === homNay() ? gio(s) : s.slice(0, 10) === congNgay(homNay(), -1) ? 'Hôm qua' : fmt.ngayNgan(s);

  /* Chữ trong tin: mã nhắc tên thành tên, link http bấm được. html`` tự chặn mã lạ */
  const LINK = /<@(\d+|all)>|(https?:\/\/[^\s<>"]*[^\s<>"'.,;:!?)\]}])/g;
  const chu = nd => {
    const kq = []; let i = 0;
    for (const m of nd.matchAll(LINK)) {
      if (m.index > i) kq.push(nd.slice(i, m.index)); i = m.index + m[0].length;
      kq.push(m[1] ? html`<span class="cnb-ten-nhac ${m[1] === 'all' || +m[1] === S.toi ? 'minh' : ''}">@${m[1] === 'all' ? 'Tất cả' : ten(+m[1])}</span>` : html`<a href="${m[2]}" target="_blank" rel="noopener noreferrer nofollow">${m[2].length > 70 ? m[2].slice(0, 67) + '…' : m[2]}</a>`);
    }
    if (i < nd.length) kq.push(nd.slice(i)); return kq;
  };
  const gon = t => t.an === 2 ? 'Tin có trước lúc bạn vào nhóm' : t.an ? 'Bạn đã xóa tin này ở phía mình' : t.xoa ? 'Tin đã thu hồi' : (t.kieu === 'viec' ? 'Việc: ' : '') + (NB.chuThuong(t.nd, ten).replace(/\s+/g, ' ') || (t.anh ? 'Đã gửi ảnh' : '')) || 'Tin nhắn';
  const url = (ma, nho) => `/tt/api/tc/anh?ma=${ma}${nho ? '&nho=1' : ''}`;
  /* Khung ảnh tính sẵn từ cỡ thật, có trước khi ảnh về nên chữ không nhảy. Ảnh dài (chụp cả màn điện thoại) thì cắt lấy phần trên, bấm vào xem đủ */
  const khungAnh = (r, c, W = 280, H = 240) => { let w = Math.min(W, r), h = w * c / r; if (h > H) { h = H; w = Math.min(W, r, Math.max(150, h * r / c)); } return [Math.round(w), Math.round(Math.max(h, 36)), c / r * w > H * 1.15]; };
  const o1 = (ma, i, w, h) => html`<img src="${ma.startsWith('blob:') ? ma : url(ma, true)}" width="${w}" height="${h}" alt="" loading="lazy" decoding="async">`;
  const anhTin = t => {
    const n = t.anh.length; if (n > 1) return html`<div class="cnb-anh nhieu n${n}">${t.anh.map(([ma], i) => html`<button type="button" data-anh="${i}" aria-label="Xem ảnh ${i + 1}">${o1(ma, i, 150, 150)}</button>`)}</div>`;
    const [ma, r, c] = t.anh[0], [w, h, dai_] = khungAnh(r, c);
    return html`<div class="cnb-anh"><button type="button" data-anh="0" aria-label="Xem ảnh" style="width:${w}px;aspect-ratio:${w}/${h}">${o1(ma, 0, w, h)}${dai_ ? html`<small>Ảnh dài</small>` : ''}</button></div>`;
  };
  /* Đoạn trích của tin đang được trả lời */
  const chuTrich = k => k.an ? 'Tin bạn không xem được' : k.xoa ? 'Tin đã thu hồi' : (k.kieu === 'viec' ? 'Việc: ' : '') + (NB.chuThuong(k.nd, ten).replace(/\s+/g, ' ').slice(0, 160) || (k.so ? k.so > 1 ? `${k.so} ảnh` : 'Ảnh' : 'Tin nhắn'));
  const trich = k => html`<button type="button" class="cnb-trich-tin" data-toi-trich="${k.id}">${k.ma ? html`<img src="${k.ma.startsWith('blob:') ? k.ma : url(k.ma, true)}" width="34" height="34" alt="" loading="lazy">` : ''}<span><b>${k.tk_id ? k.tk_id === S.toi ? 'Bạn' : ten(k.tk_id) : k.an ? 'Tin cũ' : 'CRM'}</b><span>${chuTrich(k)}</span></span></button>`;

  /* Thẻ xem trước của link trong tin: ảnh ngang nằm trên, ảnh vuông nằm bên. Chữ lấy từ trang lạ, html`` tự thoát mã */
  const theLink = k => { const ngang = k.anh && k.rong >= 300 && k.rong > k.cao * 1.25; return html`<a class="cnb-lk ${ngang ? 'ngang' : ''}" href="${k.url}" target="_blank" rel="noopener noreferrer nofollow">${k.anh ? html`<img src="${k.anh}" width="${k.rong}" height="${k.cao}" alt="" loading="lazy" decoding="async">` : ''}<span><b>${k.tieu}</b>${k.mo ? html`<span>${k.mo}</span>` : ''}<small>${k.may}</small></span></a>`; };

  const hanViec = h => { if (!h) return ''; const qua = h < new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16), d = h.slice(0, 10); return html`<span class="cnb-han ${qua ? 'qua' : ''}">${icon('lich')}${qua ? 'Quá hạn ' : 'Hạn '}${gio(h)} ${d === homNay() ? 'hôm nay' : d === congNgay(homNay(), 1) ? 'ngày mai' : fmt.ngayNgan(d)}</span>`; };
  /* Hạn phản hồi của người vừa được giao: nhận bằng icon mắt, trả lời tin, hoặc đánh dấu xong */
  const hanPh = h => { const qua = Date.parse(h) < Date.now(), d = h.slice(0, 10); return html`<span class="cnb-ph ${qua ? 'qua' : ''}">${qua ? 'Chậm phản hồi từ' : 'Phản hồi trước'} ${gio(h)}${d === homNay() ? '' : ' ' + fmt.ngayNgan(d)}</span>`; };
  /* Việc được chia sẻ vào cuộc trò chuyện */
  const thePhieu = (t, c) => { const kem = t.nd.split('\n').slice(1).join('\n'); return html`${kem ? html`<p class="cnb-nd">${chu(kem)}</p>` : ''}<div class="cnb-viec"><div class="cnb-viec-dau"><b>${c.ten}</b><span class="cnb-han">${icon('lich')}Hạn ${fmt.ngayNgan(c.han)}</span></div><p class="cnb-phieu-ai">V${c.phieu}, phụ trách chính: ${c.ai}</p><button type="button" class="nut be cnb-phieu" data-mo-phieu="${c.phieu}">${icon('viec')}Mở phiếu việc</button></div>`; };
  const dai = nd => nd.length > 1200 || nd.split('\n').length > 16; /* tin dài thì thu gọn, bấm mới mở hết */
  const nutMo = (k, chu) => html`<button type="button" class="cnb-mo-rong" data-mo-rong="${k}" data-chu="${chu}" aria-expanded="${String(S.mo.has(k))}"><span>${S.mo.has(k) ? 'Thu gọn' : chu}</span>${icon('xuong')}</button>`;
  const nguoiViec = (v, [i, x, , phieu, ph, kq]) => {
    const cua = i === S.toi || v.boi === S.toi, tt = x ? 'Xong ' + luc(x) + (x.slice(0, 10) === homNay() ? '' : ' ' + gio(x)) : ph ? hanPh(ph) : phieu ? 'Đang làm theo phiếu' : 'Chưa xong';
    return html`<div class="cnb-viec-dong"><label class="cnb-viec-ai ${x ? 'xong' : ''}"><input type="checkbox" data-viec="${i}" ${x ? 'checked' : ''} ${cua && !phieu ? '' : 'disabled'}>${dd(i, 'be')}<span>${i === S.toi ? 'Bạn' : ten(i)}</span><small>${tt}</small></label>${cua && (phieu || !x) ? html`<button type="button" class="cnb-phieu-nho" data-phieu="${i}" title="${phieu ? 'Mở phiếu việc' : 'Thêm chi tiết, việc con'}">${phieu ? 'Mở phiếu' : 'Chi tiết'}</button>` : ''}</div>${x && kq ? html`<p class="cnb-kq"><b>Kết quả:</b> ${chu(kq)}</p>` : ''}`;
  };
  /* Giao từ 3 người trở lên: hiện tiến độ và dòng của mình, bấm mới mở đủ từng người */
  const theViec = t => {
    const v = t.viec, n = v.ai.length, da = v.ai.filter(a => a[1]).length, xong = da === n, gomLai = n > 2, toi = gomLai ? v.ai.filter(a => a[0] === S.toi) : [], con = v.ai.filter(a => !a[1] && a[0] !== S.toi), k = 'v' + t.id;
    return html`<div class="cnb-viec ${xong ? 'xong' : ''} ${S.mo.has(k) ? 'mo' : ''}" data-gon><div class="cnb-viec-dau"><b>${chu(t.nd)}</b>${xong ? html`<span class="cnb-han tot">${icon('xong')}Đã xong</span>` : v.ai.every(a => a[1] || a[3]) ? v.han_phieu ? html`<span class="cnb-han ${v.han_phieu < homNay() ? 'qua' : ''}">${icon('lich')}${v.han_phieu < homNay() ? 'Quá hạn' : 'Hạn'} ${fmt.ngayNgan(v.han_phieu)}</span>` : '' : hanViec(v.han)}</div>
    ${gomLai ? html`<div class="cnb-tien"><progress max="${n}" value="${da}" aria-label="Tiến độ"></progress><b>${da}/${n} người xong</b></div>${toi.map(a => nguoiViec(v, a))}${con.length ? html`<p class="cnb-con-lai">Còn ${con.slice(0, 3).map(a => ten(a[0])).join(', ')}${con.length > 3 ? ` và ${con.length - 3} người nữa` : ''}</p>` : ''}<div class="cnb-viec-het">${v.ai.filter(a => a[0] !== S.toi).map(a => nguoiViec(v, a))}</div>${nutMo(k, 'Xem từng người')}` : v.ai.map(a => nguoiViec(v, a))}
    ${v.phoi ? html`<p class="cnb-con-lai">Phối hợp: ${v.phoi.slice(0, 4).map(i => i === S.toi ? 'Bạn' : ten(i)).join(', ')}${v.phoi.length > 4 ? ` và ${v.phoi.length - 4} người nữa` : ''}</p>` : ''}</div>`;
  };

  const icons = t => t.icon ? html`<div class="cnb-icon">${Object.entries(t.icon).map(([i, ai]) => html`<button type="button" data-icon="${i}" aria-pressed="${String(ai.includes(S.toi))}" title="${NGHIA[i] ? NGHIA[i] + ': ' : ''}${ai.map(a => a === S.toi ? 'Bạn' : ten(a)).join(', ')}">${i}${ai.length > 1 ? html`<b>${ai.length}</b>` : ''}</button>`)}</div>` : '';
  const chuDe = t => { if (!t.tl) return ''; const con = !!t.tl.cuoi && t.tl.doc[S.toi] < t.tl.cuoi; return html`<button type="button" class="cnb-cd ${con ? 'moi' : ''}" data-lam="tl"><span class="cnb-chong">${t.tl.ai.slice(0, 4).map(i => dd(i, 'be'))}</span><b>${t.tl.n} trả lời</b><small>${con ? 'Có trả lời mới' : luc(t.tl.luc) + (t.tl.luc.slice(0, 10) === homNay() ? '' : ' ' + gio(t.tl.luc))}</small></button>`; };
  const nutTin = (t, noi) => html`<div class="cnb-cong" role="group" aria-label="Thao tác với tin">${NHANH.map(i => html`<button type="button" data-icon="${i}" title="${NGHIA[i]}" aria-label="${NGHIA[i]}">${i}</button>`)}<button type="button" data-lam="icon" title="Chọn icon" aria-label="Chọn icon">${icon('nb_cuoi')}</button><button type="button" data-lam="trich" title="Trả lời, kèm đoạn trích" aria-label="Trả lời, kèm đoạn trích">${icon('nb_tl')}</button>${noi === 'cd' ? '' : html`<button type="button" data-lam="tl" title="Bàn riêng trong chủ đề" aria-label="Bàn riêng trong chủ đề">${icon('nb_chu_de')}</button>`}<button type="button" data-lam="chuyen" title="Chuyển tiếp" aria-label="Chuyển tiếp">${icon('nb_chuyen')}</button><button type="button" data-lam="them" title="Thêm" aria-label="Thêm thao tác">${icon('ba_cham')}</button></div>`;

  /* o: { lien: cùng người vừa nhắn nên bỏ ảnh, tên; het: tin cuối của cụm nên có giờ; xem: id những người đọc tới đây; tt: chữ trạng thái; noi: 'phong' | 'cd'; rieng: phòng hai người, khỏi ghi tên } */
  const TOAN_ICON = /^(\p{Extended_Pictographic}|\uFE0F|\u200D|\s){1,12}$/u;
  const tin = (t, o = {}) => {
    if (t.kieu === 'dong') return html`<div class="cnb-dong" data-tin="${t.id}"><span><b>${t.tk_id === S.toi ? 'Bạn' : ten(t.tk_id)}</b> ${t.nd} · ${gio(t.luc)}</span></div>`;
    const kem = t.chuyen ? JSON.parse(t.chuyen) : null, laNut = t.kieu === 'ht' || !!kem?.duong && laAi(t.tk_id), nut = laNut ? kem : null, ch = laNut ? null : kem, cho = t.cho, minh = t.tk_id === S.toi && t.kieu !== 'ht', mat = t.xoa || t.an;
    const chon = S.chon?.noi === (o.noi || 'phong') && !cho && !t.an, da = chon && S.chon.ids.has(t.id), to = !mat && !t.khan && !t.anh && !t.trich && !ch && TOAN_ICON.test(t.nd || ''), dai_ = !!t.nd && dai(t.nd);
    const gio_ = o.het && !cho ? html`<time class="cnb-gio" title="${ngay(t.luc)}">${gio(t.luc)}</time>` : '';
    /* Chữ, ảnh, đoạn trích cùng một tin thì nằm trong một khối */
    const bong = t.viec || ch?.phieu ? html`${t.viec ? theViec(t) : thePhieu(t, ch)}${t.anh ? anhTin(t) : ''}${gio_}` : html`<div class="cnb-bong ${t.anh && !t.nd && !t.trich && !ch && !t.khan ? 'chi-anh' : ''} ${t.anh ? 'co-anh' : ''} ${to ? 'to' : ''} ${t.lk ? 'co-lk' : ''}" title="${gio(t.luc)}">${t.khan ? html`<small class="cnb-nhan-khan">${icon('canh')}Khẩn</small>` : ''}${ch ? html`<small class="cnb-chuyen">${icon('nb_chuyen')}Chuyển tiếp từ ${ch.ten}${ch.noi ? ` · ${ch.noi}` : ''} · ${luc(ch.luc)}</small>` : ''}${t.goc_id && o.noi !== 'cd' ? html`<button type="button" class="cnb-tu-cd" data-lam="tl">${icon('nb_chu_de')}Trả lời trong một chủ đề</button>` : ''}${t.trich ? trich(t.trich) : ''}
      ${t.anh ? anhTin(t) : ''}${t.nd ? html`<div class="cnb-gon ${S.mo.has('t' + t.id) ? 'mo' : ''}" data-gon><p class="cnb-nd ${dai_ ? 'dai' : ''}">${chu(t.nd)}${t.sua ? html` <small class="cnb-sua">(đã sửa)</small>` : ''}${dai_ ? '' : gio_}</p>${dai_ ? html`<div class="cnb-chan">${nutMo('t' + t.id, 'Xem thêm')}${gio_}</div>` : ''}</div>` : gio_}${t.lk ? theLink(t.lk) : ''}</div>`;
    const than = mat ? html`<p class="cnb-xoa">${gon(t)}</p>` : html`<div class="cnb-vung ${t.icon ? 'co-icon' : ''}">${bong}${icons(t)}</div>${nut?.duong || nut?.viec ? html`${nut.kin && nut.ca?.nguoi !== S.toi ? '' : html`<button type="button" class="nut be" data-lam="mo-ht">${nut.viec ? 'Xem việc' : nut.nut || 'Mở'}</button>`}${nut.ca?.nut === 3 && nut.ca.nguoi === S.toi ? html`<button type="button" class="nut be" data-lam="khong-nhan">Trả lại việc</button>` : nut.ca?.nut && nut.ca.nguoi === S.toi ? html`<button type="button" class="nut be chinh" data-lam="nhan-viec">Tôi nhận</button>${nut.ca.nut === 1 ? html`<button type="button" class="nut be" data-lam="khong-nhan">Không nhận</button>` : ''}` : ''}` : ''}`;
    /* Ngay dưới khối tin, sát mép phải: chữ trạng thái rồi ảnh những người đã đọc tới đây, ai xem trước đứng bên trái */
    const duoi = o.xem?.length || o.tt ? html`<div class="cnb-duoi">${o.tt ? html`<button type="button" class="cnb-tt" data-lam="ai-xem">${o.tt}</button>` : ''}${o.xem?.length ? html`<button type="button" class="cnb-da-xem" data-lam="ai-xem" title="${'Đã xem: ' + o.xem.map(ten).join(', ')}" aria-label="${o.xem.length} người đã xem tới đây">${o.xem.slice(0, 4).map(i => dd(i, 'be'))}${o.xem.length > 4 ? html`<small>+${o.xem.length - 4}</small>` : ''}</button>` : ''}</div>` : '';
    return html`<div class="cnb-tin ${minh ? 'minh' : ''} ${o.lien ? 'lien' : ''} ${t.kieu === 'ht' ? 'ht' : ''} ${cho || ''} ${t.nd?.includes(`<@${S.toi}>`) || t.nd?.includes('<@all>') && t.tk_id !== S.toi ? 'nhac-toi' : ''} ${chon ? 'chon' : ''} ${da ? 'da-chon' : ''}" data-tin="${t.id}" ${cho ? '' : 'tabindex="-1"'}>${chon ? html`<input type="checkbox" class="cnb-o-chon" ${da ? 'checked' : ''} aria-label="Chọn tin này">` : ''}
      ${minh ? '' : html`<div class="cnb-trai">${o.lien ? '' : dd(t.tk_id)}</div>`}<div class="cnb-than">${o.lien || minh || o.rieng ? '' : html`<div class="cnb-ai"><b>${t.tk_id ? ten(t.tk_id) : 'CRM'}</b>${laAi(t.tk_id) || coAi(S.phong.get(t.p)) ? nhanLoai(t.tk_id) : ''}${nut?.noi ? html`<span class="cnb-nguon">${nut.noi}</span>` : ''}</div>`}
      ${than}${duoi}${o.noi === 'cd' ? '' : chuDe(t)}${cho === 'loi' ? html`<div class="cnb-hong">${icon('canh')}${t.vi || 'Chưa gửi được'}<button type="button" data-lam="gui-lai">Gửi lại</button><button type="button" data-lam="bo">Bỏ</button></div>` : ''}</div>
      ${mat || cho || S.chon || camUng() ? '' : nutTin(t, o.noi)}</div>`;
  };

  /* Tin không đổi thì dùng lại chữ đã vẽ. Việc thì luôn vẽ lại vì có hạn chạy theo giờ */
  const NHO = new WeakMap();
  const tinNho = (t, o, nay) => {
    if (t.viec || S.chon) return tin(t, o);
    const k = `${o.lien}|${o.het}|${o.noi}|${o.rieng}|${o.tt || ''}|${o.xem || ''}|${t.cho || ''}|${t.vi || ''}|${t._s || 0}|${t.tl?.doc[S.toi]}|${S.nv}|${coAi(S.phong.get(t.p))}|${S.mo.has('t' + t.id)}|${nay}`, c = NHO.get(t);
    if (c?.k === k) return c.h; const h = tin(t, o); NHO.set(t, { k, h }); return h;
  };

  /* Cả dòng tin thành [khóa, html]: vạch ngày, vạch tin chưa đọc, gom tin liền nhau của cùng người, ai đã xem tới đâu */
  const lienNhau = (a, b, noi) => !!a && !!b && a.tk_id === b.tk_id && a.kieu === 'tin' && b.kieu === 'tin' && !b.chuyen && !(b.goc_id && noi !== 'cd') && a.luc.slice(0, 10) === b.luc.slice(0, 10) && Date.parse(b.luc) - Date.parse(a.luc) < 300000;
  const dongTin = (ds, { noi = 'phong', doc = [], moiTu = 0, rieng = false } = {}) => {
    const kq = [], xemO = new Map(), kh = doc.filter(v => v[0] !== S.toi && !laAi(v[0])).sort((a, b) => (a[4] || 0) - (b[4] || 0)), nay = homNay(); let coMoi = false, ngayTruoc = '', truoc = null;
    if (!rieng) for (const [i, , , den] of kh) for (let k = ds.length - 1; k >= 0; k--) { const t = ds[k]; if (typeof t.id === 'number' && t.id <= den && t.kieu !== 'dong') { if (t.tk_id !== i) xemO.set(t.id, [...(xemO.get(t.id) || []), i]); break; } }
    const cuoiToi = ds.filter(t => t.tk_id === S.toi && t.kieu !== 'dong' && !t.xoa).at(-1);
    const vachO = moiTu ? ds.find(t => t.id > moiTu && t.tk_id !== S.toi && t.kieu !== 'dong') : null;
    ds.forEach((t, k) => {
      const d = t.luc.slice(0, 10); if (ngayTruoc !== d) { ngayTruoc = d; kq.push(['n' + d, html`<div class="cnb-ngay"><span>${ngay(t.luc)}</span></div>`]); truoc = null; }
      if (t === vachO && !coMoi) { coMoi = true; kq.push(['moi', html`<div class="cnb-vach"><span>Tin chưa đọc</span></div>`]); truoc = null; }
      const lien = lienNhau(truoc, t, noi), sau = ds[k + 1], het = !(sau && sau !== vachO && lienNhau(t, sau, noi)), xem = xemO.get(t.id);
      kq.push(['t' + (t.khoa || t.id), tinNho(t, { lien, het, noi, rieng, xem, tt: t === cuoiToi || t.cho ? trangThai(t, kh, t === cuoiToi) : '' }, nay)]); truoc = t.kieu === 'dong' ? null : t;
    });
    return kq;
  };
  /* Dòng chữ nhỏ dưới tin cuối của mình: tới đâu rồi */
  const trangThai = (t, kh, cuoi) => {
    if (t.cho) return t.cho === 'mang' ? 'Chờ mạng, có mạng là tự gửi' : t.cho === 'dang' && cuoi ? 'Đang gửi' : '';
    if (!kh.length) return ''; const xem = kh.filter(v => v[3] >= t.id).length, nhan = kh.filter(v => v[2] >= t.id).length;
    return kh.length === 1 ? xem ? 'Đã xem' : nhan ? 'Đã nhận' : 'Đã gửi' : xem === kh.length ? 'Cả nhóm đã xem' : xem ? `Đã xem ${xem}/${kh.length}` : nhan ? `Đã nhận ${nhan}/${kh.length}` : 'Đã gửi';
  };
  /* Chỉ thay dòng có đổi, để ảnh không nháy và chỗ đang cuộn đứng yên */
  const khop = (el, ds) => {
    const cu = new Map([...el.children].map(c => [c._k, c])); let o = el.firstElementChild;
    for (const [k, h] of ds) {
      const s = String(h.s ?? h); let c = cu.get(k); cu.delete(k);
      if (!c || c._s !== s) { const m = document.createElement('template'); m.innerHTML = s.trim(); const moi = m.content.firstElementChild; moi._k = k; moi._s = s; if (c) { if (o === c) o = moi; c.replaceWith(moi); } c = moi; }
      if (c === o) o = o.nextElementSibling; else el.insertBefore(c, o);
    }
    for (const c of cu.values()) c.remove();
  };

  const nhanNgoai = p => p.ngoai ? html`<i class="cnb-ngoai" title="Trong phòng có người ngoài công ty">Có người ngoài</i>` : '';
  const dongPhong = p => {
    const c = p.cuoi, tenC = !c ? '' : c.tk_id === S.toi ? 'Bạn: ' : p.kieu === 'nhom' && c.tk_id ? (laAi(c.tk_id) ? ten(c.tk_id) : ten(c.tk_id).split(' ').at(-1)) + ': ' : '', nhap = S.p === p.id ? '' : NB.L.xemNhap('p' + p.id);
    return html`<button type="button" class="cnb-p ${p.chua ? 'chua' : ''} ${p.tat ? 'tat' : ''}" data-p="${p.id}" ${S.p === p.id ? html`aria-current="true"` : ''}>${ddPhong(p)}<span class="cnb-p-ten"><b>${tenPhong(p)}${nhanNgoai(p)}</b><small>${p.nhac ? html`<i class="do">Có nhắc bạn. </i>` : nhap ? html`<i class="nhap">Nháp: </i>` : ''}${nhap && !p.nhac ? nhap.replace(/\s+/g, ' ').slice(0, 80) : c ? (c.kieu === 'dong' ? tenC.replace(': ', ' ') : tenC) + gon(c) : p.kieu === 'nhom' ? 'Chưa có tin nào' : 'Bắt đầu nhắn tin'}</small></span>
    <span class="cnb-p-phai"><time>${luc(p.cuoi_luc)}</time><span>${p.ghim ? icon('nb_ghim') : ''}${p.tat ? icon('nb_tat') : ''}${p.nhac ? html`<em class="do" title="${p.nhac} tin nhắc tên bạn">@${p.nhac > 1 ? p.nhac : ''}</em>` : ''}${p.chua ? html`<em>${p.chua > 99 ? '99+' : p.chua}</em>` : ''}</span></span></button>`;
  };
  /* Phiếu việc trong màn Việc được giao */
  const BUOC = [['Chờ nhận', 'moi'], ['Đang làm', 'dang'], ['Chờ duyệt', 'chu-y'], ['Đã xong', 'tot']];
  const phieu = v => html`<button type="button" class="cnb-the cnb-ph-the" data-mo-phieu="${v.id}"><small><span>V${v.id}${v.giao && v.giao.id !== v.ai?.id ? `, ${v.giao.ten} giao` : ''}</span><span class="tt ${BUOC[v.tt][1]}">${BUOC[v.tt][0]}</span></small><b>${v.ten}</b><span class="cnb-ph-chan">${v.ai ? chuDau(v.ai.ten, 'be', v.ai) : ''}<span>${v.ai?.id === S.toi ? 'Bạn phụ trách' : v.ai?.ten || ''}${v.phoi.some(n => n.id === S.toi) ? ', bạn phối hợp' : v.phoi.length ? `, ${v.phoi.length} người phối hợp` : ''}</span>${v.ph && v.tt < 2 ? hanPh(v.ph) : html`<time class="${v.tre ? 'tre' : ''}">${v.tt === 3 ? 'Xong ' + fmt.ngayNgan(v.xong_luc) : (v.tre ? 'Trễ hạn ' : 'Hạn ') + fmt.ngayNgan(v.han)}</time>`}</span></button>`;
  NB.V = { NHANH, phieu, NGHIA, ICON, boDau, ng, ten, dd, kia, tenDa, tenPhong, ddPhong, chu, gon, url, gio, luc, ngay, tin, theViec, hanViec, dongTin, khop, dongPhong, khungAnh, chuTrich, nhanNgoai, laAi, coAi, nhanLoai, demTv };
})();
