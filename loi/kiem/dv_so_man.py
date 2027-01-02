"""Các con số, tên cột trên màn dự án Dịch vụ, vẽ thử bằng Node với máy chủ giả: phần trăm ngân sách, đợt chưa nhập tiền, hợp đồng nháp, ô bấm sang đúng danh sách."""
import json
import os
import shutil
import subprocess
from urllib.parse import unquote

JS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js')
CHAY = r"""
const fs = require('fs'), vm = require('vm'), goc = process.argv[2], doc = t => fs.readFileSync(goc + '/' + t, 'utf8');
const rong = () => '', moi = () => new Proxy(function () { }, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === Symbol.iterator ? [][Symbol.iterator].bind([]) : rong });
/* Khung giả: gom mọi chữ đã vẽ vào chu, mọi ô đếm vào o, mọi nút vào nut, mọi lần hỏi máy chủ vào hoi */
const man = async (teps, tra, q = {}) => {
  const ra = { chu: '', o: [], hang: [], nut: [], hoi: [] }, trang = {}, ve = (n, c) => { ra.chu += String(c); };
  const w = vm.createContext({
    console, setTimeout, history: { state: null, replaceState: (...a) => ra.dia = a[2] }, location: { hash: '#thu' }, ve, veEm: ve, icon: rong, ddNV: rong, chon: rong, phanTrang: rong, hanChu: rong, soDong: () => 20, trong: (...a) => a.join(' '), homNay: () => '2026-06-10', congNgay: d => d, TEN_DA: 'Dự án', tre: f => f, dienThoai: () => false,
    $: () => ({ classList: { add() { } }, focus() { } }), $$: () => [], on: (el, ev, sel, fn) => ra.nut.push([ev, sel, fn]), nho: { lay: rong, dat() { } },
    fmt: { so: n => String(n), tien: n => n + 'đ', ngay: String, gio: String, pt: (a, b) => Math.round(a / b * 100) + '%' },
    Tam: { nhom: x => { ra.o.push(...x.ds); return ''; }, hang: x => { ra.hang.push(...x.ds); return ''; }, the: rong, vong: rong }, DvKy: { doc: rong, o: rong, dong: rong, cap() { } },
    Dv: { khach: () => 'Khách', bct: async (el, S) => { ra.S = S; }, gan() { }, sua() { }, nhan: rong, maMoi: rong }, DvCung: { chu: rong, la: rong }, DvXem: {}, DvBc: moi(), App: { me: { id: 1 }, meta: { users: [], du_an: {} }, co: () => true, duocVao: () => true, tenNV: i => 'NV' + i, page: (k, v) => { trang[k] = v; }, nap: (n, f) => f(), chiaTrang: (n, ds, f) => { ra.chu += String(f(ds)); }, lam: (n, f) => f() },
    api: { get: async (u, a) => { ra.hoi.push([u, { ...a }]); const k = u.replace('/api/dv/', ''); if (!(k in tra)) throw new Error('máy chủ giả thiếu ' + u); return tra[k]; } },
  });
  const loi = doc('core.js'), i = loi.indexOf('class An'), j = loi.indexOf('\n', loi.indexOf('const html ='));
  vm.runInContext(loi.slice(i, j) + '\nglobalThis.html = html; globalThis.An = An;', w);
  for (const t of ['dv-mkt-chung.js', ...teps]) vm.runInContext(doc(t).replace(/^const (Mk|HdThu) =/gm, 'globalThis.$1 ='), w);
  await Object.values(trang).at(-1).render({}, q);
  ra.bam = (sel, dataset) => Promise.all(ra.nut.filter(x => x[0] === 'click' && x[1] === sel).map(x => x[2]({ dataset }, {})));
  return ra;
};
(async () => {
  const kq = {}, so0 = { tat_ca: 2, chay: 2, chuan_bi: 0, dung: 0, het: 0 }, cd = async tien => (await man(['dv-chien-dich.js'], { cd: { so: so0, tien, ds: [], tong: 0 } })).chu;
  kq.cd = await cd({ ngan_sach: 10, da_chi: 25, chua_nhap: 1, chi_co_ns: 5, chi_ngoai: 20 });
  kq.cd0 = await cd({ ngan_sach: 10, da_chi: 0, chua_nhap: 0, chi_co_ns: 0, chi_ngoai: 0 });
  const k = ['mo', 'qua', 'chua_nhac', 'sap', 'xong', 'nhap', 'tat_ca'], so = Object.fromEntries(k.flatMap(x => [['so_' + x, 0], ['tien_' + x, 0], ['trong_' + x, 0]]));
  const hd = { id: 5, so: '05', ten: 'x', dot: 1, xong: 0, trong: 0, tong: 9, thu: 0, qua: 0 };
  const t = await man(['dv-thu-tien.js', 'dv-hop-dong.js'], { dot: { ds: [], tong: 0, so: { ...so, so_mo: 3, tien_mo: 7, trong_mo: 1, so_qua: 1, trong_qua: 1, so_nhap: 1, tien_nhap: 9 } }, 'dot/tien-do': { ds: [{ ...hd, tt: 0 }, { ...hd, id: 6, tt: 1 }], tong: 2 } }, { tab: 'tien' });
  kq.o = Object.fromEntries(t.o.map(x => [x.khoa, x.phu])); kq.nhap = (t.chu.match(/data-nhap/g) || []).length;
  const hoi = async d => { t.hoi.length = 0; await t.bam('[data-thu]', d); return t.hoi.find(x => x[0].endsWith('/dot'))[1]; }, gon = ({ loc, hd_id }) => [loc, String(hd_id)];
  kq.bam = [gon(await hoi({ thu: '5', nhap: '' })), gon(await hoi({ thu: '6' })), gon(await hoi({ thu: '6' }))];
  const dk = { muc: null, phan: [], vi_sao: [], viec: [], bai: [], cd: [], kpi: [] };
  const tq = await man(['dv-tong-quan.js'], { tong: { tong: 2, xong: 0, dk, nguoi: [{ id: 7, so: 1, tre: 0 }, { id: null, ngoai: '', so: 1, tre: 0 }, { id: null, ngoai: 'Đội A & B', so: 1, tre: 0 }], xem_het: true, gd: [], cho_hp_ds: [], cho_khach_ds: [], tre_ds: [], sap_ds: [] }, 'diem-mu': { mu: null } });
  kq.tq = tq.hang.map(h => [h.phu, h.href]);
  const p = { so: 0, ds: [] }, bc = await man(['dv-bc-nguoi.js'], { 'bc-nguoi': { ky: 'ngay', tu: '2026-06-10', den: '2026-06-10', sau: '2026-06-11', nay: '2026-06-10', het: false, ghi: false, nguoi: [{ id: 1, ghi: '', phan: { xong: p, gui: p, lam: p, tre: { so: 1, ds: [{ m: 'hm', id: 1, ten: 'a', phu: '', han: '' }] }, vuong: p, toi: p } }] } });
  kq.bc = [bc.o.find(x => x.icon === 'canh').ten, bc.chu.includes('Trễ, chưa gửi duyệt <small>1')];
  const viec = n => ({ so: n, ds: Array.from({ length: n }, (_, i) => ({ m: 'hm', id: i + 1, ten: 'v' + i, phu: '', han: '' })) });
  const dai = await man(['dv-bc-nguoi.js'], { 'bc-nguoi': { ky: 'ngay', tu: '2026-06-10', den: '2026-06-10', sau: '2026-06-11', nay: '2026-06-10', het: true, ghi: false, nguoi: [{ id: 3, ghi: '', phan: { xong: viec(6), gui: viec(21), lam: p, tre: p, vuong: p, toi: p } }] } });
  const nutHet = { dataset: { het: '3-gui', n: '21' }, setAttribute(k, v) { this[k] = v; }, scrollIntoView() { } }, chuHet = [];
  for (let i = 0; i < 2; i++) { dai.nut.filter(x => x[1] === '[data-het]').forEach(x => x[2](nutHet)); chuHet.push(nutHet.textContent, nutHet['aria-expanded']); }
  kq.dai = [(dai.chu.match(/<li /g) || []).length, (dai.chu.match(/data-dai hidden/g) || []).length, (dai.chu.match(/data-het=/g) || []).length, dai.chu.includes('>Xem thêm 16 việc<'), chuHet];
  const dn = await man(['dv-doi-ngu.js'], { 'doi-ngu': { ds: [{ id: 1, mo: 1, lam: 1, tre: 1, gap: 0, vuong: 0, tuan: 0, gio: 0, xong: 0, co_han: 0, dung: 0, sua: 0, cho_duyet: 0, muc: 'vua' }], chua_giao: 0, ngoai: 0, gio_tuan: 40, nhieu: 8, ngay: 30 } });
  kq.dn = dn.chu.includes('>Trễ, chưa gửi duyệt</th>');
  const dl = async lui => (await man(['dv-doi-ngu.js'], { 'doi-ngu': { ds: [{ id: 1, mo: 0, lam: 0, tre: 0, gap: 0, vuong: 0, tuan: 0, gio: 0, xong: 1, co_han: 1, dung: 0, lui, sua: 0, cho_duyet: 0, muc: 'vua' }], chua_giao: 0, ngoai: 0, gio_tuan: 40, nhieu: 8, ngay: 30 } })).chu;
  kq.lui = [/0\/1<small[^>]*> lùi hạn 1 lần/.test(await dl(1)), (await dl(0)).includes('lùi hạn 0')];
  const rr = async (den, q) => (await man(['dv-rui-ro.js'], { rr: { ds: [], tong: 0, o: {}, so: { mo: 2, cao: 0, tre: 1, den, xong: 0, rr: 2, vd: 0 } } }, q)).o.filter(x => x.khoa === 'den').map(x => x.so);
  const nhapSo = async f => {
    const nguon = doc('dv-kpi.js'), ham = nguon.slice(nguon.indexOf('  function nhap('), nguon.lastIndexOf('})();')), gui = [], k = (id, so) => ({ id, ten: 'CS' + id, don_vi: '', cach: 'cong', so });
    const w = vm.createContext({ html: rong, o: rong, chon: rong, ve() { }, on() { }, $: rong, Dv: { khiLech: g => g }, api: { post: async (u, b) => { gui.push(b); } }, App: { toast() { }, modal: x => { w.luu = x.luu; } } });
    vm.runInContext(ham + ';globalThis.nhap = nhap;', w);
    w.nhap({ nay: '2026-06-10', so_tuan: 5, ds: [k(1, { 1: 10 }), k(2, {}), k(3, { 1: 1234.5 })], nhap: [1, 2, 3] }, '2026-06', String, 1, async () => { });
    await w.luu({ tuan: '1', ...f }); return gui.map(b => [b.so, b.cu]);
  };
  kq.so = [await nhapSo({ tuan: '1', s1: '10', s2: '20', s3: '1.234,5' }), await nhapSo({ tuan: '1', s1: '', s2: '', s3: '1.234,5' }), await nhapSo({ tuan: '1', s1: '10', s2: '', s3: '1.234,5' })];
  /* Lưu bị báo 409: hộp còn mở thì màn phía sau đã nạp lại. Lỗi khác thì không nạp */
  kq.lech = [];
  const hop = async (tep, tu, den, ma) => {
    const nguon = doc(tep), i = nguon.indexOf(tu), ham = nguon.slice(i, den ? nguon.indexOf(den, i) + den.length : nguon.lastIndexOf('})();')); let nap = 0, loi = '';
    const w = vm.createContext({ html: rong, o: rong, chon: rong, icon: rong, ve() { }, on: (e, v, s, fn) => { w.bam = fn; }, $: rong, $$: () => [], MUC: { so: ['', ''] }, TT: {}, O: [], CACH: {}, LOAI: {}, tenKy: String, Mk: { dsNguoi: () => [] }, hoiTen: async () => { }, encodeURIComponent, fmt: { ngay: String },
      api: { get: async () => ({ ds: [], dk: [] }), post: async () => { throw Object.assign(new Error('x'), { ma }); } }, App: { co: () => false, tenNV: String, toast() { }, lamMoi: async () => { nap++; }, modal: x => { w.luu = x.luu; } }, Dv: { khach: String, maMoi: String } });
    const chung = doc('dv-chung.js').match(/^ *const khiLech = [\s\S]*?;$/m); if (chung) { vm.runInContext(chung[0] + ';globalThis.khiLech = khiLech;', w); w.Dv.khiLech = w.khiLech; }
    vm.runInContext(ham + ';globalThis.ham = typeof nhap === "function" ? nhap : typeof sua === "function" ? sua : null;', w);
    const sau = async () => { nap++; };
    if (tep === 'dv-kpi.js') w.ham({ nay: '2026-06-10', so_tuan: 5, ds: [{ id: 1, ten: 'A', cach: 'cong', so: {} }], nhap: [1] }, '2026-06', String, 1, sau);
    else if (tep === 'dv-tri-thuc.js') w.ham('so', { id: 1, updated: 'x' });
    else { w.Dv.bctThu({ da_gui: [], duyet: {}, thu: { to: [], cc: [] }, thu_dau: 'x', ten: 'x' }, {}, '').gan({}); w.bam({ dataset: { thu: 'ds' } }); }
    try { await w.luu({ tuan: '1', s1: '5', to: '', cc: '' }); } catch (e) { loi = e.ma; } return [nap, loi];
  };
  for (const ma of [409, 400]) for (const x of [['dv-kpi.js', '  function nhap('], ['dv-tri-thuc.js', '  function sua('], ['dv-bct-thang.js', 'Dv.bctThu =', '\n};']]) kq.lech.push(await hop(x[0], x[1], x[2], ma).catch(e => String(e)));
  const tg = doc('dv-chung.js').match(/^ *const treGoc = .*$/m), wg = vm.createContext({ fmt: { ngay: s => s.slice(8) + '/' + s.slice(5, 7) + '/' + s.slice(0, 4) }, html: (m, ...g) => m.reduce((x, y, i) => x + (g[i - 1] ?? '') + y) });
  const treGoc = h => tg ? String(vm.runInContext('{' + tg[0] + ';treGoc}', wg)({ han: '2027-01-20', han_goc: '2027-01-10', tre_ngay: 5, tt: 0, ...h })).replace(/<[^>]*>/g, '') : 'chưa có';
  kq.goc = [treGoc({}), treGoc({ tt: 1 }), treGoc({ tt: 3 }), treGoc({ tre_ngay: 0 }), treGoc({ han_goc: '' }), treGoc({ han: '' })];
  kq.bct = [];
  for (const [ban, ky] of [['tuan', '2026-06-01'], ['thang', '2026-05'], ['quy', '2026-Q2']]) { const x = await man(['dv-tuan.js'], {}, { ban, ky }).catch(e => ({ S: e.message })); await new Promise(f => setTimeout(f, 5)); kq.bct.push([x.S?.ban, ban === 'tuan' ? x.S?.ngay : ban === 'thang' ? x.S?.thang : x.S?.ky?.quy, x.dia]); }
  kq.rr = [await rr(2, {}), await rr(1, {}), await rr(1, { tt: 'den' })];
  console.log(JSON.stringify(kq));
})().catch(e => { console.error(e.stack); process.exit(1); });
"""


def kiem(t):
    ok, node = t.ok, shutil.which('node')
    if not node:
        return ok('có Node để vẽ thử màn', True)
    r = subprocess.run([node, '-', JS_DIR], input=CHAY, capture_output=True, text=True, encoding='utf-8', timeout=60)
    ok('vẽ được các màn', r.returncode == 0, r.stderr[-900:])
    if r.returncode:
        return
    k = json.loads(r.stdout)
    ok('ngân sách: phần trăm chỉ trên chiến dịch có ngân sách, ghi rõ phần chi ngoài', 'Đã dùng 50%' in k['cd'] and 'Trong đó 20đ ở chiến dịch không có ngân sách' in k['cd'], k['cd'])
    ok('đã chi nhập 0 thì hiện 0, không ghi chưa nhập', '>0đ</b>' in k['cd0'] and 'Chưa nhập' not in k['cd0'] and 'không có ngân sách' not in k['cd0'], k['cd0'])
    ok('đợt chưa nhập tiền: nói rõ, không hiện 0đ', (k['o']['mo'], k['o']['qua'], k['o']['xong']) == ('7đ, 1 đợt chưa nhập', 'chưa nhập số tiền', 'không có đợt nào') and k['o'].get('nhap') == '9đ', k['o'])
    ok('bấm một dòng đã thu: bản nháp mở mục nháp, hợp đồng khác mở mục chưa thanh toán, bấm lại thì bỏ', k['nhap'] == 1 and k['bam'] == [['nhap', '5'], ['mo', '6'], ['mo', '']], (k['nhap'], k['bam']))
    ok('Ai đang giữ việc: ghi làm chính và mở đúng bộ lọc làm chính', [[p, unquote(h)] for p, h in k['tq']] == [['1 đang làm chính', '#ke-hoach?tt=mo&lam=c7'], ['1 đang mở', '#ke-hoach?tt=mo&lam=chua'], ['1 đang mở', '#ke-hoach?tt=mo&lam=nĐội A & B']], k['tq'])
    ok('cột trễ hẹp có tên riêng ở Báo cáo công việc, Đội ngũ', k['bc'] == ['Trễ, chưa gửi duyệt', True] and k['dn'], (k['bc'], k['dn']))
    ok('Báo cáo công việc: phần 21 việc chỉ hiện 5, có nút xem thêm rồi thu gọn; phần 6 việc hiện đủ', k['dai'] == [27, 16, 1, True, ['Thu gọn', 'true', 'Xem thêm 16 việc', 'false']], k['dai'])

    ok('Đội ngũ: cạnh số đúng hạn có số lần lùi hạn, không lùi thì không ghi', k['lui'] == [True, False], k['lui'])
    ok('Nhập số tuần: chỉ gửi ô đã đổi, kèm số đang thấy; không đổi gì thì không gửi', k['so'] == [[[{'2': '20'}, {'2': None}]], [[{'1': ''}, {'1': 10}]], []], k['so'])
    ok('L1 lưu bị 409: màn nạp lại để mở lại hộp thấy số mới, lỗi khác thì không', k['lech'] == [[1, 409]] * 3 + [[0, 400]] * 3, k['lech'])
    ok('N1 còn mở mà quá hạn gốc: ghi Quá hạn gốc và hạn mới, việc xong vẫn ghi trễ', k['goc'] == ['Quá hạn gốc 5 ngày, hạn mới 20/01', 'Quá hạn gốc 5 ngày, hạn mới 20/01', 'Trễ 5 ngày so với hạn gốc', '', '', 'Quá hạn gốc 5 ngày'], k['goc'])
    ok('Chuông mở thẳng đúng báo cáo, đúng kỳ, rồi trả địa chỉ về gọn', k['bct'] == [['tuan', '2026-06-01', '#bao-cao-tuan'], ['thang', '2026-05', '#bao-cao-tuan'], ['quy', '2026-Q2', '#bao-cao-tuan']], k['bct'])
    ok('Rủi ro: ô Tới hạn hiện khi có mục hạn hôm nay, hoặc khi mở từ chuông', k['rr'] == [[2], [], [1]], k['rr'])

kiem.dich_vu = True
