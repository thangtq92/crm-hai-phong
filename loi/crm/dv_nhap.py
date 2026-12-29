"""Chuyển bảng đang quản lý ở nơi khác (Lark, Excel, Google Sheet) vào dự án Dịch vụ: đọc tệp, xem trước, rồi ghi. API ở api_dv_nhap.py.

Đọc tệp không ghi gì. Màn gửi lại từng loạt dòng để ghi, máy chủ kiểm lại từ đầu.
Dòng đã có cùng tên thì bỏ qua, nên nhập lại không sinh trùng; người nhập bật Cập nhật dòng đã có thì đổi theo tệp (dv_nhap_sua.py). Cột Mã CRM chỉ đúng một mục, hơn hẳn tên.
Cột không hiểu thì chép vào ghi chú, không bỏ mất. Hiểu tên cột ở dv_nhap_cot.py, khớp người hai bên ở dv_nhap_nguoi.py, ghi dòng mới ở dv_nhap_ghi.py."""
import csv
import io
import lzma
import re
import struct
import zipfile
import zlib
from xml.etree import ElementTree as ET

from . import dv_ben_khach as bk, dv_mkt as M, dv_nhap_ghi as moi, dv_nhap_nguoi as nguoi, dv_nhap_sua as cap_nhat, dv_sx
from .core import Loi, bo_dau, bo_dau_cau, chuoi, doc_int, nhat_ky
from .doc_xlsx import cac_bang_xlsx, doc_ngay_o, sach
from .dv_nhap_cot import DONG, LINK, LOAT, NGAY, TEN_BANG, la_link, muc
from .dv_nhap_nguoi import tach_ten


def cac_trang(raw):
    """Từng trang tính có dữ liệu: [(số dòng trong tệp, [ô])]. CSV là một trang, số dòng tính theo dòng có chữ."""
    if raw[:2] != b'PK':
        yield list(enumerate(_bang_tep(raw), 1))
        return
    try:
        for d in cac_bang_xlsx(raw):
            yield [(n, [o.get(i, '') for i in range(max(o) + 1)]) for n, o in d]
    except (zipfile.BadZipFile, zipfile.LargeZipFile, ET.ParseError, zlib.error, lzma.LZMAError, struct.error, KeyError, IndexError, ValueError, EOFError, OSError, RuntimeError):
        raise Loi('Tệp Excel bị hỏng hoặc có mật khẩu. Mở ra, lưu lại rồi thử lại') from None


def _bang_tep(raw):
    """Các dòng [[ô]] của trang tính đầu tiên có dữ liệu."""
    if raw[:2] == b'PK':
        for d in cac_trang(raw):
            return [r for _, r in d]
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
    for m, ds in muc(bang).items():
        for t in ds:
            i = next((i for i, c in enumerate(ten) if c == t and i not in dung), None)
            if i is not None:
                kq[m] = i
                dung.add(i)
                break
    return kq


def doc(x, bang, raw):
    """Tệp → {cot [{ten, muc}], dong [{v, lan, trung, nhieu?, loi?}], nguoi [{ten, id, vi_sao}], dt [{id, ten, chuc}], moi, trung, loi, bo_trong, ten_bang}. Không ghi gì.
    trung: đã có trong dự án. nhieu: có từ hai mục cùng tên nên không cập nhật theo tên được. loi: Mã CRM không dùng được."""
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
    co, ten_nguoi = _dang_co(x.db, bang), {}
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
        for m in [m for m in v if m in LINK or m.startswith('o_') and la_link(bang, m[2:])]:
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
        for m in nguoi.NGUOI:
            for t in tach_ten(v.get(m)):
                ten_nguoi.setdefault(bo_dau(t), t)
        khoa = bo_dau(v['ten'])
        if 'ma' not in v:
            lan[khoa] = lan.get(khoa, 0) + 1
        dong_ = {'v': {a: b for a, b in v.items() if b}, 'lan': lan.get(khoa, 1), 'trung': False}
        try:
            kieu, _ = _xep(co, v, dong_['lan'])
            dong_ |= {'trung': kieu != 'moi'} | ({'nhieu': True} if kieu == 'nhieu' else {})
        except Loi as e:
            dong_['loi'] = e.msg
        kq.append(dong_)
    kq.sort(key=lambda r: 'cha' in r['v'])  # việc cha ghi trước thì việc con mới gắn vào được
    return {'ten_bang': TEN_BANG[bang], 'cot': [{'ten': t, 'muc': nguoc.get(i, '')} for i, t in enumerate(dau) if t], 'dong': kq, 'nguoi': nguoi.xem(x, ten_nguoi), 'dt': bk.chon(x) if x.co('dt_moi') else [],
            'moi': sum(not r['trung'] and 'loi' not in r for r in kq), 'loi': sum('loi' in r for r in kq), 'trung': sum(r['trung'] for r in kq), 'bo_trong': trong}


def _dang_co(db, bang):
    """{tên bỏ dấu: [mã các mục đang có]}, để không nhập trùng và để tìm mục cần cập nhật."""
    sql, a = ('SELECT id,ten FROM dv_sx WHERE bo=0 AND loai=? ORDER BY id', (bang,)) if bang in dv_sx.LOAI else (f"SELECT id,ten FROM {dict(hm='dv_hm', bai='dv_bai', kt='dv_tl_kt')[bang]} WHERE bo=0 ORDER BY id", ())
    kq = {}
    for i, ten in db.execute(sql, a):
        kq.setdefault(bo_dau(ten), []).append(i)
    return kq


def _xep(co, v, lan):
    """(moi | co | nhieu, mã mục đang có). Có Mã CRM thì theo mã; không thì theo tên, từ hai mục cùng tên trở lên là không biết mục nào."""
    if ma := chuoi(v.get('ma'), 40):
        so = re.fullmatch(r'#?(\d{1,9})(\.0)?', ma)
        if not so or not int(so[1]) or not any(int(so[1]) in ds for ds in co.values()):
            raise Loi(f'Mã CRM {ma} không có trong bảng này hoặc đã bỏ')
        return 'co', int(so[1])
    ds = co.get(bo_dau(v['ten']), [])
    return ('moi', None) if lan > len(ds) else ('co', ds[0]) if len(ds) == 1 else ('nhieu', None)


# ---------- Ghi ----------
def _mot_dong(r, bang):
    v = {k: chuoi(t, 4000) for k, t in r['v'].items() if k in muc(bang) or k == 'du'}
    v['ten'] = chuoi(v.get('ten'), 160)
    if not v['ten']:
        raise Loi('Có dòng chưa có tên')
    for m in NGAY:
        v[m] = doc_ngay_o(v.get(m))
    return v


def _ghi_moi(x, bang, v, ai, ten):
    if v['tu'] and v['han'] and v['tu'] > v['han']:
        v['du'] = f"Ngày bắt đầu trên bảng cũ: {v['tu']}\n{v.get('du', '')}".strip()
        v['tu'] = ''
    if ai.la:
        v['du'] = f"Người trên bảng cũ chưa có tài khoản: {', '.join(ai.la)}\n{v.get('du', '')}".strip()
    return moi.cua(bang)(x, bang, v, ai, ten)


def ghi(x, b):
    """{bang, ds [{v, lan}], nguoi {tên: mã người, 'k3' là người phía khách, hoặc ''}, cap_nhat, xem} → {moi, trung, chua_giao, cap_nhat}. Một dòng sai thì cả loạt không ghi.
    cap_nhat: true thì dòng đã có được đổi theo tệp, không đổi gì thì tính vào trung. xem: true thì chỉ tính, không ghi, trả thêm dong [{kieu: moi|sua|giu, doi [{muc, cu, moi}], giu []}] đúng thứ tự gửi lên."""
    bang, ds, thu = M.doc_chon(b.get('bang'), TEN_BANG, 'Bảng'), b.get('ds'), b.get('xem') is True
    if not isinstance(ds, list) or not 1 <= len(ds) <= LOAT or not all(isinstance(r, dict) and isinstance(r.get('v'), dict) for r in ds):
        raise Loi(f'Mỗi lần ghi từ 1 đến {LOAT} dòng')
    if not x.co('hm_duyet'):
        raise Loi('Nhập bảng cũ mang theo cả trạng thái đã duyệt, nên cần thêm quyền duyệt', 403)
    if bang == 'kt' and not x.co('tri_sua'):
        raise Loi('Bạn chưa được sửa Kho tri thức', 403)
    db, chon, (tk, _), co, ten = x.db, nguoi.doc_chon(x, b.get('nguoi') or {}), nguoi.khop(x), _dang_co(x.db, bang), nguoi.Ten(x.db)
    so, dong = dict(moi=0, trung=0, chua_giao=0, cap_nhat=0), []
    for r in ds:
        v = _mot_dong(r, bang)
        try:
            kieu, i = _xep(co, v, doc_int(r.get('lan') or 1, 'Thứ tự', 1, DONG))
            ai, k = nguoi.Ai(v, chon, tk), None
            if kieu == 'moi':
                co.setdefault(bo_dau(v['ten']), []).append(0)  # 0: vừa thêm trong loạt này, không cập nhật nữa
                so['moi'] += 1
                so['chua_giao'] += 0 if thu else _ghi_moi(x, bang, v, ai, ten)
            else:
                k = cap_nhat.ke(db, bang, i, v, ai, ten) if i and b.get('cap_nhat') is True else None
                so['cap_nhat' if k and k.doi else 'trung'] += 1
                if k and k.doi and not thu:
                    cap_nhat.ap(x, bang, k)
        except Loi as e:
            raise Loi(f"{v['ten']}: {e.msg}", e.code) from None
        if thu:
            giu = k.giu if k else ['Có từ hai mục cùng tên. Thêm cột Mã CRM để chỉ đúng mục'] if kieu == 'nhieu' else []
            dong.append({'kieu': 'moi' if kieu == 'moi' else 'sua' if k and k.doi else 'giu', 'doi': k.doi if k else [], 'giu': giu})
    if thu:
        return so | {'dong': dong}
    for n, viec in ((so['moi'], 'Nhập'), (so['cap_nhat'], 'Cập nhật')):
        if n:
            nhat_ky(db, x.user['id'], f'{viec} từ bảng cũ: {TEN_BANG[bang]}', f'{n} dòng')
    return so
