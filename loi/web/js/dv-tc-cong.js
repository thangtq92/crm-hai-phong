'use strict';
/* Trợ lý chuyên môn, tab Cổng AI: chọn một trong ba cách chạy AI rồi mới hiện phần phải điền của cách đó; dưới cùng là giới hạn mỗi ngày. ?cach=phien|chep|khoa mở sẵn một cách. Chỉ quản lý thấy, chỉ Chủ hệ thống đổi được khóa. Khóa đã lưu không bao giờ hiện lại. */
(() => {
  let E, d, cach = '', hang = '';
  const AI = ['claude', 'gpt', 'gemini'], NHA = { claude: 'Anthropic', gpt: 'OpenAI', gemini: 'Google' };
  /* Ba cách chạy, viết theo việc người dùng muốn làm: [mã, tên, CRM làm gì, tốn tiền thế nào, hình] */
  const CACH = [
    ['phien', 'Dùng Claude đang thuê', 'CRM tự gửi việc sang Claude, làm xong kết quả tự về.', 'Tính vào gói Claude đang thuê, không mua khóa', 'may'],
    ['chep', 'Tự chép rồi dán', 'Bạn chép lệnh, dán vào AI đang có, rồi dán câu trả lời về đây.', 'CRM không tốn thêm tiền', 'chep'],
    ['khoa', 'Mua khóa API', 'CRM gọi thẳng Claude, ChatGPT hoặc Gemini, không cần ai bấm.', 'Trả tiền cho hãng AI theo lượng dùng', 'nao']];
  const cong = ma => d.cong.find(c => c.ma === ma), coAi = () => AI.map(cong).filter(c => c.san), coKhoa_ = () => AI.map(cong).filter(c => c.co_khoa);
  /* Cách CRM đang tự chọn cho việc mới, cùng thứ tự với mac_dinh ở dv_tc_cong.py: khóa API, Claude đang thuê, chép tay */
  const dangDung = () => coAi().length ? 'khoa' : cong('phien').san ? 'phien' : 'chep';
  /* Đã nối mà khóa mới chưa được dùng lần nào (phien.dung rỗng) thì chưa chắc Claude đang giữ đúng khóa, nên chưa báo xanh */
  const tinhPhien = (p = d.phien || {}) => !cong('phien').san ? p.noi ? ['Cần khóa mới', 'cam'] : ['Chưa nối', 'xam'] : !p.noi ? ['Còn một bước', 'cam'] : p.dung ? ['Đã nối', 'la'] : ['Đã nối, chưa chạy lần nào', 'xanh'];
  const tinhKhoa = () => coAi().length ? [`Đã có ${coAi().map(c => c.ten).join(', ')}`, 'la'] : coKhoa_().length ? [`Đã có khóa ${coKhoa_().map(c => c.ten).join(', ')}, còn chọn bản AI`, 'cam'] : ['Chưa có khóa', 'xam'];
  const tinh = ma => ma === 'chep' ? ['Dùng được ngay', 'la'] : ma === 'khoa' ? tinhKhoa() : tinhPhien();
  const dsModel = c => (c.ds_model || []).map(m => typeof m === 'string' ? [m, m] : [m.ma || m.id, m.ten || m.ma || m.id]);
  const buoc = (so, xong, ten, than) => html`<li class="${xong ? 'xong' : ''}"><i aria-hidden="true">${xong ? icon('xong') : so}</i><div><h3>${ten}</h3>${than}</div></li>`;
  const theKhoa = c => {
    const m = dsModel(c), coKhoa = c.co_khoa ?? c.san, chu = App.laChu();
    return html`<div class="tab tc-tt tc-hangs" role="group" aria-label="Hãng AI">${AI.map(cong).map(x => html`<button type="button" data-hang="${x.ma}" aria-pressed="${String(x.ma === c.ma)}">${x.ten}${x.san ? icon('xong') : ''}</button>`)}</div>
      ${!c.san && coKhoa && c.ly_do ? html`<p class="mo">${c.ly_do}</p>` : ''}${!chu && !coKhoa ? html`<p class="mo">${App.chiChu}</p>` : html`<form data-cong="${c.ma}" novalidate>${!chu ? html`<p class="mo">Đã có khóa. ${App.chiChu}</p>` : o(`Khóa API của ${c.ten}`, html`<input name="khoa" class="o-khoa" type="text" autocomplete="off" autocapitalize="none" spellcheck="false" maxlength="400" placeholder="${coKhoa ? 'Đã có khóa, dán khóa mới để thay' : 'Dán khóa vào đây'}">`, { goi: `Lấy ở trang quản lý của ${NHA[c.ma]}. Lưu xong không hiện lại.` })}${coKhoa || c.ma === 'claude' ? html`${o('Bản AI', m.length ? chon('model', m, c.model || '', { rong: 'Chọn bản AI' }) : html`<input name="model" maxlength="120" value="${c.model || ''}" placeholder="Lưu khóa để lấy danh sách">`, { goi: 'Bản giỏi hơn thường đắt hơn' })}${c.ma === 'claude' ? html`<p class="mo so">Giá đã có sẵn: vào ${Tc.usd(c.gia_vao)}, ra ${Tc.usd(c.gia_ra)} cho 1 triệu token</p>` : html`<div class="nl-doi">${o('Giá vào', html`<input name="gia_vao" type="number" step="any" min="0" inputmode="decimal" value="${c.gia_vao ?? ''}" ${App.co('cd_tien') ? '' : 'disabled'}>`, { goi: 'USD cho 1 triệu token' })}${o('Giá ra', html`<input name="gia_ra" type="number" step="any" min="0" inputmode="decimal" value="${c.gia_ra ?? ''}" ${App.co('cd_tien') ? '' : 'disabled'}>`, { goi: 'USD cho 1 triệu token' })}</div>`}` : ''}<div class="nhom-nut"><button type="submit" class="nut">${coKhoa ? 'Lưu' : 'Lưu khóa'}</button>${coKhoa ? html`${c.ma === 'claude' ? '' : html`<button type="button" class="nut phu" data-lam-moi="${c.ma}">Lấy lại danh sách bản AI</button>`}${chu ? html`<button type="button" class="nut phu" data-bo-khoa="${c.ma}">Bỏ khóa</button>` : ''}` : ''}</div></form>`}`;
  };
  const thePhien = () => {
    const c = cong('phien'), p = d.phien || {}, chu = App.laChu();
    return html`<ol class="tc-buocs">${buoc(1, c.san, 'Tạo khóa', html`<p class="mo">${c.san ? `Khóa dùng tới ${fmt.ngay(c.han || p.het)}. Hết hạn thì tạo khóa mới và thay ở Claude.` : 'Khóa giống chìa riêng cho Claude vào lấy việc AI đang chờ rồi nộp kết quả. Claude không xem được gì khác trong CRM. Dùng được 90 ngày.'}</p>
        ${chu ? html`<div class="nhom-nut"><button type="button" class="nut ${c.san ? '' : 'chinh'}" data-phien="tao">${icon('khoa')}${c.san ? 'Tạo khóa mới' : 'Tạo khóa'}</button>${c.san ? html`<button type="button" class="nut phu" data-phien="bo">Bỏ khóa</button>` : ''}</div>` : html`<p class="mo">Chỉ Chủ hệ thống tạo, bỏ được khóa này.</p>`}`)}
      ${buoc(2, !!p.noi && c.san, 'Nối với Claude', Tc.guiThe(p, chu, c.san))}</ol>`;
  };
  const theChep = () => html`<ol class="tc-buocs">${buoc(1, false, 'Chọn việc', html`<p class="mo">Mở tab Dùng skill, chọn việc, ghi đề bài rồi bấm Chạy.</p>`)}${buoc(2, false, 'Chép sang AI', html`<p class="mo">Bấm Chép lệnh, dán vào AI bạn đang dùng.</p>`)}${buoc(3, false, 'Dán về', html`<p class="mo">Dán câu trả lời vào CRM, bấm Gửi kết quả.</p>`)}</ol><p><button type="button" class="nut" data-toi-dung>${icon('dich')}Mở Dùng skill</button></p>`;
  const theTran = () => {
    const h = { ...(Tc.d().han || {}), ...(d.han || {}), ...Object.fromEntries(['tran_lan', 'tran_usd', 'nguong'].filter(k => d[k] != null).map(k => [k, d[k]])) }, pt = h.tran_usd ? Math.min(1, (h.usd || 0) / h.tran_usd) : 0, mo = App.co('cd_tien') ? '' : 'disabled';
    return html`<section class="khoi tc-tran-khoi"><div><h2>Giới hạn mỗi ngày</h2><p><b class="so">${Tc.usd(h.usd || 0)}</b> <span class="mo">đã tốn hôm nay${h.tran_usd ? `, tối đa ${Tc.usd(h.tran_usd)}` : ''}</span></p><i class="tc-tran ${pt > .8 ? 'gan' : ''}" role="img" aria-label="Đã dùng ${Math.round(pt * 100)}% mức tối đa"><u style="transform:scaleX(${pt})"></u></i><small class="mo">Đã chạy ${fmt.so(h.lan || 0)} lượt bằng khóa API${h.tran_lan ? `, tối đa ${fmt.so(h.tran_lan)}` : ''}. Mức này chỉ tính cho cách Mua khóa API: chạm một trong hai thì nghỉ tới mai. Hai cách kia không tính vào đây.</small></div>
      <form data-tran novalidate>${o('Tối đa mấy lượt', html`<input name="tran_lan" type="number" min="0" max="1000" inputmode="numeric" value="${h.tran_lan ?? ''}" ${mo}>`)}${o('Tối đa bao nhiêu USD', html`<input name="tran_usd" type="number" min="0" step="any" inputmode="decimal" value="${h.tran_usd ?? ''}" ${mo}>`)}${o('Bài đạt từ mấy điểm', html`<input name="nguong" type="number" min="50" max="100" inputmode="numeric" value="${h.nguong ?? 85}">`)}<button type="submit" class="nut">Lưu</button>${mo ? html`<small class="mo tc-tran-chu">${App.chiTien}</small>` : ''}</form></section>`;
  };
  /* chiCach: chỉ vẽ lại phần chọn cách, giữ số đang gõ dở ở Giới hạn mỗi ngày */
  const veMan = chiCach => {
    const dung = dangDung(); cach ||= dung; hang ||= (coAi()[0] || coKhoa_()[0] || cong('claude')).ma; const ten = CACH.find(c => c[0] === dung)[1], chan = cong('phien').ly_do && cong('phien').ly_do === cong('claude').ly_do ? cong('phien').ly_do : '';
    if (!chiCach || !$('[data-o-cach]', E)) ve($('[data-ds]', E), html`<section class="khoi" data-o-cach></section>${theTran()}`);
    ve($('[data-o-cach]', E), html`<h2>Bạn muốn AI chạy bằng cách nào?</h2><p class="mo">Chọn một cách là đủ. Việc mới đang chạy theo cách: <b>${ten}</b>.${dung === 'phien' && !d.phien?.noi ? ' Chưa nối xong nên CRM chưa tự gửi, việc nằm chờ tới khi bạn mở phiên Claude hoặc tự chép.' : ''}</p>${chan ? html`<p class="nhac vang">${icon('canh')}<span>${chan}</span></p>` : ''}
      <div class="tc-cachs" role="group" aria-label="Cách chạy AI">${CACH.map(([ma, t, lam, tien, ic]) => html`<button type="button" data-cach="${ma}" aria-pressed="${String(ma === cach)}"><i class="tc-hinh">${icon(ic)}</i><span><b>${t}</b>${Tc.chip(...tinh(ma))}<small>${lam}</small><small class="tc-tien">${tien}</small></span></button>`)}</div>
      <div class="tc-cong" data-than-cach>${cach === 'khoa' ? theKhoa(cong(hang)) : cach === 'phien' ? thePhien() : theChep()}</div>`);
  };
  const tai = async () => { d = await Tc.get('/cong'); veMan(); };
  const lai = async () => { await Promise.all([tai(), Tc.nap()]); };
  const so = v => v === '' || v == null ? null : Number(String(v).replace(',', '.'));
  const phien = viec => App.modal({ tieuDe: viec === 'tao' ? 'Tạo khóa cho Claude đang thuê' : 'Bỏ khóa', rong: 'nho', nut: viec === 'tao' ? 'Tạo khóa' : 'Bỏ khóa', than: html`<div class="luoi mot"><p class="mo">${viec === 'tao' ? 'Tạo khóa mới thì khóa cũ hết dùng được ngay. Khóa chỉ hiện một lần.' : 'Claude sẽ không lấy việc được nữa cho tới khi có khóa mới.'}</p>${App.oMk()}</div>`,
    luu: async f => { if (!f.mat_khau) throw new Error('Nhập mật khẩu để xác nhận'); const daNoi = !!d.phien?.noi; const r = await Tc.post('/cong/phien', { viec, mat_khau: f.mat_khau }); await lai(); if (viec === 'bo') return App.toast('Đã bỏ khóa'); setTimeout(() => App.modal({ tieuDe: 'Khóa vừa tạo', rong: 'nho', than: html`<div class="luoi mot"><p class="nhac vang">${icon('canh')}<span>${daNoi ? 'Chép ngay, rồi thay khóa cũ trong môi trường Claude đang nối bằng khóa này.' : 'Chép ngay, bước 2 Nối với Claude sẽ cần dán.'} Đóng hộp này là không xem lại được.</span></p><code class="tc-khoa">${r.khoa}</code>${r.han ? html`<small class="mo">Dùng tới ${fmt.ngay(r.han)}</small>` : ''}<button type="button" class="nut chinh" data-chep-khoa>${icon('chep')}Chép khóa</button></div>`, mo: x => on(x, 'click', '[data-chep-khoa]', () => App.chep(r.khoa, 'Đã chép khóa')) }), 350); } });
  Tc.TAB.cong = {
    ten: 'Cổng AI', khi: () => Tc.ql(),
    hien(q) { if (CACH.some(c => c[0] === q.cach) && d) { cach = q.cach; veMan(true); } },
    async dung(el, q = {}) {
      cach = CACH.some(c => c[0] === q.cach) ? q.cach : ''; hang = '';
      E = el; ve(el, html`<div data-ds></div>`); const noi = $('[data-ds]', el);
      el.addEventListener('submit', e => {
        const f = e.target.closest('form'); if (!f || !el.contains(f)) return; e.preventDefault(); const nut = $('[type=submit]', f), v = App.form(f);
        if ('tran' in f.dataset) return App.lam(nut, async () => { if (Object.values(v).includes('')) throw new Error('Điền đủ các ô. Muốn tắt hẳn thì ghi số 0'); await Tc.post('/cong/tran', { ...('tran_usd' in v ? { tran_lan: so(v.tran_lan), tran_usd: so(v.tran_usd) } : {}), nguong: so(v.nguong) }); await lai(); }, 'Đã lưu giới hạn');
        const b = { ma: f.dataset.cong }; if (v.khoa) b.khoa = v.khoa; if (v.model != null && v.model !== '') b.model = v.model; for (const k of ['gia_vao', 'gia_ra']) if (k in v) b[k] = so(v[k]);
        if (!b.khoa && !(d.cong.find(c => c.ma === b.ma).co_khoa)) { $('[name=khoa]', f).focus(); return App.toast('Dán khóa API trước', 'loi'); }
        if (b.khoa) return App.hoiMk('Lưu khóa API', { nut: 'Lưu khóa', giaiThich: 'CRM hỏi thử bên AI trước, khóa dùng được mới lưu.' }, mat_khau => Tc.post('/cong', { ...b, mat_khau })).then(async xong => { if (xong) { f.khoa.value = ''; App.toast('Đã lưu khóa. Chọn bản AI rồi nhập giá'); await lai(); } });
        App.lam(nut, async () => { await Tc.post('/cong', b); if (f.khoa) f.khoa.value = ''; await lai(); }, 'Đã lưu');
      });
      const giuCho = (chon, ma) => { veMan(true); $(`[data-${chon}="${ma}"]`, el)?.focus({ preventScroll: true }); };
      on(el, 'click', '[data-cach]', b => { cach = b.dataset.cach; giuCho('cach', cach); }); on(el, 'click', '[data-hang]', b => { hang = b.dataset.hang; giuCho('hang', hang); }); on(el, 'click', '[data-toi-dung]', () => Tc.sangTab('dung'));
      on(el, 'click', '[data-phien]', b => phien(b.dataset.phien)); on(el, 'click', '[data-gui-noi]', () => Tc.guiNoi(lai)); on(el, 'click', '[data-gui-cat]', () => Tc.guiCat(lai)); on(el, 'click', '[data-tc-lai]', () => tai());
      on(el, 'click', '[data-lam-moi]', b => App.lam(b, async () => { await Tc.post('/cong', { ma: b.dataset.lamMoi, lam_moi: true }); await lai(); }, 'Đã lấy danh sách mới'));
      on(el, 'click', '[data-bo-khoa]', async b => { if (await App.hoiMk('Bỏ khóa này?', { nut: 'Bỏ khóa', nguy: true, giaiThich: 'Việc mới không chạy bằng AI này cho tới khi dán khóa khác.' }, mat_khau => Tc.post('/cong', { ma: b.dataset.boKhoa, khoa: '', mat_khau }))) { App.toast('Đã bỏ khóa'); await lai(); } });
      await Tc.taiCham(noi, tai, Tc.cho('the', 3));
    },
  };
})();
