'use strict';
/* Thẻ "Nhân bản" của màn Tăng, tắt, lên camp (dao-ads.js gọi App.nhanBan(host, q)).
   Trái: cây chiến dịch, nhóm, bài kèm mẫu quảng cáo thật để tích chọn. Phải: cách nhân, số bản, ngân sách, giờ chạy. Máy chủ: fb_kho.py; gửi lệnh và lịch sử: DK.
   Chọn gì cũng quy về bài: tích camp hay nhóm là tích các bài đang bật trong đó */
(() => {
  Object.assign(_i, { nb_mo: 'M9 6l6 6-6 6', nb_nhom: 'M4 5h16v5H4zM4 14h16v5H4z', nb_gop: 'M5 4v5a3 3 0 0 0 3 3h11M5 20v-5a3 3 0 0 1 3-3M15 8l4 4-4 4', nb_tach: 'M4 12h5M9 12V5h10M9 12v7h10M9 12h10' });
  /* [tên, icon, giải thích, cấp gửi lên Facebook] */
  const CACH = {
    nguyen: ['Giữ nguyên cấu trúc', 'chep', 'Mỗi camp ra một camp mới, đủ nhóm và bài đã tích', 'camp'],
    gop: ['Gộp vào một camp', 'nb_gop', 'Mọi bài đã tích dồn vào một nhóm của một camp mới', 'camp'],
    bai_nhom: ['Mỗi bài một nhóm', 'nb_nhom', 'Một camp mới, mỗi bài chạy riêng một nhóm', 'camp'],
    nhom_camp: ['Mỗi nhóm một camp', 'nb_tach', 'Tách từng nhóm đã tích ra camp riêng', 'camp'],
    bai_camp: ['Mỗi bài một camp', 'nb_tach', 'Tách từng bài đã tích ra camp riêng', 'camp'],
    them_nhom: ['Thêm nhóm vào camp có sẵn', 'them', 'Không tạo camp mới, chỉ thêm nhóm', 'nhom'],
    them_bai: ['Thêm bài vào nhóm có sẵn', 'them', 'Không tạo camp mới, chỉ thêm bài', 'bai'],
  };
  const NUT = { MESSAGE_PAGE: 'Gửi tin nhắn', SHOP_NOW: 'Mua ngay', LEARN_MORE: 'Tìm hiểu thêm', ORDER_NOW: 'Đặt hàng', SIGN_UP: 'Đăng ký', CALL_NOW: 'Gọi ngay', GET_OFFER: 'Nhận ưu đãi' }, LOAI = { VIDEO: 'Video', PHOTO: 'Ảnh', SHARE: 'Bài chia sẻ', STATUS: 'Bài viết' };
  const TT = [['bat', 'Đang bật'], ['tat', 'Đã tắt'], ['', 'Tất cả']], XEP = [['dt', 'Doanh số cao'], ['roas', 'ROAS cao'], ['chi', 'Chi nhiều'], ['ten', 'Tên A đến Z']], KY = [['7', 'Số 7 ngày'], ['3', 'Số 3 ngày'], ['14', 'Số 14 ngày'], ['30', 'Số 30 ngày']];
  const BAI = 30, boDau = s => String(s || '').normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/gi, 'd').toLowerCase(), gon = v => App.ads.tien(v), so1 = v => Number(String(v).replace(/[^\d-]/g, '') || 0), rutTen = s => s.replace(/\s*(-\s*)?(Bản sao|Copy|NB \d\d-\d\d).*$/i, '').trim() || s;

  App.nhanBan = async (host, q = {}) => {
    const { maMoi, oTien, soCamp } = DK.dung;
    let D = null; await DK.tai();
    ve(host, html`<div data-tren></div><div data-chinh></div><div data-viec></div>`);
    const vung = k => $(`[data-${k}]`, host), theo = DK.khoi(vung('viec'), () => { if (!D && DK.duoc()) App.nhanBan(host, q); }, vung('tren'));
    if (!DK.duoc()) return ve(vung('chinh'), html`<section class="khoi">${trong('Chưa nhân bản được từ CRM', DK.S?.bat ? 'Quản lý chưa cho bạn bấm lệnh trên Facebook.' : 'Quản lý mở quyền điều khiển Facebook trước, rồi quay lại đây.')}</section>`);
    const F = { ky: '7', tt: 'bat', tk: '', page: '', xep: 'dt', tim: q.tim || '' };
    D = await api.get('/api/fb/kho', { ky: F.ky });
    MS.nhoAnh(D);
    const cay = {}, hong = {}, mo = new Set(), chonB = new Map(), C = { cach: 'nguyen', so: 1, ns: 'giu', dat: 300000, pt: 20, duoi: 'NB ' + fmt.ngay(congNgay(homNay(), 1)).slice(0, 5).replace('/', '-'), chay: 'tat', ngay: congNgay(homNay(), 1), khung: '', nhan: '', nhanNhom: '' };
    let cho = [], dangLay = false, theoTrang, daGan = false;
    const con = () => { daGan ||= host.isConnected; return !daGan || host.isConnected; }; // khung vẽ màn ở ngoài trang rồi mới gắn vào: chưa gắn lần nào thì chưa phải là đã rời màn
    const camp = id => D.ds.find(c => c.id === id), cacBai = c => cay[c]?.nhom.flatMap(g => g.bai) || [];

    ve(vung('chinh'), html`<div class="nb-khung"><section class="nb-trai"><div class="loc nb-loc"><input type="search" name="tim" value="${F.tim}" placeholder="Tìm tên camp, mã hàng, Page" aria-label="Tìm tên camp, mã hàng, Page">
        ${chon('tk', [...new Set(D.ds.map(c => c.tk))].sort(), '', { rong: 'Tất cả tài khoản', nhan: 'Tài khoản' })}${chon('page', [...new Set(D.ds.map(c => c.page))].sort().map(p => [p, p ? App.tenPage(p) : 'Chưa rõ']), '', { rong: 'Tất cả Page', nhan: 'Page' })}${chon('ky', KY, F.ky, { nhan: 'Kết quả tính trong' })}${chon('xep', XEP, F.xep, { nhan: 'Sắp xếp' })}
        ${dienThoai() ? chon('tt', TT, F.tt, { nhan: 'Trạng thái camp' }) : html`<div class="tab" role="group" aria-label="Trạng thái camp">${TT.map(([k, t]) => html`<button type="button" data-tt="${k}" aria-pressed="${String(k === F.tt)}">${t}</button>`)}</div>`}</div><div data-ds></div></section>
      <aside class="khoi nb-phai" data-phai aria-label="Cách nhân bản"></aside></div><button type="button" class="nut chinh nb-day" data-xuong hidden></button>`);
    const oDs = vung('ds'), oPhai = vung('phai');

    /* ---------- Cây ---------- */
    const tick = (cap, id, ten) => html`<label class="nb-tick"><input type="checkbox" data-tick="${cap}" value="${id}" aria-label="Chọn ${{ camp: 'camp', nhom: 'nhóm', bai: 'bài' }[cap]} ${ten}"></label>`;
    const tt = r => r.bat ? '' : html`<span class="tt">Đang tắt</span>`;
    const mau = (a, lop) => a.anh ? anhSP({ ma: a.ten, anh: [a.anh] }, lop) : html`<span class="anh-sp trong-anh ${lop}" data-cho-anh="${a.id}" aria-hidden="true">${icon('hop')}</span>`;
    const veBai = a => html`<div class="nb-bai ${a.bat ? '' : 'tat'}" data-o-bai="${a.id}">${tick('bai', a.id, a.ten)}${mau(a, 'nb-anh')}<div class="nb-chu"><b title="${a.ten}">${a.ten}</b>${a.tieu_de ? html`<span class="nb-tieu">${a.tieu_de}</span>` : ''}${a.chu ? html`<p title="${a.chu}">${a.chu}</p>` : html`<p class="mo">Mẫu này không có chữ riêng, xem ở bài viết.</p>`}
        <span class="nb-nhan">${LOAI[a.loai] ? html`<span>${LOAI[a.loai]}</span>` : ''}${a.nut ? html`<span>${NUT[a.nut] || 'Có nút bấm'}</span>` : ''}${tt(a)}${/^\d+_\d+$/.test(a.bai_viet) ? html`<a href="https://www.facebook.com/${a.bai_viet}" target="_blank" rel="noopener noreferrer">Xem bài viết</a>` : ''}</span><div class="dk-so">${soCamp(a)}</div></div></div>`;
    const veNhom = g => html`<div class="nb-nhom"><div class="nb-nhom-dau">${tick('nhom', g.id, g.ten)}${icon('nb_nhom')}<b title="${g.ten}">${g.ten}</b>${tt(g)}<span class="mo">${g.bai.length} bài${g.ngan_sach ? `, ${gon(g.ngan_sach)}/ngày` : ''}</span><span class="dk-so">${soCamp(g)}</span></div><div class="nb-bai-ds">${g.bai.map(veBai)}</div></div>`;
    const veCamp = c => {
      const t = cay[c.id], m = mo.has(c.id), bai = cacBai(c.id);
      return html`<div class="nb-dau">${tick('camp', c.id, c.ten)}<button type="button" class="nb-mo" data-mo="${c.id}" aria-expanded="${String(m)}">${icon('nb_mo')}${MS.anh(c.ma)}<span class="nb-ten"><b title="${c.ten}">${c.ten}</b><small>${c.tk}, ${App.tenPage(c.page)}${t ? `, ${t.nhom.length} nhóm, ${bai.length} bài, ${gon(t.ngan_sach)}/ngày${t.abo ? ' ở nhóm' : ''}` : ''}</small></span></button>
          <div class="nb-kq">${(t || c).bat ? html`<span class="tt tot">Đang bật</span>` : html`<span class="tt">Đang tắt</span>`}<span class="so">Doanh số <b>${gon(c.dt)}</b></span>${soCamp(c)}</div>
          <div class="nb-dai">${t ? bai.slice(0, 8).map(a => mau(a, 'be')) : hong[c.id] ? '' : html`<span class="mo">Đang lấy mẫu…</span>`}${bai.length > 8 ? html`<span class="mo">+${bai.length - 8}</span>` : ''}</div></div>
        ${hong[c.id] ? html`<p class="nhac vang">${icon('canh')}<span>${hong[c.id]} <button type="button" class="nut be" data-doc-lai="${c.id}">Đọc lại</button></span></p>` : ''}
        ${m && t ? html`<div class="nb-than">${t.thieu ? html`<p class="mo">Camp này quá nhiều bài, chỉ hiện 50 nhóm và 100 bài đầu.</p>` : ''}${t.tron_doi ? html`<p class="nhac vang">${icon('canh')}<span>Camp đặt ngân sách trọn đời, chỉ nhân bản được trên Facebook.</span></p>` : ''}${t.nhom.length ? t.nhom.map(veNhom) : trong('Camp chưa có nhóm quảng cáo')}</div>` : m && !hong[c.id] ? html`<p class="mo nb-cho">Đang đọc nhóm và bài trên Facebook…</p>` : ''}`;
    };
    const oCamp = id => $(`[data-o-camp="${id}"]`, oDs), veLai = id => { const e = oCamp(id), c = camp(id); if (e && c) { ve(e, veCamp(c)); dongBo(); } };

    /* Tích hay chưa đều tính từ tập bài đã chọn, nên ba tầng luôn khớp nhau */
    const dongBo = () => {
      for (const i of $$('[data-tick]', oDs)) {
        const id = i.value, cap = i.dataset.tick, bai = cap === 'bai' ? [{ id }] : cap === 'camp' ? cacBai(id) : Object.values(cay).flatMap(c => c.nhom).find(g => g.id === id)?.bai || [], n = bai.filter(a => chonB.has(a.id)).length;
        i.checked = n > 0 && n === bai.length; i.indeterminate = n > 0 && n < bai.length;
        i.closest('.nb-bai, .nb-nhom-dau, .nb-camp')?.classList.toggle('chon', n > 0);
      }
    };

    /* ---------- Đọc Facebook: các camp đang nhìn thấy, mỗi lần 5 camp, ảnh tải sau ---------- */
    const layCay = async ids => {
      const can = ids.filter(i => !cay[i]); if (!can.length) return;
      try {
        const d = await api.get('/api/fb/kho_cay', { ids: can.join(','), ky: F.ky });
        Object.assign(cay, d.cay); for (const i of can) if (cay[i]) delete hong[i]; else hong[i] = 'Không đọc được camp này trên Facebook, có thể đã xóa.';
      } catch (e) { for (const i of can) hong[i] = e.message; }
      if (!con()) return;
      can.forEach(veLai); layAnh(can);
    };
    const layAnh = async ids => {
      const thieu = ids.flatMap(i => [...cacBai(i)].sort((a, b) => b.bat - a.bat)).filter(a => !a.anh && !a.hoi); thieu.forEach(a => { a.hoi = true; });
      for (let i = 0; i < thieu.length && con(); i += 20) {
        const lo = thieu.slice(i, i + 20), kq = await api.post('/api/fb/anh_mau', { ids: lo.map(a => a.id) }).catch(() => null); if (!kq) return;
        for (const a of lo) if (kq.anh[a.id]) { a.anh = kq.anh[a.id]; for (const e of $$(`[data-cho-anh="${a.id}"]`, oDs)) e.outerHTML = _v(mau(a, e.classList.contains('be') ? 'be' : 'nb-anh')); }
      }
    };
    const chayHang = async () => { if (dangLay) return; dangLay = true; while (cho.length && con()) await layCay(cho.splice(0, 5)); dangLay = false; };

    /* ---------- Danh sách ---------- */
    const loc = () => {
      const t = boDau(F.tim), ds = D.ds.filter(c => (!F.tt || c.bat === (F.tt === 'bat')) && (!F.tk || c.tk === F.tk) && (!F.page || c.page === F.page) && (!t || boDau(`${c.ten} ${c.ma} ${c.page} ${c.tk}`).includes(t)));
      return F.xep === 'ten' ? ds.sort((a, b) => a.ten.localeCompare(b.ten, 'vi')) : ds.sort((a, b) => (b[F.xep] ?? -1) - (a[F.xep] ?? -1) || b.chi - a.chi);
    };
    const veDs = () => {
      const ds = loc(); if (theoTrang) return theoTrang(ds);
      theoTrang = App.chiaTrang(oDs, ds, tr => {
        queueMicrotask(() => { dongBo(); cho = tr.map(c => c.id).filter(i => !cay[i] && !hong[i]); layAnh(tr.map(c => c.id)); chayHang(); });
        return tr.length ? html`${tr.map(c => html`<article class="nb-camp" data-o-camp="${c.id}">${veCamp(c)}</article>`)}` : trong('Không có camp nào khớp', 'Đổi bộ lọc, hoặc chọn Tất cả thay cho Đang bật.');
      }, 10);
    };

    /* ---------- Dựng danh sách bản mới từ những gì đã chọn ---------- */
    const theoNhom = () => { const m = new Map(); for (const b of chonB.values()) (m.get(b.g.id) || m.set(b.g.id, { g: b.g, c: b.c, bai: [] }).get(b.g.id)).bai.push(b.a); return [...m.values()]; };
    const theoCamp = () => { const m = new Map(); for (const n of theoNhom()) (m.get(n.c.id) || m.set(n.c.id, { c: n.c, nhom: [] }).get(n.c.id)).nhom.push(n); return [...m.values()]; };
    const dung = () => {
      const nhom = theoNhom(), id = a => a.id, tien = (c, ds) => cay[c.id].abo ? ds.reduce((t, g) => t + g.ngan_sach, 0) : cay[c.id].ngan_sach, abo = c => cay[c.id].abo, v = [], them = (o, ten, goc, toi = 1) => v.push({ ...o, ten: rutTen(ten), goc, toi });
      if (C.cach === 'nguyen') for (const { c, nhom: n } of theoCamp()) them({ cap: 'camp', id: c.id, bai: n.flatMap(x => x.bai.map(id)) }, c.ten, tien(c, n.map(x => x.g)), abo(c) ? n.length : 1);
      if (C.cach === 'bai_nhom') for (const { c, nhom: n } of theoCamp()) { const bai = n.flatMap(x => x.bai); them({ cap: 'camp', id: c.id, tach: true, bai: bai.map(id) }, c.ten, tien(c, n.flatMap(x => x.bai.map(() => x.g))), abo(c) ? bai.length : 1); }
      if (C.cach === 'nhom_camp') for (const { c, g, bai } of nhom) them({ cap: 'camp', id: c.id, nhom: g.id, bai: bai.map(id) }, `${rutTen(c.ten)} - ${g.ten}`, tien(c, [g]));
      if (C.cach === 'bai_camp') for (const { c, g, bai } of nhom) for (const a of bai) them({ cap: 'camp', id: c.id, nhom: g.id, bai: [a.id] }, `${rutTen(c.ten)} - ${a.ten}`, tien(c, [g]));
      if (C.cach === 'gop' && nhom.length) { const k = nhom.find(n => n.g.id === C.khung) || nhom[0]; them({ cap: 'camp', id: k.c.id, nhom: k.g.id, bai: nhom.flatMap(n => n.bai.map(id)) }, k.c.ten, tien(k.c, [k.g])); }
      if (C.cach === 'them_nhom') for (const { c, g, bai } of nhom) them({ cap: 'nhom', id: g.id, dich: C.nhan, bai: bai.map(id) }, g.ten, abo(c) ? g.ngan_sach : 0);
      if (C.cach === 'them_bai') for (const { g, bai } of nhom) for (const a of bai) them({ cap: 'bai', id: a.id, dich: C.nhanNhom || '' }, a.ten, 0);
      return v.flatMap(x => Array.from({ length: C.so }, (_, i) => {
        const duoi = (C.duoi.trim() ? ' - ' + C.duoi.trim() : '') + (C.so > 1 ? ` #${i + 1}` : ''), coTien = x.cap === 'camp' || (x.cap === 'nhom' && x.goc > 0);
        return { ...x, coTien, ten: x.ten.slice(0, 200 - duoi.length) + duoi, ngan_sach: !coTien ? 0 : C.ns === 'dat' ? C.dat : Math.round(x.goc * (C.ns === 'pt' ? 1 + C.pt / 100 : 1) / 1000) * 1000 };
      }));
    };
    const loiChung = ds => {
      const tk = new Set([...chonB.values()].map(b => b.c.tk_id));
      if (!ds.length) return 'Tích chọn camp, nhóm hoặc bài ở bên trái.';
      if (ds.length > D.moi_luot) return `Đang ra ${ds.length} bản, mỗi lượt tối đa ${D.moi_luot}. Giảm số bản hoặc bỏ bớt.`;
      if (C.cach === 'gop' && tk.size > 1) return 'Facebook chỉ cho gộp bài trong cùng một tài khoản quảng cáo. Các bài đã chọn đang ở nhiều tài khoản.';
      if (C.nhan && tk.size > 1) return 'Các bài đã chọn đang ở nhiều tài khoản, không đưa chung vào một nơi được.';
      if (C.cach === 'them_bai' && C.nhan && !C.nhanNhom) return 'Chọn nhóm sẽ nhận bài.';
      if (ds.some(x => x.bai?.length > BAI)) return `Có bản mang hơn ${BAI} bài. Bỏ bớt bài.`;
      return ds.map(loiTien).find(Boolean) || '';
    };
    const loiTien = x => !x.coTien ? '' : x.ngan_sach > D.tran ? `Ngân sách ${fmt.tien(x.ngan_sach)} cao hơn mức quản lý cho phép là ${fmt.tien(D.tran)}.` : x.ngan_sach < D.it_nhat * x.toi ? `Ngân sách ${fmt.tien(x.ngan_sach)} quá thấp, cần ít nhất ${fmt.tien(D.it_nhat * x.toi)}.` : '';

    /* ---------- Cột phải ---------- */
    const vePhai = () => {
      const nhom = theoNhom(), nCamp = new Set(nhom.map(n => n.c.id)).size, coDich = C.cach.startsWith('them_'), tk = nhom[0]?.c.tk_id, tien = C.cach !== 'them_bai';
      if (C.nhan && camp(C.nhan)?.tk_id !== tk) C.nhan = C.nhanNhom = '';
      if (C.cach === 'them_bai' && C.chay === 'hen') C.chay = 'tat';
      ve(oPhai, html`<div class="nb-phai-dau"><h2>Nhân bản</h2>${chonB.size ? html`<button type="button" class="nut be phu" data-bo>Bỏ chọn hết</button>` : ''}</div>
        <div class="nb-dem"><span><b>${nCamp}</b> camp</span><span><b>${nhom.length}</b> nhóm</span><span><b>${chonB.size}</b> bài</span></div>
        ${chonB.size ? html`<details class="nb-da-chon"><summary>Xem bài đã chọn</summary><ul>${[...chonB.values()].map(b => html`<li><span title="${b.c.ten}">${b.a.ten}<small class="mo">${b.c.ten}</small></span><button type="button" class="nut-icon" data-bo-bai="${b.a.id}" aria-label="Bỏ ${b.a.ten}">${icon('dong')}</button></li>`)}</ul></details>` : ''}
        <h3>Cách nhân</h3><div class="nb-cach" role="radiogroup" aria-label="Cách nhân">${Object.entries(CACH).map(([k, [t, i, p]]) => html`<label><input type="radio" name="cach" value="${k}" ${k === C.cach ? 'checked' : ''}>${icon(i)}<span><b>${t}</b><small>${p}</small></span></label>`)}</div>
        ${C.cach === 'gop' && nhom.length > 1 ? o('Lấy đối tượng, cài đặt từ nhóm', chon('khung', nhom.map(n => [n.g.id, `${n.g.ten} (${n.c.ten})`]), C.khung || nhom[0].g.id)) : ''}
        ${coDich ? o(C.cach === 'them_nhom' ? 'Camp nhận' : 'Camp có nhóm nhận', chon('nhan', D.ds.filter(c => !tk || c.tk_id === tk).sort((a, b) => b.bat - a.bat).map(c => [c.id, `${c.ten}${c.bat ? '' : ' (đang tắt)'}`]), C.nhan, { rong: C.cach === 'them_nhom' ? 'Cùng camp với bản gốc' : 'Cùng nhóm với bản gốc' })) : ''}
        ${C.cach === 'them_bai' && C.nhan ? cay[C.nhan] ? o('Nhóm nhận', chon('nhanNhom', cay[C.nhan].nhom.map(g => [g.id, g.ten]), C.nhanNhom, { rong: 'Chọn nhóm' })) : html`<p class="mo">${hong[C.nhan] || 'Đang đọc các nhóm của camp này…'}</p>` : ''}
        <h3>Số bản</h3><div class="nb-so"><button type="button" class="nut" data-so="-1" aria-label="Bớt một bản">−</button><input name="so" inputmode="numeric" value="${C.so}" aria-label="Số bản mỗi mục"><button type="button" class="nut" data-so="1" aria-label="Thêm một bản">+</button><span class="mo">bản cho mỗi mục</span></div>
        ${tien ? html`<h3>Ngân sách mỗi ngày</h3><div class="tab nb-ns" role="group" aria-label="Ngân sách">${[['giu', 'Như bản gốc'], ['dat', 'Đặt mới'], ['pt', 'Tăng, giảm %']].map(([k, t]) => html`<button type="button" data-ns="${k}" aria-pressed="${String(k === C.ns)}">${t}</button>`)}</div>${C.ns === 'dat' ? o('Mỗi bản', oTien('dat', C.dat)) : C.ns === 'pt' ? o('Phần trăm so với bản gốc', html`<input name="pt" inputmode="numeric" value="${C.pt}">`, { goi: 'Ghi số âm để giảm, ví dụ -20' }) : ''}` : ''}
        <h3>Khi nào chạy</h3><div class="nb-chay">${[['tat', 'Tạo xong để tắt'], ['hen', 'Hẹn ngày chạy'], ['ngay', 'Chạy ngay']].filter(x => C.cach !== 'them_bai' || x[0] !== 'hen').map(([k, t]) => html`<label class="kiem"><input type="radio" name="chay" value="${k}" ${k === C.chay ? 'checked' : ''}><span>${t}</span></label>`)}${C.chay === 'hen' ? html`<input type="date" name="ngay" value="${C.ngay}" min="${congNgay(homNay(), 1)}" max="${congNgay(homNay(), 14)}" aria-label="Chạy từ 0 giờ ngày"><small class="mo">Từ 0 giờ ngày này mới tiêu tiền</small>` : ''}</div>
        ${o('Đuôi tên bản mới', html`<input name="duoi" maxlength="40" value="${C.duoi}" autocomplete="off">`, { goi: 'Nhiều bản thì tự thêm #1, #2' })}
        <div class="nb-chot" data-chot></div>`);
      veChot();
    };
    const veChot = () => {
      const ds = dung(), loi = loiChung(ds), tong = ds.reduce((t, x) => t + x.ngan_sach, 0), ten = { camp: 'camp mới', nhom: 'nhóm mới', bai: 'bài mới' }[CACH[C.cach][3]];
      ve(vung('chot'), html`${loi ? html`<p class="${ds.length ? 'nhac vang' : 'mo'}">${loi}</p>` : html`<p>Sẽ tạo <b>${ds.length} ${ten}</b>${tong ? html`, tổng <b class="so">${fmt.tien(tong)}</b> mỗi ngày` : ''}.</p>`}<button type="button" class="nut chinh" data-xem-truoc ${loi ? 'disabled' : ''}>Xem lại rồi nhân bản</button>`);
      const d = vung('xuong'); d.hidden = !chonB.size; d.textContent = `Đã chọn ${chonB.size} bài, chọn cách nhân`;
    };
    const doiChon = () => { dongBo(); vePhai(); };

    /* ---------- Xem lại rồi gửi ---------- */
    const xemTruoc = () => {
      const ds = dung(), ma = maMoi(), loi = loiChung(ds); if (loi) return App.toast(loi, 'loi');
      const chay = C.chay, ngay = C.ngay, tongTien = d => { const t = $$('[name^=ns]', d).reduce((s, i) => s + so1(i.value), 0); return t ? html`Tổng ngân sách <b class="so">${fmt.tien(t)}</b> mỗi ngày. ` : ''; }, khi = { tat: 'Tạo xong để tắt, chưa tiêu tiền.', hen: `Chạy từ 0 giờ ${thuNgay(ngay)}.`, ngay: 'Chạy ngay, bắt đầu tiêu tiền khi tạo xong.' }[chay];
      App.modal({
        huongDan: 'dao-ads.nhan-ban', tieuDe: `Nhân bản ${ds.length} ${{ camp: 'camp', nhom: 'nhóm', bai: 'bài' }[ds[0].cap]}`, rong: 'rong', nut: chay === 'ngay' ? 'Nhân bản và chạy ngay' : 'Nhân bản',
        than: html`<p class="${chay === 'ngay' ? 'nhac vang' : ''}"><span><span data-tong></span>${khi}</span></p><p class="mo">${CACH[C.cach][0]}. ${CACH[C.cach][2]}. Sửa tên, ngân sách từng bản ngay ở đây nếu cần.</p>
          <div class="bang nb-xem"><table><thead><tr><th>#</th><th>Tên bản mới</th><th>Bài</th>${ds[0].cap !== 'bai' ? html`<th class="phai-chu">Ngân sách ngày</th>` : ''}</tr></thead><tbody>${ds.map((x, i) => html`<tr><td class="so">${i + 1}</td><td><input name="ten${i}" value="${x.ten}" maxlength="200" aria-label="Tên bản ${i + 1}" autocomplete="off"></td><td class="so">${x.bai ? x.bai.length : 1}</td>${x.cap !== 'bai' ? html`<td class="phai-chu">${x.coTien ? html`<input class="o-tien so" name="ns${i}" inputmode="numeric" value="${fmt.so(x.ngan_sach)}" aria-label="Ngân sách bản ${i + 1}">` : html`<span class="mo">Theo camp</span>`}</td>` : ''}</tr>`)}</tbody></table></div>`,
        mo: d => { const t = () => ve($('[data-tong]', d), tongTien(d)); t(); on(d, 'input', '[name^=ns]', t); },
        luu: async f => {
          const gui = ds.map((x, i) => ({ ...x, ten: (f['ten' + i] || '').trim(), ...(x.coTien ? { ngan_sach: so1(f['ns' + i]) } : {}) }));
          for (const [i, x] of gui.entries()) { if (!x.ten) throw new Error(`Bản ${i + 1} chưa có tên`); const l = loiTien(x); if (l) throw new Error(`Bản ${i + 1}: ${l}`); }
          const kq = await api.post('/api/fb/nhan_nhieu', { ma, chay, ngay: chay === 'hen' ? ngay : '', viec: gui.map(({ cap, id, ten, bai, ngan_sach, nhom, tach, dich, coTien }) => ({ cap, id, ten, bai, nhom, tach, dich, ...(coTien ? { ngan_sach } : {}) })) });
          if (!kq.xong.length) throw new Error(kq.bo[0]?.loi || 'Chưa gửi được bản nào');
          App.toast(`Đã gửi ${kq.xong.length} việc. Theo dõi ở mục Việc trên Facebook phía dưới`); chonB.clear(); doiChon(); theo?.().then(() => vung('viec').scrollIntoView({ behavior: 'smooth', block: 'start' }));
          if (kq.bo.length) App.modal({ huongDan: 'dao-ads.nhan-ban', tieuDe: `${kq.bo.length} bản chưa gửi được`, than: html`<ul class="dk-ds">${kq.bo.map(b => html`<li>${b.ten}<span class="qd-do">${b.loi}</span></li>`)}</ul>` });
        },
      });
    };

    /* ---------- Bấm ---------- */
    on(oDs, 'click', '[data-mo]', b => { const i = b.dataset.mo; mo.has(i) ? mo.delete(i) : mo.add(i); veLai(i); $(`[data-mo="${i}"]`, oDs)?.focus(); if (!cay[i]) layCay([i]); });
    on(oDs, 'click', '[data-doc-lai]', b => { const i = b.dataset.docLai; delete hong[i]; veLai(i); layCay([i]); });
    on(oDs, 'change', '[data-tick]', async i => {
      const id = i.value, cap = i.dataset.tick, bat = i.checked, cId = i.closest('[data-o-camp]').dataset.oCamp;
      if (!cay[cId]) { i.disabled = true; await layCay([cId]); i.disabled = false; if (!cay[cId]) { i.checked = false; return App.toast(hong[cId] || 'Chưa đọc được camp này', 'loi'); } }
      const c = camp(cId), nhom = cay[cId].nhom.filter(g => cap === 'camp' || (cap === 'nhom' ? g.id === id : g.bai.some(a => a.id === id)));
      let ds = nhom.flatMap(g => g.bai.filter(a => cap !== 'bai' || a.id === id).map(a => ({ a, g, c })));
      if (bat && cay[cId].tron_doi && cap !== 'bai') App.toast('Camp này đặt ngân sách trọn đời, chỉ nhân bản được trên Facebook', 'loi');
      else if (!bat) ds.forEach(x => chonB.delete(x.a.id));
      else { if (cap !== 'bai') { const chay = ds.filter(x => x.a.bat && (cap === 'nhom' || x.g.bat)); if (chay.length) ds = chay; }
        if (ds.every(x => chonB.has(x.a.id))) nhom.forEach(g => g.bai.forEach(a => chonB.delete(a.id))); // ô đang tích một phần, bấm lần nữa là bỏ hết
        else { ds.forEach(x => chonB.set(x.a.id, x)); if (cap === 'camp') { mo.add(cId); veLai(cId); } } }
      doiChon();
    });
    let hen = 0; const doiLoc = () => { theoTrang(loc()); };
    on(host, 'input', '.nb-loc [name=tim]', i => { F.tim = i.value.trim(); clearTimeout(hen); hen = setTimeout(doiLoc, 250); });
    on(host, 'change', '.nb-loc select', s => { if (s.name === 'ky') return doiKyNb(s); F[s.name] = s.value; doiLoc(); });
    on(host, 'click', '.nb-loc [data-tt]', b => { F.tt = b.dataset.tt; $$('.nb-loc [data-tt]', host).forEach(x => x.setAttribute('aria-pressed', String(x === b))); doiLoc(); });
    const doiKyNb = s => App.lam(s, async () => { try { D = MS.nhoAnh(await api.get('/api/fb/kho', { ky: s.value })); } catch (e) { s.value = F.ky; throw e; } F.ky = s.value; for (const k in cay) if (![...chonB.values()].some(x => x.c.id === k)) delete cay[k]; doiLoc(); });
    on(oPhai, 'click', '[data-bo]', () => { chonB.clear(); doiChon(); }); on(oPhai, 'click', '[data-bo-bai]', b => { chonB.delete(b.dataset.boBai); doiChon(); });
    on(oPhai, 'click', '[data-so]', b => { C.so = Math.max(1, Math.min(10, C.so + +b.dataset.so)); $('[name=so]', oPhai).value = C.so; veChot(); });
    on(oPhai, 'click', '[data-ns]', b => { C.ns = b.dataset.ns; vePhai(); }); on(oPhai, 'click', '[data-xem-truoc]', xemTruoc);
    on(oPhai, 'input', '[name=so], [name=dat], [name=pt], [name=duoi]', i => { C[i.name] = i.name === 'duoi' ? i.value : i.name === 'so' ? Math.max(1, Math.min(10, so1(i.value))) : i.name === 'pt' ? Math.max(-90, Math.min(300, so1(i.value))) : so1(i.value); veChot(); });
    on(oPhai, 'change', '[name=cach], [name=khung], [name=nhan], [name=nhanNhom], [name=chay], [name=ngay], [name=so]', async i => {
      if (i.name === 'so') return i.value = C.so;
      C[i.name] = i.value; if (i.name === 'cach' || i.name === 'nhan') C.nhanNhom = ''; if (i.name === 'cach') C.nhan = '';
      vePhai(); $(`[name=${i.name}]${i.type === 'radio' ? ':checked' : ''}`, oPhai)?.focus();
      if (C.cach === 'them_bai' && C.nhan && !cay[C.nhan]) { await layCay([C.nhan]); vePhai(); }
    });
    on(host, 'click', '[data-xuong]', () => oPhai.scrollIntoView({ behavior: 'smooth' }));
    vePhai(); veDs();
  };
})();
