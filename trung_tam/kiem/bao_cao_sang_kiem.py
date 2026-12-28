"""Kiểm Báo cáo sáng: chọn đúng việc, đúng quyền từng người, một ngày một báo cáo, ngày nghỉ, số chưa chốt, mức tắt, soạn, gửi, đo lượt bấm. Dữ liệu bịa. Chạy: python trung_tam/kiem/bao_cao_sang_kiem.py
Soạn và gửi chạy ngay trong bài kiểm, dự án trả lời theo các tệp <tên>.json cạnh dữ liệu của nó. Màn và quyền thì hỏi qua máy chủ thật."""
import datetime as dt
import json
import os
import sys
import threading
from urllib.parse import parse_qsl

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ns_du_an  # noqa: E402
from ns_chung import GOC, Nguoi  # noqa: E402

THEM = """
cu2 = lam
def doc(ten):
    with open(os.path.join(os.path.dirname(T), ten + '.json'), encoding='utf-8') as f:
        return json.load(f)
def so_ngay(tu, den):
    return {'ngay': {n: o for n, o in doc('so-ngay')['ngay'].items() if tu <= n <= den}, 'nay': {}, 'ghi_chu': {}, 'tu_nguon': 'thử'}
def lam(self, than):
    p, _, q = self.path.partition('?')
    ten = p.rpartition('/')[2]
    o = self.ai()
    if o and o.get('nb') and ten in ('kiem-so', 'viec-sang'):
        d = doc(ten)
        if ten == 'viec-sang' and 'quyen=1' in q:
            d = {'nguoi': {i: {'quyen': n['quyen']} for i, n in d['nguoi'].items()}} if 'loi' not in d else d
        return self.json(d, 503 if 'loi' in d else 200)
    return cu2(self, than)
g.so_ngay, g.H.lam = so_ngay, lam
"""
ns_du_an.GIA = ns_du_an.GIA.replace('g.so_ngay, g.H.lam = so_ngay, lam\n', THEM)

A, NGAY, TR = '/tt/api/bao-sang', '2026-12-22', 1_000_000
I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
HAN = [['xem_het'], ['bc_doanh_so', 'bc_hieu_qua']]


def lui(n, goc=NGAY):
    return (dt.date.fromisoformat(goc) - dt.timedelta(days=n)).isoformat()


def ban(tuan_nay, truoc):
    """Doanh số mỗi ngày: 7 ngày vừa qua và những ngày trước đó."""
    return {'ngay': {lui(i): {'doanh_so': tuan_nay if i <= 7 else truoc, 'don_moi': 10} for i in range(60)}}


def de_xuat(tien, can=HAN, ten='Có đơn lên đã lâu mà chưa gửi', treo='cho'):
    return {'loai': 'treo' if treo else 'huy', 'treo': treo, 'cau': ten, 'chu': 'đang nằm chờ', 'can': can, 'tien': tien}


class May(ns_du_an.May360):
    def gio(self, s):
        dau = not os.path.exists(os.path.join(self.tam, 'mot'))
        super().gio(NGAY + 'T06:00:00' if dau else s)
        if dau:
            du = ns_du_an.goi([])
            self.ghi_het('mot', ban(5 * TR, 10 * TR), du)
            self.ghi_het('hai', ban(10 * TR, 10 * TR), du)
            self.ghi_het('ba', ban(10 * TR, 10 * TR), du | {'nay': ns_du_an.ky(ads={'chi': 20 * TR, 'roas': 1, 'hoa_von': 2, 'don': 30})})
            self.ghi_het('bon', ban(10 * TR, 10 * TR), du, [{'ma': 'thu_no', 'ten': 'Đơn thiếu tiền thu về', 'muc': 'nguy', 'tt': 'co', 'so': 3, 'tien': 5 * TR}, {'ma': 'x', 'ten': 'Nhỏ', 'muc': 'nhe', 'tt': 'co', 'so': 1, 'tien': 900 * TR}])

    def ghi_het(self, ma, ngay, so, kiem=()):
        self.ghi_so(ma, so)
        self.ghi(ma, 'so-ngay', ngay)
        self.ghi(ma, 'kiem-so', {'luc': NGAY + 'T03:10:00', 'dang': False, 'ds': list(kiem)})
        self.ghi(ma, 'viec-sang', {'nguoi': {}})

    def ghi(self, ma, ten, d):
        with open(os.path.join(self.tam, ma, ten + '.json'), 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)

    def doc(self, ma, ten):
        with open(os.path.join(self.tam, ma, ten + '.json'), encoding='utf-8') as f:
            return json.load(f)


with May(0) as m:
    kt = m.kt
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import bao_cao_sang as B
    from trung_tam import bao_sang_chon as C
    from trung_tam import du_an, gom, kiem_so
    from trung_tam import toan_canh as tc
    from trung_tam import ns_nen as N
    from trung_tam.nen import Loi
    du_an.quet()
    gom.hom_nay = tc.hom_nay = lambda: NGAY
    da = {r[0]: r[1] for r in m.crm('SELECT ma,id FROM du_an')}
    m.crm('UPDATE du_an SET bat=1')
    chu, gd, a = (m.nguoi(t) for t in ('chu', 'gd', 'a'))
    m.crm("UPDATE tai_khoan SET vai_he_thong='lanh_dao' WHERE id=?", I['c'])
    c = m.nguoi('c')
    # Chủ hệ thống không có hồ sơ trong dự án nào. gd: dự án Một và Bốn. c: chỉ dự án Hai
    m.crm('DELETE FROM thanh_vien')
    for t, ma in (('gd', 'mot'), ('gd', 'bon'), ('c', 'hai')):
        m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,1)', I[t], da[ma], 900 + I[t])
    m.crm("INSERT OR REPLACE INTO rieng VALUES('toan_canh',?)", json.dumps({'hai': {'muc_tieu': 400 * TR}}))
    for ma in da:
        for n, o in m.doc(ma, 'so-ngay')['ngay'].items():
            for k, v in o.items():
                m.crm('INSERT OR REPLACE INTO so_ngay VALUES(?,?,?,?,?)', da[ma], n, k, v, 'x')
        m.crm("INSERT OR REPLACE INTO so_nay VALUES(?,'{}','{}',?,'thử',?,?)", da[ma], json.dumps(['doanh_so', 'don_moi']), NGAY + 'T07:20:00', NGAY + 'T07:20:00')
    dv = {'quyen': ['bc_doanh_so', 'xem_het'], 'tu': lui(30), 'den': lui(1)}
    m.ghi('bon', 'viec-sang', {'nguoi': {str(900 + I['gd']): dv | {'ds': [de_xuat(8 * TR), de_xuat(900_000, treo='', ten='Khoản nhỏ')]}}})
    hoi = []

    def gia_goi(ma, cach, duong, body=None, cho=10):
        ten, _, q = duong.rpartition('/')[2].partition('?')
        hoi.append((ma, ten, dict(parse_qsl(q))))
        d = m.doc(ma, ten)
        if 'loi' in d:
            raise Loi(d['loi'], 503)
        return d
    du_an.goi = gia_goi

    def chay(gio, ngay=NGAY):
        """Một lượt của vòng nền, như vừa khởi động lại: không nhớ gì từ lượt trước."""
        m.gio(f'{ngay}T{gio}:00')
        tc._kho.clear(); kiem_so._kho.clear()
        B.lam(N.gio())
        return len(dong())
    dong = lambda ngay=NGAY: {r[0]: (json.loads(r[1]), json.loads(r[2]), r[3], r[4]) for r in m.crm('SELECT tai_khoan_id,viec,thieu,gui_luc,mo_luc FROM bao_sang WHERE ngay=?', ngay)}  # noqa: E731
    tin = lambda: m.crm("SELECT tai_khoan_id,tieu,nd,duong FROM tb_tin WHERE loai='bao_sang' ORDER BY tai_khoan_id")  # noqa: E731
    xoa = lambda: [m.crm(f'DELETE FROM {b}') for b in ('bao_sang', 'bao_sang_bam')] + [m.crm("DELETE FROM tb_tin WHERE loai='bao_sang'")]  # noqa: E731
    muc = lambda k: chu.post(A + '/cai', {'muc': k})  # noqa: E731

    # ---------- Quyền vào ----------
    kt('chưa đăng nhập, không phải lãnh đạo đều bị chặn', (Nguoi(m.cong).get(A)[0], a.get(A)[0], a.post(A + '/bam', {'ngay': NGAY, 'so': 1})[0]) == (401, 403, 403))
    kt('Giám đốc không đổi được cách gửi', gd.post(A + '/cai', {'muc': 'gui'})[0] == 403 and B.cai()['muc'] == 'soan')
    kt('trị sai thì báo lỗi', [chu.post(A + '/cai', b)[0] for b in ({'muc': 'x'}, {'muc': []}, {'ma': 'khong-co', 'bat': True}, {'ma': 'mot', 'bat': 1}, {})] == [400] * 5)
    kt('màn có trong menu của Chủ và Giám đốc, người khác thì không', all('bao-sang' in json.dumps(n.get('/tt/api/toi')[1]) for n in (chu, gd)) and 'bao-sang' not in json.dumps(a.get('/tt/api/toi')[1]))

    # ---------- Lúc nào soạn ----------
    kt('trước 7:30 chưa soạn', chay('07:29') == 0 and chu.get(A)[1]['tt'] == 'cho')
    d = m.db()
    d.execute("INSERT INTO ngay_le VALUES(?,'Lễ')", (NGAY,)); d.commit()
    kt('ngày lễ không soạn, màn nói rõ là ngày nghỉ', chay('07:31') == 0 and chu.get(A)[1]['tt'] == 'nghi')
    d.execute('DELETE FROM ngay_le'); d.commit()
    kt('Chủ nhật không soạn', chay('07:31', '2026-12-20') == 0 and not dong('2026-12-20'))
    d.execute("INSERT INTO don(nv_id,loai,tu,den,buoi,trang_thai,tao) VALUES(?,'phep',?,?,'','duyet','x')", (m.nv['c'], NGAY, NGAY)); d.commit()
    kt('người nghỉ phép hôm đó không có báo cáo', chay('07:31') == 2 and I['c'] not in dong())
    d.execute('DELETE FROM don'); d.commit(); d.close()

    # ---------- Chọn việc ----------
    xoa(); hoi.clear()
    kt('ba người nhận, mỗi người một báo cáo', chay('07:31') == 3)
    kt('dù nhiều người nhận, mỗi dự án chỉ bị hỏi một lần mỗi loại số', len(hoi) == len({(h[0], h[1]) for h in hoi}), hoi)
    r = dong()
    gon = lambda i: [(v['da'], v['loai'], v['tien']) for v in r[I[i]][0]]  # noqa: E731
    kt('Chủ thấy mọi dự án, nhiều nhất 3 việc, xếp theo tiền', [v[:2] for v in gon('chu')] == [('hai', 'doanh_so'), ('mot', 'doanh_so'), ('ba', 'ads')], gon('chu'))
    kt('đúng số tiền: doanh số hụt, chi quá hòa vốn', gon('chu')[1][2] == 35 * TR and gon('chu')[2][2] == 10 * TR, gon('chu'))
    kt('thiếu mục tiêu: đúng bằng mục tiêu trừ dự báo', gon('chu')[0][2] == 400 * TR - 310 * TR, gon('chu'))
    kt('Giám đốc chỉ thấy dự án của mình', gon('gd') == [('mot', 'doanh_so', 35 * TR), ('bon', 'treo:cho', 8 * TR), ('bon', 'kiem:thu_no', 5 * TR)], gon('gd'))
    kt('ít hơn 3 việc thì hiện ít, không độn', [v[0] for v in gon('c')] == ['hai'], gon('c'))
    het = [v for x in r.values() for v in x[0]]
    kt('mỗi việc một câu không có dấu chấm giữa, có số tiền, có chỗ mở', all(v['cau'] and '. ' not in v['cau'] and v['tien'] > 0 and v['duong'][:2] in ('#t', '#k', '/b', '/m') and v['nut'] for v in het), het)
    kt('không nêu nguyên nhân', not any(k in v['cau'] for v in het for k in (' do ', ' vì ', ' bởi ')), het)
    kt('mức soạn sẵn không gửi tin nào', tin() == [] and not any(x[2] for x in r.values()))
    trung = [{'da': 'x', 'loai': 'huy', 'cau': str(i), 'tien': i * TR} for i in (2, 9, 4)] + [{'da': 'y', 'loai': 'huy', 'cau': 'y', 'tien': TR - 1}]
    kt('cùng một chuyện chỉ giữ dòng nặng nhất, khoản nhỏ thì bỏ', [v['tien'] for v in C.xep(trung)] == [9 * TR])

    # ---------- Số chưa chốt ----------
    cho = {'nguon': {'cho': {'so': 4}}}
    kt('số đã lấy sau 0 giờ, không còn đơn chờ thì là đã chốt', C.chua_chot(NGAY, NGAY + 'T00:10:00', {}) == '')
    kt('số lấy từ hôm trước thì ghi rõ chưa chốt, lấy tới lúc nào', C.chua_chot(NGAY, lui(1) + 'T22:05:00', cho) == 'số mới lấy tới 22:05 ngày 21/12', C.chua_chot(NGAY, lui(1) + 'T22:05:00', cho))
    kt('nơi bán lấy đơn lần cuối hôm trước cũng là chưa chốt', C.chua_chot(NGAY, NGAY + 'T07:00:00', {'pos': {'luc': lui(1) + 'T23:00:00'}}).startswith('số mới lấy tới 23:00'))
    kt('chưa lấy được lần nào', C.chua_chot(NGAY, '', {}) == 'chưa lấy đủ số hôm qua')
    kt('còn đơn chờ xác nhận thì chưa chốt', C.chua_chot(NGAY, NGAY + 'T07:00:00', cho) == 'còn 4 đơn chờ xác nhận')
    xoa()
    m.ghi_so('mot', ns_du_an.goi([]) | cho)
    chay('07:31')
    kt('dấu chưa chốt đi theo việc tới tận màn', gd.get(A)[1]['viec'][0]['chua_chot'] == 'còn 4 đơn chờ xác nhận' and gd.get(A)[1]['viec'][1]['chua_chot'] == '', gd.get(A))
    m.ghi_so('mot', ns_du_an.goi([]))

    # ---------- Dự án không trả lời ----------
    xoa()
    m.ghi('bon', 'kiem-so', {'loi': 'đang mở lại'})
    kt('dự án chưa trả đủ số thì chờ hỏi lại, người không dính dự án đó vẫn có báo cáo', chay('07:35') == 1 and set(dong()) == {I['c']})
    kt('quá giờ chờ thì soạn, ghi rõ thiếu dự án nào', chay('07:50') == 3 and dong()[I['gd']][1] == ['Dự án Bốn'] and dong()[I['c']][1] == [])
    kt('màn nêu dự án còn thiếu số', gd.get(A)[1]['thieu'] == ['Dự án Bốn'] and c.get(A)[1]['thieu'] == [])
    truoc = dong()
    xoa(); getattr(B, '_dau', []).clear()  # máy chủ vừa mở lại sau giờ chờ, dự án chưa lên đủ
    kt('máy chủ mở lại sau 7:50: chờ dự án lên đủ rồi mới soạn, không chốt báo cáo thiếu cho cả ngày', chay('08:30') == 1 and set(dong()) == {I['c']} and gd.get(A)[1]['tt'] == 'cho', dong())
    kt('mở lại mà dự án vẫn không trả lời thì sau ít phút vẫn soạn, ghi rõ thiếu', chay('08:40') == 3 and dong()[I['gd']][1] == ['Dự án Bốn'] and [v[0] for v in dong().values()] == [v[0] for v in truoc.values()], dong())
    m.ghi('bon', 'kiem-so', {'luc': NGAY + 'T03:10:00', 'dang': False, 'ds': [{'ma': 'thu_no', 'ten': 'Đơn thiếu tiền thu về', 'muc': 'nguy', 'tt': 'co', 'so': 3, 'tien': 5 * TR}]})

    # ---------- Một ngày một báo cáo ----------
    xoa(); m.gio(NGAY + 'T07:29:00'); B.soi()
    kt('vòng nền trước giờ thì không mở luồng nào', not any(t.name == 'bao-cao-sang' for t in threading.enumerate()))
    m.gio(NGAY + 'T07:31:00'); B.soi()
    [t.join(20) for t in threading.enumerate() if t.name == 'bao-cao-sang']
    kt('vòng nền tới giờ thì tự soạn, soạn đủ rồi thì thôi', len(dong()) == 3 and not B._con_viec(N.gio()))
    xoa(); chay('07:31')
    truoc = m.crm('SELECT * FROM bao_sang ORDER BY 2')
    m.ghi('bon', 'viec-sang', {'nguoi': {}})
    chay('07:32'); chay('11:00')
    kt('khởi động lại, chạy nhiều lần vẫn là báo cáo cũ', m.crm('SELECT * FROM bao_sang ORDER BY 2') == truoc)
    m.ghi('bon', 'viec-sang', {'nguoi': {str(900 + I['gd']): dv | {'ds': [de_xuat(8 * TR)]}}})
    muc('gui'); m.gio(NGAY + 'T07:40:00')
    luong = [threading.Thread(target=B.lam, args=(N.gio(),)) for _ in range(4)]
    [t.start() for t in luong]; [t.join() for t in luong]
    chay('07:41'); m.crm("UPDATE bao_sang SET gui_luc=''"); chay('07:42')
    kt('chạy cùng lúc, chạy lại, mất dấu đã gửi: mỗi người vẫn đúng một tin', [t[0] for t in tin()] == [I['chu'], I['gd'], I['c']] and all(x[2] for x in dong().values()), tin())
    kt('tin chuông không có số tiền, dẫn tới màn Báo cáo sáng', all(t[3] == 'bao-sang' and 'việc cần quyết' in t[1] and '000' not in t[1] + t[2] for t in tin()), tin())
    kt('đúng số việc trong tin', [t[1] for t in tin()] == ['Báo cáo sáng 22/12: 3 việc cần quyết', 'Báo cáo sáng 22/12: 3 việc cần quyết', 'Báo cáo sáng 22/12: 1 việc cần quyết'], tin())
    xoa()
    kt('sau 12 giờ chỉ soạn để xem, không gửi', chay('12:00') == 3 and tin() == [])

    # ---------- Kiểm quyền lúc gửi, lúc mở ----------
    xoa(); muc('soan'); chay('07:31')
    m.crm('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=?', I['c'])
    m.ghi('bon', 'viec-sang', {'nguoi': {str(900 + I['gd']): {'quyen': ['bc_doanh_so']}}})
    muc('gui'); chay('07:33')
    kt('bị rút khỏi dự án trước lúc gửi thì không gửi, việc hết quyền không được đếm', [t[:2] for t in tin()] == [(I['chu'], 'Báo cáo sáng 22/12: 3 việc cần quyết'), (I['gd'], 'Báo cáo sáng 22/12: 2 việc cần quyết')], tin())
    kq = c.get(A)[1]
    kt('bị rút khỏi dự án thì mở ra không còn việc, không còn tên dự án', kq['viec'] == [] and 'Hai' not in json.dumps(kq, ensure_ascii=False), kq)
    kq = gd.get(A)[1]
    kt('mất quyền xem trong dự án thì ẩn đúng việc đó', [v['nut'] for v in kq['viec']] == ['Xem doanh số', 'Xem từng dòng'] and kq['an'] == 0, kq)
    kt('Giám đốc không thấy phần cài đặt', 'cai' not in kq and 'do' not in kq)
    m.ghi('bon', 'viec-sang', {'loi': 'đang tắt'})
    kt('dự án không trả lời quyền thì ẩn và nói rõ, không cho xem tạm', (lambda k: (len(k['viec']), k['an']) == (2, 1))(gd.get(A)[1]), gd.get(A))
    m.crm("UPDATE tai_khoan SET vai_he_thong='thanh_vien' WHERE id=?", I['c'])
    kt('không còn là Giám đốc thì không mở được', c.get(A)[0] == 403)
    m.crm("UPDATE tai_khoan SET vai_he_thong='lanh_dao' WHERE id=?", I['c']); m.crm('UPDATE thanh_vien SET mo=1')
    m.ghi('bon', 'viec-sang', {'nguoi': {str(900 + I['gd']): dv | {'ds': [de_xuat(8 * TR)]}}})

    # ---------- Bấm xử lý ----------
    bam = lambda n, so, ngay=NGAY: n.post(A + '/bam', {'ngay': ngay, 'so': so})[0]  # noqa: E731
    kt('bấm việc của mình thì ghi nhận, bấm lại không tính hai', (bam(gd, 1), bam(gd, 1)) == (200, 200) and m.crm('SELECT tai_khoan_id,so FROM bao_sang_bam') == [(I['gd'], 1)])
    kt('việc không có trong báo cáo của mình, trị sai, báo cáo ngày khác đều bị từ chối', (bam(c, 2), bam(gd, 0), bam(gd, 'x'), bam(gd, 1, lui(1))) == (409, 400, 400, 409))
    kt('màn đánh dấu việc đã bấm của đúng người', [v['da_bam'] for v in gd.get(A)[1]['viec']] == [True, False, False] and not any(v['da_bam'] for v in chu.get(A)[1]['viec']))

    # ---------- Tắt ----------
    kt('tắt một dự án thì việc của dự án đó biến khỏi màn', chu.post(A + '/cai', {'ma': 'hai', 'bat': False})[0] == 200 and 'hai' not in [v['da'] for v in chu.get(A)[1]['viec']])
    xoa(); chay('07:31')
    kt('dự án đã tắt không bị hỏi, không vào báo cáo', not any(v['da'] == 'hai' for x in dong().values() for v in x[0]) and dong()[I['c']][0] == [])
    kt('không có việc nào thì không gửi tin', I['c'] not in [t[0] for t in tin()])
    chu.post(A + '/cai', {'ma': 'hai', 'bat': True}); muc('tat'); xoa()
    kt('mức Tắt thì không soạn, không gửi', chay('07:31') == 0 and tin() == [] and chu.get(A)[1]['tt'] == 'tat')
    kt('đổi cách gửi có ghi nhật ký', ('Tắt',) in m.crm("SELECT chi_tiet FROM nhat_ky WHERE viec='Cài báo cáo sáng'"))
    m.crm("UPDATE du_an SET bat=0 WHERE ma='mot'"); muc('soan'); chay('07:31')
    kt('dự án đã tắt hẳn không vào báo cáo', not any(v['da'] == 'mot' for x in dong().values() for v in x[0]))
    m.crm("UPDATE du_an SET bat=1 WHERE ma='mot'")

    # ---------- Đo hai tuần ----------
    def tuan(bam1, bam2, ngay=5, mo='x'):
        """Mỗi ngày một báo cáo 3 việc; bam1, bam2: số việc được bấm ở tuần trước và tuần này."""
        xoa()
        for goc, so in ((14, bam1), (7, bam2)):
            for i in range(ngay):
                m.crm('INSERT INTO bao_sang VALUES(?,?,?,?,?,?,?)', lui(goc - i), I['gd'], '[1,2,3]', '[]', 'x', '', mo)
            for i in range(so):
                m.crm('INSERT INTO bao_sang_bam VALUES(?,?,?,?)', lui(goc - i // 3), I['gd'], i % 3 + 1, 'x')
        return B.do_bam(NGAY)
    kt('dưới 1 trên 3 cả hai tuần thì báo nên sửa', tuan(4, 4) == {'dua': 30, 'bam': 8, 'tuan': [[15, 4], [15, 4]], 'yeu': True}, B.do_bam(NGAY))
    kt('một tuần đạt thì chưa báo, đúng 1 trên 3 là đạt', not tuan(5, 4)['yeu'] and not tuan(4, 5)['yeu'])
    kt('chưa đủ ngày để kết luận thì không báo', not tuan(0, 0, ngay=2)['yeu'])
    kt('báo cáo không gửi, không ai mở thì không tính', tuan(0, 0, mo='') == {'dua': 0, 'bam': 0, 'tuan': [[0, 0], [0, 0]], 'yeu': False})
    tuan(4, 4)
    kt('Chủ thấy số đo trên màn', chu.get(A)[1]['do']['yeu'] is True)
    muc('gui'); chay('07:31'); chay('07:32')
    nhac = [t for t in tin() if 'nên sửa' in t[1]]
    kt('Chủ nhận đúng một tin nên sửa cách chọn, Giám đốc không nhận', len(nhac) == 1 and nhac[0][0] == I['chu'] and 'đưa ra 30 việc, chỉ 8 việc' in nhac[0][2], nhac)
