"""Màn Điều hành: cả công ty đang thế nào, xử lý gì trước, bấm vào là tới chỗ làm. Chủ dự án yêu cầu 02/01/2027, chỉ số thật.

Không có bảng riêng, không tính lại theo cách riêng: mỗi phần trong NGUON gọi đúng hàm của màn gốc, nên số ở đây bằng số ở đó. Luật kết luận, xếp việc ở dieu_hanh_chon.py.
Các phần hỏi cùng lúc, chờ tối đa CHO + 1 giây. Phần nào hỏng, chậm thì chỉ phần đó ghi Chưa có số kèm lý do; có bản lấy gần đây thì đưa bản đó kèm giờ lấy, rồi tính lại ở nền.
Chỉ trả số đếm, số tiền, tên dự án: không câu yêu cầu, không nội dung lỗi, không tên Page, không khóa."""
import json
import logging
import threading
import time

from . import bao_cao_sang, du_an, goi_thue, gom, ket_noi_api, khoa_ket_noi, khoa_xep, kho_sao, kiem_so, nen, nv_ai_khoa, phan_luong, so_loi, so_yeu_cau, suc_khoe, van_hanh, yc_duyet
from . import bao_sang_chon, dieu_hanh_chon as luat, kiem_so_khop
from . import ns_nen as N, toan_canh as tc
from .nen import Ctx, Loi, bay_gio, hom_nay, lui_ngay, route

CHO, CU, GAN, GIU = 2, 900, 14, 200  # giây chờ mỗi lượt hỏi; giây số cũ còn được đưa ra trong lúc tính lại; số ngày bán gần đây; số phần nhớ tối đa
LY = {phan_luong.CHAM: 'Nguồn trả lời chậm, CRM đang lấy tiếp', phan_luong.BAN: 'Nguồn đang bận, CRM đang lấy tiếp', phan_luong.HONG: 'Nguồn đang hỏng. Lỗi đã ghi vào Sổ lỗi'}
KHONG = 'Chỉ người giao việc cho đội xem được phần này'
CHUA = (('Vì sao tháng này hụt hay vượt', 'CRM chưa so được khâu gọi, khâu chốt, khâu giao của từng dự án với kế hoạch, nên không nói khâu nào gây ra.'),
        ('Việc bạn đã quyết có tác dụng không', 'Chưa có nơi ghi quyết định kèm số trước và sau để so.'),
        ('Tiền AI của từng dự án so với trần', 'Dự án mới gửi về tiền hôm nay và số lượt, chưa gửi trần tiền.'))
_kho, _khoa, _dang = {}, threading.Lock(), set()  # (tài khoản, phần) -> (lúc lấy, số); phần đang tính lại ở nền


# ---------- Từng nguồn, gọi hàm của màn gốc ----------
def _vua_mo(ma):
    """Trung tâm hoặc dự án vừa mở lại nên chưa tới lượt lấy số: cùng khoảng chờ với phép khop_gom ở màn Số liệu."""
    return time.monotonic() - kiem_so_khop._MO < kiem_so_khop.TRE * 60 or du_an.nghi_theo_lenh(ma)


def _thang(x):
    """Tổng quan: bán, dự báo, mục tiêu tháng này, bán GAN ngày gần đây. Số đã gom, không hỏi dự án trong lúc chờ."""
    nay = hom_nay()
    hoi = lambda **q: gom.tong_quan(Ctx(x.user, {}, q, b'', ''), cho=0)  # noqa: E731
    thang, gan = hoi(), hoi(tu=lui_ngay(GAN - 1, nay)[:10], den=nay)
    ids, dat = {d['ma']: d for d in du_an.danh_sach()}, tc._dat()
    t = tc._thang(x, [d | {'id': ids[d['ma']]['id']} for d in thang['ds']], lambda ma: tc.DAT0 | dat.get(ma, {}))
    g, ban = {d['ma']: d for d in gan['ds']}, {r['ma'] for r in t['theo']}
    chung = lambda d: {k: d[k] for k in ('ma', 'ten', 'logo', 'tat', 'luc', 'vao')} | {'chay': d['trang_thai'] == 'chay', 'tre': (tre := not d['tat'] and kiem_so_khop._tre(d['luc'])), 'cho_mo': tre and _vua_mo(d['ma'])}  # noqa: E731
    ds = [chung(d) | {'loai': 'ban', 'co_ban': d['ma'] in ban, 'ngay': g[d['ma']]['ngay'].get('doanh_so') or [], 'gan': g[d['ma']]['ky'].get('doanh_so')} for d in thang['ds']]
    ds += [chung(d) | {'loai': 'dich_vu', 'co_ban': False, 'ngay': [], 'gan': None} for d in thang['dv']]
    bat = [d for d in thang['ds'] if not d['tat'] and d['ma'] in ban]
    ngay = []
    for i, n in enumerate(thang['ngay']):
        v = {d['ten']: (d['ngay'].get('doanh_so') or [None] * (i + 1))[i] for d in bat}
        co = [s for s in v.values() if s is not None]
        if co:
            ngay.append({'ngay': n, 'so': round(sum(co)), 'thieu': [ten for ten, s in v.items() if s is None]})
    tuan = tc._so_sanh(x, [d | {'id': ids[d['ma']]['id']} for d in bat], lui_ngay(bao_sang_chon.SO_NGAY, nay)[:10], lui_ngay(1, nay)[:10])  # để biết việc doanh số giảm trong Báo cáo sáng còn đúng không
    return {'thang': t, 'tuan': tuan, 'du_an': ds, 'ngay': ngay, 'so_tu': min((d['luc'] for d in bat), default=''), 'gan_tu': gan['tu'], 'gan_den': gan['den']}


def _duyet(x):
    """Duyệt việc: số ở từng ngăn. gap: số việc Gấp chờ duyệt; danh sách xếp việc Gấp trước nên trang đầu là đủ. doc_loi: giờ lần tự đọc tài liệu yêu cầu bị hỏng, '' khi đang tốt; hỏng thì có thể còn việc chưa thấy."""
    d = yc_duyet.danh_sach('moi', 1, so_yeu_cau.MOI_TOI_DA)
    return {'moi': d['dem']['moi'], 'hang': d['dem']['hang'], 'gap': sum(r['uu'] == 1 for r in d['ds']), 'doc_loi': d['gom_loi']['luc'] if d['gom_loi']['cau'] else ''}


def _doi(x):
    """Vận hành, kỳ Từ đầu. Số nào Vận hành chưa có thì None."""
    s = van_hanh.tong(0)['so']
    return {'dang': s['tt:dang'], 'cho_len': s['tt:cho_len'], 'giao': s['giao'], 'chua_doc': s['nhan:thieu']}


def _so_lieu(x):
    """Số liệu: đếm phép như hàng ô của màn đó (js/kiem-so.js). Dự án không trả lời tính là một phép chưa kiểm được."""
    d = kiem_so.tom_tat(x)
    im = {a['ma']: a['loi'] for a in d['du_an'] if a['loi']}
    o = {m: {'lech': 0, 'dat': 0, 'chua': 0, 'dong': 0, 'cho': 0, 'loi': im.get(m, '')} for m in [a['ma'] for a in d['du_an']] + ['tt']}
    for p in d['ds']:
        k = o[p.get('da') or 'tt']
        k[{'co': 'lech', 'dat': 'dat'}.get(p['tt'], 'chua') if p['luc'] != '' else 'chua'] += 1
        k['dong'] += (p['so'] or 0) if p['tt'] == 'co' else 0
        k['cho'] += p.get('cho') or 0  # chỗ vừa lệch, đang chờ đồng bộ: chưa phải số sai, không cộng vào lệch
    for m in im:
        o[m]['chua'] += 1
    nguy = [{'da': p.get('da') or '', 'ten_da': p.get('ten_da') or '', **{k: p[k] for k in ('ma', 'ten', 'so', 'tien')}, 'luc': p['luc'] or d['luc']} for p in d['ds'] if p['tt'] == 'co' and p['muc'] == 'nguy']
    return {**{k: sum(v[k] for v in o.values()) for k in ('lech', 'dat', 'chua', 'dong', 'cho')}, 'theo': o, 'nguy': nguy, 'kiem_luc': d['luc'], 'dang_kiem': bool(d['dang'])}


def _loi(x):
    """Sổ lỗi, ô Chưa sửa. hom_nay: lỗi phần mềm chưa sửa có người hay máy gặp lại hôm nay, theo dự án. tai: nơi có lỗi đã sửa mà gặp lại."""
    d, nay = so_loi.xem(Ctx(x.user, {}, {}, b'', '')), {}
    for r in d['ds']:
        if r['muc'] == 'loi' and r['nay']:
            o = nay.setdefault(r['ma'], {'ma': r['ma'], 'ten': r['ten'], 'so': 0, 'nguoi': 0})
            o['so'] += 1
            o['nguoi'] = max(o['nguoi'], r['nguoi'])
    return {'mo': d['dem']['mo'], 'phan_mem': d['dem']['phan_mem'], 'theo': d['hinh']['theo_da'], 'hom_nay': list(nay.values()), 'tai': sorted({r['ma'] for r in d['ds'] if r['muc'] == 'loi' and r['tt'] == 'tai_phat'})}


def _khoa_kn(x):
    """Kết nối và khóa: ô Cần làm ngay. nguy: tên kết nối và nơi dùng, không kèm tên Page hay chữ của khóa."""
    d = khoa_ket_noi.xem(x)
    ds = [(f"{h['ten']} ở {n['ten']}", n) for h in d['ds'] for n in h['ds']] + [(k['ten'], k) for k in d['cap']]
    con = [n['han']['con'] for _, n in ds if n['han'] and n['nhom'] != khoa_xep.TRONG]
    return {'lam': sum(n['nhom'] == khoa_xep.LAM for _, n in ds), 'sap_het': sum(0 <= c <= khoa_xep.SAP_HET for c in con), 'nguy': list(dict.fromkeys(t for t, n in ds if n['nhom'] == khoa_xep.LAM and n['muc'] == 'nguy')), 'tat': d['tat']}


def _sang(x):
    """Báo cáo sáng hôm nay của chính người xem, quyền kiểm lại lúc này. Không ghi là đã mở: người ta chưa mở màn đó."""
    c, uid, hom = bao_cao_sang.cai(), x.user['id'], N.gio().date().isoformat()
    r = bao_cao_sang._dong(uid, hom) if c['muc'] != 'tat' else None
    if not r:
        raise Loi('Báo cáo sáng đang tắt' if c['muc'] == 'tat' else 'Báo cáo sáng hôm nay chưa soạn' if uid in bao_cao_sang.nguoi_nhan(N.gio()) else 'Hôm nay không có Báo cáo sáng vì là ngày nghỉ')
    con, an = bao_sang_chon.loc(x.user, json.loads(r['viec']), c['tat_da'])
    return {'viec': [v for _, v in con], 'an': an, 'thieu': json.loads(r['thieu']), 'soan_luc': r['luc']}


def _he(x):
    """Sức khỏe hệ thống: mọi mục nguy (mục nào đã có dòng riêng thì dieu_hanh_chon bỏ), sao lưu. gio: bản sao lưu mới nhất của nơi để lâu nhất, tính theo giờ."""
    h, c = tc._he_thong(x), suc_khoe.mo()
    try:
        _, dl = suc_khoe.doc_kiem(c, 'du_lieu')
    finally:
        c.close()
    ten = {'trung-tam': 'Trung tâm', **{d['ma']: d['ten'] for d in du_an.danh_sach()}}
    sao = {ten.get(ma, ma): suc_khoe._sao_cua(ma, r) for ma, r in dl.items()}
    co = [gio for _, gio in sao.values() if gio is not None]
    return {'muc': h['muc'], 'tot': h['tot'], 'tong': h['tong'], 'nguy': [{k: v[k] for k in ('ten', 'ct', 'man')} for v in h['viec'] if v['muc'] == 'nguy'],
            'sao': {'noi': len(sao), 'gio': round(max(co)) if co else None, 'hong': [t for t, (hong, _) in sao.items() if hong], 'chua': [t for t, (_, gio) in sao.items() if gio is None]}, 'ngoai': kho_sao.doc(kho_sao.SO).get('luc') or ''}


def _ai(x):
    """Tiền AI hôm nay từng dự án, chữ y như khung Kết nối với hệ thống khác. None: dự án chưa bật AI đọc tin."""
    he = next((h for h in ket_noi_api.xem() if h['ma'] == 'claude'), {'ds': []})
    return {'theo': {d['ma']: {'dong': d['dong'], 'duong': d['duong']} if d['noi'] else None for d in he['ds']}}


def _ai_doi(x):
    """AI trò chuyện ở Trung tâm: đã dùng tháng này so với trần, USD."""
    t = nv_ai_khoa.tinh_trang()
    return {k: t[k] for k in ('co', 'bat', 'tran', 'dung')}


# Mã phần: (hàm, giây nhớ, phải là người giao việc cho đội). Phần đọc kho tại chỗ nhớ ngắn, để vừa xử lý xong quay lại là thấy số mới
NGUON = {'thang': (_thang, 3, False), 'duyet': (_duyet, 3, True), 'doi': (_doi, 3, True), 'so_lieu': (_so_lieu, 20, False), 'loi': (_loi, 3, False), 'khoa': (_khoa_kn, 20, False), 'sang': (_sang, 20, False), 'he': (_he, 20, False), 'ai': (_ai, 20, False), 'ai_doi': (_ai_doi, 3, True)}


# ---------- Hỏi cùng lúc, nhớ ngắn hạn ----------
def _tinh(x, ma):
    def lam():
        try:
            kq = NGUON[ma][0](x) | {'luc': bay_gio()}
        finally:
            nen.nha()
        with _khoa:
            while len(_kho) >= GIU:
                _kho.pop(min(_kho, key=lambda k: _kho[k][0]))
            _kho[x.user['id'], ma] = time.monotonic(), kq
        return kq
    return phan_luong.gop(('dieu-hanh', x.user['id'], ma), lam, CHO)


def _lai(x, ma):
    k = x.user['id'], ma
    try:
        _tinh(x, ma)
    except Loi:  # nguồn báo lỗi: bỏ số cũ để lượt sau thấy đúng tình trạng
        with _khoa:
            _kho.pop(k, None)
    except Exception:  # noqa: BLE001 - hỏng một nguồn thì lượt sau thử lại
        logging.exception('Điều hành, tính lại phần %s', ma)
        with _khoa:
            _kho.pop(k, None)
    finally:
        with _khoa:
            _dang.discard(k)


def _hoi(x, ma, dang):
    """Còn mới thì trả luôn. Cũ dưới CU giây mà nguồn phải hỏi dự án thì trả số cũ rồi tính lại ở nền. Còn lại thì tính."""
    k, nho = (x.user['id'], ma), NGUON[ma][1]
    with _khoa:
        luc, kq = _kho.get(k, (0, None))
        tuoi = time.monotonic() - luc
        if kq and tuoi < nho:
            return kq
        if kq and tuoi < CU and nho > 3:
            dang.append(ma)
            if k not in _dang:
                _dang.add(k)
                threading.Thread(target=_lai, args=(x, ma), daemon=True, name='dieu-hanh').start()
            return kq
    return _tinh(x, ma)


def lay(x):
    """({mã phần: {tt: ok|cho|loi|khong, ly, luc, ...số của phần}}, [phần đang tính lại])."""
    giao, dang = so_yeu_cau.duoc_xem(x.user), []
    can = [ma for ma, (_, _, rieng) in NGUON.items() if giao or not rieng]
    kq = phan_luong.hoi(['dieu-hanh:' + ma for ma in can], lambda k: _hoi(x, k.partition(':')[2], dang), CHO, 'Điều hành')
    ra = {}
    for ma in NGUON:
        r = kq.get('dieu-hanh:' + ma)
        if ma not in can:
            ra[ma] = {'tt': 'khong', 'ly': KHONG, 'luc': ''}
        elif isinstance(r, str):
            cho = r in (phan_luong.CHAM, phan_luong.BAN)
            dang += [ma] if cho else []
            ra[ma] = {'tt': 'cho' if cho else 'loi', 'ly': LY.get(r, r), 'luc': ''}
        else:
            ra[ma] = {'tt': 'ok', 'ly': '', **r}
            dang += [ma] if r.get('dang_kiem') else []  # lượt kiểm số liệu đang chạy, lát nữa có số mới hơn
    return ra, sorted(set(dang))


# ---------- Ghép cho màn ----------
def _du_an(p):
    """Từng dự án một dòng, lấy từ các phần. Số nào chưa có thì None kèm phần đó đang thiếu gì."""
    theo = {r['ma']: r for r in p['thang']['thang']['theo']} if p['thang']['tt'] == 'ok' else {}
    ra = []
    for d in p['thang'].get('du_an', ()):
        t, s, ma = theo.get(d['ma'], {}), p['so_lieu'].get('theo', {}).get(d['ma']), d['ma']
        a = p['ai'].get('theo', {})
        ra.append(d | {k: t.get(k) for k in ('da', 'du_bao', 'muc_tieu')} | {'chua_ban': bool(t) and luat.chua_ban(t, d), 'so_lieu': s, 'loi': p['loi']['theo'].get(ma, 0) if p['loi']['tt'] == 'ok' else None, 'ai': a.get(ma), 'ai_tt': 'ok' if a.get(ma) else 'tat' if ma in a else 'chua'})
    return sorted(ra, key=lambda d: (d['tat'], d['loai'] != 'ban'))


@route('GET', '/tt/api/dieu-hanh', vai=('chu',))
def xem(x):
    """-> {luc, dang: [phần đang tính lại, vài giây nữa hỏi lại], ket_luan, uu_tien, du_an, phan: {mã: số từng nguồn}, chua: [[điều chưa đo được, vì sao]]}. Xem DOC.md."""
    if goi_thue.LA_KHACH:
        raise Loi('Không tìm thấy', 404)
    p, dang = lay(x)
    da_qua = int(hom_nay()[8:]) - 1
    return {'luc': bay_gio(), 'dang': dang, 'ket_luan': luat.ket_luan(p['thang'], da_qua), 'uu_tien': luat.uu_tien(p, da_qua), 'du_an': _du_an(p), 'chua': CHUA,
            'phan': {ma: {k: v for k, v in r.items() if k not in ('du_an', 'viec', 'nguy', 'hom_nay', 'tai', 'tuan')} for ma, r in p.items()}}
