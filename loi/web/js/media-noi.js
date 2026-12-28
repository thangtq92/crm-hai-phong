'use strict';
/* Phòng Media, phần nối ra ngoài một video: kiến thức chọn từ Bộ não dự án, làm cả loạt, phiếu giao việc, khóa của trạm dựng */
(() => {
  const boDau = t => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase();
  /* ---------- Kiến thức từ Bộ não ---------- */
  Md.kienThuc = x => {
    const chon_ = x.duyet && App.trungTam ? html`<button type="button" class="nut" data-bo-nao>${icon('chep')}${x.ngu_canh.length ? 'Chọn lại' : 'Chọn từ Bộ não'}</button>` : '';
    if (!x.ngu_canh.length && !chon_) return '';
    return html`<section class="md-kien"><header><h3>Kiến thức dự án cho video này</h3>${chon_}</header>${x.ngu_canh.length ? x.ngu_canh.map(n => html`<details><summary>${n.ten}</summary><p>${n.nd || 'Mục này chưa có lời mô tả'}</p></details>`) : html`<p class="mo">Chưa chọn mục nào. Chọn vài mục đã chốt để Claude viết đúng dự án.</p>`}</section>`;
  };
  const boNao = async (x, tai) => {
    const ma = App.meta.du_an.ma, d = await trungTam(`media/bo-nao?ma=${encodeURIComponent(ma)}&bai=${x.bai.id}`);
    if (!d.vung.length) return App.toast('Bộ não dự án chưa có mục nào đã chốt', 'loi');
    const m = App.modal({ tieuDe: 'Chọn kiến thức từ Bộ não', rong: 'rong', nut: 'Dùng các mục này', than: html`<p class="nhac">Mục đã chọn thì ai xem được video này cũng đọc được, và đi kèm lệnh gửi Claude. Đừng chọn mục còn giữ kín.</p>
      <div class="loc"><input type="search" data-tim placeholder="Tìm mục" aria-label="Tìm mục"><span class="mo so" data-dem></span></div>
      <div class="md-chon-kt">${d.vung.map(v => html`<fieldset><legend>${v.ten}</legend>${v.muc.map(k => html`<label class="o-tick"><input type="checkbox" name="muc" data-ds value="${k.id}" ${k.chon ? 'checked' : ''}><span><b>${k.ten}</b><small>${k.mo}</small></span></label>`)}</fieldset>`)}</div>`,
      luu: async f => { if (f.muc.length > d.toi_da) throw new Error(`Chọn tối đa ${d.toi_da} mục`); const r = await trungTam('media/bo-nao', { ma, bai: x.bai.id, muc: f.muc }); await tai(); App.toast(r.so ? `Đã đưa ${r.so} mục vào video` : 'Đã bỏ hết kiến thức từ Bộ não'); } });
    const dem = () => { const n = $$('[name=muc]:checked', m).length, e = $('[data-dem]', m); e.textContent = `Đã chọn ${n} trên ${d.toi_da}`; e.classList.toggle('md-tre', n > d.toi_da); };
    m.addEventListener('change', dem); dem();
    $('[data-tim]', m).addEventListener('input', e => { const t = boDau(e.target.value.trim()); $$('.md-chon-kt label', m).forEach(l => { l.hidden = !!t && !boDau(l.textContent).includes(t); }); $$('.md-chon-kt fieldset', m).forEach(f => { f.hidden = !$('label:not([hidden])', f); }); });
  };

  /* ---------- Cả loạt, phiếu giao việc ---------- */
  Md.keNut = x => {
    const cho = x.sua && App.trungTam && x.ke.some(k => k.nguoi_id && !k.xong && !k.phieu);
    return html`${x.loat_tong ? html`<p class="mo">Video ${x.bai.loat_so} trong loạt ${x.loat_tong} video. <button type="button" class="nut-chu" data-xem-loat>Xem cả loạt</button></p>` : ''}
      <div class="md-nuts">${cho ? html`<button type="button" class="nut" data-phieu>${icon('them')}${x.loat_tong ? 'Tạo phiếu cho cả loạt' : 'Tạo phiếu giao việc'}</button>` : ''}${x.sua && !x.loat_tong && x.bai.buoc <= 1 ? html`<button type="button" class="nut" data-loat>${icon('chep')}Làm cả loạt</button>` : ''}</div>`;
  };
  const loat = (x, tai) => {
    const b = x.bai; if (b.thieu.length) return App.toast(`Đề bài còn thiếu ${b.thieu.join(', ')}`, 'loi');
    let hen = 0;
    const doc = f => ({ id: b.id, so_ban: f.so_ban, nhip: f.nhip, han: f.han });
    const m = App.modal({ tieuDe: 'Làm cả loạt từ đề bài này', rong: 'rong', nut: 'Lập loạt', than: html`<div class="luoi">
      ${o('Số video', html`<input name="so_ban" inputmode="numeric" value="6">`, { bat: true })}${o('Mỗi tuần đăng', chon('nhip', [1, 2, 3, 4, 5, 6, 7].map(n => [n, `${n} video`]), 3))}${o('Ngày đăng video cuối', oNgay('han', congNgay(homNay(), 28), { min: homNay() }), { bat: true })}
      <div class="ca" data-xem-truoc aria-live="polite"></div>
      ${o('Mỗi video nói ý gì', html`<textarea name="y" rows="5" placeholder="Mỗi dòng là ý của một video. Bỏ trống thì các video dùng chung thông điệp">${b.thong_diep ? b.thong_diep + '\n' : ''}</textarea>`, { ca: true, goi: 'Mỗi video một ý khác nhau thì mới biết ý nào thắng' })}
      ${Object.entries(Md.D.vai).map(([k, t]) => o(t, nvChon('ng_' + k, k === 'viet' ? b.giu_id || '' : '', { rong: 'Giao sau', nhan: t })))}</div>`,
      luu: async f => { const r = await api.post('/api/media/loat', { ...doc(f), y: f.y, nguoi: Object.fromEntries(Object.keys(Md.D.vai).map(k => [k, f['ng_' + k]])) }); await tai(); App.toast(`Đã lập loạt ${r.so} video`); } });
    const xem = async () => {
      const f = Object.fromEntries(new FormData($('form', m))), n = $('[data-xem-truoc]', m), lan = ++hen;
      try { const r = await api.get('/api/media/loat/thu', doc(f)); if (lan === hen) ve(n, html`<p class="nhac ${r.kip ? '' : 'vang'}">${r.cau.join(' ')} ${r.bo_bot.join(' ')}</p><p class="md-ngay so">${r.ngay.map((d, i) => html`<span><small>Video ${i + 1}</small>${fmt.ngayNgan(d)}</span>`)}</p>`); }
      catch (e) { if (lan === hen) ve(n, html`<p class="nhac vang">${e.message}</p>`); }
    };
    let doi; m.addEventListener('input', e => { if (['so_ban', 'nhip', 'han'].includes(e.target.name)) { clearTimeout(doi); doi = setTimeout(xem, 350); } }); xem();
  };
  const phieu = (b, x, tai) => App.lam(b, async () => {
    const r = await trungTam('media/phieu', { ma: App.meta.du_an.ma, bai: x.bai.id, loat: !!x.loat_tong }); await tai();
    if (r.bo_qua.length) App.modal({ tieuDe: r.so ? `Đã tạo ${r.so} phiếu, còn phần chưa giao được` : 'Chưa giao được', rong: 'nho', than: html`<ul>${r.bo_qua.map(c => html`<li>${c}</li>`)}</ul>` });
    else App.toast(r.so ? `Đã tạo ${r.so} phiếu, xem ở Mục tiêu và giao việc` : 'Không còn bước nào cần tạo phiếu');
  });
  Md.noiGan = (d, lay, tai) => {
    on(d, 'click', '[data-bo-nao]', b => App.lam(b, () => boNao(lay(), tai))); on(d, 'click', '[data-loat]', () => loat(lay(), tai));
    on(d, 'click', '[data-phieu]', b => phieu(b, lay(), tai)); on(d, 'click', '[data-xem-loat]', () => { const i = lay().bai.loat_id; d.dong(); App.diToi('phong-media', { loat: i }); });
  };

  /* ---------- Trạm dựng ---------- */
  const hienKhoa = (r, ten) => App.modal({ tieuDe: `Khóa của ${ten}`, than: html`<p class="nhac vang">Khóa chỉ hiện một lần này. Đóng hộp là không xem lại được, mất thì tạo khóa khác.</p>
      <div class="md-khoa"><code>${r.khoa}</code><button type="button" class="nut chinh" data-chep-khoa>${icon('chep')}Chép khóa</button></div>
      <ol class="md-huong"><li>Chép tệp tram_media.py vào máy dựng, máy đó cần có Python và Claude.</li><li>Chạy <code>python tram_media.py cai ${location.origin}</code> rồi dán khóa.</li><li>Chạy <code>python tram_media.py lay</code> để nhận việc. Muốn tự nhận thì đặt lịch chạy lệnh này.</li></ol>
      <p class="mo">Không gửi khóa qua chat, email. Nghi lộ thì bấm Thu hồi, máy đó không vào được nữa.</p>`, mo: d => on(d, 'click', '[data-chep-khoa]', () => App.chep(r.khoa, 'Đã chép khóa')) });
  Md.tram = async () => {
    const m = App.modal({ tieuDe: 'Trạm dựng', than: html`<div data-tram></div>` }), n = $('[data-tram]', m);
    const tai = async () => {
      const { ds } = await api.get('/api/media/tram');
      ve(n, html`<p>Trạm dựng là máy của công ty có Claude, tự lấy lệnh làm video đã duyệt về làm. Mỗi máy một khóa riêng.</p>${ds.length ? html`<ul class="md-tram">${ds.map(t => html`<li class="${t.thu_hoi ? 'tat' : ''}"><div><b>${t.ten}</b><small class="mo">Khóa đuôi ${t.duoi}. ${t.thu_hoi ? `Thu hồi ${fmt.gio(t.thu_hoi)}` : t.dung ? `Gọi gần nhất ${fmt.gio(t.dung)}` : 'Chưa gọi lần nào'}${t.dang ? `, đang giữ ${t.dang} việc` : ''}</small></div>${t.thu_hoi ? '' : html`<button type="button" class="nut" data-thu="${t.id}">Thu hồi</button>`}</li>`)}</ul>` : ''}
        <div class="md-tao-tram"><label class="o"><span>Tên máy</span><input data-ten-may maxlength="60" placeholder="Máy phòng Media"></label><button type="button" class="nut chinh" data-tao-khoa>Tạo khóa</button></div>`);
    };
    on(n, 'keydown', '[data-ten-may]', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); $('[data-tao-khoa]', n).click(); } });
    on(n, 'click', '[data-tao-khoa]', b => { const ten = $('[data-ten-may]', n).value.trim(); App.lam(b, async () => { const r = await api.post('/api/media/tram/tao', { ten }); await tai(); hienKhoa(r, ten); }); });
    on(n, 'click', '[data-thu]', async b => { if (await App.hoi('Thu hồi khóa này?', { nut: 'Thu hồi', nguy: true, giaiThich: 'Máy đang dùng khóa này không lấy việc được nữa. Việc nó đang giữ quay lại hàng đợi.' })) App.lam(b, async () => { await api.post('/api/media/tram/thu_hoi', { id: +b.dataset.thu }); await tai(); }, 'Đã thu hồi'); });
    await tai();
  };
})();
