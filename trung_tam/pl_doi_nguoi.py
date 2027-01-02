"""Phiếu giao tài khoản này mà tài khoản khác mở nhánh làm thay thì phiếu tự sang tên người đang làm, và Nhật ký ghi ai giao cho ai (YC-211).

Chạy sau mỗi lần pl_git đọc xong kho mã. Chỉ tin tên nhánh viec/<mã>-yc-<số>-...: nhánh gom nhiều việc mà không ghi số thì không đoán.
Người đang giữ phiếu đã có nhánh của mình cho việc đó thì giữ nguyên, nên hai bên cùng làm cũng không đổi qua đổi lại. Chỉ đổi tên trên phiếu, không đổi nhánh, không ghi gì lên GitHub."""
from . import pl_dieu_phoi as DP, pl_git
from .nen import ghi, nhat_ky
from .yc_phien_song import cac_yc


def _dang_lam(biet, phieu):
    """{số YC: [(lúc mở nhánh, lúc đẩy cuối, mã tài khoản đang giữ nhánh)]}. Nhánh đã chuyển thì người giữ là người nhận. Bỏ nhánh đã gộp và nhánh chỉ mới có phiếu giao."""
    chuyen = {'viec/' + p['nhanh']: p['tk'] for p in reversed(phieu) if p['nhanh']}
    gio, kq = (lambda v: pl_git._gio(v).isoformat(timespec='seconds')), {}
    for t, n in biet.items():
        if n.get('hon') and not n.get('giao'):
            for i in cac_yc(t):
                kq.setdefault(i, []).append((gio(n.get('tu') or n['luc']), gio(n['luc']), chuyen.get(t) or t[5:7]))
    return kq


def theo_nhanh():
    """-> [(số YC, từ ai, sang ai)] vừa đổi. Nhánh không có lần đẩy nào sau lúc giao là nhánh bỏ dở từ trước, không tính."""
    phieu, doi = DP.phieu_mo(), []
    lam = _dang_lam(pl_git.da_biet()['nhanh'], phieu)
    for p in phieu:
        ds = sorted(n for n in lam.get(p['yc_id'], ()) if n[1] >= p['luc'])
        if ds and p['tk'] not in {n[2] for n in ds}:
            doi.append((p, ds[0][2]))  # nhiều người cùng làm thay thì người mở nhánh trước
    if not doi:
        return []
    with ghi() as c:
        # tk=? : chủ dự án vừa đổi người trong lúc đó thì giữ lựa chọn của chủ dự án
        xong = [(p, tk) for p, tk in doi if c.execute("UPDATE dp_phieu SET tk=?,tu_tk=? WHERE id=? AND tt='cho' AND tk=?", (tk, p['tk'], p['id'], p['tk'])).rowcount]
        for p, tk in xong:
            nhat_ky(None, 'Sổ yêu cầu', f"Phiếu YC-{p['yc_id']} giao cho {p['tk']}, {tk} mở nhánh làm thay: tự chuyển từ {p['tk']} sang {tk}")
    return [(p['yc_id'], p['tk'], tk) for p, tk in xong]


pl_git.SAU.append(theo_nhanh)
