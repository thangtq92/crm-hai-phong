'use strict';
/* Chat nội bộ: tạo nhóm, nhắn riêng, thông tin nhóm và tin hệ thống của nhóm */
(() => {
  const NB = App.NB, S = NB.S, V = NB.V;
  const nhan = r => { if (r?.phong) S.phong.set(r.phong.id, r.phong); NB.veDs(); NB.vePhong(); return r?.phong; };

  /* Nhóm của dự án thì chỉ hiện người trong dự án đó để chọn */
  const trongDa = da => da ? (S.daAi[da] || []).filter(i => S.nguoi.has(i) && !S.nguoi.get(i).nghi) : undefined;
  const chonDa = (gt, ten) => html`<label class="o ca"><span>Nhóm của dự án nào</span><select name="da"><option value="">Nhóm chung công ty</option>${(gt && ten && !S.da.some(d => d.ma === gt) ? [...S.da, { ma: gt, ten: ten + ' (đang tắt)' }] : S.da).map(d => html`<option value="${d.ma}" ${d.ma === gt ? 'selected' : ''}>${d.ten}</option>`)}</select><small class="goi-y">Chọn dự án thì chỉ người của dự án vào được, ai rời dự án là ra khỏi nhóm ngay</small></label>`;
  NB.hopNhom = (ai = []) => {
    const chon = new Set(ai);
    App.modal({
      tieuDe: 'Tạo nhóm chat', nut: 'Tạo nhóm', than: html`<div class="luoi mot"><label class="o ca"><span>Tên nhóm<b class="bat"> *</b></span><input name="ten" maxlength="80" placeholder="Ví dụ: Sale ca sáng" autocomplete="off"></label><label class="o ca"><span>Nhóm dùng để làm gì</span><input name="mo_ta" maxlength="300" placeholder="Không bắt buộc" autocomplete="off"></label>${S.da.length ? chonDa(document.documentElement.dataset.ma) : ''}</div><p class="cnb-nhan">Mời vào nhóm<b class="bat"> *</b></p><div data-chon></div>`,
      mo: d => { const lai = () => { const ds = trongDa($('[name=da]', d)?.value); if (ds) chon.forEach(i => ds.includes(i) || chon.delete(i)); const cu = $('[data-chon]', d), k = cu.cloneNode(false); cu.replaceWith(k); NB.chonNguoi(k, { chon, bo: [S.toi], ds }); }; lai(); on(d, 'change', '[name=da]', lai); },
      luu: async f => { if (f.ten.length < 2) throw new Error('Đặt tên nhóm'); if (!chon.size) throw new Error('Chọn ít nhất một người'); const p = nhan(await NB.goi('nhom', { ten: f.ten, mo_ta: f.mo_ta, da: f.da || '', nguoi: [...chon] })); NB.den({ p: p.id }); },
    });
  };
  NB.moRieng = async i => { const cu = [...S.phong.values()].find(p => p.kieu === 'rieng' && V.kia(p) === i && (i === S.toi || p.tv.length > 1)), p = cu || nhan(await NB.goi('rieng', { nguoi: i })); NB.den({ p: p.id }); };
  /* Nhắn cho ai: chạm một người là mở */
  NB.hopNguoi = () => {
    const ds = [...S.nguoi.values()].filter(n => !n.nghi).sort((a, b) => (b.id === S.toi) - (a.id === S.toi) || NB.on.has(b.id) - NB.on.has(a.id) || a.ten.localeCompare(b.ten, 'vi'));
    const d = App.modal({ tieuDe: 'Nhắn riêng cho ai', rong: 'nho', than: html`<div class="cnb-chon"><div class="cnb-chon-tim">${icon('tim')}<input type="search" placeholder="Tìm người" aria-label="Tìm người" autocomplete="off"></div><div class="cnb-chon-ds cao">${NB.dongNguoi(ds)}</div></div>` });
    on(d, 'input', '[type=search]', i => { const q = V.boDau(i.value); $$('[data-nguoi]', d).forEach(b => { b.hidden = !!q && !b.dataset.t.includes(q); }); });
    d.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.type === 'search') { e.preventDefault(); $('[data-nguoi]:not([hidden])', d)?.click(); } });
    on(d, 'click', '[data-nguoi]', b => App.lam(b, async () => { await NB.moRieng(+b.dataset.nguoi); d.dong(); }));
  };
  NB.dongNguoi = ds => ds.map(n => html`<button type="button" class="cnb-nguoi" data-nguoi="${n.id}" data-t="${V.boDau(n.ten)}"><span class="cnb-on ${NB.on.has(n.id) ? 'co' : ''}">${V.dd(n.id)}</span><span><b>${n.id === S.toi ? 'Ghi chú của tôi' : n.ten}</b><small>${n.id === S.toi ? 'Chỉ mình bạn thấy' : n.phong || (NB.on.has(n.id) ? 'Đang mở CRM' : 'Chưa mở CRM')}</small></span></button>`);

  const hopThem = p => {
    const chon = new Set();
    return App.modal({ tieuDe: 'Thêm người vào nhóm', nut: 'Thêm vào nhóm', than: html`${p.da ? html`<p class="mo cnb-goi-y">Nhóm của dự án ${V.tenDa(p)}, chỉ thêm được người trong dự án.</p>` : ''}<div data-chon></div><label class="kiem cnb-gat"><input type="checkbox" name="tin_cu"><span>Cho xem cả tin cũ<small>Không tích thì người mới chỉ thấy tin từ lúc vào nhóm</small></span></label>`, mo: d => NB.chonNguoi($('[data-chon]', d), { chon, bo: p.tv.map(v => v[0]), ds: trongDa(p.da) }),
      luu: async (f, d) => { if (!chon.size) throw new Error('Chọn ít nhất một người'); nhan(await NB.goi('nhom/them', { id: p.id, nguoi: [...chon], tin_cu: $('[name=tin_cu]', d).checked })); App.toast('Đã thêm vào nhóm'); } });
  };
  const hopTen = p => App.modal({ tieuDe: 'Sửa thông tin nhóm', rong: 'nho', than: html`<div class="luoi mot"><label class="o ca"><span>Tên nhóm</span><input name="ten" maxlength="80" value="${p.ten}"></label><label class="o ca"><span>Nhóm dùng để làm gì</span><input name="mo_ta" maxlength="300" value="${p.mo_ta || ''}"></label></div>`, luu: async f => { nhan(await NB.goi('nhom/sua', { id: p.id, ...f })); } });
  const hopDa = p => App.modal({ tieuDe: 'Nhóm của dự án nào', rong: 'nho', than: html`<div class="luoi mot">${chonDa(p.da, V.tenDa(p))}</div>`, luu: async f => {
    if ((f.da || '') === p.da) return;
    if (p.da && !await App.hoi(f.da ? `Chuyển nhóm sang dự án ${V.tenDa({ da: f.da, da_ten: S.da.find(d => d.ma === f.da)?.ten })}?` : `Gỡ nhóm khỏi dự án ${V.tenDa(p)}?`, { nut: f.da ? 'Chuyển dự án' : 'Gỡ dự án', nguy: true, giaiThich: `${f.da ? 'Người của dự án mới sẽ vào được nhóm' : 'Người ngoài dự án sẽ vào được nhóm'}, và tin đang có chuyển tiếp ra ngoài dự án cũ được. Người thêm sau này không đọc được tin trước lúc đổi.` })) throw new Error('Chưa đổi gì');
    const gan = them => NB.goi('nhom/du-an', { id: p.id, da: f.da || '', ...them }); let r = await gan({});
    if (r.ngoai) {
      if (!await App.hoi(`Mời ${r.ngoai.length} người ra khỏi nhóm?`, { nut: 'Gắn dự án và mời ra', nguy: true, giaiThich: `${r.ngoai.slice(0, 8).map(n => n.ten).join(', ')}${r.ngoai.length > 8 ? '...' : ''} không ở dự án này nên không ở lại nhóm được.` })) throw new Error('Chưa đổi gì');
      r = await gan({ moi_ra: true });
    }
    nhan(r); App.toast('Đã lưu');
  } });
  /* Loại đã bật mà mình không được nhận thì vẫn hiện để bỏ được */
  const hopTinHT = p => {
    const co = new Set(p.ht.map(h => h.join('|'))), la = p.ht.filter(([m, l]) => !S.ht.some(d => d.ma === m && d.loai.some(k => k[0] === l)));
    return App.modal({ tieuDe: 'Tin hệ thống vào nhóm', than: html`<p class="mo cnb-goi-y">CRM tự gửi tin đã chọn vào nhóm này, cả ${p.tv.length} người trong nhóm cùng thấy. Tin chỉ có số lượng và nút mở, không có tên hay số điện thoại khách.</p>${S.ht.length ? S.ht.map(d => html`<fieldset class="cnb-ht"><legend>${d.ten}</legend>${d.loai.map(([k, t]) => html`<label class="kiem"><input type="checkbox" name="ds" data-ds value="${d.ma}|${k}" ${co.has(d.ma + '|' + k) ? 'checked' : ''}><span>${t}</span></label>`)}</fieldset>`) : trong('Bạn chưa nhận loại tin nào của dự án', 'Chỉ đưa vào nhóm được tin mà chính bạn đang nhận. Nhờ quản lý mở ở phần Thông báo của dự án.')}
      ${la.length ? html`<fieldset class="cnb-ht"><legend>Người khác đã bật</legend>${la.map(([m, l]) => html`<label class="kiem"><input type="checkbox" name="ds" data-ds value="${m}|${l}" checked><span>${m}: ${l}</span></label>`)}</fieldset>` : ''}`,
      ...(S.ht.length || la.length ? { luu: async f => { nhan(await NB.goi('nhom/tin-ht', { id: p.id, ds: (f.ds || []).map(i => i.split('|')) })); App.toast('Đã lưu'); } } : {}) });
  };

  NB.hopTin = pid => {
    const p0 = S.phong.get(pid), nhom = p0.kieu === 'nhom';
    const d = App.modal({ tieuDe: nhom ? 'Thông tin nhóm' : 'Cuộc trò chuyện', keo: true, than: '' });
    const v = () => {
      const p = S.phong.get(pid); if (!p) return d.dong();
      const ai = V.coAi(p), tv = [...p.tv].sort((a, b) => V.laAi(a[0]) - V.laAi(b[0]) || b[1] - a[1] || V.ten(a[0]).localeCompare(V.ten(b[0]), 'vi'));
      ve($('.than', d), html`<div class="cnb-tt-dau">${V.ddPhong(p, 'lon')}<div><b>${V.tenPhong(p)}</b><p class="mo">${nhom ? p.mo_ta || V.demTv(p) : V.ng(V.kia(p)).phong || ''}</p></div>${nhom && p.truong ? html`<button type="button" class="nut be" data-l="ten">${icon('sua')}Sửa</button>` : ''}</div>
        <label class="kiem cnb-gat"><input type="checkbox" data-tuy="ghim" ${p.ghim ? 'checked' : ''}><span>Ghim lên đầu danh sách</span></label><label class="kiem cnb-gat"><input type="checkbox" data-tuy="tat" ${p.tat ? 'checked' : ''}><span>Tắt báo<small>Chỉ báo khi có người nhắc tên bạn</small></span></label>
        ${nhom ? html`<button type="button" class="cnb-hang" data-l="viec">${icon('viec')}<span><b>Công việc của nhóm</b><small>Việc đã giao trong nhóm, ai làm, tới đâu</small></span>${icon('phai')}</button>${p.truong ? html`<button type="button" class="cnb-hang" data-l="ht">${icon('chuong')}<span><b>Tin hệ thống vào nhóm</b><small>${p.ht.length ? `Đang bật ${p.ht.length} loại` : 'Khách mới, đơn giao lỗi, camp cần xử lý'}</small></span>${icon('phai')}</button>` : ''}
        ${p.truong && (S.da.length || p.da) ? html`<button type="button" class="cnb-hang" data-l="da">${icon('khoa')}<span><b>${p.da ? `Nhóm của dự án ${V.tenDa(p)}` : 'Nhóm chung công ty'}</b><small>${p.da ? 'Chỉ người trong dự án vào được' : p.nen ? 'Tên nhóm nhắc tới một dự án. Bấm để gắn, người ngoài dự án sẽ không vào được' : 'Nhóm bàn việc dự án thì nên gắn dự án để không lộ ra ngoài'}</small></span>${icon('phai')}</button>` : p.da ? html`<p class="mo">Nhóm của dự án ${V.tenDa(p)}, chỉ người trong dự án vào được.</p>` : ''}
        <div class="cnb-tv-dau"><h3>${V.demTv(p)} trong nhóm</h3>${p.truong ? html`<button type="button" class="nut be" data-l="them">${icon('them')}Thêm người</button>` : ''}</div>
        <ul class="cnb-tv">${tv.map(([i, tr]) => html`<li><span class="cnb-on ${NB.on.has(i) ? 'co' : ''}">${V.dd(i)}</span><span><b>${V.ten(i)}${i === S.toi ? ' (bạn)' : ''}${ai ? V.nhanLoai(i) : ''}</b><small>${tr ? 'Trưởng nhóm' : V.laAi(i) ? 'Nhân sự AI' : V.ng(i).phong || ''}</small></span>${i === S.toi ? '' : html`<button type="button" class="nut-icon" data-ng="${i}" aria-label="Thao tác với ${V.ten(i)}">${icon('ba_cham')}</button>`}</li>`)}</ul>
        <div class="cnb-cuoi"><button type="button" class="nut" data-l="roi">${icon('ra')}Rời nhóm</button>${p.truong ? html`<button type="button" class="nut do" data-l="dong">Đóng nhóm</button>` : ''}</div>` : ''}`);
    };
    const goi = async (duong, than) => { nhan(await NB.goi(duong, { id: pid, ...than })); v(); };
    v(); NB.nghe.add(v); d.addEventListener('close', () => NB.nghe.delete(v));
    on(d, 'change', '[data-tuy]', i => App.lam(i, () => goi('tuy', { [i.dataset.tuy]: i.checked })).then(ok => ok || v()));
    on(d, 'click', '[data-ng]', b => {
      const i = +b.dataset.ng, p = S.phong.get(pid), tr = p.tv.find(x => x[0] === i)?.[1];
      App.menu(b, [!V.laAi(i) && { ten: 'Nhắn riêng', icon: 'chat', lam: () => { d.dong(); NB.moRieng(i).catch(e => App.toast(e.message, 'loi')); } }, p.truong && !V.laAi(i) && { ten: tr ? 'Bỏ quyền trưởng nhóm' : 'Cho làm trưởng nhóm', icon: 'nguoi', lam: () => App.lam(null, () => goi('nhom/truong', { nguoi: i, co: !tr })) },
        p.truong && { ten: 'Mời ra khỏi nhóm', icon: 'ra', do: true, lam: async () => { if (await App.hoi(`Mời ${V.ten(i)} ra khỏi nhóm?`, { nut: 'Mời ra', nguy: true, giaiThich: 'Người này không xem được nhóm nữa, kể cả tin cũ.' })) App.lam(null, () => goi('nhom/bot', { nguoi: i })); } }]);
    });
    on(d, 'click', '[data-l]', async b => {
      const p = S.phong.get(pid), l = b.dataset.l;
      if (l === 'viec') { d.dong(); return App.diToi('muc-tieu', { tab: 'giao', phong: pid }); }
      if (l === 'ten') return hopTen(p).addEventListener('close', v); if (l === 'ht') return hopTinHT(p).addEventListener('close', v); if (l === 'da') return hopDa(p).addEventListener('close', v); if (l === 'them') return hopThem(p).addEventListener('close', v);
      const roi = l === 'roi'; if (!await App.hoi(roi ? 'Rời nhóm này?' : 'Đóng nhóm này?', { nut: roi ? 'Rời nhóm' : 'Đóng nhóm', nguy: true, giaiThich: roi ? 'Bạn không xem được tin của nhóm nữa cho tới khi có người thêm lại.' : 'Cả nhóm không mở được nữa, kể cả tin cũ.' })) return;
      App.lam(b, async () => { await NB.goi('nhom/' + l, { id: pid }); S.phong.delete(pid); d.dong(); NB.den({}); });
    });
  };
})();
