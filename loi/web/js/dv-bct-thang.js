'use strict';
/* Phần gửi thư của báo cáo tháng, quý, năm, cả hợp đồng: danh sách nhận, thư soạn sẵn, ghi đã gửi. Dv.bctThu(d, b, chep) → {khoi, gan(el)}; màn báo cáo ở dv-bct.js gọi.
   CRM không tự gửi: nút mở thư chỉ mở ứng dụng thư của người dùng với người nhận, tiêu đề, lời thư điền sẵn. */
Dv.bctThu = (d, b, chep) => {
  const DAI = 1800, dong = ds => ds.map(r => r.ten ? `${r.ten}: ${r.email}` : r.email).join('\n'), ten = r => r.ten ? `${r.ten} (${r.email})` : r.email;
  const dc = ds => ds.map(r => encodeURIComponent(r.email).replace('%40', '@')).join(','), gui = d.da_gui, xong = chep && gui.find(g => g.lan === d.duyet.lan), t = d.thu;
  /* Nhiều ứng dụng thư cắt đường dẫn dài: bản ngắn thì đưa cả vào thư, bản dài thì để dòng nhắc dán */
  const thu = () => {
    const chao = `Kính gửi anh chị,\n\nEm gửi anh chị báo cáo ${d.thang ? `tháng ${+d.thang.slice(5)}/${d.thang.slice(0, 4)}` : d.loai === 'hd' ? 'cả hợp đồng' : d.ten[0].toLowerCase() + d.ten.slice(1)}.\n\n`, cuoi = '\n\nTrân trọng.', ca = encodeURIComponent((chao + chep + cuoi).replace(/\n/g, '\r\n'));
    const than = ca.length <= DAI ? ca : encodeURIComponent((chao + '[Dán nội dung báo cáo vào đây]' + cuoi).replace(/\n/g, '\r\n'));
    return `mailto:${dc(t.to)}?${t.cc.length ? `cc=${dc(t.cc)}&` : ''}subject=${encodeURIComponent(d.tieu_de)}&body=${than}`;
  };
  const daGui = gui.length ? html`<ul class="bct-ls">${gui.map(g => html`<li>Bản duyệt lần ${g.lan}: đã gửi ngày ${fmt.ngay(g.ngay)}${g.boi ? `, ${App.tenNV(g.boi)} ghi` : ''}</li>`)}</ul>` : '';
  if (!t) return { khoi: daGui ? html`<section class="tm-the bct-thu"><h3>${icon('xong')}<span>Đã gửi ${Dv.khach()}</span></h3>${daGui}</section>` : '', gan() {} };
  const khoi = html`<section class="tm-the bct-thu"><h3>${icon('len')}<span>Gửi qua email</span></h3>
    <dl class="dv-tin"><div><dt>Tới</dt><dd>${t.to.length ? t.to.map(ten).join(', ') : 'Chưa có ai'}</dd></div><div><dt>Đồng gửi</dt><dd>${t.cc.length ? t.cc.map(ten).join(', ') : 'Không có'}</dd></div></dl>
    <div class="nhom-nut"><button type="button" class="nut" data-thu="ds">${icon('sua')}Danh sách nhận</button>${chep ? html`<button type="button" class="nut" data-thu="chep">${icon('chep')}Chép nội dung</button>${t.to.length ? html`<a class="nut ${xong ? '' : 'chinh'}" href="${thu()}" data-thu="mo">${icon('chat')}Mở thư soạn sẵn</a>` : ''}${xong ? '' : html`<button type="button" class="nut" data-thu="gui">${icon('xong')}Ghi là đã gửi</button>`}` : ''}</div>
    <p class="mo">${chep ? t.to.length ? 'Bấm Mở thư soạn sẵn thì nội dung báo cáo cũng được chép, dán vào thư nếu thư chưa có. Bạn tự bấm gửi, rồi quay lại ghi là đã gửi.' : 'Nhập danh sách nhận thì mới mở được thư soạn sẵn.' : 'Duyệt xong mới mở được thư soạn sẵn.'}</p>${daGui}</section>`;
  const oThu = (name, nhan, ds, goi) => o(nhan, html`<textarea name="${name}" rows="4" maxlength="6000" spellcheck="false" autocomplete="off" placeholder="Tên: địa chỉ email">${dong(ds)}</textarea>`, { goi });
  const LAM = {
    ds: () => App.modal({ tieuDe: 'Danh sách nhận báo cáo', nut: 'Lưu', than: html`<div class="luoi mot">${oThu('to', 'Tới', t.to, 'Mỗi dòng một người')}${oThu('cc', 'Đồng gửi', t.cc, 'Người nhận bản sao, mỗi dòng một người')}</div>`, luu: async f => { await Dv.khiLech(api.post('/api/dv/bct/thu', { to: f.to, cc: f.cc, dau: d.thu_dau })); App.toast('Đã lưu danh sách nhận'); await App.lamMoi(); } }),
    chep: () => App.chep(chep, 'Đã chép nội dung'),
    mo: () => App.chep(chep, 'Đã chép nội dung. Dán vào thư rồi bấm gửi'),
    gui: () => App.modal({ tieuDe: 'Ghi là đã gửi', rong: 'nho', nut: 'Ghi là đã gửi', than: html`<div class="luoi mot">${o('Ngày gửi', html`<input type="date" name="ngay" value="${d.nay}" max="${d.nay}" min="${d.duyet.luc.slice(0, 10)}" required>`, { bat: true })}<p class="mo">Chỉ ghi lại để cả đội biết, CRM không gửi gì.</p></div>`, luu: async f => { await Dv.khiLech(api.post('/api/dv/bct/da-gui', { id: b.id, lan: d.duyet.lan, ngay: f.ngay })); App.toast('Đã ghi'); await App.lamMoi(); } }),
  };
  return { khoi, gan: el => on(el, 'click', '[data-thu]', n => LAM[n.dataset.thu]()) };
};
