"""Lưới an toàn đợt 1 (YC-116): các đường ghi của Trung tâm mà đo lúc chạy kiểm thì chưa lần nào thành công, chỉ mới thử lượt bị từ chối.
/tt/api/ns/luong/muc-bo, /tt/api/tc/nhom/truong, /tt/api/tc/tuy, /tt/api/suc-khoe/cache. Dữ liệu bịa, dự án giả.
Chạy: python -X utf8 -B trung_tam/kiem/luoi_ghi_kiem.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_du_an import DU_AN, May360  # noqa: E402

T = '/tt/api/'


def cau(r, *ma):
    """Từ chối đúng mã và có câu cho người dùng."""
    return r[0] in ma and isinstance(r[1], dict) and isinstance(r[1].get('loi'), str) and len(r[1]['loi']) > 3


with May360(0) as m:
    kt, v = m.kt, m.nv
    chu, hr, gd, tn, a, b, c = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c'))
    khach = type(a)(m.cong)
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, hr=hr, a=a, b=b, c=c).items()}

    # ---------- Bỏ một mức lương ----------
    L = T + 'ns/luong/'

    def dat(nv, tu, luong, ai=hr):
        s, r = ai.post(L + 'muc', {'nv': v[nv], 'tu': tu, 'luong': luong, 'pc': [], 'bh': True, 'luong_bh': 0, 'npt': 0, 'thue': 'luy_tien'})
        assert s == 200, r
        return r['id']

    def cac_muc(nv):
        with m.db() as d:
            return [(r['tu'], r['luong']) for r in d.execute('SELECT tu,luong FROM muc_luong WHERE nv_id=? AND bo=0 ORDER BY tu', (v[nv],))]

    cu, nham, cua_b, cua_hr = dat('a', '2026-01-01', 10_000_000), dat('a', '2026-12-01', 99_000_000), dat('b', '2026-01-01', 8_000_000), dat('hr', '2026-01-01', 9_000_000, chu)
    bo = lambda u, i, nv='a': u.post(L + 'muc-bo', {'id': i, 'nv': v[nv]})  # noqa: E731
    kt('mức lương: chỉ Nhân sự và Chủ bỏ được', [bo(u, nham)[0] for u in (khach, a, tn, gd)] == [401, 403, 403, 403])
    kt('mức lương: không tự bỏ mức của chính mình', cau(bo(hr, cua_hr, 'hr'), 403))
    kt('mức lương: mã của người khác, mã lạ thì không bỏ', cau(bo(hr, cua_b), 404) and cau(bo(hr, 99999), 404) and all(cau(bo(hr, i), 400) for i in (None, 'x', [], {})))
    kt('mức lương: bị từ chối thì không mất mức nào', cac_muc('a') == [('2026-01-01', 10_000_000), ('2026-12-01', 99_000_000)] and len(cac_muc('b')) == len(cac_muc('hr')) == 1, cac_muc('a'))
    kt('mức lương: bỏ mức nhập nhầm thì mức cũ dùng lại', bo(hr, nham)[0] == 200 and cac_muc('a') == [('2026-01-01', 10_000_000)], cac_muc('a'))
    kt('mức lương: bỏ lần nữa thì báo không còn', cau(bo(hr, nham), 404))
    kt('mức lương: nhật ký có tên và ngày, không có số tiền', [r[0] for r in m.crm("SELECT chi_tiet FROM nhat_ky WHERE viec='Bỏ mức lương'")] == ['Người a, mức áp dụng từ 01/12/2026'])
    with m.db() as d:
        d.execute("INSERT INTO luong_chot(thang,du_lieu,boi,luc) VALUES('2026-11','{}',1,'2026-12-05T08:00:00')")
    r = bo(hr, cu)
    kt('mức lương: đã dùng cho tháng chốt thì giữ lại', cau(r, 400) and '11/2026' in r[1]['loi'] and len(cac_muc('a')) == 1, r)

    # ---------- Phong, bỏ trưởng nhóm chat ----------
    C = T + 'tc/'
    G = a.post(C + 'nhom', {'ten': 'Nhóm lưới', 'nguoi': [I['b']]})[1]['phong']['id']
    ph = lambda u: next((p for p in u.get(C + 'phong')[1]['ds'] if p['id'] == G), None)  # noqa: E731
    phong = lambda u, ai, co, g=G: u.post(C + 'nhom/truong', {'id': g, 'nguoi': I[ai], 'co': co})  # noqa: E731
    la_truong = lambda: {r[0] for r in m.crm('SELECT tk_id FROM tc_tv WHERE phong_id=? AND truong=1', G)}  # noqa: E731
    kt('trưởng nhóm: thành viên thường 403, người ngoài 404, chưa đăng nhập 401', cau(phong(b, 'b', True), 403) and cau(phong(c, 'c', True), 404) and phong(khach, 'b', True)[0] == 401)
    kt('trưởng nhóm: người ngoài nhóm, giá trị lạ', cau(phong(a, 'c', True), 400) and all(cau(phong(a, 'b', k), 400) for k in (None, 1, 'true')) and la_truong() == {I['a']}, la_truong())
    kt('trưởng nhóm: phong được, người đó đổi tên nhóm được ngay', phong(a, 'b', True)[0] == 200 and la_truong() == {I['a'], I['b']} and b.post(C + 'nhom/sua', {'id': G, 'ten': 'B đặt tên'})[0] == 200)
    kt('trưởng nhóm: bỏ quyền thì hết sửa được', phong(b, 'a', False)[0] == 200 and la_truong() == {I['b']} and cau(a.post(C + 'nhom/sua', {'id': G, 'ten': 'A đặt lại'}), 403))
    kt('trưởng nhóm: người cuối cùng không bỏ được', cau(phong(b, 'b', False), 400) and la_truong() == {I['b']})

    # ---------- Tắt báo, ghim cuộc trò chuyện ----------
    tuy = lambda u, **k: u.post(C + 'tuy', {'id': G, **k})  # noqa: E731
    cua = lambda ai: m.crm('SELECT tat,ghim FROM tc_tv WHERE phong_id=? AND tk_id=?', G, I[ai])[0]  # noqa: E731
    kt('tắt báo, ghim: người ngoài 404, không chọn gì hoặc sai kiểu thì 400', cau(tuy(c, tat=True), 404) and cau(tuy(a), 400) and cau(tuy(a, tat=1, ghim='x'), 400) and tuple(cua('a')) == (0, 0))
    kt('tắt báo chỉ đổi của mình', tuy(a, tat=True)[0] == 200 and tuple(cua('a')) == (1, 0) and tuple(cua('b')) == (0, 0), (tuple(cua('a')), tuple(cua('b'))))
    kt('ghim không làm mất tắt báo, trả lại đúng cuộc trò chuyện', tuy(a, ghim=True)[1]['phong']['id'] == G and tuple(cua('a')) == (1, 1))
    kt('bật báo và bỏ ghim cùng lúc', tuy(a, tat=False, ghim=False)[0] == 200 and tuple(cua('a')) == (0, 0))

    # ---------- Làm mới bộ nhớ đệm ----------
    S = T + 'suc-khoe/cache'
    truoc = m.crm('SELECT COUNT(*) FROM tai_khoan')
    kt('làm mới bộ nhớ: chỉ Chủ hệ thống', khach.post(S)[0] == 401 and all(cau(u.post(S), 403) for u in (a, tn, hr, gd)))
    s, r = chu.post(S)
    kt('làm mới bộ nhớ: đủ Trung tâm và mọi dự án, chỗ hỏng thì nói rõ', s == 200 and r['xong'] + len(r['hong']) == 1 + len(DU_AN) and all(isinstance(i, str) and i for i in r['hong']), r)
    kt('làm mới bộ nhớ: không đụng dữ liệu, vẫn dùng tiếp được', m.crm('SELECT COUNT(*) FROM tai_khoan') == truoc and a.get(T + 'toi')[0] == 200)
