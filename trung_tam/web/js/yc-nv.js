'use strict';
/* Sổ yêu cầu ở trang làm việc: ai cũng gửi góp ý, báo lỗi, đề xuất và xem đã làm tới đâu. Người giao việc duyệt ở màn so-yeu-cau (yc-duyet.js). Máy chủ: yc_nv.py */
(() => {
  const U = '/tt/api/so-yeu-cau/nv', ANH = U + '/anh', url = (ma, nho) => `${ANH}?ma=${ma}${nho ? '&nho=1' : ''}`;
  const TT = { cho: ['dong_ho', 'cam', 'chu-y'], duyet: ['viec', 'xanh', 'moi'], dang: ['len', 'troi', 'dang'], xong: ['xong', 'la', 'tot'], khong: ['dong', 'do', 'dung'] }, MAU = { 1: 'do', 2: 'cam', 3: 'xanh', 4: 'mo' };
  const nhanTT = (r, ten) => html`<span class="tt ${TT[r.tt][2]}">${ten.tt[r.tt]}</span>`, nhanUu = (r, ten) => html`<span class="ycn-muc ${MAU[r.uu]}">${ten.uu[r.uu]}</span>`;
  const ai = r => html`<span class="ycn-ai">${chuDau(r.nguoi.ten, 'be', r.nguoi)}<span>${r.toi ? 'Bạn' : r.nguoi.ten}<small class="mo so">${fmt.gio(r.luc)}</small></span></span>`;
  const soan = (d, r, san) => App.ycForm({ tieuDe: r ? `Sửa ${r.ma}` : san ? 'Báo còn lỗi' : 'Gửi yêu cầu', nut: r ? 'Lưu' : 'Gửi yêu cầu', ten: d.ten, r: r || san, tieu: d.muc.tieu, mo: d.muc.mo, anh: d.muc.anh - (r ? r.anh.length : 0) || 1, duong: ANH, nhanUu: 'Mức ưu tiên bạn đề nghị',
    dan: 'Cả công ty đọc được phần chữ. Đừng ghi tên, số điện thoại khách.',
    luu: async ({ bo, ...v }) => { const k = await api.post(U, r ? { viec: 'sua', id: r.id, ...v, bo } : { viec: 'gui', ...v }); App.toast(r ? 'Đã lưu' : `Đã gửi ${k.ma}, chờ duyệt`); if (r) App.lamMoi(); else { App.diToi('yeu-cau', { cua: 'toi' }); App.lamMoi(); } } });
  /* Đã xong mà vẫn sai: gửi yêu cầu mới, điền sẵn việc cũ để người duyệt nối được */
  const conLoi = (d, r) => soan(d, null, { tieu: `Còn lỗi: ${r.tieu}`.slice(0, d.muc.tieu), mo: `Đã báo ở ${r.ma}, bản mới lên vẫn còn lỗi.\nHiện đang ra sao: `, loai: 'sua', uu: r.uu, anh: [] });
  const xem = (d, r) => App.viecChung().then(() => {
    const h = App.modal({ tieuDe: r.ma, keo: true, than: html`<div class="ycn-ct"><h3>${r.tieu}</h3><p class="ycn-hang">${nhanTT(r, d.ten)}<span class="ycn-loai-nhan">${d.ten.loai[r.loai] || 'Chưa ghi loại'}</span>${nhanUu(r, d.ten)}</p>${ai(r)}
      ${r.ly ? html`<p class="ycn-ly"><b>Lý do không làm</b>${r.ly}</p>` : ''}${r.mo ? html`<p class="ycn-mo">${r.mo}</p>` : html`<p class="mo">Không có mô tả thêm.</p>`}
      ${r.anh.length ? html`<div class="vc-anh ycn-co">${r.anh.map((a, k) => html`<span><button type="button" data-ycn-lon="${k}" aria-label="Xem ảnh ${k + 1}"><img src="${url(a.ma, true)}" alt="" loading="lazy"></button></span>`)}</div>` : r.so_anh ? html`<p class="mo">Có ${r.so_anh} ảnh, chỉ người gửi và người duyệt mở được.</p>` : ''}
      <p class="mo so">Gửi ${fmt.gio(r.luc)}${r.sua ? `, sửa ${fmt.gio(r.sua)}` : ''}${r.doi ? `, quyết định ${fmt.gio(r.doi)}` : ''}</p>
      ${r.sua_duoc ? html`<div class="ycn-nut"><button type="button" class="nut" data-ycn-rut>Rút yêu cầu</button><button type="button" class="nut chinh" data-ycn-sua>Sửa</button></div>` : r.toi && r.tt === 'xong' && d.con ? html`<div class="ycn-nut"><button type="button" class="nut" data-ycn-con-loi>Còn lỗi, báo lại</button></div>` : ''}</div>` });
    on(h, 'click', '[data-ycn-con-loi]', () => { h.dong(); conLoi(d, r); });
    on(h, 'click', '[data-ycn-lon]', b => App.VC.xemAnh(r.anh.map(a => a.ma), +b.dataset.ycnLon, url));
    on(h, 'click', '[data-ycn-sua]', () => { h.dong(); soan(d, r); });
    on(h, 'click', '[data-ycn-rut]', async b => { if (await App.hoi(`Rút ${r.ma}? Chữ và ảnh bị xóa, không lấy lại được.`, { nut: 'Rút yêu cầu', nguy: true })) App.lam(b, async () => { await api.post(U, { viec: 'rut', id: r.id }); h.dong(); App.lamMoi(); }, 'Đã rút yêu cầu'); });
  });
  App.page('yeu-cau', {
    ten: 'Sổ yêu cầu', icon: 'chep',
    async render(el, q) {
      const cua = q.cua === 'toi' ? 'toi' : '', trang = +q.trang || 1, loc = { cua, loai: q.loai || '', tt: TT[q.tt] ? q.tt : '' }, d = await api.get(U, { ...loc, trang, moi: soDong() });
      const di = them => App.diToi('yeu-cau', Object.fromEntries(Object.entries({ ...loc, ...them }).filter(([, v]) => v))), tong = Object.values(d.dem).reduce((a, b) => a + b, 0);
      if (!d.ds.length && d.tong && trang > 1) return di({});
      ve(el, html`<div class="dau"><h1>Sổ yêu cầu</h1><div class="tab ycn-tab">${[['', 'Mọi người'], ['toi', 'Của tôi']].map(([k, t]) => html`<button type="button" data-ycn-cua="${k}" aria-pressed="${String(k === cua)}">${t}</button>`)}</div>${App.me.quyen.includes('so-yeu-cau') ? html`<a class="nut" href="/admin#so-yeu-cau?tab=duyet" data-roi>${icon('viec')}<span>Duyệt việc</span></a>` : ''}<button type="button" class="nut chinh" data-ycn-moi ${d.con ? '' : 'disabled'}>${icon('them')}<span>Gửi yêu cầu</span></button></div>
        ${d.con ? '' : html`<p class="mo">Hôm nay bạn đã gửi đủ số yêu cầu. Mai gửi tiếp.</p>`}
        ${Tam.nhom({ thuoc: 'data-ycn-tt', dang: loc.tt, nhan: 'Tình trạng', ds: [{ khoa: '', ten: 'Tất cả', icon: 'chep', mau: 'xanh', so: tong }, ...Object.entries(d.ten.tt).map(([k, t]) => ({ khoa: k, ten: t, icon: TT[k][0], mau: TT[k][1], so: d.dem[k] }))] })}
        <div class="ycn-loc">${chon('loai', Object.entries(d.ten.loai), loc.loai, { rong: 'Tất cả loại', nhan: 'Loại yêu cầu' })}</div>
        ${d.ds.length ? html`<div class="bang the ycn-bang">${phanTrang({ tong: d.tong, trang, moi: d.moi })}<table><thead><tr><th>Yêu cầu</th><th class="ycn-c2">Loại, mức</th><th class="ycn-c3">Người gửi</th><th class="ycn-c4">Tình trạng</th></tr></thead><tbody>${d.ds.map((r, i) => html`<tr>
          <td class="dau-the"><button type="button" class="sl-ten" data-ycn-mo="${i}"><b>${r.tieu}</b></button>${r.mo ? html`<p class="ycn-gon">${r.mo}</p>` : ''}<small class="mo so">${r.ma}${r.so_anh ? `, ${r.so_anh} ảnh` : ''}</small></td>
          <td data-nhan="Loại, mức"><span class="ycn-loai-nhan">${d.ten.loai[r.loai] || ''}</span> ${nhanUu(r, d.ten)}</td><td data-nhan="Người gửi">${ai(r)}</td><td data-nhan="Tình trạng">${nhanTT(r, d.ten)}${r.ly ? html`<p class="ycn-gon">${r.ly}</p>` : ''}</td></tr>`)}</tbody></table></div>`
          : trong(tong ? 'Không có yêu cầu nào khớp' : cua ? 'Bạn chưa gửi yêu cầu nào' : 'Chưa có yêu cầu nào', 'Thấy chỗ khó dùng, bị lỗi hay muốn thêm gì thì bấm Gửi yêu cầu.')}`);
      if (/^\d+$/.test(q.loi || '')) { history.replaceState(null, '', location.hash.replace(/&loi=\d+/, '')); const m = (await api.get(U, { id: q.loi })).ds[0]; if (m && d.con) conLoi(d, m); }
      on(el, 'click', '[data-ycn-moi]', b => App.lam(b, () => soan(d)));
      on(el, 'click', '[data-ycn-mo]', b => App.lam(b, () => xem(d, d.ds[+b.dataset.ycnMo])));
      on(el, 'click', '[data-ycn-cua]', b => di({ cua: b.dataset.ycnCua })); on(el, 'click', '[data-ycn-tt]', b => di({ tt: b.dataset.ycnTt }));
      on(el, 'change', '[name=loai]', s => di({ loai: s.value })); on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => App.lamMoi());
    },
  });
})();
