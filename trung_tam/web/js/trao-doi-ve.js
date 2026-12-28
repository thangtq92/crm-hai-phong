'use strict';
/* Chat nội bộ: vẽ một tin, một phòng; dữ liệu đang cầm (NB.S). Không gọi máy chủ ở tệp này */
(() => {
  const NB = App.NB;
  Object.assign(_i, {
    nb_nhom: 'M9 4L7 20M17 4l-2 16M4 9h16M3 15h16', nb_cuoi: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18M8.500 14.500a4.500 4.500 0 0 0 7 0M9 9.500v.1M15 9.500v.1', nb_chu_de: 'M4 4h16v11H9l-5 4zM8 8.500h8M8 11.500h5',
    nb_chuyen: 'M14 5l6 6-6 6M20 11H10a6 6 0 0 0-6 6v2', nb_ghim: 'M9 4h6l-1 6 3 3v2H7v-2l3-3zM12 15v6', nb_anh: 'M4 5h16v14H4zM4 16l5-5 4 4 2-2 5 5M15.500 9.500v.1', nb_a: 'M16 8v5a2.500 2.500 0 0 0 5 0v-1a9 9 0 1 0-4 7.500M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8',
    nb_gui: 'M4 12l16-8-6 16-3-7zM11 13l9-9', nb_tat: 'M6 16V11a6 6 0 0 1 9-5.200M18 11v5l2 2H8M10 21h4M4 4l16 16', nb_mat: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6',
  });
  const S = NB.S = { phong: new Map(), nguoi: new Map(), tin: new Map(), cd: new Map(), nhanh: [], ht: [], da: [], daAi: {}, mo: new Set(), toi: 0, p: 0, goc: 0 };
  const NHANH = ['👀'], NGHIA = { '👀': 'Đã xem, đã nhận' }, ICON = '👍 ❤️ 😂 😮 😢 🙏 👏 🎉 🔥 👀 💯 💪 🚀 ⭐ 👌 🤝 😍 😊 😁 😅 🤔 😴 😡 👎 ❌ ❗ ❓ ⏰ 📌 📞 📦 💰 🎁 🌸 ☕ 🍻'.split(' ');
  const boDau = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase().trim();
  const ng = i => S.nguoi.get(i) || { id: i, ten: 'Người đã xóa' }, ten = i => i ? ng(i).ten : 'CRM', dd = (i, co = '') => i ? chuDau(ng(i).ten, co, ng(i)) : html`<span class="dd cnb-may ${co}">${icon('chuong')}</span>`;
  const kia = p => p.tv.find(v => v[0] !== S.toi)?.[0] || S.toi;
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
  const anhTin = t => html`<div class="cnb-anh ${t.anh.length > 1 ? 'nhieu' : ''}">${t.anh.map(([ma, r, c], i) => { const w = Math.min(340, r, Math.round(260 * r / c)); return html`<button type="button" data-anh="${i}" aria-label="Xem ảnh ${i + 1}"><img src="${ma.startsWith('blob:') ? ma : url(ma, true)}" width="${w}" height="${Math.max(1, Math.round(w * c / r))}" alt="" loading="lazy"></button>`; })}</div>`;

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

  const icons = t => t.icon ? html`<div class="cnb-icon">${Object.entries(t.icon).map(([i, ai]) => html`<button type="button" data-icon="${i}" aria-pressed="${String(ai.includes(S.toi))}" title="${NGHIA[i] ? NGHIA[i] + ': ' : ''}${ai.map(a => a === S.toi ? 'Bạn' : ten(a)).join(', ')}">${i}<b>${ai.length}</b></button>`)}<button type="button" data-lam="icon" class="cnb-them-icon" aria-label="Thả icon">${icon('nb_cuoi')}</button></div>` : '';
  const chuDe = t => { if (!t.tl) return ''; const con = !!t.tl.cuoi && t.tl.doc[S.toi] < t.tl.cuoi; return html`<button type="button" class="cnb-cd ${con ? 'moi' : ''}" data-lam="tl"><span class="cnb-chong">${t.tl.ai.slice(0, 4).map(i => dd(i, 'be'))}</span><b>${t.tl.n} trả lời</b><small>${con ? 'Có trả lời mới' : luc(t.tl.luc) + (t.tl.luc.slice(0, 10) === homNay() ? '' : ' ' + gio(t.tl.luc))}</small></button>`; };
  const nutTin = (t, noi) => html`<div class="cnb-cong" role="group" aria-label="Thao tác với tin">${NHANH.map(i => html`<button type="button" data-icon="${i}" title="${NGHIA[i]}" aria-label="${NGHIA[i]}">${i}</button>`)}<button type="button" data-lam="icon" title="Chọn icon" aria-label="Chọn icon">${icon('nb_cuoi')}</button>${noi === 'cd' ? '' : html`<button type="button" data-lam="tl" title="Trả lời trong chủ đề" aria-label="Trả lời trong chủ đề">${icon('nb_chu_de')}</button>`}<button type="button" data-lam="chuyen" title="Chuyển tiếp" aria-label="Chuyển tiếp">${icon('nb_chuyen')}</button><button type="button" data-lam="them" title="Thêm" aria-label="Thêm thao tác">${icon('ba_cham')}</button></div>`;

  /* o: { lien: cùng người vừa nhắn nên bỏ ảnh, tên; xem: id những người đọc tới đây; tt: chữ trạng thái; noi: 'phong' | 'cd' } */
  const tin = (t, o = {}) => {
    if (t.kieu === 'dong') return html`<div class="cnb-dong" data-tin="${t.id}"><span><b>${t.tk_id === S.toi ? 'Bạn' : ten(t.tk_id)}</b> ${t.nd} · ${gio(t.luc)}</span></div>`;
    const nut = t.kieu === 'ht' && t.chuyen ? JSON.parse(t.chuyen) : null, ch = t.kieu !== 'ht' && t.chuyen ? JSON.parse(t.chuyen) : null, cho = t.cho, minh = t.tk_id === S.toi && t.kieu !== 'ht';
    const chon = S.chon?.noi === (o.noi || 'phong') && !cho && !t.an, da = chon && S.chon.ids.has(t.id);
    const than = t.xoa || t.an ? html`<p class="cnb-xoa">${gon(t)}</p>` : html`${ch?.phieu ? '' : ch ? html`<small class="cnb-chuyen">${icon('nb_chuyen')}Chuyển tiếp từ ${ch.ten}${ch.noi ? ` · ${ch.noi}` : ''} · ${luc(ch.luc)}</small>` : ''}${t.goc_id && o.noi !== 'cd' ? html`<button type="button" class="cnb-tu-cd" data-lam="tl">${icon('nb_chu_de')}Trả lời trong một chủ đề</button>` : ''}
      ${t.viec ? theViec(t) : ch?.phieu ? thePhieu(t, ch) : t.nd ? html`<div class="cnb-gon ${S.mo.has('t' + t.id) ? 'mo' : ''}" data-gon><p title="${gio(t.luc)}" class="cnb-nd ${dai(t.nd) ? 'dai' : ''} ${/^(\p{Extended_Pictographic}|\uFE0F|\u200D|\s){1,12}$/u.test(t.nd) ? 'to' : ''}">${chu(t.nd)}${t.sua ? html` <small class="cnb-sua">(đã sửa)</small>` : ''}</p>${dai(t.nd) ? nutMo('t' + t.id, 'Xem thêm') : ''}</div>` : ''}${t.anh ? anhTin(t) : ''}
      ${nut?.duong || nut?.viec ? html`<button type="button" class="nut be" data-lam="mo-ht">${nut.viec ? 'Xem việc' : nut.nut || 'Mở'}</button>` : ''}${icons(t)}`;
    return html`<div class="cnb-tin ${minh ? 'minh' : ''} ${o.lien ? 'lien' : ''} ${t.kieu === 'ht' ? 'ht' : ''} ${cho || ''} ${t.nd?.includes(`<@${S.toi}>`) || t.nd?.includes('<@all>') && t.tk_id !== S.toi ? 'nhac-toi' : ''} ${chon ? 'chon' : ''} ${da ? 'da-chon' : ''}" data-tin="${t.id}" ${cho ? '' : 'tabindex="-1"'}>${chon ? html`<input type="checkbox" class="cnb-o-chon" ${da ? 'checked' : ''} aria-label="Chọn tin này">` : ''}
      ${minh ? '' : html`<div class="cnb-trai">${o.lien ? html`<time>${gio(t.luc)}</time>` : dd(t.tk_id)}</div>`}<div class="cnb-than">${o.lien ? '' : html`<div class="cnb-ai">${minh ? '' : html`<b>${t.tk_id ? ten(t.tk_id) : 'CRM'}</b>`}${nut?.noi ? html`<span class="cnb-nguon">${nut.noi}</span>` : ''}<time title="${ngay(t.luc)}">${gio(t.luc)}</time></div>`}
      ${than}${o.noi === 'cd' ? '' : chuDe(t)}${cho === 'loi' ? html`<div class="cnb-hong">${icon('canh')}${t.vi || 'Chưa gửi được'}<button type="button" data-lam="gui-lai">Gửi lại</button><button type="button" data-lam="bo">Bỏ</button></div>` : ''}
      ${o.xem?.length ? html`<button type="button" class="cnb-da-xem" data-lam="ai-xem" title="${'Đã xem: ' + o.xem.map(ten).join(', ')}"><small>Đã xem</small>${o.xem.slice(0, 6).map(i => dd(i, 'be'))}${o.xem.length > 6 ? html`<small>+${o.xem.length - 6}</small>` : ''}</button>` : o.tt ? html`<button type="button" class="cnb-da-xem" data-lam="ai-xem"><small>${o.tt}</small></button>` : ''}</div>
      ${t.xoa || t.an || cho || S.chon || camUng() ? '' : nutTin(t, o.noi)}</div>`;
  };

  /* Cả dòng tin thành [khóa, html]: vạch ngày, vạch tin mới, gom tin liền nhau của cùng người, ai đã xem tới đâu */
  const dongTin = (ds, { noi = 'phong', doc = [], moiTu = 0 } = {}) => {
    const kq = [], xemO = new Map(); let truoc = null, coMoi = false, ngayTruoc = '';
    for (const [i, , , den] of doc) { if (i === S.toi) continue; let k = 0; for (const t of ds) if (typeof t.id === 'number' && t.id <= den && t.kieu !== 'dong') k = t.id; if (k) xemO.set(k, [...(xemO.get(k) || []), i]); }
    const cuoiToi = ds.filter(t => t.tk_id === S.toi && t.kieu !== 'dong' && !t.xoa).at(-1);
    for (const t of ds) {
      if (ngayTruoc !== t.luc.slice(0, 10)) { ngayTruoc = t.luc.slice(0, 10); kq.push(['n' + t.luc.slice(0, 10), html`<div class="cnb-ngay"><span>${ngay(t.luc)}</span></div>`]); truoc = null; }
      if (moiTu && !coMoi && t.id > moiTu && t.tk_id !== S.toi && t.kieu !== 'dong') { coMoi = true; kq.push(['moi', html`<div class="cnb-vach"><span>Tin mới</span></div>`]); truoc = null; }
      const lien = !!truoc && truoc.tk_id === t.tk_id && t.kieu === 'tin' && truoc.kieu === 'tin' && !t.chuyen && !(t.goc_id && noi !== 'cd') && Date.parse(t.luc) - Date.parse(truoc.luc) < 300000;
      const kh = doc.filter(v => v[0] !== S.toi), xem = xemO.get(t.id), nhan = kh.filter(v => v[2] >= t.id).length;
      const tt = t !== cuoiToi || xem || !kh.length ? '' : t.cho === 'dang' ? 'Đang gửi' : t.cho ? '' : kh.some(v => v[3] >= t.id) ? '' : !nhan ? 'Đã gửi' : kh.length === 1 ? 'Đã nhận' : `Đã nhận ${nhan}/${kh.length}`;
      kq.push(['t' + (t.khoa || t.id), tin(t, { lien, noi, xem, tt })]); truoc = t.kieu === 'dong' ? null : t;
    }
    return kq;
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

  const dongPhong = p => { const c = p.cuoi, tenC = !c ? '' : c.tk_id === S.toi ? 'Bạn: ' : p.kieu === 'nhom' && c.tk_id ? ten(c.tk_id).split(' ').at(-1) + ': ' : ''; return html`<button type="button" class="cnb-p ${p.chua ? 'chua' : ''} ${p.tat ? 'tat' : ''}" data-p="${p.id}" ${S.p === p.id ? html`aria-current="true"` : ''}>${ddPhong(p)}<span class="cnb-p-ten"><b>${tenPhong(p)}</b><small>${c ? (c.kieu === 'dong' ? tenC.replace(': ', ' ') : tenC) + gon(c) : p.kieu === 'nhom' ? 'Chưa có tin nào' : 'Bắt đầu nhắn tin'}</small></span>
    <span class="cnb-p-phai"><time>${luc(p.cuoi_luc)}</time><span>${p.ghim ? icon('nb_ghim') : ''}${p.tat ? icon('nb_tat') : ''}${p.nhac ? html`<em class="do">@</em>` : ''}${p.chua ? html`<em>${p.chua > 99 ? '99+' : p.chua}</em>` : ''}</span></span></button>`; };
  /* Phiếu việc trong màn Việc được giao */
  const BUOC = [['Chờ nhận', 'moi'], ['Đang làm', 'dang'], ['Chờ duyệt', 'chu-y'], ['Đã xong', 'tot']];
  const phieu = v => html`<button type="button" class="cnb-the cnb-ph-the" data-mo-phieu="${v.id}"><small><span>V${v.id}${v.giao && v.giao.id !== v.ai?.id ? `, ${v.giao.ten} giao` : ''}</span><span class="tt ${BUOC[v.tt][1]}">${BUOC[v.tt][0]}</span></small><b>${v.ten}</b><span class="cnb-ph-chan">${v.ai ? chuDau(v.ai.ten, 'be', v.ai) : ''}<span>${v.ai?.id === S.toi ? 'Bạn phụ trách' : v.ai?.ten || ''}${v.phoi.some(n => n.id === S.toi) ? ', bạn phối hợp' : v.phoi.length ? `, ${v.phoi.length} người phối hợp` : ''}</span>${v.ph && v.tt < 2 ? hanPh(v.ph) : html`<time class="${v.tre ? 'tre' : ''}">${v.tt === 3 ? 'Xong ' + fmt.ngayNgan(v.xong_luc) : (v.tre ? 'Trễ hạn ' : 'Hạn ') + fmt.ngayNgan(v.han)}</time>`}</span></button>`;
  NB.V = { NHANH, phieu, NGHIA, ICON, boDau, ng, ten, dd, kia, tenDa, tenPhong, ddPhong, chu, gon, url, gio, luc, ngay, tin, theViec, hanViec, dongTin, khop, dongPhong };
})();
