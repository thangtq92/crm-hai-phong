"""Chuông của Sổ yêu cầu: báo người giao việc khi nhân viên gửi yêu cầu, báo người gửi khi được duyệt, không làm, đã xong; báo người giao việc khi đội chưa đọc việc đã giao. Gọi SAU khi ra khỏi ghi()."""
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


def _doi_doc(cac, chu, nd, ngan):
    """cac: mã các việc. Mỗi lần gọi là một tin cho cả nhóm việc."""
    tieu = f'{cac[0]} {chu}' if len(cac) == 1 else f'{len(cac)} việc {chu}: ' + ', '.join(cac[:10]) + (' và việc khác' if len(cac) > 10 else '')
    thong_bao.bao('yc_giao', nguoi_giao(), tieu, nd, f'{MAN_DUYET}&ngan={ngan}', 'Mở để xem', 'Sổ yêu cầu')


def doi_khong_doc(cac, phut, cam, het=False, tu=False, chua=()):
    """Việc vừa tự về Chờ đội nhận. cam: những mã mà sau lúc giao có máy cầm khóa của CRM bị từ chối khi đọc. het: máy không tự giao nữa, chờ người. tu: đang bật tự giao, không vướng khóa và máy còn được giao lại. chua: những mã mà sau lúc giao có máy gọi đọc bằng chữ giữ chỗ, tức môi trường chưa gắn khóa; ai cũng gửi được chữ đó nên chỉ nói là có dấu hiệu."""
    tu_choi = 'CRM đã từ chối khóa đọc của đội. Xem lý do ở Kết nối và khóa, sửa xong rồi giao lại.'
    im = f'Phiên đã mở nhưng quá {phut} phút không đọc việc. Xem lịch chạy trên Claude trước khi giao lại.'
    gan = f'Quá {phut} phút không đọc được việc. Có máy gọi đọc mà chưa gắn khóa của CRM, chưa xác minh là máy của đội. Mở Kết nối và khóa, gắn khóa theo từng bước rồi giao lại.'
    phan = [(ma, cau) for ma, cau in ((cam, tu_choi), (chua, gan), ([m for m in cac if m not in {*cam, *chua}], im)) if ma]
    nd = phan[0][1] if len(phan) == 1 else ' '.join(f"{', '.join(ma[:10])}: {cau}" for ma, cau in phan)
    if het:
        nd += ' Việc này đã giao hơn một lần nên CRM không tự giao nữa, chờ bạn bấm Giao.'
    elif tu:
        nd += ' Đang bật tự giao nên CRM tự giao lại tối đa một lần, khi còn lượt trong ngày.'
    _doi_doc(cac, 'đội chưa đọc, đã về Chờ đội nhận', nd, 'hang')


def doi_doc_tre(cac):
    _doi_doc(cac, 'đội vừa đọc, đã trở lại Đã giao đội', 'Phiên đọc trễ nhưng đã lấy được việc. Đừng giao lại.', 'gui')


def phien_cu_doc(cac, link, ngan):
    """Phiên từng bị coi là không đọc nay lại đọc, khi việc đã giao nơi khác hoặc đã có người đổi."""
    _doi_doc(cac, 'phiên cũ cũng vừa đọc, mở xem để tránh làm trùng', f'Phiên cũ: {link}', ngan)


def doi_chua_ro(cac):
    _doi_doc(cac, 'chưa rõ đội đã đọc chưa', 'Việc vẫn ở Đã giao đội. Mở phiên trên Claude xem trước khi giao lại, kẻo hai phiên làm trùng một việc.', 'gui')
