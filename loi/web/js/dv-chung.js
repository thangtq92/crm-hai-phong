'use strict';
/* Dự án Dịch vụ: phần dùng chung của các màn. Dv.bang(ds) bảng hạng mục, Dv.gan(el) gắn nút, Dv.mo(id) ngăn chi tiết, Dv.sua(h?) thêm hoặc sửa.
   Nút nào hiện do máy chủ quyết (h.nut), màn không tự đoán quyền. */
const Dv = (() => {
  const khach = () => App.meta.du_an.dich_vu.khach || 'Khách';
  const TT = () => ['Đang làm', 'Chờ Hải Phong duyệt', `Chờ ${khach()} duyệt`, 'Xong'];
  const NUT = { giao: ['Giao người', 'nguoi'], gui: ['Gửi duyệt', 'len'], duyet: ['Duyệt', 'xong'], tra: ['Trả sửa', 'lui'], khach_duyet: ['Khách đã duyệt', 'xong'], khach_tra: ['Khách yêu cầu sửa', 'lui'], mo_lai: ['Mở lại', 'lap'] };
  const CHINH = ['gui', 'duyet', 'khach_duyet'];
  const nhan = h => html`<span class="dv-tt ${h.chua ? 'chua' : 't' + h.tt}">${h.chua ? 'Chưa bắt đầu' : TT()[h.tt]}</span>`;
  /* Tiến độ tính theo bước duyệt đã qua, không ước phần trăm: làm, Hải Phong duyệt, khách duyệt, xong */
  const tienDo = h => { const n = h.khach_duyet ? 4 : 3, qua = h.tt === 3 ? n : h.chua ? 0 : h.tt + 1; return html`<span class="dv-td t${h.tt}" role="img" aria-label="${h.tt === 3 ? 'Đã xong' : `Bước ${qua} trên ${n}`}">${Array.from({ length: n }, (_, i) => html`<i class="${i < qua ? 'co' : ''}"></i>`)}</span><small class="mo so">${h.tt === 3 ? 'Xong' : h.muc ? `Việc con ${h.muc_xong}/${h.muc}` : h.chua ? 'Chưa làm' : `Bước ${qua}/${n}`}</small>`; };
  const khachLam = h => h.ben === 'khach';
  /* Khách giữ bao lâu: tính từ lúc Hải Phong duyệt xong chuyển sang; quá hạn trả lời thì ghi thêm quá mấy ngày */
  const khachGiu = h => { const giu = h.tt === 2 && h.duyet_luc ? soNgay(h.duyet_luc.slice(0, 10), homNay()) : 0, qua = soNgay(h.tt === 2 ? h.khach_han : h.han, homNay()); return `${giu > 0 ? `Khách đang giữ ${giu} ngày, quá` : 'Khách quá'} hạn ${qua} ngày`; };
  const hanKhach = h => h.khach_tre ? html`<small class="dv-tra">${khachGiu(h)}</small>` : h.tt === 2 && h.khach_han ? html`<small class="mo">Khách trả lời trước ${fmt.ngay(h.khach_han).slice(0, 5)}</small>` : '';
  /* Việc còn mở thì không gọi là trễ: ô Trễ hạn đếm theo hạn đang đặt. Việc xong rồi thì ghi số ngày trễ so với hạn gốc */
  const treGoc = h => !h.han_goc || !h.tre_ngay ? '' : h.tt === 3 ? html`<small class="qua-han">Trễ ${h.tre_ngay} ngày so với hạn gốc</small>` : html`<small class="${h.tre ? 'qua-han' : 'mo'}">Quá hạn gốc ${h.tre_ngay} ngày${h.han ? `, hạn mới ${fmt.ngay(h.han).slice(0, 5)}` : ''}</small>`;
  const hanGoc = h => h.han_goc ? html`<small class="mo">Hạn gốc ${fmt.ngay(h.han_goc).slice(0, 5)}, đã lùi ${h.lui} lần</small>` : '';
  /* n ngày làm việc sau ngày s, bỏ thứ Bảy, Chủ nhật; giống dv_ht.lam_viec */
  const lamViec = (s, n) => { while (n) { s = congNgay(s, 1); if (new Date(s).getUTCDay() % 6) n--; } return s; };
  const han = h => !h.han ? html`<span class="mo">Chưa có hạn</span>` : h.tt === 3 ? fmt.ngay(h.han) : html`<span class="${h.tre ? 'qua-han' : ''}">${fmt.ngay(h.han)}<small>${hanChu(h.han)}</small></span>`;
  const lam = h => khachLam(h) ? html`<span class="dv-ben">${h.lam_ngoai || khach()}<small><em class="dv-uu kh-lam">Phía khách</em></small></span>` : h.lam_id ? DvCung.ten(h) : h.ai ? DvAi.lam(h) : h.lam_ngoai ? html`<span>${h.lam_ngoai}<small class="mo">Ngoài công ty</small></span>` : html`<span class="dv-chua">Chưa giao</span>`;
  /* Dấu nhỏ cạnh tên: mức gấp, đang vướng, chờ việc khác, việc cần làm đã tích */
  const UU = ['Bình thường', 'Quan trọng', 'Gấp'];
  const dau = (h, gon) => html`${h.chia ? html`<em class="dv-uu kh-thay" title="Khách thấy hạng mục này ở cổng đối tác">${icon('hai_ben')}Khách thấy</em>` : ''}${khachLam(h) && !gon ? html`<em class="dv-uu kh-lam">Phía khách làm</em>` : ''}${h.uu && !gon ? html`<em class="dv-uu u${h.uu}">${UU[h.uu]}</em>` : ''}${h.hoan && h.tt === 0 ? html`<em class="dv-uu cho" title="${h.hoan}">Đang hoãn</em>` : ''}${h.vuong && h.tt === 0 ? html`<em class="dv-uu vuong" title="${h.vuong}">Đang vướng</em>` : ''}${h.cho_viec ? html`<em class="dv-uu cho" title="Chờ xong: ${h.truoc_ten}">Chờ việc khác</em>` : ''}${h.muc && !gon ? html`<em class="dv-muc so ${h.muc_xong === h.muc ? 'du' : ''}" title="Việc cần làm đã xong">${icon('viec')}${h.muc_xong}/${h.muc}</em>` : ''}`;
  const nutViec = (h, ds = h.nut) => ds.filter(v => NUT[v]).map(v => html`<button type="button" class="nut ${CHINH.includes(v) ? 'chinh' : v === 'giao' ? 'giao' : ''}" data-dv-viec="${v}" data-id="${h.id}">${NUT[v][0]}</button>`);
  /* chon: tập mã đang tích để giao nhiều hạng mục một lần; không truyền thì không có cột tích */
  /* nhom: [{id, ten, tong, xong, tre, gap}] thì gom dòng theo giai đoạn, bấm tên giai đoạn để thu gọn */
  const bang = (ds, chon, nhom, theoGd = true) => html`<table class="dv-bang dv-bang-kh ${chon ? 'co-chon' : ''}"><thead><tr>${chon ? html`<th class="dv-chon"><label><input type="checkbox" data-chon-het aria-label="Chọn cả trang" ${ds.every(h => chon.has(h.id)) ? 'checked' : ''}></label></th>` : ''}<th>Hạng mục</th><th>${nhom && theoGd ? 'Loại' : 'Giai đoạn, loại'}</th><th>Người làm</th><th>Ưu tiên</th><th>Tiến độ</th><th>Hạn</th><th><span class="an-chu">Thao tác</span></th></tr></thead>${nhom ? nhom.map(g => html`<tbody class="dv-nhom ${g.gap ? 'gap' : ''}"><tr class="dv-nhom-dau"><td colspan="${chon ? 8 : 7}"><button type="button" data-gap="${g.id}" aria-expanded="${String(!g.gap)}">${icon('xuong')}<b>${g.ten}</b><span class="dv-thanh"><i style="width:${g.tong ? Math.round(g.xong / g.tong * 100) : 0}%"></i></span><small class="so">${g.xong}/${g.tong} xong</small>${g.chua ? html`<small class="so">${g.chua} chưa bắt đầu</small>` : ''}${g.tre ? html`<small class="so qua-han">${g.tre} trễ</small>` : ''}</button></td></tr>${ds.filter(h => h.gk === g.id).map(h => dong(h, chon, theoGd))}</tbody>`) : html`<tbody>${ds.map(h => dong(h, chon))}</tbody>`}</table>`;
  const dong = (h, chon, gom) => html`<tr data-dv-mo="${h.id}">
    ${chon ? html`<td class="dv-chon"><label><input type="checkbox" data-chon-hm="${h.id}" aria-label="Chọn ${h.ten}" ${chon.has(h.id) ? 'checked' : ''}></label></td>` : ''}<td class="dau-the"><button type="button" class="dv-ten">${h.ten}</button><span class="dv-dau">${dau(h, true)}</span>${h.cd ? html`<small class="mo">Chiến dịch: ${h.cd}</small>` : ''}${h.tt === 0 && h.tra ? html`<small class="dv-tra">Cần sửa: ${h.tra}</small>` : ''}${h.tt === 0 && h.vuong ? html`<small class="dv-tra">Vướng: ${h.vuong}</small>` : ''}</td>
    <td data-nhan="${gom ? 'Loại' : 'Giai đoạn, loại'}" class="${(gom ? h.nhom : h.gd || h.nhom) ? '' : 'bo-dd'}">${gom ? h.nhom || html`<span class="mo">Chưa xếp</span>` : html`${h.gd || html`<span class="mo">Chưa xếp</span>`}${h.nhom ? html`<small class="mo">${h.nhom}</small>` : ''}`}</td><td data-nhan="Người làm">${lam(h)}</td><td data-nhan="Ưu tiên" class="${h.uu ? '' : 'bo-dd'}">${h.uu ? html`<em class="dv-uu u${h.uu}">${UU[h.uu]}</em>` : html`<span class="mo">Thường</span>`}</td><td data-nhan="Tiến độ">${nhan(h)}${hanKhach(h) || tienDo(h)}</td><td data-nhan="Hạn">${han(h)}${h.han_goc && h.tt < 3 ? html`<small class="mo" title="Đã lùi ${h.lui} lần">Hạn gốc ${fmt.ngay(h.han_goc).slice(0, 5)}</small>` : ''}</td>
    <td class="dv-nut ${h.nut.some(v => NUT[v]) ? '' : 'bo-dd'}"><div>${nutViec(h, h.nut.filter(v => v !== 'mo_lai'))}</div></td></tr>`;
  /* Lưu bị báo người khác vừa sửa (409): nạp lại màn phía sau, hộp và chữ đang gõ để nguyên. Đóng rồi mở lại hộp thì thấy bản mới, lưu được */
  const khiLech = async (goi, tai = () => App.lamMoi()) => { try { return await goi; } catch (e) { if (e.ma === 409) try { await tai(); } catch { /* giữ câu báo gốc */ } throw e; } };
  const xong = () => App.lamMoi(), maMoi = () => crypto.randomUUID?.() || Date.now().toString(36) + Math.random().toString(36).slice(2); /* mạng chậm bấm lại: máy chủ nhận ra cùng mã thì không ghi hai lần */

  /* Một bước duyệt. Bước cần chữ thì hỏi trong hộp, bước Duyệt phía Hải Phong hỏi lại một câu */
  const buoc = async (h, viec, sau = xong) => {
    const gui = f => api.post('/api/dv/hm/buoc', { id: h.id, viec, ...f });
    const oLink = (ten, goi) => o(ten, html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${viec === 'gui' ? h.link || '' : ''}">`, { goi });
    const oChu = (ten, them = {}) => o(ten, html`<textarea name="nd" rows="3" maxlength="2000"></textarea>`, them);
    if (viec === 'giao') return DvXem.loat([h.id], [h], sau);
    if (viec === 'duyet' && !DvKq.cuoi(h)) return DvKq.duyetCap(h, gui, sau);
    if (viec === 'duyet' && h.khach_duyet) return App.modal({ tieuDe: `Duyệt và gửi ${khach()} duyệt`, rong: 'nho', nut: 'Duyệt, chuyển sang khách', than: html`<div class="luoi mot"><p class="mo">${h.ten}</p>${DvAi.oKhach(h)}${o('Hạn khách trả lời', oNgay('khach_han', h.khach_han >= homNay() ? h.khach_han : lamViec(homNay(), 2), { min: homNay() }), { bat: true, goi: 'Đặt sẵn 2 ngày làm việc, chưa trừ ngày lễ. Quá hạn thì tính là khách chậm, không tự coi là đồng ý' })}
      ${h.chia ? html`<p class="nhac">${icon('hai_ben')}<span>Khách thấy hạng mục này ở cổng đối tác và trả lời được ở đó.</span></p>` : html`<p class="nhac vang">${icon('canh')}<span>Hạng mục chưa cho khách xem. Bạn tự gửi khách, rồi ghi lại kết quả ở đây.</span></p>`}</div>`,
      luu: async f => { if (!f.khach_han) throw new Error('Chọn hạn khách trả lời'); await gui(f); App.toast(`Đã duyệt, chờ khách trả lời trước ${fmt.ngay(f.khach_han)}`); await sau(); } });
    if (viec === 'duyet') {
      if (await App.hoi(`Duyệt "${h.ten}"?`, { nut: 'Duyệt', giaiThich: `${DvAi.nhacKhach(h)} `.trimStart() + (khachLam(h) ? 'Phần khách làm đã đạt, duyệt xong là hoàn thành.' : 'Hạng mục này không cần khách duyệt, duyệt xong là hoàn thành.') })) await App.lam(null, async () => { await gui({}); await sau(); }, 'Đã duyệt');
      return;
    }
    const than = { gui: () => html`${h.cho_viec ? html`<p class="nhac vang">${icon('canh')}<span><b>${h.truoc_ten}</b> phải xong trước mà chưa xong. Vẫn gửi thì lịch sử ghi lại.</span></p>` : ''}${oLink('Link kết quả', 'Người duyệt mở link này để xem')}${DvKq.oNop()}${oChu('Ghi chú cho người duyệt')}`,
      khach_duyet: () => html`${o(`Người duyệt phía ${khach()}`, html`<input name="khach_ten" maxlength="80" autocomplete="off" value="${h.dt_duyet_ten || ''}">`, { bat: true })}${o('Ngày khách duyệt', oNgay('khach_ngay', homNay(), { max: homNay() }), { bat: true })}${oLink('Bằng chứng', 'Link email, tin nhắn hoặc biên bản. Không có link thì ghi rõ ở ô dưới')}${oChu('Khách xác nhận thế nào')}`,
    }[viec] || (() => oChu({ tra: 'Cần sửa gì', khach_tra: `${khach()} yêu cầu sửa gì`, mo_lai: 'Vì sao mở lại' }[viec], { bat: true, goi: 'Người làm sẽ thấy lời này ở việc của họ' }));
    App.modal({ tieuDe: NUT[viec][0], rong: 'nho', nut: { gui: h.cho_viec ? 'Vẫn gửi duyệt' : 'Gửi duyệt', khach_duyet: 'Ghi khách đã duyệt', mo_lai: 'Mở lại' }[viec] || 'Trả về cho người làm',
      than: html`<div class="luoi mot"><p class="mo">${h.ten}</p>${than()}</div>`,
      mo: d => viec === 'gui' && DvKq.ganNop(d),
      luu: async (f, d) => { await gui(viec === 'gui' ? { ...f, ket_qua: DvKq.lay(d), ...(h.cho_viec ? { van_gui: true } : {}) } : f); App.toast(viec === 'gui' ? 'Đã gửi duyệt' : 'Đã lưu'); await sau(); } });
  };

  const buocHinh = h => html`<ol class="dv-buoc">${[h.chua ? 'Chưa bắt đầu' : 'Đang làm', 'Hải Phong duyệt', ...(h.khach_duyet ? [`${khach()} duyệt`] : []), 'Xong'].map((t, i, a) => { const vt = h.tt === 3 ? a.length - 1 : h.tt; return html`<li class="${i < vt || h.tt === 3 ? 'qua' : i === vt ? 'nay' : ''}"><i>${i < vt || h.tt === 3 ? icon('xong') : i + 1}</i><span>${t}</span></li>`; })}</ol>`;
  /* Trao đổi: trả lời nằm ngay dưới dòng gốc, cũ trước mới sau. Dòng gốc đã cuộn khỏi 100 dòng gần nhất thì câu trả lời đứng riêng */
  const dongLs = (h, b, con = []) => html`<li class="${b.chung ? 'kh-chung' : ''}">${b.user_id ? ddNV(b.user_id) : html`<i class="o-icon ${b.dt_id ? 'tim' : 'xam'}">${icon(b.dt_id ? 'khach' : 'nguoi')}</i>`}<div><p><b>${b.user_id ? App.tenNV(b.user_id) : b.dt_ten || 'Hệ thống'}</b> ${b.viec}${b.chung ? html`<em class="dv-uu kh-thay">${icon('hai_ben')}Khách thấy</em>` : ''}<small class="mo">${fmt.gio(b.luc)}</small></p>${b.nd ? html`<p class="xuong">${b.nd}</p>` : ''}${b.link ? html`<a href="${b.link}" target="_blank" rel="noopener noreferrer">Mở link kèm theo</a>` : ''}${b.tra_id ? '' : html`${con.length ? html`<ul class="dv-ls dv-ls-con">${con.map(c => dongLs(h, c))}</ul>` : ''}<button type="button" class="dv-tra-loi" data-tra="${b.id}">Trả lời</button>`}</div></li>`;
  const lichSu = h => { const co = new Set(h.lich_su.map(b => b.id)), cua = {}; for (const b of h.lich_su) if (co.has(b.tra_id)) (cua[b.tra_id] ||= []).unshift(b); return html`<ul class="dv-ls">${h.lich_su.filter(b => !co.has(b.tra_id)).map(b => dongLs(h, b, cua[b.id]))}</ul>`; };
  const chiTiet = h => html`${buocHinh(h)}
    ${khachLam(h) || h.chia ? html`<p class="dv-nhan-ct">${khachLam(h) ? html`<em class="dv-uu kh-lam">Phía khách làm</em>` : ''}${h.chia ? html`<em class="dv-uu kh-thay">${icon('hai_ben')}Khách thấy</em>` : ''}</p>` : ''}
    ${h.khach_tre ? html`<p class="nhac vang">${icon('dong_ho')}<span><b>${khachGiu(h)}</b>${h.tt === 2 && h.dt_duyet_ten ? `. Người cần trả lời: ${h.dt_duyet_ten}` : ''}</span></p>` : ''}
    ${h.tt === 0 && h.tra ? html`<p class="nhac vang">${icon('canh')}<span><b>${h.tra_kh ? 'Khách yêu cầu sửa' : 'Cần sửa'}:</b> ${h.tra}</span></p>` : ''}
    ${h.vuong && h.tt === 0 ? html`<p class="nhac vang">${icon('canh')}<span><b>Đang vướng:</b> ${h.vuong} <small class="mo">${fmt.gio(h.vuong_luc)}</small>${h.nho?.length ? html`<br>Nhờ gỡ: ${h.nho.map(i => App.tenNV(i)).join(', ')}` : ''}</span></p>` : ''}${h.cho_viec ? html`<p class="nhac">${icon('dong_ho')}<span>Chờ xong: <b>${h.truoc_ten}</b></span></p>` : ''}
    ${h.hoan && h.tt === 0 ? html`<p class="nhac">${icon('dong_ho')}<span><b>Đang hoãn, làm lại ngày ${h.han ? fmt.ngay(h.han) : 'chưa đặt'}:</b> ${h.hoan}</span></p>` : ''}
    ${h.ap_id ? html`<p class="nhac">${icon('bang_mau')}<span>${h.ap_dat ? 'Ấn phẩm đã được duyệt Đạt ở Xưởng. Hạng mục này duyệt nốt ở đây. Bị trả lại thì sửa rồi gửi lại ở đây, hoặc đặt đơn mới.' : 'Việc này đi theo đơn ở Xưởng ấn phẩm. Xem sản phẩm và duyệt ở đó.'}</span></p>` : ''}<div class="dv-viec">${h.ap_id && App.duocVao('an-pham') ? html`<a class="nut chinh" href="#an-pham?id=${h.ap_id}">${icon('dich')}Mở ấn phẩm</a>` : ''}${nutViec(h)}${h.nut.includes('hoan') ? html`<button type="button" class="nut" data-dv-hoan>${icon('dong_ho')}${h.hoan ? 'Làm tiếp' : 'Hoãn'}</button>` : ''}${h.nut.includes('vuong') ? html`<button type="button" class="nut" data-dv-vuong>${icon(h.vuong ? 'xong' : 'canh')}${h.vuong ? 'Đã gỡ vướng' : 'Báo vướng'}</button>` : ''}${h.nut.includes('sua') && h.han ? html`<button type="button" class="nut" data-dv-lap>${icon('lap')}Lặp lại</button>` : ''}${App.duocVao('skill') ? html`<button type="button" class="nut" data-dv-lenh>${icon('nao')}Soạn lệnh AI</button>` : ''}${h.nut.includes('sua') ? html`<button type="button" class="nut" data-dv-sua>${icon('sua')}Sửa</button>` : ''}${h.nut.includes('bo') ? html`<button type="button" class="nut-icon" data-dv-bo aria-label="Bỏ hạng mục" title="Bỏ hạng mục">${icon('xoa')}</button>` : ''}</div>
    <dl class="dv-tin"><div><dt>Người làm</dt><dd>${h.cung.length ? DvCung.day(h) : lam(h)}</dd></div><div><dt>Hạn</dt><dd>${han(h)}${hanGoc(h)}${treGoc(h)}</dd></div>${h.tt === 2 && h.khach_han ? html`<div><dt>Hạn khách trả lời</dt><dd class="${h.khach_tre ? 'qua-han' : ''}">${fmt.ngay(h.khach_han)}</dd></div>` : ''}${h.khach_duyet && (h.khach_lan || h.tt === 2) ? html`<div><dt>Vòng khách yêu cầu sửa</dt><dd class="so">${h.khach_lan} trên ${h.so_vong}${h.khach_lan > h.so_vong ? html`<small class="dv-tra">Quá số vòng trong phạm vi</small>` : ''}</dd></div>` : ''}${h.ho_tro.length ? html`<div><dt>Người hỗ trợ</dt><dd>${h.ho_tro.map(i => App.tenNV(i)).join(', ')}</dd></div>` : ''}${h.dt_cung?.length ? html`<div><dt>Phía khách cùng tham gia</dt><dd>${Mk.khach(h.dt_cung)}</dd></div>` : ''}${h.gs ? html`<div><dt>Người giám sát</dt><dd>${App.tenNV(h.gs)}</dd></div>` : ''}${h.tren.length ? html`<div class="dv-tren"><dt>Thuộc việc</dt><dd>${h.tren.map((c, i) => html`${i ? ' / ' : ''}<button type="button" class="dv-ten" data-dv-toi="${c.id}">${c.ten}</button>`)}</dd></div>` : ''}${h.dt_duyet_ten ? html`<div><dt>Người duyệt phía khách</dt><dd>${h.dt_duyet_ten}</dd></div>` : ''}${h.dk ? html`<div><dt>Điều khoản hợp đồng</dt><dd><a href="#hop-dong?dk=${h.dk.id}">${[h.dk.so, h.dk.ten].filter(Boolean).join(' ')}</a></dd></div>` : ''}${DvKq.nhieuCap(h) ? '' : html`<div><dt>${khachLam(h) ? 'Người theo dõi phía mình' : 'Người duyệt Hải Phong'}</dt><dd>${h.duyet_id ? App.tenNV(h.duyet_id) : 'Ai có quyền duyệt cũng được'}</dd></div>`}<div><dt>Giai đoạn</dt><dd>${h.gd || 'Chưa xếp'}</dd></div>${h.cd ? html`<div><dt>Chiến dịch</dt><dd>${App.duocVao('chien-dich') ? html`<a href="#chien-dich?mo=${h.cd_id}">${h.cd}</a>` : h.cd}</dd></div>` : ''}<div><dt>Ưu tiên</dt><dd>${UU[h.uu]}</dd></div>${h.gio ? html`<div><dt>Dự tính</dt><dd class="so">${fmt.so(h.gio)} giờ</dd></div>` : ''}
      <div><dt>Mã CRM</dt><dd class="so">${h.id}</dd></div>${h.nhom ? html`<div><dt>Loại</dt><dd>${h.nhom}</dd></div>` : ''}${h.khach_ten ? html`<div><dt>${khach()} duyệt</dt><dd>${h.khach_ten}, ${fmt.ngay(h.khach_ngay)}</dd></div>` : ''}</dl>
    ${h.ds_muc.length || h.nut.includes('muc') ? html`<h3>Việc cần làm ${h.ds_muc.length ? html`<small class="mo so">${h.ds_muc.filter(m => m.xong).length}/${h.ds_muc.length} xong</small>` : ''}</h3><ul class="dv-ds-muc">${h.ds_muc.map(m => html`<li><label><input type="checkbox" data-muc="${m.id}" ${m.xong ? 'checked' : ''} ${h.nut.includes('muc') ? '' : 'disabled'}><span>${m.ten}</span></label>${h.nut.includes('muc') ? html`<button type="button" class="nut-icon" data-muc-bo="${m.id}" aria-label="Bỏ ${m.ten}">${icon('dong')}</button>` : ''}</li>`)}</ul>${h.nut.includes('muc') ? html`<div class="dv-ghi" data-muc-them><input maxlength="200" autocomplete="off" placeholder="Thêm một việc cần làm" aria-label="Thêm một việc cần làm"><button type="button" class="nut">Thêm</button></div>` : ''}` : ''}
    ${h.con.length || h.nut.includes('sua') && h.them_con ? html`<h3>Việc con ${h.con.length ? html`<small class="mo so">${h.con.filter(c => c.tt === 3).length}/${h.con.length} xong</small>` : ''}</h3>${h.con.length ? html`<ul class="dv-gon">${h.con.map(c => html`<li data-dv-toi="${c.id}" class="dv-bac${Math.min(c.bac, 4)}"><div><button type="button" class="dv-ten">${c.ten}</button><small class="mo">${[DvCung.chu(c), c.han && fmt.ngay(c.han)].filter(Boolean).join(', ')}</small></div><span class="dv-tt t${c.tt}">${TT()[c.tt]}</span></li>`)}</ul>` : ''}${h.nut.includes('sua') && h.them_con ? html`<button type="button" class="nut" data-dv-con>${icon('them')}Thêm việc con</button>` : ''}` : ''}
    ${DvAi.khoi(h)}${DvKq.capDuyet(h)}${DvKq.ketQua(h)}${DvKq.nhanXet(h)}
    ${h.link && !h.ket_qua.some(k => k.nd === h.link) ? html`<a class="nut dv-link" href="${h.link}" target="_blank" rel="noopener noreferrer">${icon('ra')}Mở kết quả</a>` : ''}
    ${h.mo_ta ? html`<h3>Mô tả</h3><p class="xuong">${h.mo_ta}</p>` : ''}${h.xong_khi ? html`<h3>Xong khi</h3><p class="xuong">${h.xong_khi}</p>` : ''}
    <h3>Trao đổi, lịch sử</h3><div class="dv-ghi" data-ghi-chu><input name="nd" maxlength="2000" autocomplete="off" placeholder="Ghi chú nội bộ, khách không thấy" aria-label="Lời nhắn"><button type="button" class="nut" data-dv-ghi>Ghi</button></div>${h.nhan_khach ? html`<label class="cong-tac dv-chung-khach"><input type="checkbox" data-dv-chung><span>Khách cùng thấy</span></label>` : ''}
    ${h.lich_su.length ? '' : html`<p class="mo">Chưa có thay đổi nào.</p>`}${lichSu(h)}`;

  const mo = async id => {
    let h; try { h = await api.get('/api/dv/hm/mot', { id }); } catch (e) { return App.toast(e.message, 'loi'); }
    const d = App.modal({ tieuDe: h.ten, keo: true, than: html`<div class="dv-ct"></div>` }), noi = $('.dv-ct', d);
    const lai = async em => { h = await api.get('/api/dv/hm/mot', { id }); $('h2', d).textContent = h.ten; ve(noi, chiTiet(h)); if (em !== true) App.lamMoi(); };
    ve(noi, chiTiet(h));
    on(d, 'click', '[data-dv-viec]', b => buoc(h, b.dataset.dvViec, lai));
    on(d, 'click', '[data-dv-sua]', () => sua(h, lai)); DvAi.gan(d, () => h, lai);
    on(d, 'click', '[data-dv-nx]', () => DvKq.suaNx(h, lai));
    on(d, 'click', '[data-dv-toi]', b => { d.dong(); mo(+b.dataset.dvToi); });
    on(d, 'click', '[data-dv-con]', () => sua(null, lai, { cha_id: h.id, cha: h, gd_id: h.gd_id, nhom: h.nhom }));
    on(d, 'click', '[data-dv-hoan]', b => h.hoan ? goi(b, 'hoan', { tiep: true }, 'Đã làm tiếp') : App.modal({ tieuDe: 'Hoãn hạng mục', rong: 'nho', nut: 'Hoãn', than: html`<div class="luoi mot">${o('Vì sao hoãn', html`<textarea name="nd" rows="3" maxlength="300"></textarea>`, { bat: true })}${o('Ngày làm lại', oNgay('han', '', { min: congNgay(homNay(), 1) }), { bat: true, goi: 'Ngày này thành hạn mới, hạn gốc vẫn được giữ. Dừng hẳn thì bỏ hạng mục' })}</div>`,
      luu: async f => { await api.post('/api/dv/hm/hoan', { id: h.id, ...f }); App.toast('Đã hoãn'); await lai(); } }));
    on(d, 'click', '[data-dv-lenh]', () => App.soanLenh(h));
    on(d, 'click', '.dv-tin a', () => d.dong());
    on(d, 'change', '[data-dv-chung]', c => { const i = $('[data-ghi-chu] input', d), b = $('[data-dv-ghi]', d); i.placeholder = c.checked ? 'Nhắn cho khách, khách sẽ đọc được' : 'Ghi chú nội bộ, khách không thấy'; b.textContent = c.checked ? 'Gửi khách' : 'Ghi'; b.classList.toggle('chinh', c.checked); $('[data-ghi-chu]', d).classList.toggle('kh-chung', c.checked); i.focus(); });
    on(d, 'click', '[data-dv-bo]', async b => { if (await App.hoi(`Bỏ "${h.ten}"?`, { nut: 'Bỏ hạng mục', nguy: true, giaiThich: 'Hạng mục không còn trong kế hoạch, phiếu giao việc đi kèm cũng đóng lại. Nhật ký vẫn giữ.' })) await App.lam(b, async () => { await api.post('/api/dv/hm/bo', { id: h.id }); d.dong(); await App.lamMoi(); }, 'Đã bỏ hạng mục'); });
    const goi = (nut, duong, b, chu) => App.lam(nut, async () => { await api.post('/api/dv/hm/' + duong, { id: h.id, ...b }); await lai(); }, chu);
    on(d, 'click', '[data-dv-vuong]', b => h.vuong ? goi(b, 'vuong', { nd: '' }, 'Đã gỡ vướng') : App.modal({ tieuDe: 'Báo vướng', rong: 'nho', nut: 'Báo vướng', than: html`<div class="luoi mot">${o('Đang vướng gì, cần ai giúp', html`<textarea name="nd" rows="3" maxlength="500"></textarea>`, { bat: true })}<fieldset class="mk-chon"><legend>Báo cho ai</legend>${App.meta.users.filter(u => u.active && u.id !== App.me.id).map(u => html`<label><input type="checkbox" name="nho" data-ds value="${u.id}"><span>${u.name}</span></label>`)}</fieldset><p class="mo">Người được chọn nhận chuông và mở được hạng mục này. Người lập kế hoạch luôn được báo.</p>${o('Đề xuất giải pháp', html`<textarea name="giai_phap" rows="3" maxlength="500"></textarea>`, { goi: 'Không bắt buộc. Ghi thì lưu luôn vào Khó khăn, Giải pháp của hạng mục' })}</div>`,
      luu: async f => { await api.post('/api/dv/hm/vuong', { id: h.id, nd: f.nd, giai_phap: f.giai_phap, nho: (f.nho || []).map(Number) }); App.toast('Đã báo vướng'); await lai(); } }));
    on(d, 'click', '[data-dv-lap]', () => App.modal({ tieuDe: 'Lặp lại hạng mục', rong: 'nho', nut: 'Tạo các kỳ sau', than: html`<div class="luoi mot"><p class="mo">Tạo sẵn các kỳ sau, cùng người làm, cùng việc cần làm. Hạn tính tiếp từ ${fmt.ngay(h.han)}.</p>${o('Lặp theo', chon('cach', [['tuan', 'Mỗi tuần'], ['thang', 'Mỗi tháng']], 'thang'))}${o('Số kỳ tạo thêm', html`<input name="so" type="number" inputmode="numeric" min="1" max="12" value="3">`)}</div>`,
      luu: async f => { const r = await api.post('/api/dv/hm/lap', { id: h.id, cach: f.cach, so: +f.so }); App.toast(`Đã tạo ${r.so} hạng mục`); App.lamMoi(); } }));
    on(d, 'change', '[data-muc]', c => goi(c, 'muc', { muc: +c.dataset.muc, xong: c.checked }));
    on(d, 'click', '[data-muc-bo]', b => goi(b, 'muc', { muc: +b.dataset.mucBo, bo: true }));
    const themMuc = async () => { const t = $('[data-muc-them] input', d).value.trim(); if (t) { await goi($('[data-muc-them] button', d), 'muc', { them: [t] }); $('[data-muc-them] input', d)?.focus(); } };
    on(d, 'click', '[data-muc-them] button', themMuc);
    on(d, 'keydown', '[data-muc-them] input', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); themMuc(); } });
    /* Ngăn kéo đã là một biểu mẫu nên ô ghi chú không lồng biểu mẫu thứ hai */
    const ghi = () => { const chung = !!$('[data-dv-chung]', d)?.checked; return App.lam($('[data-dv-ghi]', d), async () => { await api.post('/api/dv/hm/loi', { id: h.id, nd: $('[data-ghi-chu] input', d).value.trim(), ...(chung ? { chung } : {}) }); await lai(); }, chung ? 'Đã gửi, khách thấy được' : 'Đã ghi'); };
    on(d, 'click', '[data-dv-ghi]', ghi);
    on(d, 'click', '[data-tra]', b => {
      const g = h.lich_su.find(x => x.id === +b.dataset.tra), khachDoc = !!(g.chung && h.nhan_khach), cu = $('.dv-ghi[data-tra-o]', d); if (cu) { cu.previousElementSibling.hidden = false; cu.remove(); }
      b.insertAdjacentHTML('afterend', String(html`<div class="dv-ghi ${khachDoc ? 'kh-chung' : ''}" data-tra-o="${g.id}"><input maxlength="2000" autocomplete="off" placeholder="${khachDoc ? 'Trả lời khách, khách sẽ đọc được' : 'Trả lời, chỉ nội bộ thấy'}" aria-label="Trả lời"><button type="button" class="nut ${khachDoc ? 'chinh' : ''}">${khachDoc ? 'Gửi khách' : 'Trả lời'}</button></div>`)); b.hidden = true;
      const hop = b.nextElementSibling, i = $('input', hop), gui = () => { const nd = i.value.trim(); if (nd) return App.lam($('button', hop), async () => { await api.post('/api/dv/hm/loi', { id: h.id, nd, tra_id: g.id, ...(khachDoc ? { chung: true } : {}) }); await lai(); }, 'Đã trả lời'); };
      $('button', hop).onclick = gui; i.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); gui(); } if (e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); hop.remove(); b.hidden = false; b.focus(); } }; i.focus();
    });
    on(d, 'keydown', '[data-ghi-chu] input', (i, e) => { if (e.key === 'Enter') { e.preventDefault(); ghi(); } });
  };

  const sua = async (h = null, sau = xong, dat = {}) => {
    let c; try { [c, h] = await Promise.all([api.get('/api/dv/chon'), h && h.mo_ta === undefined ? api.get('/api/dv/hm/mot', { id: h.id }) : h, DvAi.nap()]); } catch (e) { return App.toast(e.message, 'loi'); } /* dòng ở danh sách không có mô tả: tải đủ rồi mới sửa, kẻo lưu là mất */
    if (h && h.truoc_id && h.truoc_ten && !c.mo.some(m => m.id === h.truoc_id)) c.mo.unshift({ id: h.truoc_id, ten: h.truoc_ten });
    if (h?.dk && !c.dk.some(m => m.id === h.dk_id)) c.dk.unshift(h.dk);
    if (h && h.cd_id && h.cd && !c.cd.some(m => m.id === h.cd_id)) c.cd.unshift({ id: h.cd_id, ten: h.cd });
    let docCung; const maGui = maMoi(), x = h || { khach_duyet: 1, lam_ngoai: App.meta.du_an.dich_vu.doi_lam, ...dat }, nhom = [...new Set([...c.danh_muc, ...c.nhom])];
    const nguoi = App.meta.users.filter(u => u.active || DvCung.la(x, u.id)), duyet = nguoi.filter(u => c.nguoi_duyet.includes(u.id) || [x.duyet_id, x.duyet2_id, x.duyet3_id].includes(u.id));
    const cha = c.cha.filter(m => m.id !== x.id); if (x.cha && !cha.some(m => m.id === x.cha.id)) cha.unshift(x.cha);
    const chiaDuoc = App.co('dt_moi'), nguoiK = (viec, cu, ten) => { const ds = c.dt.filter(p => p[viec] || p.id === cu); if (cu && !ds.some(p => p.id === cu)) ds.unshift({ id: cu, ten }); return ds.map(p => [p.id, p.chuc ? `${p.ten}, ${p.chuc}` : p.ten]); };
    const tomTat = [khachLam(x) ? 'Phía khách làm' : 'Hải Phong làm', x.chia ? 'khách thấy' : 'chỉ nội bộ', x.dk ? `điều khoản ${x.dk.so || x.dk.ten}` : ''].filter(Boolean).join(', ');
    const haiBen = !chiaDuoc && !c.dk.length ? '' : html`<details class="dv-hai-ben ca" ${khachLam(x) || x.chia || x.dk_id ? 'open' : ''}><summary>${icon('hai_ben')}<b>Hai bên</b><span class="mo">${tomTat}</span>${icon('xuong')}</summary><div class="luoi">
      ${chiaDuoc ? html`<fieldset class="dv-chon-ben ca"><legend>Bên làm</legend>${[['hp', 'Hải Phong'], ['khach', `Phía ${khach()}`]].map(([k, t]) => html`<label><input type="radio" name="ben" value="${k}" ${(x.ben || 'hp') === k ? 'checked' : ''}><span>${t}</span></label>`)}</fieldset>
        ${c.dt.length ? html`${o('Người làm phía khách', chon('dt_lam', nguoiK('lam', x.dt_lam, x.dt_lam_ten), x.dt_lam || '', { rong: 'Chưa rõ ai' }))}${o('Người duyệt phía khách', chon('dt_duyet', nguoiK('duyet', x.dt_duyet, x.dt_duyet_ten), x.dt_duyet || '', { rong: 'Chưa rõ ai' }))}` : html`<p class="nhac ca">${icon('nguoi')}<span>Chưa có người phía khách nào. <a href="#phoi-hop?tab=nguoi">Sang màn Phối hợp để thêm</a></span></p>`}
        ${c.dt.length || x.dt_cung?.length ? html`<div class="dv-ds-khach ca">${Mk.chipKhach('dt_cung', 'Phía khách cùng tham gia', c.dt, x.dt_cung)}</div>` : ''}
        <label class="cong-tac ca"><input type="checkbox" name="chia" ${x.chia ? 'checked' : ''}><span>Cho khách xem<small class="mo" data-chia-chu></small></span></label>` : ''}
      ${c.dk.length ? o('Điều khoản hợp đồng', chon('dk_id', c.dk.map(k => [k.id, [k.so, k.ten].filter(Boolean).join(' ')]), x.dk_id || '', { rong: 'Không gắn điều khoản nào' }), { ca: true }) : ''}</div></details>`;
    App.modal({ tieuDe: h ? 'Sửa hạng mục' : 'Thêm hạng mục', nut: h ? 'Lưu' : 'Thêm hạng mục',
      than: html`<div class="luoi">${o('Tên hạng mục', html`<input name="ten" maxlength="160" autocomplete="off" value="${x.ten || ''}">`, { ca: true, bat: true })}
        ${o('Giai đoạn', chon('gd_id', c.gd.map(g => [g.id, g.ten]), x.gd_id || '', { rong: 'Chưa xếp' }))}${o('Loại', html`<input name="nhom" maxlength="40" list="dv-nhom" autocomplete="off" value="${x.nhom || ''}"><datalist id="dv-nhom">${nhom.map(n => html`<option value="${n}"></option>`)}</datalist>`, { goi: 'Chọn hoặc gõ loại mới' })}
        ${DvCung.o(x, nguoi)}
        ${o('Tên đội ngoài', html`<input name="lam_ngoai" maxlength="60" autocomplete="off" value="${x.ai ? '' : x.lam_ngoai || ''}">`)}
        ${o('Người duyệt Hải Phong', chon('duyet_id', duyet.map(u => [u.id, u.name]), x.duyet_id || '', { rong: 'Ai có quyền duyệt cũng được' }))}
        ${[2, 3].map(n => o(`Người duyệt cấp ${n}`, chon(`duyet${n}_id`, duyet.map(u => [u.id, u.name]), x[`duyet${n}_id`] || '', { rong: 'Không có' }), { goi: n === 2 ? 'Có cấp 2 thì cấp 1 duyệt xong mới tới lượt' : '' }))}
        ${DvKq.oThem(x, duyet)}
        ${o('Người giám sát', chon('gs', nguoi.map(u => [u.id, u.name]), x.gs || '', { rong: 'Không có' }))}${o('Việc cha', chon('cha_id', cha.map(m => [m.id, '– '.repeat((m.bac || 1) - 1) + m.ten]), x.cha_id || '', { rong: 'Đứng riêng' }))}
        <details class="dv-hai-ben ca" ${(x.ho_tro || []).length ? 'open' : ''}><summary>${icon('nguoi')}<b>Người hỗ trợ</b><span class="mo">${(x.ho_tro || []).map(i => App.tenNV(i)).join(', ') || 'Chưa có'}</span>${icon('xuong')}</summary><fieldset class="mk-chon"><legend class="an-chu">Người hỗ trợ</legend>${nguoi.map(u => html`<label><input type="checkbox" name="ho_tro" data-ds value="${u.id}" ${(x.ho_tro || []).includes(u.id) ? 'checked' : ''}><span>${u.name}</span></label>`)}</fieldset></details>
        ${haiBen}
        ${o('Bắt đầu', oNgay('tu', x.tu))}${o('Hạn', oNgay('han', x.han))}
        ${h?.han && h.tt < 3 ? html`${o('Vì sao lùi hạn', html`<input name="ly_do_han" maxlength="300" autocomplete="off">`, { ca: true, bat: true, goi: `Hạn gốc ${fmt.ngay(h.han_goc || h.han)} vẫn được giữ và hiện ở chi tiết hạng mục` })}` : ''}
        ${o('Ưu tiên', chon('uu', UU.map((t, i) => [i, t]), x.uu || 0))}${o('Giờ dự tính', html`<input name="gio" inputmode="decimal" maxlength="6" autocomplete="off" value="${x.gio || ''}">`, { goi: 'Để thấy ai đang quá tải. Không rõ thì bỏ trống' })}
        ${o('Làm sau khi xong', chon('truoc_id', c.mo.filter(m => m.id !== x.id).map(m => [m.id, m.ten]), x.truoc_id || '', { rong: 'Không phải chờ việc nào' }), { ca: true })}
        ${c.cd.length ? o('Chiến dịch', chon('cd_id', c.cd.map(m => [m.id, m.ten]), x.cd_id || '', { rong: 'Không thuộc chiến dịch nào' }), { ca: true }) : ''}
        <label class="kiem ca"><input type="checkbox" name="khach_duyet" ${x.khach_duyet ? 'checked' : ''}><span>Cần ${khach()} duyệt trước khi tính là xong</span></label>
        ${o('Mô tả', html`<textarea name="mo_ta" rows="3" maxlength="4000">${x.mo_ta || ''}</textarea>`, { ca: true })}${o('Xong khi', html`<textarea name="xong_khi" rows="2" maxlength="1000">${x.xong_khi || ''}</textarea>`, { ca: true, goi: 'Điều kiện kiểm được bằng có hoặc không' })}
        ${o('Link tài liệu', html`<input name="link" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://" value="${x.link || ''}">`, { ca: true })}</div>`,
      mo: d => {
        const oCua = n => $(`[name=${n}]`, d)?.closest('.o'), an = (n, a) => { const e = oCua(n); if (e) e.hidden = a; };
        const xem = () => {
          const kh = chiaDuoc ? $('[name=ben]:checked', d).value === 'khach' : khachLam(x), chia = $('[name=chia]', d);
          an('lam', kh); an('lam_ngoai', kh || $('[name=lam]', d).value !== 'ngoai'); an('dt_lam', !kh); an('dt_duyet', kh); an('duyet3_id', !$('[name=duyet2_id]', d).value && !$('[name=duyet3_id]', d).value);
          DvKq.ganThem(d); $('[data-dong-khoi]', d).hidden = kh;
          $('span', oCua('duyet_id')).textContent = kh ? 'Người theo dõi phía mình' : 'Người duyệt Hải Phong';
          $('[name=khach_duyet]', d).closest('label').hidden = kh;
          if (chia) { if (kh) chia.checked = true; $('[data-chia-chu]', d).textContent = kh ? 'Việc khách làm thì khách phải thấy' : chia.checked ? 'Khách thấy tên, hạn, link kết quả ở cổng đối tác' : 'Chỉ nội bộ thấy'; }
          const l = oCua('ly_do_han'), hanMoi = $('[name=han]', d).value; if (l) l.hidden = !!hanMoi && hanMoi <= h.han;
        };
        docCung = DvCung.gan(d, x, xem); on(d, 'change', '[name=duyet_id], [name=duyet2_id], [name=duyet3_id], [name=ben], [name=chia], [name=han]', xem); on(d, 'click', '.dv-hai-ben a', () => d.dong());
      },
      luu: async (f, d) => {
        if (!f.ten) { $('[name=ten]', d).focus(); throw new Error('Nhập tên hạng mục'); }
        const kh = chiaDuoc ? f.ben === 'khach' : khachLam(x);
        if ($('[name=ly_do_han]', d)?.closest('.o').hidden === false) { if ((f.ly_do_han || '').length < 5) { $('[name=ly_do_han]', d).focus(); throw new Error('Ghi lý do lùi hạn, ít nhất 5 chữ cái'); } } else delete f.ly_do_han;
        if (kh) Object.assign(f, { lam: '', khach_duyet: false }, chiaDuoc ? { chia: true, dt_duyet: '' } : {}); else if (chiaDuoc) f.dt_lam = '';
        if (f.lam === 'ngoai' && !f.lam_ngoai) { $('[name=lam_ngoai]', d).focus(); throw new Error('Nhập tên đội làm'); }
        const { lam: ai, ai: nsAi, ...g } = f; g.ho_tro = (f.ho_tro || []).map(Number); g.cung = kh ? [] : docCung(); g.dong = kh ? [] : DvKq.docThem(d); g.mot_ky = f.mot_ky === '1';
        const giaoAi = ai === 'ai' && nsAi !== h?.ai, r = await api.post('/api/dv/hm', { ...g, ...(giaoAi ? { ai: nsAi } : {}), ...(h ? { id: h.id, updated: h.updated, v: h.v } : { ma_gui: maGui }), lam_id: ['ngoai', 'ai'].includes(ai) ? '' : ai, lam_ngoai: ai === 'ngoai' ? f.lam_ngoai : ai === 'ai' && h?.ai ? h.lam_ngoai : '' });
        if (r.ai) DvAi.bao(r.ai); else App.toast(h ? 'Đã lưu' : 'Đã thêm hạng mục'); await sau();
      } });
  };

  /* Gắn một lần cho cả màn. tim(id) trả hạng mục đang hiện */
  const gan = (el, tim) => {
    on(el, 'click', '[data-dv-viec]', (b, e) => { e.stopPropagation(); buoc(tim(+b.dataset.id), b.dataset.dvViec); });
    on(el, 'click', '[data-dv-mo]', (r, e) => { if (!e.target.closest('[data-dv-viec], a, .dv-chon')) mo(+r.dataset.dvMo); });
  };
  return { khach, TT, UU, nhan, han, hanKhach, hanGoc, khachGiu, khachLam, lam, dau, bang, buoc, mo, sua, gan, nutViec, maMoi, khiLech };
})();
App.moHangMuc = Dv.mo;
