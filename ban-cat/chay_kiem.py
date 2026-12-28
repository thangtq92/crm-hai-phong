"""Chạy nhiều bộ kiểm cùng lúc mà không làm máy quá tải. Dùng chung cho chot.py và phat_hanh.py. Chỉ Windows.

Mỗi bộ là một Bo. Bộ kế tiếp chỉ mở khi máy còn sức: CPU, RAM, cổng mạng. Bộ lâu mở trước, bộ mot_minh chạy sau cùng, không ai chạy cùng.
Cả cây tiến trình của một bộ nằm trong một nhóm của Windows: đo được đúng giây CPU đã dùng, chương trình này chết thì máy thử chết theo, không sót.
"""
import ctypes
import os
import re
import subprocess
import tempfile
import time
from ctypes import wintypes as w
from dataclasses import dataclass, field, replace

K = ctypes.WinDLL('kernel32', use_last_error=True)
K.CreateJobObjectW.restype = w.HANDLE
IT_NHAT, NHIEU_NHAT = 4, 16  # luôn để ít nhất 4 bộ chạy cho khỏi đứng; quá 16 bộ thì phép kiểm có đo giờ hỏng ngẫu nhiên (đo 27/12)
CPU_CAO, RAM_THAP, CONG_NHIEU = 90, 1300, 11000  # %; MB còn trống; số cổng đang chờ nhả (Windows có 16384)


@dataclass
class Bo:
    ten: str
    lenh: list
    cwd: str
    env: dict = field(default_factory=dict)  # phần thêm vào môi trường
    uoc: float = 20  # giây dự tính, chỉ để xếp thứ tự
    het_gio: int = 300
    mot_minh: bool = False
    nang: int = 1  # chiếm mấy chỗ trong số bộ chạy cùng lúc: bộ mở ba trình duyệt nặng bằng ba bộ thường
    chay_lai: str = ''  # lệnh PowerShell chạy lại riêng bộ này
    soi: bool = False  # chỉ soi trước cho mau biết hỏng, sẽ được chạy lại trong bộ đủ: không ghi sổ, không tính số phép


@dataclass
class Kq:
    ten: str
    dat: bool
    giay: float
    cpu: float
    phep: int | None
    ra: str
    het_gio: bool = False

    def cuoi(self):
        d = [x for x in self.ra.splitlines() if x.strip()]
        return d[-1].strip()[:150] if d else 'không in gì'

    def hong(self):
        """Những dòng nói rõ hỏng ở đâu."""
        d = [x for x in self.ra.splitlines() if x.strip()]
        return [x.strip()[:220] for x in ([x for x in d if re.search(r'HỎNG|SAI |Error', x)][:8] or d[-8:])]


def dem_phep(ra):
    """Số phép kiểm đạt đọc từ dòng tổng kết; None nếu bộ không nói."""
    if 'XEM MÀN' in ra:
        return len(re.findall(r'^đạt ', ra, re.M))
    for d in reversed([x for x in ra.splitlines() if x.strip()][-6:]):
        if m := re.search(r'(\d+)/\d+ (?:phép kiểm )?đạt|Đạt (?:hết )?(\d+)|Đúng (\d+)|(\d+) đạt|(\d+) tên', d):
            return int(next(x for x in m.groups() if x))
    return None


def cong_trong(tu=0, den=0):
    """Một cổng đang trống. Có khoảng thì chọn trong khoảng đó."""
    import socket
    for c in (range(tu, den) if tu else (0,)):
        with socket.socket() as s:
            if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
                s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                s.bind(('127.0.0.1', c))
                return s.getsockname()[1]
            except OSError:
                continue
    raise RuntimeError(f'Không còn cổng trống trong khoảng {tu} tới {den}')


# ---------- Sức máy ----------
class May:
    def __init__(self):
        self.cu, self.luc, self.cho_nha, self.hoi = self._gio(), time.time(), 0, 0.0

    @staticmethod
    def _gio():
        a = [ctypes.c_int64() for _ in range(3)]
        K.GetSystemTimes(*[ctypes.byref(x) for x in a])
        return [x.value for x in a]  # nghỉ, nhân (gồm cả nghỉ), người dùng

    def cpu(self):
        """% CPU bận từ lần hỏi trước tới giờ."""
        nay, cu = self._gio(), self.cu
        tong = nay[1] + nay[2] - cu[1] - cu[2]
        if tong <= 0:
            return 100.0
        self.cu = nay
        return 100 * (1 - (nay[0] - cu[0]) / tong)

    @staticmethod
    def ram():
        class M(ctypes.Structure):
            _fields_ = [('dai', w.DWORD), ('tai', w.DWORD)] + [(x, ctypes.c_uint64) for x in ('tong', 'trong', 'c', 'd', 'e', 'f', 'g')]
        m = M(dai=ctypes.sizeof(M))
        K.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.trong // 1048576

    def cong(self):
        """Số cổng Windows đang chờ nhả. netstat tốn nửa giây nên 8 giây mới hỏi một lần."""
        if time.time() - self.hoi > 8:
            self.cho_nha = subprocess.run(['netstat', '-an', '-p', 'tcp'], capture_output=True, text=True, errors='replace').stdout.count('TIME_WAIT')
            self.hoi = time.time()
        return self.cho_nha

    def con_suc(self):
        if time.time() - self.luc < 1:  # đo trong khoảng quá ngắn thì số nhảy lung tung
            return False
        cpu, self.luc = self.cpu(), time.time()
        return cpu < CPU_CAO and self.ram() > RAM_THAP and self.cong() < CONG_NHIEU


# ---------- Một bộ đang chạy ----------
class _Dem(ctypes.Structure):
    _fields_ = [(x, ctypes.c_int64) for x in ('nguoi', 'nhan', 'a', 'b')] + [(x, w.DWORD) for x in ('loi', 'tong', 'song', 'dut')]


class _Han(ctypes.Structure):
    _fields_ = [('a', ctypes.c_int64 * 2), ('co', w.DWORD), ('b', ctypes.c_size_t * 2), ('c', w.DWORD), ('d', ctypes.c_size_t), ('e', w.DWORD), ('f', w.DWORD),
                ('g', ctypes.c_uint64 * 6), ('h', ctypes.c_size_t * 4)]


def _co_cong(bo, tranh):
    """Điền {CONG} trong lệnh và môi trường bằng một cổng trống, tìm ngay lúc mở bộ kiểm."""
    if not any('{CONG}' in str(x) for x in (*bo.lenh, *bo.env.values())):
        return bo, 0
    c = next(x for x in (cong_trong(8810 + i, 8900) for i in range(80)) if x not in tranh)
    return replace(bo, lenh=[x.replace('{CONG}', str(c)) for x in bo.lenh], env={k: v.replace('{CONG}', str(c)) for k, v in bo.env.items()}), c


class _Dang:
    def __init__(self, bo, tam, i, tranh=()):
        bo, self.cong = _co_cong(bo, tranh)
        self.bo, self.log = bo, open(os.path.join(tam, f'{i}.txt'), 'w+', encoding='utf-8', errors='replace')
        self.nhom = K.CreateJobObjectW(None, None)
        h = _Han(co=0x2000)  # chương trình này chết thì cả nhóm chết theo
        assert K.SetInformationJobObject(w.HANDLE(self.nhom), 9, ctypes.byref(h), ctypes.sizeof(h)), ctypes.get_last_error()
        self.bd = time.time()
        # Mở ở thế đứng yên, đưa vào nhóm rồi mới cho chạy, để không tiến trình con nào lọt ra ngoài
        self.p = subprocess.Popen(bo.lenh, cwd=bo.cwd, env={**os.environ, **bo.env}, stdin=subprocess.DEVNULL, stdout=self.log, stderr=subprocess.STDOUT, creationflags=0x4)
        try:
            assert K.AssignProcessToJobObject(w.HANDLE(self.nhom), w.HANDLE(int(self.p._handle))), ctypes.get_last_error()
        finally:
            ctypes.WinDLL('ntdll').NtResumeProcess(w.HANDLE(int(self.p._handle)))

    def xong(self):
        """Kq nếu đã xong hoặc quá giờ, None nếu còn chạy."""
        het = time.time() - self.bd > self.bo.het_gio
        if self.p.poll() is None and not het:
            return None
        giay, d = time.time() - self.bd, _Dem()
        K.QueryInformationJobObject(w.HANDLE(self.nhom), 1, ctypes.byref(d), ctypes.sizeof(d), None)
        het = self.p.poll() is None
        K.TerminateJobObject(w.HANDLE(self.nhom), 1)
        self.p.wait(20)
        K.CloseHandle(w.HANDLE(self.nhom))
        self.log.seek(0)
        ra = self.log.read()
        self.log.close()
        dat = not het and self.p.returncode == 0
        return Kq(self.bo.ten, dat, giay, (d.nguoi + d.nhan) / 1e7, dem_phep(ra) if dat else None, ra + (f'\nQuá {self.bo.het_gio} giây, đã dừng' if het else ''), het)


def chay(ds, bao=lambda kq: None, dung_som=False, nhieu_nhat=NHIEU_NHAT, may=None):
    """Chạy mọi Bo trong ds, gọi bao(kq) ngay khi từng bộ xong. dung_som: có bộ hỏng thì không mở thêm bộ mới, chờ các bộ đang chạy xong.
    Trả [Kq] theo thứ tự xong; bộ chưa mở thì không có mặt."""
    may, tam = may or May(), tempfile.mkdtemp(prefix='chot-log-')
    cho = sorted((b for b in ds if not b.mot_minh), key=lambda b: -b.uoc)
    rieng, dang, ra, i, mo_luc = [b for b in ds if b.mot_minh], [], [], 0, 0.0
    try:
        while cho or rieng or dang:
            for d in list(dang):
                if kq := d.xong():
                    dang.remove(d)
                    ra.append(kq)
                    bao(kq)
            if dung_som and any(not k.dat for k in ra):
                cho, rieng = [], []
            ke = cho or (rieng if not dang else [])
            # Vừa mở xong một bộ thì đợi nó lên tải rồi mới đo sức máy, không thì mở dồn một lúc
            cho_day = sum(d.bo.nang for d in dang)
            if ke and (not dang or cho_day + ke[0].nang <= nhieu_nhat) and (cho_day < IT_NHAT or time.time() - mo_luc > 1.5 and may.con_suc()):
                dang.append(_Dang(ke.pop(0), tam, i, [d.cong for d in dang]))
                i, mo_luc = i + 1, time.time()
                continue
            time.sleep(.15)
    finally:
        for d in dang:  # bị ngắt giữa chừng: tắt đúng những gì mình mở
            K.TerminateJobObject(w.HANDLE(d.nhom), 1)
            d.log.close()
        for f in os.listdir(tam):
            try:
                os.remove(os.path.join(tam, f))
            except OSError:
                pass
        try:
            os.rmdir(tam)
        except OSError:
            pass
    return ra


def lenh_lai(bo, ra):
    """Lệnh chạy lại riêng bộ hỏng; bộ chia nhóm thì chỉ đúng nhóm hỏng."""
    nhom = sorted(set(re.findall(r'HỎNG \[(\w+)\]', ra)))
    dau, giua, _ = bo.chay_lai.partition("'kiem_tra.py' ")
    return dau + giua + ' '.join(nhom) if nhom and giua else bo.chay_lai


def chay_va_bao(ds, so=None, dung_som=False, lai='', nho=None):
    """Chạy ds, in kết quả từng bộ ngay khi xong, ghi vào sổ. Bộ đã đạt trong sổ (cùng mã, cùng bộ kiểm) thì không chạy lại.
    nho: Nho của nho_kiem.py; bộ mà mọi tệp nó đọc không đổi từ lần đạt trước thì dùng lại kết quả đó.
    lai: tên bộ được chạy riêng lại đúng một lần khi chỉ mình nó hỏng. Trả ([Kq], tên bộ hỏng, tên bộ chưa chạy)."""
    san, co = [b.ten for b in ds if so and so.dat(b.ten)], {b.ten: b for b in ds}
    if san:
        print(f'{len(san)} bộ đã đạt trên đúng mã này, không chạy lại', flush=True)
    lai_dung = {b.ten: x for b in ds if nho and b.ten not in san and (x := nho.con_dung(b))}
    for t, x in lai_dung.items():
        san.append(t)
        if so and not co[t].soi:
            so.ghi(Kq(t, True, x['giay'], x['cpu'], x['phep'], x['cuoi']), x['luc'])
    if lai_dung:
        print(f'{len(lai_dung)} bộ dùng lại kết quả, vì mọi tệp mã bộ đó đọc còn nguyên từ lần đạt trước: ' + ', '.join(lai_dung), flush=True)

    def bao(k):
        if so and not co[k.ten].soi:
            so.ghi(k)
        if nho and k.dat:
            nho.ghi(co[k.ten], k)
        print(f"{'ĐẠT ' if k.dat else 'HỎNG'} {k.ten} ({'quá giờ' if k.het_gio else f'{k.giay:.0f} giây'}, CPU {k.cpu:.0f}): {k.cuoi()}", flush=True)
        if not k.dat:
            print('\n'.join('    ' + x for x in k.hong()) + '\n    Chạy lại riêng: ' + lenh_lai(co[k.ten], k.ra), flush=True)
    mo = lambda ds: [replace(b, env={**b.env, **nho.moi_truong(b)}) for b in ds] if nho else ds
    kq = {k.ten: k for k in chay(mo([b for b in ds if b.ten not in san]), bao, dung_som)}
    if lai and [k.ten for k in kq.values() if not k.dat] == [lai]:
        print(lai, 'chạy riêng lại', flush=True)
        kq |= {k.ten: k for k in chay(mo([co[lai]]), bao)}
        if dung_som and kq[lai].dat:  # các bộ bị hoãn vì bộ này hỏng thì chạy nốt
            kq |= {k.ten: k for k in chay(mo([b for b in ds if b.ten not in san and b.ten not in kq]), bao, dung_som)}
    return list(kq.values()), [t for t, k in kq.items() if not k.dat], [t for t in co if t not in san and t not in kq]


def nhom_doi(tep, nhom, nhieu=8):
    """Nhóm kiểm lõi mang tên tệp vừa đổi, để soi trước: loi/kiem/x.py, loi/crm/api_x.py, loi/web/js/x.js đều là nhóm x."""
    ra = []
    for f in tep:
        if f.startswith('loi/') and (t := os.path.splitext(os.path.basename(f))[0].removeprefix('api_').replace('-', '_')) in nhom and t not in ra:
            ra.append(t)
    return ra[:nhieu]


def dich_san(noi, *thu_muc):
    """Dịch sẵn mã Python một lần, để ở noi, ngoài cây mã. Không có bước này thì mỗi lần mở máy thử phải dịch lại hơn trăm tệp (2 giây CPU, gần 300 lần một lượt kiểm).
    Trả về phần môi trường để tiến trình con dùng. Tệp mã đổi sau đó thì Python tự dịch lại tệp ấy, nên bài kiểm vẫn chạy đúng mã đang có."""
    import sys
    mt = {k: v for k, v in os.environ.items() if k != 'PYTHONDONTWRITEBYTECODE'} | {'PYTHONPYCACHEPREFIX': noi}
    lib = os.path.dirname(os.__file__)
    ds = [x for x in (lib, *thu_muc) if os.path.isdir(x)]
    r = subprocess.run([sys.executable, '-X', 'utf8', '-m', 'compileall', '-q', '-j', '4', '-x', r'[\\/](test|idlelib|tkinter|turtledemo|ensurepip|site-packages)[\\/]', *ds], env=mt, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        print('Dịch sẵn chưa trọn (không ảnh hưởng kết quả kiểm):', (r.stdout + r.stderr).strip()[-300:])
    return {'PYTHONPYCACHEPREFIX': noi}
