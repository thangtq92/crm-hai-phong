'use strict';
/* Sa bàn điều hành ở đầu màn Sức khỏe hệ thống. Tải khi mở màn (suc-khoe.js), vẽ bằng sa-ban-ve.js, đồng hồ và dòng sự kiện ở sa-ban-so.js.
   Mỗi chấm chạy là lượt gọi có thật của 5 giây vừa qua, phát lại: đông thì dày, trả lời lâu thì chấm đi chậm, hỏng thì đỏ. Không có lượt thì không có chấm.
   Vệt sáng nhỏ chảy đều là đường truyền đang thông. Bốn nhãn xử lý ở khoảng sàn trống là bốn bước của dữ liệu. Việc không thuộc vật nào trong phòng (lỗi phần mềm, chứng chỉ) nằm ở dải dưới hình.
   Phòng máy: mỗi dự án hai tủ ở dãy sau, ba tủ giữa là máy chủ, phía trước là bàn điều hành, tủ mạng, tủ ổ đĩa và két sao lưu.
   Một bản duy nhất, màn vẽ lại mỗi phút thì chuyển nguyên sang nên hình không bị giật. */
window.SaBan = (() => {
  const YEN = 10, DONG = 120, NHIP = 5000, bac = { nguy: 0, canh: 1, tot: 2, tat: 2 }; // dưới 10 lượt mỗi phút là đang yên
  const it = matchMedia('(prefers-reduced-motion: reduce)');
  let el, ban, ve_, so_, d = null, kiem = [], tieu = ['tot', '', ''], nut = [], datMay = null, datApi = null, oCu = 0, moc = {}, thay = false, vong = 0, hen = 0, cuoi = 0, mat = false, mo = '', gs = null, viecs = [], luot = 0;
  const chu = (n, s) => { s = String(s); if (!n) return; if (n.firstChild) { if (n.firstChild.data !== s) n.firstChild.data = s; } else n.append(s || '\u200b'); }; // chỉ đổi chữ, để phong-to.js khỏi phải quét lại màn
  const giay = ms => ms == null ? 'chưa có lượt' : `${(Math.max(10, ms) / 1000).toFixed(ms >= 1000 ? 1 : 2).replace('.', ',')} giây`;
  const cach = s => s == null ? '' : s < 60 ? 'vừa xong' : s < 3600 ? `${Math.floor(s / 60)} phút trước` : s < 172800 ? `${Math.floor(s / 3600)} giờ trước` : `${Math.floor(s / 86400)} ngày trước`;
  const tuoi = luc => luc ? Math.max(0, d.gio - luc) : null, tuChu = s => s ? Math.max(0, (new Date(d.luc) - new Date(s)) / 1000) : null;
  const byte = n => n >= 2 ** 30 ? (n / 2 ** 30).toFixed(1).replace('.', ',') + ' GB' : n >= 2 ** 20 ? fmt.so(Math.round(n / 2 ** 20)) + ' MB' : fmt.so(Math.ceil(n / 1024)) + ' KB';
  const pt = v => v == null ? '–' : `${Math.round(v)}%`;

  /* Mục kiểm nào nằm ở nút nào, để số việc ở đầu sa bàn khớp với nút đang sáng */
  const duAn = s => d.noi.find(n => n.ma !== 'trung-tam' && String(s).startsWith(n.ten + ' '))?.ma;
  const noiCua = k => /^Kết nối /.test(k.ten) ? 'api' : /^Dự án /.test(k.ten) && duAn(k.ct) ? duAn(k.ct) : /^(Sao lưu |Bản sao |Thử mở bản sao)/.test(k.ten) ? 'sao' : /^(Dữ liệu |Quyền đọc tệp)/.test(k.ten) ? 'kho' : /^(Dò mật khẩu|Gọi chức năng|Tài khoản )/.test(k.ten) ? 'nguoi'
    : /^Tốc độ /.test(k.ten) ? d.noi.find(n => 'Tốc độ ' + n.ten === k.ten && n.ma !== 'trung-tam')?.ma || 'may' : /^(CPU|RAM|Ổ đĩa|Dự án đang chạy)$/.test(k.ten) ? 'may' : 'viec'; // còn lại không phải chuyện của máy chủ, nằm ở dải dưới hình

  /* Tên mục kiểm là tên việc được kiểm (Dự án đang chạy), nên khi chưa đạt phải nói thẳng chuyện đang có */
  const CHUYEN = { 'Tài khoản Chủ hệ thống': 'Quá nhiều Chủ hệ thống', 'Dự án đang chạy': 'Có dự án không chạy', 'Bản sao để ngoài máy chủ': 'Thiếu bản sao mới ngoài máy chủ', 'Thử mở bản sao lưu': 'Bản sao lưu chưa được thử mở', 'Lần sao lưu gần nhất': 'Lần sao lưu gần nhất bị lỗi', 'Mã phần mềm': 'Mã phần mềm bị sửa', 'Bản Python': 'Bản Python sắp hết hạn', 'Quyền đọc tệp dữ liệu': 'Quyền đọc tệp dữ liệu quá rộng', 'Dò mật khẩu': 'Có dấu hiệu dò mật khẩu', 'Thử tấn công giả lập': 'Cần thử lại tấn công giả lập', 'Chứng chỉ https': 'Chứng chỉ https cần xem' };
  const chuyen = k => { const so = d.may[['CPU', 'RAM', 'Ổ đĩa'].indexOf(k.ten)]?.so; return so != null ? `${k.ten} đã dùng ${pt(so)}` : CHUYEN[k.ten] || (/^Tốc độ /.test(k.ten) ? k.ten.slice(7) + ' trả lời chậm' : /^Dữ liệu /.test(k.ten) ? k.ten + ' có lỗi' : k.ten); };
  const noiApi = () => (d.api || []).filter(h => h.noi); // máy chủ đã xếp hệ thống xấu nhất lên đầu

  /* ---------- Từ số của máy chủ ra các nút ---------- */
  const dung = () => {
    const [tt, ...da] = d.noi, max = Math.max(60, ...da.map(n => n.phut)), kho = d.noi.filter(n => n.ghi), nang = Math.max(1, ...kho.map(n => n.db || 0)), sao = kho.map(n => tuoi(n.sao)), ghi = Math.max(0, ...kho.map(n => n.ghi)), saoMoi = Math.max(0, ...kho.map(n => n.sao || 0));
    const hanSao = s => s == null ? 'nguy' : s > 30 * 3600 ? 'nguy' : s > 27 * 3600 ? 'canh' : 'tot';
    const ds = [
      { k: 'may', loai: 'may', ten: 'Máy chủ, Trung tâm', muc: tt.muc, viec: tt.chu, song: !!tt.chu, dong: d.phut ? `Xử lý ${fmt.so(d.phut)} lượt/phút${d.ms == null ? '' : ', ' + giay(d.ms)}` : 'Sẵn sàng, chưa có lượt nào', vong: d.may, phut: d.phut, byte: d.byte },
      ...da.map(n => ({ k: n.ma, loai: 'du_an', ten: n.ten, logo: n.logo, muc: n.muc, viec: n.chu, song: !!n.chu && n.muc !== 'tat', dong: n.muc === 'tat' ? '' : n.phut ? `${fmt.so(n.phut)} lượt/phút${n.ms == null || ban.clientWidth < 640 ? '' : ', ' + giay(n.ms)}` : ban.clientWidth < 640 ? 'Chưa có lượt' : 'Chưa có lượt gọi', cao: Math.min(1, n.phut / max), phut: n.phut, byte: n.byte, n })),
      { k: 'nguoi', loai: 'nguoi', ten: 'Người dùng', muc: 'tot', dong: d.nguoi == null ? 'Đang đếm' : d.nguoi ? `${fmt.so(d.nguoi)} người đang dùng` : 'Chưa có ai đang dùng', so: d.nguoi || 0, phut: d.phut, byte: d.byte },
      ...(noiApi().length ? [{ k: 'api', loai: 'api', ten: 'Kết nối API', muc: noiApi()[0].muc, viec: noiApi()[0].muc === 'tot' ? '' : `${noiApi()[0].ten}: ${noiApi()[0].chu.toLowerCase()}`, song: noiApi()[0].muc !== 'tot', he: noiApi().map(h => h.muc), dong: `${noiApi().length} hệ thống, ${cach(tuChu(noiApi().reduce((a, h) => h.luc > a ? h.luc : a, '')) ?? 0)}`, phut: 0, byte: 0 }] : []),
      { k: 'kho', loai: 'kho', ten: 'Kho dữ liệu', muc: 'tot', dong: kho.length ? `${kho.length} kho${d.chu ? ', ' + byte(kho.reduce((a, n) => a + (n.db || 0), 0)) : ''}` : 'Đang đọc', tang: kho.map(n => n.db ? n.db / nang : .4), phut: 0, byte: 0 },
      { k: 'sao', loai: 'sao', ten: 'Bản sao lưu', muc: kho.length ? sao.map(hanSao).reduce((a, m) => bac[m] < bac[a] ? m : a, 'tot') : 'tot', dong: !kho.length ? 'Đang đọc' : saoMoi ? `Mới nhất ${cach(tuoi(saoMoi))}` : 'Chưa có bản nào', tang: sao.map(hanSao), phut: 0, byte: 0 },
    ];
    /* Cảnh báo đang mở và mục kiểm chưa đạt gắn vào đúng nút. Cảnh báo là chuyện đang xảy ra nên nút có vòng báo */
    const o_ = k => ds.some(o => o.k === k) ? k : 'viec', gom = noi => { const cb = d.cb.filter(c => o_(duAn(c.tieu) || c.nut) === noi).sort((a, b) => bac[a.muc] - bac[b.muc]), km = kiem.filter(k => k.muc !== 'tot' && o_(noiCua(k)) === noi && !cb.some(c => c.tieu.startsWith(k.ten) || k.ten === 'Dự án đang chạy' && c.tieu.endsWith('đang không chạy'))).sort((a, b) => bac[a.muc] - bac[b.muc]); return [cb, km.map(k => ({ ...k, ten: chuyen(k) }))]; };
    viecs = [...ds.map(o => o.k), 'viec'].flatMap(k => { const [cb, km] = gom(k); return [...cb.map(c => ({ muc: c.muc, ten: c.tieu, mo: c.mo })), ...km]; }).sort((a, b) => bac[a.muc] - bac[b.muc]);
    for (const o of ds) {
      const [cb, km] = gom(o.k); o.kiem = km; o.cb = cb; for (const x of [...cb, ...km]) if (bac[x.muc] < bac[o.muc] || o.muc === 'tat') { if (o.muc !== 'tat') o.muc = x.muc; }
      if (!o.viec) { const x = cb[0]?.tieu.replace(/ máy chủ (đang|đã) dùng \d+%$/, ' đang cao') || km[0]?.ten; if (x) o.viec = x; /* đủ các mục đã có ở dải dưới hình */ }
      o.goi = !mat && (o.muc === 'nguy' || o.muc === 'canh' && (o.song || cb.length > 0)); if (mat) { o.muc = 'tat'; o.goi = false; o.viec = ''; }
    }
    return ds;
  };

  /* ---------- Đặt nhãn cạnh đúng vật trong phòng máy, đẩy nhau ra nếu chạm ---------- */
  const xep = () => {
    const c = $('canvas', ban), W = c.clientWidth, H = c.clientHeight; if (!W || !nut.length) return;
    const canh = nut.slice(1).map(o => ({ tu: o.k === 'sao' ? 'kho' : 'may', den: o.k, muc: mat || o.muc === 'tat' ? 'tat' : o.goi ? o.muc : 'tot', nguoc: o.k === 'nguoi' || o.k === 'api', tinh: Math.min(10, Math.ceil(o.phut / 12)) }));
    ban.style.setProperty('--s', Math.max(1, Math.min(1.6, W / 1150)).toFixed(3)); ve_.dat({ nut, canh, vong: d.vong, mat }); if (gs?.[0] !== W || gs?.[1] !== H) { gs = [W, H]; ve_.co(W, H); }
    if (!ve_.sanSang()) return; ban.classList.add('xong');
    /* Ba hàng: dự án trên nóc tủ, máy chủ ở giữa, hàng trước. Cùng hàng thì đẩy ngang cho khỏi đè nhau */
    const nhan = nut.map(o => { const e = $(`[data-k="${o.k}"]`, ban), v = ve_.nhan(o); return e && v && { e, x: v[0], y: v[1], w: e.offsetWidth + 5, h: e.offsetHeight, hang: o.loai === 'du_an' ? 0 : o.k === 'may' ? 1 : 2 }; }).filter(Boolean);
    /* Nhãn xử lý: đặt giữa đúng chỗ trên đường truyền, cùng hàng thì cũng đẩy ngang */
    const xl = $$('[data-xl]', ban).map(e => { const v = ve_.the(e.dataset.xl); return v && { e, x: v[0], y: v[1], w: e.offsetWidth + 6 }; }).filter(Boolean); for (const y of new Set(xl.map(n => n.y))) { const ds = xl.filter(n => n.y === y).sort((p, q) => p.x - q.x); let b = 3; for (const n of ds) { n.x = Math.max(n.x, b + n.w / 2); b = n.x + n.w / 2; } b = W - 3; for (const n of ds.reverse()) { n.x = Math.min(n.x, b - n.w / 2); b = n.x - n.w / 2; n.e.style.left = n.x + 'px'; n.e.style.top = y + 'px'; } }
    for (const hang of [0, 1, 2]) {
      const ds = nhan.filter(n => n.hang === hang).sort((p, q) => p.x - q.x); let bien = 3; for (const n of ds) { n.x = Math.max(n.x, bien + n.w / 2); bien = n.x + n.w / 2; } bien = W - 3; for (const n of [...ds].reverse()) { n.x = Math.min(n.x, bien - n.w / 2); bien = n.x - n.w / 2; }
      const y = Math.max(...ds.map(n => n.y)), cao = Math.max(...ds.map(n => n.h)); for (const n of ds) { n.e.style.left = n.x + 'px'; n.e.style.top = (hang ? Math.min(H - cao - 5, y + 4) : y - n.h - 6) + 'px'; }
    }
  };

  /* ---------- Bốn bước xử lý, mỗi bước một con số thật. Kết nối API lần lượt nói từng hệ thống ---------- */
  const buocXl = () => {
    const kho = d.noi.filter(n => n.ghi), g_ = kho.reduce((a, n) => !a || n.ghi > a.ghi ? n : a, null), h = noiApi()[luot % Math.max(1, noiApi().length)], hep = ban.clientWidth < 640, du = kho.filter(n => (tuoi(n.sao) ?? 1e9) < 27 * 3600).length, m = k => nut.find(o => o.k === k)?.muc;
    return [['nguoi', 'khach', 'Nhận yêu cầu', d.phut ? `${fmt.so(d.phut)} lượt/phút` : hep ? 'Đang chờ' : 'Đang chờ lượt mới', d.phut > 0], ...(h ? [['api', 'lap', 'Đồng bộ', hep || !h.luc || h.ten.length > 12 ? h.ten : `${h.ten}, ${cach(tuChu(h.luc))}`, tuChu(h.luc) != null && tuChu(h.luc) < 300]] : []),
      ['kho', 'kho', 'Ghi dữ liệu', g_ ? hep ? cach(tuoi(g_.ghi)) : `${g_.ten}, ${cach(tuoi(g_.ghi))}` : 'Đang đọc', !!g_ && tuoi(g_.ghi) < 60], ['sao', 'khoa', 'Sao lưu', kho.length ? `${du}/${kho.length} ${hep ? 'bản mới' : 'kho có bản mới'}` : 'Đang đọc', false]].map(x => [...x, mat ? 'tat' : m(x[0]) || 'tot']);
  };
  const veXl = () => {
    const ds = buocXl(), h = $('.sb-xl-ds', ban), khoa = ds.map(x => x[0]).join(); if (h.dataset.khoa !== khoa) { h.dataset.khoa = khoa; ve(h, ds.map(([k, i, t]) => html`<button type="button" data-xl="${k}"><i>${icon(i)}</i><b>${t}</b><small class="so"> </small><u></u></button>`)); gs = null; }
    for (const [k, , , so, chay_, muc] of ds) { const e = $(`[data-xl="${k}"]`, h), lop = `sb-xl ${muc}${chay_ && !mat ? ' chay' : ''}`; if (e.className !== lop) e.className = lop; chu($('small', e), mat ? 'Chưa rõ' : so); }
  };
  /* Việc cần xem: một hàng dưới hình, bấm vào hiện cách xử lý. Hết việc thì ẩn */
  const veViec = () => {
    const h = $('.sb-viec', el), khoa = viecs.map(v => v.muc + v.ten).join('|'); h.hidden = !viecs.length; if (h.dataset.khoa === khoa) return; h.dataset.khoa = khoa;
    ve(h, html`<b>${icon('canh')}Cần xem</b>${viecs.map(v => html`<button type="button" class="${v.muc}" data-viec>${v.ten}</button>`)}`);
  };
  /* Con số vừa phát sinh bay lên ở đúng nút: chỉ khi có việc thật */
  const bay = (k, t, tre = 0, muc = 'tot') => { const h = $('.sb-bay-ds', ban), p = !it.matches && !document.hidden && h.childElementCount < 12 && ve_.bay(k); if (!p) return; const e = Object.assign(document.createElement('span'), { className: `sb-bay ${muc}`, textContent: t }); e.style.cssText = `left:${p[0]}px;top:${p[1]}px;animation-delay:${tre}ms`; e.onanimationend = () => e.remove(); h.append(e); };

  /* ---------- Chữ trên sa bàn ---------- */
  const veChu = () => {
    const khoa = nut.map(o => o.k).join();
    if (ban.dataset.khoa !== khoa) {
      ban.dataset.khoa = khoa; ve($('.sb-nhan-ds', ban), nut.map(o => html`<button type="button" class="sb-nhan" data-k="${o.k}"><b>${o.logo ? html`<img src="${o.logo}" alt="">` : ''}<span>${o.ten}</span></b><small class="so">${o.dong || ' '}</small><em>${o.viec || ' '}</em></button>`)); gs = null;
    }
    for (const o of nut) { const e = $(`[data-k="${o.k}"]`, ban); e.className = `sb-nhan ${o.muc}${o.k === mo ? ' chon' : ''}`; chu($('small', e), mat ? 'Chưa rõ' : o.dong); $('small', e).hidden = !mat && (!o.dong || !!o.viec && !['kho', 'sao'].includes(o.k)); /* có chuyện thì chỉ nói chuyện đó cho gọn, số vẫn ở thẻ khi bấm vào */ chu($('em', e), !o.viec ? '' : ['kho', 'sao', 'nguoi'].includes(o.k) || ban.clientWidth < 640 && o.k !== 'may' ? o.muc === 'nguy' ? 'Cần xử lý' : 'Nên xem' : o.viec); /* câu đủ đã có ở dải dưới hình */ $('em', e).hidden = !o.viec; }
    const dem = d.phut, nhip = mat ? 'Mất kết nối' : dem < YEN ? 'Đang yên' : dem < DONG ? 'Hoạt động đều' : 'Đang đông', n = $('.sb-nhip', ban);
    n.className = `sb-nhip ${mat ? 'nguy' : dem < YEN ? 'yen' : 'chay'}`; so_.so($('b', n), mat ? null : dem); chu($('span', n), nhip);
    const h = $('.sb-dau', ban), m = mat ? 'tat' : tieu[0]; if (h.dataset.m !== m) { h.dataset.m = m; h.className = `sb-dau ${m}`; ve($('i', h), icon(m === 'tot' ? 'xong' : 'canh')); }
    veXl(); veViec();
    chu($('h2', h), mat ? 'Mất kết nối với máy chủ' : tieu[1]); chu($('p', h), mat ? `Số trên sa bàn dừng lúc ${d.luc.slice(11, 16)}` : tieu[2]);
  };

  /* ---------- Bấm vào nút: số của nút và đường sang nơi xử lý ---------- */
  const veThe = () => {
    const e = $('.sb-the', el), o = mo === 'viec' ? { k: 'viec', ten: 'Việc cần xem', cb: [], kiem: viecs } : nut.find(x => x.k === mo); e.hidden = !o; if (!o) return;
    const n = o.n, tt = d.noi[0], kho = d.noi.filter(x => x.ghi), chan = d.vong.reduce((a, r) => a + r[2], 0), dong = {
      viec: [],
      may: [['CPU', pt(d.may[0].so)], ['RAM', pt(d.may[1].so)], ['Ổ đĩa', pt(d.may[2].so)], ['Trung tâm trả lời', giay(tt.ms)], ['Mọi nơi, một phút qua', `${fmt.so(d.phut)} lượt`], ['Đã gửi đi', byte(d.byte) + ' trong một phút']],
      nguoi: [['Đang dùng', d.nguoi == null ? 'Đang đếm' : `${d.nguoi} người`], ...d.noi.filter(x => x.nguoi).map(x => [x.ten, `${x.nguoi} người`]), ['Bị từ chối, 5 phút qua', `${fmt.so(chan)} lượt`]],
      api: noiApi().map(h => [h.ten, h.muc === 'tot' ? cach(tuChu(h.luc)) || 'Chưa có lượt nào' : h.chu]),
      kho: kho.map(x => [x.ten, `${x.db ? byte(x.db) + ', ' : ''}ghi ${cach(tuoi(x.ghi))}`]), sao: kho.map(x => [x.ten, x.sao ? `${cach(tuoi(x.sao))}${x.sao_byte ? ', ' + byte(x.sao_byte) : ''}` : 'Chưa có bản nào']),
    }[o.k] || [['Một phút qua', `${fmt.so(n.phut)} lượt`], ['Năm phút qua', `${fmt.so(n.nam)} lượt`], ['Thường trả lời', giay(n.ms)], ['Lượt hỏng, một phút qua', fmt.so(n.hong)], ['Đang dùng', `${n.nguoi} người`], ['Đã gửi đi', byte(n.byte) + ' trong một phút']];
    const sang = { viec: [['', 'Xem các mục đã kiểm', 'du_lieu'], ...(d.chu ? [['#so-loi', 'Mở Sổ lỗi']] : [])], may: [['', 'Xem máy chủ', 'may']], nguoi: d.chu ? [['#nhat-ky', 'Xem ai đang dùng']] : [], api: [['', 'Xem từng kết nối', 'api']], kho: d.chu ? [['', 'Xem chỗ đã dùng', 'nang']] : [], sao: [['', 'Xem các mục đã kiểm', 'du_lieu']] }[o.k] || (d.chu ? [['#du-an', 'Mở mục Dự án'], [`/${o.k}/`, `Vào ${o.ten}`], ...(n.hong ? [['#so-loi', 'Mở Sổ lỗi']] : [])] : []);
    const viec = [...o.cb.map(c => ({ muc: c.muc, ten: c.tieu, lam: `Từ ${c.mo.slice(11, 16)} ${fmt.ngayNgan(c.mo)}` })), ...o.kiem.map(k => ({ ...k, lam: k.lam || k.ct || (k.mo ? `Từ ${k.mo.slice(11, 16)} ${fmt.ngayNgan(k.mo)}` : '') }))].slice(0, o.k === 'viec' ? 12 : 4);
    ve(e, html`<header><h3>${o.ten}</h3><button type="button" class="nut-icon" data-dong-the aria-label="Đóng">${icon('dong')}</button></header><dl>${dong.map(([a, b]) => html`<div><dt>${a}</dt><dd class="so">${b}</dd></div>`)}</dl>
      ${viec.length ? html`<ul>${viec.map(v => html`<li class="${v.muc}"><b>${v.ten}</b><small>${v.lam}</small>${v.man ? html`<a href="#${v.man}">Mở</a>` : ''}</li>`)}</ul>` : ''}${sang.length ? html`<footer>${sang.map(([h, t, toi]) => h ? html`<a class="nut be" href="${h}">${t}</a>` : html`<button type="button" class="nut be" data-toi="${toi}">${t}</button>`)}</footer>` : ''}`);
  };
  const chon = k => { mo = mo === k ? '' : k; veChu(); veThe(); };

  /* ---------- Nhận số mới: chia lượt của từng ô 5 giây thành chấm, rải đều trong 5 giây tới ---------- */
  const tha = () => {
    const nay = performance.now(), dau = d.o - 2; let k = 1;
    const o = d.noi.map(n => n.o.map((r, i) => ({ r, i: dau + i })).filter(x => oCu && x.i > oCu)), tong = o.flat().reduce((a, x) => a + x.r[0], 0);
    if (it.matches || !tong && !oCu) { oCu = d.o; return; }
    k = Math.max(1, Math.ceil(tong / 60)); $('[data-chuthich]', el).hidden = false; chu($('[data-chuthich]', el), k > 1 ? `Mỗi chấm to là ${k} lượt gọi thật` : 'Mỗi chấm to là một lượt gọi thật');
    o.forEach((ds, j) => { const n = d.noi[j]; for (const { r } of ds) {
      const so = Math.ceil(r[0] / k), ms = r[4] ? r[5] / r[4] : 40, lau = 1300 + 1100 * Math.log10(1 + ms / 30), co_ = 3.5 + Math.min(2.4, Math.log2(1 + r[3] / r[0] / 4000) / 2.5), hong = Math.ceil(r[1] / k);
      for (let i = 0; i < so; i++) { const luc = nay + (i + (j * .37) % 1) / so * NHIP, c = { muc: i < hong ? 'nguy' : ms > d.cham ? 'canh' : 'tot', co: co_, lau }; ve_.tha('nguoi', { ...c, dau: luc, nguoc: true }); if (n.ma !== 'trung-tam') ve_.tha(n.ma, { ...c, dau: luc + lau }); }
      const xau = r[1]; if (r[0]) bay(n.ma === 'trung-tam' ? 'may' : n.ma, xau ? `${fmt.so(xau)} lượt hỏng` : `+${fmt.so(r[0])} lượt`, 1400 + j * 350, xau ? 'nguy' : 'tot');
    } });
    oCu = d.o;
    /* Kho vừa ghi, vừa có bản sao, vừa lấy đơn POS: mỗi lần thật thả một loạt nhỏ */
    const moi = (khoa, v, f) => { if (v && moc[khoa] && moc[khoa] !== v) f(); moc[khoa] = v || moc[khoa]; }, loat = (den, so, them) => { for (let i = 0; i < so; i++) ve_.tha(den, { muc: 'tot', co: 4.2, lau: 1600, dau: nay + i * 260, ...them }); };
    for (const n of d.noi) { moi('g' + n.ma, n.ghi, () => { loat('kho', 2, { dau: nay + 300 + d.noi.indexOf(n) * 500 }); bay('kho', `Lưu ${n.ten}`, 1800 + d.noi.indexOf(n) * 600); }); moi('s' + n.ma, n.sao, () => { loat('sao', 6); bay('sao', `Bản sao ${n.ten}`, 1800); }); } 
    /* Mỗi hệ thống bên ngoài: số lượt CRM vừa gọi thêm, hỏng thì đỏ */
    for (const h of noiApi()) { const them = h.tong - (moc['a' + h.ma] ?? h.tong), xau = h.hong > (moc['x' + h.ma] ?? h.hong); moc['a' + h.ma] = h.tong; moc['x' + h.ma] = h.hong; if (them > 0) loat('api', Math.min(6, them), { nguoc: true, muc: xau ? 'nguy' : 'tot' }); if (them > 0) bay('api', `${h.ten} +${fmt.so(them)}`, 200 + noiApi().indexOf(h) * 500, xau ? 'nguy' : 'tot'); }
  };
  const lai = () => { if (!d) return; nut = dung(); veChu(); xep(); so_.dat(d, mat); if (!mat) { datMay?.(d.may); datApi?.(d); } if (mo && !$('.sb-the:hover, .sb-the:focus-within', el)) veThe(); if (!vong) khungTinh(); };
  const hoi = async () => {
    clearTimeout(hen); if (!hienRa()) return;
    try { const moi = await api._goi('/tt/api/suc-khoe/nhip'); mat = false; d = moi; luot++; lai(); tha(); chay(); } catch (e) { if (e.ma === 401) return; if (!mat && d) { mat = true; lai(); } }
    clearTimeout(hen); hen = setTimeout(hoi, mat || mangYeu() ? 15000 : d?.nguoi == null ? 1200 : NHIP);
  };

  /* ---------- Vòng vẽ: có chấm chạy thì 30 hình mỗi giây, chỉ có đèn nháy thì 5 hình, khuất hay ẩn thẻ thì dừng hẳn ---------- */
  const hienRa = () => el?.isConnected && !document.hidden && thay;
  const khungTinh = () => { ve_.khung(performance.now(), it.matches); };
  const buoc = t => { vong = 0; if (!hienRa() || it.matches) return; if (t - cuoi > (ve_.dangChay() ? 31 : 190)) { cuoi = t; ve_.khung(t, false); } vong = requestAnimationFrame(buoc); };
  const chay = () => { if (!vong && hienRa()) { if (it.matches) khungTinh(); else vong = requestAnimationFrame(buoc); } };
  const day = () => { if (!hienRa()) return; chay(); if (Date.now() - (d ? d.gio * 1000 : 0) > NHIP - 500) hoi(); else { clearTimeout(hen); hen = setTimeout(hoi, NHIP); } };

  const tao = () => {
    el = document.createElement('section'); el.className = 'sb'; el.dataset.khongPhong = ''; el.setAttribute('aria-label', 'Sa bàn điều hành');
    ve(el, html`<div class="sb-ban"><canvas class="sb-tinh" aria-hidden="true"></canvas><div class="sb-quang" aria-hidden="true"></div><canvas class="sb-dong" aria-hidden="true"></canvas><div class="sb-dau"><i></i><div><h2></h2><p></p></div></div><p class="sb-nhip" title="Lượt gọi trong một phút qua, không tính ảnh và tệp giao diện"><b class="so"></b><small>lượt mỗi phút</small><span></span></p>
      <div class="sb-nhan-ds"></div><div class="sb-xl-ds"></div><div class="sb-bay-ds" aria-hidden="true"></div></div><div class="sb-viec" hidden></div><p class="sb-chu"><span data-chuthich hidden></span><span>Vệt nhỏ chảy đều là đường truyền đang thông</span><span>Chấm đi chậm là trả lời lâu</span><span>Ba tủ giữa: CPU, RAM, ổ đĩa</span><span>Màn lớn: lượt gọi 5 phút qua</span></p><div class="sb-phai"></div><aside class="sb-the" hidden></aside>`);
    ban = $('.sb-ban', el); ve_ = SaBanVe($('.sb-dong', el), $('.sb-tinh', el), $('.sb-quang', el), ok => { ban.classList.toggle('co-nen', ok); ban.classList.toggle('hong', !ok); if (d) { xep(); if (!vong) khungTinh(); } }); so_ = SaBanSo($('.sb-phai', el), { chu, giay, cach, it });
    on(el, 'click', '[data-k]', b => chon(b.dataset.k)); const o_ = e => { const r = $('canvas', ban).getBoundingClientRect(); return e.target === ban || e.target.matches('.sb-nhan-ds, .sb-xl-ds') ? ve_.trung(e.clientX - r.left, e.clientY - r.top) : ''; }; ban.addEventListener('click', e => { const k = o_(e); if (k) chon(k); }); ban.addEventListener('pointermove', e => { ban.style.cursor = o_(e) ? 'pointer' : ''; }); on(el, 'click', '[data-xl]', b => chon(b.dataset.xl)); on(el, 'click', '[data-viec]', () => chon('viec')); on(el, 'click', '[data-dong-the]', () => chon(mo));
    on(el, 'click', '[data-toi]', b => { const e = $(`[data-sk-noi="${b.dataset.toi}"]`); if (!e) return; const g = e.closest('details'); if (g) g.open = true; e.scrollIntoView({ behavior: it.matches ? 'auto' : 'smooth', block: 'center' }); });
    new IntersectionObserver(ds => { thay = ds.at(-1).isIntersecting; day(); }).observe(ban); new ResizeObserver(() => { if (d) { xep(); if (!vong) khungTinh(); } else if (ban.clientWidth) ve_.co(ban.clientWidth, ban.clientHeight); }).observe(ban); /* chưa có số vẫn hiện phòng trước */
    document.addEventListener('visibilitychange', day); it.addEventListener('change', () => { cancelAnimationFrame(vong); vong = 0; if (d) { xep(); chay(); } });
  };
  return {
    /* Đặt sa bàn vào host. x = {kiem: các mục kiểm, tieu: [mức, câu chính, câu phụ], may: hàm nhận CPU, RAM, ổ đĩa mỗi lần có số mới, api: hàm nhận cả nhịp để vẽ khung kết nối} */
    /* Gọi ngay khi mở màn, trong lúc chờ số của cả màn: hỏi nhịp sớm để có đủ cùng lúc */
    som() { if (!el) tao(); if (!d) api._goi('/tt/api/suc-khoe/nhip').then(r => { if (!d) { d = r; lai(); } }, () => { }); },
    gan(host, x) { if (!el) tao(); kiem = x.kiem; tieu = x.tieu; datMay = x.may; datApi = x.api; host.append(el); if (d) lai(); setTimeout(() => { thay = ban.getBoundingClientRect().bottom > 0 && ban.getBoundingClientRect().top < innerHeight; day(); if (!thay && d && Date.now() - d.gio * 1000 > 30000) api._goi('/tt/api/suc-khoe/nhip').then(r => { d = r; lai(); }, () => { }); /* hình đang gập: vẫn lấy số mới một lần cho khung kết nối, máy chủ */ }, 50); },
    soDo: () => { const s = ve_.sd, m = [...s.mau].sort((a, b) => a - b); return { khung: s.khung, tb: s.tong / s.khung, p95: m[Math.floor(m.length * .95)], max: s.max, nac: ve_.nac(), dangChay: !!vong }; },
  };
})();
