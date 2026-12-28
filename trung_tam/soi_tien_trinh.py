"""Báo sớm trước khi CRM hỏng: mỗi phần (Trung tâm, từng dự án) đang mở bao nhiêu tệp so với mức tối đa, bộ nhớ có tăng mãi không xuống không,
và chương trình trông CRM bên ngoài (ban-cat/canh) có còn làm việc không. Chỉ đọc, giam_sat gọi mỗi phút. Windows không có /proc thì không có số, không báo gì."""
import datetime as dt
import json
import os
import re

from .nen import lui_ngay

KHUC, PHUT_KHUC = 6, 30  # so mức thấp nhất của 6 khúc, mỗi khúc 30 phút
CANH = os.environ.get('HP_CANH') or '/var/lib/crm-canh/tinh-trang.json'  # chương trình trông CRM ghi, CRM chỉ đọc
VUNG_NHIEU = 4  # nhiều hơn ngần này vùng RAM riêng là giới hạn ở loi/crm/don_may.py chưa có hiệu lực: đặt đúng thì chỉ một vùng, dùng nhiều thì vùng đó nối thêm khúc
IM_LANG = 10  # phút không thấy chương trình trông ghi gì thì coi là nó đã dừng


def tep_mo(pid, goc='/proc'):
    """[số tệp đang mở, mức tối đa] của một tiến trình, None nếu không đọc được."""
    try:
        n = len(os.listdir(f'{goc}/{pid}/fd'))
        with open(f'{goc}/{pid}/limits') as f:
            return [n, int(re.search(r'Max open files\s+(\d+)', f.read())[1])]
    except (OSError, TypeError):  # TypeError: không giới hạn thì không có con số
        return None


def vung(pid, goc='/proc'):
    """Số vùng RAM riêng của các luồng trong một tiến trình (mỗi vùng bắt đầu ở bội số của 64 MB), None nếu không đọc được."""
    try:
        with open(f'{goc}/{pid}/maps') as f:
            return sum(int(a, 16) % (64 << 20) == 0 for a in re.findall(r'(?m)^([0-9a-f]+)-[0-9a-f]+ rw-p 0+ 00:00 0\s*$', f.read()))
    except OSError:
        return None


def lich_su(c):
    """[(lúc, {mã: MB})] của ba giờ gần nhất, cũ trước."""
    return [(r['luc'], json.loads(r['them']).get('rieng') or {}) for r in c.execute('SELECT luc,them FROM may WHERE luc>=? ORDER BY luc', (lui_ngay(KHUC * PHUT_KHUC / 1440)[:16],))]


def tang(ls, nay=None):
    """{mã: số MB đã tăng trong ba giờ}. Lấy mức thấp nhất từng khúc nên lúc đông người vọt lên rồi xuống không bị tính.
    Có khúc nào xuống lại, vừa mở lại hay chưa đủ ba giờ số đo thì là 0."""
    nay = nay or dt.datetime.now()
    day = {}
    for luc, rieng in ls:
        k = KHUC - 1 - int((nay - dt.datetime.fromisoformat(luc)).total_seconds() // 60 // PHUT_KHUC)
        if 0 <= k < KHUC:
            for ma, mb in rieng.items():
                if mb is not None:
                    day.setdefault(ma, [[] for _ in range(KHUC)])[k].append(mb)
    kq = {}
    for ma, o in day.items():
        thap = [min(v) if v else None for v in o]
        deu = None not in thap and all(b > a for a, b in zip(thap, thap[1:]))
        kq[ma] = thap[-1] - thap[0] if deu else 0
    return kq


def phan_tram(t):
    return round(t[0] * 100 / t[1], 1) if t and t[1] else None


def xet(c, m, ten, them):
    """Thêm hai loại cảnh báo vào giam_sat.xet. ten: {mã: tên}, them(khóa, loại, số, tiêu đề, chi tiết)."""
    for ma, t in (m['them'].get('tep') or {}).items():
        if t:
            them(f'tep-{ma}', 'tep', phan_tram(t), f'{ten.get(ma, ma)} đang mở {t[0]} tệp, tối đa {t[1]}', 'Tới mức tối đa thì không ai đăng nhập, không lưu được đơn. Gọi kỹ thuật mở lại CRM và tìm chỗ không đóng tệp.')
    for ma, mb in tang(lich_su(c)).items():
        them(f'ram_tang-{ma}', 'ram_tang', mb, f'Bộ nhớ của {ten.get(ma, ma)} tăng {mb} MB trong ba giờ', 'Tăng đều mà không xuống là có chỗ giữ lại không nhả. Gọi kỹ thuật xem trước khi hết RAM.')


# ---------- Chương trình trông CRM bên ngoài ----------
def nguoi_canh():
    """{luc, so:[{luc, viec, vi}]} hoặc {} nếu máy này không cài."""
    try:
        with open(CANH, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) and isinstance(d.get('so'), list) else {}
    except (OSError, ValueError):
        return {}


def con_canh(d, nay=None):
    try:
        return ((nay or dt.datetime.now()) - dt.datetime.fromisoformat(d['luc'])).total_seconds() < IM_LANG * 60
    except (KeyError, ValueError, TypeError):
        return False


def viec_moi(d, moc):
    """Các việc chương trình trông đã làm sau mốc giờ, mới nhất cuối."""
    return [v for v in d.get('so', []) if str(v.get('luc', '')) > moc]


def muc_kiem(may, ten):
    """[(mức, tên, chi tiết, nên làm)] cho danh sách mục đã kiểm. may: số đo gần nhất."""
    from . import giam_sat
    kq, tep = [], {k: v for k, v in ((may or {}).get('them', {}).get('tep') or {}).items() if v}
    if tep:
        ma = max(tep, key=lambda k: phan_tram(tep[k]))
        kq.append((giam_sat.muc('tep', phan_tram(tep[ma])), 'Số tệp đang mở', f'Nhiều nhất là {ten.get(ma, ma)}: {tep[ma][0]}, tối đa {tep[ma][1]}', 'Gọi kỹ thuật mở lại CRM và tìm chỗ không đóng tệp.'))
    vr = {k: v for k, v in ((may or {}).get('them', {}).get('vung') or {}).items() if v is not None}
    if vr:
        ho = [f'{ten.get(k, k)} {v} vùng' for k, v in vr.items() if v > VUNG_NHIEU]
        kq.append(('canh' if ho else 'tot', 'Giới hạn RAM giữ thừa', 'Chưa có hiệu lực: ' + ', '.join(ho) if ho else f'Có hiệu lực ở cả {len(vr)} chương trình', 'Gửi dòng này cho kỹ thuật. Không ảnh hưởng dữ liệu, chỉ tốn thêm RAM.'))
    d = nguoi_canh()
    if d:
        song = con_canh(d)
        lan = viec_moi(d, lui_ngay(7))
        ct = 'Mỗi phút hỏi CRM một lần. ' + (f"7 ngày qua: {len(lan)} việc, gần nhất {lan[-1]['luc'][11:16]} ngày {lan[-1]['luc'][8:10]}/{lan[-1]['luc'][5:7]}" if lan else 'Chưa phải mở lại lần nào trong 7 ngày')
        kq.append(('tot' if song else 'canh', 'Tự mở lại khi CRM hỏng', ct if song else 'Chương trình trông CRM đang không chạy', 'Nhờ kỹ thuật xem dịch vụ canh-crm trên máy chủ.'))
    return kq
