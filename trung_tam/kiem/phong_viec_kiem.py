"""Kiểm số trên các biển của Phòng Claude và hộp sự vụ: quyền, số khớp nguồn, chưa có tin thì không thành 0, dòng nào dẫn tới đúng dòng đó.
Chạy: python -X utf8 -B trung_tam/kiem/phong_viec_kiem.py"""
import datetime as dt
import json
import os
import sqlite3
import sys
import tempfile
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_t = tempfile.TemporaryDirectory(prefix='phong-viec-')
TT = os.path.join(_t.name, 'tinh-trang.json')
os.environ.update(HP_LEN_TT=TT, HP_LEN_YC=os.path.join(_t.name, 'len-ban'))  # phải đặt trước khi mở máy thử
from ns_chung import GOC, May  # noqa: E402

D, V, SO, DUYET = '/tt/api/phong-claude', '/tt/api/phong-claude/viec', '/tt/api/so-yeu-cau', '/tt/api/so-yeu-cau/duyet'
LA = 'p"1&bien=sao <b>'  # mã phiên là chữ tự do


def luc(phut=0):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(timespec='seconds')


with May(8745) as m:
    kt, chu = m.kt, m.nguoi('chu')
    kt('nhân viên, giám đốc, nhân sự, Chủ hệ thống khác không mở được', [n.get(V + '?bien=nguoi')[0] for n in (*map(m.nguoi, ('a', 'gd', 'hr')), chu)] == [403] * 4)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    hop = lambda b, them='': q.get(f'{V}?bien={b}{them}')[1]  # noqa: E731
    so = lambda ds: {s['k']: s['so'] for s in ds}  # noqa: E731
    man = lambda b: so(q.get(D)[1]['bien'][b])  # noqa: E731
    kt('biển lạ thì từ chối, phiên không còn thì nói rõ', [q.get(V + d)[0] for d in ('', '?bien=la', '?bien=phien&phien=khong-co')] == [400, 400, 404])

    # ---------- Chưa có nguồn ----------
    r = {b: man(b) for b in ('api', 'kho', 'may')}
    kt('Claude chưa báo, máy chủ chưa cài: ghi là chưa có tin, không thành số 0', all(v is None for s in r.values() for v in s.values()) and man('sao')['cho'] is None, r)
    kt('phần của CRM vẫn có số thật', man('sao')['tuan'] is not None and all(isinstance(v, int) for v in man('nguoi').values()))
    kt('hộp không có việc thì để trống, không lỗi', [hop(b)['tong'] for b in ('api', 'kho', 'may')] == [0, 0, 0])

    # ---------- Có nguồn ----------
    for i, (tt, uu) in enumerate((('moi', 3), ('hang', 1), ('tam', 3), ('xoa', 3), ('loai', 3))):
        c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,uu) VALUES(?,?,'tay',?,?,?,?)", (900_001 + i, f'thu:{i}', f'Việc thử {i} <img src=x>', tt, luc(), uu))
    with open(TT, 'w', encoding='utf-8') as f:
        json.dump({'dang': 'a' * 40, 'dang_kiem': 5, 'xem_luc': luc(), 'moi': {'ma': 'b' * 40, 'so': '9.1', 'tom': 'Thử', 'phep': 9000, 'sua': ['Sửa một', 'Sửa hai'], 'hoi': 'đụng quyền'}, 'tu': True}, f)
    luong = [{'ma': ma, 'phien': LA, 'ten': ten, 'buoc': b, 'tu': luc(30), 'luc': luc(), 'ghi': ''} for ma, ten, b in (('yc-900001-2', 'Làm nút', 'kiem'), ('l2', 'Soát yc-900004', 'soat'), ('l3', 'Ghép xong', 'ghep'), ('l4', 'Hỏng rồi', 'loi'))]
    vua = [{'luc': luc(p), 'kieu': k, 'chu': s, 'phien': LA} for p, k, s in ((1, 'kiem', 'Kiểm main: đạt'), (2, 'loi', 'Kiểm viec/a&b: hỏng'), (3, 'loi', 'Kiểm viec/l-x: hỏng'), (4, 'loi', 'Chuyện khác'), (60 * 30, 'kiem', 'Kiểm main: đạt'), (5, 'ghep', 'Ghép xong: đã ghép'))]
    sys.path.insert(0, GOC)
    from trung_tam import nen, phong_claude as P  # noqa: E402
    nen.DB_PATH, nen.DU_LIEU = os.path.join(m.tam, 'trung-tam', 'crm.db'), m.tam
    P.luu(P.doc_than(json.dumps({'phien': [{'ma': LA, 'ten': 'Phiên thử', 'tt': 'chay'}], 'luong': luong, 'vua': vua, 'kiem': {'dang': 1, 'dat': 4, 'hong': 2, 'ghi': ''}, 'ghep': {'so': 7, 'ban': '9.1'}})))
    kt('biển Kiểm: đếm đúng, lần kiểm hỏng cũng là lần kiểm, việc hỏng khác thì không', man('api') == {'dang': 1, 'dat': 4, 'hong': 2, 'lan': 3, 'cho_kiem': 5}, man('api'))
    kt('biển Ghép, Claude, Lên trang chính: đếm đúng', man('kho') == {'soat': 1, 'ghep': 7, 'moi': 1, 'cho_len': 2} and man('may') == {'chay': 2, 'xong': 1, 'hong': 1, 'cho': 0} and man('sao')['cho'] == 1, (man('kho'), man('may'), man('sao')))
    kt('số trong hộp bằng số trên biển', all(so(hop(b)['so']) == man(b) for b in ('nguoi', 'api', 'kho', 'sao', 'may')))
    r = hop('nguoi')
    dich = {d['chu']: d for d in r['ds']}
    kt('Nhận việc: gấp đứng đầu, việc đã bỏ và loại trừ không hiện', r['ds'][0]['chu'].startswith('Việc thử 1 <img') and r['ds'][0]['muc'] == 'do' and not any('Việc thử 3' in k or 'Việc thử 4' in k for k in dich) and len(r['ds']) <= 40 <= max(40, r['tong']), r['ds'][:2])
    sai = [d['chu'] for d in r['ds'] if '&ma=YC-' in d['dich'] and (lambda x: x[0] != 200 or [y['hoi'][:200] for y in x[1]['ds']] != [d['chu']])(q.get(f"{DUYET}?ma={d['dich'].split('ma=')[1]}"))]
    sai += [d['chu'] for d in r['ds'] if d['dich'].startswith('#so-yeu-cau?ma=') and [y['hoi'][:200] for y in q.get(f"{SO}?ma={d['dich'].split('ma=')[1]}")[1]['ds']] != [d['chu']]]
    kt('mỗi dòng Nhận việc dẫn tới đúng dòng đó', not sai and all(d['dich'] for d in r['ds']), sai)
    r = hop('api')
    kiem = {d['chu']: d['dich'] for d in r['ds']}
    kt('lần kiểm dẫn tới trang kiểm của đúng nhánh trên GitHub', kiem['Kiểm main: đạt'].endswith('/actions?query=branch%3Amain') and kiem['Kiểm viec/l-x: hỏng'].endswith('?query=branch%3Aviec%2Fl-x'), kiem)
    kt('tên nhánh lạ không ghép vào đường dẫn', 'github' not in kiem['Kiểm viec/a&b: hỏng'] and 'Chuyện khác' not in kiem, kiem)
    kt('luồng có mã yêu cầu thì tới yêu cầu đó, mã đã xóa thì tới bảng luồng', kiem['Làm nút'] == '#so-yeu-cau?tab=duyet&ma=YC-900001' and {d['chu']: d['dich'] for d in hop('kho')['ds']}['Soát yc-900004'] == '#phong-claude?phien=' + quote(LA, safe=''), kiem)
    r = hop('sao')
    ban = {b['so'] for b in q.get('/tt/api/golive')[1]['ds']}
    kt('Lên trang chính: bản chờ, rồi các bản đã lên, dẫn tới đúng bản', '9.1' in r['ds'][0]['chu'] and all(d['dich'].split('ban=')[1] in ban for d in r['ds'] if 'ban=' in d['dich']) and len(r['ds']) == 40 < r['tong'], r['ds'][:3])
    r = hop('phien', '&phien=' + quote(LA, safe=''))
    kt('một phiên: đúng luồng của nó, việc hỏng đứng đầu', so(r['so']) == {'chay': 2, 'xong': 1, 'tong': 4} and len(r['ds']) == 4 and r['ds'][0]['chu'] == 'Hỏng rồi', r)
    c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='phong_claude'", (json.dumps(json.loads(c.execute("SELECT gia_tri FROM rieng WHERE khoa='phong_claude'").fetchone()[0]) | {'bao_luc': luc(11)}),))
    kt('Claude im quá 10 phút: số đang chạy thành chưa có tin, số đã đếm giữ nguyên', (man('api')['dang'], man('api')['lan'], man('kho')['soat'], man('may')['chay']) == (None, 3, None, None))

    # ---------- Đường tới đúng một dòng ----------
    r = q.get(DUYET + '?ma=YC-900002')[1]
    kt('mở một yêu cầu: tự biết đang ở ngăn nào', (r['tt'], r['tong'], [x['ma'] for x in r['ds']]) == ('hang', 1, ['YC-900002']), r['tt'])
    kt('mã sai kiểu, mã đã xóa, mã không có', [q.get(f'{DUYET}?ma={x}')[0] for x in ('5', 'YC-1%20OR%201', 'YC-900004', 'YC-999999999')] == [400, 400, 404, 404])
    kt('không có mã thì danh sách như cũ', q.get(DUYET + '?tt=moi')[1]['tt'] == 'moi' and q.get(SO + '?ma=khong-co')[1]['ds'] == [] and q.get(SO)[1]['tong'] > 1)
    c.close()
