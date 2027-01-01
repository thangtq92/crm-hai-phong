"""Thu tiền theo hợp đồng ở dự án Dịch vụ: tiến độ đã thu, số ngày quá hạn, sổ các lần nhắc, tin nhắc soạn sẵn. API ở api_dv_hd.py.

CRM không gửi gì cho đối tác: người chép tin, tự gửi, rồi ghi lại đã nhắc. Mọi con số tiền chỉ trả ở đường có quyền hd_tien; can_nhac (cho chuông) không có số tiền."""
import datetime as dt

from . import dv_hd_ky as K, dv_ht as H, dv_mkt as M, nhan
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, rows, sua, tien as tien_vn

TRUOC = 7    # còn chừng này ngày tới hạn thì bắt đầu báo người phụ trách
TOI_DA = 200  # lần nhắc của một đợt
CACH = {'zalo': 'Zalo', 'goi': 'Gọi điện', 'mail': 'Email', 'gap': 'Gặp trực tiếp', 'khac': 'Cách khác'}
QUA = "d.xong='' AND d.han<>'' AND d.han<:nay"  # đợt quá hạn. Nơi gọi tự bỏ hợp đồng nháp (h.tt>0), giữ hợp đồng đã thanh lý, như can_nhac
CHUA_NHAC = f"{QUA} AND NOT EXISTS(SELECT 1 FROM dv_nhac n WHERE n.dot_id=d.id AND n.bo=0)"
CUOI = 'SELECT n.dot_id,n.ngay,n.cach,n.hen,n.boi,v.so FROM dv_nhac n JOIN (SELECT dot_id,MAX(id) id,COUNT(*) so FROM dv_nhac WHERE bo=0{} GROUP BY dot_id) v ON v.id=n.id'


def _con(han, nay):
    """Số ngày còn lại tới hạn, âm là đã quá hạn, None là chưa có hạn."""
    return (dt.date.fromisoformat(han) - dt.date.fromisoformat(nay)).days if han else None


def _lo_hen(n, xong, nay):
    return bool(n and n['hen'] and n['hen'] < nay and not xong)


def them(db, ds, nay):
    """Thêm vào từng đợt: con, lần nhắc gần nhất, đã lỡ hẹn chưa."""
    n = {r['dot_id']: r for r in rows(db.execute(CUOI.format(f" AND dot_id IN({','.join('?' * len(ds))})"), [d['id'] for d in ds]))}
    for d in ds:
        d['con'], d['nhac'] = _con(d['han'], nay), n.get(d['id'])
        d['lo_hen'] = _lo_hen(d['nhac'], d['xong'], nay)


def tien_do(x):
    """Đã thu trên tổng của từng hợp đồng, phụ lục. Tổng là giá trị ghi trên hợp đồng; các đợt cộng lại nhiều hơn, hoặc hợp đồng chưa ghi giá trị, thì lấy tổng các đợt. Bản nháp vẫn có dòng nhưng không tính là nợ quá hạn."""
    tu = f"""FROM (SELECT h.id,h.so,h.ten,h.loai,h.tt,COUNT(d.id) dot,COALESCE(SUM(d.xong<>''),0) xong,COALESCE(SUM(d.tien IS NULL AND d.id IS NOT NULL),0) trong,COALESCE(SUM(d.tien),0) tong_dot,COALESCE(SUM(CASE WHEN d.xong<>'' THEN d.tien END),0) thu,
        MAX(COALESCE(h.tien,0),COALESCE(SUM(d.tien),0)) tong,COALESCE(SUM(h.tt>0 AND {QUA}),0) qua,COALESCE(SUM(CASE WHEN h.tt>0 AND {QUA} THEN d.tien END),0) tien_qua
        FROM dv_hd h LEFT JOIN dv_dot d ON d.hd_id=h.id AND d.bo=0 WHERE h.bo=0 AND h.loai IN('hd','pl') GROUP BY h.id HAVING COUNT(d.id)>0 OR h.tien>0)"""
    (moi, trang), a = M.trang(x.q), dict(nay=hom_nay())
    return {'ds': rows(x.db.execute(f'SELECT * {tu} ORDER BY qua=0,tien_qua DESC,tong-thu DESC,id LIMIT :moi OFFSET :bo', a | dict(moi=moi, bo=(trang - 1) * moi))), 'tong': x.db.execute(f'SELECT COUNT(*) {tu}', a).fetchone()[0], 'trang': trang, 'moi': moi}


# ---------- Tin nhắc và sổ nhắc ----------
def _dot(db, id_):
    r = one(db.execute('SELECT d.id,d.ten,d.tien,d.han,d.xong,h.so hd_so,h.ten hd_ten,COALESCE(h.cha_id,h.id) goc_id FROM dv_dot d JOIN dv_hd h ON h.id=d.hd_id AND h.bo=0 WHERE d.id=? AND d.bo=0', (doc_int(id_, 'Mã'),)))
    if not r:
        raise Loi('Không có đợt thanh toán này, hoặc bạn không được xem', 404)
    return r


def soan(d, hen):
    """Tin để người chép gửi. hen: ngày đối tác đã hẹn mà chưa trả. Không đưa điều kiện, ghi chú nội bộ vào."""
    ten = f"{d['ten']} của hợp đồng {d['hd_so'] or d['hd_ten']}" + (f", số tiền {tien_vn(d['tien'])}" if d['tien'] is not None else '')
    if hen:
        giua = f'Anh/chị có hẹn thanh toán {ten}, vào ngày {ngay_vn(hen)}. Hiện bên em chưa ghi nhận được khoản này.'
        cuoi = 'Nhờ anh/chị kiểm tra giúp và cho bên em biết ngày thanh toán mới.'
    elif d['con'] is not None and d['con'] < 0:
        giua = f"{ten}, đã đến hạn ngày {ngay_vn(d['han'])}, đến nay quá {-d['con']} ngày. Hiện bên em chưa ghi nhận được khoản này."
        cuoi = 'Nhờ anh/chị kiểm tra giúp và cho bên em biết ngày dự kiến thanh toán.'
    else:
        giua = f'Bên em xin nhắc {ten}' + (f", đến hạn ngày {ngay_vn(d['han'])}." if d['han'] else '.')
        cuoi = 'Nhờ anh/chị sắp xếp thanh toán đúng hạn. Nếu cần thêm hồ sơ gì, anh/chị báo để bên em gửi sớm.'
    return f'Kính gửi anh/chị,\n\n{giua[0].upper()}{giua[1:]}\n\n{cuoi} Nếu đã chuyển, anh/chị gửi giúp em chứng từ để đối chiếu.\n\nCảm ơn anh/chị.\n{nhan.TEN}'


def xem(x):
    db, nay = x.db, hom_nay()
    d = _dot(db, x.q.get('id'))
    ds = rows(db.execute('SELECT n.id,n.ngay,n.cach,n.hen,n.ghi_chu,n.boi,n.luc,t.ten dt_ten FROM dv_nhac n LEFT JOIN dv_dt t ON t.id=n.dt_id WHERE n.dot_id=? AND n.bo=0 ORDER BY n.id DESC LIMIT ?', (d['id'], TOI_DA)))
    d['con'], d['lo_hen'], goc = _con(d['han'], nay), _lo_hen(ds[0] if ds else None, d['xong'], nay), d.pop('goc_id')
    d['cho_nt'] = 0 if d['xong'] else sum(k['cho_nt'] + k['thieu'] + k['chua_ghi'] for k in K.tat(db)[0] if k['goc_id'] == goc and k['ben'] != 'khach')
    return d | {'tin': '' if d['xong'] else soan(d, ds[0]['hen'] if d['lo_hen'] else ''), 'ds': ds, 'dt': [{'id': t['id'], 'ten': t['ten']} for t in H.ds_dt(db)]}


def ghi(x, b):
    d, nay = _dot(x.db, b.get('id')), hom_nay()
    if d['xong']:
        raise Loi('Đợt này đã ghi thanh toán, không cần nhắc nữa')
    r = dict(dot_id=d['id'], ngay=doc_ngay(b.get('ngay'), 'Ngày nhắc', False) or nay, cach=M.doc_chon(b.get('cach'), CACH, 'Cách nhắc'), dt_id=H.doc_dt(x.db, b.get('dt_id'), 'Người được nhắc'), hen=doc_ngay(b.get('hen'), 'Ngày đối tác hẹn', False), ghi_chu=chuoi(b.get('ghi_chu'), 1000))
    if r['ngay'] > nay:
        raise Loi('Ngày nhắc không được ở tương lai')
    if r['hen'] and r['hen'] < r['ngay']:
        raise Loi('Ngày đối tác hẹn phải từ ngày nhắc trở đi')
    if x.db.execute('SELECT COUNT(*) FROM dv_nhac WHERE dot_id=? AND bo=0', (d['id'],)).fetchone()[0] >= TOI_DA:
        raise Loi(f'Mỗi đợt ghi tối đa {TOI_DA} lần nhắc')
    i = chen(x.db, 'dv_nhac', r | dict(boi=x.user['id'], luc=bay_gio()))
    nhat_ky(x.db, x.user['id'], 'Ghi đã nhắc thanh toán', d['ten'])
    return i


def bo(x, b):
    """Ghi nhầm thì người ghi tự bỏ được, dòng cũ vẫn còn trong dữ liệu."""
    r = one(x.db.execute('SELECT n.id,n.boi,d.ten FROM dv_nhac n JOIN dv_dot d ON d.id=n.dot_id WHERE n.id=? AND n.bo=0', (doc_int(b.get('id'), 'Mã'),)))
    if not r:
        raise Loi('Không có lần nhắc này', 404)
    if r['boi'] != x.user['id'] and not x.co('hd_sua'):
        raise Loi('Chỉ người ghi hoặc người sửa hợp đồng bỏ được lần nhắc này', 403)
    sua(x.db, 'dv_nhac', r['id'], dict(bo=1))
    nhat_ky(x.db, x.user['id'], 'Bỏ một lần nhắc thanh toán', r['ten'])


# ---------- Chuông ----------
def can_nhac(db, nay):
    """[{id, ma, ten, han, lam_id, loai}]. loai: dot sắp tới hạn, dotq quá hạn, doth đối tác lỡ hẹn. Tính cả hợp đồng đã thanh lý, vì tiền chưa về vẫn phải thu.
    ma đổi mỗi tuần quá hạn để được báo lại. Đối tác đã hẹn ngày chưa tới thì thôi báo, chờ tới ngày hẹn."""
    ds = rows(db.execute("SELECT d.id,d.ten,d.han,COALESCE(h.lam_id,c.lam_id) lam_id FROM dv_dot d JOIN dv_hd h ON h.id=d.hd_id AND h.bo=0 AND h.tt>0 LEFT JOIN dv_hd c ON c.id=h.cha_id WHERE d.bo=0 AND d.xong='' AND d.han<>'' AND d.han<=? ORDER BY d.han LIMIT 200", (cong_ngay(nay, TRUOC),)))
    hen, ra = {r['dot_id']: r['hen'] for r in rows(db.execute(CUOI.format('')))}, []
    for d in ds:
        h, qua = hen.get(d['id'], ''), -_con(d['han'], nay)
        if h >= nay and qua > 0:
            continue
        loai = 'dot' if qua <= 0 else 'doth' if h else 'dotq'
        ra.append(d | dict(loai=loai, ma=d['id'] if loai == 'dot' else f"{d['id']}:{h or qua // 7}"))
    return ra
