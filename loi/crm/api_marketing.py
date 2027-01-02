"""API marketing: nội dung theo kênh. Quảng cáo ở mkt_quang_cao.py, nghiên cứu ở mkt_nghien_cuu.py, nạp từ Sheet ở mkt_sheet.py. Tệp nằm ở Drive, đây chỉ giữ link."""
import datetime as dt
import json
import re

from . import marketing as mk
from . import mkt_nghien_cuu, mkt_quang_cao, mkt_sheet, page_so  # noqa: F401  nạp để đăng ký API
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, dk_tim, doc_int, doc_ngay, hom_nay, nhat_ky, one, route, rows, sua

MAN = 'mkt-noi-dung'
NGUNG = 3  # kênh đang chạy mà quá số ngày này không có bài thì báo
CON = "d.trang_thai<>'Đã đăng'"
TRE = f"{CON} AND d.hen<>'' AND d.hen<=? AND k.trang_thai<>'Tạm ngưng'"  # tới giờ hoặc trễ đăng: ô đầu màn và kho bài dùng chung, tham số là sap_toi()
TU_BAI = 'mkt_dang d JOIN mkt_bai b ON b.id=d.bai_id AND b.xoa=0 JOIN mkt_kenh k ON k.id=d.kenh_id'


def doc_hen(v, ten='Giờ đăng'):
    """'' hoặc 'YYYY-MM-DDTHH:MM'."""
    v = chuoi(v, 16)
    if not v:
        return ''
    try:
        if not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d', v) or not 2000 <= dt.datetime.fromisoformat(v).year <= 2100:
            raise ValueError
    except ValueError:
        raise Loi(f'{ten} chưa đúng') from None
    return v


def sap_toi():
    """Bài hẹn trước mốc này là tới giờ: chừa 30 phút để chuẩn bị."""
    return (dt.datetime.now() + dt.timedelta(minutes=30)).isoformat(timespec='minutes')


def _nhan_vien(db, v):
    n = doc_int(v, 'Người phụ trách')
    if n and not db.execute('SELECT 1 FROM users WHERE id=?', (n,)).fetchone():
        raise Loi('Không tìm thấy nhân viên')
    return n or None


def _bai(db, id_):
    b = one(db.execute('SELECT * FROM mkt_bai WHERE id=? AND xoa=0', (doc_int(id_, 'Mã bài'),)))
    if not b:
        raise Loi('Không tìm thấy bài này', 404)
    return b


def ds_kenh(db):
    """Kênh kèm số bài đã đăng, bài còn hẹn hôm nay, người theo dõi."""
    nay = hom_nay()
    ds = rows(db.execute("""SELECT k.*, (SELECT COUNT(*) FROM mkt_dang d WHERE d.kenh_id=k.id AND d.dang_luc>=:nay) hom_nay,
          (SELECT COUNT(*) FROM mkt_dang d WHERE d.kenh_id=k.id AND d.dang_luc>=:tuan) bay_ngay,
          (SELECT MAX(dang_luc) FROM mkt_dang d WHERE d.kenh_id=k.id AND d.dang_luc<>'') cuoi,
          (SELECT COUNT(*) FROM mkt_dang d JOIN mkt_bai b ON b.id=d.bai_id AND b.xoa=0 WHERE d.kenh_id=k.id AND d.hen>=:nay AND d.hen<:mai AND d.trang_thai<>'Đã đăng') con_hen,
          (SELECT so FROM mkt_theo_doi t WHERE t.kenh_id=k.id ORDER BY ngay DESC LIMIT 1) theo_doi,
          (SELECT ngay FROM mkt_theo_doi t WHERE t.kenh_id=k.id ORDER BY ngay DESC LIMIT 1) theo_doi_ngay,
          (SELECT so FROM mkt_theo_doi t WHERE t.kenh_id=k.id AND t.ngay<=:tuan ORDER BY ngay DESC LIMIT 1) theo_doi_truoc
        FROM mkt_kenh k ORDER BY k.thu_tu, k.id""", dict(nay=nay, mai=cong_ngay(nay, 1), tuan=cong_ngay(nay, -6))))
    for k in ds:
        chay = k['trang_thai'] == 'Đang chạy'
        k['thieu'] = max(0, k['chi_tieu'] - k['hom_nay']) if chay else 0
        k['ngung'] = (dt.date.fromisoformat(nay) - dt.date.fromisoformat(k['cuoi'][:10])).days if k['cuoi'] else None
        k['bao_ngung'] = chay and k['chi_tieu'] > 0 and (k['ngung'] is None or k['ngung'] > NGUNG)
    return ds


# ---------- Đọc ----------
@route('GET', '/api/mkt/viec', quyen=MAN)
def viec(x):
    """Việc phải làm ngay, tính tới lúc này. Bài tới giờ: mỗi bài một dòng là kênh có giờ hẹn mới nhất, so_kenh là số kênh của bài đang tới giờ."""
    sap = sap_toi()
    ds = rows(x.db.execute(f"""SELECT d.id, d.bai_id, MAX(d.hen) hen, d.trang_thai, b.chu_de, k.ten kenh, k.nen, COUNT(*) so_kenh FROM {TU_BAI}
        WHERE {TRE} GROUP BY d.bai_id ORDER BY 3 DESC LIMIT 5""", (sap,)))
    so = x.db.execute(f'SELECT COUNT(DISTINCT d.bai_id) FROM {TU_BAI} WHERE {TRE}', (sap,)).fetchone()[0]
    cho = x.db.execute(f"SELECT COUNT(*) FROM {TU_BAI} WHERE d.trang_thai='Chờ duyệt'").fetchone()[0]
    link = x.db.execute(f"SELECT COUNT(DISTINCT b.id) FROM {TU_BAI} WHERE b.link='' AND {CON}").fetchone()[0]
    kenh = [{k: v[k] for k in ('id', 'ten', 'nen', 'chi_tieu', 'hom_nay', 'con_hen', 'thieu', 'ngung', 'bao_ngung')} for v in ds_kenh(x.db) if v['thieu']]
    return dict(toi_gio=ds, so_toi_gio=so, cho_duyet=cho, thieu_link=link, kenh_thieu=kenh, luc=bay_gio())


@route('GET', '/api/mkt/lich', quyen=MAN)
def lich(x):
    """Bài hẹn trong một ngày, kèm số bài từng ngày của tuần đó (thứ Hai tới Chủ nhật)."""
    ngay = doc_ngay(x.q.get('ngay'), bat_buoc=False) or hom_nay()
    dau = cong_ngay(ngay, -dt.date.fromisoformat(ngay).weekday())
    so = {r[0]: r[1] for r in x.db.execute(f'SELECT substr(d.hen,1,10), COUNT(*) FROM {TU_BAI} WHERE d.hen>=? AND d.hen<? GROUP BY 1', (dau, cong_ngay(dau, 7)))}
    ds = rows(x.db.execute(f"""SELECT d.id, d.bai_id, d.kenh_id, d.hen, d.trang_thai, d.link, d.caption, d.ly_do, d.ban, b.chu_de, b.giai_doan, b.link tu_lieu, k.ten kenh, k.nen
        FROM {TU_BAI} WHERE d.hen>=? AND d.hen<? ORDER BY d.hen, k.thu_tu, k.id LIMIT 300""", (ngay, cong_ngay(ngay, 1))))
    return dict(ngay=ngay, tuan=[dict(ngay=(n := cong_ngay(dau, i)), so=so.get(n, 0)) for i in range(7)], ds=ds)


@route('GET', '/api/mkt/bai', quyen=MAN)
def ds_bai(x):
    """Kho bài. Lọc: q, kenh, tt, gd, can = link (thiếu link) | tre (tới giờ hoặc trễ)."""
    q, dk, a = x.q, ['b.xoa=0'], []
    if q.get('q'):
        s, t = dk_tim(q['q'], ['b.chu_de', 'b.nhanh', 'b.muc_tieu'], [])
        if any(ch.isdigit() for ch in q['q']):  # dk_tim coi chữ toàn số là số điện thoại; ở đây chỉ tìm theo chữ
            s, t = "(instr(bo_dau(b.chu_de),bo_dau(?))>0 OR instr(bo_dau(b.nhanh),bo_dau(?))>0)", [chuoi(q['q'], 100)] * 2
        dk.append(s)
        a += t
    if q.get('gd') in mk.GIAI_DOAN:
        dk.append('b.giai_doan=?')
        a.append(q['gd'])
    con, ca = [], []
    if q.get('kenh'):
        con.append('d.kenh_id=?')
        ca.append(doc_int(q['kenh'], 'Kênh'))
    if q.get('tt') in mk.TT_BAI:
        con.append('d.trang_thai=?')
        ca.append(q['tt'])
    if q.get('can') == 'tre':
        con.append(TRE)
        ca.append(sap_toi())
    if q.get('can') == 'link':
        dk.append("b.link=''")
        con.append(CON)
    if con:
        dk.append(f"EXISTS(SELECT 1 FROM mkt_dang d JOIN mkt_kenh k ON k.id=d.kenh_id WHERE d.bai_id=b.id AND {' AND '.join(con)})")
        a += ca
    moi = doc_int(q.get('moi') or 10, 'Số dòng', 1, 100)
    trang, dk = doc_int(q.get('trang') or 1, 'Trang', 1, 10**6), ' AND '.join(dk)
    tong = x.db.execute(f'SELECT COUNT(*) FROM mkt_bai b WHERE {dk}', a).fetchone()[0]
    ds = rows(x.db.execute(f'SELECT b.id,b.chu_de,b.giai_doan,b.nhanh,b.loai,b.link,b.updated,b.mau FROM mkt_bai b WHERE {dk} ORDER BY b.updated DESC,b.id DESC LIMIT ? OFFSET ?', [*a, moi, (trang - 1) * moi]))
    kem = mk.dang_cua(x.db, [d['id'] for d in ds])
    for d in ds:
        d['dang'] = [{k: v[k] for k in ('id', 'kenh_id', 'kenh', 'nen', 'hen', 'trang_thai', 'link')} for v in kem[d['id']]]
    return dict(ds=ds, tong=tong, trang=trang, moi=moi)


@route('GET', '/api/mkt/bai/mot', quyen=MAN)
def mot_bai(x):
    b = _bai(x.db, x.q.get('id'))
    b['dang'], b['tu_duyet'] = mk.soi_bai(x.db, b), mk.tu_duyet(x.db, b, x.user['id'])
    for k in ('goc', 'xoa', 'stt', 'nguon'):
        del b[k]
    return b


@route('GET', '/api/mkt/kenh', quyen=MAN)
def kenh(x):
    """Kênh và các thứ để vẽ biểu mẫu: giai đoạn, mẫu soi câu cấm."""
    return dict(ds=ds_kenh(x.db), nen=mk.NEN, giai_doan=mk.GIAI_DOAN, trang_thai=mk.TT_KENH, soi=mk.mau_soi(x.db), ngung=NGUNG)


# ---------- Ghi bài ----------
@route('POST', '/api/mkt/bai/luu', quyen=MAN)
def luu_bai(x):
    """id? ban? chu_de, link, giai_doan, nhanh, muc_tieu, loai, ghi_chu, dang[{kenh_id, caption, tieu_de, dsp, cai_dat, hen}], gui: gửi duyệt luôn các kênh chưa duyệt."""
    b, db, nay = x.body, x.db, bay_gio()
    d = dict(chu_de=chuoi(b.get('chu_de'), 300), link=mk.link(b.get('link'), 'Link tư liệu'), giai_doan=chuoi(b.get('giai_doan'), 60),
             **{k: chuoi(b.get(k), 500) for k in ('nhanh', 'muc_tieu', 'loai')}, ghi_chu=chuoi(b.get('ghi_chu')))
    if not d['chu_de']:
        raise Loi('Nhập chủ đề bài')
    if d['giai_doan'] and d['giai_doan'] not in mk.GIAI_DOAN:
        raise Loi('Chọn giai đoạn')
    if not isinstance(b.get('dang'), list) or not 1 <= len(b['dang']) <= 50 or not all(isinstance(g, dict) for g in b['dang']):
        raise Loi('Chọn ít nhất một kênh để đăng')
    kenh_, gui = {k['id']: k for k in rows(db.execute('SELECT * FROM mkt_kenh'))}, {}
    for g in b['dang']:
        k = doc_int(g.get('kenh_id'), 'Kênh')
        if k not in kenh_ or k in gui:
            raise Loi('Có kênh không còn dùng hoặc bị lặp. Tải lại trang rồi chọn lại')
        gui[k] = dict(caption=chuoi(g.get('caption'), 10000), tieu_de=chuoi(g.get('tieu_de'), 300), dsp=chuoi(g.get('dsp'), 200), cai_dat=chuoi(g.get('cai_dat'), 500), hen=doc_hen(g.get('hen')))
    if b.get('id'):
        cu = _bai(db, b['id'])
        if b.get('ban') is not None and doc_int(b['ban'], 'Bản') != cu['ban']:
            raise Loi('Bài vừa được người khác sửa. Đóng ra mở lại để không ghi đè', 409)
        bid, doi_bai = cu['id'], any(d[k] != cu[k] for k in ('link', 'chu_de'))
        sua(db, 'mkt_bai', bid, {**d, 'updated': nay, 'ban': cu['ban'] + 1})
    else:
        bid, doi_bai = chen(db, 'mkt_bai', {**d, 'nguoi': x.user['id'], 'created': nay, 'updated': nay}), False
    co = {r['kenh_id']: r for r in rows(db.execute('SELECT * FROM mkt_dang WHERE bai_id=?', (bid,)))}
    for k, r in co.items():
        if k not in gui:
            if r['trang_thai'] == 'Đã đăng':
                raise Loi(f"Kênh {kenh_[k]['ten']} đã đăng rồi nên không bỏ được")
            db.execute('DELETE FROM mkt_dang WHERE id=?', (r['id'],))
    doi_nd = set()
    for k, g in gui.items():
        r = co.get(k)
        if not r:
            chen(db, 'mkt_dang', dict(bai_id=bid, kenh_id=k, **g))
            continue
        nd = any(g[c] != r[c] for c in ('caption', 'tieu_de', 'dsp', 'cai_dat'))
        if r['trang_thai'] == 'Đã đăng':
            if nd or g['hen'] != r['hen']:
                raise Loi(f"Bài ở kênh {kenh_[k]['ten']} đã đăng nên không sửa nội dung được")
            continue
        if nd or doi_bai or g['hen'] != r['hen']:
            sua(db, 'mkt_dang', r['id'], {**g, 'ban': r['ban'] + 1})
        if nd or doi_bai:
            doi_nd.add(k)
    duyet = x.co('mkt_duyet') and mk.tu_duyet(db, _bai(db, bid), x.user['id']) != 'chan'
    # Sửa nội dung bài đã duyệt thì phải duyệt lại, trừ khi chính người có quyền duyệt sửa và bài vẫn sạch
    lui, bai = [], {**d, 'id': bid}
    for r in mk.soi_bai(db, bai):
        if r['trang_thai'] in ('Đã duyệt', 'Chờ duyệt') and (r['thieu'] or r['trang_thai'] == 'Đã duyệt' and r['kenh_id'] in doi_nd and not duyet):
            db.execute("UPDATE mkt_dang SET trang_thai='Chưa đăng',duyet_boi=NULL,duyet_luc='' WHERE id=?", (r['id'],))
            lui.append(r['kenh'])
    kq = _gui(db, bid, None) if b.get('gui') else dict(so=0, loi=[])
    return {'id': bid, 'lui': [] if b.get('gui') and not kq['loi'] else lui, 'da_gui': kq['so'], 'loi': kq['loi']}


def _gui(db, bid, ids):
    """Gửi duyệt các kênh chưa đăng của một bài. Kênh còn thiếu hoặc có câu cấm thì ở lại, nói rõ vì sao."""
    b, so, loi = _bai(db, bid), 0, []
    for r in mk.soi_bai(db, b):
        if r['trang_thai'] != 'Chưa đăng' or ids is not None and r['id'] not in ids:
            continue
        if r['thieu']:
            loi.append(f"{r['kenh']}: {', '.join(r['thieu'])}")
        else:
            db.execute("UPDATE mkt_dang SET trang_thai='Chờ duyệt',ly_do='',ban=ban+1 WHERE id=?", (r['id'],))
            so += 1
    return dict(so=so, loi=loi)


def _ids(v):
    if not isinstance(v, list) or not 1 <= len(v) <= 100:
        raise Loi('Chọn ít nhất một bài')
    return [doc_int(i, 'Mã') for i in v]


def _dang(db, id_):
    r = one(db.execute(f'SELECT d.*, k.ten kenh, k.nen, b.chu_de FROM {TU_BAI} WHERE d.id=?', (doc_int(id_, 'Mã'),)))
    if not r:
        raise Loi('Không tìm thấy bài này', 404)
    return r


@route('POST', '/api/mkt/dang/gui', quyen=MAN)
def gui_duyet(x):
    ids = _ids(x.body.get('ids'))
    kq = _gui(x.db, _dang(x.db, ids[0])['bai_id'], set(ids))
    if not kq['so']:
        raise Loi('Chưa gửi được. ' + '. '.join(kq['loi']) if kq['loi'] else 'Bài này đã gửi duyệt rồi')
    return kq


@route('POST', '/api/mkt/dang/duyet', quyen='mkt_duyet')
def duyet(x):
    """ds [{id, ban}], dat: true = duyệt, false = trả lại kèm ly_do. ban để chắc chắn duyệt đúng bản vừa đọc."""
    ds, dat = x.body.get('ds'), x.body.get('dat') is True
    if not isinstance(ds, list) or not 1 <= len(ds) <= 100 or not all(isinstance(d, dict) for d in ds):
        raise Loi('Chọn ít nhất một bài')
    ly_do = chuoi(x.body.get('ly_do'), 500)
    if not dat and not ly_do:
        raise Loi('Ghi lý do trả lại để người viết biết sửa gì')
    for g in ds:
        r = _dang(x.db, g.get('id'))
        if r['trang_thai'] not in (('Chờ duyệt',) if dat else ('Chờ duyệt', 'Đã duyệt')):
            raise Loi(f"Bài ở kênh {r['kenh']} không còn chờ duyệt. Tải lại trang")
        if doc_int(g.get('ban'), 'Bản') != r['ban']:
            raise Loi(f"Bài ở kênh {r['kenh']} vừa được sửa. Mở lại để đọc bản mới rồi duyệt", 409)
        minh = mk.tu_duyet(x.db, _bai(x.db, r['bai_id']), x.user['id']) if dat else ''
        if minh == 'chan':
            raise Loi('Người viết không tự duyệt bài của mình. Nhờ người duyệt khác', 403)
        if dat:
            t = next(s['thieu'] for s in mk.soi_bai(x.db, _bai(x.db, r['bai_id'])) if s['id'] == r['id'])
            if t:
                raise Loi(f"{r['kenh']}: {', '.join(t)}")
        sua(x.db, 'mkt_dang', r['id'], dict(trang_thai='Đã duyệt', duyet_boi=x.user['id'], duyet_luc=bay_gio(), ly_do='', ban=r['ban'] + 1) if dat
            else dict(trang_thai='Chưa đăng', duyet_boi=None, duyet_luc='', ly_do=ly_do, ban=r['ban'] + 1))
        nhat_ky(x.db, x.user['id'], 'Duyệt bài đăng' if dat else 'Trả lại bài đăng', f"{r['chu_de']}, kênh {r['kenh']}" + (f'. {ly_do}' if ly_do and not dat else '') + ('. Tự duyệt bài mình viết vì không còn ai khác duyệt được' if minh else ''))
    return {'so': len(ds)}


@route('POST', '/api/mkt/dang/xong', quyen=MAN)
def da_dang(x):
    """id, link bài đã đăng, luc (trống = bây giờ). Chỉ bài đã duyệt."""
    r = _dang(x.db, x.body.get('id'))
    if r['trang_thai'] != 'Đã duyệt' and not (r['trang_thai'] == 'Đã đăng' and not r['link']):
        raise Loi('Bài này đã đánh dấu đăng rồi' if r['trang_thai'] == 'Đã đăng' else 'Bài chưa được duyệt nên chưa đăng được')
    link = mk.link(x.body.get('link'), 'Link bài đã đăng', True)
    trung = one(x.db.execute(f'SELECT b.chu_de FROM {TU_BAI} WHERE d.link=? AND d.id<>?', (link, r['id'])))
    if trung:
        raise Loi(f"Link này đã dùng cho bài \"{trung['chu_de']}\". Chép đúng link của bài vừa đăng")
    luc = doc_hen(x.body.get('luc')) or bay_gio()[:16]
    if luc > bay_gio()[:16]:
        raise Loi('Giờ đăng không được sau bây giờ')
    sua(x.db, 'mkt_dang', r['id'], dict(trang_thai='Đã đăng', link=link, dang_luc=r['dang_luc'] or luc, nguoi_dang=x.user['id'], ban=r['ban'] + 1))
    return {}


@route('POST', '/api/mkt/dang/lui', quyen='mkt_duyet')
def bo_da_dang(x):
    r = _dang(x.db, x.body.get('id'))
    if r['trang_thai'] != 'Đã đăng':
        raise Loi('Bài này chưa đánh dấu đăng')
    sua(x.db, 'mkt_dang', r['id'], dict(trang_thai='Đã duyệt', link='', dang_luc='', nguoi_dang=None, ban=r['ban'] + 1))
    nhat_ky(x.db, x.user['id'], 'Bỏ đánh dấu đã đăng', f"{r['chu_de']}, kênh {r['kenh']}")
    return {}


@route('POST', '/api/mkt/bai/xoa', quyen=MAN)
def xoa_bai(x):
    b = _bai(x.db, x.body.get('id'))
    if x.db.execute("SELECT 1 FROM mkt_dang WHERE bai_id=? AND trang_thai='Đã đăng'", (b['id'],)).fetchone():
        raise Loi('Bài đã đăng ở ít nhất một kênh nên giữ lại để tính số')
    sua(x.db, 'mkt_bai', b['id'], dict(xoa=1, updated=bay_gio()))
    nhat_ky(x.db, x.user['id'], 'Xóa bài đăng', b['chu_de'])
    return {}


# ---------- Kênh ----------
@route('POST', '/api/mkt/kenh/luu', quyen=MAN)
def luu_kenh(x):
    b, db = x.body, x.db
    d = dict(ten=chuoi(b.get('ten'), 80), nen=chuoi(b.get('nen'), 20), link=mk.link(b.get('link'), 'Link kênh'), phu_trach=_nhan_vien(db, b.get('phu_trach')),
             chi_tieu=doc_int(b.get('chi_tieu'), 'Chỉ tiêu bài mỗi ngày', 0, 50), trang_thai=chuoi(b.get('trang_thai'), 20) or mk.TT_KENH[0], ghi_chu=chuoi(b.get('ghi_chu'), 500))
    gio = [g for g in re.split(r'[,;\s]+', chuoi(b.get('gio'), 100)) if g]
    if any(not re.fullmatch(r'([01]?\d|2[0-3]):[0-5]\d', g) for g in gio):
        raise Loi('Giờ đăng ghi kiểu 11:30, 20:00')
    d['gio'] = ', '.join(sorted({g.zfill(5) for g in gio}))
    if not d['ten']:
        raise Loi('Nhập tên kênh')
    if d['nen'] not in mk.NEN:
        raise Loi('Chọn nền tảng')
    if d['trang_thai'] not in mk.TT_KENH:
        raise Loi('Chọn tình trạng kênh')
    kid = doc_int(b.get('id'), 'Kênh')
    if db.execute('SELECT 1 FROM mkt_kenh WHERE bo_dau(ten)=bo_dau(?) AND nen=? AND id<>?', (d['ten'], d['nen'], kid)).fetchone():
        raise Loi(f"Đã có kênh {mk.NEN[d['nen']]} tên \"{d['ten']}\"")
    if kid:
        if not db.execute('SELECT 1 FROM mkt_kenh WHERE id=?', (kid,)).fetchone():
            raise Loi('Không tìm thấy kênh', 404)
        sua(db, 'mkt_kenh', kid, d)
    else:
        kid = chen(db, 'mkt_kenh', {**d, 'thu_tu': db.execute('SELECT COALESCE(MAX(thu_tu),0)+1 FROM mkt_kenh').fetchone()[0]})
    page_so.cap(db)
    return {'id': kid, 'page_so': page_so.cho_giao_dien(db)}


@route('POST', '/api/mkt/kenh/xoa', quyen='mkt_duyet')
def xoa_kenh(x):
    kid = doc_int(x.body.get('id'), 'Kênh')
    if x.db.execute('SELECT 1 FROM mkt_dang WHERE kenh_id=?', (kid,)).fetchone():
        raise Loi('Kênh đã có bài nên không xóa. Chuyển sang Tạm ngưng nếu không dùng nữa')
    k = x.db.execute('SELECT ten, nen FROM mkt_kenh WHERE id=?', (kid,)).fetchone()
    if not k:
        raise Loi('Không tìm thấy kênh', 404)
    x.db.execute('DELETE FROM mkt_kenh WHERE id=?', (kid,))
    x.db.execute('DELETE FROM mkt_theo_doi WHERE kenh_id=?', (kid,))
    nhat_ky(x.db, x.user['id'], 'Xóa kênh', f"{mk.NEN.get(k['nen'], k['nen'])}: {k['ten']}")
    return {}


@route('POST', '/api/mkt/theo_doi/luu', quyen=MAN)
def luu_theo_doi(x):
    """ngay, ds [{kenh_id, so}]. Bỏ trống ô nào thì giữ nguyên ô đó."""
    ngay, ds = doc_ngay(x.body.get('ngay')), x.body.get('ds')
    if ngay > hom_nay():
        raise Loi('Chưa tới ngày này')
    if not isinstance(ds, list) or len(ds) > 200:
        raise Loi('Danh sách chưa đúng')
    co, n = {r[0] for r in x.db.execute('SELECT id FROM mkt_kenh')}, 0
    for d in ds:
        if not isinstance(d, dict) or d.get('so') in (None, ''):
            continue
        k = doc_int(d.get('kenh_id'), 'Kênh')
        if k not in co:
            raise Loi('Không tìm thấy kênh', 404)
        x.db.execute('INSERT INTO mkt_theo_doi(kenh_id,ngay,so) VALUES(?,?,?) ON CONFLICT(kenh_id,ngay) DO UPDATE SET so=excluded.so', (k, ngay, doc_int(d['so'], 'Người theo dõi', 0, 10**9)))
        n += 1
    if not n:
        raise Loi('Nhập số người theo dõi của ít nhất một kênh')
    return {'so': n}


@route('POST', '/api/mkt/cau_cam/luu', quyen='mkt_duyet')
def luu_cau_cam(x):
    ds = x.body.get('ds')
    if not isinstance(ds, list) or len(ds) > 300:
        raise Loi('Danh sách chưa đúng')
    ds = list(dict.fromkeys(s for c in ds if (s := ' '.join(chuoi(c, 100).split()))))
    cu = mk.cau_cam(x.db)
    x.db.execute("INSERT INTO settings(key,value) VALUES('mkt_cau_cam',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (json.dumps(ds, ensure_ascii=False),))
    them, bot = [c for c in ds if c not in cu], [c for c in cu if c not in ds]
    nhat_ky(x.db, x.user['id'], 'Sửa câu cấm', '. '.join(filter(None, [them and 'Thêm: ' + ', '.join(them), bot and 'Bỏ: ' + ', '.join(bot)])))
    return {'ds': ds}
