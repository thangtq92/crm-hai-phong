'use strict';
/* Chấm công: vào ca, ra ca, lịch công của mình. HR có thêm tab Cài đặt ca */
(() => {
  const THU = ['', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ nhật'];
  const API = '/tt/api/ns/cong/', don = (tao, ngay) => App.diToi('don-tu', { tao, ngay });

  /* Đồng hồ chạy theo giờ máy chủ. Số liệu nhớ sẵn từ lần xem trước có giờ cũ nên chỉ chỉnh khi thấy giờ mới */
  let lech = 0, gioCu = '', luc = 0, homMay = '', dangMo = false;
  const chinhGio = d => { if (d.gio === gioCu) return; gioCu = d.gio; lech = Date.parse(d.gio) - Date.now(); luc = Date.now(); homMay = d.hom_nay; App.nhanCham(d); };
  const bayGio = () => new Date(Date.now() + lech), chuGio = (t, giay) => t.toTimeString().slice(0, giay ? 8 : 5);
  const lamTuoi = () => { if (App.me && App.hien === 'cham-cong' && !document.hidden && !$('dialog[open]') && !$('.nc-cai') && !dangMo) App.lamMoi(); };
  setInterval(() => {
    const e = $('[data-nc-gio]'); if (!e || document.hidden) return;
    const t = bayGio(); e.textContent = chuGio(t); e.nextElementSibling.textContent = ':' + chuGio(t, true).slice(6);
    if (homMay && _iso(t) !== homMay) { homMay = ''; lamTuoi(); } /* qua ngày mới */
  }, 1000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - luc > 60000) lamTuoi(); });

  /* ---------- Bấm vào ca, ra ca ---------- */
  const bam = async (nut, loai) => { if (dangMo) return; dangMo = true; try { await App.cham(nut, loai); } finally { dangMo = false; } };
  const _isoGio = t => _iso(t) + 'T' + chuGio(t, true);

  const the = d => {
    const t = bayGio(), k = d.kq, quaDem = d.ngay !== d.hom_nay, xong = d.vao && d.ra, dem = d.don_cho.filter(x => x.tu <= d.hom_nay && x.den >= d.hom_nay);
    const nghi = !d.vao && k?.tt === 'nghi_don', treNhieu = !d.vao && d.ca && _isoGio(t) > `${d.ngay}T${d.ca.vao}:59` && !nghi && k?.tt !== 'le';
    const tt = d.khong ? '' : quaDem ? xong ? html`<span class="tt tot">Đã kết thúc ca hôm qua</span>` : html`<span class="tt dang">Ca hôm qua chưa kết thúc</span>` : k?.tt === 'nghi' ? html`<span class="tt dung">Ngày nghỉ</span>` : xong ? html`<span class="tt tot">Đã kết thúc</span>` : k ? k.tt === 'le' ? html`<span class="tt tot">${k.le}</span>` : NS.nhan(d.dung ? [`Tạm dừng từ ${d.dung.slice(11, 16)}`, 'chu-y'] : NS.TT[k.tt]) : '';
    const lop = d.khong ? '' : d.dung ? 'chu-y' : quaDem && !xong ? 'dang' : xong || k?.tt === 'le' ? 'tot' : !k || k.tt === 'nghi' ? '' : k.tt === 'dang' ? 'tot' : NS.TT[k.tt][1];
    return html`<section class="khoi nc-the ${lop}">
      <p class="mo nc-ngay">${thuNgay(d.hom_nay)}</p>
      <div class="nc-gio so" role="timer"><b data-nc-gio>${chuGio(t)}</b><i>:${chuGio(t, true).slice(6)}</i></div>
      <div class="nc-tt">${tt}<span class="mo">${d.ca ? `${d.ca.ten} ${d.ca.vao} tới ${d.ca.ra}` : d.khong ? '' : 'Hôm nay không có ca'}</span></div>
      ${d.khong ? html`<p class="nhac">${d.khong}</p>` : html`
        ${App.diDong ? html`<p class="nhac vang">${icon('canh')}<span><b>Chấm công bằng điện thoại, máy tính bảng không được ghi nhận.</b> Mở ${location.host} trên máy tính để bấm. Quên bấm thì <a href="#don-tu?tao=sua_cong&ngay=${d.hom_nay}">gửi đơn Bổ sung giờ công</a>.</span></p>` : d.chan_mang && !xong ? html`<p class="nhac vang">${icon('canh')}<span>Bạn đang ở ngoài mạng văn phòng nên chưa chấm được. Nối wifi công ty, hoặc <a href="#don-tu?tao=ngoai&ngay=${d.hom_nay}">gửi đơn Làm ngoài</a>.</span></p>` : ''}
        ${App.diDong ? '' : html`<div class="nc-hai">${d.vao && !xong ? html`<button type="button" class="nut ${d.dung ? 'chinh' : ''} nc-nut" data-bam="${d.dung ? 'tiep' : 'dung'}">${d.dung ? 'Tiếp tục làm việc' : 'Tạm dừng'}</button>` : ''}
        <button type="button" class="nut ${xong || nghi || d.dung ? '' : 'chinh'} nc-nut" data-bam="${d.vao ? 'ra' : 'vao'}">${icon(d.vao ? 'ra' : 'xong')}${xong ? 'Kết thúc lại' : d.vao ? 'Kết thúc làm việc' : nghi ? 'Vẫn bắt đầu làm việc' : 'Bắt đầu làm việc'}</button></div>`}
        ${quaDem && !App.diDong ? html`<button type="button" class="nut phu" data-bam="vao">Bắt đầu ngày hôm nay</button>` : ''}
        ${App.diDong ? '' : xong ? html`<p class="mo nho-chu">Bấm nhầm hoặc làm thêm? Bấm lại khi về, phần mềm lấy lần cuối.</p>` : treNhieu ? html`<p class="mo nho-chu">Đã đến mà quên bấm? <a href="#don-tu?tao=sua_cong&ngay=${d.hom_nay}">Bổ sung giờ công</a></p>` : ''}
        ${!App.diDong && (!d.ca || k?.tt === 'le') ? html`<p class="mo nho-chu">Hôm nay là ngày nghỉ. Bạn vẫn chấm được, muốn tính làm thêm thì gửi đơn Làm thêm giờ.</p>` : ''}
        <dl class="nc-ba"><div><dt>Bắt đầu</dt><dd class="so">${d.vao ? d.vao.slice(11, 16) : 'Chưa'}</dd></div><div><dt>Kết thúc</dt><dd class="so">${d.ra ? d.ra.slice(11, 16) : 'Chưa'}</dd></div>
          <div><dt>Trễ</dt><dd class="so ${k?.muon ? 'nc-tre' : d.vao ? 'nc-kip' : ''}">${k?.muon || k?.muon_phep ? `${k.muon || k.muon_phep} phút` : d.vao ? 'Không' : ''}</dd></div></dl>
        ${k?.dung ? html`<p class="mo nho-chu">Hôm nay đã tạm dừng ${NS.phut(k.dung)}.</p>` : ''}
        ${k?.ngoai_vp ? html`<p class="mo nho-chu">Có lần bấm từ ngoài mạng văn phòng.</p>` : ''}`}
      ${dem.map(x => html`<p class="mo nho-chu">Đơn ${NS.DON[x.loai]} hôm nay đang chờ duyệt.</p>`)}</section>`;
  };

  const canLam = d => d.so_can ? html`<section class="khoi nc-can"><div class="khoi-dau"><h2>Cần bổ sung ${dem(d.so_can)}</h2></div><ul>${d.can_bo_sung.map(i => html`<li><div><b>${thuNgay(i.ngay).replace(/\/\d{4}$/, '')}</b><small>${i.tt === 'vang' ? 'Không có giờ vào, ra' : i.vao ? `Vào ${i.vao}, thiếu giờ ra` : `Ra ${i.ra}, thiếu giờ vào`}</small></div>
      <button type="button" class="nut be" data-bo-sung="${i.ngay}" data-vang="${i.tt === 'vang' ? 1 : ''}">${i.tt === 'vang' ? 'Xử lý' : 'Bổ sung'}</button></li>`)}</ul>${d.so_can > d.can_bo_sung.length ? html`<p class="mo nho-chu">Còn ${d.so_can - d.can_bo_sung.length} ngày nữa, xem trên lịch.</p>` : ''}</section>` : '';

  /* ---------- Lịch tháng ---------- */
  const donNgay = (t, i) => t.don.filter(x => x.tu <= i && x.den >= i);
  /* Màu ô: đủ công nhưng trễ hoặc về sớm thì vàng */
  const mau = k => ['sau', 'nghi', 'chua'].includes(k.tt) ? '' : k.tt === 'du' && (k.muon || k.som) ? 'chu-y' : NS.TT[k.tt][1];
  const lich = (t, thg) => {
    const dau = `${thg}-01`, trongDau = (new Date(dau + 'T00:00').getDay() + 6) % 7, so = new Date(+thg.slice(0, 4), +thg.slice(5), 0).getDate(), g = t.tong;
    const tong = [['Công làm', `${NS.cong(g.cong)}/${NS.cong(t.chuan)}`, 'Công làm thật trên công chuẩn trong thời gian làm việc'], ['Công hưởng lương', NS.cong(g.luong), 'Gồm công làm, phép năm và ngày lễ'], ['Nghỉ phép', NS.cong(g.phep), '', g.phep ? '' : 'khong'], ['Đi trễ', g.lan_muon ? `${g.lan_muon} lần` : '0', g.muon ? `Tổng ${NS.phut(g.muon)}` : '', g.lan_muon ? 'nc-tre' : 'khong'],
      ['Về sớm', g.lan_som ? `${g.lan_som} lần` : '0', g.som ? `Tổng ${NS.phut(g.som)}` : '', g.lan_som ? 'nc-tre' : 'khong'], ['Thiếu giờ', g.thieu ? `${g.thieu} ngày` : '0', 'Ngày quên bấm bắt đầu hoặc kết thúc, chưa tính công', g.thieu ? 'nc-tre' : 'khong']];
    const co = {}; /* mỗi màu bao nhiêu ngày */
    const o1 = n => {
      const i = `${thg}-${String(n).padStart(2, '0')}`, k = t.ngay[i], cho = donNgay(t, i).some(x => x.trang_thai === 'cho');
      if (!k) return html`<span class="nc-o trong"><b class="so">${n}</b></span>`;
      const m = mau(k), kl = k.tt === 'le' ? 'Lễ' : k.hieu === 'x' ? '' : k.hieu; if (m) co[m] = (co[m] || 0) + 1;
      return html`<button type="button" class="nc-o ${m} ${k.tt === 'nghi' ? 'nghi' : ''}" data-ngay="${i}" ${i === t.hom_nay ? html`aria-current="date"` : ''} aria-label="${thuNgay(i)}: ${NS.TT[k.tt][0]}${k.vao ? `, vào ${k.vao}` : ''}${k.ra ? `, ra ${k.ra}` : ''}${k.muon ? `, trễ ${k.muon} phút` : ''}"><b class="so">${n}</b>${kl ? html`<em>${kl}</em>` : ''}${k.vao || k.ra ? html`<small class="so">${k.vao || '?'}<br>${k.ra || (k.tt === 'dang' ? '' : '?')}</small>` : ''}${cho ? html`<i title="Có đơn chờ duyệt"></i>` : ''}</button>`;
    };
    const oNgayHet = Array.from({ length: so }, (_, i) => o1(i + 1)), mauNgay = [['tot', 'Đủ công'], ['chu-y', 'Trễ, về sớm hoặc thiếu'], ['xau', 'Vắng'], ['moi', 'Nghỉ có đơn'], ['dang', 'Đang làm, làm ngoài']].filter(x => co[x[0]]);
    return html`<dl class="nc-tong">${tong.map(([a, b, c, l]) => html`<div class="${l === 'khong' ? l : ''}" title="${c || ''}"><dt>${a}</dt><dd class="so ${l || ''}">${b}</dd></div>`)}</dl>
      <div class="ty nc-ty" aria-hidden="true">${mauNgay.map(([m]) => html`<i class="${m}" style="flex:${co[m]}"></i>`)}</div>
      <p class="nc-giai mo">${mauNgay.map(([m, c]) => html`<span><i class="${m}"></i>${c} <b class="so">${co[m]}</b></span>`)}${t.don.some(x => x.trang_thai === 'cho') ? html`<span><i class="cho"></i>Có đơn chờ duyệt</span>` : ''}</p>
      <div class="nc-lich"><span class="nc-thu">T2</span><span class="nc-thu">T3</span><span class="nc-thu">T4</span><span class="nc-thu">T5</span><span class="nc-thu">T6</span><span class="nc-thu">T7</span><span class="nc-thu">CN</span>${Array(trongDau).fill(html`<span></span>`)}${oNgayHet}</div>`;
  };

  const xemNgay = (t, i) => {
    const k = t.ngay[i], ds = donNgay(t, i), qua = i <= t.hom_nay, choSua = qua && !t.chot && i >= t.sua_tu && !['nghi', 'le'].includes(k.tt), dong = [['Bắt đầu', k.vao], ['Kết thúc', k.ra], ['Đi trễ', k.muon && NS.phut(k.muon)], ['Đi trễ có đơn', k.muon_phep && NS.phut(k.muon_phep)], ['Về sớm', k.som && NS.phut(k.som)], ['Về sớm có đơn', k.som_phep && NS.phut(k.som_phep)],
      ['Thời gian làm', k.lam > 0 && NS.phut(k.lam)], ['Tạm dừng', k.dung > 0 && NS.phut(k.dung)], ['Làm thêm được duyệt', k.them && NS.phut(k.them)], ['Công làm', qua && !['nghi', 'le', 'dang', 'chua'].includes(k.tt) && NS.cong(k.cong)], ['Nơi bấm', k.ngoai_vp && 'Ngoài mạng văn phòng']].filter(x => x[1]);
    const d = App.modal({
      tieuDe: thuNgay(i), rong: 'nho', than: html`<p>${NS.nhan(NS.TT[k.tt])} ${k.le || ''}</p>${dong.length ? html`<dl class="nc-ct">${dong.map(([a, b]) => html`<div><dt>${a}</dt><dd class="so">${b}</dd></div>`)}</dl>` : ''}
        ${ds.length ? html`<ul class="nc-don">${ds.map(x => html`<li>${NS.DON[x.loai]}${x.buoi ? ', ' + NS.BUOI[x.buoi].toLowerCase() : ''} ${NS.nhan(NS.TTD[x.trang_thai])}</li>`)}</ul>` : ''}
        ${t.chot ? html`<p class="mo nho-chu tt-tren">Công tháng này đã chốt. Có sai sót thì báo quản trị nhân sự.</p>` : ''}
        <div class="nhom-nut tt-tren">${choSua ? html`<button type="button" class="nut" data-don="sua_cong">Bổ sung giờ công</button>` : ''}${!t.chot && k.tt !== 'nghi' && k.tt !== 'le' && (!qua || ['vang', 'chua'].includes(k.tt)) ? html`<button type="button" class="nut" data-don="phep">Xin nghỉ</button>` : ''}${qua && !t.chot && ['nghi', 'le'].includes(k.tt) && k.vao ? html`<button type="button" class="nut" data-don="them_gio">Gửi đơn làm thêm</button>` : ''}</div>`,
    });
    on(d, 'click', '[data-don]', b => { d.close(); don(b.dataset.don, i); });
  };

  const veToi = async (el, q) => {
    const thg = /^20\d\d-(0[1-9]|1[0-2])$/.test(q.thang || '') ? q.thang : NS.thangNay();
    const [d, t] = await Promise.all([api.get(API + 'nay'), api.get(API + 'thang', { thang: thg }).catch(e => { if (e.ma === 404) return null; throw e; })]);
    chinhGio(d);
    if (!d.co_ho_so) return ve(el, html`<div class="khoi">${trong('Bạn chưa có hồ sơ nhân viên', 'Có hồ sơ rồi mới chấm công được.', App.me.ns.hr ? html`<a class="nut chinh" href="#nhan-vien">Mở Nhân viên để tạo</a>` : '')}</div>`);
    ve(el, html`<div class="nc-khung"><div>${the(d)}${canLam(d)}</div><section class="khoi nc-thang">${NS.thanhThang(thg, t.chot ? html`<span class="tt dung">Đã chốt</span>` : '')}${lich(t, thg)}</section></div>`);
    on(el, 'click', '[data-bam]', b => bam(b, b.dataset.bam, d));
    on(el, 'click', '[data-ngay]', b => xemNgay(t, b.dataset.ngay));
    on(el, 'click', '[data-bo-sung]', b => b.dataset.vang ? App.menu(b, [{ ten: 'Tôi có đi làm, bổ sung giờ', icon: 'sua', lam: () => don('sua_cong', b.dataset.boSung) }, { ten: 'Tôi nghỉ, gửi đơn nghỉ', icon: 'lich', lam: () => don('phep', b.dataset.boSung) }]) : don('sua_cong', b.dataset.boSung));
    NS.ganThang(el, m => App.diToi('cham-cong', m === NS.thangNay() ? {} : { thang: m }));
  };

  /* ---------- Cài đặt ca (HR) ---------- */
  /* Dải giờ của một nhóm ngày trên trục chung của mọi ca, nhìn là thấy ca nào vào sớm, nghỉ trưa lúc nào */
  const PHUT = s => +s.slice(0, 2) * 60 + +s.slice(3, 5);
  const trucCa = ds => { const x = ds.flatMap(c => Object.values(c.lich)).filter(Boolean), v = x.map(i => PHUT(i.vao)), r = x.map((i, k) => PHUT(i.ra) + (PHUT(i.ra) <= v[k] ? 1440 : 0)); return [Math.min(6, Math.floor(Math.min(...v) / 60)), Math.max(20, Math.ceil(Math.max(...r) / 60))]; };
  const daiCa = (x, [a, b]) => { const p = m => ((m - a * 60) / ((b - a) * 60) * 100).toFixed(2), v = PHUT(x.vao), qua = m => m < v ? m + 1440 : m, r = qua(PHUT(x.ra)) === v ? v + 1440 : qua(PHUT(x.ra)), doan = x.nghi_tu ? [[v, qua(PHUT(x.nghi_tu))], [qua(PHUT(x.nghi_den)), r]] : [[v, r]];
    return html`<div class="nc-dai" aria-hidden="true">${doan.map(([t, d]) => html`<i style="left:${p(t)}%;width:${(p(d) - p(t)).toFixed(2)}%"></i>`)}${Array.from({ length: Math.floor((b - a) / 3) + 1 }, (_, i) => a + i * 3).map(h => html`<small class="so" style="left:${p(h * 60)}%">${h % 24}h</small>`)}</div>`; };
  const tomTat = (l, truc) => { /* gộp các thứ liền nhau cùng giờ: "Thứ Hai tới Thứ Sáu 08:30 tới 17:30" */
    const nhom = []; for (let i = 1; i <= 7; i++) { const x = l[i]; if (!x) continue; const s = JSON.stringify([x.vao, x.ra, x.nghi_tu, x.nghi_den, x.cong]), c = nhom.at(-1); if (c && c.s === s && c.den === i - 1) c.den = i; else nhom.push({ s, tu: i, den: i, x }); }
    return nhom.map(n => html`<li><b>${THU[n.tu]}${n.den > n.tu ? ' tới ' + THU[n.den] : ''}</b> <span class="so">${n.x.vao} tới ${n.x.ra}</span><small class="mo">${n.x.nghi_tu ? `nghỉ trưa ${n.x.nghi_tu} tới ${n.x.nghi_den}` : 'không nghỉ trưa'}${n.x.cong === 1 ? '' : `, ${NS.cong(n.x.cong)} công`}</small>${daiCa(n.x, truc)}</li>`);
  };

  const suaCa = (D, c) => {
    const l = c?.lich || D.ca[0].lich, macDinh = c?.mac_dinh, tenCa = id => D.ca.find(x => x.nv.includes(id))?.ten;
    const gio = (n, i, v) => html`<input type="time" data-l="${n}" data-i="${i}" value="${v || ''}" aria-label="${THU[i]}: ${{ vao: 'giờ vào', ra: 'giờ ra', nghi_tu: 'nghỉ trưa từ', nghi_den: 'nghỉ trưa đến' }[n]}">`;
    const mauL = l[1] || Object.values(l)[0];
    const d = App.modal({
      tieuDe: c ? `Sửa ca ${c.ten}` : 'Thêm ca làm', keo: true, nut: c ? 'Lưu ca' : 'Thêm ca',
      than: html`${c ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>Đổi giờ ca thì công, trễ, về sớm của mọi ngày cũ trong tháng chưa chốt cũng tính lại theo giờ mới.${!D.chu && c.nv.includes(App.me.ns.nv_id) ? ' Đây là ca bạn đang làm: đổi giờ hoặc phút trễ thì Chủ hệ thống duyệt xong mới áp dụng.' : ''}</span></p>` : ''}
        <div class="luoi">${o('Tên ca', html`<input name="ten" value="${c?.ten || ''}" autocomplete="off" maxlength="60">`, { bat: true })}${o('Trễ cho phép (phút)', html`<input name="muon_cho" type="number" inputmode="numeric" min="0" max="120" value="${c?.muon_cho ?? 5}">`, { goi: 'Trễ trong mức này không bị tính' })}</div>
        <div class="khoi-dau tt-cach"><h3>Giờ làm từng ngày</h3><button type="button" class="nut be" data-chep>Chép giờ Thứ Hai cho cả tuần</button></div>
        <div class="nc-tuan"><div class="nc-dau"><span></span><span>Vào</span><span>Ra</span><span>Nghỉ trưa từ</span><span>tới</span><span>Công</span></div>${[1, 2, 3, 4, 5, 6, 7].map(i => { const x = l[i], v = x || mauL; return html`<div class="nc-dong" data-thu="${i}"><label class="kiem"><input type="checkbox" data-l="lam" ${x ? 'checked' : ''}>${THU[i]}</label><span class="nc-nghi mo">Nghỉ</span>
          ${gio('vao', i, v.vao)}${gio('ra', i, v.ra)}${gio('nghi_tu', i, v.nghi_tu)}${gio('nghi_den', i, v.nghi_den)}<select data-l="cong" aria-label="${THU[i]}: số công"><option value="1">1 công</option><option value="0.5" ${v.cong === .5 ? 'selected' : ''}>Nửa công</option></select></div>`; })}</div>
        <h3 class="nc-h3">Ai làm ca này</h3>${macDinh ? html`<p class="mo nho-chu">Đây là ca mặc định. Muốn chuyển ai sang ca khác thì chọn tên họ ở ca đó.</p>` : html`<p class="mo nho-chu">Bỏ chọn thì người đó về ca mặc định.</p>`}
        <div class="nc-ai">${D.nv.map(n => { const co = c?.nv.includes(n.id); return html`<label class="kiem"><input type="checkbox" name="nv" data-ds value="${n.id}" ${co ? 'checked' : ''} ${co && macDinh ? 'disabled' : ''}><span>${n.ten}<small class="mo">${n.phong}${co || D.ca.length < 2 ? '' : `, đang làm ca ${tenCa(n.id)}`}</small></span></label>`; })}</div>
        ${c && !macDinh ? html`<div class="tt-cach"><button type="button" class="nut nc-xoa" data-xoa ${c.nv.length ? 'disabled title="Còn người làm ca này"' : ''}>${icon('xoa')}Xóa ca</button></div>` : ''}`,
      luu: async f => {
        const lich = {}; for (const h of $$('[data-thu]', d)) { const v = n => $(`[data-l=${n}]`, h).value; if ($('[data-l=lam]', h).checked) lich[h.dataset.thu] = { vao: v('vao'), ra: v('ra'), nghi_tu: v('nghi_tu'), nghi_den: v('nghi_den'), cong: +v('cong') }; }
        const kq = await api.post(API + 'cai-dat', { viec: 'ca', id: c?.id, ten: f.ten, muon_cho: f.muon_cho === '' ? 0 : +f.muon_cho, lich, nv: [...(f.nv || []).map(Number), ...(macDinh ? c.nv : [])] });
        NS.bo(); App.toast(kq.cho_duyet ? 'Giờ ca đã gửi Chủ hệ thống duyệt, giờ cũ vẫn áp dụng' : c ? 'Đã lưu ca' : 'Đã thêm ca', 'ok', kq.cho_duyet ? { lau: 9000 } : {}); App.lamMoi();
      },
    });
    const tat = () => $$('[data-thu]', d).forEach(h => { const co = $('[data-l=lam]', h).checked; h.classList.toggle('tat', !co); $$('input[type=time], select', h).forEach(i => { i.disabled = !co; }); });
    on(d, 'change', '[data-l=lam]', tat); tat();
    on(d, 'click', '[data-chep]', () => { const g = $('[data-thu="1"]', d); for (const h of $$('[data-thu]', d)) for (const n of ['vao', 'ra', 'nghi_tu', 'nghi_den', 'cong']) $(`[data-l=${n}]`, h).value = $(`[data-l=${n}]`, g).value; });
    on(d, 'click', '[data-xoa]', async b => { if (await App.hoi(`Xóa ca ${c.ten}?`, { nut: 'Xóa ca', nguy: true }) && await App.lam(b, () => api.post(API + 'cai-dat', { viec: 'xoa_ca', id: c.id }), 'Đã xóa ca')) { NS.bo(); d.dong(); App.lamMoi(); } });
  };

  const veCai = async el => {
    const [D, dn] = await Promise.all([api.get(API + 'cai-dat'), api.get(API + 'ca-de-nghi')]), truc = trucCa(D.ca), nv = Object.fromEntries(D.nv.map(n => [n.id, n]));
    const luuMang = async (nut, mang, chi, bao) => { if (await App.lam(nut, () => api.post(API + 'cai-dat', { viec: 'mang', mang_vp: mang, chi_vp: chi }), bao)) App.lamMoi(); else $('[name=chi_vp]', el).checked = D.chi_vp; };
    ve(el, html`<div class="nc-cai"><section class="khoi"><div class="khoi-dau"><div><h2>Ca làm ${dem(D.ca.length)}</h2></div><button type="button" class="nut chinh" data-ca="">${icon('them')}Thêm ca</button></div>
        <div data-de-nghi></div><ul class="nc-ca">${D.ca.map(c => html`<li><i class="o-icon ${c.mac_dinh ? 'xanh' : 'tim'}">${icon('dong_ho')}</i><div><h3>${c.ten}${c.mac_dinh ? html` <span class="tt dung">Mặc định</span>` : ''}</h3><ul>${tomTat(c.lich, truc)}</ul>${c.nv.length ? html`<div class="nc-nguoi"><b>${c.nv.length} người</b>${c.nv.slice(0, 12).map(i => html`<span title="${nv[i].ten}">${chuDau(nv[i].ten, 'be', nv[i])}</span>`)}${c.nv.length > 12 ? html`<small class="mo">và ${c.nv.length - 12} người</small>` : ''}</div>` : ''}<p class="mo nho-chu">Trễ tới ${c.muon_cho} phút không tính.${c.nv.length ? '' : ' Chưa có ai làm ca này'}</p></div>
          <button type="button" class="nut be" data-ca="${c.id}">Sửa</button></li>`)}</ul>
        <p class="nhac tt-cach">${icon('canh')}<span>Chỉ ghi nhận chấm công trên máy tính. Bấm trên điện thoại, máy tính bảng bị từ chối và ghi vào Nhật ký; nhân viên vẫn gửi đơn Bổ sung giờ công được.</span></p>
        <label class="cong-tac tt-cach"><input type="checkbox" name="nhac_dd_bat" ${D.nhac_dd_bat ? 'checked' : ''}><span>Nhắc điểm danh khi dùng CRM trong giờ làm<small class="mo">Dùng CRM đủ số phút dưới đây trong giờ ca mà chưa bấm Bắt đầu thì hiện lời nhắc nhỏ ở góc màn, trên máy tính. Không chặn ai dùng CRM. Không nhắc ngày nghỉ, ngày lễ, giờ nghỉ trưa, buổi nghỉ hoặc làm ngoài có đơn. Nhân viên tắt được lời nhắc trong ngày</small></span></label>
        <div class="nx-cai"><label for="nhac-dd-phut">Nhắc sau khi dùng</label><input type="number" id="nhac-dd-phut" name="nhac_dd_phut" inputmode="numeric" min="5" max="120" value="${D.nhac_dd_phut}"><span>phút</span></div>
        <label class="cong-tac tt-cach"><input type="checkbox" name="dd_bat" ${D.dd_bat ? 'checked' : ''}><span>Điểm danh ngẫu nhiên trong ca<small class="mo">Mỗi người mỗi ngày làm được hỏi đúng một lần, vào phút bất kỳ trong ca, phải bấm Tôi có mặt trên máy tính. Không hỏi vào giờ nghỉ trưa, lúc tạm dừng, khi nghỉ hoặc làm ngoài có đơn. Không bấm kịp thì ghi lỗi vào ngày đó, không trừ công hay lương; người bị ghi gửi giải trình được trong 7 ngày. Báo trước cho nhân viên rồi hãy bật</small></span></label>
        <div class="nx-cai"><label for="dd-phut">Thời hạn bấm</label><input type="number" id="dd-phut" name="dd_phut" inputmode="numeric" min="3" max="30" value="${D.dd_phut}"><span>phút</span></div></section>
      <section class="khoi" data-kd></section>
      <section class="khoi"><div class="khoi-dau"><h2>Mạng văn phòng</h2></div>
        <p class="mo">Lần bấm từ mạng khác được ghi là ngoài văn phòng. ${D.mang_vp.length ? '' : 'Chưa khai mạng nào nên mọi nơi đều tính là văn phòng.'}</p>
        ${D.mang_vp.length ? html`<ul class="nc-mang">${D.mang_vp.map(m => html`<li><b class="so">${m}</b>${D.chu ? html`<button type="button" class="nut-icon" data-bo="${m}" aria-label="Bỏ mạng ${m}">${icon('dong')}</button>` : ''}</li>`)}</ul>` : ''}
        ${D.chu ? html`${D.mang_vp.length && D.vp ? html`<p class="nhac">${icon('xong')}Bạn đang ở mạng văn phòng (${D.ip}).</p>` : D.ip ? html`<div class="nc-dung"><button type="button" class="nut" data-dung>${icon('them')}Dùng mạng này làm mạng văn phòng</button><small class="mo">Mạng bạn đang dùng: <span class="so">${D.ip}</span>. Chỉ bấm khi bạn đang ngồi ở công ty và nối wifi công ty.</small></div>` : ''}
          <label class="cong-tac tt-cach"><input type="checkbox" name="chi_vp" ${D.chi_vp ? 'checked' : ''} ${D.mang_vp.length ? '' : 'disabled'}><span>Chỉ cho chấm công tại văn phòng<small class="mo">Người có đơn Làm ngoài đã duyệt vẫn chấm được</small></span></label>
          ${D.mang_vp.length ? html`<p class="mo nho-chu">Nhà mạng có thể đổi địa chỉ của công ty. Khi thấy cả phòng bị ghi là ngoài văn phòng, vào đây thêm lại mạng đang dùng.</p>` : ''}` : html`<p class="mo nho-chu tt-tren">${D.chi_vp ? 'Đang bật: chỉ chấm công được tại văn phòng. ' : ''}Chỉ Chủ hệ thống đổi được phần này.</p>`}</section></div>`);
    NS.veKhongDung($('[data-kd]', el), D); NS.deNghiCa($('[data-de-nghi]', el), dn.ds, () => { NS.bo(); App.lamMoi(); });
    on(el, 'click', '[data-ca]', b => suaCa(D, D.ca.find(c => c.id === +b.dataset.ca)));
    on(el, 'click', '[data-dung]', b => luuMang(b, [...D.mang_vp, D.ip], D.chi_vp, 'Đã thêm mạng văn phòng'));
    on(el, 'click', '[data-bo]', async b => { const con = D.mang_vp.filter(m => m !== b.dataset.bo); if (await App.hoi(`Bỏ mạng ${b.dataset.bo}?`, { nut: 'Bỏ mạng', giaiThich: con.length ? 'Người bấm từ mạng này sẽ bị ghi là ngoài văn phòng.' : 'Không còn mạng nào thì mọi nơi đều tính là văn phòng.' })) luuMang(b, con, D.chi_vp && !!con.length, 'Đã bỏ mạng'); });
    const luuNhac = async (bat, phut, bao) => App.lam(null, async () => { await api.post(API + 'cai-dat', { viec: 'nhac_dd', bat, phut }); D.nhac_dd_bat = bat; D.nhac_dd_phut = phut; }, bao);
    on(el, 'change', '[name=nhac_dd_bat]', async i => { const bat = i.checked; if (!await luuNhac(bat, D.nhac_dd_phut, bat ? 'Đã bật nhắc điểm danh' : 'Đã tắt nhắc điểm danh')) i.checked = !bat; });
    on(el, 'change', '[name=nhac_dd_phut]', async i => { if (!await luuNhac(D.nhac_dd_bat, i.value === '' ? 0 : +i.value, 'Đã lưu số phút')) i.value = D.nhac_dd_phut; });
    const luuDD = async (bat, phut, bao) => App.lam(null, async () => { await api.post(API + 'cai-dat', { viec: 'diem_danh', bat, phut }); D.dd_bat = bat; D.dd_phut = phut; }, bao);
    on(el, 'change', '[name=dd_bat]', async i => {
      const bat = i.checked, hoi = bat ? App.hoi('Bật điểm danh ngẫu nhiên?', { nut: 'Bật', giaiThich: `Từ lúc này, người đang trong ca sẽ được hỏi một lần hôm nay và có ${D.dd_phut} phút để bấm. Nên báo trước cho mọi người.` }) : App.hoi('Tắt điểm danh ngẫu nhiên?', { nut: 'Tắt', giaiThich: 'Lượt đang gọi sẽ dừng và không tính lỗi. Lịch sử lỗi cũ vẫn giữ.' });
      if (!await hoi || !await luuDD(bat, D.dd_phut, bat ? 'Đã bật điểm danh ngẫu nhiên' : 'Đã tắt điểm danh ngẫu nhiên')) i.checked = !bat;
    });
    on(el, 'change', '[name=dd_phut]', async i => { if (!await luuDD(D.dd_bat, i.value === '' ? 0 : +i.value, 'Đã lưu thời hạn bấm')) i.value = D.dd_phut; });
    on(el, 'change', '[name=chi_vp]', async i => {
      const bat = i.checked;
      if (bat && !await App.hoi('Chỉ cho chấm công tại văn phòng?', { nut: 'Bật', giaiThich: 'Ai ở ngoài mạng văn phòng sẽ không bấm bắt đầu, kết thúc được, trừ người có đơn Làm ngoài đã duyệt.' })) { i.checked = false; return; }
      luuMang(null, D.mang_vp, bat, bat ? 'Đã bật chỉ chấm tại văn phòng' : 'Đã tắt, chấm được mọi nơi');
    });
  };

  App.page('cham-cong', {
    ten: 'Chấm công', icon: 'xong',
    async render(el, q) {
      ve(el, html`<div class="dau"><h1>${QT ? 'Ca làm việc' : 'Chấm công'}</h1></div><div data-tab-cc></div><div data-than></div>`);
      const than = $('[data-than]', el);
      const loi = !QT && q.tab === 'loi';
      if (!QT) {
        ve($('[data-tab-cc]', el), html`<div class="tab gach">${[['', 'Chấm công'], ['loi', 'Lịch sử lỗi']].map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String((k === 'loi') === loi)}">${t}</button>`)}</div>`);
        on(el, 'click', '[data-tab]', b => App.diToi('cham-cong', NS.sach({ tab: b.dataset.tab })));
      }
      await (QT ? veCai(than) : loi ? NS.veLoi(than, q, 'cham-cong') : veToi(than, q));
    },
  });
})();
