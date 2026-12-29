"""Hộp Giao của thẻ Đầu vào: các việc sắp giao gộp với nhau thế nào (pl_chia.py), việc nào chưa rõ chỗ sửa. Chỉ để người giao xem trước, không chặn giao và không gửi đi đâu.

Chỉ mục mã dựng một lần ở tiến trình con (pl_nhom_quet.py) khi có người mở Đầu vào, giữ trong bộ nhớ dạng mảng số nén, tối đa TRAN byte. Mã chỉ đổi khi lên bản, tức là phần mềm mở lại, nên không phải dựng lại."""
import array
import bisect
import json
import logging
import os
import subprocess
import sys
import threading
import time

from . import du_an, nen, pl_chia as C, pl_dau_vao as V, pl_nhom_quet as Q, yc_duyet as Y
from .nen import Loi, route, rows

TRAN = 24_000_000
LAI = 120  # giây chờ sau một lần dựng hỏng
_khoa, _nho = threading.Lock(), {'cm': None, 'hong': -LAI}


class _O:
    """Thay cho dict {cụm: {tệp: số lần}} của pl_chia, chỉ có .get."""
    def __init__(self, tep, ma, dau, o, lan):
        self.tep, self.ma, self.dau, self.o, self.lan = tep, ma, dau, o, lan

    def get(self, cum, thay=None):
        b = Q.bam(cum)
        i = bisect.bisect_left(self.ma, b)
        if i == len(self.ma) or self.ma[i] != b:
            return thay
        return {self.tep[self.o[k]]: self.lan[k] for k in range(self.dau[i], self.dau[i + 1])}


def mo_nen(tho):
    """bytes của pl_nhom_quet.nen_lai -> chỉ mục dùng được cho pl_chia.xep."""
    dong, _, con = tho.partition(b'\n')
    d = json.loads(dong)
    mang, vt = [], 0
    for kieu, n in (('Q', d['cum']), ('I', d['cum'] + 1), ('H', d['muc']), ('H', d['muc'])):
        m = array.array(kieu)
        m.frombytes(con[vt:vt + n * m.itemsize])
        vt += n * m.itemsize
        mang.append(m)
    if vt != len(con) or not d['tep']:
        raise ValueError('chỉ mục thiếu dữ liệu')
    dai = dict(zip(d['tep'], d['dai']))
    return {'o': _O(d['tep'], *mang), 'dai': dai, 'tb': sum(dai.values()) / len(dai)}


def dung():
    """Dựng chỉ mục trong tiến trình con, nhường máy cho việc khác."""
    them = {'creationflags': 0x08004000} if os.name == 'nt' else {'preexec_fn': lambda: os.nice(15)}
    try:
        with subprocess.Popen([sys.executable, '-X', 'utf8', '-B', Q.__file__], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, **them) as p:
            try:
                du_an.tat_theo(p)
                tho = p.stdout.read(TRAN + 1)
                if len(tho) > TRAN or p.wait(120):
                    raise ValueError('chỉ mục quá lớn hoặc đọc mã hỏng')
            finally:
                p.kill()
        _nho['cm'] = mo_nen(tho)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        _nho['hong'] = time.monotonic()
        logging.warning('Chưa dựng được chỉ mục mã', exc_info=True)


def san_sang():
    """Chỉ mục, hoặc None và dựng ngầm. Mỗi lúc một lượt."""
    if not _nho['cm'] and time.monotonic() - _nho['hong'] >= LAI and _khoa.acquire(blocking=False):
        def lam():
            try:
                dung()
            finally:
                _khoa.release()
        threading.Thread(target=lam, daemon=True, name='chi-muc-ma').start()
    return _nho['cm']


def nhom(cm, viec):
    """[{id, hoi, uu}] -> {nhom: [[[mã, mã trùng ý], ...], ...] theo thứ tự nên làm, chua_ro: [[mã, mã trùng ý], ...], ten: {mã: câu ngắn}}."""
    ds = [{'ma': Y.ma(v['id']), 'hoi': v['hoi'], 'muc': v['uu'], 'co': V.doi(v['hoi'], '')['co']} for v in viec]
    r = C.xep(cm, ds)
    mo = set(r['chua_ro'])
    return {'nhom': [g['viec'] for lo in r['luot'] for g in lo], 'chua_ro': [c for g in C.trung(cm, ds) if (c := [v['ma'] for v in g])[0] in mo], 'ten': {Y.ma(v['id']): ' '.join(v['hoi'].split())[:90] for v in viec}}


def _viec(ids):
    ds = rows(nen.db().execute('SELECT id,hoi,uu FROM yc_muc WHERE id IN(SELECT value FROM json_each(?)) ORDER BY uu,doi,id', (json.dumps(ids),)))
    if len(ds) != len(ids):
        raise Loi('Danh sách vừa đổi. Đóng hộp rồi chọn lại')
    return ds


@route('GET', '/tt/api/phong-lap-trinh/nhom', vai=('chu',))
def xem(x):
    """?ids=1,2 -> {nhom, chua_ro, ten}, hoặc {cho: máy còn đang đọc mã, hong: đọc hỏng, lát nữa mới thử lại}. Không kèm ids: chỉ dựng sẵn chỉ mục."""
    V._quyen(x)
    ids, cm = sorted(V._cac_so(x.q.get('ids') or '')), san_sang()
    if ids:
        Y.cac_ma(ids, V.GIAO_TOI_DA)
    if not cm or not ids:
        return {'cho': not cm, 'hong': not cm and not _khoa.locked()}
    return nhom(cm, _viec(ids))
