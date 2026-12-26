'use strict';
/* Bảng công của quản lý: hôm nay ai vắng, ai trễ; lưới tháng; sửa công; chốt công. Số công lấy nguyên từ máy chủ, không tự tính */
(() => {
  const NHOM = { chua: ['Chưa bắt đầu', 'vang'], thieu: ['Thiếu giờ', 'vang'], tre: ['Đi trễ', 'vang'], vang: ['Vắng', 'do'], nghi: ['Nghỉ', 'xanh'], dang: ['Đang làm', 'tot'] };
  const CHU_GIAI = [['x', 'Đủ công', 'du'], ['x', 'Trễ hoặc về sớm', 'tre'], ['V', 'Vắng', 'vang'], ['?', 'Thiếu giờ', 'thieu'], ['P', 'Nghỉ phép', 'don'], ['CĐ', 'Nghỉ chế độ', 'don'], ['KL', 'Không lương', 'don'], ['N', 'Làm ngoài', 'ngoai'], ['L', 'Ngày lễ', 'le']];
  const THU = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'], thu = d => new Date(d + 'T00:00').getDay();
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
  const kyHieu = k => k.tt === 'chua' ? '' : k.hieu || (k.tt === 'dang' ? '•' : '');
  /* Người không phải chấm công: trong ngày hôm nay máy chủ còn để "một phần ngày", trên lịch hiện như đang làm */
  const okL = (n, k) => k && !n.cham && !k.vao && k.tt === 'nua' && k.hieu === 'N' ? { ...k, tt: 'dang', hieu: 'x' } : k;
  const moTa = (d, k) => [thuNgay(d), NS.TT[k.tt][0], gioDen(k), k.muon && `trễ ${NS.phut(k.muon)}`, k.som && `về sớm ${NS.phut(k.som)}`].filter(Boolean).join(', ');

  /* ---------- Một ngày của một người: xem mọi lần chấm và sửa giờ ---------- */
  const hopO = async (nv, ngay, xong) => {
    const r = await api.get('/tt/api/ns/bang/o', { nv, ngay }), k = r.kq;
    const dong = c => {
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
          <p class="mo nho-chu tt-tren">Giờ cũ vẫn được giữ lại, có ghi ai sửa và lúc nào.</p>` : html`<p class="nhac tt-tren">${icon(/chốt/.test(r.vi_sao) ? 'khoa' : 'canh')}<span>${r.vi_sao}</span></p>`}`,
      luu: r.sua ? async f => { await api.post('/tt/api/ns/bang/sua', { nv, ngay, ...f, moc: r.moc }); App.toast('Đã sửa giờ công'); setTimeout(xong); } : undefined,
    });
    on(d, 'click', '[data-ly]', b => { const i = $('[name=ly_do]', d); i.value = b.dataset.ly; i.dispatchEvent(new Event('input', { bubbles: true })); });
    on(d, 'click', '[data-duyet]', () => { d.dong(); App.diToi('don-tu', { tab: 'duyet' }); });
  };
  const moO = (nv, ngay, xong) => hopO(+nv, ngay, xong).catch(e => App.toast(e.message, 'loi'));

  /* ---------- Lịch tháng của một người ---------- */
  const hopNguoi = async (nv, thang) => {
    let doi = false;
    const lay = async t => { const D = await api.get('/tt/api/ns/bang/thang', { nv, thang: t }); return D; };
    const than = D => {
      const r = D.ds[0], t = r?.tong, dau = (thu(D.cac_ngay[0]) + 6) % 7;
      const so = r ? [['Hưởng lương', `${NS.cong(t.luong)} / ${NS.cong(r.chuan)}`], ['Công làm', NS.cong(t.cong)], ['Vắng', t.vang && NS.cong(t.vang), 'do'], ['Thiếu giờ', t.thieu && `${t.thieu} ngày`, 'vang'], ['Trễ', t.lan_muon && `${t.lan_muon} lần, ${NS.phut(t.muon)}`, 'vang'], ['Về sớm', t.lan_som && `${t.lan_som} lần, ${NS.phut(t.som)}`, 'vang'],
        ['Nghỉ phép', t.phep && NS.cong(t.phep)], ['Nghỉ chế độ', t.che_do && NS.cong(t.che_do)], ['Không lương', t.khong_luong && NS.cong(t.khong_luong)], ['Làm thêm', t.them && NS.phut(t.them)], ['Phép còn', r.phep && NS.cong(r.phep.con)]].filter(x => x[1]) : [];
      return html`${NS.thanhThang(D.thang, D.chot ? html`<span class="tt tot">Đã chốt</span>` : '')}${r ? html`<dl class="nb-so">${so.map(([n, v, m]) => html`<div class="${m || ''}"><dt>${n}</dt><dd class="so">${v}</dd></div>`)}</dl>
        <div class="nb-lich">${[1, 2, 3, 4, 5, 6, 0].map(i => html`<b>${THU[i]}</b>`)}${Array.from({ length: dau }, () => html`<i></i>`)}${D.cac_ngay.map(d => { const k = okL(r.nv, r.ngay[d]); return k ? html`<button type="button" class="nb-${lop(k)} ${d === D.nay ? 'nay' : ''}" data-ngay="${d}" title="${moTa(d, k)}" aria-label="${moTa(d, k)}"><span class="so">${+d.slice(8)}</span><b>${kyHieu(k)}</b><small class="so">${k.vao || k.ra ? html`${k.vao || '?'}<br>${k.ra || (d < D.nay ? '?' : '')}` : ''}</small></button>` : html`<i class="so">${+d.slice(8)}</i>`; })}</div>
        <p class="mo nho-chu tt-tren">Bấm vào một ngày để xem các lần chấm${D.chot ? '' : ' hoặc sửa giờ'}.</p>` : trong('Tháng này người đó chưa làm việc')}`;
    };
    let D = await lay(thang);
    const n = D.ds[0]?.nv, d = App.modal({ tieuDe: n?.ten || 'Bảng công', keo: true, rong: 'nb-keo', than: html`<div data-lich>${than(D)}</div>` }), khoi = $('[data-lich]', d);
    const lai = async t => { try { D = await App.nap(khoi, () => lay(t)); ve(khoi, than(D)); } catch (e) { App.toast(e.message, 'loi'); } };
    NS.ganThang(d, lai);
    on(d, 'click', '[data-ngay]', b => moO(nv, b.dataset.ngay, () => { doi = true; lai(D.thang); }));
    d.addEventListener('close', () => { if (doi) App.lamMoi(); });
  };
  const moNguoi = (nv, t) => hopNguoi(+nv, t).catch(e => App.toast(e.message, 'loi'));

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

  /* ---------- Tab Theo ngày ---------- */
  const veNgay = async (el, q, locPhong) => {
    const trang = +q.trang || 1, moi = soDong(), D = await api.get('/tt/api/ns/bang/ngay', { ngay: q.ngay, phong: q.phong, nhom: q.nhom, trang, moi });
    const nay = D.ngay === D.nay, sau = D.ngay > D.nay, doiNgay = d => di(q, { ngay: d === D.nay ? '' : d, nhom: '' });
    const the = (sau ? ['nghi'] : nay ? ['chua', 'tre', 'vang', 'nghi', 'dang'] : ['thieu', 'tre', 'vang', 'nghi', 'dang']); if (nay && D.dem.thieu) the.splice(3, 0, 'thieu');
    const don = r => r.don.map(x => html`<span class="nb-loai ${x.trang_thai === 'cho' ? 'cho' : ''}">${tenDon(x)}${x.trang_thai === 'cho' ? ', chờ duyệt' : ''}</span>`);
    const lech = r => [muon(r.kq), som(r.kq)].filter(Boolean).join('. ');
    ve(el, html`<div class="nb-ngay"><div class="nb-chon"><button type="button" class="nut-icon" data-buoc="-1" aria-label="Ngày trước">${icon('trai')}</button><b>${thuNgay(D.ngay).split(',')[0]}</b><input type="date" name="ngay" value="${D.ngay}" aria-label="Chọn ngày"><button type="button" class="nut-icon" data-buoc="1" aria-label="Ngày sau">${icon('phai')}</button></div>${nay ? '' : html`<button type="button" class="nut be" data-nay>Hôm nay</button>`}${locPhong}</div>
      ${D.le ? html`<p class="nhac tt-duoi">Ngày lễ: ${D.le}</p>` : ''}
      <div class="nb-dem" role="group" aria-label="Lọc theo tình trạng">${the.map(i => { const [t, m] = NHOM[i], n = D.dem[i]; return html`<button type="button" class="${n ? m : ''}" data-nhom="${i}" aria-pressed="${String(q.nhom === i)}"><b class="so">${n}</b><span>${i === 'dang' && !nay ? 'Có đi làm' : t}</span></button>`; })}</div>
      <div class="bang the nb-bang">${D.ds.length ? html`${phanTrang({ tong: D.tong, trang, moi })}<table><thead><tr><th>Nhân viên</th><th>Tình trạng</th><th>Bắt đầu</th><th>Kết thúc</th><th>Tạm dừng</th><th>Tổng giờ</th><th>Trễ, về sớm</th><th>Đơn từ</th></tr></thead><tbody>${D.ds.map(r => html`<tr data-id="${r.nv.id}">
        <td class="dau-the"><button type="button" class="nb-ten">${NS.nguoi(r.nv)}</button></td><td class="goc-the">${nhan(r.kq, r.nhom, r.nv.cham)}</td><td class="so" ${r.nhom === 'chua' ? '' : html`data-nhan="Bắt đầu"`}>${r.kq.vao || (r.nhom === 'chua' && r.ca_vao ? html`<span class="mo">Ca từ ${r.ca_vao}</span>` : '')}</td><td class="so" data-nhan="Kết thúc">${r.kq.ra || (r.kq.thieu ? html`<span class="nb-tre">Thiếu</span>` : '')}</td><td class="so" ${r.kq.dung ? html`data-nhan="Tạm dừng"` : ''}>${r.kq.dung ? NS.phut(r.kq.dung) : ''}</td><td class="so" ${r.kq.lam > 0 ? html`data-nhan="Tổng"` : ''}>${r.kq.lam > 0 ? NS.phut(r.kq.lam) : ''}</td>
        <td class="ca-dong nb-tre">${lech(r)}</td><td class="ca-dong">${don(r).length || r.kq.ngoai_vp ? html`${don(r)}${r.kq.ngoai_vp ? html`<span class="nb-loai">Chấm ngoài văn phòng</span>` : ''}` : ''}</td></tr>`)}</tbody></table>`
        : trong(q.nhom ? `Không có ai trong nhóm ${NHOM[q.nhom]?.[0].toLowerCase() || 'này'}` : 'Chưa có ai để xem', q.nhom ? '' : 'Phòng này chưa có người đang làm.', q.nhom ? html`<button type="button" class="nut" data-nhom="${q.nhom}">Xem mọi người</button>` : '')}</div>`);
    on(el, 'click', '[data-buoc]', b => doiNgay(congNgay(D.ngay, +b.dataset.buoc)));
    on(el, 'click', '[data-nay]', () => doiNgay(D.nay));
    on(el, 'change', '[name=ngay]', i => { if (i.value && i.value !== D.ngay) doiNgay(i.value); });
    on(el, 'click', '[data-nhom]', b => di(q, { nhom: q.nhom === b.dataset.nhom ? '' : b.dataset.nhom }));
    on(el, 'click', 'tr[data-id]', r => moO(r.dataset.id, D.ngay, () => App.lamMoi()));
  };

  /* ---------- Tab Cả tháng ---------- */
  const veThang = async (el, q, locPhong, nut) => {
    const trang = +q.trang || 1, moi = soDong(), D = await api.get('/tt/api/ns/bang/thang', { thang: q.thang, phong: q.phong, trang, moi }), t = D.thang;
    ve(nut, html`${D.duoc.excel ? html`<a class="nut" href="/tt/api/ns/bang/excel?thang=${t}${q.phong ? `&phong=${+q.phong}` : ''}" download>${icon('tai')}Tải Excel</a>` : ''}${D.duoc.mo ? html`<button type="button" class="nut" data-mo>Mở chốt</button>` : ''}${D.duoc.chot ? html`<button type="button" class="nut chinh" data-chot>${icon('khoa')}Chốt công</button>` : ''}`);
    const ngang = d => `${thu(d) === 0 ? 'cn' : ''} ${d === D.nay ? 'nay' : ''}`;
    const nhanh = r => [r.tong.vang && html`<span class="tt xau">Vắng ${NS.cong(r.tong.vang)}</span>`, r.tong.thieu && html`<span class="tt chu-y">Thiếu giờ ${r.tong.thieu}</span>`, r.tong.lan_muon && html`<span class="tt chu-y">Trễ ${r.tong.lan_muon}</span>`].filter(Boolean);
    ve(el, html`${NS.thanhThang(t, locPhong)}
      ${D.chot ? html`<p class="nhac tt-duoi">${icon('khoa')}<span>Đã chốt ${fmt.gio(D.chot.luc)}${D.chot.boi ? `, ${D.chot.boi}` : ''}. Số công không đổi nữa.${D.chot.con ? ` Lúc chốt còn ${D.chot.con} việc chưa xử lý, lý do: ${D.chot.ly_do}` : ''}</span></p>` : ''}
      ${D.nhac_chot ? html`<p class="nhac vang tt-duoi">${icon('canh')}<span>Công ${NS.chuThang(D.nhac_chot).toLowerCase()} chưa chốt. <a href="#bang-cong?tab=thang&amp;thang=${D.nhac_chot}">Xem và chốt</a></span></p>` : ''}
      ${D.ds.length ? html`<div class="bang nb-luoi">${phanTrang({ tong: D.tong, trang, moi })}<table><thead><tr><th class="nb-cot">Nhân viên</th><th class="phai-chu" title="Công hưởng lương trên công chuẩn của tháng">Công</th><th class="phai-chu" title="Số ngày vắng không đơn hoặc thiếu giờ">Cần xem</th>${D.cac_ngay.map(d => html`<th class="nb-o ${ngang(d)}" title="${D.le[d] || thuNgay(d)}"><small>${THU[thu(d)]}</small>${+d.slice(8)}</th>`)}</tr></thead>
        <tbody>${D.ds.map(r => html`<tr><td class="nb-cot"><button type="button" class="nb-ten" data-nguoi="${r.nv.id}">${NS.nguoi(r.nv, r.nv.phong)}</button></td><td class="phai-chu so"><b>${NS.cong(r.tong.luong)}</b><small>/ ${NS.cong(r.chuan)}</small></td><td class="phai-chu so">${r.can_xem ? html`<b class="qua-han">${r.can_xem}</b>` : html`<span class="mo">0</span>`}</td>
          ${D.cac_ngay.map(d => { const k = okL(r.nv, r.ngay[d]); return k ? html`<td class="nb-o nb-${lop(k)} ${ngang(d)}" data-o="${r.nv.id}:${d}" title="${r.nv.ten}, ${moTa(d, k)}">${kyHieu(k)}</td>` : html`<td class="nb-o nb-khong"></td>`; })}</tr>`)}</tbody></table></div>
        <ul class="nb-dt">${phanTrang({ tong: D.tong, trang, moi })}${D.ds.map(r => html`<li><button type="button" data-nguoi="${r.nv.id}">${NS.nguoi(r.nv, r.nv.phong)}<div class="nb-cong"><b class="so">${NS.cong(r.tong.luong)}</b><small class="so">/ ${NS.cong(r.chuan)} công</small></div>${nhanh(r).length ? html`<div class="nb-chip">${nhanh(r)}</div>` : ''}</button></li>`)}</ul>
        <p class="nb-giai">${CHU_GIAI.map(([k, t2, m]) => html`<span><i class="nb-o nb-${m}">${k}</i>${t2}</span>`)}</p>` : html`<div class="khoi">${trong('Tháng này chưa có ai trong bảng công')}</div>`}`);
    NS.ganThang(el, m => di(q, { thang: m === D.nay.slice(0, 7) ? '' : m }));
    on(el, 'click', '[data-o]', b => { const [nv, ngay] = b.dataset.o.split(':'); moO(nv, ngay, () => App.lamMoi()); });
    on(el, 'click', '[data-nguoi]', b => moNguoi(b.dataset.nguoi, t));
    on(nut, 'click', '[data-chot]', () => moChot(t));
    on(nut, 'click', '[data-mo]', () => hopMo(t));
  };

  App.page('bang-cong', {
    ten: 'Bảng công', icon: 'lich',
    async render(el, q) {
      const c = await NS.chung(), thang = q.tab === 'thang', co = new Set(c.nv.map(n => n.phong_id)), ph = c.phong.filter(p => co.has(p.id));
      ve(el, html`<div class="dau"><h1>Bảng công</h1><div class="nhom-nut" data-nut></div></div>
        <div class="tab gach"><button type="button" data-tab="" aria-pressed="${String(!thang)}">Theo ngày</button><button type="button" data-tab="thang" aria-pressed="${String(thang)}">Cả tháng</button></div><div data-than></div>`);
      const locPhong = ph.length > 1 ? chon('phong', ph.map(p => [p.id, p.ten]), q.phong, { rong: 'Mọi phòng', nhan: 'Phòng' }) : '';
      await (thang ? veThang : veNgay)($('[data-than]', el), q, locPhong, $('[data-nut]', el));
      on(el, 'click', '[data-tab]', b => App.diToi('bang-cong', NS.sach({ tab: b.dataset.tab, phong: q.phong })));
      on(el, 'change', '[name=phong]', s => di(q, { phong: s.value }));
      on(el, 'click', '.phan-trang [data-trang]', b => di(q, { trang: b.dataset.trang }));
      on(el, 'change', '.phan-trang [name=moi]', () => (q.trang ? di(q, {}) : App.lamMoi()));
    },
  });
})();
