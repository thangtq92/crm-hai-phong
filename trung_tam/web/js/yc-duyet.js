'use strict';
/* Thẻ Duyệt việc của Sổ yêu cầu: gom yêu cầu mới, duyệt vào hàng chờ đội nhận, lưu tạm, loại trừ (yc_duyet.py) */
Object.assign(_i, { yc_lai: 'M20 11a8 8 0 1 0-2.300 6M20 4v7h-7', yc_cam: 'M12 3a9 9 0 1 0 0 18a9 9 0 0 0 0-18M5.700 5.700l12.600 12.600', yc_may: 'M12 3l2 6.500L20.500 12L14 14.500L12 21l-2-6.500L3.500 12L10 9.500z' });
const YCD = '/tt/api/so-yeu-cau/duyet';
const YCD_NGAN = { moi: ['dong_ho', 'cam'], hang: ['viec', 'xanh'], gui: ['len', 'troi'], xong: ['xong', 'la'], tam: ['kho', 'tim'], loai: ['yc_cam', 'do'] };
const YCD_KHOA = { D: '/tt/api/so-yeu-cau/khoa', ten: 'Khóa đọc yêu cầu', mo: 'Cho Claude trên cloud tự lấy việc đã duyệt, theo lịch', tao: 'Claude trên cloud đọc được các việc đã duyệt và ảnh kèm theo. Không đọc được gì khác và không sửa được gì.', bo: 'Đội trên cloud không đọc được việc nữa nên CRM cũng không giao được.' };
/* Lịch sử đổi ngăn: yc-lich-su.js */
const YCD_NGUON = { doc: ['doc', 'chep', 'Tài liệu'], so: ['claude', 'nguoi', 'Chờ bạn trong sổ'], claude: ['tu_tim', 'tim', 'Claude đề xuất'], tay: ['claude', 'sua', 'Tự thêm'], nv: ['doc', 'nguoi', 'Nhân viên gửi'] };
const YCD_NUT = {
  moi: [['hang', 'Duyệt', 'chinh'], ['tam', 'Lưu tạm'], ['loai', 'Loại trừ']], hang: [['moi', 'Bỏ duyệt'], ['tam', 'Lưu tạm'], ['loai', 'Loại trừ']],
  gui: [['hang', 'Đưa lại vào hàng'], ['loai', 'Loại trừ']], tam: [['hang', 'Duyệt', 'chinh'], ['loai', 'Loại trừ']], loai: [['moi', 'Lấy lại']], xong: [],
};
const YCD_TRONG = { moi: 'Không có yêu cầu nào chờ duyệt', hang: 'Chưa có việc nào trong hàng', gui: 'Chưa giao việc nào cho đội', xong: 'Chưa có việc nào xong', tam: 'Chưa lưu tạm việc nào', loai: 'Chưa loại trừ việc nào' };
const ycTab = (dang, cho) => html`<div class="tab yc-tab">${[['so', 'Lịch sử'], ['duyet', 'Duyệt việc'], ['ls-duyet', 'Lịch sử duyệt']].map(([k, t]) => html`<button type="button" data-yc-tab="${k}" aria-pressed="${String(k === dang)}">${k === 'duyet' ? ycTabDuyet(cho) : t}</button>`)}</div>`;
const ycGanTab = el => on(el, 'click', '[data-yc-tab]', b => App.diToi('so-yeu-cau', b.dataset.ycTab === 'so' ? {} : { tab: b.dataset.ycTab }));
const ycTabDuyet = cho => html`Duyệt việc${cho ? html` <b class="yc-dem">${fmt.so(cho)}</b>` : ''}`;
const _ycdNut = ([m, t, lop = ''], id = '') => html`<button type="button" class="nut ${lop}" data-dat="${m}" ${id ? html`data-id="${id}"` : ''}>${t}</button>`;
const _ycdNoi = r => { const [lop, i, t] = YCD_NGUON[r.nguon]; return html`<span class="yc-noi ${lop}">${icon(i)}${t}</span>`; };
const _ycdLoai = (r, d) => r.loai ? html`<span class="yc-loai">${d.loai[r.loai]}</span>` : '', _ycdGui = r => r.nguoi ? html`<span class="yc-gui">${ycAnh(r.nguoi)}<span>${r.nguoi.ten}</span></span>` : '';
/* Việc nhân sự AI làm ở dự án: không giao đội phần mềm, chỉ nói đang ở đâu và mở tới đó */
const _ycdTl = (r, tt) => r.tl && tt !== 'loai' && tt !== 'xong' ? html`<small class="mo">${r.tl.da ? `Làm ở dự án ${r.tl.da}` : 'Làm ở dự án'}</small>${r.tl.cu ? html`<small class="mo">Duyệt từ trước hoặc chưa rõ ai giao nên chưa tự mở. Cần làm thì bấm Mở ở dự án.</small>` : ''}${r.tl.duoi_ban ? html`<small><b>Sẽ chạy dưới tên bạn</b>, vì người giao chưa có hồ sơ ở dự án.</small>` : ''}${r.tl.ly || r.tl.thu ? html`<small class="xau">${[r.tl.ly ? `Chưa mở được: ${r.tl.ly}` : 'Dự án chưa trả lời', r.tl.thu && `CRM thử lại lúc ${r.tl.thu.slice(11, 16)}`].filter(Boolean).join(', ')}</small>` : ''}` : '';
/* Dòng mang mã việc chứ không mang số thứ tự, nên thêm bớt dòng khác thì dòng này không phải vẽ lại */
const _ycdDong = (r, d, nut, tt) => html`${nut ? html`<td class="ycd-o"><label class="ycd-tick"><input type="checkbox" data-chon="${r.id}" aria-label="Chọn ${r.ma}"></label></td>` : ''}<td class="dau-the"><button type="button" class="sl-ten" data-mo="${r.id}"><b class="yc-gon">${r.tieu || r.hoi}</b></button>${r.tieu && r.mo ? html`<p class="yc-gon yc-mo">${r.mo}</p>` : ''}${ycQuyet(r, tt)}${ycDai(r.anh, r.id)}${r.ly ? html`<p class="mo">Lý do: ${r.ly}</p>` : ''}</td>
  <td class="ycd-noi" data-nhan="Nơi yêu cầu">${_ycdGui(r) || _ycdNoi(r)}${ycUu(r, d.uu)}${_ycdLoai(r, d)}<small class="mo so">${r.ma}, ${fmt.gio(r.gui || r.doi || r.luc)}${r.sua ? ', đã sửa' : ''}</small>${r.tl ? _ycdTl(r, tt) : gdNhan(r)}</td><td class="ycd-nut">${nut ? html`${ycChoTra(r, tt) ? '' : r.tl && r.tl.cu && tt === 'hang' ? html`<button type="button" class="nut" data-mo-tl="${r.id}">Mở ở dự án</button>` : r.tl && r.tl.duong ? html`<a class="nut" href="${r.tl.duong}">Mở ở dự án</a>` : tt === 'gui' && !r.phien && !r.tl ? html`<button type="button" class="nut" data-giao-mot="${r.id}">Giao cho đội</button>` : _ycdNut(nut, r.id)}<button type="button" class="nut-icon ycd-them" data-them="${r.id}" aria-haspopup="menu" aria-label="Việc khác với ${r.ma}" title="Việc khác">${icon('ba_cham')}</button>` : ''}</td>`;
const _ycdGom = d => html`${d.gom_luc ? `Lấy tài liệu lần cuối ${fmt.gio(d.gom_luc)}. ` : 'Chưa lấy lần nào. '}Lấy từ <a href="${d.tai_lieu}" target="_blank" rel="noopener noreferrer">tài liệu yêu cầu</a>, dòng Chờ bạn trong sổ và đề xuất của Claude. CRM tự lấy lại mỗi 10 phút. ${d.gom_loi?.cau ? html`<b class="xau">Lần lấy lúc ${fmt.gio(d.gom_loi.luc)} chưa được: ${d.gom_loi.cau}</b> ` : ''}${d.anh_tt.dang ? html`<b role="status">Đang lấy ảnh trong tài liệu, chừng nửa phút.</b>` : d.anh_tt.loi ? html`<b class="xau">${d.anh_tt.loi}</b>` : ''}`;
const ycRieng = d => d.rieng.length ? ` ${d.rieng.slice(0, 5).join(', ')}${d.rieng.length > 5 ? ` và ${d.rieng.length - 5} việc nữa` : ''} do CRM tự tạo nên phải giao riêng: đánh dấu các việc đó rồi bấm Giao.` : '';
const ycDuyet = async (el, q) => {
  let trang = +q.trang || 1, d = await api.get(YCD, q.ma ? { ma: q.ma } : { tt: YCD_NGAN[q.ngan] ? q.ngan : 'moi', trang, moi: soDong() }), { tt } = d; const g = tt === 'hang' || tt === 'gui' ? await gdTai() : {}, soGiao = () => d.lo.length, daChon = () => [...chon.keys()].filter(i => !muc[i].tl && (tt !== 'gui' || !muc[i].phien));
  if (!d.ds.length && d.tong && trang > 1) return App.diToi('so-yeu-cau', { tab: 'duyet', ngan: tt });
  const di = them => App.diToi('so-yeu-cau', Object.fromEntries(Object.entries({ tab: 'duyet', ngan: tt, ...them }).filter(([, v]) => v)));
  /* chon: mã việc -> {lan: số lần người gửi đã sửa, dau: câu đội hỏi} lúc đánh dấu. muc: các mục đang thấy hoặc đang đánh dấu, theo mã việc */
  const chon = new Map(), muc = {};
  ve(el, html`${plThe('so-yeu-cau', 'duyet')}<div class="dau"><h1>Sổ yêu cầu</h1>${ycTab('duyet', d.dem.moi)}<button type="button" class="nut" data-gom>${icon('yc_lai')}<span>Tổng hợp yêu cầu</span></button><button type="button" class="nut chinh" data-moi>${icon('them')}<span>Thêm yêu cầu</span></button></div>
    <p class="mo yc-gom"><span class="pld-luc so" data-luc></span>. <span data-o-gom></span></p><div data-o-ngan></div>
    ${q.ma ? html`<p class="nhac">${icon('chep')}<span>Đang xem riêng ${q.ma}.</span><button type="button" class="nut" data-bo-ma>Xem cả ngăn</button></p>` : ''}<div data-o-tu></div><div data-o-goi></div><div data-o-ds></div><div class="ycd-giao"></div><div class="ycd-khoa"></div>`);
  const [oLuc, oGom, oNgan, oGoi, oDs] = ['luc', 'o-gom', 'o-ngan', 'o-goi', 'o-ds'].map(k => $(`[data-${k}]`, el));
  const veChon = () => {
    const thanh = $('.ycd-thanh', el), het = $('[data-het]', el), c = $('[data-giao-doi] span', oGoi), n = chon.size, k = c && daChon().length;
    if (thanh) { thanh.hidden = !n; $('b', thanh).textContent = `Đã chọn ${n}`; het.checked = d.ds.every(r => chon.has(r.id)); for (const o of $$('[data-chon]', el)) o.checked = chon.has(+o.dataset.chon); }
    if (c) c.textContent = k ? `Giao ${Math.min(k, 30)} việc đã chọn` : `Giao ${soGiao()} việc cho đội`;
  };
  let khung = '', tb = null;
  const ve_ = sang => {
    const nut = YCD_NUT[tt], coNut = nut.length > 0;
    for (const i of Object.keys(muc)) if (!chon.has(+i)) delete muc[i];
    for (const r of d.ds) muc[r.id] = r;
    plVa($('[data-yc-tab=duyet]', el), ycTabDuyet(d.dem.moi)); plVa(oGom, _ycdGom(d));
    plVa(oNgan, Tam.nhom({ thuoc: 'data-ngan', dang: tt, nhan: 'Ngăn', ds: Object.entries(d.ten).sort((a, b) => Object.keys(YCD_NGAN).indexOf(a[0]) - Object.keys(YCD_NGAN).indexOf(b[0])).map(([m, t]) => ({ khoa: m, ten: t, icon: YCD_NGAN[m][0], mau: YCD_NGAN[m][1], so: d.dem[m] })) }));
    /* Số trong khối này thay riêng, để nút Giao vẫn là nút cũ khi đóng hộp trả con trỏ về */
    plVa(oGoi, tt === 'hang' && d.doi > 0 && !q.ma ? html`<div class="khoi yc-goi">${icon('viec')}<div><b data-tong></b><small>${g.doc ? 'Đội tự nhận theo lịch, việc Gấp trước. Muốn làm ngay thì bấm Giao.' : 'Đội chưa tự nhận được vì chưa có khóa đọc yêu cầu.'}${ycRieng(d)}</small></div>${gdPhu(g)}${gdNut(g, 0)}</div>` : tt === 'gui' && d.chep.length && !q.ma ? html`<div class="khoi yc-goi">${icon('chep')}<div><b>${d.chep.length} việc mới chép lệnh, chưa có phiên nào nhận</b><small>Chưa dán vào Claude thì bấm Giao, CRM mở phiên luôn. Đã dán rồi thì để nguyên.${ycRieng(d)}</small></div>${gdNut(g, 0)}</div>` : '');
    const oTong = $('[data-tong]', oGoi); if (oTong) oTong.textContent = `${fmt.so(d.doi)} việc đã duyệt`;
    const pt = _v(phanTrang({ tong: d.tong, trang, moi: d.moi })), kieu = tt + (d.ds.length ? 'bang' + !!pt : 'trong');
    if (kieu !== khung) {
      khung = kieu;
      ve(oDs, d.ds.length ? html`<div class="bang the yc-bang ycd-bang">${new An(pt)}<table><thead><tr>${coNut ? html`<th class="ycd-o"><label class="ycd-tick"><input type="checkbox" data-het aria-label="Chọn cả trang"></label></th>` : ''}<th>Yêu cầu</th><th class="ycd-noi">Nơi yêu cầu</th><th class="ycd-nut"><span class="an-chu">Việc cần làm</span></th></tr></thead><tbody></tbody></table></div>
        ${coNut ? html`<div class="ycd-thanh" hidden aria-live="polite"><b></b>${nut.map(n => _ycdNut(n))}<select data-uu aria-label="Đổi mức ưu tiên"><option value="">Đổi mức</option>${Object.entries(d.uu).map(([k, t]) => html`<option value="${k}">${t}</option>`)}</select><button type="button" class="nut" data-xoa="">Xóa</button></div>` : ''}` : trong(YCD_TRONG[tt], tt === 'moi' ? 'Bấm Thêm yêu cầu để tự ghi, hoặc Tổng hợp yêu cầu để lấy mục mới trong tài liệu.' : ''));
      tb = $('tbody', oDs);
    }
    if (tb) { if (pt) plVaTrang($('.ycd-bang', oDs), pt); plVaDong(tb, d.ds.map(r => [r.ma, _ycdDong(r, d, nut[0], tt)]), sang); }
    veChon();
  };
  /* Số mới từ máy chủ. Việc đang đánh dấu mà bị đẩy sang trang khác thì hỏi riêng: còn ở ngăn này thì vẫn giữ dấu */
  const lay = async () => {
    const hoi = o => plDoc(YCD + '?' + new URLSearchParams(o)).then(r => r.d), r = await hoi(q.ma ? { ma: q.ma } : { tt, trang, moi: d.moi });
    if (!r.ds.length && r.tong && trang > 1) { trang = 1; return lay(); }
    const con = new Set(r.ds.map(v => v.id));
    await Promise.all([...chon.keys()].filter(i => !con.has(i)).map(async i => { const m = await hoi({ ma: 'YC-' + i }).catch(e => { if (e.ma === 404) return null; throw e; }); if (m?.tt === r.tt) muc[i] = m.ds[0]; else chon.delete(i); }));
    d = r; tt = r.tt; ve_(true); veTu?.();
  };
  ve_(false);
  const veTu = tt === 'hang' || tt === 'gui' ? tgKhoi($('[data-o-tu]', el), () => nhip.ngay()) : null; veTu?.();
  const nhip = plHoi(el, '/tt/api/phong-lap-trinh/duyet/nhip', { dau: '', lay, bao: (tot, luc) => plLuc(oLuc, tot, luc) }), lai = () => nhip.ngay(), xong = ids => { for (const i of ids) chon.delete(i); return lai(); };
  /* Yêu cầu của nhân viên: duyệt thì gửi kèm số lần sửa lúc đánh dấu, không làm thì ghi lý do cho người gửi */
  const datLai = async (ids, m, ly) => {
    const nv = ids.map(i => muc[i]).filter(r => r?.nguon === 'nv');
    if (m === 'loai' && nv.length && ly == null) return App.modal({ tieuDe: `Không làm ${nv.length === 1 ? nv[0].ma : `${nv.length} yêu cầu`}`, rong: 'nho', nut: 'Loại trừ', than: o('Lý do', html`<textarea name="ly" rows="3" maxlength="300" required></textarea>`, { bat: true, goi: 'Người gửi và cả công ty đọc được câu này.' }),
      luu: async f => { if (!(f.ly || '').trim()) throw new Error('Ghi lý do để người gửi biết'); await datLai(ids, m, f.ly.trim()); } });
    const lan = Object.fromEntries(nv.map(r => [r.id, chon.get(r.id)?.lan ?? r.lan])), hoi = ids.map(i => muc[i]).filter(r => r?.quyet), dau = Object.fromEntries(hoi.map(r => [r.id, chon.has(r.id) ? chon.get(r.id).dau : r.quyet.dau]));
    /* Người gửi vừa sửa, hoặc đội vừa hỏi câu khác sau lúc đánh dấu: máy chủ không nhận, bỏ dấu các dòng đó để đọc lại */
    try { await api.post(YCD, { viec: 'dat', ids, tt: m, ly: ly || '', lan, dau }); } catch (e) { await lai(); for (const r of nv) if (lan[r.id] !== muc[r.id]?.lan) chon.delete(r.id); for (const r of hoi) if (dau[r.id] !== muc[r.id]?.quyet?.dau) chon.delete(r.id); veChon(); throw e; }
    App.toast(m === 'hang' ? `Đã duyệt ${ids.length} việc, chờ đội nhận` : `Đã chuyển ${ids.length} việc sang ${d.ten[m]}`); await xong(ids);
  };
  /* Lệnh hiện ra trước, bấm chép mới tính là đã gửi */
  const goi = ds => { const ids = ds.map(r => r.id), anh = ds.reduce((t, r) => t + r.anh.length, 0); return App.modal({ tieuDe: 'Chép lệnh để làm ngay', rong: 'nho', nut: 'Chép lệnh', than: html`<p>Chép lệnh của <b>${ids.length} việc</b> rồi dán vào phiên Claude Code. Các việc này sang ngăn Đã giao đội với dấu Mới chép lệnh, vì CRM không biết bạn đã dán chưa.</p>
    ${anh ? html`<p>Có <b>${anh} ảnh</b> đi kèm. Tải về rồi kéo thả cùng lệnh, tên tệp đã ghi sẵn mã việc.</p><p><button type="button" class="nut" data-tai-anh>${icon('tai')}<span>Tải ${anh} ảnh</span></button></p>` : ''}<p><a href="https://claude.ai/code" target="_blank" rel="noopener noreferrer">Mở Claude Code</a></p>`,
    mo: h => on(h, 'click', '[data-tai-anh]', b => App.lam(b, () => ycTaiAnh(ds), `Đã tải ${anh} ảnh`)),
    luu: async () => { const r = await api.post(YCD, { viec: 'gui', ids }); await App.chep(r.chu, `Đã chép lệnh ${r.so} việc, dán vào Claude Code`); await xong(ids); } }); };
  ycGanTab(el);
  if (tt === 'hang' || tt === 'gui') { veKhoaXem($('.ycd-khoa', el), YCD_KHOA); if ('noi' in g) gdKhoi($('.ycd-giao', el), g, () => App.lamMoi()); }
  if (q.noi && 'noi' in g && !gdDuoc(g)) moNgay(el, () => { if (g.noi) $('.ycd-khoa', el).scrollIntoView({ block: 'center' }); else gdDan(g, () => di({})); });
  on(el, 'click', '[data-bo-ma]', () => di({})); if (q.ma && d.ds.length) moNgay(el, () => $('[data-mo]', el).click());
  on(el, 'click', '[data-moi]', b => App.lam(b, () => ycSoan(d)));
  /* Mỗi dòng một nút chính theo ngăn, các việc còn lại nằm trong nút ba chấm */
  on(el, 'click', '[data-them]', b => { const r = muc[b.dataset.them]; App.menu(b, [...YCD_NUT[tt].slice(ycChoTra(r, tt) || tt === 'gui' && !r.phien ? 0 : 1).map(([m, ten]) => ({ ten, icon: YCD_NGAN[m][0], lam: () => App.lam(b, () => datLai([r.id], m)) })), { ten: 'Phiếu lệnh', icon: 'chep', lam: () => App.lam(b, () => ycPhieu({ ...r, tt })) }, { ten: 'Sửa', icon: 'sua', lam: () => App.lam(b, () => ycSoan(d, { ...r, tt })) }, { ten: 'Xóa', icon: 'xoa', do: true, lam: () => App.lam(b, () => ycXoa([r.id], r.ma, r.nguoi)) }]); });
  on(el, 'click', '[data-xoa]', b => App.lam(b, () => { return ycXoa([...chon.keys()], `${chon.size} yêu cầu`, [...chon.keys()].some(i => muc[i]?.nguoi)); }));
  on(el, 'change', '[data-uu]', s => s.value && App.lam(s, async () => { await api.post(YCS, { viec: 'uu', ids: [...chon.keys()], uu: +s.value }); App.toast(`Đã đổi mức ${chon.size} việc`); s.value = ''; await xong([...chon.keys()]); }));
  on(el, 'click', '[data-gom]', b => App.lam(b, async () => { const r = await api.post(YCD, { viec: 'gom' }); App.toast(r.moi ? `Có ${r.moi} yêu cầu mới` : 'Không có yêu cầu mới'); if (tt === 'moi' && !q.ma) await lai(); else di({ ngan: '' }); }));
  on(el, 'click', '[data-ngan]', b => di({ ngan: b.dataset.ngan }));
  on(el, 'click', '[data-trang]', b => di({ trang: b.dataset.trang })); on(el, 'change', '[name=moi]', () => di({}));
  const danh = (o, r) => o.checked ? chon.has(r.id) || chon.set(r.id, { lan: r.lan, dau: r.quyet?.dau || '' }) : chon.delete(r.id);
  on(el, 'change', '[data-chon]', o => { danh(o, muc[o.dataset.chon]); veChon(); });
  on(el, 'change', '[data-het]', o => { for (const r of d.ds) danh(o, r); veChon(); });
  on(el, 'click', '[data-dat]', b => App.lam(b, () => datLai(b.dataset.id ? [+b.dataset.id] : [...chon.keys()], b.dataset.dat)));
  const laySap = async () => {
    const ds = (chon.size ? [...chon.keys()].map(i => muc[i]) : (await api.get(YCD, { tt: 'hang', moi: 30 })).ds).filter(r => !r.tl).slice(0, 30);
    if (!ds.length) throw new Error(chon.size ? 'Việc đang chọn làm ở dự án, không chép lệnh cho đội phần mềm. Bỏ chọn rồi chép lại' : 'Chưa có việc nào của đội phần mềm để chép lệnh');
    return ds;
  };
  on(el, 'click', '[data-goi]', b => App.lam(b, async () => goi(await laySap()))); on(el, 'click', '[data-goi-phu]', b => gdMenuPhu(b, async () => goi(await laySap())));
  on(el, 'click', '[data-mo-tl]', b => { const id = +b.dataset.moTl; App.modal({ tieuDe: `Mở YC-${id} ở dự án`, rong: 'nho', nut: 'Mở việc', than: html`<p>Nhân sự AI bắt đầu làm ngay ở dự án. Dự án đã nối AI thì lượt này tốn tiền AI.</p>${muc[id]?.tl?.duoi_ban ? html`<p><b>Việc này sẽ chạy dưới tên bạn</b>, vì người giao chưa có hồ sơ ở dự án.</p>` : ''}`,
    luu: async () => { try { await api.post('/tt/api/so-yeu-cau/tro-ly', { id }, { signal: AbortSignal.timeout(60000) }); } catch (e) { lai(); throw e; } App.toast(`Đã mở YC-${id} ở dự án`); await xong([id]); } }); });
  on(el, 'click', '[data-giao-mot]', b => { const ids = [+b.dataset.giaoMot]; gdGiao(ids, () => xong(ids), true); }); ycGanQuyet(el, muc, xong);
  on(el, 'click', '[data-giao-doi]', b => App.lam(b, async () => { if (!daChon().length && [...chon.keys()].some(i => muc[i].tl)) throw new Error('Việc đang chọn làm ở dự án, không giao đội phần mềm. Bỏ chọn rồi bấm Giao'); const ids = (daChon().length ? daChon() : d.lo).slice(0, 30); gdGiao(ids, () => xong(ids), tt === 'gui'); }));
  ycGanAnh(el, muc, b => { const r = muc[b.dataset.mo]; return { tieuDe: r.ma, noi: { yc: r.id }, mo: h => ycGanQuyet(h, { [r.id]: r }, async ids => { h.dong(); await xong(ids); }), than: html`<p class="yc-hang">${_ycdGui(r)}${_ycdNoi(r)}${_ycdLoai(r, d)}${ycUu(r, d.uu)}</p><p class="yc-hoi">${r.tieu || r.hoi}</p>${r.tieu && r.mo ? html`<p class="yc-ct-mo">${r.mo}</p>` : ''}${ycQuyet(r, tt)}${r.ly ? html`<p>Lý do không làm: ${r.ly}</p>` : ''}<p class="mo">Lấy về ${fmt.gio(r.luc)}${r.doi ? `, đổi ngăn ${fmt.gio(r.doi)}` : ''}${r.gui ? `, giao đội ${fmt.gio(r.gui)}` : ''}.</p>` }; });
};
