'use strict';
/* Bảng luồng ở dưới cảnh Phòng Claude: tên việc, phiên, thanh 6 chặng, đã chạy bao lâu, ghi chú. Lọc theo phiên và theo bước, số mới về thì chỉ vẽ lại phần bảng */
const pcDai = s => s == null ? '–' : s < 60 ? 'dưới 1 phút' : s < 3600 ? `${Math.floor(s / 60)} phút` : s < 86400 ? `${Math.floor(s / 3600)} giờ${Math.floor(s % 3600 / 60) ? ` ${Math.floor(s % 3600 / 60)} phút` : ''}` : `${Math.floor(s / 86400)} ngày`;
const pcBang = host => {
  let d = null, loc = { phien: '', buoc: '' }, khoa = '', trang = 1;
  ve(host, html`<div class="pc-loc"><h2>Từng luồng</h2><span data-chon-phien></span><span data-chon-buoc></span><button type="button" class="nut be" data-bo-loc hidden>Bỏ lọc</button><small class="mo" data-so-luong></small></div><div class="bang the pc-bang" data-bang></div>`);
  const thanh = (l, chay) => {
    const i = PC_BUOC.findIndex(b => b[0] === l.buoc), xong = PC_XONG(l.buoc), ten = PC_TEN[l.buoc] || l.buoc, muc = { loi: 'xau', cho: 'cho' }[l.buoc] || (xong ? 'xong' : chay ? 'chay' : 'dung');
    return html`<div class="pc-chang ${muc}" role="img" aria-label="${xong || i < 0 ? ten : `${ten}, chặng ${i + 1} trên 6`}"><span>${PC_BUOC.map(([, t], j) => html`<i class="${xong || j < i ? 'qua' : j === i ? 'nay' : ''}" title="${t}"></i>`)}</span><b>${muc === 'dung' ? `Dừng ở ${ten}` : ten}</b></div>`;
  };
  const khop = la => l => (!loc.phien || l.phien === loc.phien) && (!loc.buoc || (loc.buoc === 'chay' ? la(l) : loc.buoc === 'xong' ? PC_XONG(l.buoc) : l.buoc === loc.buoc));
  const veBang = () => {
    const la = pcDangChay(d), ten = Object.fromEntries(d.phien.map(p => [p.ma, p.ten])), BAC = l => l.buoc === 'loi' ? 0 : l.buoc === 'cho' ? 1 : la(l) ? 2 : PC_XONG(l.buoc) ? 4 : 3, ds = d.luong.filter(khop(la)).sort((a, b) => BAC(a) - BAC(b) || (b.luc || '').localeCompare(a.luc || '')), moi = soDong(), tong = Math.max(1, Math.ceil(ds.length / moi));
    trang = Math.min(trang, tong);
    ve($('[data-chon-phien]', host), chon('phien', d.phien.map(p => [p.ma, p.ten]), loc.phien, { rong: 'Mọi phiên', nhan: 'Phiên' }));
    ve($('[data-chon-buoc]', host), chon('buoc', [['chay', 'Đang chạy'], ...PC_BUOC.slice(0, 5), ['xong', 'Đã xong'], ['cho', 'Đang chờ'], ['loi', 'Đang hỏng']], loc.buoc, { rong: 'Mọi bước', nhan: 'Bước' }));
    $('[data-bo-loc]', host).hidden = !loc.phien && !loc.buoc; $('[data-so-luong]', host).textContent = ds.length === d.chang.lam.luong ? `${fmt.so(ds.length)} luồng` : `${fmt.so(ds.length)} trên ${fmt.so(d.chang.lam.luong)} luồng`;
    const lau = l => pcGiay(la(l) || l.buoc === 'loi' || l.buoc === 'cho' ? d.cu ? d.bao_luc : d.luc : l.luc || l.tu, l.tu);
    ve($('[data-bang]', host), ds.length ? html`${ds.length > 10 ? phanTrang({ tong: ds.length, trang, moi }) : ''}<table><thead><tr><th>Tên việc</th><th>Phiên</th><th>Bước</th><th>Đã chạy</th><th>Ghi chú</th></tr></thead><tbody>${ds.slice((trang - 1) * moi, trang * moi).map(l => html`<tr><td class="dau-the"><b>${l.ten}</b></td><td data-nhan="Phiên"><button type="button" class="pc-phien" data-phien="${l.phien}" title="Chỉ xem phiên này">${ten[l.phien] || l.phien}</button></td>
      <td class="ca-dong" data-nhan="Bước">${thanh(l, la(l))}</td><td class="pc-lau" data-nhan="Đã chạy">${pcDai(lau(l))}</td><td class="ca-dong pc-ghi ${l.buoc === 'loi' ? 'xau' : ''} ${l.ghi ? '' : 'bo-dd'}" data-nhan="Ghi chú">${l.ghi}</td></tr>`)}</tbody></table>`
      : d.luong.length ? trong('Không có luồng nào khớp', 'Bấm Bỏ lọc để xem lại tất cả.') : trong('Chưa có luồng nào', pcIm(d) ? 'Danh sách hiện khi Claude báo về.' : 'Claude đang không làm việc nào.'));
  };
  const dat = (them, cuon) => { loc = { ...loc, ...them }; trang = 1; khoa = ''; if (d) veBang(); if (cuon) host.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); };
  on(host, 'change', '[name=phien]', s => dat({ phien: s.value })); on(host, 'change', '[name=buoc]', s => dat({ buoc: s.value })); on(host, 'change', '[name=moi]', () => dat({}));
  on(host, 'click', '[data-bo-loc]', () => dat({ phien: '', buoc: '' })); on(host, 'click', '[data-phien]', b => dat({ phien: b.dataset.phien })); on(host, 'click', '[data-trang]', b => { trang = +b.dataset.trang; veBang(); });
  return {
    loc: them => dat({ phien: '', buoc: '', ...them }, true),
    /* Đang mở ô chọn thì không vẽ lại ngay dưới tay người dùng, lượt sau vẽ */
    dat(moi) { d = moi; const k = JSON.stringify([d.luong, d.chang.lam.luong, d.phien, d.cu, d.luc.slice(0, 16)]); if (k === khoa || host.contains(document.activeElement) && document.activeElement.tagName === 'SELECT' && khoa) return; khoa = k; if (loc.phien && !d.phien.some(p => p.ma === loc.phien)) loc.phien = ''; veBang(); },
  };
};
