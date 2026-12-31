'use strict';
/* Cấu trúc mã theo dự án: danh sách chức năng kèm số chạy thật, và dòng chảy của một chức năng từ màn hình tới bảng dữ liệu */
const CT_TT = { loi: ['Đang lỗi', 'xau'], cham: ['Cần xem', 'chu-y'], im: ['Không ai mở', ''], tot: ['Chạy tốt', 'tot'] };
const ctGiay = ms => ms ? ms < 1000 ? `${fmt.so(Math.round(ms))} ms` : `${fmt.so(Math.round(ms / 100) / 10)} giây` : '';
const CT_LOC = [['', 'Tất cả', () => true], ['loi', 'Đang lỗi', f => f.tt === 'loi'], ['cham', 'Cần xem', f => f.tt === 'cham'], ['im', 'Không ai mở', f => f.tt === 'im'], ['doi', 'Đổi ở bản mới', f => f.doi], ['rieng', 'Riêng dự án', f => f.rieng]];
const ctDuAn = async (noi, d, q, di) => {
  if (q.cn) return ctChucNang(noi, q, di);
  const r = await api.get(CTM + '/du-an', q.ma ? { ma: q.ma } : {}), het = r.nhom.flatMap(([, ds]) => ds);
  const loc = CT_LOC.filter(([k, , f]) => !k || het.some(f)), chonLoc = loc.find(([k]) => k === (q.loc || '')) || loc[0];
  const nhom = r.nhom.map(([n, ds]) => [n, ds.filter(chonLoc[2])]).filter(([, ds]) => ds.length), lon = Math.max(1, ...het.map(f => f.goi));
  const xau = het.filter(f => ['loi', 'cham'].includes(f.tt)).sort((a, b) => (b.tt === 'loi') - (a.tt === 'loi') || b.hong + b.loi - a.hong - a.loi || b.cham - a.cham);
  /* Nhiều chức năng cùng gọi một đường hỏng thì cùng báo: gộp vào chức năng đứng trước đã có đủ các chỗ hỏng đó */
  const cum = []; for (const f of xau) { const c = cum.find(c => f.goc.every(g => c.f.goc.includes(g))); if (c) c.cung.push(f.ten); else cum.push({ f, cung: [] }); }
  const T = r.tong, noi2 = ds => ds.filter(Boolean).join(', '), soLoi = r.ma === 'tt' ? 'trung-tam' : r.ma, demLoi = het.filter(f => f.tt === 'loi').length;
  const cau = [`${r.ngay} ngày qua có ${demLoi} chức năng đang lỗi`, [T.hong && `${fmt.so(T.hong)} lượt hỏng ở ${T.duong} đường gọi`, T.loi && `${T.loi} lỗi trong Sổ lỗi`].filter(Boolean).join(' và ')].filter(Boolean).join(', do ');
  const ngoai = noi2([T.ngoai.hong && `${fmt.so(T.ngoai.hong)} lượt hỏng`, T.ngoai.loi && `${T.ngoai.loi} lỗi`]);
  const chuoi = f => [[f.man, 'man', 'tệp màn'], [f.api, 'api', 'API'], [f.nv, 'trong', 'nghiệp vụ'], [f.bang, 'bang', 'bảng']];
  ve(noi, html`<div class="ctm-da" role="group" aria-label="Dự án">${r.ds.map(([k, t]) => html`<button type="button" data-ctm-ma="${k}" aria-pressed="${k === r.ma}">${t}</button>`)}</div>
    <div class="ctm-loc2" role="group" aria-label="Lọc chức năng">${loc.map(([k, t, f]) => html`<button type="button" class="nut be" data-ctm-loc="${k}" aria-pressed="${k === chonLoc[0]}">${t} <b>${het.filter(f).length}</b></button>`)}</div>
    ${T.hong || T.loi || ngoai || T.cu ? html`<p class="mo ctm-tong">${demLoi ? `${cau}. Một chỗ hỏng có thể làm nhiều chức năng cùng báo.` : ''}${ngoai ? ` Còn ${ngoai} chưa gắn được với chức năng nào.` : ''}${T.cu ? ` Thêm ${T.cu} lỗi chưa đánh dấu đã sửa nhưng quá ${r.ngay} ngày không gặp lại.` : ''} <a href="#so-loi?ma=${soLoi}">Mở Sổ lỗi</a></p>` : ''}
    ${xau.length ? html`<section class="khoi ctm-hx"><div class="khoi-dau"><h2>Nên xử lý trước ở ${Object.fromEntries(r.ds)[r.ma]}</h2>${ctNut('da', r.ma, 'Giao Claude sửa tất cả')}</div><ul>${cum.slice(0, 5).map(({ f, cung }) => html`<li><span><b>${f.ten}</b><small class="mo">${[f.hong && `${fmt.so(f.hong)} lượt hỏng`, f.loi && `${f.loi} lỗi chưa sửa`, f.bao && `${f.bao} lần báo chậm hoặc cảnh báo`, f.cham > 800 && `lúc chậm ${ctGiay(f.cham)}`].filter(Boolean).join(', ')}. ${f.hong || f.loi ? 'Tìm vì sao hỏng, sửa và thêm phép kiểm.' : 'Gộp câu hỏi dữ liệu, nhớ kết quả ít đổi.'}${cung.length ? ` Cùng chỗ này: ${[...new Set(cung)].join(', ')}.` : ''}</small></span>${ctNut('cn', `${r.ma}|${f.id}`)}</li>`)}</ul>${cum.length > 5 ? html`<p class="mo">Còn ${cum.length - 5} chỗ nữa, có nút giao ở từng dòng bên dưới.</p>` : ''}</section>` : html`<p class="khoi mo">Dự án này không có chức năng nào đang lỗi hay chậm trong ${r.ngay} ngày.</p>`}
    ${nhom.map(([n, ds]) => html`<section class="khoi ctm-nhom"><h2>${n}</h2><ul>${ds.map(f => html`<li class="${_ctGiao ? 'co-nut' : ''}"><button type="button" class="ctm-cn" data-ctm-cn="${f.id}">
      <span class="ctm-ten"><b>${f.ten}</b><span class="tt ${CT_TT[f.tt][1]}">${CT_TT[f.tt][0]}</span>${f.rieng ? html`<span class="tt xanh">Riêng dự án</span>` : ''}${f.doi ? html`<span class="tt chu-y">Đổi ${f.doi} tệp</span>` : ''}</span>
      <span class="ctm-chuoi">${chuoi(f).map(([so, l, t]) => html`<i class="ctm-${l}"><b>${so}</b> ${t}</i>`)}</span>
      <span class="ctm-song">${f.goi ? html`<i class="ctm-thanh" style="--day:${Math.round(100 * Math.sqrt(f.goi / lon))}%"></i>` : ''}${f.chung ? '' : html`<span>${f.lan ? `${fmt.so(f.lan)} lượt mở, ${f.nguoi} người` : 'Chưa ai mở'}</span>`}<span>${fmt.so(f.goi)} lượt gọi</span>${f.cham ? html`<span>chậm nhất ${ctGiay(f.cham)}</span>` : ''}${f.hong + f.loi ? html`<span class="ctm-hong">${f.hong ? `${fmt.so(f.hong)} lượt hỏng` : ''}${f.hong && f.loi ? ', ' : ''}${f.loi ? `${f.loi} lỗi chưa sửa` : ''}</span>` : ''}<span>${f.kiem}/${f.api} API có phép kiểm</span></span></button>${['loi', 'cham'].includes(f.tt) ? ctNut('cn', `${r.ma}|${f.id}`, 'Giao sửa') : ''}</li>`)}</ul></section>`)}
    <p class="mo">Lượt mở, lượt gọi, tốc độ và lỗi lấy từ ${r.ngay} ngày gần nhất trên chính hệ thống này.</p>`);
  on(noi, 'click', '[data-ctm-ma]', b => di({ ma: b.dataset.ctmMa })); on(noi, 'click', '[data-ctm-loc]', b => di({ ma: r.ma, loc: b.dataset.ctmLoc }));
  on(noi, 'click', '[data-ctm-cn]', b => di({ ma: r.ma, cn: b.dataset.ctmCn }));
};
const ctChucNang = async (noi, q, di) => {
  const r = await api.get(CTM + '/chuc-nang', { ma: q.ma, man: q.cn }), f = r.cn, NHIEU = 14, tenBang = b => b.replace(/^tt:/, '');
  let dang = '', mo = false;
  const canh = [...r.man.flatMap(([t, , ds]) => r.api.filter(a => ds.includes(a.p)).map(a => ['m' + t, 'a' + a.cach + a.p])), ...r.api.flatMap(a => a.qua.map(t => ['a' + a.cach + a.p, 'n' + t])), ...r.day.map(([t, b, k]) => ['n' + t, 'b' + b, k])];
  const qua = new Set(r.day.map(([, b]) => b)); r.api.forEach(a => Object.entries(a.bang).forEach(([b, k]) => qua.has(b) || canh.push(['a' + a.cach + a.p, 'b' + b, k])));
  /* Chọn một API thì chỉ sáng đúng phần nó đi qua; chọn chỗ khác thì sáng các API liên quan */
  const lien = k => { const s = new Set([k]), cua = k[0] === 'a' ? r.api.filter(a => 'a' + a.cach + a.p === k) : r.api.filter(a => k[0] === 'n' ? a.qua.includes(k.slice(1)) : k[0] === 'b' ? k.slice(1) in a.bang : r.man.some(([t, , ds]) => 'm' + t === k && ds.includes(a.p)));
    for (const a of cua) { s.add('a' + a.cach + a.p); r.man.forEach(([t, , ds]) => ds.includes(a.p) && (k[0] !== 'm') && s.add('m' + t)); if (k[0] !== 'b') Object.keys(a.bang).forEach(b => (k[0] === 'n' ? r.day.some(([t, x]) => t === k.slice(1) && x === b) : true) && s.add('b' + b)); if (k[0] !== 'n') a.qua.forEach(t => (k[0] === 'b' ? r.day.some(([x, b]) => x === t && b === k.slice(1)) : true) && s.add('n' + t)); } return s; };
  /* Tệp có ghi bảng nhưng API đang chọn chỉ đọc thì dây là đọc */
  const laGhi = (a, b, k) => k === 'ghi' && (dang[0] === 'a' ? r.api.find(x => 'a' + x.cach + x.p === dang).bang[b.slice(1)] === 'ghi' : r.bang.some(([t, , n]) => t === b.slice(1) && n));
  const mau = a => a.hong ? 'xau' : (a.p95 || 0) > 800 ? 'chu-y' : a.lan ? 'tot' : '';
  const cot = (l, ten, ds, x) => html`<div class="ctm-c ctm-${l}"><h3>${icon(CT_LOP[l])}${ten} <span class="so">${ds.length}</span></h3>${(mo ? ds : ds.slice(0, NHIEU)).map(x)}${!mo && ds.length > NHIEU ? html`<button type="button" class="nut be" data-ctm-mo>Xem thêm ${ds.length - NHIEU}</button>` : ''}${ds.length ? '' : html`<p class="mo">Không có</p>`}</div>`;
  const nut = (k, ten, phu, them) => html`<button type="button" class="ctm-n" data-ctm-n="${k}" aria-pressed="false"><b>${ten}</b>${phu ? html`<small>${phu}</small>` : ''}${them || ''}</button>`;
  const veSo = () => { const sap = [...r.api].sort((a, b) => (dang ? lien(dang).has('a' + b.cach + b.p) - lien(dang).has('a' + a.cach + a.p) : 0));
    ve($('.ctm-chay', noi), html`<svg class="ctm-day" aria-hidden="true"></svg>
      ${cot('man', 'Màn hình', r.man, ([t, m]) => nut('m' + t, ctTen(t), m))}
      ${cot('api', 'Đường API', sap, a => nut('a' + a.cach + a.p, a.p, `${a.cach === 'GET' ? 'Đọc' : 'Ghi'}${a.lan ? `, ${fmt.so(a.lan)} lượt, thường ${ctGiay(a.p50)}` : ', chưa ai gọi'}`, html`<i class="ctm-cham ${mau(a)}"></i>`))}
      ${cot('trong', 'Nghiệp vụ', r.nv, ([t, m, n]) => nut('n' + t, ctTen(t), m || `${n} API đi qua`))}
      ${cot('bang', 'Bảng dữ liệu', r.bang, ([b, doc, ghi]) => nut('b' + b, tenBang(b), [doc && `${doc} API đọc`, ghi && `${ghi} API ghi`].filter(Boolean).join(', ')))}`); to(); };
  const to = () => { const so = $('.ctm-chay', noi), s = dang ? lien(dang) : null; $$('.ctm-n', so).forEach(b => { const k = b.dataset.ctmN; b.setAttribute('aria-pressed', k === dang); b.classList.toggle('mo-di', !!s && !s.has(k)); }); so.classList.toggle('dang-chon', !!s);
    const g = so.getBoundingClientRect(), svg = $('.ctm-day', so); if (!g.width) return; const cho = {};
    $$('.ctm-n', so).forEach(b => { const o = b.getBoundingClientRect(); cho[b.dataset.ctmN] = { t: o.left - g.left, p: o.right - g.left, y: o.top - g.top + o.height / 2 }; });
    svg.setAttribute('viewBox', `0 0 ${g.width} ${g.height}`);
    ve(svg, html`${canh.map(([a, b, k]) => { const x = cho[a], y = cho[b]; if (!x || !y) return ''; const sang = s && s.has(a) && s.has(b) && (dang[0] !== 'a' || a[0] !== 'a' || a === dang), h = (y.t - x.p) / 2; if (s && !sang) return ''; return html`<path class="${s ? laGhi(a, b, k) ? 'di' : 'toi' : ''}" d="M${x.p} ${x.y}C${x.p + h} ${x.y} ${y.t - h} ${y.y} ${y.t} ${y.y}" stroke-width="${s ? 2 : 1.2}"/>`; })}`); };
  const chiTiet = () => { const host = $('[data-ctm-tin]', noi); if (!dang) return ve(host, html`<p class="mo">Bấm một ô để chỉ sáng đường nó đi qua. Dây xanh là đọc, dây cam là ghi.</p>`);
    const a = r.api.find(x => 'a' + x.cach + x.p === dang), t = dang.slice(1); if (!a) return ve(host, html`<div class="ctm-tin"><p><b>${tenBang(ctTen(t))}</b> ${dang[0] === 'b' ? 'là bảng dữ liệu' : t}</p><button type="button" class="nut be" data-ctm-tep="${t}">Xem mọi nơi nối với nó</button></div>`);
    ve(host, html`<div class="ctm-tin"><p><b>${a.p}</b>, ${ctTen(a.tep)} dòng ${a.dong}</p><dl><div><dt>Lượt gọi</dt><dd>${fmt.so(a.lan)}</dd></div><div><dt>Thường mất</dt><dd>${ctGiay(a.p50) || 'Chưa có số'}</dd></div><div><dt>Lúc chậm</dt><dd>${ctGiay(a.p95) || 'Chưa có số'}</dd></div><div><dt>Lượt hỏng</dt><dd>${fmt.so(a.hong)}</dd></div><div><dt>Quyền ở cửa</dt><dd>${a.ai === 'mo' ? 'Không cần đăng nhập' : a.ai || 'Đăng nhập là gọi được, hàm tự chặn'}</dd></div><div><dt>Phép kiểm</dt><dd>${a.kiem.length ? a.kiem.join(', ') : 'Chưa có'}</dd></div></dl><button type="button" class="nut be" data-ctm-tep="${a.tep}">Mở tệp này</button></div>`); };
  const muc = (ten, ds, x) => ds.length ? html`<section class="ctm-muc"><h3>${ten}</h3><ul>${ds.map(x)}</ul></section>` : '';
  ve(noi, html`<section class="khoi"><div class="khoi-dau"><h2>${f.ten}</h2>${['loi', 'cham'].includes(f.tt) ? ctNut('cn', `${r.ma}|${f.id}`) : ''}<button type="button" class="nut be" data-ctm-ve>${icon('trai')}Về ${r.ten_da}</button></div>
      <p class="ctm-tom"><span class="tt ${CT_TT[f.tt][1]}">${CT_TT[f.tt][0]}</span> ${f.chung ? '' : `${fmt.so(f.lan)} lượt mở của ${f.nguoi} người, `}${fmt.so(f.goi)} lượt gọi API trong 7 ngày. ${f.kiem}/${f.api} đường API có phép kiểm.</p>
      <div class="ctm-chay"></div><div data-ctm-tin></div></section>
    ${r.loi.length || r.ban.length || r.viec.length || r.can.length ? html`<section class="khoi ctm-hai">${muc('Đang mở trong Sổ lỗi', r.loi, l => html`<li>${l.loi} <small class="mo">${l.lan} lần, gần nhất ${fmt.gio(l.cuoi)}</small></li>`)}${muc('Nên tối ưu', [...new Set(r.can.map(c => c.tep))], t => html`<li><button type="button" class="ctm-lien" data-ctm-tep="${t}">${ctTen(t)}</button>${r.can.filter(c => c.tep === t).map(c => html`<small class="mo ctm-vung">${c.ten}${c.ct ? `: ${c.ct}` : ''}</small>`)}</li>`)}${muc('Đã đổi gần đây', r.ban, b => html`<li><b>Bản ${b.so}</b> ${b.chu}</li>`)}${muc('Việc đang mở', r.viec, v => html`<li><span class="tt">${v.ten_tt}</span> ${v.chu}</li>`)}</section>` : ''}`);
  veSo(); chiTiet();
  on(noi, 'click', '[data-ctm-ve]', () => di({ ma: r.ma })); on(noi, 'click', '[data-ctm-mo]', () => { mo = true; veSo(); });
  on(noi, 'click', '[data-ctm-n]', b => { dang = dang === b.dataset.ctmN ? '' : b.dataset.ctmN; to(); chiTiet(); });
  const ro = new ResizeObserver(() => noi.isConnected ? to() : ro.disconnect()); ro.observe($('.ctm-chay', noi));
};
