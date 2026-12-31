"""API Kinh doanh và Khách 360 của Vinalift, chỉ dùng nội bộ, không ra cổng đối tác. Luật ở kd_giao.py, kd_co_hoi.py, kd_khach.py, kd_phieu.py, kd_bang_chung.py; câu đọc ở kd_doc.py, kd_360.py, kd_phan_tich.py."""
import da.kd_360 as T
import da.kd_bang_chung as B
import da.kd_chung as K
import da.kd_co_hoi as H
import da.kd_doc as D
import da.kd_giao as G
import da.kd_khach as N
import da.kd_phan_tich as P
import da.kd_phieu as Q
from crm import dv_abm as A, dv_abm_cham as C, dv_mkt as M
from crm.core import route

MAN = 'kinh-doanh'


def _doc(duong, ham):
    route('GET', '/api/dv/kd' + duong, quyen=MAN)(ham)


def _ghi(duong, ham, mot_lan=''):
    """mot_lan: tên việc thêm mới, gửi lại cùng ma_gui thì trả kết quả cũ, không ghi lần hai."""
    route('POST', '/api/dv/kd' + duong, quyen=MAN)((lambda x: M.mot_lan(x, 'vl_' + mot_lan, lambda: {'id': ham(x, x.body)})) if mot_lan else lambda x: ham(x, x.body))


def khai(x):
    """Danh mục cho màn."""
    return dict(buoc=K.BUOC, giao=K.GIAO, tra=K.TRA, kieu_mua=K.KIEU_MUA, ly_do=K.LY_DO, incoterms=K.INCOTERMS, tien_te=K.TIEN_TE, bg=K.BG, yc=K.YC, hoi=[dict(ma=k, ten=t, goi=g) for k, (t, g) in K.HOI.items()], muc=K.MUC, ngay_nhan=K.NGAY_NHAN,
                nuoc={k: dict(ten=t, mui=m, tien=c, ngon=n, nghi=w) for k, (t, m, c, n, w) in K.NUOC.items()}, gd=A.GD, hang=A.HANG, avl=A.AVL, vai=C.VAI, qh=C.QH, kenh=C.KENH, phan_hoi=C.PHAN_HOI, phieu=Q.cho_man(), bc=dict(loai=B.LOAI, quyen=B.QUYEN, tt=B.TT),
                quyen=dict(ql=K.la_ql(x), tien=x.co('kd_tien'), het=K.thay_het(x), ghi=x.co('ghi')))


def khach_chon(x):
    """Khách người này được mở cơ hội, để chọn trong ô."""
    dk, a = K.pv_khach(x)
    return {'ds': [dict(id=i, ten=t) for i, t in x.db.execute(f'SELECT k.id,k.ten FROM dv_abm k WHERE {dk} ORDER BY k.ten LIMIT 1000', a)]}


for d, h in (('/khai', khai), ('/luong', D.luong), ('/giao', G.ds), ('/ch', D.ds), ('/ch/bang', D.bang), ('/ch/mot', D.mot), ('/khach', T.ds), ('/khach/mot', T.mot), ('/khach/chon', khach_chon), ('/phan-tich', P.xem), ('/bc', B.ds)):
    _doc(d, h)
for d, h, lan in (('/giao', G.giao, 'giao'), ('/ch', H.luu, 'ch'), ('/bg', H.bao_gia, 'bg'), ('/yc', H.yeu_cau, 'yc'), ('/khach', N.them, 'khach'), ('/tb', N.thiet_bi, 'tb'), ('/cham', N.cham, 'cham'), ('/nguoi', N.nguoi, 'nguoi'), ('/bc', B.luu, 'bc')):
    _ghi(d, h, lan)
for d, h in (('/giao/tra-loi', G.tra_loi), ('/ch/buoc', H.doi_buoc), ('/ch/danh-gia', lambda x, b: {'diem': H.danh_gia(x, b)}), ('/ch/bo', H.bo), ('/ch/loi', lambda x, b: M.loi_ghi(x, 'vl_ch', K.lay_ch(x, b.get('id'))['id'])),
             ('/bg/buoc', H.buoc_bg), ('/yc/buoc', H.buoc_yc), ('/khach/ho-so', lambda x, b: {'updated': N.ho_so(x, b)}), ('/tb/bo', N.bo_thiet_bi), ('/pts', Q.luu), ('/bc/dat', B.dat), ('/bc/bo', B.bo)):
    _ghi(d, h)
