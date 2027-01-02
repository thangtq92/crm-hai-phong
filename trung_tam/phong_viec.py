"""Số trên các biển của Phòng Claude và danh sách sự vụ mở ra khi bấm một biển (phong_claude.py gọi).

Biển: nguoi (Nhận việc), api (Kiểm), kho (Ghép), sao (Lên trang chính), may (Claude), phien (một phiên). Mỗi số là {k, ten, so, dich}: so None là chưa có tin,
không bao giờ thay bằng 0. Mỗi sự vụ là {chu, phu, luc, dich, muc}: dich là đường trong CRM (#...) hoặc trang kiểm trên GitHub, '' là không có nơi để mở.
Chữ Claude gửi về và câu ghi lần sửa chỉ là dữ liệu: màn phải thoát khi hiện, không ghép vào đường dẫn khi chưa mã hóa."""
import json
import re
from urllib.parse import quote

from . import cau_hinh, len_ban, lo_trinh, nen, so_yeu_cau as S, yc_duyet as Y
from .nen import Loi, lui_ngay, rows

BIEN = ('nguoi', 'api', 'kho', 'sao', 'may', 'phien')
TRAN = 40  # số dòng một hộp, muốn xem đủ thì mở màn gốc
DUYET, SO, GOLIVE, PHONG = '#so-yeu-cau?tab=duyet', '#so-yeu-cau', '#suc-khoe?the=golive', '#phong-claude'
BUOC = {'doc': 'Đang đọc', 'viet': 'Đang viết', 'kiem': 'Đang kiểm', 'day': 'Đang gửi lên', 'soat': 'Đang soát', 'ghep': 'Đã ghép', 'xong': 'Xong', 'loi': 'Đang hỏng', 'cho': 'Đang chờ'}
LAM = ('doc', 'viet', 'kiem', 'day', 'soat')
KIEM = re.compile(r'Kiểm ([\w./-]{1,100}): (đạt|hỏng)')  # câu claude_nhip.py viết cho mỗi lượt kiểm


def _so(k, ten, so, dich=''):
    return {'k': k, 'ten': ten, 'so': so, 'dich': dich}


def _dong(chu, phu='', luc='', dich='', muc=''):
    return {'chu': str(chu)[:200], 'phu': phu, 'luc': luc, 'dich': dich, 'muc': muc}


def _dem_vua():
    """Số việc Claude báo trong 24 giờ, theo kiểu. Lượt kiểm hỏng được báo kiểu 'loi' nên đếm riêng theo câu."""
    r = nen.db().execute("SELECT COALESCE(SUM(kieu='kiem'),0),COALESCE(SUM(kieu='loi' AND chu GLOB 'Kiểm *: hỏng'),0),COALESCE(SUM(kieu='ghep'),0) FROM pc_vua WHERE luc>=?", (lui_ngay(1),)).fetchone()
    return {'dat': r[0], 'hong': r[1], 'ghep': r[2]}


def _nhan_24h():
    moc = lui_ngay(1)[:16]
    return [d for d in S.doc() if d['kieu'] == 'yeu_cau' and d['luc'] >= moc]


def so_bien(bao, cu, yc, gl, ds_ban, tom, luong):
    """{biển: [số]} cho mọi biển trừ phien. bao: phần Claude báo lần cuối, cu: đã quá lâu không báo."""
    t, v, co = len_ban.tinh_trang(), _dem_vua(), bool(bao.get('bao_luc'))
    kiem, ghep, ngay, tuan = bao.get('kiem') or {}, bao.get('ghep') or {}, lui_ngay(1), lui_ngay(6)[:10]  # 7 ngày lịch kể cả hôm nay, đúng cách Lịch sử Golive đếm
    dem = lambda *b: sum(r['buoc'] in b for r in luong) if co else None  # noqa: E731
    cho_kiem = t.get('dang_kiem') or 0 if t else None
    return {
        'nguoi': [_so('gap', 'Việc gấp', yc['gap'], DUYET), _so('moi', 'Chờ bạn duyệt', yc['moi'], DUYET), _so('duyet', 'Đã duyệt, chờ làm', yc['duyet'], DUYET + '&ngan=hang'),
                  _so('ban', 'Chờ bạn trả lời', yc['ban'], SO + '?tt=cho_ban'), _so('nhan', 'Nhận trong 24 giờ', len(_nhan_24h()), SO)],
        'api': [_so('dang', 'Đang kiểm', None if cu or not kiem else kiem['dang']), _so('dat', 'Nhánh đạt', kiem.get('dat')), _so('hong', 'Nhánh hỏng', kiem.get('hong')),
                _so('lan', 'Lần kiểm trong 24 giờ', v['dat'] + v['hong'] if co else None), _so('cho_kiem', 'Lần sửa chưa kiểm xong', cho_kiem, GOLIVE)],
        'kho': [_so('soat', 'Đang soát', None if cu else dem('soat')), _so('ghep', 'Phần đã ghép', ghep.get('so')), _so('moi', 'Ghép trong 24 giờ', v['ghep'] if co else None),
                _so('cho_len', 'Lần sửa chờ lên', len((t.get('moi') or {}).get('sua') or []) if t else None, GOLIVE)],
        'sao': [_so('ngay', 'Bản lên trong 24 giờ', sum(b['luc'] >= ngay for b in ds_ban) if ds_ban else None, GOLIVE), _so('tuan', 'Bản lên trong 7 ngày', sum(b['luc'] >= tuan for b in ds_ban) if ds_ban else None, GOLIVE),
                _so('cho', 'Bản chờ duyệt', int(bool(gl['cho'])) if t else None, GOLIVE), _so('cho_kiem', 'Lần sửa chưa kiểm xong', cho_kiem, GOLIVE)],
        'may': [_so('chay', 'Luồng đang chạy', None if cu else tom['dang_lam']), _so('xong', 'Xong trong 24 giờ', tom['xong'] if co else None), _so('hong', 'Đang hỏng', dem('loi')), _so('cho', 'Đang chờ', dem('cho'))]}


# ---------- Danh sách sự vụ ----------
def _yc_cua(ds):
    """{chỗ trong ds: mã YC} của các câu có nhắc một yêu cầu đang có thật, để dòng dẫn thẳng tới yêu cầu đó."""
    thay = {i: int(m[1]) for i, s in enumerate(ds) if (m := re.search(r'\byc-(\d{1,9})(?!\d)', s, re.I))}
    co = {r[0] for r in nen.db().execute("SELECT id FROM yc_muc WHERE tt<>'xoa' AND id IN(SELECT value FROM json_each(?))", (json.dumps(sorted(set(thay.values()))),))} if thay else set()
    return {i: Y.ma(n) for i, n in thay.items() if n in co}


def _toi_phien(ma):
    return f'{PHONG}?phien={quote(ma, safe="")}' if ma else ''


def _luong(ds, ten):
    """Dòng cho các luồng: có mã yêu cầu thì tới yêu cầu, không thì tới bảng luồng của phiên."""
    yc = _yc_cua([f"{r['ten']} {r['ma']} {r['ghi']}" for r in ds])
    return [_dong(r['ten'], ', '.join(x for x in (BUOC[r['buoc']], ten.get(r['phien'], ''), yc.get(i, ''), r['ghi']) if x), r['luc'], f'{DUYET}&ma={yc[i]}' if i in yc else _toi_phien(r['phien']),
                  {'loi': 'do', 'cho': 'vang', 'xong': 'xanh', 'ghep': 'xanh'}.get(r['buoc'], '')) for i, r in enumerate(ds)]


def _vua(dk, ten):
    """Việc Claude báo trong 7 ngày, mới nhất trước. dk là điều kiện viết sẵn trong tệp này. Lượt kiểm dẫn tới trang kiểm của nhánh đó trên GitHub."""
    ds = rows(nen.db().execute(f'SELECT luc,kieu,chu,phien FROM pc_vua WHERE luc>=? AND ({dk}) ORDER BY luc DESC LIMIT ?', (lui_ngay(7), TRAN + 1)))
    yc, kq, kho = _yc_cua([r['chu'] for r in ds]), [], cau_hinh.lay('kho_ma')
    for i, r in enumerate(ds):
        k = KIEM.fullmatch(r['chu'])
        dich = f'{kho}/actions?query={quote("branch:" + k[1], safe="")}' if k else f'{DUYET}&ma={yc[i]}' if i in yc else _toi_phien(r['phien']) if r['phien'] in ten else ''
        kq.append(_dong(r['chu'], ', '.join(x for x in (ten.get(r['phien'], ''), yc.get(i, '')) if x), r['luc'], dich, 'do' if r['kieu'] == 'loi' else 'xanh'))
    return kq


def _ds_nguoi(gap):
    """Việc chưa xong, gấp trước, rồi tới việc nhận trong 24 giờ đã xong."""
    from . import pl_luong  # tệp đó đọc lại phong_claude, nơi nạp tệp này
    mo = pl_luong.gan(lo_trinh._mo())  # việc không ai làm mang chữ Chưa ai làm
    xep = ('moi', 'cho_ban', 'vuong', 'hang', 'dang', 'gui', 'cho_len', 'tam')
    mo.sort(key=lambda d: (d['ma'] not in gap, xep.index(d['tt'])))
    toi = lambda noi, ma: f'{DUYET}&ma={ma}' if noi == 'duyet' else f'{SO}?ma={ma}'  # noqa: E731
    co = {m for d in mo for m in (d['ma'], *d.get('cac_dong', ()))}
    return [_dong(d['chu'], ', '.join(x for x in ('Gấp' if d['ma'] in gap else '', d['ten_tt'], d['ma'] if d['noi'] == 'duyet' else '') if x), d['luc'], toi(d['noi'], d['ma']),
                  'do' if d['ma'] in gap or d['tt'] == 'vuong' else 'vang' if d['tt'] in ('moi', 'cho_ban') else '') for d in mo] + \
           [_dong(d['hoi'], S.TT[d['tt']] + (f", bản {d['ban']}" if d['ban'] else ''), d['luc'], toi('so', d['id']), 'xanh') for d in map(S.da_len, _nhan_24h()) if d['id'] not in co]


def _ds_cho_len(vuong):
    """Tình trạng bản mới do máy chủ ghi: bản đã kiểm đạt đang chờ lên, chỗ vướng, số lần sửa chưa kiểm xong."""
    t = len_ban.tinh_trang()
    m = t.get('moi') or {}
    ds = [_dong(f"Bản {m.get('so')} đã kiểm đạt. {m.get('tom') or ''}", f"{m.get('phep') or 0} phép kiểm, {len(m.get('sua') or [])} lần sửa, {'chờ bạn duyệt' if len_ban.phai_duyet(t) else 'sắp tự lên'}", str(m.get('kiem_luc') or ''), GOLIVE, 'vang')] if m.get('ma') else []
    ds += [_dong('Bản mới chưa lên được', vuong, str(t.get('xem_luc') or ''), GOLIVE, 'do')] if vuong else []
    return ds + ([_dong(f"{t['dang_kiem']} lần sửa chưa kiểm xong", 'Lên trang chính sau khi kiểm đạt', str(t.get('xem_luc') or ''), GOLIVE)] if t.get('dang_kiem') else [])


def danh_sach(bien, phien, luong, cac_phien, gap, vuong, ds_ban):
    """(sự vụ của một biển, đường tới màn gốc)."""
    ten = {p['ma']: p['ten'] for p in cac_phien}
    loc = lambda *b: _luong([r for r in luong if r['buoc'] in b], ten)  # noqa: E731
    if bien == 'nguoi':
        return _ds_nguoi(gap), DUYET
    if bien == 'api':
        return loc('kiem', 'day') + _ds_cho_len(vuong) + _vua("kieu='kiem' OR kieu='loi' AND chu GLOB 'Kiểm *'", ten), cau_hinh.lay('kho_ma') + '/actions'
    if bien == 'kho':
        sua = (len_ban.tinh_trang().get('moi') or {}).get('sua') or []
        return loc('soat') + _vua("kieu='ghep'", ten) + [_dong(s, 'Chờ lên cùng bản mới', '', GOLIVE) for s in sua], GOLIVE
    if bien == 'sao':
        return _ds_cho_len(vuong) + [_dong(f"Bản {b['so']}. {b['tom']}", f"{'Đang chạy, ' if not i else ''}{b['moi']} cập nhật, {b['sua']} lỗi đã sửa", b['luc'], f"{GOLIVE}&ban={b['so']}", '' if i else 'xanh') for i, b in enumerate(ds_ban)], GOLIVE
    if bien == 'phien' and phien not in ten:
        raise Loi('Phiên này không còn trong danh sách', 404)
    xep = ('loi', 'cho', *LAM, 'xong', 'ghep')
    return _luong(sorted((r for r in luong if bien == 'may' or r['phien'] == phien), key=lambda r: xep.index(r['buoc'])), ten), _toi_phien(phien) if bien == 'phien' else PHONG
