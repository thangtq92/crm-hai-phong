"""Nhãn của từng lượt truy cập ở màn Nhật ký (su_dung.py): ngoài giờ, vào từ nơi 30 ngày trước đó chưa thấy. Gom địa chỉ cũ của mọi người trong danh sách bằng hai câu hỏi, không hỏi từng dòng."""
import bisect
import json

from .nen import lui_ngay

SOM, MUON = 7, 21  # trước 7:00, từ 21:00 là ngoài giờ
NHIN = 30  # ngày nhìn lại


def mang(ip, la_dt):
    """Phần đầu địa chỉ, để so nơi mới. Điện thoại đổi địa chỉ liên tục khi dùng 4G nên so rộng hơn."""
    if ':' in ip:
        return ':'.join(ip.split(':')[:2 if la_dt else 3]) + ':'
    return '.'.join(ip.split('.')[:2 if la_dt else 3]) + '.'


class _Cu:
    """Những lần đã vào của một người: lượt dùng [(đầu, cuối)] và lần đăng nhập [lúc], của mọi nơi ('') và riêng từng mạng."""
    def __init__(self):
        self.luot, self.vao, self.xa = {}, {}, {}

    def them(self, kho, ip, *v):
        for k in {'', mang(ip, True), mang(ip, False)}:
            kho.setdefault(k, []).append(v if len(v) > 1 else v[0])

    def chot(self):
        for ds in self.vao.values():
            ds.sort()
        for k, ds in self.luot.items():
            ds.sort()
            xa, to = [], ''
            for _, cuoi in ds:  # lần cuối xa nhất trong các lượt tính từ đầu tới đây
                to = max(to, cuoi)
                xa.append(to)
            self.luot[k], self.xa[k] = [d for d, _ in ds], xa

    def co(self, k, tu, toi, truoc):
        """Có lượt nào bắt đầu trước `toi` mà kéo tới từ `tu`, hoặc lần đăng nhập nào trong [tu, truoc)."""
        i = bisect.bisect_left(self.luot.get(k, ()), toi)
        if i and self.xa[k][i - 1] >= tu:
            return True
        ds = self.vao.get(k, ())
        j = bisect.bisect_left(ds, tu)
        return j < len(ds) and ds[j] < truoc


def nhan(db, c, ds):
    """[nhãn của từng lượt trong ds], đúng thứ tự. db: kho Trung tâm (Nhật ký), c: kho thống kê. Người chưa có gì để so thì không gắn nơi mới."""
    xet, nguoi = [r for r in ds if r['ip']], {}
    if xet:
        ai, tu, toi = json.dumps(sorted({r['tk_id'] for r in xet if r['tk_id']})), lui_ngay(NHIN, min(r['dau'] for r in xet)), max(r['dau'] for r in xet)
        for r in c.execute('SELECT tk_id,ip,dau,cuoi FROM phien WHERE tk_id IN(SELECT value FROM json_each(?)) AND cuoi>=? AND dau<?', (ai, tu, toi)):
            o = nguoi.setdefault(r[0], _Cu())
            o.them(o.luot, r[1], r[2], r[3])
        for r in db.execute("SELECT tai_khoan_id,substr(chi_tiet,8),luc FROM nhat_ky WHERE tai_khoan_id IN(SELECT value FROM json_each(?)) AND viec='Đăng nhập' AND luc>=? AND luc<? AND chi_tiet LIKE 'Từ máy %'", (ai, tu, toi)):
            o = nguoi.setdefault(r[0], _Cu())
            o.them(o.vao, r[1], r[2])
        for o in nguoi.values():
            o.chot()
    kq = []
    for r in ds:
        gio = int(r['dau'][11:13])
        la = ['ngoai_gio'] if gio < SOM or gio >= MUON else []
        if r['ip'] and (o := nguoi.get(r['tk_id'])):
            k = lui_ngay(NHIN, r['dau']), r['dau'], lui_ngay(10 / 1440, r['dau'])  # lần đăng nhập mở ra chính lượt này không tính là đã thấy
            if o.co('', *k) and not o.co(mang(r['ip'], r['dt']), *k):
                la.append('noi_moi')
        kq.append(la)
    return kq
