"""Nhập Khách mục tiêu từ Excel, CSV: nhận ba bảng theo tên cột (danh sách khách, thông điệp theo vai trò, tiêu chuẩn theo thị trường), mỗi trang tính một bảng.

doc() chỉ xem trước, không ghi. Màn gửi lại từng loạt dòng cho ghi(), máy chủ tính lại từ đầu bằng cùng một hàm tinh().
Khách khớp theo mã; hai bảng kia khớp theo tên. Dòng đã có thì giữ nguyên, bật Cập nhật mới đổi, ô trống không xóa gì. Cột không hiểu thì chép vào ghi chú của khách mới."""
import re

from . import dv_abm as A, dv_abm_tra as T, dv_mkt as M, dv_nhap
from .core import Loi, bo_dau, bo_dau_cau, chuoi, nhat_ky, rows
from .doc_xlsx import SO_DONG_DO

DONG, LOAT = 500, 50  # số dòng tối đa mỗi bảng của một tệp, số dòng mỗi lần ghi
TEN_BANG = {'kh': 'Danh sách khách', 'td': 'Thông điệp theo vai trò', 'tc': 'Tiêu chuẩn theo thị trường'}
# mục: các tên cột đã bỏ dấu. Tên từ hai chữ trở lên khớp cả khi cột viết dài hơn
COT = {
    'kh': {'ma': ['ma kh', 'ma khach', 'ma khach hang', 'ma'], 'ten': ['ten tap doan', 'ten khach', 'ten cong ty', 'khach hang', 'cong ty', 'ten'], 'hang': ['phan hang', 'hang abm', 'nhom abm', 'hang'], 'nuoc': ['quoc gia', 'nuoc'], 'thi_truong': ['cum thi truong', 'thi truong'],
           'nhom': ['tru cot san pham', 'nhom san pham', 'san pham uu tien', 'tru cot'], 'vai': ['vai tro chuoi gia tri', 'vai tro'], 'nhu_cau': ['nhu cau thiet bi', 'nhu cau'], 'tieu_chuan': ['dac thu tieu chuan', 'tieu chuan'], 'avl': ['trang thai phe duyet avl', 'trang thai avl', 'avl'],
           'cap': ['chien luoc tiep can', 'muc abm', 'cap abm'], 'dt_chu': ['h anh lanh dao', 'hinh anh lanh dao', 'lanh dao dai dien', 'lanh dao'], 'bang_chung': ['bang chung'], 'lam': ['nguoi phu trach', 'phu trach'], 'ghi_chu': ['ghi chu']},
    'td': {'ten': ['vai tro trong hoi dong', 'vai tro'], 'ap_luc': ['kpi ap luc', 'ap luc', 'kpi'], 'noi_dau': ['noi dau'], 'giai_phap': ['vu khi cong nghe', 'giai phap'], 'bang_chung': ['bang chung'], 'tai_lieu': ['tai lieu'], 'cau_chot': ['thong diep chot', 'cau chot', 'thong diep']},
    'tc': {'ten': ['ma tieu chuan', 'tieu chuan', 'quy chuan'], 'thi_truong': ['thi truong'], 'yeu_cau': ['yeu cau'], 'nang_luc': ['nang luc'], 'dieu_kien': ['dieu kien'], 'tinh_trang': ['tinh trang']},
}
TEN_MUC = {'kh': A.TEN | {'cap': 'Hạng, theo cách tiếp cận', 'lam': 'Người phụ trách'}, 'td': {'ten': 'Vai trò', **T.COT['td']}, 'tc': {'ten': 'Tiêu chuẩn', **T.COT['tc']}}


def _nhan_cot(bang, dau):
    """{mục: vị trí cột}. Khớp đúng tên trước, rồi tới cột có tên dài hơn; mỗi cột một mục."""
    ten, kq = [bo_dau_cau(c) for c in dau], {}
    for dai in (False, True):
        for m, ds in COT[bang].items():
            for t in ds if m not in kq else ():
                i = next((i for i, c in enumerate(ten) if i not in kq.values() and (' ' in t and c.startswith(t + ' ') if dai else c == t)), None)
                if i is not None:
                    kq[m] = i
                    break
    return kq


def _nhan_bang(dong):
    """(bảng, dòng tiêu đề, {mục: cột}) của một trang tính, hoặc None khi không phải bảng nào."""
    hay = max(((len(c), -n, b, c) for n, (_, r) in enumerate(dong[:SO_DONG_DO]) for b in COT if 'ten' in (c := _nhan_cot(b, r))), key=lambda t: t[:2], default=None)
    return (hay[2], -hay[1], hay[3]) if hay and hay[0] >= 3 else None


def doc(x, raw):
    """Tệp → {bang [{ma, ten, cot [{ten, muc}], dong [{hang, v, kieu moi|sua|giu|loi, doi, loi, canh}], moi, sua, giu, loi, bo_trong}]}. Không ghi gì."""
    A.can_giao(x)
    kq = {}
    for dong in dv_nhap.cac_trang(raw):
        if not (nhan := _nhan_bang(dong)) or nhan[0] in kq:
            continue
        bang, dau, cot = nhan
        ten_cot, ra, trong = dong[dau][1], [], 0
        if len(dong) - dau - 1 > DONG:
            raise Loi(f'Bảng {TEN_BANG[bang]} có hơn {DONG} dòng. Tách thành nhiều tệp rồi nhập lần lượt')
        nguoc = {i: m for m, i in cot.items()}
        for hang, r in dong[dau + 1:]:
            v = {m: r[i] for m, i in cot.items() if i < len(r) and r[i]}
            if not v:
                trong += 1
                continue
            if bang == 'kh' and (du := '\n'.join(f'{ten_cot[i]}: {c}' for i, c in enumerate(r) if c and i not in nguoc and i < len(ten_cot) and ten_cot[i])):
                v['du'] = du[:2000]
            ra.append(dict(hang=hang, v=v))
        for r, t in zip(ra, tinh(x.db, bang, [r['v'] for r in ra], [r['hang'] for r in ra])):
            r |= {k: t[k] for k in ('kieu', 'doi', 'loi', 'canh')}
        kq[bang] = dict(ma=bang, ten=TEN_BANG[bang], cot=[dict(ten=re.sub(r'\s+', ' ', t), muc=TEN_MUC[bang].get(nguoc[i], nguoc[i]) if i in nguoc else '') for i, t in enumerate(ten_cot) if t], dong=ra, bo_trong=trong, **{k: sum(r['kieu'] == k for r in ra) for k in ('moi', 'sua', 'giu', 'loi')})
    if not kq:
        raise Loi('Không thấy bảng nào nhập được. Cần dòng tên cột như: Mã KH, Tên công ty, Phân hạng, Thị trường')
    return {'bang': [kq[b] for b in TEN_BANG if b in kq], 'loat': LOAT}


# ---------- Hiểu từng dòng ----------
def doc_hang(v):
    """('A'|'B'|'C'|'', hạng suy từ cột chiến lược tiếp cận)."""
    s, c = bo_dau_cau(v.get('hang', '')), bo_dau_cau(v.get('cap', ''))
    m = re.match(r'(?:nhom |hang |tier )?([abc])\b', s)
    if s and not m:
        raise Loi(f"Hạng ghi \"{v['hang'][:40]}\" chưa hiểu, cần A, B hoặc C")
    return m[1].upper() if m else '', 'C' if '1 many' in c else 'B' if '1 few' in c else 'A' if '1 1' in c else ''


# Xét từ trên xuống, mẫu đầu tiên khớp thắng. Câu phủ định đứng trước câu đã duyệt, vì "không được duyệt" cũng có chữ "được duyệt"
_KHONG, _NOP = r'\b{} (?:(?:duoc|phe|xet|ai|he|dong y) )*duyet', r'dang nop|da nop|tham dinh|\b(?:cho|doi) (?:duoc )?(?:phe |xet )?duyet|\bpqq\b'
MAU_AVL = [(k, re.compile(m)) for k, m in (('', r'\b(?:khong|chua) (?:ro|biet|chac|phai)\b|\b(?:khong|chua) (?:he )?bi (?:tu choi|loai)\b|\b(?:can|phai|sap|de) duoc (?:phe )?duyet'), ('tu_choi', r'tu choi|bi loai|truot|' + _KHONG.format('khong')), ('chua', r'^chua nop|dang tiep can'),
                                           ('nop', rf'(?:{_NOP}).*{_KHONG.format("chua")}|{_KHONG.format("chua")}.*(?:{_NOP})'), ('chua', '^chua|' + _KHONG.format('chua')), ('nop', r'\b(?:cho|doi) (?:duoc )?(?:phe |xet )?duyet'), ('nop', _NOP))]
# Ghi Đã duyệt sai là tưởng đã được vào danh sách nhà cung cấp, nên chỉ nhận khi CẢ câu nằm trong mẫu: chủ ngữ quen, đã hoặc được duyệt, rồi ngày tháng, phạm vi. Thêm một chữ lạ (từng, còn, sẽ, dự kiến, nếu...) là để người xem lại
DUYET = re.compile(r'(?:(?:ho so|nha cung cap|ncc|avl|trang thai|cong ty|hai phong|khach|khach hang|chu dau tu|tap doan|da nop) )*(?:(da) (?:duoc )?|duoc )(?:phe |xet )?duyet'
                   r'(?P<sau>(?: (?:roi|xong|chinh thuc|khong dieu kien|vao|trong|danh sach|nha cung cap|ncc|avl|vendor list|du an|du an cu|hang [abc]|ngay|thang|nam|quy|tu|\d+))*)')


def doc_avl(s):
    """Mức AVL, hoặc '' khi chữ trong ô chưa nói rõ: người nhập xem lại, máy không đoán."""
    y = bo_dau_cau(s)
    if '?' not in s and (m := DUYET.fullmatch(y)) and (m[1] or not re.search(r'\b(?:thang|quy)\b', m['sau'])):  # "Được duyệt quý 2" thiếu chữ đã: có thể mới là dự tính
        return 'duyet'
    return next((k for k, mau in MAU_AVL if mau.search(y)), '')


def _kh(v, nguoi):
    """Dòng khách → các cột để ghi, chỉ gồm ô có chữ. (cột, lời nhắc)."""
    d, canh = {k: chuoi(v.get(k), n) for k, n in A.DAI.items() if v.get(k)}, []
    if v.get('ma'):
        d['ma'] = A.chuan_ma(v['ma'])
    d['ten'] = re.sub(r'\s+', ' ', d.get('ten', ''))
    if 'nhom' in d:
        d['nhom'] = A.chuan_nhom(d['nhom'])
    if 'thi_truong' in d:
        d['thi_truong'] = A.chuan_tt(d['thi_truong'])
    for k in A.DAI:
        if k in d and A.lien_he(d[k]):
            d[k] = A.bo_lien_he(d[k])
            canh.append(f'Bỏ số điện thoại, email ở {A.TEN[k]}: CRM không giữ liên lạc của người bên khách')
    hang, cap = doc_hang(v)
    if hang or cap:
        d['hang'] = hang or cap
    if hang and cap and hang != cap:
        canh.append(f'Hạng {hang} nhưng cách tiếp cận là của hạng {cap}. Lấy theo cột hạng')
    if v.get('avl'):
        d['avl'] = doc_avl(v['avl'])
        d['avl_chu'] = '' if bo_dau(v['avl']) == bo_dau(A.AVL.get(d['avl'], '')) else A.bo_lien_he(chuoi(v['avl'], A.DAI['avl_chu']))
        if not d['avl']:
            d.pop('avl')
            canh.append('Trạng thái AVL chưa khớp mức nào, giữ nguyên chữ để xem lại')
    for m, co in (('lam', nguoi[0]), ('dt_chu', nguoi[1])):
        if v.get(m):
            i = co.get(bo_dau(re.sub(r'\(.*?\)', '', v[m])))
            if i:
                d['lam_id' if m == 'lam' else 'dt_id'] = i
            elif m == 'lam':
                canh.append(f"Người phụ trách {v[m][:60]} chưa khớp tài khoản nào")
    return d, canh


def _tra(bang, v):
    d = {k: chuoi(v.get(k), T.DAI.get(k, 4000)) for k in T.COT[bang] if v.get(k)}
    return d | {'ten': re.sub(r'\s+', ' ', re.sub(r'^\s*\d+\s*[.)]\s*', '', chuoi(v.get('ten'), 300)))}


def tinh(db, bang, ds, hang=()):
    """Từng dòng sẽ thành gì: [{kieu moi|sua|giu|loi, d, id, doi [{muc, cu, moi}], loi, canh}]. Dùng chung cho xem trước và ghi."""
    ten_muc, la_kh = TEN_MUC[bang], bang == 'kh'
    dang = rows(db.execute('SELECT * FROM dv_abm' + ('' if la_kh else '_' + bang) + ' WHERE bo=0'))
    khoa = (lambda d: d.get('ma', '')) if la_kh else (lambda d: bo_dau_cau(d['ten']))
    co, theo_ten, thay, nguoi, kq = {khoa(r): r for r in dang}, {bo_dau_cau(r['ten']): r for r in dang}, {}, A.khop_ten(db) if la_kh else None, []
    for n, v in enumerate(ds):
        r = dict(kieu='loi', d={}, id=None, doi=[], loi='', canh=[])
        kq.append(r)
        try:
            d, r['canh'] = _kh(v, nguoi) if la_kh else (_tra(bang, v), [])
            r['d'] = d
            if not d['ten']:
                raise Loi('Dòng không có tên')
            ten = bo_dau_cau(d['ten'])
            cu = co.get(khoa(d)) if khoa(d) else theo_ten.get(ten)
            if la_kh and not cu and ten in theo_ten:
                raise Loi(f"Đã có khách cùng tên với mã {theo_ten[ten]['ma']}. Sửa mã trong tệp cho khớp rồi nhập lại")
            k = khoa(d) or ten
            if k in thay:
                raise Loi(f"Trùng với dòng {hang[thay[k]] if hang else thay[k] + 1} trong tệp")
            thay[k] = n
            if cu and la_kh:  # ghi chú cũ còn số điện thoại mà tệp vẫn y như cũ: để nguyên, máy không tự xóa chữ người đã ghi
                r['d'] = d = {m: t for m, t in d.items() if m not in A.DAI or t == cu[m] or not A.lien_he(cu[m]) or t != A.bo_lien_he(cu[m])}
            elif la_kh and A.lien_he(f"{v.get('du', '')}\n{v.get('lam', '')}"):
                r['canh'].append('Bỏ số điện thoại, email ở các cột chép vào Ghi chú: CRM không giữ liên lạc của người bên khách')
        except Loi as e:
            r['loi'] = e.msg
            continue
        if cu:
            r['id'] = cu['id']
            r['doi'] = [dict(muc=ten_muc[m], cu=_chu(m, cu[m]), moi=_chu(m, t)) for m, t in d.items() if m in cu and t != cu[m] and not m.endswith('_id')] + [dict(muc=ten_muc[m], cu='người khác' if cu[m] else '', moi=v['lam' if m == 'lam_id' else 'dt_chu'][:80]) for m in ('lam_id', 'dt_id') if m in d and d[m] != cu[m]]
        r['kieu'] = 'moi' if not cu else 'sua' if r['doi'] else 'giu'
    return kq


def _chu(m, t):
    return {'hang': A.HANG, 'avl': A.AVL}.get(m, {}).get(t, t)[:160]


def ghi(x, b):
    """{bang, ds [v], cap_nhat} → {moi, cap_nhat, giu}. Một dòng sai thì cả loạt không ghi."""
    A.can_giao(x)
    bang, ds = M.doc_chon(b.get('bang'), TEN_BANG, 'Bảng'), b.get('ds')
    if not isinstance(ds, list) or not 1 <= len(ds) <= LOAT or not all(isinstance(v, dict) for v in ds):
        raise Loi(f'Mỗi lần ghi từ 1 đến {LOAT} dòng')
    ds = [{k: chuoi(t, 4000) for k, t in v.items() if k in COT[bang] or k == 'du'} for v in ds]
    so = dict(moi=0, cap_nhat=0, giu=0)
    for v, r in zip(ds, tinh(x.db, bang, ds)):
        if r['kieu'] == 'loi':
            raise Loi(f"{(v.get('ten') or v.get('ma') or 'Dòng không tên')[:80]}: {r['loi']}")
        if r['kieu'] == 'giu' or r['id'] and b.get('cap_nhat') is not True:
            so['giu'] += 1
            continue
        d = r['d'] | ({'id': r['id']} if r['id'] else {})
        if bang != 'kh':
            T.luu(x, bang, d, im=True)
        else:
            if not r['id']:
                d['ghi_chu'] = A.bo_lien_he('\n'.join(t for t in (d.get('ghi_chu'), v.get('du'), f"Người phụ trách trên bảng cũ: {v['lam']}" if v.get('lam') and 'lam_id' not in d else '') if t))
            A.luu(x, d, 'Cập nhật từ bảng nhập' if r['id'] else 'Nhập từ bảng', im=True)
        so['cap_nhat' if r['id'] else 'moi'] += 1
    if so['moi'] or so['cap_nhat']:
        nhat_ky(x.db, x.user['id'], f'Nhập khách mục tiêu: {TEN_BANG[bang]}', f"{so['moi']} mới, {so['cap_nhat']} cập nhật")
    return so
