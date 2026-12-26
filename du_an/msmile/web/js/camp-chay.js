'use strict';
/* Camp đang chạy: mỗi camp nên làm gì hôm nay; Nhật ký: camp đã lên chạy ra sao */
(() => {
  const HD = { tang: ['Tăng', 'tot'], giu: ['Giữ', 'dang'], giam: ['Giảm', 'chu-y'], tat: ['Tắt', 'xau'], thu: ['Thử thêm', 'moi'] };
  const KIEU = { nb: 'Nhân bản', moi: 'Làm mới' };
  const LOC = [['tk', 'Mọi tài khoản', 'Tài khoản'], ['ma', 'Mọi mã', 'Mã'], ['page', 'Mọi Page', 'Page']];
  const thapPhan = n => n == null ? '–' : Number(n).toLocaleString('vi-VN', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const gon = n => n == null ? '–' : App.bieuDo.tienGon(n, Math.abs(n));
  const mauHoan = pt => pt == null ? '' : pt >= 15 ? 'cc-hoan-do' : pt >= 10 ? 'cc-hoan-cam' : pt >= 5 ? 'cc-hoan-vang' : '';
  const roasMau = (r, hv) => r != null && hv && r < hv ? 'cc-lo' : '';
  const viecChu = r => (HD[r.hanh_dong]?.[0] || r.hanh_dong) + (r.pt && ['tang', 'giam'].includes(r.hanh_dong) ? ` ${Math.abs(r.pt)}%` : '');
  /* Giữ hoặc chạy thử thêm thì để nguyên, không có gì phải làm trên Facebook */
  const phaiLam = r => ['tang', 'giam', 'tat'].includes(r.hanh_dong);

  let loc = { hd: '', tk: '', ma: '', page: '', an: false, trang: 1 }, khoa = null;

  const dong = (r, i) => html`<tr class="${r.da_lam ? 'cc-xong' : ''}">
    <td class="cc-dinh dau-the"><span class="cc-ten" title="${r.camp}">${r.camp}</span><small class="cc-ten">${[r.tk, r.page].filter(Boolean).join(' · ')}</small></td>
    <td data-nhan="Mã">${r.ma ? html`<a href="#ma-win?chieu=ma&ma=${encodeURIComponent(r.ma)}">${MS.oMa(r.ma, html`${r.ma}<small>${r.loai || ''}</small>`)}</a>` : html`–<small>${r.loai || ''}</small>`}</td>
    <td class="goc-the"><span class="tt ${HD[r.hanh_dong]?.[1] || ''}">${viecChu(r)}</span>${r.nhan_ban ? html`<small class="cc-nhan-ban">Nên nhân bản</small>` : ''}</td>
    <td class="cc-ly-do ca-dong">${r.ly_do || '–'}</td>
    <td data-nhan="Trên Facebook">${phaiLam(r) || r.da_lam ? html`<label class="cc-lam"><input type="checkbox" data-lam="${i}" ${r.da_lam ? 'checked' : ''} aria-label="Đã làm: ${viecChu(r)} ${r.camp}">Đã làm</label>${r.da_lam && r.da_lam_lenh && r.da_lam_lenh !== r.hanh_dong ? html`<small>Lúc đó là ${HD[r.da_lam_lenh]?.[0]}</small>` : ''}` : html`<span class="mo">Không cần</span>`}</td>
    <td class="phai-chu so" data-nhan="ROAS 3 ngày"><b class="${roasMau(r.roas3, r.hoa_von)}">${thapPhan(r.roas3)}</b><small>Hòa vốn ${thapPhan(r.hoa_von)}</small></td>
    <td class="phai-chu so" data-nhan="Chi 3 ngày">${gon(r.chi3)}<small>${fmt.so(r.don3)} đơn</small></td>
    <td class="phai-chu so" data-nhan="Hôm nay">${gon(r.chi_homnay)}<small>${fmt.so(r.don_homnay)} đơn</small></td>
    <td class="phai-chu so" data-nhan="Chi mỗi ngày">${gon(r.ngan_sach_tb)}</td>
    <td class="phai-chu so" data-nhan="Hoàn"><span class="${mauHoan(r.hoan)}">${r.hoan == null ? '–' : thapPhan(r.hoan) + '%'}</span>${r.mau_nho ? html`<small>Mẫu nhỏ</small>` : r.hoan_theo_ma ? html`<small>Theo mã</small>` : ''}</td>
    <td class="phai-chu so" data-nhan="Đã chạy">${r.tuoi == null ? '–' : r.tuoi + ' ngày'}</td>
    <td data-nhan="Hạng">${r.hang || '–'}</td></tr>`;

  /* Cột xếp và lọc được; null là cột chỉ để đọc hoặc để đánh dấu */
  const COT = [{ k: 'camp', ten: 'Camp', loai: 'chu', v: r => [r.camp, r.tk, r.page].filter(Boolean).join(' ') }, { k: 'ma', ten: 'Mã', loai: 'chu', v: r => [r.ma, r.loai].filter(Boolean).join(' ') }, { k: 'lam', ten: 'Nên làm', loai: 'chon', v: r => viecChu(r) }, null, null,
    { k: 'roas3', ten: 'ROAS 3 ngày', v: r => r.roas3 }, { k: 'chi3', ten: 'Chi 3 ngày', vd: '150k', v: r => r.chi3 }, { k: 'chi0', ten: 'Hôm nay', vd: '150k', v: r => r.chi_homnay }, { k: 'tb', ten: 'Chi mỗi ngày', vd: '150k', v: r => r.ngan_sach_tb }, { k: 'hoan', ten: 'Hoàn', vd: '%', v: r => r.hoan }, { k: 'tuoi', ten: 'Đã chạy', vd: 'ngày', v: r => r.tuoi }, { k: 'hang', ten: 'Hạng', loai: 'chon', v: r => r.hang }], COT1 = COT.filter(Boolean);
  let stCot = App.cot.moi();

  async function dangChay(el) {
    const d = await api.get('/api/camp/dang_chay'), ds = d.ds || [];
    if (!ds.length) return ve(el, d.ngay_du ? trong('Không có camp nào đang chạy', `Số liệu đủ đến ngày ${fmt.ngay(d.ngay_du)}.`, html`<a class="nut" href="#len-camp">Xem kế hoạch lên camp</a>`)
      : trong('Chưa có số quảng cáo', 'Nạp số liệu để biết camp nào nên tăng, giảm hay tắt.', MS.nutNap()));
    const cac = k => [...new Set([...ds.map(r => r[k]), loc[k]].filter(Boolean))].sort((a, b) => a.localeCompare(b, 'vi'));
    const t = d.tong || {};
    ve(el, html`${MS.moc(d.ngay_du)}<p class="nhac cc-nhac">${icon('nhip')}<span>CRM chỉ đề xuất. Bạn tự tăng, giảm, tắt camp trên Facebook, xong đánh dấu "Đã làm".</span></p>${d.cu ? html`<p class="nhac vang cc-nhac">${icon('canh')}<span>Số liệu mới đủ đến ${fmt.ngay(d.ngay_du)}, đã cũ. ${MS.nutNap("Nạp số mới", "")} rồi hãy làm theo.</span></p>` : ''}
      <p class="cc-tong">${fmt.so(t.camp)} camp đang chạy. 3 ngày: chi <b>${gon(t.chi3)}</b>, ${fmt.so(t.don3)} đơn, ROAS <b>${thapPhan(t.roas3)}</b>. Mai dự kiến chi <b>${gon(t.du_kien_mai)}</b> nếu làm đúng.</p>
      <div class="loc">${LOC.map(([k, rong, nhan]) => chon(k, cac(k), loc[k], { rong, nhan }))}
        <label class="kiem"><input type="checkbox" name="an" ${loc.an ? 'checked' : ''}>Ẩn việc đã làm</label><button type="button" class="nut phu" data-bo-loc>Bỏ lọc</button></div>
      <div class="cc-kq"></div>`);
    const dangXem = nen => nen.filter(r => (!loc.hd || r.hanh_dong === loc.hd) && !(loc.an && r.da_lam));
    const veKq = () => {
      const nen = ds.filter(r => LOC.every(([k]) => !loc[k] || r[k] === loc[k])), can = nen.filter(phaiLam);
      const hien = App.cot.loc(dangXem(nen), COT1, stCot);
      const moi = soDong(); loc.trang = Math.max(1, Math.min(loc.trang, Math.ceil(hien.length / moi)));
      $('[data-bo-loc]', el).hidden = !(loc.hd || loc.tk || loc.ma || loc.page || loc.an || Object.keys(stCot.loc).length);
      ve($('.cc-kq', el), html`<div class="cc-tren"><div class="tab" role="group" aria-label="Việc nên làm">${[['', 'Tất cả'], ...Object.entries(HD).map(([k, v]) => [k, v[0]])].map(([k, t]) => html`<button type="button" data-hd="${k}" aria-pressed="${String(loc.hd === k)}">${t} ${dem(k ? nen.filter(r => r.hanh_dong === k).length : nen.length)}</button>`)}</div>
          <p><span class="mo">Đã làm</span> <b class="so">${can.filter(r => r.da_lam).length}/${can.length}</b> <span class="mo">việc</span></p></div>
        ${App.cot.the(COT1, stCot)}<div class="bang the cc-bang">${hien.length ? html`${phanTrang({ tong: hien.length, trang: loc.trang, moi })}<table><thead><tr>${COT.map((c, i) => c ? App.cot.th(c, stCot) : html`<th>${i === 3 ? 'Vì sao' : 'Trên Facebook'}</th>`)}</tr></thead><tbody>${hien.slice((loc.trang - 1) * moi, loc.trang * moi).map(r => dong(r, ds.indexOf(r)))}</tbody></table>`
        : trong('Không có camp nào khớp', loc.an ? 'Việc ở đây có thể đã làm xong hết.' : 'Thử bỏ bớt điều kiện lọc.')}</div>`);
    };
    veKq(); App.cot.gan(el, () => ({ cot: COT1, ds: dangXem(ds), st: stCot }), () => { loc.trang = 1; veKq(); });
    on(el, 'change', '.loc select', i => { loc[i.name] = i.value; loc.trang = 1; veKq(); });
    on(el, 'change', '[name=an]', i => { loc.an = i.checked; loc.trang = 1; veKq(); });
    on(el, 'click', '[data-hd]', b => { loc.hd = b.dataset.hd; loc.trang = 1; veKq(); $(`[data-hd="${loc.hd}"]`, el).focus(); });
    on(el, 'click', '[data-bo-loc]', () => { stCot = App.cot.moi(); loc = { hd: '', tk: '', ma: '', page: '', an: false, trang: 1 }; $$('.loc select', el).forEach(i => { i.value = ''; }); $('[name=an]', el).checked = false; veKq(); });
    on(el, 'click', '.phan-trang [data-trang]', b => { loc.trang = +b.dataset.trang; veKq(); });
    on(el, 'change', '.phan-trang [name=moi]', () => { loc.trang = 1; veKq(); });
    on(el, 'change', '[data-lam]', async i => {
      const r = ds[+i.dataset.lam], da = i.checked;
      if (await App.lam(i, () => api.post('/api/camp/da_lam', { camp: r.camp, tk: r.tk, hanh_dong: r.hanh_dong, da_lam: da }), da ? 'Đã đánh dấu đã làm' : 'Đã bỏ đánh dấu')) { r.da_lam = da; r.da_lam_lenh = da ? r.hanh_dong : ''; veKq(); $(`[data-lam="${i.dataset.lam}"]`, el)?.focus(); }
      else i.checked = !da;
    });
  }

  /* Kết quả sau n ngày. Chưa đủ ngày thì máy chủ trả null */
  const oSau = (r, n) => { const x = r.kq?.[n]; return html`<td class="phai-chu so">${x ? html`<b>${thapPhan(x.roas)}</b><small>${gon(x.chi)}, ${fmt.so(x.don)} đơn</small>` : html`<span class="mo">${r.co_so ? 'Chưa đủ ngày' : 'Chưa thấy số'}</span>`}</td>`; };

  async function nhatKy(el) {
    const d = await api.get('/api/camp/nhat_ky'), ds = d.ds || [], lenh = d.lenh || [], ss = d.so_sanh || {};
    const oSs = k => { const x = ss[k] || {}; return html`<tr><th scope="row">${KIEU[k]}</th><td class="phai-chu so">${fmt.so(x.so)}</td><td class="phai-chu so">${fmt.so(x.ra_don)}<small>${fmt.pt(x.ra_don, x.so)}</small></td><td class="phai-chu so"><b>${x.so ? thapPhan(x.roas) : '–'}</b></td></tr>`; };
    const lac = ds.filter(r => !r.co_so).length;
    ve(el, html`<section class="cc-phan"><h2>Nhân bản so với làm mới</h2>
        <div class="bang cc-ss"><table><thead><tr><th>Cách lên</th><th class="phai-chu">Số camp</th><th class="phai-chu">Có ra đơn</th><th class="phai-chu">ROAS</th></tr></thead><tbody>${oSs('nb')}${oSs('moi')}</tbody></table></div>
        ${ss.du_mau ? '' : html`<p class="mo cc-chu">Chưa đủ camp để kết luận${ss.can ? `, mỗi cách cần từ ${ss.can} camp` : ''}.</p>`}</section>
      <section class="cc-phan"><h2>Camp đã lên ${dem(ds.length)}</h2>${lac ? html`<p class="mo cc-chu cc-duoi">${lac} camp chưa thấy số quảng cáo. Nếu trên Facebook đặt tên khác, sửa Tên camp ở <a href="#len-camp">bảng lên camp</a> đúng ngày đó cho khớp.</p>` : ''}<div class="bang cc-bang" data-da-len>${ds.length ? '' : trong('Chưa có camp nào đánh dấu đã lên', 'Bấm "Đã lên" ở bảng Lên camp ngày mai để CRM theo dõi kết quả.', html`<a class="nut" href="#len-camp">Mở bảng lên camp</a>`)}</div></section>
      <section class="cc-phan"><h2>Đề xuất trước đây có đúng không ${dem(lenh.length)}</h2><div class="bang cc-bang" data-lenh>${lenh.length ? '' : trong('Chưa có đề xuất cũ để đối chiếu')}</div></section>`);
    if (ds.length) App.chiaTrang($('[data-da-len]', el), ds, ds => html`<table><thead><tr><th>Camp</th><th>Ngày lên</th><th>Mã</th><th>Cách lên</th><th class="phai-chu">Ngân sách/ngày</th><th class="phai-chu">ROAS sau 1 ngày</th><th class="phai-chu">Sau 3 ngày</th><th class="phai-chu">Sau 7 ngày</th></tr></thead><tbody>${ds.map(r => html`<tr>
          <td class="cc-dinh"><span class="cc-ten" title="${r.ten_camp}">${r.ten_camp || '–'}</span><small class="cc-ten">${[r.tk, r.page].filter(Boolean).join(' · ')}</small></td><td class="so">${fmt.ngay(r.ngay)}</td><td>${MS.oMa(r.ma)}</td>
          <td>${KIEU[r.kieu] || r.kieu}<small>${r.loai}</small></td><td class="phai-chu so">${fmt.tien(r.ngan_sach)}</td>${[1, 3, 7].map(n => oSau(r, n))}</tr>`)}</tbody></table>`);
    if (lenh.length) App.chiaTrang($('[data-lenh]', el), lenh, ds => html`<table><thead><tr><th>Camp</th><th>Ngày</th><th>Đề xuất</th><th>Đã làm</th><th class="phai-chu">ROAS 3 ngày trước</th><th class="phai-chu">ROAS 3 ngày sau</th></tr></thead><tbody>${ds.map(r => html`<tr>
          <td class="cc-dinh"><span class="cc-ten" title="${r.camp}">${r.camp}</span><small class="cc-ten">${r.tk}</small></td><td class="so">${fmt.ngay(r.ngay)}</td><td><span class="tt ${HD[r.hanh_dong]?.[1] || ''}">${viecChu(r)}</span>${r.ly_do ? html`<small class="cc-ly-do">${r.ly_do}</small>` : ''}</td>
          <td>${r.da_lam ? MS.oNguoi(r.user_id ? ddNV(r.user_id) : '', html`Đã làm<small>${r.ten_nv}</small>`) : html`<span class="mo">Chưa làm</span>`}</td><td class="phai-chu so">${thapPhan(r.truoc?.roas ?? r.roas)}</td><td class="phai-chu so">${r.sau ? html`<b>${thapPhan(r.sau.roas)}</b><small>${gon(r.sau.chi)}</small>` : html`<span class="mo">Chưa đủ ngày</span>`}</td></tr>`)}</tbody></table>`);
  }

  App.page('camp-chay', {
    ten: 'Camp đang chạy', icon: 'nhip', nhom: 'Quảng cáo', quyen: ['ms_camp'],
    async render(el, q) {
      const nk = q.the === 'nhat-ky', k = JSON.stringify(q);
      if (App.hien !== 'camp-chay' || khoa !== k) {
        if (!nk && (App.hien !== 'camp-chay' || q.hd || q.tk || q.ma || q.page)) loc = { hd: HD[q.hd] ? q.hd : '', tk: q.tk || '', ma: q.ma || '', page: q.page || '', an: false, trang: 1 };
        khoa = k;
      }
      ve(el, html`<div class="dau"><h1>Camp đang chạy</h1><div class="tab" role="group" aria-label="Phần xem"><button type="button" data-the="" aria-pressed="${String(!nk)}">Việc nên làm</button><button type="button" data-the="nhat-ky" aria-pressed="${String(nk)}">Nhật ký</button></div></div><div class="cc-than"></div>`);
      on(el, 'click', '[data-the]', b => App.diToi('camp-chay', b.dataset.the ? { the: b.dataset.the } : {}));
      await (nk ? nhatKy : dangChay)($('.cc-than', el));
    },
  });
})();
