"""Chỉ mục và cách chấm điểm của ô Tìm chức năng: câu hỏi lời thường vào, màn và phần trong màn khớp nhất ra. Chỉ bằng luật, không gọi AI, không biết ai đang hỏi (quyền xét ở tim_chuc_nang.py).
Tên, mô tả màn lấy ở man_hinh.py; lối tắt và chữ hay gõ đọc thẳng từ js/chuc-nang.js nên hộp tìm và máy chủ dùng chung một danh mục, thêm ở đó là đủ."""
import collections
import math
import os
import re

from . import ct_vet, man_du_an, man_hinh, nen

_DONG = re.compile(r"^    '([a-z0-9-]+)': \[(.*)\],$", re.M)
_PHU = re.compile(r"\['([^']+)', '([^']+)'(?:, '([^']*)')?(?:, '([^']*)')?\]")
_HAY = re.compile(r"'([a-z0-9-]+)': '([^']*)'")
# Chữ của câu hỏi, không nói lên chức năng nào. Cụm dài xét trước
_THUA = [c.split() for c in ('lam the nao de', 'bang cach nao', 'o cho nao', 'nam o dau', 'vao dau de', 'o muc nao', 'o man nao', 'lam the nao', 'lam sao de', 'chuc nang nay', 'chuc nang', 'tinh nang', 'man hinh', 'o dau', 'cho nao', 'muc nao', 'man nao', 'lam sao',
                            'vao dau', 'the nao', 'nhu nao', 'toi muon', 'minh muon', 'muon xem', 'giup toi', 'giup minh', 'cho toi', 'cho minh', 'cho em', 'em muon', 'can tim', 'nam dau')]
_LE = set('o dau nao la gi thi ma de nay do a nhi vay ha muon xem tim vao mo can em voi duoc khong co cac nhung cua cho trong tren toi minh man cai'.split())
TEN, HAY, MO, NGUONG = 6, 4, 2, .6  # khớp ở tên, chữ hay gõ, mô tả; phần câu hỏi tối thiểu phải khớp
_nho = {}


def chu(s):
    return re.findall(r'[a-z0-9]+', nen.khong_dau(s))


def tu_hoi(cau):
    """Các chữ có nghĩa của câu hỏi, theo thứ tự gõ, mỗi chữ một lần. Bỏ hết mà không còn gì thì giữ nguyên câu."""
    goc, ra, i = chu(cau), [], 0
    while i < len(goc):
        cum = next((c for c in _THUA if goc[i:i + len(c)] == c), None)
        if cum:
            i += len(cum)
            continue
        if goc[i] not in _LE:
            ra.append(goc[i])
        i += 1
    return list(dict.fromkeys(ra or goc))


def _doc(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return f.read()


def _dung():
    js, tt = _doc(nen.LOI, 'web', 'js', 'chuc-nang.js'), _doc(nen.GOC, 'trung_tam', 'web', 'js', 'khoi-dong.js')
    khoi = lambda ten: (js.split(f'const {ten} = {{', 1) + [''])[1].split('\n  };', 1)[0]  # noqa: E731
    phu, hay = {k: {m: _PHU.findall(ds) for m, ds in _DONG.findall(khoi(t))} for k, t in (('da', 'PHU_DA'), ('tt', 'PHU_TT'))}, dict(_HAY.findall(khoi('HAY_GO')))
    ds = []
    for m, noi in man_du_an.bang().items():
        if m not in man_hinh.MAN:
            continue
        ten, mo, hinh = man_hinh.MAN[m][:3]
        for khu in ('tt', 'da'):
            if not (set(noi) - {'tt'} if khu == 'da' else 'tt' in noi):
                continue
            ds.append({'man': m, 'khu': khu, 'ten': ten, 'the': '', 'duoi': '', 'quyen': '', 'icon': hinh, 'o': (chu(ten), chu(hay.get(m, '')), chu(mo))})
            ds += [{'man': m, 'khu': khu, 'ten': t, 'the': q, 'duoi': ten, 'quyen': can, 'icon': hinh, 'o': (chu(t), chu(tu), chu(ten))} for t, q, tu, can in phu[khu].get(m, ())]
    dem = collections.Counter(w for e in ds for w in {w for o in e['o'] for w in o})
    nhom = {k: {m for _, x in ct_vet.chuoi_js(tt, k) for m in x} for k in ('NHOM_QT', 'NHOM_ND')}
    return {'ds': ds, 'dem': dem, 'qt': nhom['NHOM_QT'] | {'thong-bao'}, 'nd': nhom['NHOM_ND']}


def lay():
    """Chỉ mục, dựng lại khi danh mục hoặc bảng màn đổi."""
    from . import huong_dan
    f = huong_dan.lay('quyen-bai.json')
    dau = id(f[0]) if f else 0, *(os.stat(os.path.join(*p)).st_mtime_ns for p in ((nen.LOI, 'web', 'js', 'chuc-nang.js'), (nen.GOC, 'trung_tam', 'web', 'js', 'khoi-dong.js')))
    if _nho.get('dau') != dau:
        _nho.update(cm=_dung(), dau=dau)
    return _nho['cm']


def _khop(t, o):
    """1 đúng cả chữ, 0,6 mới gõ phần đầu chữ, 0 không khớp."""
    return 1 if t in o else .6 if len(t) > 2 and any(w.startswith(t) for w in o) else 0


def tim(cau, nhieu=40):
    """[(điểm, mục)] xếp từ khớp nhất. Không kể thứ tự chữ; chữ hiếm nặng hơn chữ hay gặp; hai chữ đứng liền như câu hỏi thì cộng thêm."""
    cm, tu = lay(), tu_hoi(cau)
    nang = {t: math.log(1 + len(cm['ds']) / (1 + cm['dem'][t])) for t in tu}
    tong, ra = sum(nang.values()), []
    for e in cm['ds']:
        diem = co = 0
        for t in tu:
            d = max(h * _khop(t, o) for h, o in zip((TEN, HAY, MO), e['o']))
            diem, co = diem + d * nang[t], co + (nang[t] if d else 0)
        if not tong or co < NGUONG * tong:
            continue
        for a, b in zip(tu, tu[1:]):
            diem += max((h * .5 for h, o in zip((TEN, HAY, MO), e['o']) if (a, b) in zip(o, o[1:])), default=0) * (nang[a] + nang[b])
        diem *= co / tong
        diem += TEN * .5 * sum(nang.get(w, 0) for w in e['o'][0]) / len(e['o'][0])  # tên càng trùng trọn với câu hỏi càng lên đầu
        ra.append((round(diem, 4), e))
    ra.sort(key=lambda x: (-x[0], bool(x[1]['the'])))
    return ra[:nhieu]
