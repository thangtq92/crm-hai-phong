"""Sổ của công cụ phát hành: kết quả kiểm theo mã cây git, trạng thái để chạy tiếp, nhật ký từng lần, bảng tổng kết. Không đụng git hay máy chủ."""
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import time

GIU_NHAT_KY = 30


def _doc(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _ghi(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.moi', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + '.moi', p)


def _bam(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def _dau(d):
    return hashlib.sha256(json.dumps({k: v for k, v in d.items() if k != 'dau'}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class So:
    """Bộ kiểm nào đã đạt trên đúng một cây mã, bằng đúng một phiên bản bộ kiểm. Tệp mang tên <mã cây>-<mã bộ kiểm>.json.
    Mỗi lần ghi có dấu băm của toàn nội dung: sửa tay, chép dở, đổi tên tệp thì dấu không khớp và cả sổ bị bỏ, phải kiểm lại từ đầu."""
    def __init__(self, tep):
        self.tep = tep
        m = re.fullmatch(r'([0-9a-f]{40})-([0-9a-f]{12})\.json', os.path.basename(tep))
        assert m, 'tên sổ phải là <mã cây>-<mã bộ kiểm>.json'
        self.trong = dict(cay=m[1], bo_kiem=m[2], muc={}, hong={})
        d = _doc(tep)
        if d and d.get('dau') == _dau(d) and (d.get('cay'), d.get('bo_kiem')) == (m[1], m[2]):
            self.d = d
        else:
            self.d = self.trong
            if os.path.isfile(tep):
                print('Sổ kết quả kiểm không khớp dấu, bỏ và kiểm lại từ đầu', flush=True)

    def dat(self, ten):
        return bool(self.d['muc'].get(ten, {}).get('dat'))

    def ghi(self, kq, tu=None):
        """kq: Kq của chay_kiem.py. Bộ hỏng cũng ghi lại: đạt ở lượt sau thì bảng tổng kết nói rõ là đã từng hỏng.
        tu: lúc đạt trên bản mã trước, khi dùng lại kết quả vì mọi tệp bộ đó đọc còn nguyên."""
        if kq.dat:
            self.d['muc'][kq.ten] = dict(dat=True, phep=kq.phep, giay=round(kq.giay, 1), cpu=round(kq.cpu, 1), luc=time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(tu)), cuoi=kq.cuoi(), **({'dung_lai': True} if tu else {}))
        else:
            self.d['muc'].pop(kq.ten, None)
            self.d['hong'][kq.ten] = self.d['hong'].get(kq.ten, 0) + 1
        self.d['dau'] = _dau(self.d)
        _ghi(self.tep, self.d)

    def xong(self, ds, goi):
        """chot.py gọi khi mọi bộ trong ds đã đạt và gói đã đóng: nhớ đủ danh sách bộ và dấu băm của gói."""
        self.d['xong'] = dict(ds=sorted(ds), goi=_bam(goi))
        self.d['dau'] = _dau(self.d)
        _ghi(self.tep, self.d)

    def du(self, goi):
        """Đã đạt đủ danh sách, và gói đang có đúng là gói đóng lúc đó."""
        x = self.d.get('xong')
        return bool(x and all(self.dat(t) for t in x['ds']) and os.path.isfile(goi) and _bam(goi) == x['goi'])

    def dung_lai(self):
        return [k for k, v in self.d['muc'].items() if v.get('dung_lai')]

    def phep(self):
        return sum(v.get('phep') or 0 for v in self.d['muc'].values())

    def chap_chon(self):
        """Bộ từng hỏng rồi mới đạt trên cùng một mã: có thể do máy bận, cũng có thể là lỗi lúc có lúc không."""
        return {k: n for k, n in self.d['hong'].items() if self.dat(k)}

    def it_di(self, truoc):
        """So với bản đã lên lần trước: bộ nào mất, bộ nào ít phép hơn."""
        ra = []
        for ten, n in (truoc or {}).items():
            nay = self.d['muc'].get(ten)
            if not nay:
                ra.append(f'{ten}: lần trước có, lần này không thấy')
            elif n and (nay.get('phep') or 0) < n:
                ra.append(f"{ten}: {nay.get('phep') or 0} phép, lần trước {n}")
        return ra


def ma_bo_kiem(*tep_va_chu):
    """Mã phiên bản bộ kiểm: những thứ ảnh hưởng tới kết quả mà không nằm trong cây git (bản Python, dữ liệu mẫu, công cụ chụp)."""
    h = hashlib.sha256()
    for x in tep_va_chu:
        if os.path.isdir(x):
            for g, thu, tep in os.walk(x):
                thu.sort()
                for f in sorted(tep):
                    st = os.stat(os.path.join(g, f))
                    h.update(f'{os.path.relpath(os.path.join(g, f), x)}|{st.st_size}|{int(st.st_mtime)}\n'.encode())
        elif os.path.isfile(x):
            with open(x, 'rb') as f:
                h.update(f.read())
        else:
            h.update(str(x).encode())
        h.update(b'\0')
    return h.hexdigest()[:12]


class TrangThai:
    """Lần phát hành đang dở: lời gọi, bước đã qua, mã lượt chuyển bản. Dùng cho --tiep."""
    def __init__(self, thu):
        self.tep = os.path.join(thu, 'dang-do.json')

    def doc(self):
        return _doc(self.tep)

    def ghi(self, **d):
        _ghi(self.tep, (self.doc() or {}) | d)

    def xoa(self):
        if os.path.isfile(self.tep):
            os.remove(self.tep)


# ---------- Màn hình và nhật ký ----------
_BI_MAT = re.compile(r'(?i)\b(mat[_ -]?khau|mật khẩu|password|passwd|token|secret|api[_-]?key|khoa_mo|authorization|cookie)(["\']?\s*[:=]\s*)("[^"]*"|\'[^\']*\'|\S+)')


_DIA_CHI = re.compile(r'(?:[\w.-]+@)?(?<![\d.])(?!127\.0\.0\.1|0\.0\.0\.0)(?:\d{1,3}\.){3}\d{1,3}(?![\d.]*\d)|\b(?:root|ubuntu|admin)@[\w.-]+')
_TEP_KHOA = re.compile(r'(?:[A-Za-z]:|~|/)?[^\s"\'|]*[\\/]\.ssh[\\/][^\s"\'|,;)]+')


def che(s):
    """Bỏ bí mật, địa chỉ máy chủ, đường dẫn tệp khóa. Dùng cho cả màn hình lẫn nhật ký, vì màn hình có lúc đang chiếu cho người ngoài xem."""
    s = _BI_MAT.sub(r'\1\2‹che›', s)
    s = _TEP_KHOA.sub('‹tệp khóa›', _DIA_CHI.sub('máy chủ', s))
    return re.sub(r'-----BEGIN [^-]*KEY-----.*?(-----END [^-]*KEY-----|$)', '‹che khóa›', s, flags=re.S)


def so_vn(x, le=1):
    return f'{x:,.{le}f}'.replace(',', ' ').replace('.', ',')


class Ra(io.TextIOBase):
    """Chữ các hàm cũ in ra: vào cả màn hình lẫn nhật ký."""
    def __init__(self, nk):
        self.nk, self.con = nk, ''

    def write(self, s):
        *d, self.con = (self.con + s).split('\n')
        for x in d:
            self.nk.noi('      ' + x if x.strip() else '')
        return len(s)


class NhatKy:
    def __init__(self, thu, ra=None):
        os.makedirs(thu, exist_ok=True)
        goc = os.path.join(thu, time.strftime('%Y-%m-%d_%H%M%S'))
        self.tep, i = goc + '.log', 1
        while os.path.exists(self.tep):
            i += 1
            self.tep = f'{goc}-{i}.log'
        self.ra = ra or sys.stdout
        self.f = open(self.tep, 'w', encoding='utf-8', newline='\n')
        for f in sorted(x for x in os.listdir(thu) if re.fullmatch(r'\d{4}-\d\d-\d\d_\d{6}(-\d+)?\.log', x))[:-GIU_NHAT_KY]:
            try:
                os.remove(os.path.join(thu, f))
            except OSError:
                pass

    def ghi(self, s):
        """Chỉ vào nhật ký."""
        self.f.write(time.strftime('%H:%M:%S ') + che(str(s)).rstrip() + '\n')
        self.f.flush()

    def noi(self, s='', dau='\n'):
        """Ra màn hình và vào nhật ký."""
        print(che(str(s)), end=dau, file=self.ra, flush=True)
        if str(s).strip():
            self.ghi(s)


class Buoc:
    """Đo và in từng bước: [2/7] tên, OK hay HỎNG, số giây."""
    def __init__(self, nk, ds):
        self.nk, self.ds, self.do = nk, ds, []  # do: (tên, chữ kết quả, giây)

    def chay(self, i, f, bo_qua=''):
        ten = self.ds[i - 1]
        self.nk.noi(f"[{i}/{len(self.ds)}] {ten:<44} {time.strftime('%H:%M:%S')}")
        if bo_qua:
            self.do.append((ten, 'để sau', 0.0))
            return self.nk.noi(f'      chưa làm: {bo_qua}')
        bd = time.time()
        try:
            r = f()
        except BaseException:
            self.do.append((ten, 'HỎNG', time.time() - bd))
            self.nk.noi(f'      HỎNG  {so_vn(time.time() - bd)} giây')
            raise
        self.do.append((ten, 'OK', time.time() - bd))
        self.nk.noi(f'      OK    {so_vn(time.time() - bd)} giây')
        return r

    def bang(self, dong):
        """Bảng tổng kết. dong: [(nhãn, giá trị)]"""
        self.nk.noi('')
        self.nk.noi('TỔNG KẾT ' + dt.datetime.now().strftime('%d/%m/%Y %H:%M'))
        for a, b in dong:
            if b not in ('', None):
                self.nk.noi(f'  {a + ":":<24}{b}')
        self.nk.noi('  Thời gian từng bước:')
        for i, (ten, kq, giay) in enumerate(self.do, 1):
            self.nk.noi(f'    [{i}/{len(self.ds)}] {ten:<44}{kq:<8}{so_vn(giay):>8} giây')
        if self.do:
            t = max(self.do, key=lambda x: x[2])
            tong = sum(x[2] for x in self.do)
            self.nk.noi(f'  {"Tổng:":<24}{int(tong // 60)} phút {int(tong % 60)} giây. Lâu nhất: {t[0]} ({so_vn(t[2])} giây)')
        self.nk.noi(f'  {"Nhật ký:":<24}{self.nk.tep}')
