'use strict';
/* Website, phần Ảnh trong ngăn một bài: thêm, chọn ảnh đại diện, đặt vào chữ, viết chữ thay thế. Chỉ sửa được lúc bài chưa gửi duyệt.
   Wb.oAnh(r) vẽ phần này; Wb.ganAnh(d, { id, r, truoc, tai }) gắn thao tác: truoc() lưu phần đang gõ dở, tai() đọc lại ngăn. */
(() => {
  const LON = 1600, NHAN = 'image/jpeg,image/png,image/webp';
  Wb.anhSrc = (id, ma) => `${GOC}/api/dv/web/anh?id=${id}&ma=${ma}`;
  const viTri = (a, r) => html`<select data-dat aria-label="Chỗ đặt trong bài"><option value="">${a.trong_bai ? 'Đang ở trong bài, chuyển chỗ' : 'Chưa đặt trong bài'}</option><option value="0">Sau đoạn mở đầu</option>${r.anh.vi_tri.map((t, i) => html`<option value="${i + 1}">Dưới tiêu đề: ${t}</option>`)}<option value="${r.anh.vi_tri.length + 1}">Cuối bài</option>${a.trong_bai ? html`<option value="rut">Lấy ra khỏi bài</option>` : ''}</select>`;
  const mot = (a, i, r, sua) => html`<li data-anh="${a.ma}"><img src="${Wb.anhSrc(r.bai.id, a.ma)}" alt="${a.alt || `Ảnh số ${i + 1}`}" loading="lazy"><div>
      <p class="wb-dau-viec"><b>Ảnh số ${i + 1}</b>${a.dai_dien ? html`<span class="tc-chip xanh">Ảnh đại diện</span>` : ''}${a.trong_bai ? html`<span class="tc-chip la">Trong bài</span>` : ''}${!a.dai_dien && !a.trong_bai ? html`<span class="tc-chip xam">Không dùng, không gửi lên web</span>` : ''}</p>
      ${sua ? html`<input data-alt maxlength="200" autocomplete="off" value="${a.alt}" placeholder="Chữ thay thế: tả ảnh bằng một câu ngắn" aria-label="Chữ thay thế của ảnh số ${i + 1}">${viTri(a, r)}<div class="nhom-nut">${a.dai_dien ? html`<button type="button" class="nut be" data-av="bo_dai_dien">Không dùng làm đại diện</button>` : html`<button type="button" class="nut be" data-av="dai_dien">Làm ảnh đại diện</button>`}<button type="button" class="nut be" data-av="bo">${icon('xoa')}Bỏ ảnh</button></div>` : html`<p class="mo">${a.alt || 'Chưa có chữ thay thế'}</p>`}</div></li>`;
  Wb.oAnh = r => {
    const sua = r.nut.includes('sua'), ds = r.anh?.ds || [];
    return html`<section data-phan-anh><h3>Ảnh <small class="mo so">${ds.length}/${r.anh.toi_da}</small></h3>
      <p class="mo">${ds.length ? 'Lúc đưa bài lên web, CRM tự tải các ảnh đang dùng lên WordPress rồi gắn vào bài.' : sua ? 'Chưa có ảnh. Ảnh đầu tiên bạn thêm sẽ làm ảnh đại diện.' : 'Bài không có ảnh.'}</p>
      ${ds.length ? html`<ul class="wb-anh">${ds.map((a, i) => mot(a, i, r, sua))}</ul>` : ''}
      ${sua && ds.length < r.anh.toi_da ? html`<label class="nut wb-them-anh">${icon('len')}<span>Thêm ảnh</span><input type="file" accept="${NHAN}" multiple hidden data-tep-anh></label>` : ''}</section>`;
  };
  Wb.ganAnh = (d, { id, r, truoc, tai }) => {
    const giu = async fn => { const t = $('.than', d), y = t.scrollTop; await truoc(); await fn(); await tai(); t.scrollTop = y; };
    const gui = (n, ma, viec, them = {}) => App.lam(n, () => giu(() => api.post(Wb.G + '/anh/sua', { id, ma, viec, ...them })));
    const ma = n => n.closest('[data-anh]').dataset.anh;
    on(d, 'change', '[data-tep-anh]', async i => {
      const ds = [...i.files], con = r().anh.toi_da - r().anh.ds.length; i.value = ''; if (!ds.length) return;
      if (ds.length > con) return App.toast(`Bài này chỉ thêm được ${con} ảnh nữa`, 'loi');
      const nhan = i.closest('label'), chu = $('span', nhan); i.disabled = true;
      try { await giu(async () => { for (const [k, f] of ds.entries()) { chu.textContent = `Đang gửi ${k + 1}/${ds.length}`; await api.tep(`${Wb.G}/anh?id=${id}`, await thuNho(f, LON)); } }); App.toast(`Đã thêm ${ds.length} ảnh`); }
      catch (e) { App.toast(e.message, 'loi'); await tai().catch(() => { }); }
    });
    on(d, 'change', '[data-alt]', i => gui(null, ma(i), 'alt', { alt: i.value }));
    on(d, 'change', '[data-dat]', s => s.value === 'rut' ? gui(null, ma(s), 'rut') : s.value !== '' && gui(null, ma(s), 'chen', { sau: +s.value }));
    on(d, 'click', '[data-av]', async n => {
      const v = n.dataset.av; if (v === 'bo' && !await App.hoi('Bỏ ảnh này khỏi bài?', { nut: 'Bỏ ảnh', nguy: true, giaiThich: 'Chỗ đặt ảnh trong chữ của bài cũng được xóa.' })) return;
      gui(n, ma(n), v);
    });
  };
})();
