"""Tỷ lệ hoàn chủ dự án tự điền ở Cài đặt, mỗi kỳ một số, và công thức tỷ lệ ads, hoa hồng dùng nó. Mọi màn có hoa hồng đều gọi tới đây.

Kỳ chạy từ ngày 15 tới ngày 14 tháng sau (ads.ky). Sửa kỳ nào chỉ kỳ đó tính lại. Kỳ chưa điền thì tạm dùng số chung cũ, chưa có nữa thì 18%.
Công thức đúng như bảng Báo cáo Msmile hằng ngày, chủ dự án gửi 02/01/2027:
  Tỷ lệ ads = chi phí ads / (doanh số / 1,08 x (100 - tỷ lệ hoàn)%)
  Hoa hồng  = doanh số / 1,01 x (100 - tỷ lệ hoàn)% x (42% - tỷ lệ ads)
Doanh số ở đây giữ cả đơn sau đó bị hoàn, chỉ bỏ đơn hủy (chủ dự án chốt 02/01/2027): phần hoàn đã trừ bằng tỷ lệ hoàn, bỏ đơn hoàn nữa là trừ hai lần.
Khoảng đang xem nằm trên nhiều kỳ thì cộng phần còn lại của từng ngày theo tỷ lệ của kỳ chứa ngày đó.
Khác tỷ lệ hoàn thật của từng mã ở ads.py, màn Mã win và Camp đang chạy dùng số đó."""
import json
import math
from functools import lru_cache

from crm.core import Loi, cong_ngay, hom_nay, nhat_ky

from . import ads

CHIA_TY_LE, CHIA_HOA_HONG, MUC_LAI = 1.08, 1.01, 0.42
KHOA, KHOA_KY, MAC_DINH, TOI_DA = 'ms_ty_le_hoan', 'ms_ty_le_hoan_ky', 18, 90
HE = 10_000  # phần giữ lại cộng bằng số nguyên (đồng x phần vạn), để cộng theo ngày, theo camp hay cộng một lần đều ra đúng một số


def _bang(db):
    """{chung: số dùng cho kỳ chưa điền, ky: {ngày đầu kỳ: số}}. Bản trước 15.9 lưu một số cho mọi ngày ở KHOA: giữ nguyên làm số chung, để lùi bản thì mã cũ vẫn đọc được."""
    r = dict(db.execute('SELECT key,value FROM settings WHERE key IN(?,?)', (KHOA, KHOA_KY)).fetchall())
    return dict(chung=json.loads(r[KHOA]) if KHOA in r else MAC_DINH, ky=json.loads(r.get(KHOA_KY) or '{}'))


def doc(db, ngay):
    """Tỷ lệ hoàn của kỳ chứa ngày này."""
    b = _bang(db)
    return b['ky'].get(ads.ky(ngay)['tu'], b['chung'])


def phan(db):
    """Hàm ngày -> phần vạn doanh số còn lại sau hoàn: hoàn 18% thì 8200."""
    b = _bang(db)
    return lru_cache(None)(lambda ngay: HE - round(b['ky'].get(ads.ky(ngay)['tu'], b['chung']) * 100))


def con_lai(db, ngay):
    return phan(db)(ngay) / HE


def cac_ky(db, tu, den):
    """Các kỳ có ngày nằm trong khoảng, kỳ mới nhất đứng đầu: [{so, tu, den, ten, hoan, dien}]. dien: kỳ này đã có số riêng."""
    b, ra, k = _bang(db), [], ads.ky(den)
    while k['den'] >= tu:
        ra.append(dict(k, hoan=b['ky'].get(k['tu'], b['chung']), dien=k['tu'] in b['ky']))
        k = ads.ky(cong_ngay(k['tu'], -1))
    return ra


def bang_ky(db):
    """Các kỳ để điền ở Cài đặt: kỳ sau, kỳ đang chạy, rồi lùi về kỳ đầu tiên CRM có số, nhiều nhất 24 kỳ. nay: kỳ đang chạy."""
    nay = ads.ky(hom_nay())
    dau = db.execute("SELECT MIN(ngay) FROM (SELECT MIN(ngay) ngay FROM ads_ngay UNION ALL SELECT MIN(ngay) FROM fb_qc_ngay)").fetchone()[0] or nay['tu']
    return [dict(k, nay=k['tu'] == nay['tu']) for k in cac_ky(db, min(dau, nay['tu']), cong_ngay(nay['den'], 1))[:24] if k['so'] > 0]


def dat(db, uid, so, ngay):
    """Ghi tỷ lệ hoàn cho đúng kỳ chứa ngày này."""
    try:
        v = round(float(str(so).strip().rstrip('%').replace(',', '.')), 2)
    except ValueError:
        raise Loi('Tỷ lệ hoàn phải là một số, ví dụ 18 hoặc 18,5')
    if not math.isfinite(v) or not 0 <= v <= TOI_DA:
        raise Loi(f'Tỷ lệ hoàn từ 0 tới {TOI_DA}%')
    b, k, v = _bang(db), ads.ky(ngay), int(v) if v == int(v) else v
    cu = b['ky'].get(k['tu'])
    if v != cu:
        b['ky'][k['tu']] = v
        db.execute('INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value', (KHOA_KY, json.dumps(b['ky'])))
        nhat_ky(db, uid, 'Sửa tỷ lệ hoàn tính hoa hồng', f"{k['ten']}: {b['chung'] if cu is None else cu}% thành {v}%".replace('.', ','))
    return v


def ty_le_ads(chi, dt, con=1):
    """dt x con: phần doanh số còn lại sau hoàn. Đã có sẵn phần đó thì bỏ trống con."""
    return chi / (dt / CHIA_TY_LE * con) if dt else None


def hoa_hong(chi, dt, con=1):
    """Viết gọn lại từ công thức trên, để chi mà chưa có đơn thì ra số âm chứ không ra 0."""
    return round((dt * con * MUC_LAI - chi * CHIA_TY_LE) / CHIA_HOA_HONG)


def hoa_von(con):
    """ROAS làm hoa hồng ước tính vừa bằng 0."""
    return CHIA_TY_LE / (con * MUC_LAI)


def chung(db, tu, den, chi):
    """Tỷ lệ ads, hoa hồng của cả khoảng trên tổng doanh số: con số đầu màn của Dashboard, Phân tích Ads, Đào ads, Lên camp, Tổng quan 360. Cùng ngày thì mọi màn bằng nhau."""
    from . import nguon_so  # nạp muộn để khỏi vòng
    return gop(nguon_so.chot_ngay(db, tu, den), phan(db), chi)


def gop(ngay, phan_, chi):
    t = {k: sum(d[k] for d in ngay.values()) for k in ('tien', 'don', 'hoan_tien', 'hoan_don')}
    giu = sum(d['tien'] * phan_(n) for n, d in ngay.items())
    return so_chung(t['tien'], giu, chi) | {k: t[k] for k in ('don', 'hoan_tien', 'hoan_don')}


def so_chung(tien, giu, chi):
    chi = chi or 0
    return dict(doanh_so=tien, ty_le=ty_le_ads(chi, giu / HE), hoa_hong=hoa_hong(chi, giu / HE))
