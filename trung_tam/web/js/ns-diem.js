'use strict';
/* Màn Điểm và thứ hạng (#thu-hang): Của tôi, Bảng xếp hạng, Rà và chốt, Thang bậc, Cách chấm (ns-diem-cai.js). Máy chủ: api_ns_diem.py */
(() => {
  const huyBac = (D, b) => DG.huy(b.bac, D.bac[b.bac - 1].ten);
  /* ---------- Của tôi ---------- */
  const veToi = async (el, D, q) => {
    const r = D.toi;
    if (!r) return void ve(el, html`<div class="khoi">${trong('Tháng này bạn chưa có phiếu điểm', 'Phiếu có từ tháng bạn vào làm. Chọn tháng khác để xem.')}</div>`);
    const P = await api.get(DG.API + '/phieu', { thang: D.thang }), su = [...P.su].reverse(), yeu = P.tc.filter(k => k.diem != null && k.diem < 70).sort((a, b) => a.diem - b.diem).slice(0, 2);
    ve(el, html`<div class="dg-toi"><section class="khoi dg-the">${DG.vong(r.tong, r.hang ? `Hạng ${r.hang}/${D.so_hang}` : 'Chưa xếp hạng')}<div class="dg-chu"><p>${DG.loai(D, r.xep)}</p>${r.du ? '' : html`<p class="mo nho-chu">Mới có số của ${r.phan}% trọng số, cần 60% để xếp hạng.</p>`}${DG.doi(r.tong, r.truoc)}</div>
        <div class="dg-bacnay">${huyBac(D, r.bac)}<div><small class="mo">Bậc ${r.bac.tam ? 'tạm tính' : 'hiện tại'}</small><b>${D.bac[r.bac.bac - 1].ten}</b></div></div><div class="dg-len">${DG.duong(r.len)}</div></section>
      <section class="khoi"><div class="khoi-dau"><h2>Các mặt của bạn</h2></div>${DG.mang(P.tc)}</section></div>
      ${yeu.length ? html`<section class="khoi dg-goiy"><div class="khoi-dau"><h2>Nâng điểm nhanh nhất</h2></div><ul>${yeu.map(k => html`<li><i class="dg-i">${icon(k.icon)}</i><div><b>${k.ten}</b><p class="mo">${k.goi_y || k.mo_ta}</p></div><span class="so">${DG.so(k.diem)}</span></li>`)}</ul></section>` : ''}
      <section class="khoi"><div class="khoi-dau"><h2>Từng tiêu chí</h2></div><ul class="dg-ds hai">${P.tc.map(k => DG.tieuChi(k))}</ul></section>
      <section class="khoi"><div class="khoi-dau"><h2>Nhận xét của quản lý</h2></div>${P.phieu.nx || P.phieu.hoi ? DG.nhanXet(P) : html`<p class="mo">Chưa có nhận xét tháng này.</p>`}${P.hoi_duoc && (!P.phieu.hoi || P.phieu.tra) ? html`<button type="button" class="nut tt-tren" data-hoi>Đề nghị xem lại điểm</button>` : ''}</section>
      ${su.length > 1 ? html`<section class="khoi"><div class="khoi-dau"><h2>Các tháng đã chốt</h2></div><div data-su></div></section>` : ''}
      <p class="mo nho-chu">Điểm để nhìn lại và phát triển, không tự trừ công hay lương.</p>`);
    if (su.length > 1) BD.cot($('[data-su]', el), { nhan: su.map(s => s.thang.slice(5) + '/' + s.thang.slice(2, 4)), loat: [{ ten: 'Điểm', so: su.map(s => s.tong) }], dang: 'so', cao: 180 });
    on(el, 'click', '[data-hoi]', () => App.modal({ tieuDe: 'Đề nghị xem lại điểm', rong: 'nho', nut: 'Gửi cho quản lý', than: o('Mục nào chưa đúng, vì sao', html`<textarea name="nd" rows="4" maxlength="1000" placeholder="Ví dụ: việc ngày 12 đã được lùi hạn nhưng vẫn tính trễ"></textarea>`),
      luu: async f => { await api.post(DG.API + '/hoi', { thang: D.thang, nd: f.nd }); App.toast('Đã gửi'); setTimeout(App.lamMoi); } }));
  };
  /* ---------- Bảng xếp hạng ---------- */
  const veBang = (el, D) => {
    const ds = D.ds.length && D.so_hang === D.ds.filter(r => r.hang).length ? D.ds.filter(r => r.hang).map(r => ({ ...r, bac: r.bac.bac, bac_ten: D.bac[r.bac.bac - 1].ten })) : D.top, toi = D.toi;
    if (!ds.length) return void ve(el, html`<div class="khoi">${trong(D.so_hang ? 'Bảng chung đang tắt' : 'Chưa ai đủ số để xếp hạng', D.so_hang ? 'Bạn vẫn xem được điểm và hạng của mình ở thẻ Của tôi.' : 'Cần ít nhất 60% trọng số có dữ liệu trong tháng: chấm công, việc được giao, chat.')}</div>`);
    const buc = ds.slice(0, 3), con = ds.slice(3), minh = r => toi && r.nv.id === toi.nv.id ? 'minh' : '';
    ve(el, html`<section class="khoi dg-bk"><ol class="dg-buc">${[1, 0, 2].map(i => buc[i] && html`<li class="dg-h${i + 1} ${minh(buc[i])}"><div class="dg-mat">${chuDau(buc[i].nv.ten, 'to', buc[i].nv)}${DG.huy(buc[i].bac, buc[i].bac_ten, 'be')}</div><b>${buc[i].nv.ten}</b><small class="mo">${buc[i].nv.phong}</small><div class="dg-cot"><strong class="so">${DG.so(buc[i].tong)}</strong><span>Hạng ${buc[i].hang}</span></div></li>`)}</ol></section>
      ${con.length ? html`<section class="khoi"><ol class="dg-hang">${con.map(r => html`<li class="${minh(r)}"><b class="so">${r.hang}</b>${NS.nguoi(r.nv)}${DG.huy(r.bac, r.bac_ten, 'be')}<div class="dg-thanh dg-m-${DG.mau(r.tong)}"><u style="width:${r.tong}%"></u></div><strong class="so">${DG.so(r.tong)}</strong></li>`)}</ol></section>` : ''}
      ${toi?.hang && !ds.some(r => r.nv.id === toi.nv.id) ? html`<p class="khoi dg-minh">Bạn đang hạng <b class="so">${toi.hang}</b> trên ${D.so_hang}, được <b class="so">${DG.so(toi.tong)}</b> điểm.</p>` : ''}`);
  };
  /* ---------- Rà và chốt ---------- */
  const veRa = (el, D, q) => {
    const cham = D.ds.filter(r => r.cham), xong = cham.filter(r => r.nx).length, hoi = D.ds.filter(r => r.hoi).length, len = D.ds.filter(r => r.len?.du), het = D.thang < D.nay.slice(0, 7);
    const buoc = [['CRM tính điểm', `${D.ds.filter(r => r.du).length}/${D.ds.length} người đủ số`, 'xong'], ['Quản lý rà', cham.length ? `${xong}/${cham.length} người đã nhận xét` : 'Bạn chỉ xem', !cham.length || xong === cham.length ? 'xong' : 'dang'],
      ['Chốt tháng', D.chot ? `${D.chot.ten}, ${fmt.ngay(D.chot.luc.slice(0, 10))}` : het ? 'Chờ Chủ hệ thống' : 'Khi hết tháng', D.chot ? 'xong' : het ? 'dang' : ''], ['Lên bậc', len.length ? `${len.length} người đủ điều kiện` : 'Chưa ai đủ tháng', len.length ? 'dang' : '']];
    const ds = [...D.ds].sort((a, b) => b.hoi - a.hoi || (a.hang || 999) - (b.hang || 999));
    ve(el, html`<ol class="dg-buoc">${buoc.map(([t, p, k], i) => html`<li class="${k}"><i>${k === 'xong' ? icon('xong') : i + 1}</i><div><b>${t}</b><small>${p}</small></div></li>`)}</ol>
      ${hoi || len.length || D.chu ? html`<div class="dg-viec">${hoi ? html`<span class="tt chu-y">${hoi} đề nghị xem lại chờ trả lời</span>` : ''}${len.slice(0, 3).map(r => html`<button type="button" class="nut be" data-mo="${r.nv.id}">${icon('len')}Xét ${r.nv.ten} lên bậc ${r.len.bac}</button>`)}${len.length > 3 ? html`<span class="mo">và ${len.length - 3} người nữa, xem cột Bậc</span>` : ''}
        ${D.chu ? D.chot ? html`<button type="button" class="nut" data-mochot>Mở chốt</button>` : html`<button type="button" class="nut chinh" data-chot ${het ? '' : 'disabled title="Hết tháng mới chốt được"'}>Chốt ${NS.chuThang(D.thang).toLowerCase()}</button>` : ''}</div>` : ''}
      ${ds.length ? html`<div class="bang the dg-bang"><table><thead><tr><th>Hạng</th><th>Nhân viên</th><th>Bậc</th><th class="phai-chu">Điểm</th>${D.tc.map(k => html`<th class="dg-o1" title="${k.ten}, ${k.ts}%"><span aria-hidden="true">${icon(k.icon)}</span><span class="an-chu">${k.ten}</span></th>`)}<th>Nhận xét</th></tr></thead><tbody>${ds.map(r => html`<tr data-mo="${r.nv.id}" tabindex="0"><td class="so dg-h">${r.hang || '–'}</td><td class="dau-the">${NS.nguoi(r.nv)}</td><td class="dg-tdb">${huyBac(D, r.bac)}${r.len?.du ? html`<i title="Đủ điều kiện lên bậc ${r.len.bac}">${icon('len')}<span class="an-chu">Đủ điều kiện lên bậc ${r.len.bac}</span></i>` : ''}</td><td class="phai-chu goc-the"><b class="so dg-t dg-m-${DG.mau(r.du ? r.tong : null)}">${DG.so(r.tong)}</b></td>
        ${D.tc.map(k => html`<td class="dg-o1 bo-dd"><span class="so dg-oo dg-m-${DG.mau(r.tc[k.ma].diem)}" title="${k.ten}: ${r.tc[k.ma].chu}">${DG.so(r.tc[k.ma].diem)}</span></td>`)}<td class="ca-dong">${r.hoi ? NS.nhan(['Xin xem lại', 'chu-y']) : r.nx ? NS.nhan(['Đã nhận xét', 'tot']) : r.cham ? NS.nhan(['Chưa rà', 'dung']) : ''}</td></tr>`)}</tbody></table></div><p class="mo nho-chu tt-tren">Ô trống là chưa đủ dữ liệu, không tính là 0. Bấm một người để xem phiếu${cham.length ? ', chỉnh điểm, nhận xét' : ''}.</p>` : html`<div class="khoi">${trong('Chưa có ai trong tháng này')}</div>`}`);
    const mo = b => DG.moPhieu(D, +b.dataset.mo);
    on(el, 'click', '[data-mo]', mo); on(el, 'keydown', 'tr[data-mo]', (b, e) => { if (e.key === 'Enter') mo(b); });
    on(el, 'click', '[data-chot]', async b => { const cho = [cham.length - xong && `${cham.length - xong} người chưa có nhận xét`, hoi && `${hoi} đề nghị chưa trả lời`].filter(Boolean).join(', ');
      if (await App.hoi(`Chốt điểm ${NS.chuThang(D.thang).toLowerCase()}?`, { nut: 'Chốt', giaiThich: `${cho ? `Còn ${cho}. ` : ''}Điểm giữ nguyên từ lúc này, mọi người nhận thông báo và có 7 ngày để đề nghị xem lại.` })) App.lam(b, async () => { await api.post(DG.API + '/chot', { thang: D.thang }); App.toast('Đã chốt'); App.lamMoi(); }); });
    on(el, 'click', '[data-mochot]', () => App.modal({ tieuDe: 'Mở chốt để sửa', rong: 'nho', nut: 'Mở chốt', than: o('Lý do', html`<input name="ly_do" maxlength="300" autocomplete="off">`), luu: async f => { await api.post(DG.API + '/chot', { thang: D.thang, mo: true, ly_do: f.ly_do }); setTimeout(App.lamMoi); } }));
    if (q.nv) { const id = +q.nv; history.replaceState(null, '', location.hash.replace(/[?&]nv=\d+/, '')); if (D.ds.some(r => r.nv.id === id)) DG.moPhieu(D, id); }
  };
  /* ---------- Thang bậc ---------- */
  const veBac = (el, D) => ve(el, html`<section class="khoi"><ol class="dg-thang">${D.bac.map((b, i) => { const n = i + 1, ds = D.ds.filter(r => r.bac.bac === n), day = D.toi?.bac.bac === n; return html`<li class="dg-b${n} ${day ? 'day' : ''}" style="--n:${n}"><div class="dg-nac">${DG.huy(n, b.ten)}<b>${b.ten}</b>${day ? html`<span class="tt dang">Bạn ở đây</span>` : ''}<small>${i ? html`Từ <b class="so">${b.diem}</b> điểm, ${b.thang} tháng liền` : 'Bậc khởi đầu'}</small><p class="mo">${b.mo_ta}</p>${ds.length ? html`<div class="dg-nhom" title="${ds.map(r => r.nv.ten).join(', ')}">${ds.slice(0, 5).map(r => chuDau(r.nv.ten, 'be', r.nv))}${ds.length > 5 ? html`<span class="so">+${ds.length - 5}</span>` : ''}</div>` : ''}</div></li>`; })}</ol></section>
    <p class="mo nho-chu">CRM gợi ý khi đủ tháng đạt điểm, Chủ hệ thống quyết. CRM không tự hạ bậc ai.</p>`);

  App.page('thu-hang', {
    ten: 'Điểm và thứ hạng', icon: 'diem',
    async render(el, q) {
      const D = await api.get(DG.API, { thang: q.thang });
      const the = [D.toi && ['toi', 'Của tôi'], ['bang', 'Bảng xếp hạng'], D.ds.length && ['ra', D.ds.some(r => r.cham) ? 'Rà và chốt' : 'Mọi người'], ['bac', 'Thang bậc'], D.chu && ['cai', 'Cách chấm']].filter(Boolean);
      const tab = the.some(t => t[0] === q.tab) ? q.tab : D.toi && !QT ? 'toi' : D.ds.length ? 'ra' : the[0][0], di = them => DG.di({ tab, thang: q.thang, ...them });
      ve(el, html`<div class="dau"><h1>Điểm và thứ hạng</h1></div><div class="tab gach" role="group" aria-label="Phần">${the.map(([k, t]) => html`<button type="button" data-tab="${k}" aria-pressed="${String(k === tab)}">${t}</button>`)}</div>
        ${['bac', 'cai'].includes(tab) ? '' : html`<div class="dg-dau">${NS.thanhThang(D.thang)}${NS.nhan(D.chot ? ['Đã chốt', 'tot'] : ['Tạm tính', 'chu-y'])}</div>`}<div data-than></div>`);
      const than = $('[data-than]', el);
      on(el, 'click', '[data-tab]', b => di({ tab: b.dataset.tab })); NS.ganThang(el, t => di({ thang: t === D.nay.slice(0, 7) ? '' : t }));
      await ({ toi: veToi, bang: veBang, ra: veRa, bac: veBac, cai: DG.veCai })[tab](than, D, q);
    },
  });
})();
