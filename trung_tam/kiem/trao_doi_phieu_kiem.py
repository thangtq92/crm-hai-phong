"""Kiểm giao việc trong Chat nội bộ kèm chi tiết (mở luôn phiếu), giao cả nhóm, hỏi đáp dài. Dữ liệu bịa.
Chạy: python -X utf8 -B trung_tam/kiem/trao_doi_phieu_kiem.py"""
import datetime as dt
import os
import secrets
import sqlite3
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import May  # noqa: E402

T = '/tt/api/tc/'
with May(8737) as m:
    kt = m.kt
    chu, tn, a, b, c = (m.nguoi(t) for t in ('chu', 'tn', 'a', 'b', 'c'))
    ID = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}

    def sql(lenh, *ts):
        d = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
        try:
            return d.execute(lenh, ts).fetchall()
        finally:
            d.close()

    han = (dt.datetime.now() + dt.timedelta(days=3)).strftime('%Y-%m-%dT17:00')
    P = a.post(T + 'nhom', {'ten': 'Nhóm thử', 'nguoi': [ID['b'], ID['tn']]})[1]['phong']['id']

    so = iter(range(1, 99))

    def giao(u=a, ai=('b',), nd=None, han=han, khoa=None, **ct):
        nd = nd or f'Việc số {next(so)}'  # lời giống nhau gửi liền thì bị chặn gửi dồn
        return u.post(T + 'viec', {'p': P, 'nd': nd, 'ai': [ID[i] for i in ai], 'han': han, 'khoa': khoa or secrets.token_hex(8), **({'chi_tiet': ct} if ct else {})})

    dem = lambda: (sql('SELECT COUNT(*) FROM tc_viec')[0][0], sql('SELECT COUNT(*) FROM giao_viec')[0][0])  # noqa: E731
    ma, kq = giao()
    kt('giao nhanh không mở phiếu', ma == 200 and kq['tin']['viec']['ai'][0][3] is None and dem() == (1, 0), kq)
    ma, kq = giao(ai=('b', 'tn'), nd='Kiểm kho cuối tháng', xong_khi='Có bảng đếm', mo_ta='Đếm từng kệ', muc=['Kệ A', 'Kệ B'], con=[{'ten': 'Chụp ảnh kệ'}], phoi=[ID['a']], link=[{'url': 'https://example.com/bang'}])
    phieu = [i[3] for i in kq['tin']['viec']['ai']] if ma == 200 else []
    kt('giao kèm chi tiết: mỗi người phụ trách một phiếu riêng', len(set(phieu)) == 2 and all(phieu), kq)
    kt('thẻ việc có hạn của phiếu', kq['tin']['viec'].get('han_phieu') == han[:10], kq)
    kt('thẻ việc có người phối hợp', kq['tin']['viec'].get('phoi') == [ID['a']], kq)
    r = b.get(f'/tt/api/viec/mot?id={phieu[0]}')[1]
    kt('người làm mở phiếu thấy đủ mục', r['viec']['ten'] == 'Kiểm kho cuối tháng' and r['viec']['xong_khi'] == 'Có bảng đếm' and r['mo_ta'] == 'Đếm từng kệ' and len(r['muc']) == 2 and len(r['con']) == 1 and len(r['tep']) == 1, r)
    kt('người giao trong phiếu là người giao trong chat', r['viec']['giao']['id'] == ID['a'] and r['viec']['han'] == han[:10])
    k = secrets.token_hex(8)
    x1, x2 = giao(khoa=k, nd='Gửi lại', xong_khi='Xong hết'), giao(khoa=k, nd='Gửi lại', xong_khi='Xong hết')
    kt('gửi lại cùng khóa: một việc, một phiếu', x1[0] == x2[0] == 200 and x1[1]['tin']['viec']['ai'][0][3] == x2[1]['tin']['viec']['ai'][0][3])
    truoc = dem()
    bay = [giao(xong_khi='Xong', han='')[0], giao(muc=['Thiếu thế nào là xong'])[0], giao(xong_khi='Xong hết', phoi=[ID['c']])[0], giao(xong_khi='Xong hết', con=[{'ten': 'Việc con', 'ai': ID['c']}])[0], giao(xong_khi='Xong hết', link=[{'url': 'javascript:x'}])[0],
           giao(xong_khi='Xong hết', muc='abc')[0], giao(xong_khi=['x'])[0], giao(xong_khi='Xong hết', mo_ta='x' * 2001)[0], giao(xong_khi='Xong hết', anh=[['a' * 24, 1, 1]])[0], giao(ai=('b', 'c'), xong_khi='Xong hết')[0], giao(u=c, xong_khi='Xong hết')[0]]
    kt('chi tiết sai, người ngoài nhóm bị từ chối', all(i in (400, 403, 404) for i in bay), bay)
    kt('phiếu hỏng thì bỏ cả lần giao, không để lại việc dở', dem() == truoc, (truoc, dem()))
    ma, kq = giao(ai=('b', 'tn'), nd='Việc chung', xong_khi='Xong hết', uu=True)
    kt('không nhận mục ngoài danh sách (ưu tiên)', ma == 200 and not sql('SELECT uu FROM giao_viec ORDER BY id DESC LIMIT 1')[0][0])
    dong = 'Dòng đầu là tên việc\n' + 'chi tiết ' * 30
    giao(nd=dong, xong_khi='Xong hết')
    kt('lời việc nhiều dòng: dòng đầu là tên phiếu, đủ lời ở mô tả', sql('SELECT ten,mo_ta FROM giao_viec ORDER BY id DESC LIMIT 1') == [('Dòng đầu là tên việc', dong.strip())])
    # ---------- Hỏi đáp dài ----------
    dai = 'Câu trả lời dài 😊 ' * 900
    ma, hoi_ = tn.post('/tt/api/tb/hoi', {'viec': phieu[0], 'nd': 'Hỏi dài ' * 1000})
    kt('gửi được câu hỏi dài', ma == 200, hoi_)
    h = sql("SELECT id FROM tb_hoi WHERE kieu='hoi' ORDER BY id DESC LIMIT 1")
    ma2, kq = a.post('/tt/api/tb/tra-loi', {'id': h[0][0], 'nd': dai})
    nd = sql("SELECT nd FROM tb_tin WHERE khoa=?", f'dap:{h[0][0]}')
    kt('câu hỏi, câu trả lời dài tới người nhận đủ chữ', (ma, ma2) == (200, 200) and nd[0][0].startswith(dai.strip()), (ma, ma2, kq))
    kt('quá 20.000 chữ thì báo, không cắt lặng lẽ', tn.post('/tt/api/tb/hoi', {'viec': phieu[0], 'nd': 'x' * 20001})[0] == 400)
