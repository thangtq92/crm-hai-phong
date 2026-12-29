"""Chuyển bảng đang quản lý ở nơi khác (Lark, Excel, Google Sheet) vào dự án Dịch vụ: đọc tệp, hiểu tên cột, xem trước, rồi ghi. API ở api_dv_nhap.py.

Đọc tệp không ghi gì. Màn gửi lại từng loạt dòng để ghi, máy chủ kiểm lại từ đầu.
Dòng đã có cùng tên thì bỏ qua, nên nhập lại không sinh trùng. Cột không hiểu thì chép vào ghi chú, không bỏ mất. Không tự tạo tài khoản: tên chưa khớp ai thì để người nhập chọn."""
import csv
import io
import json
import lzma
import re
import struct
import zipfile
import zlib
from xml.etree import ElementTree as ET

from . import dich_vu as dv, dv_bai, dv_cung_lam, dv_mkt as M, dv_sx, dv_tl_kt, dv_vai
from .core import Loi, bay_gio, bo_dau, bo_dau_cau, chen, chuoi, doc_int, hom_nay, nhat_ky, rows
from .doc_xlsx import cac_bang_xlsx, doc_ngay_o, sach

DONG, LOAT = 1000, 50  # số dòng tối đa của một tệp, của một lần ghi
TEN_BANG = {'hm': 'Kế hoạch, hạng mục', 'bai': 'Bài mạng xã hội', 'kt': 'Tài liệu kỹ thuật', **{k: v['ten'] for k, v in dv_sx.LOAI.items()}}
# mục: các tên cột có thể gặp, đã bỏ dấu. Đứng trước được ưu tiên
CHUNG = {'ghi_chu': ['ghi chu', 'nhan xet', 'ghi chu nhan xet', 'nhan xet ghi chu', 'nhan xet kich ban'], 'tu': ['ngay bat dau', 'bat dau', 'ngay viet', 'start'], 'duyet': ['nguoi kiem duyet', 'nguoi duyet', 'nguoi duyet bai', 'nguoi duyet bai hai phong', 'nguoi duyet hai phong'],
         'tt': ['trang thai', 'trang thai bai viet', 'trang thai video', 'tien do'], 'tt_kb': ['tinh trang kich ban'], 'tt_sp': ['tinh trang video', 'tinh trang draft'], 'tt_duyet': ['trang thai duyet vnl', 'trang thai duyet', 'trang thai phe duyet', 'danh gia']}
COT = {
    'hm': {'ten': ['noi dung cong viec', 'cong viec', 'ten hang muc', 'ten cong viec', 'hang muc'], 'nhom': ['hang muc', 'loai', 'nhom du an'], 'cha': ['cac muc me', 'viec cha', 'muc me'], 'lam': ['nguoi phu trach', 'phu trach', 'nguoi lam', 'pic'], 'ho_tro': ['nguoi ho tro'], 'gs': ['nguoi giam sat'],
           'han': ['ket thuc', 'han', 'ngay ket thuc', 'deadline'], 'link': ['link file dinh kem', 'link dinh kem', 'link']},
    'bai': {'ten': ['ten bai', 'bai viet', 'tieu de', 'noi dung bai', 'chu de'], 'kenh': ['kenh', 'kenh dang', 'nen tang', 'kenh phan phoi'], 'nd': ['noi dung', 'noi dung bai viet', 'caption'], 'lam': ['nguoi viet', 'nguoi viet bai', 'nguoi phu trach'], 'ngay': ['ngay dang', 'ngay xuat ban', 'ngay dang tai'],
            'thiet_ke': ['link thiet ke', 'hinh anh', 'hinh anh media', 'link bai viet'], 'link': ['link bai dang', 'link dang', 'link da dang']},
    'kt': {'ten': ['ten tai lieu', 'tai lieu', 'ten tai lieu ky thuat', 'ten file', 'ten'], 'nhom': ['nhom thiet bi', 'thiet bi', 'loai thiet bi', 'nhom', 'loai'], 'link': ['link', 'link tai lieu', 'link file dinh kem', 'link goc'], 'phien_ban': ['phien ban', 'ban', 'version'], 'ngay': ['ngay', 'ngay ban hanh', 'ngay cap nhat', 'ngay tai lieu'],
           'tt': ['duoc dung cong khai', 'pham vi dung', 'trang thai', 'tinh trang', 'pham vi']},
}
_SX = {'ten': ['bai viet', 'ten bai', 'case study', 'video', 'sale kit', 'du an', 'ten du an', 'tieu de', 'ten'], 'lam': ['nguoi viet bai', 'nguoi viet', 'nguoi viet kich ban', 'nguoi thu thap'], 'lam2': ['nguoi lam video', 'nguoi lam sale kit', 'nguoi thuc hien'], 'dang': ['nguoi xuat ban', 'nguoi dang tai', 'nguoi dang'],
       'han': ['ngay nop', 'han', 'ngay nop video', 'ngay nop draft', 'ngay nop kich ban'], 'ngay': ['ngay xuat ban', 'ngay dang tai', 'ngay dang'], 'xong_ngay': ['ngay hoan thanh']}
_O = {'tu_khoa': ['tu khoa main', 'tu khoa chinh', 'tu khoa'], 'tu_khoa_phu': ['tu khoa sub', 'tu khoa phu'], 'nhom_tk': ['nhom tu khoa'], 'intent': ['intent', 'y dinh tim kiem'], 'persona': ['persona', 'nguoi doc'], 'muc_tieu': ['muc tieu', 'muc tieu bai'], 'chu_de': ['chu de'], 'ban_viet': ['bai viet vi', 'bai vi', 'bai tieng viet', 'link bai viet', 'bai viet tieng viet'],
      'ban_en': ['bai viet en', 'bai en', 'bai tieng anh', 'ban tieng anh'], 'hinh': ['hinh anh', 'hinh anh media'], 'link_dang': ['link dang bai website', 'link dang web', 'link da dang', 'link bai dang'], 'nganh': ['nganh', 'nhom nganh', 'nhom du an', 'nhom du an nganh'], 'nguon': ['source du an', 'source', 'tai nguyen', 'nguon tu lieu'], 'brief': ['brief', 'de bai'],
      'kich_ban': ['kich ban'], 'ban_nhap': ['video draft', 'draft', 'ban nhap', 'ban dung thu'], 'ban_cuoi': ['video final', 'sale kit final', 'ban cuoi'], 'kenh': ['kenh phan phoi', 'kenh'], 'khach': ['chu dau tu tong thau', 'chu dau tu', 'khach hang'], 'dia_diem': ['dia diem'], 'nam': ['nam'], 'thiet_bi': ['thiet bi'],
      'thu_muc': ['thu muc anh tai lieu', 'thu muc', 'link'], 'quyen_dung': ['duoc dung cong khai'], 'ky_thuat': ['du lieu ky thuat', 'tai lieu ky thuat'], 'ky_thuat_tt': ['trang thai tai lieu ky thuat', 'trang thai du lieu ky thuat'],
      'hien_truong': ['tu lieu hien truong source', 'tu lieu hien truong'], 'hien_truong_tt': ['trang thai source', 'trang thai tu lieu hien truong'], 'marketing': ['tu lieu marketing']}
NGUOI, NGAY, LINK = ('lam', 'lam2', 'dang', 'duyet', 'gs', 'ho_tro'), ('tu', 'han', 'ngay', 'xong_ngay'), ('link', 'thiet_ke')
KENH = (('linkedin', 'in'), ('facebook', 'fb'), ('fanpage', 'fb'), ('youtube', 'yt'), ('tiktok', 'tt'), ('zalo', 'zalo'), ('mail', 'mail'), ('web', 'web'), ('su kien', 'sk'))


def _muc(bang):
    if bang in dv_sx.LOAI:
        return CHUNG | _SX | {'o_' + c[0]: _O[c[0]] for c in dv_sx.LOAI[bang]['cot']}
    return CHUNG | COT[bang]


def _bang_tep(raw):
    """Các dòng [[ô]] của trang tính đầu tiên có dữ liệu."""
    if raw[:2] == b'PK':
        try:
            for d in cac_bang_xlsx(raw):
                return [[o.get(i, '') for i in range(max(o) + 1)] for _, o in d]
        except (zipfile.BadZipFile, zipfile.LargeZipFile, ET.ParseError, zlib.error, lzma.LZMAError, struct.error, KeyError, IndexError, ValueError, EOFError, OSError, RuntimeError):
            raise Loi('Tệp Excel bị hỏng hoặc có mật khẩu. Mở ra, lưu lại rồi thử lại') from None
        raise Loi('Tệp không có dòng nào')
    try:
        s = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
    except UnicodeDecodeError:
        raise Loi('Không đọc được tệp. Xuất lại dạng Excel (.xlsx) hoặc CSV rồi thử lại') from None
    dau = s.split('\n', 1)[0]
    try:
        kq = []
        for r in csv.reader(io.StringIO(s, newline=''), delimiter=max(',;\t', key=dau.count)):
            if any(c.strip() for c in r):
                kq.append([sach(c) for c in r[:200]])
            if len(kq) > DONG + 10:
                break
        return kq
    except csv.Error:
        raise Loi('Tệp CSV bị lỗi, xuất lại dạng Excel (.xlsx) rồi thử lại') from None


def _nhan_cot(bang, dau):
    """{mục: vị trí cột}. Mỗi cột chỉ dùng cho một mục, mục đứng trước được chọn trước."""
    ten, kq, dung = [bo_dau_cau(c) for c in dau], {}, set()
    for muc, ds in _muc(bang).items():
        for t in ds:
            i = next((i for i, c in enumerate(ten) if c == t and i not in dung), None)
            if i is not None:
                kq[muc] = i
                dung.add(i)
                break
    return kq


def _tach_ten(s):
    return [t for t in (re.sub(r'^@', '', p).strip() for p in re.split(r'[,;\n]+', s or '')) if t][:12]


def doc(db, bang, raw):
    """Tệp → {cot [{ten, muc}], dong [{v, lan, trung}], nguoi [{ten, id}], moi, trung, bo_trong, ten_bang}. Không ghi gì."""
    d = _bang_tep(raw)
    diem = [(len(_nhan_cot(bang, r)), -i) for i, r in enumerate(d[:10])]
    so, vt = max(diem, default=(0, 0))
    cot = _nhan_cot(bang, d[-vt]) if d else {}
    if so < 2 or 'ten' not in cot:
        raise Loi(f"Không tìm thấy cột tên của bảng {TEN_BANG[bang]}. Dòng đầu của tệp phải là tên cột, giữ đúng như trên bảng cũ")
    dau, dong = d[-vt], d[-vt + 1:]
    if len(dong) > DONG:
        raise Loi(f'Tệp có hơn {DONG} dòng. Tách thành nhiều tệp rồi nhập lần lượt')
    nguoc, kq, lan, trong = {i: m for m, i in cot.items()}, [], {}, 0
    co, ten_nguoi = _dang_co(db, bang), {}
    for r in dong:
        o = lambda m: r[cot[m]] if m in cot and cot[m] < len(r) else ''  # noqa: E731, B023
        v = {m: o(m) for m in cot if o(m)}
        if bang == 'hm' and not v.get('ten') and v.get('nhom'):
            v['ten'] = v.pop('nhom')
        if not v.get('ten'):
            trong += 1
            continue
        v['ten'] = re.sub(r'\s+', ' ', v['ten'])[:160]
        for m in NGAY:
            if m in v and not (n := doc_ngay_o(v[m])):
                v.setdefault('du', []).append(f'{dau[cot[m]]}: {v[m]}')
                del v[m]
            elif m in v:
                v[m] = n
        for m in [m for m in v if m in LINK or m.startswith('o_') and _la_link(bang, m[2:])]:
            goc, l = v.pop(m), None
            if l := re.search(r'https?://[^\s<>"()\[\]]+', goc):
                v[m] = l[0].rstrip('.,;')[:500]
            if not l or len(goc) > len(l[0]) + 3:  # chữ đi kèm link, tên tệp đính kèm: giữ lại ở ghi chú
                v.setdefault('du', []).append(f'{dau[cot[m]]}: {goc}')
        for m, c in [('o_' + c[0], c) for c in dv_sx.LOAI.get(bang, {}).get('cot', ()) if c[2] == 'chon' and 'o_' + c[0] in v]:
            if not (dung := dv_sx.lua_chon(c, v[m])):  # chữ ngoài danh sách: giữ ở ghi chú
                v.setdefault('du', []).append(f'{dau[cot[m]]}: {v[m]}')
            v[m] = dung
        v['du'] = '\n'.join([*v.get('du', []), *(f'{dau[i]}: {c}' for i, c in enumerate(r) if c and i not in nguoc and i < len(dau) and dau[i])])[:3000]
        for m in NGUOI:
            for t in _tach_ten(v.get(m)):
                ten_nguoi.setdefault(bo_dau(t), t)
        khoa = bo_dau(v['ten'])
        lan[khoa] = lan.get(khoa, 0) + 1
        kq.append({'v': {a: b for a, b in v.items() if b}, 'lan': lan[khoa], 'trung': lan[khoa] <= co.get(khoa, 0)})
    kq.sort(key=lambda r: 'cha' in r['v'])  # việc cha ghi trước thì việc con mới gắn vào được
    tk = _tai_khoan(db)
    return {'ten_bang': TEN_BANG[bang], 'cot': [{'ten': t, 'muc': nguoc.get(i, '')} for i, t in enumerate(dau) if t], 'dong': kq, 'nguoi': [{'ten': t, 'id': tk.get(k)} for k, t in sorted(ten_nguoi.items())],
            'moi': sum(not r['trung'] for r in kq), 'trung': sum(r['trung'] for r in kq), 'bo_trong': trong}


def _la_link(bang, k):
    return any(c[0] == k and c[2] == 'link' for c in dv_sx.LOAI.get(bang, {}).get('cot', ()))


def _dang_co(db, bang):
    """{tên bỏ dấu: số mục đang có} để không nhập trùng."""
    sql, a = ('SELECT ten FROM dv_sx WHERE bo=0 AND loai=?', (bang,)) if bang in dv_sx.LOAI else (f"SELECT ten FROM {dict(hm='dv_hm', bai='dv_bai', kt='dv_tl_kt')[bang]} WHERE bo=0", ())
    kq = {}
    for r in db.execute(sql, a):
        kq[bo_dau(r[0])] = kq.get(bo_dau(r[0]), 0) + 1
    return kq


def _tai_khoan(db):
    """{tên bỏ dấu: mã} của người đang hoạt động. Hai người trùng tên thì không tự khớp."""
    kq = {}
    for r in db.execute('SELECT id,name FROM users WHERE active=1'):
        k = bo_dau(r[1])
        kq[k] = None if k in kq else r[0]
    return kq


# ---------- Hiểu trạng thái ----------
def _y(s):
    """Chữ trạng thái → dang | xong | duyet (đã duyệt) | sua | cho | nhap | viet | hoan | '' (chưa bắt đầu, trống)."""
    s = bo_dau_cau(s)
    for y, mau in (('hoan', r'^(hoan|tam hoan|dung|tam dung|hoan dung)$'), ('', r'^chua'), ('cho', r'\bcho\b|da sua'), ('sua', r'khong (phe )?duyet|chinh sua|can sua|yeu cau|sua lai'), ('dang', r'da (dang|xuat ban|phat hanh)'), ('xong', r'\bxong\b|hoan thanh|da thuc hien'), ('duyet', r'phe duyet|da kiem duyet|da duyet|duyet'),
                   ('nhap', r'draft|nhap|lam video|dung video|thiet ke'), ('viet', r'viet|kich ban|dang|\blam\b')):
        if re.search(mau, s):
            return y
    return ''


def suy_buoc(kieu, v):
    """(bước, cần sửa) từ các cột trạng thái. kieu: danh sách lam|duyet|xong của các bước."""
    moc = [i for i, k in enumerate(kieu) if k == 'duyet']
    kq = (0, False)
    for m, d in (('tt_kb', moc[0]), ('tt_sp', moc[-1]), ('tt_duyet', moc[-1]), ('tt', moc[-1])):
        y = _y(v.get(m, ''))
        i = {'dang': len(kieu) - 1, 'xong': len(kieu) - 1 if m == 'tt' else d + 1, 'duyet': d + 1, 'cho': d, 'sua': d - 1, 'nhap': moc[-1] - 1, 'viet': 1}.get(y, 0)
        if i > kq[0] or y == 'sua' and i == kq[0]:
            kq = (i, y == 'sua')
    return kq


# ---------- Ghi ----------
def ghi(x, b):
    """{bang, ds [{v, lan}], nguoi {tên: mã người hoặc ''}} → {moi, trung, chua_giao}. Một dòng sai thì cả loạt không ghi."""
    bang, ds, chon = M.doc_chon(b.get('bang'), TEN_BANG, 'Bảng'), b.get('ds'), b.get('nguoi') or {}
    if not isinstance(ds, list) or not 1 <= len(ds) <= LOAT or not all(isinstance(r, dict) and isinstance(r.get('v'), dict) for r in ds) or not isinstance(chon, dict) or len(chon) > 500:
        raise Loi(f'Mỗi lần ghi từ 1 đến {LOAT} dòng')
    if not x.co('hm_duyet'):
        raise Loi('Nhập bảng cũ mang theo cả trạng thái đã duyệt, nên cần thêm quyền duyệt', 403)
    if bang == 'kt' and not x.co('tri_sua'):
        raise Loi('Bạn chưa được sửa Kho tri thức', 403)
    db, tk, co = x.db, _tai_khoan(x.db), _dang_co(x.db, bang)
    nguoi = {bo_dau(str(k)): M.doc_nguoi(db, i, 'Người được chọn') for k, i in chon.items()}
    so = dict(moi=0, trung=0, chua_giao=0)
    for r in ds:
        v = {k: chuoi(t, 4000) for k, t in r['v'].items() if k in _muc(bang) or k == 'du'}
        ten = v['ten'] = chuoi(v.get('ten'), 160)
        khoa = bo_dau(ten)
        if not ten:
            raise Loi('Có dòng chưa có tên')
        if doc_int(r.get('lan') or 1, 'Thứ tự', 1, DONG) <= co.get(khoa, 0):
            so['trung'] += 1
            continue
        co[khoa] = co.get(khoa, 0) + 1
        ai, la = {}, []
        for m in NGUOI:
            ten_ds = _tach_ten(v.get(m))
            ma = [nguoi[bo_dau(t)] if bo_dau(t) in nguoi else tk.get(bo_dau(t)) for t in ten_ds]
            ai[m] = [i for i in dict.fromkeys(ma) if i]
            la += [t for t, i in zip(ten_ds, ma) if not i]
        for m in NGAY:
            v[m] = doc_ngay_o(v.get(m))
        if v['tu'] and v['han'] and v['tu'] > v['han']:
            v['du'] = f"Ngày bắt đầu trên bảng cũ: {v['tu']}\n{v.get('du', '')}".strip()
            v['tu'] = ''
        if la:
            v['du'] = f"Người trên bảng cũ chưa có tài khoản: {', '.join(dict.fromkeys(la))}\n{v.get('du', '')}".strip()
        try:
            so['chua_giao'] += {'hm': _hm, 'bai': _bai, 'kt': _kt}.get(bang, _sx)(x, bang, v, ai)
        except Loi as e:
            raise Loi(f'{ten}: {e.msg}', e.code) from None
        so['moi'] += 1
    if so['moi']:
        nhat_ky(db, x.user['id'], f'Nhập từ bảng cũ: {TEN_BANG[bang]}', f"{so['moi']} dòng")
    return so


def _ghi_chu(v, *them):
    return '\n'.join(t for t in (*them, v.get('ghi_chu'), v.get('du')) if t)[:4000]


def _duyet(db, ai, lam):
    """Người duyệt đầu tiên có quyền duyệt và không phải người làm."""
    co = dv.nguoi_duyet(db)
    return next((i for i in ai['duyet'] if i in co and i not in lam), None)


def _hm(x, _bang, v, ai):
    """Việc đã xong lấy ngày kết thúc làm ngày xong. Chưa có hạn thì chưa giao người được, tên người ghi ở lịch sử."""
    db, y, d, nay = x.db, _y(v.get('tt', '')), _y(v.get('tt_duyet', '')), hom_nay()
    lam = (ai['lam'] or [None])[0]
    tt = dv.XONG if d == 'duyet' or y in ('xong', 'dang') and d == '' else dv.KHACH if d == 'cho' else dv.LAM
    chua = bool(lam and not v['han'] and tt < dv.XONG)
    cung = ai['lam'][1:dv_cung_lam.TOI_DA + 1] if v['han'] else []  # tên thứ hai trở đi ở cột phụ trách là người cùng làm; chưa có hạn thì chưa giao được, ghi tạm là hỗ trợ
    i = dv.luu(db, x.user, dict(ten=v['ten'], nhom=v.get('nhom', '')[:40], mo_ta=_ghi_chu(v), link=dv.doc_link(v.get('link')), tu=v['tu'], han=v['han'], lam_id=lam if v['han'] else None, cung=cung, duyet_id=_duyet(db, ai, [lam, *cung]), khach_duyet=True))
    sua = {}
    if tt == dv.XONG:
        sua = dict(tt=tt, xong_luc=f"{min(v['han'], nay)}T17:00:00" if v['han'] else '', **({'lam_id': lam} if lam else {}))
    elif tt == dv.KHACH:
        sua = dict(tt=tt, duyet_luc=bay_gio())
    elif d == 'sua':
        sua = dict(tra=(v.get('ghi_chu') or 'Bảng cũ ghi cần chỉnh sửa lại')[:2000])
    if y == 'hoan' and tt == dv.LAM:
        sua['hoan'] = 'Bảng cũ ghi hoãn hoặc dừng'
    if sua:
        dv._ghi(db, i, sua)
    cha = db.execute('SELECT id,cha_id FROM dv_hm WHERE bo=0 AND id<>? AND bo_dau(ten)=bo_dau(?) ORDER BY id LIMIT 1', (i, v.get('cha', '')[:160])).fetchone() if v.get('cha') else None
    if v.get('cha') and not cha:
        dv.ghi_buoc(db, i, x.user['id'], 'Việc cha trên bảng cũ', v['cha'][:300])
    dv_vai.ghi(db, x.user, i, dict(ho_tro=[u for u in dict.fromkeys(([] if v['han'] else ai['lam'][1:]) + ai['ho_tro']) if u != lam][:dv_vai.HO_TRO], gs=(ai['gs'] or [None])[0], **({'cha_id': cha[0] if len(dv_vai.to_tien(db, cha[0])) < dv_vai.TANG else cha[1]} if cha else {})))
    ten = {r['id']: r['name'] for r in rows(db.execute('SELECT id,name FROM users'))}
    dv.ghi_buoc(db, i, x.user['id'], 'Nhập từ bảng cũ', ', '.join(t for t in (v.get('tt'), v.get('tt_duyet'), f'người phụ trách: {ten[lam]}, chưa giao vì chưa có hạn' if chua else '') if t))
    return int(chua)


def _bai(x, _bang, v, ai):
    lam = (ai['lam'] or [None])[0]
    tt, sua = suy_buoc(['lam', 'lam', 'lam', 'duyet', 'lam', 'xong'], v)
    tt = dv_bai.VIET if sua or tt == dv_bai.THIET else dv_bai.CHO if tt == dv_bai.LICH and not v['ngay'] else tt
    k = bo_dau_cau(v.get('kenh', ''))
    kenh = next((ma for chu, ma in KENH if chu in k), 'khac')
    d = dict(ten=v['ten'], kenh=kenh, nd=v.get('nd', ''), thiet_ke=dv.doc_link(v.get('thiet_ke')), link=dv.doc_link(v.get('link')), ghi_chu=_ghi_chu(v, f"Kênh trên bảng cũ: {v['kenh']}" if v.get('kenh') else '')[:2000], viet_id=lam, duyet_id=_duyet(x.db, ai, [lam]), ngay=v['ngay'], tt=tt,
             dang_ngay=min(v['ngay'] or hom_nay(), hom_nay()) if tt == dv_bai.DANG else '', tra=(v.get('ghi_chu') or 'Bảng cũ ghi cần chỉnh sửa lại')[:2000] if sua else '', gui_luc=bay_gio() if tt == dv_bai.CHO else '')
    M.nk(x.db, 'bai', M.ghi(x.db, 'bai', None, d, x.user['id']), x.user['id'], 'Nhập từ bảng cũ', ', '.join(v[m] for m in ('tt', 'tt_duyet') if v.get(m)))
    return 0


def _kt(x, _bang, v, _ai):
    """Chỉ chữ ghi rõ công khai, nội bộ mới được nhận. Chữ khác, hay công khai mà chưa có link, thì để chờ xác nhận."""
    s = bo_dau_cau(v.get('tt', ''))
    tt = 'noi_bo' if re.search(r'noi bo|^khong\b|chua cong khai', s) else 'cong_khai' if s in ('co', 'cong khai', 'dung cong khai', 'duoc dung cong khai', 'duoc dung') and v.get('link') else 'cho'
    dv_tl_kt.luu(x, dict(ten=v['ten'], nhom=v.get('nhom', '')[:80], link=v.get('link'), phien_ban=v.get('phien_ban', '')[:40], ngay=v['ngay'], tt=tt, ghi_chu=_ghi_chu(v, f"Phạm vi dùng trên bảng cũ: {v['tt']}" if v.get('tt') and tt == 'cho' else '')))
    return 0


def _sx(x, bang, v, ai):
    L = dv_sx.LOAI[bang]
    tt, sua = suy_buoc([b[1] for b in L['buoc']], v)
    tt = max(tt, 2) if v.get('o_hien_truong_tt') == 'Đã thu thập' and not v.get('tt') else tt  # chưa ai xác nhận được dùng công khai: để ở Chờ kiểm
    xong, lam = L['buoc'][tt][1] == 'xong', {k: (ai[m] or [None])[0] for k, m in (('lam_id', 'lam'), ('lam2_id', 'lam2'), ('dang_id', 'dang')) if k in L['nguoi']}
    nd, luc = dv_sx.doc_nd(bang, {k[2:]: t[:300] if not any(c[0] == k[2:] and c[2] == 'dai' for c in L['cot']) and not _la_link(bang, k[2:]) else t for k, t in v.items() if k[:2] == 'o_'}), bay_gio()
    i = chen(x.db, 'dv_sx', dict(loai=bang, ten=v['ten'], tt=tt, xong=int(xong), nd=json.dumps(nd, ensure_ascii=False), ghi_chu=_ghi_chu(v), **lam, duyet_id=_duyet(x.db, ai, lam.values()), tu=v['tu'], han=v['han'], ngay=v['ngay'],
                                 xong_ngay=min(v['xong_ngay'] or v['ngay'] or v['han'] or hom_nay(), hom_nay()) if xong else '', tra=(v.get('ghi_chu') or 'Bảng cũ ghi cần chỉnh sửa lại')[:2000] if sua else '', gui_luc=luc if L['buoc'][tt][1] == 'duyet' else '', boi=x.user['id'], created=luc, updated=luc))
    M.nk(x.db, 'sx', i, x.user['id'], 'Nhập từ bảng cũ', ', '.join(v[m] for m in ('tt', 'tt_kb', 'tt_sp', 'tt_duyet') if v.get(m)))
    return 0
