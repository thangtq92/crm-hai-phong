"""Tình trạng việc đã nhắc người phụ trách: điểm việc trong nhóm, chuông quá giờ, ngày nghỉ. Chủ dự án yêu cầu 02/01/2027. Giao ở nv_ai_giao.py."""
import datetime as dt
import hashlib

from . import nen, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_phong as PH, nv_ai_phu_trach as PT, nv_ai_tin as TN, thong_bao
from .nen import bay_gio, ghi, hom_nay, rows

HAN_NHAN = 120  # phút giờ làm của người được giao: quá chừng này chưa nhận thì báo Chủ hệ thống
GIUA = ('13:30', '15:30')
DONG, MOI_DONG = 5, 3  # dự án kể trong một tin điểm việc, việc kể tên ở mỗi dự án


def ngay_nghi():
    """Hôm nay cả công ty không có ca: ngày lễ, hoặc thứ mà ca đầu tiên không có giờ làm. Chưa khai ca nào thì chỉ Chủ nhật."""
    from . import ns_nen as N, viec_phan_hoi
    nay, ca = hom_nay(), N.lich_ca()
    le = {r[0] for r in N.db().execute('SELECT ngay FROM ngay_le WHERE ngay=?', (nay,))}
    return not viec_phan_hoi._buoi(None, nay, ca, [], le) if ca else nay in le or dt.date.fromisoformat(nay).isoweekday() == 7


def han(ids):
    """{người: quá giờ này là chậm}, tính theo ca làm của từng người. Không rõ ca thì tính giờ đồng hồ."""
    from . import viec_phan_hoi
    nay = dt.datetime.now().replace(microsecond=0)
    return {i: (nay + dt.timedelta(minutes=HAN_NHAN)).isoformat() for i in ids} | viec_phan_hoi.tinh_han(ids, nay, HAN_NHAN)


def nguoi_bao():
    """Ai nhận chuông khi việc chưa ai nhận hoặc bị trả lại: chủ dự án, chưa rõ là ai thì mọi Chủ hệ thống."""
    from . import nv_ai_nhom as N
    chu = N.chu_du_an(nen.db())
    return [chu] if chu else thong_bao.vai('chu')


def bao_cham(doi=''):
    """Quá giờ mà chưa ai nhận: báo Chủ hệ thống đúng một lần cho mỗi lần giao (cột lan), các việc quá giờ cùng lúc chung một chuông.
    doi trống: gộp cả bốn đội. Chuông có khóa theo đúng các lần giao đó nên máy tắt giữa chừng cũng không báo đôi."""
    d = nen.db()
    ds = rows(d.execute("SELECT * FROM ai_ca WHERE doi<>'yc' AND (?='' OR doi=?) AND tt='lam' AND nhe=0 AND nguoi IS NOT NULL AND nhan='' AND ly='' AND bao='' AND han<>'' AND han<=? ORDER BY id LIMIT 100", (doi, doi, bay_gio())))
    if not ds:
        return
    b = TN.boi(d, 0, {v['nguoi'] for v in ds})._replace(mo=None)
    dau, v = f'Quá {HAN_NHAN // 60} giờ làm việc chưa ai nhận', ds[0]
    if len(ds) == 1:
        tieu, nd = f'{dau}: {TN.cau(v, b)}', f"Đã giao cho {b.ten[v['nguoi']]}, {TN.ten_ai(CA.TRUONG[v['doi']])} (AI) nhắc trong nhóm {PT.TEN[v['doi']]}."
    else:
        tieu = f'{dau} {len(ds)} việc'
        nd = '. '.join(f"{TN.cau(i, b, 110)}, giao {b.ten[i['nguoi']]}" for i in ds[:DONG]) + (f'. Và {len(ds) - DONG} việc nữa.' if len(ds) > DONG else '.')
    khoa = hashlib.sha256(','.join(f"{i['id']}.{i['lan']}" for i in ds).encode()).hexdigest()[:24]
    thong_bao.bao('viec_cham', nguoi_bao(), tieu, nd, TN.CHON_NGUOI, 'Xem người phụ trách', 'Đội AI', khoa=f'ai-ca:{khoa}')
    with ghi() as d:
        d.executemany('UPDATE ai_ca SET bao=? WHERE id=? AND lan=?', [(bay_gio(), i['id'], i['lan']) for i in ds])


def tinh_trang(d, doi, pid, ma=''):
    """([(dự án, None là phải che, việc đã nhận)], [(dự án, việc chưa ai nhận)], số chỗ hết kẹt hôm nay). ma: chỉ những việc agent này gợi ý."""
    them, a = ' AND ma=?' if ma else '', (doi, *([ma] if ma else []))
    ds = rows(d.execute(f'SELECT * FROM ai_ca WHERE doi=? AND {TN.MO_VIEC}{them} ORDER BY id', a))
    b, nhan, chua = TN.boi(d, pid, {v['nguoi'] for v in ds}), [], []
    for v in ds:
        ten, viec = None if TN.kin(v, b) else TN.ten_da(v, b), TN.cau(v, b, 110, False)
        if v['nguoi'] and v['nhan']:
            nhan.append((ten, f"{viec}, {b.ten[v['nguoi']]} nhận"))
        else:  # đã từ chối hoặc trả lại thì không còn là việc đang giao cho người đó
            chua.append((ten, viec + (', chưa có người phụ trách' if not v['nguoi'] else ', chưa ai nhận' if v['ly'] else f", giao {b.ten[v['nguoi']]}")))
    return nhan, chua, d.execute(f"SELECT COUNT(*) FROM ai_ca WHERE doi=? AND tt='xong' AND nhe=0 AND xong>=?{them}", (doi, hom_nay(), *a[1:])).fetchone()[0]


def _gom(ds):
    """Mỗi dự án một dòng, tên dự án chỉ viết một lần. Dự án phải che (tên là None) thì chỉ đếm."""
    theo, khac = {}, sum(da is None for da, _ in ds)
    for da, viec in ((da, viec) for da, viec in ds if da is not None):
        theo.setdefault(da, []).append(viec)
    dong = [f"- {da + ': ' if da else ''}{'; '.join(v[:MOI_DONG])}" + (f'; và {len(v) - MOI_DONG} việc nữa' if len(v) > MOI_DONG else '') for da, v in theo.items()]
    con = sum(len(v) for v in list(theo.values())[DONG:])
    return dong[:DONG] + ([f'- và {con} việc ở {len(theo) - DONG} dự án nữa'] if con else []) + ([f'- {khac} việc ở dự án khác'] if khac else [])


def ke(nhan, chua, het):
    """Ba phần thành các dòng, phần nào không có thì bỏ."""
    return ([f'Đã nhận {len(nhan)} việc:', *_gom(nhan)] if nhan else []) + ([f'Chưa ai nhận {len(chua)} việc:', *_gom(chua)] if chua else []) + ([f'Hôm nay hết kẹt {het} chỗ.'] if het else [])


def diem_viec():
    """Sáng và cuối ngày cho ba đội mới (đội Công nghệ có nv_ai_nhom.dau_ngay, nv_ai_chat.tong_ket); giữa ngày cho cả bốn. Không có chỗ nào kẹt, hôm nay chưa chỗ nào hết kẹt thì không nhắn."""
    from . import nv_ai_nhom as N, trao_doi as T
    luc, nay = bay_gio()[11:16], hom_nay()
    for khoa, tu, den, tua, cac in (('sang', *N.SANG, 'Việc ngày', PH.TEN), ('giua', *GIUA, 'Điểm việc giữa ngày', CA.TRUONG), ('toi', CHAT.TONG_KET, '24:00', 'Tổng kết ngày', PH.TEN)):
        for doi in cac if tu <= luc < den else ():
            if not (pid := PH.nhom(nen.db(), doi)):
                continue
            with ghi() as d:
                dong = ke(*tinh_trang(d, doi, pid))
                if not dong or not CHAT.mot_lan(d, f'ai_{khoa}_{doi}', nay):
                    continue
                PH.noi(d, pid, CA.TRUONG[doi], '\n'.join([f'{tua} {nay[8:10]}/{nay[5:7]}', *dong]))
            T.danh_thuc(T.nguoi_trong(pid))
