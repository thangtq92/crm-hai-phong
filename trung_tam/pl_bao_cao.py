"""Bước Báo cáo và Kinh nghiệm của Phòng phát triển hệ thống: từng tài khoản, từng agent đã làm gì, vướng gì, phát sinh gì, xử lý ra sao, rút ra gì. Chủ dự án yêu cầu 30/12/2026.

Không có bảng riêng, không ai nhập lại: việc lấy ở Sổ yêu cầu (so_yeu_cau.py), bài học ở kinh_nghiem.py, lượt kiểm ở pl_github. Dòng cũ không ghi ai làm thì xếp vào Chưa rõ, không đoán."""
import statistics

from . import doi_lap_trinh, kinh_nghiem as K, pl_github as G, so_yeu_cau as S
from .nen import bay_gio, chuoi, lui_ngay, route
from .pl_dau_vao import _quyen
from .pl_hang import _co, nguoi

MO = ('dang', 'cho_ban', 'vuong')


def _phut(ds):
    lau = [p for d in ds if d['tt'] == 'xong' and d['xong_luc'] and (p := S._phut(d)) > 0]
    return round(statistics.median(lau)) if len(lau) >= 3 else None


def _tom(ds, tk, chay, tu):
    """Số của một tài khoản. Lượt kiểm chỉ có từ khi CRM bắt đầu đọc GitHub, nên trả kèm đã đếm bao nhiêu lượt."""
    luot = [c for c in chay.values() if tk and c['nhanh'].startswith(f'viec/{tk}-') and c['kq'] in ('dat', 'hong') and c['tu'] >= tu]
    return {'viec': len(ds), 'xong': sum(d['tt'] == 'xong' for d in ds), 'cho_len': sum(d['tt'] == 'cho_len' for d in ds), 'mo': sum(d['tt'] in MO for d in ds), 'vuong': sum(bool(d['loai_vd']) for d in ds), 'phut': _phut(ds), 'kiem': len(luot), 'hong': sum(c['kq'] == 'hong' for c in luot),
            'bai': sum(_co(d.get('bai_hoc')) for d in ds), 'thieu': sum(d['tt'] in ('xong', 'cho_len') and d['kieu'] == 'yeu_cau' and d['luc'] >= S.BAO_CAO_TU and not _co(d.get('bai_hoc')) for d in ds)}


def _dong(d):
    return {k: d.get(k, '') for k in ('id', 'luc', 'xong_luc', 'tt', 'nhom', 'hoi', 'ket_qua', 'van_de', 'giai_phap', 'loai_vd', 'phat_sinh', 'bai_hoc', 'ban', 'ma')} | {'tk': S.tai_khoan(d), 'agent': [{'ma': a['ma'], 'ten': AGENT.get(a['ma'], a['ma']), 'viec': a['viec'], 'ket_qua': a['ket_qua']} for a in nguoi(d).values()],
            'co_vd': bool(d['loai_vd']), 'phut': S._phut(d) if d['xong_luc'] else None}


AGENT = {v['ma']: f"{v['nguoi']}, {v['ten']}" for v in doi_lap_trinh.VAI}


def _so(v, mac, cao):
    return min(max(int(v), 1), cao) if str(v or '').isdecimal() and len(str(v)) < 9 else mac


@route('GET', '/tt/api/phong-lap-trinh/bao-cao', vai=('chu',))
def bao_cao(x):
    """?ngay=1|7|30|0 (số ngày lịch kể cả hôm nay, 0 là từ đầu)&tk=qt|lc|th|chua&agent=<mã>&chi=vuong|mo|bai&tim=&trang=&moi= -> {luc, tu, tk: [{ma, ten, ...số}], agent: [{ma, ten, so, gan}], hay_vuong: [{ten, so}], ds, tong, trang, moi}."""
    _quyen(x)
    q = x.q
    ngay = int(q['ngay']) if q.get('ngay') in ('0', '1', '7', '30') else 7
    tu = lui_ngay(ngay - 1)[:10] if ngay else ''  # ngày lịch, kể cả hôm nay, như Sổ yêu cầu
    ky = [d for d in map(S.da_len, S.doc()) if d['kieu'] != 'tu_hoc' and d['luc'] >= tu]
    chay = G.da_biet()['chay']
    ai = {d['id']: S.tai_khoan(d) for d in ky}
    tk = [{'ma': m or 'chua', 'ten': t, **_tom([d for d in ky if ai[d['id']] == m], m, chay, tu)} for m, t in (*S.TK.items(), ('', 'Chưa ghi ai làm'))]
    agent = {}
    for d in ky:
        for a in nguoi(d):
            agent.setdefault(a, []).append(d['luc'])
    ds = ky
    if q.get('tk') in (*S.TK, 'chua'):
        ds = [d for d in ds if ai[d['id']] == q['tk'].replace('chua', '')]
    if q.get('agent') in AGENT:
        ds = [d for d in ds if q['agent'] in nguoi(d)]
    vuong = {}
    for d in ds:
        if d['loai_vd']:
            vuong[d['loai_vd']] = vuong.get(d['loai_vd'], 0) + 1
    chi = q.get('chi')
    ds = [d for d in ds if chi not in ('vuong', 'mo', 'bai') or (d['loai_vd'] if chi == 'vuong' else d['tt'] in MO if chi == 'mo' else _co(d.get('bai_hoc')))]
    if tim := S._khong_dau(chuoi(q.get('tim'), 60)).split():
        ds = [d for d in ds if all(t in d['_tim'] for t in tim)]
    trang, moi = _so(q.get('trang'), 1, 10_000), _so(q.get('moi'), 20, 100)
    return {'luc': bay_gio(), 'ngay': ngay, 'tk': tk, 'agent': [{'ma': m, 'ten': t, 'so': len(agent.get(m, [])), 'gan': max(agent.get(m, ['']))} for m, t in AGENT.items() if m in S.AGENT],
            'hay_vuong': [{'k': k, 'ten': S.LOAI_VD[k], 'so': n} for k, n in sorted(vuong.items(), key=lambda r: -r[1])], 'ten': {'tt': S.TT, 'nhom': S.NHOM},
            'ds': [_dong(d) for d in ds[(trang - 1) * moi:trang * moi]], 'tong': len(ds), 'trang': trang, 'moi': moi}


@route('GET', '/tt/api/phong-lap-trinh/kinh-nghiem', vai=('chu',))
def kinh_nghiem(x):
    """?chan=kiem|quy_tac|chua&mang=&cho=&tim= -> {dem: {chan: số}, lap: số bài lặp lại, mang: [{k, ten, so}], ten_chan, cho: [{k, ten, so}], ds: [{id, tk, mang, ten, cho, loi, goc, lam, chan, lan, so}]}."""
    _quyen(x)
    q, het = x.q, K.doc()
    ds = [d for d in het if (q.get('mang') not in K.MANG or d['mang'] == q['mang']) and (q.get('cho') not in K.CHO or q['cho'] in d['cho']) and all(t in d['_tim'] for t in K.bo_dau(chuoi(q.get('tim'), 60)).split())]
    dem = {k: sum(d['chan']['loai'] == k for d in ds) for k in K.CHAN}
    lap = sum(len(d['lan']) > 1 for d in ds)
    ds = [d for d in ds if q.get('chan') not in (*K.CHAN, 'lap') or (len(d['lan']) > 1 if q['chan'] == 'lap' else d['chan']['loai'] == q['chan'])]
    return {'dem': dem, 'lap': lap, 'mang': [{'k': k, 'ten': t, 'so': n} for k, t in K.MANG.items() if (n := sum(d['mang'] == k for d in het))], 'cho': [{'k': k, 'ten': t, 'so': sum(k in d['cho'] for d in het)} for k, t in K.CHO.items()], 'ten_chan': K.CHAN, 'ds': [{k: v for k, v in d.items() if k not in ('_tim', 'tu')} for d in ds]}
