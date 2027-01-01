'use strict';
/* Trợ lý chuyên môn: một lượt. Trên là sơ đồ luồng sống, dưới là nội dung của ô đang chọn. Tự hỏi lại mỗi 2,5 giây khi còn chạy, chỉ vẽ phần đổi.
   Tc.veLuot(khối, mã), Tc.dongLuot(), Tc.quyet(lượt, đạt?, sau) hỏi rồi gửi quyết định, Tc.noiDung(khối, r, v, ô) vẽ nội dung một ô, Tc.canhBao(r) các dòng cảnh báo. */
(() => {
  let M = null, hen = 0;
  const maBuoc = b => b.id ?? b.k, tatCa = n => [n.lam, ...n.kiem, n.chot, n.may, n.duyet], xong = b => Tc.ttBuoc(b.tt) === 'xong';
  /* Bước cổng chép tay đang tới lượt người dùng dán */
  Tc.choTay = b => { if (!M?.r || !['chep', 'phien'].includes(b.cong) || ['xong', 'bo'].includes(Tc.ttBuoc(b.tt))) return false; const n = Tc.nutCua(M.r, M.r.vong.at(-1)); return b.k === 'lam' || (b.k === 'chot' ? n.kiem.every(xong) : xong(n.lam)); };
  const nang = r => (r.vong.at(-1)?.buoc || []).flatMap(b => b.kiem?.loi || []).filter(x => x.muc === 'nang').length;
  Tc.canhBao = r => {
    const v = r.vong.at(-1), m = v?.may, lech = [r.lech, r.luot.lech].find(x => Array.isArray(x) && x.length) || (r.luot.lech ? [''] : []), ra = [];
    if (lech.length) ra.push(['vang', html`<b>Hai bên kiểm chưa thống nhất.</b> ${lech.map(Tc.chuCua).filter(Boolean).join('. ') || 'Một bên cho đạt, một bên chưa. Đọc cả hai bản kiểm trước khi duyệt.'}`]);
    if (m?.can_xn) ra.push(['vang', html`Còn <b>${m.can_xn}</b> chỗ gắn thẻ Cần xác nhận. Điền số thật trước khi dùng.`]);
    if (Tc.so(m?.tu_cam)) ra.push(['do', html`Còn từ cấm trong bản chốt: <b>${m.tu_cam.map(Tc.chuCua).join(', ')}</b>.`]);
    if (Tc.so(m?.so_la)) ra.push(['vang', html`Con số không có trong bối cảnh hay đầu vào: <b>${m.so_la.map(Tc.chuCua).join(', ')}</b>.`]);
    return ra;
  };

  /* ---------- Quyết định của người duyệt ---------- */
  Tc.quyet = async (r, dat, sau) => {
    const l = r.luot, canh = Tc.canhBao(r), gui = async (gop_y, ve) => { await Tc.post('/luot/duyet', { id: l.id, dat, gop_y, vong: l.vong, dau: l.dau, ...(ve ? { ve } : {}) }); await sau(dat); };
    if (dat && r.chuoi?.bai && !await App.hoi(`Duyệt luôn bài của bước ${r.chuoi.bai.ten}?`, { nut: 'Duyệt đạt', giaiThich: 'Đây là cổng cuối của chuỗi. Bài ở mục Bài sẽ thành nháp phía trên được ghi là bạn duyệt và vào Lịch nội dung dạng nháp.' })) return false;
    if (dat) { if (canh.length && !await App.hoi('Vẫn duyệt đạt?', { nut: 'Duyệt đạt', giaiThich: `Bài này còn ${canh.length} cảnh báo chưa xử lý. Bạn chịu trách nhiệm về bản được duyệt.` })) return false; return App.lam(null, () => gui(''), 'Đã duyệt đạt'); }
    let ok = false; const mau = ['Sai số liệu, xem lại nguồn', 'Giọng chưa đúng', 'Dài quá, rút gọn', 'Thiếu lời kêu gọi'];
    await new Promise(x => App.modal({ tieuDe: 'Trả lại để làm vòng mới', rong: 'nho', nut: 'Trả lại, chạy vòng mới', than: html`<div class="luoi mot">${o('Cần sửa gì', html`<textarea name="gop_y" rows="4" maxlength="4000" placeholder="Nói rõ chỗ nào, muốn thành thế nào"></textarea>`, { bat: true, goi: 'Người làm đọc lời này trước khi viết lại. Các vòng cũ vẫn giữ.' })}${r.chuoi?.tra ? o('Làm lại từ đâu', chon('ve', [['bai', `Làm lại từ bước ${r.chuoi.tra}, rồi tự soát lại`], ['buoc', 'Chỉ soát lại, giữ nguyên bản đang có']], 'bai')) : ''}<div class="tc-mau">${mau.map(m => html`<button type="button" data-gy="${m}">${m}</button>`)}</div></div>`,
      mo: d => { on(d, 'click', '[data-gy]', b => { const t = $('[name=gop_y]', d); t.value = (t.value.trim() ? t.value.trim() + '\n' : '') + b.dataset.gy; t.dispatchEvent(new Event('input', { bubbles: true })); t.focus(); }); d.addEventListener('close', () => x()); },
      luu: async f => { if (!f.gop_y) throw new Error('Ghi rõ cần sửa gì để vòng sau không lặp lại lỗi cũ'); await gui(f.gop_y, f.ve); ok = true; App.toast('Đã trả lại, vòng mới bắt đầu chạy'); } }));
    return ok;
  };

  /* ---------- Nội dung của một ô ---------- */
  const dsLoi = ds => html`<ol class="tc-loi">${ds.map((x, i) => html`<li><button type="button" data-loi-so="${i}" class="${x.muc}"><span>${Tc.chip(x.muc === 'nang' ? 'Nặng' : x.muc === 'nhe' ? 'Nhẹ' : x.muc, x.muc === 'nang' ? 'do' : 'vang')}<b>${x.ly_do}</b></span>${x.cho ? html`<q>${x.cho}</q>` : ''}${x.sua ? html`<small>${icon('sua')}${x.sua}</small>` : ''}</button></li>`)}</ol>`;
  const baiSoi = (el, md, ds, dau) => {
    ve(el, html`<div class="tc-doi"><div class="tc-loi-khung">${dau}${ds.length ? dsLoi(ds) : html`<p class="nhac">${icon('xong')}<span>Không ghi lỗi nào.</span></p>`}</div><div class="tc-bai" data-bai>${TcChu.md(md)}</div></div>`);
    const bai = $('[data-bai]', el);
    ds.forEach((x, i) => { if (!x.cho || !TcChu.to(bai, x.cho, { lop: x.muc === 'nang' ? 'nang' : '', data: { loiTo: i }, ghi: x.ly_do })) $(`[data-loi-so="${i}"]`, el)?.classList.add('khong'); });
    el._loi = i => {
      const m = $$(`[data-loi-to="${i}"]`, bai); $$('.dang', el).forEach(x => x.classList.remove('dang')); $(`[data-loi-so="${i}"]`, el)?.classList.add('dang');
      if (!m.length) return App.toast('Không tìm thấy đúng câu này trong bài, có thể người kiểm đã diễn đạt lại'); m.forEach(x => x.classList.add('dang'));
      m[0].scrollIntoView({ block: 'center', behavior: document.documentElement.classList.contains('nhe') ? 'auto' : 'smooth' }); m[0].focus({ preventScroll: true });
    };
  };
  const dangLam = (b, l) => html`<div class="tc-dang-lam"><p><b>${Tc.buoc(b.k)[1]}</b> ${Tc.ttBuoc(b.tt) === 'dang' ? html`đang chạy trên ${Tc.tenCong(b.cong)}, ${Tc.dongHo(b)}` : Tc.dangChay(l) ? 'đang chờ bước trước xong' : 'chưa chạy'}</p>${Tc.ttBuoc(b.tt) === 'dang' ? html`<small class="mo">Thường mất một đến vài phút. Bạn cứ làm việc khác, xong CRM báo ở chuông.</small>` : ''}<div class="tc-dong-cho" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div></div>`;
  const chepTay = (b, ca) => html`${ca ? html`<label class="kiem"><input type="checkbox" data-ca-goi><span>Làm cả gói một lần: nhanh hơn, nhưng một AI vừa viết vừa tự kiểm</span></label>` : ''}<ol><li><b>Chép lệnh</b><small>Dán vào AI bạn đang dùng, mở cuộc trò chuyện mới để không lẫn việc khác.</small><button type="button" class="nut chinh" data-chep-lenh="${maBuoc(b)}">${icon('chep')}Chép lệnh</button></li><li><b>Dán kết quả về</b><small>Dán nguyên phần AI trả lời, không cắt bớt.</small><textarea data-dan rows="8" maxlength="120000" aria-label="Kết quả của AI" placeholder="Dán kết quả vào đây"></textarea><button type="button" class="nut" data-gui-dan="${maBuoc(b)}">Gửi kết quả</button></li></ol>`;
  /* Đã nối Claude thì gửi thẳng là chính, chép tay gập lại */
  const tay = (r, b, ca) => html`<div class="tc-tay">${Tc.guiTt(r, b)}${r.gui?.noi ? html`<details class="tc-chep-gap"><summary>Chép tay sang AI khác${icon('xuong')}</summary>${chepTay(b, ca)}</details>` : chepTay(b, ca)}</div>`;
  /* phu: { khac: true } xem so sánh nháp và bản chốt */
  Tc.noiDung = (el, r, v, k, phu = {}) => {
    const n = Tc.nutCua(r, v), b = tatCa(n).find(x => x.k === k) || n.chot, l = r.luot, t = Tc.ttBuoc(b.tt); el._loi = null;
    if (k === 'duyet') return ve(el, html`<div class="tc-ket">${v.gop_y ? html`<p class="nhac">${icon('chat')}<span>Vòng này làm lại theo góp ý: ${v.gop_y}</span></p>` : ''}${b.tra ? html`<p class="nhac vang">${icon('lui')}<span>Đã trả lại${b.gop_y ? `: ${b.gop_y}` : ''}</span></p>` : l.tt === 'dat' ? html`<p class="nhac">${icon('xong')}<span>Đã duyệt đạt${l.xong ? ` lúc ${fmt.gio(l.xong)}` : ''}. Dùng các nút phía trên để đưa bài đi.</span></p>` : l.tt === 'cho_duyet' ? html`<p>${r.quyen.duyet ? 'Đọc bản chốt và hai bản kiểm, rồi bấm Đạt hoặc Trả lại ở phía trên.' : 'Bài đang chờ người có quyền duyệt xem.'}</p>` : l.tt === 'qua' ? html`<p>Máy soát không thấy lỗi nên cho sang bước sau. Chưa có người duyệt bản này, nên chưa đưa đi đâu được.</p>` : html`<p class="mo">Tới lượt người duyệt khi máy soi xong. AI không tự duyệt.</p>`}</div>`);
    if (k === 'may') return b.may ? baiSoi(el, n.chot.md, [...(b.may.tu_cam || []).map(x => ({ muc: 'nang', cho: Tc.chuCua(x), ly_do: 'Từ cấm còn sót' })), ...(b.may.so_la || []).map(x => ({ muc: 'nhe', cho: Tc.chuCua(x), ly_do: 'Con số không có trong bối cảnh hay đầu vào' }))], b.may.can_xn ? html`<p class="nhac vang">${icon('canh')}<span>${b.may.can_xn} thẻ Cần xác nhận, đã tô vàng trong bài.</span></p>` : '') : ve(el, dangLam(b, l));
    if (t === 'hong') return ve(el, html`<div class="tc-hong"><p class="nhac ${b.thu_luc ? 'vang' : 'do'}">${icon(b.thu_luc ? 'dong_ho' : 'canh')}<span><b>${Tc.buoc(k)[1]} ${b.thu_luc ? 'đang chờ thử lại' : 'bị hỏng'}.</b> ${b.loi || 'AI không trả lời được.'}</span></p>${r.quyen.chay_lai && v === r.vong.at(-1) ? html`<button type="button" class="nut chinh" data-chay-lai="${maBuoc(b)}">${icon('lap')}Chạy lại bước này</button>` : ''}</div>`);
    if (t !== 'xong') return ve(el, v === r.vong.at(-1) && Tc.dangChay(l) && Tc.choTay(b) ? tay(r, b, k === 'lam') : dangLam(b, l));
    if (b.kiem) { const g = b.kiem; return baiSoi(el, n.lam.md, [...(g.loi || [])].sort((x, y) => (y.muc === 'nang') - (x.muc === 'nang')), html`<div class="tc-ket-kiem">${Tc.diem(g.diem, { to: true, nang: (g.loi || []).some(x => x.muc === 'nang') })}<div><b>${g.dat ? 'Cho đạt' : 'Chưa đạt'}</b><small>${Tc.so(g.loi)} lỗi, ngưỡng đạt ${Tc.nguong()} điểm và không lỗi nặng</small></div></div>${g.nhan_xet ? html`<p class="tc-nx">${g.nhan_xet}</p>` : ''}`); }
    if (k === 'chot') { const s = TcChu.khac(n.lam.md, b.md); return ve(el, html`<div class="tc-chuyen"><div class="tab" role="group" aria-label="Cách xem"><button type="button" data-khac="0" aria-pressed="${String(!phu.khac)}">Bản chốt</button><button type="button" data-khac="1" aria-pressed="${String(!!phu.khac)}">So với bản nháp</button></div><small class="mo">${s.doi ? `Đổi ${s.doi} đoạn sau khi kiểm` : 'Giữ nguyên bản nháp'}</small></div>${phu.khac ? html`<div class="tc-bai">${s.html}</div>` : html`<div class="tc-bai">${TcChu.md(b.md)}</div>`}${b.sua_gi ? html`<details class="tc-sua-gi" ${phu.khac ? 'open' : ''}><summary>${icon('sua')}<b>Đã sửa gì, chưa sửa gì vì sao</b>${icon('xuong')}</summary>${TcChu.md(b.sua_gi)}</details>` : ''}`); }
    ve(el, html`<div class="tc-bai">${TcChu.md(b.md)}</div>`);
  };
  /* Nút dùng chung trong vùng nội dung: tô lỗi, chép lệnh, dán, chạy lại. lai() tải lại lượt */
  Tc.ganNoiDung = (goc, ma, lai) => {
    const noi = x => x.closest('[data-nd]'), buocHay = (b, m) => $('[data-ca-goi]', noi(b))?.checked ? { buoc: 'het' } : { buoc: m };
    on(goc, 'click', '[data-loi-so]', b => noi(b)._loi?.(b.dataset.loiSo));
    const veLoi = m => { const b = $(`[data-loi-so="${m.dataset.loiTo}"]`, noi(m)); $$('.dang', noi(m)).forEach(x => x.classList.remove('dang')); m.classList.add('dang'); b.classList.add('dang'); b.focus({ preventScroll: true }); b.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); };
    on(goc, 'click', '[data-loi-to]', veLoi); on(goc, 'keydown', '[data-loi-to]', (m, e) => { if (e.key === 'Enter') { e.preventDefault(); veLoi(m); } });
    on(goc, 'click', '[data-chep-lenh]', b => App.lam(b, async () => { const { chu } = await Tc.get('/lenh', { id: ma(), ...buocHay(b, b.dataset.chepLenh) }); await App.chep(chu, 'Đã chép lệnh. Dán vào AI rồi mang kết quả về đây'); }));
    on(goc, 'click', '[data-gui-dan]', b => { const t = $('[data-dan]', noi(b)); if (!t.value.trim()) { t.focus(); return App.toast('Dán kết quả của AI vào ô trước', 'loi'); } App.lam(b, async () => { await Tc.post('/dan', { id: ma(), ...buocHay(b, b.dataset.guiDan), chu: t.value }); t.value = ''; await lai(); }, 'Đã nhận kết quả'); });
    on(goc, 'click', '[data-gui-claude]', b => App.lam(b, async () => { await Tc.post('/luot/gui', { id: ma() }); await lai(); }, 'Đang gửi sang Claude'));
    on(goc, 'click', '[data-toi-cong]', () => Tc.sangTab('cong'));
    on(goc, 'click', '[data-chay-lai]', b => App.lam(b, async () => { await Tc.post('/luot/chay-lai', { id: ma(), ...(b.dataset.chayLai ? { buoc: b.dataset.chayLai } : {}) }); await lai(); }, 'Đang chạy lại'));
  };

  /* ---------- Đưa kết quả đi ---------- */
  const chotMd = r => r.vong.at(-1).buoc.find(b => b.k === 'chot')?.md || '';
  Tc.nutDua = r => r.luot.tt === 'dat' ? html`<button type="button" class="nut chinh" data-dua="lich">${icon('lich')}Đưa vào Lịch nội dung</button><button type="button" class="nut" data-dua="tri_thuc">${icon('kho')}Lưu Kho tri thức</button>` : '';
  const dua = (b, r) => App.lam(b, async () => { const { link } = await Tc.post('/luot/dua', { id: r.luot.id, noi: b.dataset.dua }); App.toast(b.dataset.dua === 'lich' ? 'Đã tạo bài nháp trong Lịch nội dung' : 'Đã lưu vào Kho tri thức', 'ok', { nut: link ? [['Mở xem', () => { location.hash = link.slice(link.indexOf('#')); }]] : [], lau: 7000 }); });

  /* ---------- Cả màn ---------- */
  const tuChon = (r, v) => { const n = Tc.nutCua(r, v), l = r.luot; if (['cho_duyet', 'nop', 'dat', 'qua', 'tra_lai'].includes(l.tt) || v !== r.vong.at(-1)) return 'chot'; const ds = [n.lam, ...n.kiem, n.chot]; return (ds.find(b => Tc.ttBuoc(b.tt) === 'hong') || ds.find(b => Tc.ttBuoc(b.tt) === 'dang') || ds.find(b => Tc.ttBuoc(b.tt) !== 'xong') || n.chot).k; };
  const dauMuc = () => {
    const { r } = M, l = r.luot, ch = chotMd(r), c = l.tt === 'cho_duyet' && r.quyen.duyet;
    return html`<div class="tc-dau"><button type="button" class="nut-icon" data-ve-ds aria-label="Về danh sách">${icon('trai')}</button><div><h2>${l.de || l.ten_skill}</h2><p>${Tc.nhanTt(l)}<span>${[l.ten_skill, l.ten_nguoi, fmt.gio(l.tao), l.usd ? Tc.usd(l.usd) : ''].filter(Boolean).join(', ')}</span></p></div>
      <div class="nhom-nut">${c ? html`<button type="button" class="nut" data-quyet="0">${icon('lui')}Trả lại</button><button type="button" class="nut chinh" data-quyet="1">${icon('xong')}Đạt</button>` : Tc.nutDua(r)}${ch ? html`<button type="button" class="nut-icon" data-chep-bai title="Chép bản chốt" aria-label="Chép bản chốt">${icon('chep')}</button>` : ''}<button type="button" class="nut-icon" data-them-viec aria-label="Thao tác khác">${icon('ba_cham')}</button></div></div>${Tc.chuoiSang(r)}
      ${r.vong.length > 1 ? html`<div class="tab tc-vong" role="group" aria-label="Vòng">${r.vong.map(v => html`<button type="button" data-vong="${v.so}" aria-pressed="${String(v.so === M.vong)}">Vòng ${v.so}</button>`)}</div>` : ''}`;
  };
  const xem = () => {
    const { r, el } = M, v = r.vong.find(x => x.so === M.vong) || r.vong.at(-1); M.vong = v.so; if (!M.tay) M.nut = tuChon(r, v);
    veEm($('[data-dau]', el), dauMuc()); veEm($('[data-so]', el), Tc.soDo(r, v, M.nut)); veEm($('[data-chuoi]', el), Tc.chuoiThe(r));
    const canh = v === r.vong.at(-1) && ['cho_duyet', 'dat'].includes(r.luot.tt) ? Tc.canhBao(r) : []; veEm($('[data-canh]', el), html`${v.gop_y ? html`<p class="nhac">${icon('chat')}<span><b>${v.khach ? 'Khách góp ý, chưa ai trong dự án xác nhận' : v.so > 1 ? 'Góp ý vòng trước' : 'Sửa theo góp ý'}:</b> ${v.gop_y}</span></p>` : ''}${canh.map(([m, c]) => html`<p class="nhac ${m}">${icon('canh')}<span>${c}</span></p>`)}`);
    const tat = Tc.nutCua(r, v), b = tatCa(tat).find(x => x.k === M.nut) || tat.chot, dau = JSON.stringify([M.vong, M.nut, M.khac, b.tt, b.md?.length, b.loi, b.kiem, b.may, r.luot.tt, Tc.choTay(b), b.k === 'chot' || tat.lam.md?.length, r.gui && [r.gui.noi, r.gui.tt, r.gui.song, !!r.gui.nhan, r.gui.cau, r.gui.link]]);
    if (dau !== M.dau) { const doi = M.dau && M.nut !== M.cu; M.dau = dau; M.cu = M.nut; const nd = $('[data-nd]', el); $('[data-nd-ten]', el).textContent = Tc.buoc(b.k)[1]; Tc.noiDung(nd, r, v, M.nut, { khac: M.khac }); if (doi) { nd.classList.remove('tc-hien'); void nd.offsetWidth; nd.classList.add('tc-hien'); } }
  };
  const tai = async () => {
    const m = M; if (!m) return; const cu = m.r && new Map(m.r.vong.at(-1).buoc.map(b => [b.k, Tc.ttBuoc(b.tt)])), r = await Tc.get('/luot/mot', { id: m.id }); if (M !== m || m.r && !m.el.isConnected) return; /* lần đầu, mở thẳng bằng link: khung chưa gắn vào trang vẫn phải vẽ */
    const moi = m.r && r.vong.length > m.r.vong.length, doiTt = m.r && m.r.luot.tt !== r.luot.tt; m.r = r; if (moi) { m.vong = 0; m.tay = false; } xem();
    if (cu && !moi) for (const b of r.vong.at(-1).buoc) if (cu.get(b.k) !== Tc.ttBuoc(b.tt)) { const n = $(`[data-nut="${b.k}"]`, m.el); n?.classList.add('tc-vua'); setTimeout(() => n?.classList.remove('tc-vua'), 700); }
    if (doiTt) Tc.nap().then(() => Tc.veDem?.()).catch(() => { });
  };
  /* Còn hỏi máy chủ khi: lượt đang chạy, CRM đang hẹn giờ tự thử lại, hoặc chuỗi đang chạy ở bước khác (trả bài về bước trước thì lượt này đứng chờ). Chuỗi dừng chờ người thì thôi */
  const conChay = r => Tc.dangChay(r.luot) || !!r.luot.hen || !!r.chuoi?.chay;
  const hoi = () => { clearTimeout(hen); hen = setTimeout(async () => { const m = M; if (!m?.el.isConnected) return; if (!document.hidden && m.el.offsetParent && m.r && conChay(m.r)) await tai().catch(() => { }); if (M === m) hoi(); }, mangYeu() ? 6000 : 2500); };
  Tc.dongLuot = () => { clearTimeout(hen); M = null; };

  Tc.veLuot = async (el, id) => {
    clearTimeout(hen); const m = M = { id, el, vong: 0, nut: '', tay: false, khac: false, dau: '' };
    ve(el, html`<div class="tc-mot"><div data-dau>${Tc.cho('dau', 1)}</div><div class="tc-so-khung" data-so>${Tc.cho('so', 5)}</div><div data-chuoi></div><div class="tc-canhs" data-canh></div><section class="khoi tc-nd" aria-live="off"><h3 data-nd-ten>Đang tải</h3><div data-nd>${Tc.cho('bai', 5)}</div></section></div>`);
    if (!el._gan) {
      el._gan = true; Tc.chuoiNut(el, () => M.r, () => tai().then(hoi)); Tc.ganNoiDung(el, () => M.id, () => tai().then(hoi));
      on(el, 'click', '[data-ve-ds]', () => Tc.veDs()); on(el, 'click', '[data-vong]', b => { M.vong = +b.dataset.vong; M.tay = false; xem(); });
      on(el, 'click', '[data-nut]', b => { M.nut = b.dataset.nut; M.tay = true; xem(); if (dienThoai()) $('.tc-nd', el).scrollIntoView({ block: 'start', behavior: document.documentElement.classList.contains('nhe') ? 'auto' : 'smooth' }); });
      on(el, 'keydown', '[data-nut]', (b, e) => { const ds = $$('[data-nut]', el), n = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (n) { e.preventDefault(); ds[ds.indexOf(b) + n]?.focus(); } });
      on(el, 'click', '[data-khac]', b => { M.khac = b.dataset.khac === '1'; xem(); }); on(el, 'click', '[data-dua]', b => dua(b, M.r)); on(el, 'click', '[data-chep-bai]', () => App.chep(chotMd(M.r), 'Đã chép bản chốt')); on(el, 'click', '[data-tc-lai]', () => Tc.veLuot(el, M.id));
      on(el, 'click', '[data-quyet]', b => Tc.quyet(M.r, b.dataset.quyet === '1', async () => { M.tay = false; await tai(); hoi(); }));
      on(el, 'click', '[data-them-viec]', b => { const { r } = M, l = r.luot, ch = chotMd(r); App.menu(b, [ch && { ten: 'Tải tệp .md', icon: 'tai', lam: () => Tc.taiTep(l.de || l.ten_skill, ch) }, { ten: 'Chép link lượt này', icon: 'ra', lam: () => App.chep(location.href, 'Đã chép link') }, r.quyen.chay_lai && !Tc.dangChay(l) && { ten: 'Chạy lại từ đầu', icon: 'lap', lam: async () => { if (await App.hoi('Chạy lại lượt này?', { nut: 'Chạy lại', giaiThich: 'Tính thêm một lần chi phí AI. Các vòng cũ vẫn giữ.' })) App.lam(null, async () => { await Tc.post('/luot/chay-lai', { id: l.id }); M.tay = false; await tai(); hoi(); }, 'Đang chạy lại'); } }, r.quyen.huy && Tc.dangChay(l) && { ten: 'Hủy lượt', icon: 'dong', do: true, lam: async () => { if (await App.hoi('Hủy lượt đang chạy?', { nut: 'Hủy lượt', huy: 'Để chạy tiếp', nguy: true, giaiThich: 'Bước đã xong vẫn giữ để xem lại.' })) App.lam(null, async () => { await Tc.post('/luot/huy', { id: l.id }); await tai(); }, 'Đã hủy'); } }]); });
    }
    try { await tai(); if (M === m) hoi(); } catch (e) { if (M === m) ve(el, html`<div class="khoi">${Tc.loi(e)}</div>`); }
  };
})();
