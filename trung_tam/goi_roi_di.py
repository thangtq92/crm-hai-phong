"""Gói dữ liệu khi công ty rời đi: chủ công ty bấm một nút, gõ lại mật khẩu, nhận một tệp .zip gồm bảng Excel của từng dự án và bảng việc được giao. Hết hạn gói vẫn dùng được.
Mỗi dự án do một tiến trình riêng đọc và ghi (loi/goi_ra.py): chỉ đọc kho nên không giữ khóa ghi, ghi dần ra đĩa nên không chiếm RAM của Trung tâm. Không đổi, không xóa dữ liệu nào.
Tệp nằm ở thư mục tạm chỉ máy chủ đọc được, chỉ đúng người và đúng phiên đã gõ mật khẩu tải được, tự xóa sau GIU giây hoặc khi Trung tâm mở lại."""
import datetime as dt
import glob
import hashlib
import json
import logging
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import zipfile
from contextlib import closing

from . import bat_thuong, du_an, len_ban, nen, thong_bao, uu_tien
from .nen import Loi, nhat_ky, route
from .noi import nap_loi

xlsx_ghi = nap_loi('xlsx_ghi', 'xlsx_ghi.py')
BI_CHAN = 'Bị chặn tải trọn dữ liệu'
VIEC = 'Tải trọn dữ liệu'  # tên việc trong nhật ký, cũng là chỗ đếm số lần trong ngày
GIU, MOI_NGAY, MOI_GOI, CHO = 3600, 5, 5, 1800  # giây giữ tệp; số gói mỗi 24 giờ; số lần tải một gói; giây tối đa cho một dự án
CHUA = 200 * 2**20  # byte đĩa phải còn lại sau khi tạo
THU_MUC = os.path.join(nen.DU_LIEU, 'trung-tam')
TT_VIEC = ('Chờ nhận', 'Đang làm', 'Chờ duyệt', 'Đã xong')
COT_VIEC = [('Mã việc', 'ma'), ('Việc', 'chu'), ('Mô tả', 'chu'), ('Người phụ trách', 'chu'), ('Người giao', 'chu'), ('Hạn', 'ngay'), ('Trạng thái', 'chu'), ('Xong khi', 'chu'), ('Thuộc kết quả', 'chu'), ('Ưu tiên', 'chu'), ('Việc cha', 'ma'), ('Giao lúc', 'gio'), ('Xong lúc', 'gio')]
SQL_VIEC = """SELECT v.id,v.ten,v.mo_ta,a.ten,g.ten,v.han,v.tt,v.xong_khi,k.ten,v.uu,v.cha_id,v.tao,v.xong_luc FROM giao_viec v LEFT JOIN tai_khoan a ON a.id=v.ai LEFT JOIN tai_khoan g ON g.id=v.giao LEFT JOIN ket_qua k ON k.id=v.kq_id
    WHERE v.bo=0 ORDER BY v.id"""
_khoa, _goi = threading.Lock(), None  # gói đang làm hoặc vừa xong, cả công ty mỗi lúc một gói


class TepDia(nen.Tep):
    """Tệp nằm trên đĩa: may_chu gửi từng khúc, không đọc hết vào RAM."""
    def __init__(self, name, mime, duong):
        super().__init__(name, mime, b'')
        self.duong = duong


def _don():
    for t in glob.glob(os.path.join(THU_MUC, 'tam-goi-*')):
        shutil.rmtree(t, ignore_errors=True)


def khoi_tao():
    _don()  # sót lại từ lần chạy trước


def _kho(ma):
    return os.path.join(nen.DU_LIEU, ma, 'crm.db')


def _dau_phien(x):
    return hashlib.sha256(x.tk.encode()).hexdigest()


def _chi_chu(x):
    """Chỉ chủ công ty. Người khác thử thì từ chối và để lại dấu, mỗi người mỗi ngày một dòng."""
    if x.user['vai_he_thong'] == 'chu':
        return
    if not x.db.execute('SELECT 1 FROM nhat_ky WHERE viec=? AND tai_khoan_id=? AND luc>=? LIMIT 1', (BI_CHAN, x.user['id'], nen.hom_nay())).fetchone():
        nhat_ky(x.user['id'], BI_CHAN, f'Không phải chủ công ty, từ máy {x.ip}')
    raise Loi('Chỉ chủ công ty tải được trọn dữ liệu. Cần số liệu thì nhờ chủ công ty', 403)


def _cua(x):
    """Gói người này được tải: đúng người, đúng phiên vừa gõ mật khẩu. Phiên khác của cùng tài khoản cũng phải gõ lại."""
    g = _goi
    return g if g and g['ai'] == x.user['id'] and g['phien'] == _dau_phien(x) else None


def _con_luot(d):
    return MOI_NGAY - d.execute('SELECT COUNT(*) FROM nhat_ky WHERE viec=? AND luc>?', (VIEC, nen.lui_ngay(1))).fetchone()[0]


def tinh_trang(x):
    g, kq = _cua(x), {'con_luot': max(0, _con_luot(x.db)), 'moi_ngay': MOI_NGAY, 'phut': GIU // 60, 'dang': bool(_goi and _goi['dang'])}
    if not g:
        return kq | {'goi': None}
    return kq | {'goi': {k: g[k] for k in ('dang', 'luc', 'het', 'loi', 'bang', 'thieu', 'byte', 'ma')} | {'con_tai': MOI_GOI - g['tai']}}


@route('GET', '/tt/api/roi-di', vai=('chu',))
def xem(x):
    """-> {con_luot, moi_ngay, phut, dang, goi: null | {dang, luc, het, loi, bang [{noi, trang [[tên, số dòng]]}], thieu [tên dự án], byte, ma, con_tai}}. goi chỉ có ở đúng phiên đã gõ mật khẩu."""
    return tinh_trang(x)


@route('POST', '/tt/api/roi-di/tao', vai=tuple(nen.VAI))  # mọi vai vào tới đây để _chi_chu từ chối và ghi nhật ký
def tao(x):
    """{mat_khau} -> như GET. Bắt đầu tạo gói ở nền; màn hỏi lại GET tới khi xong."""
    _chi_chu(x)
    len_ban.can_mk(x)
    bat_dau(x)
    return tinh_trang(x)


@route('GET', '/tt/api/roi-di/tai', vai=tuple(nen.VAI))  # mọi vai vào tới đây để _chi_chu từ chối và ghi nhật ký
def tai(x):
    """?ma= mã gói lấy ở GET. Trả tệp .zip."""
    _chi_chu(x)
    g = _cua(x)
    with _khoa:
        if not g or g['dang'] or not g['tep'] or x.q.get('ma') != g['ma'] or not os.path.isfile(g['tep']):
            raise Loi('Gói này không còn. Tạo gói mới rồi tải', 404)
        if g['tai'] >= MOI_GOI:
            raise Loi(f'Gói này đã tải {MOI_GOI} lần. Tạo gói mới nếu vẫn cần', 429)
        g['tai'] += 1
    nhat_ky(x.user['id'], 'Tải tệp dữ liệu về máy', f"Lần {g['tai']}, từ máy {x.ip}")
    bat_thuong.xuat(x.user['id'], sum(n for b in g['bang'] for _, n in b['trang']))
    return TepDia(f"du-lieu-{g['luc'][:10]}.zip", 'application/zip', g['tep'])


# ---------- Tạo gói ----------
def bat_dau(x):
    global _goi
    ds = [(r['ma'], r['ten']) for r in x.db.execute('SELECT ma,ten FROM du_an ORDER BY thu_tu,id') if os.path.isfile(_kho(r['ma']))]
    can = sum(os.path.getsize(_kho(ma)) for ma, _ in ds)
    with _khoa:
        if _goi and _goi['dang']:
            raise Loi('Đang tạo một gói, chờ xong rồi bấm lại', 409)
        if _con_luot(x.db) <= 0:
            raise Loi(f'Trong 24 giờ chỉ tạo được {MOI_NGAY} gói và đã dùng hết. Hãy thử lại sau', 429)
        if shutil.disk_usage(THU_MUC).free < 2 * can + CHUA:
            raise Loi('Máy chủ không đủ chỗ trống để tạo gói. Báo đơn vị cung cấp phần mềm', 507)
        _don()  # gói trước, của ai cũng vậy, không để hai bản dữ liệu nằm trên đĩa
        nhat_ky(x.user['id'], VIEC, f'Tạo gói {len(ds)} dự án, từ máy {x.ip}')
        _goi = g = {'ai': x.user['id'], 'phien': _dau_phien(x), 'dang': True, 'luc': nen.bay_gio(), 'het': '', 'loi': '', 'bang': [], 'thieu': [], 'byte': 0, 'tai': 0, 'tep': '', 'ma': os.urandom(12).hex()}
    thong_bao.bao('he_thong', thong_bao.vai('chu'), 'Trọn dữ liệu công ty đang được tải', f"{x.user['ten']} vừa tạo gói dữ liệu để tải về. Không phải người của mình làm thì đăng xuất máy đó và đổi mật khẩu ngay.",
                  'cai-dat-ht?muc=bm', 'Xem máy đang vào', 'Bảo mật')
    threading.Thread(target=_lam, args=(g, ds, x.user['ten']), daemon=True, name='goi-roi-di').start()


def _lam(g, ds, nguoi):
    thu = None
    try:
        thu = tempfile.mkdtemp(prefix='tam-goi-', dir=THU_MUC)  # quyền 0700
        tep = _dong_goi(g, ds, nguoi, thu)
        g |= {'byte': os.path.getsize(tep), 'tep': tep, 'het': (dt.datetime.now() + dt.timedelta(seconds=GIU)).isoformat(timespec='seconds')}
    except Exception:  # noqa: BLE001 - chi tiết vào sổ lỗi, người dùng chỉ thấy câu dễ hiểu
        logging.exception('Tạo gói dữ liệu rời đi')
        g['loi'] = 'Chưa tạo được gói dữ liệu. Dữ liệu không bị ảnh hưởng, hãy thử lại'
        if thu:
            shutil.rmtree(thu, ignore_errors=True)
    finally:
        g['dang'] = False
    if g['tep']:
        nen.nghi(GIU)
        g['tep'] = ''
        shutil.rmtree(thu, ignore_errors=True)


def _dong_goi(g, ds, nguoi, thu):
    """Từng dự án một, xong tệp nào bỏ vào .zip rồi xóa tệp đó. Dự án đọc không được thì vẫn giao phần còn lại và nói rõ thiếu dự án nào."""
    ra, luc = os.path.join(thu, 'goi.zip.tam'), f"{dt.datetime.fromisoformat(g['luc']):%H:%M ngày %d/%m/%Y}"
    with zipfile.ZipFile(ra, 'w', zipfile.ZIP_STORED) as z:  # .xlsx đã nén sẵn
        def bo_vao(ten, noi, lam):
            f = os.path.join(thu, 'bang.xlsx.tam')
            try:
                trang = lam(f)
                z.write(f, ten)
                g['bang'].append({'noi': noi, 'trang': trang})
            except (RuntimeError, OSError, ValueError, KeyError, sqlite3.Error, subprocess.SubprocessError) as e:
                logging.warning('Gói dữ liệu: %s đọc không được: %s', ten, e)
                g['thieu'].append(noi)
            finally:
                if os.path.exists(f):
                    os.remove(f)
        for ma, ten in ds:
            bo_vao(f'{ma}.xlsx', ten, lambda f, ma=ma: _mot_du_an(ma, f, nguoi, luc))
        bo_vao('viec-duoc-giao.xlsx', 'Việc được giao ở Trung tâm', _viec)
        if g['thieu']:
            z.writestr('DU-LIEU-CON-THIEU.txt', '\ufeffGói này chưa có dữ liệu của: ' + ', '.join(g['thieu']) + '.\r\nHãy báo đơn vị cung cấp phần mềm rồi tải lại.\r\n')
    if not g['bang']:
        raise RuntimeError('không đọc được nơi nào')
    return ra


def _mot_du_an(ma, f, nguoi, luc):
    mt = {k: v for k, v in os.environ.items() if not k.startswith('CRM_')} | {'CRM_DU_AN': os.path.join(nen.DU_AN, ma), 'CRM_DB': _kho(ma)}
    p = subprocess.Popen([*du_an._TAT_THEO, sys.executable, '-X', 'utf8', '-B', os.path.join(nen.LOI, 'goi_ra.py')], cwd=nen.LOI, env=mt, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **uu_tien.MO)
    du_an.tat_theo(p)
    try:
        ra, hong = p.communicate(json.dumps({'ra': f, 'nguoi': nguoi, 'luc': luc}).encode(), timeout=CHO)
    finally:
        if p.poll() is None:
            p.kill()
            p.communicate()
    if p.returncode:
        raise RuntimeError(hong.decode('utf-8', 'replace').strip()[-300:])
    return json.loads(ra)['bang']


def _viec(f):
    """Việc được giao ở Trung tâm, đúng số việc Chủ thấy ở màn Giao việc."""
    def doi(r):
        r = list(r)
        r[6], r[9] = TT_VIEC[r[6]], 'Có' if r[9] else ''
        return r
    with closing(sqlite3.connect(nen.DB_PATH, timeout=30)) as d:
        d.execute('PRAGMA query_only=1')
        return [list(i) for i in xlsx_ghi.ghi(f, [('Việc được giao', COT_VIEC, map(doi, d.execute(SQL_VIEC)))]).items()]
