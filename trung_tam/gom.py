"""Gom số từng ngày của các dự án về Trung tâm, màn Tổng quan, và sao lưu hằng ngày."""
import calendar
import datetime as dt
import json
import logging
import os
import re
import sqlite3
import threading
import time

from . import du_an, nen, tai_khoan
from .nen import Loi, bay_gio, ghi, hom_nay, route, rows
from .noi import nen_tep

KHOA = ('khach_moi', 'don_moi', 'doanh_so', 'tien_giao', 'tien_thu', 'don_hoan', 'tien_hoan', 'lien_he')
NHIP = int(os.environ.get('HP_NHIP_GOM') or 300)  # giây
TU_DAU = '2020-01-01'
CU = 60  # giây: mở Tổng quan mà số cũ hơn thì lấy lại
_dang, _khoa = {}, threading.Lock()  # ma -> luồng đang lấy
_tu, _cho = {}, {}  # ma -> ngày bắt đầu của lượt đang lấy; ma -> ngày bắt đầu của lượt rộng hơn phải lấy tiếp


def _cong(ngay, n):
    return (dt.date.fromisoformat(ngay) + dt.timedelta(days=n)).isoformat()


def _lay(ma, tu):
    den, da = hom_nay(), du_an.theo_ma(ma)
    ngay, luc, a, kq = {}, bay_gio(), tu, {}
    while a <= den:  # dự án nhận tối đa khoảng 3 năm mỗi lần hỏi
        b = min(den, _cong(a, 999))
        kq = du_an.goi(ma, 'GET', f'/noi-bo/so-ngay?tu={a}&den={b}', cho=60)
        ngay.update({} if kq.get('chi_mau') else kq.get('ngay') or {})  # dự án mới có mỗi khách mẫu: chưa có số nào, không phải 0
        a = _cong(b, 1)
    khoa = sorted({k for o in ngay.values() for k in o if k in KHOA})
    # Ngày bằng 0 không cần lưu: dự án có nộp chỉ số đó (khoa) mà không có dòng nghĩa là 0
    ds = [(da['id'], n, k, float(v), luc) for n, o in ngay.items() if tu <= n <= den for k, v in o.items() if k in KHOA and isinstance(v, (int, float)) and v]
    with ghi() as d:
        d.execute('DELETE FROM so_ngay WHERE du_an_id=? AND ngay>=?', (da['id'], tu))
        d.executemany('INSERT INTO so_ngay VALUES(?,?,?,?,?)', ds)
        d.execute("""INSERT INTO so_nay(du_an_id,nay,ghi_chu,khoa,tu_nguon,luc,toan_bo) VALUES(?,?,?,?,?,?,?) ON CONFLICT(du_an_id) DO UPDATE SET
            nay=excluded.nay, ghi_chu=excluded.ghi_chu, khoa=excluded.khoa, tu_nguon=excluded.tu_nguon, luc=excluded.luc, toan_bo=COALESCE(excluded.toan_bo,toan_bo)""",
                  (da['id'], json.dumps((kq.get('nay') or {}) | {k: kq[k] for k in ('dich_vu', 'chi_mau') if kq.get(k)}, ensure_ascii=False), json.dumps(kq.get('ghi_chu') or {}, ensure_ascii=False), json.dumps(khoa),
                   str(kq.get('tu_nguon') or '')[:100], luc, luc if tu == TU_DAU else None))
        cu = d.execute('SELECT toan_bo FROM so_nay WHERE du_an_id=?', (da['id'],)).fetchone()[0] or ''
    if tu != TU_DAU and (kq.get('mau_xoa_luc') or '') >= (cu or '0'):
        lay(ma, TU_DAU)  # dự án vừa xóa khách mẫu: lấy lại cả số cũ đã lẫn mẫu, không chờ lượt đêm


def lay(ma, tu=None):
    """Lấy số ở luồng riêng. Mỗi dự án một lượt tại một lúc. Lượt đang chạy hẹp hơn thì lấy tiếp phần rộng hơn ngay sau đó, không bỏ.
    Trả luồng để ai cần thì chờ."""
    tu = tu or _cong(hom_nay(), -44)

    def chay_():
        a = tu
        while a:
            try:
                _lay(ma, a)
            except Loi as e:
                if e.code != 503:
                    logging.warning('Gom số %s: %s', ma, e.msg)
            except Exception:
                logging.exception('Gom số %s', ma)
            finally:
                with _khoa:
                    a = _cho.pop(ma, None)
                    if a:
                        _tu[ma] = a
                    else:
                        _dang.pop(ma, None)
                        _tu.pop(ma, None)
    with _khoa:
        t = _dang.get(ma)
        if not t:
            t = _dang[ma] = threading.Thread(target=chay_, daemon=True)
            _tu[ma] = tu
            t.start()
        elif tu < min(_tu[ma], _cho.get(ma, tu + '~')):
            _cho[ma] = tu
        return t


def _vong():
    tiep, lan_mo = 0, {}
    while True:
        try:
            den_luot = time.time() >= tiep
            if den_luot:
                tiep = time.time() + NHIP
                try:
                    sao_luu()
                except Exception:  # đầy ổ, bản sao hỏng: ghi Sổ lỗi, số của các dự án vẫn phải lấy tiếp
                    logging.exception('Sao lưu Trung tâm')
            for r in rows(nen.db().execute('SELECT d.ma,s.toan_bo FROM du_an d LEFT JOIN so_nay s ON s.du_an_id=d.id WHERE d.bat=1')):
                m = du_an.dang_chay(r['ma'])
                if not m:
                    continue
                vua_mo = lan_mo.get(r['ma']) != m.doi
                if vua_mo:
                    lan_mo[r['ma']] = m.doi
                if vua_mo or den_luot:
                    tai_khoan.khoa_bu(r['ma'])
                    # Mỗi đêm từ 2 giờ tính lại toàn bộ, vì đơn cũ vẫn có thể bị hoàn. Máy tắt đêm thì làm lúc mở
                    moc = dt.datetime.now() - dt.timedelta(hours=2)
                    lay(r['ma'], TU_DAU if (r['toan_bo'] or '') < f'{moc:%Y-%m-%d}T02' else None)
        except Exception:
            logging.exception('Vòng gom số')
        nen.nghi(1)


def chay():
    threading.Thread(target=_vong, daemon=True, name='gom').start()


def sao_luu(giu=30):
    d = os.path.join(os.path.dirname(nen.DB_PATH), 'sao-luu')
    tep = os.path.join(d, f'crm-{hom_nay()}.db')
    if nen_tep.co_ban(tep) or tai_khoan.chua_cai():
        return
    os.makedirs(d, exist_ok=True)
    b = sqlite3.connect(tep + '.tam')
    try:
        nen.db().backup(b)
        b.execute('PRAGMA journal_mode=DELETE')  # để mở xem bản sao không đẻ thêm tệp phụ cạnh nó
        tot = b.execute('PRAGMA quick_check(1)').fetchone()[0] == 'ok'
    finally:
        b.close()
    if not tot:
        raise RuntimeError('Bản sao lưu Trung tâm bị lỗi')
    nen_tep.nen(tep + '.tam', tep + nen_tep.GHI)
    for cu in nen_tep.cac_ban(os.path.join(d, 'crm-????-??-??.db'))[:-giu]:
        os.remove(cu)


# ---------- Tổng quan ----------
def ky_truoc(tu, den):
    """Kỳ so sánh, cùng cách tính với báo cáo trong dự án: từ mùng 1 thì so cùng ngày của tháng, quý, năm trước (đủ tháng so đủ tháng),
    còn lại (một ngày, 7 ngày) so đoạn liền trước dài bằng nhau."""
    a, b = dt.date.fromisoformat(tu), dt.date.fromisoformat(den)
    if a.day == 1 and a != b:
        lui = (b.year - a.year) * 12 + b.month - a.month + 1
        lui = 3 if lui == 2 else lui  # tháng thứ hai của quý vẫn so với quý trước

        def truoc(d, cuoi_thang):
            y, m = divmod(d.year * 12 + d.month - 1 - lui, 12)
            het = calendar.monthrange(y, m + 1)[1]
            return dt.date(y, m + 1, het if cuoi_thang else min(d.day, het)).isoformat()
        return truoc(a, False), truoc(b, b.day == calendar.monthrange(b.year, b.month)[1])
    n = (b - a).days + 1
    return (a - dt.timedelta(days=n)).isoformat(), (a - dt.timedelta(days=1)).isoformat()


def du_toi(luc, den):
    """Lượt gom lúc `luc` đã có trọn số tới hết ngày `den` chưa. Ngày đã qua thì phải gom từ hôm sau trở đi, hôm nay (hoặc sau đó) thì gom trong hôm nay.
    Chưa đủ thì số 0, số thiếu không được hiện hay cộng như số thật. Mọi màn của Trung tâm dùng chung phép xét này."""
    return bool(luc) and luc[:10] >= min(_cong(den, 1), hom_nay())


def co_phan(luc, ngay):
    """Lượt gom lúc `luc` đã chạm tới ngày này, dù có thể chưa trọn ngày. Không thì số của ngày đó là chưa biết."""
    return bool(luc) and luc[:10] >= ngay


def toi_luc(luc):
    """'số mới có tới 20:00 ngày 31/12', hoặc 'chưa lấy được số lần nào'."""
    return f'số mới có tới {luc[11:16]} ngày {luc[8:10]}/{luc[5:7]}' if luc else 'chưa lấy được số lần nào'


def _ngay(s, md):
    if not s:
        return md
    try:
        if re.fullmatch(r'\d{4}-\d\d-\d\d', s) and TU_DAU <= s <= hom_nay():
            return dt.date.fromisoformat(s).isoformat()
    except ValueError:
        pass
    raise Loi('Ngày chưa đúng')


@route('GET', '/tt/api/tong-quan', vai=('lanh_dao', 'ke_toan'))
def xem(x):
    """?tu=&den= . Trả ngay số đã gom; số cũ hơn 60 giây thì lấy tươi ở luồng riêng, chờ tối đa 0,8 giây."""
    return tong_quan(x)


def tong_quan(x, cho=.8):
    """cho: chờ số tươi tối đa bấy nhiêu giây. Dự án chưa có số nào thì luôn chờ 0,8 giây.
    Mỗi dự án: tat = Chủ hệ thống đã tắt, khác với đang bật mà chưa chạy; thieu_tu = ngày đầu tiên của kỳ chưa gom trọn, '' nếu đủ; du = đã gom đủ tới hết kỳ; chưa đủ thì hom_nay, ngay, và ky (khi cả kỳ chưa gom) là None chứ không phải 0. lech_ky: kỳ này còn thiếu nên đừng so tăng giảm; riêng dự án đã tắt từ trước cả kỳ so sánh thì vắng ở cả hai kỳ, phần còn lại vẫn so được."""
    nay = hom_nay()
    tu, den = _ngay(x.q.get('tu'), nay[:8] + '01'), _ngay(x.q.get('den'), nay)
    if tu > den or (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days > 366:
        raise Loi('Chọn khoảng ngày trong vòng một năm')
    ds = [d for d in du_an.danh_sach() if x.la('chu') or tai_khoan.la_thanh_vien(x.user['id'], d['ma'])]
    ds = [d for d in ds if d['trang_thai'] != 'thieu']
    vao = {d['ma'] for d in tai_khoan.du_an_cua(x.user['id'])}
    so = {r['du_an_id']: r for r in rows(x.db.execute('SELECT * FROM so_nay'))}
    gioi = (dt.datetime.now() - dt.timedelta(seconds=CU)).isoformat(timespec='seconds')
    luong = [lay(d['ma']) for d in ds if d['trang_thai'] == 'chay' and so.get(d['id'], {}).get('luc', '') < gioi]
    het = time.time() + (cho if all(d['id'] in so for d in ds) else .8)
    for t in luong:
        t.join(max(0, het - time.time()))
    if luong:
        so = {r['du_an_id']: r for r in rows(x.db.execute('SELECT * FROM so_nay'))}
    ttu, tden = ky_truoc(tu, den)
    n = (dt.date.fromisoformat(den) - dt.date.fromisoformat(tu)).days + 1
    ngay = [_cong(tu, i) for i in range(n)]

    def tong(did, a, b):
        return {r[0]: r[1] for r in x.db.execute('SELECT khoa,SUM(gia_tri) FROM so_ngay WHERE du_an_id=? AND ngay BETWEEN ? AND ? GROUP BY khoa', (did, a, b))}
    kq, dv = [], []
    for d in ds:
        s = so.get(d['id'])
        if d['loai'] == 'dich_vu':  # để riêng: các màn cộng doanh số, đơn, khách không bao giờ lẫn dự án không bán hàng
            dv.append({k: d[k] for k in ('ma', 'ten', 'mo_ta', 'trang_thai')} | {'logo': f"/tt/logo/{d['ma']}" if du_an.logo(d['ma']) else '', 'vao': d['ma'] in vao, 'tat': not d['bat'], 'luc': s['luc'] if s else '',
                      'so': json.loads(s['nay']).get('dich_vu') if s else None})
            continue
        khoa = json.loads(s['khoa']) if s else []
        ky, truoc, h = (({k: t.get(k, 0) for k in khoa}) for t in (tong(d['id'], tu, den), tong(d['id'], ttu, tden), tong(d['id'], nay, nay)))
        ban = [x.db.execute("SELECT COUNT(*) FROM so_ngay WHERE du_an_id=? AND khoa='doanh_so' AND gia_tri>0 AND ngay BETWEEN ? AND ?", (d['id'], *k)).fetchone()[0] for k in ((tu, den), (ttu, tden))]
        o = {k: [0] * n for k in ('doanh_so', 'don_moi', 'khach_moi') if k in khoa}
        for r in x.db.execute("SELECT ngay,khoa,gia_tri FROM so_ngay WHERE du_an_id=? AND ngay BETWEEN ? AND ? AND khoa IN('doanh_so','don_moi','khach_moi')", (d['id'], tu, den)):
            if r[1] in o:
                o[r[1]][(dt.date.fromisoformat(r[0]) - dt.date.fromisoformat(tu)).days] = r[2]
        luc = s['luc'] if s else ''
        du = du_toi(luc, den)
        if not du_toi(luc, nay):
            h = dict.fromkeys(khoa)
        if not co_phan(luc, tu):  # cả kỳ chưa gom được ngày nào
            ky = dict.fromkeys(khoa)
        if not co_phan(luc, ttu):
            truoc = dict.fromkeys(khoa)
        for k in o:
            o[k] = [v if co_phan(luc, i) else None for i, v in zip(ngay, o[k])]
        kq.append({'ma': d['ma'], 'ten': d['ten'], 'mo_ta': d['mo_ta'], 'logo': f"/tt/logo/{d['ma']}" if du_an.logo(d['ma']) else '', 'trang_thai': d['trang_thai'],
                   'vao': d['ma'] in vao, 'luc': luc, 'tat': not d['bat'], 'du': du, 'thieu_tu': '' if du else max(tu, luc[:10]), 'lech_ky': not du and bool(d['bat'] or co_phan(luc, ttu)), 'dang_lay': d['ma'] in _dang, 'nay': json.loads(s['nay']) if s else {}, 'hom_nay': h, 'ky': ky,
                   'truoc': truoc, 'truoc_thieu': ban[1] < ban[0] * .7, 'ngay': o,  # kỳ trước có bán quá ít ngày (dự án mới, dữ liệu chưa đủ) thì đem so sẽ ra mức tăng ảo
                   'ghi_chu': json.loads(s['ghi_chu']) if s else {}, 'tu_nguon': s['tu_nguon'] if s else ''})
    return {'tu': tu, 'den': den, 'truoc': [ttu, tden], 'ngay': ngay, 'ds': kq, 'dv': dv}
