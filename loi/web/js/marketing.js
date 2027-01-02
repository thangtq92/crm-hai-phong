'use strict';
/* Marketing: thứ dùng chung cho ba màn, và màn Nội dung và kênh. Tệp nằm ở Drive, phần mềm chỉ giữ link */
const Mkt = (() => {
  const NEN = { facebook: ['FB', 'Facebook'], youtube: ['YT', 'YouTube'], tiktok: ['TT', 'TikTok'], tiktok_shop: ['TS', 'TikTok Shop'], shopee: ['SP', 'Shopee'], google: ['GG', 'Google'], khac: ['..', 'Khác'] };
  const nen = n => html`<span class="mk-nen">${App.logo(n, NEN[n]?.[1]) || App.logo('khac')}</span>`;
  /* Kênh Facebook gọi theo số thứ tự Page, kênh khác gọi tên gọn; tên đầy đủ khi rê chuột hoặc chạm */
  let gonKenh = App.tenGon; const datKenh = ds => { gonKenh = App.tenGonDs(ds.map(k => k.ten)); }; /* hai kênh khác tên không ra cùng một chữ */
  const oKenh = (n, ten, id = '') => n === 'facebook' ? App.oPage(ten, 'kenh:' + id) : App.oTen(ten, gonKenh(ten));
  /* Nhận loại link để hiện đúng tên, và đổi sang trang xem gọn của Drive */
  const link = u => {
    let l; try { l = new URL(u); } catch { return null; } if (l.protocol !== 'https:') return null;
    const h = l.hostname.replace(/^www\./, ''), id = l.pathname.match(/\/d\/([\w-]{10,})/)?.[1] || (/(open|uc)$/.test(l.pathname) && /^[\w-]{10,}$/.test(l.searchParams.get('id') || '') ? l.searchParams.get('id') : '');
    if (h === 'drive.google.com') return /\/folders\//.test(l.pathname) ? { ten: 'Thư mục Drive', icon: 'hop', xem: u } : { ten: 'Tệp trên Drive', icon: 'tai', xem: id ? `https://drive.google.com/file/d/${id}/preview` : u };
    if (h === 'docs.google.com') return { ten: l.pathname.startsWith('/spreadsheets') ? 'Google Sheet' : l.pathname.startsWith('/presentation') ? 'Google Slides' : 'Google Docs', icon: 'viec', xem: u };
    if (/(^|\.)youtube\.com$|^youtu\.be$/.test(h)) return { ten: 'Video YouTube', icon: 'phai', xem: u };
    return { ten: h, icon: 'ra', xem: u };
  };
  /* Nút xem link: mở thẻ mới vì phần mềm đang chặn khung nhúng từ trang ngoài */
  const oLink = (u, ten = '') => { const l = u && link(u); return l ? html`<a class="mk-link" href="${l.xem}" target="_blank" rel="noopener noreferrer" title="${u}">${icon(l.icon)}<span class="cat">${ten || l.ten}</span><b>Xem</b></a>` : ''; };
  /* Soi câu cấm ngay khi gõ, dùng đúng danh sách và mẫu của máy chủ */
  const soi = (m, chu, n = '', gia = true) => {
    const gon = s => m.kieu_dau.reduce((t, [a, b]) => t.replaceAll(a, b), String(s || '').normalize('NFC').toLowerCase().split(/\s+/).filter(Boolean).join(' ')), re = s => new RegExp(m.dau + s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + m.cuoi);
    let s = gon(chu); const kq = [];
    for (const l of m.lanh) s = s.replace(new RegExp(re(l).source, 'g'), ' ');
    for (const c of m.cam) if (gon(c) && re(gon(c)).test(s)) kq.push(`Câu cấm "${c}"`);
    for (const [mau, ten] of [...(gia ? m.gia : []), ...(n === 'facebook' ? m.fb : [])]) if (!kq.includes(ten) && new RegExp(mau).test(s)) kq.push(ten);
    return kq;
  };
  const sach = q => Object.fromEntries(Object.entries(q).filter(([, v]) => v !== '' && v != null));
  /* Hộp nạp từ Google Sheet. muc = [[loai, tên tab, chữ giải thích]] */
  const napSheet = async (muc, xong) => {
    let dau = muc[0][0], co = false;
    const d = App.modal({ tieuDe: 'Nạp từ Google Sheet', rong: 'rong', than: html`${muc.length > 1 ? html`<div class="tab mk-tab-sheet" role="group" aria-label="Nạp bảng nào">${muc.map(([k, t]) => html`<button type="button" data-sheet="${k}">${t}</button>`)}</div>` : ''}<div data-khung></div>` });
    d.addEventListener('close', () => { if (co) xong(); });
    const mo = async k => {
      dau = k; $$('[data-sheet]', d).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.sheet === k)));
      const tt = await api.get('/api/nhap_sheet', { loai: k }); if (dau !== k) return;
      const cu = $('[data-khung]', d), khung = document.createElement('div'); khung.dataset.khung = ''; cu.replaceWith(khung);
      App.oSheet(khung, { loai: k, tt, goi: muc.find(m => m[0] === k)[2], xong: () => { co = true; } });
    };
    on(d, 'click', '[data-sheet]', b => mo(b.dataset.sheet).catch(e => App.toast(e.message, 'loi')));
    await mo(dau).catch(e => App.toast(e.message, 'loi'));
  };
  /* Nút phụ ở chân hộp thoại */
  const nutChan = (d, ten, lam, lop = '') => { const b = document.createElement('button'); b.type = 'button'; b.className = 'nut ' + lop; b.textContent = ten; b.addEventListener('click', () => lam(b)); $('footer', d).insertBefore(b, $('footer .chinh', d)); return b; };
  /* Thanh tiến độ chia phần: [[số, loại]]. loại: xong (xanh lá), hen (xanh), duyet (vàng), thieu (đỏ nhạt), cho (xám) */
  const chia = (ds, chu = '') => html`<span class="mk-chia" ${chu ? html`title="${chu}"` : ''} aria-hidden="true">${ds.filter(([n]) => n > 0).map(([n, l]) => html`<i class="${l}" style="flex:${n}"></i>`)}</span>`;
  return { NEN, nen, oKenh, datKenh, link, oLink, soi, sach, napSheet, nutChan, chia };
})();

(() => {
  const { nen, oKenh, oLink, soi, sach, napSheet, nutChan, chia } = Mkt, MAN = 'mkt-noi-dung';
  const MAU = { 'Chờ duyệt': 'chu-y', 'Đã duyệt': 'dang', 'Đã đăng': 'tot' }, nhan = t => html`<span class="tt ${MAU[t] || ''}">${t}</span>`;
  const MAU_K = { 'Đang chạy': 'tot', 'Đang chuẩn bị': 'chu-y' };
  const gioHen = h => h ? h.slice(11, 16) : '', bayGio = () => homNay() + 'T' + new Date().toTimeString().slice(0, 5);
  const THU = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'];
  let kn = null; // kênh, giai đoạn, mẫu soi: lấy mới mỗi lần vẽ màn

  /* ---------- Đánh dấu đã đăng, duyệt, trả lại ---------- */
  const daDang = (d, xong) => {
    const luc = d.hen && d.hen <= bayGio() ? d.hen : bayGio();
    App.modal({
      tieuDe: 'Đánh dấu đã đăng', rong: 'nho', nut: 'Đã đăng',
      than: html`<p class="mo mk-duoi">${d.chu_de ? d.chu_de + ', ' : ''}${d.kenh}</p><div class="luoi mot">${o('Link bài vừa đăng', html`<input type="url" name="link" inputmode="url" autocomplete="off" placeholder="https://...">`, { bat: true, goi: 'Mở bài trên kênh, chép link rồi dán vào đây' })}
        <div class="luoi mk-hai">${o('Ngày đăng', oNgay('ngay', luc.slice(0, 10), { max: homNay() }))}${o('Giờ', html`<input type="time" name="gio" value="${luc.slice(11)}">`)}</div></div>`,
      luu: async f => { await api.post('/api/mkt/dang/xong', { id: d.id, link: f.link, luc: f.ngay && f.gio ? `${f.ngay}T${f.gio}` : '' }); App.toast('Đã ghi nhận bài đăng'); xong(); },
    });
  };
  const traLai = (d, xong) => App.modal({
    tieuDe: 'Trả lại để sửa', rong: 'nho', nut: 'Trả lại', than: o('Cần sửa gì', html`<textarea name="ly_do" rows="3"></textarea>`, { bat: true }),
    luu: async f => { await api.post('/api/mkt/dang/duyet', { ds: [{ id: d.id, ban: d.ban }], dat: false, ly_do: f.ly_do }); App.toast('Đã trả lại'); xong(); },
  });

  /* ---------- Xem một bài: từng kênh một khối, nút đúng bước đang tới ---------- */
  const xemBai = async id => {
    let b, doi = false; try { b = await api.get('/api/mkt/bai/mot', { id }); } catch (e) { return App.toast(e.message, 'loi'); }
    const khoi = d => html`<section class="mk-kenh" data-d="${d.id}"><div class="mk-kenh-dau">${nen(d.nen)}<b>${oKenh(d.nen, d.kenh, d.kenh_id)}</b>${nhan(d.trang_thai)}</div>
      <p class="mk-gio so">${icon('lich')}${d.trang_thai === 'Đã đăng' ? `Đăng ${gioHen(d.dang_luc)} ${fmt.ngay(d.dang_luc)}` : d.hen ? `Hẹn ${gioHen(d.hen)}, ${thuNgay(d.hen.slice(0, 10))}` : 'Chưa hẹn giờ'}</p>
      ${d.ly_do ? html`<div class="nhac vang">${icon('canh')}<span><b>Bị trả lại:</b> ${d.ly_do}</span></div>` : ''}
      ${d.thieu.length ? html`<div class="nhac do">${icon('canh')}<span>${d.thieu.join('. ')}</span></div>` : ''}
      ${d.tieu_de ? html`<p><b>${d.tieu_de}</b></p>` : ''}${d.caption ? html`<p class="xuong mk-caption">${d.caption}</p>` : ''}
      ${d.dsp || d.cai_dat ? html`<p class="mo">${[d.dsp && 'Danh sách phát: ' + d.dsp, d.cai_dat && 'Cài đặt: ' + d.cai_dat].filter(Boolean).join('. ')}</p>` : ''}
      <div class="nhom-nut">${d.trang_thai === 'Chưa đăng' && App.co('ghi') ? html`<button type="button" class="nut chinh" data-gui ${d.thieu.length ? 'disabled' : ''}>Gửi duyệt</button>` : ''}
        ${d.trang_thai === 'Chờ duyệt' ? App.co('mkt_duyet') ? html`${b.tu_duyet === 'chan' ? html`<span class="mo">Bài của bạn, nhờ người duyệt khác</span>` : html`<button type="button" class="nut chinh" data-duyet ${d.thieu.length ? 'disabled' : ''}>Duyệt</button>`}<button type="button" class="nut" data-tra>Trả lại</button>` : html`<span class="mo">Đang chờ quản lý duyệt</span>` : ''}
        ${App.co('ghi') && (d.trang_thai === 'Đã duyệt' || d.trang_thai === 'Đã đăng' && !d.link) ? html`<button type="button" class="nut chinh" data-xong>${d.trang_thai === 'Đã đăng' ? 'Thêm link bài' : 'Đánh dấu đã đăng'}</button>` : ''}
        ${d.caption ? html`<button type="button" class="nut" data-chep>${icon('chep')}Chép caption</button>` : ''}${oLink(d.link, 'Bài đã đăng')}
        ${d.trang_thai === 'Đã đăng' && App.co('mkt_duyet') ? html`<button type="button" class="nut phu" data-lui>Bỏ đánh dấu</button>` : ''}</div></section>`;
    const than = () => html`<div class="mk-bai-dau">${b.giai_doan ? html`<span class="tt moi">${b.giai_doan}</span>` : ''}${b.nhanh ? html`<span class="mo">${b.nhanh}</span>` : ''}${b.loai ? html`<span class="mo">${b.loai}</span>` : ''}</div>
      ${b.link ? oLink(b.link, 'Tư liệu: ' + (Mkt.link(b.link)?.ten || '')) : html`<div class="nhac vang">${icon('canh')}<span>Bài chưa có link tư liệu</span></div>`}
      ${b.muc_tieu ? html`<p><span class="mo">Mục tiêu:</span> ${b.muc_tieu}</p>` : ''}${b.ghi_chu ? html`<p class="xuong"><span class="mo">Ghi chú:</span> ${b.ghi_chu}</p>` : ''}
      ${b.dang.map(khoi)}
      ${App.co('ghi') ? html`<div class="nhom-nut mk-chan"><button type="button" class="nut" data-sua>${icon('sua')}Sửa bài</button>${b.dang.some(d => d.trang_thai === 'Đã đăng') ? '' : html`<button type="button" class="nut phu" data-xoa>${icon('xoa')}Xóa</button>`}</div>` : ''}`;
    const d = App.modal({ tieuDe: b.chu_de, keo: true, rong: 'mk-xem', than: than() }), host = $('.than', d);
    const lai = async () => { doi = true; try { b = await api.get('/api/mkt/bai/mot', { id }); ve(host, than()); } catch (e) { App.toast(e.message, 'loi'); } };
    const cua = n => b.dang.find(x => x.id === +n.closest('[data-d]').dataset.d);
    d.addEventListener('close', () => { if (doi) App.lamMoi(); });
    on(d, 'click', '[data-gui]', n => App.lam(n, async () => { await api.post('/api/mkt/dang/gui', { ids: [cua(n).id] }); await lai(); }, 'Đã gửi duyệt'));
    on(d, 'click', '[data-duyet]', n => App.lam(n, async () => { const x = cua(n); try { await api.post('/api/mkt/dang/duyet', { ds: [{ id: x.id, ban: x.ban }], dat: true }); } catch (e) { if (e.ma === 409) await lai(); throw e; } await lai(); }, 'Đã duyệt'));
    on(d, 'click', '[data-tra]', n => traLai(cua(n), lai));
    on(d, 'click', '[data-xong]', n => daDang(cua(n), lai));
    on(d, 'click', '[data-lui]', async n => { const x = cua(n); if (await App.hoi('Bỏ đánh dấu đã đăng?', { nut: 'Bỏ đánh dấu', giaiThich: 'Bài về trạng thái Đã duyệt, link bài đăng bị gỡ ra.' })) App.lam(null, async () => { await api.post('/api/mkt/dang/lui', { id: x.id }); await lai(); }); });
    on(d, 'click', '[data-chep]', n => App.chep([cua(n).tieu_de, cua(n).caption].filter(Boolean).join('\n\n'), 'Đã chép caption'));
    on(d, 'click', '[data-sua]', () => { doi = false; d.close(); suaBai(b); });
    on(d, 'click', '[data-xoa]', async n => { if (await App.hoi('Xóa bài này?', { nut: 'Xóa', nguy: true, giaiThich: 'Tệp trên Drive không bị xóa.' })) App.lam(n, async () => { await api.post('/api/mkt/bai/xoa', { id }); doi = true; d.close(); }, 'Đã xóa'); });
  };

  /* ---------- Thêm, sửa bài ---------- */
  const suaBai = (b = null, { ngay = '' } = {}) => {
    const cu = Object.fromEntries((b?.dang || []).map(d => [d.kenh_id, d])), kenh = kn.ds.filter(k => cu[k.id] || k.trang_thai !== 'Tạm ngưng');
    if (!kenh.length) return App.hoi('Chưa có kênh nào', { nut: 'Thêm kênh', giaiThich: 'Thêm trang hoặc kênh trước, rồi soạn bài cho kênh đó.' }).then(r => r && suaKenh());
    const khoi = k => {
      const d = cu[k.id], xong = d?.trang_thai === 'Đã đăng', gio = k.gio.split(', ').filter(Boolean), n = d ? d.hen.slice(0, 10) : ngay, yt = k.nen === 'youtube';
      return html`<section class="mk-kenh" data-k="${k.id}" ${d ? '' : 'hidden'}><div class="mk-kenh-dau">${nen(k.nen)}<b>${oKenh(k.nen, k.ten, k.id)}</b>${d ? nhan(d.trang_thai) : ''}</div>
        ${xong ? html`<p class="mo">Đã đăng nên không sửa được nữa.</p>` : html`
        ${yt ? o('Tiêu đề video', html`<input name="tieu_de_${k.id}" value="${d?.tieu_de || ''}" maxlength="300">`, { bat: true }) : ''}
        ${o(yt ? 'Mô tả' : 'Caption', html`<textarea name="caption_${k.id}" rows="5" data-caption>${d?.caption || ''}</textarea>`, { bat: true })}
        <p class="mk-soi" data-soi role="status" hidden></p>
        <div class="luoi mk-hai">${o('Ngày đăng', oNgay('ngay_' + k.id, n))}${o('Giờ đăng', html`<input type="time" name="gio_${k.id}" value="${gioHen(d?.hen)}">`)}</div>
        ${gio.length ? html`<div class="cac-chon mk-gio-san">${gio.map(g => html`<button type="button" class="nut be" data-gio="${g}">${g}</button>`)}</div>` : ''}
        ${yt ? html`<div class="luoi mk-hai">${o('Danh sách phát', html`<input name="dsp_${k.id}" value="${d?.dsp || ''}">`)}${o('Cài đặt khi đăng', html`<input name="cai_dat_${k.id}" value="${d?.cai_dat || ''}">`)}</div>` : ''}`}</section>`;
    };
    let gui = false;
    const them = b && (b.nhanh || b.muc_tieu || b.loai || b.ghi_chu);
    const lay = (d, k, t) => $(`[name="${t}_${k}"]`, d)?.value.trim() || '';
    const m = App.modal({
      tieuDe: b ? 'Sửa bài' : 'Thêm bài đăng', rong: 'rong', nut: 'Lưu',
      than: html`<div class="luoi">${o('Chủ đề bài', html`<input name="chu_de" value="${b?.chu_de || ''}" maxlength="300" placeholder="Ví dụ: 3 điều khách hay hỏi trước khi mua">`, { bat: true, ca: true })}
          ${o('Link tư liệu trên Drive', html`<input type="url" name="link" inputmode="url" autocomplete="off" value="${b?.link || ''}" placeholder="https://drive.google.com/...">`, { goi: 'Một ảnh hoặc video dùng chung cho mọi kênh' })}
          ${o('Giai đoạn', chon('giai_doan', kn.giai_doan, b?.giai_doan, { rong: 'Chưa chọn' }))}</div>
        <details class="mk-them" ${them ? 'open' : ''}><summary>Thêm nhánh, mục tiêu, ghi chú</summary><div class="luoi">${o('Nhánh', html`<input name="nhanh" value="${b?.nhanh || ''}">`)}${o('Loại', html`<input name="loai" value="${b?.loai || ''}" placeholder="Ảnh, video ngắn...">`)}
          ${o('Mục tiêu', html`<input name="muc_tieu" value="${b?.muc_tieu || ''}">`, { ca: true })}${o('Ghi chú', html`<textarea name="ghi_chu" rows="2">${b?.ghi_chu || ''}</textarea>`, { ca: true })}</div></details>
        <h3 class="mk-h3">Đăng ở kênh nào</h3><div class="cac-chon">${kenh.map(k => html`<label class="the-chon"><input type="checkbox" name="kenh" data-ds value="${k.id}" ${cu[k.id] ? 'checked' : ''} ${cu[k.id]?.trang_thai === 'Đã đăng' ? 'disabled' : ''}>${nen(k.nen)}${oKenh(k.nen, k.ten, k.id)}</label>`)}</div>
        ${kenh.map(khoi)}<div class="nhac vang" data-nhac hidden>${icon('canh')}<span></span></div>`,
      luu: async (f, d) => {
        const ds = $$('[data-k]:not([hidden])', d).map(s => { const k = +s.dataset.k, c = cu[k], n = lay(d, k, 'ngay'), g = lay(d, k, 'gio'); if (c?.trang_thai === 'Đã đăng') return { kenh_id: k, caption: c.caption, tieu_de: c.tieu_de, dsp: c.dsp, cai_dat: c.cai_dat, hen: c.hen }; if (!!n !== !!g) throw new Error(`Kênh ${kenh.find(x => x.id === k).ten}: chọn đủ cả ngày và giờ đăng`); return { kenh_id: k, caption: lay(d, k, 'caption'), tieu_de: lay(d, k, 'tieu_de'), dsp: lay(d, k, 'dsp'), cai_dat: lay(d, k, 'cai_dat'), hen: n ? `${n}T${g}` : '' }; });
        const g = gui; gui = false;
        const kq = await api.post('/api/mkt/bai/luu', { id: b?.id, ban: b?.ban, chu_de: f.chu_de, link: f.link, giai_doan: f.giai_doan, nhanh: f.nhanh, loai: f.loai, muc_tieu: f.muc_tieu, ghi_chu: f.ghi_chu, dang: ds, gui: g });
        App.toast(kq.loi.length ? 'Đã lưu, còn chỗ cần bổ sung mới gửi duyệt được' : g && kq.da_gui ? 'Đã lưu và gửi duyệt' : kq.lui.length ? `Đã lưu. ${kq.lui.join(', ')} cần duyệt lại vì nội dung đổi` : 'Đã lưu', kq.loi.length ? 'loi' : 'ok');
        App.lamMoi(); if (kq.loi.length) xemBai(kq.id);
      },
    });
    nutChan(m, 'Lưu và gửi duyệt', () => { gui = true; $('form', m).requestSubmit(); setTimeout(() => { gui = false; }, 0); });
    const kiem = () => {
      const hien = $$('[data-k]:not([hidden])', m).map(s => ({ s, k: kenh.find(x => x.id === +s.dataset.k) })).filter(x => $('[data-caption]', x.s)), nhac = [];
      for (const { s, k } of hien) {
        const p = $('[data-soi]', s), v = soi(kn.soi, lay(m, k.id, 'tieu_de') + '\n' + lay(m, k.id, 'caption'), k.nen);
        p.hidden = !v.length; p.textContent = v.length ? 'Cần sửa: ' + v.join('. ') : '';
      }
      const fb = hien.filter(x => x.k.nen === 'facebook');
      fb.forEach((x, i) => fb.slice(i + 1).forEach(y => {
        const c = z => lay(m, z.k.id, 'caption'), h = z => lay(m, z.k.id, 'ngay') && lay(m, z.k.id, 'gio') ? Date.parse(lay(m, z.k.id, 'ngay') + 'T' + lay(m, z.k.id, 'gio')) : 0;
        if (c(x) && c(x) === c(y)) nhac.push(`${x.k.ten} và ${y.k.ten} đang dùng chung một caption, mỗi trang cần một caption khác`);
        if (h(x) && h(y) && Math.abs(h(x) - h(y)) < 36e5) nhac.push(`${x.k.ten} và ${y.k.ten} đăng cách nhau chưa tới 1 tiếng`);
      }));
      $('[data-nhac]', m).hidden = !nhac.length; $('[data-nhac] span', m).textContent = nhac.join('. ');
    };
    m.addEventListener('input', tre(kiem, 200)); m.addEventListener('change', kiem);
    on(m, 'change', '[name=kenh]', c => { const s = $(`[data-k="${c.value}"]`, m); s.hidden = !c.checked; if (c.checked && innerWidth > 860) $('textarea', s)?.focus(); kiem(); });
    on(m, 'click', '[data-gio]', n => { const k = n.closest('[data-k]').dataset.k, i = $(`[name="gio_${k}"]`, m), d = $(`[name="ngay_${k}"]`, m); i.value = n.dataset.gio; if (!d.value) d.value = n.dataset.gio > bayGio().slice(11) ? homNay() : congNgay(homNay(), 1); for (const e of [i, d]) e.dispatchEvent(new Event('change', { bubbles: true })); });
    kiem();
  };

  /* ---------- Kênh, người theo dõi, câu cấm ---------- */
  const suaKenh = (k = null) => {
    const m = App.modal({
      tieuDe: k ? 'Sửa kênh' : 'Thêm kênh', nut: 'Lưu',
      than: html`<div class="luoi">${o('Tên kênh', html`<input name="ten" value="${k?.ten || ''}" maxlength="80">`, { bat: true })}${o('Nền tảng', chon('nen', Object.entries(kn.nen), k?.nen || 'facebook'))}
        ${o('Link kênh', html`<input type="url" name="link" inputmode="url" autocomplete="off" value="${k?.link || ''}" placeholder="https://...">`, { ca: true })}
        ${o('Người phụ trách', nvChon('phu_trach', k?.phu_trach, { rong: 'Chưa giao' }))}${o('Tình trạng', chon('trang_thai', kn.trang_thai, k?.trang_thai))}
        ${o('Chỉ tiêu bài mỗi ngày', html`<input type="number" name="chi_tieu" inputmode="numeric" min="0" max="50" value="${k?.chi_tieu ?? 1}">`, { goi: 'Để 0 nếu chưa đặt chỉ tiêu, kênh sẽ không bị nhắc thiếu bài' })}
        ${o('Giờ đăng quen thuộc', html`<input name="gio" value="${k?.gio || ''}" placeholder="11:30, 20:00">`)}${o('Ghi chú', html`<textarea name="ghi_chu" rows="2">${k?.ghi_chu || ''}</textarea>`, { ca: true })}</div>`,
      luu: async f => { const r = await api.post('/api/mkt/kenh/luu', { ...f, id: k?.id }); if (r.page_so) App.meta.page_so = r.page_so; App.toast('Đã lưu kênh'); App.lamMoi(); },
    });
    if (k && App.co('mkt_duyet')) nutChan(m, 'Xóa', async n => { if (await App.hoi('Xóa kênh này?', { nut: 'Xóa', nguy: true, giaiThich: 'Chỉ xóa được kênh chưa có bài nào.' })) App.lam(n, async () => { await api.post('/api/mkt/kenh/xoa', { id: k.id }); m.dong(); App.lamMoi(); }, 'Đã xóa kênh'); }, 'phu');
  };
  const nhapTheoDoi = () => App.modal({
    tieuDe: 'Người theo dõi', nut: 'Lưu',
    than: html`${o('Ngày', oNgay('ngay', homNay(), { max: homNay() }))}<div class="mk-theo-doi">${kn.ds.filter(k => k.trang_thai !== 'Tạm ngưng').map(k => html`<label>${nen(k.nen)}<span>${oKenh(k.nen, k.ten, k.id)}${k.theo_doi != null ? html`<small class="mo">${fmt.so(k.theo_doi)} ngày ${fmt.ngayNgan(k.theo_doi_ngay)}</small>` : ''}</span><input type="number" min="0" inputmode="numeric" name="so_${k.id}" aria-label="Người theo dõi ${k.ten}"></label>`)}</div><p class="mo">Ô nào chưa xem thì để trống.</p>`,
    luu: async f => { await api.post('/api/mkt/theo_doi/luu', { ngay: f.ngay, ds: kn.ds.map(k => ({ kenh_id: k.id, so: f['so_' + k.id] })).filter(x => x.so) }); App.toast('Đã lưu'); App.lamMoi(); },
  });
  const cauCam = () => {
    const sua = App.co('mkt_duyet');
    App.modal({
      tieuDe: 'Câu cấm trong bài', nut: 'Lưu',
      than: html`<p class="mo mk-duoi">Bài có một trong các câu này, có giá, số tiền hoặc phần trăm giảm thì không gửi duyệt được. Trang Facebook còn không được ghi địa chỉ, số điện thoại.</p>${o('Mỗi dòng một câu', html`<textarea name="ds" rows="12" class="mk-cau-cam" ${sua ? '' : 'readonly'}>${kn.soi.cam.join('\n')}</textarea>`)}${sua ? '' : html`<p class="mo">Chỉ người có quyền duyệt bài mới sửa được danh sách này.</p>`}`,
      luu: sua ? async f => { await api.post('/api/mkt/cau_cam/luu', { ds: f.ds.split('\n') }); App.toast('Đã lưu'); App.lamMoi(); } : undefined,
    });
  };

  /* ---------- Các phần của màn ---------- */
  const tre_ = d => d.hen && d.hen <= bayGio() && d.trang_thai !== 'Đã đăng', kenhNuoi = () => kn.ds.filter(k => k.trang_thai === 'Đang chạy' && k.chi_tieu > 0), cong = (ds, f) => ds.reduce((t, x) => t + f(x), 0);
  const kho = q => '#mkt-noi-dung?' + new URLSearchParams({ tab: 'kho', ...q }), MAU_BUOC = { 'Chưa đăng': 'cho', 'Chờ duyệt': 'duyet', 'Đã duyệt': 'hen', 'Đã đăng': 'xong' };
  /* Bốn ô đầu màn cùng đơn vị bài. Điện thoại bỏ ô bằng 0 cho gọn */
  const oDau = v => {
    const nuoi = kenhNuoi(), ct = cong(nuoi, k => k.chi_tieu), thieu = cong(nuoi, k => k.thieu), hen = cong(nuoi, k => Math.min(k.con_hen, k.thieu));
    const o4 = [
      ct && { n: 1, ten: 'Chỉ tiêu hôm nay', so: `${ct - thieu}/${ct} bài`, icon: thieu ? 'lich' : 'xong', mau: thieu ? 'xanh' : 'la', phu: thieu ? hen ? `Đã hẹn thêm ${hen} bài` : 'Chưa hẹn thêm bài nào' : 'Đủ bài cho mọi kênh', tia: chia([[ct - thieu, 'xong'], [hen, 'hen'], [thieu - hen, 'thieu']]) },
      { n: v.so_toi_gio, ten: 'Tới giờ, trễ đăng', so: fmt.so(v.so_toi_gio) + ' bài', icon: v.so_toi_gio ? 'canh' : 'xong', mau: v.so_toi_gio ? 'do' : 'la', phu: v.so_toi_gio ? 'Xử lý ngay' : 'Không có bài trễ', href: v.so_toi_gio ? kho({ can: 'tre' }) : '' },
      { n: v.cho_duyet, ten: App.co('mkt_duyet') ? 'Chờ bạn duyệt' : 'Đang chờ duyệt', so: fmt.so(v.cho_duyet) + ' bài', icon: v.cho_duyet ? 'dong_ho' : 'xong', mau: v.cho_duyet ? 'vang' : 'la', phu: v.cho_duyet ? 'Bấm để xem' : 'Đã duyệt hết', href: v.cho_duyet ? kho({ tt: 'Chờ duyệt' }) : '' },
      { n: v.thieu_link, ten: 'Thiếu link tư liệu', so: fmt.so(v.thieu_link) + ' bài', icon: v.thieu_link ? 'hop' : 'xong', mau: v.thieu_link ? 'vang' : 'la', phu: v.thieu_link ? 'Chưa gửi duyệt được' : 'Đủ tư liệu', href: v.thieu_link ? kho({ can: 'link' }) : '' },
    ].filter(x => x && (x.n || !dienThoai()));
    return o4.length ? html`<div class="dai-so mk-o">${o4.map(oSo)}</div>` : html`<p class="nhac mk-du mk-nhac">${icon('xong')}<span>Không còn bài trễ, bài chờ duyệt hay thiếu tư liệu</span></p>`;
  };
  const viecNgay = v => {
    const nuoi = kenhNuoi(), con = v.so_toi_gio - v.toi_gio.length;
    const dong = v.toi_gio.map(d => html`<li><button type="button" data-bai="${d.bai_id}">${nen(d.nen)}<span><b class="cat">${d.chu_de}</b><small>${oKenh(d.nen, d.kenh, d.kenh_id)}${d.so_kenh > 1 ? ` và ${d.so_kenh - 1} kênh khác` : ''}. ${d.trang_thai === 'Đã duyệt' ? 'Đã duyệt, đăng ngay' : d.trang_thai === 'Chờ duyệt' ? 'Còn chờ duyệt' : 'Chưa gửi duyệt'}</small></span><i class="so mk-tre">${gioHen(d.hen)}${d.hen.slice(0, 10) === homNay() ? '' : ' ' + fmt.ngayNgan(d.hen)}</i></button></li>`);
    const nhip = nuoi.map(k => {
      const hen = Math.min(k.con_hen, k.thieu), thieu = k.thieu - hen, phu = [!k.thieu ? 'Đủ bài' : thieu ? `Còn thiếu ${thieu} bài` : 'Đã hẹn đủ', k.bao_ngung && (k.ngung == null ? 'chưa ghi bài nào' : `${k.ngung} ngày không đăng`)].filter(Boolean).join(', ');
      return html`<li><a href="${kho({ kenh: k.id })}">${nen(k.nen)}<span><b class="cat">${oKenh(k.nen, k.ten, k.id)}</b><small class="${thieu ? 'mk-tre' : ''}">${phu}</small></span><span class="mk-nhip">${chia([[Math.min(k.hom_nay, k.chi_tieu), 'xong'], [hen, 'hen'], [thieu, 'thieu']])}</span><b class="so">${k.hom_nay}/${k.chi_tieu}</b></a></li>`;
    });
    return !dong.length && !nhip.length ? '' : html`<div class="mk-doi">${dong.length ? html`<section class="khoi mk-viec"><div class="khoi-dau"><h2>Đăng ngay</h2>${con > 0 ? html`<a href="${kho({ can: 'tre' })}">Xem thêm ${fmt.so(con)} bài</a>` : ''}</div><ul>${dong}</ul></section>` : ''}
      ${nhip.length ? html`<section class="khoi mk-viec"><div class="khoi-dau"><h2>Nhịp đăng hôm nay</h2><div class="mk-giai"><span><i class="xong"></i>Đã đăng</span><span><i class="hen"></i>Đã hẹn</span><span><i class="thieu"></i>Còn thiếu</span></div></div><ul>${nhip}</ul></section>` : ''}</div>`;
  };
  const veLich = (host, d) => {
    const nay = homNay();
    ve(host, html`<div class="mk-tuan"><button type="button" class="nut-icon" data-ngay="${congNgay(d.ngay, -7)}" aria-label="Tuần trước">${icon('trai')}</button><div class="mk-ngay" role="group" aria-label="Chọn ngày">${d.tuan.map((t, i) => html`<button type="button" data-ngay="${t.ngay}" aria-pressed="${String(t.ngay === d.ngay)}" class="${t.ngay === nay ? 'nay' : ''}" title="${thuNgay(t.ngay)}, ${t.so} bài"><small>${THU[i]}</small><b class="so">${t.ngay.slice(8)}</b>${t.so ? html`<i class="so">${t.so}<span class="an-chu"> bài</span></i>` : ''}</button>`)}</div><button type="button" class="nut-icon" data-ngay="${congNgay(d.ngay, 7)}" aria-label="Tuần sau">${icon('phai')}</button></div>
      <div class="khoi-dau"><h2>${d.ngay === nay ? 'Hôm nay' : thuNgay(d.ngay)} ${dem(d.ds.length)}</h2>${d.ngay === nay ? '' : html`<button type="button" class="nut be" data-ngay="${nay}">Về hôm nay</button>`}</div><div data-ds></div>`);
    if (!d.ds.length) return ve($('[data-ds]', host), html`<div class="khoi mk-trong">${trong(d.ngay === nay ? 'Hôm nay chưa hẹn bài nào' : 'Ngày này chưa hẹn bài nào', '', App.co('ghi') ? html`<button type="button" class="nut chinh" data-them="${d.ngay}">Thêm bài cho ngày này</button>` : '')}</div>`);
    App.chiaTrang($('[data-ds]', host), d.ds, ds => html`<ul class="mk-lich">${ds.map(b => html`<li><button type="button" class="mk-lich-bai" data-bai="${b.bai_id}"><b class="so mk-luc ${tre_(b) ? 'tre' : MAU_BUOC[b.trang_thai]}">${gioHen(b.hen)}${tre_(b) ? html`<small>Trễ</small>` : ''}</b>${nen(b.nen)}<span><b>${b.chu_de}</b><small>${oKenh(b.nen, b.kenh, b.kenh_id)}${b.ly_do ? '. Bị trả lại: ' + b.ly_do : b.tu_lieu ? '' : '. Thiếu link tư liệu'}</small></span>${nhan(b.trang_thai)}</button>
      ${b.trang_thai === 'Đã duyệt' ? html`<div class="nhom-nut"><button type="button" class="nut be" data-chep="${b.id}">${icon('chep')}Chép caption</button>${oLink(b.tu_lieu, 'Tư liệu')}${App.co('ghi') ? html`<button type="button" class="nut be chinh" data-da-dang="${b.id}">Đã đăng</button>` : ''}</div>` : b.link ? html`<div class="nhom-nut">${oLink(b.link, 'Bài đã đăng')}</div>` : ''}</li>`)}</ul>`);
  };
  const veKho = (host, d, q) => {
    const loc = !!(q.q || q.kenh || q.tt || q.gd || q.can);
    ve(host, html`<div class="loc"><input type="search" name="q" value="${q.q || ''}" placeholder="Tìm chủ đề" aria-label="Tìm bài">
        ${chon('kenh', kn.ds.map(k => [k.id, k.ten]), q.kenh, { rong: 'Tất cả kênh', nhan: 'Kênh' })}${chon('tt', ['Chưa đăng', 'Chờ duyệt', 'Đã duyệt', 'Đã đăng'], q.tt, { rong: 'Tất cả trạng thái', nhan: 'Trạng thái' })}${chon('gd', kn.giai_doan, q.gd, { rong: 'Tất cả giai đoạn', nhan: 'Giai đoạn' })}
        ${q.can ? html`<button type="button" class="nut be" data-bo-can>${q.can === 'tre' ? 'Tới giờ hoặc trễ' : 'Thiếu link tư liệu'}${icon('dong')}</button>` : ''}</div>
      ${d.ds.length ? html`<div class="bang the">${phanTrang(d)}<table><thead><tr><th>Bài</th><th>Kênh</th><th>Tư liệu</th></tr></thead><tbody>${d.ds.map(b => html`<tr data-id="${b.id}" tabindex="0" data-enter><td class="dau-the mk-ten"><b>${b.chu_de}</b><small>${[b.giai_doan, b.nhanh, b.mau && 'dữ liệu mẫu'].filter(Boolean).join(', ')}</small>${b.dang.length ? html`<div class="mk-tien-do">${chia(Object.entries(MAU_BUOC).reverse().map(([t, l]) => [b.dang.filter(k => k.trang_thai === t).length, l]))}<small class="so">${b.dang.filter(k => k.trang_thai === 'Đã đăng').length}/${b.dang.length} kênh đã đăng</small></div>` : ''}</td>
        <td class="ca-dong"><div class="mk-cac-kenh">${b.dang.map(k => html`<span class="mk-kn">${nen(k.nen)}<span><b class="cat">${oKenh(k.nen, k.kenh, k.kenh_id)}</b><small class="so">${k.hen ? gioHen(k.hen) + ' ' + fmt.ngayNgan(k.hen) : 'chưa hẹn giờ'}</small></span>${tre_(k) ? html`<span class="tt xau">Trễ</span>` : ''}${nhan(k.trang_thai)}</span>`)}</div></td>
        <td class="ca-dong">${b.link ? oLink(b.link) : html`<span class="qua-han">Thiếu link</span>`}</td></tr>`)}</tbody></table></div>`
      : html`<div class="khoi">${loc ? trong('Không có bài nào khớp bộ lọc', '', html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>`) : trong('Chưa có bài nào', 'Thêm bài mới, hoặc nạp bảng bài đăng đang có trên Google Sheet.', App.co('ghi') ? html`<button type="button" class="nut chinh" data-them>Thêm bài</button>` : '')}</div>`}`);
  };
  const veKenh = (host, sua) => {
    ve(host, html`<div class="loc mk-nut-kenh">${sua ? html`<button type="button" class="nut" data-them-kenh>${icon('them')}Thêm kênh</button><button type="button" class="nut" data-theo-doi>Nhập người theo dõi</button>` : ''}<button type="button" class="nut" data-cau-cam>Câu cấm ${dem(kn.soi.cam.length)}</button></div><div data-ds></div>`);
    if (!kn.ds.length) return ve($('[data-ds]', host), html`<div class="khoi">${trong('Chưa có kênh nào', 'Thêm từng trang, kênh đang nuôi để theo dõi bài đăng mỗi ngày.')}</div>`);
    App.chiaTrang($('[data-ds]', host), kn.ds, ds => html`<div class="bang the mk-bk"><table><thead><tr><th>Kênh</th><th>Phụ trách</th><th class="phai-chu">Hôm nay</th><th class="phai-chu">7 ngày</th><th>Bài gần nhất</th><th class="phai-chu">Người theo dõi</th><th>Tình trạng</th></tr></thead><tbody>${ds.map(k => {
      const them = k.theo_doi != null && k.theo_doi_truoc != null ? k.theo_doi - k.theo_doi_truoc : 0;
      return html`<tr ${sua ? html`data-id="${k.id}" tabindex="0" data-enter` : ''}><td class="dau-the mk-ten"><div class="co-dd">${nen(k.nen)}<div><b>${oKenh(k.nen, k.ten, k.id)}</b><small>${k.gio ? 'Giờ đăng ' + k.gio : Mkt.NEN[k.nen][1]}</small></div></div>${k.link ? oLink(k.link, 'Mở kênh') : ''}</td>
        <td data-nhan="Phụ trách" class="${k.phu_trach ? '' : 'bo-dd'}">${k.phu_trach ? html`<span class="co-dd">${ddNV(k.phu_trach)}${App.tenNV(k.phu_trach)}</span>` : html`<span class="mo">Chưa giao</span>`}</td>
        <td class="phai-chu so" data-nhan="Hôm nay"><b class="${k.thieu ? 'qua-han' : ''}">${k.hom_nay}${k.chi_tieu ? '/' + k.chi_tieu : ''}</b></td><td class="phai-chu so" data-nhan="7 ngày">${k.bay_ngay}${k.chi_tieu ? html`<span class="mo">/${k.chi_tieu * 7}</span>${chia([[Math.min(k.bay_ngay, k.chi_tieu * 7), 'xong'], [Math.max(0, k.chi_tieu * 7 - k.bay_ngay), 'cho']])}` : ''}</td>
        <td data-nhan="Bài gần nhất"><span class="${k.bao_ngung ? 'qua-han' : ''}">${k.cuoi ? k.ngung ? `${k.ngung} ngày trước` : 'Hôm nay' : 'Chưa có'}</span>${k.bao_ngung ? html`<small class="qua-han">Đang ngưng đăng</small>` : ''}</td>
        <td class="phai-chu so ${k.theo_doi != null ? '' : 'bo-dd'}" data-nhan="Người theo dõi">${k.theo_doi != null ? html`${fmt.so(k.theo_doi)}<small>${them ? (them > 0 ? 'thêm ' : 'giảm ') + fmt.so(Math.abs(them)) + ' trong 7 ngày' : 'ngày ' + fmt.ngayNgan(k.theo_doi_ngay)}</small>` : html`<span class="mo">Chưa nhập</span>`}</td>
        <td class="goc-the"><span class="tt ${MAU_K[k.trang_thai] || ''}">${k.trang_thai}</span></td></tr>`;
    })}</tbody></table></div>`);
  };

  App.page(MAN, {
    ten: 'Nội dung và kênh', icon: 'sua',
    async render(el, q) {
      const tab = ['kho', 'kenh'].includes(q.tab) ? q.tab : 'lich', ngay = /^\d{4}-\d\d-\d\d$/.test(q.ngay || '') ? q.ngay : homNay(), moi = soDong(), sua = App.co('ghi');
      const [v, k, d] = await Promise.all([api.get('/api/mkt/viec'), api.get('/api/mkt/kenh'), tab === 'lich' ? api.get('/api/mkt/lich', { ngay }) : tab === 'kho' ? api.get('/api/mkt/bai', { q: q.q, kenh: q.kenh, tt: q.tt, gd: q.gd, can: q.can, trang: q.trang, moi }) : null]);
      kn = k; Mkt.datKenh(k.ds);
      const di = them => App.diToi(MAN, sach({ ...q, tab, ...them }));
      ve(el, html`<div class="dau mk-dau"><div><h1>Nội dung và kênh</h1><p>Một tư liệu, nhiều kênh. Tệp để ở Drive, đây giữ link</p></div>${sua ? html`<button type="button" class="nut mk-gon" data-nap title="Nạp từ Google Sheet" aria-label="Nạp từ Sheet">${icon('len')}<span>Nạp từ Sheet</span></button><button type="button" class="nut chinh" data-them>${icon('them')}Thêm bài</button>` : ''}</div>
        ${tab === 'lich' || !dienThoai() ? oDau(v) : ''}<div class="tab gach" role="group" aria-label="Phần của màn">${[['lich', 'Lịch đăng'], ['kho', 'Kho bài'], ['kenh', html`Kênh ${dem(k.ds.length)}`]].map(([i, t]) => html`<button type="button" data-tab="${i}" aria-pressed="${String(i === tab)}">${t}</button>`)}</div><div data-phan></div>`);
      const p = $('[data-phan]', el);
      if (tab === 'lich') { ve(p, html`${viecNgay(v)}<div data-lich></div>`); veLich($('[data-lich]', p), d); } else if (tab === 'kho') veKho(p, d, q); else veKenh(p, sua);
      on(el, 'click', '[data-tab]', b => App.diToi(MAN, { tab: b.dataset.tab }));
      on(el, 'click', '[data-ngay]', b => App.diToi(MAN, { tab: 'lich', ngay: b.dataset.ngay }));
      on(el, 'click', '[data-bai]', b => App.lam(b, () => xemBai(b.dataset.bai)));
      on(el, 'click', '[data-them]', b => suaBai(null, { ngay: b.dataset.them || (tab === 'lich' && ngay >= homNay() ? ngay : '') }));
      on(el, 'click', '[data-nap]', () => napSheet([['mkt_bai', 'Bảng bài đăng', 'Cần cột Chủ đề con, Media chung, và dưới tên từng trang có Caption, Đã đăng, Lịch đăng. Bài đã sửa trong CRM thì giữ bản CRM.'], ['mkt_yt', 'Bảng YouTube', 'Cần cột Tải video, Tiêu đề, Mô tả, Ngày giờ đăng, Trạng thái.']], () => App.lamMoi()));
      const lichD = i => d.ds.find(x => x.id === +i);
      on(el, 'click', '[data-chep]', b => App.chep(lichD(b.dataset.chep).caption, 'Đã chép caption'));
      on(el, 'click', '[data-da-dang]', b => daDang(lichD(b.dataset.daDang), () => App.lamMoi()));
      if (tab === 'kho') {
        on(p, 'click', 'tr[data-id]', (r, e) => { if (!e.target.closest('a')) App.lam(r, () => xemBai(r.dataset.id)); });
        on(p, 'change', '.loc select', s => di({ [s.name]: s.value, trang: '' }));
        on(p, 'change', '[name=q]', i => di({ q: i.value.trim(), trang: '' }));
        on(p, 'click', '[data-bo-can]', () => di({ can: '', trang: '' })); on(p, 'click', '[data-bo-loc]', () => App.diToi(MAN, { tab }));
        on(p, 'click', '.phan-trang [data-trang]', b => di({ trang: b.dataset.trang })); on(p, 'change', '.phan-trang [name=moi]', () => { if (q.trang) di({ trang: '' }); else App.lamMoi(); });
      }
      if (tab === 'kenh') {
        on(p, 'click', 'tr[data-id]', (r, e) => { if (!e.target.closest('a')) suaKenh(kn.ds.find(x => x.id === +r.dataset.id)); });
        on(p, 'click', '[data-them-kenh]', () => suaKenh()); on(p, 'click', '[data-theo-doi]', nhapTheoDoi); on(p, 'click', '[data-cau-cam]', cauCam);
      }
    },
  });
})();
