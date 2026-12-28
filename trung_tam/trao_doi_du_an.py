"""Nhóm chat của dự án: tc_phong.da là mã dự án. Chỉ người đang ở dự án đó (và Chủ hệ thống) vào được nhóm; bị rút khỏi dự án là ra khỏi nhóm ngay.
Việc đưa ra do cơ sở dữ liệu tự làm (các trigger dưới đây) nên không nơi nào đổi thành viên dự án mà quên được."""
import re

from . import nen
from .nen import Loi, chuoi, rows

# Nhóm (điều kiện {}) không còn trưởng nhóm nào dùng được CRM: người còn hoạt động vào sớm nhất lên thay
_THAY = """
  UPDATE tc_tv SET truong=1,stt=(SELECT n FROM tc_dem) WHERE ra='' AND phong_id IN({})
    AND NOT EXISTS(SELECT 1 FROM tc_tv b JOIN tai_khoan k ON k.id=b.tk_id AND k.hoat_dong=1 WHERE b.phong_id=tc_tv.phong_id AND b.ra='' AND b.truong=1)
    AND tk_id=(SELECT b.tk_id FROM tc_tv b JOIN tai_khoan k ON k.id=b.tk_id WHERE b.phong_id=tc_tv.phong_id AND b.ra='' ORDER BY k.hoat_dong DESC,b.vao,b.tk_id LIMIT 1);"""
_RA = """
  UPDATE tc_dem SET n=n+1;
  UPDATE tc_tv SET ra=strftime('%Y-%m-%dT%H:%M:%S','now','localtime'),truong=0,ghim=0,stt=(SELECT n FROM tc_dem) WHERE ra='' AND tk_id=OLD.{}"""
_NHOM = 'SELECT p.id FROM tc_phong p JOIN du_an d ON d.ma=p.da WHERE d.id=OLD.du_an_id'
_RUT = _RA.format('tai_khoan_id') + f""" AND phong_id IN({_NHOM})
    AND NOT EXISTS(SELECT 1 FROM tai_khoan k WHERE k.id=OLD.tai_khoan_id AND k.vai_he_thong='chu');""" + _THAY.format(_NHOM) + '\nEND'
_CUA = "SELECT p.id FROM tc_phong p JOIN tc_tv c ON c.phong_id=p.id AND c.tk_id=OLD.id WHERE p.kieu='nhom'"
# Thôi làm Chủ hệ thống: ra khỏi nhóm của mọi dự án mình không ở
_HA = _RA.format('id') + """ AND phong_id IN(SELECT p.id FROM tc_phong p WHERE p.da<>'' AND NOT EXISTS(SELECT 1 FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE d.ma=p.da AND v.tai_khoan_id=OLD.id AND v.mo>0));""" + _THAY.format(_CUA + " AND p.da<>''") + '\nEND'
_KHOA = '\n  UPDATE tc_dem SET n=n+1;' + _THAY.format(_CUA + " AND c.ra='' AND p.an=0") + '\nEND'
_TU = {'tc_rut_sua': 'AFTER UPDATE OF mo ON thanh_vien WHEN NEW.mo<=0 AND OLD.mo>0 BEGIN' + _RUT, 'tc_rut_xoa': 'AFTER DELETE ON thanh_vien BEGIN' + _RUT,
       'tc_ha_chu': "AFTER UPDATE OF vai_he_thong ON tai_khoan WHEN OLD.vai_he_thong='chu' AND NEW.vai_he_thong IS NOT 'chu' BEGIN" + _HA,
       'tc_khoa_tk': 'AFTER UPDATE OF hoat_dong ON tai_khoan WHEN NEW.hoat_dong=0 AND OLD.hoat_dong<>0 BEGIN' + _KHOA}


def khoi_tao(d):
    for ten_, than in _TU.items():
        d.execute(f'DROP TRIGGER IF EXISTS {ten_}')
        d.execute(f'CREATE TRIGGER {ten_} {than}')
    d.execute(_THAY.format("SELECT id FROM tc_phong WHERE kieu='nhom' AND an=0"))  # nhóm có trưởng nhóm bị khóa từ bản trước


def con_truong(d, pid):
    """Nhóm còn trưởng nhóm đang dùng CRM hay không."""
    return bool(d.execute("SELECT 1 FROM tc_tv v JOIN tai_khoan k ON k.id=v.tk_id AND k.hoat_dong=1 WHERE v.phong_id=? AND v.ra='' AND v.truong=1", (pid,)).fetchone())


def cua(d, pid):
    return d.execute('SELECT da FROM tc_phong WHERE id=?', (pid,)).fetchone()[0]


def chuyen_duoc(p, ng, noi):
    """Tin của nhóm dự án chỉ chuyển được cho người trong dự án. ng: người nhận, noi: các phòng nhận."""
    from .trao_doi import nguoi_trong
    da = cua(nen.db(), p['id'])
    if da and ngoai(da, {*ng, *(i for n in noi for i in nguoi_trong(n['id']))}):
        raise Loi(f'Tin của nhóm dự án {ten(da)} chỉ chuyển được cho người trong dự án', 403)


def ten(ma):
    r = ma and nen.db().execute('SELECT ten FROM du_an WHERE ma=?', (ma,)).fetchone()
    return r[0] if r else ''


def _trong(ma):
    """Mã tài khoản được vào nhóm của dự án này."""
    return {r[0] for r in nen.db().execute("""SELECT v.tai_khoan_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE d.ma=? AND v.mo>0
        UNION SELECT id FROM tai_khoan WHERE vai_he_thong='chu'""", (ma,))}


def ngoai(ma, ai):
    return sorted(set(ai) - _trong(ma)) if ma else []


def kiem(ma, ai):
    if n := ngoai(ma, ai):
        t = [r[0] for r in nen.db().execute(f"SELECT ten FROM tai_khoan WHERE id IN({','.join('?' * len(n[:5]))})", n[:5])]
        raise Loi(f"{', '.join(t)}{f' và {len(n) - 5} người nữa' if len(n) > 5 else ''} không ở dự án {ten(ma)}. Thêm họ vào dự án trước, hoặc bỏ khỏi danh sách")


def dung(user, ma, ai):
    """Mã dự án hợp lệ cho nhóm: người đặt phải ở dự án đó, mọi người trong ai cũng vậy. Trống là nhóm chung."""
    ma = chuoi(ma, 40)
    if ma and ma not in {d['ma'] for d in chon_duoc(user)}:
        raise Loi('Bạn không ở dự án này', 403)
    kiem(ma, ai)
    return ma


def chon_duoc(user):
    """Dự án người này gắn được vào nhóm chat."""
    return rows(nen.db().execute("""SELECT d.ma,d.ten FROM du_an d WHERE d.bat=1 AND (? OR EXISTS(SELECT 1 FROM thanh_vien v WHERE v.du_an_id=d.id AND v.tai_khoan_id=? AND v.mo>0)) ORDER BY d.thu_tu,d.id""",
                                 (user['vai_he_thong'] == 'chu', user['id'])))


def nhac_toi(ten_nhom, da):
    """Mã các dự án mà tên một nhóm chung nhắc tới. da: [(mã, tên)]. Nhóm như vậy không hiện khi mở Chat ở dự án khác, dù trưởng nhóm chưa gắn dự án."""
    from .trao_doi import bo_dau
    t = f" {re.sub(r'[^a-z0-9]+', ' ', bo_dau(ten_nhom))} "
    return [ma for ma, ten_ in da if any(len(k) > 2 and f' {k} ' in t for k in {ma.replace('-', ' ').lower(), re.sub(r'[^a-z0-9]+', ' ', bo_dau(ten_)).strip()})]


def du_an_ten():
    return [tuple(r) for r in nen.db().execute('SELECT ma,ten FROM du_an')]


def o_ngoai(uid, ma):
    """Nhóm của tôi nhưng không thuộc dự án ma đang mở: các danh sách trong dự án đó bỏ qua. Trống là đang ở Trung tâm, không bỏ gì. Chỉ để lọc bớt, quyền đọc vẫn do trong_phong xét."""
    ma = chuoi(ma, 40)
    if not ma:
        return []
    ds, da = nen.db().execute("SELECT p.id,p.ten,p.da FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.tk_id=? AND v.ra='' WHERE p.kieu='nhom' AND p.an=0", (uid,)).fetchall(), du_an_ten()
    return [i for i, t, d in ds if ma not in ([d] if d else nhac_toi(t, da) or [ma])]


def ai_o_dau(user):
    """{mã dự án: [tài khoản]}, chỉ các dự án của chính người hỏi và của nhóm họ đang ở (kể cả dự án đang tắt), để màn chọn người lọc sẵn."""
    cua_nhom = {r[0] for r in nen.db().execute("SELECT DISTINCT p.da FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.tk_id=? AND v.ra='' WHERE p.da<>'' AND p.an=0", (user['id'],))}
    return {ma: sorted(_trong(ma)) for ma in {d['ma'] for d in chon_duoc(user)} | cua_nhom}
