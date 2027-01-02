"""Màn Số liệu: số dòng lệch theo ngày (dòng kiem_so_su của bảng rieng) và phần gốc chung, việc, lịch sử đưa ra màn theo đúng quyền người xem. Việc do kiem_so_viec.py tạo."""
from . import kiem_so_viec as V, so_yeu_cau as S, yc_duyet as Y
from .gom import _cong
from .kiem_so_nho import GAN, GOC, TRON, doc, doc_viec
from .kiem_so_phep import SO
from .nen import ghi, hom_nay

KHOA, GIU, VE = 'kiem_so_su', 60, 14  # dòng trong bảng rieng; số ngày giữ lịch sử; số ngày gần nhất gửi cho màn


def luu_ngay(kq, dang_bo, so, chi=None):
    """Số dòng lệch (nguy, canh) của hôm nay, lượt cuối trong ngày thay lượt trước. Đếm cả dòng quá giới hạn lưu; không đếm dòng đang chờ đồng bộ, dòng có người ghi đúng. thieu: dự án không lấy được kết quả.
    chi: lượt hai chỉ hỏi các dự án này, số ở phép của dự án khác giữ như lượt trước. Hôm nay chưa có lượt đủ nào thì chưa lưu, để không thiếu dự án."""
    dem = {}

    def them(k, n):
        if n:
            dem[k] = dem.get(k, 0) + n
    for ma, r in kq.items():
        if ma not in SO or SO[ma].muc == 'goi_y' or r['tt'] != 'xong':
            continue
        for d in r['ds']:
            them(('tt', ma, d['da'], SO[ma].nhom), not d.get('cho') and d['khoa'] not in dang_bo.get(ma, {}))
        for da, (lech, _) in r.get('du_da', {}).items():
            them(('tt', ma, da, SO[ma].nhom), lech)
    for da, s in so.items():
        for p in [] if isinstance(s, str) else s['ds']:
            if p['tt'] == 'co' and p['muc'] != 'goi_y':
                them(('da', p['ma'], da, p['nhom']), p['so'] or 0)
    nay, moc = hom_nay(), _cong(hom_nay(), -GIU)
    with ghi() as d:
        su = {n: v for n, v in doc(KHOA).items() if n >= moc}
        thieu = {da for da, s in so.items() if isinstance(s, str) or not s.get('luc')}
        if chi is not None:
            if nay not in su:
                return
            dem |= {tuple(c[:4]): c[4] for c in su[nay].get('so', []) if c[0] == 'da' and c[2] not in chi}
            thieu |= {da for da in su[nay].get('thieu', []) if da not in chi}
        su[nay] = {'so': [[*k, n] for k, n in sorted(dem.items())], 'thieu': sorted(thieu)}
        V.ghi_rieng(d, KHOA, su)


def _goc(dong):
    """Gốc chung kèm các dòng lệch nằm dưới: dự án chưa lấy được số thì mọi lệch từ ngày ấy trở đi; lượt lấy trọn quá hạn thì lệch ở ngày chỉ lượt đó mới lấy lại."""
    ra, moc = [], _cong(hom_nay(), -GAN)
    for goc in (GOC, TRON):
        for g in dong.get(goc, []):
            con = [(ma, r) for ma, ds in dong.items() if ma not in (GOC, TRON) and SO[ma].nhom == 'khop' for r in ds if r['da'] == g['da'] and (r['ngay'] >= g['ngay'] if goc == GOC else r['ngay'] < moc)]
            if con:
                ra.append({'goc': f"tt:{goc}:{g['da']}", 'da': g['da'], 'ten': g['ten'], 'so': len(con), 'con': [{'ma': m, 'ten': r['ten'], 'ct': r['ct']} for m, r in con[:20]]})
    return ra


def cho_man(x, ten, dong):
    """{goc, viec, chua_viec, lich_su} theo đúng phần người này được xem. dong: dòng còn lệch người này thấy. ten: {mã: tên} dự án được xem.
    Người không phải Chủ hệ thống chỉ thấy việc gắn với dự án của mình; việc không thuộc dự án nào là của cả công ty."""
    chu, st = x.la('chu'), doc_viec()
    viec = st['viec']
    muc, mo_duoc, ds = V.cac_muc(x.db, [v['khoa'] for v in viec.values()]), S.duoc_xem(x.user), []
    for k, v in viec.items():
        nguon, ma, da = k.split(':', 2)
        r = muc.get(v['khoa'])
        if r and r['mo'] and (chu or da in ten):
            yc = Y.ma(r['id'])
            ds.append({'goc': k, 'nguon': nguon, 'da': da, 'ten_da': ten.get(da, ''), 'phep': v['phep'], 'nhom': SO[ma].nhom if nguon == 'tt' and ma in SO else '', 'yc': yc, 'ten': r['tieu'], 'tt': r['tt'], 'ten_tt': Y.TT[r['tt']],
                       'luc': v['luc'], 'khop': v['khop'], 'kiem': v['kiem'], 'ly': v['ly'], 'duong': f'#so-yeu-cau?tab=duyet&ma={yc}' if mo_duoc else ''})
    con = [c for c in st['con'] if chu or c['da'] in ten]
    ly = {c['ly'] for c in con}  # mo: đủ số việc còn lệch; ngay: đủ số việc hôm nay; ca: chỗ này vì mo, chỗ kia vì ngay

    def thay(nguon, ma, da):
        return chu or (nguon == 'da' or ma in SO and not SO[ma].chu) and (da in ten or nguon == 'tt' and not da)
    su = [{'ngay': n, 'so': [{'da': da or 'tt', 'nhom': nhom, 'n': so} for nguon, ma, da, nhom, so in v.get('so', []) if thay(nguon, ma, da)], 'thieu': [m for m in v.get('thieu', []) if m in ten]} for n, v in sorted(doc(KHOA).items())[-VE:]]
    return {'goc': _goc(dong), 'viec': sorted(ds, key=lambda v: (v['khop'] != '', v['luc'])), 'lich_su': su,
            'chua_viec': {'so': len(con), 'dong': sum(c['dong'] for c in con), 'ly': ly.pop() if len(ly) == 1 else 'ca', 'da': sorted({c['da'] for c in con}), 'ngay': V.MOI_NGAY, 'mo': V.MO_TOI_DA} if con else None}
