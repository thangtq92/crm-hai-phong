"""Phòng Marketing, Phòng Media, Phòng Quảng cáo (màn #phong-marketing, #phong-media, #phong-quang-cao): mỗi đội đi theo sáu bước và hai cổng duyệt, việc thật của một dự án Dịch vụ, khách từ landing, chỗ đang kẹt, và khách theo từng ngành.

Không có bảng riêng. Việc của agent, chiến dịch, bài, video lấy từ dự án (loi/crm/dv_mkt_so.py); khách lấy từ Khách từ landing. Chỉ hiện số đếm, không tên khách.
Khách tính vào một ngành khi link đăng có utm_campaign bắt đầu bằng nganh-<mã ngành>, mã ở linh_vuc.py. Ví dụ nganh-my_pham."""
from . import doi_marketing, doi_media, doi_quang_cao, du_an, goi_thue, linh_vuc, mkt_gop, nen, phan_luong, phong_quang_cao, pl_hang
from .nen import Loi, lui_ngay, route, rows

DOI = {'mkt': doi_marketing, 'media': doi_media, 'qc': doi_quang_cao}
KY, TRE = 30, 1  # ngày: kỳ đếm khách; khách mới quá từng này ngày chưa ai liên hệ thì báo
CHO = 5  # giây chờ một dự án trả lời
TT = ('moi', 'goi', 'hen', 'chot', 'thoi')

NHIEU_KET = 10  # gộp nhiều dự án thì hiện nhiều chỗ kẹt hơn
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


def hoi_nhieu(ds):
    """[(dự án, số hoặc None, câu báo)] theo thứ tự ds, hỏi cùng lúc."""
    chay = [d['ma'] for d in ds if d['trang_thai'] == 'chay']
    so = phan_luong.hoi(chay, lambda m: du_an.goi(m, 'GET', '/noi-bo/dv/marketing', cho=CHO), CHO, 'Marketing và Media')
    kq = {d['ma']: so.get(d['ma'], 'Dự án đang tắt') for d in ds}
    return [(d, None, v) if isinstance(v := kq[d['ma']], str) else (d, v, '') for d in ds]


def khach(da_id):
    """da_id: mã số một dự án hoặc danh sách. {tt: {trạng thái: số}, tre, nganh: {mã ngành: {khach, chot}}} của khách để lại tin trong KY ngày, ở form của dự án này hoặc form chưa gắn dự án nào."""
    ids = da_id if isinstance(da_id, list) else [da_id]
    dk, a = f"k.form_id IN(SELECT id FROM kw_form WHERE du_an_id IN({','.join('?' * len(ids)) or 'NULL'}) OR du_an_id IS NULL) AND k.tt<>'rac' AND k.luc>=?", (*ids, lui_ngay(KY))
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
    """Tối đa 5 chỗ kẹt của một dự án, nặng trước."""
    return _xep(nghen_chung(doi, kh, qc) + nghen_da(ma, doi, so, thieu))


def _xep(ds, toi_da=5):
    return sorted(ds, key=lambda r: ('do', 'vang', '').index(r['muc']))[:toi_da]


def _gom(cac):
    """[(có hay không, mức, câu, cách làm, đường tới, bước)] -> chỗ kẹt có thật. Bước 0 là của cả phòng."""
    return [dict(zip(('muc', 'chu', 'cach', 'dich', 'buoc'), v[1:])) for v in cac if v[0]]


def nghen_chung(doi, kh, qc):
    """Chỗ kẹt không thuộc riêng dự án Dịch vụ nào: khách từ landing, quảng cáo của các dự án bán hàng."""
    return _gom([(doi == 'mkt' and kh['tre'], 'do', f"{kh['tre']} khách để lại tin quá một ngày chưa ai liên hệ", 'Gọi hoặc nhắn ngay, rồi đổi tình trạng', '#khach-web', 5), *phong_quang_cao.nghen(qc)])


def nghen_da(ma, doi, so, thieu, ten='', gon=True):
    """Chỗ kẹt của một dự án. Chỉ nói điều có số chứng minh. so None: dự án chưa trả lời, không đoán. ten: đang gộp nhiều dự án thì ghi tên ở đầu câu. gon: bỏ câu nhắc cài đặt của dự án chưa nạp vai nào."""
    if not so:
        return []
    o, cua = f'/{ma}/#', [so['vai'][v['ma']] for v in DOI[doi].VAI if v['ma'] in so['vai']]
    hong, cho, v = sum(v['hong'] for v in cua), sum(v['cho'] for v in cua), so['video']
    ds = [(hong, 'do', f'{hong} lượt của trợ lý bị dừng trong 7 ngày', 'Mở ra xem lý do rồi chạy lại bước đó', o + 'tro-ly-cm?tab=luot&tt=hong&cua=het', 0),
          (cho, 'vang', f'{cho} lượt của trợ lý chờ duyệt', 'Đọc bản chốt rồi duyệt hoặc trả lại kèm góp ý', o + 'tro-ly-cm?tab=duyet', 0),
          (thieu, 'vang', f'Dự án còn thiếu {thieu} vai của đội', 'Vào Trợ lý chuyên môn, Kho bối cảnh, bấm Nhập gói', o + 'tro-ly-cm?tab=kho', 0),
          (not so['cong'], 'vang', 'Chưa có AI nào tự chạy', 'Gắn khóa AI ở Cổng AI. Trong lúc chờ, dùng Chép lệnh', o + 'tro-ly-cm?tab=cong', 0)]
    if doi == 'media':
        ds += [(v['tre'], 'do', f"{v['tre']} video quá hạn đăng", 'Mở video, xem đang chờ ở bước nào', o + 'phong-media', 6),
               (v['cho_chi'], 'vang', f"{v['cho_chi']} lệnh chờ duyệt chi", 'Duyệt trần chi hoặc hủy lệnh', o + 'phong-media', 3),
               (not sum(v['buoc']), '', 'Chưa có đề bài video nào', 'Mở Phòng Media của dự án, tạo đề bài đầu tiên', o + 'phong-media', 3)]
    elif doi == 'mkt':
        ds += [(so['tre'], 'do', f"{so['tre']} bài quá ngày đăng mà chưa đăng", 'Đăng bù hoặc dời ngày', o + 'lich-noi-dung', 5),
               (so['cho_lau'], 'vang', f"{so['cho_lau']} bài chờ duyệt quá một ngày", 'Duyệt hoặc trả lại kèm góp ý', o + 'lich-noi-dung', 4),
               (not so['cd'][1], '', 'Chưa có chiến dịch nào đang chạy', 'Mở Chiến dịch, tạo hoặc bấm bắt đầu', o + 'chien-dich', 2)]
    if ten:  # gộp nhiều dự án: dự án chưa nạp vai nào thì không nhắc chuyện cài đặt, để chỗ kẹt thật không bị đẩy xuống; cả nhóm chưa nạp thì vẫn nhắc
        ds = [(d[0], d[1], f'{ten}: {d[2][0].lower() + d[2][1:]}' if not d[2].startswith('Chưa có AI') else f'{ten}: chưa có AI nào tự chạy', *d[3:]) for d in ds if cua or not gon or d[2][0].isdigit()]
    return _gom(ds)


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


def _vai(D, kq):
    """Vai của đội kèm số đã gộp (nay), chất lượng (chat) và các dự án đã nạp vai đó (o), để màn biết giao việc được vào đâu."""
    co = (mkt_gop.so([s for _, s, _ in kq if s]) or {}).get('vai') or {}
    return [v | {'nay': co.get(v['ma']), 'chat': pl_hang.chat_luong(*((co.get(v['ma']) or {}).get(k, 0) for k in mkt_gop.CHAT)), 'o': [d['ma'] for d, s, _ in kq if s and v['ma'] in s['vai']]} for v in D.VAI]


def tong(ma='', doi='mkt'):
    """ma: '' là mọi dự án, hoặc nhiều mã cách nhau bằng dấu phẩy. Phòng Quảng cáo lọc cả dự án bán hàng."""
    het, D, xin = cac_du_an(), DOI[doi], mkt_gop.tach(ma)
    qc = phong_quang_cao.so() if doi == 'qc' else []
    ban = [d for d in du_an.danh_sach() if d['ma'] in {o['ma'] for o in qc}]
    mkt_gop.loc(du_an.danh_sach(), xin)  # mã lạ thì báo
    xin = [m for m in xin if m in {d['ma'] for d in het + ban}]  # đổi phòng giữa chừng: dự án phòng này không có thì bỏ ra, không còn cái nào thì là tất cả
    chon_ = {d['ma'] for d in mkt_gop.loc(het + ban, xin)}
    ds, qc = [d for d in het if d['ma'] in chon_], [o for o in qc if o['ma'] in chon_]
    kq = hoi_nhieu(ds)
    so, nhieu, thieu_da = mkt_gop.so([s for _, s, _ in kq if s]), len(ds) > 1, lambda s: sum(v['ma'] not in s['vai'] for v in D.VAI) if s else 0
    # Dự án chính: nơi các nút mở tới. Chọn một thì là nó; nhiều thì ưu tiên NHA, rồi tới dự án đã nạp nhiều vai nhất
    d = max(kq, key=lambda r: (r[0]['ma'] == NHA and r[1] is not None, len((r[1] or {}).get('vai') or ())), default=(None,))[0]
    o = '' if nhieu or not d else f"/{d['ma']}/#"  # gộp nhiều dự án thì cổng không mở nhầm vào một nơi
    vai = _vai(D, kq)
    thieu, kh = sum(not v['nay'] for v in vai), khach([x['id'] for x in ds])
    noi = ('phong-media', 'phong-media') if doi == 'media' else ('chien-dich', 'lich-noi-dung')
    cho = {n: (c, 'chiến dịch chưa bắt đầu' if doi == 'mkt' and n == 1 else 'việc chờ duyệt') for n, c in _cong(doi, so).items()} if so and doi != 'qc' else {}
    cho = {n: (*cho.get(n, (None, 'việc chờ duyệt')), o and o + noi[n - 1]) for n in (1, 2)} if doi != 'qc' else phong_quang_cao.cong(qc, so, '' if nhieu or not d else d['ma'])
    chinh = phong_quang_cao.chinh(qc) if doi == 'qc' else _chinh(doi, so) if so else {}
    ket = nghen_chung(doi, kh, qc) + [k for x, s, _ in kq for k in nghen_da(x['ma'], doi, s, thieu_da(s), x['ten'] if nhieu else '', any(v['o'] for v in vai))]
    hong = [f"{x['ten']}: {loi}" if nhieu else loi for x, s, loi in kq if s is None]
    return {'luc': nen.bay_gio(), 'doi': doi, 'du_an': [{k: x[k] for k in ('ma', 'ten')} | {'loai': x['loai'], 'logo': f"/tt/logo/{x['ma']}" if du_an.logo(x['ma']) else ''} for x in het + ban],
            'chon': [x['ma'] for x in het + ban if x['ma'] in chon_] if xin else [], 'dv': [x['ma'] for x in ds], 'da': d and {k: d[k] for k in ('ma', 'ten')}, 'loi': '. '.join(hong), 'co_so': bool(so), 'vai': vai, 'thieu': thieu if so else None,
            'buoc': _buoc(D, so, vai, chinh), 'cong': [{'so': n, 'ten': t, 'sau': s, 'mo_ta': m, 'cho': cho[n][0], 'don_vi': cho[n][1], 'dich': cho[n][2]} for n, t, s, m in D.CONG],
            'khach': {k: kh[k] for k in ('tt', 'tong', 'tre')} | {'ngay': KY}, 'kpi': so and so['kpi'],
            'nganh': [{'k': k, 'ten': v[0], 'vi_du': v[1]} | kh['nganh'].get(k, {'khach': 0, 'chot': 0}) for k, v in linh_vuc.DS.items() if k != 'khac'],
            'nghen': _xep(ket, NHIEU_KET if nhieu else 5), 'qc': qc, 'bai_hoc': [{'luat': a, 'vi_sao': b, 'vai': c} for a, b, c in getattr(D, 'BAI_HOC', ())]}


@route('GET', '/tt/api/phong-marketing', vai=('chu',))
def xem(x):
    """?da=<mã dự án, nhiều mã cách nhau bằng dấu phẩy, trống là tất cả>&doi=mkt, media hoặc qc. Dạng trả về: DOC.md."""
    if goi_thue.LA_KHACH:
        raise Loi('Không có màn này', 404)
    doi = str(x.q.get('doi') or 'mkt')
    if doi not in DOI:
        raise Loi('Không có đội này')
    return tong(str(x.q.get('da') or '')[:2000], doi)
