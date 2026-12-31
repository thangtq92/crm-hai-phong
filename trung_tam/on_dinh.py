"""Báo cáo ổn định, thẻ của Sức khỏe hệ thống: mỗi vụ việc có hiện trạng, nguyên nhân, yếu tố làm nặng thêm và phương án; cảnh báo sớm; phương án chuẩn bị sẵn; đã sẵn sàng tới đâu.
Chỉ đọc số đã đo ở Sức khỏe, Sổ lỗi, Lịch sử Golive, Cấu trúc mã. Không tự sửa mã, không tự chạy phương án: chủ hệ thống bấm đưa vào Duyệt việc thì mới có người làm.
Tìm nguyên nhân ở on_dinh_goc.py, chữ của phương án ở on_dinh_pa.py."""
import datetime as dt
import json
import os
import threading
import time

from . import cai_tien, cau_truc, du_an, giam_sat, goi_thue, len_ban, nen, on_dinh_goc as G, on_dinh_pa as PA, so_loi, so_yeu_cau, soi_tien_trinh, suc_khoe, yc_duyet as Y
from .nen import Loi, bay_gio, lui_ngay, route, rows

NGAY, NHIEU, GIU = 7, 12, 20  # xem mấy ngày; tối đa mấy vụ; giây nhớ kết quả
BAC = {'nguy': 0, 'canh': 1, 'tot': 2}
_nho, _khoa = {}, threading.Lock()


def _loai(khoa):
    """'ram_tang-msmile' -> 'ram_tang'"""
    return khoa.split('-')[0]


def _kho(c, ten):
    d, _ = cau_truc.doc()
    may = c.execute('SELECT * FROM may ORDER BY luc DESC LIMIT 1').fetchone()
    them = json.loads(may['them']) if may else {}
    return dict(ten=ten, ban=G.cac_ban(), d=d, do=G.ban_do(d), nguong=giam_sat.nguong(), may=may, them=them, nhan=them.get('nhan'), nang=giam_sat.doc(c, 'dung_luong')[1].get('noi'))


def _vu(c, s, kho, khoa, loai, muc, tieu, ct, tu, den, **k):
    """Một vụ việc đủ bốn phần. den trống là đang diễn ra."""
    a, b = G.gio(tu), G.gio(den or bay_gio())
    return dict(khoa=khoa, loai=loai, muc=muc, tieu=tieu, ct=ct, tu=tu, den=den, goc=G.tim(c, s, kho, loai, a, b), nang=G.them_nang(c, kho, loai, a, b), pa=PA.cua(loai), **k)


def cac_vu(c, s, kho):
    """Vụ việc bảy ngày qua: cảnh báo, lần web dừng, lỗi nhiều người gặp. Đang diễn ra đứng trước."""
    tu, ra = lui_ngay(NGAY), []
    cb = [dict(r) for r in c.execute("SELECT * FROM canh_bao WHERE dong='' OR mo>=? ORDER BY dong<>'',muc='nguy' DESC,mo DESC LIMIT ?", (tu, NHIEU))]
    for r in cb:
        lai = c.execute('SELECT COUNT(*) FROM canh_bao WHERE khoa=? AND mo>=?', (r['khoa'], tu)).fetchone()[0]
        ra.append(_vu(c, s, kho, r['khoa'], _loai(r['khoa']), r['muc'], r['tieu'], r['ct'], r['mo'], r['dong'], lai=lai, nhan=r['nhan'], ghi=r['ghi']))
    for r in c.execute('SELECT * FROM sap WHERE den>=? ORDER BY tu DESC LIMIT 5', (tu,)).fetchall():
        if not any(_loai(v['khoa']) in ('web', 'tat') and v['mo'] <= r['den'] and (v['dong'] or '9') >= r['tu'] for v in cb):
            phut = max(1, round((G.gio(r['den']) - G.gio(r['tu'])).total_seconds() / 60))
            ra.append(_vu(c, s, kho, 'sap-' + r['tu'], 'sap', 'canh', f'Web dừng {phut} phút', r['vi'], r['tu'], r['den']))
    for r in s.execute("""SELECT id,ma,loai,noi,lan,tt,ban,sua_ban,dau_tien,cuoi,(SELECT COUNT(*) FROM su_co_nguoi n WHERE n.su_co_id=su_co.id) nguoi FROM su_co
                          WHERE tt IN('moi','tai_phat') AND muc='loi' AND cuoi>=? ORDER BY tt='tai_phat' DESC,nguoi DESC,lan DESC LIMIT 5""", (tu,)).fetchall():
        cho = next((G.cho_ma(kho, r['ma'], k[1]) | {'duong': k[1], 'ma': r['ma']} for k in kho['do'] if k[1].split(' ')[1] in r['noi'].split()), {})
        goc = [dict(chac='ngo', chu=f"Lỗi {r['loai']} ở {r['noi'][:100]}, lần gần nhất ở bản {r['ban'] or 'chưa rõ'}", su_co=r['id'], **cho)]
        nang = [f"Đã sửa ở bản {r['sua_ban'] or 'trước'} mà gặp lại: lần sửa đó chưa chạm tới gốc"] if r['tt'] == 'tai_phat' else []
        nang += [f"{r['nguoi']} người đã gặp"] if r['nguoi'] > 1 else []
        ra.append(dict(khoa=f"su_co-{r['id']}", loai='su_co', muc='nguy' if r['tt'] == 'tai_phat' else 'canh', tieu=f"Lỗi {r['loai']} ở {kho['ten'].get(r['ma'], r['ma'])}, {G.so(r['lan'])} lần", ct='', tu=r['dau_tien'], den='', goc=goc, nang=nang, pa=PA.cua('loi')))
    return sorted(ra, key=lambda v: (bool(v['den']), BAC[v['muc']]))[:NHIEU]


def som(c, kho):
    """Cảnh báo sớm: chưa thành sự cố nhưng đang đi về phía đó. [{loai, muc, tieu, ct, cho?}]"""
    ra, ng = [], kho['nguong']

    def them(loai, muc, tieu, ct, **k):
        ra.append(dict(loai=loai, muc=muc, tieu=tieu, ct=ct, pa=PA.cua(loai), **k))
    for r in G.goi_don(c, dt.datetime.now()):
        them('lap', 'nguy' if r['lan'] >= 4 * G.LAP_GAP * r['thuong'] else 'canh', f"{r['duong']} ({kho['ten'].get(r['ma'], r['ma'])}) bị gọi dồn", f"{G.so(r['lan'])} lượt trong giờ {r['gio'][11:13]}h ngày {r['gio'][8:10]}/{r['gio'][5:7]}, giờ khác thường {G.so(r['thuong'])} lượt",
             cho=G.cho_ma(kho, r['ma'], r['duong']))
    n = G.day_o(c, ng['dia'][1])
    if n is not None and n <= 60:
        them('dia', 'nguy' if n <= 7 else 'canh', f'Ổ đĩa còn khoảng {n} ngày thì tới mức nguy' if n else 'Ổ đĩa đã tới mức nguy', f"Đang dùng {kho['may']['dia']:.0f}%, mức nguy {ng['dia'][1]:g}%, tính theo đà 14 ngày qua")
    r = cai_tien.ram_gio(c)
    if r['dan']:
        tong, nay = kho['them'].get('ram_tong'), kho['may']['ram']
        con = (ng['ram'][1] - (nay or 0)) * tong / 100 / r['tang'] if tong and nay else None
        them('ram', 'canh', f"RAM của CRM tăng đều {r['tang']:g} MB mỗi giờ".replace('.', ','), f'Cứ đà này thì chừng {max(0, con):.0f} giờ nữa tới mức nguy' if con is not None else 'Lên mà không xuống từ lúc mở máy')
    het = giam_sat.doc(c, 'https')[1].get('het')
    if het and (n := (dt.date.fromisoformat(het) - dt.date.today()).days) <= 30:
        them('ssl', giam_sat.muc('ssl', n) if n <= ng['ssl'][0] else 'canh', f'Chứng chỉ https còn {n} ngày', 'Bình thường máy tự gia hạn trước 30 ngày')
    for r in c.execute('SELECT ma,duong,MAX(lau) lau,SUM(lan) lan FROM duong WHERE gio>=? AND lau>=? AND duong NOT LIKE ? GROUP BY ma,duong ORDER BY lau DESC LIMIT 5', (lui_ngay(NGAY)[:13], G.SAT_TRAN, '%' + G.TINH)).fetchall():
        them('cpu', 'canh', f"{r['duong']} ({kho['ten'].get(r['ma'], r['ma'])}) có lượt chờ sát trần", f"Lâu nhất {G.giay(r['lau'])} trong {G.so(r['lan'])} lượt, phần lớn đường quá 10 giây là báo lỗi cho người dùng", cho=G.cho_ma(kho, r['ma'], r['duong']))
    return sorted(ra, key=lambda r: BAC[r['muc']])


def san_sang(c):
    """[{ten, dat, ct, lam, man}]: có sự cố thì cứu được ngay hay không."""
    ra, t, canh = [], len_ban.tinh_trang(), soi_tien_trinh.nguoi_canh()

    def them(ten, dat, ct, lam, man=''):
        ra.append(dict(ten=ten, dat=bool(dat), ct=ct, lam='' if dat else lam, man='' if dat else man))
    them('Về được bản trước', t.get('truoc'), f"Có sẵn bản {t.get('truoc')}" if t.get('truoc') else 'Chưa thấy bản trước trên máy chủ', 'Xem thẻ Lịch sử Golive.', 'suc-khoe?the=golive')
    them('Bản vá tự lên khi kiểm đạt', t.get('tu') is True, 'Đang bật' if t.get('tu') is True else 'Đang tắt, phải có người bấm duyệt', 'Bật ở thẻ Lịch sử Golive nếu muốn.', 'suc-khoe?the=golive')
    song = canh and soi_tien_trinh.con_canh(canh)
    them('Tự mở lại khi CRM không trả lời', song, 'Chương trình trông đang chạy' if song else 'Không thấy chương trình trông ghi gì', 'Nhờ kỹ thuật xem dịch vụ canh-crm trên máy chủ.')
    dl = giam_sat.doc(c, 'du_lieu')[1]
    xau = [ma for ma, r in dl.items() if (k := suc_khoe._sao_cua(ma, r))[0] or k[1] is None or k[1] > giam_sat.nguong()['sao'][0]]
    them('Bản sao lưu mới, mở thử được', dl and not xau, f'{len(dl)} nơi đều có bản trong ngày' if dl and not xau else f'{len(xau)} nơi chưa ổn' if dl else 'Chưa thử lần nào', 'Bấm Kiểm lại ở thẻ Tình trạng.', 'suc-khoe')
    p = os.path.join(nen.DU_LIEU, 'trung-tam', 'sao-luu-ngoai.txt')
    g = (time.time() - os.path.getmtime(p)) / 86400 if os.path.exists(p) else None
    them('Có bản sao ở ngoài máy chủ', g is not None and g <= 7, 'Chưa ghi nhận lần nào, mất máy chủ là mất hết' if g is None else f'Lần gần nhất {g:.0f} ngày trước', 'Nối Google Drive ở Cài đặt hệ thống, mục Sao lưu.', 'cai-dat-ht?muc=sl')
    n = sum(r['vai_he_thong'] == 'chu' for r in suc_khoe.tk_mo())
    them('Có người thứ hai nhận chuông', n >= 2, f'{n} Chủ hệ thống nhận chuông khi có sự cố', 'Chỉ một người nhận: người đó bận là không ai biết. Cân nhắc thêm một người tin cậy.', 'nhan-su')
    return ra


def kich_ban(kho, vu, sm):
    """Mọi phương án chuẩn bị sẵn, loại đang xảy ra đứng trước. nay: số hiện tại so với mức nguy."""
    dang, gan = {PA.CUNG.get(v['loai'], v['loai']) for v in vu if not v['den']}, {r['loai'] for r in sm}
    so = {k: kho['may'][k] for k in ('cpu', 'ram', 'dia')} if kho['may'] else {}
    gan |= {k for k, v in so.items() if v is not None and giam_sat.muc(k, v, kho['nguong']) != 'tot'}
    ra = [dict(k=k, **PA.cua(k), tt='dang' if k in dang else 'gan' if k in gan else '', nay=f"Đang {so[k]:.0f}%, mức nguy {kho['nguong'][k][1]:g}%" if so.get(k) is not None else '') for k in PA.PA]
    return sorted(ra, key=lambda r: {'dang': 0, 'gan': 1}.get(r['tt'], 2))


def lap():
    """Cả báo cáo. Nhớ GIU giây để nhiều người mở cùng lúc chỉ tính một lần."""
    with _khoa:
        if _nho and time.monotonic() - _nho['luc'] < GIU:
            return _nho['kq']
        ten = {'trung-tam': 'Trung tâm', **{d['ma']: d['ten'] for d in du_an.danh_sach()}}
        c = suc_khoe.mo()
        try:
            suc_khoe.ghi(c)
            kho, s = _kho(c, ten), so_loi.mo()
            try:
                so_loi.gom(s)
                vu = cac_vu(c, s, kho)
            finally:
                s.close()
            sm, san, chay = som(c, kho), san_sang(c), giam_sat.thoi_gian_chay(c, NGAY)
        finally:
            c.close()
        may = kho['may']
        nay = [dict(ten=t, so=may[k], muc=giam_sat.muc(k, may[k]), nguy=kho['nguong'][k][1]) for k, t in (('cpu', 'CPU'), ('ram', 'RAM'), ('dia', 'Ổ đĩa')) if may[k] is not None] if may else []
        kq = dict(luc=bay_gio(), ngay=NGAY, nay=nay, chay=chay and dict(pt=chay['pt'], phut=chay['phut'], lan=chay['lan']), vu=vu, som=sm, san=san, kich=kich_ban(kho, vu, sm), co_ma=bool(kho['d']))
        _nho.update(luc=time.monotonic(), kq=kq)
        return kq


def kem_viec(vu):
    """Gắn việc: {ma, ten, mo} vào vụ đã có việc từ Lỗi soi ban đêm. Đọc mới mỗi lần, không nằm trong phần nhớ tạm. mo: việc chưa xong."""
    khoa = {v['khoa'] if v['loai'] == 'su_co' else 'canh_bao-' + v['khoa'] for v in vu}
    xong = Y._da_xong()
    co = {r['khoa']: {'ma': Y.ma(r['id']), 'ten': Y.TT['xong' if r['id'] in xong else r['tt']], 'mo': r['id'] not in xong and r['tt'] != 'loai'} for r in rows(nen.db().execute(
        "SELECT k.khoa,m.id,m.tt FROM kd_muc k JOIN yc_muc m ON m.id=k.yc WHERE k.tt='viec' AND m.tt<>'xoa' AND k.khoa IN(SELECT value FROM json_each(?))", (json.dumps(sorted(khoa)),)))}
    return [v | {'viec': co.get(v['khoa'] if v['loai'] == 'su_co' else 'canh_bao-' + v['khoa'])} for v in vu]


@route('GET', '/tt/api/on-dinh', vai=('chu',))
def xem(x):
    """Dạng trả về ghi ở trung_tam/DOC.md."""
    if goi_thue.LA_KHACH:
        raise Loi('Không có phần này', 404)
    kq, giao = lap(), so_yeu_cau.duoc_xem(x.user)
    return kq | {'giao': giao} | ({'vu': kem_viec(kq['vu'])} if giao else {})
