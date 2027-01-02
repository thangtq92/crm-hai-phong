"""Nhân sự AI nhắn trong nhóm chat: nhận việc, nhờ duyệt, trả lại, báo vướng, tổng kết cuối ngày. Lời nhắn chỉ dựng từ sổ việc (nv_ai.py), không gọi AI nên không tốn tiền, và không nói điều chưa xảy ra.

Mỗi việc một chủ đề: tin đầu là lời giao việc, các bước sau trả lời trong chủ đề đó và hiện ở dòng chính của nhóm. Một ngày tối đa TRAN tin ở dòng chính, quá thì chỉ nằm trong chủ đề.
Nhóm: Chủ hệ thống chọn ở màn Báo cáo đội AI. Lần đầu máy tự lập nhóm và chào mọi người, xem nv_ai_nhom.py. Ai mời agent ra khỏi nhóm thì máy không tự thêm lại."""
import datetime as dt
import logging
import re
import threading
import time

from . import goi_thue, nen
from .nen import Loi, bay_gio, ghi, hom_nay, one, route, rows, so_nguyen

KHOA = 'ai_nhom'
TRAN, NHIP = 60, 120
TONG_KET = '17:30'
BO = {60: None, 62: None}  # dấu < >, để không thành mã nhắc tên
_SO = re.compile(r'(?<!\d)(?:\+?84|0)(?:[ .-]?\d){8,10}(?!\d)')


def sach(s, dai):
    """Chữ đội báo về, đem vào nhóm đông người: bỏ mã nhắc tên, che số điện thoại."""
    s = _SO.sub('[số điện thoại]', ' '.join(str(s or '').translate(BO).split()))
    return s if len(s) <= dai else s[:dai - 1].rstrip() + '…'


def tai_khoan(d=None, doi='cn'):
    """{mã agent: mã tài khoản} của đội Phòng Công nghệ. doi=None: mọi agent của bốn đội."""
    from .nv_ai import TEN
    return {r[0]: r[1] for r in (d or nen.db()).execute("SELECT ai,id FROM tai_khoan WHERE ai<>''") if doi is None or r[0] in TEN}


def ten_agent(ma):
    from .nv_ai import TEN
    return TEN.get(ma, ma)


def con_lai(d, pid):
    """Hôm nay đội AI còn được nhắn mấy tin ở dòng chính của nhóm này."""
    return TRAN - d.execute("SELECT COUNT(*) FROM tc_tin t JOIN tai_khoan k ON k.id=t.tk_id AND k.ai<>'' WHERE t.phong_id=? AND t.kieu='tin' AND t.luc>=? AND (t.goc_id IS NULL OR t.ca_nhom=1)", (pid, hom_nay())).fetchone()[0]


def _nhom(d):
    """Nhóm đang nhận tin: chưa đóng, và Leader dự án AI còn ở trong."""
    r = d.execute("""SELECT p.id FROM rieng r JOIN tc_phong p ON p.id=CAST(r.gia_tri AS INTEGER) AND p.kieu='nhom' AND p.an=0 JOIN tc_tv v ON v.phong_id=p.id AND v.ra=''
        JOIN tai_khoan k ON k.id=v.tk_id AND k.ai='truong' WHERE r.khoa=?""", (KHOA,)).fetchone()
    return r and r[0]


# ---------- Lời nhắn ----------
def goi_ten(d, pid):
    """{mã agent: mã nhắc tên}. Agent đã bị mời ra khỏi nhóm thì chỉ ghi tên."""
    from . import trao_doi as T
    tk, trong = tai_khoan(d, None), set(T.nguoi_trong(pid, d))
    ten = T.ten_nguoi(list(tk.values()))
    return {m: f'<@{i}>' if i in trong else ten[i] for m, i in tk.items()}


def nguoi_noi(d, pid):
    """Ai gửi tin sáng và tổng kết: Điều phối, đã bị mời ra thì Leader dự án (_nhom đã chắc là còn trong nhóm)."""
    from . import trao_doi as T
    tk = tai_khoan(d)
    return tk['dieu-phoi'] if tk['dieu-phoi'] in T.nguoi_trong(pid, d) else tk['truong']


def _loi(s, ten):
    """(người nói, câu). ten: {mã agent: mã nhắc tên}."""
    v, k, ghi_ = s['viec'], s['kieu'], s['viec']['ghi']
    viec = f"{v['yc']}: {v['ten']}" if v['yc'] and v['yc'].lower() not in v['ten'].lower() else v['ten']
    kem = f' {ghi_}.' if ghi_ else ''
    if k == 'nhan':
        return ('truong', f'Tôi làm: {viec}') if v['ma'] == 'truong' else ('truong', f"{ten[v['ma']]} nhận việc này nhé: {viec}")
    if k == 'nop':
        return v['ma'], f"Xong: {viec}.{kem} {ten[v['duyet']]} duyệt giúp tôi."
    if k == 'xong':
        return v['ma'], f'Xong: {viec}.{kem}'
    if k == 'vuong':
        return v['ma'], f"Tôi đang vướng: {viec}.{kem} {ten['truong' if v['ma'].startswith('pho-') else 'pho-xay-dung']} gỡ giúp tôi." if v['ma'] != 'truong' else f'Tôi đang vướng: {viec}.{kem}'
    if k == 'lai':
        return v['ma'], f'Tôi làm tiếp: {viec}'
    return v['ma'], ''


def nhan(d, su):
    """Nhắn các việc vừa đổi, gọi trong giao dịch đang mở. Trả những người cần đánh thức."""
    from . import trao_doi as T
    pid = su and _nhom(d)
    if not pid:
        return []
    tk, trong, ten = tai_khoan(d), set(T.nguoi_trong(pid, d)), goi_ten(d, pid)
    con = con_lai(d, pid)

    def noi(ma, nd, goc=None):
        nonlocal con
        if tk[ma] not in trong:  # đã bị mời ra khỏi nhóm thì thôi nhắn
            return 0
        con -= 1
        return T.ghi_tin(d, pid, tk[ma], nd[:1500], goc=goc, ca_nhom=bool(goc) and con >= 0)[0]
    n = 0
    for s in su:
        v = s['viec']
        if s['kieu'] in ('dat', 'tra'):
            for c in s['cho']:
                kem = f" {v['ghi']}." if v['ghi'] else ''
                goi = f" Đã trả lại {c['vong']} lần, {ten['truong']} xem giúp." if s['kieu'] == 'tra' and c['vong'] >= 3 and v['ma'] != 'truong' else ''
                noi(v['ma'], f"{ten[c['ma']]} đạt: {c['ten']}.{kem}" if s['kieu'] == 'dat' else f"{ten[c['ma']]} chưa đạt: {c['ten']}.{kem} Sửa rồi gửi lại tôi.{goi}", c['tin'])
                n += 1
            continue
        if not v['tin'] and con <= 0 and s['kieu'] != 'vuong':  # hôm nay đã nhắn nhiều: chỉ mở chủ đề mới cho việc đang vướng
            continue
        ai, nd = _loi(s, ten)
        tid = noi(ai, nd, v['tin'])
        n += 1
        if tid and not v['tin']:
            d.execute('UPDATE ai_viec SET tin=? WHERE id=?', (tid, v['id']))
    return list(trong) if n else []


def danh_thuc(ai):
    if ai:
        from . import trao_doi as T
        T.danh_thuc(ai)


# ---------- Vào nhóm ----------
def vao(d, pid):
    """Thêm đủ agent vào nhóm. Trả số agent vừa vào."""
    from . import nv_ai, nv_ai_nhom, trao_doi as T, trao_doi_phong as TP
    nv_ai.them_tk(d)
    tk, trong = tai_khoan(d), T.nguoi_trong(pid, d)
    ai = [i for i in tk.values() if i not in trong]
    if len(trong) + len(ai) > TP.DONG:
        raise Loi(f'Nhóm tối đa {TP.DONG} người, không đủ chỗ cho đội AI')
    d.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (KHOA, str(pid)))
    nv_ai_nhom.ghi_chao(d, pid)
    if ai:
        TP._them(d, pid, ai)
        T.ghi_tin(d, pid, tk['truong'], f'đã vào nhóm cùng {len(tk) - 1} nhân sự AI', 'dong')
    return len(ai)


# ---------- Tổng kết cuối ngày ----------
def mot_lan(d, khoa, nay):
    """Đúng một lần cho mỗi ngày, kể cả khi hai lượt chạy sát nhau. Gọi trong ghi()."""
    return d.execute('INSERT INTO rieng VALUES(?,?) ON CONFLICT(khoa) DO UPDATE SET gia_tri=excluded.gia_tri WHERE gia_tri<excluded.gia_tri', (khoa, nay)).rowcount


def tong_ket():
    """Một tin mỗi ngày có việc, do Điều phối gửi: ai xong mấy việc, còn chờ ai duyệt, ai đang vướng, chỗ kẹt nào đã có người nhận, chưa ai nhận, đã hết."""
    d, nay = nen.db(), hom_nay()
    if bay_gio()[11:16] < TONG_KET or not (pid := _nhom(d)):
        return
    from . import nv_ai_diem as DV, trao_doi as T
    with ghi() as d:
        if not mot_lan(d, 'ai_tong_ket', nay):
            return
        ten = goi_ten(d, pid)
        dem = lambda dk, *a: rows(d.execute(f'SELECT ma,duyet,COUNT(*) n FROM ai_viec WHERE {dk}', a))  # noqa: E731
        xong, cho, vuong = dem('xong>=? GROUP BY ma ORDER BY n DESC,ma', nay), dem("tt='duyet' GROUP BY duyet ORDER BY n DESC"), dem("tt IN('vuong','tra') GROUP BY ma ORDER BY n DESC")
        ke = lambda ds, o: ', '.join(f"{ten[r[o]]} {r['n']}" for r in ds)  # noqa: E731
        dong = [f'Đã xong {sum(r["n"] for r in xong)} việc: {ke(xong, "ma")}'] if xong else []
        dong += [f'Đang chờ duyệt: {ke(cho, "duyet")}'] if cho else []
        dong += [f'Đang vướng hoặc phải sửa lại: {ke(vuong, "ma")}'] if vuong else []
        dong += DV.ke(*DV.tinh_trang(d, 'cn', pid))
        if dong:
            T.ghi_tin(d, pid, nguoi_noi(d, pid), f'Tổng kết ngày {nay[8:10]}/{nay[5:7]}\n' + '\n'.join(dong))
    if dong:
        T.danh_thuc(T.nguoi_trong(pid))


def _vong():
    from . import nv_ai_diem as DV, nv_ai_giao as GV, nv_ai_nghe as NG, nv_ai_nhom as N, nv_ai_noi as NOI, nv_ai_phong as PH, yc_tro_ly as TL
    while True:
        for lam in (N.lap_nhom, PH.bao_cach_goi, N.chao_moi, N.dau_ngay, tong_ket, NG.theo_doi, TL.mot_luot, NOI.don, NOI.bao_bat, PH.vong, GV.vong):
            try:
                if lam not in (N.dau_ngay, tong_ket) or not DV.ngay_nghi():  # Chủ nhật, ngày lễ không nhắn
                    lam()
            except Exception:
                logging.exception('Đội AI: chưa nhắn được vào nhóm (%s)', lam.__name__)
        time.sleep(NHIP)


def chay():
    threading.Thread(target=_vong, daemon=True, name='doi-ai').start()


# ---------- Đặt nhóm ----------
def _quyen(x):
    from .pl_dau_vao import _quyen
    _quyen(x)


def xem_nhom(x):
    """{id, ten} nhóm đang nhận tin, chon: các nhóm chung mà người này đang làm trưởng."""
    d = nen.db()
    pid = _nhom(d)
    return {'dang': one(d.execute('SELECT id,ten FROM tc_phong WHERE id=?', (pid,))) if pid else None,
            'chon': rows(d.execute("SELECT p.id,p.ten FROM tc_phong p JOIN tc_tv v ON v.phong_id=p.id AND v.tk_id=? AND v.ra='' AND v.truong=1 WHERE p.kieu='nhom' AND p.an=0 AND p.da='' ORDER BY p.ten", (x.user['id'],)))}


def _roi(d, pid):
    from . import trao_doi as T
    T.ghi_tin(d, pid, tai_khoan(d)['truong'], 'và các nhân sự AI đã rời nhóm', 'dong')
    d.execute("UPDATE tc_tv SET ra=?,truong=0,stt=? WHERE phong_id=? AND ra='' AND tk_id IN(SELECT id FROM tai_khoan WHERE ai<>'')", (bay_gio(), T.stt(d), pid))


def _tat(d):
    d.execute("INSERT OR REPLACE INTO rieng VALUES(?,'0')", (KHOA,))


@route('POST', '/tt/api/doi-ai/nhom', vai=('chu',))
def dat_nhom(x):
    """{id: mã nhóm, 0 là thôi nhắn}. Chỉ chọn được nhóm chung mình đang làm trưởng. Đổi nhóm thì đội rời nhóm cũ."""
    from . import trao_doi as T
    _quyen(x)
    if goi_thue.LA_KHACH:
        raise Loi('Không có chức năng này', 404)
    pid = so_nguyen(x.body['id'], 'Nhóm') if x.body.get('id') else 0
    if pid and pid not in {r['id'] for r in xem_nhom(x)['chon']}:
        raise Loi('Chỉ chọn được nhóm chung mà bạn đang là trưởng nhóm', 403)
    with ghi() as d:
        cu = _nhom(d)
        can = set(T.nguoi_trong(cu, d)) if cu else set()
        if cu and cu != pid:
            _roi(d, cu)
        if pid:
            vao(d, pid)
            can |= set(T.nguoi_trong(pid, d))
        else:
            _tat(d)
        nen.nhat_ky(x.user['id'], 'Đội AI', 'Đổi nhóm chat của đội' if pid else 'Tắt nhắn vào nhóm')
    T.danh_thuc(can)
    return xem_nhom(x)
