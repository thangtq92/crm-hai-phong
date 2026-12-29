"""Lịch sử duyệt lệnh (thẻ thứ ba của Sổ yêu cầu): ai chuyển yêu cầu nào từ ngăn nào sang ngăn nào, lúc nào.

Từ bản có bảng yc_ls thì mỗi lần đổi ngăn được ghi ngay (yc_ls_ghi.py). Phần trước đó dựng lại một lần từ nhật ký hệ thống và dấu còn lại trên mục, đánh dấu cu=1; chỗ nào không còn dấu thì để trống, không đoán.
Đã xong không ai bấm: lấy từ dòng trong sổ ghi mã yêu cầu ở trường duyet."""
import datetime as dt
import json
import re

from . import nen, so_yeu_cau as S, yc_duyet as Y, yc_ls_ghi as G
from .nen import Loi, bay_gio, chuoi, ghi, one, route, rows, so_nguyen

NGAN = Y.TT | {'xoa': 'Đã xóa'}
NGUON = ('doc', 'so', 'claude', 'tay', 'nv')
LECH = 5  # giây: dấu trên mục và dòng nhật ký của cùng một lần bấm cách nhau không quá chừng này


# ---------- Dựng phần cũ ----------
def _doc_nhat_ky(t):
    """Chữ nhật ký -> (việc, [số yêu cầu]). Việc: mã ngăn, 'them', 'sua', hoặc None. Nhật ký cắt ở 1000 chữ nên mã cuối có thể cụt: bỏ."""
    if len(t) >= 1000:
        t = t.rsplit(',', 1)[0]
    # 'Chờ gọi Claude' là tên cũ của ngăn Chờ đội nhận, nhật ký các bản trước vẫn mang tên này
    dau = {ten + ': YC-': k for k, ten in Y.TT.items()} | {'Chờ gọi Claude: YC-': 'hang', 'Lấy lệnh gửi Claude: YC-': 'gui', 'Thêm YC-': 'them', 'Sửa YC-': 'sua', 'Xóa YC-': 'xoa'}
    viec = next((v for k, v in dau.items() if t.startswith(k)), None)
    so = [int(s) for s in re.findall(r'YC-(\d{1,9})\b', t)]
    return viec, so[:1] if viec in ('them', 'sua') else so


def dung_cu(nk, muc):
    """nk: [{boi, chu, luc}] từ cũ tới mới; muc: {id: dòng yc_muc} -> các dòng yc_ls. Mã của mục đã xóa hẳn có thể được dùng lại: việc xảy ra trước khi mục hiện nay được thêm là của mục cũ."""
    ra, dang, ai, co = [], {}, {}, {}  # co: {(khóa, ngăn): [lúc có dấu trong nhật ký]}
    giay = lambda a, b: abs((dt.datetime.fromisoformat(a) - dt.datetime.fromisoformat(b)).total_seconds())  # noqa: E731
    for n in nk:
        viec, so = _doc_nhat_ky(n['chu'] or '')
        for i in so if viec else ():
            m = muc.get(i)
            if m and n['luc'] < m['luc'] and giay(n['luc'], m['luc']) > LECH:
                m = None
            khoa = m['khoa'] if m else ''
            co.setdefault((khoa, 'hang' if viec == 'them' else viec), []).append(n['luc'])
            if viec == 'them' or ai.get(i) != khoa:
                ai[i], dang[i] = khoa, 'moi' if m and m['nguon'] != 'tay' else ''
            if viec == 'sua':  # sửa chữ của việc đã gửi thì về hàng chờ, nhật ký cũ không nói có sửa chữ hay không
                dang[i] = '' if dang[i] == 'gui' else dang[i]
                continue
            if viec == 'them':
                if not m:
                    dang[i] = ''
                    continue
                den = 'hang' if m['doi'] and giay(m['doi'], m['luc']) <= LECH else 'moi' if m['tt'] == 'moi' and not m['doi'] else ''
                dang[i] = den
                if not den:
                    continue
                ra.append((khoa, i, 'tay', '', den, n['boi'], n['luc'], 1))
                continue
            if dang[i] == viec != 'gui':
                continue
            ra.append((khoa, i, m['nguon'] if m else '', dang[i], viec, n['boi'], n['luc'], 1))
            dang[i] = viec
    # dấu còn trên mục mà nhật ký không có
    for i, m in muc.items():
        for luc, den, boi in ((m['doi'], 'hang' if m['tt'] == 'gui' else m['tt'], m['doi_boi']), (m['gui'], 'gui', None)):
            if luc and den in NGAN and not any(giay(luc, c) <= LECH for c in co.get((m['khoa'], den), [])):
                ra.append((m['khoa'], i, m['nguon'], 'hang' if den == 'gui' else '', den, boi, luc, 1))
    return sorted(ra, key=lambda r: r[6])


def khoi_tao():
    """Chạy sau yc_duyet.khoi_tao. Dựng phần cũ đúng một lần."""
    G.khoi_tao()
    if one(nen.db().execute("SELECT 1 FROM rieng WHERE khoa='yc_ls_tu'")):
        return
    with ghi() as d:
        nk = rows(d.execute("SELECT tai_khoan_id boi,chi_tiet chu,luc FROM nhat_ky WHERE viec='Sổ yêu cầu' ORDER BY id"))
        muc = {r['id']: r for r in rows(d.execute('SELECT * FROM yc_muc'))}
        d.executemany(f'INSERT INTO yc_ls({G.COT}) VALUES(?,?,?,?,?,?,?,?)', dung_cu(nk, muc))
        d.execute("INSERT OR REPLACE INTO rieng VALUES('yc_ls_tu',?)", (bay_gio(),))


# ---------- Đọc ----------
def _xong():
    """[[số yêu cầu, lúc xong]] theo sổ, lấy lần xong đầu tiên."""
    kq = {}
    for r in map(S.da_len, S.doc()):
        luc = r.get('xong_luc') or ''
        if r['tt'] == 'xong' and luc:
            for m in r.get('duyet', []):
                kq[int(m[3:])] = min(kq.get(int(m[3:]), luc), luc)
    return [[i, luc] for i, luc in kq.items()]


_BANG = """WITH ls AS (SELECT id,khoa,muc_id,nguon,tu,den,boi,luc,cu FROM yc_ls
    UNION ALL SELECT 0,m.khoa,m.id,m.nguon,COALESCE((SELECT l.den FROM yc_ls l WHERE l.khoa=m.khoa ORDER BY l.id DESC LIMIT 1),''),'xong',NULL,json_extract(j.value,'$[1]'),0
        FROM json_each(?) j JOIN yc_muc m ON m.id=json_extract(j.value,'$[0]') WHERE m.tt IN('hang','gui'))"""


def danh_sach(q, trang, moi):
    """q: {tu, den, ngan, tu_ngan, nguoi, nguon, tim}, đã kiểm. dem là số lượt sang từng ngăn theo mọi ô lọc trừ ngan."""
    d, dk, a = nen.db(), '1', [json.dumps(_xong())]
    a0 = list(a)
    for cot, v in (('l.luc>=?', q['tu']), ('l.luc<?', q['den'] and q['den'] + 'T99'), ('l.tu=?', q['tu_ngan']), ('l.boi=?', q['nguoi']), ('l.nguon=?', q['nguon'])):
        if v:
            dk += ' AND ' + cot
            a.append(v)
    if q['tim']:
        tim = S._khong_dau(q['tim'])
        khop = [r['khoa'] for r in d.execute('SELECT id,khoa,hoi FROM yc_muc') if tim in S._khong_dau(r['hoi']) or tim == Y.ma(r['id']).lower()]
        dk += " AND (l.khoa IN(SELECT value FROM json_each(?)) OR 'yc-'||l.muc_id=?)"
        a += [json.dumps(khop), tim]
    dem = {r['den']: r['n'] for r in d.execute(f'{_BANG} SELECT l.den,COUNT(*) n FROM ls l WHERE {dk} GROUP BY l.den', a)}
    tong = sum(dem.values())
    if q['ngan']:
        dk, tong = dk + ' AND l.den=?', dem.get(q['ngan'], 0)
        a.append(q['ngan'])
    ds = rows(d.execute(f"""{_BANG} SELECT l.muc_id,l.nguon,l.tu,l.den,l.boi,t.ten boi_ten,l.luc,l.cu,COALESCE(m.hoi,'') hoi,COALESCE(m.tt<>'xoa',0) con FROM ls l
        LEFT JOIN yc_muc m ON m.khoa=l.khoa AND l.khoa<>'' LEFT JOIN tai_khoan t ON t.id=l.boi WHERE {dk} ORDER BY l.luc DESC,l.id DESC,l.muc_id LIMIT ? OFFSET ?""", (*a, moi, (trang - 1) * moi)))
    nguoi = rows(d.execute('SELECT id,ten FROM tai_khoan WHERE id IN(SELECT boi FROM yc_ls) ORDER BY ten LIMIT 100'))
    tu = one(d.execute("SELECT gia_tri FROM rieng WHERE khoa='yc_ls_tu'"))
    return {'ds': [{k: v for k, v in r.items() if k != 'muc_id'} | {'ma': Y.ma(r['muc_id']), 'con': bool(r['con'])} for r in ds], 'tong': tong, 'trang': trang, 'moi': moi, 'dem': {k: dem.get(k, 0) for k in NGAN}, 'ten': NGAN, 'nguoi': nguoi,
            'tu_luc': tu['gia_tri'] if tu else '', 'co_cu': bool(one(d.execute('SELECT 1 FROM yc_ls WHERE cu=1 LIMIT 1'))), 'cho': one(d.execute("SELECT COUNT(*) n FROM yc_muc WHERE tt='moi'"))['n']}


def _ngay(v, ten):
    v = S._ngay(v, ten)
    try:
        return v and dt.date.fromisoformat(v).isoformat()
    except ValueError:
        raise Loi(f'{ten} chưa đúng') from None


def _chon(v, ds, ten):
    if v and v not in ds:
        raise Loi(f'{ten} chưa đúng')
    return v or ''


@route('GET', '/tt/api/so-yeu-cau/duyet/lich-su', vai=('chu',))
def xem(x):
    """?tu=&den= (ngày) &ngan= (sang ngăn) &tu_ngan= &nguoi=<id> &nguon=doc|so|claude|tay|nv &tim=&trang=&moi=
    -> {ds:[{ma, hoi, nguon, tu, den, boi, boi_ten, luc, cu, con}], tong, trang, moi, dem:{ngăn: số lượt}, ten, nguoi:[{id, ten}], tu_luc, co_cu, cho}. Ngày sai, ngăn lạ thì 400."""
    Y._quyen(x)
    q = {'tu': _ngay(x.q.get('tu'), 'Từ ngày'), 'den': _ngay(x.q.get('den'), 'Đến ngày'), 'ngan': _chon(x.q.get('ngan'), NGAN, 'Ngăn'), 'tu_ngan': _chon(x.q.get('tu_ngan'), NGAN, 'Ngăn'),
         'nguoi': so_nguyen(x.q['nguoi'], 'Người duyệt') if x.q.get('nguoi') else None, 'nguon': _chon(x.q.get('nguon'), NGUON, 'Nơi yêu cầu'), 'tim': chuoi(x.q.get('tim') or '', 80)}
    trang, moi = so_nguyen(x.q.get('trang') or 1, 'Trang'), so_nguyen(x.q.get('moi') or 20, 'Số dòng')
    if not 1 <= trang <= 10_000 or not 1 <= moi <= S.MOI_TOI_DA:
        raise Loi('Trang hoặc số dòng chưa đúng')
    return danh_sach(q, trang, moi)
