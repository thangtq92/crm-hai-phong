"""Phòng Marketing, Phòng Media, Phòng Quảng cáo (màn #phong-marketing, #phong-media, #phong-quang-cao): mỗi đội đi theo sáu bước và hai cổng duyệt, việc thật của một dự án Dịch vụ, khách từ landing, chỗ đang kẹt, và khách theo từng ngành.

Không có bảng riêng. Việc của agent, chiến dịch, bài, video lấy từ dự án (loi/crm/dv_mkt_so.py); khách lấy từ Khách từ landing. Chỉ hiện số đếm, không tên khách.
Khách tính vào một ngành khi link đăng có utm_campaign bắt đầu bằng nganh-<mã ngành>, mã ở linh_vuc.py. Ví dụ nganh-my_pham."""
from . import doi_marketing, doi_media, doi_quang_cao, du_an, goi_thue, linh_vuc, nen, phan_luong, phong_quang_cao
from .nen import Loi, lui_ngay, route, rows

DOI = {'mkt': doi_marketing, 'media': doi_media, 'qc': doi_quang_cao}
KY, TRE = 30, 1  # ngày: kỳ đếm khách; khách mới quá từng này ngày chưa ai liên hệ thì báo
CHO = 5  # giây chờ một dự án trả lời
TT = ('moi', 'goi', 'hen', 'chot', 'thoi')

NHA = 'hai-phong-global'  # dự án của chính công ty, nơi hai đội làm việc bán CRM (chủ dự án dặn 31/12/2026)


def cac_du_an():
    return [d for d in du_an.danh_sach() if d['loai'] == 'dich_vu' and d['trang_thai'] != 'thieu']


def _hoi(ma):
    """(số của dự án hoặc None, câu báo vì sao chưa có)"""
    try:
        return du_an.goi(ma, 'GET', '/noi-bo/dv/marketing', cho=CHO), ''
    except Loi as e:
        return None, e.msg


def chon(ds, ma):
    """(dự án, số, câu báo). Không nói dự án nào thì lấy dự án NHA đang chạy, không có thì dự án đã nạp nhiều vai nhất."""
    if ma:
        d = next((d for d in ds if d['ma'] == ma), None)
        if not d:
            raise Loi('Không có dự án Dịch vụ này', 404)
        return d, *_hoi(ma)
    chay = {d['ma']: d for d in ds if d['trang_thai'] == 'chay'}
    so = phan_luong.hoi(chay, lambda m: du_an.goi(m, 'GET', '/noi-bo/dv/marketing', cho=CHO), CHO, 'Marketing và Media')
    kq = [(chay[m], None, v) if isinstance(v, str) else (chay[m], v, '') for m, v in so.items()] or [(d, None, f"Dự án {d['ten']} đang tắt") for d in ds[:1]]
    return max(kq, key=lambda r: (r[0]['ma'] == NHA and r[1] is not None, len((r[1] or {}).get('vai') or ())), default=(None, None, ''))


def khach(da_id):
    """{tt: {trạng thái: số}, tre, nganh: {mã ngành: {khach, chot}}} của khách để lại tin trong KY ngày, ở form của dự án này hoặc form chưa gắn dự án nào."""
    dk, a = "k.form_id IN(SELECT id FROM kw_form WHERE du_an_id=? OR du_an_id IS NULL) AND k.tt<>'rac' AND k.luc>=?", (da_id, lui_ngay(KY))
    db, tt = nen.db(), dict.fromkeys(TT, 0)
    tt |= {r[0]: r[1] for r in db.execute(f'SELECT k.tt,COUNT(*) FROM kw_khach k WHERE {dk} GROUP BY k.tt', a)}
    tre = db.execute(f"SELECT COUNT(*) FROM kw_khach k WHERE {dk} AND k.tt='moi' AND k.luc<?", (*a, lui_ngay(TRE))).fetchone()[0]
    nganh = {}
    for r in rows(db.execute(f"SELECT k.utm_campaign c,COUNT(*) n,SUM(k.tt='chot') chot FROM kw_khach k WHERE {dk} AND k.utm_campaign>='nganh-' AND k.utm_campaign<'nganh.' GROUP BY k.utm_campaign", a)):
        ma = max((m for m in linh_vuc.DS if r['c'][6:] == m or r['c'][6:].startswith(m + '-')), key=len, default='')
        if ma:
            o = nganh.setdefault(ma, {'khach': 0, 'chot': 0})
            o['khach'] += r['n']
            o['chot'] += r['chot']
    return {'tt': tt, 'tong': sum(tt.values()), 'tre': tre, 'nganh': nganh}


def nghen(ma, doi, so, kh, thieu, qc=()):
    """Tối đa 5 chỗ kẹt, nặng trước. Chỉ nói điều có số chứng minh. so None: dự án chưa trả lời, không đoán."""
    ds, o = [], f'/{ma}/#'

    def them(co, muc, chu, cach, dich, buoc=0):  # buoc: chỗ kẹt nằm ở bước mấy, 0 là của cả phòng
        if co:
            ds.append({'muc': muc, 'chu': chu, 'cach': cach, 'dich': dich, 'buoc': buoc})
    if doi == 'mkt':
        them(kh['tre'], 'do', f"{kh['tre']} khách để lại tin quá một ngày chưa ai liên hệ", 'Gọi hoặc nhắn ngay, rồi đổi tình trạng', '#khach-web', 5)
    for v in phong_quang_cao.nghen(qc):
        them(*v)
    if so:
        hong = sum(v['hong'] for k, v in so['vai'].items() if k.startswith(doi + '-'))
        them(hong, 'do', f'{hong} lượt của trợ lý bị dừng trong 7 ngày', 'Mở ra xem lý do rồi chạy lại bước đó', o + 'tro-ly-cm?tab=luot&tt=hong&cua=het')
        cho = sum(v['cho'] for k, v in so['vai'].items() if k.startswith(doi + '-'))
        them(cho, 'vang', f'{cho} lượt của trợ lý chờ duyệt', 'Đọc bản chốt rồi duyệt hoặc trả lại kèm góp ý', o + 'tro-ly-cm?tab=duyet')
        them(thieu, 'vang', f'Dự án còn thiếu {thieu} vai của đội', 'Vào Trợ lý chuyên môn, Kho bối cảnh, bấm Nhập gói', o + 'tro-ly-cm?tab=kho')
        them(not so['cong'], 'vang', 'Chưa có AI nào tự chạy', 'Gắn khóa AI ở Cổng AI. Trong lúc chờ, dùng Chép lệnh', o + 'tro-ly-cm?tab=cong')
        if doi == 'media':
            v = so['video']
            them(v['tre'], 'do', f"{v['tre']} video quá hạn đăng", 'Mở video, xem đang chờ ở bước nào', o + 'phong-media', 6)
            them(v['cho_chi'], 'vang', f"{v['cho_chi']} lệnh chờ duyệt chi", 'Duyệt trần chi hoặc hủy lệnh', o + 'phong-media', 3)
            them(not sum(v['buoc']), '', 'Chưa có đề bài video nào', 'Mở Phòng Media của dự án, tạo đề bài đầu tiên', o + 'phong-media', 3)
        elif doi == 'mkt':
            them(so['tre'], 'do', f"{so['tre']} bài quá ngày đăng mà chưa đăng", 'Đăng bù hoặc dời ngày', o + 'lich-noi-dung', 5)
            them(so['cho_lau'], 'vang', f"{so['cho_lau']} bài chờ duyệt quá một ngày", 'Duyệt hoặc trả lại kèm góp ý', o + 'lich-noi-dung', 4)
            them(not so['cd'][1], '', 'Chưa có chiến dịch nào đang chạy', 'Mở Chiến dịch, tạo hoặc bấm bắt đầu', o + 'chien-dich', 2)
    return sorted(ds, key=lambda r: ('do', 'vang', '').index(r['muc']))[:5]


def _chinh(doi, so):
    """{số bước: (số, chữ)}: một số chính của bước, lấy từ dữ liệu thật của dự án."""
    if doi == 'media':
        b, v = so['video']['buoc'], so['video']
        return {3: (b[0] + b[1], 'video đang viết'), 4: (b[3], 'video đang làm'), 5: (b[4], 'video chờ duyệt'), 6: (v['do7'], 'video có số trong 7 ngày')}
    return {2: (so['cd'][0], 'chiến dịch đang chuẩn bị'), 3: (sum(so['bai'][:3]), 'bài đang soạn'), 4: (so['bai'][3], 'bài chờ duyệt'), 5: (so['bai'][4], 'bài đã lên lịch'), 6: (so['dang7'], 'bài đã đăng 7 ngày qua')}


def _cong(doi, so):
    """{số cổng: đang chờ mấy việc ở đúng màn mà cổng đó mở tới}. Lượt trợ lý chờ duyệt nằm ở màn khác nên báo ở chỗ kẹt, không cộng vào đây."""
    if doi == 'media':
        b = so['video']['buoc']
        return {1: b[2] + so['video']['cho_chi'], 2: b[4]}
    return {1: so['cd'][0], 2: so['bai'][3]}


def _buoc(D, so, vai, chinh):
    """Mỗi bước: số lượt trợ lý đang chạy (tính ở bước đầu của vai) và số chính. Chưa hỏi được dự án thì None, không thay bằng 0."""
    return [{'so': n, 'ten': t, 'ra': r, 'dang': sum(v['nay']['dang'] for v in vai if v['nay'] and v['buoc'][:1] == [n]) if so else None, 'chinh': chinh.get(n)} for n, t, r in D.BUOC]


def tong(ma='', doi='mkt'):
    ds, D, qc = cac_du_an(), DOI[doi], phong_quang_cao.so() if doi == 'qc' else []
    d, so, loi = chon(ds, ma)
    co = (so or {}).get('vai') or {}
    vai = [v | {'nay': co.get(v['ma'])} for v in D.VAI]
    thieu = sum(not v['nay'] for v in vai)
    kh = khach(d['id'] if d else 0)
    o = f"/{d['ma']}/#" if d else ''
    noi = ('phong-media', 'phong-media') if doi == 'media' else ('chien-dich', 'lich-noi-dung')
    cho = {n: (c, 'chiến dịch chưa bắt đầu' if doi == 'mkt' and n == 1 else 'việc chờ duyệt') for n, c in _cong(doi, so).items()} if so and doi != 'qc' else {}
    cho = {n: (*cho.get(n, (None, 'việc chờ duyệt')), o and o + noi[n - 1]) for n in (1, 2)} if doi != 'qc' else phong_quang_cao.cong(qc, so, d['ma'] if d else '')
    chinh = phong_quang_cao.chinh(qc) if doi == 'qc' else _chinh(doi, so) if so else {}
    return {'luc': nen.bay_gio(), 'doi': doi, 'du_an': [{k: x[k] for k in ('ma', 'ten')} for x in ds], 'da': d and {k: d[k] for k in ('ma', 'ten')}, 'loi': loi, 'co_so': bool(so), 'vai': vai, 'thieu': thieu if so else None,
            'buoc': _buoc(D, so, vai, chinh), 'cong': [{'so': n, 'ten': t, 'sau': s, 'mo_ta': m, 'cho': cho[n][0], 'don_vi': cho[n][1], 'dich': cho[n][2]} for n, t, s, m in D.CONG],
            'khach': {k: kh[k] for k in ('tt', 'tong', 'tre')} | {'ngay': KY}, 'kpi': so and so['kpi'],
            'nganh': [{'k': k, 'ten': v[0], 'vi_du': v[1]} | kh['nganh'].get(k, {'khach': 0, 'chot': 0}) for k, v in linh_vuc.DS.items() if k != 'khac'],
            'nghen': nghen(d['ma'] if d else '', doi, so, kh, thieu, qc) if d or qc else [],
            'qc': qc, 'bai_hoc': [{'luat': a, 'vi_sao': b, 'vai': c} for a, b, c in getattr(D, 'BAI_HOC', ())]}


@route('GET', '/tt/api/phong-marketing', vai=('chu',))
def xem(x):
    """?da=<mã dự án Dịch vụ>&doi=mkt, media hoặc qc. Dạng trả về: DOC.md."""
    if goi_thue.LA_KHACH:
        raise Loi('Không có màn này', 404)
    doi = str(x.q.get('doi') or 'mkt')
    if doi not in DOI:
        raise Loi('Không có đội này')
    return tong(str(x.q.get('da') or '')[:40], doi)
