"""Kiểm lúc một dự án chưa gửi được số: không màn nào của Trung tâm được hiện 0, cộng thiếu hay so tăng giảm như số thật. Chạy: python -X utf8 -B trung_tam/kiem/so_thieu_kiem.py
Dự án Một gom đủ tới sáng nay, dự án Hai gom lần cuối từ hôm kia. Số dựng trong kho tạm, tính bằng hàm thật của CRM; câu chữ trên màn chạy bằng Node."""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback

os.environ['TZ'] = 'Asia/Ho_Chi_Minh'
if hasattr(time, 'tzset'):
    time.tzset()
GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAM = tempfile.mkdtemp(prefix='so-thieu-')
os.environ.update(HP_DU_LIEU=TAM, HP_DU_AN=os.path.join(TAM, 'du_an'))
DU_AN = {'mot': (1, 'Dự án Một'), 'hai': (2, 'Dự án Hai')}
os.makedirs(os.path.join(TAM, 'trung-tam'))
for _ma, (_, _ten) in DU_AN.items():
    os.makedirs(os.path.join(TAM, 'du_an', _ma))
    with open(os.path.join(TAM, 'du_an', _ma, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump({'ma': _ma, 'ten': _ten}, f)
sys.path[:0] = [GOC, os.path.join(GOC, 'trung_tam', 'kiem')]
import ns_du_an as gia  # noqa: E402
from trung_tam import du_an, gom, mt_nguoc, mt_so, nen, ns_nen, thong_bao, trang_toi, trao_doi_ht  # noqa: E402
from trung_tam import tin_du_an as D  # noqa: E402
from trung_tam import toan_canh as tc  # noqa: E402

NAY = '2026-12-16'  # thứ Tư, hôm qua là ngày làm việc
TR = 1_000_000
so, sai = 0, []


def kt(ten, f):
    global so
    so += 1
    try:
        dung, ct = f()
    except Exception:  # noqa: BLE001 - mã cũ thiếu trường thì tính là hỏng, các phép sau vẫn chạy
        dung, ct = False, traceback.format_exc()[-400:]
    if not dung:
        sai.append(ten)
        print('  HỎNG ', ten, str(ct)[:700])


def ng(n):
    return (dt.date.fromisoformat(NAY) + dt.timedelta(n)).isoformat()


nen.khoi_tao()
ns_nen.khoi_tao()
for m in (thong_bao, D):
    m.khoi_tao()
db = nen.db()
for m in (gom, tc, D, trang_toi):
    m.hom_nay = lambda: NAY
trao_doi_ht.tom_tat = lambda *a: None
gom.lay = lambda ma, tu=None: (t := threading.Thread(target=int), t.start())[0]  # lượt gom hỏng: chạy xong mà không có số mới
goc_ds = du_an.danh_sach
du_an._khai.update({ma: {'ma': ma, 'ten': ten} for ma, (_, ten) in DU_AN.items()})
du_an.danh_sach = lambda: [d | {'trang_thai': 'chay' if d['bat'] else 'tat'} for d in goc_ds()]
for i, ten, ten_dn, vai in ((1, 'Chủ', 'chu', 'chu'), (2, 'Người bán', 'ban', 'thanh_vien')):
    db.execute('INSERT INTO tai_khoan(id,ten,ten_dang_nhap,vai_he_thong,tao) VALUES(?,?,?,?,?)', (i, ten, ten_dn, vai, 'x'))
for ma, (i, ten) in DU_AN.items():
    db.execute('INSERT OR REPLACE INTO du_an(id,ma,ten,bat) VALUES(?,?,?,1)', (i, ma, ten))
db.execute('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(2,2,11,1)')
db.execute("INSERT INTO tb_du_an VALUES('hai','{}',?)", (json.dumps({'tom_tat': [11]}),))


def bat(hai=1):
    db.execute('UPDATE du_an SET bat=? WHERE id=2', (hai,))


def dung(luc_hai, toi_hai, luc_mot=NAY + 'T08:00:00'):
    """Một: 10 triệu mỗi ngày tới hết hôm nay. Hai: 5 triệu mỗi ngày tới ngày `toi_hai`, gom lần cuối lúc `luc_hai`, trống là chưa gom lần nào."""
    db.execute('DELETE FROM so_ngay')
    for n in range(-45, 1):
        for i, tien, don, toi in ((1, 10 * TR, 10, 0 if luc_mot[:10] == NAY else toi_hai), (2, 5 * TR, 5, toi_hai)):
            if n <= toi:
                db.executemany("INSERT INTO so_ngay VALUES(?,?,?,?,'x')", [(i, ng(n), 'doanh_so', tien), (i, ng(n), 'don_moi', don)])
    db.execute('DELETE FROM so_nay')
    for i, luc in ((1, luc_mot), (2, luc_hai)):
        if not luc:
            continue
        db.execute("INSERT OR REPLACE INTO so_nay VALUES(?,'{}','{}',?,'CRM',?,?)", (i, json.dumps(['doanh_so', 'don_moi']), luc, luc))
    db.execute('DELETE FROM tb_tin')


class X:
    def __init__(self, tu, den):
        self.q, self.db, self.user = {'tu': tu, 'den': den}, db, {'id': 1, 'ten': 'Chủ', 'vai_he_thong': 'chu'}

    def la(self, *v):
        return 'chu' in v


def tq(tu, den):
    return {d['ma']: d for d in gom.tong_quan(X(tu, den))['ds']}


def tin():
    D.tom_tat(NAY)
    return {r[0]: (r[1], r[2]) for r in db.execute("SELECT tai_khoan_id,tieu,nd FROM tb_tin WHERE loai='tom_tat'")}


HOM_KIA = ng(-2) + 'T20:00:00'

# ---------- Đủ số: mọi thứ như trước ----------
dung(NAY + 'T08:00:00', 0)
du_tin = tin()
kt('đủ số: tin sáng cộng cả hai dự án, có so tuần trước', lambda: ('15.000.000đ' in du_tin[1][0] and 'chưa' not in ''.join(du_tin[1]) and 'bằng cùng kỳ tuần trước' in du_tin[1][1], du_tin))
kt('đủ số: Tổng quan, Trang của tôi, Mục tiêu ra cùng một tổng', lambda: (lambda a, b, c: ((a, b, c) == (30 * TR,) * 2 + ((30.0, ''),), (a, b, c)))(
    sum(d['ky']['doanh_so'] for d in tq(ng(-1), NAY).values()), trang_toi._cong_ty(X(ng(-1), NAY), ng(-1), NAY)['tien'], mt_so.tinh('doanh_so', '', ng(-1), NAY)))
kt('đủ số: không báo thiếu ở đâu', lambda: (all(d['du'] and not d['lech_ky'] for d in tq(NAY, NAY).values()) and trang_toi._cong_ty(X(NAY, NAY), NAY, NAY)['thieu'] == [], tq(NAY, NAY)))

# ---------- S1. Tin sáng ----------
dung(HOM_KIA, -2)
t = tin()
kt('S1 tin sáng: dự án chưa gom được hôm qua ghi chưa có số, không ghi 0đ, không ghi giảm', lambda: ('Dự án Hai: chưa có số hôm qua' in t[1][1] and ' 0đ' not in ''.join(t[1]) and 'giảm' not in t[1][1] and 'chưa gồm Dự án Hai' in t[1][0]
                                                                                                and '10.000.000đ' in t[1][0], t))
kt('S1 tin sáng của quản lý dự án đó: chưa có số và giờ lấy gần nhất', lambda: (t[2][0].endswith('chưa có số') and '20:00 ngày 14/12' in t[2][1] and '0đ' not in ''.join(t[2]), t))

# ---------- S2. Dự báo tháng ----------
thang = lambda: tc._thang(X(NAY, NAY), [d | {'id': DU_AN[d['ma']][0]} for d in tq(NAY, NAY).values()], lambda ma: {'muc_tieu': 400 * TR})  # noqa: E731
kt('S2 dự báo: thiếu một dự án thì để trống và nêu tên, không nhỏ hơn số đã bán', lambda: (lambda r: (r['du_bao'] is None and r['chua_du'] == r['chua_bao'] == ['Dự án Hai'] and r['da'] == 160 * TR + 70 * TR, r))(thang()))

# ---------- S3. Mục tiêu ----------
kt('S3 mục tiêu: chưa gom tới hết kỳ thì không có số, kèm lý do nêu tên dự án', lambda: (lambda r: (r[0] is None and 'Dự án Hai' in r[1] and '20:00 ngày 14/12' in r[1] and 'Dự án Một' not in r[1], r))(mt_so.tinh('doanh_so', '', ng(-3), ng(-1))))
kt('S3 mục tiêu: kỳ đã gom trọn thì vẫn có số', lambda: (lambda r: (r == (30.0, ''), r))(mt_so.tinh('doanh_so', '', ng(-4), ng(-3))))
kt('S3 mục tiêu: dự án đủ số không bị vạ lây', lambda: (lambda r: (r == (30.0, ''), r))(mt_so.tinh('doanh_so', 'mot', ng(-3), ng(-1))))


def nguoc():
    giu = mt_nguoc.mt_duyet.can_dat, mt_nguoc.T.du_an_dat, mt_nguoc.he_so, ns_nen.nay
    mt_nguoc.mt_duyet.can_dat, mt_nguoc.T.du_an_dat, mt_nguoc.he_so, ns_nen.nay = (lambda x: None), (lambda x, dv=False: ([] if dv else [{'ma': 'hai'}], True)), (lambda ma: ({}, '')), (lambda: NAY)
    try:
        x = X(NAY, NAY)
        x.body = {'ma': 'hai', 'quy': '2026-4', 'dich': 900}
        r = mt_nguoc.tinh(x)
        return r['da'] is None and 'Dự án Hai' in r['loi'], r
    finally:
        mt_nguoc.mt_duyet.can_dat, mt_nguoc.T.du_an_dat, mt_nguoc.he_so, ns_nen.nay = giu


kt('S3 tính ngược từ đích: chưa biết đã bán bao nhiêu thì nói rõ, không coi là 0', nguoc)


# ---------- S4. Từng người ----------
def nguoi(hai):
    return next(p for p in tc._nguoi(X(NAY, NAY), [{'ma': 'mot', 'id': 1}, {'ma': 'hai', 'id': 2}], {'mot': gia.goi([]), 'hai': hai}, {'tt': 'T', 'mot': 'M', 'hai': 'H'})[0] if p['tk'] == 2)


co = gia.goi([gia.ng(11, 'Người bán', tien=7 * TR, don=7, khach=3)])
kt('S4 dự án không trả lời: người ở đó mang tên dự án còn thiếu', lambda: (lambda a, b: ((a['tien'], a['chua'], b['tien'], b['chua']) == (7 * TR, [], None, ['hai']), (a, b)))(nguoi(co), nguoi('Dự án đang tắt')))

# ---------- S5. Hôm nay ở Tổng quan ----------
d5 = tq(NAY, NAY)
kt('S5 hôm nay chưa gom: là chưa có số, không phải 0', lambda: (d5['hai']['hom_nay'] == {'doanh_so': None, 'don_moi': None} and d5['hai']['ky']['doanh_so'] is None and not d5['hai']['du'] and d5['hai']['lech_ky']
                                                         and d5['mot']['hom_nay']['doanh_so'] == 10 * TR, d5['hai']))
kt('S5 kỳ dài: phần đã gom giữ số, ngày chưa gom để trống', lambda: (lambda d: (d['ky']['doanh_so'] == 10 * TR and d['ngay']['doanh_so'] == [5 * TR, 5 * TR, None, None] and not d['du'], d))(tq(ng(-3), NAY)['hai']))
kt('hôm qua mới gom tới 20 giờ thì ngày đó chưa trọn', lambda: ((gom.du_toi(ng(-1) + 'T20:00:00', ng(-1)), gom.du_toi(NAY + 'T00:05:00', ng(-1)), gom.du_toi(NAY + 'T00:05:00', ng(9)), gom.du_toi('', NAY)) == (False, True, True, False), ''))


# ---------- S6. Trang của tôi ----------
def cty(n):
    return trang_toi._cong_ty(X(ng(n), ng(n)), ng(n), ng(n))


kt('S6 thiếu một dự án: hiện phần đã có như Tổng quan, kèm tên dự án thiếu, không so kỳ trước', lambda: (lambda r, q: (r['tien'] == q['tien'] == 10 * TR and r['tien_truoc'] is q['tien_truoc'] is None and r['bay'][-1][2] == 10 * TR and r['bay'][-4][2] == 15 * TR
                                                                                          and len(r['thieu']) == 1 and r['thieu'][0].startswith('Dự án Hai: số mới có tới 20:00') and r['da_tat'] == [], (r, q)))(cty(0), cty(-1)))
kt('S6 ngày đã gom đủ thì không nhắc gì', lambda: (lambda r: (r['tien'] == 15 * TR and r['thieu'] == [], r))(cty(-3)))
dung(ng(-1) + 'T20:00:00', -1)
kt('S6 hôm qua mới gom tới 20 giờ: có số nhưng ghi rõ tới lúc nào và không so kỳ trước', lambda: (lambda r: (r['tien'] == 15 * TR and r['tien_truoc'] is None and '20:00 ngày 15/12' in r['thieu'][0], r))(cty(-1)))
kt('L4 biểu đồ 7 ngày: ngày mới gom tới 20 giờ cũng là chưa đủ, không riêng ngày chưa gom', lambda: (lambda r: (r['bay_thieu'] == {ng(-1): ['Dự án Hai'], NAY: ['Dự án Hai']}, r['bay_thieu']))(cty(-1)))
t2 = tin()
kt('S1 hôm qua mới gom tới 20 giờ: tin sáng chưa coi là đủ', lambda: ('Dự án Hai: chưa có số hôm qua' in t2[1][1], t2))

# ---------- Dự án đã tắt, dự án chưa gom lần nào ----------
bat(hai=0)
dung(HOM_KIA, -2)
kt('L2 dự án đã tắt không làm mất dự báo: dự báo, mục tiêu chỉ gồm dự án đang bật, ghi tên dự án đã tắt', lambda: (lambda r: ((r['du_bao'], r['muc_tieu'], r['da'], r['da_bat'], r['da_tat'], r['chua_du'], r['chua_bao']) == (310 * TR, 400 * TR, 230 * TR, 160 * TR, ['Dự án Hai'], [], []), r))(thang()))
kt('L2 Tổng quan: có dự án tắt thì hiện cả số mà vòng tròn đang tính', lambda: (lambda t: ('data-da-bat' in t and 'Của dự án đang bật' in t, 'thiếu dòng'))(open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'tong-quan.js'), encoding='utf-8').read()))
kt('L2 Trang của tôi: dự án đã tắt ghi đã tắt, không ghi thiếu số', lambda: (lambda r: (r['da_tat'] == ['Dự án Hai'] and r['thieu'] == [] and r['bay_thieu'] == {}, r))(cty(0)))
kt('dự án tắt từ trước cả hai kỳ: vắng ở cả hai nên phần còn lại vẫn so được; tắt giữa chừng thì không so', lambda: (lambda r, q: (r['tien'] == r['tien_truoc'] == 10 * TR and q['tien'] == 10 * TR and q['tien_truoc'] is None, (r, q)))(cty(0), cty(-1)))
def chu_y(tat):
    """Câu đầu ở Cần chú ý cho dự án không trả lời."""
    t = {'ma': 'hai', 'tat': tat, 'da': 0, 'du_bao': None, 'muc_tieu': None}
    return tc.canh({'he_thong': None, 'thang': {'theo': [t]}, 'du_an': [{'ma': 'hai', 'ten': 'Dự án Hai', 'nay': None, 'truoc': None, 'chua_gan': None, 'khach': None, 'loi': 'không trả lời', 'pos': None}], 'nguoi': []}, {}, 15, lambda *a: '')[0]['ten']


kt('L2 Cần chú ý: dự án đã tắt ghi đã tắt, dự án bật mà hỏng vẫn ghi chưa lấy được số', lambda: (lambda a, b: (a == 'Dự án Hai: đã tắt' and b == 'Dự án Hai: chưa lấy được số', (a, b)))(chu_y(True), chu_y(False)))
bat()
dung('', -99)
kt('L1 dự án bật mà chưa gom lần nào: dự báo để trống, mục tiêu vẫn gồm nó, có nêu tên', lambda: (lambda r: (r['du_bao'] is None and r['muc_tieu'] == 800 * TR and r['chua_du'] == r['chua_bao'] == ['Dự án Hai'] and r['da'] == 160 * TR, r))(thang()))
kt('L1 Trang của tôi: dự án chưa gom lần nào được nêu tên', lambda: (lambda r: (r['tien'] == 10 * TR and r['thieu'] == ['Dự án Hai: chưa lấy được số lần nào'], r))(cty(0)))
dung(NAY + 'T08:00:00', 0)
db.execute("DELETE FROM so_ngay WHERE du_an_id=2 AND khoa='doanh_so'")
db.execute("INSERT INTO so_ngay(du_an_id,ngay,khoa,gia_tri,luc) SELECT 2,ngay,'khach_moi',1,luc FROM so_ngay WHERE du_an_id=1 AND khoa='doanh_so' ON CONFLICT DO NOTHING")
kt('L7 dự án bật có mục tiêu, đủ số mà chưa bán đơn nào: không đem dự báo thiếu nó so với mục tiêu có nó, dự án kia vẫn có dự báo riêng', lambda: (lambda r: ((r['du_bao'], r['muc_tieu'], r['chua_bao'], r['chua_du'], r['theo'][1]['da']) == (None, 800 * TR, ['Dự án Hai'], [], 0) and r['theo'][0]['du_bao'] == 310 * TR, r))(thang()))
kt('L7 dự án chưa bán mà cũng chưa đặt mục tiêu: không làm mất dự báo, tổng mục tiêu để trống nên không so được', lambda: (lambda r: ((r['du_bao'], r['muc_tieu'], r['chua_bao']) == (310 * TR, None, ['Dự án Hai']), r))(tc._thang(X(NAY, NAY), [d | {'id': DU_AN[d['ma']][0]} for d in tq(NAY, NAY).values()], lambda ma: {'muc_tieu': 400 * TR if ma == 'mot' else None})))
dung('2026-11-20T08:00:00', -26, '2026-11-20T08:00:00')
kt('L6 chưa gom được gì trong tháng: từ đầu tháng là chưa có số, không phải 0', lambda: (lambda r: (r['da'] is None and all(i['da'] is None for i in r['theo']), r))(thang()))


# ---------- Các màn bằng nhau ở bốn ca ----------
def khop(mt_co):
    """Tổng quan, Trang của tôi (ô lớn, thẻ 7 ngày, danh sách dự án), toàn cảnh, Mục tiêu cùng kỳ. mt_co: Mục tiêu phải có số hay phải từ chối kèm tên."""
    kq = []
    for tu in (ng(0), ng(-6), NAY[:8] + '01'):
        q, c, mt = tq(tu, NAY), trang_toi._cong_ty(X(tu, NAY), tu, NAY), mt_so.tinh('doanh_so', '', tu, NAY)
        tong = sum(d['ky'].get('doanh_so') or 0 for d in q.values())
        kq += [c['tien'] == tong, sum(d['tien'] or 0 for d in c['du_an']) == tong, [x.split(':')[0] for x in c['thieu']] == [d['ten'] for d in q.values() if not d['du'] and not d['tat']],
               mt[0] * TR == sum(d['ky']['doanh_so'] for d in q.values() if not d['tat']) if mt_co else mt[0] is None and 'Dự án Hai' in mt[1]]
        if tu == ng(-6):
            kq.append(sum(v[2] or 0 for v in c['bay']) == tong)
    r = thang()  # kỳ cuối của vòng trên là từ đầu tháng
    return all(kq) and r['da'] == tong and (r['da_bat'] == mt[0] * TR if mt_co else r['chua_du'] == ['Dự án Hai']), (kq, r, mt)


for ca, tat, du_lieu, mt_co in (('đủ', {}, (NAY + 'T08:00:00', 0), 1), ('thiếu một', {}, (ng(-1) + 'T20:00:00', -1), 0), ('tắt một', {'hai': 0}, (HOM_KIA, -2), 1), ('chưa gom lần nào', {}, ('', -99), 0)):
    bat(**tat)
    dung(*du_lieu)
    kt(f'L3 ca {ca}: Tổng quan, Trang của tôi, toàn cảnh, Mục tiêu khớp nhau', lambda mt_co=mt_co: khop(mt_co))
bat()
dung(HOM_KIA, -2)

# ---------- Câu chữ trên màn ----------
MAN = r"""
const fs = require('fs'), vm = require('vm'), [tep, d, T] = [process.argv[1], ...process.argv.slice(2).map(JSON.parse)], ra = [], el = { isConnected: true };
const chu = v => v == null || v === false ? '' : Array.isArray(v) ? v.map(chu).join('') : String(v), html = (s, ...a) => s.reduce((t, x, i) => t + x + (i < a.length ? chu(a[i]) : ''), '');
const fmt = { so: n => String(n), tien: n => n + 'đ', gio: s => s, ngayNgan: s => s, pt: String }, trong = s => s, ham = () => '';
const o = { html, fmt, trong, console, JSON, Map, Math, Object, String, Number, setTimeout: () => 0, requestAnimationFrame: () => 0, document: { hidden: false }, icon: ham, chuDau: ham, ttLogo: ham, thanhKy: ham, ganKy: ham, on: ham, homNay: () => '%s',
  Promise, ve: (_, h) => ra.push(String(h)), $: () => ({}), $$: () => [], doiKy: (a, b) => b == null || a == null ? '' : 'SO-KY-TRUOC', oSo: x => `[${x.ten}: ${x.so} ${x.doi} ${x.phu}]`,
  ky: { doc: () => ['nay', d.tu, d.den], DS: [['nay', 'Hôm nay']], chu: (a, b) => a + ' ' + b, q: () => ({}) }, BD: { MAU: [], XAM: '', tienThe: n => n + 'đ', tienGon: n => n + 'đ', vach: ham, tia: a => 'TIA' + a, chuGiai: ham, bangSo: a => ra.push('BANG' + a.nhan.map(String).join('|')), cot: (_, a) => ra.push('THIEU-COT' + JSON.stringify(a.thieu || null)) },
  Tam: { nhom: ham }, api: { get: async () => d, _layMoi: async () => T }, App: { la: () => true, me: { id: 1 }, chiaTrang: (_, ds, f) => ra.push(String(f(ds))), page: (_, m) => { o.man = m; } } };
vm.runInNewContext(fs.readFileSync(tep, 'utf8'), o);
o.man.render(el, {}).then(() => new Promise(r => setTimeout(r, 50))).then(() => console.log(JSON.stringify(ra.join('\n').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ')))).catch(e => { console.error(e); process.exit(1); });
""" % NAY


def man(hai, tu=NAY):
    t = gom.tong_quan(X(tu, NAY))
    so_ = {'mot': gia.goi([]), 'hai': hai}
    ds, quan = tc._nguoi(X(NAY, NAY), [{'ma': m, 'id': i} for m, (i, _) in DU_AN.items()], so_, {'tt': 'T', 'mot': 'M', 'hai': 'H'})
    T = {'du_an': [{'ma': d['ma'], 'ten': d['ten'], 'loi': so_[d['ma']] if isinstance(so_[d['ma']], str) else '', 'nay': None, 'truoc': None, 'dat': tc.DAT0} for d in t['ds']], 'nguoi': ds, 'quan_so': quan, 'canh': [], 'chua_gan': [],
         'thang': thang(), 'luong': None, 'he_thong': None}
    r = subprocess.run([shutil.which('node'), '-e', MAN, os.path.join(GOC, 'trung_tam', 'web', 'js', 'tong-quan.js'), json.dumps(t), json.dumps(T)], capture_output=True, text=True, encoding='utf-8', timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr[-900:])
    return json.loads(r.stdout)


if shutil.which('node'):
    kt('S4 trên màn: ghi chưa lấy được số, không ghi Không bán hàng cho người của dự án không trả lời', lambda: (lambda s: ('Chưa lấy được số của Dự án Hai' in s, s[-900:]))(man('Dự án đang tắt')))
    kt('S4 trên màn: dự án trả lời thì hiện số như thường', lambda: (lambda s: ('7000000đ' in s and 'Chưa lấy được số của' not in s, s[-900:]))(man(co)))
    kt('S5 trên màn: tổng ghi rõ chưa gồm dự án nào, không so kỳ trước, dòng dự án ghi Chưa có số', lambda: (lambda s: ('Chưa gồm đủ số của Dự án Hai' in s and 'SO-KY-TRUOC' not in s.split('Cần chú ý')[0] and 'Dự án Hai: số mới có tới' in s and 'Chưa có số' in s, s))(man(co)))
    kt('S2 trên màn: nêu tên dự án chưa dự báo được', lambda: (lambda s: ('Chưa dự báo được cho Dự án Hai' in s, s))(man(co)))
    kt('L5 Từng ngày: màn đưa tên dự án thiếu của từng ngày cho biểu đồ', lambda: (lambda s: ('THIEU-COT' + json.dumps([[], ['Dự án Hai'], ['Dự án Hai'], ['Dự án Hai']], ensure_ascii=False, separators=(',', ':')) in s, s[-900:]))(man(co, ng(-3))))
    dung('', -99)
    kt('L1 trên màn: dự án chưa gom lần nào được nêu tên ở tổng và ở dự báo', lambda: (lambda s: ('Chưa gồm đủ số của Dự án Hai' in s and 'Chưa dự báo được cho Dự án Hai' in s and 'chưa lấy được số' in s, s))(man(co)))
    bat(hai=0)
    dung(HOM_KIA, -2)
    kt('L2 trên màn: dự án đã tắt ghi đã tắt, không ghi chưa gồm đủ số', lambda: (lambda s: ('Dự án Hai đã tắt' in s and not any(c in s for c in ('Chưa gồm đủ', 'chưa gồm đủ', 'Chưa dự báo', 'Chưa lấy được số')) and 'Dự báo hết tháng 310000000đ' in s, s))(man('Dự án đang tắt')))
    bat()
    dung(NAY + 'T08:00:00', 0)
    kt('đủ số thì màn không có câu nhắc nào, vẫn so kỳ trước', lambda: (lambda s: (not any(c in s for c in ('Chưa gồm đủ', 'chưa gồm', 'Chưa có số', 'Chưa dự báo')) and 'SO-KY-TRUOC' in s, s))(man(co)))
    BIEU = r"""
const fs = require('fs'), vm = require('vm'), chu = v => v == null || v === false ? '' : Array.isArray(v) ? v.map(chu).join('') : String(v), html = (s, ...a) => s.reduce((t, x, i) => t + x + (i < a.length ? chu(a[i]) : ''), '');
const nghe = {}, o1 = () => ({ h: '', offsetWidth: 90, style: {}, addEventListener() {} }), noi = o1(), tip = o1(), boc = {}, host = { firstElementChild: boc, clientWidth: 700, closest: () => null };
const o = { html, document: { addEventListener() {} }, window: {}, Math, String, Number, Array, Object, Dong: { vuaCham: () => false }, fmt: { so: n => String(n ?? 0), tien: n => (n ?? 0) + 'đ' }, icon: () => '', ve: (e, h) => { e.h = String(h); }, $: s => s === '.bd-tip' ? tip : noi, $$: () => [], on: (_, e, c, f) => { nghe[e] = f; },
  ResizeObserver: class { constructor(f) { this.f = f; } observe() { this.f(); } }, innerHeight: 800, App: {} };
const BD = vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8') + ';BD', o), a = { nhan: ['1', '2', '3'], dang: 'tien', chong: true, loat: [{ ten: 'Một', so: [10, 10, null] }, { ten: 'Hai', so: [5, null, null] }] }, ra = {};
for (const [k, t] of [['khong', {}], ['co', { thieu: [[], ['Hai'], ['Một', 'Hai']] }]]) { BD.cot(host, { ...a, ...t }); ra[k] = [noi.h, ...[0, 1, 2].map(i => { nghe.click({ dataset: { i } }); return tip.h.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim(); })]; }
console.log(JSON.stringify(ra));
"""

    def bieu():
        r = subprocess.run([shutil.which('node'), '-e', BIEU, os.path.join(GOC, 'loi', 'web', 'js', 'bieu-do.js')], capture_output=True, text=True, encoding='utf-8', timeout=60)
        if r.returncode:
            raise RuntimeError(r.stderr[-900:])
        k, c = (json.loads(r.stdout)[i] for i in ('khong', 'co'))
        return (c[0].count('data-hut') == 2 and 'Tổng, chưa đủ số của Hai 10đ' in c[2] and c[3] == '3 Một – Hai – Tổng, chưa đủ số của Một, Hai –'
                and 'data-hut' not in k[0] and k[1] == c[1] and not any('đủ số' in x for x in k)), (k[1:4], c[1:4])
    kt('L5 biểu đồ: ngày thiếu có khung đánh dấu, ô chú thích ghi tên, không coi chưa có là 0; màn không khai thì hình như cũ', bieu)
else:
    print('  Máy không có Node: chưa kiểm câu chữ trên màn')

db.close()
shutil.rmtree(TAM, ignore_errors=True)
print(f'Số thiếu: {so - len(sai)} đạt, {len(sai)} hỏng')
sys.exit(bool(sai))
