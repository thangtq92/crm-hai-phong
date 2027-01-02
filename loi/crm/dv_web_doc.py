"""Các câu đọc của màn Website: tổng quan, danh sách bài, chi tiết một bài, chuyên mục. Nối, thử, bỏ kết nối cũng ở đây. Luật đưa bài lên ở dv_web.py."""
import hashlib
import html
import json
import threading
import time

from . import core, dv_bai as bai, dv_mkt as M, dv_web as V, dv_web_anh as A, dv_web_chu as C, dv_web_cu as CU, dv_web_do, dv_web_dua as DU, dv_web_hen as H, dv_web_kh
from .chong_don import ChongDon
from .core import Loi, chuoi, nhat_ky, one, rows
from .nguon import can_chu, can_mk, cau_hinh, ghi_cau_hinh, nhip_api, wordpress as W

# Bài từng đưa lên mà lượt gần nhất hỏng thì tính là loi, còn lại theo trạng thái thật trên website
LOI = f"CASE WHEN COALESCE(w.loi,'')<>'' THEN w.loi WHEN COALESCE(w.y_dinh,'')<>'' AND w.chay<CAST(strftime('%s','now') AS REAL) THEN '{V.DUNG}' ELSE '' END"
TT = f"CASE WHEN {LOI}<>'' THEN 'loi' ELSE COALESCE(w.tt,'') END"
LOC = {'cho': f"(b.tt=4 OR b.tt=5 AND COALESCE(w.trang_cu,'')<>'') AND {TT} IN('','go')"} | {k: f"{TT}='{k}'" for k in ('nhap', 'hen', 'dang', 'loi')}
TU = 'FROM dv_bai b LEFT JOIN dv_web w ON w.bai_id=b.id'
_chan = ChongDon(Loi)
_muc = core.NHO_KHAC.setdefault('web_chuyen_muc', {})  # {địa chỉ: (lúc lấy, danh sách)}
GIU_MUC, GIU_HONG = 600, 30  # giây nhớ danh sách chuyên mục, nhớ lần hỏi hỏng
_khoa_muc = threading.Lock()
_diem = core.NHO_KHAC.setdefault('web_diem', {})  # {dấu của bài, câu cấm, website: (đạt, tổng)}: chấm một bài dài tốn vài chục ms
TOI_DA = 50  # dòng mỗi trang


def _pham_vi(x):
    dk, a = bai.pham_vi(x)
    return dk + " AND b.kenh='web'", a


def _so(x):
    dk, a = _pham_vi(x)
    return one(x.db.execute('SELECT ' + ','.join(f'COALESCE(SUM({d}),0) {k}' for k, d in LOC.items()) + f' {TU} WHERE {dk}', a))


def tong(x):
    d, ch, chu = V.noi(x.db), cau_hinh(x.db, W.O), x.user.get('chu') is True
    return dict(noi=dict(co=bool(d), dia_chi=d.get('dia_chi', ''), tai_khoan=d.get('tai_khoan', '') if chu else '', luc=ch.get('luc', '') if d else '', vai=ch.get('vai', '') if d else ''),
                quyen=dict(noi=chu, do=x.co('hm_giao') and x.co('ghi'), ke_hoach=x.co('hm_giao') and x.co('ghi')), so=_so(x), do=dv_web_do.moi_nhat(x.db), ke_hoach=dv_web_kh.so(x.db), cu=CU.dem(x.db, d.get('dia_chi', '')) if chu else [])


def _cham(b, cam, d):
    """(số mục đạt, tổng) của một dòng, nhớ theo đúng những chữ đã chấm."""
    k = hashlib.sha256(json.dumps([d, cam, *(b.get(c) for c in ('ten', 'nd', 'tieu_de', 'mo_ta', 'tu_khoa', 'anh'))]).encode()).digest()
    if k not in _diem:
        if len(_diem) >= 5000:
            _diem.clear()
        c = C.cham(b, b, bai.soi_cam(cam, b['ten'], b['nd'], b['tieu_de'], b['mo_ta'], *(a['alt'] for a in b.get('anh') or ())), d)
        _diem[k] = kq = c['dat'], c['tong']
        return kq
    return _diem.get(k) or (0, 0)


def ds(x):
    q, (dk, a) = x.q, _pham_vi(x)
    if t := chuoi(q.get('q'), 80):
        dk += ' AND instr(bo_dau(b.ten),bo_dau(?))>0'
        a = [*a, t]
    if q.get('tt'):
        dk += ' AND ' + LOC[M.doc_chon(q['tt'], LOC, 'Trạng thái')]
    (moi, trang), d = M.trang(q), V.noi(x.db).get('dia_chi', '')
    moi = min(moi, TOI_DA)
    n = x.db.execute(f'SELECT COUNT(*) {TU} WHERE {dk}', a).fetchone()[0]
    ra, cam = [], [r[0] for r in x.db.execute("SELECT ten FROM dv_tri WHERE bo=0 AND loai='cam' LIMIT 1000")]
    ds_bai = rows(x.db.execute(f"SELECT b.id,b.ten,b.nd,b.tt,b.ngay,b.gio,{TT} w_tt,COALESCE(w.link,'') link,COALESCE(w.luc,'') luc,{LOI} loi,COALESCE(w.tieu_de,'') tieu_de,COALESCE(w.mo_ta,'') mo_ta,COALESCE(w.tu_khoa,'') tu_khoa {TU} WHERE {dk} ORDER BY b.tt=5,b.ngay='',b.ngay,b.gio,b.id DESC LIMIT ? OFFSET ?", (*a, moi, (trang - 1) * moi)))
    anh = A.cua_nhieu(x.db, [b['id'] for b in ds_bai])
    for b in ds_bai:
        dat, tren = _cham(b | dict(anh=anh[b['id']]), cam, d)
        ra.append({k: b[k] for k in ('id', 'ten', 'tt', 'ngay', 'gio')} | dict(web=dict(tt=b['w_tt'], link=b['link'], luc=b['luc'], loi=b['loi']), diem=dict(dat=dat, tong=tren)))
    return dict(ds=ra, tong=n, trang=trang, moi=moi, so=_so(x))


def mot(x):
    b, w = V.lay(x, x.q.get('id'))
    d, nhac = V.noi(x.db).get('dia_chi', ''), w['nhac']
    loi = V.loi_cua(w)
    if d and V.noi_cu(w, d):
        nhac = V.TRUOC_DAY
    elif w['tt'] == 'hen' and b['tt'] == bai.LICH and w['hen'] != V.gio_hen(b):
        nhac = 'Ngày giờ trên CRM khác giờ đã hẹn trên website. Bấm Hẹn đăng để gửi giờ mới'
    dd, chu = A.dai_dien(b['nd'], w), C.ma_anh(b['nd'])
    return dict(bai={k: b[k] for k in ('id', 'ten', 'tt', 'ngay', 'gio', 'nd')},
                web={k: w[k] for k in (*V.O, 'chuyen_muc', 'link', 'luc')} | dict(loi=loi, tt='loi' if loi else w['tt'], that=w['tt'], nhac=nhac, trang_cu=w['trang_cu'], sua_link=f"{w['trang']}/wp-admin/post.php?post={w['wp_id']}&action=edit" if w['wp_id'] else ''),
                khoa=b['tt'] > bai.THIET, cham=V.cham(x.db, b, w, d), nut=V.nut(b, w, x.user, d), html=C.sang_html(b['nd'], {a['ma']: ('anh:' + a['ma'], a['alt']) for a in w['anh']}), updated=w['updated'],
                anh=dict(ds=[a | dict(dai_dien=a['ma'] == dd, trong_bai=a['ma'] in chu) for a in w['anh']], toi_da=A.TOI_DA, tu_chon=not w['dai_dien'], vi_tri=C.muc_phu(b['nd'])), hen_tu=H.tinh_trang(w), cu=CU.cua_bai(w, d) if x.user.get('chu') is True else None)


def chuyen_muc(x):
    d = V.noi(x.db)
    if not d:
        return dict(ds=[])
    cu = _nho_muc(d)
    if not cu:
        with core.nha_doc(x.db), _khoa_muc:  # mười người cùng mở thì một người hỏi, người sau dùng kết quả đó, kể cả khi hỏng
            cu = _nho_muc(d)
            if not cu:
                try:
                    kq = (_hoi_muc(d), '')
                except Loi as e:
                    kq = ([], e.msg)
                _muc.clear()
                cu = _muc[d['dia_chi']] = (time.monotonic(), *kq)
    if cu[2]:
        raise Loi(cu[2])
    return dict(ds=cu[1])


def _nho_muc(d):
    cu = _muc.get(d['dia_chi'])
    return cu if cu and time.monotonic() - cu[0] < (GIU_HONG if cu[2] else GIU_MUC) else None


def _hoi_muc(d):
    ra = []
    for trang in range(1, 6):
        kq, dau = W.api(d, 'GET', 'wp/v2/categories', dict(per_page=100, page=trang, _fields='id,name,count'))
        if not isinstance(kq, list):
            raise Loi('Câu trả lời của website không đọc được')
        ra += [dict(id=c['id'], ten=html.unescape(str(c.get('name') or ''))[:120], so=c['count'] if isinstance(c.get('count'), int) else 0) for c in kq if isinstance(c, dict) and isinstance(c.get('id'), int)]
        if not str(dau.get('X-WP-TotalPages') or '').isdecimal() or int(dau['X-WP-TotalPages']) <= trang:
            break
    return ra


def doc_lai(x, b):
    _chan.qua(f"nguoi {x.user['id']}", 'doc lai', [(60, 20, 'Bạn bấm Kiểm lại quá nhiều. Chờ một phút rồi bấm tiếp')])
    return DU.doc_lai(x, b)


# ---------- Kết nối: chỉ Chủ hệ thống ----------
def _hoi_thu(x, d):
    _chan.qua(f"nguoi {x.user['id']}", 'noi', [(600, 20, 'Bạn thử kết nối quá nhiều lần. Chờ 10 phút rồi thử lại')])
    with core.ngoai_khoa():
        return W.thu(d)


def _chu(vai):
    return 'Nối được website' + ('. Tài khoản này là Quản trị viên của WordPress, nên đổi sang một tài khoản Biên tập viên cho an toàn' if vai == 'administrator' else '')


def dat_noi(x, b):
    """{dia_chi, tai_khoan, khoa, mat_khau}: thử được mới lưu, hỏng thì kết nối cũ còn nguyên."""
    can_chu(x)
    if not V.kho_that(x.db):
        raise Loi(V.CHAN_MAU, 403)
    can_mk(x)
    d = W.doc_moi(b)
    with nhip_api.thu_khoa_moi():
        vai = _hoi_thu(x, d)
    W.luu(d)
    nhip_api.khoa_moi('website')
    _muc.clear()
    ghi_cau_hinh(x.db, W.O, dict(luc=core.bay_gio(), vai=vai))
    nhat_ky(x.db, x.user['id'], 'Nối website')
    return dict(chu=_chu(vai))


def thu(x):
    can_chu(x)
    d = V.can_noi(x.db)
    vai = _hoi_thu(x, d)
    ghi_cau_hinh(x.db, W.O, cau_hinh(x.db, W.O) | dict(vai=vai))
    return dict(chu=_chu(vai))


def bo_noi(x):
    can_chu(x)
    if not V.kho_that(x.db):
        raise Loi(V.CHAN_MAU, 403)
    can_mk(x)
    hen = x.db.execute("SELECT COUNT(*) FROM dv_web WHERE tt='hen' AND trang=:d OR y_dinh IN('hen '||:d,'dang '||:d)", dict(d=W.doc().get('dia_chi', ''))).fetchone()[0]
    W.luu(None)
    _muc.clear()
    ghi_cau_hinh(x.db, W.O, {})
    nhat_ky(x.db, x.user['id'], 'Bỏ nối website')
    return dict(chu='Đã bỏ nối' + (f'. Còn {hen} bài đã hẹn giờ hoặc chưa rõ kết quả, WordPress vẫn có thể tự đăng. Muốn dừng thì vào WordPress gỡ' if hen else ''))
