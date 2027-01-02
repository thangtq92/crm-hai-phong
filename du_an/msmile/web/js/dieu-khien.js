'use strict';
/* Điều khiển quảng cáo Facebook, mô-đun dùng chung: màn nào cần thì gọi, không tự hiện màn riêng. Máy chủ: fb_lenh.py (/api/fb/...)
   DK.tai()                      hỏi trạng thái, gọi trước khi vẽ nút
   DK.duoc()                     người này có được bấm lệnh không
   DK.mo(nut, {camp, tk, id})    hộp điều khiển một camp: bật tắt, ngân sách, nhóm, bài, nhân bản
   DK.lenh(nut, camp, {viec, pt, vi_sao, danh_dau})   một lệnh có hộp xác nhận; pt: tăng giảm bao nhiêu phần trăm so với số đang đặt trên Facebook
   DK.keHoach(nut, dong)         đưa một camp đề xuất lên Facebook
   DK.lenHet(nut, dong[], ngay)  đưa nhiều camp nhân bản đã duyệt lên một lượt
   DK.khoi(host, xong, tren)     lịch sử lệnh; tren: chỗ đặt lời nhắc mở quyền; xong() chạy khi có lệnh vừa hoàn tất
   DK.dung                       mảnh dùng lại cho màn khác (nhan-ban.js) */
const DK = (() => {
  Object.assign(_i, { dk_nguon: 'M12 3v9M6.500 7a8 8 0 1 0 11 0', dk_lai: 'M9 7L4 12l5 5M4 12h11a5 5 0 0 1 5 5v1', dk_tiep: 'M7 5l11 7-11 7z', dk_toi: 'M5 12h14M13 6l6 6-6 6' });
  const CAP = { camp: 'camp', nhom: 'nhóm', bai: 'bài' }, KQ = { tot: ['Tốt', 'tot'], dat: ['Đạt', 'dang'], yeu: ['Yếu', 'xau'], it: ['Chi còn ít', ''], '': ['Chưa chi', ''] };
  const TT_FB = { PENDING_REVIEW: 'Đang chờ Facebook duyệt', DISAPPROVED: 'Facebook không duyệt', WITH_ISSUES: 'Đang có lỗi trên Facebook', IN_PROCESS: 'Facebook đang xử lý', CAMPAIGN_PAUSED: 'Camp đang tắt', ADSET_PAUSED: 'Nhóm đang tắt', PENDING_BILLING_INFO: 'Thiếu thông tin thanh toán' };
  const rs = v => v == null ? '–' : v.toLocaleString('vi-VN', { maximumFractionDigits: 2 }), soTien = s => Number(String(s).replace(/\D/g, '') || 0);
  const maMoi = () => crypto.randomUUID?.() || Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, '0')).join('');
  let S = null; // trả lời gần nhất của /api/fb/trang_thai

  const tai = async () => { try { S = await api.get('/api/fb/trang_thai'); } catch { S = null; } return S; };
  const duoc = () => !!(S?.bat && S.duoc);
  const oTien = (ten, v) => html`<input name="${ten}" class="o-tien so" inputmode="numeric" autocomplete="off" value="${fmt.so(v || 0)}">`;
  const soCamp = x => html`<span class="tt ${KQ[x.kq]?.[1] || ''}">${KQ[x.kq]?.[0] || 'Chưa rõ'}</span><span class="so">ROAS <b>${rs(x.roas)}</b></span><span class="so"><b>${fmt.so(x.don)}</b> đơn</span><span class="so">chi <b>${fmt.tien(x.chi)}</b></span>`;

  /* Đọc camp thật trên Facebook. Trùng tên thì để người dùng chọn. Trả null nếu bỏ ngang */
  const docCay = async q => {
    const c = await api.get('/api/fb/cay', q.id ? { id: q.id } : { camp: q.camp, tk: q.tk });
    if (!c.chon) return c;
    const id = await new Promise(res => {
      let kq = null;
      const d = App.modal({ huongDan: 'dao-ads', tieuDe: 'Có nhiều camp cùng tên', than: html`<p class="mo">Chọn đúng camp cần làm.</p>${c.chon.map((r, i) => html`<label class="kiem"><input type="radio" name="id" value="${r.id}" ${i ? '' : 'checked'}><span>${r.ten}<small class="mo dk-phu">${r.tk}, ${r.bat ? 'đang bật' : 'đang tắt'}, mã ${r.id}</small></span></label>`)}`, nut: 'Chọn camp này', luu: async f => { kq = f.id; } });
      d.addEventListener('close', () => res(kq));
    });
    return id ? api.get('/api/fb/cay', { id }) : null;
  };
  const mo1 = async (nut, q) => { let c = null; await App.lam(nut, async () => { c = await docCay(q); }); return c; };

  const gui = async b => { const kq = await api.post('/api/fb/lenh', { ma: maMoi(), ...b }); App.toast(kq.ta + ', Facebook đã nhận'); return kq; };

  /* Giả thuyết ghi vào Sổ thử nghiệm sau khi lệnh đã nhận. Ghi hỏng thì chỉ nhắc, không báo lỗi lệnh, kẻo người dùng bấm gửi lần nữa */
  const oGt = () => o('Giả thuyết', html`<input name="gia_thuyet" maxlength="500" autocomplete="off" placeholder="Bạn nghĩ sẽ xảy ra gì, vì sao">`, { ca: true, goi: 'Không bắt buộc. Lưu vào Sổ thử nghiệm để so với kết quả sau 1, 3, 7 ngày' });
  const ghiGt = async (id, f) => { const chu = (f.gia_thuyet || '').trim(); if (chu) await api.post('/api/mau/so/ghi', { ma: `lenh:${id}`, gia_thuyet: chu }).catch(() => App.toast('Lệnh đã gửi, nhưng chưa lưu được giả thuyết. Ghi lại ở Sổ thử nghiệm', 'loi')); };

  /* ---------- Một lệnh có xác nhận ---------- */
  const lenh = async (nut, q, { viec, pt = 0, vi_sao = '', danh_dau }, xong) => {
    const c = await mo1(nut, q); if (!c) return;
    const tien = viec === 'ngan_sach';
    if (!tien && c.bat === (viec === 'bat')) {
      App.toast(`Camp này đang ${c.bat ? 'bật' : 'tắt'} sẵn trên Facebook`);
      if (danh_dau) { await api.post('/api/camp/da_lam', { ...danh_dau, da_lam: true }).catch(() => { }); xong?.(); }
      return;
    }
    if (tien && c.tron_doi) return App.toast('Camp này đặt ngân sách trọn đời, chỉ chỉnh được trên Facebook', 'loi');
    App.modal({
      huongDan: 'dao-ads', tieuDe: { bat: 'Bật camp', tat: 'Tắt camp', ngan_sach: 'Đổi ngân sách' }[viec], rong: 'nho', nut: { bat: 'Bật ngay', tat: 'Tắt ngay', ngan_sach: 'Đổi ngân sách' }[viec],
      than: html`<p class="dk-ten"><b>${c.ten}</b></p>${vi_sao ? html`<p class="mo">${vi_sao}</p>` : html`<p class="dk-so">${soCamp(c)}<span class="mo">7 ngày</span></p>`}
        ${tien ? html`<div class="dk-doi"><div><span class="mo">Đang đặt trên Facebook</span><b class="so">${fmt.tien(c.ngan_sach)}</b></div>${icon('dk_toi')}${o('Ngân sách mới mỗi ngày', oTien('ngan_sach', Math.round(c.ngan_sach * (1 + pt / 100) / 1e4) * 1e4), { goi: pt ? `${pt > 0 ? 'Tăng' : 'Giảm'} ${Math.abs(pt)}% so với số đang đặt` : '' })}</div>
          ${c.abo ? html`<p class="mo">Camp này đặt ngân sách ở từng nhóm. CRM chia số mới cho các nhóm đang bật theo tỷ lệ cũ.</p>` : ''}${c.bat ? '' : html`<p class="nhac vang">${icon('canh')}<span>Camp đang tắt, đổi ngân sách không làm camp chạy lại.</span></p>`}`
          : viec === 'tat' ? html`<p>Camp ngừng chạy ngay. Muốn chạy lại thì bấm Hoàn tác trong 24 giờ, hoặc bật lại lúc nào cũng được.</p>` : html`<p>Camp bắt đầu tiêu tiền ngay, ngân sách <b>${fmt.tien(c.ngan_sach)}</b> mỗi ngày.</p>`}${oGt()}`,
      luu: async f => {
        const kq = await gui({ cap: 'camp', id: c.id, viec, thay: { ngan_sach: c.ngan_sach }, danh_dau, ...(tien ? { ngan_sach: soTien(f.ngan_sach) } : {}) });
        await ghiGt(kq.id, f); xong?.();
      },
    });
  };

  /* ---------- Hộp điều khiển một camp ---------- */
  const mo = async (nut, q, xong) => {
    let c = await mo1(nut, q); if (!c) return;
    const d = App.modal({ huongDan: 'dao-ads', tieuDe: 'Điều khiển trên Facebook', rong: 'rong', than: html`<div class="dk-cay"></div>` }), than = $('.dk-cay', d); let doi = false;
    d.addEventListener('close', () => { if (doi) xong?.(); });
    const tt = r => !r.bat ? '' : TT_FB[r.tt] ? html`<span class="tt chu-y">${TT_FB[r.tt]}</span>` : '';
    const dong = (cap, r) => html`<div class="dk-dong ${cap} ${r.bat ? '' : 'tat'}" data-cap="${cap}" data-id="${r.id}">
      <label class="cong-tac"><input type="checkbox" role="switch" data-bat ${r.bat ? 'checked' : ''} aria-label="Bật hoặc tắt ${CAP[cap]} ${r.ten}"></label>
      <div class="dk-chu"><b title="${r.ten}">${r.ten}</b><p>${soCamp(r)}${tt(r)}</p></div>
      ${cap !== 'bai' && r.ngan_sach && !c.tron_doi && (cap === 'nhom' || !c.abo) ? html`<div class="dk-ns">${oTien('ns', r.ngan_sach)}<button type="button" class="nut be" data-ns>Đổi</button></div>` : cap === 'camp' && c.abo ? html`<span class="mo">Đặt ở nhóm, cộng ${fmt.tien(r.ngan_sach)}</span>` : ''}
      <button type="button" class="nut be" data-nb>${icon('chep')}Nhân bản</button></div>`;
    const ve1 = () => ve(than, html`<p class="mo">Trạng thái thật lúc này trên Facebook. Kết quả tính 7 ngày gần nhất, đơn lấy từ POS Cake. Bài bán tốt đứng trước.</p>${dong('camp', c)}${c.nhom.map(g => html`${dong('nhom', g)}${g.bai.map(a => dong('bai', a))}`)}${c.nhom.length ? '' : trong('Camp chưa có nhóm quảng cáo')}`);
    const cua = n => { const h = n.closest('.dk-dong'), { cap, id } = h.dataset; return [cap, cap === 'camp' ? c : cap === 'nhom' ? c.nhom.find(g => g.id === id) : c.nhom.flatMap(g => g.bai).find(a => a.id === id), h]; };
    const taiLai = async () => { doi = true; c = await api.get('/api/fb/cay', { id: c.id }); ve1(); };
    ve1();
    on(d, 'change', '[data-bat]', async i => {
      const [cap, r] = cua(i), bat = i.checked;
      if (bat && cap === 'camp' && !await App.hoi('Bật camp này?', { nut: 'Bật ngay', giaiThich: `Camp bắt đầu tiêu tiền ngay, ngân sách ${fmt.tien(c.ngan_sach)} mỗi ngày.` })) return i.checked = false;
      if (await App.lam(i, () => gui({ cap, id: r.id, viec: bat ? 'bat' : 'tat' }))) await taiLai().catch(e => App.toast(e.message, 'loi')); else { i.checked = !bat; taiLai().catch(() => { }); }
    });
    on(d, 'click', '[data-ns]', async b => { const [cap, r, h] = cua(b), v = soTien($('[name=ns]', h).value); if (await App.lam(b, () => gui({ cap, id: r.id, viec: 'ngan_sach', ngan_sach: v, thay: { ngan_sach: r.ngan_sach } }))) await taiLai().catch(e => App.toast(e.message, 'loi')); });
    on(d, 'click', '[data-nb]', b => { const [cap, r] = cua(b); nhanBan(cap, r, c, () => { doi = true; d.close(); }); });
    on(d, 'submit', 'form', (f, e) => e.preventDefault());
  };

  /* ---------- Nhân bản ---------- */
  const chayO = (md, ngay) => html`<fieldset class="dk-chay"><legend>Khi nào chạy</legend>${[['tat', 'Tạo xong để tắt', 'Xem lại rồi tự bật'], ['hen', `Chạy từ 0 giờ ${thuNgay(ngay)}`, 'Bật sẵn, tới giờ mới tiêu tiền'], ['ngay', 'Chạy ngay', 'Bắt đầu tiêu tiền khi tạo xong']].filter(x => ngay || x[0] !== 'hen').map(([k, t, p]) => html`<label class="kiem"><input type="radio" name="chay" value="${k}" ${k === md ? 'checked' : ''}><span>${t}<small class="mo dk-phu">${p}</small></span></label>`)}</fieldset>`;
  const chonBai = (ds, dung) => html`<div class="dk-bai">${ds.map(a => html`<label class="kiem"><input type="checkbox" data-bai value="${a.id}" ${dung(a) ? 'checked' : ''}><span><b>${a.ten}</b><small class="dk-so">${soCamp(a)}${a.camp ? html`<span class="mo">${a.camp}</span>` : a.bat ? '' : html`<span class="mo">Đang tắt</span>`}</small></span></label>`)}</div>`;
  const baiChon = d => $$('[data-bai]:checked', d).map(i => i.value);
  const daGui = () => { App.toast('Đã gửi việc. Theo dõi ở mục Việc trên Facebook'); };
  const nhanBan = (cap, r, c, xong) => {
    const ma = maMoi(), mai = congNgay(homNay(), 1), tien = cap === 'camp' || (cap === 'nhom' && c.abo), nhom = cap === 'camp' ? c.nhom : cap === 'nhom' ? [r] : [], ngayTen = fmt.ngay(mai).slice(0, 5).replace('/', '-');
    App.modal({
      huongDan: 'dao-ads.nhan-ban', tieuDe: `Nhân bản ${CAP[cap]}`, nut: 'Nhân bản',
      than: html`<p class="dk-ten"><b>${r.ten}</b></p><div class="luoi">${o('Tên bản mới', html`<input name="ten" maxlength="200" value="${r.ten.replace(/\s*(-\s*)?(Bản sao|Copy|NB \d\d-\d\d).*$/i, '')} - NB ${ngayTen}" autocomplete="off">`, { ca: true, bat: true })}${tien ? o('Ngân sách mỗi ngày', oTien('ngan_sach', r.ngan_sach), { bat: true, goi: c.abo && cap === 'camp' ? 'Chia cho các nhóm theo tỷ lệ cũ' : '' }) : ''}</div>
        ${nhom.length ? html`<h3>Bài mang theo</h3><p class="mo">Đang chọn sẵn các bài đang bật. Bỏ bài yếu để bản mới chỉ chạy bài bán tốt.</p>${nhom.map(g => html`${nhom.length > 1 ? html`<p class="dk-nhom">${g.ten}</p>` : ''}${chonBai(g.bai, a => a.bat)}`)}` : ''}
        ${chayO('tat', cap === 'camp' ? mai : '')}${cap === 'camp' ? '' : html`<p class="mo">Bản mới nằm trong ${cap === 'nhom' ? 'cùng camp' : 'cùng nhóm'} với bản gốc.</p>`}${cap === 'camp' ? oGt() : ''}`,
      luu: async (f, d) => {
        const bai = baiChon(d); if (nhom.length && !bai.length) throw new Error('Chọn ít nhất một bài');
        const kq = await api.post('/api/fb/nhan_ban', { ma, cap, id: r.id, ten: f.ten, chay: f.chay, ngay: f.chay === 'hen' ? mai : '', ...(tien ? { ngan_sach: soTien(f.ngan_sach) } : {}), ...(nhom.length ? { bai } : {}) });
        await ghiGt(kq.id, f); daGui(); xong?.();
      },
    });
  };

  /* ---------- Camp đề xuất ---------- */
  const keHoach = async (nut, r, xong) => {
    let k = null; if (!await App.lam(nut, async () => { k = await api.get('/api/fb/khung', { ke_hoach: r.id }); })) return;
    const ma = maMoi(), nb = r.kieu === 'nb', hen = r.ngay > homNay() ? r.ngay : '', tot = k.bai.filter(a => ['tot', 'dat'].includes(a.kq)), chon = new Set(tot.slice(0, 3).map(a => a.id));
    App.modal({
      huongDan: 'dao-ads.nhan-ban', tieuDe: nb ? 'Nhân bản camp lên Facebook' : 'Lên camp mới trên Facebook', nut: 'Đưa lên Facebook', rong: 'rong',
      than: html`<div class="luoi">${o('Tên camp', html`<input name="ten" maxlength="200" value="${r.ten_camp}" autocomplete="off">`, { ca: true, bat: true })}${o('Ngân sách mỗi ngày', html`<input name="ngan_sach" class="o-tien so" readonly value="${fmt.so(r.ngan_sach)}">`, { goi: 'Đúng số đã duyệt. Muốn đổi thì sửa ở dòng kế hoạch rồi duyệt lại' })}
        ${o(nb ? 'Camp gốc' : 'Lấy khung từ camp', html`<select name="id">${k.camp.map(c => html`<option value="${c.id}">${c.ten} (${c.bat ? 'đang bật' : 'đang tắt'}, ROAS ${rs(c.roas)})</option>`)}</select>`, { ca: true, goi: nb ? '' : 'Giữ nguyên đối tượng, mục tiêu, cách tối ưu, Page của camp này. Chỉ thay bài, tên và ngân sách.' })}</div>
        ${nb && !k.khop ? html`<p class="nhac vang">${icon('canh')}<span>Không thấy đúng camp gốc "${r.camp_goc}" trong ${r.tk}. Sửa dòng kế hoạch, chọn đúng camp gốc rồi duyệt lại.</span></p>` : ''}
        <h3>Bài quảng cáo</h3>${nb ? html`<label class="kiem"><input type="checkbox" name="giu" checked data-giu><span>Mang theo mọi bài đang bật của camp gốc</span></label>` : ''}
        <div data-khu-bai ${nb ? 'hidden' : ''}>${k.bai.length ? html`<p class="mo">Bài của mã ${r.ma} trong ${r.tk}, 14 ngày gần nhất, bán nhiều đứng trước.</p>${chonBai(k.bai, a => chon.has(a.id))}` : html`<p class="mo">Mã ${r.ma} chưa có bài nào chạy trong ${r.tk}. Dán bài viết trên Page ở ô dưới.</p>`}
        ${o('Hoặc dùng bài viết mới trên Page', html`<input name="bai_viet" maxlength="500" placeholder="Dán đường dẫn bài viết hoặc mã bài viết" autocomplete="off">`, { ca: true })}</div>${chayO('tat', hen)}${oGt()}`,
      mo: d => on(d, 'change', '[data-giu]', i => { $('[data-khu-bai]', d).hidden = i.checked; }),
      luu: async (f, d) => {
        const giu = nb && $('[data-giu]', d).checked, bai = baiChon(d), bv = giu ? '' : (f.bai_viet || '').trim();
        if (!giu && !bai.length && !bv) throw new Error('Chọn ít nhất một bài, hoặc dán bài viết trên Page');
        const kq = await api.post('/api/fb/nhan_ban', { ma, ke_hoach: r.id, id: f.id, ten: f.ten, ngan_sach: soTien(f.ngan_sach), chay: f.chay, ngay: f.chay === 'hen' ? hen : '', ...(giu ? {} : { bai, bai_viet: bv }) });
        await ghiGt(kq.id, f); daGui(); xong?.();
      },
    });
  };
  const lenHet = (nut, ds, ngay, xong) => {
    const ma = maMoi(), hen = ngay > homNay() ? ngay : '', nb = ds.filter(r => r.kieu === 'nb'), tong = nb.reduce((t, r) => t + r.ngan_sach, 0);
    if (!nb.length) return App.toast('Các dòng đã duyệt đều là camp làm mới. Bấm Đưa lên ở từng dòng để chọn bài');
    App.modal({
      huongDan: 'dao-ads.nhan-ban', tieuDe: `Đưa ${nb.length} camp nhân bản lên Facebook`, nut: `Đưa lên ${nb.length} camp`,
      than: html`<p>Tổng ngân sách <b class="so">${fmt.tien(tong)}</b> mỗi ngày. Mỗi camp mang theo mọi bài đang bật của camp gốc.</p><ul class="dk-ds">${nb.map(r => html`<li>${r.ten_camp}<b class="so">${fmt.tien(r.ngan_sach)}</b></li>`)}</ul>${ds.length > nb.length ? html`<p class="mo">Còn ${ds.length - nb.length} camp làm mới cần tự chọn bài, bấm Đưa lên ở từng dòng.</p>` : ''}${chayO('tat', hen)}`,
      luu: async f => {
        const kq = await api.post('/api/fb/len', { ma, ids: nb.map(r => r.id), chay: f.chay, ngay: f.chay === 'hen' ? hen : '' });
        if (!kq.xong.length) throw new Error(kq.bo[0]?.loi || 'Chưa đưa được camp nào lên');
        daGui(); xong?.();
        if (kq.bo.length) App.modal({ huongDan: 'dao-ads.nhan-ban', tieuDe: `${kq.bo.length} camp chưa đưa lên được`, than: html`<ul class="dk-ds">${kq.bo.map(b => html`<li>${nb.find(r => r.id === b.id)?.ten_camp || b.id}<span class="qd-do">${b.loi}</span></li>`)}</ul>` });
      },
    });
  };

  /* ---------- Mở quyền, lịch sử ---------- */
  const quyenTrang = q => {
    const hong = q.trang.filter(t => !t.duoc);
    return html`<p>Khóa đang dùng là của <b>${q.ai || 'chưa rõ'}</b>.${q.thieu.length ? html` Khóa thiếu quyền <b>${q.thieu.join(', ')}</b>.` : ''}</p>
      ${q.trang.length ? html`<ul class="dk-ds">${q.trang.map(t => html`<li>${t.ten}<span class="tt ${t.duoc ? 'tot' : 'xau'}">${t.duoc ? 'Chạy quảng cáo được' : 'Chưa được giao'}</span></li>`)}</ul>` : html`<p class="mo">Các tài khoản đã chọn chưa có nhóm nào đang bật để biết dùng Page nào.</p>`}
      ${hong.length || q.thieu.length ? html`<div class="nhac vang">${icon('canh')}<div><b>Cách sửa trên Facebook</b><ol class="dk-cach"><li>Mở Cài đặt doanh nghiệp (business.facebook.com/settings), mục Người dùng, chọn <b>${q.ai || 'người đã tạo khóa'}</b>.</li><li>Bấm Giao tài sản, chọn Trang, tích ${hong.length ? hong.map(t => t.ten).join(', ') : 'các Page đang chạy quảng cáo'}, bật quyền <b>Quảng cáo</b>.</li>${q.thieu.length ? html`<li>Tạo khóa mới, tích thêm <b>${q.thieu.join(', ')}</b>, dán lại ở màn Ads từ POS, Facebook.</li>` : ''}<li>Quay lại đây kiểm tra lần nữa, rồi bấm Làm tiếp ở việc đang dừng.</li></ol></div></div>` : html`<p class="mo">Mọi Page đang chạy đều dùng được.</p>`}`;
  };
  const caiDat = xong => App.modal({
    huongDan: 'dao-ads', tieuDe: 'Bật, tắt camp ngay trên CRM', nut: 'Lưu',
    than: html`<label class="cong-tac dk-cong"><span><b>Cho CRM điều khiển Facebook</b><small class="mo dk-phu">Khóa Facebook cần có thêm quyền ads_management</small></span><input type="checkbox" role="switch" name="bat" ${S.bat ? 'checked' : ''} ${S.mo_tien || S.bat ? '' : 'disabled'}></label>${S.mo_tien ? '' : html`<p class="nhac">${icon('khoa')}<span>${App.chiTien} Bạn vẫn khóa lại được phần đang mở.</span></p>`}
      <h3>Tài khoản được điều khiển</h3><div class="dk-bai">${S.tk.length ? S.tk.map(t => html`<label class="kiem"><input type="checkbox" data-tk value="${t.id}" ${t.chon || !S.tk.some(x => x.chon) ? 'checked' : ''}><span>${t.ten}</span></label>`) : html`<p class="mo">Chưa nối tài khoản nào. Nối ở màn Ads từ POS, Facebook trước.</p>`}</div>
      <div class="luoi">${o('Ngân sách cao nhất cho một camp', oTien('tran', S.tran), { goi: 'Chặn gõ nhầm số 0. Cao hơn mức này thì CRM không gửi' })}${o('Ai được bấm', chon('ai', [['quan_ly', 'Chỉ quản lý'], ['camp', 'Mọi người có quyền lên camp']], S.ai))}</div>
      <h3>Quyền Page</h3><p class="mo">Nhân bản, lên camp mới cần khóa được giao cả Page, không chỉ tài khoản quảng cáo.</p><button type="button" class="nut be" data-kiem-trang>Kiểm tra quyền Page</button><div data-kq-trang></div>`,
    mo: d => on(d, 'click', '[data-kiem-trang]', b => App.lam(b, async () => ve($('[data-kq-trang]', d), quyenTrang(await api.get('/api/fb/quyen_trang'))))),
    luu: async (f, d) => {
      const bat = $('[name=bat]', d).checked, kq = await api.post('/api/fb/cai_dat', { bat, tk: $$('[data-tk]:checked', d).map(i => i.value), tran: soTien(f.tran), ai: f.ai });
      App.toast(!bat ? 'Đã khóa phần điều khiển Facebook' : kq.chac ? 'Đã mở. Khóa Facebook có quyền sửa quảng cáo' : 'Đã mở. Facebook không cho biết khóa có quyền sửa hay không, hãy thử tắt một camp nhỏ'); await tai(); xong?.();
    },
  });
  const VIEC = { bat: 'Bật', tat: 'Tắt', ngan_sach: 'Đổi ngân sách', nhan_ban: 'Nhân bản' };
  const khoi = (host, xong, tren = host) => {
    let hen = 0, dang = S?.dang || 0, mo_ = false;
    const viec = r => html`<b>${VIEC[r.loai]} ${CAP[r.cap]}</b>${r.loai === 'ngan_sach' ? html`<small class="so">${fmt.tien(r.doi.reduce((t, d) => t + d.cu.daily_budget, 0))} thành ${fmt.tien(r.doi.reduce((t, d) => t + d.moi.daily_budget, 0))}</small>` : r.loai === 'nhan_ban' ? html`<small>${{ tat: 'Để tắt', hen: `Chạy từ ${fmt.ngay(r.ngay || '')}`, ngay: 'Chạy ngay' }[r.chay] || ''}${r.ngan_sach ? `, ${fmt.tien(r.ngan_sach)}/ngày` : ''}</small>` : ''}`;
    const kq = r => r.hoan_tac ? html`<span class="tt">Đã hoàn tác</span>` : r.tt === 'xong' ? html`<span class="tt tot">Xong</span>` : r.tt === 'hong' ? html`<span class="tt xau">Chưa xong</span><small>${r.loi}</small>` : html`<span class="tt moi">Đang làm</span><small class="so">${r.tong_buoc ? `${r.xong_buoc}/${r.tong_buoc} bước` : 'Đang chờ tới lượt'}</small>`;
    const ve1 = () => {
      ve(tren, ''); ve(host, '');
      if (!S || !(S.bat || S.mo || S.ds.length)) return;
      if (!S.bat && !S.ds.length) return ve(tren, html`<div class="nhac dk-moi">${icon('dk_nguon')}<span><b>Bật, tắt, nhân bản camp ngay trên CRM.</b> ${S.co_khoa ? 'Đang khóa, chưa ai bấm được.' : 'Cần nối Facebook ở màn Ads từ POS, Facebook trước.'}</span>${S.co_khoa ? html`<button type="button" class="nut" data-dk-cd>Thiết lập</button>` : html`<a class="nut" href="#ads-pos">Nối Facebook</a>`}</div>`);
      const hong = S.ds.filter(r => r.tiep).length;
      ve(host, html`<details class="khoi dk-ls" ${mo_ || S.dang || hong ? 'open' : ''}><summary>Việc trên Facebook ${dem(S.ds.length)}${S.dang ? html` <span class="tt moi">${S.dang} việc đang làm</span>` : ''}${hong ? html` <span class="tt xau">${hong} việc cần làm tiếp</span>` : ''}${S.bat ? '' : html` <span class="tt">Đang khóa</span>`}</summary>${S.mo ? html`<button type="button" class="nut be dk-cd" data-dk-cd>Thiết lập quyền</button>` : ''}<div class="bang the" data-ls></div></details>`);
      if (!S.ds.length) return ve($('[data-ls]', host), trong('Chưa có lệnh nào', 'Bấm Tắt, Tăng, Giảm hoặc Nhân bản ở danh sách camp phía trên.'));
      App.chiaTrang($('[data-ls]', host), S.ds, ds => html`<table><thead><tr><th>Lúc</th><th>Việc</th><th>Tên</th><th>Kết quả</th><th></th></tr></thead><tbody>${ds.map(r => html`<tr><td data-nhan="Lúc">${fmt.gio(r.luc)}<small>${r.nguoi || ''}</small></td><td data-nhan="Việc">${viec(r)}</td><td class="dk-cot" data-nhan="Tên">${r.ten}</td><td class="dk-cot" data-nhan="Kết quả">${kq(r)}</td>
        <td class="phai-chu">${!duoc() ? '' : r.tiep ? html`<button type="button" class="nut be chinh" data-tiep="${r.id}">${icon('dk_tiep')}Làm tiếp</button>` : r.lai ? html`<button type="button" class="nut be" data-lai="${r.id}">${icon('dk_lai')}Hoàn tác</button>` : r.loai === 'nhan_ban' && r.cap === 'camp' && r.tt === 'xong' ? html`<button type="button" class="nut be" data-xem="${r.moi_id}">Mở camp mới</button>` : ''}</td></tr>`)}</tbody></table>`, 10);
    };
    /* Còn việc đang làm thì tự hỏi lại, rời màn là thôi */
    const theo = () => { clearTimeout(hen); if (S?.dang) hen = setTimeout(async () => { if (!host.isConnected) return; await tai(); if (!S) return theo(); ve1(); if (S.dang < dang) xong?.(); dang = S.dang; theo(); }, 3000); };
    const lai = async () => { mo_ = true; await tai(); dang = S?.dang || 0; ve1(); theo(); };
    for (const h of new Set([host, tren])) on(h, 'click', '[data-dk-cd]', () => caiDat(() => { ve1(); xong?.(); }));
    on(host, 'click', '[data-tiep]', b => App.lam(b, () => api.post('/api/fb/tiep', { id: +b.dataset.tiep }), 'Đang làm tiếp').then(lai));
    on(host, 'click', '[data-lai]', b => App.lam(b, () => api.post('/api/fb/hoan_tac', { id: +b.dataset.lai, ma: maMoi() }), 'Đã trả lại như cũ').then(ok => { lai(); if (ok) xong?.(); }));
    on(host, 'click', '[data-xem]', b => mo(b, { id: b.dataset.xem }, () => { lai(); xong?.(); }));
    on(host, 'click', 'summary', s => { mo_ = !s.parentElement.open; });
    ve1(); setTimeout(theo);
    return lai;
  };
  return { tai, duoc, mo, lenh, keHoach, lenHet, khoi, caiDat, dung: { maMoi, oTien, soCamp }, get S() { return S; } };
})();
