"""Đường gọi cho phần chặn lạ: danh sách cho qua, chặn tay, người đi công tác, mở khóa, số cho khối Bảo mật ở Sức khỏe. Chỉ Chủ hệ thống. Luật chặn nằm ở cua_vao.py."""
import datetime as dt
import ipaddress
import re
import secrets
import time

from . import an_ninh, cua_vao, dai_nuoc, nen, suc_khoe
from .nen import Loi, chuoi, nhat_ky, route, so_nguyen

CHU = ('chu',)
TEN = {'cho': 'Cho qua', 'cam': 'Chặn'}
TOI_DA = 200
NGAY = (1, 365)


def _dai(v):
    """Địa chỉ hoặc dải, dạng chuẩn. Dải quá rộng thì từ chối: gõ nhầm một số là mở, hoặc chặn, cả một nước."""
    v = chuoi(v, 60)
    try:
        n = ipaddress.ip_network(v, strict=False)
    except ValueError:
        raise Loi('Địa chỉ chưa đúng. Ví dụ 1.2.3.4 hoặc 1.2.3.0/24') from None
    if n.version == 6 and (goc := n.network_address.ipv4_mapped):
        n = ipaddress.ip_network((goc, max(0, n.prefixlen - 96)), strict=False)
    if n.prefixlen < (16 if n.version == 4 else 32):
        raise Loi('Dải này quá rộng. Rộng nhất là /16, với IPv6 là /32')
    return n


def _het(ngay, nhieu=NGAY[1]):
    n = so_nguyen(ngay, 'Số ngày')
    if not NGAY[0] <= n <= nhieu:
        raise Loi(f'Số ngày từ 1 tới {nhieu}')
    return (dt.datetime.now() + dt.timedelta(days=n)).isoformat(timespec='seconds')


def _co(n, ip):
    a = dai_nuoc.chuan(ip)
    return a is not None and a.version == n.version and a in n


def _ten_tk(x):
    return dict(x.db.execute('SELECT id,ten FROM tai_khoan').fetchall())


def _nguoi(x):
    return x.db.execute('SELECT id,ten FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten LIMIT 500').fetchall()


def _ten_mot(x, tk):
    r = x.db.execute('SELECT ten FROM tai_khoan WHERE id=? AND hoat_dong=1', (tk,)).fetchone()
    return r['ten'] if r else ''


def _ten_da(x):
    return {'trung-tam': 'Trung tâm', **dict(x.db.execute('SELECT ma,ten FROM du_an').fetchall())}


def _khach_ngoai(x):
    """Khách đối tác vào từ ngoài Việt Nam trong 7 ngày."""
    return [r[0] for r in x.db.execute('SELECT chi_tiet FROM nhat_ky WHERE viec=? AND luc>? GROUP BY chi_tiet ORDER BY MAX(luc) DESC LIMIT 20', (cua_vao.KHACH_NGOAI, nen.lui_ngay(7)))]


def _noi(ip):
    l, ma = dai_nuoc.nuoc(ip) if dai_nuoc.CO else ('', '')
    return {dai_nuoc.TRONG: 'Trong nước', dai_nuoc.NHA: 'Mạng nội bộ', '': ''}.get(l) if l != dai_nuoc.NGOAI else dai_nuoc.ten(ma)


def _vao_tu_ngoai(x):
    """Ai đã đăng nhập từ ngoài Việt Nam trong 7 ngày: những người sẽ bị chặn nếu bật mức Chặn."""
    if not dai_nuoc.CO:
        return []
    kq = {}
    for ten, ct, luc in x.db.execute("SELECT t.ten,n.chi_tiet,MAX(n.luc) FROM nhat_ky n JOIN tai_khoan t ON t.id=n.tai_khoan_id WHERE n.viec='Đăng nhập' AND n.luc>? GROUP BY 1,2 ORDER BY 3 DESC LIMIT 500", (nen.lui_ngay(7),)):
        ip = ct[len('Từ máy '):]
        if ip not in ('127.0.0.1', '::1') and dai_nuoc.nuoc(ip)[0] == dai_nuoc.NGOAI:
            kq.setdefault(ten, {'ten': ten, 'noi': _noi(ip), 'luc': luc})
    return list(kq.values())[:20]


@route('GET', '/tt/api/cua-vao', vai=CHU)
def xem(x):
    d, ten, nay = cua_vao.lay(), _ten_tk(x), nen.bay_gio()
    ke = lambda k: [i | {'ai': ten.get(i['ai'], ''), 'con': i['het'] > nay} for i in reversed(d[k])]
    return {'co': dai_nuoc.CO and dai_nuoc.CO['ngay'], 'loi': dai_nuoc.LOI, 'toi': {'ip': x.ip, 'noi': _noi(x.ip)}, 'cho': ke('cho'), 'cam': ke('cam'),
            'khach': _khach_ngoai(x),
            'ct': [i | {'ten': ten.get(i['tk'], 'Tài khoản đã xóa')} for i in ke('ct')], 'ngoai': _vao_tu_ngoai(x),
            'nguoi': [{'id': r[0], 'ten': r[1]} for r in _nguoi(x)]}


@route('POST', '/tt/api/cua-vao/them', vai=CHU)
def them(x):
    """{loai: cho | cam, dai, ngay, ghi, chac}. chac: đã đọc lời nhắc và vẫn muốn chặn nơi có người của mình."""
    loai, n = x.body.get('loai'), _dai(x.body.get('dai'))
    if loai not in tuple(TEN):  # tuple: kiểu lạ như danh sách thì cũng chỉ là chưa đúng
        raise Loi('Chọn cho qua hay chặn')
    if n.is_loopback or n.is_unspecified or n.is_multicast:
        raise Loi('Địa chỉ này không dùng được ở đây')
    if loai == 'cam':
        if _co(n, x.ip):
            raise Loi('Đây là địa chỉ bạn đang dùng. Chặn thì chính bạn cũng không vào được')
        if x.body.get('chac') is not True and n.num_addresses == 1 and cua_vao.noi_quen(str(n.network_address)):
            raise Loi('Từng có người của mình đăng nhập đúng ở địa chỉ này trong 90 ngày. Chặn thì họ không vào được nữa', 409)
        if x.body.get('chac') is not True and n.num_addresses > 1:
            raise Loi(f"Dải này gồm {f'{n.num_addresses:,}'.replace(',', '.')} địa chỉ, có thể có cả nhà của nhân viên. Mọi người ở đó sẽ không vào được nữa", 409)
    het, ghi_chu = _het(x.body.get('ngay')), chuoi(x.body.get('ghi'), 120)
    dai = str(n.network_address) if n.num_addresses == 1 else str(n)

    def sua(d):
        d[loai] = [i for i in d[loai] if i['dai'] != dai]
        if len(d[loai]) >= TOI_DA:
            raise Loi(f'Danh sách đã đủ {TOI_DA} dòng, bỏ bớt dòng cũ trước')
        d[loai].append({'id': secrets.token_hex(6), 'dai': dai, 'ghi': ghi_chu, 'het': het, 'ai': x.user['id'], 'luc': nen.bay_gio()})
    cua_vao.dat(sua)
    nhat_ky(x.user['id'], f'{TEN[loai]} một địa chỉ', f"{dai}, tới {het[8:10]}/{het[5:7]}/{het[:4]}" + (f'. {ghi_chu}' if ghi_chu else ''))


@route('POST', '/tt/api/cua-vao/cong-tac', vai=CHU)
def cong_tac(x):
    """{tk, ngay, ghi}: cho một người đăng nhập từ nước ngoài trong số ngày chọn."""
    tk, het = so_nguyen(x.body.get('tk'), 'Người'), _het(x.body.get('ngay'), 60)
    ten = _ten_mot(x, tk)
    if not ten:
        raise Loi('Không có tài khoản này', 404)
    ghi_chu = chuoi(x.body.get('ghi'), 120)

    def sua(d):
        d['ct'] = [i for i in d['ct'] if i['tk'] != tk][-TOI_DA:] + [{'id': secrets.token_hex(6), 'tk': tk, 'ghi': ghi_chu, 'het': het, 'ai': x.user['id'], 'luc': nen.bay_gio()}]
    cua_vao.dat(sua)
    nhat_ky(x.user['id'], 'Cho dùng từ nước ngoài', f"{ten}, tới {het[8:10]}/{het[5:7]}/{het[:4]}" + (f'. {ghi_chu}' if ghi_chu else ''))


@route('POST', '/tt/api/cua-vao/bo', vai=CHU)
def bo(x):
    loai, id_ = x.body.get('loai'), x.body.get('id')
    i = next((i for i in cua_vao.lay().get(loai, ()) if i['id'] == id_), None) if loai in ('cho', 'cam', 'ct') else None
    if not i:
        raise Loi('Dòng này đã được bỏ', 404)
    cua_vao.dat(lambda d: d.update({loai: [k for k in d[loai] if k['id'] != id_]}))
    nhat_ky(x.user['id'], 'Thôi cho dùng từ nước ngoài' if loai == 'ct' else f'Bỏ {TEN[loai].lower()} một địa chỉ', _ten_tk(x).get(i['tk'], '') if loai == 'ct' else i['dai'])


@route('POST', '/tt/api/cua-vao/mo-khoa', vai=CHU)
def mo_khoa(x):
    ip = chuoi(x.body.get('ip'), 60)
    if not cua_vao.mo_khoa(ip):
        raise Loi('Địa chỉ này không bị khóa nữa', 404)
    nhat_ky(x.user['id'], 'Mở khóa một địa chỉ', ip)


@route('GET', '/tt/api/cua-vao/hom-nay', vai=CHU)
def hom_nay(x):
    """Khối Bảo mật ở Sức khỏe. ?ma= tìm địa chỉ theo mã người bị chặn đọc cho, trong hai ngày."""
    c = suc_khoe.mo()
    try:
        suc_khoe.ghi(c)
        if ma := re.sub(r'[^0-9A-F]', '', str(x.q.get('ma') or '').upper())[:8]:
            return {'tim': _tim_ma(c, ma)}
        tu = an_ninh.hom_nay()
        kq = an_ninh.tom(c, tu)
        nha = an_ninh.trong_nha(c, tu, _ten_tk(x), _ten_da(x))
    finally:
        c.close()
    khoa, cam, nay = cua_vao.dang_khoa(), cua_vao.lay()['cam'], nen.bay_gio()
    for d in kq['dia']:
        ip = d['ip']
        d |= {'quen': cua_vao.noi_quen(ip), 'khoa': khoa.get(cua_vao.mang(ip), ''), 'cam': next((i['id'] for i in cam if i['dai'] == ip and i['het'] > nay), '')} if ip != 'nhiều nơi' else {'quen': False, 'khoa': '', 'cam': '', 'gop': True}
    kq['dia'].sort(key=lambda d: d['quen'])  # nơi có người của mình đăng nhập đúng thì xuống cuối: thường là gõ nhầm
    return kq | {'muc': cua_vao.muc(), 'muc_may': cua_vao.muc_may(), 'loi': dai_nuoc.LOI, 'nha': nha, 'luc': nay, 'khoa': len(khoa), 'toi': x.ip}


def _tim_ma(c, ma):
    ngay = [time.strftime('%Y%m%d', time.localtime(time.time() - 86400 * i)) for i in (0, 1)]
    for r in c.execute('SELECT ip, MAX(gio) cuoi, SUM(lan) lan, GROUP_CONCAT(DISTINCT loai) loai FROM an_ninh WHERE gio>=? GROUP BY ip LIMIT 5000', (nen.lui_ngay(2)[:13],)):
        if r['ip'] != 'nhiều nơi' and ma in [cua_vao.ma_bao(r['ip'], n) for n in ngay]:
            return {'ip': r['ip'], 'noi': _noi(r['ip']), 'lan': r['lan'], 'cuoi': r['cuoi'], 'vi': [an_ninh.LOAI.get(k, k) for k in r['loai'].split(',')]}
    return None
