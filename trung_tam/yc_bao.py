"""Chuông của Sổ yêu cầu: báo người giao việc khi nhân viên gửi yêu cầu, báo người gửi khi được duyệt, không làm, đã xong. Gọi SAU khi ra khỏi ghi()."""
from . import nen, so_yeu_cau as S, thong_bao
from .nen import rows

MAN_NV, MAN_DUYET = 'yeu-cau?cua=toi', 'so-yeu-cau?tab=duyet'
KQ = {'hang': ('được duyệt', 'Sẽ được đưa vào danh sách việc phải làm.'), 'loai': ('không làm', ''), 'xong': ('đã xong', 'Mở lại phần bạn góp ý để xem thử.')}


def nguoi_giao():
    """Tài khoản người giao việc cho Claude đang hoạt động."""
    return [u['id'] for u in rows(nen.db().execute("SELECT id,ten_dang_nhap,vai_he_thong FROM tai_khoan WHERE hoat_dong=1 AND vai_he_thong='chu'")) if S.duoc_xem(u)]


def moi(u, tieu, loai):
    thong_bao.bao('yc_moi', nguoi_giao(), f"{u['ten']} gửi yêu cầu: {tieu}", loai, MAN_DUYET, 'Mở để duyệt', 'Sổ yêu cầu', gop='yc-moi', nhieu='{n} yêu cầu mới chờ bạn duyệt')


def het_cho():
    """Không còn yêu cầu nào của nhân viên chờ duyệt thì tin nhắc duyệt tự thành đã đọc."""
    if not nen.db().execute("SELECT 1 FROM yc_muc WHERE nguon='nv' AND tt='moi' LIMIT 1").fetchone():
        thong_bao.xong(nguoi_giao(), 'yc_moi')


def ket_qua(ds, tt, ly=''):
    """ds: [{nguoi, ma, tieu}] vừa sang ngăn tt (hang, loai) hoặc đã xong. Mỗi người gửi nhận một tin, gộp các việc của mình."""
    if tt not in KQ:
        return
    chu, mo = KQ[tt]
    theo = {}
    for r in ds:
        if r['nguoi']:
            theo.setdefault(r['nguoi'], []).append(r)
    for ai, cac in theo.items():
        tieu = f"Yêu cầu của bạn {chu}: {cac[0]['tieu']}" if len(cac) == 1 else f'{len(cac)} yêu cầu của bạn {chu}: ' + ', '.join(r['ma'] for r in cac[:10])
        thong_bao.bao('yc_kq', [ai], tieu, f'Lý do: {ly}' if ly else mo, MAN_NV, 'Mở Sổ yêu cầu', 'Sổ yêu cầu')
