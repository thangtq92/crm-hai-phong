'use strict';
/* Tên dễ hiểu cho từng chức năng, theo phần đầu của đường dẫn. Chức năng mới chưa có tên thì hiện đường dẫn */
const SK_TEN = { don: 'Đơn hàng', khach: 'Khách hàng', viec: 'Việc cần làm', dashboard: 'Dashboard', bao_cao: 'Báo cáo', hoi_quy: 'Chăm lại khách hàng', cham_lai: 'Hiệu quả chăm lại', ban_do: 'Bản đồ giao hàng', 'ban-do': 'Bản đồ giao hàng', khai_thac: 'Khai thác khách', ads: 'Quảng cáo', camp: 'Chiến dịch', mkt: 'Marketing', san_pham: 'Sản phẩm', pos: 'POS Cake', hoan: 'Hoàn hàng', su_co: 'Sự cố', uu_dai: 'Ưu đãi', chia_khach: 'Chia khách', nhan_vien: 'Nhân viên', cai_dat: 'Cài đặt', nhat_ky: 'Nhật ký', nhap: 'Nhập dữ liệu', nhap_sheet: 'Nạp Google Sheet', xuat: 'Xuất tệp', anh: 'Ảnh', sao_luu: 'Sao lưu', ns: 'Nhân sự', 'nhan-su': 'Tài khoản', 'du-an': 'Dự án', 'tong-quan': 'Tổng quan', 'nhat-ky': 'Nhật ký', 'so-loi': 'Sổ lỗi', 'suc-khoe': 'Sức khỏe hệ thống', vao: 'Đăng nhập', me: 'Mở dự án', toi: 'Mở trang chính', 'cua-toi': 'Danh sách dự án của tôi' };
const skTen = d => { const [m, p] = d.split(/ (.*)/), t = SK_TEN[(p.match(/^\/api\/([^/]+)/) || [])[1]]; return (t || (p === '/' ? 'Trang khung' : p)) + (m === 'POST' ? ', lưu' : ''); };
/* Sức khỏe hệ thống: năm nhóm có đèn báo, việc nên làm xếp theo mức nguy, rồi mới tới hình và bảng để soi */
App.page('suc-khoe', {
  ten: 'Sức khỏe hệ thống', icon: 'lap',
  async render(el, q) {
    if (q.the === 'golive') return veGolive(el, q);
    const ky_ = ['7', '30'].includes(q.ky) ? q.ky : '1', d = await api.get('/tt/api/suc-khoe', { ky: ky_ });
    const di = them => App.diToi('suc-khoe', Object.fromEntries(Object.entries({ ...q, trang: '', ...them }).filter(([, v]) => v)));
    const NHOM = [['toc_do', 'Tốc độ', 'dong_ho'], ['bao_mat', 'Bảo mật', 'khoa'], ['du_lieu', 'Dữ liệu', 'kho'], ['may_chu', 'Máy chủ', 'hop'], ['van_hanh', 'Vận hành', 'caidat']];
    const MUC = { nguy: ['Cần xử lý ngay', 'canh'], canh: ['Nên xem', 'canh'], tot: ['Tốt', 'xong'] }, bac = { nguy: 0, canh: 1, tot: 2 };
    const ms = n => n == null ? '–' : `${(n / 1000).toFixed(n >= 1000 ? 1 : 2).replace('.', ',')} giây`;
    const cua = k => d.kiem.filter(x => x.nhom === k), nang = ds => ds.reduce((a, x) => bac[x.muc] < bac[a] ? x.muc : a, 'tot');
    const viec = d.kiem.filter(x => x.muc !== 'tot').sort((a, b) => bac[a.muc] - bac[b.muc]), nguy = viec.filter(x => x.muc === 'nguy').length, chung = nang(d.kiem);
    const nhan = d.moc.map(m => d.gio ? m.slice(11, 13) + 'h' : m.slice(8, 10) + '/' + m.slice(5, 7)), xem = q.xem === 'la' ? 'la' : 'cham';
    const TIEU = { nguy: `${nguy} việc cần xử lý ngay`, canh: `${viec.length} việc nên xem`, tot: 'Hệ thống khỏe' };
    const oNhom = ([k, ten, ic]) => {
      const ds = cua(k), m = nang(ds), xau = ds.filter(x => x.muc !== 'tot');
      return html`<button type="button" class="sk-nhom ${m}" data-nhom="${k}"><i>${icon(ic)}</i><span><b>${ten}</b><small>${xau.length ? `${xau.length} trong ${ds.length} mục cần xem` : ds.length ? `${ds.length} mục đều tốt` : 'Chưa đủ số để xét'}</small></span><em>${MUC[ds.length ? m : 'canh'][0]}</em></button>`;
    };
    const bangCham = ds => html`<table><thead><tr><th>Chỗ mở</th><th>Dự án</th><th class="so">Số lượt</th><th class="so">Thường mất</th><th class="so">Lúc chậm</th><th class="so">Lâu nhất</th></tr></thead><tbody>${ds.map(r => html`<tr><td class="dau-the sk-duong">${skTen(r.duong)}${skTen(r.duong) === r.duong ? '' : html`<small class="mo sl-nho">${r.duong}</small>`}${r.hong ? html`<small class="qua-han">${fmt.so(r.hong)} lượt hỏng</small>` : ''}</td><td data-nhan="Dự án">${r.ten}</td>
      <td class="so" data-nhan="Số lượt">${fmt.so(r.lan)}</td><td class="so" data-nhan="Thường mất">${ms(r.p50)}</td><td class="so ${r.p95 > d.cham ? 'sk-cham' : ''}" data-nhan="Lúc chậm">${ms(r.p95)}</td><td class="so" data-nhan="Lâu nhất">${ms(r.lau)}</td></tr>`)}</tbody></table>`;
    const bangLa = ds => html`<table><thead><tr><th>Địa chỉ</th><th>Dấu hiệu</th><th class="so">Số lượt</th><th>Gần nhất</th></tr></thead><tbody>${ds.map(r => html`<tr><td class="dau-the">${r.ip}${r.quen ? html`<small class="mo sl-nho">Từng có người của mình đăng nhập</small>` : ''}</td><td data-nhan="Dấu hiệu">${r.ten}</td><td class="so" data-nhan="Số lượt">${fmt.so(r.lan)}</td><td data-nhan="Gần nhất">${r.cuoi.slice(11, 13)}h ${fmt.ngayNgan(r.cuoi.slice(0, 10))}</td></tr>`)}</tbody></table>`;
    const may = d.may, thanh = (ten, n, phu) => n == null ? '' : html`<div class="sk-may ${n > 90 ? 'nguy' : n > 75 ? 'canh' : 'tot'}"><p><b>${ten}</b><span class="so">${fmt.so(Math.round(n))}%</span></p><i><u style="width:${Math.min(100, n)}%"></u></i><small>${phu}</small></div>`;
    const gb = n => fmt.so(Math.round(n / 102.4) / 10) + ' GB', rieng = may ? Object.entries(may.them.rieng).filter(([, v]) => v) : [];
    const tenMa = Object.fromEntries([...d.duong.map(r => [r.ma, r.ten]), ['trung-tam', 'Trung tâm']]);
    /* Bộ nhớ đệm: ba số chính rồi bảng từng nơi */
    const veCache = ds => {
      const t = ds.reduce((o, r) => { for (const k of Object.keys(o)) o[k] += r[k] || 0; return o; }, { trung: 0, tinh: 0, muc: 0, ham_trung: 0, ham_tinh: 0, ham_muc: 0, tep_dau: 0, tep_sau: 0, tep_goc: 0 });
      const tl = r => { const a = r.trung + r.ham_trung, b = a + r.tinh + r.ham_tinh; return b ? Math.floor(a / b * 100) + '%' : '–'; }, kb = n => fmt.so(Math.round(n / 1024)) + ' KB', giam = r => r.tep_goc ? Math.round(100 - (r.tep_dau + r.tep_sau) / r.tep_goc * 100) + '%' : '–', nang_ = Math.max(...ds.map(r => r.tep_dau));
      return html`<section class="khoi sk-cache"><div class="khoi-dau"><div><h2>Bộ nhớ đệm (cache)</h2><small class="mo">Tính từ lần khởi động gần nhất</small></div><button type="button" class="nut" data-cache>${icon('lap')}Làm mới cache</button></div>
        <div class="sk-ba"><div><b class="so">${tl(t)}</b><span>Lấy ngay từ cache</span><small>${fmt.so(t.trung + t.ham_trung)} lượt khỏi tính lại</small></div><div><b class="so">${fmt.so(t.muc + t.ham_muc)}</b><span>Kết quả đang nhớ</span><small>Tự bỏ khi dữ liệu đổi</small></div><div><b class="so">${kb(nang_)}</b><span>Nặng nhất khi mở lần đầu</span><small>Lần sau dùng bản đã lưu trên máy</small></div><div><b class="so">${giam(t)}</b><span>Tệp nhẹ đi nhờ nén</span><small>${kb(t.tep_goc)} còn ${kb(t.tep_dau + t.tep_sau)}</small></div></div>
        <div class="bang the"><table><thead><tr><th>Nơi</th><th class="so">Lấy từ cache</th><th class="so">Đang nhớ</th><th class="so">Tải lần đầu</th><th class="so">Tải khi mở màn</th><th class="so">Giảm nhờ nén</th></tr></thead><tbody>${ds.map(r => html`<tr><td class="dau-the">${r.ten}</td><td class="so" data-nhan="Lấy từ cache">${tl(r)}</td><td class="so" data-nhan="Đang nhớ">${fmt.so(r.muc + r.ham_muc)}</td><td class="so" data-nhan="Tải lần đầu">${kb(r.tep_dau)}</td><td class="so" data-nhan="Tải khi mở màn">${r.tep_sau ? kb(r.tep_sau) : '–'}</td><td class="so" data-nhan="Giảm nhờ nén">${giam(r)}</td></tr>`)}</tbody></table></div></section>`;
    };
    /* Chất lượng mã: mỗi phép một dòng, bấm mở mới thấy các chỗ */
    const veMa = m => html`<section class="khoi sk-ma"><div class="khoi-dau"><h2>Chất lượng mã</h2><small class="mo">${m.ds.length ? `Đọc ${fmt.so(m.tep)} tệp, ${fmt.so(m.dong)} dòng` : ''}</small></div>${m.ds.length ? m.ds.map(p => html`<details><summary><span class="nhan ${p.muc}">${MUC[p.muc][0]}</span><b>${p.ten}</b><span class="so">${p.so ? fmt.so(p.so) + ' chỗ' : ''}</span></summary>
        <p>${p.ct}.${p.lam ? ' ' + p.lam : ''}</p>${p.cho.length ? html`<ul>${p.cho.map(c => html`<li>${c}</li>`)}</ul>` : ''}${p.so > p.cho.length ? html`<small class="mo">Còn ${fmt.so(p.so - p.cho.length)} chỗ nữa</small>` : ''}</details>`) : trong('Chưa đọc mã lần nào', 'Tự đọc sau khi mở máy vài phút. Bấm Kiểm lại ngay để đọc sớm hơn.')}</section>`;
    ve(el, html`<div class="dau"><div><h1>Sức khỏe hệ thống</h1><p class="mo">Lúc ${d.luc.slice(11, 16)}, bản ${d.ban || 'trên máy'}</p></div>
        <div class="sk-nut">${skThe('')}<div class="tab" role="group" aria-label="Khoảng thời gian">${[['1', '24 giờ'], ['7', '7 ngày'], ['30', '30 ngày']].map(([k, t]) => html`<button type="button" data-ky="${k}" aria-pressed="${k === ky_}">${t}</button>`)}</div><button type="button" class="nut" data-kiem>Kiểm lại ngay</button></div></div>
      <div class="sk-tren"><section class="sk-chung ${chung}"><i>${icon(MUC[chung][1])}</i><div><h2>${TIEU[chung]}</h2><p>${d.kiem.length - viec.length} trong ${d.kiem.length} mục kiểm đang tốt</p></div></section><div class="sk-ds-nhom">${NHOM.map(oNhom)}</div></div>
      ${viec.length ? html`<section class="khoi sk-viec"><h2>Việc nên làm</h2><ol>${viec.map(x => html`<li class="${x.muc}"><i>${icon(NHOM.find(n => n[0] === x.nhom)[2])}</i><div><b>${x.ten}</b><p>${x.ct}</p></div><p class="sk-lam">${x.lam}</p>${x.man ? html`<a class="nut be" href="#${x.man}">Mở</a>` : ''}</li>`)}</ol></section>` : ''}
      <div class="sk-hai"><section class="khoi"><div class="khoi-dau"><h2>Thời gian chờ mở màn</h2><small class="mo">${fmt.so(d.tong.lan)} lượt, ${d.tong.hong ? fmt.so(d.tong.hong) + ' lượt hỏng' : 'không lượt nào hỏng'}</small></div>${d.tong.lan ? html`<div data-cg></div><div data-toc></div>` : trong('Chưa có số đo', 'CRM bắt đầu đo từ khi có bản này.')}</section>
        <section class="khoi"><h2>Máy chủ đang dùng</h2>${may ? html`<div class="sk-ds-may">${thanh('CPU', may.cpu, `${may.them.nhan} nhân`)}${thanh('RAM', may.ram, `Tổng ${gb(may.them.ram_tong)}`)}${thanh('Ổ đĩa', may.dia, `Còn ${fmt.so(may.them.dia_con)} GB`)}</div>
          ${rieng.length ? html`<p class="sk-rieng">${rieng.map(([k, v]) => html`<span>${tenMa[k] || k} <b class="so">${fmt.so(v)} MB</b></span>`)}</p>` : ''}<div data-cgm></div><div data-may></div>` : trong('Chưa có số đo', 'Chờ khoảng 5 phút.')}</section></div>
      ${veCache(d.cache)}
      ${veMa(d.ma)}
      <section class="khoi"><div class="khoi-dau"><div class="tab" role="group" aria-label="Bảng">${[['cham', 'Chỗ chậm nhất'], ['la', `Dấu hiệu lạ (${d.la.length})`]].map(([k, t]) => html`<button type="button" data-xem="${k}" aria-pressed="${k === xem}">${t}</button>`)}</div></div>
        <div class="bang the" data-bang></div></section>
      <details class="khoi sk-du"><summary>Tất cả ${d.kiem.length} mục đã kiểm</summary>${NHOM.map(([k, ten]) => cua(k).length ? html`<div id="sk-${k}"><h3>${ten}</h3><ul>${cua(k).map(x => html`<li><span class="nhan ${{ nguy: 'hong', canh: 'cho', tot: 'tot' }[x.muc]}">${MUC[x.muc][0]}</span><b>${x.ten}</b><span class="mo">${x.ct}</span></li>`)}</ul></div>` : '')}
        ${d.thu ? html`<div><h3>Các cách tấn công đã thử, ${fmt.ngay(d.thu.ngay)}</h3><ul>${d.thu.ds.map(x => html`<li><span class="nhan ${x.ok ? 'tot' : 'hong'}">${x.ok ? 'Chặn được' : 'Lọt'}</span><span>${x.ten}</span></li>`)}</ul></div>` : ''}</details>`);
    if (d.tong.lan) {
      const loat = [{ ten: 'Thường mất', so: d.p50, mau: BD.MAU[0] }, { ten: 'Lúc chậm (95 trong 100 lượt nhanh hơn mức này)', so: d.p95, mau: BD.MAU[4] }];
      ve($('[data-cg]', el), BD.chuGiai(loat)); BD.duong($('[data-toc]', el), { nhan, loat, dang: ms, cao: 220, moTa: 'Thời gian chờ mở màn' });
    }
    if (may && d.ram.filter(v => v != null).length > 1) {
      const loat = [{ ten: 'CPU', so: d.cpu, mau: BD.MAU[0] }, { ten: 'RAM', so: d.ram, mau: BD.MAU[2] }];
      ve($('[data-cgm]', el), BD.chuGiai(loat)); BD.duong($('[data-may]', el), { nhan, loat, dang: 'pt', cao: 130, moTa: 'CPU, RAM' });
    }
    const bang = $('[data-bang]', el), ds = xem === 'la' ? d.la : d.duong;
    ds.length ? App.chiaTrang(bang, ds, xem === 'la' ? bangLa : bangCham) : ve(bang, trong(xem === 'la' ? 'Không có dấu hiệu lạ' : 'Chưa có số đo'));
    skDoiThe(el);
    on(el, 'click', '[data-ky]', b => di({ ky: b.dataset.ky === '1' ? '' : b.dataset.ky }));
    on(el, 'click', '[data-xem]', b => di({ xem: b.dataset.xem === 'la' ? 'la' : '' }));
    on(el, 'click', '[data-nhom]', b => { $('.sk-du', el).open = true; $('#sk-' + b.dataset.nhom, el)?.scrollIntoView({ behavior: 'smooth', block: 'center' }); });
    on(el, 'click', '[data-cache]', async b => {
      let r; if (!await App.lam(b, async () => { r = await api.post('/tt/api/suc-khoe/cache', {}); })) return;
      App.toast(r.hong.length ? `Đã làm mới ${r.xong} nơi. ${r.hong.join('. ')}` : `Đã làm mới cache ở ${r.xong} nơi`, r.hong.length ? 'loi' : 'ok'); App.lamMoi();
    });
    on(el, 'click', '[data-kiem]', async b => { if (await App.lam(b, () => api.post('/tt/api/suc-khoe/kiem', {}), 'Đã kiểm lại')) App.lamMoi(); });
  },
});
