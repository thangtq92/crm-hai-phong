'use strict';
/* Nơi nhận khách: mỗi landing một thẻ, thấy ngay đã nhận được gì chưa. Chỉ Chủ hệ thống */
const KW_F = '/tt/api/khach-web/form';
const kwSuaNoi = (d, f, xong) => App.modal({ tieuDe: f ? 'Sửa nơi nhận' : 'Tạo nơi nhận', huongDan: 'khach-web', nut: f ? 'Lưu' : 'Tạo và lấy mã',
  than: html`<div class="luoi mot">${o('Tên nơi nhận', html`<input name="ten" maxlength="60" value="${f?.ten || ''}" placeholder="Ví dụ: Trang giới thiệu CRM" required>`, { bat: true })}
    ${o('Địa chỉ trang', html`<textarea name="trang" rows="2" placeholder="https://tencongty.vn" required>${(f?.trang || []).join('\n')}</textarea>`, { bat: true, goi: 'Mỗi dòng một địa chỉ. Chỉ các trang này gửi được khách về' })}
    ${o('Dự án', chon('du_an_id', d.du_an, f?.du_an_id || '', { rong: 'Không gắn dự án' }))}</div>
    <label class="kiem" data-kw-tu ${d.ban_hang.includes(f?.du_an_id) ? '' : 'hidden'}><input type="checkbox" name="tu_chuyen" ${f?.tu_chuyen ? 'checked' : ''}><span>Tự chuyển khách mới sang màn Khách hàng của dự án</span></label>
    <fieldset class="kw-nguoi"><legend>Ai được xem và nhận chuông</legend>${d.nguoi.map(([i, t]) => html`<label class="kiem"><input type="checkbox" name="n${i}" ${f?.nguoi.includes(i) ? 'checked' : ''}><span>${t}</span></label>`)}</fieldset><p class="mo">Không chọn ai thì chỉ Chủ hệ thống thấy.</p>
    ${f ? html`<label class="kiem"><input type="checkbox" name="bat" ${f.bat ? 'checked' : ''}><span>Đang nhận khách</span></label>` : ''}`,
  mo: h => on(h, 'change', '[name=du_an_id]', s => { const c = d.ban_hang.includes(+s.value); $('[data-kw-tu]', h).hidden = !c; if (!c) $('[name=tu_chuyen]', h).checked = false; }),
  luu: async (_, h) => { const r = await api.post(KW_F, { id: f?.id, ten: $('[name=ten]', h).value, trang: $('[name=trang]', h).value.split(/\s+/).filter(Boolean), du_an_id: +$('[name=du_an_id]', h).value || null, nguoi: d.nguoi.map(n => n[0]).filter(i => $(`[name=n${i}]`, h).checked), bat: f ? $('[name=bat]', h).checked : true, tu_chuyen: $('[name=tu_chuyen]', h).checked });
    App.toast(f ? 'Đã lưu' : 'Đã tạo'); await xong(r); } });
const kwVeNoi = async el => {
  const d = await api.get(KW_F), ten = Object.fromEntries(d.du_an), ai = Object.fromEntries(d.nguoi), lai = () => kwVeNoi(el);
  ve(el, html`<div class="kw-dau"><p class="mo">Mỗi landing một nơi nhận. Tạo xong thì lấy mã dán vào trang, khách tự về đây.</p><button type="button" class="nut chinh" data-kw-tao>${icon('them')}<span>Tạo nơi nhận</span></button></div>
    ${d.ds.length ? html`<div class="kw-noi">${d.ds.map(f => html`<article class="khoi"><header><b>${f.ten}</b><span class="tt ${!f.bat ? '' : f.so ? 'tot' : 'chu-y'}">${!f.bat ? 'Tạm dừng' : f.so ? 'Đang nhận' : 'Chưa có khách'}</span></header>
      <p class="kw-day"><i>${icon('bieudo')}</i><s class="${f.bat && f.so ? 'thong' : ''}"></s><i>${icon('khach')}</i><span><b class="so">${fmt.so(f.so)}</b> khách${f.cuoi ? html`<small>gần nhất ${fmt.gio(f.cuoi)}</small>` : ''}</span></p>
      <small>${f.trang.map(t => t.replace('https://', '')).join(', ')}${ten[f.du_an_id] ? `. Dự án ${ten[f.du_an_id]}${f.tu_chuyen ? ', tự chuyển khách' : ''}` : ''}</small><small>${f.nguoi.length ? `Nhận chuông: ${f.nguoi.map(i => ai[i]).filter(Boolean).join(', ')}` : 'Nhận chuông: Chủ hệ thống'}</small>
      <footer><button type="button" class="nut" data-kw-ma="${f.id}">${icon('chep')}<span>Lấy mã</span></button><button type="button" class="nut phu" data-kw-sua="${f.id}">Sửa</button></footer></article>`)}</div>` : trong('Chưa nối landing nào', 'Tạo nơi nhận đầu tiên, mất khoảng một phút.')}`);
  const tim = i => d.ds.find(f => f.id === +i);
  el.onclick = e => { const b = e.target.closest('button'); if (!b) return;
    if ('kwTao' in b.dataset) kwSuaNoi(d, null, async r => { await lai(); setTimeout(async () => kwLayMa((await api.get(KW_F)).ds.find(f => f.id === r.id))); });
    if (b.dataset.kwSua) kwSuaNoi(d, tim(b.dataset.kwSua), lai);
    if (b.dataset.kwMa) kwLayMa(tim(b.dataset.kwMa)); };
};
