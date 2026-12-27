"""Kiểm Nhắc việc giữa chiều của Trợ lý: ai nhận, lúc nào, tin có gì, không lặp chuông vừa nhắc, không sửa dữ liệu việc. Dữ liệu bịa. Chạy: python trung_tam/kiem/tro_ly_nhac_kiem.py"""
import datetime as dt
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC  # noqa: E402
from ns_du_an import May360  # noqa: E402

NGAY, TEN = '2026-12-22', 'Gọi chị Hoa Bịa 0900000000'
BANG = ('giao_viec', 'giao_viec_buoc', 'giao_viec_tep', 'giao_viec_nguoi', 'viec_phan_hoi', 'tc_viec', 'tc_tin', 'tc_tv', 'tc_phong', 'rieng')

with May360(0) as m:
    kt, chu = m.kt, m.nguoi('chu')
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import nen, thong_bao
    from trung_tam import tro_ly_nhac as L
    I = {r[1]: r[0] for r in m.crm('SELECT id,ten_dang_nhap FROM tai_khoan')}
    A, B, C, TN = I['a'], I['b'], I['c'], I['tn']
    bat = lambda **k: chu.post('/tt/api/tro-ly/cai', k)  # noqa: E731

    def ns(lenh, *a):
        d = m.db()
        d.execute(lenh, a); d.commit(); d.close()

    def viec(tt, han, ai=A, **k):
        o = dict(ten=TEN, giao=TN, ai=ai, han=han, tt=tt, tao='x') | k
        m.crm(f"INSERT INTO giao_viec({','.join(o)}) VALUES({','.join('?' * len(o))})", *o.values())
        return m.crm('SELECT MAX(id) FROM giao_viec')[0][0]

    def chat(han, ai=A):
        m.crm("INSERT OR IGNORE INTO tc_phong(id,kieu,ten,tao,stt) VALUES(77,'nhom','Nhóm bịa','x',1)")
        m.crm("INSERT OR IGNORE INTO tc_tv(phong_id,tk_id,vao,stt) VALUES(77,?,'x',1)", ai)
        m.crm("INSERT INTO tc_tin(phong_id,tk_id,kieu,nd,luc,stt) VALUES(77,?,'viec',?,'x',1)", TN, TEN)
        t = m.crm('SELECT MAX(id) FROM tc_tin')[0][0]
        m.crm('INSERT INTO tc_viec(tin_id,tk_id,boi,han) VALUES(?,?,?,?)', t, ai, TN, han)
        return t

    def chuong(duong, truoc, ai=A):
        """Tin chuông đã tới người này cách đây `truoc` phút."""
        l = (dt.datetime.now() - dt.timedelta(minutes=truoc)).isoformat(timespec='seconds')
        m.crm("INSERT INTO tb_tin(tai_khoan_id,loai,muc,tieu,duong,luc,gui) VALUES(?,'viec_cham','gap','x',?,?,?)", ai, duong, l, l)

    def soi(gio='15:00', ngay=NGAY, moi=True):
        """moi: như máy chủ vừa khởi động lại, quên lần soi trước."""
        m.gio(f'{ngay}T{gio}:00')
        if moi:
            L._lan[0] = None
        L.soi()
        return tin()
    tin = lambda: m.crm("SELECT tai_khoan_id,tieu,nd,duong,nut,noi,khoa FROM tb_tin WHERE loai='tro_ly' ORDER BY id")  # noqa: E731
    ai_nhan = lambda ds: sorted(t[0] for t in ds)  # noqa: E731

    def lai(het=False):
        """Xóa tin để thử tiếp; het: xóa cả việc."""
        for b in ('tb_tin', *(('giao_viec_tep', 'giao_viec_buoc', 'giao_viec', 'tc_viec', 'tc_tin') if het else ())):
            m.crm(f'DELETE FROM {b}')

    # Ai nhận, lúc nào
    v1 = viec(1, '2026-12-20')
    kt('chưa bật thì không ai nhận', soi() == [])
    viec(1, '2026-12-20', B); viec(1, '2026-12-20', I['la'])
    bat(thu=[A])
    kt('chỉ người được bật nhận', ai_nhan(soi()) == [A], tin())
    t = tin()[0]
    kt('một việc thì nút mở thẳng việc đó', t[1] == 'Bạn có 1 việc cần xem lại' and t[3] == f'muc-tieu?tab=toi&viec={v1}' and t[4] == 'Mở việc' and '1 việc trễ hạn' in t[2] and t[6] == f'tro-ly:{NGAY}', t)
    kt('gọi nhiều lần, kể cả khởi động lại, vẫn một tin', all(len(soi(g, moi=x)) == 1 for g, x in (('15:00', False), ('15:06', False), ('15:30', True), ('16:29', True))))
    m.crm("UPDATE tb_tin SET doc='x'")
    kt('đọc rồi cũng không gửi lại trong ngày', len(soi('16:00')) == 1)
    m.crm("UPDATE tb_tin SET luc='2026-01-01T15:00:00'")  # tb_tin ghi theo đồng hồ máy, lùi lại cho đúng là tin hôm trước
    kt('hôm sau còn việc thì nhắc tin mới', len(soi('15:00', '2026-12-23')) == 2)
    lai()
    kt('ngoài khung giờ thì không gửi', [soi(g) for g in ('08:30', '14:59', '16:30', '21:00')] == [[]] * 4)
    that, nen.db = nen.db, lambda: 1 / 0
    try:
        kt('ngoài khung giờ không hỏi cơ sở dữ liệu', soi('14:59', moi=False) is not None)
        m.gio(NGAY + 'T15:02:00'); L._lan[0] = dt.datetime(2026, 12, 22, 15, 0); L.soi()
        kt('chưa đủ 5 phút thì không soi lại', True)
    except ZeroDivisionError:
        kt('không hỏi cơ sở dữ liệu khi chưa tới lượt', False)
    finally:
        nen.db = that
    kt('chủ nhật không nhắc', soi(ngay='2026-12-27') == [])
    ns("INSERT INTO ngay_le VALUES(?,'Lễ')", NGAY)
    kt('ngày lễ không nhắc', soi() == [])
    ns('DELETE FROM ngay_le')
    ns("INSERT INTO don(nv_id,loai,tu,den,buoi,trang_thai,tao) VALUES(?,'phep',?,?,'','duyet','x')", m.nv['a'], NGAY, NGAY)
    kt('nghỉ phép không nhắc', soi() == [])
    ns('DELETE FROM don')
    ns("INSERT INTO cham(nv_id,ngay,luc,loai,tao) VALUES(?,?,?,'vao','x'),(?,?,?,'ra','x')", m.nv['a'], NGAY, NGAY + 'T08:00:00', m.nv['a'], NGAY, NGAY + 'T14:30:00')
    kt('đã kết thúc ngày làm không nhắc', soi() == [])
    ns('DELETE FROM cham')
    ns('INSERT INTO tam_dung(nv_id,ngay,tu) VALUES(?,?,?)', m.nv['a'], NGAY, NGAY + 'T14:50:00')
    kt('đang tạm dừng không nhắc', soi() == [])
    ns('UPDATE tam_dung SET den=?', NGAY + 'T15:20:00')
    kt('quay lại trong khung thì vẫn được nhắc', ai_nhan(soi('15:21', moi=False)) == [A])
    lai()
    m.crm('INSERT INTO tb_tat VALUES(?,?)', A, 'tro_ly')
    kt('tự tắt loại tin này thì không nhận', soi() == [])
    m.crm('DELETE FROM tb_tat')
    m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', A)
    kt('tài khoản đã khóa không nhận', soi() == [])
    m.crm('UPDATE tai_khoan SET hoat_dong=1 WHERE id=?', A)

    # Nội dung tin
    lai(True)
    bat(cty=True)
    kt('bật cả công ty mà không ai có việc thì không có tin', soi() == [])
    viec(1, '2026-12-20'); viec(1, '2026-12-19'); viec(0, '2026-12-30'); viec(1, NGAY); viec(1, '2026-12-30'); viec(3, '2026-12-01'); viec(1, '2026-12-01', bo=1)
    kq = viec(2, NGAY)
    buoc = lambda v, nd='': m.crm("INSERT INTO giao_viec_buoc(viec_id,ai,viec,nd,luc) VALUES(?,?,?,?,?)", kq, A, v, nd, NGAY + 'T10:00:00')  # noqa: E731
    buoc('gui', 'xong')
    chat(NGAY + 'T09:00'); chat(NGAY + 'T17:00'); chat('2026-12-30T09:00'); chat('')
    viec(0, '2026-12-30', B); chat(NGAY + 'T17:00', C); chat(NGAY + 'T17:00', C)
    truoc = [m.crm(f'SELECT * FROM {b}') for b in BANG]
    ds = {t[0]: t for t in soi()}
    kt('gộp một tin riêng mỗi người có việc', sorted(ds) == sorted([A, B, C]) and len(tin()) == 3, ds)
    dong = ds[A][2].split('\n')
    kt('đủ các nhóm, đúng số', ds[A][1] == 'Bạn có 7 việc cần xem lại' and dong[:3] == ['2 việc trễ hạn', '1 việc chưa bấm nhận', '1 việc hạn hôm nay chưa cập nhật'] and dong[4:6] == ['1 việc trong chat đã quá giờ hạn', '1 việc trong chat tới hạn trong hôm nay'], ds[A])
    kt('việc chờ duyệt thiếu kết quả: chỉ chỗ bổ sung được', dong[3].startswith('1 việc đang chờ duyệt') and 'Bình luận' in dong[3], dong[3])
    kt('nhiều việc thì mở Việc của tôi', ds[A][3:5] == ('muc-tieu?tab=toi', 'Mở việc của tôi'), ds[A])
    kt('chỉ có việc chat thì mở danh sách việc trong chat', ds[C][1:2] + ds[C][3:5] == ('Bạn có 2 việc cần xem lại', 'chat-nb?x=viec', 'Mở việc trong chat'), ds[C])
    het = ' '.join(str(o) for t in tin() for o in t[1:])
    ten = [r[0] for r in m.crm('SELECT ten FROM tai_khoan')]
    kt('tin không có tên việc, tên người, số điện thoại, tên nhóm', not any(s in het for s in (TEN, 'Hoa', '0900', 'Nhóm bịa', *ten)), het)
    kt('dữ liệu việc, chat, cài đặt không đổi', truoc == [m.crm(f'SELECT * FROM {b}') for b in BANG])
    kt('không gửi gì vào chat, không có tin loại khác', m.crm("SELECT COUNT(*) FROM tb_tin WHERE loai<>'tro_ly'")[0][0] == 0)
    lai()
    buoc('loi', 'Bổ sung: https://vi.du/bao-cao')
    kt('đã bình luận bổ sung sau khi gửi duyệt thì không nhắc thiếu nữa', 'chờ duyệt' not in {t[0]: t for t in soi()}[A][2])
    lai()
    buoc('gui', 'ok')
    kt('gửi duyệt lại mà vẫn thiếu thì nhắc', 'chờ duyệt' in {t[0]: t for t in soi()}[A][2])

    # Không lặp chuông vừa nhắc
    lai(True)
    bat(cty=False, thu=[]); bat(thu=[A, B])
    v1, v2 = viec(1, '2026-12-20'), viec(1, '2026-12-20')
    chuong(f'muc-tieu?tab=toi&viec={v1}', 30)
    kt('việc vừa nhắc thì bỏ, việc còn lại vẫn nhắc', [t[3] for t in soi()] == [f'muc-tieu?tab=toi&viec={v2}'], tin())
    lai()
    chuong(f'muc-tieu?tab=toi&viec={v1}', 30); chuong(f'muc-tieu?tab=toi&viec={v2}', 119)
    kt('mọi việc vừa nhắc thì không có tin', soi() == [])
    lai()
    chuong(f'muc-tieu?tab=toi&viec={v1}', 125); chuong(f'muc-tieu?tab=toi&viec={v2}', 30, B); chuong(f'muc-tieu?tab=toi&viec={v2}1', 5); chuong('muc-tieu?tab=toi', 5)
    kt('chuông quá 2 giờ, của người khác, của việc khác, tin gộp buổi sáng thì không tính', soi()[0][1] == 'Bạn có 2 việc cần xem lại', tin())
    lai()
    chuong(f'muc-tieu?tab=toi&viec={v1}', 300)
    m.crm('UPDATE tb_tin SET luc=?', nen.bay_gio())
    kt('tin cũ vừa được nhắc lại cũng tính', [t[3] for t in soi()] == [f'muc-tieu?tab=toi&viec={v2}'])
    lai(True)
    c1, c2, c3 = chat(NGAY + 'T09:00'), chat(NGAY + 'T17:00'), chat(NGAY + 'T17:30')
    m.crm('INSERT INTO tc_tv(phong_id,tk_id,vao,stt) VALUES(77,?,?,1)', B, 'x')
    m.crm('INSERT INTO tc_viec(tin_id,tk_id,boi,han) VALUES(?,?,?,?)', c1, B, TN, NGAY + 'T09:00')
    chuong(f'chat-nb?p=77&tin={c1}', 10); chuong(f'chat-nb?p=77&tin={c2}', 10)
    ds = {t[0]: t[2].split('\n')[0] for t in soi()}
    kt('việc trong chat vừa nhắc cũng bỏ, chỉ với đúng người đã được nhắc', ds == {A: '1 việc trong chat tới hạn trong hôm nay', B: '1 việc trong chat đã quá giờ hạn'}, ds)
    lai(True)
    viec(1, '2026-12-20')
    thong_bao.cai_dat_ht.dat('luat', {'tro_ly': {'bat': False}})
    kt('Chủ hệ thống tắt loại tin này thì không gửi', soi() == [])
