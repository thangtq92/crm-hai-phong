"""Cài đặt cho cả hệ thống, một JSON trong bảng rieng. Chỉ Chủ hệ thống đổi. Phần đã có màn riêng (ca làm, dự án, phòng ban, sao lưu) thì màn Cài đặt chỉ nối sang."""
import datetime as dt
import json
import threading

from . import goi_thue, nen
from .nen import Loi, chuoi, ghi, nhat_ky, route, rows

VIEC = 'Cài đặt hệ thống'  # tên việc trong Nhật ký, nút "Ai đã đổi gì" lọc theo chữ này
MAC_DINH = {'luat': {}, 'luat_da': {}, 'ghim_vai': {}, 'gop': 10, 'giu': 60, 'ten_cty': 'Hải Phong', 'phien_gio': 12, 'phien_ngay': 7, 'mk': 8, 'tom_tat': 8, 'nguong': {}, 'sl_gio': 2, 'sl_may': 7, 'sl_drive': 30, 'mau_hien': 1, 'chan_nuoc': 1, 'chan_may': 1, 'chan_nuoc_dt': 1, 'cong_dt': 0, 'tin_tuc': 0, 'gio_nghi': 1, 'xem_link': 1}  # cong_dt: cổng đối tác, tắt cho tới khi Chủ hệ thống bật; tin_tuc: lấy tin từ các báo (tin_tuc.py), cũng vậy; gio_nghi: để yên chuông ngoài ca; xem_link: thẻ xem trước link trong Chat nội bộ (xem_link.py)
# khóa: (tên trong nhật ký, đơn vị, các mức chọn được)
CHON = {'gop': ('Gộp thông báo giống nhau trong', 'phút', (5, 10, 30)), 'giu': ('Giữ thông báo cũ', 'ngày', (30, 60, 90)), 'phien_gio': ('Tự đăng xuất khi không dùng', 'giờ', (4, 12, 24)),
        'phien_ngay': ('Phải đăng nhập lại sau', 'ngày', (3, 7, 14)), 'mk': ('Mật khẩu tối thiểu', 'ký tự', (8, 10, 12)), 'tom_tat': ('Tóm tắt buổi sáng lúc', 'giờ', (0, 7, 8, 9)),
        'sl_gio': ('Sao lưu hằng ngày từ', 'giờ', (1, 2, 3, 4, 12, 22)), 'sl_may': ('Giữ bản sao trên máy chủ', 'ngày', (3, 7, 14)), 'sl_drive': ('Giữ bản sao trên Google Drive', 'ngày', (14, 30, 60, 90)),
        'chan_nuoc': ('Truy cập từ ngoài Việt Nam', '', (0, 1, 2)), 'chan_may': ('Máy quét, máy AI và nơi dò phá', '', (0, 1, 2)), 'chan_nuoc_dt': ('Khách đối tác ở ngoài Việt Nam', '', (0, 1, 2)),
        'gio_nghi': ('Để yên chuông ngoài ca', '', (0, 1)), 'xem_link': ('Xem trước link trong Chat nội bộ', '', (0, 1))}  # 0 = tắt
TEN_MUC = dict.fromkeys(('chan_nuoc', 'chan_may', 'chan_nuoc_dt'), ('Tắt', 'Chỉ ghi lại', 'Chặn')) | dict.fromkeys(('gio_nghi', 'xem_link'), ('Tắt', 'Bật'))
if goi_thue.LA_KHACH:  # công ty mới bắt đầu bằng trang trống, không có người và số liệu mẫu
    MAC_DINH |= {'ten_cty': goi_thue.goi()['ten'], 'mau_hien': 0}
_kho, _khoa = None, threading.Lock()


def lay():
    """Đọc từ bộ nhớ vì phiên đăng nhập hỏi ở mọi lượt; chỉ đọc lại sau khi dat()."""
    global _kho
    if _kho is None:
        r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='cai_dat_ht'").fetchone()
        _kho = MAC_DINH | (json.loads(r[0]) if r else {})
    return _kho


def dat(khoa, v):
    global _kho
    with _khoa, ghi() as d:
        moi = {**lay(), khoa: v}
        d.execute("INSERT OR REPLACE INTO rieng VALUES('cai_dat_ht',?)", (json.dumps(moi, ensure_ascii=False),))
    _kho = moi


def mk_it(vai):
    """Số ký tự mật khẩu tối thiểu; người có vai quản trị không bao giờ dưới 10."""
    return lay()['mk'] if vai == 'thanh_vien' else max(10, lay()['mk'])


@route('GET', '/tt/api/cai-dat-ht', vai=('chu',))
def xem(x):
    from . import du_an, suc_khoe
    from . import ns_nen as N
    c, ca = N.cai_dat(), N.lich_ca()
    s = suc_khoe.mo()
    try:
        luc, dl = suc_khoe.doc_kiem(s, 'du_lieu')
    finally:
        s.close()
    ds = du_an.danh_sach()
    return {k: v for k, v in lay().items() if k not in ('luat', 'luat_da', 'ghim_vai', 'nguong')} | {
        'chon': {k: v[2] for k, v in CHON.items()}, 'phong': N.db().execute('SELECT COUNT(*) FROM phong WHERE an=0').fetchone()[0],
        'du_an': [{'ma': d['ma'], 'ten': d['ten'], 'tt': d['trang_thai'], 'bat': d['bat'], 'logo': f"/tt/logo/{d['ma']}" if du_an.logo(d['ma']) else ''} for d in ds],
        'ca': [{'ten': i['ten'], 'lich': i['lich']} for i in ca.values()], 'bat_buoc': bool(c['bat_buoc']), 'chi_vp': bool(c['chi_vp']), 'mang': len(c['mang_vp']),
        'le': N.db().execute('SELECT COUNT(*) FROM ngay_le WHERE ngay>=?', (N.nay(),)).fetchone()[0],
        'phien': x.db.execute('SELECT COUNT(*) FROM phien WHERE het_han>? AND vao>?', (nen.bay_gio(), nen.lui_ngay(lay()['phien_ngay']))).fetchone()[0],
        'sao': {'kiem': luc, 'hong': [k for k, r in dl.items() if (r['chinh'] or 'ok') != 'ok' or (r['sao'] or 'ok') != 'ok'], 'so': len(dl)}}


@route('POST', '/tt/api/cai-dat-ht', vai=('chu',))
def luu(x):
    """Mỗi lần một mục: {khoa, gia_tri}"""
    k, v = x.body.get('khoa'), x.body.get('gia_tri')
    if k == 'ten_cty':
        v = chuoi(v, 40)
        if len(v) < 2:
            raise Loi('Nhập tên công ty')
        chu = f'Tên công ty: {v}'
    elif isinstance(k, str) and k in CHON and type(v) is int and v in CHON[k][2]:
        if k in TEN_MUC:
            chu = f'{CHON[k][0]}: {TEN_MUC[k][lay()[k]]} thành {TEN_MUC[k][v]}'
        else:
            chu = f'{CHON[k][0]}: {lay()[k]} thành {v} {CHON[k][1]}' if k != 'tom_tat' else f"Tóm tắt buổi sáng: {f'{v}:00' if v else 'tắt'}"
    else:
        raise Loi('Mục cài đặt chưa đúng')
    if lay()[k] == v:
        return
    if (k, v) == ('chan_nuoc', 2):
        _bat_chan_duoc(x)
    dat(k, v)
    if k == 'phien_gio':  # rút ngắn thì áp dụng ngay cho người đang vào, không đợi hết hạn cũ
        x.db.execute('UPDATE phien SET het_han=min(het_han,?)', ((dt.datetime.now() + dt.timedelta(hours=v)).isoformat(timespec='seconds'),))
    nhat_ky(x.user['id'], VIEC, chu)
    if (k, v) == ('gio_nghi', 0):
        from . import gio_nghi
        gio_nghi.vua_tat()


def _bat_chan_duoc(x):
    """Bật Chặn thì chính người bấm phải đang ở trong nước, kẻo tự khóa mình ra ngoài."""
    from . import dai_nuoc
    if not dai_nuoc.CO:
        raise Loi(f'{dai_nuoc.LOI}, chưa bật chặn được')
    if x.ip not in ('127.0.0.1', '::1') and dai_nuoc.nuoc(x.ip)[0] == dai_nuoc.NGOAI:
        raise Loi(f'Bạn đang vào từ {dai_nuoc.ten(dai_nuoc.nuoc(x.ip)[1])}. Bật chặn bây giờ thì chính bạn không vào lại được. Tắt VPN hoặc nhờ người ở Việt Nam bật')


# ---------- Các máy đang đăng nhập ----------
def _ds_phien(x, het):
    from .tai_khoan import bam_tk
    nay = bam_tk(x.tk)
    ds = rows(x.db.execute(f"""SELECT p.ma_bam,p.ip,p.vao,p.may,t.id tk,t.ten,t.anh,t.gioi FROM phien p JOIN tai_khoan t ON t.id=p.tai_khoan_id WHERE p.het_han>? AND p.vao>? AND t.hoat_dong=1
        {'' if het else 'AND t.id=?'} ORDER BY p.vao DESC LIMIT 500""", (nen.bay_gio(), nen.lui_ngay(lay()['phien_ngay']), *(() if het else (x.user['id'],)))))
    return [{k: v for k, v in r.items() if k != 'ma_bam'} | {'id': r['ma_bam'][:20], 'nay': r['ma_bam'] == nay} for r in ds]


@route('GET', '/tt/api/phien')
def ds_phien(x):
    """Của mình; Chủ hệ thống thêm ?het=1 để xem mọi người."""
    if x.q.get('het') == '1' and not x.la('chu'):
        raise Loi('Chỉ Chủ hệ thống xem được máy của mọi người', 403)
    return {'ds': _ds_phien(x, x.q.get('het') == '1')}


@route('POST', '/tt/api/phien/ra')
def cho_ra(x):
    """{id}: đăng xuất một máy; {khac: true}: mọi máy khác của mình."""
    ds = [p for p in _ds_phien(x, x.la('chu')) if not p['nay'] and (p['tk'] == x.user['id'] if x.body.get('khac') is True else p['id'] == x.body.get('id'))]
    if not ds:
        raise Loi('Máy này đã đăng xuất rồi', 404)
    for p in ds:
        x.db.execute('DELETE FROM phien WHERE tai_khoan_id=? AND substr(ma_bam,1,20)=?', (p['tk'], p['id']))
    nhat_ky(x.user['id'], 'Đăng xuất từ xa', '; '.join(f"{p['ten']}, {p['may'] or 'máy chưa rõ'}, vào lúc {p['vao'][11:16]} {p['vao'][8:10]}/{p['vao'][5:7]}" for p in ds[:10]))
    return {'so': len(ds)}
