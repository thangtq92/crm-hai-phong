"""Gộp số của nhiều dự án Dịch vụ cho ba Phòng Marketing, Media, Quảng cáo (phong_marketing.py). Hàm thuần: nhận số đã hỏi, không gọi dự án, không đọc dữ liệu."""
from .nen import Loi

DEM = ('dang', 'cho', 'hong', 'dat7')  # số đếm của một vai, cộng giữa các dự án
CHAT = ('lan', 'dat1', 'lai')  # như trên, dự án còn chạy bản cũ chưa gửi thì bỏ qua, không thay bằng 0
NHIEU = 40  # số mã nhận trong một lần lọc


def tach(chu):
    """'a,b' -> ['a', 'b'], bỏ trùng, giữ thứ tự. '' là tất cả."""
    ds = list(dict.fromkeys(m for m in (p.strip() for p in str(chu or '').split(',')) if m))
    if len(ds) > NHIEU:
        raise Loi('Chọn quá nhiều dự án trong một lần')
    return ds


def loc(ds, ma):
    """Các dự án được chọn, theo thứ tự của ds. Không chọn mã nào là lấy tất cả; có mã lạ thì báo, không lặng lẽ bỏ qua."""
    if set(ma) - {d['ma'] for d in ds}:
        raise Loi('Không có dự án này', 404)
    return [d for d in ds if d['ma'] in ma] if ma else ds


def _cong(a, b):
    return [x + y for x, y in zip(a, b, strict=True)]


def so(cac):
    """[số của một dự án] -> một số chung cùng dạng dv_mkt_so.so. Không có dự án nào trả lời thì None, không thay bằng 0."""
    ra = None
    for s in cac:
        if ra is None:
            ra = s | {'vai': {k: dict(v) for k, v in s['vai'].items()}, 'video': dict(s['video']), 'kpi': dict(s['kpi'])}
            continue
        for k, v in s['vai'].items():
            c = ra['vai'].setdefault(k, v | dict.fromkeys((*DEM, 'bat', *(x for x in CHAT if x in v)), 0))
            c.update({x: c[x] + v[x] for x in DEM}, **{x: c.get(x, 0) + v[x] for x in CHAT if x in v}, bat=int(bool(c['bat'] or v['bat'])), cuoi=max(c['cuoi'], v['cuoi']))
        ra['video'] = {k: _cong(c, s['video'][k]) if isinstance(c, list) else c + s['video'][k] for k, c in ra['video'].items()}
        ra['kpi'] = {k: c + s['kpi'][k] for k, c in ra['kpi'].items()}
        ra |= {'cd': _cong(ra['cd'], s['cd']), 'bai': _cong(ra['bai'], s['bai']), 'cong': ra['cong'] or s['cong']} | {k: ra[k] + s[k] for k in ('tre', 'cho_lau', 'dang7', 'ctx')}
    return ra
