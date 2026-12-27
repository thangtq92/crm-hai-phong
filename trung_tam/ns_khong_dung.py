"""Nhân sự, mảng Nhắc khi lâu không thao tác: đang trong ca mà không động tới phần mềm liên tục quá số phút đã đặt (mặc định 60) thì báo chuông và gửi email.
Chỉ nhắc: không tính công, không trừ lương, không ghi lỗi. Lần thao tác cuối lấy từ su_dung.py. Hợp đồng: NHAN-SU.md
Không tính: chưa bấm Bắt đầu, đã Kết thúc, đang Tạm dừng, nghỉ trưa, ngoài giờ, ngày lễ, buổi nghỉ hoặc làm ngoài có đơn, lúc máy chủ tắt."""
import datetime as dt
import logging
import os
import threading
import time

from . import gui_thu, nen, su_dung, thong_bao
from . import ns_cham_cong as C
from . import ns_diem_danh as DD
from . import ns_nen as N
from .nen import Loi, route, rows

NHIP = float(os.environ.get('HP_DD_NHIP') or 60)
TRE = 2                      # phút: trình duyệt gửi gộp mỗi phút nên chờ thêm rồi mới kết luận
HAN_THU, LAN_THU = 30, 3     # phút: thư chậm hơn mức này thì thôi; số lần thử
IT, NHIEU = 15, 240          # phút, khoảng được đặt
MO_LUC = [None]              # lúc máy chủ mở: trước đó không ghi được thao tác nên không tính

SCHEMA = """
-- tu: thao tác cuối trước khi lặng; luc: lúc nhắc; lai: lúc thao tác trở lại. thu: '' không gửi | cho | gui | hong | khong (hồ sơ chưa có email) | chua (chưa khai hộp thư)
CREATE TABLE IF NOT EXISTS khong_dung(id INTEGER PRIMARY KEY, nv_id INTEGER NOT NULL REFERENCES nhan_vien(id), ngay TEXT NOT NULL, tu TEXT NOT NULL, luc TEXT NOT NULL, phut INTEGER NOT NULL,
  lai TEXT NOT NULL DEFAULT '', thu TEXT NOT NULL DEFAULT '', lan INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS kd_ngay ON khong_dung(ngay, nv_id);
"""


def khoi_tao():
    N.db().executescript(SCHEMA)


# ---------- Tính ----------
def _cuoi(hom):
    """{id tài khoản: thao tác cuối trong hôm nay}, mọi máy, mọi dự án."""
    c = su_dung.mo()
    try:
        return {r[0]: r[1] for r in c.execute('SELECT tk_id,MAX(cuoi) FROM phien WHERE cuoi>=? GROUP BY tk_id', (hom,))}
    finally:
        c.close()


def buoi_nay(lich, don, luc):
    """Lúc bắt đầu của buổi đang phải có mặt, None nếu lúc này không phải làm."""
    p = luc.hour * 60 + luc.minute
    som = [N.phut(i['gio_ra']) for i in don if i['loai'] == 'som' and i['gio_ra']]
    if som and p >= min(som):
        return None
    for ten, a, b, _ in N.buoi_cua(lich):
        if a <= p < b and not any((i['loai'] == 'ngoai' or N.LOAI_DON[i['loai']].get('nghi')) and N._trung(i, ten) for i in don):
            return luc.replace(hour=a // 60, minute=a % 60, second=0)
    return None


def _xet(d, luc, phut, cuoi):
    """[(nhân viên, từ lúc nào)] cần nhắc. Mỗi quãng lặng chỉ nhắc một lần: đã nhắc mà chưa thao tác lại thì thôi."""
    hom, ca = luc.date().isoformat(), N.lich_ca()
    if d.execute('SELECT 1 FROM ngay_le WHERE ngay=?', (hom,)).fetchone():
        return []
    nhac = {r[0]: r[1] for r in d.execute('SELECT nv_id,MAX(luc) FROM khong_dung WHERE ngay=? GROUP BY nv_id', (hom,))}
    nghi = {r[0]: r[1] for r in d.execute("SELECT nv_id,MAX(den) FROM tam_dung WHERE ngay=? AND den<>'' GROUP BY nv_id", (hom,))}
    kq = []
    for n, vao, ra, dung, don in DD._nguoi_dang_lam(d, hom, luc):
        lich = N.lich_ngay(N.ca_cua(n, ca), hom)
        dau = lich and not ra and not dung and buoi_nay(lich, don, luc)
        if not dau:
            continue
        moc = max([dau, vao] + [dt.datetime.fromisoformat(s) for s in (cuoi.get(n['tai_khoan_id']), nghi.get(n['id'])) if s])
        if n['id'] in nhac and nhac[n['id']] >= moc.isoformat():
            continue
        moc = max(moc, MO_LUC[0] or moc)
        if (luc - moc).total_seconds() >= (phut + TRE) * 60:
            kq.append((n, moc))
    return kq


def _trang_thai_thu(cd, n):
    return '' if not cd['kd_thu'] else 'chua' if not gui_thu.san_sang() else 'cho' if n['email'] else 'khong'


def soi():
    """Một lượt soi. Gọi lại nhiều lần cũng không nhắc hai lần cho một quãng."""
    cd, luc = N.cai_dat(), N.gio()
    hom = luc.date().isoformat()
    cuoi, moi = _cuoi(hom), []
    with N.ghi() as d:
        tro = rows(d.execute("SELECT k.id,k.luc,n.tai_khoan_id tk FROM khong_dung k JOIN nhan_vien n ON n.id=k.nv_id WHERE k.ngay=? AND k.lai=''", (hom,)))
        tro = [r for r in tro if cuoi.get(r['tk'], '') > r['luc']]
        d.executemany('UPDATE khong_dung SET lai=? WHERE id=?', [(cuoi[r['tk']], r['id']) for r in tro])
        for n, moc in _xet(d, luc, cd['kd_phut'], cuoi) if cd['kd_bat'] else ():
            p = int((luc - moc).total_seconds() // 60)
            moi.append((n, moc, p, nen.chen(d, 'khong_dung', {'nv_id': n['id'], 'ngay': hom, 'tu': moc.isoformat(), 'luc': luc.isoformat(), 'phut': p, 'thu': _trang_thai_thu(cd, n)})))
    for r in tro:
        thong_bao.xong([r['tk']], khoa=f"kd:{r['id']}")
    for n, moc, p, i in moi:
        thong_bao.bao('khong_dung', [n['tai_khoan_id']], f'Bạn không thao tác trên CRM đã {_doc_phut(p)}', f'Từ {moc:%H:%M} chưa thấy thao tác nào. Đang làm thì mở CRM làm tiếp. Nghỉ giữa giờ thì bấm Tạm dừng.',
                      'cham-cong', 'Mở chấm công', 'Nhân sự', khoa=f'kd:{i}')


def _doc_phut(p):
    return f'{p} phút' if p < 60 else f'{p // 60} giờ' + (f' {p % 60} phút' if p % 60 > TRE else '')


# ---------- Email ----------
def noi_dung(ten, tu, luc):
    return f"""Chào {ten},

Từ {tu[11:16]} tới {luc[11:16]} hôm nay, phần mềm CRM không ghi nhận thao tác nào của bạn trong giờ làm việc.

Nếu bạn vẫn đang làm: mở CRM và tiếp tục như bình thường, không cần trả lời thư này.
Nếu bạn nghỉ giữa giờ: bấm Tạm dừng ở phần Chấm công.
Nếu bạn cần nghỉ hoặc làm ngoài văn phòng: gửi đơn ở mục Đơn từ.

Đây là thư nhắc tự động, không trừ công hay lương.

Bộ phận Nhân sự"""


def gui_email():
    """Gửi các thư đang chờ trong một lần nối, không giữ khóa ghi lúc chờ mạng."""
    d, han = N.db(), (N.gio() - dt.timedelta(minutes=HAN_THU)).isoformat()
    d.execute("UPDATE khong_dung SET thu='hong' WHERE thu='cho' AND (luc<? OR lan>=?)", (han, LAN_THU))
    ds = rows(d.execute("SELECT k.id,k.tu,k.luc,n.ten,n.email FROM khong_dung k JOIN nhan_vien n ON n.id=k.nv_id WHERE k.thu='cho' AND n.email<>'' ORDER BY k.id LIMIT 50"))
    if not ds:
        return
    d.executemany('UPDATE khong_dung SET lan=lan+1 WHERE id=?', [(r['id'],) for r in ds])
    try:
        with gui_thu.noi() as gui:
            for r in ds:
                gui(r['email'], r['ten'], f"Nhắc nhở: chưa thấy thao tác trên CRM từ {r['tu'][11:16]}", noi_dung(r['ten'], r['tu'], r['luc']))
                d.execute("UPDATE khong_dung SET thu='gui' WHERE id=?", (r['id'],))
        gui_thu._ghi_tt()
    except Loi as e:
        gui_thu._ghi_tt(e.msg)


def _vong():
    while True:
        for viec in (soi, gui_email):
            try:
                viec()
            except Exception:  # noqa: BLE001 - hỏng một lượt thì phút sau soi tiếp
                logging.exception('Vòng nhắc không thao tác bị lỗi')
        time.sleep(NHIP)


def chay():
    MO_LUC[0] = N.gio()
    threading.Thread(target=_vong, daemon=True, name='khong-dung').start()


# ---------- Cài đặt, lịch sử ----------
def _cho_cai_dat():
    cd = N.cai_dat()
    thieu = [r[0] for r in N.db().execute("SELECT ten FROM nhan_vien WHERE nghi_viec=0 AND cham=1 AND tai_khoan_id IS NOT NULL AND email='' ORDER BY ten")]
    return {'kd_bat': bool(cd['kd_bat']), 'kd_phut': cd['kd_phut'], 'kd_thu': bool(cd['kd_thu']), 'thu': gui_thu.tom_tat(), 'thieu_email': thieu}


def _luu(x):
    bat, thu, p = (x.body.get(k) for k in ('bat', 'thu', 'phut'))
    if not isinstance(bat, bool) or not isinstance(thu, bool):
        raise Loi('Chọn bật hoặc tắt')
    if type(p) is not int or not IT <= p <= NHIEU:
        raise Loi(f'Đặt từ {IT} tới {NHIEU} phút')
    with N.ghi():
        cu = N.cai_dat()
        for k, v in (('kd_bat', bat), ('kd_phut', p), ('kd_thu', thu)):
            N.dat_cai(k, v)
    if (cu['kd_bat'], cu['kd_phut'], cu['kd_thu']) != (bat, p, thu):
        nen.nhat_ky(x.user['id'], 'Đổi nhắc khi lâu không thao tác', f"Sau {p} phút, {'có' if thu else 'không'} gửi email" if bat else 'Tắt')


@route('GET', '/tt/api/ns/kd/lich-su')
def lich_su(x):
    """?trang&moi. Các lần đã nhắc trong 30 ngày, mới nhất trước. Chỉ Nhân sự và Chủ hệ thống."""
    N.can_hr(x)
    tu, (moi, t) = (N.gio().date() - dt.timedelta(30)).isoformat(), thong_bao.trang(x.q)
    d = N.db()
    ds = rows(d.execute('SELECT k.id,k.ngay,k.tu,k.luc,k.phut,k.lai,k.thu,n.ten FROM khong_dung k JOIN nhan_vien n ON n.id=k.nv_id WHERE k.ngay>=? ORDER BY k.id DESC LIMIT ? OFFSET ?', (tu, moi, (t - 1) * moi)))
    return {'ds': ds, 'tong': d.execute('SELECT COUNT(*) FROM khong_dung WHERE ngay>=?', (tu,)).fetchone()[0], 'trang': t, 'moi': moi}


C.LUU['khong_dung'] = _luu
C.THEM_CAI.append(_cho_cai_dat)
