"""Không bắt điểm danh mới dùng được CRM; dùng CRM đủ phút trong giờ làm mà chưa điểm danh thì nhắc nhẹ, tắt được. Luật: NHAN-SU.md, Mảng 2.
Phần máy chủ qua mạng; phần đếm phút chạy mã thật của trình duyệt trong Node với đồng hồ giả.
Chạy: python -X utf8 -B trung_tam/kiem/ns_nhac_cham_kiem.py"""
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May, Nguoi  # noqa: E402

A = '/tt/api/ns/cong/'
IPHONE = {'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Version/18.1 Mobile/15E148 Safari/604.1'}
T2, CN = '2026-12-21', '2026-12-20'  # thứ Hai, Chủ nhật. Ca mặc định 08:30 tới 17:30, nghỉ trưa 12:00 tới 13:30


def may_chu(m):
    kt = m.kt

    def sql(s, *a):
        c = m.db()
        try:
            with c:
                return [dict(r) for r in c.execute(s, a)]
        finally:
            c.close()

    def don(ten, loai, ngay, tt='duyet', **k):
        o = {'nv_id': m.nv[ten], 'loai': loai, 'tu': ngay, 'den': ngay, 'trang_thai': tt, 'tao': 'x', **k}
        sql(f"INSERT INTO don({','.join(o)}) VALUES({','.join('?' * len(o))})", *o.values())

    chu, hr, a, b, c, la = (m.nguoi(i) for i in ('chu', 'hr', 'a', 'b', 'c', 'la'))

    def xem(u, luc, dau=None):
        m.gio(luc if 'T' in luc else f'{T2}T{luc}:00')
        return u.goi('GET', A + 'nay?gon=1', None, dau)[1]

    def nhac(u, luc, dau=None):
        """(việc, đang trong giờ) hoặc None."""
        d = xem(u, luc, dau).get('nhac_dd')
        return d and (d['viec'], d['trong'])

    # ---------- Không bao giờ che màn, kể cả khi máy chủ thật đang lưu bat_buoc = true ----------
    sql("INSERT OR REPLACE INTO cai_dat VALUES('bat_buoc','true')")
    luc = [f'{T2}T{g}:00' for g in ('05:00', '07:45', '08:30', '09:00', '12:10', '17:40', '22:00')] + [CN + 'T09:00:00']
    kt('bat_buoc cũ đang true: không lúc nào bắt điểm danh', [(d['buoc'], d['nhac']) for d in (xem(c, i) for i in luc)] == [('', '')] * 8)
    kt('bat_buoc cũ đang true: lời nhắc mới vẫn chạy', nhac(c, '09:00') == ('vao', True))

    # ---------- Ngày nào, giờ nào ----------
    d = xem(c, '09:00')['nhac_dd']
    kt('trong ca, chưa bấm Bắt đầu: nhắc, mặc định 20 phút, kèm khung giờ làm', d == {'tk': 7, 'viec': 'vao', 'phut': 20, 'khung': [['08:30', '12:00'], ['13:30', '17:30']], 'trong': True}, d)
    kt('Chủ nhật không nhắc', nhac(c, CN + 'T09:00:00') is None)
    sql("INSERT INTO ngay_le VALUES(?,'Lễ thử')", T2)
    kt('ngày lễ không nhắc', nhac(c, '09:00') is None)
    sql('DELETE FROM ngay_le WHERE ngay=?', T2)
    kt('trước ca, nghỉ trưa: chưa tới khung giờ', [nhac(c, g) for g in ('05:00', '08:29', '12:00', '13:29')] == [('vao', False)] * 4)
    kt('đúng đầu ca và đầu buổi chiều: trong khung giờ', [nhac(c, g) for g in ('08:30', '11:59', '13:30', '17:29')] == [('vao', True)] * 4)
    kt('sau ca không nhắc', [nhac(c, g) for g in ('17:30', '20:00')] == [None, None])

    # ---------- Đơn ----------
    for loai in ('phep', 'khong_luong', 'ngoai'):
        don('c', loai, T2)
        kt(f'có đơn {loai} cả ngày đã duyệt: không nhắc', nhac(c, '09:00') is None and nhac(c, '14:00') is None)
        sql('DELETE FROM don')
    don('c', 'phep', T2, buoi='sang')
    d = xem(c, '09:00')['nhac_dd']
    kt('nghỉ buổi sáng: chỉ còn khung buổi chiều', d['khung'] == [['13:30', '17:30']] and not d['trong'] and nhac(c, '14:00') == ('vao', True), d)
    sql('DELETE FROM don')
    don('c', 'ngoai', T2, buoi='chieu')
    kt('làm ngoài buổi chiều: sáng nhắc, chiều thôi', [nhac(c, g) for g in ('09:00', '13:30')] == [('vao', True), None])
    sql('DELETE FROM don')
    don('c', 'phep', T2, tt='cho')
    kt('đơn còn chờ duyệt thì vẫn nhắc', nhac(c, '09:00') == ('vao', True))
    sql('DELETE FROM don')
    don('c', 'muon', T2, gio_vao='10:00')
    don('c', 'som', T2, gio_ra='16:00')
    kt('đi muộn, về sớm có đơn: theo giờ đã xin', xem(c, '09:00')['nhac_dd']['khung'] == [['10:00', '12:00'], ['13:30', '16:00']])
    sql('DELETE FROM don')

    # ---------- Ai, máy nào ----------
    kt('điện thoại không nhắc', nhac(c, '09:00', IPHONE) is None)
    kt('người không phải chấm công không nhắc', nhac(chu, '09:00') is None)
    d = xem(la, '09:00')
    kt('tài khoản chưa có hồ sơ nhân viên không nhắc', d['co_ho_so'] is False and not d.get('nhac_dd'), d)
    khach = Nguoi(m.cong)
    kt('chưa đăng nhập: không xem, không tắt được', [khach.get(A + 'nay?gon=1')[0], khach.post(A + 'khong-nhac')[0]] == [401, 401])
    sql("INSERT OR REPLACE INTO cai_dat VALUES('chi_vp','true'),('mang_vp','[\"203.0.113.9\"]')")
    d = xem(c, '09:00')
    kt('bị chặn vì ngoài mạng văn phòng: không nhắc', d['chan_mang'] and d['nhac_dd'] is None, d)
    sql("DELETE FROM cai_dat WHERE khoa IN('chi_vp','mang_vp')")

    # ---------- Bấm Bắt đầu, tạm dừng, kết thúc ----------
    bam = lambda u, loai, g: (m.gio(f'{T2}T{g}:00'), u.post(A + 'cham', {'loai': loai, 'may': 'pc'}))[1]  # noqa: E731
    ma, d = bam(b, 'vao', '08:40')
    kt('bấm Bắt đầu rồi thì thôi nhắc', ma == 200 and d['nhac_dd'] is None and nhac(b, '09:00') is None, d)
    ma, d = bam(b, 'dung', '10:00')
    kt('đang tạm dừng: nhắc tiếp tục, không che màn', d['buoc'] == '' and d['nhac_dd']['viec'] == 'dung' and nhac(b, '12:30') == ('dung', False) and nhac(b, '13:40') == ('dung', True), d)
    ma, d = bam(b, 'tiep', '13:45')
    kt('tiếp tục rồi thì thôi', d['nhac_dd'] is None)
    bam(b, 'dung', '16:00')
    ma, d = bam(b, 'ra', '16:30')
    kt('đã kết thúc thì không nhắc', d['nhac_dd'] is None and nhac(b, '17:00') is None)

    # ---------- Hôm nay không điểm danh ----------
    m.gio(f'{T2}T09:00:00')
    truoc = a.get(A + 'thang?thang=2026-12')[1]
    ma, d = a.post(A + 'khong-nhac', {'nv_id': m.nv['c'], 'ngay': '2026-12-22'})
    kt('không điểm danh: trả trạng thái mới, hết nhắc', ma == 200 and d['nhac_dd'] is None and d['vao'] == '', d)
    a.post(A + 'khong-nhac')
    kt('bấm lại không thêm dòng, không nhận người hay ngày gửi lên', [(r['nv_id'], r['ngay']) for r in sql('SELECT * FROM khong_nhac')] == [(m.nv['a'], T2)], sql('SELECT * FROM khong_nhac'))
    kt('cả ngày không nhắc, đăng nhập ở máy khác cũng vậy', [nhac(u, g) for u in (a, m.nguoi('a')) for g in ('09:30', '14:00')] == [None] * 4)
    kt('người khác vẫn được nhắc', nhac(c, '09:30') == ('vao', True))
    m.gio(f'{T2}T09:00:00')
    kt('không ghi giờ vào, bảng công không đổi', not sql('SELECT 1 FROM cham WHERE nv_id=?', m.nv['a']) and a.get(A + 'thang?thang=2026-12')[1] == truoc)
    kt('vẫn bấm Bắt đầu được như thường', bam(a, 'vao', '10:00')[1]['moi'] is True)
    sql('DELETE FROM cham WHERE nv_id=?', m.nv['a'])
    kt('qua ngày mới thì nhắc lại', nhac(a, '2026-12-22T09:00:00') == ('vao', True))

    # ---------- Cài đặt ----------
    dat = lambda u, bat, phut: u.post(A + 'cai-dat', {'viec': 'nhac_dd', 'bat': bat, 'phut': phut})[0]  # noqa: E731
    d = hr.get(A + 'cai-dat')[1]
    kt('cài đặt: mặc định bật, 20 phút', (d['nhac_dd_bat'], d['nhac_dd_phut']) == (True, 20), d)
    kt('cài đặt: nhân viên không đổi được', dat(c, False, 20) == 403)
    kt('cài đặt: sai kiểu, ngoài 5 tới 120 thì từ chối', [dat(hr, *i) for i in ((True, 4), (True, 121), (True, '20'), (True, 20.5), (True, True), (True, None), ('false', 20), (None, 20), (1, 20))] == [400] * 9)
    kt('cài đặt: từ chối thì số cũ còn nguyên', hr.get(A + 'cai-dat')[1]['nhac_dd_phut'] == 20)
    kt('cài đặt: nhận 5 và 120', [dat(hr, True, 5), xem(c, '09:00')['nhac_dd']['phut'], dat(chu, True, 120), xem(c, '09:00')['nhac_dd']['phut']] == [200, 5, 200, 120])
    kt('cài đặt: tắt thì không nhắc ai', dat(hr, False, 20) == 200 and nhac(c, '09:00') is None)
    d = chu.get('/tt/api/cai-dat-ht')[1]
    kt('màn Cài đặt hệ thống thấy cùng số', (d['nhac_dd_bat'], d['nhac_dd_phut']) == (False, 20), d)
    kt('đổi cài đặt có ghi nhật ký', 'Đổi nhắc điểm danh' in json.dumps(chu.get('/tt/api/nhat-ky?viec=')[1], ensure_ascii=False))
    kt('nút gạt cũ không còn bật lại được luật che màn', hr.post(A + 'cai-dat', {'viec': 'bat_buoc', 'bat': True})[0] == 400 and xem(c, '09:00')['buoc'] == '')


# Trình duyệt giả tối thiểu cho nhac-diem-danh.js và cham-nhanh.js. Mỗi the() là một thẻ; kho là localStorage chung của máy. Đồng hồ T tính bằng mili giây, giờ máy chủ = giờ máy
TRINH_DUYET = r"""
const fs = require('fs'), vm = require('vm'), [, , NDD, CN] = process.argv, kq = [], kt = (t, d, them) => kq.push([t, !!d, them === undefined ? '' : JSON.stringify(them)]);
const G = s => Date.parse(s + 'Z'), P = 60000, NGAY = '2026-12-21', KHUNG = [['08:30', '12:00'], ['13:30', '17:30']];
let T = 0, cacThe = [], HOI = 0;
const cho = () => new Promise(r => setImmediate(r)), nho = {};
const may = { vao: '', dung: '', tat: {}, hong: false };                       /* trạng thái ở máy chủ giả */
const iso = () => new Date(T).toISOString().slice(0, 19);
const traLoi = (tk, phut = 20) => { const d = iso().slice(0, 10), g = iso().slice(11, 16), viec = may.dung ? 'dung' : may.vao ? '' : 'vao', co = viec && may.tat[tk] !== d && g < '17:30';
  return { co_ho_so: true, gio: iso(), hom_nay: d, ngay: d, vao: may.vao, ra: '', dung: may.dung, nhac_dd: co ? { tk, viec, phut, khung: KHUNG, trong: KHUNG.some(([a, b]) => a <= g && g < b) } : null }; };
const the = ({ tk = 7, diDong = false, kho = nho, me = { id: 1 } } = {}) => {
  const nghe = {}, them = (k, f) => (nghe[k] ||= []).push(f), t = { nghe, an: false, hop: false, hien: null, bam: {}, tk, kho, goi: [], nhip: [], cham: [] };
  const el = () => ({ nghe: {}, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; }, addEventListener(k, f) { this.nghe[k] = f; }, contains() { return false; }, remove() { t.hien = null; }, set innerHTML(v) { this.ma = v; } });
  const c = { Date: class extends Date { static now() { return T; } }, Promise, JSON, Math, setTimeout: () => 0, setInterval: f => t.nhip.push(f), icon: () => '', html: (s, ...v) => s.reduce((a, x, i) => a + x + (v[i] ?? ''), ''),
    ve: (h, s) => { h.ma = String(s); }, $: () => el(), on: (h, e, s, f) => { t.nhan = f; }, addEventListener: them,
    document: { get hidden() { return t.an; }, activeElement: null, createElement: el, querySelector: () => t.hop ? {} : null, addEventListener: them, body: { append(h) { t.hien = h; } } },
    localStorage: { getItem: k => kho[k] ?? null, setItem(k, v) { const cu = kho[k]; kho[k] = String(v); if (cu !== kho[k]) bao(t, k, kho[k]); }, removeItem(k) { if (k in kho) { delete kho[k]; bao(t, k, null); } } },
    App: { me, diDong, toast() { }, nhanCham: d => c.App.nhacDiemDanh(d, noi), cham: (b, l) => { t.cham.push(l); }, lam: async (b, f) => { await f(); return true; } } };
  const noi = { bayGio: iso, goi: async (u, than) => { HOI++; t.goi.push(u); if (may.hong) throw new Error('mạng'); if (than) may.tat[tk] = iso().slice(0, 10); return traLoi(tk, t.phut); } };
  vm.createContext(c); vm.runInContext(fs.readFileSync(NDD, 'utf8'), c); t.App = c.App; t.nhanMoi = () => c.App.nhacDiemDanh(traLoi(tk, t.phut), noi); cacThe.push(t); return t;
};
const bao = (tu, k, v) => cacThe.filter(t => t !== tu && t.kho === tu.kho).forEach(t => (t.nghe.storage || []).forEach(f => f({ key: k, newValue: v })));
const cham = t => (t.nghe.keydown || []).forEach(f => f({}));
/* Cho thời gian trôi p phút, mỗi 5 giây một nhịp; tay: các thẻ đang có người động tới */
const troi = async (p, tay = cacThe) => { for (let i = 0; i < p * 12; i++) { T += 5000; for (const t of tay) cham(t); for (const t of cacThe) t.nhip.forEach(f => f()); await cho(); } };
const lai = (gio, ngay = NGAY) => { T = G(`${ngay}T${gio}:00`); cacThe = []; HOI = 0; for (const k in nho) delete nho[k]; Object.assign(may, { vao: '', dung: '', tat: {}, hong: false }); };
const nut = (t, n) => t.nhan({ dataset: { ndd: n } });
(async () => {
  let a, b;
  lai('08:30'); a = the(); a.nhanMoi(); await troi(19); kt('dùng 19 phút: chưa nhắc', !a.hien && !HOI); await troi(1); kt('dùng đủ 20 phút: nhắc, chỉ hỏi máy chủ một lần', a.hien && HOI === 1, HOI);
  kt('lời nhắc có nút Điểm danh, Hôm nay không điểm danh, nút đóng có nhãn, nói đúng về bảng công', ['>Điểm danh<', 'Hôm nay không điểm danh', 'aria-label="Đóng', 'chưa có giờ vào trong bảng công'].every(s => a.hien.ma.includes(s)), a.hien?.ma);
  nut(a, 'lam'); kt('nút Điểm danh mở hộp xác nhận, không tự ghi giờ', a.cham.join() === 'vao' && !a.goi.includes('ns/cong/khong-nhac')); 
  may.vao = iso(); a.nhanMoi(); kt('vừa điểm danh xong thì lời nhắc tự tắt', !a.hien);
  lai('08:30'); a = the(); b = the(); a.nhanMoi(); b.nhanMoi(); await troi(19); kt('hai thẻ cùng mở: 19 phút vẫn là 19 phút', !a.hien && !b.hien); await troi(1); kt('hai thẻ: đủ 20 phút thì nhắc', a.hien || b.hien);
  lai('08:30'); a = the(); b = the(); b.an = true; a.nhanMoi(); b.nhanMoi(); await troi(10); a.an = true; b.an = false; await troi(9); kt('chuyển thẻ, sang dự án khác: cộng dồn, 10 và 9 phút chưa đủ', !a.hien && !b.hien); await troi(1.1); kt('chuyển thẻ: cộng dồn đủ 20 thì nhắc ở thẻ đang xem', b.hien && !a.hien);
  lai('08:30'); a = the(); a.nhanMoi(); a.an = true; await troi(60); kt('thẻ ẩn không đếm', !a.hien); a.an = false; await troi(60, []); kt('thẻ hiện mà không ai động tới thì không đếm quá 2 phút', !a.hien && JSON.parse(nho['nhac-dd.7'] || '{"ms":0}').ms <= 2 * P, nho);
  lai('08:00'); a = the(); a.nhanMoi(); await troi(45); kt('mở từ 08:00: phút trước ca không tính, 08:45 chưa nhắc', !a.hien); await troi(5); kt('mở từ 08:00: 08:50 thì nhắc', a.hien);
  lai('11:45'); a = the(); a.nhanMoi(); await troi(100); kt('nghỉ trưa không tính: 11:45 tới 13:25 chưa nhắc', !a.hien); await troi(9); kt('chiều 13:34 chưa đủ', !a.hien); await troi(2); kt('chiều 13:36 đủ 20 phút thì nhắc', a.hien);
  lai('11:30'); a = the(); a.nhanMoi(); await troi(21); const coTrua = a.hien; await troi(10); kt('đang nhắc mà tới nghỉ trưa thì tự cất', coTrua && !a.hien);
  lai('17:15'); a = the(); a.nhanMoi(); await troi(60); kt('hết ca thì không nhắc', !a.hien);
  lai('08:30'); a = the(); b = the(); a.nhanMoi(); b.nhanMoi(); await troi(21); const ca2 = a.hien && b.hien; await nut(a, 'thoi'); await cho(); kt('Hôm nay không điểm danh: tắt ở mọi thẻ', ca2 && !a.hien && !b.hien && a.goi.includes('ns/cong/khong-nhac'));
  const m2 = the({ kho: {} }); m2.nhanMoi(); await troi(60); kt('Hôm nay không điểm danh: máy khác cũng không nhắc', !m2.hien && !a.hien && !b.hien);
  lai('08:30'); a = the(); b = the(); a.nhanMoi(); b.nhanMoi(); await troi(21); nut(a, 'x'); const may2 = the({ kho: {} }); may2.nhanMoi(); await troi(40); kt('đóng X: máy này thôi nhắc ở mọi thẻ, tải lại cũng thôi', !a.hien && !b.hien); const moi = the(); moi.nhanMoi(); await troi(30); kt('đóng X: mở thẻ mới cũng không nhắc, không gửi gì lên máy chủ', !moi.hien && !may.tat[7]); kt('đóng X: máy khác vẫn nhắc', may2.hien);
  T = G('2026-12-22T08:30:00'); for (const t of cacThe) t.nhanMoi(); await troi(19, [a]); kt('ngày mới: đếm lại từ đầu, 19 phút chưa nhắc', !a.hien); await troi(1.1, [a]); kt('ngày mới: lựa chọn hôm trước hết hiệu lực, đủ 20 phút lại nhắc', a.hien);
  lai('08:30'); a = the({ tk: 7 }); a.nhanMoi(); await troi(15); cacThe = []; b = the({ tk: 8 }); b.nhanMoi(); await troi(10); kt('hai tài khoản chung máy đếm riêng', !b.hien && JSON.parse(nho['nhac-dd.7']).ms > 14 * P && JSON.parse(nho['nhac-dd.8']).ms < 11 * P, nho);
  lai('10:00'); may.vao = NGAY + 'T08:30:00'; may.dung = NGAY + 'T09:50:00'; a = the(); a.nhanMoi(); await troi(21); kt('đang tạm dừng mà dùng tiếp: nhắc nhẹ, nút Tiếp tục làm việc', a.hien && a.hien.ma.includes('Tiếp tục làm việc') && a.hien.ma.includes('09:50')); nut(a, 'lam'); kt('tạm dừng: nút chính bấm tiếp tục', a.cham.join() === 'tiep');
  lai('08:30'); a = the({ diDong: true }); a.nhanMoi(); await troi(60); kt('điện thoại, máy tính bảng không nhắc', !a.hien && !HOI);
  lai('08:30'); a = the(); a.nhanMoi(); a.App.me = null; await troi(60); kt('chưa đăng nhập không đếm, không nhắc', !a.hien && !HOI);
  lai('08:30'); a = the(); a.nhanMoi(); await troi(21); a.App.me = null; await troi(1); kt('hết phiên đăng nhập thì cất lời nhắc', !a.hien);
  lai('08:30'); a = the(); a.nhanMoi(); await troi(19); a.hop = true; await troi(10); kt('đang mở hộp nhập liệu thì đợi', !a.hien); a.hop = false; await troi(1.2); kt('đóng hộp xong mới nhắc', a.hien);
  lai('08:30'); a = the(); a.nhanMoi(); may.hong = true; await troi(30); kt('mất mạng: không nhắc, không hỏi dồn quá một lần mỗi phút', !a.hien && HOI <= 11, HOI); may.hong = false; await troi(1.2); kt('có mạng lại thì nhắc', a.hien);
  lai('08:30'); a = the(); a.nhanMoi(); await troi(19.5); may.vao = iso(); await troi(5); kt('vừa điểm danh ở máy khác: hỏi máy chủ rồi thôi, không nhắc nhầm', !a.hien && HOI === 1, HOI);
  lai('08:30'); a = the(); a.phut = 5; a.nhanMoi(); await troi(4.8); const som = a.hien; await troi(.4); kt('số phút theo cài đặt', !som && a.hien);
  lai('08:30'); a = the({ kho: new Proxy({}, { get() { throw new Error('cấm'); }, has() { throw new Error('cấm'); } }) }); a.nhanMoi(); await troi(25); kt('trình duyệt cấm nhớ: không lỗi', true);
  /* cham-nhanh.js thật: máy chủ bản cũ còn trả buoc thì cũng không tự mở hộp nào */
  for (const diDong of [false, true]) {
    const mo = [], g = (k, v) => v, c = { document: { documentElement: { dataset: { ma: 'tt' } }, addEventListener() { }, querySelector: () => null }, navigator: { userAgent: diDong ? 'iPhone' : 'Windows', maxTouchPoints: 0 }, camUng: () => false, setInterval() { }, setTimeout: f => 0, addEventListener() { }, matchMedia: () => ({ addEventListener() { } }),
      location: { hash: '', host: '' }, localStorage: { getItem: () => null, setItem() { } }, $: () => null, html: () => '', ve() { }, icon: () => '', on() { }, thuNgay: () => '', _iso: d => d.toISOString().slice(0, 10), dienThoai: () => diDong, QT: false, Date, Math, Object,
      App: { me: { id: 1, ten: 'x', quyen: ['cham-cong'] }, modal: o => { mo.push(o.tieuDe); return { addEventListener() { }, dong() { } }; }, nhacDiemDanh() { } } };
    vm.createContext(c); vm.runInContext(fs.readFileSync(CN, 'utf8'), c);
    const d = { co_ho_so: true, gio: NGAY + 'T09:00:00', hom_nay: NGAY, ngay: NGAY, vao: '', ra: '', dung: '', ca: null, nhac: 'vao' };
    c.App.nhanCham({ ...d, buoc: 'vao' }); c.App.nhanCham({ ...d, vao: NGAY + 'T08:30:00', dung: NGAY + 'T08:50:00', nhac: 'dung', buoc: 'dung' });
    kt(`${diDong ? 'điện thoại' : 'máy tính'}: không tự mở hộp nào che màn`, !mo.length, mo);
  }
  console.log(JSON.stringify(kq));
})();
"""


def trinh_duyet(kt):
    node = shutil.which('node')
    if not node:
        return print('Không có Node: CHƯA thử phần đếm phút ở trình duyệt')
    js = os.path.join(GOC, 'loi', 'web', 'js')
    r = subprocess.run([node, '-', *(os.path.join(js, t) for t in ('nhac-diem-danh.js', 'cham-nhanh.js'))], input=TRINH_DUYET, capture_output=True, text=True, encoding='utf-8', timeout=120)
    kq = json.loads(r.stdout) if r.stdout.strip() else []
    kt('chạy được phần thử ở trình duyệt', len(kq) == 40, (len(kq), r.stderr[-600:]))
    for ten, dung, them in kq:
        kt('trình duyệt: ' + ten, dung, them)


if __name__ == '__main__':
    with May(8741) as m:
        trinh_duyet(m.kt)
        may_chu(m)
