"""Kiểm chuông Việc chờ bạn nhận của đội AI: đổi người qua lại vẫn kêu, số việc và đường mở đúng, việc chập chờn không kêu thêm.
Chạy: python3 -X utf8 -B trung_tam/kiem/nv_ai_chuong_kiem.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nv_ai_giao_chung import A, B, NHAN, Kho, May, v  # noqa: E402

with May(8732) as m:
    kt, k = m.kt, Kho(m)
    viec, luot, chon = k.viec, k.luot, k.chon
    a = m.nguoi('a')
    k.chay('for d in PH.TEN: PH.lap(d)')  # A, B không ở trong nhóm: tin riêng, chuông viec_moi
    ten = lambda s: f'{s} chờ bạn nhận'  # noqa: E731
    cho = lambda ai: [dict(r) for r in k.c.execute("SELECT id,tieu,nd,duong,so FROM tb_tin WHERE tai_khoan_id=? AND loai='viec_moi' AND doc='' ORDER BY id", (ai,))]  # noqa: E731
    nhan = lambda x, **o: a.post(NHAN, {'id': viec(x['khoa'])['id'], 'nhan': True, **o})[0]  # noqa: E731

    def sach():
        k.c.execute("UPDATE ai_ca SET tt='thoi'")
        k.c.execute("UPDATE tb_tin SET doc='x'")

    # ---------- Đổi người qua lại ----------
    for doc in True, False:
        sach()
        w, keu = v(f'qc:da-mot:w{int(doc)}', 7, 'camp W'), []
        for ai in (A, B) * 3:
            if doc:
                k.c.execute("UPDATE tb_tin SET doc='x'")
            chon('da-mot', ai)
            luot(w)
            d, c = viec(w['khoa']), cho(ai)
            keu.append(d['nguoi'] == ai and len(c) == 1 and '7 camp W' in c[0]['tieu'] and c[0]['duong'].endswith(f"tin={d['tin_rieng']}"))
        kt(f"đổi A, B, A, B, A, B, {'đã đọc' if doc else 'chưa đọc'} chuông cũ: lần nào người mới cũng có đúng một chuông, trỏ tin mới", keu == [True] * 6, keu)
    kt('người vừa bị chuyển việc đi thì không còn chuông chờ nhận', not cho(A), cho(A))

    # ---------- Số việc trong chuông ----------
    sach()
    chon('da-mot', A)
    x, y, z = v('qc:da-mot:x', 10, 'camp X'), v('qc:da-mot:y', 5, 'camp Y'), v('qc:da-mot:z', 3, 'camp Z')
    luot(x)
    nhan(x)
    kt('nhận trong chat rồi thì chuông của việc đó coi như đã đọc', not cho(A), cho(A))
    luot(x, y)
    c = cho(A)
    kt('nhận X rồi mới giao Y: chuông ghi một việc, là Y, mở đúng tin của Y', len(c) == 1 and c[0]['so'] == 1 and '5 camp Y' in c[0]['tieu'] and c[0]['duong'].endswith(f"tin={viec(y['khoa'])['tin_rieng']}"), c)
    luot(x, y, z)
    c = cho(A)
    kt('chưa nhận Y mà giao Z: một chuông ghi hai việc, kể đúng tên', len(c) == 1 and c[0]['tieu'] == ten('2 việc') and 'camp Y' in c[0]['nd'] and 'camp Z' in c[0]['nd'] and 'camp X' not in c[0]['nd'], c)
    nhan(z, nhan=False, ly='bận việc khác')
    c2 = cho(A)
    kt('trả lời một trong hai: cùng dòng chuông còn một việc, mở đúng việc còn lại', len(c2) == 1 and c2[0]['id'] == c[0]['id'] and c2[0]['so'] == 1 and '5 camp Y' in c2[0]['tieu'] and c2[0]['duong'].endswith(f"tin={viec(y['khoa'])['tin_rieng']}"), c2)

    # ---------- Chập chờn trong ngày ----------
    sach()
    p, q = v('qc:da-mot:p', 2, 'camp P'), v('qc:da-mot:q', 4, 'camp Q')
    luot(p)
    n, c = k.so('SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id=?', A), cho(A)
    for _ in 1, 2, 3:
        luot(p | {'so': 0})
        luot(p | {'so': 0})
        luot(p)
    kt('chập chờn ba lần trong ngày: vẫn một dòng chuông cũ, không mất, không kêu thêm', len(c) == 1 and cho(A) == c and k.so('SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id=?', A) == n, cho(A))
    for _ in 1, 2:
        luot(p | {'so': 0})
    luot(p | {'so': 0}, q)
    c = cho(A)
    kt('P đang về 0 mà giao Q: chỉ đếm Q', len(c) == 1 and c[0]['so'] == 1 and '4 camp Q' in c[0]['tieu'], c)
    luot(p, q)
    c2 = cho(A)
    kt('P kẹt lại: cùng dòng chuông thành hai việc', len(c2) == 1 and c2[0]['id'] == c[0]['id'] and c2[0]['so'] == 2 and c2[0]['tieu'] == ten('2 việc'), c2)

    # ---------- Khóa mới trùng một dòng đã đọc ----------
    sach()
    g, h = v('qc:da-mot:g', 2, 'camp G'), v('qc:da-mot:h', 3, 'camp H')
    luot(g)
    k.c.execute("UPDATE tb_tin SET doc='x'")
    luot(g, h)
    o = viec(g['khoa'])
    k.chay(f"from trung_tam import nv_ai_chuong as CG\nCG.gui({A}, [({o['id']}, {o['lan']})])")
    nhan(h)
    c = cho(A)
    kt('dòng cũ cùng khóa đã đọc: nhận bớt một việc thì chuông vẫn về đúng một việc', len(c) == 1 and c[0]['so'] == 1 and '2 camp G' in c[0]['tieu'], c)

    # ---------- Bị rút khỏi dự án sau khi đã nhận ----------
    sach()
    r = v('qc:da-mot:rut', 6, 'camp Rút')
    luot(r)
    nhan(r)
    k.c.execute(f'UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id={A} AND du_an_id=1')
    luot(r)
    c = cho(A)
    kt('đã nhận rồi bị rút khỏi dự án: có chuông không cần làm nữa, không nêu dự án, số đo', len(c) == 1 and c[0]['tieu'] == 'Việc đã chuyển, bạn không cần làm nữa' and 'Một' not in c[0]['tieu'] + c[0]['nd'], c)
    k.c.execute(f'UPDATE thanh_vien SET mo=1 WHERE tai_khoan_id={A} AND du_an_id=1')

    # ---------- Trong nhóm, lần giao sau viết lại đúng tin cũ ----------
    sach()
    k.c.execute("UPDATE tc_tin SET luc='2026-01-01T08:00:00'")  # trả lại suất tin trong ngày mà các phần trên đã dùng
    QC = k.nhom('qc')
    m.nguoi('quyetthang').post('/tt/api/tc/nhom/them', {'id': QC, 'nguoi': [A, B]})
    w, keu, tin = v('qc:da-mot:nhom', 7, 'camp W'), [], []
    for ai in (A, B) * 3:
        k.c.execute("UPDATE tb_tin SET doc='x'")
        chon('da-mot', ai)
        luot(w)
        tin.append(viec(w['khoa'])['tin'])
        keu.append(k.so("SELECT COUNT(*) FROM tb_tin WHERE tai_khoan_id=? AND doc='' AND loai IN('viec_moi','nhac_ten')", ai))
    kt('cùng nhóm, đổi A, B, A, B, A, B, tin dùng lại: lần nào người mới cũng có đúng một chuông', keu == [1] * 6 and len(set(tin)) == 2, (keu, tin))
    k.c.close()
