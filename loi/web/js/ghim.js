'use strict';
/* Hộp chọn menu ghim (tối đa 6), dùng chung cho dự án và Trung tâm. Phần vẽ nhóm Hay dùng ở thanh bên là Ghim trong core.js.
   App.ghimMenu({ noi, nhom: [[tên nhóm, [mã màn]]], ten, dang, coRieng, gui, vai, them })
   gui: đường lưu của mình. vai: đường đọc, lưu mặc định của vai trò, không có quyền thì để trống. them: tham số gửi kèm */
App.ghimMenu = async ({ noi, nhom, ten, dang, coRieng, gui, vai, them }) => {
  const luu = ds => api.post(gui, { ...them, ds });
  let cacVai = [];
  if (vai) try { cacVai = (await api.get(vai, them)).ds; } catch (e) { return App.toast(e.message, 'loi'); }
  const co = new Set(nhom.flatMap(n => n[1])); let cho = '', chon1 = [...dang], ngoai = []; /* ngoai: menu của vai đó mà người đang sửa không mở được, giữ lại khi lưu */
  const than = () => html`${cacVai.length ? html`<label class="o"><span>Áp dụng cho</span><select data-cho>${[['', 'Riêng tôi'], ...cacVai.map(v => [v.id, 'Mọi người vai ' + v.ten])].map(([v, t]) => html`<option value="${v}" ${v === cho ? 'selected' : ''}>${t}</option>`)}</select></label>
      ${cho ? html`<p class="mo">Ai đã tự ghim thì giữ của người đó. Người trong vai chỉ thấy menu họ được mở.</p>` : ''}` : ''}
    <div class="ghim-dau"><b>Đang ghim ${chon1.length + ngoai.length}/${Ghim.TOI_DA}</b>${!cho && coRieng ? html`<button type="button" class="nut be" data-mac-dinh>Về mặc định của vai</button>` : ''}</div>
    ${chon1.length ? html`<ol class="ghim-ds">${chon1.map((i, k) => html`<li>${icon(App.pages[i].icon)}<span>${ten(i)}</span><button type="button" class="nut-icon" data-len="${i}" ${k ? '' : 'disabled'} title="Lên trên" aria-label="Đưa ${ten(i)} lên trên">${icon('len')}</button><button type="button" class="nut-icon" data-bo="${i}" title="Bỏ ghim" aria-label="Bỏ ghim ${ten(i)}">${icon('dong')}</button></li>`)}</ol>` : html`<p class="mo">Chọn những menu bạn mở mỗi ngày ở dưới.</p>`}
    ${ngoai.length ? html`<p class="mo">Có thêm ${ngoai.length} menu của vai này mà bạn không mở được, vẫn được giữ.</p>` : ''}
    ${nhom.map(([t, ds]) => html`<fieldset class="ghim-nhom"><legend>${t || 'Chung'}</legend>${ds.map(i => html`<label><input type="checkbox" value="${i}" ${chon1.includes(i) ? 'checked' : ''} ${!chon1.includes(i) && chon1.length + ngoai.length >= Ghim.TOI_DA ? 'disabled' : ''}>${icon(App.pages[i].icon)}<span>${ten(i)}</span></label>`)}</fieldset>`)}`;
  App.modal({
    tieuDe: 'Ghim menu hay dùng, ' + noi, than: html`<div data-ghim-than></div>`, nut: 'Lưu',
    luu: async () => { await (cho ? api.post(vai, { ...them, vai: cho, ds: [...chon1, ...ngoai] }) : luu(chon1)); App.toast('Đã lưu menu ghim'); setTimeout(() => App.mo()); },
    mo: d => {
      const el = $('[data-ghim-than]', d), veLai = giu => { ve(el, than()); if (giu) $(giu, el)?.focus({ preventScroll: true }); };
      veLai();
      on(d, 'change', '[data-cho]', s => { cho = s.value; const ds = cho ? cacVai.find(v => v.id === cho).ghim : dang; chon1 = ds.filter(i => co.has(i)); ngoai = cho ? ds.filter(i => !co.has(i)) : []; veLai('[data-cho]'); });
      on(d, 'change', '.ghim-nhom input', c => { chon1 = c.checked ? [...chon1, c.value] : chon1.filter(i => i !== c.value); const k = `input[value="${c.value}"]`, y = c.getBoundingClientRect().top; veLai(k); const m = $(k, el), cuon = el.closest('.than'); if (m && cuon) cuon.scrollTop += m.getBoundingClientRect().top - y; }); /* danh sách ở trên dài thêm thì ô vừa bấm vẫn đứng yên */
      on(d, 'click', '[data-bo]', b => { chon1 = chon1.filter(i => i !== b.dataset.bo); veLai(); });
      on(d, 'click', '[data-len]', b => { const k = chon1.indexOf(b.dataset.len); [chon1[k - 1], chon1[k]] = [chon1[k], chon1[k - 1]]; veLai(`[data-len="${b.dataset.len}"]`); });
      on(d, 'click', '[data-mac-dinh]', b => App.lam(b, async () => { await luu(null); d.dong(); App.mo(); }, 'Đã về mặc định của vai'));
    },
  });
};
