"""Kiểm các ca khó của việc đội đọc trễ: phiên bị đưa về nay mới đọc, quay về bản cũ rồi lên lại, chuông không đổ oan cho khóa, việc của phiên đang gọi không bị cắt.
Giao bằng hàm ghi của CRM, không gọi Claude. Chạy: python -X utf8 -B trung_tam/kiem/yc_nhan_tre_kiem.py"""
import datetime as dt
import email.message
import importlib.util
import json
import os
import sqlite3
import sys
import time

os.environ.update(HP_NS_KIEM='1', HP_TB_NHIP='3600')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
D, X, K = '/tt/api/so-yeu-cau/duyet', '/tt/api/so-yeu-cau/tu-xa', '/tt/api/so-yeu-cau/khoa'
L, CU = 'https://claude.ai/code/session_', '2026-12-22T08:00:00'

with May(8764) as m:
    kt = m.kt
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'))
    from trung_tam import kd_tu_giao, khoa_noi_dung, nen, yc_duyet as Y, yc_giao_doi as M, yc_nhan as N, yc_tu_xa as T  # noqa: E402
    nen.DB_PATH = os.path.join(m.tam, 'trung-tam', 'crm.db')
    c = sqlite3.connect(nen.DB_PATH, timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    tao = lambda: q.post(K, {'viec': 'tao', 'mat_khau': m.mk})[1]['khoa']  # noqa: E731
    khoa_cu, khoa = tao(), tao()

    def them(*ids, uu=3):
        c.executemany("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi,uu) VALUES(?,?,'tay',?,'hang',?,?,?)", [(i, f'tr{i}', f'Việc thử {i}', CU, CU, uu) for i in ids])

    def giao(ma, *ids):
        M._ghi_giao(1, list(ids), [{'id': i, 'hoi': f'Việc thử {i}', 'uu': 3} for i in ids], L + ma)

    def lui(*ids, phut=16):
        c.executemany('UPDATE yc_muc SET gui=? WHERE id=?', [((dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds'), i) for i in ids])

    def doc(ma, k=None, ten='May', dau='cse_'):
        return q.goi('GET', X, dau={'Authorization': 'Bearer ' + (k or khoa), 'X-CRM-Noi': f'lc|cloud|{dau}{ma}|{ten}'})

    def dua_ve(ma, *ids):
        them(*ids)
        giao(ma, *ids)
        lui(*ids)
        N.soi()

    hang = lambda i: c.execute('SELECT tt,phien,nhan,doi FROM yc_muc WHERE id=?', (i,)).fetchone()  # noqa: E731
    chuong = lambda: [t for t in q.get('/tt/api/tb?moi=100')[1]['ds'] if t['loai'] == 'yc_giao']  # noqa: E731
    co = lambda i, chu: [t for t in chuong() if f'YC-{i}' in t['tieu'] and chu in t['tieu']]  # noqa: E731
    la_gio = lambda v: v[:2] == '20' and len(v) == 19  # noqa: E731

    # ---------- Cặp mã thật: máy khai cse_<mã>, link là session_<mã> ----------
    spec = importlib.util.spec_from_file_location('doc_yeu_cau', os.path.join(GOC, 'ban-cat', 'doc_yeu_cau.py'))
    sys.path.insert(0, os.path.join(GOC, 'ban-cat'))
    dyc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dyc)
    os.environ.update(CLAUDE_CODE_REMOTE='true', CLAUDE_CODE_REMOTE_SESSION_ID='cse_01AbCdEfGhJkMnPqRsTuVwXy', CRM_NOI='May')
    them(90100)
    giao('01AbCdEfGhJkMnPqRsTuVwXy', 90100)
    q.goi('GET', X, dau={'Authorization': 'Bearer ' + khoa, 'X-CRM-Noi': dyc.noi('lc')})
    kt('lệnh đọc việc khai cse_ thì khớp link session_ cùng đuôi', la_gio(hang(90100)[2]), hang(90100))

    # ---------- 1. Phiên đọc trễ ----------
    dua_ve('01Tre11111', 90110)
    kt('quá giờ thì về hàng', hang(90110)[:2] == ('hang', ''), hang(90110))
    doc('01Tre11111')
    r = hang(90110)
    kt('đọc trễ, chưa ai đổi: trở lại Đã giao đúng phiên, có giờ đọc, giữ chỗ', r[:2] == ('gui', L + '01Tre11111') and la_gio(r[2]) and r[3] == CU, r)
    ls = [(x['tu'], x['den'], x['boi']) for x in q.get(D + '/lich-su?moi=100')[1]['ds'] if x['ma'] == 'YC-90110']
    kt('lịch sử có dòng trở lại', ls[0] == ('hang', 'gui', None) and len(ls) == 3, ls)
    doc('01Tre11111')
    lui(90110)
    N.soi()
    kt('đúng một chuông đọc trễ, không bị đưa về lần nữa', len(co(90110, 'vừa đọc')) == 1 and hang(90110)[0] == 'gui', chuong())

    dua_ve('01Cu222222', 90111)
    giao('01Moi22222', 90111)
    doc('01Cu222222')
    doc('01Cu222222')
    t = co(90111, 'phiên cũ cũng vừa đọc, mở xem để tránh làm trùng')
    kt('đã giao phiên khác: giữ phiên mới, một chuông kèm link phiên cũ', hang(90111)[:3] == ('gui', L + '01Moi22222', '') and len(t) == 1 and '01Cu222222' in t[0]['nd'], (hang(90111), t))
    doc('01Moi22222')
    kt('phiên mới đọc thì vẫn có giờ', la_gio(hang(90111)[2]))

    dua_ve('01Doi33333', 90112, 90113)
    q.post(D, {'viec': 'dat', 'ids': [90112], 'tt': 'hang'})
    q.post('/tt/api/so-yeu-cau/muc', {'viec': 'sua', 'id': 90113, 'hoi': 'Câu đã sửa', 'uu': 3})
    doc('01Doi33333')
    kt('người đã đổi hay sửa chữ thì không tự trở lại, chỉ báo', [hang(i)[0] for i in (90112, 90113)] == ['hang'] * 2 and len(co(90112, 'phiên cũ')) == 1 and 'YC-90113' in co(90112, 'phiên cũ')[0]['tieu'], chuong()[:1])

    dua_ve('01Dang44444', 90114)
    M._giu_cho([90114])  # người giao đang bấm Giao, CRM đang chờ Claude
    N.da_doc({'phien': 'session_01Dang44444'}, [90114])
    M._tha([90114])
    kt('đang mở phiên mới thì không giành lại việc', hang(90114)[0] == 'hang' and len(co(90114, 'phiên cũ')) == 1, hang(90114))

    # ---------- 2. Nâng cột trọn giao dịch, quay về bản cũ rồi lên lại ----------
    them(90120, 90121)
    giao('01Ban55555', 90120)
    q.post(D, {'viec': 'dat', 'ids': [90120], 'tt': 'hang'})
    for i in (90120, 90121):  # câu lệnh của bản cũ, không biết cột theo dõi
        c.execute("UPDATE yc_muc SET tt='gui',gui=?,phien=? WHERE id=?", (CU, L + f'01BanCu{i}', i))
    Y.khoi_tao()
    N.soi()
    kt('việc do bản cũ giao không bị đưa về hàng loạt khi lên lại', [hang(i)[::2] for i in (90120, 90121)] == [('gui', 'bo')] * 2, [hang(i) for i in (90120, 90121)])
    giao('01SauLen666', 90114)
    Y.khoi_tao()
    kt('việc do bản này giao vẫn được theo dõi sau khi CRM mở lại', hang(90114)[2] == '', hang(90114))
    goc, tam = nen.DB_PATH, os.path.join(m.tam, 'nang.db')
    with sqlite3.connect(tam) as c2:
        c.backup(c2)
    c2.execute("UPDATE yc_muc SET tt='gui',phien='x' WHERE id=90121")
    for cot in ('nhan', 'theo', 've'):
        if cot in {r[1] for r in c2.execute('PRAGMA table_info(yc_muc)')}:
            c2.execute(f'ALTER TABLE yc_muc DROP COLUMN {cot}')
    c2.execute("CREATE TRIGGER hong BEFORE UPDATE ON yc_muc BEGIN SELECT RAISE(ABORT,'thu hong'); END")
    c2.commit()
    nen.nha()
    nen.DB_PATH = tam
    try:
        Y.khoi_tao()
        loi = ''
    except sqlite3.Error as e:
        loi = str(e)
    cot = {r[1] for r in c2.execute('PRAGMA table_info(yc_muc)')}
    nen.nha()
    nen.DB_PATH = goc
    c2.close()
    kt('đặt dấu cho việc cũ hỏng thì cột cũng chưa thêm, lần sau làm lại đủ', 'thu hong' in loi and 'nhan' not in cot, (loi, sorted(cot)))

    # ---------- 3. Chuông không đổ oan cho khóa ----------
    LD = 'từ chối khóa đọc'
    them(90130)
    giao('01La7777777', 90130)
    time.sleep(1.1)  # sau hẳn lần dùng được gần nhất
    kt('chữ giữ chỗ bị từ chối', doc('01La7777777', 'giu-cho', 'MayLa')[0] == 401)
    lui(90130)
    N.soi()
    t = co(90130, 'chưa đọc')
    kt('môi trường chưa gắn khóa: nói đúng là chưa gắn, ghi rõ chưa xác minh, không đổ cho khóa bị từ chối', len(t) == 1 and LD not in t[0]['nd'] and 'chưa gắn khóa' in t[0]['nd'] and 'chưa xác minh' in t[0]['nd'] and 'Kết nối và khóa' in t[0]['nd'], t)
    kt('khóa cũ bị từ chối', doc('01Cam888888', khoa_cu, 'MayCam')[0] == 401)
    o = json.loads(c.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (khoa_noi_dung.O,)).fetchone()[0])
    for r in o['yc_tu_xa']:
        r.update(luc=CU, tot_luc='') if r.get('ten') == 'MayCam' else r.update(luc='2026-12-21T08:00:00', tot_luc='')
    c.execute('UPDATE rieng SET gia_tri=? WHERE khoa=?', (json.dumps(o), khoa_noi_dung.O))
    dua_ve('01Truoc8888', 90131)
    kt('bị từ chối trước lúc giao thì không tính', len(co(90131, 'chưa đọc')) == 1 and LD not in co(90131, 'chưa đọc')[0]['nd'], co(90131, ''))
    them(90132)
    giao('01Cam999999', 90132)
    doc('01Cam999999', khoa_cu, 'MayCam2')
    lui(90132)
    N.soi()
    kt('máy cầm khóa cũ bị từ chối sau lúc giao thì nói đúng lý do', LD in co(90132, 'chưa đọc')[0]['nd'], co(90132, ''))

    # ---------- 4. Hơn 100 việc ----------
    them(*range(91000, 91100), uu=1)
    them(91500, uu=4)
    giao('01Cuoi12345', 91500)
    kt('máy khác không thấy việc xếp sau 100', 'YC-91500' not in [d['ma'] for d in doc('01Khac12345')[1]['ds']])
    r = doc('01Cuoi12345')[1]
    kt('việc giao cho chính phiên đang gọi đứng đầu, không bị cắt, có giờ đọc', r['ds'][0]['ma'] == 'YC-91500' and len(r['ds']) == 100 and r['tong'] > 100 and la_gio(hang(91500)[2]), (r['ds'][0]['ma'], hang(91500)))
    dua_ve('01CuoiTre123', 91501)
    c.execute('UPDATE yc_muc SET uu=4 WHERE id=91501')
    kt('việc vừa bị đưa về cũng không bị cắt khi đúng phiên đó đọc trễ', doc('01CuoiTre123')[1]['ds'][0]['ma'] == 'YC-91501' and hang(91501)[0] == 'gui', hang(91501))

    # ---------- 5. Sửa chữ, dựng câu trả lời hỏng ----------
    c.execute('UPDATE yc_muc SET nhan=? WHERE id=91500', (CU,))
    q.post('/tt/api/so-yeu-cau/muc', {'viec': 'sua', 'id': 91500, 'hoi': 'Câu khác', 'uu': 4})
    kt('sửa chữ việc đang giao thì hết dấu đã đọc', hang(91500)[:3] == ('hang', '', ''), hang(91500))
    them(90150, uu=1)
    giao('01Dung24680', 90150)

    class Goi:
        tieu_de, q = email.message.Message(), {}
    Goi.tieu_de['X-CRM-Noi'] = 'lc|cloud|cse_01Dung24680|May'
    cu = T.DOC.kiem, kd_tu_giao.chua_cho_len
    T.DOC.kiem, kd_tu_giao.chua_cho_len = lambda x: None, lambda: 1 / 0
    try:
        T.tu_xa(Goi)
    except ZeroDivisionError:
        pass
    T.DOC.kiem, kd_tu_giao.chua_cho_len = cu
    kt('câu trả lời dựng hỏng thì chưa tính là đã đọc', hang(90150)[2] == '', hang(90150))
    with open(os.path.join(GOC, 'trung_tam', 'web', 'js', 'yc-giao-doi.js'), encoding='utf-8') as f:
        kt('mở được phiên thì không nói là đội đã nhận', 'Đội đã nhận' not in f.read() + M.CHUA_GHI)

    # ---------- 6. Hai phiên cùng tài khoản, máy, tên ----------
    doc('01PhienA111', ten='Chung')
    time.sleep(.3)  # CRM ghi nơi dùng khóa sau khi trả lời xong
    doc('01PhienB222', ten='Chung')
    time.sleep(.3)
    dua_ve('01PhienA111', 90140)
    kt('phiên A đọc trước lúc CRM ghi link, phiên B đọc sau: A không bị coi là chưa đọc', hang(90140)[::2] == ('gui', 'la'), hang(90140))
    c.execute("UPDATE rieng SET gia_tri='hỏng' WHERE khoa='yc_nhan_phien'")
    dua_ve('01Hong12345', 90141)
    kt('ô nhớ phiên hỏng thì vẫn soi được', hang(90141)[0] == 'hang')
    c.close()
