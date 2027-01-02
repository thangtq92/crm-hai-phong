"""Đưa việc của từng dự án vào chuông: mỗi phút hỏi dự án (GET /noi-bo/bao-tin, xem loi/crm/bao_tin.py), so với lần trước, chỉ báo khi có việc MỚI. Kèm tin nhắc việc đầu ngày và tóm tắt buổi sáng.

Việc đang mở: mỗi loại mỗi người một dòng tin sống. Thêm việc mới thì dòng đó lên đầu, bớt việc thì sửa số cho đúng, hết việc thì tự thành đã đọc.
Dự án tắt, chậm, bản cũ chưa có đường này thì bỏ qua lượt đó, tin cũ giữ nguyên."""
import datetime as dt
import json
import logging
import os
from urllib.parse import quote

from . import cai_dat_ht, cho_khach, cuu_don, du_an, gom, nen, tai_khoan, tep, thong_bao, trao_doi_ht
from .nen import Loi, bay_gio, ghi, hom_nay, rows

GIO = (0, 24) if os.environ.get('HP_TB_NHIP') else (7, 21)  # ngoài giờ này không hỏi; việc trong đêm gom lại báo một lần lúc 7 giờ sáng. Bài kiểm thì chạy cả ngày
SANG = 8  # giờ nhắc việc đầu ngày
SCHEMA = """
CREATE TABLE IF NOT EXISTS tb_du_an(ma TEXT PRIMARY KEY, moc TEXT NOT NULL DEFAULT '{}', nhan TEXT NOT NULL DEFAULT '{}') WITHOUT ROWID;
-- ids: các việc đã báo cho người này. luc: lần báo gần nhất, để không báo dồn
CREATE TABLE IF NOT EXISTS tb_theo(ma TEXT NOT NULL, khoa TEXT NOT NULL, tai_khoan_id INTEGER NOT NULL, ids TEXT NOT NULL, luc TEXT NOT NULL, PRIMARY KEY(ma, khoa, tai_khoan_id)) WITHOUT ROWID;
"""


def khoi_tao():
    nen.db().executescript(SCHEMA)


def _nguoi(ma):
    """{id trong dự án: id tài khoản} của người đang được vào dự án này."""
    return {r[0]: r[1] for r in nen.db().execute("""SELECT v.nguoi_id,v.tai_khoan_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id JOIN tai_khoan t ON t.id=v.tai_khoan_id
        WHERE d.ma=? AND v.mo=1 AND v.nguoi_id IS NOT NULL AND t.hoat_dong=1""", (ma,))}


def nhan_duoc(uid):
    """Các loại tin dự án có thể tới tài khoản này, theo quyền của họ ở từng dự án."""
    kq = set()
    for r in nen.db().execute("""SELECT b.nhan,v.nguoi_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id JOIN tb_du_an b ON b.ma=d.ma
            WHERE v.tai_khoan_id=? AND v.mo=1 AND v.nguoi_id IS NOT NULL AND d.bat=1""", (uid,)):
        kq |= {k for k, ds in json.loads(r['nhan']).items() if r['nguoi_id'] in ds}
    return kq


def tung_du_an(u, het=False):
    """[{ma, ten, ql, loai}] từng dự án mà tài khoản này nhận tin, xếp theo thứ tự LOAI. ql: đặt được luật thông báo của dự án (Chủ hệ thống, quản lý dự án).
    het: loai là mọi loại của dự án, không riêng loại tới được mình (màn đặt luật)."""
    chu, kq = u['vai_he_thong'] == 'chu', []
    for r in nen.db().execute("""SELECT d.ma,d.ten,b.nhan,v.nguoi_id FROM du_an d JOIN tb_du_an b ON b.ma=d.ma LEFT JOIN thanh_vien v ON v.du_an_id=d.id AND v.tai_khoan_id=? AND v.mo=1
            WHERE d.bat=1 AND (v.nguoi_id IS NOT NULL OR ?) ORDER BY d.thu_tu,d.id""", (u['id'], chu)):
        nhan = json.loads(r['nhan'])
        ql = chu or r['nguoi_id'] in nhan.get('_ql', ())
        co = {k for k, ds in nhan.items() if het and ql or r['nguoi_id'] in ds or chu and k in thong_bao.CHI_CHU} & thong_bao.THEO_DA
        if co & {'dv_khach', 'dv_tre', 'dv_duyet'}:
            co.add('dv_doi_tac')
        if r['nguoi_id'] is not None or het:
            co.add('ban_len')
        if not het and u['vai_he_thong'] in ('chu', 'lanh_dao'):
            co.discard('tom_tat')  # nhận một tin gộp mọi dự án, chỉnh ở phần chung
        if co or ql:
            kq.append({'ma': r['ma'], 'ten': r['ten'], 'ql': ql, 'loai': [k for k in thong_bao.LOAI if k in co]})
    return kq


# ---------- Một lượt hỏi ----------
def _duong(ma, v):
    v = str(v or '')
    return f'/{ma}/{v}' if v.startswith('#') else ''


def _dang_mo(ma, ten, t, ai):
    """Một việc đang mở, cho từng tài khoản. Trả các (khoa, tài khoản) còn việc. t['im']: chỉ giữ và sửa số dòng đang có, chưa báo việc mới (ngoài ca)."""
    khoa, ids = str(t['khoa']), {str(i) for i in t['ids']}
    dong = f'{ma}:{khoa}'
    for tk in ai:
        cu = nen.db().execute('SELECT ids,luc FROM tb_theo WHERE ma=? AND khoa=? AND tai_khoan_id=?', (ma, khoa, tk)).fetchone()
        da = set(json.loads(cu['ids'])) if cu else set()
        cho = cu and cu['luc'] > (dt.datetime.now() - dt.timedelta(minutes=t.get('nghi') or 0)).isoformat(timespec='seconds')
        moi = bool(ids - da) and not cho and not t.get('im')
        duong = _duong(ma, t.get('duong'))
        with ghi() as d:
            co = d.execute(f"UPDATE tb_tin SET tieu=?,nd=?,duong=?,nut=?{',luc=?' if moi else ''} WHERE tai_khoan_id=? AND gop=? AND doc=''",
                           (t['tieu'][:200], t['nd'][:2000], duong, t['nut'][:40], *((bay_gio(),) if moi else ()), tk, dong)).rowcount
            # Việc mới chưa tới lượt báo thì chưa ghi là đã báo, để lượt sau còn báo
            d.execute('INSERT OR REPLACE INTO tb_theo VALUES(?,?,?,?,?)', (ma, khoa, tk, json.dumps(sorted(ids if moi else ids & da)), bay_gio() if moi else cu['luc'] if cu else ''))
        if moi and not co:
            thong_bao.bao(t['loai'], [tk], t['tieu'], t['nd'], duong, t['nut'], ten, gop=dong)
    return {(khoa, tk) for tk in ai}


def nhan(ma, ten, kq, chi_cho=False):
    """Xử lý câu trả lời của một dự án. chi_cho: ngoài giờ hỏi, chỉ làm phần khách nhắn đang chờ, việc khác và mốc giữ nguyên tới sáng."""
    ng, con = _nguoi(ma), set()
    la = lambda t: t.get('loai') not in thong_bao.LOAI  # noqa: E731  dự án mới hơn Trung tâm: loại chưa biết thì bỏ qua
    ai = lambda t: {ng[i] for i in t['ai'] if i in ng} | (set(thong_bao.vai('chu')) if t.get('chu') else set())  # noqa: E731
    for t in kq['tin']:
        if not la(t):
            con |= _dang_mo(ma, ten, t, ai(t))
    if not kq.get('hong'):  # có phần tính lỗi thì chưa chắc đã hết việc
        for r in rows(nen.db().execute('SELECT khoa,tai_khoan_id tk FROM tb_theo WHERE ma=?', (ma,))):
            if (r['khoa'], r['tk']) not in con and (not chi_cho or r['khoa'] in cho_khach.KHOA):
                with ghi() as d:
                    d.execute("UPDATE tb_tin SET doc=? WHERE tai_khoan_id=? AND gop=? AND doc=''", (bay_gio(), r['tk'], f"{ma}:{r['khoa']}"))
                    d.execute('DELETE FROM tb_theo WHERE ma=? AND khoa=? AND tai_khoan_id=?', (ma, r['khoa'], r['tk']))
    if chi_cho:
        return
    # Ghi mốc TRƯỚC khi báo: tắt máy giữa chừng thì thà sót một tin còn hơn báo đôi
    with ghi() as d:
        d.execute('INSERT OR REPLACE INTO tb_du_an VALUES(?,?,?)', (ma, json.dumps(kq['moc']), json.dumps(kq['nhan'])))
    for t in kq['su_kien']:
        if not la(t):
            thong_bao.bao(t['loai'], ai(t), t['nhieu'].replace('{n}', str(t['n'])), t['nd'], _duong(ma, t['duong']), t['nut'], ten, gop=f"{ma}:{str(t.get('gop') or t['nhieu'])[:60]}", nhieu=t['nhieu'], cong=t['n'], giu_nd=True)
    trao_doi_ht.du_an(ma, ten, kq)
    nay = hom_nay()
    if dt.datetime.now().hour >= SANG or GIO[0] == 0:
        for t in kq['dau_ngay']:
            if not la(t):
                thong_bao.bao(t['loai'], [i for i in ai(t) if di_lam(nay, i)], t['tieu'], t['nd'], _duong(ma, t['duong']), t['nut'], ten, khoa=f'dau-ngay:{ma}:{nay}')


def soi():
    """Vòng nền gọi mỗi phút."""
    trong_gio = GIO[0] <= dt.datetime.now().hour < GIO[1]
    for r in rows(nen.db().execute('SELECT d.ma,d.ten,b.moc FROM du_an d LEFT JOIN tb_du_an b ON b.ma=d.ma WHERE d.bat=1 ORDER BY d.thu_tu,d.id')):
        chi_cho = not trong_gio and r['moc'] is not None
        if chi_cho and not cho_khach.con_ca(r['ma']) or not du_an.dang_chay(r['ma']):
            continue
        try:
            kq = du_an.goi(r['ma'], 'GET', '/noi-bo/bao-tin?moc=' + quote(r['moc'] or '{}', safe=''), cho=15)
            if not trong_gio:  # dự án mới gặp lần đầu giữa đêm: chỉ ghi nhận ai nhận được loại nào, sáng mới báo
                kq.update(tin=[], su_kien=[], dau_ngay=[])
            if chi_cho or trong_gio:
                cho_khach.them(kq, _nguoi(r['ma']), chi_cho)
            if trong_gio:
                cuu_don.them(kq, _nguoi(r['ma']))
            nhan(r['ma'], r['ten'], kq, chi_cho)
        except Loi:
            pass  # đang khởi động, đang chậm: phút sau hỏi lại
        except (KeyError, TypeError, ValueError, AttributeError):
            logging.exception('Tin của dự án %s chưa đúng', r['ma'])


# ---------- Ngày làm việc, tóm tắt buổi sáng ----------
def di_lam(ngay, tk=0):
    """Ngày công ty làm việc theo ca và ngày lễ. Có tk và người đó có hồ sơ thì theo ca của họ."""
    from . import ns_nen as N
    if N.db().execute('SELECT 1 FROM ngay_le WHERE ngay=?', (ngay,)).fetchone():
        return False
    n = N.cua({'id': tk}) if tk else None
    return bool(N.lich_ngay(N.ca_cua(n or {'ca_id': 0}), ngay))


def _ngay(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def _chu_ngay(d):
    t = dt.date.fromisoformat(d)
    return f"{'Chủ nhật' if t.weekday() == 6 else 'thứ ' + ('Hai', 'Ba', 'Tư', 'Năm', 'Sáu', 'Bảy')[t.weekday()]} {t.day}/{t.month}"


def _tien(n):
    return f'{round(n):,}đ'.replace(',', '.')


def _so_sanh(a, b):
    if not b:
        return ''
    p = round((a - b) * 100 / b)
    return ', bằng cùng kỳ tuần trước' if not p else f", {'tăng' if p > 0 else 'giảm'} {abs(p)}% so với cùng kỳ tuần trước"


def _so(tu, den):
    """{mã dự án: {chỉ số: tổng}} đã gom về Trung tâm."""
    kq = {}
    for r in nen.db().execute('SELECT d.ma,s.khoa,SUM(s.gia_tri) so FROM so_ngay s JOIN du_an d ON d.id=s.du_an_id WHERE d.bat=1 AND s.ngay BETWEEN ? AND ? GROUP BY 1,2', (tu, den)):
        kq.setdefault(r['ma'], {})[r['khoa']] = r['so']
    return kq


def _tom_dv(r, sep, nay):
    """Tóm tắt sáng của dự án Dịch vụ: tiến độ và việc đang chờ, không có tiền. Trả một câu để gộp vào tin của Ban lãnh đạo."""
    n = json.loads(r['nay'] or '{}').get('dich_vu') or {}
    if not n.get('tong'):
        return ''
    cho = [f'{n[k]} {t}' for k, t in (('cho_hp', tep.nhan.doi('chờ Hải Phong duyệt')), ('cho_khach', 'chờ khách duyệt'), ('tre', 'trễ hạn'), ('chua_giao', 'chưa giao ai')) if n.get(k)]
    cau = f"Xong {n['xong']} trên {n['tong']} hạng mục" + (f", {', '.join(cho)}" if cho else '') + '.'
    ai = {t for i, t in _nguoi(r['ma']).items() if i in json.loads(r['nhan'] or '{}').get('tom_tat', [])} - sep
    thong_bao.bao('tom_tat', ai, f"Tiến độ {r['ten']}", cau, f"/{r['ma']}/#dashboard", 'Xem tiến độ', r['ten'], khoa=f"tom-tat:{r['ma']}:{nay}")
    return f"{r['ten']}: {cau[0].lower()}{cau[1:]}"


def tom_tat(nay=None):
    """Quản lý nhận số của từng dự án mình phụ trách. Chủ hệ thống nhận một tin gộp mọi dự án, Ban lãnh đạo nhận một tin gộp các dự án mình tham gia, đúng như màn Tổng quan. Sau ngày nghỉ thì tính từ ngày làm gần nhất."""
    nay = nay or hom_nay()
    tu = den = _ngay(nay, -1)
    while not di_lam(tu) and tu > _ngay(nay, -10):
        tu = _ngay(tu, -1)
    dau, toi = ('Tóm tắt hôm qua', 'hôm qua') if tu == den else (f'Tóm tắt từ {_chu_ngay(tu)} tới hôm qua', f'từ {_chu_ngay(tu)} tới hôm qua')
    ky = 'ky=qua' if tu == den else f'ky=chon&tu={tu}&den={den}'  # mở đúng những ngày tin vừa cộng, để số trong tin bằng số trên màn
    s, truoc = _so(tu, den), _so(_ngay(tu, -7), _ngay(den, -7))
    dau_so = dict(nen.db().execute("SELECT du_an_id,MIN(ngay) FROM so_ngay WHERE khoa='doanh_so' GROUP BY 1").fetchall())
    da = rows(nen.db().execute('SELECT d.id,d.ma,d.ten,b.nhan,y.nay,y.luc,y.khoa FROM du_an d LEFT JOIN tb_du_an b ON b.ma=d.ma LEFT JOIN so_nay y ON y.du_an_id=d.id WHERE d.bat=1 ORDER BY d.thu_tu,d.id'))
    sep, muc = set(thong_bao.vai('chu', 'lanh_dao')), []
    dv = [r for r in da if du_an.loai(r['ma']) == 'dich_vu']
    da = [r for r in da if r not in dv]
    dong_dv = [(r['ma'], c) for r in dv if (c := _tom_dv(r, sep, nay))]
    for r in da:
        o, cu, khoa = s.get(r['ma'], {}), truoc.get(r['ma'], {}).get('doanh_so') or 0, json.loads(r['khoa'] or '[]')
        nhan_ = json.loads(r['nhan'] or '{}').get('tom_tat', [])
        ai = {t for i, t in _nguoi(r['ma']).items() if i in nhan_} - sep
        duong = f"/{r['ma']}/#dashboard?{ky}"
        if 'doanh_so' not in khoa or not gom.du_toi(r['luc'], den):  # chưa gom đủ thì không ghi 0đ, không cộng, không so
            muc.append({'ma': r['ma'], 'ten': r['ten'], 'thieu': True, 'dong': f"{r['ten']}: chưa có số {toi}."})
            vi = 'Dự án chưa nộp doanh số về Trung tâm' if r['luc'] and 'doanh_so' not in khoa else f'Chưa lấy đủ số của dự án, {gom.toi_luc(r["luc"])}'
            tin = f'{dau}: chưa có số', f'{vi}. Mở dự án để xem số lúc này.', duong
        else:
            ds, don, moi, hong = (int(o.get(k) or 0) if k in khoa else None for k in ('doanh_so', 'don_moi', 'khach_moi', 'don_hoan'))
            co_cu = bool(dau_so.get(r['id'])) and dau_so[r['id']] <= _ngay(tu, -7)  # tuần trước dự án chưa có đủ số thì không so
            muc.append({'ma': r['ma'], 'ten': r['ten'], 'thieu': False, 'ds': ds, 'cu': cu, 'so_duoc': bool(co_cu or not ds), 'dong': f"{r['ten']}: {_tien(ds)}" + ('' if don is None else f', {don} đơn') + (f', {hong} đơn khác đã hủy hoặc hoàn' if hong else '') + '.'})
            n = json.loads(r['nay'] or '{}')
            con = [f'{n[k]} {t}' for k, t in (('chua_giao_ai', 'khách chưa có ai nhận'), ('qua_han', 'việc quá hạn'), ('su_co_mo', 'sự cố chưa xong')) if n.get(k)]
            dem = [f'{v} {t}' for v, t in ((don, 'đơn'), (moi, 'khách mới')) if v is not None] + ([f'{hong} đơn khác lên {toi} đã hủy hoặc hoàn'] if hong else [])
            cau = (', '.join(dem) + (_so_sanh(ds, cu) if co_cu else '')).removeprefix(', ')
            tin = (f'{dau}: {_tien(ds)}', ' '.join(c for c in (cau and cau[0].upper() + cau[1:] + '.', f"Còn {', '.join(con)}." if con else '') if c), duong)
        trao_doi_ht.tom_tat(r['ma'], r['ten'], *tin)
        thong_bao.bao('tom_tat', ai, *tin, 'Xem số', r['ten'], khoa=f"tom-tat:{r['ma']}:{nay}")
    chu, nhom = set(thong_bao.vai('chu')), {}
    for uid in sep:  # ai tham gia cùng những dự án nào thì chung một tin
        nhom.setdefault(frozenset(r['ma'] for r in [*da, *dv] if uid in chu or tai_khoan.la_thanh_vien(uid, r['ma'])), set()).add(uid)
    for cua, ai in nhom.items():
        co, cau = [m for m in muc if m['ma'] in cua], [c for ma, c in dong_dv if ma in cua]
        if co or cau:
            thong_bao.bao('tom_tat', ai, *_tin_gop(dau, co, cau), f'tong-quan?{ky}', 'Xem tổng quan', 'Mọi dự án' if len(cua) == len(da) + len(dv) else 'Dự án của bạn', khoa=f'tom-tat:tat-ca:{nay}')


def _tin_gop(dau, co, dong_dv):
    """(tiêu đề, nội dung) của tin gộp nhiều dự án. co: các mục tom_tat() vừa tính."""
    if not co:  # chỉ tham gia dự án Dịch vụ: có tiến độ, không có doanh số
        return 'Tiến độ dự án', ' '.join(dong_dv)
    du, thieu = [m for m in co if not m['thieu']], [m['ten'] for m in co if m['thieu']]
    tong, cu = sum(m['ds'] for m in du), sum(m['cu'] for m in du)
    tieu = 'chưa có số' if not du else _tien(tong) + (f", chưa gồm {', '.join(thieu)}" if thieu else '')
    so = f'{len(du)} trên {len(co)} dự án có đủ số' if thieu else f'{len(co)} dự án' + (_so_sanh(tong, cu) if all(m['so_duoc'] for m in du) else '')
    return f'{dau}: {tieu}', f'{so}. ' + ' '.join([m['dong'] for m in co] + dong_dv)


def sang():
    """Vòng nền gọi mỗi phút: tới giờ đã chọn, ngày làm việc thì gửi. Khóa theo ngày nên gọi lại không gửi đôi; máy mở muộn sau trưa thì thôi."""
    gio = cai_dat_ht.lay()['tom_tat']
    if gio and gio <= dt.datetime.now().hour < 12 and nen.hom_nay() != _da_gui[0] and di_lam(hom_nay()):
        _da_gui[0] = hom_nay()
        tom_tat()


_da_gui = ['']
