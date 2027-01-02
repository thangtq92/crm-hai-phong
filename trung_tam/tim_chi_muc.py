"""Chỉ mục và cách chấm điểm của ô Tìm chức năng: câu hỏi lời thường vào, màn và phần trong màn khớp nhất ra. Chỉ bằng luật, không gọi AI, không biết ai đang hỏi (quyền xét ở tim_chuc_nang.py).
Tên, mô tả màn lấy ở man_hinh.py; lối tắt và chữ hay gõ đọc thẳng từ js/chuc-nang.js nên hộp tìm và máy chủ dùng chung một danh mục, thêm ở đó là đủ."""
import collections
import math
import os
import re
import unicodedata

from . import ct_vet, man_du_an, man_hinh, nen

_DONG = re.compile(r"^    '([a-z0-9-]+)': \[(.*)\],$", re.M)
_PHU = re.compile(r"\['([^']+)', '([^']+)'(?:, '([^']*)')?(?:, '([^']*)')?\]")
_HAY = re.compile(r"'([a-z0-9-]+)': '([^']*)'")
# Chữ của câu hỏi, không nói lên chức năng nào. Cụm dài xét trước
_THUA = [c.split() for c in ('lam the nao de', 'bang cach nao', 'o cho nao', 'nam o dau', 'vao dau de', 'o muc nao', 'o man nao', 'lam the nao', 'lam sao de', 'chuc nang nay', 'chuc nang', 'tinh nang', 'man hinh', 'o dau', 'cho nao', 'muc nao', 'man nao', 'lam sao',
                            'vao dau', 'the nao', 'nhu nao', 'toi muon', 'minh muon', 'muon xem', 'giup toi', 'giup minh', 'cho toi', 'cho minh', 'cho em', 'em muon', 'can tim', 'nam dau')]
_LE = set('o dau va nao la gi thi ma de nay do a nhi vay ha muon xem tim vao mo can em voi duoc khong co cac nhung cua cho trong tren toi minh man cai phai bi da dang roi hay chua may nhieu se vua'.split())
# Chữ chỉ thời gian, phạm vi: có thì chọn đúng hơn, không khớp cũng không loại màn
_NHE = [c.split() for c in ('hom nay', 'hom qua', 'ngay mai', 'thang nay', 'thang truoc', 'tuan nay', 'tuan truoc', 'tuan toi', 'bao nhieu', 'danh sach', 'he thong', 'cong ty', 'ca nhom', 'moi nguoi', 'nguoi', 'ai', 'thang', 'tuan', 'ngay')]
_TOI = {'toi', 'em', 'minh'}  # người hỏi nói về chính mình thì màn của riêng mình lên trước
_CUA_TOI = {'phieu-luong', 'ho-so-toi', 'trang-toi', 'don-tu', 'cham-cong', 'viec'}
_SAU = {'cho', 'cua', 'trong'}  # phần đứng sau là bổ nghĩa: "giao việc cho nhân viên" hỏi về giao việc
NHE, LA, PHU, KHAC_DAU, RIENG, CUA_MINH = .3, .35, .6, .4, 1.3, 1.8  # hệ số: chữ thời gian; chữ không màn nào có; phần bổ nghĩa; chữ giống nhau mà khác dấu; màn của riêng mình khi câu có tôi, khi câu có của tôi
TEN, HAY, MO, NGUONG, NGUONG_CUM = 6, 4, 2, .6, .35  # khớp ở tên, chữ hay gõ, mô tả; phần câu hỏi tối thiểu phải khớp; khi đã khớp trọn một cụm hai chữ liền nhau ở tên, chữ hay gõ
_nho = {}


def dau_chu(s):
    """Các chữ còn nguyên dấu, cùng số chữ, cùng thứ tự với chu(s)."""
    return re.findall(r'[^\W_]+', unicodedata.normalize('NFC', str(s).lower()))


def chu(s):
    return [nen.khong_dau(w) for w in dau_chu(s)]


def tu_hoi(cau):
    """{chữ có nghĩa: hệ số} của câu hỏi, theo thứ tự gõ. Bỏ hết mà không còn gì thì giữ nguyên câu."""
    goc, ra, i, he = chu(cau), {}, 0, 1
    while i < len(goc):
        if cum := next((c for c in _THUA if goc[i:i + len(c)] == c), None):
            i += len(cum)
            continue
        nhe = next((c for c in _NHE if goc[i:i + len(c)] == c), None)
        he = PHU if goc[i] in _SAU and ra else he
        for t in nhe or goc[i:i + 1]:
            if nhe or t not in _LE:
                ra[t] = max(ra.get(t, 0), min(he, NHE) if nhe else he)
        i += len(nhe or 'x')
    return ra or dict.fromkeys(goc, 1)


def _doc(*p):
    with open(os.path.join(*p), encoding='utf-8') as f:
        return f.read()


def _dung():
    js, tt = _doc(nen.LOI, 'web', 'js', 'chuc-nang.js'), _doc(nen.GOC, 'trung_tam', 'web', 'js', 'khoi-dong.js')
    khoi = lambda ten: (js.split(f'const {ten} = {{', 1) + [''])[1].split('\n  };', 1)[0]  # noqa: E731
    phu, hay = {k: {m: _PHU.findall(ds) for m, ds in _DONG.findall(khoi(t))} for k, t in (('da', 'PHU_DA'), ('tt', 'PHU_TT'))}, {m: ' '.join(w for w in dau_chu(v) if nen.khong_dau(w) not in _LE) for m, v in _HAY.findall(khoi('HAY_GO'))}  # câu hỏi bỏ chữ đệm thì chữ hay gõ cũng bỏ, để hai chữ liền nhau còn khớp
    ds = []
    for m, noi in man_du_an.bang().items():
        if m not in man_hinh.MAN:
            continue
        ten, mo, hinh = man_hinh.MAN[m][:3]
        for khu in ('tt', 'da'):
            if not (set(noi) - {'tt'} if khu == 'da' else 'tt' in noi):
                continue
            ds.append({'man': m, 'khu': khu, 'ten': ten, 'the': '', 'duoi': '', 'quyen': '', 'icon': hinh, 'o': (chu(ten), chu(hay.get(m, '')), chu(mo)), 'dau': (dau_chu(ten), dau_chu(hay.get(m, '')), dau_chu(mo))})
            ds += [{'man': m, 'khu': khu, 'ten': t, 'the': q, 'duoi': ten, 'quyen': can, 'icon': hinh, 'o': (chu(t), chu(tu), chu(ten)), 'dau': (dau_chu(t), dau_chu(tu), dau_chu(ten))} for t, q, tu, can in phu[khu].get(m, ())]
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


def _cum(a, b, o, od, co_dau):
    """Hai chữ liền nhau trong câu hỏi cũng liền nhau ở đây không. Gõ có dấu thì phải đúng dấu."""
    return any(o[i] == a and o[i + 1] == b and (not co_dau or od[i] in co_dau[a] and od[i + 1] in co_dau[b]) for i in range(len(o) - 1))


def tim(cau, nhieu=40):
    """[(điểm, mục)] xếp từ khớp nhất. Không kể thứ tự chữ; chữ hiếm nặng hơn chữ hay gặp; hai chữ đứng liền như câu hỏi thì cộng thêm."""
    cm, he = lay(), tu_hoi(cau)
    tu, goc = list(he), chu(cau)
    rieng = CUA_MINH if any(a == 'cua' and b in _TOI for a, b in zip(goc, goc[1:])) else RIENG if _TOI & set(goc) else 1
    # Chữ không màn nào có thì không nói lên chức năng nào: vẫn tính là chưa khớp, nhưng không được lấn át các chữ còn lại
    co_dau = {}  # gõ có dấu thì chữ khác dấu (màu, mẫu) chỉ tính một phần; gõ không dấu thì mọi chữ như nhau
    if (dc := dau_chu(cau)) != goc:
        for a, b in zip(goc, dc):
            co_dau.setdefault(a, set()).add(b)
    la = {t for t in tu if not any(_khop(t, [w]) for w in cm['dem'])}
    nang = {t: math.log(1 + len(cm['ds']) / (1 + cm['dem'][t])) * he[t] * (LA if t in la else 1) for t in tu}
    tong, ra = sum(nang.values()), []
    for e in cm['ds']:
        diem = co = 0
        for t in tu:
            d = max(h * _khop(t, o) * (1 if t not in co_dau or co_dau[t] & set(od) else KHAC_DAU) for h, o, od in zip((TEN, HAY, MO), e['o'], e['dau']))
            diem, co = diem + d * nang[t], co + (nang[t] if d else 0)
        doi = [(a, b, [_cum(a, b, o, od, co_dau) for o, od in zip(e['o'], e['dau'])]) for a, b in zip(tu, tu[1:])]
        cum = any(k[0] or k[1] for _, _, k in doi) or set(e['o'][0]) <= set(tu)  # tên màn nằm trọn trong câu hỏi cũng là khớp chắc
        if not co or co < (NGUONG_CUM if cum else NGUONG) * tong:
            continue
        diem += sum(max(h * .5 * k for h, k in zip((TEN, HAY, MO), ks)) * (nang[a] + nang[b]) for a, b, ks in doi)
        diem *= co / tong
        diem += TEN * .5 * sum(nang.get(w, 0) for w in e['o'][0]) / len(e['o'][0])  # tên càng trùng trọn với câu hỏi càng lên đầu
        ra.append((round(diem * (rieng if e['man'] in _CUA_TOI else 1), 4), e))
    ra.sort(key=lambda x: (-x[0], bool(x[1]['the'])))
    return ra[:nhieu]
