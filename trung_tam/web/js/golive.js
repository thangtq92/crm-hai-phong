'use strict';
/* Lịch sử Golive: một thẻ của màn Sức khỏe hệ thống (suc-khoe.js gọi). Tổng quan trước, bấm một bản mới ra chi tiết */
const GL_NHOM = [['moi', 'Cập nhật', 'them', 'tot'], ['sua', 'Đã sửa lỗi', 'xong', 'xanh'], ['ton', 'Lỗi chưa sửa', 'canh', 'hong'], ['nguy', 'Cần lưu ý', 'chuong', 'cho']];
const skThe = dang => html`<div class="tab sk-the" role="group" aria-label="Phần xem">${[['', 'Tình trạng'], ['golive', 'Lịch sử Golive'], ...(App.me?.vai === 'chu' ? [['on-dinh', 'Báo cáo ổn định']] : [])].map(([k, t]) => html`<button type="button" data-the-sk="${k}" aria-pressed="${k === dang}">${t}</button>`)}</div>`;
const skDoiThe = el => on(el, 'click', '[data-the-sk]', b => App.diToi('suc-khoe', b.dataset.theSk ? { the: b.dataset.theSk } : {}));
/* Vài hàm dùng chung (moNgay, ctMoTep, ctGiaoXong) nằm ở gói Phòng Công nghệ: chỉ tải khi bấm tới */
const skTaiPhong = async () => { const s = App.pages['cau-truc']?._sau; if (s) await taiJs(s); };
const veGolive = async (el, q) => {
  const { ds } = await api.get('/tt/api/golive'), nay = ds[0];
  const ngay = b => { const m = b.luc.match(/^(\d+)\/(\d+)\/(\d+)/); return m ? `${m[3]}-${m[2]}-${m[1]}` : ''; }, tuan = ds.filter(b => ngay(b) > congNgay(homNay(), -7)), N14 = Array.from({ length: 14 }, (_, i) => congNgay(homNay(), i - 13)).filter(d => ds.length && d >= ngay(ds.at(-1)));
  /* Bản sau chép lại dòng của bản trước. Cập nhật, đã sửa: mỗi dòng tính ở bản đầu tiên có nó. Lỗi chưa sửa, lưu ý: chỉ danh sách của bản đang chạy là còn đúng */
  const CON = ['ton', 'nguy'], rieng = (b, k) => CON.includes(k) ? b === nay ? b[k] : [] : b.dau[k].map(i => b[k][i]);
  const tong = (d, k) => d.reduce((a, b) => a + rieng(b, k).length, 0);
  ve(el, html`<div class="dau"><h1>Sức khỏe hệ thống</h1></div>${skThe('golive')}<div data-len-ban></div>
    ${nay ? html`<div class="gl-tren">${Tam.luoi([Tam.tien({ icon: 'len', ten: 'Đang chạy', so: `Bản ${nay.so}`, phu: `lên lúc ${nay.luc}`, cot: N14.map(d => { const n = ds.filter(b => ngay(b) === d).length; return { nhan: fmt.ngayNgan(d), so: n, chu: `${n} lần lên` }; }), duoi: [[fmt.so(tuan.length), 'lần lên, 7 ngày'], [fmt.so(tong(tuan, 'moi')), 'cập nhật, 7 ngày'], [fmt.so(tong(tuan, 'sua')), 'lỗi đã sửa, 7 ngày']] }),
      Tam.the({ icon: 'them', ten: 'Bản này có gì', nut: html`<button type="button" class="gl-xem" data-mo="0">Xem đủ</button>` }, html`<b>${nay.tom}</b><ul class="gl-co">${GL_NHOM.slice(0, 2).flatMap(([k, , i, m]) => (nay.dau.moi.length + nay.dau.sua.length ? rieng(nay, k) : nay[k]).map(t => html`<li class="${m}">${icon(i)}<span>${t}</span></li>`)).slice(0, 4)}</ul>`)])}</div>
    <div data-o-gl></div><div class="gl-loc"><input type="search" data-tim placeholder="Tìm bản" aria-label="Tìm trong lịch sử Golive" autocomplete="off"></div>
    <div class="bang the gl-bang" data-bang></div>` : trong('Chưa có lịch sử Golive', 'Lịch sử hiện sau lần đưa bản mới lên kế tiếp.')}`);
  skDoiThe(el); veLenBan($('[data-len-ban]', el));
  if (!nay) return;
  let loai = '', tim = '', doi; const boDau = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/gi, 'd').toLowerCase().trim();
  const khop = t => !tim || boDau(t).includes(tim);
  /* Đang lọc theo loại hoặc tìm chữ thì hiện luôn các dòng khớp dưới tên bản, không phải mở từng bản */
  /* Tìm chữ mà không chọn loại thì tìm cả lỗi, lưu ý ghi ở bản cũ */
  const dong = b => loai || tim ? GL_NHOM.filter(([k]) => !loai || k === loai).flatMap(([k, , , m]) => (!loai && CON.includes(k) ? b[k] : rieng(b, k)).filter(t => khop(t) || khop(b.so) || khop(b.tom)).map(t => [t, m])) : [];
  const bang = trang_ => html`<table><thead><tr><th>Phiên bản</th><th>Lên lúc</th><th>Nội dung chính</th><th>Gồm có</th></tr></thead><tbody>${trang_.map(b => html`<tr><td class="dau-the"><button type="button" class="sl-ten" data-mo="${ds.indexOf(b)}"><b>${b.so}</b></button>${b === nay ? html` <span class="tt tot">Đang chạy</span>` : ''}</td>
    <td class="gl-luc" data-nhan="Lên lúc">${b.luc}</td><td class="gl-tom"><button type="button" class="sl-ten" data-mo="${ds.indexOf(b)}">${b.tom || 'Xem chi tiết'}</button>${dong(b).length ? html`<ul>${dong(b).slice(0, 4).map(([t, m]) => html`<li class="${m}">${t}</li>`)}${dong(b).length > 4 ? html`<li class="mo">Còn ${dong(b).length - 4} mục, bấm để xem</li>` : ''}</ul>` : ''}</td>
    <td class="gl-gom" data-nhan="Gồm có">${GL_NHOM.filter(([k]) => CON.includes(k) ? b[k].length : rieng(b, k).length).map(([k, t, i, m]) => html`<span class="gl-nhan ${m}" title="${CON.includes(k) && b !== nay ? `${t} lúc lên bản này` : t}">${icon(i)}${CON.includes(k) ? b[k].length : rieng(b, k).length}</span>`)}</td></tr>`)}</tbody></table>`;
  const veBang = () => { const o = $('[data-bang]', el), r = ds.filter(b => loai || tim ? dong(b).length || !loai && (khop(b.so) || khop(b.tom)) : true); if (!r.length) ve(o, trong('Không có bản nào khớp')); else if (doi) doi(r); else doi = App.chiaTrang(o, r, bang); }; /* gắn chia trang một lần: gắn lại thì nút lật trang ra danh sách cũ */
  /* Số trên ô là số mục, mỗi mục đếm một lần */
  const veO = () => ve($('[data-o-gl]', el), Tam.nhom({ thuoc: 'data-loai', dang: loai, nhan: 'Lọc theo loại', ds: [{ khoa: '', ten: 'Tất cả bản', icon: 'chep', mau: 'xanh', so: ds.length, phu: `từ ${ds.at(-1).luc.split(' ')[0]}` }, ...GL_NHOM.map(([k, ten, i], n) => ({ khoa: k, ten, icon: i, mau: ['la', 'troi', 'do', 'cam'][n], so: tong(ds, k), phu: CON.includes(k) ? `mục ở bản ${nay.so}` : `mục, trong ${fmt.so(ds.filter(b => rieng(b, k).length).length)} bản` }))] }));
  veO(); veBang();
  $('[data-tim]', el).addEventListener('input', tre(e => { tim = boDau(e.target.value.trim()); veBang(); }, 200));
  on(el, 'click', '[data-loai]', b => { loai = b.dataset.loai; veO(); veBang(); });
  const moBan = b => App.modal({ tieuDe: `Bản ${b.so}`, huongDan: 'suc-khoe', keo: true, than: html`<p class="gl-dau"><b>${b.tom}</b><small class="mo">Lên lúc ${b.luc}</small></p>${GL_NHOM.filter(([k]) => b[k].length).map(([k, t, i, m]) => html`<section class="gl-ct ${m}"><h3>${icon(i)}${t}</h3>${CON.includes(k) ? html`<ul>${b[k].map(x => html`<li>${x}</li>`)}</ul>` : html`<ul>${b.dau[k].map(n => html`<li>${b[k][n]}${(b.link?.[k][n] || []).map(l => html` ${lkMan(l)}`)}</li>`)}</ul>${b[k].length > rieng(b, k).length ? html`<details><summary>${b[k].length - rieng(b, k).length} mục đã ghi ở bản trước</summary><ul>${b[k].filter((_, n) => !b.dau[k].includes(n)).map(x => html`<li>${x}</li>`)}</ul></details>` : ''}`}</section>`)}` });
  on(el, 'click', '[data-mo]', n => { moBan(ds[+n.dataset.mo]); });
  const chi = q.ban && ds.find(b => b.so === q.ban); const h = location.hash; if (chi) skTaiPhong().then(() => { if (location.hash === h) moNgay(el, () => moBan(chi)); }).catch(e => App.toast(e.message, 'loi')); else if (q.ban) App.toast(`Không thấy bản ${q.ban}`, 'loi');
};
