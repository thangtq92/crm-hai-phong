'use strict';
/* Bảng công của quản lý: hôm nay ai vắng, ai trễ; lưới tháng; sửa công; chốt công. Số công lấy nguyên từ máy chủ, không tự tính */
(() => {
  /* Nhóm người trong ngày: [tên, màu, icon] */
  const NHOM = { dang: ['Đang làm', 'tot', 'gio'], chua: ['Chưa bắt đầu', 'vang', 'gio'], tre: ['Đi trễ', 'cam', 'canh'], thieu: ['Thiếu giờ', 'vang', 'sua'], vang: ['Vắng', 'do', 'dong'], nghi: ['Nghỉ có đơn', 'xanh', 'lich'] };
  const CHU_GIAI = [['x', 'Đủ công', 'du'], ['T', 'Trễ, về sớm', 'tre'], ['?', 'Thiếu giờ', 'thieu'], ['!', 'Chưa bắt đầu', 'chua'], ['V', 'Vắng', 'vang'], ['P', 'Nghỉ phép', 'don'], ['CĐ', 'Chế độ', 'don'], ['KL', 'Không lương', 'don'], ['N', 'Làm ngoài', 'ngoai'], ['L', 'Ngày lễ', 'le'], ['', 'Ngày nghỉ', 'nghi']];
  const THU = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'], thu = d => new Date(d + 'T00:00').getDay();
  const ic = t => ['gio', 'dong_ho'].includes(t) ? new An('<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M12 7.5V12l3 2"/></svg>') : icon(t);
  const HUT = .5; /* thiếu từ nửa công trở lên, khớp ns_bang_loc.HUT */
  const LY_DO = ['Quên bấm', 'Đi gặp khách', 'Lỗi mạng'];
  const di = (q, them) => App.diToi('bang-cong', NS.sach({ ...q, trang: '', ...them }));
  const gioDen = k => k.vao && k.ra ? `${k.vao} đến ${k.ra}` : k.vao ? `vào ${k.vao}, chưa có giờ ra` : k.ra ? `ra ${k.ra}, chưa có giờ vào` : '';
  const som = k => k.som ? `Về sớm ${NS.phut(k.som)}` : k.som_phep ? `Về sớm ${NS.phut(k.som_phep)}, có đơn` : '';
  const muon = k => k.muon ? `Trễ ${NS.phut(k.muon)}` : k.muon_phep ? `Trễ ${NS.phut(k.muon_phep)}, có đơn` : '';
  const tenDon = r => [NS.DON[r.loai] + (r.buoi ? ' ' + NS.BUOI[r.buoi].toLowerCase() : ''), r.phut && NS.phut(r.phut), r.gio_vao && 'vào ' + r.gio_vao, r.gio_ra && 'ra ' + r.gio_ra].filter(Boolean).join(', ');

  /* Nhãn một ngày, nói rõ hơn NS.TT ở các trường hợp nửa ngày */
  const nhan = (k, nhom, cham = 1) => NS.nhan(k.dang_dung ? ['Tạm dừng', 'chu-y'] : nhom === 'mien' || (!cham && !k.vao && ['nua', 'du'].includes(k.tt)) ? ['Không cần chấm', 'dung'] : k.tt !== 'nua' ? NS.TT[k.tt] : k.vang ? ['Vắng nửa ngày', 'xau']
    : k.phep || k.che_do || k.khong_luong ? ['Nghỉ nửa ngày', 'moi'] : k.hieu?.includes('N') ? NS.TT.ngoai : NS.TT.nua);
  const lop = k => k.tt === 'nua' ? k.vang ? 'vang' : /P|CĐ|KL/.test(k.hieu) ? 'don' : 'ngoai' : { le: 'le', nghi: 'nghi', sau: 'sau', nghi_don: 'don', thieu: 'thieu', vang: 'vang', chua: 'chua', ngoai: 'ngoai' }[k.tt] || (k.muon || k.som ? 'tre' : k.tt === 'dang' ? 'dang' : 'du');
  const kyHieu = k => k.tt === 'chua' ? '!' : k.hieu === 'x' && (k.muon || k.som) ? 'T' : k.hieu || (k.tt === 'dang' ? '•' : '');
  /* Người không phải chấm công: trong ngày hôm nay máy chủ còn để "một phần ngày", trên lịch hiện như đang làm */
  const okL = (n, k) => k && !n.cham && !k.vao && k.tt === 'nua' && k.hieu === 'N' ? { ...k, tt: 'dang', hieu: 'x' } : k;
  const moTa = (d, k) => [thuNgay(d), NS.TT[k.tt][0], gioDen(k), k.muon && `trễ ${NS.phut(k.muon)}`, k.som && `về sớm ${NS.phut(k.som)}`, k.dd_lo && 'trượt điểm danh'].filter(Boolean).join(', ');

  /* ---------- Một ngày của một người: xem mọi lần chấm và sửa giờ ---------- */
  const hopO = async (nv, ngay, xong) => {
    const r = await api.get('/tt/api/ns/bang/o', { nv, ngay }), k = r.kq;
    const dong = c => {
      if (c.loai === 'bo') return html`<li><b class="so">${c.luc.slice(11, 16)}</b><div>Bỏ giờ của ngày này<small>${c.boi || 'Quản lý'}: ${c.ly_do} (${fmt.gio(c.tao)})</small></div></li>`;
      const ai = c.nguon === 'tay' ? `${c.boi || 'Quản lý'} sửa` : c.nguon === 'don' ? `Theo đơn, ${c.boi || 'quản lý'} duyệt` : ['Tự bấm', c.may, c.vp ? '' : 'ngoài văn phòng'].filter(Boolean).join(', ');
      return html`<li class="${c.bo ? 'nb-bo' : ''}"><b class="so">${c.luc.slice(11, 16)}</b><div>${c.loai === 'vao' ? 'Bắt đầu' : 'Kết thúc'}${c.luc.slice(0, 10) !== ngay ? ' (sang hôm sau)' : ''}${c.bo ? html` <span class="nho-chu">đã thay</span>` : ''}<small>${ai}${c.ly_do ? `: ${c.ly_do}` : ''}${c.nguon === 'web' ? '' : ` (${fmt.gio(c.tao)})`}</small></div></li>`;
    };
    const cho = r.don.filter(x => x.trang_thai === 'cho');
    const d = App.modal({
      tieuDe: r.nv.ten, keo: true, rong: 'nb-keo', nut: 'Lưu giờ công',
      than: html`<div class="nb-dau"><b>${thuNgay(ngay)}</b>${nhan(k, '', r.nv.cham)}</div>
        <p class="mo">${[r.ca ? `Ca ${r.ca.vao} đến ${r.ca.ra}` : 'Ngày nghỉ theo lịch ca', gioDen(k) && (k.vao && k.ra ? `chấm ${gioDen(k)}` : gioDen(k)), k.lam && `làm ${NS.phut(k.lam)}`].filter(Boolean).join(', ')}</p>
        ${muon(k) || som(k) ? html`<p class="nb-tre">${[muon(k), som(k)].filter(Boolean).join('. ')}</p>` : ''}
        ${r.don.length ? html`<h3 class="nb-h3">Đơn</h3><ul class="nb-ds">${r.don.map(x => html`<li><div>${tenDon(x)}<small>${[x.tu !== x.den && ky.chu(x.tu, x.den), x.ly_do, x.tra_loi && `Trả lời: ${x.tra_loi}`].filter(Boolean).join('. ')}</small></div>${NS.nhan(NS.TTD[x.trang_thai])}</li>`)}</ul>
          ${cho.length && r.duyet ? html`<button type="button" class="nut be tt-tren" data-duyet>Mở đơn chờ duyệt</button>` : ''}` : ''}
        <h3 class="nb-h3">Các lần chấm</h3>${r.cham.length ? html`<ul class="nb-ds nb-cham">${r.cham.map(dong)}</ul>` : html`<p class="mo">Chưa có lần chấm nào.</p>`}
        ${r.dung.length ? html`<h3 class="nb-h3">Tạm dừng${k.dung ? ` ${NS.phut(k.dung)}` : ''}</h3><ul class="nb-ds">${r.dung.map(x => html`<li><div class="so">${x.tu.slice(11, 16)} đến ${x.den ? x.den.slice(11, 16) : k.ra ? k.ra : k.dang_dung ? 'bây giờ' : 'không rõ'}</div></li>`)}</ul>` : ''}
        ${r.sua ? html`<h3 class="nb-h3">Sửa giờ công</h3>${cho.some(x => x.loai === 'sua_cong') ? html`<p class="nhac vang tt-duoi">Người này đã gửi đơn bổ sung giờ. Duyệt đơn là giờ tự cập nhật, không cần sửa tay.</p>` : ''}
          <div class="luoi nb-gio">${o('Giờ vào', html`<input type="time" name="vao" value="${k.vao}">`)}${o('Giờ ra', html`<input type="time" name="ra" value="${k.ra}">`)}
          <div class="ca">${o('Lý do', html`<input name="ly_do" maxlength="300" autocomplete="off" placeholder="Ghi ngắn gọn">`, { bat: true })}<div class="nhom-nut nb-nhanh">${LY_DO.map(t => html`<button type="button" class="nut be" data-ly="${t}">${t}</button>`)}</div></div></div>
          <p class="mo nho-chu tt-tren">Giờ cũ vẫn được giữ lại, có ghi ai sửa và lúc nào.</p>
          ${k.vao || k.ra ? html`<button type="button" class="nut be tt-tren" data-bo-gio>Bỏ giờ của ngày này</button>` : ''}` : html`<p class="nhac tt-tren">${icon(/chốt/.test(r.vi_sao) ? 'khoa' : 'canh')}<span>${r.vi_sao}</span></p>`}`,
      luu: r.sua ? async f => { await api.post('/tt/api/ns/bang/sua', { nv, ngay, ...f, moc: r.moc }); App.toast('Đã sửa giờ công'); setTimeout(xong); } : undefined,
    });
    on(d, 'click', '[data-ly]', b => { const i = $('[name=ly_do]', d); i.value = b.dataset.ly; i.dispatchEvent(new Event('input', { bubbles: true })); });
    on(d, 'click', '[data-bo-gio]', () => App.modal({ tieuDe: 'Bỏ giờ của ngày này?', rong: 'nho', nut: 'Bỏ giờ', than: html`<p class="mo">Dùng khi bấm Bắt đầu nhầm. Ngày này trở lại như chưa chấm: ngày làm thì thành vắng, trừ khi có đơn. Giờ đã bấm vẫn được giữ lại để xem.</p><div class="tt-tren">${o('Lý do', html`<input name="ly_do" maxlength="300" autocomplete="off" placeholder="Ví dụ: bấm nhầm vào ngày nghỉ">`, { bat: true })}</div>`,
      luu: async f => { await api.post('/tt/api/ns/bang/sua', { nv, ngay, bo_gio: true, ly_do: f.ly_do, moc: r.moc }); App.toast('Đã bỏ giờ của ngày này'); d.dong(); setTimeout(xong); } }));
    on(d, 'click', '[data-duyet]', () => { d.dong(); App.diToi('don-tu', { tab: 'duyet' }); });
  };
  const moO = (nv, ngay, xong) => hopO(+nv, ngay, xong).catch(e => App.toast(e.message, 'loi'));

  /* ---------- Lịch tháng của một người ---------- */
  const hopNguoi = async (nv, thang, ids = []) => {
    let doi = false;
    const lay = async t => { const D = await api.get('/tt/api/ns/bang/thang', { nv, thang: t }); return D; };
    const than = D => {
      const r = D.ds[0], t = r?.tong, dau = (thu(D.cac_ngay[0]) + 6) % 7;
      const so = r ? [['Hưởng lương', NS.cong(t.luong)], ['Công chuẩn trong thời gian làm việc', NS.cong(r.chuan)], ['Thiếu công', r.hut >= HUT && D.thang <= D.nay.slice(0, 7) && NS.cong(r.hut), 'do'], ['Công làm', NS.cong(t.cong)], ['Vắng', t.vang && NS.cong(t.vang), 'do'], ['Thiếu giờ', t.thieu && `${t.thieu} ngày`, 'vang'], ['Trễ', t.lan_muon && `${t.lan_muon} lần, ${NS.phut(t.muon)}`, 'vang'], ['Về sớm', t.lan_som && `${t.lan_som} lần, ${NS.phut(t.som)}`, 'vang'],
        ['Nghỉ phép', t.phep && NS.cong(t.phep)], ['Nghỉ chế độ', t.che_do && NS.cong(t.che_do)], ['Không lương', t.khong_luong && NS.cong(t.khong_luong)], ['Làm thêm', t.them && NS.phut(t.them)], [`${D.chot ? 'Phép còn lúc chốt' : 'Phép còn'}${r.phep_nam !== +D.nay.slice(0, 4) ? ` (năm ${r.phep_nam})` : ''}`, r.phep && NS.cong(r.phep.con)], [`Phép còn hiện nay (năm ${r.phep_nay?.nam})`, r.phep_nay && NS.cong(r.phep_nay.con)]].filter(x => x[1]) : [];
      const xau = r ? D.cac_ngay.filter(d => d < D.nay && r.ngay[d] && ['thieu', 'vang', 'tre'].includes(lop(r.ngay[d]))) : [], i = ids.indexOf(nv);
      return html`${ids.length > 1 && i >= 0 ? html`<div class="nb-doi"><button type="button" class="nut be" data-nguoi-toi="${ids[i - 1] || ''}" ${i ? '' : 'disabled'}>${icon('trai')}Người trước</button><span class="so mo">${i + 1}/${ids.length}</span><button type="button" class="nut be" data-nguoi-toi="${ids[i + 1] || ''}" ${i < ids.length - 1 ? '' : 'disabled'}>Người sau${icon('phai')}</button></div>` : ''}${NS.thanhThang(D.thang, D.chot ? html`<span class="tt tot">Đã chốt</span>` : '')}${r ? html`<dl class="nb-so">${so.map(([n, v, m]) => html`<div class="${m || ''}"><dt>${n}</dt><dd class="so">${v}</dd></div>`)}</dl>
        ${xau.length ? html`<div class="nb-xau"><b>Ngày cần xem</b>${xau.map(d => html`<button type="button" class="nb-${lop(r.ngay[d])}" data-ngay="${d}"><span class="so">${THU[thu(d)]} ${fmt.ngayNgan(d)}</span> ${chuO(r.ngay[d])}</button>`)}</div>` : ''}
        <div class="nb-lich">${[1, 2, 3, 4, 5, 6, 0].map(i => html`<b>${THU[i]}</b>`)}${Array.from({ length: dau }, () => html`<i></i>`)}${D.cac_ngay.map(d => { const k = okL(r.nv, r.ngay[d]); return k ? html`<button type="button" class="nb-${lop(k)} ${k.dd_lo ? 'nx-dau' : ''} ${d === D.nay ? 'nay' : ''}" data-ngay="${d}" title="${moTa(d, k)}" aria-label="${moTa(d, k)}"><span class="so">${+d.slice(8)}</span><b>${kyHieu(k)}</b><small class="so">${k.vao || k.ra ? html`${k.vao || '?'}<br>${k.ra || (d < D.nay ? '?' : '')}` : ''}</small></button>` : html`<i class="so">${+d.slice(8)}</i>`; })}</div>
        <p class="mo nho-chu tt-tren">Bấm vào một ngày để xem các lần chấm${D.chot ? '' : ' hoặc sửa giờ'}.</p>` : trong('Tháng này người đó chưa làm việc')}`;
    };
    let D = await lay(thang);
    const n = D.ds[0]?.nv, d = App.modal({ tieuDe: n?.ten || 'Bảng công', keo: true, rong: 'nb-keo', than: html`<div data-lich>${than(D)}</div>` }), khoi = $('[data-lich]', d);
    const lai = async t => { try { D = await App.nap(khoi, () => lay(t)); ve(khoi, than(D)); } catch (e) { App.toast(e.message, 'loi'); } };
    NS.ganThang(d, lai);
    on(d, 'click', '[data-nguoi-toi]', async b => { const cu = nv; nv = +b.dataset.nguoiToi; await lai(D.thang); if (D.ds[0] && D.ds[0].nv.id !== nv) nv = cu; $('header h2', d).textContent = D.ds[0]?.nv.ten || 'Bảng công'; $('.than', d).scrollTop = 0; });
    on(d, 'click', '[data-ngay]', b => moO(nv, b.dataset.ngay, () => { doi = true; lai(D.thang); }));
    d.addEventListener('close', () => { if (doi) App.lamMoi(); });
  };
  const moNguoi = (nv, t, ds) => hopNguoi(+nv, t, ds?.map(r => r.nv.id)).catch(e => App.toast(e.message, 'loi'));

  /* ---------- Chốt công ---------- */
  const hopChot = async t => {
    const r = await api.get('/tt/api/ns/bang/truoc-chot', { thang: t }), con = r.so.don + r.so.thieu;
    const ds = (tieu, so, dong) => so ? html`<h3 class="nb-h3">${tieu} ${dem(so)}</h3><ul class="nb-ds nb-viec">${dong}</ul>` : '';
    const ngayO = x => html`<li><button type="button" data-viec="${x.nv}:${x.ngay}"><div><b>${x.ten}</b><small>${thuNgay(x.ngay)}${x.vao || x.ra ? `, ${gioDen(x)}` : ''}</small></div>${icon('phai')}</button></li>`;
    const d = App.modal({
      tieuDe: `Chốt công ${NS.chuThang(t).toLowerCase()}`, nut: 'Chốt công', huy: 'Để sau',
      than: html`<p><b>${r.nguoi} người, ${NS.cong(r.luong)} công hưởng lương.</b> Chốt xong thì giờ công, đơn từ và ngày lễ của tháng này không đổi được nữa.</p>
        ${con ? html`<p class="nhac vang tt-tren">${icon('canh')}<span>Nên xử lý xong ${con} việc dưới đây rồi hãy chốt.</span></p>` : html`<p class="nhac tt-tren">${icon('xong')}<span>Không còn đơn chờ duyệt hay ngày thiếu giờ.</span></p>`}
        ${ds('Đơn chờ duyệt', r.so.don, r.don.map(x => html`<li><button type="button" data-don><div><b>${x.ten}</b><small>${NS.DON[x.don]}, ${ky.chu(x.ngay, x.den)}</small></div>${icon('phai')}</button></li>`))}
        ${ds('Ngày thiếu giờ', r.so.thieu, r.thieu.map(ngayO))}
        ${r.so.vang ? html`<details class="bang-so tt-tren"><summary>Vắng không đơn ${dem(r.so.vang)}, không tính công</summary><ul class="nb-ds nb-viec">${r.vang.map(ngayO)}</ul></details>` : ''}
        ${con ? html`<label class="kiem tt-tren"><input type="checkbox" name="van_chot">Vẫn chốt dù còn việc chưa xử lý</label><div data-ly-do hidden>${o('Lý do', html`<input name="ly_do" maxlength="300" autocomplete="off">`, { bat: true })}</div>` : ''}`,
      luu: async f => {
        if (con && !f.van_chot) throw new Error('Xử lý các việc trên, hoặc tích Vẫn chốt và ghi lý do');
        const kq = await api.post('/tt/api/ns/bang/chot', { thang: t, van_chot: !!f.van_chot, ly_do: f.ly_do });
        if (!kq.ok) throw new Error('Vừa có thêm đơn hoặc ngày thiếu giờ. Đóng hộp này rồi mở lại để xem');
        App.toast(`Đã chốt công ${NS.chuThang(t).toLowerCase()}`); App.lamMoi();
      },
    });
    on(d, 'change', '[name=van_chot]', i => { const h = $('[data-ly-do]', d); h.hidden = !i.checked; if (i.checked) $('input', h).focus(); });
    on(d, 'click', '[data-viec]', b => { const [nv, ngay] = b.dataset.viec.split(':'); moO(nv, ngay, () => { d.dong(); App.lamMoi(); moChot(t); }); });
    on(d, 'click', '[data-don]', () => { d.dong(); App.diToi('don-tu', { tab: 'duyet' }); });
  };
  const moChot = t => hopChot(t).catch(e => App.toast(e.message, 'loi'));
  const hopMo = t => App.modal({
    tieuDe: `Mở chốt ${NS.chuThang(t).toLowerCase()}?`, rong: 'nho', nut: 'Mở chốt', than: html`<p class="mo">Bảng công sẽ tính lại theo giờ công, ca làm và đơn từ hiện tại. Bản đã chốt vẫn được cất để đối chiếu.</p><div class="tt-tren">${o('Lý do', html`<input name="ly_do" maxlength="300" autocomplete="off">`, { bat: true })}</div>`,
    luu: async f => { await api.post('/tt/api/ns/bang/mo-chot', { thang: t, ...f }); App.toast('Đã mở chốt'); App.lamMoi(); },
  });

  /* ---------- Tìm tên, lọc phòng, dự án; tab Cả tháng có thêm cách xếp. Điện thoại tự gom vào nút Lọc ---------- */
  const XEP = [['hut', 'Thiếu công nhiều nhất'], ['can_xem', 'Nhiều ngày cần xem'], ['tre', 'Trễ nhiều nhất'], ['nghi', 'Nghỉ nhiều nhất']];
  const thanhLoc = (q, ph, D, { dau = '', cuoi = '' } = {}) => { const sel = s => q[s] ? 'dang-loc' : ''; return html`<div class="loc nb-loc">${dau}<input type="search" name="tim" value="${q.tim || ''}" maxlength="60" placeholder="Tìm tên, mã" aria-label="Tìm nhân viên" autocomplete="off" class="${sel('tim')}">${ph.length > 1 ? chon('phong', ph, q.phong, { rong: 'Tất cả phòng', nhan: 'Phòng' }) : ''}${D.du_an?.length ? chon('du_an', D.du_an.map(d => [d.ma, d.ten]), q.du_an, { rong: 'Tất cả dự án', nhan: 'Dự án' }) : ''}${cuoi}</div>`; };
  const locDang = q => q.tim || q.phong || q.du_an || q.nhom, boLoc = html`<button type="button" class="nut" data-bo-loc>Bỏ lọc, xem mọi người</button>`;
  /* Đang gõ thì màn vẽ lại quanh ô tìm: giữ chữ và con trỏ */
  let go = null, choTim = null; /* choTim: chữ vừa gửi đi hỏi. Mở màn bằng đường dẫn khác thì không lấy lại chữ đang gõ */
  const ganLoc = (el, q) => {
    const o = $('[name=tim]', el); if (!o) return;
    if (choTim !== (q.tim || '')) go = null;
    $$('.nb-loc select', el).forEach(s => s.classList.toggle('dang-loc', !!s.value));
    const toi = tre(() => { const v = o.value.trim(); if (App.hien !== 'bang-cong' || !o.isConnected) return; if (v !== (q.tim || '')) { choTim = v; di(q, { tim: v }); } }, 350);
    if (dienThoai()) o.onchange = toi; else { o.oninput = () => { go = o.value; toi(); }; o.onblur = () => setTimeout(() => { if (o.isConnected) go = null; }); }
    /* Màn được vẽ ngoài trang rồi mới thay vào, nên chờ thay xong mới đặt lại con trỏ */
    if (go !== null) { o.value = go; setTimeout(() => { if (go === null || !o.isConnected) return; o.value = go; o.focus({ preventScroll: true }); o.setSelectionRange(go.length, go.length); if (go.trim() !== (q.tim || '')) toi(); }); }
    for (const k of ['phong', 'du_an', 'xep']) on(el, 'change', `[name=${k}]`, s => di(q, { [k]: s.value }));
    on(el, 'click', '[data-bo-loc]', () => { go = null; di(q, { tim: '', phong: '', du_an: '', nhom: '' }); });
  };

  /* ---------- Thẻ số có vành tiến độ và thẻ nhỏ bấm để lọc, dùng cho cả hai tab ---------- */
  /* doan = [[tỷ lệ 0..1, màu]] nối tiếp nhau quanh vành */
  const vanh = (doan, giua) => { let di_ = 0; return html`<span class="nb-vanh"><svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="27" pathLength="100"/>${doan.map(([t, m]) => { const v = Math.max(0, Math.min(100 - di_, t * 100)), x = v ? html`<circle class="${m}" cx="32" cy="32" r="27" pathLength="100" stroke-dasharray="${v.toFixed(1)} 100" stroke-dashoffset="${(-di_).toFixed(1)}"/>` : ''; di_ += v; return x; })}</svg><b class="so">${giua}</b></span>`; };
  const theNho = (q, i, [ten, mau, hinh], so, phu) => html`<button type="button" class="nb-nho ${so ? mau : 'khong'}" data-nhom="${i}" aria-pressed="${String(q.nhom === i)}"><i class="nb-ic">${ic(hinh)}</i><div><span>${ten}</span><b class="so">${so}</b><small class="cat">${phu}</small></div></button>`;
  const dsTen = (ten, n) => ten.length ? ten.slice(0, 2).join(', ') + (n > 2 ? ` và ${n - 2} người` : '') : 'Không có ai';

  /* ---------- Tab Theo ngày ---------- */
  const PH = s => +s.slice(0, 2) * 60 + +s.slice(3, 5);
  const HINH = { vang: 'Có người vắng', tre: 'Có người trễ hoặc thiếu giờ', du: 'Đủ người', nghi: 'Ngày nghỉ', sau: 'Chưa tới' };
  const kieuNgay = (n, nay) => n.nghi_het ? 'nghi' : n.ngay > nay ? 'sau' : n.vang ? 'vang' : n.tre || n.thieu ? 'tre' : n.co ? 'du' : 'sau';
  const chuNgay = n => [n.can && `${n.co}/${n.can} đi làm`, n.tre && `${n.tre} trễ`, n.vang && `${n.vang} vắng`, n.thieu && `${n.thieu} thiếu giờ`, n.nghi && `${n.nghi} nghỉ có đơn`].filter(Boolean).join(', ');
  const daiTuan = D => html`<div class="nb-tuan" data-tuan><button type="button" class="nut-icon" data-toi="${congNgay(D.ngay, -7)}" aria-label="Tuần trước">${icon('trai')}</button><div class="nb-bay">${D.tuan.map(n => { const m = kieuNgay(n, D.nay), chu = n.le || (m === 'nghi' || m === 'sau' ? HINH[m] : chuNgay(n));
    return html`<button type="button" class="k-${m} ${n.ngay === D.nay ? 'nay' : ''}" data-toi="${n.ngay}" ${n.ngay === D.ngay ? html`aria-current="date"` : ''} title="${thuNgay(n.ngay)}: ${chu}" aria-label="${thuNgay(n.ngay)}${n.ngay === D.nay ? ', hôm nay' : ''}: ${chu}"><small>${THU[thu(n.ngay)]}</small><b class="so">${+n.ngay.slice(8)}</b><span class="so"><i></i>${n.le ? 'Lễ' : m === 'nghi' ? 'Nghỉ' : n.ngay > D.nay ? '' : n.can ? `${n.co}/${n.can}` : ''}</span></button>`; })}</div><button type="button" class="nut-icon" data-toi="${congNgay(D.ngay, 7)}" aria-label="Tuần sau">${icon('phai')}</button></div>`;

  /* Dải giờ của một người. Vị trí tính theo phần trăm trên trục giờ chung của cả bảng */
  const NGHI = ['phep', 'che_do', 'khong_luong'];
  const daiGio = (r, D) => {
    const [g0, g1] = D.truc, dau = g0 * 60, dai = (g1 - g0) * 60, k = r.kq, ca = r.ca, gio = D.ngay === D.nay ? PH(D.gio) : null, x = p => Math.max(0, Math.min(100, (p - dau) / dai * 100));
    const kh = (a, b, lop_, chu = '') => x(b) > x(a) ? html`<i class="${lop_}" style="left:${x(a).toFixed(2)}%;width:${(x(b) - x(a)).toFixed(2)}%">${chu && html`<span>${chu}</span>`}</i>` : '';
    const buoi = ca ? ca.nghi_tu ? [['sang', PH(ca.vao), PH(ca.nghi_tu)], ['chieu', PH(ca.nghi_den), PH(ca.ra)]] : [['', PH(ca.vao), PH(ca.ra)]] : [], ca0 = ca ? PH(ca.vao) : dau, ca1 = ca ? PH(ca.ra) : dau + dai;
    const vao = k.vao ? PH(k.vao) : null, ra = k.ra ? PH(k.ra) + (k.vao && k.ra < k.vao ? 1440 : 0) : null, het = ra ?? (k.tt === 'dang' ? gio : null), lop_ = [], noi = [];
    /* Đơn đã duyệt: nghỉ, làm ngoài */
    for (const d of r.don.filter(d => d.trang_thai === 'duyet' && (NGHI.includes(d.loai) || d.loai === 'ngoai'))) {
      const b = d.buoi && buoi.find(i => i[0] === d.buoi), ten = NS.DON[d.loai] + (d.ly_do && !d.buoi ? `: ${d.ly_do}` : '');
      lop_.push(kh(b ? b[1] : ca0, b ? b[2] : ca1, `d-don ${d.loai === 'ngoai' ? 'ngoai' : ''}`, ten)); noi.push(ten);
    }
    if (vao !== null && het !== null) {
      const cat = [...(ca?.nghi_tu ? [[PH(ca.nghi_tu), PH(ca.nghi_den)]] : []), ...r.dung].sort((a, b) => a[0] - b[0]); let tu = vao;
      lop_.push(kh(vao, het, 'd-noi'));
      for (const [a, b] of cat) { if (b <= tu || a >= het) continue; lop_.push(kh(tu, a, 'd-lam')); tu = Math.max(tu, b); }
      lop_.push(kh(tu, het, `d-lam ${k.tt === 'dang' && !k.dang_dung ? 'song' : ''}`), r.dung.map(([a, b]) => kh(a, b, 'd-dung')));
      if (k.vang) for (const [t, a, b] of buoi) if (Math.min(het, b) - Math.max(vao, a) < (b - a) / 2 && !r.don.some(d => d.trang_thai === 'duyet' && ['', t].includes(d.buoi) && (NGHI.includes(d.loai) || d.loai === 'ngoai'))) lop_.push(kh(het >= b || vao > a ? a : Math.max(a, het), Math.min(b, vao > a ? Math.max(a, vao) : b), 'd-vang', 'Vắng'));
      noi.push(`vào ${k.vao}`, k.ra ? `ra ${k.ra}` : 'đang làm');
    } else if (k.thieu) { lop_.push(kh(vao ?? ca0, ra ?? Math.max(ca1, (vao ?? 0) + 60), 'd-thieu', vao === null ? 'Thiếu giờ vào' : 'Thiếu giờ ra')); noi.push(gioDen(k)); }
    else if (k.tt === 'vang') { lop_.push(kh(ca0, ca1, 'd-vang', 'Vắng, không có đơn')); noi.push('vắng'); }
    else if (r.nhom === 'chua') { const qua = ca && gio > ca0; /* Thanh ngắn không đủ chỗ thì chữ đứng cạnh thanh, không cắt */
      const g1_ = qua && Math.min(gio, ca1); lop_.push(qua ? kh(ca0, g1_, `d-cho ${x(g1_) - x(ca0) > 42 ? '' : x(g1_) < 58 ? 'ben-phai' : 'ben-trai'}`, `Quá giờ ${NS.phut(gio - ca0)}`) : ''); noi.push(ca ? `ca từ ${ca.vao}, chưa bắt đầu` : 'chưa bắt đầu'); }
    else if (r.nhom === 'mien') lop_.push(html`<em>Không cần chấm công</em>`);
    const m = k.muon || k.muon_phep, s = k.som || k.som_phep;
    if (m && vao !== null) { lop_.push(kh(vao - m, vao, `d-tre ${k.muon ? '' : 'phep'}`)); noi.push(muon(k)); }
    if (s && ra !== null) { lop_.push(kh(ra, ra + s, `d-tre ${k.som ? '' : 'phep'}`)); noi.push(som(k)); }
    if (k.dung) noi.push(`tạm dừng ${NS.phut(k.dung)}`);
    const buoc = Math.ceil((g1 - g0) / 5), moc = Array.from({ length: g1 - g0 + 1 }, (_, i) => i).filter(i => i % buoc === 0);
    return html`<div class="nb-dai" style="--n:${g1 - g0}" role="img" aria-label="${r.nv.ten}: ${noi.join(', ') || 'không cần chấm công'}" title="${noi.join(', ')}">${buoi.map(([, a, b]) => kh(a, b, 'd-ca'))}${lop_}${gio !== null && gio >= dau && gio <= dau + dai ? html`<u style="left:${x(gio).toFixed(2)}%"></u>` : ''}</div><div class="nb-moc so" aria-hidden="true">${moc.map(i => html`<span style="left:${(i / (g1 - g0) * 100).toFixed(2)}%">${(g0 + i) % 24}h</span>`)}</div>`;
  };
  const dauTruc = D => { const [a, b] = D.truc, n = b - a, buoc = n > 16 ? 3 : n > 9 ? 2 : 1, gio = D.ngay === D.nay ? (PH(D.gio) - a * 60) / (n * 60) * 100 : -99;
    return html`<div class="nb-truc so"><span class="an-chu">Thời gian trong ngày</span>${Array.from({ length: n + 1 }, (_, i) => i % buoc || Math.abs(i / n * 100 - gio) < 11 ? '' : html`<span style="left:${(i / n * 100).toFixed(2)}%">${(a + i) % 24}h</span>`)}${gio >= 0 && gio <= 100 ? html`<b style="left:${gio.toFixed(2)}%">${D.gio}</b>` : ''}</div>`; };
  const nhanNgay = (r, nay) => r.kq.dang_dung ? NS.nhan(['Tạm dừng', 'chu-y']) : r.kq.tt === 'dang' ? NS.nhan(['Đang làm', 'tot nb-song']) : nay && r.kq.ra && r.nhom === 'dang' ? NS.nhan(['Đã về', 'dang']) : nhan(r.kq, r.nhom, r.nv.cham);
  const chip = (hinh, mau, chu) => html`<span class="nb-chu ${mau}">${ic(hinh)}<span>${chu}</span></span>`;
  const ghiChu = r => { const k = r.kq; return [muon(k) && chip('canh', k.muon ? 'cam' : 'xanh', muon(k)), som(k) && chip('ra', k.som ? 'cam' : 'xanh', som(k)), k.thieu && chip('sua', 'vang', k.vao ? 'Thiếu giờ ra' : 'Thiếu giờ vào'), k.dung && chip('gio', '', `Dừng ${NS.phut(k.dung)}`),
    ...r.don.map(x => chip('lich', x.trang_thai === 'cho' ? 'vang' : 'xanh', tenDon(x) + (x.trang_thai === 'cho' ? ', chờ duyệt' : ''))), k.ngoai_vp && chip('dich', '', 'Ngoài văn phòng')].filter(Boolean); };

  const bangNgay = (D, trang, moi, nay, phong) => html`<div class="bang the nb-bang">${phanTrang({ tong: D.tong, trang, moi })}<table><thead><tr><th class="nb-c1">Nhân viên</th><th class="nb-c2">Tình trạng</th><th class="nb-c3">${dauTruc(D)}</th><th class="nb-c4">Vào, ra</th><th class="nb-c5">Tổng giờ</th><th class="nb-c6">Ghi chú</th></tr></thead><tbody>${D.ds.map(r => { const k = r.kq, g = ghiChu(r); return html`<tr data-id="${r.nv.id}">
      <td class="dau-the"><button type="button" class="nb-ten">${NS.nguoi(r.nv, NS.phong(r.nv, phong))}</button></td><td class="goc-the">${nhanNgay(r, nay)}</td><td class="nb-c3 ca-dong">${daiGio(r, D)}</td>
      <td class="so nb-vr">${k.vao && k.ra ? html`<b>${k.vao}</b> đến <b>${k.ra}</b>` : k.vao ? html`Từ <b>${k.vao}</b>` : k.ra ? html`Ra <b>${k.ra}</b>` : r.nhom === 'chua' && r.ca_vao ? html`<span class="mo">Ca từ ${r.ca_vao}</span>` : ''}</td><td class="so nb-tg">${r.lam > 0 ? NS.phut(r.lam) : ''}</td><td class="ca-dong nb-gc">${g.length ? html`<div>${g}</div>` : ''}</td></tr>`; })}</tbody></table></div>
    <p class="nb-giai">${[['d-ca', 'Giờ ca'], ['d-lam', 'Đang làm việc'], ['d-dung', 'Tạm dừng'], ['d-tre', 'Trễ, về sớm'], ['d-don', 'Nghỉ có đơn'], ['d-vang', 'Vắng']].map(([m, t]) => html`<span><i class="nb-mau ${m}"></i>${t}</span>`)}</p>`;

  /* Ngày nghỉ, ngày lễ, chưa tới hoặc chưa ai bấm: nói rõ lý do, chỉ ngày làm gần nhất, và cho xem cả tuần */
  const chuO = k => k.tt === 'nghi' ? 'Nghỉ' : k.tt === 'le' ? 'Lễ' : k.tt === 'sau' ? '' : k.tt === 'chua' ? 'Chưa vào' : k.tt === 'dang' ? 'Đang làm' : k.tt === 'vang' ? 'Vắng' : k.tt === 'thieu' ? 'Thiếu giờ' : k.tt === 'nghi_don' ? { P: 'Nghỉ phép', 'CĐ': 'Chế độ', KL: 'Không lương' }[k.hieu] || 'Nghỉ' : k.tt === 'ngoai' ? 'Làm ngoài' : k.vang ? 'Vắng nửa ngày' : k.tt === 'nua' ? 'Nửa ngày' : k.muon ? `Trễ ${k.muon} phút` : k.som ? 'Về sớm' : 'Đủ công';
  const ngayYen = (D, trang, moi, phong) => {
    const nay = D.ngay === D.nay, ten = nay ? 'Hôm nay' : thuNgay(D.ngay), g = D.gan, T = D.tuan_xem, nghi = D.dem.nghi ? ` ${D.dem.nghi} người nghỉ có đơn: ${dsTen(D.ai.nghi, D.dem.nghi)}.` : '';
    const [hinh, mau, tieu, mo] = { nghi: ['lich', 'xanh', `${ten} là ngày nghỉ`, 'Không ai có ca làm nên không tính công, không tính vắng.'], le: ['lich', 'tot', `${ten} nghỉ lễ: ${D.le}`, 'Người có ca ngày này vẫn được hưởng công ngày lễ.'], sau: ['gio', 'xanh', `${ten} chưa tới`, `${D.so.can} người có ca.${nghi}`],
      chua: ['gio', 'vang', 'Chưa ai bắt đầu làm việc', `${D.dem.chua} người có ca${D.som_nhat ? `, sớm nhất từ ${D.som_nhat}` : ''}.${nghi}`], khong: ['canh', 'do', `${ten} không ai chấm công`, `${D.dem.vang} người có ca bị tính vắng.${nghi} Nếu có đi làm, bấm vào ô của ngày đó để ghi giờ.`] }[D.yen];
    return html`<section class="khoi nb-yen"><i class="nb-ic ${mau}">${ic(hinh)}</i><div><h2>${tieu}</h2><p class="mo">${mo}</p></div>${g ? html`<button type="button" class="nb-gan" data-toi="${g.ngay}"><div><small>Ngày làm gần nhất</small><b>${thuNgay(g.ngay)}</b><span>${chuNgay(g)}</span></div>${icon('phai')}</button>` : ''}</section>
      ${T.length ? html`<div class="nb-tieu"><h2>${D.tuan[0].ngay === T[0] ? 'Tuần này' : 'Tuần gần nhất'}</h2><span class="mo so">${fmt.ngayNgan(T[0])} đến ${fmt.ngayNgan(T[6])}</span></div><div class="bang the nb-bt">${phanTrang({ tong: D.tong, trang, moi })}<table><thead><tr><th class="nb-c1">Nhân viên</th>${T.map(d => html`<th class="${d === D.ngay ? 'dang' : ''}">${THU[thu(d)]} <span class="so">${fmt.ngayNgan(d)}</span></th>`)}<th class="phai-chu">Công</th><th class="phai-chu">Giờ làm</th><th class="phai-chu">Trễ</th></tr></thead>
        <tbody>${D.ds.map(r => html`<tr><td class="dau-the"><button type="button" class="nb-ten" data-nguoi="${r.nv.id}">${NS.nguoi(r.nv, NS.phong(r.nv, phong))}</button></td>${T.map(d => { const k0 = r.tuan?.[d], k = okL(r.nv, k0); return html`<td class="nb-to" data-ngan="${THU[thu(d)]}">${k ? html`<button type="button" class="nb-${lop(k)}" data-o="${r.nv.id}:${d}" title="${moTa(d, k)}" aria-label="${moTa(d, k)}"><b>${chuO(k)}</b><em>${kyHieu(k)}</em><small class="so">${k.vao || k.ra ? `${k.vao || '?'} ${k.ra || (k.tt === 'dang' ? '' : '?')}` : ''}</small></button>` : ''}</td>`; })}
          <td class="phai-chu so nb-g" data-ten="Công">${NS.cong(r.gop?.cong)}</td><td class="phai-chu so nb-g" data-ten="Giờ làm">${r.gop?.lam > 0 ? NS.phut(r.gop.lam) : html`<span class="mo">0</span>`}</td><td class="phai-chu so nb-g" data-ten="Trễ">${r.gop?.lan_muon ? html`<span class="nb-chu cam">${icon('canh')}<span>${r.gop.lan_muon} lần</span></span>` : html`<span class="mo">0</span>`}</td></tr>`)}</tbody></table></div>` : html`<div class="khoi tt-tren">${trong('Chưa có ngày làm nào gần đây', 'Khi có người bắt đầu làm việc, bảng của tuần sẽ hiện ở đây.')}</div>`}`;
  };

  const veNgay = async (el, q, ph) => {
    const trang = +q.trang || 1, moi = soDong(), D = await api.get('/tt/api/ns/bang/ngay', { ngay: q.ngay, phong: q.phong, du_an: q.du_an, tim: q.tim, nhom: q.nhom, trang, moi });
    const nay = D.ngay === D.nay, S = D.so, doiNgay = d => { if (d !== D.ngay) di(q, { ngay: d === D.nay ? '' : d, nhom: '' }); };
    const co = nay ? D.dem.dang : D.tuan.find(n => n.ngay === D.ngay).co, nho = (nay ? ['chua', 'tre', 'vang', 'nghi'] : ['tre', 'thieu', 'vang', 'nghi']); if (nay && D.dem.thieu) nho.push('thieu');
    const phu = nay ? [S.ve && `${S.ve} đã về`, S.dung && `${S.dung} tạm dừng`, S.mien && `${S.mien} không cần chấm`] : [S.mien && `${S.mien} người không cần chấm`]; if (D.kiem) phu.push(`gồm ${D.kiem} kiêm nhiệm`);
    const chinhSo = nay ? S.lam : co;
    ve(el, html`<div class="nb-thanh">${daiTuan(D)}${thanhLoc(q, ph, D, { dau: html`${nay ? '' : html`<button type="button" class="nut" data-toi="${D.nay}">Hôm nay</button>`}<input type="date" name="ngay" value="${D.ngay}" aria-label="Chọn ngày">` })}</div>
      ${D.yen ? ngayYen(D, trang, moi, q.phong) : html`${D.le ? html`<p class="nhac tt-duoi">${icon('lich')}<span>Ngày lễ: ${D.le}</span></p>` : ''}
      <div class="nb-the-so" role="group" aria-label="Lọc theo tình trạng"><button type="button" class="nb-chinh" data-nhom="dang" aria-pressed="${String(q.nhom === 'dang')}">${vanh(S.can ? nay ? [[S.lam / S.can, 'v1'], [S.dung / S.can, 'v2'], [S.ve / S.can, 'v3']] : [[co / S.can, 'v1']] : [], S.can ? `${Math.round(chinhSo / S.can * 100)}%` : '')}<div><span>${nay ? 'Đang làm việc' : 'Có đi làm'}</span><b class="so">${chinhSo}<i>${S.can ? `/${S.can}` : ''} người</i></b><small>${phu.filter(Boolean).join(', ') || (nay ? `Lúc ${D.gio}` : 'Có đi làm trên số người có ca')}</small></div></button>
        ${nho.map(i => theNho(q, i, NHOM[i], D.dem[i], dsTen(D.ai[i], D.dem[i])))}</div>
      ${D.ds.length ? bangNgay(D, trang, moi, nay, q.phong) : html`<div class="khoi">${locDang(q) ? trong(q.nhom ? `Không có ai trong nhóm ${NHOM[q.nhom]?.[0].toLowerCase() || 'này'}` : 'Không có ai khớp', '', boLoc) : trong('Chưa có ai để xem', 'Thêm hồ sơ ở màn Nhân viên thì bảng công mới có người.')}</div>`}`}`);
    on(el, 'click', '[data-toi]', b => doiNgay(b.dataset.toi));
    on(el, 'change', '[name=ngay]', i => { if (i.value) doiNgay(i.value); });
    on(el, 'click', '[data-nhom]', b => di(q, { nhom: q.nhom === b.dataset.nhom ? '' : b.dataset.nhom }));
    on(el, 'click', 'tr[data-id]', r => moO(r.dataset.id, D.ngay, () => App.lamMoi()));
    on(el, 'click', '[data-o]', b => { const [nv, ngay] = b.dataset.o.split(':'); moO(nv, ngay, () => App.lamMoi()); });
    on(el, 'click', '[data-nguoi]', b => moNguoi(b.dataset.nguoi, (D.tuan_xem[0] || D.ngay).slice(0, 7), D.ds));
    /* Điện thoại: vuốt dải tuần sang trái, phải để đổi tuần */
    const t = $('[data-tuan]', el); let x0 = null, y0 = 0;
    t.addEventListener('touchstart', e => { x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
    t.addEventListener('touchend', e => { if (x0 === null) return; const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0; x0 = null; if (Math.abs(dx) > 60 && Math.abs(dx) > 2 * Math.abs(dy)) { if (e.cancelable) e.preventDefault(); doiNgay(congNgay(D.ngay, dx < 0 ? 7 : -7)); } });
  };
  /* Đang xem hôm nay thì ba phút tự lấy số mới, vạch giờ và người vừa bấm hiện theo */
  setInterval(() => { if (App.hien === 'bang-cong' && !document.hidden && navigator.onLine !== false && !$('dialog[open]') && $('.trang-bang-cong .nb-dai u') && !document.activeElement?.matches('input, select')) App.lamMoi(); }, 180000);

  /* ---------- Tab Cả tháng ---------- */
  const LOP_NGAY = [['dung', 'Đúng giờ'], ['tre', 'Trễ, về sớm'], ['thieu', 'Thiếu giờ'], ['vang', 'Vắng'], ['nghi', 'Nghỉ có đơn']];
  /* Từng ngày ai đúng giờ, trễ, vắng; cột bấm được để mở ngày đó. Bên cạnh là người hay trễ */
  const hinhThang = D => { const T = D.tung_ngay || []; if (!T.length) return ''; const cong_ = k => T.reduce((a, n) => a + n[k], 0), tong = n => LOP_NGAY.reduce((a, [k]) => a + n[k], 0), max = Math.max(...T.map(tong)), di_ = cong_('dung') + cong_('tre');
    return NS.khoiHinh('bang-cong', 'Đi làm từng ngày', Tam.luoi([Tam.the({ icon: 'lich', ten: di_ ? `${fmt.pt(cong_('dung'), di_)} lượt đi làm đúng giờ` : 'Từng ngày', phu: 'Bấm cột để mở ngày đó' }, html`<div class="nb-tn">${T.map(n => { const chu = `${thuNgay(n.ngay)}: ${LOP_NGAY.filter(([k]) => n[k]).map(([k, t]) => `${n[k]} ${t.toLowerCase()}`).join(', ')}`; return html`<button type="button" data-xem-ngay="${n.ngay}" title="${chu}" aria-label="${chu}"><span style="height:${(tong(n) / max * 100).toFixed(1)}%">${LOP_NGAY.slice().reverse().filter(([k]) => n[k]).map(([k]) => html`<i class="n-${k}" style="flex:${n[k]}"></i>`)}</span><small class="so">${+n.ngay.slice(8)}</small></button>`; })}</div>
        <p class="nb-tn-giai">${LOP_NGAY.filter(([k]) => cong_(k)).map(([k, t]) => html`<span><i class="n-${k}"></i>${t} <b class="so">${fmt.so(cong_(k))}</b></span>`)}</p>`),
      D.hay_tre.length ? Tam.the({ icon: 'dong_ho', ten: 'Trễ nhiều nhất', phu: 'Bấm để xem lịch' }, NS.thanh(D.hay_tre.map(r => ({ khoa: r.nv.id, ten: r.nv.ten, so: r.lan, chu: `${r.lan} lần, ${NS.phut(r.phut)}`, hinh: chuDau(r.nv.ten, 'be', r.nv) })), { thuoc: 'data-nguoi' })) : ''])); };
  const NHOM_THANG = { hut: ['Thiếu công', 'do', 'canh'], tre: ['Lượt trễ', 'cam', 'dong_ho'], thieu: ['Thiếu giờ', 'vang', 'sua'], vang: ['Công vắng', 'do', 'dong'], nghi: ['Công nghỉ', 'xanh', 'lich'] };
  const veThang = async (el, q, ph, nut) => {
    const trang = +q.trang || 1, moi = soDong(), D = await api.get('/tt/api/ns/bang/thang', { thang: q.thang, phong: q.phong, du_an: q.du_an, tim: q.tim, nhom: q.nhom, xep: q.xep, trang, moi }), t = D.thang, G = D.gop, dt = dienThoai();
    ve(nut, html`${D.duoc.excel ? html`<a class="nut" href="/tt/api/ns/bang/excel?${new URLSearchParams(NS.sach({ thang: t, phong: q.phong, du_an: q.du_an, tim: q.tim })).toString()}" download aria-label="Tải Excel" title="${q.phong || q.du_an || q.tim ? 'Tải đúng những người đang lọc' : 'Tải cả bảng công của tháng'}">${icon('tai')}<span class="ns-dai">Tải Excel</span></a>` : ''}${D.duoc.mo ? html`<button type="button" class="nut" data-mo>Mở chốt</button>` : ''}${D.duoc.chot ? html`<button type="button" class="nut chinh" data-chot>${icon('khoa')}Chốt công</button>` : ''}`);
    const cot = d => `${thu(d) === 0 ? 'nb-ct' : ''} ${thu(d) === 1 ? 'nb-dt2' : ''} ${D.le[d] ? 'nb-nl' : ''} ${d === D.nay ? 'nay' : ''}`, dauLich = (thu(D.cac_ngay[0]) + 6) % 7, nghi = r => r.tong.phep + r.tong.che_do + r.tong.khong_luong;
    /* Thanh đạt: phần đã có trên công chuẩn trong thời gian làm việc tới hết tháng, vạch đứng là mức phải có tới hết hôm qua */
    const thieu = r => t <= D.nay.slice(0, 7) && r.hut >= HUT, pt = (a, b) => b ? Math.min(100, a / b * 100).toFixed(1) : 0;
    const thanhDat = r => html`<span class="nb-dat ${thieu(r) ? 'hut' : ''}" title="${NS.cong(r.tong.luong)} trên ${NS.cong(r.chuan)} công chuẩn trong thời gian làm việc${thieu(r) ? `, thiếu ${NS.cong(r.hut)} công so với mức phải có` : ''}"><i style="width:${pt(r.tong.luong, r.chuan)}%"></i>${r.chuan_nay < r.chuan && r.chuan_nay ? html`<u style="left:${pt(r.chuan_nay, r.chuan)}%"></u>` : ''}</span>`;
    const dauXep = (k, ten, giai, lop_) => html`<th class="${lop_}" title="${giai}. Bấm để xếp nhiều nhất lên đầu" aria-sort="${q.xep === k ? 'descending' : 'none'}"><button type="button" data-xep="${k}">${ten}</button></th>`;
    const so = (v, mau, chu = v) => v ? html`<b class="${mau}">${chu}</b>` : html`<span class="mo">0</span>`;
    ve(el, html`<div class="nb-thang">${NS.thanhThang(t, D.tung_ngay?.length ? NS.nutHinh('bang-cong') : '')}${thanhLoc(q, ph, D, { cuoi: chon('xep', XEP, q.xep, { rong: 'Xếp theo phòng', nhan: 'Xếp theo' }) })}</div>
      ${D.chot ? html`<p class="nhac tt-duoi">${icon('khoa')}<span>Đã chốt ${fmt.gio(D.chot.luc)}${D.chot.boi ? `, ${D.chot.boi}` : ''}. Số công không đổi nữa.${D.chot.con ? ` Lúc chốt còn ${D.chot.con} việc chưa xử lý, lý do: ${D.chot.ly_do}` : ''}</span></p>` : ''}
      ${D.nhac_chot ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>Công ${NS.chuThang(D.nhac_chot).toLowerCase()} chưa chốt. <a href="#bang-cong?tab=thang&amp;thang=${D.nhac_chot}">Xem và chốt</a></span></p>` : ''}
      ${G.nguoi || G.kiem ? html`<div class="nb-the-so nb-5" role="group" aria-label="Lọc theo tình trạng"><div class="nb-chinh">${vanh([[G.chuan ? G.luong / G.chuan : 0, 'v1']], fmt.pt(G.luong, G.chuan))}<div><span>Công hưởng lương</span><b class="so">${NS.cong(G.luong)}<i>/${NS.cong(G.chuan)} công</i></b><small>${G.nguoi} người${G.kiem ? `, chưa gồm ${G.kiem} kiêm nhiệm` : ', so với công chuẩn trong thời gian làm việc'}</small></div></div>
        ${Object.entries(NHOM_THANG).map(([i, n]) => theNho(q, i, n, G[i].so ? NS.cong(G[i].so) : 0, G[i].nguoi ? `${G[i].nguoi} người` : 'Không có ai'))}</div>` : ''}${dt ? hinhThang(D) : ''}
      ${D.ds.length ? html`<div class="bang nb-luoi">${phanTrang({ tong: D.tong, trang, moi })}<table><thead><tr><th class="nb-cot">Nhân viên</th>${D.cac_ngay.map(d => html`<th class="nb-o ${cot(d)}" title="${D.le[d] || thuNgay(d)}"><small>${THU[thu(d)]}</small>${+d.slice(8)}</th>`)}${dauXep('hut', 'Công', 'Công hưởng lương trên công chuẩn trong thời gian làm việc, và số công đang thiếu', 'nb-t1')}${dauXep('tre', 'Trễ', 'Số lần đi trễ', 'nb-t2')}${dauXep('nghi', 'Nghỉ', 'Số công nghỉ có đơn', 'nb-t2')}${dauXep('can_xem', 'Cần xem', 'Số ngày vắng không đơn hoặc thiếu giờ', 'nb-t2')}</tr></thead>
        <tbody>${D.ds.map(r => html`<tr><td class="nb-cot"><button type="button" class="nb-ten" data-nguoi="${r.nv.id}">${NS.nguoi(r.nv, NS.phong(r.nv, q.phong))}</button></td>${D.cac_ngay.map(d => { const k = okL(r.nv, r.ngay[d]); return k ? html`<td class="nb-o ${cot(d)}" data-o="${r.nv.id}:${d}" title="${r.nv.ten}, ${moTa(d, k)}"><i class="nb-${lop(k)} ${k.dd_lo ? 'nx-dau' : ''}">${kyHieu(k)}</i></td>` : html`<td class="nb-o nb-khong ${cot(d)}"></td>`; })}
          <td class="nb-t1 so"><div><b>${NS.cong(r.tong.luong)}</b><small>/${NS.cong(r.chuan)}</small></div>${thieu(r) ? html`<em title="So với mức phải có tới hết hôm qua">Thiếu ${NS.cong(r.hut)}</em>` : thanhDat(r)}</td><td class="nb-t2 so">${so(r.tong.lan_muon, 'cam')}</td><td class="nb-t2 so">${so(nghi(r), 'xanh', NS.cong(nghi(r)))}</td><td class="nb-t2 so">${so(r.can_xem, 'do')}</td></tr>`)}</tbody></table></div>
        <div class="nb-dt">${phanTrang({ tong: D.tong, trang, moi })}<ul>${D.ds.map(r => html`<li><button type="button" data-nguoi="${r.nv.id}" aria-label="${r.nv.ten}: ${NS.cong(r.tong.luong)} trên ${NS.cong(r.chuan)} công. Mở lịch tháng"><div class="nb-dt-dau">${NS.nguoi(r.nv, NS.phong(r.nv, q.phong))}${icon('phai')}</div>
          <div class="nb-dt-than"><div class="nb-mini" aria-hidden="true">${[1, 2, 3, 4, 5, 6, 0].map(i => html`<small>${THU[i]}</small>`)}${Array.from({ length: dauLich }, () => html`<span></span>`)}${D.cac_ngay.map(d => { const k = okL(r.nv, r.ngay[d]), h = k && kyHieu(k); return html`<i class="${k ? `nb-${lop(k)}` : 'nb-khong'} ${k?.dd_lo ? 'nx-dau' : ''} ${d === D.nay ? 'nay' : ''}">${h && h !== 'x' ? h : +d.slice(8)}</i>`; })}</div>
          <div class="nb-dt-so"><div class="nb-cong"><b class="so">${NS.cong(r.tong.luong)}</b><small class="so">/${NS.cong(r.chuan)} công</small></div>${thanhDat(r)}${thieu(r) ? chip('canh', 'do', `Thiếu ${NS.cong(r.hut)} công`) : ''}${r.tong.lan_muon ? chip('canh', 'cam', `Trễ ${r.tong.lan_muon} lần`) : ''}${r.tong.vang ? chip('dong', 'do', `Vắng ${NS.cong(r.tong.vang)}`) : ''}${r.tong.thieu ? chip('sua', 'vang', `Thiếu giờ ${r.tong.thieu}`) : ''}${nghi(r) ? chip('lich', 'xanh', `Nghỉ ${NS.cong(nghi(r))}`) : ''}${r.tong.lan_muon || r.tong.vang || r.tong.thieu || nghi(r) || thieu(r) ? '' : chip('xong', 'tot', 'Đều đặn')}</div></div></button></li>`)}</ul></div>
        <p class="nb-giai">${CHU_GIAI.map(([k, t2, m]) => html`<span><i class="nb-ky nb-${m}">${k}</i>${t2}</span>`)}<span><i class="nx-dau"></i>Trượt điểm danh</span></p>` : html`<div class="khoi">${locDang(q) ? trong(q.nhom ? 'Không có ai trong nhóm này' : 'Không có ai khớp', '', boLoc) : trong('Tháng này chưa có ai trong bảng công')}</div>`}${dt ? '' : hinhThang(D)}`);
    NS.ganHinh(el); on(el, 'click', '[data-xem-ngay]', b => App.diToi('bang-cong', NS.sach({ ngay: b.dataset.xemNgay, phong: q.phong, du_an: q.du_an, tim: q.tim })));
    NS.ganThang(el, m => di(q, { thang: m === D.nay.slice(0, 7) ? '' : m }));
    on(el, 'click', '[data-nhom]', b => di(q, { nhom: q.nhom === b.dataset.nhom ? '' : b.dataset.nhom }));
    on(el, 'click', '[data-o]', b => { const [nv, ngay] = b.dataset.o.split(':'); moO(nv, ngay, () => App.lamMoi()); });
    on(el, 'click', '[data-nguoi]', b => moNguoi(b.dataset.nguoi, t, D.ds));
    on(el, 'click', '[data-xep]', b => di(q, { xep: q.xep === b.dataset.xep ? '' : b.dataset.xep }));
    on(nut, 'click', '[data-chot]', () => moChot(t));
    on(nut, 'click', '[data-mo]', () => hopMo(t));
  };

  App.page('bang-cong', {
    ten: 'Bảng công', icon: 'lich',
    async render(el, q) {
      const c = await NS.chung(), thang = q.tab === 'thang', loi = q.tab === 'loi', ph = NS.coPhong(c);
      ve(el, html`<div class="dau ns-dau-tab"><h1>Bảng công</h1><div class="tab"><button type="button" data-tab="" aria-pressed="${String(!q.tab)}">Theo ngày</button><button type="button" data-tab="thang" aria-pressed="${String(thang)}">Cả tháng</button><button type="button" data-tab="loi" aria-pressed="${String(loi)}">Lỗi và điểm danh</button><button type="button" data-tab="ngoai-gio" aria-pressed="${String(q.tab === 'ngoai-gio')}">Ngoài giờ</button></div><div class="nhom-nut" data-nut></div></div><div data-than></div>`);
      await (q.tab === 'ngoai-gio' ? NS.veNgoaiGio($('[data-than]', el), q) : loi ? NS.veLoi($('[data-than]', el), q, 'bang-cong') : (thang ? veThang : veNgay)($('[data-than]', el), q, ph, $('[data-nut]', el)));
      if (!loi) ganLoc(el, q);
      on(el, 'click', '[data-tab]', b => App.diToi('bang-cong', NS.sach({ tab: b.dataset.tab, phong: q.phong, du_an: q.du_an, tim: q.tim })));
      if (loi) on(el, 'change', '[name=phong]', s => di(q, { phong: s.value }));
      on(el, 'click', '.phan-trang [data-trang]', b => di(q, { trang: b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', () => (q.trang ? di(q, {}) : App.lamMoi()));
    },
  });
})();
