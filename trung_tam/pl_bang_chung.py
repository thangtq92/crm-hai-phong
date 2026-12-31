"""Bằng chứng từng agent có làm thật: lượt chạy máy tự ghi (bảng pc_chay), việc ghi tên agent trong Sổ yêu cầu, luồng Claude báo có thẻ [mã agent].
Không có bằng chứng nào thì cuoi trống, màn ghi "Chưa có ghi nhận". Không suy từ chữ, không đoán. Màn Đội agent dùng (phong_lap_trinh.py)."""
import datetime as dt

from . import nen, pl_hang as H
from .nen import lui_ngay, rows

TUAN, CON_CHAY = 6, 120  # 7 ngày tính cả hôm nay; bắt đầu quá chừng này phút mà không thấy báo xong thì không còn coi là đang chạy
BUOC = {'lap-trinh-may': 'viet', 'lap-trinh-man': 'viet', 'pho-xay-dung': 'viet', 'kiem-thu': 'kiem', 'bao-mat': 'soat', 'trai-nghiem': 'soat', 'pho-chat-luong': 'soat', 'dua-len': 'day'}


def luot():
    """({mã: {n: lượt 7 ngày, cuoi, dang: [giờ bắt đầu]}}, số lượt 7 ngày chưa rõ vai)."""
    moc = (dt.datetime.now() - dt.timedelta(minutes=CON_CHAY)).isoformat(timespec='seconds')
    d, tuan = nen.db(), lui_ngay(TUAN)[:10]
    kq = {r['ma']: {'n': r['n'], 'cuoi': r['cuoi'], 'dang': []} for r in rows(d.execute("SELECT ma,SUM(tu>=?) n,MAX(MAX(tu,den)) cuoi FROM pc_chay GROUP BY ma", (tuan,)))}
    for r in rows(d.execute("SELECT ma,tu FROM pc_chay WHERE den='' AND tu>=? AND ma<>'' ORDER BY tu LIMIT 100", (moc,))):
        kq[r['ma']]['dang'].append(r['tu'])
    return kq, kq.pop('', {'n': 0})['n']


def dang_chay(may, luong_co_the):
    """Agent đang chạy thật mà Claude chưa báo luồng nào cho nó -> luồng để màn hiện. luong_co_the: {mã: số luồng có thẻ đang làm}."""
    return [{'ma': '', 'phien': '', 'ten': f'[{m}] Đang chạy, máy tự ghi', 'buoc': BUOC.get(m, 'doc'), 'tu': tu, 'luc': tu, 'ghi': '', 'may': True}
            for m, r in may.items() for tu in r['dang'][luong_co_the.get(m, 0):]]


def tinh(so, may, bao):
    """so: các dòng Sổ; may: luot()[0]; bao: {mã: giờ mới nhất của luồng có thẻ}. -> ({mã: {viec, luot, cuoi, nguon: may|so|bao|''}}, {viec, co, khong}).
    viec là việc đã xong trong 7 ngày có ghi tên agent; tổng thứ hai cho biết bao nhiêu việc xong mà Sổ không ghi agent nào."""
    tuan, viec, cuoi, tong = lui_ngay(TUAN)[:10], {}, {}, {'viec': 0, 'co': 0}

    def moi(m, luc, nguon):
        if luc > cuoi.get(m, ('', ''))[0]:
            cuoi[m] = (luc, nguon)
    for d in so:
        if d['kieu'] == 'tu_hoc' or d['tt'] not in H.DIEM:
            continue
        ds, trong = {a['ma'] for a in d.get('agent') or []}, H._ngay(d) >= tuan
        tong['viec'] += trong
        tong['co'] += trong and bool(ds)
        for m in ds:
            viec[m] = viec.get(m, 0) + trong
            moi(m, (d.get('xong_luc') or d['luc']) + ':00', 'so')
    for m, luc in bao.items():
        moi(m, luc, 'bao')
    for m, r in may.items():
        moi(m, r['cuoi'], 'may')
    return {m: {'viec': viec.get(m, 0), 'luot': may.get(m, {'n': 0})['n'], 'cuoi': cuoi[m][0], 'nguon': cuoi[m][1]} for m in cuoi}, tong | {'khong': tong['viec'] - tong['co']}
