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
  /* Đề nghị đổi giờ ca của người đang làm ca đó: hiện ở Ca làm việc và ở Đơn từ, tab Chờ duyệt */
  deNghiCa: (h, ds, xong) => {
    ve(h, ds.map(r => html`<article class="khoi tt-duoi" data-dn="${r.id}"><div class="khoi-dau"><div><h3>Đổi giờ ca ${r.ten}</h3><p class="mo nho-chu">${r.boi} gửi ${fmt.gio(r.luc)}, là ca của chính người gửi. ${r.nguoi} người đang làm ca này</p></div><span class="tt chu-y">Chờ Chủ hệ thống duyệt</span></div>
      <dl class="nd-ct">${r.khac.map(k => html`<dt>${k.ten}</dt><dd>${k.cu} thành <b>${k.moi}</b></dd>`)}</dl>
      <p class="mo nho-chu tt-tren">Giờ cũ vẫn áp dụng tới khi được duyệt. Duyệt thì công, trễ của ngày cũ trong tháng chưa chốt tính lại theo giờ mới.</p>${r.lech ? html`<p class="nhac vang tt-tren">${icon('canh')}<span>Ca đã đổi sau lúc gửi nên không duyệt được. Từ chối rồi nhờ người gửi sửa lại theo giờ hiện tại.</span></p>` : ''}
      ${r.duyet_duoc || r.rut_duoc ? html`<div class="nhom-nut nd-nut">${r.rut_duoc ? html`<button type="button" class="nut" data-dn-lam="rut">Rút đề nghị</button>` : ''}${r.duyet_duoc ? html`<button type="button" class="nut" data-dn-lam="tu_choi">Từ chối</button><button type="button" class="nut chinh" data-dn-lam="duyet" ${r.lech ? 'disabled' : ''}>Duyệt</button>` : ''}</div>` : ''}</article>`));
    const gui = (id, viec, ly_do) => api.post('/tt/api/ns/cong/ca-de-nghi', { id, viec, ly_do });
    on(h, 'click', '[data-dn-lam]', b => {
      const id = +b.closest('[data-dn]').dataset.dn, viec = b.dataset.dnLam;
      if (viec === 'tu_choi') return App.modal({ tieuDe: 'Từ chối đổi giờ ca', rong: 'nho', nut: 'Từ chối', huy: 'Quay lại', than: o('Lý do', html`<textarea name="ly_do" rows="3" maxlength="300"></textarea>`, { bat: true, goi: 'Người gửi đọc được lý do này' }),
        luu: async f => { if (!f.ly_do) throw new Error('Ghi lý do để người gửi biết'); await gui(id, viec, f.ly_do); App.toast('Đã từ chối'); xong(); } });
      App.lam(b, async () => { try { await gui(id, viec); } catch (e) { if (e.ma === 409) xong(); throw e; } xong(); }, viec === 'duyet' ? 'Đã duyệt, giờ ca mới đang áp dụng' : 'Đã rút đề nghị');
    });
  },
  nhan: ([chu, mau]) => html`<span class="tt ${mau}">${chu}</span>`,
  /* Số công, số ngày: 1 -> "1", 0.5 -> "0,5" */
  cong: v => (Math.round((v || 0) * 100) / 100).toLocaleString('vi-VN'),
  /* 95 -> "1 giờ 35 phút" */
  phut: v => { const h = Math.floor(v / 60), p = v % 60; return [h && `${h} giờ`, (p || !h) && `${p} phút`].filter(Boolean).join(' '); },
  /* Một người trong bảng: avatar, tên, dòng nhỏ. n = phần tử do ns_nen.gon() trả */
  nguoi: (n, phu) => html`<div class="co-dd">${chuDau(n.ten, 'be', n)}<div><b>${n.ten}</b><small>${phu ?? [n.chuc_danh, n.phong].filter(Boolean).join(', ')}</small></div></div>`,
  /* Vị trí kiêm nhiệm (n.kiem): nhãn nhỏ "+ Marketing". Quá hai thì gộp thành "+N", chỉ vào thấy đủ. Bản chốt cũ không có trường này */
  tenVT: k => [k.phong, k.chuc_danh].filter(Boolean).join(', '),
  kiem: (n, nhieu = 2) => { const ds = n.kiem || []; return ds.length ? html`<span class="ns-kiem" title="Kiêm nhiệm: ${ds.map(NS.tenVT).join('; ')}">${ds.length > nhieu ? html`<i>+${ds.length}<span class="an-chu"> kiêm nhiệm: ${ds.map(NS.tenVT).join('; ')}</span></i>` : ds.map(k => html`<i>+ ${k.phong_id === n.phong_id ? k.chuc_danh : k.phong}</i>`)}</span>` : ''; },
  /* Dòng phòng dưới tên. Đang lọc theo phòng loc mà người này chỉ kiêm ở đó thì nói rõ */
  phong: (n, loc) => +loc && n.phong_id !== +loc ? html`<em class="ns-kn">Kiêm nhiệm</em> ${n.phong}` : html`${n.phong}${NS.kiem(n, 1)}`,
  /* Phòng có ít nhất một người mình được thấy, tính cả kiêm nhiệm */
  coPhong: (c, kiem = true) => { const co = new Set(c.nv.flatMap(n => [n.phong_id, ...(kiem ? n.kiem || [] : []).map(k => k.phong_id)])); return c.phong.filter(p => co.has(p.id)).map(p => [p.id, p.ten]); },
  chonNV: (name, ds, gt, opt) => chon(name, ds.map(n => [n.id, n.ten + (n.phong ? ` (${n.phong})` : '')]), gt, opt),
  /* {phong, nv, ca, hr} những thứ người này được thấy; nhớ trong 60 giây, đổi hồ sơ thì gọi NS.bo() */
  _c: null, _luc: 0,
  async chung() { if (!NS._c || Date.now() - NS._luc > 60000) { NS._c = await api.get('/tt/api/ns/chung'); App.bietNguoi?.(NS._c.nv); NS._luc = Date.now(); } return NS._c; },
  bo() { NS._c = null; },
  /* Số chờ trên menu */
  async dem() {
    if (!App.me?.ns || App.choDangNhap) return;
    let d; try { d = await api.get('/tt/api/ns/dem'); } catch { return; }
    for (const [k, n, t] of [['muc-tieu', d.viec, `${d.viec} việc chờ bạn nhận, duyệt hoặc đã trễ`], ['don-tu', QT || !App.laQT() ? d.don : 0, `${d.don} đơn chờ bạn duyệt`], ['nhan-vien', d.ho_so, `${d.ho_so} việc hồ sơ cần xử lý`], ['bang-luong', d.luong, 'Có bảng lương chờ bạn duyệt']]) for (const b of $$(`[data-dem="${k}"]`)) { b.textContent = n || ''; b.title = n ? t : ''; }
  },
  /* Khối hình đầu màn quản lý: máy tính mở sẵn, điện thoại gập, nhớ lựa chọn. tam = '' thì không vẽ gì. Gắn một lần: NS.ganHinh(el) */
  khoiHinh: (khoa, ten, tam, phu = '') => { if (!tam) return ''; const mo = (nho.lay('hinh-' + khoa) ?? (innerWidth > 860 ? '1' : '0')) === '1';
    return html`<section class="ns-hinh ${mo ? '' : 'dong'}"><div class="ns-hinh-dau"><h2><button type="button" data-mo-hinh="${khoa}" aria-expanded="${String(mo)}">${icon('xuong')}${ten}</button></h2>${phu ? html`<p class="mo">${phu}</p>` : ''}</div>${tam}</section>`; },
  /* Nút mở hình trong hàng lọc của điện thoại; máy tính ẩn vì đã có tên khối */
  nutHinh: khoa => html`<button type="button" class="nut ns-nut-hinh" data-mo-hinh="${khoa}" aria-label="Xem hình" title="Xem hình">${icon('bieudo')}</button>`,
  ganHinh: el => on(el, 'click', '[data-mo-hinh]', b => { const k = $('.ns-hinh', el); if (!k) return; const dong = k.classList.toggle('dong'); $$('[data-mo-hinh]', el).forEach(x => x.setAttribute('aria-expanded', String(!dong))); nho.dat('hinh-' + b.dataset.moHinh, dong ? '0' : '1'); }),
  /* Thanh ngang bấm được, dùng khi tên dài: ds = [{khoa, ten, so, chu?}]. Bấm lại dòng đang chọn thì khoa trả về vẫn thế, màn tự bỏ lọc */
  thanh: (ds, { thuoc, dang = '' } = {}) => { const max = Math.max(1, ...ds.map(x => x.so)); return html`<div class="ns-thanh">${ds.map(x => { const o = html`<span title="${x.ten}">${x.hinh || ''}${x.ten}</span><i><u style="width:${(x.so / max * 100).toFixed(1)}%"></u></i><b class="so">${x.chu ?? fmt.so(x.so)}</b>`;
    return thuoc && x.khoa ? html`<button type="button" ${new An(thuoc)}="${x.khoa}" aria-pressed="${String(String(x.khoa) === String(dang))}">${o}</button>` : html`<div>${o}</div>`; })}</div>`; },
  /* Bỏ tham số rỗng khỏi đường dẫn */
  sach: q => Object.fromEntries(Object.entries(q).filter(([, v]) => v !== '' && v != null)),
  thangNay: () => homNay().slice(0, 7),
  congThang: (t, n) => { const [y, m] = t.split('-').map(Number), d = new Date(y, m - 1 + n, 1); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`; },
  chuThang: t => `Tháng ${+t.slice(5)}/${t.slice(0, 4)}`,
  /* Thanh đổi tháng. Gắn: NS.ganThang(el, t => ...) */
  thanhThang: (t, them = '') => html`<div class="ns-thang" data-t="${t}"><button type="button" class="nut-icon" data-thang-doi="-1" aria-label="Tháng trước">${icon('trai')}</button><b class="so">${NS.chuThang(t)}</b><button type="button" class="nut-icon" data-thang-doi="1" aria-label="Tháng sau" ${t >= NS.thangNay() ? 'disabled' : ''}>${icon('phai')}</button>${t !== NS.thangNay() ? html`<button type="button" class="nut be" data-thang-doi="0">Tháng này</button>` : ''}${them}</div>`,
  ganThang: (el, doi) => on(el, 'click', '[data-thang-doi]', b => doi(+b.dataset.thangDoi ? NS.congThang(b.closest('.ns-thang').dataset.t, +b.dataset.thangDoi) : NS.thangNay())),
};
