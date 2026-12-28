"""Việc cần quyết cho báo cáo sáng (/noi-bo/viec-sang): tính theo đúng quyền từng người, không nêu nguyên nhân, không lộ khách. Đơn từ POS Cake giả."""
import json
import os
import subprocess
import sys

from .pancake import Gia, don_gia, mon, noi
from .pos_ban import ng

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA = """import sys, json; sys.path.insert(0, sys.argv[1])
from crm import core, du_an, noi_bo
du_an.nap_api()
import crm.api_don
if sys.argv[3] == '1':
    import crm.api_nguon
def goi(q):
    try:
        with core.doc() as db: return noi_bo.DUONG['GET', '/noi-bo/viec-sang'](db, {}, q)
    except core.Loi as e: return {'loi': e.msg}
print(json.dumps([goi(q) for q in json.loads(sys.argv[2])]))"""


def goi(t, *ds, noi_ban=True):
    p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, ROOT, json.dumps(ds), str(int(noi_ban))], capture_output=True, text=True, encoding='utf-8',
                       env={**os.environ, 'CRM_DU_AN': t.du_an, 'CRM_DB': t.db_path})
    if p.returncode:
        raise RuntimeError(p.stderr[-1500:])
    return json.loads(p.stdout)


def kiem(t):
    ok, ql, N = t.ok, t.ql, 60 * 24
    gia, hai = Gia(), [mon('goi', 2)]
    for i in range(40):  # nguồn Alpha mất nhiều hơn hẳn nguồn Beta
        don_gia(gia, f'09000010{i:02d}', 6 if i < 22 else 3, hai, tao=-(12 + i % 6) * N, p_utm_source='Alpha', assigning_seller=None)
        don_gia(gia, f'09000020{i:02d}', 6 if i < 2 else 3, hai, tao=-(12 + i % 6) * N, p_utm_source='Beta', assigning_seller=None)
    for i in range(3):
        don_gia(gia, f'090000300{i}', 2, hai, tao=-10 * N, p_utm_source='Beta', assigning_seller=None)
    noi(t, gia)
    t.sql("UPDATE don_pos SET gui_luc=? WHERE order_id IN(SELECT id FROM orders WHERE phone LIKE '090000300%')", ng(-9) + 'T08:00:00')
    id_ql = ql.get('me')[1]['user']['id']
    t.sql("INSERT INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES('xem_so','Xem số','',?,90)", json.dumps(['xem_het', 'bc_doanh_so']))
    t.sql("INSERT INTO vai_tro(id,ten,mo_ta,quyen,thu_tu) VALUES('chi_doi','Chỉ xem đội','',?,91)", json.dumps(['xem_het']))
    vai_cu = t.sql('SELECT role FROM users WHERE id=?', t.id2)[0][0]
    den = ng(-1)
    hoi = lambda *ai, **k: dict(ai=','.join(map(str, ai)), den=den, **k)

    a, chi_q, sai, rong = goi(t, hoi(id_ql, t.id1, 999999), hoi(id_ql, t.id1, quyen='1'), dict(ai='1 OR 1=1', den=den), dict(ai='', den=den))
    q = a.get('nguoi', {}).get(str(id_ql), {})
    ds = q.get('ds', [])
    mat = [d for d in ds if d['loai'] == 'huy' and 'lpha' in d['cau'].casefold()]
    treo = [d for d in ds if d['loai'] == 'treo' and d['treo'] == 'giao']
    ok('quản lý có đủ việc cần quyết, kèm số tiền', mat and treo and all(d['tien'] > 0 for d in ds), a)
    tien = t.sql("SELECT SUM(total) FROM orders WHERE phone LIKE '090000300%'")[0][0]
    ok('đơn gửi lâu chưa có kết quả: đúng tổng tiền', treo and treo[0]['tien'] == tien, (treo, tien))
    ok('câu không có con số, không nêu nguyên nhân', all(not any(c.isdigit() for c in d['cau']) and 'do ' not in d['cau'] and ' vì ' not in d['cau'] for d in ds), [d['cau'] for d in ds])
    ok('không có số điện thoại khách', '0900000' not in json.dumps(a) and '09000010' not in json.dumps(a))
    ok('người không xem được số cả đội thì không có việc nào', 'ds' not in a['nguoi'][str(t.id1)] and 'xem_het' not in a['nguoi'][str(t.id1)]['quyen'], a['nguoi'].get(str(t.id1)))
    ok('người không có trong dự án thì không có trong kết quả', '999999' not in a['nguoi'])
    ok('chỉ hỏi quyền thì không kèm việc', all(set(v) == {'quyen'} for v in chi_q['nguoi'].values()) and 'xem_het' in chi_q['nguoi'][str(id_ql)]['quyen'], chi_q)
    ok('danh sách người sai thì báo lỗi', 'loi' in sai and 'loi' in rong, (sai, rong))

    t.sql("UPDATE users SET role='xem_so' WHERE id=?", t.id2)
    b = goi(t, hoi(t.id2))[0]['nguoi'][str(t.id2)]
    ok('không có quyền xem hiệu quả nguồn thì không thấy việc về nguồn', b.get('ds') and not any('lpha' in d['cau'].casefold() for d in b['ds']) and any(d['loai'] == 'treo' for d in b['ds']), b)
    ok('mọi việc trả về đều thuộc quyền người đó đang có', all(all(set(n) & set(b['quyen']) for n in d['can']) for d in b['ds']), b)
    t.sql("UPDATE users SET role='chi_doi' WHERE id=?", t.id2)
    ok('có xem cả đội mà không được xem báo cáo thì không có việc', 'ds' not in goi(t, hoi(t.id2))[0]['nguoi'][str(t.id2)])
    t.sql('UPDATE users SET active=0 WHERE id=?', t.id2)
    ok('tài khoản đã khóa thì không có quyền gì', str(t.id2) not in goi(t, hoi(t.id2, quyen='1'))[0]['nguoi'])
    t.sql('UPDATE users SET active=1, role=? WHERE id=?', vai_cu, t.id2)
    ok('dự án không nối nơi bán thì không có đề xuất', goi(t, hoi(id_ql), noi_ban=False) == [{'nguoi': {}}])
    ma, r = ql.get('bao_cao/tuy_chinh/de_xuat', tu=ng(-29), den=ng(0))
    ok('màn Phân tích vẫn trả đúng dạng cũ', ma == 200 and r['ds'] and not any({'khoa', 'loai'} & set(d) for d in r['ds']), (ma, r))
    ok('trình duyệt không gọi được đường nội bộ', ql.get('../noi-bo/viec-sang', ai=id_ql, den=den)[0] in (401, 403, 404))
