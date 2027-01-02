'use strict';
/* Báo cáo Phân tích: việc nên làm do máy tìm ra, mẫu báo cáo chọn sẵn, và phần tự chỉnh. Số do bc_tuy_chinh.py, bc_de_xuat.py tính */
(() => {
  const MUC = { gap: ['Cần xem ngay', 'xau'], nen: ['Nên xem', 'chu-y'], co_hoi: ['Cơ hội', 'tot'] }, HIEN = 4;
  const KIEU = [['', 'Tự chọn'], ['cot', 'Cột'], ['duong', 'Đường'], ['ngang', 'Thanh ngang'], ['bang', 'Chỉ bảng số']], TG = ['ngay', 'tuan', 'thang', 'quy'];
  const xem = { id: '', ch: null, ten: '' }; /* báo cáo đang xem, nhớ khi đổi kỳ */
  let khai = null;
  const cs = k => khai.chi_so.find(c => c.k === k), chieu = k => khai.chieu.find(c => c[0] === k)?.[1] || '';
  const so = (k, v) => { const d = cs(k)?.dang; return v == null ? '–' : d === 'tien' ? fmt.tien(v) : d === 'pt' ? v.toLocaleString('vi-VN') + '%' : d === 'le' ? v.toLocaleString('vi-VN') : fmt.so(v); };
  /* Còn đơn thiếu món, món chưa nối mã hoặc chưa có giá vốn thì các số này để trống, nói rõ là thiếu chứ không ra lãi */
  const VON = ['von', 'lai', 'tl_lai', 'tran_qc', 'lai_sau_qc'], thieuVon = (k, v, thieu) => v == null && thieu && VON.includes(k), soVon = (k, v, thieu) => thieuVon(k, v, thieu) ? html`<span class="mo" title="Đơn thiếu món, món chưa nối mã hoặc chưa có giá vốn">Thiếu ${fmt.so(thieu)} đơn</span>` : so(k, v);
  const gon = (k, v) => v == null ? '–' : cs(k).dang === 'tien' ? BD.tienGon(v) : so(k, v);
  const doi = (k, nay, cu) => nay == null || cu == null ? '' : doiKy(nay, cu, { nguoc: !!cs(k).nguoc, diem: cs(k).dang === 'pt' });
  const nhom = (ds, i) => ds.reduce((o, d) => { (o[d[i]] ||= []).push(d); return o; }, {});

  /* ---------- Việc nên làm ---------- */
  const veDeXuat = (host, d, het) => ve(host, d.ds.length ? html`<ul class="tc-viec">${d.ds.slice(0, het ? 99 : HIEN).map((v, i) => html`<li><span class="tt ${MUC[v.muc][1]}">${MUC[v.muc][0]}</span><div><b>${v.tieu}</b><p>${v.vi} ${v.lam}</p>${v.tien_chu && v.tien ? html`<small>Khoảng ${BD.tienGon(Math.abs(v.tien))} ${v.tien_chu}</small>` : ''}</div>
      <button type="button" class="nut be" data-xem-viec="${i}">${v.treo ? 'Xem đơn' : 'Xem số'}</button></li>`)}</ul>${!het && d.ds.length > HIEN ? html`<button type="button" class="nut phu be" data-het>Xem thêm ${d.ds.length - HIEN} gợi ý</button>` : ''}`
    : BCB.trong(d.du ? 'Chưa thấy chỗ nào lệch rõ.' : 'Chưa đủ đơn để đưa ra gợi ý, cần ít nhất 30 đơn.'));

  /* ---------- Danh sách đơn sau một dòng ---------- */
  const banDon = ds => html`<div class="bang the"><table><thead><tr><th>Đơn</th><th>Mua gì</th><th class="phai-chu">Tiền</th><th>Trạng thái</th></tr></thead><tbody>${ds.map(r => html`<tr><td class="dau-the so">${r.kh ? html`<button type="button" class="bcb-lk" data-mo="${r.kh}">${r.ma}</button>` : r.ma}<small>${fmt.gio(r.luc)}</small></td>
    <td data-nhan="Mua gì">${r.hang || (r.de_so ? 'Chỉ để lại số' : '–')}<small>${[r.nguon, r.nguoi, r.tinh, r.hang_vc].filter(Boolean).join(', ')}</small></td><td class="phai-chu so" data-nhan="Tiền">${fmt.tien(r.tien)}</td><td class="goc-the">${nhanTT(r.tt)}${r.ly_do ? html`<small>${r.ly_do}</small>` : ''}</td></tr>`)}</tbody></table></div>`;
  function moDon(ten, loc, ch, treo = '') {
    let moi = soDong();
    const h = App.modal({ tieuDe: ten, rong: 'rong', than: html`<div data-don></div>` }), host = $('[data-don]', h);
    const tai = trang => App.nap(host, async () => { const r = await api.get('/api/bao_cao/tuy_chinh/don', { ...loc, ch: JSON.stringify(ch), treo, trang, moi_trang: moi }); ve(host, r.ds.length ? html`<p class="mo">${fmt.so(r.tong)} đơn, ${fmt.tien(r.tien)}</p>${phanTrang({ tong: r.tong, trang: r.trang, moi })}${banDon(r.ds)}` : BCB.trong('Không có đơn nào.')); }).catch(e => App.toast(e.message, 'loi'));
    on(host, 'click', '[data-trang]', b => tai(+b.dataset.trang)); on(host, 'change', '[name=moi]', s => { moi = +s.value; tai(1); });
    on(host, 'click', '[data-mo]', b => { h.dong(); App.moKhach(+b.dataset.mo); });
    tai(1);
  }

  /* Số nào oSo đoán icon chưa đúng thì khai ở đây */
  const HINH = { lai: ['tien', 'la'], lai_sau_qc: ['tien', 'la'], tl_mat: ['lui', 'do'] };
  /* ---------- Bảng, biểu đồ ---------- */
  const bang = (d, ds) => html`<div class="bang the tc-bang"><table><thead><tr><th>${chieu(d.ch.dong)}</th>${d.ch.so.map(k => html`<th class="phai-chu" title="${cs(k).giai}">${cs(k).ten}</th>`)}</tr></thead><tbody>${ds.map(r => r.tong ? html`<tr class="tc-tong dong-tong"><td class="dau-the">Tổng</td>${d.ch.so.map(k => html`<td class="phai-chu so" data-nhan="${cs(k).ten}">${soVon(k, r.so[k], d.don_thieu)}</td>`)}</tr>` : html`<tr>
    <td class="dau-the"><button type="button" class="bcb-lk" data-dong-don="${r.k}" title="${r.ten}">${r.ten}</button></td>${d.ch.so.map(k => html`<td class="phai-chu so" data-nhan="${cs(k).ten}">${k === d.ch.o && r.so[k] > 0 ? BD.oVach(so(k, r.so[k]), r.so[k], Math.max(...d.dong.map(x => x.so[k] || 0))) : soVon(k, r.so[k], r.don_thieu)}${r.truoc ? html`<small>${doi(k, r.so[k], r.truoc[k])}</small>` : ''}</td>`)}</tr>`)}</tbody></table></div>`;
  const cheo = (d, ds) => { const k = d.ch.o, { cot } = d.cheo, o = ds.map(r => d.cheo.so[r.k].map(v => v?.[0] ?? null)), max = Math.max(0, ...d.dong.flatMap(r => (d.cheo.so[r.k] || []).map(v => v?.[0] || 0)));
    return html`<div class="bang tc-cheo"><table><thead><tr><th>${chieu(d.ch.dong)}</th>${cot.map(c => html`<th class="phai-chu">${c[1]}</th>`)}<th class="phai-chu">Tổng</th></tr></thead><tbody>${ds.map((r, i) => html`<tr><td title="${r.ten}">${r.ten}</td>${o[i].map((v, j) => html`<td class="phai-chu so" style="--dam:${max && v > 0 ? Math.round(v / max * 42) : 0}%" title="${cot[j][1]}: ${fmt.so(d.cheo.so[r.k][j]?.[1] || 0)} lượt đặt">${v ? gon(k, v) : v === 0 ? '0' : d.cheo.so[r.k][j] && VON.includes(k) ? '–' : ''}</td>`)}<td class="phai-chu so"><b>${gon(k, r.so[k])}</b></td></tr>`)}
      <tr class="tc-tong dong-tong"><td>Tổng</td>${d.cheo.tong.map(v => html`<td class="phai-chu so">${gon(k, v)}</td>`)}<td class="phai-chu so">${gon(k, d.tong[k])}</td></tr></tbody></table></div>`; };
  function veHinh(host, d) {
    const k = d.ch.o, tg = d.thu_tu, kieu = d.ch.kieu || (TG.includes(d.ch.dong) && d.dong.length > 12 ? 'duong' : tg ? 'cot' : 'ngang'), ds = d.dong.filter(r => r.so[k] != null);
    if (kieu === 'bang' || d.cheo || ds.length < 2) return host.remove();
    const dang = { tien: 'tien', pt: 'pt' }[cs(k).dang] || 'so';
    if (kieu === 'ngang' || !tg) return ve(host, BD.ngang([...ds].sort((a, b) => b.so[k] - a.so[k]).slice(0, 8).map(r => ({ ten: r.ten, so: r.so[k] })), { dang: v => gon(k, v) }));
    const nhan = TG.includes(d.ch.dong) ? ds.map(r => d.ch.dong === 'ngay' ? fmt.ngayNgan(r.k) : r.ten) : ds.map(r => r.ten);
    ve(host, html`<div class="bcb-do"></div>`); BD[kieu === 'duong' ? 'duong' : 'cot']($('.bcb-do', host), { nhan, loat: [{ ten: cs(k).ten, so: ds.map(r => r.so[k]) }], dang, cao: 220, moTa: `${cs(k).ten} theo ${chieu(d.ch.dong)}` });
  }

  /* ---------- Tự chỉnh ---------- */
  const oChieu = (ten, gt, rong) => html`<select name="${ten}">${rong ? html`<option value="">${rong}</option>` : ''}${Object.entries(nhom(khai.chieu, 2)).map(([n, ds]) => html`<optgroup label="${n}">${ds.map(([k, t]) => html`<option value="${k}" ${k === gt ? 'selected' : ''}>${t}</option>`)}</optgroup>`)}</select>`;
  function moChinh(loc, xong) {
    const ch = structuredClone(xem.ch), dang = khai.luu.find(b => b.id === xem.id && b.cua_toi), nCS = Object.entries(khai.chi_so.reduce((x, c) => { (x[c.nhom] ||= []).push(c); return x; }, {}));
    const locDau = Object.entries(ch.loc)[0] || ['', []];
    const h = App.modal({
      tieuDe: 'Tự chỉnh báo cáo', rong: 'rong', nut: 'Xem báo cáo',
      than: html`<div class="luoi">${o('Mỗi dòng là', oChieu('dong', ch.dong))}${o('Chia cột theo', oChieu('cot', ch.cot, 'Không chia'))}${o('Chỉ lấy', oChieu('loc_chieu', locDau[0], 'Tất cả đơn'))}${o('Tính theo ngày nào', chon('moc', khai.moc, ch.moc))}</div>
        <div class="cac-chon tc-loc" data-loc></div>
        <fieldset class="tc-cs"><legend>Xem những số nào</legend>${nCS.map(([n, ds]) => html`<div><b>${n}</b><div class="cac-chon">${ds.map(c => html`<label class="the-chon" title="${c.giai}"><input type="checkbox" name="so" data-ds value="${c.k}" ${ch.so.includes(c.k) ? 'checked' : ''}>${c.ten}</label>`)}</div></div>`)}</fieldset>
        <div class="luoi">${o('Xếp theo', html`<select name="o"></select>`)}${o('Kiểu hình', chon('kieu', KIEU, ch.kieu))}${o('Lưu thành báo cáo của tôi', html`<input name="ten" maxlength="60" value="${dang?.ten || ''}" autocomplete="off" placeholder="Để trống nếu chỉ xem">`)}${khai.chung_duoc ? html`<label class="cong-tac tc-chung"><span>Cho cả đội cùng xem</span><input type="checkbox" role="switch" name="chung" ${dang?.chung ? 'checked' : ''}></label>` : ''}</div>`,
      luu: async v => {
        if (!v.so.length) throw new Error('Chọn ít nhất một số');
        if (v.loc_chieu && !v.loc_gt?.length) throw new Error('Chọn ít nhất một mục ở phần Chỉ lấy, hoặc đổi về Tất cả đơn');
        const { [v.loc_chieu]: _, ...khac } = ch.loc, moi = { dong: v.dong, cot: v.cot, so: v.so, o: v.o, kieu: v.kieu, moc: v.moc, loc: v.loc_chieu ? { ...(v.loc_chieu === locDau[0] ? khac : {}), [v.loc_chieu]: v.loc_gt } : {} };
        if (v.ten) { const r = await api.post('/api/bao_cao/tuy_chinh/luu', { id: dang && dang.ten === v.ten ? dang.id : '', ten: v.ten, chung: !!v.chung, ch: moi }); khai = null; xem.id = r.id; App.toast('Đã lưu báo cáo'); } else xem.id = '';
        xem.ch = moi; xem.ten = v.ten; xong();
      },
    });
    const cho = $('[data-loc]', h); let luot = 0;
    const xepLai = () => { const s = $('[name=o]', h), cu = s.value || ch.o, ds = $$('[name=so]:checked', h).map(i => i.value); ve(s, html`${ds.map(k => html`<option value="${k}" ${k === cu ? 'selected' : ''}>${cs(k).ten}</option>`)}`); };
    const taiLoc = async () => {
      const k = $('[name=loc_chieu]', h).value, l = ++luot, da = new Set(ch.loc[k] || []); if (!k) return ve(cho, '');
      ve(cho, html`<span class="mo">Đang tải…</span>`);
      try { const r = await api.get('/api/bao_cao/tuy_chinh/gia_tri', { ...loc, chieu: k, moc: $('[name=moc]', h).value }); if (l === luot) ve(cho, r.ds.length ? html`${r.ds.map(([v, t, n]) => html`<label class="the-chon"><input type="checkbox" name="loc_gt" data-ds value="${v}" ${da.has(v) ? 'checked' : ''}>${t} <small class="mo so">${fmt.so(n)}</small></label>`)}` : html`<span class="mo">Kỳ này chưa có đơn.</span>`); }
      catch (e) { if (l === luot) ve(cho, html`<span class="qua-han">${e.message}</span>`); }
    };
    on(h, 'change', '[name=so]', xepLai); on(h, 'change', '[name=loc_chieu]', taiLoc); xepLai(); taiLoc();
  }

  App.baoCao('tuy-chinh', {
    ten: 'Phân tích', quyen: ['bc_doanh_so', 'bc_hieu_qua', 'bc_san_pham'],
    async ve(than, st) {
      const loc = { tu: st.tu, den: st.den, owner: st.owner };
      khai = await api.get('/api/bao_cao/tuy_chinh/khai');
      const tim = id => khai.mau.find(m => m.id === id) || khai.luu.find(b => b.id === id);
      const mo = id => { const b = tim(id) || khai.mau[0]; Object.assign(xem, { id: b.id, ten: b.ten, ch: structuredClone(b.ch) }); };
      if (!xem.ch || (xem.id && !tim(xem.id))) mo(xem.id);
      ve(than, html`<div class="o-luoi">${BCB.khoi('', 'Nên làm gì', html`<div data-viec><p class="mo tc-cho">Đang soát đơn hàng để tìm việc nên làm...</p></div>`, { phu: 'máy tự tìm từ đơn hàng' })}
        <section class="khoi bcb-khoi"><div class="tc-dau"><select name="mau" aria-label="Chọn báo cáo"></select><div class="nhom-nut"><button type="button" class="nut" data-chinh-bc>${icon('loc')}Tự chỉnh</button><button type="button" class="nut-icon" data-xoa-bc title="Xóa báo cáo đã lưu" aria-label="Xóa báo cáo đã lưu" hidden>${icon('xoa')}</button>${App.co('xuat_bc') ? html`<button type="button" class="nut-icon" data-tai-bc title="Xuất bảng này ra Excel" aria-label="Xuất bảng này ra Excel">${icon('tai')}</button>` : ''}</div></div><div data-bc></div></section></div>`);
      const host = $('[data-bc]', than), oMau = $('[name=mau]', than), nutXoa = $('[data-xoa-bc]', than); let d = null, luot = 0;
      const veMau = () => {
        ve(oMau, html`${xem.id ? '' : html`<option value="" selected>Đang tự chỉnh</option>`}${Object.entries(khai.mau.reduce((x, m) => { (x[m.nhom] ||= []).push(m); return x; }, {})).map(([n, ds]) => html`<optgroup label="${n}">${ds.map(m => html`<option value="${m.id}" ${m.id === xem.id ? 'selected' : ''}>${m.ten}</option>`)}</optgroup>`)}
          ${khai.luu.length ? html`<optgroup label="Đã lưu">${khai.luu.map(b => html`<option value="${b.id}" ${b.id === xem.id ? 'selected' : ''}>${b.ten}${b.cua_toi ? '' : ` (${b.nguoi})`}</option>`)}</optgroup>` : ''}`);
        nutXoa.hidden = !khai.luu.some(b => b.id === xem.id && b.cua_toi);
      };
      const tai = () => {
        const l = ++luot; veMau();
        return App.nap(host, async () => {
          const r = await api.get('/api/bao_cao/tuy_chinh', { ...loc, ch: JSON.stringify(xem.ch) }); if (l !== luot) return; d = r; st.soVoi(d.truoc);
          const mta = khai.mau.find(m => m.id === xem.id)?.mo_ta, locChu = Object.entries(d.ten_loc).map(([k, v]) => `${chieu(k)}: ${v.map(i => i[1]).join(', ')}`).join('. ');
          ve(host, html`${mta || locChu ? html`<p class="mo tc-mo">${[mta, locChu].filter(Boolean).join('. ')}</p>` : ''}${d.co ? '' : st.rong('đơn nào')}
            <div class="dai-so tc-so">${d.ch.so.filter(k => k !== 'ty_trong').slice(0, 6).map(k => oSo({ ten: cs(k).ten, so: thieuVon(k, d.tong[k], d.don_thieu) ? `Thiếu ${fmt.so(d.don_thieu)} đơn` : so(k, d.tong[k]), doi: d.tong_truoc ? doi(k, d.tong[k], d.tong_truoc[k]) : '', giai: cs(k).giai, icon: HINH[k]?.[0], mau: HINH[k]?.[1] }))}</div>
            ${['tinh', 'hang_vc'].includes(d.ch.dong) && !Object.keys(d.ch.loc).length ? html`<div data-hang-tinh></div>` : ''}
            ${d.co ? html`<div class="tc-hinh" data-hinh></div>${d.cheo ? html`<h3 class="tc-h3">${cs(d.ch.o).ten} theo ${chieu(d.ch.dong).toLowerCase()} và ${chieu(d.ch.cot).toLowerCase()}</h3>` : ''}<div data-bang-bc></div>${d.luu_y.map(t => html`<p class="mo bcb-chan">${t}</p>`)}` : ''}`);
          App.hangTinh($('[data-hang-tinh]', host), loc);
          if (!d.co) return;
          veHinh($('[data-hinh]', host), d);
          App.chiaTrang($('[data-bang-bc]', host), TG.includes(d.ch.dong) ? [...d.dong].reverse() : d.dong, ds => d.cheo ? cheo(d, ds) : bang(d, [...ds, { tong: 1, so: d.tong }]));
        }).catch(e => App.toast(e.message, 'loi'));
      };
      on(than, 'change', '[name=mau]', s => { if (s.value) { mo(s.value); tai(); } });
      on(than, 'click', '[data-chinh-bc]', () => moChinh(loc, async () => { khai ||= await api.get('/api/bao_cao/tuy_chinh/khai'); tai(); }));
      on(than, 'click', '[data-xoa-bc]', async () => { if (!await App.hoi(`Xóa báo cáo ${xem.ten}?`, { nut: 'Xóa', nguy: true, giaiThich: 'Chỉ xóa cách xem đã lưu, đơn hàng giữ nguyên.' })) return; if (await App.lam(nutXoa, () => api.post('/api/bao_cao/tuy_chinh/xoa', { id: xem.id }), 'Đã xóa')) { khai = await api.get('/api/bao_cao/tuy_chinh/khai'); mo(''); tai(); } });
      on(than, 'click', '[data-dong-don]', b => { const k = b.dataset.dongDon, r = d.dong.find(x => x.k === k); moDon(r.ten, loc, { ...d.ch, loc: { ...d.ch.loc, [d.ch.dong]: [k] } }); });
      on(than, 'click', '[data-tai-bc]', () => { if (!d?.dong.length) return App.toast('Chưa có số để tải', 'loi'); BCB.taiBang('phan-tich', `${xem.ten || ''}-${d.tu}-${d.den}`, [{ ten: chieu(d.ch.dong), v: r => r.ten }, ...(d.cheo ? d.cheo.cot.map((c, i) => ({ ten: c[1], v: r => d.cheo.so[r.k][i]?.[0] ?? '' })) : []), ...d.ch.so.map(k => ({ ten: cs(k).ten, v: r => r.so[k] ?? (thieuVon(k, r.so[k], r.don_thieu) ? `Thiếu ${r.don_thieu} đơn` : '') }))], d.dong); });

      const hv = $('[data-viec]', than);
      App.nap(hv, async () => {
        const v = await api.get('/api/bao_cao/tuy_chinh/de_xuat', loc); veDeXuat(hv, v); // không xét isConnected: màn được vẽ xong mới gắn vào trang, xét là khối này trống mãi
        on(hv, 'click', '[data-het]', () => veDeXuat(hv, v, true));
        on(hv, 'click', '[data-xem-viec]', b => { const g = v.ds[+b.dataset.xemViec];
          if (g.treo) return moDon(g.tieu, { tu: congNgay(homNay(), -364), den: homNay(), owner: st.owner }, { dong: 'ngay', so: ['tao'] }, g.treo);
          Object.assign(xem, { id: '', ten: g.tieu.split(':')[0], ch: g.ch }); tai(); oMau.scrollIntoView({ block: 'start', behavior: 'smooth' }); });
      }).catch(e => App.toast(e.message, 'loi'));
      await tai();
    },
  });
})();
