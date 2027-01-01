'use strict';
/* Xưởng ấn phẩm: hộp đặt đơn, hộp thêm khuôn bằng link. Ap.dat({loai, ten, de, vao:{khóa: chữ}, khuon_id, phu_id}) mở hộp điền sẵn.
   Người dùng chỉ ghi tên sản phẩm và mô tả; AI điền mọi ô còn lại, ba phương án một lần hỏi (dv_ap_goi_y.py). Tạo lại đổi phương án, ô người dùng đã sửa thì giữ. Không chờ AI vẫn gửi được: thợ tự đề xuất phần thiếu. */
(() => {
  const DAI = 20000, NANG = 2e6; /* chữ một ô đầu vào, bằng trần của máy chủ; byte của tệp CSV */
  const DT = /(?:^|\D)(?:0|\+?84)[35789](?:[ .]?\d){8}(?!\d)/;
  const bao = el => { const e = new Event('input', { bubbles: true }); e.nguoiChon = true; el.dispatchEvent(e); };
  const noiChu = (o1, chu) => {
    const moi = (o1.value.trim() ? o1.value.trim() + '\n\n' : '') + chu.trim();
    if (moi.length > DAI) throw new Error(`Ô này chứa tối đa ${fmt.so(DAI)} chữ, đang có ${fmt.so(moi.length)}. Bớt cột, bớt dòng rồi thử lại`);
    o1.value = moi; bao(o1);
  };
  const docCsv = async tep => {
    if (!/\.(csv|txt)$/i.test(tep.name)) throw new Error('Chỉ nhận tệp .csv hoặc .txt. Trong Excel chọn Lưu thành, kiểu CSV UTF-8');
    if (tep.size > NANG) throw new Error('Tệp quá lớn. Bớt cột, bớt dòng rồi thử lại');
    const b = new Uint8Array(await tep.arrayBuffer()), u16 = b[0] === 255 && b[1] === 254;
    let chu; try { chu = new TextDecoder(u16 ? 'utf-16le' : 'utf-8', { fatal: true }).decode(b); } catch { throw new Error('Không đọc được chữ trong tệp. Trong Excel chọn Lưu thành, kiểu CSV UTF-8'); }
    if (!chu.trim()) throw new Error('Tệp này trống');
    return chu;
  };
  const oLoai = (ds, dang) => html`<fieldset class="ap-chon"><legend>Bạn cần gì?</legend>${ds.map(l => html`<label><input type="radio" name="loai" value="${l.ma}" ${l.ma === dang ? 'checked' : ''} ${l.co ? '' : 'disabled'}><span>${Ap.hinh(l.ma)}<b>${l.ten}</b><small>${l.co ? l.ta : 'Chưa có thợ'}</small></span></label>`)}</fieldset>`;
  const TU_LO = 'Thợ tự đề xuất từ mô tả, ghi ở Chỗ cần xác nhận', DAU_SP = 'Sản phẩm: ', DAU_MT = '\n\nNgười đặt mô tả:\n', DAI_DE = 2500, NHIP = 1500;
  /* Đề bài gửi đi luôn kèm tên sản phẩm và lời mô tả gốc, để thợ không mất điều AI bỏ sót; tach() là chiều ngược lại khi đặt lại tương tự */
  const gop = (sp, moTa, de) => { const dau = `${DAU_SP}${sp}\n`, du = dau + (de || moTa), ca = de && moTa && de !== moTa ? du + DAU_MT + moTa : du; return ca.length <= DAI_DE ? ca : du; };
  const tach = (s = '', ten = '') => { const m = /^Sản phẩm: ([^\n]{2,150})\n?/.exec(s), con = m ? s.slice(m[0].length) : s, i = con.indexOf(DAU_MT); return { sp: m ? m[1] : ten, de: i < 0 ? con : con.slice(0, i), mo_ta: i < 0 ? '' : con.slice(i + DAU_MT.length) }; };
  const oSo = (k, v, so) => html`<div class="ap-vao">${o(k.ten, html`<textarea name="o_${k.k}" rows="2" maxlength="${DAI}">${v}</textarea>`, { bat: k.bat_buoc, goi: k.goi_y })}<div class="nhom-nut">${so ? html`<button type="button" class="nut be" data-lay-so>${icon('bieudo')}Lấy chỉ số của dự án</button>` : ''}<button type="button" class="nut be" data-chon-tep>${icon('len')}Chọn tệp CSV</button><input type="file" accept=".csv,.txt" hidden data-tep></div><p class="mo">Bỏ tên, số điện thoại khách trước khi gửi</p></div>`;
  /* Một ô của phiếu, có nút đổi riêng ô đó sang ý khác */
  const oPhieu = (k, ten, v, { goi = '', dai = DAI, dong = 2, doi = false } = {}) => html`<div class="ap-o"><label class="o"><span>${ten}</span>${dong ? html`<textarea name="${k}" rows="${dong}" maxlength="${dai}" placeholder="${goi}">${v}</textarea>` : html`<input name="${k}" maxlength="${dai}" autocomplete="off" value="${v}">`}</label>${doi ? html`<button type="button" class="nut-icon" data-doi-o="${k}" aria-label="Đổi ý khác cho ${ten}" title="Đổi ý khác">${icon('lap')}</button>` : ''}</div>`;

  Ap.dat = async (x = {}) => {
    const T = Ap.T(), q = T.quyen, san = T.loai.filter(l => l.co), ma = Ap.ma();
    if (!q.dat) return App.toast('Bạn chỉ xem được, chưa có quyền đặt', 'loi');
    if (!san.length) return App.toast(q.ql ? 'Dự án chưa có thợ nào. Bấm Nhập gói ở một thẻ thợ trước' : 'Dự án chưa có thợ nào. Nhờ quản lý dự án nhập gói', 'loi');
    if (x.loai && !san.some(l => l.ma === x.loai)) App.toast(`Thợ ${Ap.loai(x.loai)?.ten.toLowerCase() || 'này'} chưa có trong dự án, chọn loại khác`, 'loi');
    const ai = await api.get(Ap.u('/api/dv/ap/goi-y')).catch(() => ({ cong: '', ly_do: 'Chưa hỏi được máy chủ', gan_day: [] }));
    const dau = san.some(l => l.ma === x.loai) ? x.loai : san[0].ma, cu = x.de ? tach(x.de, x.ten) : { sp: '', de: '', mo_ta: '' };
    /* Mỗi loại một phiếu riêng, đổi qua đổi lại không mất chữ. v: chữ từng ô, tay: ô người dùng tự sửa, pa: các phương án, i: đang xem, hoi: đang chờ AI, khoa: lời mô tả lúc hỏi */
    const phieu = {}, P = l => phieu[l] ||= { hien: false, v: {}, tay: {}, pa: [], i: 0, da: [], hoi: 0, loi: '', hoc: 0, khoa: '' };
    if (x.de) Object.assign(P(dau), { hien: true, v: { ten: x.ten || '', de: cu.de, ...Object.fromEntries(Object.entries(x.vao || {}).map(([k, v]) => ['o_' + k, v])) } });
    /* Báo cáo: lấy sẵn chỉ số của dự án vào ô để người đặt xem, sửa trước khi gửi */
    const laySo = () => api.get(Ap.u('/api/dv/ap/so'), { thang: 6 });
    let daLay = false, khuon = x.khuon_id || '', henTu = 0, soLieu = x.vao?.so_lieu || '';
    App.modal({
      tieuDe: 'Đặt ấn phẩm', nut: 'Gửi cho thợ', huongDan: Ap.hd(),
      than: html`<div class="ap-dat">${oLoai(T.loai, dau)}
        ${o('Tên sản phẩm', html`<input name="sp" maxlength="150" autocomplete="off" placeholder="Ví dụ: Khóa nghi thức giao tiếp cho lễ tân" value="${cu.sp}">`, { bat: true })}
        ${ai.gan_day.length && !x.de ? html`<div class="ap-mau" role="group" aria-label="Sản phẩm đã đặt gần đây">${ai.gan_day.map((g, i) => html`<button type="button" data-gan="${i}">${g.sp}</button>`)}</div>` : ''}
        ${o('Mô tả', html`<textarea name="mo_ta" rows="3" maxlength="2000" placeholder="Bán cho ai, hơn ở điểm nào, đang có ưu đãi gì, muốn khách làm gì">${cu.mo_ta}</textarea>`)}
        <div data-so></div><div class="ap-phieu" data-phieu aria-live="polite"></div>
        <details class="ap-gap"><summary><span>Khuôn, ${q.giao ? 'người đứng tên, ' : ''}hạn</span>${icon('xuong')}</summary><div data-khuon-o></div><div class="luoi">${q.giao ? o('Người đứng tên', chon('phu_id', Ap.dsNguoi(x.phu_id), x.phu_id || T.toi)) : ''}${o('Cần xong trước', oNgay('han', congNgay(homNay(), 3), { min: homNay() }))}</div></details></div>`,
      mo: d => {
        const maLoai = () => $('[name=loai]:checked', d).value, loai = () => Ap.loai(maLoai()), noi = $('[data-phieu]', d), sp = () => $('[name=sp]', d).value.trim(), moTa = () => $('[name=mo_ta]', d).value.trim();
        const oAi = l => l.dau_vao.filter(k => k.k !== 'so_lieu'), khoa = () => JSON.stringify([sp(), moTa(), +khuon || 0]), lay = (pa, k) => k.startsWith('o_') ? pa?.vao[k.slice(2)] || '' : pa?.[k] || '';
        const ds = l => ['ten', 'de', ...oAi(l).map(k => 'o_' + k.k)];
        const veSo = () => { const k = loai().dau_vao.find(i => i.k === 'so_lieu'); ve($('[data-so]', d), k ? oSo(k, soLieu, q.so) : ''); if (k && q.so && !soLieu && !daLay) { daLay = true; laySo().then(r => { const t = $('[name=o_so_lieu]', d); if (r.dong && t && !t.value) t.value = soLieu = r.chu; }).catch(() => { }); } };
        const veKhuon = () => { const l = loai(), k = l.khuon.find(i => i.id === +khuon) || (khuon = '', null); ve($('[data-khuon-o]', d), l.khuon.length ? html`<div class="ap-vao">${o('Làm theo khuôn', chon('khuon_id', l.khuon.map(i => [i.id, i.ten]), khuon, { rong: 'Không theo khuôn nào' }))}${k ? html`<div class="ap-khuon">${k.link.length ? html`<a href="${k.link[0].url}" target="_blank" rel="noopener noreferrer">${icon('ra')}Xem khuôn</a>` : ''}${k.giu ? html`<p><b>Phải giữ:</b> ${k.giu}</p>` : ''}</div>` : ''}</div>` : ''); };
        const vePhieu = () => {
          const l = loai(), p = P(l.ma), doi = p.pa.length > 0;
          if (p.hoi && !p.hien) return ve(noi, html`<p class="ap-cho">${icon('lap')}<span><b>AI đang điền phiếu</b>${ai.cong === 'phien' ? 'Thường một, hai phút. Không muốn chờ thì bấm Gửi cho thợ.' : 'Thường dưới một phút.'}</span></p>${Tc.cho('the', 2)}`);
          const loi = p.loi ? html`<p class="nhac vang">${icon('canh')}<span>${p.loi}</span></p>` : '';
          if (!p.hien) return ve(noi, html`${loi}${ai.cong ? html`<button type="button" class="nut chinh ap-nut-ai" data-ai>${icon('nao')}AI điền giúp</button>` : html`<p class="nhac">${icon('nao')}<span>Chưa có AI để điền giúp. ${ai.ly_do.replace(/\.$/, '')}. Vẫn gửi được, thợ tự đề xuất phần còn lại.${q.ql ? html` <a href="${Ap.den('tro-ly-cm?tab=cong')}">Nối với Claude</a>` : ''}</span></p>`}<button type="button" class="ap-tu-dien" data-tu-dien>Tự điền từng ô</button>`);
          ve(noi, html`<div class="ap-phieu-dau"><div><b>${doi ? 'AI đã điền, bạn sửa lại' : 'Phiếu đặt'}</b>${doi ? html`<small>Phương án ${p.i + 1}/${p.pa.length}${p.hoc ? `, học từ ${p.hoc} điều ở đơn trước` : ''}</small>` : ''}</div>${ai.cong ? html`<button type="button" class="nut ${p.hoi ? 'dang' : ''}" data-ai ${p.hoi ? 'disabled' : ''}>${icon('lap')}${p.hoi ? 'AI đang viết' : doi ? 'Tạo lại' : 'AI điền giúp'}</button>` : ''}</div>${loi}
            ${oPhieu('ten', 'Tên ấn phẩm', p.v.ten || '', { dai: 150, dong: 0, doi })}${oPhieu('de', 'Đề bài', p.v.de || '', { dai: DAI_DE, dong: 4, doi, goi: 'Ai xem, xem xong phải làm gì' })}${doi && p.pa[p.i].la?.length ? html`<p class="nhac vang">${icon('canh')}<span>AI tự viết các số này, kiểm lại trước khi gửi: <b>${p.pa[p.i].la.join(', ')}</b></span></p>` : ''}${oAi(l).map(k => oPhieu('o_' + k.k, k.ten, p.v['o_' + k.k] || '', { doi, goi: k.goi_y }))}`);
        };
        /* Ô đã tự sửa thì giữ, ô khác lấy theo phương án đang xem */
        const ap = l => { const p = P(l.ma); p.v = Object.fromEntries(ds(l).map(k => [k, k in p.tay ? p.tay[k] : lay(p.pa[p.i], k)])); p.hien = true; };
        const hoi = async l => {
          const p = P(l.ma); let cuon = false; clearTimeout(henTu); if (p.hoi) return;
          if (sp().length < 2) { $('[name=sp]', d).focus(); return App.toast('Ghi tên sản phẩm trước', 'loi'); }
          const giu = Object.fromEntries(Object.entries(p.tay).filter(([, v]) => v.trim()).map(([k, v]) => [k.replace(/^o_/, ''), v])); p.hoi = 1; Object.assign(p, { loi: '', khoa: khoa() }); vePhieu();
          try {
            const { id } = await api.post(Ap.u('/api/dv/ap/goi-y'), { loai: l.ma, sp: sp(), mo_ta: moTa(), ...(khuon ? { khuon_id: +khuon } : {}), giu, tranh: p.da.slice(-9) });
            let r = { tt: 'dang' }, rot = 0;
            while (d.open && r.tt === 'dang') { await new Promise(ok => setTimeout(ok, NHIP)); if (!document.hidden) r = await api._goi(`${Ap.u('/api/dv/ap/goi-y')}?id=${id}`).then(k => { rot = 0; return k; }, e => { if (e.mang && ++rot < 6) return r; throw e.mang ? new Error('Mất mạng khi đang chờ AI. Có mạng rồi bấm lại, hoặc gửi luôn') : e; }); }
            if (!d.open) return;
            if (r.tt !== 'xong') throw new Error(r.loi);
            Object.assign(p, { pa: r.pa, i: 0, hoc: r.hoc }); p.da.push(...r.pa.map(a => `${a.ten}: ${a.de}`.slice(0, 280))); cuon = !p.hien && !document.activeElement?.matches('input,textarea'); ap(l);
          } catch (e) { p.loi = e.message; p.khoa = ''; } finally { p.hoi = 0; if (d.open && maLoai() === l.ma) { vePhieu(); if (cuon) noi.scrollIntoView({ block: 'start' }); } }
        };
        /* Còn phương án chưa xem và lời mô tả chưa đổi thì đổi ngay, không hỏi lại */
        const taoLai = () => { const l = loai(), p = P(l.ma); if (p.khoa === khoa() && p.i + 1 < p.pa.length) { p.i++; p.loi = ''; ap(l); vePhieu(); bao($('[name=de]', noi)); } else hoi(l); };
        const veHet = () => { veSo(); veKhuon(); vePhieu(); };
        veHet(); d.phieu = { P, loai, hoi, ds, dung: () => clearTimeout(henTu) };
        on(d, 'change', '[name=loai]', veHet);
        on(d, 'change', '[name=khuon_id]', s => { khuon = s.value; veKhuon(); });
        on(d, 'input', '[name=o_so_lieu]', t => { soLieu = t.value; });
        on(noi, 'input', '[name]', (t, e) => { const p = P(maLoai()); p.v[t.name] = t.value; if (e.isTrusted) { if (t.value.trim()) p.tay[t.name] = t.value; else delete p.tay[t.name]; } });
        on(d, 'click', '[data-ai]', taoLai);
        on(d, 'click', '[data-tu-dien]', () => { P(maLoai()).hien = true; vePhieu(); $('[name=ten]', noi).focus(); });
        on(d, 'click', '[data-doi-o]', b => {
          const p = P(maLoai()), k = b.dataset.doiO, t = $(`[name=${k}]`, noi), y = [...new Set(p.pa.map(a => lay(a, k)).filter(Boolean))], n = y[(y.indexOf(t.value) + 1) % (y.length || 1)];
          if (!n || n === t.value) return App.toast('Hết ý cho ô này. Bấm Tạo lại để AI viết ý mới');
          delete p.tay[k]; t.value = p.v[k] = n; bao(t);
        });
        on(d, 'click', '[data-gan]', b => { const g = ai.gan_day[+b.dataset.gan]; $('[name=sp]', d).value = g.sp; $('[name=mo_ta]', d).value = g.mo_ta; bao($('[name=mo_ta]', d)); if (ai.cong && !P(maLoai()).hien) hoi(loai()); });
        /* Ghi xong mô tả thì AI tự điền luôn lần đầu; chờ nửa giây để cú bấm ngay sau đó không bị xê dịch */
        on(d, 'change', '[name=mo_ta]', () => { clearTimeout(henTu); const p = P(maLoai()); if (ai.cong && !p.hien && !p.hoi && sp().length > 1 && moTa().length >= 20) henTu = setTimeout(() => { if (d.open && !p.hien && !p.hoi) hoi(loai()); }, 500); });
        on(d, 'click', '[data-lay-so]', b => App.lam(b, async () => { const r = await laySo(); if (!r.dong) return App.toast('Dự án chưa có chỉ số nào trong 6 tháng gần đây', 'loi'); noiChu($('[name=o_so_lieu]', d), r.chu); App.toast(`Đã lấy ${fmt.so(r.dong)} dòng chỉ số`); }));
        on(d, 'click', '[data-chon-tep]', () => $('[data-tep]', d).click());
        on(d, 'change', '[data-tep]', i => { const tep = i.files[0]; i.value = ''; if (tep) App.lam($('[data-chon-tep]', d), async () => { const chu = await docCsv(tep); if (DT.test(chu) && !await App.hoi('Tệp có vẻ chứa số điện thoại', { nut: 'Vẫn dùng tệp này', huy: 'Chọn tệp khác', nguy: true, giaiThich: 'Nội dung này sẽ gửi cho AI. Xóa cột tên, số điện thoại khách rồi chọn lại.' })) return; noiChu($('[name=o_so_lieu]', d), chu); App.toast('Đã đọc tệp'); }); });
      },
      luu: async (f, d) => {
        d.phieu.dung();
        const l = Ap.loai(f.loai), p = d.phieu.P(l.ma), v = p.hien ? p.v : {}, vao = {};
        if (f.sp.length < 2) { $('[name=sp]', d).focus(); throw new Error('Ghi tên sản phẩm'); }
        for (const k of l.dau_vao) { const c = k.k === 'so_lieu' ? f.o_so_lieu : (v['o_' + k.k] || '').trim(); if (c) vao[k.k] = c; else if (k.bat_buoc && k.k !== 'so_lieu') vao[k.k] = TU_LO; }
        if (l.dau_vao.some(k => k.k === 'so_lieu' && k.bat_buoc) && !vao.so_lieu) {
          $('[name=o_so_lieu]', d).focus(); throw new Error('Báo cáo cần số liệu. Dán số hoặc chọn tệp CSV');
        }
        const r = await api.post(Ap.u('/api/dv/ap'), { loai: l.ma, ten: (v.ten || '').trim() || `${l.ten}: ${f.sp}`.slice(0, 150), de: gop(f.sp, f.mo_ta, (v.de || '').trim()), dau_vao: vao, han: f.han, ...(f.khuon_id ? { khuon_id: +f.khuon_id } : {}), ...(f.phu_id ? { phu_id: +f.phu_id } : {}), ma_gui: ma });
        App.toast('Đã gửi cho thợ, đã vào Kế hoạch'); Ap.lai(); setTimeout(() => App.lam(null, () => Ap.mo(r.id)));
      },
    });
  };

  Ap.themKhuon = (loai = '') => {
    const ma = Ap.ma();
    App.modal({
      tieuDe: 'Thêm khuôn bằng link', rong: 'nho', nut: 'Thêm khuôn',
      than: html`<div class="luoi mot">${o('Loại', chon('loai', Ap.T().loai.map(l => [l.ma, l.ten]), loai))}${o('Tên khuôn', html`<input name="ten" maxlength="150" autocomplete="off">`, { bat: true })}${o('Link', html`<input name="url" type="url" inputmode="url" maxlength="500" autocomplete="off" placeholder="https://">`, { bat: true, goi: 'Link mở được để thợ xem và làm theo' })}${o('Phải giữ', html`<textarea name="giu" rows="3" maxlength="500" placeholder="Ví dụ: chữ to, nền sáng, một nút duy nhất"></textarea>`)}</div>`,
      luu: async f => { if (!f.ten) throw new Error('Đặt tên cho khuôn'); if (!/^https:\/\//.test(f.url)) throw new Error('Dán link của khuôn, bắt đầu bằng https://'); await api.post(Ap.u('/api/dv/ap/khuon'), { ...f, ma_gui: ma }); App.toast('Đã thêm khuôn'); await Ap.lai(); },
    });
  };
})();
