"""Việc của nhân sự AI đọc từ dòng Sổ yêu cầu trên GitHub, để đội vẫn có sổ việc và vẫn nhắn nhóm khi phiên Claude không có khóa báo tiến độ (nv_ai.py).

Bước trong tien_trinh ghi thêm "ai": mã agent hoặc danh sách mã. Bước có giờ là xong, bước đầu tiên chưa có giờ là đang làm, các bước sau chưa tính. "kq": một câu kết quả. "hong": 1 khi người duyệt trả lại.
Dòng Sổ phải ghi `ma` là tên nhánh. Bước không ghi ai thì không tính cho ai, không đoán."""
import datetime as dt

from . import doi_lap_trinh as DOI, nen
from .nen import bay_gio, rows

TIEN = 'git:'  # mở đầu mã phiên trong ai_viec


def _chu(v, dai):
    return ' '.join(str(v or '').encode('utf-8', 'replace').decode().split())[:dai]


def _luc(v):
    """Giờ của một bước, '' nếu chưa có hoặc không đọc được. Giờ có múi thì đổi về giờ máy chủ, giờ ở tương lai thì coi là lúc này."""
    try:
        g = dt.datetime.fromisoformat(v)
        return min((g.astimezone().replace(tzinfo=None) if g.tzinfo else g).isoformat(timespec='seconds'), bay_gio())
    except (TypeError, ValueError, OverflowError):
        return ''


def buoc_so(d):
    """Phần cần giữ của một dòng Sổ: {ten, yc, vuong, buoc: [{k, ten, luc, ai: [mã], kq, hong}]}, None khi không bước nào ghi ai. k: tên bước, để thêm bước vào giữa không làm lệch việc cũ. Dữ liệu lạ thì bỏ."""
    co, kq, da = {v['ma'] for v in DOI.VAI}, [], set()
    ds = d.get('tien_trinh')
    for b in ds[:30] if isinstance(ds, list) else ():
        if not isinstance(b, dict):
            continue
        ai, ten = b.get('ai'), _chu(b.get('ten'), 120)
        k = ten.lower()
        while k in da:
            k += '+'
        da.add(k)
        kq.append({'k': k, 'ten': ten, 'luc': _luc(b.get('luc')), 'ai': [a for a in (ai if isinstance(ai, list) else [ai]) if isinstance(a, str) and a in co][:4], 'kq': _chu(b.get('kq'), 200), 'hong': bool(b.get('hong'))})
    if not any(b['ai'] for b in kq):
        return None
    yc = d.get('duyet')
    return {'ten': _chu(d.get('hoi'), 70), 'yc': _chu(yc[0], 20) if isinstance(yc, list) and yc else '', 'vuong': _chu(d.get('van_de'), 200) if d.get('tt') == 'vuong' else '', 'buoc': kq}


def ten_viec(b, d):
    return f"{b['ten']} ({d['ten']})" if d['ten'] else b['ten']


def luong(biet):
    """{nhánh: mục của pl_git} -> các luồng cùng dạng với luồng Claude gửi. truoc: các bước đứng trước, để biết lượt kiểm duyệt được bước nào."""
    from .pl_git import _gio
    kq = []
    for nhanh, n in biet.items():
        d = n.get('doi')
        if not d or not n.get('hon'):
            continue
        day = _gio(n['luc']).isoformat(timespec='seconds')
        tu, cao, truoc = _gio(n.get('tu') or n['luc']).isoformat(timespec='seconds'), '', []
        for b in d['buoc']:
            luc = cao = max(b['luc'], cao) if b['luc'] else cao
            luc = luc if b['luc'] else ''  # giờ các bước không lùi, để người làm luôn được xét trước người kiểm
            for a in b['ai']:
                kq.append({'phien': TIEN + nhanh, 'luong': b['k'], 'ma': a, 'ten': ten_viec(b, d), 'yc': d['yc'], 'buoc_ten': b['ten'], 'truoc': truoc[:], 'xet': bool(luc), 'tu': min(tu, luc or day), 'luc': luc or day,
                           'ghi': b['kq'] if luc else d['vuong'], 'buoc': ('loi' if b['hong'] else 'xong') if luc else 'loi' if d['vuong'] else 'viet'})
            if not luc:
                break
            truoc.append(b['k'])
            tu = luc
    return kq


def chot(d, biet):
    """Nhánh đã vào bản chính, không còn, hoặc bước đã đổi tên: việc đang mở của nó không được treo mãi. Không ghi là có người duyệt khi không có bằng chứng."""
    from .pl_git import _gio
    for v in rows(d.execute("SELECT id,phien,luong,tt FROM ai_viec WHERE tt<>'xong' AND substr(phien,1,4)=?", (TIEN,))):
        n = biet.get(v['phien'][len(TIEN):])
        if n and n.get('la') or n and n.get('hon') and (not n.get('doi') or v['luong'] in {b['k'] for b in n['doi']['buoc']}):  # chưa đọc được thì chờ lần sau
            continue
        gop = bool(n) and not n.get('hon')
        if not gop and v['tt'] in ('lam', 'cho', 'vuong'):  # chưa làm xong gì: bỏ hẳn, bước hay nhánh trở lại thì tính là việc mới
            d.execute('DELETE FROM ai_viec WHERE id=?', (v['id'],))
            continue
        nen.sua(d, 'ai_viec', v['id'], {'tt': 'xong', 'xong': _gio(n['luc']).isoformat(timespec='seconds') if gop else '',
                                        'duyet_ghi': 'Bước đã đổi tên' if n and not gop else 'Nhánh đã đóng' if not gop else 'Đã vào bản chính, không ghi ai duyệt' if v['tt'] == 'duyet' else 'Đã vào bản chính'})


def nhan():
    """Gọi sau mỗi lần đọc xong kho mã."""
    from . import nv_ai, pl_git
    biet = pl_git.da_biet()['nhanh']
    nv_ai.nhan(luong(biet), lambda d: chot(d, biet))
