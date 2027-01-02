"""Sau mỗi lượt kiểm: chỗ lệch thành việc chờ duyệt ở Duyệt việc (yc_muc), và lưu số dòng lệch theo ngày cho màn Số liệu.

Một gốc một việc. Dự án chưa gom đúng giờ thì mọi lệch giữa các nơi của dự án đó, từ ngày ấy trở đi, nằm chung dưới nó.
Mức nguy thành việc ngay; mức canh phải còn nguyên qua hai lượt; gợi ý thì không. Việc chưa xong, hay đã loại trừ, xóa mà chỗ đó vẫn lệch, thì không tạo lại.
Hết lệch thì ghi một dòng vào việc, không tự đóng. Không tự duyệt, không giao đội, không sửa số.
Câu việc chỉ có tên và mã phép, tên dự án, ngày, số đếm: tuyệt đối không lấy chữ trong từng dòng lệch."""
import hashlib
import json
import re

from . import goi_thue, nen, so_yeu_cau as S, yc_duyet as Y, yc_phieu, yc_sua
from .gom import _cong
from .kiem_so_khop import GOC
from .kiem_so_phep import SO, _vn
from .nen import bay_gio, ghi, hom_nay, nhat_ky, rows

MOI_LUOT, GIU, VE = 5, 60, 14  # việc mới mỗi lượt; số ngày giữ lịch sử; số ngày gần nhất gửi cho màn
DAU, KHOA, KHOA_SU = 'tay:ks', 'kiem_so_viec', 'kiem_so_su'  # đầu khóa của việc trong yc_muc; hai dòng trong bảng rieng
NHOM_VIEC = ('khop', 'tien', 'kho', 'pos', 'qc')  # chỉ lệch số liệu mới thành việc của đội; chăm khách, nhân sự, quyền, cấu hình là việc của người phụ trách, chỉ hiện trên màn
UU, MO = {'nguy': 2, 'canh': 3}, ('moi', 'hang', 'gui', 'tam')
KHOP = 'Máy kiểm lại: '
_bam = lambda s: hashlib.sha256(s.encode()).hexdigest()[:10]  # noqa: E731


def _doc(khoa):
    r = nen.db().execute('SELECT gia_tri FROM rieng WHERE khoa=?', (khoa,)).fetchone()
    return json.loads(r[0]) if r else {}


def _ghi(d, khoa, v):
    d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (khoa, json.dumps(v, ensure_ascii=False)))


def _khoa(nguon, ma, da):
    return f'{nguon}:{ma}:{da}'


# ---------- Gốc chung ----------
def goc(dong, dau=lambda r: r['ct']):
    """dong: {mã phép Trung tâm: [dòng còn lệch]} -> ({khóa: {nguon, ma, da, dong: [(mã phép, dòng)]}}, {khóa các gốc đã xếp hết vào dưới gốc chưa gom})."""
    ra, nhap = {}, set()
    tre = {r['da']: r for r in dong.get(GOC, [])}
    for ma, ds in sorted(dong.items(), key=lambda o: o[0] != GOC):
        for r in ds:
            da = '' if r['da'] == 'tt' else r['da']
            cha = ma != GOC and SO[ma].nhom == 'khop' and da in tre and r.get('ngay', '') >= tre[da].get('ngay', '')
            k = _khoa('tt', GOC if cha else ma, da)
            if cha:
                nhap.add(_khoa('tt', ma, da))
            o = ra.setdefault(k, {'nguon': 'tt', 'ma': GOC if cha else ma, 'da': da, 'dong': [], 'dau': set()})
            o['dong'].append((ma, r))
            o['dau'].add(_bam(f"{ma}|{r['khoa']}|{dau(r)}"))
    return ra, nhap - set(ra)


def _gom_lai(dong, kq, so, dau):
    """Mọi gốc của lượt này, và hàm cho biết một khóa có đang không kiểm được không."""
    ra, nhap = goc(dong, dau)
    for k, o in ra.items():
        p = SO[o['ma']]
        o.update(ten=p.ten, muc=p.muc, nhom=p.nhom, luc=kq[o['ma']]['luc'], phep={m: sum(a == m for a, _ in o['dong']) for m in dict.fromkeys(a for a, _ in o['dong'])}, ngay=sorted({r['ngay'] for _, r in o['dong'] if r.get('ngay')}))
    hong = set()
    for da, s in so.items():
        for p in [] if isinstance(s, str) else s['ds']:
            k = _khoa('da', p['ma'], da)
            if s.get('dang') or not s.get('luc') or p['tt'] not in ('co', 'dat'):
                hong.add(k)
            elif p['tt'] == 'co':
                ra[k] = {'nguon': 'da', 'ma': p['ma'], 'da': da, 'ten': p['ten'], 'muc': p['muc'], 'nhom': p['nhom'], 'luc': s['luc'], 'phep': {p['ma']: p['so'] or 0}, 'ngay': [], 'dau': {'*'}, 'dong': []}

    def chua_ro(k):
        nguon, ma, da = k.split(':', 2)
        if nguon == 'da':
            return k in hong or isinstance(so.get(da, ''), str) or ma not in {p['ma'] for p in so[da]['ds']}
        r = kq.get(ma)
        return not r or r['tt'] != 'xong' or bool(r.get('du')) or (da in r['loi_da'] if da else bool(r['loi_da']))
    return ra, nhap, chua_ro


# ---------- Câu việc ----------
def _sach(s, dai=90):
    """Tên phép, tên dự án là chữ cố định. Vẫn che dãy số dài để không bao giờ lọt số điện thoại."""
    return ' '.join(re.sub(r'\d[\d .]{6,}\d', '', str(s)).split())[:dai]


def _gio(luc):
    return f'{luc[11:16]} ngày {_vn(luc)}'


def cau(o, ten, luc):
    """(tiêu đề, mô tả)."""
    da = _sach(ten.get(o['da'], '')) if o['da'] else ''
    if o['nguon'] == 'tt' and o['ma'] == GOC:
        tu = next(r for m, r in o['dong'] if m == GOC)['luc']
        tieu = f"{da} chưa gom số {'từ ' + _gio(tu) if tu else 'lần nào'}"
    else:
        tieu = _sach(o['ten']) + (f', {da}' if da else '')
    ngay = o['ngay']
    mo = ['Máy kiểm số liệu thấy chỗ lệch. Duyệt rồi mới xử lý.', 'Phép kiểm: ' + ', '.join(f'{m} ({n} dòng)' for m, n in o['phep'].items()) + '.',
          f'Dự án: {da}.' if da else '', f"Ngày bị lệch: {_vn(ngay[0])}{' tới ' + _vn(ngay[-1]) if ngay[-1] != ngay[0] else ''}." if ngay else '',
          f'Thấy lúc {_gio(luc)}. Xem từng dòng ở màn Số liệu của Quản trị.', 'Tìm nguyên nhân rồi sửa chỗ gốc, không sửa tay con số. Xong khi bấm Kiểm lại mà các phép trên không còn lệch.']
    return tieu[:yc_sua.TIEU], '\n'.join(c for c in mo if c)


def _ghi_kiem_lai(d, r, chu):
    """Thay dòng Máy kiểm lại ở cuối câu việc, giữ nguyên ngăn. Phiếu người duyệt đã chỉnh vẫn gắn với việc này."""
    cu, moi = r['hoi'], re.sub(rf'\n\n{KHOP}[^\n]*$', '', r['hoi'])[:Y.DAI - 120] + f'\n\n{KHOP}{chu}'
    d.execute('UPDATE yc_muc SET hoi=? WHERE id=?', (moi, r['id']))
    d.execute('UPDATE yc_phieu SET cau=? WHERE id=? AND cau=?', (yc_phieu.dau(moi), r['id'], yc_phieu.dau(cu)))
    nhat_ky(None, 'Sổ yêu cầu', f"{Y.ma(r['id'])}, máy kiểm lại: {chu}")


def _muc(d, khoa):
    """{khóa yc_muc: dòng kèm mo: việc còn mở}."""
    xong = Y._da_xong()
    return {r['khoa']: r | {'mo': r['tt'] in MO and r['id'] not in xong} for r in rows(d.execute('SELECT id,khoa,hoi,tieu,tt FROM yc_muc WHERE khoa IN(SELECT value FROM json_each(?))', (json.dumps(khoa),)))}


def dua_viec(dong, kq, so, ten, dau):
    """Trả các mã YC vừa tạo. Không hỏi dự án, không gọi mạng ở đây."""
    ra, nhap, chua_ro = _gom_lai(dong, kq, so, dau)
    luc, tao = bay_gio(), []
    with ghi() as d:
        st = _doc(KHOA)
        viec, thay = st.get('viec', {}), st.get('thay', {})
        muc = _muc(d, [v['khoa'] for v in viec.values()])
        for k, v in list(viec.items()):
            r = muc.get(v['khoa'])
            if k in ra or k in nhap:
                if r and r['mo'] and v['khop']:
                    v['khop'] = ''
                    _ghi_kiem_lai(d, r, f'lệch trở lại lúc {_gio(luc)}.')
                elif r and not r['mo'] and r['tt'] in MO:  # đội báo xong mà vẫn lệch thì được tạo việc mới
                    del viec[k]
            elif chua_ro(k):
                continue
            elif r and r['mo']:
                if not v['khop']:
                    v['khop'] = luc
                    _ghi_kiem_lai(d, r, f'đã khớp lúc {_gio(luc)}.')
            else:
                del viec[k]
        moi = [(k, o) for k, o in ra.items() if k not in viec and o['nhom'] in NHOM_VIEC and (o['muc'] == 'nguy' or o['muc'] == 'canh' and k in thay and thay[k]['luc'] < o['luc'] and o['dau'] & set(thay[k]['dau']))]
        moi.sort(key=lambda i: (i[1]['ma'] != GOC, i[1]['nhom'] != 'khop', i[1]['muc'] != 'nguy', -sum(i[1]['phep'].values()), i[0]))
        for k, o in moi[:MOI_LUOT]:
            tieu, mo = cau(o, ten, luc)
            v = yc_sua.them(None, Y.ghep(tieu, mo), UU[o['muc']], 'moi', dau=DAU, tieu=tieu, loai='sua')
            khoa = d.execute('SELECT khoa FROM yc_muc WHERE id=?', (v['id'],)).fetchone()[0]
            viec[k] = {'khoa': khoa, 'luc': luc, 'khop': '', 'phep': list(o['phep'])}
            tao.append(v['ma'])
        # Lượt này không kiểm được thì nhớ lượt trước, khỏi tính lại từ đầu
        thay = {k: v for k, v in thay.items() if k not in ra and chua_ro(k)} | {k: {'luc': o['luc'], 'dau': sorted(o['dau'])} for k, o in ra.items() if o['muc'] == 'canh'}
        _ghi(d, KHOA, {'viec': viec, 'thay': thay})
    return tao


# ---------- Lịch sử theo ngày ----------
def luu_ngay(dong, so):
    """Số dòng lệch (nguy, canh) của hôm nay, lượt cuối trong ngày thay lượt trước. thieu: dự án không lấy được kết quả."""
    dem = {}
    for ma, ds in dong.items():
        for r in ds if SO[ma].muc != 'goi_y' else ():
            k = ('tt', ma, r['da'], SO[ma].nhom)
            dem[k] = dem.get(k, 0) + 1
    for da, s in so.items():
        dem |= {('da', p['ma'], da, p['nhom']): p['so'] or 0 for p in ([] if isinstance(s, str) else s['ds']) if p['tt'] == 'co' and p['muc'] != 'goi_y'}
    nay, moc = hom_nay(), _cong(hom_nay(), -GIU)
    with ghi() as d:
        su = {n: v for n, v in _doc(KHOA_SU).items() if n >= moc}
        su[nay] = {'so': [[*k, n] for k, n in sorted(dem.items())], 'thieu': sorted(da for da, s in so.items() if isinstance(s, str) or not s.get('luc'))}
        _ghi(d, KHOA_SU, su)


def sau_luot(dong, kq, so, ten, dau):
    """Gọi sau mỗi lượt kiểm. so: {mã dự án: kết quả hoặc câu báo lỗi}, ten: {mã dự án: tên}. Máy chủ của khách thuê không có Duyệt việc nên chỉ lưu lịch sử."""
    luu_ngay(dong, so)
    return [] if goi_thue.LA_KHACH else dua_viec(dong, kq, so, ten, dau)


# ---------- Cho màn Số liệu ----------
def _thay_duoc(chu, cua, nguon, ma, da):
    return chu or (nguon == 'da' or ma in SO and not SO[ma].chu) and (da in cua or nguon == 'tt' and not da)


def cho_man(x, ten, dong):
    """{goc, viec, lich_su} theo đúng phần người này được xem. dong: dòng còn lệch người này thấy. ten: {mã: tên} dự án được xem."""
    chu, d = x.la('chu'), x.db
    viec = _doc(KHOA).get('viec', {})
    muc, mo_duoc, ds = _muc(d, [v['khoa'] for v in viec.values()]), S.duoc_xem(x.user), []
    for k, v in viec.items():
        nguon, ma, da = k.split(':', 2)
        r = muc.get(v['khoa'])
        if r and r['mo'] and _thay_duoc(chu, ten, nguon, ma, da):
            yc = Y.ma(r['id'])
            ds.append({'goc': k, 'nguon': nguon, 'da': da, 'ten_da': ten.get(da, ''), 'phep': v['phep'], 'nhom': SO[ma].nhom if nguon == 'tt' else '', 'yc': yc, 'ten': r['tieu'], 'tt': r['tt'], 'ten_tt': Y.TT[r['tt']],
                       'luc': v['luc'], 'khop': v['khop'], 'duong': f'#so-yeu-cau?tab=duyet&ma={yc}' if mo_duoc else ''})
    ra = []
    for k, o in goc(dong)[0].items():
        con = [(m, r) for m, r in o['dong'] if m != GOC]
        if o['ma'] == GOC and con:
            ra.append({'goc': k, 'da': o['da'], 'ten': next(r for m, r in o['dong'] if m == GOC)['ten'], 'so': len(con), 'con': [{'ma': m, 'ten': r['ten'], 'ct': r['ct']} for m, r in con[:20]]})
    su = [{'ngay': n, 'so': [{'da': da or 'tt', 'nhom': nhom, 'n': so} for nguon, ma, da, nhom, so in v['so'] if _thay_duoc(chu, ten, nguon, ma, da)], 'thieu': [m for m in v['thieu'] if m in ten]} for n, v in sorted(_doc(KHOA_SU).items())[-VE:]]
    return {'goc': ra, 'viec': sorted(ds, key=lambda v: (v['khop'] != '', v['luc'])), 'lich_su': su}
