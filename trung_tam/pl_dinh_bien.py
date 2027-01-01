"""Quân số đội agent theo khối lượng việc: vai nào cần mấy người lúc này, vai nào nghỉ cho đỡ tốn. Chỉ tính, không đọc dữ liệu, không gọi ai.
Màn Đội agent (phong_lap_trinh.py), lệnh chia việc (ban-cat/chia_viec.py) và lời giao việc (pl_dau_vao.giao) cùng gọi một chỗ này nên ba nơi ra một số.

Luật: mỗi người giữ tối đa MOI việc, nhiều hơn thì thêm người, không có việc thì nghỉ. Leader dự án luôn có mặt.
Từ hai luồng trở lên, hoặc có việc cỡ lớn, thì hai phó dự án vào việc: một người giữ các luồng xây dựng, một người giữ khâu soát và trả lỗi.
Người viết mã cộng lại không quá TRAN_CHAY, cũng không quá số nhóm việc tách được tệp: việc chung chỗ sửa thì một người làm lần lượt. Kiểm thử và bảo mật không bao giờ bị bớt để tiết kiệm."""
import collections
import statistics

from . import doi_lap_trinh as DOI
from .pl_chia import TRAN_CHAY

MOI = 3          # việc một người giữ cùng lúc, hơn chừng này là dồn việc
LUONG_CO_PHO = 2  # từ chừng này luồng thì cần phó dự án
DU_SO = 3        # ít hơn chừng này việc đã xong thì chưa nói được một việc mất bao lâu
VIET, SOAT = ('lap-trinh-may', 'lap-trinh-man'), ('kiem-thu', 'bao-mat', 'trai-nghiem')
PHO = {'pho-xay-dung': (VIET, 'phần cần viết'), 'pho-chat-luong': (SOAT, 'phần cần soát')}
TRAN = {'kiem-thu': 2, 'bao-mat': 2, **dict.fromkeys(VIET, TRAN_CHAY)}  # vai không có tên ở đây thì một người


def dem(cac_doi):
    """[[mã agent, ...] của từng việc] -> {mã: số việc}."""
    return collections.Counter(m for vai in cac_doi for m in vai if m != 'truong')


def tach(cac_cho):
    """Số nhóm việc làm song song được. cac_cho: [tập chỗ sửa của từng việc]; chung một chỗ là chung nhóm, việc chưa rõ chỗ sửa thì dồn vào một nhóm chứ không coi là tách được."""
    nhom, mo = [], False
    for c in map(set, cac_cho):
        if not c:
            mo = True
            continue
        cham = [n for n in nhom if n & c]
        nhom = [n for n in nhom if not n & c] + [c.union(*cham)]
    return len(nhom) + mo


def moi_viec(phut):
    """{mã: [số phút của từng việc đã xong]} -> {mã: số phút giữa}. Ít hơn DU_SO việc thì không có số, màn ghi là chưa đủ số."""
    return {m: round(statistics.median(ds)) for m, ds in phut.items() if len(ds) >= DU_SO}


def tinh(viec, nhom=None, phut=None):
    """{mã: số việc đang giữ và sắp nhận} -> {mã: {viec, nguoi, luot, vi, phut}}. luot: chừng ấy người thì phải chạy mấy lượt mới hết việc.
    nhom: số nhóm viết tách được tệp (tach), None là chưa xét. phut: số phút một việc theo số thật (moi_viec)."""
    tran = TRAN_CHAY if nhom is None else max(1, min(TRAN_CHAY, nhom))
    phut = phut or {}
    so = {v['ma']: max(0, viec.get(v['ma'], 0)) for v in DOI.VAI}
    nguoi = {m: min(TRAN.get(m, 1), -(-n // MOI)) for m, n in so.items()}
    muon = dict(nguoi)
    while sum(nguoi[m] for m in VIET) > tran and any(nguoi[m] > 1 for m in VIET):  # bớt ở bên đang nhẹ việc hơn, bên nào có việc cũng còn ít nhất một người
        nguoi[min((m for m in VIET if nguoi[m] > 1), key=lambda m: so[m] / nguoi[m])] -= 1
    kq = {}
    for m, n in so.items():
        if m == 'truong':
            kq[m] = {'viec': n, 'nguoi': 1, 'luot': 1, 'vi': 'Luôn có mặt, giữ yêu cầu gốc và nói chuyện với bạn'}
        elif m in PHO:
            nhom, ten = PHO[m]
            k = max((so[x] for x in nhom), default=0) if m == 'pho-chat-luong' else sum(so[x] for x in nhom)
            co = k >= LUONG_CO_PHO
            kq[m] = {'viec': max(n, k * co), 'nguoi': int(co or n > 0), 'luot': 1, 'vi': f'Có {k} {ten}, giữ nhịp thay Leader dự án' if co else 'Có việc cỡ lớn' if n else f'Dưới {LUONG_CO_PHO} {ten} thì Leader dự án tự giữ'}
        else:
            p = nguoi[m]
            luot = -(-n // (p * MOI)) if p else 0
            kq[m] = {'viec': n, 'nguoi': p, 'luot': luot, 'vi': 'Chưa có việc, không gọi cho đỡ tốn' if not p else (f'{n} việc, mỗi người tối đa {MOI}' if p > 1 or luot > 1 else f'{n} việc, một người đủ') + (f', làm trong {luot} lượt' if luot > 1 else '') + (', các việc chung chỗ sửa nên chưa thêm người' if nguoi[m] < muon[m] and tran < TRAN_CHAY else '')}
        kq[m]['phut'] = phut.get(m)
    return kq


def cau(kq):
    """Một dòng cho lời giao việc: 'pho-xay-dung 1, lap-trinh-may 2, ...'. Vai nghỉ thì không ghi."""
    return ', '.join(f"{m} {r['nguoi']}" for m, r in kq.items() if r['nguoi'] and m != 'truong') or 'chưa cần gọi ai'
