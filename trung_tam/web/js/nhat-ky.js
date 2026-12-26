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
const sdGhi = d => html`<p class="sd-ghi mo">${d.bat_dau ? `Thống kê tính từ ngày ${fmt.ngay(d.bat_dau)}.` : 'Thống kê bắt đầu từ lần mở CRM tới.'} Chỉ ghi tên màn, thời gian dùng và số lần lưu, không ghi nội dung đang làm hay thông tin khách.</p>`;

/* Ngăn kéo của một nhân viên, cùng khoảng ngày và dự án đang lọc */
const sdMoNguoi = async (id, loc) => {
  const m = App.modal({ tieuDe: 'Nhân viên dùng CRM', keo: true, rong: 'sd-keo', than: html`<div data-sd>${App.xuong()}</div>` }), o = $('[data-sd]', m); let d;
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
    ve(el, html`<div class="dai-so sd-so">
        <div class="o-so"><span class="ten"><i class="sd-den ${d.dang.length ? 'co' : ''}"></i>Đang dùng lúc này</span><b>${d.dang.length} người</b><span class="phu">${d.dang.length ? d.dang.map(n => n.ten.split(/\s+/).at(-1)).slice(0, 4).join(', ') + (d.dang.length > 4 ? '…' : '') : 'Chưa có ai'}</span></div>
        <div class="o-so"><span class="ten">${icon('khach')}Người đã dùng</span><b>${d.so.nguoi} / ${d.so.tk}</b><span class="phu">tài khoản đang bật</span></div>
        <div class="o-so"><span class="ten">${icon('dong_ho')}Tổng thời gian dùng</span><b>${sdGio(d.so.giay)}</b><span class="phu">${fmt.so(d.so.lan)} lượt mở, ${fmt.so(d.so.viec)} lần lưu</span></div>
        <div class="o-so"><span class="ten">${icon('bieudo')}Dùng nhiều nhất</span><b class="sd-dai" title="${nhat?.ten || ''}">${nhat?.ten || '–'}</b><span class="phu">${nhat ? `${sdGio(nhat.giay)}, ${nhat.nguoi} người` : 'Chưa có số'}</span></div></div>
      ${d.dang.length ? html`<div class="sd-dang" aria-label="Đang dùng">${d.dang.map(n => html`<button type="button" data-nguoi="${n.id}">${chuDau(n.ten, 'be', n)}<span><b>${n.ten}</b><small>${[n.man, n.noi].filter(Boolean).join(', ') || 'Vừa vào'}</small></span></button>`)}</div>` : ''}
      <div class="bang the sd-bang">${d.nguoi.length ? html`${phanTrang({ tong: d.nguoi.length, trang, moi })}<table><thead><tr><th>Nhân viên</th><th class="so">Thời gian</th><th class="so">Lượt mở</th><th class="so">Lần lưu</th><th>Hay dùng</th><th>Lần cuối</th></tr></thead><tbody>${d.nguoi.slice((trang - 1) * moi, trang * moi).map(n => html`<tr data-nguoi="${n.id}">
        <td class="dau-the"><button type="button" class="sd-ten">${chuDau(n.ten, '', n)}<span><b>${n.ten}</b><small>${n.vai}</small></span></button></td><td class="so" data-nhan="Thời gian">${n.giay || n.lan ? sdGio(n.giay) : '–'}</td><td class="so" data-nhan="Lượt mở">${n.lan ? fmt.so(n.lan) : '–'}</td><td class="so" data-nhan="Lần lưu">${n.viec ? fmt.so(n.viec) : '–'}</td>
        <td class="${n.hay.length ? 'ca-dong' : 'bo-dd'}" data-nhan="Hay dùng"><span class="sd-hay">${n.hay.map(t => html`<span>${t}</span>`)}</span></td><td data-nhan="Lần cuối">${n.cuoi ? fmt.gio(n.cuoi) : 'Chưa vào lần nào'}${n.lau && n.cuoi ? html`<span class="sd-nhan cho sd-lau">Chưa dùng ${n.nghi} ngày</span>` : ''}</td></tr>`)}</tbody></table>`
        : trong('Không có nhân viên nào khớp')}</div>
      <div class="sd-hai"><section class="khoi"><div class="khoi-dau"><h2>Tính năng được dùng nhiều</h2></div>${d.man.length ? html`${sdThanh(d.man.slice(0, 8), m => `${m.nguoi} người, ${fmt.so(m.lan)} lượt mở. ${m.noi.join(', ')}`)}${d.man.length > 8 ? html`<details class="sd-them"><summary>Xem thêm ${d.man.length - 8} tính năng</summary>${sdThanh(d.man.slice(8), m => `${m.nguoi} người, ${fmt.so(m.lan)} lượt mở. ${m.noi.join(', ')}`)}</details>` : ''}` : trong('Chưa có số trong khoảng ngày này')}</section>
        <div><section class="khoi"><div class="khoi-dau"><h2>Giờ hay dùng</h2></div>${d.so.giay ? mot ? sdCot(d.luoi.reduce((a, r) => a.map((v, i) => v + r[i]))) : sdLuoi(d.luoi) : trong('Chưa có số trong khoảng ngày này')}</section>
          ${d.man.length && d.chua.length ? html`<section class="khoi"><div class="khoi-dau"><h2>Chưa ai mở</h2><small>${d.chua.length} tính năng</small></div><div class="sd-chua">${d.chua.slice(0, 12).map(c => html`<span title="${c.noi.join(', ')}">${c.ten}</span>`)}</div>${d.chua.length > 12 ? html`<details class="sd-them"><summary>Xem thêm ${d.chua.length - 12} tính năng</summary><div class="sd-chua">${d.chua.slice(12).map(c => html`<span title="${c.noi.join(', ')}">${c.ten}</span>`)}</div></details>` : ''}</section>` : ''}</div></div>${sdGhi(d)}`);
    return d;
  },
  async 'truy-cap'(el, q, loc, trang, moi) {
    const d = await api.get('/tt/api/dung/truy-cap', { trang, moi, tu: loc.tu, den: loc.den, ma: q.ma, q: q.q });
    ve(el, html`<div class="bang the sd-bang">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang, moi })}<table><thead><tr><th>Lúc vào</th><th>Người</th><th>Dùng bao lâu</th><th>Thiết bị</th><th>Địa chỉ</th><th>Lưu ý</th></tr></thead><tbody>${d.ds.map(r => html`<tr data-nguoi="${r.tk_id}">
        <td class="so" data-nhan="Lúc vào">${fmt.gio(r.dau)}</td><td class="dau-the sd-tren"><button type="button" class="sd-ten">${chuDau(r.ten, 'be', r)}<b>${r.ten}</b></button></td><td data-nhan="Dùng bao lâu">${r.giay == null ? html`<span class="mo">Chỉ có giờ đăng nhập</span>` : sdGio(r.giay)}${r.dang ? html` <span class="sd-nhan tot">Đang dùng</span>` : ''}</td>
        <td class="${r.may ? '' : 'bo-dd'}" data-nhan="Thiết bị">${sdMay(r) || '–'}</td><td class="so" data-nhan="Địa chỉ">${r.ip || '–'}</td><td class="${r.la.length ? '' : 'bo-dd'}" data-nhan="Lưu ý">${sdNhan(r.la)}</td></tr>`)}</tbody></table>`
      : trong(q.q || q.ma ? 'Không có lượt nào khớp trong khoảng ngày này' : 'Khoảng ngày này chưa có ai vào', '', html`<button type="button" class="nut" data-thang>Xem Tháng này</button>`)}</div>
      <p class="sd-ghi mo">Nơi mới: người đó chưa vào từ mạng này trong 30 ngày trước. Ngoài giờ: trước 7:00 hoặc từ 21:00.</p>${sdGhi(d)}`);
    return d;
  },
  async viec(el, q, loc, trang, moi) {
    const d = await api.get('/tt/api/nhat-ky', { trang, moi, q: q.q, ma: q.ma, tu: loc.tu, den: loc.den });
    ve(el, html`<div class="bang the">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang, moi })}<table><thead><tr><th>Lúc</th><th>Người</th><th>Việc</th><th>Chi tiết</th><th>Dự án</th></tr></thead><tbody>${d.ds.map(n => html`<tr>
        <td class="so mo goc-the">${fmt.gio(n.luc)}</td><td data-nhan="Người">${n.nguoi || 'Hệ thống'}</td><td class="dau-the"><b>${n.viec}</b></td><td class="ca-dong tt-xuong">${n.chi_tiet}</td><td data-nhan="Dự án">${n.du_an || ''}</td></tr>`)}</tbody></table>`
      : trong(q.q || q.ma ? 'Không có dòng nào khớp trong khoảng ngày này' : 'Khoảng ngày này chưa có việc nào', '', html`<button type="button" class="nut" data-thang>Xem Tháng này</button>`)}</div>`);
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
    ve(el, html`<div class="dau"><h1>Nhật ký</h1>${the === 'viec' ? '' : html`<a class="nut" href="/tt/api/dung/excel?${ts}" download>${icon('tai')}Xuất Excel</a>`}</div>
      <div class="tab gach" role="group" aria-label="Phần của Nhật ký">${[['dung', 'Sử dụng'], ['truy-cap', 'Truy cập'], ['viec', 'Việc đã làm']].map(([i, t]) => html`<button type="button" data-xem="${i}" aria-pressed="${String(i === the)}">${t}</button>`)}</div>
      ${thanhKy(k, tu, den, { them: html`<input type="search" name="q" placeholder="${{ dung: 'Tìm người', 'truy-cap': 'Tìm người, địa chỉ', viec: 'Tìm người, việc' }[the]}" aria-label="Tìm trong nhật ký" value="${q.q || ''}">${chon('ma', d.du_an.map(x => [x.ma, x.ten]), q.ma, { rong: 'Mọi dự án', nhan: 'Dự án' })}` })}`);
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
