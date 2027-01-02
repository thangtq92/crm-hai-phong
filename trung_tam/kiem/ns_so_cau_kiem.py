"""Kiểm số câu truy vấn của bảng công, chốt công, bảng lương không tăng theo số người (G-07, G-08), đổi ngày lễ thì bỏ ngay điểm đang nhớ (G-06), phép tính theo lô bằng phép tính từng người, và nâng cấp kho cũ chưa có dấu bảng lương (G-02). Chạy trên kho tạm.
Chạy: python -X utf8 -B trung_tam/kiem/ns_so_cau_kiem.py"""
import os
import random
import sys
import tempfile
import types

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, GOC)
os.environ['HP_DU_LIEU'] = tempfile.mkdtemp(prefix='ns-so-cau-')
os.environ['HP_NS_KIEM'] = '1'
from trung_tam import nen, ns_bang_cong as BC, ns_diem, ns_don_tu as DT, ns_luong as L, ns_nen as N  # noqa: E402

sai = so = 0


def kt(ten, dung, them=''):
    global sai, so
    so += 1
    if not dung:
        sai += 1
        print('  SAI ', ten, str(them)[:400])


os.makedirs(os.path.join(os.environ['HP_DU_LIEU'], 'trung-tam'))
nen.khoi_tao()
N.khoi_tao()
d = N.db()
# Kho của bản CRM cũ: bảng trình lương chưa có cột dấu, đang có một bảng chờ duyệt
d.execute("CREATE TABLE luong_trinh(thang TEXT PRIMARY KEY, luc TEXT NOT NULL, boi INTEGER, tong INTEGER NOT NULL, tra_lai TEXT NOT NULL DEFAULT '') WITHOUT ROWID")
d.execute("INSERT INTO luong_trinh(thang,luc,boi,tong) VALUES('2026-11','2026-12-02T09:00:00',1,0)")
L.khoi_tao()
L.khoi_tao()
r = L._trinh('2026-11', [])
kt('nâng cấp kho cũ: giữ bảng đang chờ, báo phải trình lại, mở lại nhiều lần không hỏng', r and r['lech'] and r.get('chua_dau') and d.execute('SELECT COUNT(*) FROM luong_trinh').fetchone()[0] == 1, r)

with open(os.path.join(os.environ['HP_DU_LIEU'], 'trung-tam', 'gio-gia.txt'), 'w') as f:
    f.write('2026-12-25T09:00:00')
d.execute("INSERT INTO ngay_le VALUES('2026-11-20','Thử')")
d.execute("INSERT INTO ca(ten,lich) SELECT 'Ca hai',lich FROM ca LIMIT 1")
R = random.Random(7)


def them(n):
    """n người, mỗi người vài đơn phép (cả ngày, nửa buổi, vắt qua tháng, vắt qua năm) và một lần cộng trừ phép."""
    with N.ghi() as g:
        for _ in range(n):
            i = nen.chen(g, 'nhan_vien', {'ma': f'M{R.random()}', 'ten': 'X', 'ngay_vao': f'20{R.randint(15, 26)}-0{R.randint(1, 9)}-15', 'ca_id': R.choice((1, 2, None)), 'phep_nam': R.choice((None, None, 15))})
            for tu, den, buoi in (('2026-11-05', '2026-11-06', ''), ('2026-11-18', '2026-11-23', ''), ('2026-11-10', '2026-11-10', 'sang'), ('2026-11-10', '2026-11-10', 'chieu'), ('2026-10-29', '2026-11-03', ''), ('2025-12-30', '2026-01-04', ''), ('2026-12-29', '2027-01-03', '')):
                if R.random() < .7:
                    nen.chen(g, 'don', {'nv_id': i, 'loai': 'phep', 'tu': tu, 'den': den, 'buoi': buoi, 'trang_thai': R.choice(('duyet', 'duyet', 'cho', 'huy')), 'tao': 'x'})
            nen.chen(g, 'phep_sua', {'nv_id': i, 'nam': R.choice((2026, 2027)), 'so': R.choice((-1, .5, 2)), 'ly_do': 'x', 'luc': 'x'})
            nen.chen(g, 'muc_luong', {'nv_id': i, 'tu': '2026-01-01', 'luong': 10_000_000, 'tao': 'x'})


def dem(f):
    """Số câu chạy trên kho nhân sự khi gọi f."""
    cau = []
    d.set_trace_callback(cau.append)
    try:
        f()
    finally:
        d.set_trace_callback(None)
    return len(cau)


VIEC = {'bảng công tháng': lambda: BC.bang_thang('2026-11', phep=False), 'phần lấy bảng để chốt công (có phép)': lambda: BC.bang_thang('2026-11'), 'bảng lương': lambda: L.bang('2026-11')}
them(10)
it = {k: dem(f) for k, f in VIEC.items()}
them(50)
nhieu = {k: dem(f) for k, f in VIEC.items()}
print('  số câu 10 người:', it, '| 60 người:', nhieu)
for k in VIEC:
    kt(f'{k}: 60 người không tốn thêm câu so với 10 người', nhieu[k] == it[k], (it[k], nhieu[k]))

# Tính theo lô phải ra đúng như tính từng người, kể cả khi tháng giữa đơn đã chốt công
nv = nen.rows(d.execute('SELECT * FROM nhan_vien'))
CU = {}


def cham(n, nam):
    """Cách tính cũ, từng đơn một, để đối chiếu."""
    t = {'duyet': 0, 'cho': 0}
    for r in d.execute("SELECT * FROM don WHERE nv_id=? AND loai='phep' AND trang_thai IN('duyet','cho') AND tu<=? AND den>=?", (n['id'], f'{nam}-12-31', f'{nam}-01-01')).fetchall():
        t[r['trang_thai']] += N.cong_don(n, r, f'{nam}-01-01', f'{nam}-12-31')
    return t['duyet'], t['cho'], d.execute('SELECT COALESCE(SUM(so),0) FROM phep_sua WHERE nv_id=? AND nam=?', (n['id'], nam)).fetchone()[0]


def khop(ten):
    for nam in (2025, 2026, 2027):
        lo = N.phep_nhieu(nv, nam)
        lech = [n['id'] for n in nv if n['ngay_vao'] <= f'{nam}-12-31' and (lo[n['id']]['dung'], lo[n['id']]['cho'], lo[n['id']]['sua']) != cham(n, nam) or lo[n['id']] != N.phep(n, nam)]
        kt(f'{ten}, năm {nam}: theo lô bằng từng người', len(lo) == len(nv) and not lech, lech)


if hasattr(N, 'phep_nhieu'):
    khop('chưa chốt')
    import json
    ds, le, _ = BC.bang_thang('2026-11')
    d.execute('INSERT INTO chot VALUES(?,?,?,?)', ('2026-11', 'x', 1, json.dumps({'nv': {str(r['nv']['id']): r for r in ds[5:]}, 'le': le})))
    d.execute("UPDATE ca SET lich=json_remove(lich,'$.\"2\"') WHERE id=2")
    khop('tháng 11 đã chốt, sau đó đổi ca')
    kt('chốt rồi: số câu phép vẫn không theo số người', dem(lambda: N.phep_nhieu(nv, 2026)) == dem(lambda: N.phep_nhieu(nv[:10], 2026)), (dem(lambda: N.phep_nhieu(nv, 2026)), dem(lambda: N.phep_nhieu(nv[:10], 2026))))
    kt('danh sách rỗng', N.phep_nhieu([], 2026) == {})
else:
    kt('có hàm tính phép theo lô', False)
# Máy chủ thử không nhớ điểm (HP_NS_KIEM) nên kiểm thẳng ở đây: số đang nhớ phải mất ngay khi đổi ngày lễ
d.execute('DELETE FROM don')
for viec in ({'viec': 'them', 'ngay': '2026-12-07', 'ten': 'Thử'}, {'viec': 'bo', 'ngay': '2026-12-07'}, {'viec': 'dien', 'nam': 2026}):
    ns_diem._nho['2026-12'] = (0, {})
    DT.sua_le(types.SimpleNamespace(user={'id': 1, 'vai_he_thong': 'chu'}, body=viec, q={}))
    kt(f"ngày lễ, việc {viec['viec']}: bỏ điểm đang nhớ", '2026-12' not in ns_diem._nho)
print(f'ns_so_cau_kiem.py: {so - sai}/{so} đạt')
sys.stdout.flush()
os._exit(1 if sai else 0)
