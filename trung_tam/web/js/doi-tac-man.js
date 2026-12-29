'use strict';
/* Cổng đối tác, các màn sau khi vào: trang chính (tối đa ba mục), danh sách và chi tiết hạng mục, yêu cầu, hợp đồng, chỉ số, hồ sơ. Máy chủ đã lọc theo vai; ở đây chỉ vẽ. */
(() => {
  let T = null, lan = 0, daVe = '', taiDs = null, lucTai = 0; // T: câu trả lời 'tong' gần nhất của dự án đang xem; daVe: màn nền đang hiện; taiDs: tải lại danh sách của màn Công việc
  const HP = () => T.ben_minh, KHACH = () => T.khach;
  const TT = { cho_ban: ['Chờ bên bạn duyệt', 'vang'], lam: ['Đang làm', 'xanh'], chua: ['Chưa bắt đầu', 'xam'], kiem: ['Đang kiểm tra', 'xanh'], xong: ['Đã xong', 'tot'] };
  const the = h => html`<span class="the ${TT[h.tt][1]}">${h.ben === 'khach' && h.tt === 'lam' ? 'Bên bạn làm' : TT[h.tt][0]}</span>`;
  const hanCua = h => h.tt === 'xong' ? (h.xong ? `Xong ${ngay(h.xong)}` : '') : h.tt === 'cho_ban' ? (h.khach_han ? `Trả lời trước ${ngay(h.khach_han)}` : '') : h.han ? `Hạn ${ngay(h.han)}` : 'Chưa có hạn';
  const trong = (tieu, chu = '') => html`<div class="trong"><b>${tieu}</b>${chu && html`<p>${chu}</p>`}</div>`;
  const chu = s => html`<div class="chu">${s}</div>`;
  const raNgoai = (l, ten = 'Mở liên kết') => l ? html`<a class="lien-ket" href="${l}" target="_blank" rel="noopener noreferrer">${icon('link')}${ten}</a>` : '';
  const trang = d => { const n = Math.max(1, Math.ceil(d.tong / d.moi)); return n < 2 ? html`<p class="trang-so">${so(d.tong)} mục</p>` : html`<p class="trang-so"><button type="button" class="nut-icon" data-trang="${d.trang - 1}" ${d.trang < 2 ? 'disabled' : ''} aria-label="Trang trước">${icon('lui')}</button>Trang ${d.trang}/${n}, ${so(d.tong)} mục<button type="button" class="nut-icon" data-trang="${d.trang + 1}" ${d.trang >= n ? 'disabled' : ''} aria-label="Trang sau">${icon('toi')}</button></p>`; };
  const nhuNut = () => Cong.nhu() ? 'disabled title="Đang xem như khách, không bấm được"' : '';
  const o = (ten, nhan, khung, goi = '') => html`<label class="o"><span>${nhan}</span>${khung}${goi && html`<small>${goi}</small>`}</label>`;

  /* ---------- Khung ---------- */
  /* Màu và logo theo bộ nhận diện của dự án đang xem; đổi sang dự án khác thì trả lại màu gốc trước. Trang nhu (nhân viên xem như khách) cũng vậy */
  let daMac = [], macDa = '';
  const macAo = () => {
    const g = document.documentElement.style, nd = T.nhan_dien, dau = Cong.da + JSON.stringify(nd?.bien || ''); if (dau === macDa) return; macDa = dau;
    for (const k of daMac) g.removeProperty(k); daMac = Object.keys(nd?.bien || {});
    for (const k of daMac) g.setProperty(k, nd.bien[k]);
    document.body.style.fontFamily = nd ? 'var(--phong)' : ''; const m = $('meta[name=theme-color]'); if (m) m.content = nd?.bien['--chinh-dam'] || '#102b4f';
  };
  const muc = () => [['tong', 'Trang chính', 'nha'], ['viec', 'Công việc', 'viec'], T.co.yeu_cau && ['yeu-cau', 'Yêu cầu', 'yc'], T.co.hop_dong && ['hop-dong', 'Hợp đồng', 'hd'], T.co.chi_so && ['chi-so', 'Chỉ số', 'so'], T.co.ho_so && ['ho-so', 'Hồ sơ', 'ho']].filter(Boolean);
  const khung = () => {
    const nhu = Cong.nhu(), da = Cong.duAn.find(d => d.ma === Cong.da), ten = nhu ? T._ten_da : da.ten, ds = muc();
    macAo(); document.body.className = 'trong-cong' + (nhu ? ' nhu' : '');
    ve($('#app'), html`${nhu ? html`<p class="dai-nhu">${icon('mat')}<span>Xem như <b>${T.toi.ten}</b>, ${T.toi.ten_vai}. Đây đúng là những gì họ thấy. Các nút không bấm được.</span></p>` : ''}
      <header class="dau">${T.nhan_dien?.logo ? html`<img src="${T.nhan_dien.logo}" alt="${ten}" style="width:auto;max-width:120px;height:36px;padding:3px;border-radius:8px;background:#fff;object-fit:contain">` : html`<img src="${document.body.dataset.logo}" alt="Hải Phong Global" width="120" height="32">`}
        ${Cong.duAn.length > 1 ? html`<label class="chon-da"><span class="an-chu">Dự án</span><select data-da>${Cong.duAn.map(d => html`<option value="${d.ma}" ${d.ma === Cong.da ? 'selected' : ''}>${d.ten}</option>`)}</select></label>` : html`<b class="ten-da">${ten}</b>`}
        <button type="button" class="nut-toi" data-toi aria-haspopup="dialog">${icon('nguoi')}<span>${T.toi.ten}</span></button></header>
      <nav class="thanh" aria-label="Các phần">${ds.map(([m, t, i]) => html`<a href="${Cong.dia(m)}" data-m="${m}">${icon(i)}<span>${t}</span></a>`)}</nav><main id="man" tabindex="-1"></main>`);
  };

  /* ---------- Trang chính ---------- */
  const dongViec = h => html`<li><a href="${Cong.dia('viec/' + h.id)}" class="${h.tre ? 'tre' : ''}"><span class="ten">${h.ten}</span><small>${[h.gd, hanCua(h), h.ai && !h.cua_toi && h.ai].filter(Boolean).join(' · ')}</small>${h.tre ? html`<em>Quá hạn</em>` : ''}${icon('toi')}</a></li>`;
  const tongMan = async el => {
    const d = T, duyet = d.can.filter(h => h.tt === 'cho_ban'), lam = d.can.filter(h => h.tt === 'lam'), n = d.so.tong ? Math.round(100 * d.so.xong / d.so.tong) : 0, con = d.so.can - d.can.length;
    ve(el, html`<div class="chao"><h1>Chào ${d.toi.ten}</h1><p>${d.so.can + d.hoi.length ? html`Có <b>${d.so.can + d.hoi.length} việc</b> đang chờ bạn.` : 'Hiện không có việc nào chờ bạn.'}</p></div>
      <div class="ba-muc"><section class="khoi can"><header><h2>Cần bạn trả lời</h2>${duyet.length + d.hoi.length ? html`<b class="dem">${duyet.length + d.hoi.length}</b>` : ''}</header>
          ${duyet.length + d.hoi.length ? html`<ul class="ds">${d.hoi.map(y => html`<li><button type="button" data-hoi="${y.id}"><span class="ten">${y.ten}</span><small>${HP()} hỏi: ${y.tra_loi}</small>${icon('toi')}</button></li>`)}${duyet.map(dongViec)}</ul><p class="mo">Chưa bấm thì hạng mục vẫn chờ. Không trả lời không được tính là đã duyệt.</p>` : trong('Bạn đã trả lời hết', d.toi.duyet ? 'Có nội dung mới cần duyệt sẽ hiện ở đây.' : 'Vai của bạn không phải duyệt nội dung.')}</section>
        <section class="khoi"><header><h2>Việc của bên bạn</h2>${lam.length ? html`<b class="dem">${lam.length}</b>` : ''}</header>${lam.length ? html`<ul class="ds">${lam.map(dongViec)}</ul>` : trong('Không có việc nào đang chờ bạn làm')}</section>
        <section class="khoi tien-do"><header><h2>Tiến độ chung</h2><a href="${Cong.dia('viec')}">Xem tất cả</a></header>
          ${d.so.tong ? html`<div class="phan-tram"><b>${n}%</b><span>Xong ${d.so.xong}/${d.so.tong} hạng mục</span></div><div class="vach" role="img" aria-label="Xong ${n} phần trăm"><i style="width:${n}%"></i></div>
          ${d.gd.length > 1 ? html`<ul class="gd">${d.gd.map(g => html`<li><span>${g.ten}</span><small>${g.xong}/${g.tong}</small><div class="vach nho"><i style="width:${100 * g.xong / g.tong}%"></i></div></li>`)}</ul>` : ''}
          ${d.sap.length ? html`<h3>Hai tuần tới</h3><ul class="sap">${d.sap.slice(0, 5).map(h => html`<li><a href="${Cong.dia('viec/' + h.id)}"><time>${ngayGon(h.han)}</time><span>${h.ten}</span></a></li>`)}</ul>` : ''}` : trong('Chưa có hạng mục nào được chia sẻ', 'Khi hai bên thống nhất kế hoạch, tiến độ sẽ hiện ở đây.')}</section></div>
      ${con > 0 ? html`<p class="giua"><a class="nut" href="${Cong.dia('viec', { tt: 'can' })}">Xem cả ${d.so.can} việc đang chờ bạn</a></p>` : ''}`);
    on(el, 'click', '[data-hoi]', b => boSung(d.hoi.find(y => y.id === +b.dataset.hoi)));
  };

  /* ---------- Danh sách hạng mục ---------- */
  const viecMan = async (el, q) => {
    const L = { tt: q.get('tt') || '', q: '', trang: 1 }, loc = [['', 'Tất cả', T.so.tong], ['can', 'Chờ bạn', T.so.can], ['cho_ban', 'Chờ duyệt', T.so.cho_duyet], ['ben_khach', 'Bên bạn làm', T.so.ben_khach], ['ben_minh', `${HP()} làm`, T.so.ben_minh], ['xong', 'Đã xong', T.so.xong]];
    ve(el, html`<div class="dau-man"><h1>Công việc</h1><label class="tim">${icon('tim')}<input type="search" placeholder="Tìm theo tên" aria-label="Tìm theo tên" maxlength="80"></label></div><div class="loc" role="group" aria-label="Lọc">${loc.filter(([k, , n]) => n || k === L.tt || !k).map(([k, t, n]) => html`<button type="button" data-tt="${k}" aria-pressed="${k === L.tt}">${t} <b>${n}</b></button>`)}</div><div data-ds></div>`);
    const noi = $('[data-ds]', el); let luot = 0;
    const tai = async () => {
      const toi = ++luot; noi.classList.add('dang');
      try { const d = await Cong.xem('ds', L); if (toi === luot) ve(noi, html`${trang(d)}${d.ds.length ? html`<ul class="ds the-ds">${d.ds.map(h => html`<li><a href="${Cong.dia('viec/' + h.id)}" class="${h.tre ? 'tre' : ''}"><span class="ten">${h.ten}</span><small>${[h.gd, hanCua(h)].filter(Boolean).join(' · ')}</small>${the(h)}</a></li>`)}</ul>` : trong('Không có hạng mục nào khớp', 'Thử bỏ bớt bộ lọc.')}`); }
      catch (e) { if (toi === luot) ve(noi, hong(e)); } finally { noi.classList.remove('dang'); }
    };
    let cho; $('input', el).addEventListener('input', e => { clearTimeout(cho); cho = setTimeout(() => { L.q = e.target.value; L.trang = 1; tai(); }, 300); });
    on(el, 'click', '[data-tt]', b => { L.tt = b.dataset.tt; L.trang = 1; for (const x of $$('[data-tt]', el)) x.setAttribute('aria-pressed', x === b); tai(); });
    on(el, 'click', '[data-trang]', b => { L.trang = +b.dataset.trang; tai(); }); on(el, 'click', '[data-thu]', tai);
    taiDs = tai; await tai();
  };

  /* ---------- Chi tiết một hạng mục: ngăn riêng, bấm Quay lại của điện thoại là đóng ---------- */
  const NUT = { khach_duyet: ['Duyệt', 'duyet', 'chinh'], khach_tra: ['Yêu cầu sửa', 'sua', ''], gui: ['Gửi phần đã làm', 'gui', 'chinh'] };
  let dMo = null;
  const moViec = async id => {
    dMo?.close(); const d = dMo = Cong.hop('Đang mở...', html`<p class="cho">Đang tải...</p>`);
    d.classList.add('viec'); d.addEventListener('close', () => { if (dMo === d) { dMo = null; if ((Cong.q().get('m') || '').startsWith('viec/')) history.replaceState(null, '', Cong.dia(daVe || 'tong')); } });
    const tai = async () => {
      let h; try { h = await Cong.xem('mot', { id }); } catch (e) { $('h2', d).textContent = 'Chưa mở được'; return void ve($('.than', d), hong(e)); }
      if (!d.isConnected) return;
      $('h2', d).textContent = h.ten; $('footer', d)?.remove();
      const duyet = h.nut.includes('khach_duyet');
      ve($('.than', d), html`<p class="hang">${the(h)}${h.tre ? html`<span class="the do">Quá hạn trả lời</span>` : ''}<span class="mo">${hanCua(h)}</span></p>
        ${h.link ? html`<a class="nut xem to" href="${h.link}" target="_blank" rel="noopener noreferrer">${icon('link')}${duyet ? 'Mở nội dung cần duyệt' : 'Mở liên kết'}</a>` : duyet ? html`<p class="nhac">Hạng mục này chưa gắn liên kết. Xem phần mô tả và trao đổi bên dưới, hoặc nhắn hỏi trước khi duyệt.</p>` : ''}
        ${h.tra ? html`<div class="nhac"><b>${HP()} nhờ sửa lại</b>${chu(h.tra)}</div>` : ''}
        ${h.mo_ta ? html`<h3>Mô tả</h3>${chu(h.mo_ta)}` : ''}${h.xong_khi ? html`<h3>Thế nào là xong</h3>${chu(h.xong_khi)}` : ''}
        <dl class="tin">${[['Giai đoạn', h.gd], ['Loại', h.nhom], [h.tt === 'cho_ban' ? 'Người duyệt bên bạn' : 'Người làm bên bạn', h.ai], ['Hạn chung', ngay(h.han)], ['Đã yêu cầu sửa', h.khach_lan ? `${h.khach_lan} lần` : '']].filter(r => r[1]).map(r => html`<div><dt>${r[0]}</dt><dd>${r[1]}</dd></div>`)}</dl>
        ${duyet && h.khach_lan >= h.vong ? html`<p class="nhac">Đã qua ${h.khach_lan} vòng sửa. Thường mỗi hạng mục có ${h.vong} vòng, cần thêm thì hai bên trao đổi lại phạm vi.</p>` : ''}
        <h3>Trao đổi</h3>${h.nhan ? html`<form class="nhan-tin" data-nhan><textarea name="nd" rows="1" maxlength="2000" placeholder="Viết lời nhắn" aria-label="Lời nhắn" ${new An(nhuNut())}></textarea><button class="nut-icon dam" aria-label="Gửi" ${new An(nhuNut())}>${icon('gui')}</button><p class="loi" data-loi role="alert"></p></form>` : ''}
        ${h.lich_su.length ? html`<ol class="ls">${h.lich_su.map(r => html`<li class="${r.cua_minh ? 'minh' : ''}"><p><b>${r.ai}</b> <span>${r.viec}</span><time>${luc(r.luc)}</time></p>${r.nd ? chu(r.nd) : ''}${raNgoai(r.link)}</li>`)}</ol>` : html`<p class="mo">Chưa có trao đổi nào.</p>`}`);
      if (h.nut.length) { const f = document.createElement('footer'); ve(f, html`${h.nut.slice().reverse().map(k => html`<button type="button" class="nut to ${NUT[k][2]}" data-buoc="${k}" ${new An(nhuNut())}>${icon(NUT[k][1])}${NUT[k][0]}</button>`)}`); d.append(f); }
      const ma = Cong.maMoi();
      $('[data-nhan]', d)?.addEventListener('submit', e => { e.preventDefault(); const f = e.target; if (!f.nd.value.trim()) return f.nd.focus(); Cong.lam($('button', f), async () => { await Cong.bam('loi', { id, nd: f.nd.value, ma_gui: ma }); await tai(); }); });
      d._h = h;
    };
    on(d, 'click', '[data-buoc]', b => buoc(d._h, b.dataset.buoc, async () => { await tai(); await lamMoi(); }));
    on(d, 'click', '[data-thu]', tai);
    await tai();
  };
  const buoc = (h, viec, xong) => {
    const ma = Cong.maMoi(), D = { khach_duyet: ['Duyệt hạng mục này?', html`<p>Bấm Duyệt là bên bạn đồng ý nhận bản đang xem. Hệ thống ghi lại tên bạn và giờ bấm.</p>${o('nd', 'Ghi chú, nếu có', html`<textarea name="nd" rows="2" maxlength="2000"></textarea>`)}`, 'Duyệt'],
      khach_tra: ['Yêu cầu sửa', o('nd', 'Cần sửa gì?', html`<textarea name="nd" rows="5" maxlength="2000" required></textarea>`, 'Ghi rõ từng chỗ để sửa đúng ngay lần này.'), 'Gửi yêu cầu sửa'],
      gui: ['Gửi phần đã làm', html`${o('link', 'Liên kết tới tệp', html`<input name="link" type="url" inputmode="url" maxlength="500" placeholder="https://">`, 'Google Drive, OneDrive hoặc nơi bạn để tệp. Nhớ mở quyền xem.')}${o('nd', 'Ghi chú', html`<textarea name="nd" rows="3" maxlength="2000"></textarea>`)}`, 'Gửi'] }[viec];
    const d = Cong.hop(D[0], html`<form novalidate id="f-buoc"><p class="mo">${h.ten}</p>${D[1]}<p class="loi" data-loi role="alert"></p></form>`, html`<button type="button" class="nut" data-dong>Quay lại</button><button class="nut chinh" form="f-buoc">${D[2]}</button>`);
    $('form', d).addEventListener('submit', e => { e.preventDefault(); const f = e.target; Cong.lam($('footer .chinh', d), async () => {
      try { await Cong.bam('buoc', { id: h.id, viec, ban: h.ban, nd: f.nd.value, link: f.link?.value, ma_gui: ma }); }
      catch (x) { if (x.ma === 409) { d.close(); await xong(); } throw x; } /* bản vừa đổi: đóng hộp, cho xem bản mới */
      d.close(); Cong.bao({ khach_duyet: 'Đã duyệt. Cảm ơn bạn', khach_tra: 'Đã gửi yêu cầu sửa', gui: 'Đã gửi. Hai bên sẽ kiểm tra' }[viec]); await xong(); }); });
  };

  /* ---------- Yêu cầu ---------- */
  const MAU_YC = ['xanh', 'vang', 'xanh', 'xam', 'tot'];
  const yeuCauMan = async el => {
    let d, tr = 1;
    const tai = async () => { d = await Cong.xem('yeu_cau', { trang: tr }); ve(el, html`<div class="dau-man"><h1>Yêu cầu</h1>${d.gui ? html`<button type="button" class="nut chinh" data-them ${new An(nhuNut())}>${icon('them')}Gửi yêu cầu</button>` : ''}</div>
      ${d.ds.length ? html`${trang(d)}<ul class="yc">${d.ds.map(y => html`<li><header><b>${y.ten}</b><span class="the ${MAU_YC[y.tt]}">${y.ten_tt}</span></header><small class="mo">${[y.ai, `gửi ${ngay(y.created)}`, y.mong && `mong xong ${ngay(y.mong)}`, y.hen && y.tt >= 2 && `hẹn ${ngay(y.hen)}`, y.pham_vi].filter(Boolean).join(' · ')}</small>
        ${y.nd ? chu(y.nd) : y.ghi_ho ? html`<p class="mo">${HP()} ghi lại giúp từ cuộc trao đổi với bên bạn.</p>` : ''}${raNgoai(y.link)}${y.tra_loi ? html`<div class="tra-loi"><b>${HP()} trả lời</b>${chu(y.tra_loi)}</div>` : ''}
        ${y.bo_sung || y.hm_id ? html`<p class="hang">${y.bo_sung ? html`<button type="button" class="nut chinh" data-hoi="${y.id}" ${new An(nhuNut())}>Bổ sung</button>` : ''}${y.hm_id ? html`<a class="nut" href="${Cong.dia('viec/' + y.hm_id)}">Xem tiến độ</a>` : ''}</p>` : ''}</li>`)}</ul>` : trong('Chưa có yêu cầu nào', 'Cần thêm việc, sửa nội dung hay hỏi điều gì thì bấm Gửi yêu cầu.')}`); };
    on(el, 'click', '[data-hoi]', b => boSung(d.ds.find(y => y.id === +b.dataset.hoi), tai)); on(el, 'click', '[data-trang]', b => { tr = +b.dataset.trang; tai().catch(e => Cong.bao(e.message, true)); });
    on(el, 'click', '[data-them]', () => { const ma = Cong.maMoi(), nay = new Date(Date.now() + 7 * 36e5).toISOString().slice(0, 10), h = Cong.hop('Gửi yêu cầu', html`<form novalidate id="f-yc">${o('ten', 'Bạn cần gì?', html`<input name="ten" maxlength="160" required>`, 'Một câu ngắn, ví dụ: Sửa bảng giá trên website.')}${o('nd', 'Chi tiết', html`<textarea name="nd" rows="4" maxlength="4000"></textarea>`)}
        ${o('link', 'Liên kết kèm theo', html`<input name="link" type="url" inputmode="url" maxlength="500" placeholder="https://">`)}<div class="hai">${o('mong', 'Mong xong trước ngày', html`<input name="mong" type="date" min="${nay}">`)}${o('uu', 'Mức gấp', html`<select name="uu"><option value="0">Bình thường</option><option value="1">Quan trọng</option><option value="2">Gấp</option></select>`)}</div><p class="loi" data-loi role="alert"></p></form>`, html`<button type="button" class="nut" data-dong>Để sau</button><button class="nut chinh" form="f-yc">Gửi</button>`);
      $('form', h).addEventListener('submit', e => { e.preventDefault(); const f = e.target; Cong.lam($('footer .chinh', h), async () => { await Cong.bam('gui_yc', { ten: f.ten.value, nd: f.nd.value, link: f.link.value, mong: f.mong.value, uu: +f.uu.value, ma_gui: ma }); h.close(); Cong.bao('Đã gửi. Câu trả lời sẽ hiện ở đây'); tr = 1; await tai(); }); }); });
    await tai();
  };
  const boSung = (y, xong = lamMoi) => { const ma = Cong.maMoi(), d = Cong.hop('Bổ sung yêu cầu', html`<form novalidate id="f-bs"><p class="mo">${y.ten}</p><div class="tra-loi"><b>${HP()} hỏi</b>${chu(y.tra_loi)}</div>${o('nd', 'Trả lời của bạn', html`<textarea name="nd" rows="4" maxlength="2000" required></textarea>`)}${o('link', 'Liên kết kèm theo', html`<input name="link" type="url" inputmode="url" maxlength="500" placeholder="https://">`)}<p class="loi" data-loi role="alert"></p></form>`, html`<button type="button" class="nut" data-dong>Để sau</button><button class="nut chinh" form="f-bs" ${new An(nhuNut())}>Gửi</button>`);
    $('form', d).addEventListener('submit', e => { e.preventDefault(); const f = e.target; Cong.lam($('footer .chinh', d), async () => { await Cong.bam('bo_sung', { id: y.id, nd: f.nd.value, link: f.link.value, ma_gui: ma }); d.close(); Cong.bao('Đã gửi phần bổ sung'); await xong(); }); }); };

  /* ---------- Hợp đồng, chỉ số, hồ sơ ---------- */
  const luong = k => k.sl == null ? '' : `${so(k.sl)} ${k.don_vi}`.trim() + (k.chu_ky ? `, ${k.chu_ky.toLowerCase()}` : '');
  const hopDongMan = async el => { const d = await Cong.xem('hop_dong'), BEN = { hp: `${HP()} làm`, khach: `${KHACH()} làm`, hai: 'Cả hai bên' };
    ve(el, html`<div class="dau-man"><h1>Hợp đồng và cam kết</h1></div>${d.tien ? '' : html`<p class="mo">Số tiền không hiện ở đây. Bản đã ký là bản gốc.</p>`}${d.hd.map(h => { const dk = d.dk.filter(k => k.hd_id === h.id); return html`<section class="khoi hd"><header><h2>${[h.ten_loai, h.so].filter(Boolean).join(' ')}: ${h.ten}</h2><span class="the ${h.tt === 1 ? 'tot' : 'xam'}">${h.ten_tt}</span></header>
      <p class="mo">${[h.tu && `Từ ${ngay(h.tu)}`, h.den && `đến ${ngay(h.den)}`, h.tien != null && `${so(h.tien)}đ`].filter(Boolean).join(' ')}</p>${raNgoai(h.link, 'Mở bản hợp đồng')}
      ${dk.length ? html`<ul class="dk">${dk.map(k => html`<li><details><summary><span><b>${[k.so, k.ten].filter(Boolean).join(' ')}</b><small>${[BEN[k.ben], luong(k), k.han && `hạn ${ngay(k.han)}`].filter(Boolean).join(' · ')}</small></span>${icon('toi')}</summary>${k.nd ? chu(k.nd) : html`<p class="mo">Xem nội dung đầy đủ ở bản đã ký.</p>`}${k.cac_ky.length ? html`<table><thead><tr><th>Kỳ</th><th>Đã giao</th><th>Đã nhận</th></tr></thead><tbody>${k.cac_ky.map(r => html`<tr><td>${r.ten_ky}</td><td>${r.giao == null ? 'Chưa ghi' : so(r.giao)}</td><td>${r.nhan == null ? 'Chưa xác nhận' : so(r.nhan)}</td></tr>`)}</tbody></table>` : ''}</details></li>`)}</ul>` : html`<p class="mo">Chưa có điều khoản nào được chia sẻ.</p>`}</section>`; })}`); };
  const MUC = { la: ['Đạt', 'tot'], vang: ['Cần chú ý', 'vang'], cam: ['Hơi chậm', 'vang'], do: ['Đang chậm', 'do'], xam: ['Chưa đủ số', 'xam'] };
  const chiSoMan = async (el, q) => { let b = { loai: q.get('loai') || 'thang' };
    const tai = async () => { const d = await Cong.xem('chi_so', b);
      ve(el, html`<div class="dau-man"><h1>Chỉ số</h1><div class="loc" role="group" aria-label="Kỳ">${[['tuan', 'Tuần'], ['thang', 'Tháng'], ['quy', 'Quý'], ['nam', 'Năm']].map(([k, t]) => html`<button type="button" data-loai="${k}" aria-pressed="${k === d.loai}">${t}</button>`)}</div></div><p class="trang-so"><button type="button" class="nut-icon" data-ky="${d.truoc}" aria-label="Kỳ trước">${icon('lui')}</button>${d.ten_ky}<button type="button" class="nut-icon" data-ky="${d.sau}" ${d.sau ? '' : 'disabled'} aria-label="Kỳ sau">${icon('toi')}</button></p>
      ${d.ds.length ? html`<ul class="cs">${d.ds.map(k => { const co = k.thuc != null && k.muc, p = co ? Math.min(100, Math.round(100 * k.thuc / k.muc)) : 0, m = MUC[k.muc_do] || MUC.xam; return html`<li><span>${k.ten}</span><b>${k.thuc == null ? 'Chưa có' : `${so(k.thuc)}${k.don_vi === '%' ? '%' : ''}`}</b><small>${[k.don_vi !== '%' && k.don_vi, k.muc ? `mục tiêu ${so(k.muc)}` : 'chưa đặt mục tiêu'].filter(Boolean).join(' · ')}</small>${co ? html`<div class="vach nho ${m[1]}"><i style="width:${p}%"></i></div>` : ''}<span class="the ${m[1]}">${m[0]}</span></li>`; })}</ul>` : trong('Kỳ này chưa có chỉ số nào', 'Chọn kỳ khác để xem.')}`); };
    on(el, 'click', '[data-loai]', x => { b = { loai: x.dataset.loai }; tai().catch(e => Cong.bao(e.message, true)); }); on(el, 'click', '[data-ky]', x => { b = { loai: b.loai, ky: x.dataset.ky }; tai().catch(e => Cong.bao(e.message, true)); });
    await tai(); };
  const hoSoMan = async el => { const d = await Cong.xem('ho_so');
    ve(el, html`<div class="dau-man"><h1>Hồ sơ</h1></div><p class="mo">Thông tin về doanh nghiệp mà hai bên đã chốt. Thấy chỗ nào chưa đúng thì gửi yêu cầu để sửa.</p>${d.mc.length ? html`<div class="hs">${d.mc.map(m => html`<section class="khoi"><header><h2>${m.ten}</h2>${m.ngay ? html`<small class="mo">Chốt ${ngay(m.ngay)}</small>` : ''}</header>${chu(m.nd)}</section>`)}</div>` : trong('Chưa có phần nào được chia sẻ')}`); };

  /* ---------- Đi lại giữa các màn ---------- */
  const MAN = { tong: tongMan, viec: viecMan, 'yeu-cau': yeuCauMan, 'hop-dong': hopDongMan, 'chi-so': chiSoMan, 'ho-so': hoSoMan };
  const hong = e => html`<div class="trong"><b>Chưa xem được phần này</b><p>${e.message}.</p>${e.ma === 403 || e.ma === 404 ? '' : html`<button type="button" class="nut" data-thu>Thử lại</button>`}</div>`;
  const veNen = async (m, q) => {
    const el = $('#man'), toi = ++lan, moi = document.createElement('div'); daVe = m;
    for (const a of $$('.thanh a')) a.dataset.m === m ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
    el.classList.add('dang');
    try { await MAN[m](moi, q); } catch (e) { ve(moi, hong(e)); on(moi, 'click', '[data-thu]', () => di(true)); }
    if (toi === lan) { el.classList.remove('dang'); el.replaceChildren(moi); moi.className = 'man man-' + m; if (!dMo) scrollTo(0, 0); }
  };
  const lamMoi = async () => { T = await Cong.xem('tong'); lucTai = Date.now(); if (daVe === 'tong') await veNen('tong', Cong.q()); else if (daVe === 'viec') await taiDs?.(); };
  const di = async lai => {
    if (!Cong.toi || Cong.q().get('moi')) return Cong.mo();
    const q = Cong.q(), da = Cong.duAn.some(d => d.ma === q.get('da')) ? q.get('da') : Cong.duAn[0].ma, doi = da !== Cong.da || !T || lai === true;
    if (doi) {
      Cong.da = da; daVe = ''; if (lai === true || !T) T = null;
      try { T = await Cong.xem('tong'); } catch (e) { if (!Cong.toi) return; T = null; Cong.da = ''; Cong.cua(html`<div class="trong"><h2>Chưa mở được dự án</h2><p>${e.message}.</p><button class="nut" data-lai>Thử lại</button>${Cong.duAn.filter(d => d.ma !== da).map(d => html`<a class="nut" href="#m=tong&amp;da=${d.ma}">Mở ${d.ten}</a>`)}${Cong.nhu() ? '' : html`<button class="nut" data-ra>Đăng xuất</button>`}</div>`); return; }
      lucTai = Date.now(); khung();
    }
    const [m, id] = (q.get('m') || 'tong').split('/'), nen = MAN[m] ? m : 'tong';
    if (id && +id) { if (!daVe) await veNen('tong', q); return moViec(+id); }
    if (dMo) { const d = dMo; dMo = null; d.close(); if (nen === daVe) return; } /* đóng ngăn chi tiết: màn nền giữ nguyên chỗ đang cuộn */
    if (nen === 'tong' && !doi) T = await Cong.xem('tong').catch(() => T);
    await veNen(nen, q);
  };
  Cong.chay = () => { T = null; di(true); };
  on(document, 'change', '[data-da]', s => { T = null; location.hash = '#' + new URLSearchParams({ m: 'tong', da: s.value }); });
  on(document, 'click', '[data-toi]', () => Cong.hop(T.toi.ten, html`<p>${[T.toi.chuc, T.toi.ten_vai].filter(Boolean).join(', ')}</p>${Cong.nhu() ? '' : html`<p class="mo">Đăng nhập bằng ${Cong.toi.ten_dang_nhap}</p><p class="doc">${Cong.haiPhan ? html`<button type="button" class="nut" data-phan="gt=1">Mở phần giới thiệu khách</button>` : ''}<button type="button" class="nut" data-doi-mk>Đổi mật khẩu</button><button type="button" class="nut" data-ra data-dong>Đăng xuất</button></p>`}`));
  addEventListener('hashchange', () => di());
  /* Quay lại sau khi mở tệp ở tab khác, hoặc mở lại điện thoại: lấy số mới, trừ khi đang gõ dở trong hộp */
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Cong.toi && T && daVe === 'tong' && !$('dialog[open]') && Date.now() - lucTai > 60000) lamMoi().catch(() => {}); });
})();
