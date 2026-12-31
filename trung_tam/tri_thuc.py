"""Tab Tri thức hỏi AI ở màn Sức khỏe hệ thống: xếp lại những gì chủ dự án đã hỏi, đã giao cho AI để học và ra lệnh tốt hơn.

Chỉ đọc lại Sổ yêu cầu, bài học và việc gõ trong CRM, tính tại chỗ. Không có bảng riêng, không gửi ra ngoài, không gọi AI. Chữ viết sẵn nằm ở tri_thuc_bai.py.
Cùng quyền xem với Sổ yêu cầu (so_yeu_cau.duoc_xem). Mọi câu đi qua che() trước khi trả về."""
import collections
import functools
import math
import re
import threading

from . import goi_thue, kinh_nghiem as K, nen, so_loi, so_yeu_cau as S, thong_bao, tri_thuc_bai as B, yc_bao, yc_duyet as Y, yc_tu_xa
from .nen import Loi, chuoi, route, rows, so_nguyen

NGAN, CUM_DONG = 230, 30
DU = 20  # mỗi bên từ chừng này việc mới so sánh
_TEN = re.compile(r'\b((?:[Kk]hách(?: hàng)?|[Aa]nh|[Cc]hị|[Cc]ô|[Cc]hú|[Bb]ác) )((?:[A-ZĐÀ-Ỹ][a-zà-ỹđ]+)(?: [A-ZĐÀ-Ỹ][a-zà-ỹđ]+){0,3})')
_KHONG_TEN = {'hai phong', 'hai phong global', 'an cung', 'msmile', 'thezela', 'vinalift', 'eia', 'claude', 'pancake', 'facebook', 'zalo', 'slack', 'google', 'github', 'viettel', 'viettel post', 'golive'}
_MAU = {k: re.compile(r'\b(?:' + v[2] + r')') for k, v in B.CHU_DE.items()}
_RONG = re.compile(r'\(?(?:kem anh|chi gui anh)[^)]*\)?|https?://\S+|\[[^\]]*\]')
_NOI_BO = re.compile(r'\s*(?:phieu|bao|nhan) (?:phien )?(?:qt|lc|th)\b|\s*len: gom|\s*tim thay khi')  # tin các phiên AI nhắn nhau, không phải câu chủ dự án hỏi
_BO = set('toi ban cho la co va cua de thi duoc khong k nhe di a nhi voi nay do cac nhung mot can muon hay da se dang ve vao ra len o trong them phan moi nua luon'.split())


def che(s):
    """Bỏ email, số điện thoại, khóa, mật khẩu (yc_tu_xa.che) và tên người đứng sau chữ khách, anh, chị."""
    return _TEN.sub(lambda m: m[0] if K.bo_dau(m[2]) in _KHONG_TEN else m[1] + '[đã bỏ]', yc_tu_xa.che(s))


def gon(s, dai=NGAN):
    """Một, hai câu đầu, không cắt giữa chữ."""
    s = ' '.join(che(s).split())
    if len(s) <= dai:
        return s
    cat = s[:dai]
    cau = max(cat.rfind('. '), cat.rfind('? '))
    return cat[:cau + 1] if cau > 60 else cat[:cat.rfind(' ')] + '…'


def _tu(s):
    return frozenset(re.findall(r'[a-z0-9]{2,}', _RONG.sub(' ', K.bo_dau(s)))) - _BO


def xep(hoi, dap=''):
    """Chủ đề của một câu. Xét chữ trong câu hỏi trước; câu hỏi không nói rõ mới xét câu trả lời, khi đó phải trúng từ hai chỗ. Không rõ thì ''."""
    for chu, it in ((hoi, 1), (dap, 2)):
        t = K.bo_dau(chu)
        diem = {k: len(set(m.findall(t))) for k, m in _MAU.items()}
        k = max(diem, key=diem.get)  # bằng điểm thì chủ đề khai trước thắng
        if diem[k] >= it:
            return k
    return ''


def _cua_chu(d):
    return d['kieu'] != 'tu_hoc' and d['nguon'] != 'tu_tim' and not _NOI_BO.match(K.bo_dau(d['hoi']))


@functools.lru_cache(1)
def _so():
    """Các dòng chủ dự án hỏi hoặc giao trong Sổ, đã xếp chủ đề. Sổ chỉ đổi khi lên bản mới nên tính một lần."""
    return [{'id': d['id'], 'luc': d['luc'], 'hoi': che(d['hoi']), 'dap': gon(d['ket_qua']), 'kieu': d['kieu'], 'cd': xep(d['hoi'], d['ket_qua']), 'viec': (d['phien'], d['ket_qua']),
             'link': f"#so-yeu-cau?ma={d['id']}", 'tim': K.bo_dau(che(d['hoi'] + ' ' + d['ket_qua']))} for d in map(S.da_len, S.doc()) if _cua_chu(d)]


def _crm():
    """Việc chủ dự án gõ thẳng trong CRM mà Sổ chưa có dòng nào nhắc tới. Yêu cầu nhân viên gửi không tính là tri thức của chủ dự án."""
    co = {int(m[3:]) for d in S.doc() for m in d.get('duyet', [])}
    ds = rows(nen.db().execute("SELECT id,hoi,tt,luc FROM yc_muc WHERE nguon='tay' AND khoa LIKE 'tay:%' AND tt NOT IN ('xoa','loai') ORDER BY id DESC LIMIT 500"))
    return [{'id': Y.ma(r['id']), 'luc': r['luc'][:16], 'hoi': che(r['hoi']), 'dap': f"{Y.TT.get(r['tt'], 'Đang chờ')}, chưa có câu trả lời.", 'kieu': 'yeu_cau', 'cd': xep(r['hoi']), 'viec': ('crm', r['id']),
             'link': f"#so-yeu-cau?tab=duyet&ma={Y.ma(r['id'])}", 'tim': K.bo_dau(che(r['hoi']))} for r in ds if r['id'] not in co]


def gop(ds):
    """Gộp câu trùng ý trong cùng chủ đề: chung một câu trả lời của một phiên, hoặc phần lớn chữ giống nhau. Câu nhiều chữ nhất làm đại diện."""
    cum, theo_viec = [], {}
    for d in ds:
        t = _tu(d['hoi'])
        c = theo_viec.get(d['viec']) or next((c for c in cum if len(t) >= 4 and any(len(t & u) >= .7 * len(t | u) for u in c['tu'])), None)
        if not c:
            cum.append(c := {'tu': [], 'ds': []})
        theo_viec.setdefault(d['viec'], c)
        c['tu'].append(t)
        c['ds'].append(d)
    ra = []
    for c in cum:
        dau = max(c['ds'], key=lambda d: (len(_tu(d['hoi'])), d['luc']))
        ra.append({'hoi': gon(dau['hoi'], 320), 'dap': dau['dap'], 'luc': c['ds'][0]['luc'], 'link': dau['link'], 'so': len(c['ds']),
                   'ds': [{'hoi': gon(d['hoi'], 140), 'luc': d['luc'], 'link': d['link']} for d in c['ds'] if d is not dau][:CUM_DONG]})
    return ra


def ban_do(q):
    """Một chủ đề mỗi lần mở, kèm số câu của mọi chủ đề theo đúng ô tìm và tháng đang chọn."""
    het = sorted(_crm() + _so(), key=lambda d: d['luc'], reverse=True)
    thang = sorted({d['luc'][:7] for d in het}, reverse=True)
    tim = K.bo_dau(q['tim']).split()
    ds = [d for d in het if (not q['thang'] or d['luc'][:7] == q['thang']) and all(t in d['tim'] for t in tim)]
    dem = collections.Counter(d['cd'] for d in ds)
    cd = [{'ma': k, 'ten': v[0], 'mo': v[1], 'so': dem[k]} for k, v in B.CHU_DE.items()] + [{'ma': 'chua', 'ten': 'Chưa xếp', 'mo': 'Câu quá ngắn hoặc chỉ gửi ảnh, chưa rõ thuộc chủ đề nào', 'so': dem['']}]
    chon = q['cd'] if any(c['ma'] == q['cd'] for c in cd) else next((c['ma'] for c in cd if c['so']), cd[0]['ma'])
    cum = gop([d for d in ds if d['cd'] == ('' if chon == 'chua' else chon)])
    trang = max(1, min(q['trang'], math.ceil(len(cum) / q['moi'])))
    hoc = [d for d in K.doc() if d['mang'] in B.CHU_DE[chon][3]] if chon != 'chua' else []
    return {'cd': cd, 'chon': chon, 'tong': len(ds), 'cum': len(cum), 'trang': trang, 'moi': q['moi'], 'thang': thang, 'ds': cum[(trang - 1) * q['moi']:trang * q['moi']],
            'hoc': [{'loi': gon(d['loi']), 'lam': gon(d['lam'])} for d in hoc[:4]], 'hoc_so': len(hoc)}


def _viec():
    """Mỗi việc một lần, lấy câu giao đầu tiên: nhiều câu nhắc trong một đợt dùng chung kết quả, đếm từng câu thì một việc bị tính nhiều lần."""
    ra = {}
    for d in reversed(S.doc()):
        if d['kieu'] == 'yeu_cau' and _cua_chu(d):
            ra.setdefault((d['phien'], d['ket_qua']), []).append(d)
    return [dict(g[0], vd={d['loai_vd'] for d in g}) for g in ra.values()]


def so_sanh(tot, sai):
    """Mỗi yếu tố có mặt bao nhiêu phần trăm ở hai bên. Chỉ kết luận khi đủ số và chênh vượt mức ngẫu nhiên (khoảng tin 95%)."""
    ra, a, b = [], len(tot), len(sai)
    for ma, (ten, mau, goi) in B.YEU_TO.items():
        m = re.compile(mau)
        x, y = (sum(bool(m.search(K.bo_dau(d['hoi']))) for d in ds) for ds in (tot, sai))
        p, r = x / a if a else 0, y / b if b else 0
        lech = 1.96 * math.sqrt(p * (1 - p) / a + r * (1 - r) / b) if a and b else 1
        ket = 'it' if min(a, b) < DU else 'thieu' if p - r > lech else 'nguoc' if r - p > lech else 'chua'
        ra.append({'ma': ma, 'ten': ten, 'goi': goi, 'tot': x, 'sai': y, 'pt': [round(p * 100), round(r * 100)], 'ket': ket})
    return ra


def _vi_sao(sai):
    dem = collections.Counter(next((ten for ten, mau, _ in B.NGUYEN_NHAN if re.search(mau, K.bo_dau(d['van_de']))), '') for d in sai)
    return [{'ten': ten, 'lam': lam, 'so': dem[ten]} for ten, _, lam in (*B.NGUYEN_NHAN, ('', '', '')) if dem[ten]]


def lenh():
    viec, co = _viec(), {d['id']: d for d in S.doc()}
    tot = [d for d in viec if not d['vd'] & {'hieu', 'cho'} and S.da_len(d)['tt'] == 'xong']
    sai, cho = [d for d in viec if 'hieu' in d['vd']], [d for d in viec if 'cho' in d['vd'] and 'hieu' not in d['vd']]
    vi_du = [{'hoi': gon(co[i]['hoi'], 300), 'vi': gon(co[i]['van_de']), 'sau': sau, 'link': f'#so-yeu-cau?ma={i}'} for i, sau in B.VI_DU if i in co]
    return {'so': {'viec': len(viec), 'tot': len(tot), 'sai': len(sai), 'cho': len(cho)}, 'du': DU, 'vi_sao': _vi_sao(sai), 'yeu_to': so_sanh(tot, sai), 'vi_du': vi_du, 'mau': [dict(zip(('ten', 'khi', 'chu'), m)) for m in B.MAU]}


def _tim_dong(mau):
    """Câu khớp mẫu. Câu hỏi đứng trước, rồi tới câu nói thẳng vào ý đó (nhiều chữ khớp so với độ dài)."""
    m, ra = re.compile(mau), []
    for d in _so():
        t = K.bo_dau(d['hoi'])
        if n := sum(len(x[0]) for x in m.finditer(t)):
            ra.append((d['kieu'] != 'hoi', -n / (len(t) + 60), d))
    return [d for *_, d in sorted(ra, key=lambda r: r[:2])]


def _can_cu(ds, n=4):
    return [{'hoi': gon(d['hoi'], 130), 'luc': d['luc'], 'link': d['link']} for d in ds[:n]]


def bai():
    ra = []
    for r in B.BAI:
        ds = _tim_dong(r['hoi'])
        ra.append({k: r[k] for k in ('ma', 'ten', 'y', 'cho', 'thu')} | {'so': len(ds), 'ds': _can_cu(ds, 3)})
    return {'ds': ra}


def de_xuat():
    """Đề xuất xếp theo số lần đã hỏi. Chưa đủ hai lần hỏi thì không có căn cứ, không đưa ra."""
    da = {r['tieu']: Y.ma(r['id']) for r in rows(nen.db().execute("SELECT id,tieu FROM yc_muc WHERE tieu<>'' AND tt NOT IN ('xoa','loai')"))}
    ra = []
    for r in B.DE_XUAT:
        ds = _tim_dong(r['hoi'])
        if len(ds) >= 2:
            ra.append({k: r[k] for k in ('ma', 'loai', 'ten', 'lam', 'duoc', 'cong', 'vi')} | {'so': len(ds), 'ds': _can_cu(ds), 'da': da.get(r['ten'], '')})
    return {'ds': sorted(ra, key=lambda r: -r['so'])}


@route('GET', '/tt/api/suc-khoe/tri-thuc', vai=('chu',))
def xem(x):
    """?phan=ban-do|lenh|bai|de-xuat. ban-do nhận thêm cd, tim, thang (yyyy-mm), trang, moi."""
    if not S.duoc_xem(x.user):
        raise Loi('Phần này chỉ dành cho người giao việc cho AI', 403)
    phan = x.q.get('phan') or 'ban-do'
    if phan == 'ban-do':
        thang, trang = x.q.get('thang') or '', so_nguyen(x.q.get('trang') or 1, 'Trang')
        moi = so_nguyen(x.q.get('moi') or 20, 'Số dòng')
        if not 1 <= moi <= S.MOI_TOI_DA:
            raise Loi('Số dòng chưa đúng')
        if thang and not re.fullmatch(r'20\d\d-(0[1-9]|1[0-2])', thang):
            raise Loi('Tháng chưa đúng')
        return ban_do({'cd': chuoi(x.q.get('cd') or '', 20), 'tim': chuoi(x.q.get('tim') or '', 80), 'thang': thang, 'trang': trang, 'moi': moi})
    if phan not in ('lenh', 'bai', 'de-xuat'):
        raise Loi('Phần cần xem chưa đúng')
    return {'lenh': lenh, 'bai': bai, 'de-xuat': de_xuat}[phan]()


def bao_da_len():
    """Báo người giao việc một lần khi tab đã có trên trang chính. khoa giữ cho mở máy lại không báo thêm."""
    return thong_bao.bao('he_thong', yc_bao.nguoi_giao(), 'Đã có tab Tri thức hỏi AI', 'Xem lại những điều bạn đã hỏi theo chủ đề, cách ra lệnh tốt hơn, bài học ngắn và đề xuất làm tiếp.', 'suc-khoe?the=tri-thuc', 'Mở tab', 'Hệ thống', khoa='tri-thuc-da-len', muc='lam')


def khoi_tao():
    if so_loi.BAN and not goi_thue.LA_KHACH:  # có mã bản là máy chủ thật; đợi các phần khác mở xong
        t = threading.Timer(60, bao_da_len)
        t.daemon = True
        t.start()
