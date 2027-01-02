'use strict';
/* Nhật ký: Sử dụng (ai dùng gì, bao lâu), Truy cập (vào lúc nào, từ đâu), Việc đã làm. Số của hai thẻ đầu do loi/web/js/theo-doi.js gửi về */
const sdGio = s => { if (!s) return '0 phút'; if (s < 60) return 'dưới 1 phút'; const p = Math.round(s / 60); return p < 60 ? p + ' phút' : `${Math.floor(p / 60)} giờ${p % 60 ? ` ${p % 60} phút` : ''}`; };
const SD_NHAN = { ngoai_gio: ['Ngoài giờ', 'cho'], noi_moi: ['Nơi mới', 'hong'] };
const sdNhan = la => la.map(k => html`<span class="sd-nhan ${SD_NHAN[k][1]}">${SD_NHAN[k][0]}</span>`);
const sdMay = r => r.may ? `${r.dt ? 'Điện thoại' : 'Máy tính'}, ${r.may}` : '';
/* Thanh ngang tính năng: tên, nơi, thời gian, độ dài so với dòng nhiều nhất */
const sdThanh = (ds, phu) => { const to = Math.max(1, ...ds.map(m => m.giay)); return html`<ol class="sd-thanh">${ds.map(m => html`<li><p><b>${m.ten}</b><span class="so">${sdGio(m.giay)}</span></p><i><u style="width:${Math.max(1.5, m.giay / to * 100)}%"></u></i><small>${phu(m)}</small></li>`)}</ol>`; };
const sdBac = (v, to) => v ? Math.min(5, Math.ceil(v / to * 5)) : 0;
/* Khung giờ cần vẽ: 7h tới 21h, có ai dùng ngoài khung thì nới ra */
const sdKhung = gio => { const co = gio.map((v, i) => v ? i : -1).filter(i => i >= 0), a = Math.min(7, ...co), b = Math.max(21, ...co); return Array.from({ length: b - a + 1 }, (_, i) => a + i); };
const sdCot = gio => { const to = Math.max(1, ...gio), g = sdKhung(gio); return html`<div class="sd-cot" style="--n:${g.length}">${g.map(i => html`<div title="${i}h: ${sdGio(gio[i])}"><i style="height:${gio[i] ? Math.max(4, gio[i] / to * 100) : 0}%"></i><small>${i % 3 ? '' : i + 'h'}</small></div>`)}</div>`; };
const sdLuoi = luoi => {
  const gop = Array.from({ length: 24 }, (_, i) => luoi.reduce((a, r) => a + r[i], 0)), g = sdKhung(gop), to = Math.max(1, ...luoi.flat());
  return html`<div class="sd-luoi" style="--n:${g.length}">${['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'].map((t, k) => html`<b>${t}</b>${g.map(i => html`<i class="b${sdBac(luoi[k][i], to)}" title="${t}, ${i}h: ${sdGio(luoi[k][i])}"></i>`)}`)}<b></b>${g.map(i => html`<small>${i % 3 ? '' : i + 'h'}</small>`)}</div>
    <p class="sd-thang mo">Ít ${[1, 2, 3, 4, 5].map(i => html`<i class="b${i}"></i>`)} Nhiều</p>`;
};
/* Việc đã làm: loại việc nhìn hình là biết; cùng người, cùng việc, cùng phút ở nhiều dự án thì gom một dòng */
const NK_LOAI = [[/đăng nhập|mật khẩu|chặn|quyền|vai trò/i, 'khoa', 'ngoc'], [/xóa|hủy|tắt|từ chối|bỏ/i, 'xoa', 'do'], [/lương|tiền|hoa hồng|mục tiêu/i, 'tien', 'la'], [/công|đơn|phép|ca làm|ngày lễ/i, 'lich', 'vang'], [/tạo|thêm|nối|bật|mở/i, 'them', 'la'], [/xuất|tải|excel/i, 'tai', 'xanh'], [/sửa|đổi|đặt|cài đặt/i, 'caidat', 'xanh']];
const nkLoai = v => (NK_LOAI.find(([re]) => re.test(v)) || [0, 'viec', 'xanh']).slice(1);
const nkGop = ds => ds.reduce((a, n) => { const c = a.at(-1); if (c && n.du_an && c.da.length && !c.da.includes(n.du_an) && ['nguoi', 'viec', 'chi_tiet'].every(k => c[k] === n[k]) && c.luc.slice(0, 16) === n.luc.slice(0, 16)) c.da.push(n.du_an); else a.push({ ...n, da: n.du_an ? [n.du_an] : [] }); return a; }, []);
const nkNgay = ds => ds.reduce((a, n) => { const k = n.luc.slice(0, 10); if (a.at(-1)?.[0] !== k) a.push([k, []]); a.at(-1)[1].push(n); return a; }, []);
const tenNgay = s => s === homNay() ? `Hôm nay, ${fmt.ngayNgan(s)}` : s === congNgay(homNay(), -1) ? `Hôm qua, ${fmt.ngayNgan(s)}` : thuNgay(s);
const sdGhi = d => html`<p class="sd-ghi mo">${d.bat_dau ? `Thống kê tính từ ngày ${fmt.ngay(d.bat_dau)}.` : 'Thống kê bắt đầu từ lần mở CRM tới.'} Chỉ ghi tên màn, thời gian dùng và số lần lưu, không ghi nội dung đang làm hay thông tin khách.</p>`;

/* Ngăn kéo của một nhân viên, cùng khoảng ngày và dự án đang lọc */
const sdMoNguoi = async (id, loc) => {
  const m = App.modal({ tieuDe: 'Nhân viên dùng CRM', huongDan: 'nhat-ky', keo: true, rong: 'sd-keo', than: html`<div data-sd>${App.xuong()}</div>` }), o = $('[data-sd]', m); let d;
  try { d = await api.get('/tt/api/dung/nguoi', { id, tu: loc.tu, den: loc.den, ma: loc.ma }); } catch (e) { return ve(o, trong('Chưa tải được', e.message)); }
  const u = d.nguoi, giay = d.man.reduce((a, x) => a + x.giay, 0), viec = d.man.reduce((a, x) => a + x.viec, 0);
  ve(o, html`<div class="sd-ai">${chuDau(u.ten, 'to', u)}<div><h3>${u.ten}</h3><p class="mo">${u.vai}${d.cuoi ? `. Lần cuối ${fmt.gio(d.cuoi)}` : '. Chưa vào lần nào'}</p></div></div>
    <p class="mo">${loc.tu === loc.den ? thuNgay(loc.tu) : `${fmt.ngay(loc.tu)} đến ${fmt.ngay(loc.den)}`}</p>
    <div class="sd-ba"><div><b>${sdGio(giay)}</b><small>Thời gian dùng</small></div><div><b class="so">${fmt.so(d.tong)}</b><small>Lượt truy cập</small></div><div><b class="so">${fmt.so(viec)}</b><small>Số lần lưu</small></div></div>
    ${d.man.length ? html`<section><h3>Tính năng hay dùng</h3>${sdThanh(d.man.slice(0, 8), x => `${fmt.so(x.lan)} lượt mở${x.viec ? `, ${fmt.so(x.viec)} lần lưu` : ''}`)}${d.man.length > 8 ? html`<details class="sd-them"><summary>Xem thêm ${d.man.length - 8} tính năng</summary>${sdThanh(d.man.slice(8), x => `${fmt.so(x.lan)} lượt mở`)}</details>` : ''}</section>
      <section><h3>Giờ hay dùng</h3>${sdCot(d.gio)}</section>` : ''}
    <section><h3>Các lượt truy cập${d.tong > d.luot.length ? html` <small class="mo">${d.luot.length} lượt gần nhất</small>` : ''}</h3>${d.luot.length ? d.luot.map((p, i) => {
      const dau = html`<b class="so">${fmt.gio(p.dau)}</b><span>${p.giay == null ? 'Đăng nhập' : sdGio(p.giay)}${p.dang ? html` <span class="sd-nhan tot">Đang dùng</span>` : ''} ${sdNhan(p.la)}</span><small class="mo">${[sdMay(p), p.ip].filter(Boolean).join(', ')}</small>`;
      return p.moc.length ? html`<details class="sd-luot" ${i ? '' : 'open'}><summary>${dau}</summary><ol>${p.moc.map(x => html`<li><span class="so">${x.luc.slice(11, 16)}</span><div><b>${x.ten}</b><small class="mo">${[x.noi, sdGio(x.giay), x.viec ? `${fmt.so(x.viec)} lần lưu` : ''].filter(Boolean).join(', ')}</small></div></li>`)}</ol></details>` : html`<div class="sd-luot">${dau}</div>`;
    }) : trong('Không có lượt nào trong khoảng ngày này')}</section>`);
};

const SD_THE = {
  async dung(el, q, loc, trang, moi, di) {
    const d = await api.get('/tt/api/dung/tong', { tu: loc.tu, den: loc.den, ma: q.ma, q: q.q }), nhat = d.man[0], mot = loc.tu === loc.den;
    const chuaDung = !d.so.lan && !d.so.giay, it = d.nguoi.filter(n => n.lau).sort((a, b) => (b.nghi ?? 1e9) - (a.nghi ?? 1e9)), toGiay = Math.max(1, ...d.nguoi.map(n => n.giay));
    const phu = m => `${m.nguoi} người, ${fmt.so(m.lan)} lượt mở. ${m.noi.join(', ')}`, tenNoi = c => html`<span title="${c.noi.join(', ')}">${c.ten}</span>`;
    const dongIt = n => html`<li><button type="button" class="sd-ten" data-nguoi="${n.id}">${chuDau(n.ten, '', n)}<span><b>${n.ten}</b><small>${n.cuoi ? `Lần cuối ${fmt.gio(n.cuoi)}` : n.vai}</small></span></button><span class="sd-nhan ${n.cuoi ? 'cho' : 'hong'}">${n.cuoi ? `${n.nghi} ngày` : 'Chưa vào'}</span></li>`;
    ve(el, html`${chuaDung && !q.q && !q.ma ? kyTrong(mot && loc.tu === homNay() ? 'Hôm nay chưa ai dùng CRM' : 'Khoảng ngày này chưa ai dùng CRM') : ''}<div class="dai-so sd-so">
        ${oSo({ ten: 'Đang dùng', so: d.dang.length + ' người', phu: d.dang.length ? d.dang.map(n => n.ten.split(/\s+/).at(-1)).slice(0, 4).join(', ') + (d.dang.length > 4 ? '…' : '') : 'Chưa có ai', icon: 'nguoi', mau: 'la' })}
        ${oSo({ ten: 'Người đã dùng', so: `${d.so.nguoi} / ${d.so.tk}`, phu: 'tài khoản đang bật' })}
        ${oSo({ ten: 'Thời gian dùng', so: sdGio(d.so.giay), phu: `${fmt.so(d.so.lan)} lượt mở, ${fmt.so(d.so.viec)} lần lưu`, icon: 'dong_ho', mau: 'ngoc' })}
        ${oSo({ ten: 'Dùng nhiều nhất', so: nhat?.ten || '–', phu: nhat ? `${sdGio(nhat.giay)}, ${nhat.nguoi} người` : 'Chưa có số', icon: 'diem', mau: 'vang', giai: nhat?.ten })}</div>
      ${d.dang.length ? html`<div class="sd-dang" aria-label="Đang dùng">${d.dang.map(n => html`<button type="button" data-nguoi="${n.id}">${chuDau(n.ten, 'be', n)}<span><b>${n.ten}</b><small>${[n.man, n.noi].filter(Boolean).join(', ') || 'Vừa vào'}</small></span></button>`)}</div>` : ''}
      ${chuaDung && !it.length ? '' : html`<div class="sd-hai ${chuaDung ? 'mot' : ''}">${chuaDung ? '' : html`<section class="khoi"><div class="khoi-dau"><h2>Tính năng được dùng nhiều</h2></div>${sdThanh(d.man.slice(0, 6), phu)}${d.man.length > 6 ? html`<details class="sd-them"><summary>Xem thêm ${d.man.length - 6} tính năng</summary>${sdThanh(d.man.slice(6), phu)}</details>` : ''}</section>`}
        <div>${d.so.giay ? html`<section class="khoi"><div class="khoi-dau"><h2>Giờ hay dùng</h2></div>${mot ? sdCot(d.luoi.reduce((a, r) => a.map((v, i) => v + r[i]))) : sdLuoi(d.luoi)}</section>` : ''}
          ${it.length ? html`<section class="khoi"><div class="khoi-dau"><h2>Ít vào gần đây</h2><small>${it.length} người, từ 7 ngày</small></div><ul class="sd-it">${it.slice(0, 4).map(dongIt)}</ul>${it.length > 4 ? html`<details class="sd-them"><summary>Xem thêm ${it.length - 4} người</summary><ul class="sd-it">${it.slice(4).map(dongIt)}</ul></details>` : ''}</section>` : ''}</div></div>`}
      <div class="bang the sd-bang sd-gon">${d.nguoi.length ? html`${phanTrang({ tong: d.nguoi.length, trang, moi })}<table><thead><tr><th>Nhân viên</th><th>Thời gian</th><th class="so">Lượt mở</th><th class="so">Lần lưu</th><th>Hay dùng</th><th>Lần cuối</th></tr></thead><tbody>${d.nguoi.slice((trang - 1) * moi, trang * moi).map(n => html`<tr data-nguoi="${n.id}">
        <td class="dau-the"><button type="button" class="sd-ten">${chuDau(n.ten, '', n)}<span><b>${n.ten}</b><small>${n.vai}</small></span></button></td><td class="${n.giay || n.lan ? '' : 'bo-dd'}">${n.giay || n.lan ? html`${sdGio(n.giay)}<i class="sd-vach"><u style="width:${Math.max(2, n.giay / toGiay * 100)}%"></u></i>` : '–'}</td><td class="so ${n.lan ? '' : 'bo-dd'}" data-dv="lượt mở">${n.lan ? fmt.so(n.lan) : '–'}</td><td class="so ${n.viec ? '' : 'bo-dd'}" data-dv="lần lưu">${n.viec ? fmt.so(n.viec) : '–'}</td>
        <td class="${n.hay.length ? 'ca-dong' : 'bo-dd'}"><span class="sd-hay">${n.hay.map(t => html`<span>${t}</span>`)}</span></td><td class="goc-the">${n.cuoi ? fmt.gio(n.cuoi) : 'Chưa vào lần nào'}${n.lau && n.cuoi ? html`<span class="sd-nhan cho sd-lau">${n.nghi} ngày chưa dùng</span>` : ''}</td></tr>`)}</tbody></table>`
        : trong('Không có nhân viên nào khớp')}${d.khoa.nguoi ? html`<p class="sd-ghi mo">Tài khoản đã khóa: ${fmt.so(d.khoa.nguoi)} người, ${sdGio(d.khoa.giay)}, ${fmt.so(d.khoa.lan)} lượt mở, ${fmt.so(d.khoa.viec)} lần lưu. Ô Thời gian dùng ở trên đã gồm phần này.</p>` : ''}</div>
      ${d.man.length && d.chua.length ? html`<section class="khoi"><div class="khoi-dau"><h2>Chưa ai mở</h2><small>${d.chua.length} tính năng</small></div><div class="sd-chua">${d.chua.slice(0, 16).map(tenNoi)}</div>${d.chua.length > 16 ? html`<details class="sd-them"><summary>Xem thêm ${d.chua.length - 16} tính năng</summary><div class="sd-chua">${d.chua.slice(16).map(tenNoi)}</div></details>` : ''}</section>` : ''}${sdGhi(d)}`);
    return d;
  },
  async 'truy-cap'(el, q, loc, trang, moi) {
    const d = await api.get('/tt/api/dung/truy-cap', { trang, moi, tu: loc.tu, den: loc.den, ma: q.ma, q: q.q });
    ve(el, html`<div class="bang the sd-bang sd-gon">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang, moi })}<table><thead><tr><th>Lúc vào</th><th>Người</th><th>Dùng bao lâu</th><th>Thiết bị</th><th>Địa chỉ</th><th>Lưu ý</th></tr></thead><tbody>${d.ds.map(r => html`<tr data-nguoi="${r.tk_id}">
        <td class="so goc-the">${fmt.gio(r.dau)}</td><td class="dau-the"><button type="button" class="sd-ten">${chuDau(r.ten, 'be', r)}<b>${r.ten}</b></button></td><td>${r.giay == null ? html`<span class="mo">Chỉ có giờ đăng nhập</span>` : sdGio(r.giay)}${r.dang ? html` <span class="sd-nhan tot">Đang dùng</span>` : ''}</td>
        <td class="${r.may ? '' : 'bo-dd'}" >${sdMay(r) || '–'}</td><td class="so ${r.ip ? '' : 'bo-dd'}">${r.ip || '–'}</td><td class="${r.la.length ? '' : 'bo-dd'}">${sdNhan(r.la)}</td></tr>`)}</tbody></table>`
      : trong(q.q || q.ma ? 'Không có lượt nào khớp trong khoảng ngày này' : 'Khoảng ngày này chưa có ai vào', '', html`<button type="button" class="nut" data-thang>Xem Tháng này</button>`)}</div>
      <p class="sd-ghi mo">Nơi mới: người đó chưa vào từ mạng này trong 30 ngày trước. Ngoài giờ: trước 7:00 hoặc từ 21:00.</p>${sdGhi(d)}`);
    return d;
  },
  async viec(el, q, loc, trang, moi) {
    const d = await api.get('/tt/api/nhat-ky', { trang, moi, q: q.q, ma: q.ma, tu: loc.tu, den: loc.den });
    ve(el, html`${d.tim_tu ? html`<p class="mo nho-chu tt-duoi">Đang tìm từ ngày ${fmt.ngay(d.tim_tu)}. Chọn khoảng ngày để tìm xa hơn.</p>` : ''}<section class="khoi nk">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang, moi })}${nkNgay(nkGop(d.ds)).map(([ngay, ds]) => html`<h2 class="nk-ngay">${tenNgay(ngay)}</h2><ol>${ds.map(n => { const [i, m] = nkLoai(n.viec); return html`<li data-id="${n.id}">
        <time class="so" title="${fmt.gio(n.luc)}">${n.luc.slice(11, 16)}</time><i class="o-icon ${m}">${icon(i)}</i><b class="nk-viec">${n.viec}</b><span class="nk-ai">${chuDau(n.nguoi || 'Hệ thống', 'be')}${n.nguoi || 'Hệ thống'}</span><p>${n.chi_tiet}</p><span class="nk-da">${n.da.map(t => html`<em>${t}</em>`)}</span></li>`; })}</ol>`)}`
      : trong(q.q || q.ma ? 'Không có dòng nào khớp trong khoảng ngày này' : 'Khoảng ngày này chưa có việc nào', '', html`<button type="button" class="nut" data-thang>Xem Tháng này</button>`)}</section>`);
    return d;
  },
};

App.page('nhat-ky', {
  ten: 'Nhật ký', icon: 'viec',
  async render(el, q) {
    /* Đường dẫn cũ có sẵn từ khóa hoặc dự án thì vào thẳng Việc đã làm */
    const the = Object.hasOwn(SD_THE, q.xem || '') ? q.xem : q.q || q.ma ? 'viec' : 'dung', [k, tu, den] = ky.doc(q), loc = { tu, den, ma: q.ma }, trang = +q.trang || 1, moi = soDong();
    const di = them => App.diToi('nhat-ky', Object.fromEntries(Object.entries({ ...q, xem: the, trang: '', ...them }).filter(([, v]) => v)));
    const than = document.createElement('div'), d = await SD_THE[the](than, q, loc, trang, moi, di), ts = new URLSearchParams(Object.entries({ loai: the, tu, den, ma: q.ma, q: q.q }).filter(([, v]) => v));
    ve(el, html`<div class="dau"><h1>Nhật ký</h1>${the === 'viec' ? '' : html`<a class="nut" href="/tt/api/dung/excel?${ts}" download aria-label="Xuất Excel">${icon('tai')}<span>Xuất Excel</span></a>`}</div>
      <div class="tab gach" role="group" aria-label="Phần của Nhật ký">${[['dung', 'Sử dụng'], ['truy-cap', 'Truy cập'], ['viec', 'Việc đã làm']].map(([i, t]) => html`<button type="button" data-xem="${i}" aria-pressed="${String(i === the)}">${t}</button>`)}</div>
      ${thanhKy(k, tu, den, { them: html`<input type="search" name="q" placeholder="${{ dung: 'Tìm người', 'truy-cap': 'Tìm người, địa chỉ', viec: 'Tìm người, việc' }[the]}" aria-label="Tìm trong nhật ký" value="${q.q || ''}">${chon('ma', d.du_an.map(x => [x.ma, x.ten]), q.ma, { rong: 'Tất cả dự án', nhan: 'Dự án' })}` })}`);
    el.append(than);
    ganKy(el, r => di(ky.q(r.ky, r.tu, r.den)));
    on(el, 'click', '[data-xem]', b => di({ xem: b.dataset.xem, q: '', ma: b.dataset.xem === 'viec' && q.ma === 'tt' ? '' : q.ma }));
    on(el, 'click', '[data-nguoi]', b => sdMoNguoi(b.dataset.nguoi, loc));
    on(el, 'click', '[data-thang]', () => di(ky.q('thang')));
    on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang }));
    on(el, 'change', '[name=moi]', () => di({}));
    on(el, 'change', '[name=ma]', s => di({ ma: s.value }));
    on(el, 'change', '[name=q]', s => di({ q: s.value.trim() }));
  },
});
