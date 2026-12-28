"""Phòng Media: lịch làm một loạt video, tính lùi từ ngày đăng. Bỏ Chủ nhật và ngày nghỉ, không dồn quá sức một người trong một ngày.

Số ngày mỗi bước và sức làm mỗi ngày là mức tự đặt. Không đụng dữ liệu; màn hình đưa ngày nghỉ vào.
"""
import datetime as dt

VAI = {'viet': 'Người viết', 'duyet': 'Người duyệt', 'quay': 'Người quay', 'dung': 'Người dựng', 'dang': 'Người đăng'}
BUOC = [('kich_ban', 'Viết kịch bản', 'viet'), ('duyet_kb', 'Duyệt kịch bản', 'duyet'), ('quay', 'Chuẩn bị và quay, tạo hình', 'quay'), ('dung', 'Dựng video', 'dung'), ('duyet', 'Duyệt bản cuối', 'duyet'), ('dang', 'Đăng', 'dang')]
SUC = {'viet': 3, 'duyet': 6, 'quay': 4, 'dung': 2, 'dang': 6}  # một người làm được mấy video một ngày
_NGAY = {'': (1, 1, 1, 1, 1, 1), 'hd_phan_mem': (1, 1, 1, 1, 1, 1), 'case_b2b': (2, 2, 3, 3, 2, 1), 'thong_so_3d': (2, 1, 3, 2, 2, 1), 'khach_ke': (1, 1, 2, 1, 2, 1), 'lam_ra': (1, 1, 2, 1, 1, 1), 'xem_nha': (1, 1, 2, 1, 1, 1), 'hau_truong': (1, 1, 2, 1, 1, 1)}
NHIEU_NHAT = 60


def _ngay(s):
    return s if isinstance(s, dt.date) else dt.date.fromisoformat(str(s)[:10])


class _Lich:
    """Các ngày làm việc từ hôm nay, và sức còn lại của từng vai trong từng ngày."""
    def __init__(self, dau, so, nghi):
        self.ngay, d = [], dau
        while len(self.ngay) < so:
            if d.weekday() != 6 and d.isoformat() not in nghi:
                self.ngay.append(d)
            d += dt.timedelta(1)
        self.dung = {}

    def trong(self, vai, a, b):
        return all(self.dung.get((vai, i), 0) < SUC[vai] for i in range(a, b + 1))

    def giu(self, vai, a, b):
        for i in range(a, b + 1):
            self.dung[vai, i] = self.dung.get((vai, i), 0) + 1


def _lui(lich, moc, can):
    """Xếp một video lùi từ ngày đăng thứ `moc`. None nếu phải bắt đầu trước hôm nay."""
    kq, het = [], moc
    for (_, _, vai), n in zip(reversed(BUOC), reversed(can), strict=True):
        while het - n + 1 >= 0 and not lich.trong(vai, het - n + 1, het):
            het -= 1
        if het - n + 1 < 0:
            return None
        kq.append((vai, het - n + 1, het))
        het -= n
    return kq[::-1]


def _tien(lich, can, moc):
    """Xếp một video tiến từ hôm nay, đăng không sớm hơn ngày thứ `moc`."""
    kq, tu = [], 0
    for (khoa, _, vai), n in zip(BUOC, can, strict=True):
        tu = max(tu, moc) if khoa == 'dang' else tu
        while not lich.trong(vai, tu, tu + n - 1):
            tu += 1
        kq.append((vai, tu, tu + n - 1))
        tu += n
    return kq


def lap(han_dang, so_ban, nhip, dang, hom_nay, nghi=()):
    """[{ban, buoc, ten, tu, den, vai, dang_ngay, kip}]. Video cuối đăng đúng hạn, các video trước cách đều theo nhịp mỗi tuần. Không kịp thì xếp sớm nhất có thể và đánh dấu kip=False."""
    han, nay, n = _ngay(han_dang), _ngay(hom_nay), max(1, min(NHIEU_NHAT, int(so_ban or 1)))
    nhip, can = max(.25, min(42, float(nhip or 3))), _NGAY.get(dang, _NGAY[''])
    so = max(0, (han - nay).days) + n * 30 + 60
    nghi = {_ngay(x).isoformat() for x in nghi}
    lich = _Lich(nay, so, nghi)
    cuoi = sum(d <= han for d in lich.ngay) - 1
    moc = [cuoi - round((n - 1 - i) * 6 / nhip) for i in range(n)]
    xep = {}
    for i in reversed(range(n)):
        if not (x := _lui(lich, moc[i], can)):
            xep = {}
            break
        xep[i] = x
        for v in x:
            lich.giu(*v)
    if not xep:
        lich, cach = _Lich(nay, so, nghi), 6 / nhip
        truoc = None
        for i in range(n):
            xep[i] = _tien(lich, can, max(0, moc[i]) if truoc is None else max(0, moc[i], round(truoc + min(1, cach))))
            truoc = xep[i][-1][1]
            for v in xep[i]:
                lich.giu(*v)
    kq = []
    for i in range(n):
        ra = lich.ngay[xep[i][-1][2]]
        kq += [dict(ban=i + 1, buoc=k, ten=t, tu=lich.ngay[a].isoformat(), den=lich.ngay[b].isoformat(), vai=v, dang_ngay=ra.isoformat(), kip=ra <= han) for (k, t, _), (v, a, b) in zip(BUOC, xep[i], strict=True)]
    return kq


def _noi(s):
    return f'{s[8:10]}/{s[5:7]}'


def tom_tat(ds, han_dang, hom_nay):
    """{kip, cau, bo_bot, xong_som_nhat}: nói thẳng có kịp không, không kịp thì bỏ gì hoặc dời tới đâu."""
    if not ds:
        return dict(kip=True, cau=[], bo_bot=[], xong_som_nhat='')
    han, ngay = _ngay(han_dang).isoformat(), {x['ban']: x['dang_ngay'] for x in ds}
    tre, xong = [b for b, d in ngay.items() if d > han], max(ngay.values())
    dau = min(x['tu'] for x in ds)
    if not tre:
        cau = [f'Kịp. Bắt đầu viết ngày {_noi(dau)}, video cuối đăng ngày {_noi(xong)}.']
        if dau <= _ngay(hom_nay).isoformat():
            cau.append('Không còn ngày trống nào: trễ một bước là trễ ngày đăng.')
        return dict(kip=True, cau=cau, bo_bot=[], xong_som_nhat=xong)
    con = len(ngay) - len(tre)
    bo = [f'Giữ {con} video đầu, bỏ hoặc dời {len(tre)} video sau.' if con else 'Hạn này không kịp video nào nếu làm đủ các bước.', f'Hoặc dời hạn tới ngày {_noi(xong)}.',
          'Hoặc dùng lại cảnh đã quay để bớt ngày quay. Không bỏ bước duyệt kịch bản và duyệt bản cuối.']
    return dict(kip=False, cau=[f'Không kịp hạn {_noi(han)}: {len(tre)} trên {len(ngay)} video bị trễ, sớm nhất ngày {_noi(xong)} mới xong hết.'], bo_bot=bo, xong_som_nhat=xong)
