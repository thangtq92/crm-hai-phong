"""Phần soi và soát của Kiểm soát lỗi ban đêm (kiem_dem.py). Chỉ đọc: Sổ lỗi, số đo Sức khỏe, cảnh báo đang mở, và hỏi thử dự án có trả lời không.

thu(): vấn đề của một dự án, kèm bằng chứng là số đo. xet(): năm điều Leader dự án phải soát, máy trả lời từng điều bằng số chứ không đọc hiểu mã.
Thiếu bằng chứng thì theo dõi tiếp, không đưa lên chủ dự án."""
import re
import time

from . import du_an, nen, on_dinh, on_dinh_goc as G, on_dinh_pa as PA, so_loi, suc_khoe
from .nen import Loi, lui_ngay

HOI, CHAM_MS = 5, 1000  # hỏi thử mỗi dự án mấy lần; trả lời lâu hơn chừng này là chậm
IT_LUOT, HONG_IT, HONG_PT, P95 = 30, 3, 2, 3000  # đường ít lượt quá thì chưa kết luận chậm; số lượt hỏng, phần trăm hỏng, p95 (ms) bắt đầu tính
NGAY_LOI, LAP = 7, 2  # lỗi gặp trong mấy ngày qua; cảnh báo đã đóng phải lặp từ mấy lần
BAO_MAT = ('mk',)  # số lượt sai mật khẩu đã có màn riêng, không phải lỗi phần mềm


def phuong_an(loai):
    return PA.cua(loai)


def cua_du_an(khoa, cac_ma):
    """Khóa cảnh báo 'sao-an-cung' thuộc an-cung. Không mang mã dự án nào thì là của Trung tâm."""
    sau = khoa.partition('-')[2]
    return next((m for m in sorted(cac_ma, key=len, reverse=True) if sau == m or sau.startswith(m + '-')), 'trung-tam')


def _v(khoa, loai, muc, tieu, bang, cho=None, chac=True, thoang=False, luc='', goi=''):
    """chac: số đo đủ để kết luận. thoang: có thể chỉ là mạng của người dùng chập chờn. luc: bằng chứng không cũ hơn lúc này, trống là không rõ. goi: gói giao diện của trang báo lỗi, chỉ ở Trung tâm."""
    return dict(khoa=khoa, loai=loai, muc=muc, tieu=tieu[:200], bang=[b[:300] for b in bang if b], cho=cho or {}, chac=chac, thoang=thoang, luc=luc, goi=goi)


def _so_loi(s, kho, ma):
    ra = []
    for r in so_loi.ds_loi(s, 'mo', ma, lui_ngay(NGAY_LOI)):
        cho = next((G.cho_ma(kho, ma, k[1]) | {'duong': k[1]} for k in kho['do'] if k[1].split(' ')[1] in r['noi'].split()), {})
        cho = {k: v for k, v in cho.items() if k != 'yeu'} or ({'vet': r['dau'][0]} if r['dau'] else {})
        tai = r['tt'] == 'tai_phat'
        ra.append(_v(f"su_co-{r['id']}", 'su_co', 'nguy' if tai or r['muc'] == 'loi' and r['nguoi'] >= 3 else 'canh', f"Lỗi {r['loai']} ở {r['noi'] or 'chưa rõ chỗ'}",
                     [f"Sổ lỗi số {r['id']}: {G.so(r['lan'])} lần{', %d người gặp' % r['nguoi'] if r['nguoi'] else ''}, gần nhất {r['cuoi'][11:16]} ngày {r['cuoi'][8:10]}/{r['cuoi'][5:7]}", r['loi'], f"Đã sửa ở bản {r['sua_ban'] or 'trước'} mà gặp lại" if tai else ''],
                     cho, chac=tai or r['lan'] >= 2 or r['nguoi'] >= 2, thoang=not tai and r['nguon'] == 'trinh-duyet' and r['lan'] < so_loi.NHIEU and (r['loai'] in so_loi.MANG or bool(so_loi._MANG.search(r['loi']))), luc=r['cuoi'], goi=r['kem'].get('goi', '') if ma == 'trung-tam' else ''))
    return ra


def _duong(c, kho, ma):
    """Đường API hỏng nhiều hoặc chậm trong 24 giờ qua."""
    ra = []
    for r in suc_khoe._toc(c, lui_ngay(1)[:13])['duong']:
        if r['ma'] != ma or 'Tệp giao diện' in r['duong']:
            continue
        cho = {k: v for k, v in G.cho_ma(kho, ma, r['duong']).items() if k != 'yeu'} | {'duong': r['duong']}
        pt = 100 * r['hong'] / r['lan']
        if r['hong'] >= HONG_IT and pt >= HONG_PT:
            ra.append(_v(f"hong_duong-{ma}-{r['duong']}", 'loi', 'nguy' if pt >= 10 else 'canh', f"{r['duong']} trả lỗi máy chủ", [f"{G.so(r['hong'])} trong {G.so(r['lan'])} lượt bị hỏng trong 24 giờ ({pt:.0f}%)"], cho, luc=lui_ngay(1)[:13]))
        elif r['lan'] >= IT_LUOT and (r['p95'] or 0) >= P95:
            ra.append(_v(f"cham_duong-{ma}-{r['duong']}", 'cpu', 'canh', f"{r['duong']} mở chậm", [f"5% lượt chậm nhất từ {G.giay(r['p95'])}, lâu nhất {G.giay(r['lau'])}, trong {G.so(r['lan'])} lượt 24 giờ qua"], cho, luc=lui_ngay(1)[:13]))
    return ra


def _canh_bao(c, cac_ma, ma):
    """Cảnh báo đang mở, hoặc đã đóng mà lặp lại trong bảy ngày."""
    ra = []
    for r in c.execute("SELECT khoa,muc,tieu,ct,mo,dong,COUNT(*) lan,MIN(dong) con FROM canh_bao WHERE dong='' OR mo>=? GROUP BY khoa HAVING con='' OR lan>=? ORDER BY khoa", (lui_ngay(NGAY_LOI), LAP)).fetchall():
        loai = r['khoa'].split('-')[0]
        if loai in BAO_MAT or cua_du_an(r['khoa'], cac_ma) != ma:
            continue
        ra.append(_v(f"canh_bao-{r['khoa']}", loai, r['muc'], r['tieu'], [r['ct'], 'Đang diễn ra' if r['con'] == '' else 'Hiện đã đóng', f"{r['lan']} lần trong {NGAY_LOI} ngày"]))
    return ra


def _song(ma, ten):
    if ma == 'trung-tam':
        return []  # Trung tâm đang chạy chính phần soi này; web dừng đã có cảnh báo riêng
    cham, hong, ly = [], 0, ''
    for i in range(HOI):
        if i:
            nen.nghi(1)
        bd = time.monotonic()
        try:
            du_an.goi(ma, 'GET', '/noi-bo/song', cho=5)
            cham.append((time.monotonic() - bd) * 1000)
        except Loi as e:
            hong, ly = hong + 1, e.msg
    if hong >= 2:
        return [_v(f'song-{ma}', 'tat', 'nguy', f'{ten} không trả lời', [f'Hỏi {HOI} lần thì {hong} lần không được', ly])]
    lau = sorted(cham)[len(cham) // 2]
    return [_v(f'song_cham-{ma}', 'cpu', 'canh', f'{ten} trả lời chậm dù là ban đêm', [f'Hỏi {HOI} lần, thường mất {G.giay(lau)}'])] if lau >= CHAM_MS else []


def thu(ma, ten):
    """Mọi vấn đề đang thấy của một dự án."""
    cac = {'trung-tam': 'Trung tâm', **{d['ma']: d['ten'] for d in du_an.danh_sach()}}
    ra = _song(ma, ten)
    c = suc_khoe.mo()
    try:
        kho, s = on_dinh._kho(c, cac), so_loi.mo()
        try:
            ra += _so_loi(s, kho, ma)
        finally:
            s.close()
        for v in _duong(c, kho, ma):  # cùng một đường mà Sổ lỗi đã có thì là một vấn đề, chỉ thêm bằng chứng
            cu = next((r for r in ra if r['loai'] == 'su_co' and r['cho'].get('duong') == v['cho']['duong'] and v['loai'] == 'loi'), None)
            if cu:
                cu['bang'] += v['bang']
            else:
                ra.append(v)
        return ra + _canh_bao(c, cac, ma)
    finally:
        c.close()


def _co(cau, hoi):
    """Câu việc có nhắc đúng cụm này, không phải một đường khác dài hơn."""
    return re.search(r'(?<![\w/])' + re.escape(cau) + r'(?![\w/#-])', hoi)


def trung(v, mo):
    """Mã việc chưa xong đã nhắc tới đúng đường, đúng số Sổ lỗi hay đúng tiêu đề này, '' là chưa có."""
    from . import yc_duyet as Y
    dau = [v['cho'].get('duong')] if v['cho'].get('duong') else []
    if v['khoa'].startswith('su_co-'):
        dau.append(f"Sổ lỗi số {v['khoa'][6:]}")
    return next((Y.ma(r['id']) for r in mo if any(_co(t, r['hoi']) for t in (*dau, v['tieu']))), '')


def xet(v, mo):
    """(ngăn, [{ten, dat, ct}], lý do) cho vấn đề còn thấy ở lượt hai. mo: việc chưa xong ở Duyệt việc. Bốn điều đầu bắt buộc; chưa rõ chỗ sửa thì vẫn đưa lên nhưng nói rõ."""
    co, ro = trung(v, mo), bool(v['cho'])
    soat = [dict(ten='Có số đo chứng minh', dat=v['chac'], ct=v['bang'][0] if v['chac'] else 'Mới gặp một lần, một người'),
            dict(ten='Đo lại lần hai vẫn còn', dat=True, ct='Hai lượt trong đêm đều thấy'),
            dict(ten='Không phải mạng chập chờn', dat=not v['thoang'], ct='Có thể do mạng của người dùng' if v['thoang'] else 'Không thuộc loại lỗi mạng nhất thời'),
            dict(ten='Không trùng việc đang có', dat=not co, ct=f'Đã nằm trong {co}' if co else 'Đã so với mọi việc chưa xong'),
            dict(ten='Biết chỗ cần sửa', dat=ro, ct=v['cho'].get('tep') or v['cho'].get('duong') or v['cho'].get('vet') or 'Chưa rõ, người nhận việc phải tìm trước')]
    truot = next((r for r in soat[:4] if not r['dat']), None)
    return ('theo_doi', soat, f"{truot['ten']}: chưa đạt. {truot['ct']}") if truot else ('chu', soat, '')
