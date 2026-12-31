'use strict';
/* Trợ lý chuyên môn, tab Cổng AI: khóa, model, giá của từng cổng, trần chi mỗi ngày, khóa cho phiên Claude Code. Chỉ quản lý thấy, chỉ Chủ hệ thống đổi được khóa. Khóa đã lưu không bao giờ hiện lại. */
(() => {
  let E, d;
  const MO = { claude: 'Anthropic Claude, gọi thẳng bằng khóa API', gpt: 'OpenAI, gọi thẳng bằng khóa API', gemini: 'Google Gemini, gọi thẳng bằng khóa API', phien: 'Phiên Claude Code hoặc Cowork tự lấy việc về làm, dùng gói thuê bao đang có', chep: 'Chép lệnh sang AI bất kỳ rồi dán kết quả về, không cần khóa' }, AI = ['claude', 'gpt', 'gemini'];
  const dsModel = c => (c.ds_model || []).map(m => typeof m === 'string' ? [m, m] : [m.ma || m.id, m.ten || m.ma || m.id]);
  const the = c => {
    const ai = AI.includes(c.ma), m = dsModel(c), coKhoa = c.co_khoa ?? c.san, chu = App.laChu();
    return html`<article class="khoi tc-cong" data-id="${c.ma}"><header><i class="tc-hinh ${c.san ? 'lam' : 'mat'}">${icon({ phien: 'may', chep: 'chep' }[c.ma] || 'nao')}</i><div><h2>${c.ten}</h2><small class="mo">${MO[c.ma] || ''}</small></div>${c.san ? Tc.chip('Sẵn sàng', 'la') : Tc.chip('Chưa mở')}</header>${!c.san && c.ly_do ? html`<p class="mo">${c.ly_do}</p>` : ''}
      ${ai && !chu && !coKhoa ? html`<p class="mo">${App.chiChu}</p>` : ai ? html`<form data-cong="${c.ma}" novalidate>${!chu ? html`<p class="mo">Đã có khóa. ${App.chiChu}</p>` : o('Khóa API', html`<input name="khoa" class="o-khoa" type="text" autocomplete="off" autocapitalize="none" spellcheck="false" maxlength="400" placeholder="${coKhoa ? 'Đã có khóa, dán khóa mới để thay' : 'Dán khóa vào đây'}">`)}${coKhoa || c.ma === 'claude' ? html`${o('Model', m.length ? chon('model', m, c.model || '', { rong: 'Chọn model' }) : html`<input name="model" maxlength="120" value="${c.model || ''}" placeholder="Lưu khóa để lấy danh sách">`)}${c.ma === 'claude' ? html`<p class="mo so">Giá đã có sẵn: vào ${Tc.usd(c.gia_vao)}, ra ${Tc.usd(c.gia_ra)} cho 1 triệu token</p>` : html`<div class="nl-doi">${o('Giá vào', html`<input name="gia_vao" type="number" step="any" min="0" inputmode="decimal" value="${c.gia_vao ?? ''}">`, { goi: 'USD cho 1 triệu token' })}${o('Giá ra', html`<input name="gia_ra" type="number" step="any" min="0" inputmode="decimal" value="${c.gia_ra ?? ''}">`, { goi: 'USD cho 1 triệu token' })}</div>`}` : ''}<div class="nhom-nut"><button type="submit" class="nut">${coKhoa ? 'Lưu' : 'Lưu khóa'}</button>${coKhoa ? html`${c.ma === 'claude' ? '' : html`<button type="button" class="nut phu" data-lam-moi="${c.ma}">Lấy lại danh sách model</button>`}${chu ? html`<button type="button" class="nut phu" data-bo-khoa="${c.ma}">Bỏ khóa</button>` : ''}` : ''}</div></form>` : ''}
      ${c.ma === 'phien' ? html`<p class="mo">${c.han ? `Khóa đang dùng tới ${fmt.ngay(c.han)}. ` : ''}Khóa này chỉ đọc lượt đang chờ ở cổng phiên và gửi kết quả của đúng lượt đó, không xem được gì khác trong CRM.</p>${!chu ? html`<p class="mo">Chỉ Chủ hệ thống tạo, bỏ được khóa này.</p>` : html`<div class="nhom-nut"><button type="button" class="nut" data-phien="tao">${icon('khoa')}${c.san ? 'Tạo khóa mới' : 'Tạo khóa phiên'}</button>${c.san ? html`<button type="button" class="nut phu" data-phien="bo">Bỏ khóa</button>` : ''}</div>`}` : ''}</article>`;
  };
  const veMan = () => {
    const h = { ...(Tc.d().han || {}), ...(d.han || {}), ...Object.fromEntries(['tran_lan', 'tran_usd', 'nguong'].filter(k => d[k] != null).map(k => [k, d[k]])) }, pt = h.tran_usd ? Math.min(1, (h.usd || 0) / h.tran_usd) : 0;
    ve($('[data-ds]', E), html`<section class="khoi tc-tran-khoi"><div><h2>Trần chi mỗi ngày</h2><p><b class="so">${Tc.usd(h.usd || 0)}</b> <span class="mo">đã dùng hôm nay${h.tran_usd ? `, trần ${Tc.usd(h.tran_usd)}` : ''}</span></p><i class="tc-tran ${pt > .8 ? 'gan' : ''}" role="img" aria-label="Đã dùng ${Math.round(pt * 100)}% trần"><u style="transform:scaleX(${pt})"></u></i><small class="mo">${fmt.so(h.lan || 0)} lượt hôm nay${h.tran_lan ? ` trên ${fmt.so(h.tran_lan)}` : ''}. Chạm trần thì CRM dừng gọi AI tới ngày mai.</small></div>
      <form data-tran novalidate>${o('Số lượt mỗi ngày', html`<input name="tran_lan" type="number" min="0" max="1000" inputmode="numeric" value="${h.tran_lan ?? ''}">`)}${o('USD mỗi ngày', html`<input name="tran_usd" type="number" min="0" step="any" inputmode="decimal" value="${h.tran_usd ?? ''}">`)}${o('Điểm đạt', html`<input name="nguong" type="number" min="50" max="100" inputmode="numeric" value="${h.nguong ?? 85}">`)}<button type="submit" class="nut">Lưu trần</button></form></section><div class="tc-congs">${d.cong.map(the)}</div>`);
  };
  const tai = async () => { d = await Tc.get('/cong'); veMan(); };
  const lai = async () => { await Promise.all([tai(), Tc.nap()]); };
  const so = v => v === '' || v == null ? null : Number(String(v).replace(',', '.'));
  const phien = viec => App.modal({ tieuDe: viec === 'tao' ? 'Tạo khóa cho phiên Claude Code' : 'Bỏ khóa phiên', rong: 'nho', nut: viec === 'tao' ? 'Tạo khóa' : 'Bỏ khóa', than: html`<div class="luoi mot"><p class="mo">${viec === 'tao' ? 'Tạo khóa mới thì khóa cũ hết dùng được ngay. Khóa chỉ hiện một lần.' : 'Phiên đang dùng khóa này sẽ không lấy việc được nữa.'}</p>${o('Mật khẩu của bạn', html`<input name="mat_khau" type="password" autocomplete="current-password">`, { bat: true })}</div>`,
    luu: async f => { if (!f.mat_khau) throw new Error('Nhập mật khẩu để xác nhận'); const r = await Tc.post('/cong/phien', { viec, mat_khau: f.mat_khau }); await lai(); if (viec === 'bo') return App.toast('Đã bỏ khóa'); setTimeout(() => App.modal({ tieuDe: 'Khóa phiên vừa tạo', rong: 'nho', than: html`<div class="luoi mot"><p class="nhac vang">${icon('canh')}<span>Chép ngay và cất vào chỗ giữ bí mật của phiên. Đóng hộp này là không xem lại được.</span></p><code class="tc-khoa">${r.khoa}</code>${r.han ? html`<small class="mo">Dùng tới ${fmt.ngay(r.han)}</small>` : ''}<button type="button" class="nut chinh" data-chep-khoa>${icon('chep')}Chép khóa</button></div>`, mo: x => on(x, 'click', '[data-chep-khoa]', () => App.chep(r.khoa, 'Đã chép khóa')) }), 350); } });
  Tc.TAB.cong = {
    ten: 'Cổng AI', khi: () => Tc.ql(),
    async dung(el) {
      E = el; ve(el, html`<div data-ds></div>`); const noi = $('[data-ds]', el);
      el.addEventListener('submit', e => {
        const f = e.target.closest('form'); if (!f || !el.contains(f)) return; e.preventDefault(); const nut = $('[type=submit]', f), v = App.form(f);
        if ('tran' in f.dataset) return App.lam(nut, async () => { await Tc.post('/cong/tran', { tran_lan: so(v.tran_lan), tran_usd: so(v.tran_usd), nguong: so(v.nguong) }); await lai(); }, 'Đã lưu trần');
        const b = { ma: f.dataset.cong }; if (v.khoa) b.khoa = v.khoa; if (v.model != null && v.model !== '') b.model = v.model; for (const k of ['gia_vao', 'gia_ra']) if (k in v) b[k] = so(v[k]);
        if (!b.khoa && !(d.cong.find(c => c.ma === b.ma).co_khoa)) { $('[name=khoa]', f).focus(); return App.toast('Dán khóa API trước', 'loi'); }
        App.lam(nut, async () => { await Tc.post('/cong', b); if (f.khoa) f.khoa.value = ''; await lai(); }, b.khoa ? 'Đã lưu khóa. Chọn model rồi nhập giá' : 'Đã lưu');
      });
      on(el, 'click', '[data-phien]', b => phien(b.dataset.phien)); on(el, 'click', '[data-tc-lai]', () => tai());
      on(el, 'click', '[data-lam-moi]', b => App.lam(b, async () => { await Tc.post('/cong', { ma: b.dataset.lamMoi, lam_moi: true }); await lai(); }, 'Đã lấy danh sách mới'));
      on(el, 'click', '[data-bo-khoa]', async b => { if (await App.hoi('Bỏ khóa này?', { nut: 'Bỏ khóa', nguy: true, giaiThich: 'Lượt mới không dùng được cổng này cho tới khi dán khóa khác.' })) App.lam(b, async () => { await Tc.post('/cong', { ma: b.dataset.boKhoa, khoa: '' }); await lai(); }, 'Đã bỏ khóa'); });
      await Tc.taiCham(noi, tai, Tc.cho('the', 4));
    },
  };
})();
