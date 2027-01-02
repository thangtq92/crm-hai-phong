'use strict';
/* Xưởng ấn phẩm: hộp một đơn. Ap.mo(id). Đơn đang chạy thì tự hỏi lại mỗi 10 giây, chỉ vẽ khi có gì khác; thẻ trình duyệt ẩn hoặc đóng hộp thì ngừng. */
(() => {
  const NHIP = 10000, BUOC = [['lam', 'Thợ làm'], ['soi_so', 'Soát số liệu'], ['soi_loi', 'Soát câu chữ'], ['chot', 'Chốt']], LAM = { xong: 'Xong', dang: 'Đang làm', hong: 'Bị dừng', cho: 'Chưa tới', bo: 'Đã hủy' };
  const chay = a => a.tt === 'cho_ai' || a.tt === 'dang', doi = a => chay(a) || a.tt === 'cho_duyet';
  const buoc = r => {
    const a = r.don, ds = BUOC.map(([k, ten]) => [ten, Tc.ttBuoc(r.buoc.find(b => b.k === k)?.tt)]);
    ds.push(['Duyệt', a.tt === 'dat' ? 'xong' : a.tt === 'cho_duyet' ? 'dang' : 'cho']);
    return html`<ol class="dv-buoc ap-buoc">${ds.map(([ten, t], i) => html`<li class="${{ xong: 'qua', dang: 'nay', hong: 'hong' }[t] || ''}"><i>${t === 'xong' ? icon('xong') : t === 'hong' ? icon('canh') : i + 1}</i><span>${ten}<small>${i === 4 && t === 'dang' ? 'Đang chờ' : LAM[t]}</small></span></li>`)}</ol>`;
  };
  /* Việc đang nằm ở đâu: Claude đang làm, chờ gửi, chờ chép tay, hay bị dừng */
  const dangO = r => {
    const a = r.don, q = r.quyen, g = r.gui || {}, hong = r.buoc.find(b => Tc.ttBuoc(b.tt) === 'hong');
    if (a.tt === 'hong') return html`<div class="nhac do tc-gui" role="alert">${icon('canh')}<div><b>Đơn đang bị dừng</b><p>${hong?.loi || 'Một bước chưa làm xong được.'}</p>${q.chay ? html`<button type="button" class="nut chinh" data-chay-lai>${icon('lap')}Chạy lại</button>` : ''}</div></div>`;
    if (!chay(a)) return '';
    return html`${g.noi ? '' : html`<div class="nhac vang tc-gui">${icon('chep')}<div><b>Đang chờ chép tay lệnh sang Claude</b><p>${q.gui ? 'CRM chưa tự gửi được. Chép lệnh, dán vào Claude rồi dán kết quả về.' : 'Người đặt đơn hoặc quản lý dự án phải chép lệnh thì thợ mới làm.'}</p>${q.xem_luot && q.gui ? html`<a class="nut" href="${Ap.den('tro-ly-cm?luot=' + a.luot_id)}">Mở để chép lệnh</a>` : ''}</div></div>`}${Tc.guiTt({ gui: g, quyen: { huy: q.gui } }, { cong: g.noi ? 'phien' : 'chep' })}`;
  };
  const sanPham = a => a.link.length ? html`${a.vong > 1 && chay(a) ? html`<p class="mo">Bản của vòng trước, thợ đang sửa lại.</p>` : ''}${Ap.links(a.link, true)}` : html`<p class="ap-chua">${Ap.hinh(a.loai)}<span>${['cho_duyet', 'dat'].includes(a.tt) ? 'Thợ chưa nộp link nào. Đọc bản chốt ở dưới, thiếu thì trả lại.' : 'Chưa có sản phẩm. Thợ làm xong thì link hiện ở đây.'}</span></p>`;
  const soat = s => { const ds = [...(s.loi || [])].sort((x, y) => (y.muc === 'nang') - (x.muc === 'nang')), n = ds.filter(x => x.muc === 'nang').length; return html`<section class="ap-soat"><header>${Tc.diem(s.diem, { nang: n })}<div><b>${s.ten}</b><small>${ds.length ? [n && `${n} lỗi nặng`, ds.length - n && `${ds.length - n} lỗi nhẹ`].filter(Boolean).join(', ') : 'Không ghi lỗi nào'}</small></div></header>${s.nhan_xet ? html`<p>${s.nhan_xet}</p>` : ''}${ds.length ? html`<ul>${ds.map(x => html`<li>${Tc.chip(x.muc === 'nang' ? 'Nặng' : 'Nhẹ', x.muc === 'nang' ? 'do' : 'vang')}<div><b>${x.ly_do}</b>${x.cho ? html`<q>${x.cho}</q>` : ''}${x.sua ? html`<small>Nên sửa: ${x.sua}</small>` : ''}</div></li>`)}</ul>` : ''}</section>`; };
  const gap = (d, khoa, ten, than) => html`<details class="ap-gap" data-gap-o="${khoa}" ${$(`[data-gap-o="${khoa}"]`, d)?.open ? html`open` : ''}><summary>${ten}${icon('xuong')}</summary>${than}</details>`;
  const than = (d, r) => {
    const a = r.don, q = r.quyen, T = Ap.T();
    return html`<section class="ap-sp"><h3>Sản phẩm</h3>${sanPham(a)}</section>
      ${q.duyet ? html`<div class="ap-quyet"><button type="button" class="nut chinh" data-dat-don>${icon('xong')}Duyệt Đạt</button><button type="button" class="nut" data-tra>${icon('lui')}Trả lại</button></div>` : a.tt === 'cho_duyet' ? html`<p class="nhac">${icon('dong_ho')}<span>Đang chờ người có quyền duyệt xem.</span></p>` : ''}
      ${dangO(r)}${r.buoc.length ? html`${buoc(r)}${q.xem_luot || a.hm_id ? html`<p class="ap-qua-trinh">${a.hm_id ? html`<a href="${Ap.den('ke-hoach?hm=' + a.hm_id)}">Xem trong Kế hoạch</a>` : ''}${q.xem_luot ? html`<a href="${Ap.den('tro-ly-cm?luot=' + a.luot_id)}">Xem cả quá trình</a>` : ''}</p>` : ''}` : ''}
      ${r.gop_y ? html`<p class="nhac vang">${icon('chat')}<span><b>Góp ý vòng trước:</b> ${r.gop_y}</span></p>` : ''}
      <dl class="dv-tin"><div><dt>Loại</dt><dd>${Ap.loai(a.loai).ten}</dd></div>${a.tt ? html`<div><dt>Tình trạng</dt><dd>${Ap.nhan(a.tt)}${a.vong > 1 ? ` Vòng ${a.vong}` : ''}</dd></div>` : ''}<div><dt>Người đứng tên</dt><dd>${Ap.nguoi(a.phu_id)}</dd></div><div><dt>Cần xong trước</dt><dd class="${a.tre ? 'qua-han' : ''}">${a.han ? html`${fmt.ngay(a.han)}${a.tre ? `, ${hanChu(a.han).toLowerCase()}` : ''}` : 'Không đặt hạn'}</dd></div><div><dt>Đặt lúc</dt><dd>${fmt.gio(a.tao)}${r.don.ten_dat ? html`<small>${r.don.ten_dat}</small>` : ''}</dd></div>${a.ten_khuon ? html`<div><dt>Làm theo khuôn</dt><dd>${a.ten_khuon}</dd></div>` : ''}${a.la_khuon && a.giu ? html`<div><dt>Khuôn, phải giữ</dt><dd class="xuong">${a.giu}</dd></div>` : ''}</dl>
      <div class="dv-viec">${a.la_khuon && T.quyen.dat ? html`<button type="button" class="nut" data-theo-khuon>${icon('them')}Đặt theo khuôn này</button>` : ''}${r.de && T.quyen.dat ? html`<button type="button" class="nut" data-tuong-tu>${icon('chep')}Đặt lại tương tự</button>` : ''}${q.khuon ? html`<button type="button" class="nut" data-khuon>${icon('ghim')}${a.la_khuon ? 'Thôi dùng làm khuôn' : 'Dùng làm khuôn'}</button>` : ''}${q.sua ? html`<button type="button" class="nut" data-sua>${icon('sua')}Sửa</button>` : ''}${q.bo ? html`<button type="button" class="nut" data-bo>${icon('xoa')}Bỏ đơn</button>` : ''}</div>
      ${r.soat.length ? html`<h3>Hai người soát nói gì</h3>${r.soat.map(soat)}` : ''}
      ${r.bai ? gap(d, 'bai', 'Đọc bản chốt', html`<div class="tc-bai">${TcChu.md(r.bai)}</div>${r.sua_gi ? html`<h3>Đã sửa gì sau khi soát</h3>${TcChu.md(r.sua_gi)}` : ''}`) : ''}
      ${r.de ? gap(d, 'de', 'Đề bài', html`<p class="xuong">${r.de}</p>${r.dau_vao.length ? html`<dl class="ap-vao-ds">${r.dau_vao.map(v => html`<div><dt>${v.ten}</dt><dd class="xuong">${v.nd}</dd></div>`)}</dl>` : ''}`) : ''}`;
  };

  const tuongTu = r => { const o1 = Ap.loai(r.don.loai).dau_vao, vao = {}; for (const v of r.dau_vao) { if (o1.some(x => x.k === v.k)) vao[v.k] = v.nd; } Ap.dat({ loai: r.don.loai, ten: r.don.ten, de: r.de_goc, vao, khuon_id: r.don.khuon_id, phu_id: Ap.T().quyen.giao ? r.don.phu_id : 0 }); };

  const traLai = (r, lai) => App.modal({
    tieuDe: 'Trả lại để thợ sửa', rong: 'nho', nut: 'Trả lại', than: html`<div class="luoi mot">${o('Cần sửa gì', html`<textarea name="gop_y" rows="4" maxlength="4000" placeholder="Chỗ nào, muốn thành thế nào"></textarea>`, { bat: true, goi: 'Thợ đọc lời này rồi làm vòng mới. Bản cũ vẫn giữ.' })}</div>`,
    luu: async f => { if (!f.gop_y) throw new Error('Ghi rõ cần sửa gì để thợ làm đúng'); await api.post(Ap.u('/api/dv/tc/luot/duyet'), { id: r.don.luot_id, dat: false, gop_y: f.gop_y, vong: r.don.vong, dau: r.don.dau }); App.toast('Đã trả lại, thợ làm vòng mới'); await lai(); },
  });
  const duyetDat = async (r, lai) => {
    const n = r.soat.reduce((t, s) => t + (s.loi || []).filter(x => x.muc === 'nang').length, 0), cau = [!r.don.link.length && 'Thợ chưa nộp link sản phẩm.', n && `Người soát ghi ${n} lỗi nặng, bản chốt có thể đã sửa.`].filter(Boolean);
    if (cau.length && !await App.hoi('Vẫn duyệt Đạt?', { nut: 'Duyệt Đạt', giaiThich: cau.join(' ') })) return;
    await api.post(Ap.u('/api/dv/tc/luot/duyet'), { id: r.don.luot_id, dat: true, gop_y: '', vong: r.don.vong, dau: r.don.dau }); App.toast('Đã duyệt Đạt. Việc đem ra dùng đã vào Kế hoạch'); await lai();
  };
  const khuon = async (r, lai, d) => {
    const a = r.don;
    if (!a.la_khuon) return App.modal({ tieuDe: 'Dùng làm khuôn', rong: 'nho', nut: 'Dùng làm khuôn', than: html`<div class="luoi mot"><p class="mo">Đơn sau chọn khuôn này thì thợ làm theo đúng kiểu. Cả đội xem được sản phẩm.</p>${o('Phải giữ', html`<textarea name="giu" rows="3" maxlength="500" placeholder="Ví dụ: chữ to, nền sáng, một nút duy nhất">${a.giu}</textarea>`)}</div>`, luu: async f => { await api.post(Ap.u('/api/dv/ap/khuon'), { id: a.id, bat: true, giu: f.giu }); App.toast('Đã dùng làm khuôn'); await lai(); } });
    if (!await App.hoi('Thôi dùng làm khuôn?', { nut: 'Thôi dùng', giaiThich: a.luot_id ? 'Ấn phẩm vẫn còn, chỉ không hiện ở danh sách khuôn nữa.' : 'Khuôn này thêm bằng link nên sẽ bỏ hẳn khỏi xưởng.' })) return;
    await api.post(Ap.u('/api/dv/ap/khuon'), { id: a.id, bat: false }); App.toast('Đã thôi dùng làm khuôn'); if (a.luot_id) await lai(); else { d.dong(); await Ap.lai(); }
  };
  const sua = (r, lai) => {
    const a = r.don, q = Ap.T().quyen, dong = (l = { ten: '', url: '' }) => html`<div class="ap-dong-link"><input data-lk-ten maxlength="150" autocomplete="off" aria-label="Tên link" placeholder="Tên" value="${l.ten}"><input data-lk-url type="url" inputmode="url" maxlength="500" autocomplete="off" aria-label="Link" placeholder="https://" value="${l.url}"><button type="button" class="nut-icon" data-bo-link aria-label="Bỏ link này" title="Bỏ link này">${icon('xoa')}</button></div>`;
    App.modal({
      tieuDe: 'Sửa đơn', than: html`<div class="ap-dat">${o('Tên ấn phẩm', html`<input name="ten" maxlength="150" autocomplete="off" value="${a.ten}">`, { bat: true })}<div class="luoi">${q.giao ? o('Người đứng tên', chon('phu_id', Ap.dsNguoi(a.phu_id), a.phu_id || '', a.phu_id ? {} : { rong: 'Chưa có' })) : ''}${o('Cần xong trước', oNgay('han', a.han))}</div>
        ${a.la_khuon && q.khuon ? o('Phải giữ', html`<textarea name="giu" rows="3" maxlength="500">${a.giu}</textarea>`) : ''}<fieldset class="ap-link-tay"><legend>Link bạn tự thêm</legend><div data-dong-link>${a.link.filter(l => l.tay).map(dong)}</div><button type="button" class="nut be" data-them-link>${icon('them')}Thêm link</button></fieldset></div>`,
      mo: d => { on(d, 'click', '[data-them-link]', () => { const h = $('[data-dong-link]', d); h.insertAdjacentHTML('beforeend', String(dong().s)); h.lastElementChild.firstElementChild.focus(); }); on(d, 'click', '[data-bo-link]', b => { b.parentElement.remove(); $('[data-them-link]', d).focus(); }); },
      luu: async (f, d) => {
        if (!f.ten) throw new Error('Đặt tên cho ấn phẩm');
        const link = $$('.ap-dong-link', d).map(h => ({ ten: $('[data-lk-ten]', h).value.trim(), url: $('[data-lk-url]', h).value.trim() })).filter(l => l.ten || l.url);
        if (link.some(l => !/^https:\/\//.test(l.url))) throw new Error('Link phải bắt đầu bằng https://');
        await api.post(Ap.u('/api/dv/ap/sua'), { id: a.id, updated: a.updated, ten: f.ten, han: f.han, link, ...(f.phu_id ? { phu_id: +f.phu_id } : {}), ...('giu' in f ? { giu: f.giu } : {}) }); App.toast('Đã lưu'); await lai();
      },
    });
  };

  Ap.mo = async id => {
    if (!Ap.T()) await Ap.nap();
    let r = await api.get(Ap.u('/api/dv/ap/mot'), { id }), cu = '', hen = 0;
    const d = App.modal({ tieuDe: r.don.ten, keo: true, huongDan: Ap.hd(), than: html`<div class="dv-ct ap-hop"></div>` }), noi = $('.ap-hop', d);
    const xem = () => { const s = JSON.stringify(r); if (s === cu) return; cu = s; $('h2', d).textContent = r.don.ten; veEm(noi, than(d, r)); };
    const tai = async () => { const tt = r.don.tt + r.don.vong; r = await api.get(Ap.u('/api/dv/ap/mot'), { id }); if (d.open) xem(); return r.don.tt + r.don.vong !== tt; };
    const nhip = () => { clearTimeout(hen); if (d.open) hen = setTimeout(async () => { if (!document.hidden && doi(r.don)) try { if (await tai()) Ap.lai(); } catch { /* lượt sau hỏi lại */ } nhip(); }, NHIP); };
    const lai = async () => { await Promise.all([tai(), Ap.lai()]); nhip(); }, goi = (b, fn, xong) => App.lam(b, async () => { await fn(); await lai(); }, xong);
    xem(); nhip(); d.addEventListener('close', () => clearTimeout(hen));
    on(d, 'click', '[data-dat-don]', b => App.lam(b, () => duyetDat(r, lai)));
    on(d, 'click', '[data-tra]', () => traLai(r, lai));
    on(d, 'click', '[data-gui-claude]', b => goi(b, () => api.post(Ap.u('/api/dv/tc/luot/gui'), { id: r.don.luot_id }), 'Đang gửi sang Claude'));
    on(d, 'click', '[data-chay-lai]', b => goi(b, () => api.post(Ap.u('/api/dv/tc/luot/chay-lai'), { id: r.don.luot_id }), 'Đang chạy lại'));
    on(d, 'click', '[data-toi-cong]', () => { location.href = Ap.den('tro-ly-cm?tab=cong'); });
    on(d, 'click', '[data-khuon]', b => App.lam(b, () => khuon(r, lai, d)));
    on(d, 'click', '[data-sua]', () => sua(r, lai));
    on(d, 'click', '[data-theo-khuon]', () => { d.dong(); Ap.dat({ loai: r.don.loai, khuon_id: r.don.id }); });
    on(d, 'click', '[data-tuong-tu]', () => { d.dong(); tuongTu(r); });
    on(d, 'click', '[data-bo]', async b => { if (await App.hoi(`Bỏ "${r.don.ten}"?`, { nut: 'Bỏ đơn', nguy: true, giaiThich: chay(r.don) ? 'Việc thợ đang làm cũng dừng lại. Không lấy lại được.' : 'Đơn không còn hiện trong xưởng. Không lấy lại được.' })) App.lam(b, async () => { await api.post(Ap.u('/api/dv/ap/bo'), { id: r.don.id, updated: r.don.updated }); d.dong(); await Ap.lai(); }, 'Đã bỏ đơn'); });
    return d;
  };
})();
