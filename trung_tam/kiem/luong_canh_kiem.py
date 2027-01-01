"""Kiểm các bối cảnh 3D của hình luồng việc (luong-canh.js và ba màn dùng nó): Luồng GitHub, ba phòng Marketing, Media, Quảng cáo, Bản đồ 5D.
Chạy mã thật trong Node với số bịa, ở màn rộng và màn hẹp. Không mở máy chủ, không vẽ: chỉ soi các mảng số giao cho bộ vẽ, vật bấm được và nhãn.
Chạy: python -X utf8 -B trung_tam/kiem/luong_canh_kiem.py. Không có Node thì nói rõ là chưa thử."""
import json
import os
import shutil
import subprocess
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
from trung_tam import doi_marketing, doi_media, doi_quang_cao  # noqa: E402

NODE = shutil.which('node') or next((p for p in (r'C:\Program Files\nodejs\node.exe',) if os.path.isfile(p)), None)
TEP = ('cau-truc-5d-ve', 'cau-truc-5d-canh', 'luong-canh', 'pl-github-canh', 'pmk-canh', 'pl-ban-do-canh')
CHUNG = ('nha-may', 'nui', 'tau-dien')

JS = r"""
'use strict';
const fs = require('fs'), vm = require('vm'), { goc, tep, doi, chung } = JSON.parse(fs.readFileSync(0, 'utf8'));
const G = vm.createContext({ matchMedia: () => ({ matches: false }), innerWidth: 1280, fmt: { so: n => String(n) }, nho: { lay: () => null, dat() {} }, html: () => '', console });
for (const t of tep) vm.runInContext(fs.readFileSync(`${goc}/trung_tam/web/js/${t}.js`, 'utf8'), G, { filename: t + '.js' });
const M = vm.runInContext('({ GH_CANH, GH_TT, ghTen, ghGon, PMK_CANH, pmkDay, pmkDang, B5D_KIEU, b5dLam })', G);
/* Số cột mỗi vật đọc thẳng từ bộ vẽ: đổi bộ vẽ mà quên đổi cảnh thì bài này báo. Kính dùng chung cách vẽ với hộp */
const COT = Object.fromEntries([...fs.readFileSync(`${goc}/trung_tam/web/js/cau-truc-5d-ve.js`, 'utf8').matchAll(/(hop|cau|day|hat): \[\w+, \[[\d, ]+\], \[([\d, ]+)\]/g)].map(r => [r[1], r[2].split(',').reduce((a, b) => a + +b, 0)])); COT.kinh = COT.hop;
const loi = {}, dem = { canh: 0 }, bao = (loai, o, them = '') => (loi[loai] ??= []).push(`${o} ${them}`.trim());
const so = x => typeof x === 'number' && Number.isFinite(x);
/* ma: mọi mã màn hiểu được. can: mã bắt buộc có vật bấm. ten: nhãn bắt buộc có, chặng đang có việc thì nhãn thêm số việc ở cuối */
const soi = (o, lam, { ma, can, ten, khoa = 'nut', chon }) => {
  dem.canh++; let c; try { c = lam(); } catch (e) { bao('dung', o, String(e.stack).split('\n').slice(0, 2).join(' ')); return null; }
  for (const k in COT) { const a = c[k] || [], i = a.findIndex(x => !so(x)); if (i >= 0) bao('so', o, `${k}[${i}] = ${a[i]}`); if (a.length % COT[k]) bao('cot', o, `${k}: ${a.length} số, mỗi vật ${COT[k]} số`);
    if (k === 'hop' || k === 'kinh') for (let j = 0; j < a.length; j += COT[k]) if (!(a[j + 3] > 0 && a[j + 4] > 0 && a[j + 5] > 0)) { bao('so', o, `${k} có khối cỡ ${a.slice(j + 3, j + 6)}`); break; } }
  if (!c.hop?.length && !c.cau?.length) bao('so', o, 'cảnh trống'); if (c.may && ![...c.may.t, c.may.xoay, c.may.cao, c.may.xa].every(so)) bao('so', o, 'chỗ đặt máy quay');
  const co = new Set(c.vat.map(v => v[khoa])), chu = new Set(c.nhan.flatMap(n => [n.chu, String(n.chu).replace(/, \d+ việc$/, '')])), la = [...co].filter(x => !ma.has(x)), mat = can.filter(x => !co.has(x)), thieu = ten.filter(x => !chu.has(x));
  if (c.vat.some(v => ![v.x, v.y, v.z].every(so) || !(v.r > 0 || v.w > 0 && v.h > 0 && v.d > 0))) bao('bam', o, 'vật bấm sai chỗ hoặc sai cỡ'); if (la.length) bao('ma', o, la.slice(0, 3)); if (mat.length) bao('bam', o, mat.slice(0, 3));
  if (thieu.length) bao('nhan', o, thieu.slice(0, 3)); if (khoa === 'nut' && c.nhan.length !== co.size) bao('nhan', o, `${co.size} vật, ${c.nhan.length} nhãn`); if (c.nhan.some(n => !n.p.every(so) || /undefined|NaN|null/.test(n.chu ?? '') || !n.chu && n.cap !== 3)) bao('nhan', o, 'nhãn trống hoặc sai chỗ');
  if (chon && !c.nhan.some(n => n.cap === 0)) bao('chon', o); return c; };
const chay = (o, c, n) => { if (c && n && !(c.hat.length && c.day.length)) bao('hat', o); };

/* ---------- Luồng GitHub ---------- */
const TT = Object.keys(M.GH_TT), gh = (soTk, n, tt) => { const tk = ['qt', 'lc', 'th', 'xa', 'xb', 'xc'].slice(0, soTk).map(k => ({ id: 'tk:' + k, ma: k, ten: 'Tài khoản ' + k })), nhanh = Array.from({ length: n }, (_, i) => { const t = tk[i % soTk].ma, ma = `${t}-viec-mau-rat-dai-thu-${i}`; return { id: 'n:' + ma, ma, tk: t, tt: tt || TT[i % TT.length], hon: i % 4 ? i : null, kem: 0 }; });
  return { tk, nhanh, kiem: nhanh.filter(x => x.tt === 'dang').length, may: n % 2 ? { ban: '9.1', khop: true, tt: 'yen' } : { ban: '', khop: false, tt: 'vuong' } }; };
const GH = { 'không có việc': gh(3, 0), '1 tài khoản, 1 việc': gh(1, 1), '1 tài khoản, 30 việc': gh(1, 30), '30 việc': gh(3, 30), '6 tài khoản': gh(6, 13), ...Object.fromEntries(TT.map(t => ['30 việc cùng ' + t, gh(3, 30, t)])) };
/* ---------- Ba phòng ---------- */
const phong = (x, nay) => { const vai = x.vai.map((v, i) => ({ ...v, nay: nay(i) })); return { vai, buoc: x.buoc.map(([n, ten, ra]) => ({ so: n, ten, ra, dang: vai.some(v => v.nay) ? vai.reduce((a, v) => a + (v.buoc[0] === n && v.nay?.dang || 0), 0) : null })), cong: x.cong.map(([n, ten, sau, mo_ta]) => ({ so: n, ten, sau, mo_ta, cho: vai[0].nay ? n * 3 : null })) }; };
const NAY = { 'agent chưa nạp': () => null, 'đang yên': () => ({ bat: 1, dang: 0, cho: 0, hong: 0 }), 'nhiều việc': i => i % 5 === 4 ? null : { bat: i % 4 !== 3, dang: i % 3 * 15, cho: i % 2 * 30, hong: i % 4 } };
/* ---------- Bản đồ 5D ---------- */
const MUC = ['tot', 'canh', 'nguy', 'tat'], AI = ['hong', 'dang', 'doan', 'cho', 'ranh', 'khong_ro', 'tat', 'chua'];
const bd = (da, he, tt) => { const nut = [{ id: 'nguoi', tang: 'nguoi', ten: 'Người dùng' }, { id: 'tt', tang: 'tt', ten: 'Trung tâm' }, ...Array.from({ length: he }, (_, i) => ({ id: 'he:h' + i, tang: 'ngoai', ten: 'Hệ ' + i, o: da ? ['da:d0'] : [] })), ...Array.from({ length: da }, (_, i) => ({ id: 'da:d' + i, tang: 'da', ten: 'Dự án ' + i }))], cap = [];
  const ph = [['cn', 13], ['mkt', 11], ['media', 17], ['qc', 13]].map(([ma, n]) => { nut.push({ id: 'ph:' + ma, tang: 'ai', ten: 'Phòng ' + ma }); cap.push(['tt', 'ph:' + ma], ['ph:' + ma, 'tt']); return { ma, ten: 'Phòng ' + ma, vai: Array.from({ length: n }, (_, i) => ({ ma: `${ma}-v${i}`, ngan: 'Vai ' + i, goi: 'Vai ' + i, tt: tt || AI[i % AI.length] })) }; });
  for (let i = 0; i < he; i++) cap.push(['he:h' + i, da ? 'da:d' + i % da : 'tt']); for (let i = 0; i < da; i++) cap.push(['da:d' + i, 'tt']); cap.push(['tt', 'nguoi']);
  nut.forEach((n, i) => { n.muc = tt ? 'tat' : MUC[i % 4]; }); return { nut, phong: ph, day: cap.map(([tu, den], i) => ({ id: `${tu}>${den}`, tu, den, muc: tt ? 'tat' : MUC[i % 4], vua: !tt && i % 2 === 0 })) }; };
const BD = { 'chưa nối gì, agent chưa nạp': bd(0, 0, 'chua'), 'một dự án': bd(1, 1), 'thường': bd(4, 9), 'nhiều nơi': bd(12, 18) };

for (const rong of [1280, 390]) {
  G.innerWidth = rong;
  for (const [k, C] of Object.entries(M.GH_CANH)) for (const [t, d] of Object.entries(GH)) {
    const can = [...d.tk.map(x => x.id), ...d.nhanh.map(x => x.id), 'kiem', 'chinh', 'may'], ten = [...d.tk.map(x => rong < 860 && ['nha-may', 'nui', 'tau-dien'].includes(k) ? `TK ${x.ma}` : `${x.ten} (${x.ma})`), ...d.nhanh.map(n => M.ghGon(M.ghTen(n.ma), 26)), 'Bản chính'], ma = new Set(can), v = d.nhanh[0], dang = v ? [{ tu: 'tk:' + v.tk, den: v.id, mau: '#ffb45c', mauDam: '#c06a10', nhip: .3 }, { tu: v.id, den: 'kiem', mau: '#35b58a' }, { tu: 'kiem', den: 'chinh', mau: '#5d9bf0' }, { tu: 'chinh', den: 'may', mau: '#7fe0b8' }, { tu: 'n:da-xoa', den: 'kiem', mau: '#7fe0b8' }] : [];
    for (const c of [null, d.tk[0].id, v?.id, 'kiem', 'chinh', 'may']) if (c !== undefined) { const o = `GitHub, ${k}, màn ${rong}, ${t}, chọn ${c}`; for (const ds of [[], dang]) chay(o, soi(o, () => C.lam(d, c && { nut: c }, ds), { ma, can, ten, chon: c }), ds.length); } }
  for (const [k, C] of Object.entries(M.PMK_CANH)) for (const [p, x] of Object.entries(doi)) for (const [t, nay] of Object.entries(NAY)) {
    const d = phong(x, nay), day = M.pmkDay(d), can = [...d.vai.map(v => 'v:' + v.ma), ...day.map(b => b.id)], ten = [...d.vai.map(v => v.goi), ...d.buoc.map(b => `${b.so}. ${b.ten}`)], ma = new Set(can), mau1 = day.map((b, i) => ({ tu: i ? day[i - 1].id : 'truong', den: b.id, mau: '#7fe0b8', nhip: .5 }));
    for (const c of [null, 'v:' + d.vai[0].ma, 'v:' + d.vai.at(-1).ma, 'b:1', 'b:6', 'c:1']) { const o = `Phòng ${p}, ${k}, màn ${rong}, ${t}, chọn ${c}`; for (const ds of [M.pmkDang(d), mau1]) chay(o, soi(o, () => C.lam(d, c && { nut: c }, ds, '#5b83e0'), { ma, can, ten, chon: c }), ds.length); } }
  for (const k in M.B5D_KIEU) for (const [t, d] of Object.entries(BD)) for (const im of [false, true]) {
    const vai = d.phong.flatMap(p => p.vai.map(v => `a|${p.ma}|${v.ma}`)), can = [...d.nut.map(n => 'n|' + n.id), ...vai], ten = d.nut.map(n => n.ten.replace(n.tang === 'ai' ? /^Phòng / : '', '')), ma = new Set(can), B = d.day.slice(0, 3).map(r => ({ tu: r.tu, den: r.den }));
    for (const [c, buoc] of [['', null], ['n|tt', null], ['n|ph:cn', null], ['d|' + d.day[0].id, null], [vai[0], null], ['', { ...B[2], qua: B.slice(0, 2) }]]) { const o = `Bản đồ, ${k}, màn ${rong}, ${t}, chọn ${c || (buoc ? 'chạy thử' : null)}`, r = soi(o, () => M.b5dLam(d, { chon: c, buoc, kieu: k, doc: rong < 860, im }), { ma, can, ten, khoa: 'id', chon: c });
      if (r && (r.duong.length < d.day.length - !!buoc || !r.duong.every(x => d.day.some(y => 'd|' + y.id === x.id) && [...x.p, ...x.q, x.l].every(so)))) bao('bam', o, 'đường dây thiếu hoặc sai mã'); if (buoc && !im) chay(o, r, 1); } }
}
const thieu = chung.filter(k => !M.GH_CANH[k] || !M.PMK_CANH[k] || !M.B5D_KIEU[k]);
console.log(JSON.stringify({ loi, dem, COT, thieu, so: [M.GH_CANH, M.PMK_CANH, M.B5D_KIEU].map(x => Object.keys(x).length) }));
"""

if not NODE:
    print('Máy này không có Node: CHƯA thử các bối cảnh 3D của hình luồng việc')
    sys.exit(0)
doi = {t: {'vai': m.VAI, 'buoc': m.BUOC, 'cong': m.CONG} for t, m in (('mkt', doi_marketing), ('media', doi_media), ('qc', doi_quang_cao))}
p = subprocess.run([NODE, '-e', JS], input=json.dumps({'goc': GOC, 'tep': TEP, 'doi': doi, 'chung': CHUNG}), capture_output=True, text=True, encoding='utf-8', timeout=60)
if p.returncode:
    sys.exit('SAI   không nạp được mã cảnh\n' + p.stderr[-1500:])
r, sai = json.loads(p.stdout), 0
BAI = {'dung': 'cảnh nào cũng dựng được', 'so': 'không có NaN, undefined, khối cỡ không dương', 'cot': 'số lượng trong mảng khớp số cột của bộ vẽ', 'bam': 'việc, chặng, nơi gửi, đường dây nào cũng có vật bấm được',
       'ma': 'mã vật là mã màn đó hiểu', 'nhan': 'vật nào cũng có nhãn đọc được', 'chon': 'chọn một vật thì nhãn của nó nổi lên', 'hat': 'đoạn đang chạy có hạt'}
for ten, dung, them in [(t, not r['loi'].get(k), f"{len(r['loi'].get(k, []))} chỗ, ví dụ: {r['loi'].get(k, [])[:3]}") for k, t in BAI.items()] + [
        ('đọc được số cột của bộ vẽ', set(r['COT']) == {'hop', 'kinh', 'cau', 'day', 'hat'} and all(r['COT'].values()), r['COT']), ('ba cảnh chung có đủ ở cả ba nơi', not r['thieu'] and r['so'] == [6, 4, 5], (r['thieu'], r['so']))]:
    sai += not dung
    print(f"{'đạt ' if dung else 'SAI '} {ten}" + ('' if dung else f'\n      {them}'))
print(f"{r['dem']['canh']} lượt dựng cảnh, {sai} phép sai")
sys.exit(1 if sai else 0)
