"""Chuông Việc chờ bạn nhận của đội AI: mỗi người nhiều nhất một dòng chưa đọc, đếm đúng những việc còn chờ họ trả lời. Giao ở nv_ai_giao.py, trả lời ở nv_ai_nhan.py.

Khóa của dòng chuông ghi nó đang nói về những lần giao nào: 'ai-giao:12.1,15.3' là việc 12 lần giao 1, việc 15 lần giao 3. Có dấu - ở cuối là số đang về 0, kẹt lại trong ngày thì đếm lại.
Giao thêm thì thay dòng chưa đọc bằng một dòng mới, có kêu. Nhận, từ chối, đổi người, hết kẹt thì sửa tại chỗ, không kêu."""
from . import nv_ai_ca as CA, nv_ai_tin as TN, thong_bao
from .nen import bay_gio, db, ghi, hom_nay, rows

DAU, KE, NHIEU = 'ai-giao:', 5, 200  # việc kể tên trong một chuông; dòng chuông soát mỗi lượt


def _cap(khoa):
    """[(việc, lần giao)] ghi trong khóa."""
    return [tuple(int(i) for i in c.rstrip('-').split('.')[:2]) for c in khoa.removeprefix(DAU).split(',')]


def _viec(d, ids):
    """{mã việc: dòng ai_ca kèm p là phòng có tin của người giữ}, lấy một lượt."""
    ids = sorted(ids)
    return {v['id']: v for v in rows(d.execute(f"SELECT c.*,t.phong_id p FROM ai_ca c LEFT JOIN tc_tin t ON t.id=COALESCE(c.tin_rieng,c.tin) WHERE c.id IN({','.join('?' * len(ids))})", ids))}


def _ten(d):
    return TN.boi(d, 0)._replace(mo=None)  # chuông chỉ người giữ đọc nên nêu đủ tên dự án


def _noi_dung(b, ai, cap, viec):
    """Nội dung dòng chuông cho các lần giao còn chờ người này trả lời. None khi không còn lần nào."""
    con = [viec[i] for i, lan in dict.fromkeys(cap) if (v := viec.get(i)) and v['lan'] == lan and v['nguoi'] == ai and not v['nhan'] and not v['ly'] and (v['tt'] in ('lam', 'soat') or v['tt'] == 'xong' and v['xong'] >= hom_nay())]
    if not con:
        return None
    dem = [v for v in con if v['tt'] != 'xong'] or con  # mọi việc đều vừa hết kẹt: giữ nguyên câu cũ, không để trống
    cuoi, n = dem[-1], len(dem)
    ten = [TN.cau(v, b) for v in dem]
    return {'khoa': DAU + ','.join(f"{v['id']}.{v['lan']}{'' if v in dem else '-'}" for v in con), 'duong': f"chat-nb?p={cuoi['p']}&tin={cuoi['tin_rieng'] or cuoi['tin']}" if cuoi['p'] else 'chat-nb', 'noi': TN.ten_ai(CA.TRUONG[cuoi['doi']]), 'so': n,
            'tieu': f'{n} việc chờ bạn nhận' if n > 1 else f'Việc chờ bạn nhận: {ten[0]}',
            'nd': '. '.join(ten[-KE:]) + (f'. Và {n - KE} việc nữa.' if n > KE else '.') if n > 1 else f"Đo lúc {TN.gio(cuoi['do_luc'])}. {TN.goi_y(cuoi)}"}


def gui(ai, moi):
    """Kêu cho người này về các lần giao mới [(việc, lần)], gộp cả những lần còn nằm trong chuông chưa đọc. Gọi NGOÀI ghi()."""
    d = db()
    cu = rows(d.execute('SELECT id,khoa FROM tb_tin WHERE tai_khoan_id=? AND doc=\'\' AND khoa GLOB ? ORDER BY id', (ai, DAU + '*')))
    cap = [c for c in (c for r in cu for c in _cap(r['khoa'])) if c not in moi] + moi
    if not (o := _noi_dung(_ten(d), ai, cap, _viec(d, {i for i, _ in cap}))):
        return
    khoa = o['khoa']
    if d.execute('SELECT 1 FROM tb_tin WHERE tai_khoan_id=? AND khoa=?', (ai, khoa)).fetchone():  # đã kêu đúng lần giao này, nay phải kêu lại vì họ rời nhóm
        with ghi() as d:
            d.execute('UPDATE tb_tin SET khoa=? WHERE tai_khoan_id=? AND khoa=?', (f'ai-giao-cu:{cap}:{bay_gio()}', ai, khoa))
    if thong_bao.bao('viec_moi', [ai], o['tieu'], o['nd'], o['duong'], 'Mở chat', o['noi'], khoa=khoa, cong=o['so']) and cu:
        with ghi() as d:  # kêu xong mới bỏ dòng cũ: máy tắt giữa chừng thì thừa một dòng, không mất chuông
            d.executemany("DELETE FROM tb_tin WHERE id=? AND doc=''", [(r['id'],) for r in cu])


def soat(ai=0):
    """Dòng chưa đọc mà việc trong đó đã có câu trả lời, đã chuyển người, đã hết kẹt: sửa số và đường mở tại chỗ, không còn việc nào thì coi như đã đọc. ai: chỉ người này."""
    doc = lambda d: rows(d.execute("SELECT id,tai_khoan_id ai,khoa,duong FROM tb_tin WHERE doc='' AND loai='viec_moi' AND khoa GLOB ? AND (?=0 OR tai_khoan_id=?) ORDER BY id DESC LIMIT ?", (DAU + '*', ai, ai, NHIEU)))  # noqa: E731
    if not doc(db()):
        return
    with ghi() as d:
        ds = [r | {'cap': _cap(r['khoa'])} for r in doc(d)]
        viec, b = _viec(d, {i for r in ds for i, _ in r['cap']}), _ten(d)
        for r in ds:
            o = _noi_dung(b, r['ai'], r['cap'], viec)
            if not o:
                d.execute('UPDATE tb_tin SET doc=? WHERE id=?', (bay_gio(), r['id']))
            elif (o['khoa'], o['duong']) != (r['khoa'], r['duong']):
                so = (o['duong'], o['so'], o['tieu'][:200], o['nd'], o['noi'], r['id'])
                if not d.execute('UPDATE OR IGNORE tb_tin SET khoa=?,duong=?,so=?,tieu=?,nd=?,noi=? WHERE id=?', (o['khoa'], *so)).rowcount:  # khóa mới trùng một dòng đã đọc: giữ khóa cũ, số vẫn phải đúng
                    d.execute('UPDATE tb_tin SET duong=?,so=?,tieu=?,nd=?,noi=? WHERE id=?', so)
