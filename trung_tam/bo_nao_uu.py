"""Xếp việc nào làm trước trên Bản đồ bộ não: chấm điểm từng mục, mỗi điểm kèm một lý do đọc được, rồi gợi ý mục đó vào quý nào.
Chỉ tính toán, không đọc cơ sở dữ liệu. Luật là gợi ý của phần mềm: người dùng ghim hoặc chọn quý thì theo người dùng."""
import calendar
import datetime as dt
import re

GAP, QUAN = 52, 28  # từ bao nhiêu điểm thì là gấp, là quan trọng
MOI_QUY = 8  # gợi ý tối đa bấy nhiêu mục mỗi bản đồ mỗi quý
SO_QUY = 5  # quý đang chạy và bốn quý sau
SAU = 'sau'
_RUI = re.compile(r'rủi ro|sao lưu|bảo mật|thuế|phạt|pháp nhân|hợp đồng|bắt buộc|vướng|mâu thuẫn|bị mất|mất cả|bị lộ|hoàn phí', re.I)
_CHUA_AI = re.compile(r'chưa (?:giao|phân công|có người|chốt ai)|chưa ai|ai chịu trách nhiệm|người phụ trách', re.I)
_NGAY = re.compile(r'(?<![\d/.,])(\d{1,2})/(\d{1,2})/(20\d\d)(?![\d/]|\s*(?:đã|đến nay))', re.I)
_NGAY_NGAN = re.compile(r'(?:hạn|trước|từ|đến|tới)\s+(\d{1,2})/(\d{1,2})(?![\d/%]|\s*(?:đã|đến nay|số))', re.I)
_THANG = re.compile(r'(?<![\d/.,])(\d{1,2})/(20\d\d)(?![\d/])')
_QUY = re.compile(r'quý ([1-4])(?:[/ -]+(?:năm )?(20\d\d))?', re.I)
_HAN = re.compile(r'(?:hạn|trước|chốt trước)\s*:?\s*$', re.I)


def _d(y, m, d):
    try:
        return dt.date(int(y), int(m), int(d)).isoformat()
    except ValueError:
        return ''


def _cach(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def quy_cua(ngay):
    return f'{ngay[:4]}-{(int(ngay[5:7]) + 2) // 3}'


def cac_quy(nay):
    y, k = int(nay[:4]) * 4 + (int(nay[5:7]) + 2) // 3 - 1, []
    for i in range(SO_QUY):
        k.append(f'{(y + i) // 4}-{(y + i) % 4 + 1}')
    return k


def cuoi_quy(q):
    y, m = int(q[:4]), int(q[5]) * 3
    return f'{y}-{m:02d}-{calendar.monthrange(y, m)[1]}'


def doc_han(chu):
    """'31/12/2026' trong ô hạn cần quyết -> '2026-12-31'. Không đọc được thì ''."""
    m = _NGAY.search(chu or '')
    return _d(m[3], m[2], m[1]) if m else ''


def moc_toi(mo, nay):
    """(ngày, có phải hạn không): mốc gần nhất còn ở phía trước ghi trong lời; hoặc hạn đã qua. Không có thì ('', False)."""
    toi, qua = [], []
    for m in _NGAY.finditer(mo):
        n, han = _d(m[3], m[2], m[1]), bool(_HAN.search(mo[max(0, m.start() - 14):m.start()]))
        if n >= nay:
            toi.append((n, han))
        elif n and han:
            qua.append((n, True))
    for m in _NGAY_NGAN.finditer(mo):  # không ghi năm: chỉ nhận ngày sắp tới trong nửa năm
        n = next((n for y in (int(nay[:4]), int(nay[:4]) + 1) if (n := _d(y, m[2], m[1])) >= nay), '')
        if n and _cach(nay, n) <= 183:
            toi.append((n, m[0].lower().startswith(('hạn', 'trước'))))
    for m in _THANG.finditer(mo):
        if 0 < int(m[1]) < 13 and (n := f'{m[2]}-{int(m[1]):02d}-{calendar.monthrange(int(m[2]), int(m[1]))[1]}') >= nay:
            toi.append((n, False))
    return min(toi) if toi else max(qua) if qua else ('', False)


def _quy_chu(chu, nay):
    m = _QUY.search(chu)
    if not m:
        return ''
    if m[2]:
        return f'{m[2]}-{m[1]}'
    return next((q for q in cac_quy(nay) if q[5] == m[1] and cuoi_quy(q) >= nay and _cach(nay, cuoi_quy(q)) > 20), '')


def _con(n):
    return f'quá {-n} ngày' if n < 0 else 'hôm nay' if n == 0 else f'còn {n} ngày'


def _ngay_viet(n):
    return '/'.join(reversed(n.split('-')))


def cham(m, v, quyet, chua, nay, viec=None):
    """Điểm và lý do của một mục. chua: số mục liên quan còn dang dở. Trả {d, ly, han}."""
    d, ly = 0, []

    def cong(diem, chu):
        nonlocal d
        d += diem
        ly.append((diem, chu))
    q = doc_han(quyet['han']) if quyet else ''
    moc, la_han = moc_toi(m['mo'], nay)
    if q:
        n = _cach(nay, q)
        cong(54 if n < 0 else 50 if n <= 7 else 38 if n <= 30 else 22 if n <= 90 else 8, f'Cần quyết trước {_ngay_viet(q)}, {_con(n)}')
    elif quyet:
        cong(20, 'Đang chờ quyết')
    elif moc:
        n = _cach(nay, moc)
        cong((40 if n <= 7 else 28 if n <= 31 else 14 if n <= 92 else 4) if la_han or n >= 0 else 0, f"{'Hạn' if la_han else 'Mốc'} {_ngay_viet(moc)}, {_con(n)}")
    if m['tt'] == 't':
        cong(16, 'Còn trống, chưa chốt')
    elif m['tt'] == 'd':
        cong(8, 'Đề xuất đang chờ duyệt')
    chu = m['ten'] + ' ' + m['mo']
    if _RUI.search(chu):
        cong(30 if 'rủi ro cao' in chu.lower() else 9, 'Rủi ro cao nếu để lâu' if 'rủi ro cao' in chu.lower() else 'Có rủi ro nếu để lâu')
    if chua:
        cong(min(12, 3 * chua), f'Liên quan {chua} mục còn dang dở')
    co = sum(i['tt'] == 'c' for i in v['muc'])
    if len(v['muc']) >= 3 and co / len(v['muc']) < .34:
        cong(5, f"{v['ten']} mới có {co}/{len(v['muc'])}")
    if viec:
        if viec['tt'] == 3:
            cong(-60, 'Việc đã giao đã xong')
        elif viec['tre']:
            cong(14, f"Đã giao {viec['ai']}, đang trễ")
        else:
            cong(-18, f"Đã giao {viec['ai']}")
    elif _CHUA_AI.search(chu):
        cong(9, 'Chưa có người phụ trách')
    return {'d': d, 'ly': [c for _, c in sorted(ly, key=lambda x: -abs(x[0]))], 'han': q or moc}


def xep(b, nay, ke, viec):
    """Chấm và xếp quý cho mọi mục chưa xong của một bản đồ. ke: {mục: {ghim, chang, viec_id}}, viec: {id phiếu: {...}}.
    Trả {mục: {d, m, ly, han, chang, chot, ghim, viec}}; m là gap, quan, thuong, de_sau, xong. Mục đã có mà không chờ quyết và không có dấu của người dùng thì không trả."""
    muc = {m['id']: (m, v) for v in b['vung'] for m in v['muc']}
    lien = {i: set(m['noi']) for i, (m, _) in muc.items()}
    for i, (m, _) in muc.items():
        for n in m['noi']:
            lien[n].add(i)
    quyet = {q['muc']: q for q in b['quyet'] if q['muc']}
    kq = {}
    for i, (m, v) in muc.items():
        k = ke.get(i, {})
        if m['tt'] == 'c' and i not in quyet and not k:
            continue
        p = viec.get(k.get('viec_id'))
        o = cham(m, v, quyet.get(i), sum(muc[n][0]['tt'] != 'c' for n in lien[i]), nay, p)
        ghim, xong = k.get('ghim', 0), m['tt'] == 'c' and i not in quyet or bool(p) and p['tt'] == 3
        o['m'] = 'xong' if xong else 'gap' if ghim > 0 else 'de_sau' if ghim < 0 else 'gap' if o['d'] >= GAP else 'quan' if o['d'] >= QUAN else 'thuong'
        if ghim:
            o['ly'].insert(0, 'Bạn ghim ưu tiên' if ghim > 0 else 'Bạn chọn để sau')
        kq[i] = o | {'ghim': ghim, 'viec': p, 'chang': k.get('chang', ''), 'chot': bool(k.get('chang'))}
    _xep_quy(muc, kq, nay)
    return kq


def _xep_quy(muc, kq, nay):
    """Gợi ý quý cho mục người dùng chưa chọn: theo hạn, theo quý ghi trong lời, còn lại theo điểm. Quý sắp hết thì việc không có hạn để sang quý sau."""
    quy = cac_quy(nay)
    for o in kq.values():  # chốt vào quý đã qua mà chưa xong thì dồn sang quý đang chạy, không để rơi khỏi Roadmap
        if o['chang'] and o['chang'] != SAU and o['chang'] < quy[0]:
            o['chang'] = quy[0]
    dem = {q: sum(o['chang'] == q for o in kq.values()) for q in quy}
    dau = 1 if _cach(nay, cuoi_quy(quy[0])) < 21 else 0
    for i, o in sorted(kq.items(), key=lambda x: (x[1]['m'] != 'gap', -x[1]['d'], x[0])):
        if o['chang'] or o['m'] == 'xong':
            continue
        if o['m'] == 'de_sau':
            o['chang'] = SAU
            continue
        h = o['han'] and quy_cua(max(o['han'], nay)) or _quy_chu(muc[i][0]['ten'] + ' ' + muc[i][0]['mo'], nay)
        if h:
            o['chang'] = quy[0] if h < quy[0] else h if h in dem else SAU
        else:
            o['chang'] = next((q for q in quy[dau:] if dem[q] < MOI_QUY), SAU)
        if o['chang'] in dem:
            dem[o['chang']] += 1
