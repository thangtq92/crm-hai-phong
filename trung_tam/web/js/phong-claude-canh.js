'use strict';
/* Cảnh phòng máy của màn Phòng Claude (phong-claude.js gọi). Dùng chung ảnh, bộ vẽ và kiểu dáng với Sức khỏe hệ thống: sa-ban-ve.js, sa-ban-so.js, sa-ban.css.
   Nghĩa của từng vật: dãy tủ sau là các phiên Claude, mỗi hàng đèn một luồng; bàn máy là yêu cầu của chủ dự án; khối giữa là Claude; tủ mạng là phần kiểm; tủ ổ đĩa là phần ghép; két là bản đang chạy; trạm gần nhất là máy chủ CRM, số của Sức khỏe hệ thống.
   Đường nào đang có việc thì mới sáng. Phần Claude báo về mà đã cũ thì tắt hết, phần lấy từ CRM (yêu cầu, bản đang chạy) vẫn giữ. */
const PC_BUOC = [['doc', 'Đọc'], ['viet', 'Viết'], ['kiem', 'Kiểm'], ['day', 'Gửi lên'], ['soat', 'Soát'], ['ghep', 'Ghép']], PC_KHAC = { ghep: 'Đã ghép', xong: 'Xong', loi: 'Đang hỏng', cho: 'Đang chờ' };
const PC_TEN = { ...Object.fromEntries(PC_BUOC), ...PC_KHAC }, PC_XONG = b => b === 'ghep' || b === 'xong';
/* Luồng đang chạy thật: bước chưa xong và phiên của nó còn báo về. Trả hàm để gọi cho từng luồng */
const pcDangChay = d => { const song = new Set(d.phien.filter(p => p.tt === 'chay').map(p => p.ma)); return l => !d.cu && !(l.buoc in PC_KHAC) && song.has(l.phien); };
const pcGiay = (luc, moc) => moc ? Math.max(0, (new Date(luc) - new Date(moc)) / 1000) : null;
const pcCach = s => s == null ? '' : s < 60 ? 'vừa xong' : s < 3600 ? `${Math.floor(s / 60)} phút trước` : s < 172800 ? `${Math.floor(s / 3600)} giờ trước` : `${Math.floor(s / 86400)} ngày trước`;
/* Giờ Claude báo lần cuối: trong ngày thì chỉ ghi giờ */
const pcLuc = (d, l) => l.slice(0, 10) === d.luc.slice(0, 10) ? l.slice(11, 16) : fmt.gio(l);
const pcIm = d => !d.bao_luc ? 'Claude chưa báo gì về' : d.cu ? `Claude chưa báo về từ ${pcLuc(d, d.bao_luc)}` : '';

/* bam(viec, giá trị): 'phien' | 'buoc' | 'tat_ca' | 'may_chu' | 'cho'. Bấm một vật hay biển thì mở hộp sự vụ ở phong-claude-hop.js */
const pcCanh = (host, bam) => {
  const it = matchMedia('(prefers-reduced-motion: reduce)'), chu = (n, s) => { s = String(s); if (n && n.textContent !== s) n.textContent = s; };
  const el = document.createElement('section'); el.className = 'sb pc-sb'; el.dataset.khongPhong = ''; el.dataset.phongCa = ''; el.setAttribute('aria-label', 'Phòng làm việc của Claude');
  ve(el, html`<div class="sb-ban co-ai"><canvas class="sb-tinh" aria-hidden="true"></canvas><div class="sb-quang" aria-hidden="true"></div><canvas class="sb-dong" aria-hidden="true"></canvas><div class="sb-dau" role="status"><i></i><div><h2></h2><p></p></div></div><p class="sb-nhip"><b class="so"></b><small>luồng đang chạy</small><span></span></p>
    <div class="sb-nhan-ds"></div><div class="sb-xl-ds"></div><div class="sb-bay-ds" aria-hidden="true"></div></div><div class="sb-viec" hidden></div>
    <p class="sb-chu"><span>Đường sáng là đang có việc đi qua</span><span>Mỗi hàng đèn trên tủ là một luồng</span><span>Ba tủ giữa: đang viết, đang kiểm, đã xong</span><span>Màn lớn: nhịp việc 24 giờ qua</span></p><div class="sb-phai"></div>`);
  host.append(el);
  const ban = $('.sb-ban', el); let d = null, nut = [], mat = false, vong = 0, cuoi = 0, thay = false, daCo = null, co_ = '';
  const ve_ = SaBanVe($('.sb-dong', el), $('.sb-tinh', el), $('.sb-quang', el), ok => { ban.classList.toggle('co-nen', ok); ban.classList.toggle('hong', !ok); if (d) xep(); });
  const so_ = SaBanSo($('.sb-phai', el), { chu, cach: pcCach, it, giay: String, o: [['chay', 'Đang chạy'], ['xong', 'Xong 24 giờ'], ['dat', 'Kiểm đạt'], ['cho', 'Chờ bạn']] }); ve_.canh(SaBanCanh.nay()); SaBanCanh.gan(ban, ve_.canh);

  const hop = pcHop(ban, () => ({ d, mat }), bam);

  /* ---------- Từ số máy chủ ra các vật trong phòng ---------- */
  const dung = () => {
    const im = !!pcIm(d), hep = ban.clientWidth < 640, c = d.chang, s = d.may_chu, y = c.yeu_cau, g = c.golive, L = d.luong, la = pcDangChay(d), chay = im ? [] : L.filter(la), dem = b => chay.filter(l => l.buoc === b).length;
    /* Biển không có việc đang chạy thì hiện số của 24 giờ qua, không để trống */
    const B = (m, k) => d.bien[m].find(x => x.k === k)?.so, H24 = (n, chu) => n == null ? 'Chưa có tin' : hep ? `${n} / 24 giờ` : `${fmt.so(n)} ${chu} trong 24 giờ`, choKiem = B('api', 'cho_kiem'), choLen = B('kho', 'cho_len');
    const toi = hep ? 3 : 7, ds = [...d.phien].sort((a, b) => b.chay - a.chay || (b.luc || '').localeCompare(a.luc || '')), dau = ds.length > toi ? ds.slice(0, toi - 1) : ds, ngan = hep || ban.clientWidth / Math.min(toi, ds.length || 1) < 180, con = ds.slice(dau.length);
    const tu = (ma, ten, ps) => {
      const cua = L.filter(l => ps.some(p => p.ma === l.phien)), n = ps.reduce((a, p) => a + p.chay, 0), x = ps.reduce((a, p) => a + p.xong, 0), hong = cua.some(l => l.buoc === 'loi') || ps.some(p => p.tt === 'loi');
      const MAU = l => la(l) ? 'tot' : { loi: 'nguy', cho: 'canh', xong: 'xanh', ghep: 'xanh' }[l.buoc] || 'tat', BAC = { tot: 0, nguy: 1, canh: 2, xanh: 3, tat: 4 };
      return { k: 'p-' + ma, loai: 'du_an', ten, muc: im ? 'tat' : hong ? 'nguy' : 'tot', goi: !im && hong, phut: im ? 0 : n, sang: n > 0 || hong, den: im ? [] : cua.map(MAU).sort((a, b) => BAC[a] - BAC[b]), dong: ngan ? `${n} chạy, ${x} xong` : `${n} đang chạy, ${x} xong` };
    };
    const tang = { yen: ['tot', 'tot', 'tot'], dang_len: ['tot', 'canh', 'canh'], cho_duyet: ['canh', 'canh', 'canh'], vuong: ['nguy', 'nguy', 'nguy'] }[g.tt] || ['tot'], mGo = { cho_duyet: 'canh', vuong: 'nguy' }[g.tt] || 'tot';
    const t = d.tom, tong = Math.max(1, L.length), kHong = !im && c.kiem.hong > 0, kDang = im ? 0 : c.kiem.dang || dem('kiem'), ghep = im ? 0 : dem('soat'), vuaGhep = !im && d.vua.some(v => v.kieu === 'ghep' && pcGiay(d.luc, v.luc) < 900);
    return [
      { k: 'may', loai: 'may', ten: 'Claude', muc: im ? 'tat' : 'tot', phut: im ? 0 : t.dang_lam, dong: im ? 'Chưa có tin mới' : t.dang_lam ? `${fmt.so(t.dang_lam)} luồng đang chạy` : 'Đang nghỉ', vong: [dem('doc') + dem('viet'), dem('kiem') + dem('day'), L.filter(l => PC_XONG(l.buoc)).length].map(n => ({ so: im ? 0 : n / tong * 100, muc: 'tot' })) },
      ...dau.map(p => tu(p.ma, p.ten, [p])), ...(con.length ? [tu('', `${con.length} phiên khác`, con)] : []),
      { k: 'nguoi', loai: 'nguoi', ten: hep ? 'Yêu cầu' : 'Yêu cầu của bạn', muc: 'tot', so: y.moi + y.duyet, phut: y.gap, sang: y.moi + y.duyet > 0, dong: y.moi || y.duyet ? hep ? `${y.moi} mới` : `${y.moi} mới, ${y.duyet} đã duyệt` : 'Không còn việc chờ', xl: ['chep', 'Nhận việc', y.gap ? `${y.gap} việc gấp` : y.moi + y.duyet ? `${y.moi + y.duyet} việc đang chờ` : H24(B('nguoi', 'nhan'), 'việc')] },
      { k: 'api', loai: 'api', ten: hep ? 'Kiểm' : 'Kiểm trên GitHub', muc: im ? 'tat' : kHong ? 'nguy' : 'tot', goi: kHong, sang: kDang > 0 || kHong, phut: kDang * 12, he: [...Array(Math.min(2, c.kiem.hong)).fill('nguy'), ...Array(Math.min(2, kDang)).fill('canh'), ...Array(Math.min(4, c.kiem.dat)).fill('tot')].slice(0, 6), dong: im ? 'Chưa có tin mới' : hep ? `${c.kiem.dat} đạt` : `${c.kiem.dat} đạt, ${c.kiem.hong} hỏng`, xl: ['xong', 'Kiểm', !im && kHong ? `${c.kiem.hong} lần hỏng` : !im && kDang ? `${kDang} đang kiểm` : choKiem ? hep ? `${choKiem} chờ kiểm` : `${choKiem} lần sửa chờ kiểm` : H24(B('api', 'lan'), 'lần')] },
      { k: 'kho', loai: 'kho', ten: 'Ghép mã', muc: im ? 'tat' : 'tot', sang: ghep > 0 || vuaGhep, phut: ghep * 12, dong: im ? 'Chưa có tin mới' : c.ghep.ban ? hep ? `Bản ${c.ghep.ban}` : `${c.ghep.so} phần, bản ${c.ghep.ban}` : `${c.ghep.so} phần`, xl: ['hop', 'Ghép', ghep ? hep ? `${ghep} đang soát` : `${ghep} phần đang soát` : choLen ? hep ? `${choLen} chờ lên` : `${choLen} lần sửa chờ lên` : H24(B('kho', 'moi'), 'phần')] },
      { k: 'sao', loai: 'sao', ten: 'Golive', muc: mGo, goi: mGo !== 'tot', sang: g.tt !== 'yen', phut: g.tt === 'dang_len' ? 60 : 12, tang, dong: g.ban ? `Bản ${g.ban}${hep ? '' : ' đang chạy'}` : 'Chưa rõ bản', viec: g.tt === 'cho_duyet' ? `${g.cho ? `Bản ${g.cho} ` : ''}chờ duyệt` : g.tt === 'vuong' ? 'Đang vướng' : '', xl: ['len', hep ? 'Lên trang' : 'Lên trang chính', { cho_duyet: hep ? '1 chờ duyệt' : '1 bản chờ duyệt', dang_len: `Đang lên${g.cho ? ` bản ${g.cho}` : ''}`, vuong: 'Chưa lên được' }[g.tt] || H24(B('sao', 'ngay'), 'bản')] },
      ...(s ? [{ k: 'ai', loai: 'ai', ten: hep ? 'Máy chủ' : 'Máy chủ CRM', muc: s.muc, goi: s.canh_bao > 0, sang: s.phut > 0, phut: s.phut, den: s.noi, dong: `${fmt.so(s.phut)} lượt/phút${s.nguoi == null ? '' : `, ${s.nguoi} người dùng`}`, viec: s.canh_bao ? `${s.canh_bao} cảnh báo` : '', man: [['Lượt', fmt.so(s.phut), 'tot'], ['Người', String(s.nguoi ?? '–'), 'xanh'], ['Báo', String(s.canh_bao), 'nguy']] }] : []),
    ].map(o => mat ? { ...o, muc: 'tat', goi: false, viec: '' } : o);
  };
  /* Câu ở góc trái: [mức, câu chính, câu phụ] */
  const ketLuan = () => {
    const t = d.tom, im = pcIm(d), lam = t.dang_lam ? `Claude đang làm ${fmt.so(t.dang_lam)} việc` : 'Claude đang nghỉ';
    if (mat) return ['tat', 'Mất kết nối với máy chủ', `Số trên hình dừng lúc ${d.luc.slice(11, 16)}`];
    if (t.cho_ban) return ['canh', `${fmt.so(t.cho_ban)} việc chờ bạn ${d.chang.golive.cho || d.chang.yeu_cau.moi ? 'duyệt' : 'trả lời'}`, im || lam];
    if (im) return ['tat', im, d.bao_luc ? 'Hình chỉ sáng lại khi có tin mới' : 'Cần tạo khóa để Claude báo việc'];
    return t.hong ? ['canh', lam, `${t.hong} việc đang hỏng, Claude đang xử lý`] : ['tot', lam, t.xong ? `${fmt.so(t.xong)} việc xong trong 24 giờ` : 'Không có việc nào chờ bạn'];
  };

  const xep = () => {
    const W = ban.clientWidth, H = $('canvas', ban).clientHeight; if (!W || !nut.length) return;
    const canh = nut.slice(1).map(o => ({ tu: o.k === 'sao' ? 'kho' : 'may', den: o.k, muc: mat || o.muc === 'tat' || !o.sang ? 'tat' : o.goi ? o.muc : 'tot', nguoc: o.k === 'nguoi', tinh: Math.min(10, Math.ceil(o.phut / (o.loai === 'du_an' ? 1 : 12))) }));
    ban.style.setProperty('--s', Math.max(1, Math.min(1.6, W / 1150)).toFixed(3)); ban.style.setProperty('--tu', Math.floor((W - 12) / Math.max(1, nut.filter(o => o.loai === 'du_an').length) - 6) + 'px');
    ve_.dat({ nut, canh, vong: d.nhip.map(n => [n, 0]), mat }); const c = W + 'x' + H; if (c !== co_) { co_ = c; ve_.co(W, H); }
    if (!ve_.sanSang()) return; ban.classList.add('xong'); SaBanXep(ban, nut, ve_); if (!vong) ve_.khung(performance.now(), it.matches);
  };
  const veChu = () => {
    const khoa = nut.map(o => o.k).join();
    if (ban.dataset.khoa !== khoa) {
      ban.dataset.khoa = khoa; ve($('.sb-nhan-ds', ban), nut.map(o => html`<button type="button" class="sb-nhan" data-k="${o.k}" ${o.k === 'ai' ? '' : html`aria-haspopup="dialog"`}><b><span></span></b><small class="so"></small><em></em></button>`));
      ve($('.sb-xl-ds', ban), nut.filter(o => o.xl).map(o => html`<button type="button" data-xl="${o.k}" aria-haspopup="dialog"><i>${icon(o.xl[0])}</i><b></b><small class="so"></small><u></u></button>`));
    }
    for (const o of nut) {
      const e = $(`[data-k="${CSS.escape(o.k)}"]`, ban), x = o.xl && $(`[data-xl="${o.k}"]`, ban); e.className = `sb-nhan ${o.muc}${o.loai === 'du_an' ? ' pc-tu' : ''}`; chu($('b span', e), o.ten); chu($('small', e), mat ? 'Chưa rõ' : o.dong); chu($('em', e), o.viec || ''); $('em', e).hidden = !o.viec;
      if (x) { x.className = `sb-xl ${o.muc}${o.sang && o.muc !== 'tat' ? ' chay' : ''}`; chu($('b', x), o.xl[1]); chu($('small', x), mat ? 'Chưa rõ' : o.xl[2]); }
    }
    hop.lai();
    const [m, a, b] = ketLuan(), h = $('.sb-dau', ban), t = d.tom, im = mat || !!pcIm(d), n = $('.sb-nhip', ban), k = d.chang.kiem, soKiem = k.dat + k.hong;
    if (h.dataset.m !== m) { h.dataset.m = m; h.className = `sb-dau ${m}`; ve($('i', h), icon({ tot: 'xong', tat: 'dong_ho' }[m] || 'canh')); } chu($('h2', h), a); chu($('p', h), b);
    n.className = `sb-nhip ${im || !t.dang_lam ? 'yen' : 'chay'}`; so_.so($('b', n), im ? null : t.dang_lam); chu($('span', n), im ? 'Chưa có tin mới' : t.phien ? `${t.phien} phiên đang mở` : 'Không có phiên nào mở');
    /* Bốn đồng hồ: kim là phần trên tổng, không có tổng thì để trống */
    const chay = L => L ? t.dang_lam / L * 100 : 0, O = { chay: [im ? null : t.dang_lam, chay(d.chang.lam.luong), im ? 'Chưa có tin mới' : `trong ${fmt.so(d.chang.lam.luong)} luồng`, 'tot'], xong: [im && !t.xong ? null : t.xong, d.luong.length ? Math.min(100, t.xong / Math.max(t.xong + t.dang_lam + t.hong, 1) * 100) : 0, t.hong ? `${t.hong} đang hỏng` : im ? 'Chưa có tin mới' : 'không hỏng', 'tot'],
      dat: [soKiem ? k.dat / soKiem * 100 : null, soKiem ? k.dat / soKiem * 100 : 0, soKiem ? `${fmt.so(k.dat)} trên ${fmt.so(soKiem)} lần` : 'Chưa kiểm lần nào', k.hong ? 'canh' : 'tot'], cho: [t.cho_ban, t.cho_ban ? 100 : 0, t.cho_ban ? 'bấm để xem' : 'không phải làm gì', t.cho_ban ? 'canh' : 'tot'] };
    for (const [ma, [so, ty, c, muc]] of Object.entries(O)) { const e = $(`[data-dh="${ma}"]`, el), an = mat || so == null; e.className = `sb-dh ${an ? 'yen' : muc}`; $('.kim', e).style.strokeDasharray = `${an ? 0 : ty} 200`; so_.so($('b', e), an ? null : so, ma === 'dat' ? x => Math.round(x) + '%' : undefined); chu($('small', e), mat ? 'Chưa rõ' : c); }
    const ten = Object.fromEntries(d.phien.map(p => [p.ma, p.ten])), MUC = { loi: 'nguy', golive: 'tot', ghep: 'tot' }, NOI = { yeu_cau: 'Yêu cầu của bạn', golive: 'Trang chính', kiem: 'Kiểm', ghep: 'Ghép mã' };
    so_.tinMoi(d.vua.map(v => ({ luc: v.luc, chu: v.chu, noi: ten[v.phien] || NOI[v.kieu] || '', loai: v.kieu, muc: MUC[v.kieu] })), d.luc, true, 'Chưa có việc nào vừa diễn ra', { yeu_cau: 'chep', viet: 'sua', kiem: 'xong', ghep: 'hop', golive: 'len', loi: 'canh' });
    const v = $('.sb-viec', el), kv = JSON.stringify(d.can_xem); v.hidden = !d.can_xem.length; if (v.dataset.khoa !== kv) { v.dataset.khoa = kv; ve(v, html`<b>${icon('canh')}Cần xem</b>${d.can_xem.map((x, i) => html`<button type="button" class="${x.muc === 'do' ? 'nguy' : 'canh'}" data-cx="${i}">${x.chu}</button>`)}`); }
  };
  /* Việc mới từ lần hỏi trước: thả chấm sáng trên đúng đường, chữ bay lên ở đúng vật. Không có việc mới thì không có chấm */
  const tha = () => {
    const khoa = v => v.luc + v.kieu + v.chu, cu = daCo; daCo = new Set(d.vua.map(khoa)); if (!cu || it.matches || document.hidden) return;
    const CHO = { yeu_cau: ['nguoi', 'Việc mới'], kiem: ['api', 'Kiểm xong'], ghep: ['kho', 'Ghép xong'], golive: ['sao', 'Bản mới'] }, nay = performance.now();
    d.vua.filter(v => !cu.has(khoa(v))).slice(0, 8).forEach((v, i) => {
      const [k, t] = CHO[v.kieu] || ['p-' + v.phien, v.kieu === 'loi' ? 'Có việc hỏng' : 'Xong một bước'], muc = v.kieu === 'loi' ? 'nguy' : 'tot'; if (!nut.some(o => o.k === k && o.muc !== 'tat')) return;
      for (let j = 0; j < 3; j++) ve_.tha(k, { muc, co: 4.4, lau: 1700, dau: nay + i * 600 + j * 240, nguoc: k === 'nguoi' });
      const p = ve_.bay(k); if (!p) return; const e = Object.assign(document.createElement('span'), { className: `sb-bay ${muc}`, textContent: t }); e.style.cssText = `left:${p[0]}px;top:${p[1]}px;animation-delay:${900 + i * 600}ms`; e.onanimationend = () => e.remove(); $('.sb-bay-ds', ban).append(e);
    });
  };

  /* ---------- Vòng vẽ: khuất hoặc ẩn thẻ thì dừng hẳn ---------- */
  const hien = () => el.isConnected && !document.hidden && thay && !it.matches && d;
  const buoc = t => { vong = 0; if (!hien()) return; if (t - cuoi > (ve_.dangChay() ? 31 : 190)) { cuoi = t; ve_.khung(t, false); } vong = requestAnimationFrame(buoc); };
  const chay = () => { if (!vong && hien()) vong = requestAnimationFrame(buoc); };
  new IntersectionObserver(ds => { thay = ds.at(-1).isIntersecting; chay(); }).observe(ban);
  new ResizeObserver(() => { if (d) { nut = dung(); veChu(); xep(); } else if (ban.clientWidth) ve_.co(ban.clientWidth, $('canvas', ban).clientHeight); }).observe(ban);

  on(el, 'click', '[data-k], [data-xl]', b => hop.mo(b.dataset.k || b.dataset.xl, b)); on(el, 'click', '[data-cx]', b => { const x = d.can_xem[+b.dataset.cx], u = x?.dich || ''; if (u === '#phong-claude') return bam('buoc', x.muc === 'do' ? 'loi' : 'cho'); if (/^(#|\/(?![/\\]))/.test(u)) u[0] === '#' ? location.hash = u : App.roi(u); });
  on(el, 'click', '[data-dh]', b => ({ chay: () => bam('buoc', 'chay'), xong: () => bam('buoc', 'xong'), dat: () => bam('buoc', 'kiem'), cho: () => bam('cho') })[b.dataset.dh]());
  const o_ = e => { const r = $('canvas', ban).getBoundingClientRect(); return e.target === ban || e.target.matches('.sb-nhan-ds, .sb-xl-ds') ? ve_.trung(e.clientX - r.left, e.clientY - r.top) : ''; };
  ban.addEventListener('click', e => { const k = o_(e); if (k) hop.mo(k); });
  /* Ngón tay chạm thì mở hộp luôn, chỉ chuột mới có thông số nhanh */
  ban.addEventListener('pointermove', e => { const b = e.target.closest('[data-k], [data-xl]'), k = b ? b.dataset.k || b.dataset.xl : o_(e); ban.style.cursor = k ? 'pointer' : ''; if (e.pointerType !== 'touch') k ? hop.ro(k, b) : hop.an(); });
  return { dat(moi, mat_ = false) { d = moi; mat = mat_; nut = dung(); veChu(); xep(); if (!mat) tha(); chay(); }, chay };
};
