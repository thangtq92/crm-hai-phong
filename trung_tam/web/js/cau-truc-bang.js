'use strict';
/* Cấu trúc mã, cách xem Bảng phân tích: mã nguồn và cơ sở dữ liệu đặt cạnh nhau, xem theo nơi, theo mảng việc hoặc theo loại. Số từ ct_db.py */
const CTB_VAI = { chinh: '#2a78d6', ngoai: '#eb6834', dem: '#1baf7a', nhat_ky: '#eda100', cho: '#e87ba4' }, CTB_LOP = { man: ['Màn hình', '#2f62b5'], api: ['Đường API', '#e08a2e'], trong: ['Nghiệp vụ', '#7d68c4'] };
const CTB_CHIA = [['noi', 'Nơi'], ['mang', 'Mảng việc'], ['loai', 'Loại']];
const ctbByte = n => { const s = (v, l) => v.toLocaleString('vi-VN', { maximumFractionDigits: l }); return !n ? '0' : n >= 2 ** 30 ? s(n / 2 ** 30, 1) + ' GB' : n >= 2 ** 20 ? s(n / 2 ** 20, n >= 10 * 2 ** 20 ? 0 : 1) + ' MB' : fmt.so(Math.ceil(n / 1024)) + ' KB'; };
const ctbCong = (ds, f) => ds.reduce((t, r) => t + (f(r) || 0), 0), ctbNoi = v => v === 'tt' ? 'trung-tam' : v;

/* Đo kích thước ở máy chủ, chờ tới khi đo xong. Trả true nếu xong, false nếu màn đã đóng */
const ctbDo = async (con, gui = true) => {
  if (gui) await api.post(CTM + '/db/do', {});
  for (let i = 0; i < 200; i++) { await new Promise(ok => setTimeout(ok, 3000)); if (!con()) return false; const d = await api.get(CTM + '/db'); if (!d.do.dang) return true; }
  throw new Error('Đo lâu quá chưa xong. Mở lại màn này sau ít phút');
};

/* Lọc mã và dữ liệu theo phạm vi. Mỗi dòng dữ liệu là một bảng ở một nơi */
const ctbLoc = (d, pv) => {
  const du = d.bang.flatMap(b => Object.entries(b.o).map(([noi, [dong, byte, chi]]) => ({ ...b, noi, dong, byte, chi }))), da = v => !['het', 'loi', 'tt'].includes(v);
  const co = d.do.luc ? null : b => pv === 'het' || (pv === 'loi' ? b.vung === 'loi' : pv === 'tt' ? b.kho === 'tt' : b.kho === 'da' && ['loi', pv].includes(b.vung));
  const loc = pv === 'het' ? du : pv === 'loi' ? du.filter(r => r.vung === 'loi') : du.filter(r => r.noi === ctbNoi(pv)), khoa = r => r.kho + r.b;
  return { ma: pv === 'het' ? d.ma : d.ma.filter(r => r.vung === pv), du: loc, bang: co ? d.bang.filter(co) : [...new Map(loc.map(r => [khoa(r), r])).values()],
    noi: d.noi.filter(n => pv === 'het' || (pv === 'loi' ? n.ma !== 'trung-tam' : n.ma === ctbNoi(pv))), vung: d.vung.filter(([v]) => pv === 'het' || v === pv), da: da(pv) };
};

/* Một khối thanh xếp chồng. Mỗi hàng bấm mở ra được số của từng phần, nên không phải rê chuột mới biết */
const ctbThanh = (hang, mau, so) => {
  const ds = hang.map(h => ({ ...h, tong: ctbCong(Object.values(h.o), v => v) })).filter(h => h.tong).sort((a, b) => b.tong - a.tong), lon = Math.max(1, ...ds.map(h => h.tong));
  return html`<div class="ctb-thanh">${ds.map(h => { const phan = Object.entries(mau).filter(([k]) => h.o[k]);
    return html`<details><summary><span>${h.ten}</span><b class="so">${so(h.tong)}</b><i class="ctb-vach" style="width:${Math.max(.6, h.tong / lon * 100).toFixed(1)}%">${phan.map(([k, [t, m]]) => html`<u title="${t}: ${so(h.o[k])}" style="flex:${h.o[k]} 0 0;background:${m}"></u>`)}</i></summary>
      <ul>${phan.map(([k, [t, m]]) => html`<li><i style="background:${m}"></i>${t}<b class="so">${so(h.o[k])}</b><small class="mo">${fmt.pt(h.o[k], h.tong)}</small></li>`)}</ul></details>`; })}</div>`;
};
const ctbChu = mau => html`<ul class="ctb-chu">${Object.values(mau).map(([t, m]) => html`<li><i style="background:${m}"></i>${t}</li>`)}</ul>`;

/* Gom các dòng thành hàng của thanh: khoa chọn hàng, phan chọn màu */
const ctbGom = (ds, khoa, ten, phan, so) => { const o = {}; for (const r of ds) { const k = khoa(r), h = o[k] ||= { ten: ten(k), o: {} }, p = phan(r); h.o[p] = (h.o[p] || 0) + (so(r) || 0); } return Object.values(o); };

/* Bảng chéo mảng việc và nơi: nửa trên là số dòng mã, nửa dưới là dữ liệu, càng nhiều càng đậm */
const ctbCheo = (d, S, pv, do_) => {
  const tenM = i => d.mang[i] ?? 'Chưa rõ mảng', cot = pv === 'loi' ? [['loi', 'Lõi HPG'], ...d.vung.filter(([v]) => !['loi', 'tt'].includes(v))] : S.vung, o = {};
  const g = (m, v) => (o[m ?? -1] ||= {})[v] ||= { ma: 0, du: 0 };
  for (const r of S.ma) g(r.mang, r.vung).ma += r.dong;
  for (const r of S.du) g(r.mang, r.noi === 'trung-tam' ? 'tt' : r.noi).du += r.byte || 0;
  const het = Object.values(o).flatMap(Object.values), lon = k => Math.sqrt(Math.max(1, ...het.map(x => x[k]))), lm = lon('ma'), ld = lon('du');
  const nua = (k, v, l, chu) => { const p = v ? Math.round(8 + 62 * Math.sqrt(v) / l) : 0; return html`<span class="ctb-${k} ${p > 46 ? 'dam' : ''}" style="--p:${p}%">${v ? chu : ''}</span>`; };
  const hang = Object.keys(o).map(Number).sort((a, b) => (a < 0 ? 99 : a) - (b < 0 ? 99 : b));
  return html`<div class="ctb-cuon" tabindex="0" role="region" aria-label="Bảng chéo mảng việc và nơi"><table class="ctb-cheo"><thead><tr><th>Mảng việc</th>${cot.map(([, t]) => html`<th>${t}</th>`)}</tr></thead>
    <tbody>${hang.map(m => html`<tr><th>${tenM(m)}</th>${cot.map(([v, t]) => { const x = o[m][v]; return html`<td>${x ? html`<div title="${t}, ${tenM(m)}: ${fmt.so(x.ma)} dòng mã${do_ ? ', ' + ctbByte(x.du) + ' dữ liệu' : ''}">${nua('ma', x.ma, lm, fmt.so(x.ma) + ' dòng')}${do_ ? nua('du', x.du, ld, ctbByte(x.du)) : ''}</div>` : ''}</td>`; })}</tr>`)}</tbody></table></div>`;
};

/* Những thứ đáng xem lại. Mỗi mục: tên, số, vì sao, danh sách bảng nếu có */
const ctbXem = (d, S) => {
  const T = Object.fromEntries(d.vung), v = S.vung.map(([k]) => k), im = S.bang.filter(b => b.tinh === 'im'), la = S.bang.filter(b => b.tinh === 'la'), rong = S.noi.filter(n => n.byte && n.trong > 20 * 2 ** 20 && n.trong / n.byte > .2);
  const thua = v.filter(k => d.thua[k]).map(k => [k, d.thua[k]]), tong = k => ctbCong(thua, ([, x]) => x[k]), apiIm = v.filter(k => d.api[k]?.[0]).map(k => [T[k], d.api[k][0] - d.api[k][1], d.api[k][0]]), coGoi = ctbCong(v, k => d.api[k]?.[1]);
  const co = [[tong('ham'), 'hàm'], [tong('css'), 'kiểu dáng'], [tong('api'), 'đường API'], [tong('tep'), 'tệp']].filter(([n]) => n);
  return [
    co.length && { so: ctbCong(co, ([n]) => n), ten: 'chỗ mã nghi thừa', y: `${co.map(([n, t]) => `${fmt.so(n)} ${t}`).join(', ')}, chừng ${fmt.so(tong('dong'))} dòng. Chưa thấy nơi nào gọi.`, di: 'vai' },
    im.length && { so: im.length, ten: 'bảng chưa thấy nơi đọc', y: 'Máy chưa thấy chỗ nào lấy dữ liệu ra dùng.', bang: im },
    la.length && { so: la.length, ten: 'bảng lạ', y: 'Có trên đĩa nhưng mã không khai. Thường là bảng cũ còn sót lại.', bang: la },
    rong.length && { so: rong.length, ten: 'tệp dữ liệu nhiều chỗ trống', y: rong.map(n => `${n.ten} trống ${ctbByte(n.trong)}, bằng ${fmt.pt(n.trong, n.byte)}`).join('; ') + '. Thu gọn thì nhẹ hơn.' },
    coGoi && ctbCong(apiIm, r => r[1]) && { so: ctbCong(apiIm, r => r[1]), ten: 'đường API 7 ngày qua không ai gọi', y: apiIm.filter(r => r[1]).map(([t, n, c]) => `${t} ${fmt.so(n)}/${fmt.so(c)}`).join(', ') + '. Có thể là việc ít dùng, chưa chắc thừa.' },
  ].filter(Boolean);
};

const ctBang = async (noi, d0, q, di) => {
  const d = await api.get(CTM + '/db'), pv = d.vung.some(([v]) => v === q.pv) ? q.pv : 'het', chia = CTB_CHIA.some(([k]) => k === q.chia) ? q.chia : 'noi', S = ctbLoc(d, pv), do_ = !!d.do.luc;
  const T = Object.fromEntries(d.vung), tenN = Object.fromEntries(d.noi.map(n => [n.ma, n.ten])), mVai = Object.fromEntries(Object.entries(d.vai).map(([k, t]) => [k, [t, CTB_VAI[k] || 'var(--m0)']])), tenM = k => d.mang[k] ?? 'Chưa rõ mảng';
  const den = o => di({ xem: 'bang', pv: pv === 'het' ? '' : pv, chia: chia === 'noi' ? '' : chia, ...o });
  const lm = { noi: [r => r.vung, k => T[k] || k], mang: [r => r.mang, tenM], loai: [r => r.lop, k => CTB_LOP[k][0]] }[chia], ld = { noi: [r => r.noi, k => tenN[k] || k], mang: [r => r.mang, tenM], loai: [r => r.vai, k => d.vai[k] || k] }[chia];
  const hMa = ctbGom(S.ma, ...lm, r => r.lop, r => r.dong), hDu = ctbGom(S.du, ...ld, r => r.vai, r => r.byte), xem = ctbXem(d, S), thua = ctbCong(S.vung, ([v]) => { const x = d.thua[v]; return x ? x.ham + x.css + x.api + x.tep : 0; });
  const byte = ctbCong(S.du, r => r.byte), dem = ctbCong(S.du.filter(r => r.vai === 'dem'), r => r.byte), chi = ctbCong(S.du, r => r.chi), trong_ = ctbCong(S.noi, n => n.trong), nang = [...S.du].sort((a, b) => b.byte - a.byte).slice(0, 8), nhat = nang[0]?.byte || 1;
  const nghia = pv === 'het' ? 'Toàn bộ mã và mọi tệp dữ liệu của công ty.' : pv === 'loi' ? 'Mã lõi dùng chung, và các bảng do lõi khai cộng từ mọi dự án.' : pv === 'tt' ? 'Mã và dữ liệu của Trung tâm quản trị.' : `Mã viết riêng của ${T[pv]}, và toàn bộ dữ liệu đang nằm trong tệp của ${T[pv]}, kể cả bảng do lõi khai.`;
  const o = (ten, so, phu, canh) => html`<div class="ctb-o ${canh ? 'canh' : ''}"><small>${ten}</small><b>${so}</b><span class="mo">${phu}</span></div>`, chua = 'Chưa đo';
  const nutDo = chu => html`<button type="button" class="nut be" data-ctd-do ${d.do.dang ? 'disabled' : ''}>${icon('lap')}${d.do.dang ? 'Đang đo' : chu}</button>`, chuaDo = html`<div class="ctb-chua"><b>Chưa đo kích thước</b><p class="mo">Đo một lượt chừng nửa phút, không ảnh hưởng người đang làm việc.</p>${nutDo('Đo ngay')}</div>`;
  const bam = (b, chu) => html`<button type="button" class="ctm-lien" data-ctb-bang="${b}">${chu || b}</button>`, lich = pv === 'loi' ? [] : d.lich;
  ve(noi, html`<div class="ctb-loc"><label><span class="mo">Phạm vi</span><select data-ctb-pv data-khong-hinh>${[['het', 'Tất cả'], ...d.vung].map(([k, t]) => html`<option value="${k}" ${k === pv ? 'selected' : ''}>${t}</option>`)}</select></label>
      <div class="ctb-chia"><span class="mo">Chia theo</span><div class="tab" role="group" aria-label="Chia theo">${CTB_CHIA.map(([k, t]) => html`<button type="button" data-ctb-chia="${k}" aria-pressed="${k === chia}">${t}</button>`)}</div></div>
      <p class="mo">${nghia}${do_ ? ` Dữ liệu đo lúc ${fmt.gio(d.do.luc)}.` : ''}</p>${do_ ? nutDo('Đo lại') : ''}</div>
    <div class="ctb-so">${o('Dòng mã', fmt.so(ctbCong(S.ma, r => r.dong)), `${fmt.so(ctbCong(S.ma, r => r.tep))} tệp`)}${o('Mã nặng', ctbByte(ctbCong(S.ma, r => r.byte)), 'chưa nén')}${o('Mã nghi thừa', fmt.so(thua), thua ? 'chỗ nên xem lại' : 'đang sạch', thua)}${o('Bảng dữ liệu', fmt.so(S.bang.length), `${fmt.so(S.bang.filter(b => b.tinh !== 'dung').length)} bảng cần xem`)}
      ${o('Dòng dữ liệu', do_ ? fmt.so(ctbCong(S.du, r => r.dong)) : chua, do_ && S.du.some(r => r.dong == null) ? 'chưa kể bảng đếm quá lâu' : 'trong mọi bảng')}${o('Dữ liệu nặng', do_ ? ctbByte(byte) : chua, do_ ? `chỉ mục chiếm ${fmt.pt(chi, byte)}` : '')}${o('Nhớ đệm trên đĩa', do_ ? ctbByte(dem) : chua, do_ ? `${dem && dem < byte / 200 ? 'dưới 1%' : fmt.pt(dem, byte)} dữ liệu, dựng lại được` : '')}${o('Chỗ trống trong tệp', do_ ? ctbByte(trong_) : chua, pv === 'loi' ? 'cộng mọi dự án' : 'xóa rồi chưa trả lại máy')}</div>
    <div class="ctb-doi"><section class="khoi"><div class="khoi-dau"><h2>Mã nguồn</h2><small class="mo">số dòng</small></div>${hMa.length ? html`${ctbChu(CTB_LOP)}${ctbThanh(hMa, Object.fromEntries(Object.entries(CTB_LOP)), fmt.so)}` : html`<p class="mo">Không có mã viết riêng, chạy trọn bằng lõi.</p>`}</section>
      <section class="khoi"><div class="khoi-dau"><h2>Dữ liệu</h2><small class="mo">dung lượng</small></div>${do_ ? html`${ctbChu(mVai)}${ctbThanh(hDu, mVai, ctbByte)}` : chuaDo}</section></div>
    <section class="khoi"><div class="khoi-dau"><h2>Mảng việc và nơi</h2></div><p class="mo">Mỗi ô có hai số: xanh là số dòng mã, cam là dữ liệu đang chứa. Càng đậm càng nhiều.${pv === 'het' || pv === 'loi' ? ' Dữ liệu của lõi nằm ở từng dự án.' : ''}</p>${ctbCheo(d, S, pv, do_)}</section>
    <div class="ctb-doi"><section class="khoi"><div class="khoi-dau"><h2>Bảng nặng nhất</h2></div>${do_ ? html`<ol class="ctb-nang">${nang.map(r => html`<li><p>${bam(r.b)}<b class="so">${ctbByte(r.byte)}</b></p><small class="mo">${[pv === 'het' || pv === 'loi' ? tenN[r.noi] : '', d.vai[r.vai], r.dong == null ? '' : fmt.so(r.dong) + ' dòng'].filter(Boolean).join(', ')}</small><i style="width:${Math.max(.6, r.byte / nhat * 100).toFixed(1)}%;background:${CTB_VAI[r.vai] || 'var(--m0)'}"></i></li>`)}</ol>` : chuaDo}</section>
      <section class="khoi"><div class="khoi-dau"><h2>Nên xem</h2></div>${xem.length ? html`<p class="mo">Máy dò theo tên nên có thể nhầm. Kiểm lại trước khi xóa.</p><ul class="ctb-xem">${xem.map(x => html`<li><b class="so">${fmt.so(x.so)}</b><div><strong>${x.ten}</strong><p class="mo">${x.y}</p>${x.bang ? html`<p class="ctb-ten">${x.bang.slice(0, 12).map(b => bam(b.b))}${x.bang.length > 12 ? html`<span class="mo">và ${fmt.so(x.bang.length - 12)} bảng nữa</span>` : ''}</p>` : ''}${x.di ? html`<button type="button" class="ctm-lien" data-ctb-di="${x.di}">Xem từng chỗ</button>` : ''}</div></li>`)}</ul>` : html`<p class="mo">Không thấy chỗ nào cần xem lại.</p>`}</section></div>
    ${lich.length > 1 ? html`<section class="khoi"><div class="khoi-dau"><h2>Dữ liệu lớn lên theo ngày</h2></div><div data-ctb-lich></div></section>` : ''}<div data-ctb-ram></div>`);
  if (lich.length > 1) BD.duong($('[data-ctb-lich]', noi), { nhan: lich.map(([n]) => fmt.ngay(n).slice(0, 5)), loat: [{ ten: 'Dung lượng', so: lich.map(([, x]) => ctbCong(pv === 'het' ? Object.values(x) : [x[ctbNoi(pv)]], v => v) / 2 ** 20) }], dang: n => fmt.so(Math.round(n)) + ' MB', cao: 200, moTa: 'Dung lượng dữ liệu từng ngày' });
  $('[data-ctb-pv]', noi).addEventListener('change', e => den({ pv: e.target.value === 'het' ? '' : e.target.value }));
  on(noi, 'click', '[data-ctb-chia]', b => den({ chia: b.dataset.ctbChia === 'noi' ? '' : b.dataset.ctbChia }));
  on(noi, 'click', '[data-ctb-bang]', b => di({ xem: 'db', b: b.dataset.ctbBang })); on(noi, 'click', '[data-ctb-di]', b => di({ xem: b.dataset.ctbDi }));
  const goc = noi.firstElementChild, con = () => goc.isConnected, cho = async gui => { if (await ctbDo(con, gui)) { const moi = noi.cloneNode(false); noi.replaceWith(moi); await ctBang(moi, d0, q, di); } };
  $$('[data-ctd-do]', noi).forEach(b => b.addEventListener('click', () => App.lam(b, () => cho(true))));
  if (d.do.dang) cho(false).catch(() => {});
  api.get(CTM + '/db/ram').then(r => { const ds = (r.ds || []).filter(x => pv === 'het' || (pv === 'loi' ? x.ma !== 'trung-tam' : x.ma === ctbNoi(pv))); if (!con() || !ds.length) return;
    ve($('[data-ctb-ram]', noi), html`<section class="khoi"><div class="khoi-dau"><h2>Nhớ đệm trong RAM</h2></div><p class="mo">Kết quả giữ sẵn để mở màn nhanh, tính từ lần mở máy gần nhất. Tỷ lệ trúng cao nghĩa là ít phải tính lại.</p>
      <div class="ctb-ram">${ds.map(x => { const t = x.trung + x.tinh; return html`<div><b>${x.ten}</b><span class="ctb-trung"><i style="width:${t ? x.trung / t * 100 : 0}%"></i></span><small>${t ? `Trúng ${fmt.pt(x.trung, t)}` : 'Chưa có lượt nào'}${x.byte == null ? '' : ', ' + ctbByte(x.byte)}, ${fmt.so(x.muc)} mục</small></div>`; })}</div></section>`); }).catch(() => {});
};
