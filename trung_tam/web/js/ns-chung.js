'use strict';
/* Phần Nhân sự: thứ dùng chung cho mọi màn ns-*. Hợp đồng: NHAN-SU.md */
const NS = {
  LOAI: { thu_viec: 'Thử việc', chinh_thuc: 'Chính thức', ban_tg: 'Bán thời gian', ctv: 'Cộng tác viên', thuc_tap: 'Thực tập' },
  DON: { phep: 'Nghỉ phép năm', che_do: 'Nghỉ chế độ', khong_luong: 'Nghỉ không lương', ngoai: 'Làm ngoài văn phòng', muon: 'Đi muộn', som: 'Về sớm', sua_cong: 'Bổ sung giờ công', them_gio: 'Làm thêm giờ' },
  BUOI: { '': 'Cả ngày', sang: 'Buổi sáng', chieu: 'Buổi chiều' },
  /* Trạng thái một ngày công (tt của tinh_ngay): [chữ, lớp màu của .tt] */
  TT: { le: ['Ngày lễ', 'tot'], nghi: ['Ngày nghỉ', 'dung'], sau: ['Chưa tới', 'dung'], dang: ['Đang làm', 'dang'], chua: ['Chưa bắt đầu', 'chu-y'], nghi_don: ['Nghỉ có đơn', 'moi'], vang: ['Vắng', 'xau'],
    thieu: ['Thiếu giờ', 'chu-y'], nua: ['Một phần ngày', 'chu-y'], du: ['Đủ công', 'tot'], ngoai: ['Làm ngoài', 'dang'] },
  TTD: { cho: ['Chờ duyệt', 'chu-y'], duyet: ['Đã duyệt', 'tot'], tu_choi: ['Từ chối', 'xau'], huy: ['Đã rút', 'dung'] },
  /* Mỗi loại đơn một biểu tượng, một màu, giống nhau ở nút tạo, thẻ duyệt và bảng */
  _hinh: { phep: ['lich', 'la'], che_do: ['tim_yeu', 'tim'], khong_luong: ['lich', 'vang'], ngoai: ['ra', 'ngoc'], muon: ['dong_ho', 'vang'], som: ['dong_ho', 'tim'], sua_cong: ['sua', 'xanh'], them_gio: ['them', 'ngoc'] },
  hinh: loai => { const [i, m] = NS._hinh[loai] || ['chep', 'xanh']; return html`<i class="o-icon ${m}">${icon(i)}</i>`; },
  /* Thanh phép năm: đã nghỉ, đang chờ duyệt, còn lại */
  thanhPhep: p => html`<span class="ns-phep" aria-hidden="true">${[['dung', p.dung], ['cho', p.cho], ['con', p.con]].filter(x => x[1] > 0).map(([k, v]) => html`<i class="${k}" style="flex:${v}"></i>`)}</span>`,
  nhan: ([chu, mau]) => html`<span class="tt ${mau}">${chu}</span>`,
  /* Số công, số ngày: 1 -> "1", 0.5 -> "0,5" */
  cong: v => (Math.round((v || 0) * 100) / 100).toLocaleString('vi-VN'),
  /* 95 -> "1 giờ 35 phút" */
  phut: v => { const h = Math.floor(v / 60), p = v % 60; return [h && `${h} giờ`, (p || !h) && `${p} phút`].filter(Boolean).join(' '); },
  /* Một người trong bảng: avatar, tên, dòng nhỏ. n = phần tử do ns_nen.gon() trả */
  nguoi: (n, phu) => html`<div class="co-dd">${chuDau(n.ten, 'be', n)}<div><b>${n.ten}</b><small>${phu ?? [n.chuc_danh, n.phong].filter(Boolean).join(', ')}</small></div></div>`,
  chonNV: (name, ds, gt, opt) => chon(name, ds.map(n => [n.id, n.ten + (n.phong ? ` (${n.phong})` : '')]), gt, opt),
  /* {phong, nv, ca, hr} những thứ người này được thấy; nhớ trong 60 giây, đổi hồ sơ thì gọi NS.bo() */
  _c: null, _luc: 0,
  async chung() { if (!NS._c || Date.now() - NS._luc > 60000) { NS._c = await api.get('/tt/api/ns/chung'); NS._luc = Date.now(); } return NS._c; },
  bo() { NS._c = null; },
  /* Số chờ trên menu */
  async dem() {
    if (!App.me?.ns || App.choDangNhap) return;
    let d; try { d = await api.get('/tt/api/ns/dem'); } catch { return; }
    for (const [k, n, t] of [['don-tu', QT || !App.laQT() ? d.don : 0, `${d.don} đơn chờ bạn duyệt`], ['nhan-vien', d.ho_so, `${d.ho_so} việc hồ sơ cần xử lý`], ['bang-luong', d.luong, 'Có bảng lương chờ bạn duyệt']]) for (const b of $$(`[data-dem="${k}"]`)) { b.textContent = n || ''; b.title = n ? t : ''; }
  },
  /* Bỏ tham số rỗng khỏi đường dẫn */
  sach: q => Object.fromEntries(Object.entries(q).filter(([, v]) => v !== '' && v != null)),
  thangNay: () => homNay().slice(0, 7),
  congThang: (t, n) => { const [y, m] = t.split('-').map(Number), d = new Date(y, m - 1 + n, 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; },
  chuThang: t => `Tháng ${+t.slice(5)}/${t.slice(0, 4)}`,
  /* Thanh đổi tháng. Gắn: NS.ganThang(el, t => ...) */
  thanhThang: (t, them = '') => html`<div class="ns-thang" data-t="${t}"><button type="button" class="nut-icon" data-thang-doi="-1" aria-label="Tháng trước">${icon('trai')}</button><b class="so">${NS.chuThang(t)}</b><button type="button" class="nut-icon" data-thang-doi="1" aria-label="Tháng sau" ${t >= NS.thangNay() ? 'disabled' : ''}>${icon('phai')}</button>${t !== NS.thangNay() ? html`<button type="button" class="nut be" data-thang-doi="0">Tháng này</button>` : ''}${them}</div>`,
  ganThang: (el, doi) => on(el, 'click', '[data-thang-doi]', b => doi(+b.dataset.thangDoi ? NS.congThang(b.closest('.ns-thang').dataset.t, +b.dataset.thangDoi) : NS.thangNay())),
};
