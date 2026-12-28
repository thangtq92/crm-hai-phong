"""Quy trình chăm lại của dự án: các mốc trước mua, sau mua, mốc nào là lúc mời mua lại, hết mốc thì bao lâu hỏi lại.

Chỉ có một nơi lưu là du_an.json (moc_follow, moc_cskh, quy_trinh), lời nhắn từng mốc ở kich_ban.json. Màn Cài đặt của dự án và
thẻ Mốc chăm ở Quản trị cùng sửa hai tệp đó. Lịch nhắc, Việc hôm nay, báo cáo, chia khách cũ đều hỏi ngày ở đây, không tự viết số.
Đổi quy trình chỉ áp dụng cho lịch tạo từ lúc đó; việc đã giao giữ nguyên, nên các mốc đã bỏ vẫn phải đọc được (moc_cu).
"""
import hashlib
import json
import os
import secrets
import time

from . import core, du_an
from .core import MOC_CSKH, MOC_FOLLOW, Loi, chuoi, doc_int, kich_ban

BO = {'follow': MOC_FOLLOW, 'cskh': MOC_CSKH}
KHOA = {'follow': 'moc_follow', 'cskh': 'moc_cskh'}
TEN_BO = {'follow': 'Khách chưa mua', 'cskh': 'Khách đã mua'}
DINH_KY, HOI_LAI = 60, 30  # hết mốc: khách đã mua, khách chưa mua, mấy ngày hỏi lại một lần
TOI_DA_MOC = 20


# ---------- Đọc ----------
def _qt():
    return du_an.D['quy_trinh']


def mua_lai():
    """Mốc sau mua được coi là lúc mời mua lại. Chưa chọn, hoặc mốc đã chọn bị bỏ: lấy mốc gần ngày 45 nhất."""
    n = _qt().get('mua_lai')
    return n if n in MOC_CSKH else min(MOC_CSKH, key=lambda m: (abs(m - 45), m))


def mua_lai_da_chon():
    """Mốc mời mua lại dự án đã chọn thật; None khi chưa chọn hoặc mốc đó đã bỏ. Nơi không được đoán thay thì dùng hàm này."""
    n = _qt().get('mua_lai')
    return n if n in MOC_CSKH else None


def moc_mua_lai():
    """Các số mốc mà việc tới hạn thì khách vào kỳ mua lại: mốc đang dùng, và mốc cũ đã bỏ mà việc đã giao còn mang số đó."""
    return [mua_lai(), *sorted({45, _qt().get('mua_lai', 45), *_qt().get('mua_lai_cu', [])} - set(MOC_CSKH))]


def dinh_ky():
    return _qt().get('dinh_ky', DINH_KY)


def hoi_lai():
    return _qt().get('hoi_lai', HOI_LAI)


def ngung():
    """Quá số ngày này từ lần nhận hàng gần nhất mà chưa mua lại thì là sắp mất: hết các mốc chăm."""
    return min(max(*MOC_CSKH, 30), 179)


def ten_moc(bo, n):
    return BO[bo].get(n) or _qt().get('moc_cu', {}).get(bo, {}).get(str(n), '')


def cho_giao_dien():
    return dict(mua_lai=mua_lai(), dinh_ky=dinh_ky(), hoi_lai=hoi_lai())


def phien():
    return hashlib.sha256(json.dumps([MOC_FOLLOW, MOC_CSKH, _qt(), {b: kich_ban().get(b) for b in BO}], sort_keys=True).encode()).hexdigest()[:16]


def loi_nhan(bo):
    return {m['moc']: m.get('loi') or '' for m in kich_ban().get(bo) or [] if m.get('moc') is not None}


# ---------- Sửa ----------
def _doc_moc(ds, bo):
    """[{n, ten, loi, cu}] đã kiểm, xếp theo ngày. cu = số ngày trước khi đổi, để lời nhắn đi theo mốc."""
    ten_bo, dau = TEN_BO[bo], 0 if bo == 'cskh' else 1
    if not isinstance(ds, list) or not ds or len(ds) > TOI_DA_MOC or not all(isinstance(m, dict) for m in ds):
        raise Loi(f'{ten_bo}: cần từ 1 đến {TOI_DA_MOC} mốc')
    kq = []
    for m in ds:
        n, ten = doc_int(m.get('n'), f'Số ngày của {ten_bo.lower()}', dau, 999), chuoi(m.get('ten'), 60)
        if not ten:
            raise Loi(f'{ten_bo}: ngày {n} chưa có tên việc')
        cu = m.get('cu')
        kq.append(dict(n=n, ten=ten, loi=chuoi(m.get('loi'), 2000), cu=cu if isinstance(cu, int) and not isinstance(cu, bool) and cu in BO[bo] else None))
    kq.sort(key=lambda m: m['n'])
    for k, chu in (('n', 'ngày'), ('ten', 'việc')):
        v = [m[k] for m in kq]
        lap = next((x for x in v if v.count(x) > 1), None)
        if lap is not None:
            raise Loi(f'{ten_bo}: {chu} {lap} bị lặp')
    if len({m['cu'] for m in kq if m['cu'] is not None}) < sum(m['cu'] is not None for m in kq):
        raise Loi(f'{ten_bo}: danh sách mốc chưa đúng, tải lại trang')
    return kq


def _doi_loi_nhan(kb, bo, moc):
    """Lời nhắn mẫu đi theo mốc khi đổi ngày, đổi tên. Mốc bị bỏ thì bỏ lời nhắn; mốc trống lời nhắn thì không có mẫu."""
    ds = kb.get(bo) or []
    cu = {c['moc']: c for c in ds if c.get('moc') is not None}
    moi = []
    for m in moc:
        c = cu.get(m['cu'])
        if not m['loi']:
            continue
        if c is None:
            c = {'ten': m['ten'], 'muc_tieu': f"Ngày {m['n']}", 'ghi': 'Phản hồi của khách.', 'ban': True}
        else:
            thay = {f"Ngày {m['cu']}": f"Ngày {m['n']}", BO[bo][m['cu']]: m['ten']}
            c = {**c, **{k: thay.get(c[k], c[k]) for k in ('ten', 'muc_tieu') if k in c}}
        moi.append({**c, 'moc': m['n'], 'loi': m['loi']})
    giu = [c for n, c in cu.items() if n not in BO[bo] and n not in {m['n'] for m in moc}]  # lời mở đầu ngày 0 của khách chưa mua không phải mốc
    kb[bo] = [*sorted([*moi, *giu], key=lambda c: c['moc']), *(c for c in ds if c.get('moc') is None)]


def _ghi_tep(tep, data):
    """Ghi trọn tệp rồi mới thay bản cũ, để không ai đọc phải tệp dở."""
    tam = f'{tep}.{secrets.token_hex(4)}.tam'
    try:
        with open(tam, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        for lan in range(20):
            try:
                return os.replace(tam, tep)
            except PermissionError:  # Windows: có chương trình đang đọc tệp cũ
                if lan == 19:
                    raise
                time.sleep(.05)
    finally:
        if os.path.exists(tam):
            os.remove(tam)


def _thay(d, moi):
    """Đổi tại chỗ vì nhiều tệp giữ chung đối tượng này. Thêm trước, bớt sau: người đang đọc không gặp lúc rỗng."""
    d.update(moi)
    for k in [k for k in d if k not in moi]:
        del d[k]


def luu(b):
    """Kiểm, ghi tệp rồi dùng ngay, không phải mở lại dự án. Trả câu mô tả cho nhật ký, '' nếu không có gì đổi."""
    if b.get('phien') != phien():
        raise Loi('Quy trình vừa được người khác sửa. Tải lại trang rồi sửa lại', 409)
    moc = {bo: _doc_moc(b.get(bo), bo) for bo in BO}
    trung = {m['ten'] for m in moc['follow']} & {m['ten'] for m in moc['cskh']}
    if trung:
        raise Loi(f'Việc "{trung.pop()}" có ở cả trước mua và sau mua. Đặt tên khác nhau')
    ml = doc_int(b.get('mua_lai'), 'Mốc mời mua lại', 0, 999)
    if ml not in {m['n'] for m in moc['cskh']}:
        raise Loi('Chọn một mốc sau mua làm lúc mời mua lại')
    ky = dict(dinh_ky=doc_int(b.get('dinh_ky'), 'Hỏi lại khách đã mua', 7, 365), hoi_lai=doc_int(b.get('hoi_lai'), 'Hỏi lại khách chưa mua', 7, 365))

    tep, tep_kb = (os.path.join(du_an.THU_MUC, t) for t in ('du_an.json', 'kich_ban.json'))
    with open(tep, encoding='utf-8-sig') as f:
        khai = json.load(f)
    kb = json.loads(json.dumps(kich_ban()))
    cu_qt, cu_ml = _qt(), mua_lai()
    doi_loi = any(m['loi'] != loi_nhan(bo).get(m['cu'], '').strip() for bo in BO for m in moc[bo])
    ds_moi = {bo: {m['n']: m['ten'] for m in moc[bo]} for bo in BO}
    # Tên các mốc bị bỏ, để báo cáo và việc đã giao vẫn đọc được
    moc_cu = {bo: {n: t for n, t in {**cu_qt.get('moc_cu', {}).get(bo, {}), **{str(n): t for n, t in BO[bo].items()}}.items() if int(n) not in ds_moi[bo]} for bo in BO}
    qt = dict(mua_lai=ml, **ky, mua_lai_cu=sorted({*cu_qt.get('mua_lai_cu', []), cu_ml} - {ml}), moc_cu=moc_cu)
    for bo in BO:
        _doi_loi_nhan(kb, bo, moc[bo])
    doi = [f"{TEN_BO[bo]}: {_ke(BO[bo])} → {_ke(ds_moi[bo])}" for bo in BO if ds_moi[bo] != BO[bo]]
    doi += [f'{ten}: {c} → {m}' for ten, c, m in (('Mời mua lại', f'ngày {cu_ml}', f'ngày {ml}'), ('Hỏi lại khách đã mua', dinh_ky(), qt['dinh_ky']),
                                                  ('Hỏi lại khách chưa mua', hoi_lai(), qt['hoi_lai'])) if c != m]
    doi += ['Sửa lời nhắn mẫu'] if doi_loi else []
    if not doi and b.get('chon') is True and mua_lai_da_chon() is None:  # nút Dùng ngày ... ở Chăm sau mua: chọn thật đúng mốc đang mặc định
        doi = [f'Mời mua lại: chọn ngày {ml}']
    if not doi:
        return ''
    khai.update({KHOA[bo]: {str(n): t for n, t in ds_moi[bo].items()} for bo in BO}, quy_trinh=qt)
    loi = du_an.kiem(khai)
    if loi:
        raise Loi('; '.join(loi[:3]))
    try:
        ban = os.path.join(du_an.THU_MUC, 'lich-su', f'{time.strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(2)}')
        os.makedirs(ban)
        cu = {}
        for t in (tep, tep_kb):
            if os.path.isfile(t):
                with open(t, 'rb') as f:
                    cu[t] = f.read()
                _ghi_tep(os.path.join(ban, os.path.basename(t)), cu[t])
        try:
            _ghi_tep(tep_kb, _ra(kb))
            _ghi_tep(tep, _ra(khai))
        except OSError:
            if tep_kb in cu:
                _ghi_tep(tep_kb, cu[tep_kb])
            raise
    except OSError as e:
        raise Loi('Chưa ghi được quy trình vào máy chủ, chưa có gì thay đổi', 500) from e
    for bo in BO:
        _thay(BO[bo], ds_moi[bo])
        du_an.KHAI[KHOA[bo]] = khai[KHOA[bo]]
    du_an.D['quy_trinh'] = du_an.KHAI['quy_trinh'] = qt
    _thay(kich_ban(), kb)
    core.doi_ngoai_bang()  # báo cáo đang nhớ tính theo mốc cũ
    return '; '.join(doi)


def _ra(d):
    return (json.dumps(d, ensure_ascii=False, indent=1) + '\n').encode()


def _ke(moc):
    return ', '.join(f'{n} {t}' for n, t in sorted(moc.items()))
