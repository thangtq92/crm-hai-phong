"""Tỷ lệ hoàn chủ dự án tự điền ở Dashboard và công thức tỷ lệ ads, hoa hồng dùng nó. Một số chung cho mọi ngày, mọi màn: đổi là tính lại hết, không giữ số cũ theo ngày.

Công thức đúng như bảng Báo cáo Msmile hằng ngày, chủ dự án gửi 02/01/2027:
  Tỷ lệ ads = chi phí ads / (doanh thu / 1,08 x (100 - tỷ lệ hoàn)%)
  Hoa hồng  = doanh thu / 1,01 x (100 - tỷ lệ hoàn)% x (42% - tỷ lệ ads)
Khác tỷ lệ hoàn thật của từng mã ở ads.py, màn Mã win và Camp đang chạy dùng số đó."""
import json
import math

from crm.core import Loi, nhat_ky

CHIA_TY_LE, CHIA_HOA_HONG, MUC_LAI = 1.08, 1.01, 0.42
KHOA, MAC_DINH, TOI_DA = 'ms_ty_le_hoan', 18, 90


def doc(db):
    r = db.execute('SELECT value FROM settings WHERE key=?', (KHOA,)).fetchone()
    return json.loads(r[0]) if r else MAC_DINH


def con_lai(db):
    """Phần doanh thu còn lại sau hoàn: hoàn 18% thì 0,82."""
    return (100 - doc(db)) / 100


def dat(db, uid, so):
    try:
        v = round(float(str(so).strip().rstrip('%').replace(',', '.')), 2)
    except ValueError:
        raise Loi('Tỷ lệ hoàn phải là một số, ví dụ 18 hoặc 18,5')
    if not math.isfinite(v) or not 0 <= v <= TOI_DA:
        raise Loi(f'Tỷ lệ hoàn từ 0 tới {TOI_DA}%')
    cu, v = doc(db), int(v) if v == int(v) else v
    if v != cu:
        db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (KHOA, json.dumps(v)))
        nhat_ky(db, uid, 'Sửa tỷ lệ hoàn tính hoa hồng', f'{cu}% thành {v}%'.replace('.', ','))
    return v


def ty_le_ads(chi, dt, con):
    return chi / (dt / CHIA_TY_LE * con) if dt else None


def hoa_hong(chi, dt, con):
    """Viết gọn lại từ công thức trên, để chi mà chưa có đơn thì ra số âm chứ không ra 0."""
    return round((dt * con * MUC_LAI - chi * CHIA_TY_LE) / CHIA_HOA_HONG)


def hoa_von(con):
    """ROAS làm hoa hồng ước tính vừa bằng 0."""
    return CHIA_TY_LE / (con * MUC_LAI)
