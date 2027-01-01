"""Báo cáo công việc của nhân sự AI theo ngày, tuần, tháng, quý, năm, cùng cách chia phần với màn Báo cáo công việc của dự án Dịch vụ (loi/crm/dv_bc_nguoi.py). Chỉ đọc sổ việc nv_ai và Sổ yêu cầu.
Đã xong, đã duyệt giúp tính trong kỳ. Chờ duyệt, đang làm, mất tin, vướng là tình trạng lúc này."""
import calendar
import datetime as dt

from . import doi_lap_trinh as DOI, nen, nv_ai_chat as CHAT, nv_ai_git, phong_claude as P, pl_dau_vao as V, so_yeu_cau as S
from .nen import Loi, bay_gio, hom_nay, lui_ngay, route, rows

KY = ('ngay', 'tuan', 'thang', 'quy', 'nam')
PHAN = ('xong', 'giup', 'duyet', 'lam', 'im', 'vuong', 'toi')
DAI, IM = 40, 2  # dòng mỗi phần; quá chừng này giờ không có tin thì không còn gọi là đang làm


def khoang(ky, ngay):
    """(từ, đến) của kỳ chứa ngày này. Tuần từ thứ Hai."""
    try:
        g = dt.date.fromisoformat(ngay or hom_nay())
    except (TypeError, ValueError):
        raise Loi('Ngày chưa đúng')
    if ky not in KY:
        raise Loi('Kỳ báo cáo chưa đúng')
    if ky == 'tuan':
        a = g - dt.timedelta(days=g.weekday())
        b = a + dt.timedelta(days=6)
    elif ky == 'ngay':
        a = b = g
    else:
        dau, cuoi = {'thang': (g.month, g.month), 'quy': ((g.month - 1) // 3 * 3 + 1, (g.month - 1) // 3 * 3 + 3), 'nam': (1, 12)}[ky]
        a, b = dt.date(g.year, dau, 1), dt.date(g.year, cuoi, calendar.monthrange(g.year, cuoi)[1])
    if a.isoformat() > hom_nay():
        raise Loi('Kỳ này chưa tới')
    return a.isoformat(), b.isoformat()


def _sau(ngay):
    return (dt.date.fromisoformat(ngay) + dt.timedelta(days=1)).isoformat()


def san():
    """Việc đã duyệt chờ đội nhận, mỗi việc một lần, cùng số với ngăn Sẵn sàng giao ở Đầu vào."""
    return [v for v in V.gom() if v['ngan'] == 'san']


def tinh(tu, den, cho=None):
    """{mã: {phan: {tên: {so, ds}}, luot}}. Việc đã duyệt mà chưa ai nhận thì chia theo đội đề xuất của Đầu vào."""
    kq = {v['ma']: {'phan': {p: {'so': 0, 'ds': []} for p in PHAN}, 'luot': 0} for v in DOI.VAI}

    def them(ma, phan, ten, phu, luc, yc=''):
        o = kq[ma]['phan'][phan]
        o['so'] += 1
        if len(o['ds']) < DAI:
            o['ds'].append({'ten': ten, 'phu': phu, 'luc': luc, 'yc': yc})
    ten = {v['ma']: v['nguoi'] for v in DOI.VAI}
    d, het, moc = nen.db(), _sau(den), (dt.datetime.now() - dt.timedelta(hours=IM)).isoformat(timespec='seconds')
    from .nv_ai import KHONG_SOAT, SOAT
    ma_yc = {(r[0], r[1]) for r in d.execute("SELECT DISTINCT ma,yc FROM ai_viec WHERE yc<>'' AND soat=0")}
    git = {(r[0], r[1].partition('#')[0], r[2]) for r in d.execute('SELECT phien,luong,ma FROM ai_viec WHERE substr(phien,1,4)=?', (nv_ai_git.TIEN,))}
    for r in rows(d.execute("SELECT * FROM ai_viec WHERE xong>=? AND xong<? ORDER BY xong DESC", (tu, het))):
        if r['ma'] not in kq:
            continue
        if r['soat']:
            them(r['ma'], 'giup', r['ten'], r['ghi'], r['xong'], r['yc'])
        else:
            them(r['ma'], 'xong', r['ten'], f"{ten[r['duyet']]} đã duyệt" if r['duyet'] in ten and r['duyet_luc'] else r['ghi'] or r['duyet_ghi'], r['xong'], r['yc'])
    for r in rows(d.execute("SELECT * FROM ai_viec WHERE tt<>'xong' ORDER BY luc DESC")):
        if r['ma'] not in kq:
            continue
        if r['tt'] == 'duyet':
            them(r['ma'], 'duyet', r['ten'], f"chờ {ten.get(r['duyet'], '')} duyệt", r['nop'], r['yc'])
        elif r['tt'] in ('vuong', 'tra', 'cho'):
            them(r['ma'], 'vuong', r['ten'], f"{ten.get(r['duyet'], '')} trả lại lần {r['vong']}{': ' + r['duyet_ghi'] if r['duyet_ghi'] else ''}" if r['tt'] == 'tra' else r['ghi'] or ('đang chờ' if r['tt'] == 'cho' else ''), r['luc'], r['yc'])
        else:
            them(r['ma'], 'lam' if r['luc'] >= moc else 'im', r['ten'], r['ghi'], r['luc'], r['yc'])
    da_ghi = set()  # một việc hay được ghi lại ở nhiều dòng Sổ, chỉ đếm một lần
    for s in map(S.da_len, S.doc()):  # việc ghi tên agent trong Sổ, trừ việc đã đếm ở trên
        if s['kieu'] == 'tu_hoc' or s['tt'] not in ('xong', 'cho_len'):
            continue
        phien, bs = nv_ai_git.TIEN + (s.get('ma') or ''), nv_ai_git.buoc_so(s)
        for b in bs['buoc'] if bs else ():  # nhánh vào bản chính trước khi kịp đọc bước cuối
            for a in b['ai']:
                if tu <= b['luc'][:10] <= den and (phien, b['k'], a) not in git:
                    them(a, 'giup' if SOAT.search(b['ten']) and not KHONG_SOAT.match(b['ten']) else 'xong', nv_ai_git.ten_viec(b, bs), b['kq'], b['luc'], bs['yc'])
        luc, yc = s.get('xong_luc') or s['luc'], s.get('duyet') or []
        co = {a for b in bs['buoc'] for a in b['ai']} if bs else set()
        for a in {a['ma']: a for a in s.get('agent') or []}.values() if tu <= luc[:10] <= den else ():
            k = (a['ma'], a['viec'], a['ket_qua'])
            if a['ma'] in kq and a['ma'] not in co and k not in da_ghi and not any((a['ma'], y) in ma_yc for y in yc):
                da_ghi.add(k)
                them(a['ma'], 'xong', a['viec'], a['ket_qua'], luc, yc[0] if yc else '')
    for r in () if tu < lui_ngay(P.GIU_CHAY)[:10] else d.execute('SELECT ma,COUNT(*) FROM pc_chay WHERE tu>=? AND tu<? GROUP BY ma', (tu, het)):
        if r[0] in kq:
            kq[r[0]]['luot'] = r[1]
    if den >= hom_nay():
        for v in san() if cho is None else cho:
            for m in V.doi(v['chu'], v['mang'])['vai']:
                if m in kq:
                    them(m, 'toi', CHAT.sach(v['chu'], 120), 'đã duyệt, chờ đội nhận', v['luc'], v['ma'] if v['ma'].startswith('YC-') else '')
    return kq


def _tu_dau():
    return (nen.db().execute('SELECT MIN(tu) FROM ai_viec').fetchone()[0] or '')[:10]


@route('GET', '/tt/api/doi-ai/bao-cao', vai=('chu',))
def bao_cao(x):
    """?ky=ngay|tuan|thang|quy|nam&ngay= -> {ky, tu, den, nay, luc, tu_dau, nguoi: [{ma, ten, ngan, so, buoc, luot, duyet, phan: {tên: {so, ds: [{ten, phu, luc, yc}]}}}], nhom: {dang, chon}, toi: số việc chờ đội nhận, một việc giao nhiều vai vẫn là một}. tu_dau: ngày sổ việc bắt đầu ghi."""
    CHAT._quyen(x)
    from .nv_ai import NGUOI_DUYET
    ky = x.q.get('ky') or 'ngay'
    tu, den = khoang(ky, x.q.get('ngay'))
    cho = san() if den >= hom_nay() else []
    kq = tinh(tu, den, cho)
    return {'ky': ky, 'tu': tu, 'den': den, 'nay': hom_nay(), 'luc': bay_gio(), 'tu_dau': _tu_dau(), 'toi': len(cho), 'nhom': CHAT.xem_nhom(x),
            'nguoi': [{k: v[k] for k in ('ma', 'ten', 'ngan', 'nguoi', 'goi', 'so', 'buoc')} | {'duyet': NGUOI_DUYET.get(v['ma'], '')} | kq[v['ma']] for v in DOI.VAI]}
