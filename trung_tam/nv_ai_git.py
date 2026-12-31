"""Việc của nhân sự AI đọc từ dòng Sổ yêu cầu trên GitHub, để đội vẫn có sổ việc và vẫn nhắn nhóm khi phiên Claude không có khóa báo tiến độ (nv_ai.py).

Bước trong tien_trinh ghi thêm "ai": mã agent hoặc danh sách mã. Bước có giờ là xong, bước đầu tiên chưa có giờ là đang làm, các bước sau chưa tính. "kq": một câu kết quả. "hong": 1 khi người duyệt trả lại.
Bước không ghi ai thì không tính cho ai, không đoán."""
import datetime as dt

from . import doi_lap_trinh as DOI, nen
from .nen import bay_gio, rows

TIEN = 'git:'  # mở đầu mã phiên trong ai_viec


def buoc_so(d):
    """Phần cần giữ của một dòng Sổ: {ten, yc, vuong, buoc: [{so, ten, luc, ai: [mã], kq, hong}]}. Dữ liệu lạ thì bỏ, không làm đứng lượt đọc."""
    co, kq = {v['ma'] for v in DOI.VAI}, []
    ds = d.get('tien_trinh')
    for i, b in enumerate(ds[:30] if isinstance(ds, list) else ()):
        if not isinstance(b, dict):
            continue
        ai = b.get('ai')
        luc = b.get('luc') if isinstance(b.get('luc'), str) else ''
        kq.append({'so': i, 'ten': str(b.get('ten') or '')[:120], 'luc': luc, 'ai': [a for a in (ai if isinstance(ai, list) else [ai]) if isinstance(a, str) and a in co][:4], 'kq': str(b.get('kq') or '')[:200], 'hong': bool(b.get('hong'))})
    if not any(b['ai'] for b in kq):
        return None
    yc = d.get('duyet')
    return {'ten': ' '.join(str(d.get('hoi') or '').split())[:70], 'yc': str(yc[0])[:20] if isinstance(yc, list) and yc else '', 'vuong': str(d.get('van_de') or '')[:200] if d.get('tt') == 'vuong' else '', 'buoc': kq}


def luong(biet):
    """{nhánh: mục của pl_git} -> các luồng cùng dạng với luồng Claude gửi. Giờ ghi ở tương lai thì coi là lúc này."""
    from .pl_git import _gio
    nay, kq = bay_gio(), []
    for nhanh, n in biet.items():
        d = n.get('doi')
        if not d or not n.get('hon'):
            continue
        day = _gio(n['luc']).isoformat(timespec='seconds')
        truoc, mo = _gio(n.get('tu') or n['luc']).isoformat(timespec='seconds'), False
        for b in d['buoc']:
            try:
                luc = min(dt.datetime.fromisoformat(b['luc']).replace(tzinfo=None).isoformat(timespec='seconds'), nay) if b['luc'] else ''
            except ValueError:
                continue
            if not luc and mo:
                break
            mo |= not luc
            for a in b['ai']:
                kq.append({'phien': TIEN + nhanh, 'luong': str(b['so']), 'ma': a, 'ten': f"{b['ten']} ({d['ten']})" if d['ten'] else b['ten'], 'yc': d['yc'], 'tu': min(truoc, luc or day), 'luc': luc or day,
                           'ghi': b['kq'] if luc else d['vuong'], 'buoc': ('loi' if b['hong'] else 'xong') if luc else 'loi' if d['vuong'] else 'viet'})
            truoc = luc or truoc
    return kq


def chot(d, biet):
    """Nhánh đã vào bản chính hoặc không còn: việc đang mở của nó không được treo mãi. Không ghi là có người duyệt khi không có bằng chứng."""
    from .pl_git import _gio
    for v in rows(d.execute("SELECT id,phien,tt FROM ai_viec WHERE tt<>'xong' AND substr(phien,1,4)=?", (TIEN,))):
        n = biet.get(v['phien'][len(TIEN):])
        if n and n.get('hon'):
            continue
        gop = bool(n)
        nen.sua(d, 'ai_viec', v['id'], {'tt': 'xong', 'xong': _gio(n['luc']).isoformat(timespec='seconds') if gop else '', 'duyet_ghi': 'Đã vào bản chính, không ghi ai duyệt' if gop and v['tt'] == 'duyet' else 'Đã vào bản chính' if gop else 'Nhánh đã đóng'})


def nhan():
    """Gọi sau mỗi lần đọc xong kho mã."""
    from . import nv_ai, pl_git
    biet = pl_git.da_biet()['nhanh']
    nv_ai.nhan(luong(biet), lambda d: chot(d, biet))
