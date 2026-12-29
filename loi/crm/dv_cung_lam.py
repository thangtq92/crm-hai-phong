"""Nhiều người làm chung một hạng mục. lam_id vẫn là người làm chính, chịu trách nhiệm; người cùng làm nằm ở dv_ph, loai='cl'.

Người cùng làm bấm được mọi việc như người làm chính: gửi duyệt, báo vướng, tích việc cần làm, ghi khó khăn. Vì vậy họ cũng không được duyệt, ở bất kỳ cấp nào.
Không trùng người duyệt, người hỗ trợ. Người làm chính nghỉ mà không có người nhận thì một người cùng làm lên thay.
Phiếu giao việc ở Trung tâm chỉ có một người cho mỗi hạng mục nên thuộc người làm chính; người cùng làm nhận chuông (tin)."""
from . import bao_tin
from .core import Loi, chen, doc_int, hom_nay, rows

LOAI, TOI_DA = 'cl', 10
COT = "(SELECT group_concat(k.ai) FROM dv_ph k WHERE k.hm_id=h.id AND k.loai='cl') cl,(SELECT group_concat(substr(k.loai,2)||':'||k.ai) FROM dv_ph k WHERE k.hm_id=h.id AND k.loai IN('d1','d2','d3')) ky_them,h.dong_ai,h.mot_ky"  # cột thêm khi đọc dv_hm h: người cùng làm, người duyệt thêm từng cấp (dv_duyet_cap.py)
CUNG = "EXISTS(SELECT 1 FROM dv_ph k WHERE k.hm_id=h.id AND k.loai='cl' AND k.ai=?)"
LAM = f'(h.lam_id=? OR {CUNG})'  # hai tham số, cùng một mã người
# Mỗi người làm một dòng (ai, hm), để đếm theo người. UNION ALL là đủ: người làm chính không bao giờ nằm trong cl
MOI_NGUOI = "(SELECT lam_id ai,id hm FROM dv_hm WHERE lam_id IS NOT NULL UNION ALL SELECT ai,hm_id FROM dv_ph WHERE loai='cl')"
SO_NGUOI = "(1+(SELECT COUNT(*) FROM dv_ph k WHERE k.hm_id=h.id AND k.loai='cl'))"  # để chia giờ dự tính, không cộng hai lần


def cung(h):
    """Mã những người cùng làm, đọc từ cột cl."""
    return sorted(int(i) for i in (h.get('cl') or '').split(',') if i)


def nhom(h):
    """Tập mọi người làm hạng mục, gồm người làm chính."""
    return {h['lam_id'], *cung(h)} - {None}


def hien(h):
    """Đổi cột cl thành cung: [mã người] cho màn."""
    h['cung'] = cung(h)
    for k in ('cl', 'ky_them', 'dong_ai', 'mot_ky'):
        h.pop(k, None)
    return h


def doc(db, cu, d, b):
    """Danh sách người cùng làm sau lần lưu này. Không gửi cung thì giữ như cũ, trừ người vừa thành người làm chính. d: phần đã đọc của hạng mục."""
    from .dich_vu import _nguoi
    truoc = cung(cu) if cu else []
    gui = b.get('cung', truoc)
    if not isinstance(gui, list) or len(gui) > TOI_DA + 1:
        raise Loi(f'Tối đa {TOI_DA} người cùng làm')
    ds = [doc_int(i, 'Người cùng làm') for i in gui]
    ds = [_nguoi(db, i, 'Người cùng làm', i if i in truoc else None) for i in dict.fromkeys(ds) if i and i != d['lam_id']]
    if len(ds) > TOI_DA:
        raise Loi(f'Tối đa {TOI_DA} người cùng làm')
    if ds and not d['lam_id']:
        if 'cung' in b:
            raise Loi('Chọn người làm chính trước, rồi mới thêm người cùng làm')
        return []
    if {d['duyet_id'], d['duyet2_id'], d['duyet3_id']} & set(ds):
        raise Loi('Người duyệt phải khác người làm, kể cả người cùng làm')
    return sorted(ds)


def luu(db, id_, ds):
    """Ghi lại danh sách. Người đang là người hỗ trợ mà nay cùng làm thì thôi hỗ trợ."""
    db.execute("DELETE FROM dv_ph WHERE hm_id=? AND loai='cl'", (id_,))
    for i in ds:
        chen(db, 'dv_ph', dict(hm_id=id_, loai=LOAI, ai=i))
    if ds:
        db.execute(f"DELETE FROM dv_ph WHERE hm_id=? AND loai='u' AND ai IN({','.join('?' * len(ds))})", (id_, *ds))


def nghi(db, cu, moi, ds):
    """Người cu nghỉ: ở việc chưa xong, người nhận vào thay chỗ cùng làm, trừ khi đã làm hoặc đang duyệt hạng mục đó. ds: các hạng mục vừa đổi, đã có lam_id và người duyệt mới. Trả {mã hạng mục} có đổi."""
    doi = set()
    for h in ds:
        cl = set(cung(h))
        sau = (cl - {cu} | ({moi} if cu in cl and moi else set())) - {h['lam_id'], h['duyet_id'], h['duyet2_id'], h['duyet3_id'], *(int(p.split(':')[1]) for p in (h.get('ky_them') or '').split(',') if p)}
        if sau != cl:
            luu(db, h['id'], sorted(sau))
            doi.add(h['id'])
    return doi


def len_thay(db, h, cu):
    """Người làm chính nghỉ, không ai nhận: người cùng làm còn hoạt động đầu tiên lên thay, hoặc None."""
    ds = [i for i in cung(h) if i != cu]
    r = db.execute(f"SELECT id FROM users WHERE active=1 AND id IN({','.join('?' * len(ds))}) ORDER BY id LIMIT 1", ds).fetchone() if ds else None
    return r and r[0]


def tin(db, ng):
    """Chuông cho người cùng làm, vì phiếu giao việc chỉ người làm chính có: vừa được thêm vào, bị trả sửa, tới hạn. Mỗi mã báo một lần."""
    cua, nay = {}, hom_nay()
    for r in rows(db.execute("SELECT k.ai,h.id,h.lan,h.tra,h.han FROM dv_ph k JOIN dv_hm h ON h.id=k.hm_id WHERE k.loai='cl' AND h.bo=0 AND h.tt=0 ORDER BY h.id")):
        if r['ai'] in ng.q:
            ids = cua.setdefault(r['ai'], {'moi': [], 'sua': [], 'han': []})
            ids['han' if r['han'] and r['han'] <= nay else 'sua' if r['tra'] else 'moi'].append(f"{r['id']}h" if r['han'] and r['han'] <= nay else f"{r['id']}s{r['lan']}" if r['tra'] else r['id'])
    chu = {'han': 'tới hạn hoặc quá hạn', 'sua': 'cần sửa lại', 'moi': 'đang làm'}
    for u, k in cua.items():
        yield bao_tin.mo('dv_cung', 'dv_cung', [u], [i for ds in k.values() for i in ds], f'{sum(map(len, k.values()))} hạng mục bạn cùng làm', ', '.join(f'{len(k[i])} {chu[i]}' for i in ('han', 'sua', 'moi') if k[i]) + '.', '#ke-hoach?lam=toi&tt=dang', 'Xem', 24 * 60)
