"""Bài luyện riêng mỗi tuần, tính từ phiếu chấm điểm. Chỉ để người đó tập: không xếp hạng, không ghi vào đâu, không phần nào của lương thưởng đọc tới.

Mỗi người tối đa TOI_DA_DIEM điểm: tiêu chí dưới mức Đạt ở ít nhất một nửa số phiếu gần đây, hay gặp nhất trước.
Lấy phiếu chấm trước thứ Hai tuần này nên cả tuần chỉ một bài, chấm thêm giữa tuần thì vào bài tuần sau.
Người mới chưa có phiếu nào trước đó thì lấy phiếu đầu tiên của tuần này."""
import json
from datetime import date

from . import quyen
from .core import bo_dau_cau, cong_ngay, hom_nay, kich_ban, rows
from .diem import CHUA_DU, TOI_DA

TOI_DA_DIEM = 2
NGAY = 28   # lấy phiếu trong bốn tuần trước
YEU = 70    # dưới 70% là chưa Đạt, cùng mức với màn Chấm điểm
# Chữ trong tên tiêu chí -> phần kịch bản có câu mẫu. Xét từ trên xuống, không khớp thì không đưa câu mẫu
PHAN = ((('tu choi',), 'tu_choi'), (('chot',), 'chot'), (('chao',), '1'), (('khai thac', 'hoi', 'lang nghe', 'nhu cau'), '2'), (('gia', 'mau', 'giai phap', 'san pham', 'phu hop', 'thuong hieu', 'de xuat'), '3'))


def cau_mau(ten):
    """Tối đa hai câu trong kịch bản hợp với tiêu chí này, câu trùng nhiều chữ với tên tiêu chí lên trước."""
    t = f' {bo_dau_cau(ten)} '
    phan = next((p for tu, p in PHAN if any(f' {w} ' in t for w in tu)), '')
    if not phan:
        return []
    kb = kich_ban()
    ds = [c for c in kb.get('buoc') or [] if str(c.get('buoc')).strip().startswith(phan)] if phan.isdigit() else kb.get(phan) or []
    ds = [dict(ten=c.get('khach_noi') or c.get('tinh_huong') or c.get('ten') or '', loi=c['loi']) for c in ds if c.get('loi') and not c.get('noi_bo')]
    tu = set(t.split())
    return sorted(ds, key=lambda c: -len(tu & set(bo_dau_cau(c['ten'] + ' ' + c['loi']).split())))[:2]


def chon(phieu):
    """phieu: mới nhất trước, mỗi phiếu có points, comments, call_date. Trả tối đa hai điểm cần luyện."""
    ra = []
    for i, m in enumerate(TOI_DA):
        ty = [p['points'][str(i)] / m * 100 for p in phieu]
        yeu = sum(t < YEU for t in ty)
        if yeu and yeu * 2 >= len(ty):
            ra.append((-yeu, sum(ty) / len(ty), i))
    tc, kq = kich_ban().get('cham_diem') or [], []
    for yeu, tb, i in sorted(ra)[:TOI_DA_DIEM]:
        t = tc[i] if i < len(tc) else {}
        gop = next(((p['comments'][str(i)], p['call_date']) for p in phieu if p['comments'].get(str(i))), ('', ''))
        ten = t.get('ten') or f'Tiêu chí {i + 1}'
        kq.append(dict(tieu_chi=i, ten=ten, chuan=t.get('chuan') or '', dat=round(tb), lan=-yeu, gop_y=gop[0], gop_ngay=gop[1], cau=cau_mau(ten)))
    return kq


def _phieu(db, ids, hai, tu):
    """{người: phiếu dùng cho bài tuần này}, mới nhất trước."""
    if not ids:
        return {}
    truoc, moi = {}, {}
    for s in rows(db.execute(f"""SELECT id,user_id,call_date,points,comments,created FROM scores WHERE call_date>=? AND rank<>? AND user_id IN({','.join('?' * len(ids))})
            ORDER BY call_date DESC,id DESC""", (tu, CHUA_DU, *ids))):
        (truoc if s['created'] < hai else moi).setdefault(s['user_id'], []).append(s)
    ra = {u: truoc.get(u) or [min(moi[u], key=lambda s: s['id'])] for u in {*truoc, *moi}}
    for ds in ra.values():
        for s in ds:
            s['points'], s['comments'] = json.loads(s['points']), json.loads(s['comments'] or '{}')
    return ra


def _nguoi(db, uid, tu):
    """Ai có bài: đang làm việc, và được chia khách hoặc đã có phiếu trong kỳ. Xếp theo tên, không theo điểm."""
    ds = rows(db.execute("""SELECT u.id,u.name,u.role,EXISTS(SELECT 1 FROM scores s WHERE s.user_id=u.id AND s.call_date>=? AND s.rank<>?) co FROM users u
        WHERE u.active=1 AND (? IS NULL OR u.id=?) ORDER BY u.name,u.id""", (tu, CHUA_DU, uid, uid)))
    ban = {r: quyen.la_sale(db, r) for r in {d['role'] for d in ds}}
    return [d for d in ds if uid is not None or d['co'] or ban[d['role']]]


def tuan_nay(db, uid, trang, moi):
    """uid None: cả đội, chia trang."""
    nay = hom_nay()
    hai = cong_ngay(nay, -date.fromisoformat(nay).weekday())
    tu = cong_ngay(hai, -NGAY)
    ng = _nguoi(db, uid, tu)
    trang = min(trang, max(1, -(-len(ng) // moi)))
    ng, tong = ng[(trang - 1) * moi:trang * moi], len(ng)
    ph = _phieu(db, [n['id'] for n in ng], hai, tu)
    return dict(tu=hai, den=cong_ngay(hai, 6), ngay=NGAY, tong=tong, trang=trang, ds=[dict(user_id=n['id'], ten=n['name'], so=len(ph.get(n['id'], ())), diem=chon(ph.get(n['id'], []))) for n in ng])
