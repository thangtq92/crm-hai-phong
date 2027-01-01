'use strict';
/* Mảnh dựng sẵn của màn Landing quảng cáo (landing-ql.js). Dữ liệu: landing_ql.xem() */
const hoaDau = s => s.charAt(0).toUpperCase() + s.slice(1);
const ld = {
  MAU: { soan: 'dung', duyet: 'chu-y', san: 'moi', chay: 'tot', dung: 'dung' },
  MUC: { tot: ['tot', 'Giải quyết được'], mot_phan: ['chu-y', 'Giải quyết một phần'] },
  CBI: { text: 'chep', anh: 'bang_mau', video: 'phai', landing: 'dich', tk: 'khoa' },
  co: v => v == null ? html`<span class="mo">Chưa có</span>` : v,
  /* Màu riêng của trang: lấy từ hồ sơ, chỉ dùng làm dải màu, không đặt chữ lên */
  dai: t => html`<span class="lqc-mau" aria-hidden="true">${t.phong_cach.mau.map(m => html`<i style="background:${m}"></i>`)}</span>`,
  anh: (t, dt = false) => html`<img src="/tt/landing/anh/xem-${t.ma}${dt ? '-dt' : ''}.webp" alt="${dt ? 'Trên điện thoại' : `Trang ${t.ten}`}" width="${dt ? 390 : 1280}" height="${dt ? 844 : 800}" loading="lazy">`,
  xong: ds => ds.filter(v => v.xong).length,
  thanh: ds => { const n = ld.xong(ds); return html`<span class="lqc-thanh"><progress max="${ds.length}" value="${n}" aria-label="Đã chuẩn bị"></progress><small class="so">${n}/${ds.length} việc</small></span>`; },
  ban: t => t.phien_ban[t.phien_ban.length - 1],
  video: t => t.video.filter(v => v.link),
  link: (u, chu, lop = 'nut') => html`<a class="${lop}" href="${u}" target="_blank" rel="noopener">${chu}</a>`,
  /* Một trang ở danh sách: đủ khách, nỗi đau, key, mức giải quyết mà không phải mở */
  dong: (t, d) => html`<article class="lqc-dong"><button type="button" class="lqc-bia" data-ld-mo="${t.ma}" aria-label="Mở hồ sơ trang ${t.ten}">${ld.anh(t)}</button>
    <div class="lqc-ten">${ld.dai(t)}<h2><button type="button" data-ld-mo="${t.ma}">${t.ten}</button></h2><p class="mo">Phong cách ${t.phong_cach.ten}, bản ${ld.ban(t).so}</p><p><span class="tt ${ld.MAU[t.tt]}">${d.tt[t.tt]}</span> <span class="tt ${ld.MUC[t.giai.muc][0]}">${ld.MUC[t.giai.muc][1]}</span></p>${ld.thanh(t.chuan_bi)}</div>
    <dl class="lqc-y"><div><dt>Nỗi đau lớn nhất</dt><dd class="lqc-dau">${t.dau.lon_nhat}</dd></div><div><dt>Khách</dt><dd>${t.khach.la_ai}</dd></div><div><dt>Key</dt><dd>${t.key.thong_diep}</dd></div></dl>
    <div class="lqc-di">${ld.link(t.xem_thu, 'Xem trang')}${ld.video(t).map(v => ld.link(v.link, 'Xem video'))}${t.link ? ld.link(t.link, 'Link chạy', 'nut phu') : ''}</div></article>`,
  /* Nỗi đau bên trái, cách CRM làm bên phải, và phần chưa làm được nói thẳng */
  giai: t => html`<section class="khoi"><div class="khoi-dau"><h2>Mình có giải quyết được không</h2><span class="tt ${ld.MUC[t.giai.muc][0]}">${ld.MUC[t.giai.muc][1]}</span></div>
    <ul class="lqc-giai">${t.giai.co.map(g => html`<li><b>${g.dau}</b><span>${g.cach}</span><small class="mo">${g.goi}</small></li>`)}</ul>
    <h3 class="lqc-nho">Chưa làm được, đừng hứa với khách</h3><ul class="lqc-chua">${t.giai.chua.map(c => html`<li>${c}</li>`)}</ul></section>`,
  khach: t => html`<section class="khoi"><div class="khoi-dau"><h2>Khách là ai, đau ở đâu</h2></div><blockquote class="lqc-noi">${t.dau.cau_noi}</blockquote>
    <dl class="lqc-dl"><div><dt>Là ai</dt><dd>${t.khach.la_ai}</dd></div><div><dt>Đang làm gì</dt><dd>${t.khach.hoan_canh}</dd></div><div><dt>Nỗi đau chính</dt><dd>${t.dau.chinh}</dd></div><div><dt>Đau nhất</dt><dd><b>${t.dau.lon_nhat}</b></dd></div><div><dt>Dấu hiệu</dt><dd><ul>${t.khach.dau_hieu.map(h => html`<li>${h}</li>`)}</ul></dd></div><div><dt>Không hợp</dt><dd>${t.khach.khong_hop}</dd></div></dl></section>`,
  key: t => html`<section class="khoi"><div class="khoi-dau"><h2>Tập trung vào đâu</h2></div><p class="lqc-key">${t.key.thong_diep}</p>
    <dl class="lqc-dl">${t.key.goc.map(g => html`<div><dt>${g.ten}</dt><dd>${g.cau}</dd></div>`)}<div><dt>Từ khóa</dt><dd>${t.key.tu_khoa.join(', ')}</dd></div><div><dt>Tiêu đề A</dt><dd>${t.tieu_de.a} ${ld.link(t.xem_thu, 'Xem bản A', 'lqc-nhe')}</dd></div><div><dt>Tiêu đề B</dt><dd>${t.tieu_de.b} ${ld.link(t.xem_thu + '?v=b', 'Xem bản B', 'lqc-nhe')}</dd></div></dl></section>`,
  chay: (t, d) => html`<section class="khoi"><div class="khoi-dau"><h2>Kế hoạch chạy</h2><small>Thứ ${t.uu_tien} trong năm trang</small></div><p>${t.chay.vi_sao}.</p>
    <dl class="lqc-dl"><div><dt>Chạy ở</dt><dd>${t.chay.nen_tang}</dd></div><div><dt>Mục tiêu</dt><dd>${t.chay.muc_tieu}</dd></div><div><dt>Người xem</dt><dd><ul>${t.chay.tep.map(x => html`<li>${x}</li>`)}</ul></dd></div><div><dt>Tên chiến dịch</dt><dd><code>${t.chay.camp}</code> <button type="button" class="lqc-nhe" data-ld-chep="${t.chay.camp}">Chép</button></dd></div></dl>
    <ol class="lqc-chang">${d.chung.giai_doan.map(g => html`<li><small>${g.khi}</small><b>${g.ten}</b><ul>${g.viec.map(v => html`<li>${v}</li>`)}</ul><p><strong>Xong khi:</strong> ${g.xong}</p></li>`)}</ol><p class="mo lqc-tinh">${d.chung.tinh}</p></section>`,
  viec: (ds, ma) => html`<ul class="lqc-viec">${ds.map(v => html`<li class="${v.xong ? 'xong' : ''}"><label><input type="checkbox" data-ld-cbi="${v.khoa}" data-ma="${ma}" ${v.xong ? 'checked' : ''} ${v.may ? 'disabled' : ''}><span>${v.ten}</span></label>${v.may ? html`<small class="mo">Máy tự xét</small>` : ''}</li>`)}</ul>`,
  cbi: (t, d) => { const nhom = Object.entries(d.nhom).map(([k, ten]) => [k, ten, k === 'tk' ? d.chuan_bi_chung : t.chuan_bi.filter(v => v.nhom === k)]);
    return html`<section class="khoi" id="lqc-cbi"><div class="khoi-dau"><h2>Cần chuẩn bị</h2><small>Tài khoản quảng cáo dùng chung cho cả năm trang</small></div><div class="lqc-nhom">${nhom.map(([k, ten, ds]) => html`<div><h3>${icon(ld.CBI[k])}<span>${ten}</span><small class="so">${ld.xong(ds)}/${ds.length}</small></h3>${ld.viec(ds, k === 'tk' ? '' : t.ma)}</div>`)}</div></section>`; },
  bai: t => html`<section class="khoi"><div class="khoi-dau"><h2>Ba mẫu bài quảng cáo</h2></div><div class="lqc-bai">${t.bai.map((b, i) => html`<article><small>${b.goc}</small><h3>${b.tieu}</h3><p>${b.nd}</p><button type="button" class="nut be" data-ld-bai="${i}">${icon('chep')}<span>Chép bài</span></button></article>`)}</div></section>`,
  phim: t => html`<section class="khoi"><div class="khoi-dau"><h2>Video quảng cáo</h2></div>${t.video.map(v => html`<div class="lqc-phim"><div><h3>${v.ten}</h3><p class="mo">${v.dai}, khổ dọc</p>${v.link ? ld.link(v.link, 'Mở trên Drive') : html`<p class="mo">Chưa có link video.</p>`}</div><ol>${v.canh.map(c => { const [khi, ...con] = c.split(': '); return html`<li><b>${khi}</b><span>${hoaDau(con.join(': '))}</span></li>`; })}</ol></div>`)}</section>`,
  so: t => { const s = t.so, o = (n, v, p = '') => html`<div><dt>${n}</dt><dd class="so">${ld.co(v)}</dd>${p ? html`<small class="mo">${p}</small>` : ''}</div>`, pt = v => v == null ? null : `${fmt.so(v)}%`, ghi = v => s.ngay ? v : null, noi = v => t.form_id ? fmt.so(v) : null;
    return html`<section class="khoi"><div class="khoi-dau"><h2>Số chạy</h2><button type="button" class="nut be" data-ld-ghi>${icon('them')}<span>Ghi số một ngày</span></button></div>
      <dl class="lqc-so">${o('Tiền đã chi', ghi(fmt.tien(s.chi)), s.ngay ? `${s.ngay} ngày đã ghi` : '')}${o('Giá mỗi khách', s.gia == null ? null : fmt.tien(s.gia), s.gia == null ? '' : `${fmt.so(s.trong_ky)} khách trong những ngày đó`)}${o('Khách để lại số', noi(s.tong), t.form_id ? `Bản A ${fmt.so(s.a)}, bản B ${fmt.so(s.b)}` : 'Chưa nối nơi nhận')}${o('Đã liên hệ', noi(s.da_goi), t.form_id ? `${fmt.so(s.hen)} đang trao đổi hoặc đã chốt` : '')}${o('Bấm trên lượt hiện', pt(s.ti_bam))}${o('Để lại số trên lượt bấm', pt(s.ti_de_lai))}</dl></section>`; },
};
