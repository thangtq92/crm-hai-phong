"""Sau mỗi lượt kiểm: chỗ lệch thành việc chờ duyệt ở Duyệt việc (yc_muc). Lịch sử và phần đưa ra màn ở kiem_so_su.py.

Chỉ phép có tên trong VIEC_TT, VIEC_DA mới thành việc: phép nói hai con số phải bằng nhau mà khác nhau. Phép khác, kể cả phép thêm sau này, chỉ hiện trên màn.
Một gốc một việc. Dự án chưa lấy được số thì mọi lệch giữa các nơi của dự án đó, từ ngày ấy trở đi, nằm chung dưới nó. Lệch phải còn nguyên qua CHO_DB phút và hai lượt (KH.theo_doi).
Việc nhớ đúng từng chỗ lệch của nó (cho: [[mã phép, ngày]]). Chỉ ghi đã khớp khi mọi chỗ đó đều được so lại và bằng nhau; không so lại được, hay có người bấm Đúng là vậy, thì việc còn mở và ghi lý do.
Việc bị loại, bị xóa thì các chỗ của nó không tạo lại; ngày lệch mới thì tạo việc mới. Không tự đóng, không tự duyệt, không giao đội, không sửa số.
Câu việc chỉ có tên và mã phép, tên dự án, ngày, số đếm: tuyệt đối không lấy chữ trong từng dòng lệch."""
import json
import re

from . import yc_duyet as Y, yc_phieu, yc_sua
from .kiem_so_khop import CHO_DB, GOC, KHOA_VIEC as KHOA, doc as _doc, phut
from .kiem_so_phep import SO, _vn
from .nen import bay_gio, ghi, hom_nay, nhat_ky, rows

MOI_NGAY, MO_TOI_DA = 5, 10  # việc tự tạo mỗi ngày; việc tự tạo còn mở cùng lúc. Cả hai tính cho cả hệ thống
DAU = 'tay:ks'  # đầu khóa của việc trong yc_muc
VIEC_TT = ('khop_gom', 'khop_ngay', 'khop_hom_nay')  # phép của Trung tâm
VIEC_DA = ('tong_lech', 'mon_lech', 'pos_lech_ngay')  # phép của dự án: tổng đơn khác phép cộng, tiền món khác tiền hàng, doanh số ngày khác POS Cake
UU, MO = {'nguy': 2, 'canh': 3}, ('moi', 'hang', 'gui', 'tam')
KHOP, PHEP, NGAY = 'Máy kiểm lại: ', 'Phép kiểm: ', 'Ngày bị lệch: '


def ghi_rieng(d, khoa, v):
    d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (khoa, json.dumps(v, ensure_ascii=False)))


def _khoa(nguon, ma, da):
    return f'{nguon}:{ma}:{da}'


# ---------- Câu việc ----------
def _sach(s, dai=90):
    """Tên phép, tên dự án là chữ cố định. Vẫn che dãy số dài để không bao giờ lọt số điện thoại."""
    return ' '.join(re.sub(r'\d[\d .]{6,}\d', '', str(s)).split())[:dai]


def _gio(luc):
    return f'{luc[11:16]} ngày {_vn(luc)}'


def _dong_phep(phep):
    return PHEP + ', '.join(f'{m} ({n} dòng)' for m, n in phep.items()) + '.'


def _dong_ngay(ngay):
    return f"{NGAY}{_vn(ngay[0])}{' tới ' + _vn(ngay[-1]) if ngay[-1] != ngay[0] else ''}{f', {len(ngay)} ngày' if len(ngay) > 1 else ''}." if ngay else ''


def cau(o, ten, luc):
    """(tiêu đề, mô tả)."""
    da = _sach(ten.get(o['da'], ''))
    tieu = f"Chưa lấy được số từ {da} {'kể từ ' + _gio(o['tu']) if o['tu'] else 'lần nào'}" if o['ma'] == GOC else f"{_sach(o['ten'])}, {da}"
    mo = ['Máy kiểm số liệu thấy chỗ lệch. Duyệt rồi mới xử lý.', _dong_phep(o['phep']), f'Dự án: {da}.', _dong_ngay(o['ngay']),
          f'Thấy lúc {_gio(luc)}. Xem từng dòng ở màn Số liệu của Quản trị.', 'Tìm nguyên nhân rồi sửa chỗ gốc, không sửa tay con số. Xong khi bấm Kiểm lại mà các phép trên không còn lệch.']
    return tieu[:yc_sua.TIEU], '\n'.join(c for c in mo if c)


def _cap_nhat(d, r, phep, ngay, chu):
    """Cập nhật dòng phép kiểm, dòng ngày, và dòng Máy kiểm lại ở cuối câu việc; giữ nguyên ngăn. Phiếu người duyệt đã chỉnh vẫn gắn với việc này. Dòng nào người duyệt đã bỏ thì không thêm lại."""
    cu, moi = r['hoi'], r['hoi']
    for dau, dong in ((PHEP, _dong_phep(phep) if phep else ''), (NGAY, _dong_ngay(ngay))):
        if dong:
            moi = re.sub(rf'^{dau}.*$', lambda _, c=dong: c, moi, count=1, flags=re.M)
    if chu:
        duoi = f'\n\n{KHOP}{chu}'
        moi = re.sub(rf'\n\n{KHOP}[^\n]*$', '', moi)[:Y.DAI - len(duoi)] + duoi
        nhat_ky(None, 'Sổ yêu cầu', f"{Y.ma(r['id'])}, máy kiểm lại: {chu}")
    if moi != cu:
        d.execute('UPDATE yc_muc SET hoi=? WHERE id=?', (moi, r['id']))
        d.execute('UPDATE yc_phieu SET cau=? WHERE id=? AND cau=?', (yc_phieu.dau(moi), r['id'], yc_phieu.dau(cu)))
        r['hoi'] = moi


def cac_muc(d, khoa):
    """{khóa yc_muc: dòng kèm mo: việc còn mở}."""
    xong = Y._da_xong()
    return {r['khoa']: r | {'mo': r['tt'] in MO and r['id'] not in xong} for r in rows(d.execute('SELECT id,khoa,hoi,tieu,tt FROM yc_muc WHERE khoa IN(SELECT value FROM json_each(?))', (json.dumps(khoa),)))}


def _dang_mo(d):
    """Số việc máy tự tạo còn mở, của cả hệ thống."""
    xong = Y._da_xong()
    return sum(r[0] not in xong for r in d.execute('SELECT id FROM yc_muc WHERE khoa>=? AND khoa<? AND tt IN(SELECT value FROM json_each(?))', (DAU + '#', DAU + '$', json.dumps(MO))))


# ---------- Từng chỗ lệch ----------
def _cac_cho(kq, dang_bo):
    """{(mã phép, mã dự án, ngày): {n: số dòng, chac: đã qua thời gian chờ, bo: lúc có người ghi đúng, '' nếu còn dòng chưa ai ghi}} của mọi chỗ lượt này thấy lệch."""
    ra = {}
    for ma, r in kq.items():
        for khoa, (da, ngay, _, muc) in r.get('o', {}).items() if ma in SO else ():
            if muc:
                c, bo = ra.setdefault((ma, da, ngay), {'n': 0, 'chac': False, 'bo': []}), dang_bo.get(ma, {}).get(khoa, '')
                c['n'] += not bo
                c['chac'] |= muc == 2 and not bo
                c['bo'].append(bo)
    return {k: c | {'bo': max(c['bo']) if all(c['bo']) else ''} for k, c in ra.items()}


def _vi_sao(ma, da, kq, ten):
    """Vì sao một chỗ của Trung tâm lượt này chưa so lại được."""
    r = kq.get(ma) or {}
    if da not in ten:
        return 'dự án đang tắt'
    return {'hong': 'phép kiểm đang hỏng', 'chua_nguon': 'chưa có nguồn số'}.get(r.get('tt')) or _sach(r.get('loi_da', {}).get(da, ''), 120) or 'lượt này chưa so tới ngày đó'


def _xet(k, v, cho, kq, so, ten):
    """(lech | khop | xac_nhan | chua, lý do) của một việc đang mở, None nếu dự án còn đang kiểm. Bỏ khỏi v['cho'] chỗ đã so lại thấy bằng nhau."""
    nguon, ma, da = k.split(':', 2)
    if nguon == 'da':
        s = so.get(da)
        if not isinstance(s, dict):
            return 'chua', 'dự án đang tắt' if s is None else _sach(s, 120)
        p = next((p for p in s['ds'] if p['ma'] == ma), None)
        if s.get('dang'):
            return None
        if p and p['tt'] == 'co':
            v['so'] = p['so'] or 0
            return 'lech', ''
        # Dự án chỉ gửi số đếm: hết dòng có thể do đã sửa, do có người bỏ qua, hay do quá số ngày phép này xét
        return 'chua', 'dự án báo không còn dòng nào nhưng chỉ gửi số đếm, mở dự án xem dòng đó đã sửa hay đang bỏ qua' if p and p['tt'] == 'dat' else 'phép kiểm ở dự án chưa chạy được'
    v['cho'] = [c for c in v['cho'] if c[1] not in kq.get(c[0], {}).get('bang', {}).get(da, ())]
    if not v['cho']:
        return 'khop', ''
    lech = [cho[i] for m, n in v['cho'] if (i := (m, da, n)) in cho]
    if any(not c['bo'] for c in lech):
        return 'lech', ''
    if len(lech) == len(v['cho']):
        return 'xac_nhan', f"có người xác nhận dòng này đúng lúc {_gio(max(c['bo'] for c in lech))}"
    return 'chua', next(_vi_sao(m, da, kq, ten) for m, n in v['cho'] if (m, da, n) not in cho)


def _kiem_lai(d, k, v, r, cho, kq, so, ten, luc):
    """Ghi vào việc đang mở điều lượt này thấy. Không đổi gì thì không ghi."""
    xet = _xet(k, v, cho, kq, so, ten)
    if not xet:
        return
    kiem, ly = xet
    chu = {'khop': f'đã khớp lúc {_gio(luc)}.', 'lech': f"{'lệch trở lại' if v['khop'] else 'vẫn còn lệch'} lúc {_gio(luc)}.", 'xac_nhan': f'{ly}, việc còn mở.', 'chua': f'chưa kiểm lại được lúc {_gio(luc)}, việc còn mở. Lý do: {ly}.'}[kiem]
    doi = (kiem, ly) != (v['kiem'], v['ly'])
    v.update(kiem=kiem, ly=ly, khop=v['khop'] or luc if kiem == 'khop' else '')
    _, ma, da = k.split(':', 2)
    phep = {}
    for m, n in v['cho']:
        if so_dong := cho.get((m, da, n), {}).get('n'):
            phep[m] = phep.get(m, 0) + so_dong
    if k.startswith('da:') and kiem == 'lech':
        phep = {ma: v['so']}
    v['phep'] = list(phep) or v['phep']
    _cap_nhat(d, r, phep, sorted({n for _, n in v['cho'] if n}), chu if doi else '')


# ---------- Chỗ nào được thành việc ----------
def _goc_tt(cho, kq, viec, loai, ten):
    """Gốc mới từ các phép của Trung tâm: {khóa: gốc}. Chỗ lệch mới thuộc gốc đang có việc mở thì ghi thẳng vào việc đó."""
    tre, ra = {r['da']: r for r in kq.get(GOC, {}).get('ds', [])}, {}
    cua = {(m, k.split(':', 2)[2], n) for k, v in viec.items() for m, n in v['cho']}

    def duoc(i):
        return cho[i]['chac'] and i[0] in VIEC_TT and i[1] in ten and [i[0], i[2]] not in loai.get(i[1], [])
    for i in sorted(cho):
        ma, da, ngay = i
        if i in cua or not duoc(i):
            continue
        g = GOC if da in tre and ngay >= tre[da]['ngay'] else ma
        k, goc = _khoa('tt', g, da), (GOC, da, '')
        if g == GOC and ma != GOC and k not in viec and not (goc in cho and duoc(goc)):
            continue  # gốc còn đang chờ, đã được xác nhận hoặc đã bị loại: lệch bên dưới cũng vậy
        if k in viec:
            viec[k]['cho'].append([ma, ngay])
            continue
        o = ra.setdefault(k, {'ma': g, 'da': da, 'ten': SO[g].ten, 'muc': SO[g].muc, 'nhom': 'khop', 'tu': tre[da]['luc'] if g == GOC else '', 'phep': {}, 'cho': []})
        o['phep'][ma] = o['phep'].get(ma, 0) + cho[i]['n']
        o['cho'].append([ma, ngay])
    for o in ra.values():
        o['phep'] = dict(sorted(o['phep'].items(), key=lambda p: p[0] != GOC))
        o['ngay'] = sorted({n for _, n in o['cho'] if n})
    return ra


def _goc_da(so, viec, st):
    """Gốc mới từ phép của các dự án, và nhớ mỗi phép thấy lệch từ lượt nào. Dự án chỉ gửi số đếm nên việc đã loại chỉ tạo lại khi số dòng tăng."""
    thay, loai, ra = st['thay'], st['loai_da'], {}
    for da, s in so.items():
        for p in s['ds'] if isinstance(s, dict) and s.get('luc') and not s.get('dang') else ():
            k = _khoa('da', p['ma'], da)
            if p['ma'] not in VIEC_DA or p['tt'] not in ('co', 'dat'):
                continue
            if p['tt'] == 'dat':
                thay.pop(k, None)
                loai.pop(k, None)
                continue
            n, t = p['so'] or 0, thay.setdefault(k, [s['luc'], s['luc']])
            t[1] = max(t[1], s['luc'])
            if k in loai and n <= loai[k]:
                loai[k] = n
            elif k not in viec and phut(*t) >= CHO_DB:
                ra[k] = {'ma': p['ma'], 'da': da, 'ten': p['ten'], 'muc': p['muc'], 'nhom': p['nhom'], 'tu': '', 'phep': {p['ma']: n}, 'cho': [], 'ngay': []}
    return ra


def cho_luot_hai():
    """Các dự án có phép thấy lệch một lượt, đã đủ CHO_DB phút mà chưa có lượt hai."""
    nay = bay_gio()
    return {k.split(':', 2)[2] for k, (a, b) in _doc(KHOA).get('thay', {}).items() if phut(a, b) < CHO_DB <= phut(a, nay)}


def dua_viec(kq, dang_bo, so, ten):
    """kq: kết quả các phép của Trung tâm; dang_bo: {mã phép: {khóa dòng: lúc có người ghi đúng}}; so: {mã dự án: kết quả hoặc câu báo lỗi}; ten: {mã: tên} dự án đang bật.
    Trả các mã YC vừa tạo. Không hỏi dự án, không gọi mạng ở đây."""
    luc, nay, tao, cho = bay_gio(), hom_nay(), [], _cac_cho(kq, dang_bo)
    with ghi() as d:
        st = {'viec': {}, 'thay': {}, 'loai': {}, 'loai_da': {}, 'tao': {}} | _doc(KHOA)
        viec = st['viec']
        loai = {da: [c for c in ds if c[1] not in kq.get(c[0], {}).get('bang', {}).get(da, ())] for da, ds in st['loai'].items()}  # so lại đã bằng thì quên, lệch lần mới là chuyện mới
        muc = cac_muc(d, [v['khoa'] for v in viec.values()])
        for k, v in list(viec.items()):
            r = muc.get(v['khoa'])
            if r and r['mo']:
                continue
            del viec[k]
            if not r or r['tt'] not in MO:  # bị loại, bị xóa. Còn đội báo xong mà vẫn lệch thì được tạo việc mới
                da = k.split(':', 2)[2]
                if k.startswith('da:'):
                    st['loai_da'][k] = v['so']
                else:
                    loai.setdefault(da, []).extend(v['cho'])
        moi = [*(_goc_tt(cho, kq, viec, loai, ten) | _goc_da(so, viec, st)).items()]
        for k, v in viec.items():
            _kiem_lai(d, k, v, muc[v['khoa']], cho, kq, so, ten, luc)
        moi.sort(key=lambda i: (i[1]['ma'] != GOC, i[1]['nhom'] != 'khop', i[1]['muc'] != 'nguy', -sum(i[1]['phep'].values()), i[0]))
        mo, hom = _dang_mo(d), st['tao'].get(nay, 0)
        duoc = max(0, min(MOI_NGAY - hom, MO_TOI_DA - mo))
        for k, o in moi[:duoc]:
            tieu, mo_ta = cau(o, ten, luc)
            v = yc_sua.them(None, Y.ghep(tieu, mo_ta), UU.get(o['muc'], 3), 'moi', dau=DAU, tieu=tieu, loai='sua')
            khoa = d.execute('SELECT khoa FROM yc_muc WHERE id=?', (v['id'],)).fetchone()[0]
            viec[k] = {'khoa': khoa, 'luc': luc, 'khop': '', 'kiem': 'lech', 'ly': '', 'phep': list(o['phep']), 'cho': o['cho'], 'so': sum(o['phep'].values())}
            tao.append(v['ma'])
        het = 'mo' if mo + len(tao) >= MO_TOI_DA else 'ngay'
        con = [{'goc': k, 'da': o['da'], 'dong': sum(o['phep'].values()), 'ly': het} for k, o in moi[duoc:]]
        ghi_rieng(d, KHOA, st | {'loai': {da: ds for da, ds in loai.items() if ds}, 'tao': {nay: hom + len(tao)}, 'con': con})
    return tao
