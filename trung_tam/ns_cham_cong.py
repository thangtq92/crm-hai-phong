"""Nhân sự, mảng Chấm công: bấm vào ca, ra ca, lịch công của mình, cài đặt ca và mạng văn phòng. Hợp đồng: NHAN-SU.md"""
import datetime as dt
import ipaddress
import json

from . import nen, thong_bao
from . import ns_ca_de_nghi as DN, ns_don_tu as DT, ns_nen as N
from .nen import Loi, one, route, rows

SANG_SOM = '05:00'  # ra ca trước giờ này vẫn có thể là của hôm qua
BAM_DUP = 60        # giây
LUI_SUA = 45        # đơn Bổ sung giờ công nhận tối đa bấy nhiêu ngày trước (mảng Đơn từ kiểm lại)
MAY = {'dt': 'Điện thoại', 'pc': 'Máy tính'}  # từ 27/12/2026 chỉ nhận máy tính, 'dt' còn ở các lần bấm cũ
CHI_MAY_TINH = 'Công ty chỉ ghi nhận chấm công trên máy tính. Lần bấm này trên điện thoại hoặc máy tính bảng không được tính. Mở CRM trên máy tính rồi bấm lại'


def _lui(d, n):
    return (dt.date.fromisoformat(d) - dt.timedelta(n)).isoformat()


# ---------- Mạng văn phòng ----------
def _ip(s):
    try:
        i = ipaddress.ip_address(s)
    except ValueError:
        return None
    return getattr(i, 'ipv4_mapped', None) or i


def trong_vp(ip, mang):
    """1 nếu địa chỉ thuộc mạng văn phòng. Chưa khai mạng nào thì nơi nào cũng tính là văn phòng."""
    i = _ip(ip)
    return int(not mang or i is not None and any(i in ipaddress.ip_network(m) for m in mang))


def mang_cua(ip):
    """Địa chỉ đang dùng, viết thành một mạng để lưu. IPv6: mỗi máy một địa chỉ nên lấy cả dải /64 của nơi đó."""
    i = _ip(ip)
    if i is None:
        return ''
    return str(i) if i.version == 4 else str(ipaddress.ip_network(f'{i}/64', strict=False))


def _doc_mang(v):
    if not isinstance(v, list) or len(v) > 20:
        raise Loi('Danh sách mạng chưa đúng')
    kq = []
    for s in v:
        s = nen.chuoi(s, 50)
        try:
            m = ipaddress.ip_network(s, strict=False)
        except ValueError:
            raise Loi(f'Địa chỉ mạng {s or "trống"} chưa đúng. Ví dụ đúng: 113.161.20.5') from None
        if m.prefixlen < (8 if m.version == 4 else 32):
            raise Loi(f'Dải {s} quá rộng, gần như nơi nào cũng thành văn phòng')
        s = str(m.network_address) if m.num_addresses == 1 else str(m)
        if s not in kq:
            kq.append(s)
    return kq


# ---------- Trạng thái hôm nay ----------
def _gio_cham(nv_id, d):
    """(vào đầu tiên, ra cuối cùng) còn hiệu lực của một ngày công, dạng ISO hoặc ''. Ra trước lúc vào thì không tính, giống N.tinh_ngay."""
    return _vao_ra(N.db().execute('SELECT loai,luc FROM cham WHERE nv_id=? AND ngay=? AND bo=0 ORDER BY luc', (nv_id, d)).fetchall())


def _vao_ra(ds):
    vao = next((r['luc'] for r in ds if r['loai'] == 'vao'), '')
    return vao, next((r['luc'] for r in reversed(ds) if r['loai'] == 'ra' and r['luc'] >= vao), '')


def ngay_ra(nv_id, luc):
    """Ngày công mà lần Ra ca lúc này thuộc về: thường là hôm nay; quá nửa đêm mà ca hôm qua chưa kết thúc thì là hôm qua."""
    nay = luc.date().isoformat()
    if luc.strftime('%H:%M') < SANG_SOM and not _gio_cham(nv_id, nay)[0]:
        qua = _lui(nay, 1)
        vao, ra = _gio_cham(nv_id, qua)
        if vao and (not ra or ra[:10] == nay):  # bấm ra lại sau nửa đêm vẫn là ca hôm qua
            return qua
    return nay


def _don_ngay(nv_id, d):
    return rows(N.db().execute("SELECT * FROM don WHERE nv_id=? AND trang_thai='duyet' AND tu<=? AND den>=?", (nv_id, d, d)))


def _ra_tu(d, lich, vao, don, le=None):
    """Từ lúc này bấm Ra ca thì không cần hỏi lại. Tính cả buổi chiều nghỉ có đơn, đơn về sớm; vừa vào được 10 phút thì luôn hỏi. le: có phải ngày lễ không, bỏ trống thì tự đọc."""
    if not vao:
        return ''
    kq = (dt.datetime.fromisoformat(vao) + dt.timedelta(minutes=10)).isoformat()
    le = N.db().execute('SELECT 1 FROM ngay_le WHERE ngay=?', (d,)).fetchone() if le is None else le
    if lich and not le:
        het = lich['ra']
        for x in don:
            if x['loai'] == 'som' and x['gio_ra']:
                het = min(het, x['gio_ra'])
            if N.LOAI_DON[x['loai']].get('nghi'):
                het = '00:00' if x['buoi'] == '' else min(het, lich.get('nghi_tu') or het) if x['buoi'] == 'chieu' else het
        kq = max(kq, f'{d}T{het}:00')
    return kq


def _vi_sao_khong(n, d):
    """Câu báo nếu người này không chấm được vào ngày d, '' nếu chấm được."""
    if not n['cham']:
        return 'Hồ sơ của bạn đặt là không phải chấm công'
    if d < n['ngay_vao']:
        return f"Bạn chấm công từ ngày vào làm {dt.date.fromisoformat(n['ngay_vao']):%d/%m/%Y}"
    if not N.dang_lam(n, d):
        return 'Hồ sơ của bạn đã nghỉ việc. Nếu chưa đúng, nhờ quản trị nhân sự sửa lại'
    return ''


def _dang_dung(nv_id, d):
    r = N.db().execute("SELECT id,tu FROM tam_dung WHERE nv_id=? AND ngay=? AND den='' ORDER BY id DESC LIMIT 1", (nv_id, d)).fetchone()
    return (r['id'], r['tu']) if r else (0, '')


def _can_vao(lich, don, luc):
    """(giờ phải có mặt 'HH:MM', có cần chặn để bắt đầu lúc này không). Bỏ buổi đã được duyệt nghỉ hoặc làm ngoài; chặn từ một giờ trước buổi làm tới hết buổi."""
    p = luc.hour * 60 + luc.minute
    con = [(a, b) for ten, a, b, _ in N.buoi_cua(lich) if not any((i['loai'] == 'ngoai' or N.LOAI_DON[i['loai']].get('nghi')) and (i['buoi'] in ('', ten) or ten == 'ca') for i in don)]
    return f'{con[0][0] // 60:02d}:{con[0][0] % 60:02d}' if con else '', any(a - 60 <= p < b for a, b in con)


def _phai_bam(lich, don, luc, trong_ca):
    """Lúc này mở CRM trên máy tính có phải bấm Bắt đầu trước không. Chủ nhật, ngày lễ, ngoài giờ ca cũng phải, vì vẫn có người tăng ca.
    Chỉ thôi khi đang trong buổi có đơn nghỉ hoặc làm ngoài đã duyệt, và từ 00:00 tới 05:00: bấm lúc đó sẽ thành giờ vào của ca sáng, sai công cả ngày."""
    if trong_ca:
        return True
    phep = [i for i in don if i['loai'] == 'ngoai' or N.LOAI_DON[i['loai']].get('nghi')]
    if luc.strftime('%H:%M') < SANG_SOM or any(not i['buoi'] for i in phep):
        return False
    p = luc.hour * 60 + luc.minute
    return not any(a - 60 <= p < b and any(i['buoi'] == ten or ten == 'ca' for i in phep) for ten, a, b, _ in (N.buoi_cua(lich) if lich else ()))


def can_nhac(ds, luc):
    """{nhân viên: việc cần nhắc}: 'vao' nếu đã tới giờ làm mà chưa bấm Bắt đầu; ngày công 'YYYY-MM-DD' nếu quá giờ tan 15 phút mà chưa bấm Kết thúc.
    Gọi mỗi phút nên đọc giờ chấm, đơn, ngày lễ, ca một lượt cho mọi người."""
    d, c, cham, don, kq = luc.date().isoformat(), N.db(), {}, {}, {}
    for r in rows(c.execute('SELECT nv_id,loai,luc FROM cham WHERE ngay=? AND bo=0 ORDER BY luc', (d,))):
        cham.setdefault(r['nv_id'], []).append(r)
    for r in rows(c.execute("SELECT * FROM don WHERE trang_thai='duyet' AND tu<=? AND den>=?", (d, d))):
        don.setdefault(r['nv_id'], []).append(r)
    le, ca = bool(c.execute('SELECT 1 FROM ngay_le WHERE ngay=?', (d,)).fetchone()), N.lich_ca()
    for n in ds:
        if not _vi_sao_khong(n, d):
            kq[n['id']] = _nhac_gi(luc, N.lich_ngay(N.ca_cua(n, ca), d), don.get(n['id'], []), *_vao_ra(cham.get(n['id'], [])), le)
    return {i: v for i, v in kq.items() if v}


def _nhac_gi(luc, lich, don, vao, ra, le):
    d = luc.date().isoformat()
    if vao:
        het = _ra_tu(d, lich, vao, don, le)
        return d if lich and not ra and dt.timedelta(minutes=15) <= luc - dt.datetime.fromisoformat(het) < dt.timedelta(hours=3) else ''
    if not lich or le:
        return ''
    # Buổi đang diễn ra và đã bắt đầu; có đơn đi muộn được duyệt thì đợi tới giờ đã xin
    dau = _can_vao(lich, don, luc)[0]
    dau = max([dau, *(i['gio_vao'] for i in don if i['loai'] == 'muon' and i['gio_vao'])]) if dau else ''
    return 'vao' if dau and 0 <= luc.hour * 60 + luc.minute - N.phut(dau) < 120 else ''


def trang_thai(x, n, gon=False):
    luc, cd = N.gio(), N.cai_dat()
    hom, d = luc.date().isoformat(), ngay_ra(n['id'], luc)
    ca = N.ca_cua(n)
    lich, don, (vao, ra) = N.lich_ngay(ca, d), _don_ngay(n['id'], d), _gio_cham(n['id'], d)
    vp = trong_vp(x.ip, cd['mang_vp'])
    kq = {'co_ho_so': True, 'gio': luc.isoformat(), 'hom_nay': hom, 'ngay': d, 'khong': _vi_sao_khong(n, hom), 'ca': lich and {'ten': ca['ten'], 'muon_cho': ca['muon_cho'], **lich},
          'vao': vao, 'ra': ra, 'ra_tu': _ra_tu(d, lich, vao, don), 'vp': vp, 'chan_mang': bool(cd['chi_vp'] and not vp and not any(i['loai'] == 'ngoai' for i in don))}
    # Hôm nay không phải đi làm: nút chấm nhanh trong dự án không mời vào ca
    kq['nghi'] = not lich or bool(N.db().execute('SELECT 1 FROM ngay_le WHERE ngay=?', (d,)).fetchone()) or any(N.LOAI_DON[i['loai']].get('nghi') and not i['buoi'] for i in don)
    kq['dung'] = _dang_dung(n['id'], d)[1] if vao and not ra else ''
    # buoc: việc phải làm trước khi dùng CRM. Không chấm được (ngoài mạng, chưa vào làm) thì không chặn
    kq['bat_dau'], trong_ca = _can_vao(lich, don, luc) if lich and not kq['nghi'] else ('', False)
    can = _phai_bam(lich, don, luc, trong_ca)
    kq['buoc'] = '' if not cd['bat_buoc'] or kq['khong'] or ra else 'dung' if kq['dung'] else 'vao' if not vao and can and not kq['chan_mang'] else ''
    # Điện thoại, máy tính bảng: không chấm được nên không chặn màn hình, chỉ nhắc, và chỉ nhắc trong giờ ca
    kq['chan_may'], kq['nhac'] = x.di_dong, kq['buoc'] if trong_ca or kq['buoc'] != 'vao' else ''
    if x.di_dong:
        kq['buoc'] = ''
    if gon:
        return kq
    dau = _lui(hom, LUI_SUA)
    ngay = N.tinh([n], dau, hom)[n['id']]
    kq['kq'] = ngay.get(d)
    kq['bay'] = [{'ngay': i, **ngay[i]} for i in N.cac_ngay(_lui(hom, 6), hom) if i in ngay]
    dn = rows(N.db().execute("SELECT id,loai,tu,den,buoi,gio_vao,gio_ra,phut,trang_thai FROM don WHERE nv_id=? AND den>=? AND trang_thai IN('cho','duyet') ORDER BY tu", (n['id'], dau)))
    kq['don_cho'] = [i for i in dn if i['trang_thai'] == 'cho'][:20]
    # Ngày cần bổ sung: quên bấm, hoặc vắng mà chưa có đơn nào. Trước lần chấm đầu tiên thì bỏ qua (lúc đó chưa dùng phần mềm)
    moc = N.db().execute('SELECT MIN(ngay) FROM cham WHERE nv_id=? AND bo=0', (n['id'],)).fetchone()[0] or hom
    chot = {r['thang'] for r in N.db().execute('SELECT thang FROM chot')}
    co_don = {i for r in dn if r['loai'] == 'sua_cong' or N.LOAI_DON[r['loai']].get('nghi') for i in N.cac_ngay(max(r['tu'], dau), min(r['den'], hom))}
    can = [{'ngay': i, 'tt': k['tt'], 'vao': k['vao'], 'ra': k['ra']} for i, k in ngay.items()
           if k['tt'] in ('thieu', 'vang') and moc <= i < hom and i != d and i[:7] not in chot and i not in co_don] if n['cham'] else []
    kq['can_bo_sung'], kq['so_can'] = can[::-1][:5], len(can)
    return kq


def _toi(x):
    n = N.cua(x.user)
    if not n:
        raise Loi('Tài khoản của bạn chưa có hồ sơ nhân viên. Nhờ quản trị nhân sự tạo hồ sơ', 404)
    return n


@route('GET', '/tt/api/ns/cong/nay')
def nay(x):
    n = N.cua(x.user)
    return trang_thai(x, n, x.q.get('gon') == '1') if n else {'co_ho_so': False, 'gio': N.gio().isoformat(), 'hom_nay': N.nay()}


def _dung(x, n, loai):
    """Tạm dừng hoặc tiếp tục. Bấm lại thì trả trạng thái cũ, không tạo thêm dòng."""
    moi = False
    with N.ghi() as d:
        luc = N.gio()
        ngay = ngay_ra(n['id'], luc)
        N.chan_chot(ngay)
        vao, ra = _gio_cham(n['id'], ngay)
        if not vao:
            raise Loi('Bạn chưa bắt đầu làm việc hôm nay')
        if ra:
            raise Loi('Bạn đã kết thúc làm việc hôm nay')
        id_, tu = _dang_dung(n['id'], ngay)
        if loai == 'dung' and not id_:
            nen.chen(d, 'tam_dung', {'nv_id': n['id'], 'ngay': ngay, 'tu': luc.isoformat()})
            tu, moi = luc.isoformat(), True
        elif loai == 'tiep' and id_:
            nen.sua(d, 'tam_dung', id_, {'den': luc.isoformat()})
            moi = True
    p = int((luc - dt.datetime.fromisoformat(tu)).total_seconds() // 60) if tu else 0
    bao = f'Đang tạm dừng từ {tu[11:16]}' if loai == 'dung' else f'Tiếp tục làm việc. Vừa dừng {p} phút' if moi else 'Bạn đang làm việc'
    return {**trang_thai(x, n, True), 'moi': moi, 'bao': bao, 'muon': 0}


def _tu_choi_di_dong(x):
    """Quy định công ty: chỉ chấm công bằng máy tính. Ghi nhật ký mỗi người một dòng một ngày để quản lý biết, không ghi vào bảng công."""
    viec = 'Chấm công bằng điện thoại, không ghi nhận'
    if not x.db.execute('SELECT 1 FROM nhat_ky WHERE tai_khoan_id=? AND viec=? AND luc>=?', (x.user['id'], viec, nen.hom_nay())).fetchone():
        nen.nhat_ky(x.user['id'], viec)
    raise Loi(CHI_MAY_TINH, 403)


@route('POST', '/tt/api/ns/cong/cham')
def cham(x):
    n, loai = _toi(x), x.body.get('loai')
    if x.di_dong or x.body.get('may') == 'dt':
        _tu_choi_di_dong(x)
    if loai in ('dung', 'tiep'):
        return _dung(x, n, loai)
    if loai not in ('vao', 'ra'):
        raise Loi('Chọn Bắt đầu hoặc Kết thúc')
    moi = False
    with N.ghi() as d:
        luc = N.gio()
        hom = luc.date().isoformat()
        if (s := _vi_sao_khong(n, hom)) and not (loai == 'ra' and n['cham'] and ngay_ra(n['id'], luc) != hom):
            raise Loi(s)
        ngay = hom if loai == 'vao' else ngay_ra(n['id'], luc)
        N.chan_chot(ngay)
        vao, ra = _gio_cham(n['id'], ngay)
        if loai == 'ra' and not vao:
            raise Loi('Hôm nay bạn chưa bấm Bắt đầu nên chưa kết thúc được. Nếu quên bấm lúc đến, gửi đơn Bổ sung giờ công')
        # Vào ca chỉ lấy lần đầu. Ra ca lấy lần cuối, trừ khi bấm lại trong một phút
        trung = vao if loai == 'vao' else ra and (luc - dt.datetime.fromisoformat(ra)).total_seconds() < BAM_DUP
        if not trung:
            cd = N.cai_dat()
            vp = trong_vp(x.ip, cd['mang_vp'])
            if cd['chi_vp'] and not vp and not any(i['loai'] == 'ngoai' for i in _don_ngay(n['id'], ngay)):
                raise Loi('Bạn đang ở ngoài mạng văn phòng. Nối wifi công ty rồi bấm lại, hoặc gửi đơn Làm ngoài văn phòng')
            nen.chen(d, 'cham', {'nv_id': n['id'], 'ngay': ngay, 'luc': luc.isoformat(), 'loai': loai, 'nguon': 'web', 'ip': x.ip, 'vp': vp, 'may': MAY.get(str(x.body.get('may')), ''),
                                 'boi': x.user['id'], 'tao': luc.isoformat()})
            moi = True
            if loai == 'ra':
                d.execute("UPDATE tam_dung SET den=? WHERE nv_id=? AND ngay=? AND den=''", (luc.isoformat(), n['id'], ngay))
        k = N.tinh([n], ngay, ngay)[n['id']].get(ngay) or {'vao': vao[11:16], 'ra': luc.strftime('%H:%M'), 'muon': 0}
    thong_bao.xong([x.user['id']], khoa=f'ca-{loai}:{ngay}')
    gio = k['vao'] if loai == 'vao' else k['ra']
    if loai == 'vao':
        bao = f'Đã bắt đầu làm việc lúc {gio}' + (f", trễ {k['muon']} phút" if k['muon'] else '') if moi else f'Bạn đã bắt đầu từ {gio}'
    else:
        bao = f'Đã kết thúc làm việc lúc {gio}' + (' cho ca hôm qua' if ngay != hom else '')
    return {**trang_thai(x, n, True), 'moi': moi, 'bao': bao, 'muon': k['muon'] if loai == 'vao' and moi else 0}


# ---------- Lịch tháng của mình ----------
@route('GET', '/tt/api/ns/cong/thang')
def thang(x):
    n, t = _toi(x), N.thang(x.q.get('thang') or N.nay()[:7])
    dau, cuoi = N.dau_cuoi(t)
    don = rows(N.db().execute("SELECT id,loai,tu,den,buoi,gio_vao,gio_ra,phut,trang_thai FROM don WHERE nv_id=? AND tu<=? AND den>=? AND trang_thai<>'huy' ORDER BY tu,id", (n['id'], cuoi, dau)))
    kq = {'thang': t, 'hom_nay': N.nay(), 'sua_tu': _lui(N.nay(), LUI_SUA), 'don': don, 'chot': ''}
    c = one(N.db().execute('SELECT luc,du_lieu FROM chot WHERE thang=?', (t,)))
    if c:  # đã chốt thì giữ đúng số lúc chốt, không tính lại
        o = json.loads(c['du_lieu'])['nv'].get(str(n['id'])) or {}  # ns_bang_cong.py lưu
        return {**kq, 'chot': c['luc'], 'ngay': o.get('ngay') or {}, 'tong': o.get('tong') or N.tong({}), 'chuan': o.get('chuan') or 0}
    ngay = N.tinh([n], dau, cuoi)[n['id']]
    return {**kq, 'ngay': ngay, 'tong': N.tong(ngay), 'chuan': N.chuan(n, dau, cuoi)}


# ---------- Cài đặt ca, mạng văn phòng ----------
@route('GET', '/tt/api/ns/cong/cai-dat')
def cai_dat(x):
    N.can_hr(x)
    cd, ca = N.cai_dat(), N.lich_ca()
    dau = min(ca)
    nv = rows(N.db().execute('SELECT * FROM nhan_vien WHERE nghi_viec=0 ORDER BY ten'))
    thuoc = {n['id']: n['ca_id'] if n['ca_id'] in ca else dau for n in nv}
    return {'ca': [{'id': i, **c, 'mac_dinh': i == dau, 'nv': [k for k, v in thuoc.items() if v == i]} for i, c in ca.items()], 'nv': N.gon(nv),
            'mang_vp': cd['mang_vp'], 'chi_vp': bool(cd['chi_vp']), 'bat_buoc': bool(cd['bat_buoc']), 'dd_bat': bool(cd['dd_bat']), 'dd_phut': cd['dd_phut'], 'ip': mang_cua(x.ip), 'vp': trong_vp(x.ip, cd['mang_vp']), 'chu': x.la('chu'),
            **{k: v for f in THEM_CAI for k, v in f().items()}}


def _doc_lich(v):
    if not isinstance(v, dict):
        raise Loi('Lịch làm chưa đúng')
    kq, thu = {}, ('', 'Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ nhật')
    for i in range(1, 8):
        l = v.get(str(i))
        if not l:
            continue
        if not isinstance(l, dict):
            raise Loi('Lịch làm chưa đúng')
        t = thu[i]
        a, b = N.hh(l.get('vao'), f'{t}: giờ vào'), N.hh(l.get('ra'), f'{t}: giờ ra')
        c, d = N.hh(l.get('nghi_tu'), f'{t}: giờ nghỉ trưa', True), N.hh(l.get('nghi_den'), f'{t}: giờ nghỉ trưa', True)
        if a >= b:
            raise Loi(f'{t}: giờ ra phải sau giờ vào. Ca làm qua đêm chưa dùng được')
        if bool(c) != bool(d):
            raise Loi(f'{t}: điền đủ giờ bắt đầu và kết thúc nghỉ trưa, hoặc bỏ trống cả hai')
        if c and not a < c < d < b:
            raise Loi(f'{t}: giờ nghỉ trưa phải nằm trong giờ làm')
        if l.get('cong') not in (.5, 1):
            raise Loi(f'{t}: số công là 1 hoặc nửa công')
        kq[str(i)] = {'vao': a, 'ra': b, **({'nghi_tu': c, 'nghi_den': d} if c else {}), 'cong': l['cong']}
    if not kq:
        raise Loi('Chọn ít nhất một ngày làm trong tuần')
    return kq


def _luu_ca(x):
    b = x.body
    ten, lich, cho, nv = nen.chuoi(b.get('ten'), 60), _doc_lich(b.get('lich')), b.get('muon_cho'), b.get('nv')
    if not ten:
        raise Loi('Điền tên ca')
    if type(cho) is not int or not 0 <= cho <= 120:
        raise Loi('Số phút trễ cho phép từ 0 tới 120')
    if nv is not None and not isinstance(nv, list):
        raise Loi('Danh sách người làm ca chưa đúng')
    de_nghi = None
    with N.ghi() as d:
        ca = N.lich_ca()
        id_ = nen.so_nguyen(b['id'], 'Ca') if b.get('id') else None
        if id_ and id_ not in ca:
            raise Loi('Ca này không còn, tải lại trang', 404)
        if any(i != id_ and c['ten'].lower() == ten.lower() for i, c in ca.items()):
            raise Loi('Đã có ca tên này, đặt tên khác')
        o = {'ten': ten, 'lich': json.dumps(lich), 'muon_cho': cho}
        cu = ca.get(id_)
        doi_gio = bool(cu) and (cu['lich'] != lich or cu['muon_cho'] != cho)
        minh = doi_gio and DN.ca_minh(x.user, ca, id_)
        cho_duyet = minh and not DN.tu_duyet(x.user)
        if cho_duyet:  # giờ và phút trễ của ca mình đang làm: giữ nguyên số cũ, chờ Chủ hệ thống duyệt
            de_nghi = DN.gui(d, x.user, id_, cu, {'lich': lich, 'muon_cho': cho})
            o = {'ten': ten}
        if id_:
            nen.sua(d, 'ca', id_, o)
        else:
            id_ = nen.chen(d, 'ca', o)
        doi, chuyen = [], set()
        if nv is not None:
            chon, dau = {nen.so_nguyen(i, 'Nhân viên') for i in nv}, min(N.lich_ca())
            for n in rows(d.execute('SELECT * FROM nhan_vien WHERE nghi_viec=0')):
                dang = n['ca_id'] if n['ca_id'] in ca else dau
                # Bỏ chọn ở một ca thì về ca mặc định; ca mặc định thì muốn chuyển đi phải chọn ở ca kia
                moi = id_ if n['id'] in chon else None if dang == id_ and id_ != dau else n['ca_id']
                if (moi or dau) == dang:
                    continue
                if n['tai_khoan_id'] == x.user['id'] and not x.la('chu'):
                    raise Loi('Bạn không tự đổi ca của mình được. Nhờ Chủ hệ thống đổi giúp', 403)
                nen.sua(d, 'nhan_vien', n['id'], {'ca_id': moi})
                doi.append(n['ten'])
                chuyen.add(n['id'])
        if cu and cu['lich'] != lich and not cho_duyet:
            chuyen |= {n['id'] for n in rows(d.execute('SELECT id,ca_id FROM nhan_vien')) if (n['ca_id'] if n['ca_id'] in ca else min(ca)) == id_}
        lai = DT.tinh_lai_ca(d, chuyen)
    khac = [] if cu else ['thêm mới']
    if cu and cu['ten'] != ten:
        khac.append(f"đổi tên từ {cu['ten']}")
    if doi_gio and not cho_duyet:
        khac.append(DN.chu_khac(cu, {'lich': lich, 'muon_cho': cho}) or 'đổi giờ làm')
        if minh:
            khac.append('ca của chính mình, Chủ hệ thống tự duyệt' + (' vì không còn ai khác duyệt được' if DN.tu_duyet(x.user) == 'mot_minh' else ''))
    if doi:
        khac.append('đổi ca cho ' + ', '.join(doi))
    if c := DT.bao_tinh_lai(x, lai):
        khac.append(c)
    if khac:
        nen.nhat_ky(x.user['id'], 'Sửa ca làm', f'{ten}: ' + '; '.join(khac))
    if de_nghi:
        DN.bao_gui(x.user, ten, DN.chu_khac(cu, {'lich': lich, 'muon_cho': cho}))
    return {'id': id_} | ({'cho_duyet': True} if cho_duyet else {})


def _xoa_ca(x):
    id_ = nen.so_nguyen(x.body.get('id'), 'Ca')
    with N.ghi() as d:
        ca = N.lich_ca()
        if id_ not in ca:
            raise Loi('Ca này không còn, tải lại trang', 404)
        if id_ == min(ca):
            raise Loi('Đây là ca mặc định, không xóa được. Bạn sửa lại giờ của ca này')
        if d.execute('SELECT 1 FROM nhan_vien WHERE ca_id=?', (id_,)).fetchone():
            raise Loi('Còn người làm ca này. Chuyển họ sang ca khác trước')
        d.execute('DELETE FROM ca WHERE id=?', (id_,))
        DN.huy(d, id_)
    nen.nhat_ky(x.user['id'], 'Xóa ca làm', ca[id_]['ten'])


def _luu_mang(x):
    if not x.la('chu'):
        raise Loi('Chỉ Chủ hệ thống đổi được mạng văn phòng', 403)
    mang, chi = _doc_mang(x.body.get('mang_vp')), x.body.get('chi_vp') is True
    if chi and not mang:
        raise Loi('Thêm mạng văn phòng trước rồi mới bật chỉ chấm công tại văn phòng')
    with N.ghi():
        cu = N.cai_dat()
        N.dat_cai('mang_vp', mang)
        N.dat_cai('chi_vp', chi)
    if cu['mang_vp'] != mang or bool(cu['chi_vp']) != chi:
        nen.nhat_ky(x.user['id'], 'Đổi mạng văn phòng', f"{', '.join(mang) or 'Chưa khai mạng'}; {'chỉ chấm tại văn phòng' if chi else 'chấm được mọi nơi'}")


def _luu_bat_buoc(x):
    bat = x.body.get('bat') is True
    with N.ghi():
        cu = bool(N.cai_dat()['bat_buoc'])
        N.dat_cai('bat_buoc', bat)
    if cu != bat:
        nen.nhat_ky(x.user['id'], 'Đổi cách chấm công', 'Phải bắt đầu làm việc mới dùng CRM' if bat else 'Không bắt buộc bắt đầu làm việc khi vào CRM')


LUU = {'ca': _luu_ca, 'xoa_ca': _xoa_ca, 'mang': _luu_mang, 'bat_buoc': _luu_bat_buoc}  # ns_diem_danh.py thêm 'diem_danh', ns_khong_dung.py thêm 'khong_dung'
THEM_CAI = []  # hàm trả thêm các mục cho màn cài đặt, mảng khác tự gắn vào


@route('POST', '/tt/api/ns/cong/cai-dat')
def luu_cai_dat(x):
    N.can_hr(x)
    viec = LUU.get(str(x.body.get('viec')))
    if not viec:
        raise Loi('Không rõ cần lưu gì')
    return viec(x)
