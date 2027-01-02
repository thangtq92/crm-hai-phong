'use strict';
/* Hồ sơ khách: ngăn kéo mở từ mọi màn (App.moKhach), form thêm/sửa, phiếu sự cố */
(() => {
  const GOC_CONSENT = ['Chưa hỏi', 'Đồng ý', 'Từ chối'];
  const VIEC_KHAC = ['giao', 'su_co']; // hoàn tất từ đơn hàng / phiếu sự cố
  const DANG_DI = ['Chờ giao', 'Đang giao'], CON_BUOC = [...DANG_DI, 'Giao thành công'];

  /* Lời dặn khách khi nghi kích ứng */
  const NGUNG = ['Ngừng dùng sản phẩm ngay.', 'Chụp ảnh chỗ bị và số lô trên bao bì gửi qua Zalo, giữ lại sản phẩm.', 'Nặng, kéo dài hoặc không đỡ thì đi khám. Khó thở, sưng mặt thì đi cấp cứu ngay.'];
  /* Chữ dùng khi khách báo sự cố. Dự án đổi được ở du_an.json mục "su_co" */
  const chuSC = App.chuSuCo = () => ({ nut: 'Khách bị kích ứng', bao: 'Báo kích ứng', dan: 'Khuyên khách ngừng dùng ngay, dặn đủ các bước:', gom: 'Các bước dặn khách ngừng dùng', hoi: 'Khách bị như thế nào', so_lo: true, ...App.meta.du_an.su_co });
  const buocNgung = () => { const ds = App.meta.du_an.su_co?.buoc || App.meta.kich_ban.ngung_dung; return html`<ol class="hs-buoc">${(ds?.length ? ds : NGUNG).map(x => html`<li>${x}</li>`)}</ol>`; };
  const gomDan = () => html`<details class="hs-dan"><summary>${chuSC().gom}</summary>${buocNgung()}</details>`;

  /* Gọi sau khi đã lưu: lỗi khi vẽ lại không bị hiểu là lưu hỏng */
  const goiXong = (xong, v) => { Promise.resolve().then(() => (xong || App.lamMoi)(v)).catch(e => App.toast(e.message, 'loi')); };
  /* Lỗi hiện ngay trong hộp, vì hộp có thể che thông báo cuối màn hình */
  const guiForm = async (dlg, fn) => {
    const cu = $('.hs-loi', dlg); if (cu) cu.remove();
    try { return await fn(); }
    catch (e) {
      const p = document.createElement('p'); p.className = 'nhac do hs-loi'; p.dataset.loi = ''; p.setAttribute('role', 'alert'); p.textContent = e.message;
      const t = $('.than', dlg); t.prepend(p); t.scrollTop = 0;
      throw e;
    }
  };
  const chep = async (s, bao) => {
    try { await navigator.clipboard.writeText(s); }
    catch {
      const cu = document.activeElement, t = document.createElement('textarea');
      t.value = s; (cu?.closest('dialog') || document.body).append(t); t.select(); document.execCommand('copy'); t.remove(); cu?.focus();
    }
    App.toast(bao);
  };
  /* Tên nhân viên trong ô chọn. Trùng tên thì thêm vai trò, và số khách đang giữ nếu có; đã khóa thì nói rõ */
  App.tenRo = (u, soKhach) => {
    const gon = s => s.trim().toLowerCase(), trung = App.meta.users.filter(x => gon(x.name) === gon(u.name)).length > 1;
    const phu = [trung && App.meta.vai_tro.find(v => v.id === u.role)?.ten, trung && soKhach != null && `${fmt.so(soKhach)} khách`, !u.active && 'đã khóa'].filter(Boolean);
    return u.name + (phu.length ? ` (${phu.join(', ')})` : '');
  };
  const thuong = s => s ? s[0].toLowerCase() + s.slice(1) : '';
  /* "Hôm nay" / "Hôm qua" / "5 ngày trước" / 12/10/2026 */
  const daQua = s => { const n = soNgay(s.slice(0, 10), homNay()); return n <= 0 ? 'Hôm nay' : n === 1 ? 'Hôm qua' : n < 30 ? `${n} ngày trước` : fmt.ngay(s); };

  /* ---------- Ngăn kéo hồ sơ ---------- */
  let dang = null; // { id, dlg, doi, d, luot, tab, ls }

  /* Nhắn khách c: lời mẫu của việc t (nếu có), hội thoại Page, Zalo, tin nhắn điện thoại. hoi: hội thoại gần nhất của khách ({id, lien_ket}), chưa có thì để tìm theo số. dong: đóng hộp trước khi sang màn khác. sau: chạy khi nhắn xong quay lại (điện thoại) */
  App.nhanKhach = (nut, c, t, { dong, sau, hoi }) => {
    const mau = t && loiNhan(t), ra = d => { App.choGoi(sau); if (d.startsWith('sms:')) location.href = d; else open(d, '_blank', 'noopener'); };
    App.menu(nut, [
      mau && { ten: 'Chép lời nhắn mẫu', icon: 'chep', lam: () => { const loi = App.dienLoi(mau, c), thieu = loi.match(/\[[^\]]+\]/); return chep(loi, thieu ? `Đã chép tin nhắn. Nhớ điền ${thieu[0]} trước khi gửi` : 'Đã chép tin nhắn'); } },
      hoi && { ten: 'Nhắn tin qua Pancake', icon: 'ra', lam: () => ra(hoi.lien_ket) },
      hoi && { ten: 'Nhắn tin qua hội thoại trên CRM', icon: 'chat', lam: () => { dong(); App.diToi('tin-nhan', { id: hoi.id }); } },
      !hoi && App.duocVao('tin-nhan') && { ten: 'Tìm hội thoại trên Page', icon: 'tim', lam: () => { dong(); App.diToi('tin-nhan', { q: c.phone }); } },
      { ten: 'Mở Zalo của khách', icon: 'chat', lam: () => ra('https://zalo.me/' + c.phone) },
      camUng() && { ten: 'Tin nhắn điện thoại', icon: 'goi', lam: () => ra('sms:' + c.phone) },
    ]);
  };

  App.moKhach = id => {
    id = Number(id);
    if (!id) return;
    let doi = false;
    if (dang?.dlg.open && dang.dlg.isConnected) {
      if (dang.id === id) return tai(dang);
      doi = dang.doi; dang.doi = false; dang.dlg.dong();
    }
    const S = { id, dlg: null, doi, d: null, luot: 0, tab: 'tong', ls: null };
    dang = S;
    const dlg = S.dlg = App.modal({ tieuDe: 'Hồ sơ khách', huongDan: 'khach.ho-so', keo: true, rong: 'hs', than: html`<div class="xuong-cho" role="status" aria-label="Đang tải hồ sơ"><i></i><i></i><i></i></div>` });
    const ai = document.createElement('div'); ai.className = 'hs-ai';
    $('header h2', dlg).replaceWith(ai);
    ve(ai, html`<h2>Hồ sơ khách</h2>`);
    const day = document.createElement('footer'); day.className = 'hs-day'; day.hidden = true;
    $('.than', dlg).after(day);
    /* Đang ghi dở thì hỏi trước khi đóng */
    const dongNgay = dlg.thuDong;
    dlg.dangBan = () => $$('[data-giu]', dlg).some(i => i.value.trim());
    dlg.thuDong = async () => {
      if (dlg.dangBan() && !await App.hoi('Bỏ nội dung đang ghi?', { nut: 'Bỏ, không lưu', huy: 'Nhập tiếp', nguy: true, giaiThich: 'Ghi chú vừa nhập chưa được lưu.' })) return;
      dongNgay();
    };
    /* Điện thoại: gọi xong quay lại phần mềm thì mở luôn ô ghi kết quả */
    dlg.addEventListener('goi-khach', () => App.choGoi(() => S.lam('ghi')));
    dlg.addEventListener('close', () => { if (dang === S) dang = null; if (S.doi) App.lamMoi(); });
    ganSuKien(S);
    return tai(S);
  };
  addEventListener('hashchange', () => { if (dang && !dang.dlg.dangBan()) { dang.doi = false; dang.dlg.dong(); } });

  async function tai(S) {
    const luot = ++S.luot, than = $('.than', S.dlg);
    try {
      const d = await api.get('/api/khach/xem', { id: S.id });
      if (luot !== S.luot || !S.dlg.isConnected) return;
      const y = than.scrollTop, giu = $$('[data-giu]', than).map(i => [i.name, i.value]);
      S.d = d;
      if (!S.ls?.loai) S.ls = { loai: '', ds: d.lich_su, tong: d.lich_su_tong, trang: 1 };
      else await taiLS(S, S.ls.loai);
      ve($('.hs-ai', S.dlg), veAi(d));
      veMenu(S);
      ve(than, html`${veHoan(d)}${veCanhBao(d)}${veSo(d)}${veTiep(d)}
        <div class="tab gach hs-tab" role="group" aria-label="Phần hồ sơ">${cacTab(d).map(([k, ten, n]) => html`<button type="button" data-tab="${k}">${ten}${n ? html` ${dem(n)}` : ''}</button>`)}</div><div class="hs-noi"></div>`);
      veTab(S);
      veDay(S);
      for (const [k, v] of giu) { const i = $(`[data-giu][name="${k}"]`, than); if (i) i.value = v; }
      than.scrollTop = y;
    } catch (e) {
      if (luot !== S.luot || !S.dlg.isConnected) return;
      if (S.d) return App.toast(e.message, 'loi'); // giữ nội dung đang xem
      ve(than, trong('Chưa mở được hồ sơ', e.message, html`<button type="button" class="nut" data-lam="tai">Thử lại</button>`));
    }
  }

  /* ---------- Đọc dữ liệu ---------- */
  const tenHang = x => x.hang || (x.pos ? 'Để lại số, chưa lên hàng' : x.note);
  const suCoMo = d => d.su_co.find(s => s.status === 'Đang xử lý');
  const lienHeDuoc = d => App.co('ghi') && !d.khach.dnc;
  const doiTT = c => App.co('ghi') && (!c.dnc || App.co('khach_mo_lai'));
  /* Việc liên hệ đã tới hạn: gọi hoặc ghi kết quả lúc này là làm việc đó */
  const viecToiHan = d => d.viec.find(t => t.status === 'cho' && !VIEC_KHAC.includes(t.kind) && t.due <= homNay());
  const viecHen = d => d.viec.find(t => t.status === 'cho' && !VIEC_KHAC.includes(t.kind));
  const loiNhan = App.loiNhan = t => t.milestone == null ? '' : ((App.meta.kich_ban[t.kind] || []).find?.(m => m.moc === t.milestone)?.loi || '');
  const cacTab = d => [['tong', 'Tổng quan'], ['360', '360 độ'], ['lich-su', 'Lịch sử', d.lich_su_tong], ['don', 'Đơn hàng', d.don.length], ['viec', 'Việc', d.viec.length], ['su-co', 'Sự cố', d.su_co.length]];

  /* ---------- Đầu hồ sơ ---------- */
  /* Số hay hoàn: nhắc trước khi gọi, để lúc chốt xin tiền trước */
  const veHoan = ({ khach: c, ty_le_hoan: r }) => r?.muc !== 2 || c.dnc ? '' : html`<div class="nhac do">${icon('canh')}<div class="hs-gian"><b>${r.pos_canh ? 'SĐT bị POS Cake báo xấu' : 'Số này hay hoàn hàng'}</b><p class="hs-hoan">Khi chốt đơn: xin chuyển khoản hoặc đặt cọc trước, gọi xác nhận kỹ rồi mới gửi.</p></div></div>`;
  const veAi = ({ khach: c, ty_le_hoan: hoan }) => html`${App.co('ghi') ? html`<button type="button" class="hs-anh" data-lam="anh" title="Đổi ảnh" aria-label="Đổi ảnh của ${c.name}">${ddKhach(c, 'lon')}<i>${icon('sua')}</i></button>` : ddKhach(c, 'lon')}<div class="hs-ten">${tenGoi(html`<h2>${c.xung_ho} ${c.name}</h2>`, c.phone, { ten: c.name, id: c.id, dnc: c.dnc })}
    <div class="hs-dong"><span class="hs-sdt"><span class="so">${soMang(c.phone, { ten: c.name, id: c.id, dnc: c.dnc })}</span><button type="button" class="nut-icon" data-lam="chep" title="Chép số" aria-label="Chép số điện thoại">${icon('chep')}</button></span>
      <span class="hs-nhan">${doiTT(c) ? html`<button type="button" class="tt ${mauTT(c.status)} hs-tt" data-lam="trang-thai" title="Đổi trạng thái">${c.status}${icon('phai')}</button>` : nhanTT(c.status)}
        <span class="hs-nv mo" title="Người phụ trách">${icon('nguoi')}${c.owner_name || 'Chưa giao'}</span>${App.tyLeHoan(hoan, true)}</span></div></div>`;

  function veMenu(S) {
    $('header [data-lam=menu]', S.dlg)?.remove();
    if (!cacThaoTac(S).length) return;
    const b = document.createElement('button');
    b.type = 'button'; b.className = 'nut-icon'; b.dataset.lam = 'menu'; b.title = 'Thao tác khác'; b.setAttribute('aria-label', 'Thao tác khác'); b.setAttribute('aria-haspopup', 'menu');
    ve(b, icon('ba_cham'));
    $('header [data-dong]', S.dlg).before(b);
  }
  function cacThaoTac(S) {
    const { khach: c } = S.d, l = (ten, ic, k, them) => ({ ten, icon: ic, lam: () => S.lam(k), ...them });
    return [
      App.co('ghi') && l('Sửa hồ sơ', 'sua', 'sua'),
      lienHeDuoc(S.d) && l('Thêm việc', 'them', 'them-viec'),
      App.choHang && App.meta.du_an.ket_noi && lienHeDuoc(S.d) && l('Ghi khách chờ hàng', 'kho', 'cho-hang'),
      !c.dnc && App.duocVao('tro-ly') && matchMedia('(max-width: 860px)').matches && l('Kịch bản gọi', 'chat', 'goi'),
      App.co('khach_giao') && l('Giao cho người khác', 'nguoi', 'giao'),
      App.co('ghi') && !suCoMo(S.d) && l(chuSC().bao, 'canh', 'su-co'),
      c.dnc && App.co('khach_mo_lai') && l('Mở lại liên hệ', 'lap', 'trang-thai'),
      App.co('khach_xoa') && l('Xóa khách', 'xoa', 'xoa', { do: true }),
    ].filter(Boolean);
  }

  /* Đã mua gì, lần cuối khi nào: đơn gần nhất bấm vào xem được */
  function veSo({ khach: c, mua: m, lien_he_cuoi: l, don }) {
    const o1 = (ten, gt, phu, it) => html`<div ${it ? html`data-it` : ''}><dt>${ten}</dt><dd><b class="so">${gt}</b>${phu ? html`<small>${phu}</small>` : ''}</dd></div>`;
    const x = don.reduce((a, b) => !a || b.created > a.created ? b : a, null), tuChoi = c.dnc || c.consent === 'Từ chối';
    return html`<div class="hs-tom">${x ? html`<button type="button" class="hs-gan" data-lam="xem-don" data-id="${x.id}" title="Xem đơn #${x.id}">${x.dong?.length ? anhSP(x.dong[0].ma) : html`<i>${icon('don')}</i>`}<span class="hs-gian"><small>Đơn gần nhất, ${thuong(daQua(x.created))}</small><b>${tenHang(x) || fmt.tien(x.total)}</b><span class="hs-gan-phu"><span class="so">${fmt.tien(x.total)}</span>${nhanTT(x.status)}</span></span>${icon('phai')}</button>` : ''}
      <dl class="hs-so">
      ${m.so_lan ? o1('Đã mua', fmt.tien(m.tong), `${m.so_lan} đơn${m.gan_nhat ? `, nhận ${thuong(daQua(m.gan_nhat))}` : ' đã nhận'}`) : o1('Đã mua', 'Chưa mua', !don.length && c.source ? `Từ ${c.source}` : '')}
      ${l ? o1('Liên hệ gần nhất', daQua(l.created), (l.result || '').split(': ').pop()) : o1('Liên hệ gần nhất', 'Chưa liên hệ')}
      ${c.runout || c.remaining ? o1('Hàng còn', c.remaining || 'Chưa hỏi', c.runout ? `Dự kiến hết ${fmt.ngay(c.runout)}` : '') : ''}
      ${tuChoi ? o1('Chăm sóc qua', 'Không liên hệ') : o1('Chăm sóc qua', c.consent === 'Đồng ý' ? c.consent_channel || 'Đã đồng ý' : 'Chưa xin phép', c.consent === 'Đồng ý' ? c.consent_time : [c.consent_channel, thuong(c.consent_time)].filter(Boolean).join(', '), !c.consent_channel && !c.consent_time)}</dl></div>`;
  }

  const phanCua = k => hoSo.phan().find(p => p.ds.some(t => t.khoa === k))?.khoa || 'co-ban';

  /* ---------- Cảnh báo ---------- */
  function veCanhBao(d) {
    const c = d.khach, sc = suCoMo(d), ds = [];
    if (c.dnc) ds.push(html`<div class="nhac do">${icon('canh')}<div class="hs-gian"><b>Khách đã từ chối liên hệ</b><small>Không gọi, không nhắn tin.</small></div>${App.co('khach_mo_lai') ? html`<button type="button" class="nut be" data-lam="trang-thai">Mở lại</button>` : ''}</div>`);
    if (sc) ds.push(html`<div class="nhac do">${icon('canh')}<div class="hs-gian"><b>Sự cố đang xử lý: ${thuong(sc.product)}, mức ${thuong(sc.severity)}</b>
      <p class="hs-hai-dong">${sc.description}</p>${c.dnc ? '' : html`<small>Chưa được chốt đơn.</small>${App.co('ghi') ? gomDan() : ''}`}</div>
      ${App.co('su_co_xong') ? html`<button type="button" class="nut be" data-lam="xong-su-co">Đã xử lý xong</button>` : ''}</div>`);
    const dung = d.tam_dung_ban, l0 = App.meta.du_an.tam_dung || {}, oTru = hoSo.o(l0.tru);
    if (dung && !c.dnc) ds.push(html`<div class="nhac vang">${icon('canh')}<div class="hs-gian"><b>${l0.ten || 'Tạm dừng bán, chưa chốt đơn'}</b><small>${l0.dan || dung.ly_do}</small></div>${App.co('ghi') && oTru ? html`<button type="button" class="nut be" data-lam="sua" data-nhom="${phanCua(oTru.cung || oTru.khoa)}">Đánh dấu</button>` : ''}</div>`);
    for (const l of d.chan_ban) {
      if (l === dung?.ly_do || l.startsWith('Khách đã từ chối') || (sc && l.includes('sự cố'))) continue;
      ds.push(html`<div class="nhac vang">${icon('canh')}<div class="hs-gian"><b>Chưa được chốt đơn</b><small>${l}</small></div></div>`);
    }
    return ds;
  }

  /* ---------- Việc tiếp theo ---------- */
  const hanViec = t => html`<span class="hs-han ${t.status === 'cho' && t.due < homNay() ? 'qua-han' : 'mo'}">${t.status === 'tam_dung' ? 'Tạm dừng, hạn ' + fmt.ngay(t.due) : html`${hanChu(t.due)}${t.gio ? ' lúc ' + t.gio : ''}<span class="mo so">${fmt.ngay(t.due)}</span>`}</span>`;
  const NHANH = [['Đã nói chuyện', 'Gọi điện'], ['Khách hẹn gọi lại', 'Gọi điện'], ['Không nghe máy', 'Gọi điện'], ['Đã gửi tin nhắn', 'Zalo']];
  const HEN = [['Ngày mai', 1], ['3 ngày', 3], ['1 tuần', 7]];

  /* Một thẻ duy nhất trả lời "nên làm gì tiếp": việc đã hẹn, kèm gợi ý theo hành vi mua (crm/khach_vang.py) */
  function veTiep(d) {
    const c = d.khach, g = d.goi_y, t = d.viec.find(v => v.status === 'cho' && v.kind !== 'su_co'), ghi = lienHeDuoc(d);
    if (!t && c.dnc) return '';
    const giao = t?.kind === 'giao', sc = suCoMo(d), dung = ['Sai số', 'Không nhu cầu'].includes(c.status), chan = d.chan_ban.join('. ');
    const goi = lop => App.duocVao('tro-ly') ? html`<button type="button" class="nut ${lop} hs-pc" data-lam="goi">${icon('goi')}Gọi</button>` : html`<button class="nut ${lop} hs-pc" ${nutBamGoi(c.phone, { ten: c.name, id: c.id })}>${icon('goi')}Gọi</button>`;
    const nut = [
      giao && App.co('don_tao') && html`<button type="button" class="nut chinh" data-lam="cap-nhat-don" data-id="${t.order_id}">${icon('xe')}${App.meta.don_ngoai ? 'Xem đơn' : 'Cập nhật đơn'}</button>`,
      ghi && goi(giao ? '' : 'chinh'),
      ghi && html`<button type="button" class="nut hs-pc" data-lam="nhan">${icon('chat')}Nhắn</button>`,
      ghi && App.lenDon() && html`<button type="button" class="nut hs-pc" data-lam="don" ${chan ? html`disabled title="${chan}"` : ''}>${icon('don')}Lên đơn</button>`,
      ghi && html`<button type="button" class="nut hs-pc" data-lam="hen">${icon('lich')}${viecHen(d) ? 'Dời hẹn' : 'Hẹn'}</button>`,
      ghi && html`<button type="button" class="nut hs-dd" data-lam="ghi">${icon('viec')}Ghi kết quả</button>`,
      ghi && App.duocVao('tro-ly') && html`<button type="button" class="nut hs-dd" data-lam="goi">${icon('chat')}Kịch bản gọi</button>`,
    ].filter(Boolean);
    const tieu = sc ? 'Xử lý sự cố trước' : t ? t.title : dung ? 'Đã dừng chăm' : g ? g.ten : 'Chưa có lịch', vi = g ? [...g.vi, ...g.quen] : [];
    return html`<section class="hs-tiep ${g?.gap && !sc ? 'gap' : ''}" aria-label="Nên làm tiếp">
      <div class="hs-tiep-dau"><div><small class="mo">Nên làm tiếp</small><h3>${tieu}</h3></div>${sc ? html`<span class="hs-han mo">Lịch khác tạm dừng</span>` : t ? hanViec(t) : g && !dung ? html`<span class="hs-han mo">Chưa có lịch</span>` : ''}</div>
      ${g ? html`<p>${tieu === g.ten ? '' : html`<b>${g.ten}.</b> `}${g.lam}${g.moi.length ? html` Mời thêm: ${g.moi.map(([, ten, n], i) => html`${i ? ', ' : ''}<b title="${n} khách đã mua cả hai món">${ten}</b>`)}.` : ''}</p>${vi.length ? html`<ul class="hs-vi" aria-label="Vì sao">${vi.map(v => html`<li>${v}</li>`)}</ul>` : ''}` : ''}
      ${nut.length ? html`<div class="nhom-nut">${nut}</div>` : ''}
      ${ghi ? html`<div class="hs-nhanh hs-pc"><div class="cac-chon" role="radiogroup" data-bo-chon aria-label="Ghi nhanh kết quả liên hệ">${NHANH.map(([k]) => html`<label class="the-chon"><input type="radio" name="hs_kq" value="${k}">${k}</label>`)}<button type="button" class="nut phu" data-lam="ghi">Kết quả khác</button></div>
        <div class="hs-nhanh-them" hidden><div class="hs-hen"><span>Hẹn lại</span>${HEN.map(([ten, n]) => html`<button type="button" class="nut be" data-hen="${congNgay(homNay(), n)}" aria-pressed="false">${ten}</button>`)}<input type="date" name="hs_ngay" min="${homNay()}" aria-label="Ngày hẹn"><input type="time" name="hs_gio" aria-label="Giờ hẹn"></div>
          <div class="hs-luu"><input name="hs_note" data-giu maxlength="2000" autocomplete="off" placeholder="Khách nói gì, cần nhớ gì" aria-label="Ghi chú cuộc gọi"><button type="button" class="nut chinh" data-lam="luu-nhanh">Lưu kết quả</button></div></div></div>` : ''}</section>`;
  }

  /* Điện thoại: bốn việc hay làm dính dưới, trong tầm ngón cái */
  function veDay(S) {
    const f = $('.hs-day', S.dlg), d = S.d, chan = d.chan_ban.join('. ');
    f.hidden = !lienHeDuoc(d);
    if (!f.hidden) ve(f, html`<button class="nut chinh" ${nutBamGoi(d.khach.phone, { ten: d.khach.name, id: d.khach.id })}>${icon('goi')}Gọi</button><button type="button" class="nut" data-lam="nhan">${icon('chat')}Nhắn</button>
      ${App.lenDon() ? html`<button type="button" class="nut" data-lam="don" ${chan ? html`disabled title="${chan}"` : ''}>${icon('don')}Lên đơn</button>` : ''}<button type="button" class="nut" data-lam="hen">${icon('lich')}${viecHen(d) ? 'Dời hẹn' : 'Hẹn'}</button>`);
  }

  /* ---------- Các tab ---------- */
  function veTab(S) {
    const host = $('.hs-noi', S.dlg), d = S.d;
    $$('.hs-tab [data-tab]', S.dlg).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.tab === S.tab)));
    const chia = (tren, ds, ve1, rong) => {
      ve(host, html`${tren}<div data-ds></div>`);
      const o = $('[data-ds]', host);
      if (ds.length) App.chiaTrang(o, ds, l => html`<ul class="hs-ds">${l.map(ve1)}</ul>`); else ve(o, rong);
    };
    const nutThem = (lam, ten, ic = 'them') => html`<div class="hs-tren"><button type="button" class="nut be" data-lam="${lam}">${icon(ic)}${ten}</button></div>`;
    ({
      tong: () => ve(host, veTong(d)),
      360: () => { ve(host, html`<div class="xuong-cho" role="status" aria-label="Đang tải"><i></i><i></i></div>`); App.khach360(S, host); },
      'lich-su': () => veLichSu(S),
      don: () => {
        chia('', [...d.don].sort((a, b) => a.created < b.created ? 1 : a.created > b.created ? -1 : b.id - a.id), veDon, trong('Chưa có đơn'));
      },
      viec: () => chia(lienHeDuoc(d) && d.viec.length ? nutThem('them-viec', 'Thêm việc') : '', d.viec, t => veViec(t, d),
        d.khach.dnc ? trong('Đã dừng mọi lịch') : trong('Chưa có lịch', '', lienHeDuoc(d) ? html`<button type="button" class="nut" data-lam="them-viec">${icon('them')}Thêm việc</button>` : '')),
      'su-co': () => chia(App.co('ghi') && d.su_co.length && !suCoMo(d) ? nutThem('su-co', chuSC().bao, 'canh') : '', d.su_co, veSuCo,
        trong('Chưa có sự cố', '', App.co('ghi') ? html`<button type="button" class="nut" data-lam="su-co">${chuSC().bao}</button>` : '')),
    })[S.tab]();
  }

  const dl = ds => html`<dl class="hs-tt-ds">${ds.map(([a, b]) => html`<div><dt>${a}</dt><dd class="xuong">${b}</dd></div>`)}</dl>`;
  function veTong(d) {
    const c = d.khach, oN = hoSo.oNhom(), nhom = oN ? hoSo.nhan(oN, c[oN.khoa]) : [], daMua = d.mua.so_lan > 0, co = ds => ds.filter(x => x[1]);
    const td = App.meta.du_an.tam_dung, coDau = td && hoSo.hop(td.khi, c), dau = coDau && Object.keys(td.khi).map(hoSo.o).find(t => t?.kieu === 'co' && c[t.khoa]);
    const da = coDau ? (c[td.tru] ? td.da_on || 'Đã ổn' : dau ? dau.nhan || dau.ten : td.chua_on || 'Chưa xác nhận ổn') : '';
    const nhu = co([['Mong muốn', c.wish], ['Băn khoăn', c.concern], ['Bộ đã tư vấn', c.solution], App.dongMat(c, daMua), ['Ngân sách', c.budget], ['Lượng còn', c.remaining], ['Dự kiến hết', fmt.ngay(c.runout)]]);
    /* Ô riêng của dự án, mỗi nhóm một khối; ô chia nhóm khách đã nằm ở Nhu cầu */
    const rieng = hoSo.phan().map((p, i) => [p.ten, co([...p.ds.filter(t => t !== oN).map(t => [t.nhan || t.ten, hoSo.chu(t, c[t.khoa])]), ...(i ? [] : [[td?.nhan, da], ['Đang dùng', c.current_product]])])]);
    if (!rieng.length) nhu.push(...co([['Đang dùng', c.current_product]]));
    const phanNhu = rieng.find(p => p[0] === 'Nhu cầu'); if (phanNhu) nhu.push(...phanNhu[1]);
    const khac = co([['Chăm sóc qua', [c.consent === 'Đồng ý' ? 'Đã đồng ý' : c.consent === 'Từ chối' ? 'Từ chối' : 'Chưa xin phép', c.consent_channel, thuong(c.consent_time)].filter(Boolean).join(', ')], ['Khu vực', c.area], ['Tuổi', c.age], ['Người giới thiệu', c.gioi_thieu], ['Nguồn', c.source], ['Chiến dịch', c.campaign], ['Bài quảng cáo', c.ad_content], ['Ngày thêm', fmt.ngay(c.created)]]);
    const thieu = daMua || !lienHeDuoc(d) ? [] : co([...(oN ? [[oN.ten.toLowerCase(), !nhom.length]] : []), ['mong muốn', !c.wish], ['đang dùng gì', !c.current_product], ['ngân sách', !c.budget]]).map(x => x[0]);
    const gan = d.lich_su.filter(a => !['trang_thai', 'he_thong'].includes(a.type)).slice(0, 3);
    return html`<div class="hs-tong">
      ${d.cho_hang?.length ? html`<section class="ca"><h3>Đang chờ hàng về</h3><ul class="hs-cho">${d.cho_hang.map(w => html`<li><span><b>${[w.ten, w.mau_sac, w.size].filter(Boolean).join(' ')}</b> x${w.so_luong}<small>Từ ${fmt.ngay(w.created)}${w.ghi ? `, ${w.ghi}` : ''}</small></span>${App.co('ghi') ? html`<button type="button" class="nut be phu" data-lam="bo-cho" data-id="${w.id}">Không chờ nữa</button>` : ''}</li>`)}</ul></section>` : ''}
      <section><h3>Nhu cầu</h3>${nhom.length ? html`<div class="hs-nhu">${nhom.map(x => html`<span>${x}</span>`)}</div>` : ''}${dl(nhu)}
        ${thieu.length ? html`<p class="hs-thieu"><span>Chưa hỏi: ${thieu.join(', ')}</span><button type="button" class="nut be" data-lam="sua" data-nhom="${nhom.length || !oN ? 'tu-van' : phanCua(oN.khoa)}">Bổ sung</button></p>` : !nhu.length && !nhom.length ? html`<p class="mo">Chưa có thông tin.</p>` : ''}</section>
      <section><div class="hs-tieu"><h3>Gần đây</h3>${gan.length ? html`<button type="button" class="nut be phu" data-tab="lich-su">Xem tất cả</button>` : ''}</div>${gan.length ? html`<ul class="hs-ls">${gan.map(a => veLS(a, true))}</ul>` : html`<p class="mo">Chưa có lần liên hệ nào.</p>`}</section>
      ${c.note ? html`<section class="ca"><h3>Ghi chú hồ sơ</h3><p class="xuong">${c.note}</p></section>` : ''}
      ${rieng.filter(p => p !== phanNhu && p[1].length).map(([ten, ds]) => html`<section><h3>${ten}</h3>${dl(ds)}</section>`)}<section><h3>Thông tin khách</h3>${dl(khac)}</section></div>`;
  }

  /* ---------- Lịch sử ---------- */
  const LOC_LS = [['', 'Tất cả'], ['lien_he', 'Liên hệ'], ['ghi_chu', 'Ghi chú'], ['don', 'Đơn hàng'], ['trang_thai,he_thong,su_co', 'Khác']];
  const TEN_LS = { ghi_chu: 'Ghi chú', don: 'Đơn hàng', su_co: 'Sự cố' };
  /* Lần liên hệ thuộc nhóm chăm lại nào (crm/cham_lai.py). "Đang theo" là bình thường nên không gắn nhãn */
  const nhanCham = a => a.type !== 'lien_he' ? '' : a.nhom === 'B' ? `Data nguội, đợt ${a.dot}${a.nghi ? ` (đã nguội ${a.nghi} ngày)` : ''}` : a.nhom === 'C' ? 'Khách cũ' : '';
  function veLS(a, coNgay) {
    const luc = html`<small class="mo so">${coNgay ? daQua(a.created) : a.created.slice(11, 16)}${a.user_name ? `, ${a.user_name}` : ''}</small>`;
    if (a.type === 'trang_thai' || a.type === 'he_thong') return html`<li class="phu"><i></i><div><p>${a.content}</p>${luc}</div></li>`;
    const sc = a.type === 'su_co', [kenh, kq] = a.type === 'lien_he' && a.result?.includes(': ') ? a.result.split(': ')
      : ['', a.type === 'ghi_chu' ? '' : sc ? (a.result === 'Đã xử lý' ? 'Xong sự cố' : 'Báo sự cố') : a.content?.startsWith('Tạo đơn') ? 'Lên đơn' : a.result];
    const m = /^\[([^\]]*)\]\s*/.exec(a.content || ''), chu = (a.content || '').slice(m ? m[0].length : 0).replace(/, 0 \p{L}+(?=,)|(?<=: )0 \p{L}+, /gu, '') /* đơn cũ ghi cả món không mua */;
    const phu = [m?.[1], nhanCham(a), sc && a.result !== 'Đã xử lý' && 'Mức ' + thuong(a.result)].filter(Boolean).join(', ');
    const hinh = a.type === 'lien_he' ? (kenh === 'Gọi điện' ? 'goi' : 'chat') : { ghi_chu: 'sua', don: 'don', su_co: 'canh' }[a.type] || 'viec';
    return html`<li class="${a.type} ${kq === 'Không nghe máy' ? 'nho-may' : kq === 'Đã nói chuyện' ? 'da-noi' : ''}"><i title="${kenh}">${icon(hinh)}</i><div><div class="hs-ls-dau"><b>${kq || TEN_LS[a.type] || 'Khác'}</b>${luc}</div>
      ${chu ? html`<p class="xuong">${chu}</p>` : ''}${phu ? html`<small class="mo">${phu}</small>` : ''}</div></li>`;
  }
  const taiLS = async (S, loai, trang = 1) => {
    const luot = S.luotLS = (S.luotLS || 0) + 1, r = await api.get('/api/khach/lich_su', { id: S.id, loai, trang });
    if (luot !== S.luotLS) return false;
    const cu = trang > 1 ? S.ls.ds : [], co = new Set(cu.map(a => a.id));
    S.ls = { loai, trang, tong: r.tong, ds: [...cu, ...r.ds.filter(a => !co.has(a.id))], het: !r.ds.length };
    return true;
  };
  function veLichSu(S) {
    const host = $('.hs-noi', S.dlg);
    ve(host, html`${App.co('ghi') ? html`<div class="hs-luu"><input name="hs_ghi_chu" data-giu maxlength="2000" autocomplete="off" placeholder="Thêm ghi chú" aria-label="Ghi chú"><button type="button" class="nut" data-lam="ghi-chu">Lưu</button></div>` : ''}
      <div class="tab hs-loc" role="group" aria-label="Lọc lịch sử">${LOC_LS.map(([k, ten]) => html`<button type="button" data-loc="${k}">${ten}</button>`)}</div><div data-ls></div>`);
    veDongLS(S);
  }
  function veDongLS(S) {
    const { ds, tong, loai, het } = S.ls, ngay = [], o = $('[data-ls]', S.dlg);
    if (!o) return;
    $$('[data-loc]', S.dlg).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.loc === loai)));
    for (const a of ds) { const n = a.created.slice(0, 10); if (ngay.at(-1)?.[0] !== n) ngay.push([n, []]); ngay.at(-1)[1].push(a); }
    ve(o, ds.length ? html`${ngay.map(([n, l]) => html`<section class="hs-ngay"><h4>${n === homNay() ? 'Hôm nay' : html`${thuNgay(n)}${soNgay(n, homNay()) < 30 ? html`<span>${thuong(daQua(n))}</span>` : ''}`}</h4><ul class="hs-ls">${l.map(a => veLS(a))}</ul></section>`)}
      ${tong > ds.length && !het ? html`<button type="button" class="nut to" data-lam="them-ls">Xem thêm ${fmt.so(tong - ds.length)} dòng cũ hơn</button>` : ''}` : trong('Chưa có dòng nào'));
  }

  /* Ảnh các mẫu trong đơn, mỗi mã một ảnh, tối đa 5 */
  const veAnhDon = x => {
    const ma = [...new Set((x.dong || []).map(g => g.ma))];
    return ma.length ? html`<span class="hs-anh-sp">${ma.slice(0, 5).map(m => anhSP(m, 'be'))}${ma.length > 5 ? html`<span class="mo so">+${ma.length - 5}</span>` : ''}</span>` : '';
  };
  const veDon = x => html`<li><button type="button" class="hs-gian hs-don" data-lam="xem-don" data-id="${x.id}" title="Xem đơn #${x.id}">${veAnhDon(x)}<b><span class="so">${fmt.tien(x.total)}</span></b> ${nhanTT(x.status)}<small class="mo">#${x.id}, ${fmt.ngay(x.created)}, ${x.hang || (x.pos ? `để lại số, chưa lên hàng${x.pos.dat.chon || x.pos.nguon ? ': ' + (x.pos.dat.chon || x.pos.nguon) : ''}` : x.note)}</small>
    ${x.reason ? html`<small>Lý do: ${x.reason}</small>` : ''}${x.cham_luc ? html`<small class="mo">Nhờ lần chăm ngày ${fmt.ngay(x.cham_luc)}</small>` : ''}${App.donPos(x) ? html`${App.nhanDay(x)}${App.nhanDi(x)}` : ''}</button>
    ${App.co('don_tao') && !App.donKhoa(x) && !App.donPos(x) && CON_BUOC.includes(x.status) ? html`<button type="button" class="nut be ${DANG_DI.includes(x.status) ? '' : 'phu'}" data-lam="cap-nhat-don" data-id="${x.id}">${DANG_DI.includes(x.status) ? 'Cập nhật' : 'Báo hoàn'}</button>` : ''}</li>`;
  function veViec(t, d) {
    const nut = t.status !== 'cho' ? '' : t.kind === 'giao' ? (App.co('don_tao') && d.don.some(x => x.id === t.order_id) ? html`<button type="button" class="nut be" data-lam="cap-nhat-don" data-id="${t.order_id}">${App.meta.don_ngoai ? 'Xem đơn' : 'Cập nhật đơn'}</button>` : '')
      : t.kind === 'su_co' || !lienHeDuoc(d) ? '' : html`<button type="button" class="nut-icon" data-lam="doi-lich" data-id="${t.id}" title="Dời ngày" aria-label="Dời ngày: ${t.title}">${icon('lich')}</button><button type="button" class="nut be" data-lam="ghi" data-id="${t.id}">Ghi kết quả</button>`;
    return html`<li><div class="hs-gian"><b>${t.title}</b>${hanViec(t)}</div>${nut}</li>`;
  }
  const veSuCo = s => html`<li><div class="hs-gian"><b>${s.product}</b> <span class="tt ${s.severity === 'Nhẹ' ? 'chu-y' : 'xau'}">Mức ${thuong(s.severity)}</span>${s.status === 'Đang xử lý' ? '' : html` <span class="tt tot">Đã xử lý</span>`}
    <p class="xuong">${s.description}</p>${s.resolution ? html`<p class="xuong hs-xu-ly"><b>Cách xử lý:</b> ${s.resolution}</p>` : ''}
    <small class="mo">Xảy ra ${fmt.ngay(s.occurred)}${s.lot ? `, lô ${s.lot}` : ''}${s.user_name ? `, ${s.user_name} báo` : ''}${s.assignee_name ? `, ${s.assignee_name} xử lý` : ''}</small></div></li>`;

  /* ---------- Thao tác ---------- */
  function ganSuKien(S) {
    const { dlg } = S;
    const sau = () => { S.doi = true; return S.dlg.open ? tai(S) : App.lamMoi(); };
    const dong = () => { S.doi = false; dlg.dong(); };
    /* Khách kèm việc, đủ trường như /api/viec */
    const viecDay = t => { const c = S.d.khach; return { ...c, c_status: c.status, ...t, owner_name: App.tenNV(t.owner_id) }; };
    const viecSo = b => S.d.viec.find(x => x.id === +b.dataset.id);
    const lam = {
      tai: () => tai(S),
      menu: b => App.menu(b, cacThaoTac(S)),
      chep: () => chep(S.d.khach.phone, 'Đã chép số điện thoại'),
      nhan: b => App.nhanKhach(b, S.d.khach, S.d.viec.find(v => v.status === 'cho' && v.kind !== 'su_co'), { dong, sau: () => S.lam('ghi'), hoi: S.d.hoi }),
      hen: () => { const t = viecHen(S.d); return t ? App.doiLich(viecDay(t), sau) : lam['them-viec'](); },
      'trang-thai': () => App.doiTrangThai({ ...S.d.khach, so_don: S.d.mua.so_lan }, '', sau),
      goi: () => { const t = viecToiHan(S.d), q = { khach: S.id }; if (t) q.viec = t.id; dong(); App.diToi('tro-ly', q); },
      ghi: async b => {
        const t = b?.dataset.id ? viecSo(b) : viecToiHan(S.d), nhap = $('[name=hs_note]', dlg);
        await App.ghiNhan({ customer: S.d.khach, task: t && viecDay(t), xong: () => { if (nhap) nhap.value = ''; return sau(); } });
        /* Đang ghi nhanh dở thì mang ghi chú sang hộp đầy đủ */
        const h = $$('dialog[open]').pop(), g = h !== dlg && $('[name=note]', h);
        if (g && nhap?.value.trim()) g.value = nhap.value;
      },
      'luu-nhanh': async b => {
        const o = n => $(`[name=${n}]`, dlg), kq = $('[name=hs_kq]:checked', dlg)?.value, ngay = o('hs_ngay').value, gio = o('hs_gio').value;
        const loi = (cau, n) => { o(n).focus(); App.toast(cau, 'loi'); };
        if (!ngay && (gio || kq === 'Khách hẹn gọi lại')) return loi('Chọn ngày hẹn gọi lại', 'hs_ngay');
        if (ngay && ngay < homNay()) return loi('Chọn ngày hẹn từ hôm nay trở đi', 'hs_ngay');
        if (ngay === homNay() && gio && gio <= new Date().toTimeString().slice(0, 5)) return loi('Giờ hẹn đã qua, chọn giờ khác', 'hs_gio');
        const gui = { customer_id: S.id, task_id: viecToiHan(S.d)?.id || null, channel: NHANH.find(x => x[0] === kq)[1], result: kq, note: o('hs_note').value.trim(), next_due: ngay, next_gio: gio };
        let cu = false;
        const ok = await App.lam(b, () => api.post('/api/khach/ghi_nhan', gui).catch(e => { cu = e.ma === 409; throw e; }), 'Đã ghi kết quả');
        if (ok) { o('hs_note').value = ''; await sau(); } else if (cu) await sau(); // việc đã có người xử lý: tải lại, giữ ghi chú
      },
      don: () => App.taoDon(S.d.khach, sau),
      'cho-hang': () => App.choHang(S.d.khach, {}, sau),
      'bo-cho': b => App.boChoHang(S.d.cho_hang.find(w => w.id === +b.dataset.id), sau),
      anh: () => {
        const c = S.d.khach, h = App.modal({
          tieuDe: `Ảnh của ${c.name}`, rong: 'nho hs-form', than: oAnh('anh', c.anh, chuDau(c.name, 'lon', { xung_ho: c.xung_ho })),
          luu: x => guiForm(h, async () => {
            if (x.anh === c.anh) return;
            await api.post('/api/khach/luu', { id: c.id, anh: x.anh, goc: { anh: c.anh } });
            App.toast(x.anh ? 'Đã đổi ảnh' : 'Đã bỏ ảnh'); goiXong(sau);
          }),
        });
      },
      sua: b => App.suaKhach(S.d.khach, sau, b?.dataset.nhom),
      'su-co': () => App.baoSuCo(S.d.khach, sau),
      'xong-su-co': () => App.xongSuCo({ ...suCoMo(S.d), name: S.d.khach.name }, sau),
      'xem-don': b => App.xemDon({ ...S.d.don.find(y => y.id === +b.dataset.id), dnc: S.d.khach.dnc }, sau),
      'cap-nhat-don': b => { const x = S.d.don.find(y => y.id === +b.dataset.id); if (!x) throw new Error('Không tìm thấy đơn của việc này'); return App.capNhatDon({ ...x, name: S.d.khach.name, dnc: S.d.khach.dnc }, sau); },
      'doi-lich': b => App.doiLich(viecDay(viecSo(b)), sau),
      'them-viec': () => {
        const h = App.modal({
          tieuDe: 'Thêm việc', huongDan: 'lich.them', rong: 'nho hs-form', nut: 'Thêm việc', than: html`<div class="luoi mot">${o('Việc cần làm', html`<input name="title" maxlength="200" autocomplete="off">`, { bat: true })}${o('Ngày', oNgay('due', congNgay(homNay(), 1), { min: homNay() }), { bat: true })}${o('Giờ hẹn', html`<input type="time" name="gio">`, { goi: 'Để trống nếu khách không hẹn giờ' })}</div>`,
          luu: x => guiForm(h, async () => {
            if (!x.title) throw new Error('Nhập việc cần làm');
            if (!x.due) throw new Error('Chọn ngày');
            await api.post('/api/viec/them', { customer_id: S.id, ...x }); App.toast('Đã thêm việc'); goiXong(sau);
          }),
        });
      },
      giao: () => {
        const c = S.d.khach, ds = App.meta.users.filter(u => u.id !== c.owner_id && u.active && (u.sale || u.id === App.me.id));
        const h = App.modal({
          tieuDe: `Giao ${c.name}`, rong: 'nho hs-form', nut: 'Giao khách', than: html`<div class="luoi mot"><p class="mo">Đang do ${c.owner_name || 'chưa ai'} phụ trách. Lịch hẹn chuyển theo.</p><div class="hs-nguoi" role="radiogroup" aria-label="Giao cho">${ds.map(u => html`<label class="the-chon"><input type="radio" name="owner_id" value="${u.id}">${ddNV(u.id)}${App.tenRo(u)}</label>`)}</div></div>`,
          luu: x => guiForm(h, async () => {
            if (!x.owner_id) throw new Error('Chọn người nhận');
            await api.post('/api/khach/giao', { ids: [S.id], owner_id: +x.owner_id }); App.toast('Đã đổi người phụ trách'); goiXong(sau);
          }),
        });
      },
      'ghi-chu': async b => {
        const t = $('[name=hs_ghi_chu]', dlg), note = t.value.trim();
        if (!note) return t.focus();
        if (await App.lam(b, () => api.post('/api/khach/ghi_chu', { id: S.id, note }), 'Đã lưu ghi chú')) { t.value = ''; await sau(); }
      },
      'them-ls': b => App.lam(b, async () => { if (await taiLS(S, S.ls.loai, S.ls.trang + 1)) veDongLS(S); }),
      xoa: async () => {
        const c = S.d.khach;
        if (S.d.don.length) return App.toast('Khách đã có đơn hàng nên không xóa được', 'loi');
        if (!await App.hoi(`Xóa ${c.name}?`, { nut: 'Xóa khách', nguy: true, giaiThich: 'Hồ sơ, lịch hẹn và lịch sử của khách sẽ mất hẳn, không lấy lại được.' + (S.d.giu_chat ? ` Hội thoại Page của khách không xóa theo: mỗi tin còn giữ trong CRM tới đủ ${S.d.giu_chat} ngày kể từ lúc nhắn rồi tự xóa.` : '') })) return;
        if (await App.lam(null, () => api.post('/api/khach/xoa', { id: S.id }), 'Đã xóa khách')) { S.doi = true; dlg.dong(); }
      },
    };
    S.lam = async (k, b) => { try { await lam[k](b); } catch (e) { console.error(e); App.toast(e.message, 'loi'); } };
    on(dlg, 'click', '[data-lam]', b => S.lam(b.dataset.lam, b));
    on(dlg, 'click', '[data-tab]', b => {
      S.tab = b.dataset.tab; veTab(S);
      const t = $('.hs-tab', dlg), than = $('.than', dlg);
      $(`[data-tab="${S.tab}"]`, t).scrollIntoView({ block: 'nearest', inline: 'nearest' });
      if (dienThoai() || t.offsetTop <= than.scrollTop) than.scrollTop = $('.hs-noi', dlg).offsetTop - t.offsetHeight - (dienThoai() ? 14 : 0); // về đầu tab mới; điện thoại luôn kéo hàng tab lên để thấy nội dung
    });
    on(dlg, 'click', '[data-loc]', b => App.lam(b, async () => { if (await taiLS(S, b.dataset.loc)) veDongLS(S); }));
    /* Ghi nhanh: chọn kết quả thì hiện ô hẹn và ghi chú */
    const veHen = () => { const v = $('[name=hs_ngay]', dlg).value; $$('[data-hen]', dlg).forEach(b => b.setAttribute('aria-pressed', String(b.dataset.hen === v))); };
    on(dlg, 'change', '[name=hs_kq]', i => { $('.hs-nhanh-them', dlg).hidden = !i.checked; if (i.checked && i.value !== 'Khách hẹn gọi lại') $('[name=hs_note]', dlg).focus({ preventScroll: true }); });
    on(dlg, 'click', '[data-hen]', b => { const n = $('[name=hs_ngay]', dlg); n.value = n.value === b.dataset.hen ? '' : b.dataset.hen; veHen(); });
    on(dlg, 'change', '[name=hs_ngay]', veHen);
    dlg.addEventListener('keydown', e => {
      if (e.key === 'Escape') { const m = $('.menu', dlg); if (m) { e.preventDefault(); e.stopPropagation(); m.hidePopover(); $('header [data-lam=menu]', dlg)?.focus(); } }
      if (e.key === 'Enter' && !e.isComposing && e.target.matches('[data-giu]')) { e.preventDefault(); $('.nut', e.target.parentElement).click(); }
    }, true);
  }

  /* ---------- Thêm / sửa khách ---------- */
  const chonKem = (name, ds, gt, rong, nhan) => chon(name, gt && !ds.includes(gt) ? [...ds, gt] : ds, gt, { rong, nhan });
  const goiY = (name, gt, ds) => html`<input name="${name}" value="${gt}" maxlength="300" list="hs-gy-${name}" autocomplete="off"><datalist id="hs-gy-${name}">${ds.map(x => html`<option value="${x}">`)}</datalist>`;
  const chu = (name, gt) => html`<input name="${name}" value="${gt}" maxlength="300" autocomplete="off">`;
  const vung = (name, gt) => html`<textarea name="${name}" rows="2" maxlength="2000">${gt}</textarea>`;

  /* nhom: mở sẵn phần 'co-ban' | khóa của hoSo.phan() | 'tu-van' | 'cham' khi sửa */
  App.suaKhach = async (khach, xong, nhom = 'co-ban') => {
    let c = khach || {}, cu = false; // cu: hồ sơ đang xem đã bị người khác sửa
    const sua = !!c.id;
    if (sua && !('gioi_thieu' in c && 'trong_kho' in c && !c.o)) { // bản gọn từ danh sách
      try { c = (await api.get('/api/khach/xem', { id: c.id })).khach; } catch (e) { return App.toast(e.message, 'loi'); }
    }
    const m = App.meta, cacPhan = hoSo.phan(), xh = c.xung_ho || 'Chị', chinh = ['Chị', 'Anh'], khac = m.xung_ho.filter(x => !chinh.includes(x));
    const hinh = (ten, x) => chuDau(ten, 'lon', { xung_ho: x }); // hình nam nữ khi chưa có ảnh
    const P = {
      anh: html`<div class="o ca" role="group" aria-label="Ảnh khách"><span>Ảnh khách</span>${oAnh('anh', c.anh, hinh(c.name, xh))}</div>`,
      xung: html`<div class="o" role="group" aria-label="Xưng hô"><span>Xưng hô</span><div class="cac-chon hs-xung">${chinh.map(x => html`<label class="the-chon"><input type="radio" name="xung_ho" value="${x}" ${xh === x ? 'checked' : ''}>${x}</label>`)}${chonKem('xung_khac', khac, chinh.includes(xh) ? '' : xh, 'Khác', 'Xưng hô khác')}</div></div>`,
      ten: o('Tên khách', html`<input name="name" value="${c.name}" maxlength="120" autocomplete="off">`, { bat: true }),
      sdt: o('Số điện thoại', html`<input name="phone" type="tel" inputmode="tel" value="${c.phone}" maxlength="20" autocomplete="off">`, { bat: true }),
      nguon: o('Nguồn', chonKem('source', m.nguon, c.source, 'Chưa rõ')),
      consent: o('Đồng ý liên hệ', html`<select name="consent" ${c.dnc ? 'disabled' : ''}>${GOC_CONSENT.map(x => html`<option ${x === (c.consent || 'Chưa hỏi') ? 'selected' : ''}>${x}</option>`)}</select>`, { goi: c.dnc ? 'Quản lý mở lại bằng cách đổi trạng thái khách' : '' }),
      canh: html`<div class="nhac do ca hs-tuchoi" role="alert" hidden>${icon('canh')}<div>Lưu xong sẽ dừng mọi lịch gọi và chăm sóc của khách. Chỉ quản lý mở lại được.</div></div>${App.oMat(c.lost_reason, true)}`,
      nv: !sua && App.co('khach_giao') ? o('Phụ trách', chon('owner_id', m.users.filter(u => u.active).map(u => [u.id, App.tenRo(u)]), '', { rong: 'Chưa giao' })) : '',
    };
    const coBan = html`${o('Link Facebook', html`<input name="link_fb" type="text" inputmode="url" value="${c.link_fb}" maxlength="300" autocomplete="off" placeholder="Dán địa chỉ trang của khách">`)}${o('Người giới thiệu', chu('gioi_thieu', c.gioi_thieu))}${o('Khu vực', chu('area', c.area))}${o('Tuổi', chu('age', c.age))}${o('Chiến dịch', chu('campaign', c.campaign))}${o('Bài quảng cáo', chu('ad_content', c.ad_content))}${o('Ghi chú', vung('note', c.note), { ca: true })}`;
    /* Ô riêng của dự án, vẽ theo kiểu khai báo. Ô "cung" nằm ngay dưới ô chính; ô có "khi" chỉ hiện khi đúng điều kiện */
    const oKiem = t => {
      const mo = !t.khi || hoSo.hop(t.khi, c), khoa = sua && !mo && t.cho; // dấu hiệu mới thêm khi sửa: lưu trước, xác nhận sau
      return html`<label class="kiem hs-kem" data-khi="${t.khi ? t.khoa : ''}" ${mo ? '' : 'hidden'}><input type="checkbox" name="${t.khoa}" ${mo && c[t.khoa] ? 'checked' : ''} ${khoa ? 'disabled' : ''}><span>${t.nhan || t.ten}${t.giai ? ` (${t.giai})` : ''}${khoa ? html`<small class="mo">${t.cho}</small>` : ''}</span></label>`;
    };
    const veO = t => {
      const ten = t.nhan || t.ten, v = c[t.khoa], kem = hoSo.kem(t.khoa).map(x => x.kieu === 'co' ? oKiem(x) : veO(x));
      if (t.kieu === 'nhieu') return html`<div class="o ca" role="group" aria-label="${ten}"><span>${ten}</span><div class="cac-chon">${hoSo.luaChon(t).map(([k, x]) => html`<label class="the-chon"><input type="checkbox" name="${t.khoa}" data-ds value="${k}" ${v?.includes(k) ? 'checked' : ''}>${x}</label>`)}</div>${kem}</div>`;
      const o1 = {
        chu: () => o(ten, t.goi_y ? goiY(t.khoa, v, t.goi_y) : chu(t.khoa, v)), dai: () => o(ten, vung(t.khoa, v), { ca: true }), chon: () => o(ten, chonKem(t.khoa, t.lua_chon, v, 'Chưa rõ')),
        ngay: () => o(ten, oNgay(t.khoa, v)), so: () => o(ten, html`<input type="number" step="1" name="${t.khoa}" value="${v || ''}" autocomplete="off">`),
        co: () => html`<label class="cong-tac hs-co"><span>${ten}</span><input type="checkbox" role="switch" name="${t.khoa}" ${v ? 'checked' : ''}></label>`,
      }[t.kieu]();
      return kem.length ? html`${o1}<div class="o ca">${kem}</div>` : o1;
    };
    const dangDung = o('Đang dùng sản phẩm gì', chu('current_product', c.current_product));
    const oPhan = (p, i) => html`${p.ds.filter(t => !t.cung).map(veO)}${i ? '' : dangDung}`;
    const tuVan = html`${o('Mong muốn của khách', vung('wish', c.wish), { ca: true })}${cacPhan.length ? '' : dangDung}${o('Ngân sách', chu('budget', c.budget))}${o('Bộ đã tư vấn', goiY('solution', c.solution, [...m.du_an.combo, ...m.san_pham].map(x => x.ten)))}
      ${o('Băn khoăn', goiY('concern', c.concern, m.ly_do))}${o('Lý do chưa mua', goiY('lost_reason', c.lost_reason, m.ly_do))}`;
    const kenh = html`${o('Kênh khách muốn', chonKem('consent_channel', m.kenh, c.consent_channel, 'Chưa rõ'))}${o('Giờ khách muốn', goiY('consent_time', c.consent_time, ['Buổi sáng', 'Buổi trưa', 'Buổi chiều', 'Buổi tối']))}`;
    const muaLai = html`${o('Lượng còn', goiY('remaining', c.remaining, ['Còn nhiều', 'Còn một nửa', 'Sắp hết', 'Đã hết']))}${o('Dự kiến hết', oNgay('runout', c.runout), { goi: 'Tự nhắc hỏi khách trước 7 ngày' })}`;
    const phan = (ten, than, k) => html`<fieldset class="hs-nhom" ${k ? html`data-phan="${k}"` : ''} ${k && k !== nhom ? 'hidden' : ''}><legend>${ten}</legend><div class="luoi">${than}</div></fieldset>`;
    const than = sua
      ? html`<div class="tab hs-phan" role="group" aria-label="Phần cần sửa">${[['co-ban', 'Cơ bản'], ...cacPhan.map(p => [p.khoa, p.ngan]), ['tu-van', 'Tư vấn'], ['cham', 'Chăm sóc']].map(([k, ten]) => html`<button type="button" data-mo-phan="${k}" aria-pressed="${String(k === nhom)}">${ten}</button>`)}</div>
        ${phan('Cơ bản', html`${P.anh}${P.ten}${P.sdt}${P.xung}${P.nguon}${coBan}`, 'co-ban')}${cacPhan.map((p, i) => phan(p.ten, oPhan(p, i), p.khoa))}${phan('Tư vấn', tuVan, 'tu-van')}
        ${phan('Chăm sóc', html`${P.consent}${P.canh}${kenh}${muaLai}`, 'cham')}`
      : html`<div class="luoi">${P.anh}${P.ten}${P.sdt}${P.xung}${P.nv}</div>
        <details class="hs-chitiet"><summary>Thêm chi tiết</summary>${phan('Cơ bản', html`${P.nguon}${coBan}`)}${cacPhan.map((p, i) => phan(p.ten, oPhan(p, i)))}${phan('Tư vấn', tuVan)}${phan('Chăm sóc', html`${P.consent}${P.canh}${kenh}${muaLai}`)}</details>`;

    const moPhan = k => { for (const f of $$('[data-phan]', dlg)) f.hidden = f.dataset.phan !== k; for (const b of $$('[data-mo-phan]', dlg)) b.setAttribute('aria-pressed', String(b.dataset.moPhan === k)); };
    const dlg = App.modal({
      tieuDe: sua ? `Sửa hồ sơ ${c.name}` : 'Thêm khách', rong: 'hs-sua hs-form', nut: sua ? 'Lưu' : 'Thêm khách', than,
      luu: d => guiForm(dlg, async () => {
        const thieu = (k, loi) => { moPhan('co-ban'); $(`[name=${k}]`, dlg).focus(); throw new Error(loi); };
        if (!d.name) thieu('name', 'Nhập tên khách');
        if (d.phone.replace(/\D/g, '').length < 9) thieu('phone', d.phone ? 'Số điện thoại chưa đủ số' : 'Nhập số điện thoại');
        d.xung_ho = d.xung_khac || d.xung_ho; delete d.xung_khac;
        delete d.mat_ly_do; delete d.mat_ghi; let mat = {};
        if (d.consent === 'Từ chối' && c.consent !== 'Từ chối') { if (sua) moPhan('cham'); mat = App.docMat(dlg); }
        const cacO = m.du_an.truong.filter(t => t.khoa in d);
        for (const t of cacO) if (t.kieu === 'co') d[t.khoa] = d[t.khoa] ? 1 : 0; else if (t.kieu === 'so') d[t.khoa] = d[t.khoa] === '' ? 0 : Number(d[t.khoa]);
        for (const t of cacO) if (t.khi && !hoSo.hop(t.khi, d)) delete d[t.khoa];
        if ('owner_id' in d) { if (d.owner_id) d.owner_id = Number(d.owner_id); else delete d.owner_id; }
        if (sua) { // chỉ gửi ô đã sửa, không đè lên phần người khác vừa cập nhật
          const goc = {};
          for (const k of Object.keys(d)) {
            const giong = Array.isArray(d[k]) ? [...d[k]].sort().join() === [...(c[k] || [])].sort().join() : typeof d[k] === 'number' ? d[k] === (c[k] || 0) : d[k] === String(c[k] ?? '').trim().replace(/\r\n/g, '\n');
            if (giong) delete d[k]; else goc[k] = c[k] ?? '';
          }
          if (!Object.keys(d).length) return;
          d.id = c.id; d.goc = goc;
        }
        const kq = await api.post('/api/khach/luu', { ...d, ...mat }).catch(e => { cu ||= e.ma === 409; throw e; });
        cu = false;
        App.toast(sua ? 'Đã lưu hồ sơ' : 'Đã thêm khách');
        /* Thêm từ nút chung thì mở luôn hồ sơ để gọi hoặc ghi kết quả */
        goiXong(xong || (!sua && App.duocVao('khach') ? id => { App.lamMoi(); App.moKhach(id); } : null), kq.id);
      }),
    });
    dlg.addEventListener('close', () => { if (cu && dang?.id === c.id) tai(dang); });
    on(dlg, 'click', '[data-mo-phan]', b => moPhan(b.dataset.moPhan));
    const oKhi = m.du_an.truong.filter(t => t.khi && $(`[data-khi="${t.khoa}"]`, dlg));
    if (oKhi.length) dlg.addEventListener('change', () => { const f = App.form($('form', dlg)); for (const k in f) if (typeof f[k] === 'boolean') f[k] = +f[k]; for (const t of oKhi) $(`[data-khi="${t.khoa}"]`, dlg).hidden = !hoSo.hop(t.khi, f); });
    on(dlg, 'change', '[name=xung_ho]', () => { $('[name=xung_khac]', dlg).value = ''; });
    on(dlg, 'change', '[name=xung_khac]', s => { for (const i of $$('[name=xung_ho]', dlg)) i.checked = !s.value && i.value === 'Chị'; });
    /* Chưa có ảnh: hình mặc định đi theo xưng hô, thay cả bản mẫu dùng khi bấm Bỏ ảnh */
    on(dlg, 'change', '[name=xung_ho], [name=xung_khac], [name=name]', () => {
      const h = $('[data-o-anh]', dlg), f = App.form($('form', dlg)), moi = hinh(f.name, f.xung_khac || f.xung_ho);
      ve($('template', h), moi); if (!f.anh) ve($('[data-xem]', h), moi);
    });
    on(dlg, 'change', '[name=consent]', s => { $('.hs-tuchoi', dlg).hidden = $('[data-mat]', dlg).hidden = !(s.value === 'Từ chối' && c.consent !== 'Từ chối'); });
  };

  /* ---------- Sự cố ---------- */
  App.baoSuCo = (khach, xong) => {
    const dlg = App.modal({
      tieuDe: `${chuSC().bao}: ${khach.name}`, nut: 'Gửi quản lý', rong: 'hs-form',
      than: html`<div class="luoi">
        <div class="nhac vang ca">${icon('canh')}<div><b>${chuSC().dan}</b>${buocNgung()}<small>Gửi xong, các lịch gọi tạm dừng tới khi quản lý xử lý.</small></div></div>
        <div class="o ca" role="radiogroup" data-bo-chon aria-label="Mức độ"><span>Mức độ<b class="bat"> *</b></span><div class="cac-chon">${['Nhẹ', 'Vừa', 'Nặng'].map(x => html`<label class="the-chon"><input type="radio" name="severity" value="${x}">${x}</label>`)}</div></div>
        ${o('Sản phẩm', App.meta.san_pham.length ? chon('product', [...App.meta.san_pham.map(s => s.ten), 'Nhiều sản phẩm'], '', { rong: 'Chọn sản phẩm' }) : chu('product', ''), { bat: true })}
        ${o('Ngày xảy ra', oNgay('occurred', homNay(), { max: homNay() }), { bat: true })}
        ${o(chuSC().hoi, html`<textarea name="description" maxlength="2000" rows="3"></textarea>`, { ca: true, bat: true })}
        ${o('Loại lỗi', chon('loai_loi', [], '', { rong: 'Chọn loại lỗi' }), { bat: true })}
        ${o('Mã lô hoặc đợt nhập', html`<input name="lot" maxlength="100" autocomplete="off" list="hs-lo"><datalist id="hs-lo"></datalist>`, { goi: chuSC().so_lo ? 'In trên bao bì, để trống nếu chưa có' : 'Ghi mã lô, hoặc ngày hàng về nếu biết' })}</div>`,
      luu: d => guiForm(dlg, async () => {
        if (!d.severity) throw new Error('Chọn mức độ');
        if (!d.product) throw new Error('Chọn sản phẩm');
        if (!d.loai_loi) throw new Error('Chọn loại lỗi');
        if (!d.occurred || d.occurred > homNay()) throw new Error('Ngày xảy ra chưa đúng');
        if (!d.description) throw new Error(`Điền ô "${chuSC().hoi}"`);
        await api.post('/api/su_co/tao', { customer_id: khach.id, ...d });
        App.toast('Đã chuyển quản lý xử lý'); goiXong(xong);
      }),
    });
    /* Loại lỗi, và các lô đã ghi cho sản phẩm vừa chọn để khỏi gõ mỗi người một kiểu */
    const goiY = async () => { const d = await api.get('/api/su_co/lo', { product: $('[name=product]', dlg).value }).catch(e => App.toast(e.message, 'loi')); if (!d) return;
      const l = $('[name=loai_loi]', dlg); if (l.options.length < 2) l.append(...d.loai.map(x => new Option(x, x)));
      ve($('#hs-lo', dlg), d.ds.map(x => html`<option value="${x.lo}">${x.chu}</option>`)); };
    goiY(); on(dlg, 'change', '[name=product]', goiY);
  };

  App.xongSuCo = (sc, xong) => {
    if (!App.co('su_co_xong')) return App.toast('Bạn chưa có quyền kết thúc sự cố', 'loi');
    const dlg = App.modal({
      tieuDe: `Kết thúc sự cố${sc.name ? `: ${sc.name}` : ''}`, rong: 'nho', nut: 'Đã xử lý xong',
      than: html`<div class="luoi mot"><p><b>${sc.product}, mức ${String(sc.severity || '').toLowerCase()}, ${fmt.ngay(sc.occurred)}</b><br><span class="xuong">${sc.description}</span></p>${gomDan()}
        ${o('Đã xử lý thế nào', html`<textarea name="resolution" rows="4" maxlength="2000"></textarea>`, { bat: true, goi: 'Lưu xong, lịch chăm sóc còn hạn sẽ chạy lại' })}</div>`,
      luu: d => guiForm(dlg, async () => {
        if (!d.resolution) throw new Error('Ghi cách đã xử lý');
        await api.post('/api/su_co/xong', { id: sc.id, resolution: d.resolution });
        App.toast('Đã kết thúc sự cố'); goiXong(xong);
      }),
    });
  };
})();
