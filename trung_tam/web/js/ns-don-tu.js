'use strict';
/* Nhân sự, mảng 3: đơn từ, nghỉ phép, ngày lễ. Máy chủ: ns_don_tu.py. Mở thẳng biểu mẫu: #don-tu?tao=<loại>&ngay=<ngày> */
(() => {
  const NGHI = ['phep', 'che_do', 'khong_luong'], CO_BUOI = [...NGHI, 'ngoai'], U = '/tt/api/ns/';
  const NHANH = [['phep', 'Nghỉ phép'], ['muon', 'Đi muộn'], ['ngoai', 'Làm ngoài'], ['sua_cong', 'Quên chấm công'], ['', 'Loại đơn khác']];
  const ngayCong = n => `${NS.cong(n)} ngày`;
  const khoang = d => d.tu === d.den ? thuNgay(d.tu) : `${fmt.ngayNgan(d.tu)} tới ${fmt.ngay(d.den)}`;
  /* Phần riêng của từng loại, đứng sau ngày */
  const rieng = d => CO_BUOI.includes(d.loai) ? [d.buoi && NS.BUOI[d.buoi].toLowerCase(), d.so_ngay && !d.buoi && d.tu !== d.den ? ngayCong(d.so_ngay) + ' công' : ''].filter(Boolean).join(', ')
    : d.loai === 'muon' ? d.gio_vao && `khoảng ${d.gio_vao} đến` : d.loai === 'som' ? d.gio_ra && `về lúc ${d.gio_ra}` : d.loai === 'them_gio' ? NS.phut(d.phut)
      : [d.gio_vao && `vào ${d.gio_vao}`, d.gio_ra && `ra ${d.gio_ra}`].filter(Boolean).join(', ');
  const cungNghi = ds => ds.map(c => `${c.ten} (${c.tu === c.den ? fmt.ngayNgan(c.tu) + (c.buoi ? ' ' + NS.BUOI[c.buoi].toLowerCase() : '') : `${fmt.ngayNgan(c.tu)} tới ${fmt.ngayNgan(c.den)}`}${c.trang_thai === 'cho' ? ', chờ duyệt' : ''})`).join(', ');
  const gioCo = g => g.vao || g.ra ? `vào ${g.vao || 'chưa có'}, ra ${g.ra || 'chưa có'}` : 'chưa có giờ nào';

  /* ---------- Biểu mẫu gửi đơn ---------- */
  const moDon = async (dau = {}) => {
    let cb = await api.get(U + 'don/chuan-bi', { nv: dau.nv });
    const hr = App.me.ns.hr, ds = hr ? (await NS.chung()).nv.filter(n => !n.nghi_viec || n.id === dau.nv) : [], toi = App.me.ns.nv_id;
    let luot = 0;
    const d = App.modal({
      tieuDe: 'Tạo đơn', huongDan: 'don-tu.gui', nut: 'Gửi đơn', rong: 'nd-hop',
      than: html`<div class="luoi">${hr ? o('Đơn của', NS.chonNV('nv_id', ds.map(n => n.id === toi ? { ...n, ten: 'Tôi', phong: '' } : n).sort((x, y) => (y.id === toi) - (x.id === toi)), dau.nv || toi)) : ''}
        <div class="${hr ? '' : 'ca'}">${o('Loại đơn', chon('loai', Object.entries(NS.DON), NS.DON[dau.loai] ? dau.loai : 'phep'))}</div></div>
        <div class="tt-cach" data-o></div>${o('Lý do', html`<textarea name="ly_do" rows="2" maxlength="500"></textarea>`, { goi: ' ' })}
        ${hr ? html`<label class="kiem" data-luon hidden><input type="checkbox" name="duyet_luon" checked>Duyệt luôn, không cần chờ</label>` : ''}
        <div class="nd-tinh" data-tinh aria-live="polite"></div><p class="nhac do tt-tren" role="alert" data-loi hidden></p>`,
      luu: async f => {
        const bao = $('[data-loi]', d); bao.hidden = true;
        try {
          const kq = await api.post(U + 'don/gui', { ...f, nv_id: f.nv_id ? +f.nv_id : undefined });
          App.toast(kq.trang_thai === 'duyet' ? 'Đã ghi nhận đơn' : 'Đã gửi đơn, chờ duyệt');
        } catch (e) { bao.textContent = e.message; bao.hidden = false; $('[data-tinh]', d).textContent = ''; bao.scrollIntoView({ block: 'nearest' }); throw e; }
        const xem = +(f.nv_id || toi) === toi ? 'toi' : 'tat-ca';
        App.diToi('don-tu', { tab: xem }); App.demViec();
      },
    });
    const f = () => App.form($('form', d)), ho = () => +(f().nv_id || toi) !== toi;
    const lichNgay = i => cb.ca.lich[new Date(i + 'T00:00').getDay() || 7];
    const them30 = (s, n) => { const p = +s.slice(0, 2) * 60 + +s.slice(3) + n; return `${String(Math.floor(p / 60)).padStart(2, '0')}:${String(p % 60).padStart(2, '0')}`; };

    /* Chỉ vẽ ô mà loại đơn đang chọn cần; đổi loại thì giữ ngày đã chọn nếu còn hợp */
    const veO = () => {
      const v = f(), loai = v.loai, dai = CO_BUOI.includes(loai), sua = loai === 'sua_cong', min = cb.lui[sua ? 'sua_cong' : ''], max = sua ? cb.nay : congNgay(cb.nay, 366);
      const macDinh = loai === 'phep' || loai === 'khong_luong' || loai === 'che_do' ? cb.ngay_ke : sua ? (lichNgay(congNgay(cb.nay, -1)) ? congNgay(cb.nay, -1) : cb.nay) : cb.nay;
      /* Mở đơn từ một ngày đã quá hạn gửi: giữ đúng ngày đó để máy chủ báo quá hạn, không lặng lẽ đổi sang ngày khác */
      const hop = i => i && i >= min && i <= max, quaHan = /^20\d\d-\d\d-\d\d$/.test(dau.ngay || '') && dau.ngay < min, tu = hop(v.tu) && d._chon ? v.tu : !d._chon && (quaHan || hop(dau.ngay)) ? dau.ngay : macDinh, den = dai && v.den >= tu ? v.den : tu, l = lichNgay(tu) || cb.ca.lich[1] || { vao: '08:30', ra: '17:30' };
      ve($('[data-o]', d), html`<div class="luoi ${dai ? 'nd-hai' : sua ? 'nd-ba' : 'nd-hai'}">
        ${o(dai ? 'Từ ngày' : 'Ngày', oNgay('tu', tu, { min, max }))}
        ${dai ? o('Đến ngày', oNgay('den', den, { min: tu, max })) : loai === 'muon' ? o('Dự kiến đến lúc', html`<input type="time" name="gio_vao" value="${them30(l.vao, 30)}">`, { goi: `Ca bắt đầu ${l.vao}` })
          : loai === 'som' ? o('Về lúc', html`<input type="time" name="gio_ra" value="${them30(l.ra, -60)}">`, { goi: `Hết ca ${l.ra}` })
          : loai === 'them_gio' ? o('Làm thêm', chon('phut', Array.from({ length: 16 }, (_, i) => [(i + 1) * 15, NS.phut((i + 1) * 15)]), 60))
          : html`${o('Giờ vào', html`<input type="time" name="gio_vao">`, { goi: ' ' })}${o('Giờ ra', html`<input type="time" name="gio_ra">`, { goi: ' ' })}`}</div>
        ${dai ? html`<div class="cac-chon nd-buoi" data-buoi role="radiogroup" aria-label="Buổi">${Object.entries(NS.BUOI).map(([k, t]) => html`<label class="the-chon"><input type="radio" name="buoi" value="${k}" ${k === (v.buoi || '') ? 'checked' : ''}>${t}</label>`)}</div>` : ''}`);
      $('[name=ly_do]', d).placeholder = loai === 'phep' ? 'Không bắt buộc' : { che_do: 'Ví dụ: cưới, tang, thai sản, ốm', sua_cong: 'Ví dụ: quên bấm kết thúc', them_gio: 'Ví dụ: đóng hàng đợt khuyến mãi', ngoai: 'Ví dụ: gặp khách ở đâu' }[loai] || 'Ngắn gọn';
      $('[name=ly_do]', d).closest('.o').querySelector('small')?.remove();
      hienBuoi(); tinh();
    };
    const hienBuoi = () => {
      const h = $('[data-buoi]', d); if (!h) return;
      const tu = $('[name=tu]', d).value, l = lichNgay(tu), an = tu !== $('[name=den]', d).value || !!l && !l.nghi_tu; /* ca liền không chia được buổi */
      h.hidden = an; for (const i of $$('input', h)) i.disabled = an;
    };
    const tinh = async () => {
      const v = f(), n = ++luot, h = $('[data-tinh]', d); $('[data-loi]', d).hidden = true;
      if (!v.tu || CO_BUOI.includes(v.loai) && !v.den) return ve(h, '');
      let k; try { k = await api.get(U + 'don/tinh', { loai: v.loai, tu: v.tu, den: v.den, buoi: v.buoi, phut: v.phut, gio_vao: v.loai === 'muon' ? v.gio_vao : '', gio_ra: v.loai === 'som' ? v.gio_ra : '', nv: v.nv_id }); } catch { return; }
      if (n !== luot || !d.isConnected) return;
      if (v.loai === 'sua_cong') { const g = k.gio || {}; for (const [ten, x] of [['gio_vao', g.vao], ['gio_ra', g.ra]]) { const s = $(`[name=${ten}]`, d)?.closest('.o').querySelector('small'); if (s) s.textContent = x ? `Đang ghi ${x}, đúng rồi thì để trống` : 'Chưa có giờ'; } }
      ve(h, k.loi ? html`<p class="nhac vang">${icon('canh')}<span>${k.loi}</span></p>` : html`${CO_BUOI.includes(v.loai) ? html`<p class="nd-kq"><b>${NGHI.includes(v.loai) ? 'Nghỉ' : 'Làm ngoài'} ${ngayCong(k.so)} công</b>${k.phep.map(p => html`<span>${k.phep.length > 1 ? `Phép ${p.nam}` : 'Phép'} còn lại <b>${ngayCong(p.con)}</b></span>`)}</p>` : ''}
        ${k.cung.length ? html`<p class="mo nho-chu">Cùng phòng cũng nghỉ: ${cungNghi(k.cung)}</p>` : ''}
        ${k.da_cham.length ? html`<p class="nhac vang">${icon('canh')}<span>Đã có chấm công ngày ${k.da_cham.map(fmt.ngayNgan).join(', ')}. Đơn được duyệt thì buổi nghỉ tính theo đơn, không theo giờ đã chấm.</span></p>` : ''}`);
    };
    on(d, 'change', '[name=loai]', veO);
    on(d, 'change', '[name=nv_id]', s => App.lam(null, async () => { cb = await api.get(U + 'don/chuan-bi', { nv: +s.value === toi ? '' : s.value }); const h = $('[data-luon]', d); h.hidden = !ho(); veO(); }));
    on(d, 'change', '[name=tu]', i => { d._chon = true; const e = $('[name=den]', d); if (!e) return; e.min = i.value; if (e.value < i.value || !e._doi) { e.value = i.value; e.nextElementSibling.textContent = thuNgay(i.value); } });
    on(d, 'change', '[name=den]', e => { d._chon = true; e._doi = true; });
    on(d, 'change', '[data-o] [name]', tre(() => { hienBuoi(); tinh(); }, 60));
    if (hr) $('[data-luon]', d).hidden = !ho();
    veO();
  };

  /* ---------- Duyệt, từ chối, rút, hủy ---------- */
  const duyet = async (ds, dong_y, tra_loi = '') => {
    const kq = await api.post(U + 'don/duyet', { ids: ds.map(x => x.id), dong_y, tra_loi });
    if (kq.xong.length) App.toast(`${dong_y ? 'Đã duyệt' : 'Đã từ chối'} ${ds.length === 1 ? 'đơn của ' + ds[0].nv.ten : kq.xong.length + ' đơn'}`);
    if (kq.loi.length) App.toast(`${kq.loi.length} đơn chưa duyệt được. ${kq.loi.map(e => e.loi).join('. ')}`, 'loi', { lau: 9000 });
  };
  const hoiLyDo = (tieuDe, nut, giai, lam) => {
    const d = App.modal({
      tieuDe, nut, rong: 'nho', huy: 'Quay lại', than: html`${giai ? html`<p class="mo tt-duoi">${giai}</p>` : ''}${o('Lý do', html`<textarea name="ly_do" rows="3" maxlength="500"></textarea>`, { bat: true, goi: 'Người gửi đơn đọc được lý do này' })}`,
      luu: async f => { if (!f.ly_do) throw new Error('Ghi lý do để người gửi biết'); await lam(f.ly_do); },
    });
    $('footer .chinh', d).classList.add('nguy');
    return d;
  };
  /* Bấm nút thì khóa cả thẻ, xong hoặc hỏng vì người khác đã xử lý đều lấy lại danh sách */
  const xuLy = (nut, r, xong) => App.lam(nut, async () => { try { await duyet([r], true); } catch (e) { if (e.ma === 409) xong(); throw e; } xong(); });
  const tuChoi = (r, xong) => hoiLyDo(`Từ chối đơn của ${r.nv.ten}`, 'Từ chối', `${NS.DON[r.loai]}, ${khoang(r)}`, async s => { try { await duyet([r], false, s); } catch (e) { if (e.ma === 409) xong(); throw e; } xong(); });
  const rutDon = async (r, xong) => {
    if (r.huy_duoc && !r.rut_duoc) return hoiLyDo('Hủy đơn đã duyệt', 'Hủy đơn', `${r.nv.ten}: ${NS.DON[r.loai]}, ${khoang(r)}. Công và phép của những ngày này được tính lại.`, async s => { await api.post(U + 'don/rut', { id: r.id, ly_do: s }); App.toast('Đã hủy đơn'); xong(); });
    if (!await App.hoi('Rút đơn này?', { nut: 'Rút đơn', nguy: true, giaiThich: `${NS.DON[r.loai]}, ${khoang(r)}. Rút xong vẫn gửi đơn khác được.` })) return;
    try { await api.post(U + 'don/rut', { id: r.id }); App.toast('Đã rút đơn'); } catch (e) { App.toast(e.message, 'loi'); }
    xong();
  };
  const nguCanh = r => html`${r.phep?.map(p => html`<li class="${p.du ? '' : 'qua-han'}">${p.du ? `Phép ${r.phep.length > 1 ? p.nam + ' ' : ''}còn ${ngayCong(p.con)} sau khi trừ đơn này` : `Không đủ phép năm ${p.nam}`}</li>`)}${r.cung ? html`<li class="${r.cung.length ? 'nd-trung' : ''}">${r.cung.length ? `Cùng phòng cũng nghỉ: ${cungNghi(r.cung)}` : 'Không ai cùng phòng nghỉ trùng ngày'}</li>` : ''}
    ${r.gio ? html`<li>Đang ghi: ${gioCo(r.gio)}</li>` : ''}${r.khoa ? html`<li class="qua-han">Công tháng này đã chốt, chỉ từ chối được</li>` : ''}`;
  const ketQua = r => r.trang_thai === 'cho' || !r.duyet_ten ? '' : `${{ duyet: 'Duyệt', tu_choi: 'Từ chối', huy: r.tra_loi ? 'Hủy' : 'Từng duyệt' }[r.trang_thai]} bởi ${r.duyet_ten}, ${fmt.gio(r.duyet_luc)}`;

  const chiTiet = (r, xong) => {
    const dong = [['Người gửi', NS.nguoi(r.nv)], ['Thời gian', html`<b>${khoang(r)}</b>${rieng(r) ? ', ' + rieng(r) : ''}`], CO_BUOI.includes(r.loai) && r.so_ngay ? ['Số công', ngayCong(r.so_ngay)] : null, ['Lý do', r.ly_do || html`<span class="mo">Không ghi</span>`], ['Gửi lúc', fmt.gio(r.tao)],
      ketQua(r) ? ['Kết quả', ketQua(r)] : null, r.tra_loi ? ['Trả lời', r.tra_loi] : null].filter(Boolean);
    const d = App.modal({
      tieuDe: NS.DON[r.loai], rong: 'nho', than: html`${NS.nhan(NS.TTD[r.trang_thai])}<dl class="nd-ct">${dong.map(([t, v]) => html`<dt>${t}</dt><dd>${v}</dd>`)}</dl>${r.duyet_duoc ? html`<ul class="nd-nc">${nguCanh(r)}</ul>` : ''}
        ${r.duyet_duoc || r.rut_duoc || r.huy_duoc ? html`<div class="nhom-nut nd-nut">${r.rut_duoc || r.huy_duoc ? html`<button type="button" class="nut" data-rut>${r.rut_duoc ? 'Rút đơn' : 'Hủy đơn'}</button>` : ''}${r.duyet_duoc ? html`<button type="button" class="nut" data-tu-choi>Từ chối</button><button type="button" class="nut chinh" data-duyet ${r.khoa ? 'disabled' : ''}>Duyệt</button>` : ''}</div>` : ''}`,
    });
    const het = () => { d.close(); xong(); };
    on(d, 'click', '[data-duyet]', b => xuLy(b, r, het)); on(d, 'click', '[data-tu-choi]', () => tuChoi(r, het)); on(d, 'click', '[data-rut]', () => rutDon(r, het));
  };

  /* Bảng đơn, dùng cho Của tôi (nguoi = false) và Tất cả */
  const bangDon = (d, trang, moi, nguoi, rong) => html`<div class="bang the nd-bang">${d.ds.length ? html`${phanTrang({ tong: d.tong, trang, moi })}<table><thead><tr>${nguoi ? html`<th>Người</th>` : ''}<th>Loại đơn</th><th>Thời gian</th><th>Lý do</th><th>Trạng thái</th>${nguoi ? '' : html`<th></th>`}</tr></thead><tbody>${d.ds.map(r => html`<tr data-id="${r.id}" tabindex="0" data-enter class="${r.trang_thai === 'cho' ? 'nd-cho' : ''}">
      ${nguoi ? html`<td class="dau-the">${NS.nguoi(r.nv)}</td>` : ''}<td class="${nguoi ? 'ca-dong' : 'dau-the'}"><div class="co-dd">${NS.hinh(r.loai)}<div><b>${NS.DON[r.loai]}</b><small class="nd-dd">${[khoang(r), rieng(r)].filter(Boolean).join(', ')}</small></div></div></td><td class="bo-dd">${khoang(r)}${rieng(r) ? html`<small>${rieng(r)}</small>` : ''}</td>
      <td class="ca-dong tt-xuong nd-ly ${r.ly_do || r.tra_loi ? '' : 'nd-an'}">${r.ly_do}${r.tra_loi ? html`<small>${r.duyet_ten || 'Trả lời'}: ${r.tra_loi}</small>` : ''}</td><td class="goc-the">${NS.nhan(NS.TTD[r.trang_thai])}</td>
      ${nguoi ? '' : html`<td class="phai-chu bo-dd">${r.rut_duoc ? html`<button type="button" class="nut be" data-rut="${r.id}">Rút đơn</button>` : ''}</td>`}</tr>`)}</tbody></table>` : trong(rong.tieu, rong.mo, rong.nut || '')}</div>`;
  const ganBang = (el, d, xong) => {
    const tim = id => d.ds.find(r => r.id === +id);
    on(el, 'click', 'tr[data-id]', (t, e) => { if (!e.target.closest('button')) chiTiet(tim(t.dataset.id), xong); });
    on(el, 'click', '[data-rut]', b => rutDon(tim(b.dataset.rut), xong));
  };

  /* Ai nghỉ 7 ngày tới: mỗi ngày một ô, đơn chờ duyệt viền đứt. Không ai nghỉ thì không vẽ */
  const tuanNghi = (tuan, gon = false) => { const nguoi = new Set((tuan || []).flatMap(n => n.ds.map(x => x.nv.id))); return nguoi.size ? Tam.the({ icon: 'lich', ten: 'Ai nghỉ 7 ngày tới', phu: `${nguoi.size} người, viền đứt là chờ duyệt`, nut: !gon && innerWidth <= 860 ? html`<button type="button" class="nd-mo" data-mo-tuan aria-expanded="${String(nho.lay('nd-tuan') === '1')}">${nguoi.size} người ${icon('xuong')}</button>` : '' }, html`<div class="nd-tuan ${gon ? 'gon' : ''}">${tuan.map((n, i) => html`<div class="${i ? '' : 'nay'} ${n.ds.length ? 'co' : ''}"><small>${i ? thuNgay(n.ngay).split(',')[0].replace('Chủ nhật', 'CN').replace(/Thứ (.+)/, (_, t) => 'T' + ({ Hai: 2, Ba: 3, Tư: 4, Năm: 5, Sáu: 6, Bảy: 7 })[t]) : 'Nay'}</small><b class="so">${+n.ngay.slice(8)}</b>
      ${n.le ? html`<em title="${n.le}">Lễ</em>` : n.ds.map(x => { const t = `${x.nv.ten}: ${NS.DON[x.loai]}${x.buoi ? ', ' + NS.BUOI[x.buoi].toLowerCase() : ''}, ${NS.TTD[x.trang_thai][0].toLowerCase()}`; return html`<a href="#don-tu?tab=tat-ca&amp;nv=${x.nv.id}&amp;thang=${n.ngay.slice(0, 7)}" class="${x.trang_thai === 'cho' ? 'cho' : ''}" title="${t}" aria-label="${t}">${chuDau(x.nv.ten, 'be', x.nv)}<span>${x.nv.ten}</span></a>`; })}</div>`)}</div>`) : ''; };
  const O_TT = [['', 'Tất cả đơn', 'chep', 'xanh'], ['cho', 'Chờ duyệt', 'dong_ho', 'cam'], ['duyet', 'Đã duyệt', 'xong', 'la'], ['tu_choi', 'Từ chối', 'dong', 'do'], ['huy', 'Đã rút', 'lui', 'xam']];
  const oTT = (d, q) => { const n = d.dem?.tt; if (!n) return ''; const tong = Object.values(n).reduce((a, b) => a + b, 0); return Tam.nhom({ thuoc: 'data-tt', dang: q.tt || '', nhan: 'Lọc theo trạng thái', ds: O_TT.map(([k, ten, i, mau]) => ({ khoa: k, ten, icon: i, mau: n[k] === 0 ? 'xam' : mau, so: k ? n[k] : tong })) }); };
  const loaiDon = (d, q) => { const n = d.dem?.loai || {}, ds = Object.keys(NS.DON).filter(k => n[k]).map(k => ({ khoa: k, ten: NS.DON[k], so: n[k], chu: fmt.so(n[k]) })).sort((a, b) => b.so - a.so); return ds.length ? Tam.dai({ icon: 'chep', ten: 'Đơn gì nhiều nhất', phu: 'Bấm để lọc', thuoc: 'data-loai', dang: q.loai, ds }) : ''; };

  /* ---------- Các tab ---------- */
  const TAB = {
    async toi(el, q, di) {
      const trang = +q.trang || 1, moi = soDong(), [cb, d] = await Promise.all([api.get(U + 'don/chuan-bi'), api.get(U + 'don', { xem: 'toi', trang, moi })]), p = cb.phep, le = cb.le[0];
      ve(el, html`<div class="nd-nhanh" aria-label="Tạo nhanh">${NHANH.map(([k, t]) => html`<button type="button" data-tao="${k}">${NS.hinh(k)}<span>${t}</span></button>`)}</div>
        <div class="dai-so nd-so">${oSo({ ten: 'Phép còn', so: ngayCong(p.con), phu: `trong ${NS.cong(p.quyen + p.sua)} ngày năm ${cb.nam}, đã nghỉ ${NS.cong(p.dung)}${p.cho ? `, chờ duyệt ${NS.cong(p.cho)}` : ''}`, tia: NS.thanhPhep(p), chinh: true, giai: `Đã tích tới tháng này ${ngayCong(p.tich)}` })}${cb.don_cho ? oSo({ ten: 'Đang chờ duyệt', so: `${cb.don_cho} đơn`, icon: 'dong_ho', mau: 'vang' }) : ''}
          ${le ? oSo({ ten: 'Lễ sắp tới', so: fmt.ngayNgan(le.ngay), phu: le.ten, icon: 'lich', mau: 'do' }) : ''}</div>
        ${bangDon(d, trang, moi, false, { tieu: 'Bạn chưa gửi đơn nào', mo: 'Bấm một nút ở trên, chọn ngày rồi gửi.' })}`);
      ganBang(el, d, () => App.lamMoi());
    },
    async duyet(el, q, di) {
      const trang = +q.trang || 1, moi = soDong(), [d, dn] = await Promise.all([api.get(U + 'don', { xem: 'duyet', trang, moi }), App.la('chu') ? api.get(U + 'cong/ca-de-nghi') : { ds: [] }]), xong = () => App.lamMoi(), tim = b => d.ds.find(r => r.id === +b.closest('[data-id]').dataset.id), nhieu = d.ds.filter(r => !r.khoa).length > 1;
      if (!d.ds.length && trang > 1) return di({ trang: '' });
      ve(el, html`<div data-de-nghi></div>${d.ds.length ? html`${tuanNghi(d.tuan)}${phanTrang({ tong: d.tong, trang, moi })}${nhieu ? html`<div class="nd-chon"><label class="kiem"><input type="checkbox" data-het>Chọn hết</label><button type="button" class="nut chinh be" data-nhieu hidden></button></div>` : ''}
        <div class="nd-luoi">${d.ds.map(r => html`<article class="khoi nd-the" data-id="${r.id}"><header>${NS.nguoi(r.nv)}${nhieu && !r.khoa ? html`<label class="nd-tick"><input type="checkbox" data-c aria-label="Chọn đơn của ${r.nv.ten}"></label>` : ''}</header>
          <div class="nd-viec">${NS.hinh(r.loai)}<div><span class="nd-loai">${NS.DON[r.loai]}</span><b class="nd-ngay">${khoang(r)}</b>${rieng(r) ? html`<span>${rieng(r)}</span>` : ''}</div></div>${r.ly_do ? html`<p class="tt-xuong">${r.ly_do}</p>` : ''}<ul class="nd-nc">${nguCanh(r)}</ul>
          <footer><button type="button" class="nut" data-tu-choi>Từ chối</button><button type="button" class="nut chinh" data-duyet ${r.khoa ? 'disabled' : ''}>Duyệt</button></footer></article>`)}</div>`
        : html`${tuanNghi(d.tuan)}${dn.ds.length ? '' : html`<div class="khoi">${trong('Không còn đơn nào chờ bạn', 'Có đơn mới thì số sẽ hiện ở mục Đơn từ trên menu.')}</div>`}`}`);
      NS.deNghiCa($('[data-de-nghi]', el), dn.ds, () => { NS.bo(); App.demViec(); xong(); });
      on(el, 'click', '[data-mo-tuan]', b => { const mo = b.getAttribute('aria-expanded') !== 'true'; b.setAttribute('aria-expanded', String(mo)); nho.dat('nd-tuan', mo ? '1' : '0'); });
      const chon_ = () => $$('[data-c]:checked', el), dat = () => { const n = chon_().length, b = $('[data-nhieu]', el); b.hidden = !n; b.textContent = `Duyệt ${n} đơn đã chọn`; $('[data-het]', el).checked = n === $$('[data-c]', el).length; };
      on(el, 'change', '[data-c]', dat); on(el, 'change', '[data-het]', h => { for (const c of $$('[data-c]', el)) c.checked = h.checked; dat(); });
      on(el, 'click', '[data-nhieu]', b => App.lam(b, async () => { await duyet(chon_().map(tim), true); xong(); }));
      on(el, 'click', '[data-duyet]', b => xuLy(b, tim(b), xong)); on(el, 'click', '[data-tu-choi]', b => tuChoi(tim(b), xong));
    },
    async 'tat-ca'(el, q, di) {
      const t = /^20\d\d-(0[1-9]|1[0-2])$/.test(q.thang) ? q.thang : NS.thangNay(), trang = +q.trang || 1, moi = soDong(), [y, m] = t.split('-').map(Number);
      const [c, d] = await Promise.all([NS.chung(), api.get(U + 'don', { xem: 'tat-ca', tu: t + '-01', den: `${t}-${new Date(y, m, 0).getDate()}`, nv: q.nv, loai: q.loai, tt: q.tt, trang, moi })]);
      const loc = q.nv || q.loai || q.tt;
      ve(el, html`<div class="nd-thanh">${NS.thanhThang(t)}<div class="loc">${NS.chonNV('nv', c.nv.filter(n => n.id !== c.toi || c.hr || App.la('lanh_dao', 'ke_toan')), q.nv, { rong: innerWidth > 860 ? 'Tất cả nhân viên' : 'Người', nhan: 'Người' })}${chon('loai', Object.entries(NS.DON), q.loai, { rong: 'Tất cả loại đơn', nhan: 'Loại đơn' })}${NS.nutHinh('don-tu')}</div></div>
        ${oTT(d, q)}${NS.khoiHinh('don-tu', 'Đơn trong tháng', Tam.luoi([loaiDon(d, q), t === NS.thangNay() ? tuanNghi(d.tuan, true) : '']))}
        ${bangDon(d, trang, moi, true, loc ? { tieu: 'Không có đơn nào khớp', mo: 'Thử bỏ bớt điều kiện lọc hoặc đổi tháng.', nut: html`<button type="button" class="nut" data-bo-loc>Bỏ lọc</button>` } : { tieu: 'Chưa có đơn nào trong tháng này', mo: 'Đổi tháng ở trên để xem đơn trước đó hoặc sắp tới.' })}`);
      $('[data-thang-doi="1"]', el).disabled = t >= NS.congThang(NS.thangNay(), 12); /* đơn xin cho tháng sau cũng phải xem được */
      NS.ganThang(el, v => di({ thang: v === NS.thangNay() ? '' : v, trang: '' })); ganBang(el, d, () => App.lamMoi());
      NS.ganHinh(el); on(el, 'click', '[data-tt]', b => di({ tt: b.dataset.tt, trang: '' })); on(el, 'click', '[data-loai]', b => di({ loai: b.dataset.loai === q.loai ? '' : b.dataset.loai, trang: '' }));
      for (const k of ['nv', 'loai']) on(el, 'change', `.loc [name=${k}]`, s => di({ [k]: s.value, trang: '' }));
      on(el, 'click', '[data-bo-loc]', () => di({ nv: '', loai: '', tt: '', trang: '' }));
    },
    async phep(el, q, di) {
      const trang = +q.trang || 1, moi = soDong(), namNay = new Date().getFullYear(), nam = +q.nam || namNay, [p, l] = await Promise.all([api.get(U + 'phep', { nam, trang, moi }), api.get(U + 'le', { nam })]), xong = () => App.lamMoi();
      ve(el, html`<div class="o-luoi"><section class="khoi r8"><div class="khoi-dau"><div><h2>Phép năm ${nam}</h2><p class="nho-chu">Mức chung ${ngayCong(p.cai.phep_nam)}${p.cai.tham_nien ? `, thêm 1 ngày mỗi ${p.cai.tham_nien} năm làm việc` : ''}</p></div><div class="tab" role="group" aria-label="Năm">${[namNay - 1, namNay, namNay + 1].map(n => html`<button type="button" data-nam="${n}" aria-pressed="${String(n === nam)}">${n}</button>`)}</div><button type="button" class="nut be" data-chuan>Đổi mức chung</button></div>
          <div class="bang the nd-phep">${phanTrang({ tong: p.tong, trang, moi })}${p.ds.length ? html`<table><thead><tr><th>Người</th><th><span class="an-chu">Đã nghỉ và còn lại</span></th><th class="phai-chu">Được nghỉ</th><th class="phai-chu">Đã nghỉ</th><th class="phai-chu">Đang chờ</th><th class="phai-chu">Còn</th></tr></thead><tbody>${p.ds.map(n => html`<tr data-id="${n.nv.id}" tabindex="0" data-enter>
            <td class="dau-the">${NS.nguoi(n.nv, n.rieng != null ? `Mức riêng ${ngayCong(n.rieng)}` : undefined)}</td><td class="ca-dong nd-tp" title="Xám là đã nghỉ, vàng là đang chờ, xanh là còn lại">${NS.thanhPhep(n)}</td><td class="so phai-chu" data-nhan="Được nghỉ">${NS.cong(n.quyen + n.sua)}${n.sua ? html`<small>gồm ${n.sua > 0 ? '+' : ''}${NS.cong(n.sua)}</small>` : ''}</td><td class="so phai-chu" data-nhan="Đã nghỉ">${NS.cong(n.dung)}</td><td class="so phai-chu" data-nhan="Đang chờ">${NS.cong(n.cho)}</td><td class="so phai-chu goc-the"><b class="${n.con < 0 ? 'qua-han' : 'nd-du'}"><span class="nd-con">Còn </span>${NS.cong(n.con)}</b></td></tr>`)}</tbody></table>` : trong('Chưa có ai trong năm này')}</div></section>
        <section class="khoi r4"><div class="khoi-dau"><h2>Ngày lễ ${nam} ${dem(l.tong)}</h2><button type="button" class="nut be" data-them-le>${icon('them')}Thêm</button></div>
          ${l.thieu ? html`<button type="button" class="nut nd-dien" data-dien>Điền sẵn ${l.thieu} ngày cố định</button>` : ''}
          ${l.nhac.length ? html`<p class="nhac vang tt-duoi">${icon('lich')}<span>Chưa có ${l.nhac.join(', ')}. Nhập theo lịch nghỉ nhà nước công bố.</span></p>` : ''}
          ${l.ds.length ? html`<ul class="nd-le">${l.ds.map(i => html`<li><div><b>${i.ten}</b><small>${thuNgay(i.ngay)}</small></div>${i.khoa ? html`<span class="mo nho-chu">Đã chốt</span>` : html`<button type="button" class="nut-icon" data-bo-le="${i.ngay}" aria-label="Bỏ ${i.ten} ${fmt.ngay(i.ngay)}">${icon('xoa')}</button>`}</li>`)}</ul>` : ''}</section></div>`);
      on(el, 'click', '[data-nam]', b => di({ nam: +b.dataset.nam === namNay ? '' : b.dataset.nam, trang: '' }));
      on(el, 'click', '[data-dien]', b => App.lam(b, async () => { const k = await api.post(U + 'le', { viec: 'dien', nam }); App.toast(`Đã điền ${k.them} ngày lễ${k.khoa ? `, bỏ qua ${k.khoa} ngày thuộc tháng đã chốt` : ''}`); xong(); }));
      on(el, 'click', '[data-bo-le]', async b => { const i = l.ds.find(x => x.ngay === b.dataset.boLe); if (await App.hoi(`Bỏ ${i.ten} ${fmt.ngay(i.ngay)}?`, { nut: 'Bỏ ngày lễ', nguy: true, giaiThich: 'Ngày này trở lại là ngày làm bình thường. Đơn nghỉ chạm ngày này sẽ tính lại số ngày.' })) App.lam(b, async () => { await api.post(U + 'le', { viec: 'bo', ngay: i.ngay }); xong(); }, 'Đã bỏ ngày lễ'); });
      on(el, 'click', '[data-them-le]', () => {
        const d = App.modal({
          tieuDe: 'Thêm ngày lễ', nut: 'Thêm', rong: 'nho', than: html`${o('Tên ngày lễ', html`<input name="ten" maxlength="60" list="nd-ten-le" value="${l.nhac.find(x => x.startsWith('Tết') || x.startsWith('Giỗ')) || ''}"><datalist id="nd-ten-le"><option>Tết Nguyên đán</option><option>Giỗ Tổ Hùng Vương</option><option>Quốc khánh</option><option>Nghỉ bù</option></datalist>`)}
            <div class="luoi nd-hai tt-tren">${o('Từ ngày', oNgay('ngay', '', { min: `${nam}-01-01`, max: `${nam}-12-31` }))}${o('Đến ngày', oNgay('den', ''))}</div>`,
          luu: async f => { const k = await api.post(U + 'le', { viec: 'them', ...f }); App.toast(`Đã thêm ${k.them} ngày lễ`); xong(); },
        });
        on(d, 'change', '[name=ngay]', i => { const e = $('[name=den]', d); e.min = i.value; if (e.value < i.value) { e.value = i.value; e.nextElementSibling.textContent = thuNgay(i.value); } });
      });
      on(el, 'click', '[data-chuan]', () => App.modal({
        tieuDe: 'Mức phép chung', rong: 'nho', than: html`<div class="luoi nd-hai">${o('Số ngày mỗi năm', html`<input name="phep_nam" inputmode="decimal" value="${NS.cong(p.cai_nay.phep_nam)}">`)}${o('Thêm 1 ngày sau mỗi (năm)', html`<input name="tham_nien" inputmode="numeric" value="${p.cai_nay.tham_nien}">`, { goi: '0 là không cộng thâm niên' })}</div><p class="mo nho-chu tt-tren">Áp dụng từ năm ${p.nam_nay} cho mọi người chưa đặt mức riêng. Các năm trước giữ mức cũ. Người vào giữa năm được tính theo số tháng làm.</p>`,
        luu: async f => { await hoiAm(van_luu => api.post(U + 'phep', { viec: 'chuan', ...f, van_luu })); App.toast('Đã lưu mức phép chung'); xong(); },
      }));
      on(el, 'click', 'tr[data-id]', t => suaPhep(p.ds.find(n => n.nv.id === +t.dataset.id), nam, p.cai, xong));
    },
  };

  /* Mức mới làm phép của ai âm thì máy chủ trả 409 và chưa lưu: hỏi lại, đồng ý mới gửi kèm van_luu */
  const hoiAm = async gui => {
    try { await gui(false); } catch (e) {
      if (e.ma !== 409) throw e;
      if (!await App.hoi('Phép còn sẽ bị âm, vẫn lưu?', { nut: 'Vẫn lưu', nguy: true, giaiThich: e.message + '.' })) throw new Error('Chưa lưu mức phép');
      await gui(true);
    }
  };

  /* Một người: cộng trừ phép (việc hay làm) và mức riêng, lưu một lần */
  const suaPhep = (n, nam, cai, xong) => App.modal({
    tieuDe: `Phép ${nam} của ${n.nv.ten}`, rong: 'nho', than: html`<p class="nd-kq"><b>Còn ${ngayCong(n.con)}</b><span>Được nghỉ ${NS.cong(n.quyen + n.sua)}, đã nghỉ ${NS.cong(n.dung)}, đang chờ ${NS.cong(n.cho)}</span></p>
      <div class="luoi nd-hai tt-cach">${o('Cộng hoặc trừ (ngày)', html`<input name="so" inputmode="text" placeholder="Ví dụ 1 hoặc -0,5">`)}${o('Mức riêng mỗi năm', html`<input name="phep_nam" inputmode="decimal" value="${n.rieng != null ? NS.cong(n.rieng) : ''}" placeholder="Theo mức chung">`)}</div>${o('Lý do cộng trừ', html`<input name="ly_do" maxlength="200" placeholder="Ví dụ: thưởng, chuyển phép năm trước">`)}
      ${n.lich_su.length ? html`<h3 class="nd-h3">Đã cộng trừ</h3><ul class="nd-le">${n.lich_su.map(i => html`<li><div><b>${i.so > 0 ? '+' : ''}${NS.cong(i.so)}</b> ${i.ly_do}<small>${i.boi}, ${fmt.ngay(i.luc)}</small></div></li>`)}</ul>` : ''}`,
    luu: async f => {
      const doi = f.phep_nam !== (n.rieng != null ? NS.cong(n.rieng) : '');
      if (!f.so && !doi) throw new Error('Chưa có gì thay đổi');
      if (f.so && !f.ly_do) throw new Error('Ghi lý do cộng trừ phép');
      if (doi) {
        await hoiAm(van_luu => api.post(U + 'phep', { viec: 'rieng', nv_id: n.nv.id, nam, phep_nam: f.phep_nam, van_luu }));
        n.rieng = f.phep_nam === '' ? null : +f.phep_nam.replace(',', '.');
      }
      if (f.so) await api.post(U + 'phep', { viec: 'sua', nv_id: n.nv.id, nam, so: f.so, ly_do: f.ly_do });
      App.toast('Đã lưu phép'); xong();
    },
  });

  App.page('don-tu', {
    ten: 'Đơn từ', icon: 'chep',
    async render(el, q) {
      const ns = App.me.ns, cho = (await api.get(U + 'dem')).don, xemHet = ns.hr || ns.ql || App.la('lanh_dao', 'ke_toan');
      const chung = QT || !App.laQT(); /* người quản trị duyệt đơn ở /admin, khu làm việc chỉ có đơn của mình */
      const tabs = [ns.nv_id && !QT && ['toi', 'Của tôi'], chung && (ns.hr || ns.ql) && ['duyet', 'Chờ duyệt'], chung && xemHet && ['tat-ca', 'Tất cả'], QT && ns.hr && ['phep', html`<span class="ns-dai">Ngày lễ và phép</span><span class="nd-ngan">Lễ, phép</span>`]].filter(Boolean);
      const co = k => tabs.some(t => t[0] === k), tab = co(q.tab) ? q.tab : cho && co('duyet') ? 'duyet' : tabs[0]?.[0];
      if (!tab) return ve(el, html`<div class="khoi">${trong('Tài khoản này chưa có hồ sơ nhân viên', 'Nhờ Quản trị nhân sự nối hồ sơ để gửi đơn.')}</div>`);
      const di = them => App.diToi('don-tu', NS.sach({ ...q, tab, tao: '', ngay: '', ...them }));
      ve(el, html`<div class="dau nd-dau ${tabs.length > 1 ? 'nd-co-tab ns-dau-tab' : tab === 'toi' ? 'nd-an-nut' : ''}"><h1>Đơn từ</h1>${tabs.length > 1 ? html`<div class="tab">${tabs.map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${t} ${k === 'duyet' && cho ? html`<em class="ns-dem so">${cho}</em>` : ''}</button>`)}</div>` : ''}${QT && !ns.hr ? '' : html`<button type="button" class="nut chinh ${tab === 'toi' ? 'nd-an-nut' : ''}" data-tao aria-label="Tạo đơn">${icon('them')}<span class="ns-dai">Tạo đơn</span></button>`}</div><div data-than></div>`);
      const than = $('[data-than]', el);
      on(el, 'click', '[data-tab]', b => App.diToi('don-tu', { tab: b.dataset.tab }));
      on(el, 'click', '[data-tao]', b => App.lam(b, () => moDon({ loai: b.dataset.tao })));
      on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '.phan-trang [name=moi]', () => di({ trang: '' }));
      await TAB[tab](than, q, di);
      if (q.tao && location.hash.includes('tao=')) { history.replaceState(history.state, '', '#don-tu?tab=' + tab); setTimeout(() => moDon({ loai: q.tao, ngay: q.ngay }).catch(e => App.toast(e.message, 'loi'))); }
    },
  });
})();
