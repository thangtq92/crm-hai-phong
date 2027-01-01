'use strict';
/* Ảnh của Sổ yêu cầu: dải ảnh nhỏ ở từng dòng, xem lớn, thêm, bỏ, tải kèm lệnh. Dùng chung cho thẻ Lịch sử và thẻ Duyệt việc (yc_anh.py) */
const YCA = '/tt/api/so-yeu-cau/anh';
const ycUrl = (ma, nho) => `${YCA}?ma=${ma}${nho ? '&nho=1' : ''}`;
const ycDai = (ds, i) => ds.length ? html`<span class="yc-dai">${ds.slice(0, 4).map((a, k) => html`<button type="button" data-xem="${i}.${k}" aria-label="Xem ảnh ${k + 1} của yêu cầu này"><img src="${ycUrl(a.ma, true)}" alt="" loading="lazy" width="${a.r}" height="${a.c}">${k === 3 && ds.length > 4 ? html`<b>+${ds.length - 4}</b>` : ''}</button>`)}</span>` : '';
const ycXemAnh = async (ds, k) => { await App.viecChung(); App.VC.xemAnh(ds.map(a => a.ma), k, ycUrl); };

/* Ảnh lấy từ tài liệu còn nguyên cỡ: trình duyệt nén một lần rồi gửi lại, lần sau ai mở cũng nhẹ. Lỗi thì thôi, ảnh gốc vẫn xem được */
const ycNen = async (el, ds) => {
  const gui = async (duoi, blob) => { const r = await fetch(YCA + duoi, { method: 'POST', headers: { 'Content-Type': 'application/octet-stream', 'X-CRM': '1' }, body: blob, signal: AbortSignal.timeout(60000) }); if (!r.ok) throw new Error('nen'); return (await r.json()).ma; };
  for (const a of ds.flatMap(r => r.anh).filter(a => a.nang && a.tu === 'doc')) {
    if (!el.isConnected || document.hidden) return;
    try {
      const goc = await (await fetch(ycUrl(a.ma))).blob(), nho = await thuNho(goc, 640), ma = await gui('?thay=' + a.id, await nenAnh(goc)); await gui('?nho=' + ma, nho); a.ma = ma; a.nang = 0;
    } catch { return; }
  }
};

/* Tên tệp ghi sẵn mã việc, đuôi .jpg, để kéo thả vào phiên Claude */
const ycTaiAnh = async ds => {
  for (const r of ds) for (const [k, a] of r.anh.entries()) {
    const t = await fetch(ycUrl(a.ma)); if (!t.ok) throw new Error('Có ảnh chưa tải được, thử lại');
    const b = await createImageBitmap(await t.blob()), c = Object.assign(document.createElement('canvas'), { width: b.width, height: b.height }), v = c.getContext('2d'); v.fillStyle = '#fff'; v.fillRect(0, 0, c.width, c.height); v.drawImage(b, 0, 0); b.close();
    const l = document.createElement('a'); l.href = URL.createObjectURL(await new Promise(ok => c.toBlob(ok, 'image/jpeg', .9))); l.download = `${r.ma}-${k + 1}.jpg`; l.click(); setTimeout(() => URL.revokeObjectURL(l.href), 9000);
    await new Promise(ok => setTimeout(ok, 250)); // trình duyệt bỏ bớt tệp khi tải dồn
  }
};

/* ds: mảng theo số dòng, hoặc {id: mục} khi bảng tự đổi dòng. Bấm dòng thì mở hộp chi tiết, bấm ảnh thì xem lớn. chiTiet(nút) trả { tieuDe, noi: { yc } hoặc { so }, than } */
const ycGanAnh = (el, ds, chiTiet) => {
  on(el, 'click', '[data-xem]', b => { const [i, k] = b.dataset.xem.split('.').map(Number); ycXemAnh(ds[i].anh, k); });
  on(el, 'click', '[data-mo]', b => App.lam(b, async () => {
    await App.viecChung(); const r = ds[+b.dataset.mo], c = chiTiet(b), con = 10 - r.anh.length; let o;
    App.modal({ tieuDe: c.tieuDe, huongDan: 'so-yeu-cau', keo: true, nut: 'Lưu ảnh', huy: 'Đóng', than: html`<div class="yc-ct">${c.than}<section><h3>${icon('anh')}Ảnh ${r.anh.length ? html`<small class="so">${r.anh.length}</small>` : ''}</h3>
      ${r.anh.length ? html`<div class="vc-anh yc-anh">${r.anh.map((a, k) => html`<span><button type="button" data-lon="${k}" aria-label="Xem ảnh ${k + 1}"><img src="${ycUrl(a.ma)}" alt="" loading="lazy"></button><button type="button" class="vc-xoa" data-bo="${a.id}" aria-label="Bỏ ảnh ${k + 1}">${icon('dong')}</button></span>`)}</div>` : ''}<div class="yc-them" data-them></div>${con > 0 ? html`<p class="mo yc-dan">Chọn, kéo thả hoặc dán ảnh vừa chụp.</p>` : ''}</section></div>`,
      mo: h => {
        const nut = $('footer .chinh', h); nut.hidden = true; c.mo?.(h);
        if (con > 0) o = App.VC.oTep($('[data-them]', h), { anh: con, link: 0, duong: YCA, doi: () => { nut.hidden = !o.co(); } });
        on(h, 'click', '[data-lon]', n => ycXemAnh(r.anh, +n.dataset.lon));
        on(h, 'click', '[data-bo]', async n => { if (await App.hoi('Bỏ ảnh này khỏi yêu cầu?', { nut: 'Bỏ ảnh', nguy: true })) App.lam(n, async () => { await api.post(YCA + '/sua', { viec: 'bo', id: +n.dataset.bo }); h.dong(); App.lamMoi(); }, 'Đã bỏ ảnh'); });
      },
      luu: async () => { const t = await o.lay(); if (t.anh.length) { await api.post(YCA + '/sua', { viec: 'them', ...c.noi, anh: t.anh }); App.toast(`Đã thêm ${t.anh.length} ảnh`); App.lamMoi(); } } });
  }));
  setTimeout(() => ycNen(el, Object.values(ds)), 1000); // lúc này khung chưa gắn vào trang, chờ màn hiện xong đã
};
