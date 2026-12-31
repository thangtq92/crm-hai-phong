"""Kiểm đơn giao lỗi chưa ai gọi: đủ 2 giờ làm việc mới báo trưởng nhóm, ngoài giờ tính từ đầu ca sau, trừ nghỉ trưa và ngày lễ, không báo lặp, có người gọi thì tự hết."""
import datetime as dt
import json
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC  # noqa: E402
from ns_du_an import May360  # noqa: E402

NGAY, SAU = '2026-12-22', '2026-12-23'  # thứ Ba, thứ Tư
I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
A, B, TN, HR = (900 + I[t] for t in ('a', 'b', 'tn', 'hr'))

with May360(0) as m:
    kt = m.kt
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import cuu_don as K
    from trung_tam import ns_nen as N
    from trung_tam import thong_bao as TB
    from trung_tam import tin_du_an as D
    da = dict(m.crm('SELECT ma,id FROM du_an'))
    m.crm('DELETE FROM thanh_vien')
    for t in ('tn', 'hr', 'a', 'b'):
        m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) VALUES(?,?,?,1)', I[t], da['mot'], 900 + I[t])
    m.crm("INSERT OR REPLACE INTO tb_du_an VALUES('mot','{}','{}')")
    d = m.db()
    hc = N.lich_ngay(N.lich_ca()[1], NGAY)
    vao, ra = hc['vao'], hc['ra']
    trua = [hc[k] for k in ('nghi_tu', 'nghi_den') if hc.get(k)]
    ng = D._nguoi('mot')
    luc = lambda s, them=0, ngay=NGAY: dt.datetime.fromisoformat(f'{ngay}T{s}:00') + dt.timedelta(minutes=them)  # noqa: E731

    def tin(bay_gio, *ds, truong=(TN, HR)):
        return K.tin({'sale': [A, B], 'truong': list(truong), 'ds': [[i, h if isinstance(h, str) else h.isoformat()] for i, h in ds]}, ng, bay_gio)

    # ---------- Đúng 2 giờ, đúng giờ làm ----------
    kt('1 giờ 59 phút thì chưa báo', tin(luc(vao, 119), (1, luc(vao))) == [])
    r = tin(luc(vao, 120), (1, luc(vao)))
    kt('đúng 2 giờ thì báo mọi trưởng nhóm, không báo sale', len(r) == 1 and r[0]['ai'] == [TN, HR] and r[0]['tieu'].startswith('1 đơn giao lỗi quá 2 giờ') and not r[0]['im'], r)
    kt('gom nhiều đơn một tin, chỉ đếm đơn đủ 2 giờ', [t['tieu'][:2] for t in tin(luc(vao, 130), (1, luc(vao)), (2, luc(vao, 5)), (3, luc(vao, 60)))] == ['2 '])
    kt('lỗi trong đêm: tính từ đầu ca sau', tin(luc(vao, 119, SAU), (1, luc('23:30'))) == [] and len(tin(luc(vao, 120, SAU), (1, luc('23:30')))) == 1)
    kt('lỗi 1 giờ trước lúc tan: hôm sau cần thêm 1 giờ nữa', tin(luc(vao, 59, SAU), (1, luc(ra, -60))) == [] and len(tin(luc(vao, 60, SAU), (1, luc(ra, -60)))) == 1)
    kt('đủ 2 giờ đúng lúc hết buổi thì vẫn báo ngay, không để tới hôm sau', [t['im'] for t in tin(luc(ra), (1, luc(ra, -120)))] == [False] and [t['im'] for t in tin(luc(ra, 30), (1, luc(ra, -120)))] == [True])
    if trua:
        dai = (luc(trua[1]) - luc(trua[0])).seconds // 60
        kt('giờ nghỉ trưa không tính', tin(luc(trua[1], 59), (1, luc(trua[0], -60))) == [] and len(tin(luc(trua[1], 60), (1, luc(trua[0], -60)))) == 1, dai)
    kt('hãng chỉ ghi ngày, không ghi giờ vẫn tính được', len(tin(luc(vao, 120), (1, NGAY))) == 1)
    d.execute('INSERT INTO ngay_le VALUES(?,?)', (SAU, 'Lễ')); d.commit()
    kt('ngày lễ không tính', tin(luc(vao, 300, SAU), (1, luc('23:30'))) == [])
    d.execute('DELETE FROM ngay_le WHERE ngay=?', (SAU,)); d.commit()
    kt('không có đơn, không có trưởng nhóm thì thôi', tin(luc(vao, 200)) == [] and tin(luc(vao, 200), (1, luc(vao)), truong=()) == [])
    r = tin(luc(vao, 120), (1, '2026-06-01T08:00:00'), (2, luc(vao)))
    kt('đơn bỏ quên nhiều tháng vẫn báo, ghi đúng ngày lỗi', r[0]['tieu'].startswith('2 ') and 'ngày 1/6' in r[0]['nd'], r)

    # ---------- Lên chuông: không báo lặp, tự hết ----------
    def nhan(bay_gio, *ds, hong=()):
        m.gio(bay_gio.isoformat())
        kq = {'moc': {}, 'tin': [], 'su_kien': [], 'dau_ngay': [], 'nhan': {'cuu_tre': [TN]}, 'hong': list(hong), 'cuu': {'sale': [A, B], 'truong': [TN], 'ds': [[i, h.isoformat()] for i, h in ds]}}
        K.them(kq, ng)
        D.nhan('mot', 'Dự án Một', kq)
        return kq
    tb = lambda dk='': m.crm(f"SELECT tai_khoan_id,tieu FROM tb_tin WHERE loai='cuu_tre' {dk}")  # noqa: E731
    doc = lambda: m.crm("UPDATE tb_tin SET doc='x' WHERE loai='cuu_tre' AND doc=''")  # noqa: E731
    m.crm("DELETE FROM tb_tin WHERE loai='cuu_tre'")
    d1, d2 = (1, luc(vao)), (2, luc(vao, 10))
    nhan(luc(vao, 100), d1)
    kt('chưa đủ giờ thì chuông im', tb() == [])
    nhan(luc(vao, 120), d1); nhan(luc(vao, 121), d1)
    kt('đủ giờ thì một tin, hỏi lại mỗi phút không thêm', [x[0] for x in tb()] == [I['tn']], tb())
    doc()
    nhan(luc(vao, 125), d1); nhan(luc('23:00'), d1); nhan(luc(vao, -20, SAU), d1); nhan(luc(vao, 30, SAU), d1)
    kt('đã đọc rồi: qua trưa, hết ca, sang ngày sau vẫn không báo lại đơn cũ', len(tb()) == 1, tb())
    m.crm("UPDATE tb_theo SET luc='2020-01-01T00:00:00'")
    nhan(luc(ra, 30), d1, d2)
    kt('có đơn mới quá giờ nhưng đang ngoài ca thì chưa báo', len(tb()) == 1)
    nhan(luc(vao, 5, SAU), d1, d2)
    kt('vào ca thì báo đơn mới đó, đúng một lần', len(tb()) == 2 and tb("AND doc=''")[0][1].startswith('2 đơn'), tb())
    nhan(luc(vao, 6, SAU), d2, hong=['cuu'])
    kq = nhan(luc(vao, 7, SAU), d2)
    kt('gọi một đơn rồi thì số trên tin bớt đi', tb("AND doc=''")[0][1].startswith('1 đơn') and len(tb()) == 2, tb())
    nhan(luc(vao, 8, SAU))
    kt('gọi hết thì tin tự hết', tb("AND doc=''") == [] and not m.crm("SELECT 1 FROM tb_theo WHERE khoa='cuu_tre'"))
    kt('hãng giao lại rồi hụt nữa thì tính lại từ đầu', tin(luc(vao, 200), (1, luc(vao, 100))) == [])
    xau = {'tin': [], 'cuu': {'sale': [], 'truong': [TN], 'ds': [[1, 'không phải giờ']]}}
    K.them(xau, ng)
    kt('dự án gửi giờ sai: chỉ phần này dừng, tin cũ giữ nguyên', xau['tin'] == [] and xau['hong'] == ['cuu'], xau)
    cu = {'tin': [], 'hong': []}
    K.them(cu, ng)
    kt('dự án bản cũ chưa gửi phần này thì không sao', cu == {'tin': [], 'hong': []})
    kt('loại tin đã khai, chỉnh được theo từng dự án', 'cuu_tre' in TB.LOAI and 'cuu_tre' in TB.THEO_DA and json.dumps(kq['nhan']) == '{"cuu_tre": [904]}')
