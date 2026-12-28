"""Nhóm chat của dự án: tc_phong.da là mã dự án. Chỉ người đang ở dự án đó (và Chủ hệ thống) vào được nhóm; bị rút khỏi dự án là ra khỏi nhóm ngay.
Việc đưa ra do cơ sở dữ liệu tự làm (hai trigger dưới đây) nên không nơi nào đổi thành viên dự án mà quên được."""
from . import nen
from .nen import Loi, chuoi, rows

_RUT = """
  UPDATE tc_dem SET n=n+1;
  UPDATE tc_tv SET ra=strftime('%Y-%m-%d %H:%M:%S','now','localtime'),truong=0,ghim=0,stt=(SELECT n FROM tc_dem) WHERE tk_id=OLD.tai_khoan_id AND ra=''
    AND phong_id IN(SELECT p.id FROM tc_phong p JOIN du_an d ON d.ma=p.da WHERE d.id=OLD.du_an_id)
    AND NOT EXISTS(SELECT 1 FROM tai_khoan k WHERE k.id=OLD.tai_khoan_id AND k.vai_he_thong='chu');
  UPDATE tc_tv SET truong=1,stt=(SELECT n FROM tc_dem) WHERE ra='' AND phong_id IN(SELECT p.id FROM tc_phong p JOIN du_an d ON d.ma=p.da WHERE d.id=OLD.du_an_id)
    AND NOT EXISTS(SELECT 1 FROM tc_tv b WHERE b.phong_id=tc_tv.phong_id AND b.ra='' AND b.truong=1)
    AND tk_id=(SELECT b.tk_id FROM tc_tv b WHERE b.phong_id=tc_tv.phong_id AND b.ra='' ORDER BY b.vao,b.tk_id LIMIT 1);
END"""


def khoi_tao(d):
    d.execute('DROP TRIGGER IF EXISTS tc_rut_sua')
    d.execute('DROP TRIGGER IF EXISTS tc_rut_xoa')
    d.execute('CREATE TRIGGER tc_rut_sua AFTER UPDATE OF mo ON thanh_vien WHEN NEW.mo<=0 AND OLD.mo>0 BEGIN' + _RUT)
    d.execute('CREATE TRIGGER tc_rut_xoa AFTER DELETE ON thanh_vien BEGIN' + _RUT)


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


def ai_o_dau(user):
    """{mã dự án: [tài khoản]}, chỉ các dự án của chính người hỏi, để màn chọn người lọc sẵn."""
    return {d['ma']: sorted(_trong(d['ma'])) for d in chon_duoc(user)}
