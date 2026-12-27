'use strict';
/* Tab Mẫu làm theo: mục tiêu, kết quả, việc, việc con, các bước mẫu. Bấm dùng thì mở hộp đã điền sẵn, không tự ghi gì. Dữ liệu: viec_mau.py */
(() => {
  let chonMau = 0;
  const DV = v => MT.so(v[0], v[1]);
  MT.veMau = async el => {
    const { ds, nhip } = await api.get('/tt/api/viec/mau');
    const viec = (v, i, j) => html`<details class="mm-viec"><summary><span class="mm-ten"><b>${v.ten}</b><small>${v.vi_tri}, trong ${v.ngay} ngày${v.uu ? ', ưu tiên của tuần' : ''}</small></span><span class="mm-so">${v.con.length ? `${v.con.length} việc con` : `${v.muc.length} bước`}</span>${icon('xuong')}</summary>
        <div class="mm-trong"><p><b>Xong khi:</b> ${v.xong_khi}</p>${v.mo_ta ? html`<p><b>Cách làm:</b> ${v.mo_ta}</p>` : ''}${v.con.length ? html`<h5>Việc con, mỗi người một phần</h5><ul class="mm-con">${v.con.map(c => html`<li>${icon('viec')}<span>${c.ten}</span><em>${c.vi_tri}</em></li>`)}</ul>` : ''}<h5>Các bước</h5><ol>${v.muc.map(m => html`<li>${m}</li>`)}</ol><button type="button" class="nut chinh" data-dung-viec="${i}-${j}">${icon('them')}${MT.quanLy() ? 'Giao việc theo mẫu này' : 'Thêm vào việc của tôi'}</button></div></details>`;
    const v = () => { const m = ds[chonMau]; ve(el, html`<section class="khoi mm-nhip"><h2>Làm thế nào cho đều</h2><ol>${nhip.map(([t, c]) => html`<li><b>${t}</b><span>${c}</span></li>`)}</ol></section>
      <div class="tab mm-chon" role="group" aria-label="Chọn mục tiêu mẫu">${ds.map((x, i) => html`<button type="button" data-mau="${i}" aria-pressed="${String(i === chonMau)}">${x.ten}</button>`)}</div>
      <section class="khoi mm"><header><i>${icon('dich')}</i><div><small>Mục tiêu của quý</small><h2>${m.ten}</h2><p>${m.vi_sao} Người lo: ${m.ai}.</p></div>${MT.datDuoc() ? html`<button type="button" class="nut chinh" data-dung-mt>Đặt mục tiêu theo mẫu</button>` : ''}</header>
        <ol class="mm-cay">${m.kq.map((k, i) => html`<li><div class="mm-kq"><small>Kết quả ${i + 1}</small><b>${k.ten}</b><span class="so">${DV([k.dau, k.dv])} ${k.dich < k.dau ? 'xuống' : 'lên'} ${DV([k.dich, k.dv])}</span><em>${k.nguon ? 'CRM tự lấy số' : 'Nhập tay mỗi tuần'}</em></div><div class="mm-ds">${k.viec.map((x, j) => viec(x, i, j))}</div></li>`)}</ol>
        <p class="mo nho-chu mt-ghi">Con số trong mẫu là ví dụ. Mẫu chỉ điền sẵn vào hộp, bạn xem lại rồi mới lưu.</p></section>`); };
    v();
    on(el, 'click', '[data-mau]', b => { chonMau = +b.dataset.mau; v(); });
    on(el, 'click', '[data-dung-viec]', b => { const [i, j] = b.dataset.dungViec.split('-'), k = ds[chonMau].kq[i]; MT.giao({ mau: k.viec[j], ai: MT.quanLy() ? 0 : App.me.id }); });
    on(el, 'click', '[data-dung-mt]', b => App.lam(b, async () => { const D = await api.get('/tt/api/muc-tieu'); if (D.ds.length >= 3) throw new Error('Quý này đã đủ 3 mục tiêu. Bỏ bớt một mục tiêu trước'); const m = ds[chonMau], co = new Set(D.nguon.map(n => n.khoa)); MT.dat(D, null, { ten: m.ten, kq: m.kq.map(k => co.has(k.nguon) ? k : { ...k, nguon: '' }) }); }));
  };
})();
