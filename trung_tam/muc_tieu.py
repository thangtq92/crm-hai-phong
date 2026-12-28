"""Mục tiêu theo năm, quý: bảng dữ liệu, tiến độ, ai thấy số nào, màn xem. Điểm mục tiêu KHÔNG đi vào lương.
Mọi người đều thấy mục tiêu và phần trăm; con số của một dự án chỉ người thuộc dự án đó, người đứng tên và Chủ hệ thống thấy. Mục tiêu cá nhân chỉ người đó và cấp trên thấy.
Đặt, sửa, đề xuất ở mt_luu.py; cây và chi tiết ở mt_cay.py; số tự lấy ở mt_so.py; mốc, dự báo ở mt_nhip.py; việc ở giao_viec.py."""
from . import du_an, mt_nhip, mt_so, nen, tai_khoan
from . import ns_nen as N
from .nen import Loi, nhat_ky, one, route, rows, so_nguyen

DAT = ('lanh_dao',)  # Chủ hệ thống luôn được
CAP = {'cty': 'Công ty', 'da': 'Dự án', 'ph': 'Phòng', 'ng': 'Cá nhân'}
SCHEMA = """
CREATE TABLE IF NOT EXISTS muc_tieu(
  id INTEGER PRIMARY KEY, quy TEXT NOT NULL, ten TEXT NOT NULL, ai INTEGER NOT NULL REFERENCES tai_khoan(id), bo INTEGER NOT NULL DEFAULT 0, tao TEXT NOT NULL, tao_boi INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS mt_quy ON muc_tieu(quy) WHERE bo=0;
-- nguon rỗng = nhập tay; ma rỗng = mọi dự án
CREATE TABLE IF NOT EXISTS ket_qua(
  id INTEGER PRIMARY KEY, muc_tieu_id INTEGER NOT NULL REFERENCES muc_tieu(id), ten TEXT NOT NULL, dau REAL NOT NULL, dich REAL NOT NULL, dv TEXT NOT NULL DEFAULT '',
  ai INTEGER NOT NULL REFERENCES tai_khoan(id), nguon TEXT NOT NULL DEFAULT '', ma TEXT NOT NULL DEFAULT '', thu_tu INTEGER NOT NULL DEFAULT 0, bo INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS kq_mt ON ket_qua(muc_tieu_id);
CREATE INDEX IF NOT EXISTS kq_ai ON ket_qua(ai) WHERE bo=0;
CREATE TABLE IF NOT EXISTS ket_qua_so(kq_id INTEGER NOT NULL REFERENCES ket_qua(id), ngay TEXT NOT NULL, gia_tri REAL NOT NULL, luc TEXT NOT NULL, ai INTEGER, PRIMARY KEY(kq_id, ngay)) WITHOUT ROWID;
-- Mốc của kết quả cộng dồn: ky là tháng '2027-01' (mục tiêu quý) hoặc quý '2027-1' (mục tiêu năm). Không có dòng nào thì chia đều
CREATE TABLE IF NOT EXISTS mt_moc(kq_id INTEGER NOT NULL REFERENCES ket_qua(id), ky TEXT NOT NULL, dich REAL NOT NULL, PRIMARY KEY(kq_id, ky)) WITHOUT ROWID;
-- Phiếu rà hằng tuần. tuan = thứ Hai; tin: 1 đỏ, 2 vàng, 3 xanh
CREATE TABLE IF NOT EXISTS mt_ra(muc_tieu_id INTEGER NOT NULL REFERENCES muc_tieu(id), tuan TEXT NOT NULL, ai INTEGER NOT NULL REFERENCES tai_khoan(id), tin INTEGER NOT NULL,
  vuong TEXT NOT NULL DEFAULT '', toi TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL, PRIMARY KEY(muc_tieu_id, tuan, ai)) WITHOUT ROWID;
"""
# quy: '2027-1' là quý, '2027-0' là cả năm. bo: 0 đang có hiệu lực, 1 đã bỏ, 2 đề xuất chờ duyệt, 3 bị trả lại; mọi nơi lọc bo=0 nên đề xuất chưa có hiệu lực ở đâu cả.
# cap: cty, da, ph, ng. cha_id: góp vào mục tiêu nào. ma, phong_id: phạm vi. nguoc: giả định lúc tính ngược (JSON). ban: tăng mỗi lần sửa, chống hai người sửa chồng.
# gop: góp vào kết quả nào của mục tiêu cha. giu: 1 không vượt quá đích, 2 không thấp hơn đích. rieng: 1 chỉ tính phần của người hoặc phòng đứng tên
THEM_COT = {'muc_tieu': (('cha_id', 'INTEGER REFERENCES muc_tieu(id)'), ('cap', "TEXT NOT NULL DEFAULT 'cty'"), ('ma', "TEXT NOT NULL DEFAULT ''"), ('phong_id', 'INTEGER'), ('vi_sao', "TEXT NOT NULL DEFAULT ''"),
                         ('nguoc', "TEXT NOT NULL DEFAULT ''"), ('ban', 'INTEGER NOT NULL DEFAULT 0'), ('tra', "TEXT NOT NULL DEFAULT ''"), ('duyet_boi', 'INTEGER')),
            'ket_qua': (('gop', 'INTEGER REFERENCES ket_qua(id)'), ('giu', 'INTEGER NOT NULL DEFAULT 0'), ('rieng', 'INTEGER NOT NULL DEFAULT 0'))}
CHI_MUC = """
CREATE INDEX IF NOT EXISTS mt_cha ON muc_tieu(cha_id) WHERE cha_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS mt_cho ON muc_tieu(bo, tao_boi) WHERE bo>1;
CREATE INDEX IF NOT EXISTS kq_gop ON ket_qua(gop) WHERE gop IS NOT NULL;
"""
COT = """SELECT k.*,m.quy,m.ten mt_ten,m.ai mt_ai,m.cap,m.ma mt_ma,m.phong_id,m.cha_id,(SELECT gia_tri FROM ket_qua_so s WHERE s.kq_id=k.id ORDER BY ngay DESC LIMIT 1) nay,(SELECT luc FROM ket_qua_so s WHERE s.kq_id=k.id ORDER BY ngay DESC LIMIT 1) luc
    FROM ket_qua k JOIN muc_tieu m ON m.id=k.muc_tieu_id WHERE k.bo=0 AND m.bo=0"""


def khoi_tao():
    d = nen.db()
    d.executescript(SCHEMA)
    for bang, cot in THEM_COT.items():
        co = {r['name'] for r in d.execute(f'PRAGMA table_info({bang})')}
        for ten, kieu in cot:
            if ten not in co:
                d.execute(f'ALTER TABLE {bang} ADD COLUMN {ten} {kieu}')
    d.executescript(CHI_MUC)


def nguoi(ids=None):
    """{id tài khoản: {id, ten, anh, gioi, chuc, mo}} để hiện. ids bỏ trống: mọi tài khoản đang hoạt động."""
    chuc = {r[0]: r[1] for r in N.db().execute('SELECT tai_khoan_id,chuc_danh FROM nhan_vien WHERE tai_khoan_id IS NOT NULL')}
    ds = rows(nen.db().execute('SELECT id,ten,anh,gioi,vai_he_thong vai,hoat_dong mo FROM tai_khoan ORDER BY ten'))
    return {t['id']: {k: t[k] for k in ('id', 'ten', 'anh', 'gioi', 'mo')} | {'chuc': chuc.get(t['id']) or (nen.VAI[t['vai']] if t['vai'] != 'thanh_vien' else '')} for t in ds if (t['mo'] if ids is None else t['id'] in ids)}


# ---------- Tiến độ ----------
def phan_tram(k):
    """Cộng dồn: đã được bao nhiêu phần của đích, tính từ 0. Tỷ lệ, số nhập tay: đi được bao nhiêu phần đường từ đầu kỳ tới đích, đúng cả khi đích thấp hơn đầu kỳ.
    Giới hạn (giu): 100 là còn trong mức, thấp hơn là đang vượt ra ngoài."""
    nay, dich, dau = k['nay'], k['dich'], 0 if mt_nhip.la_cong(k) else k['dau']
    if nay is None:
        return None
    if k['giu']:
        lech = (nay - dich if k['giu'] == 1 else dich - nay) / (abs(dich) or 1)
        return 100 if lech <= 0 else max(0, min(99, round(100 - lech * 100)))
    return 100 if dich == dau else max(0, min(100, round((nay - dau) * 100 / (dich - dau))))


def muc(p, quy, nhip=None):
    if N.nay() < mt_so.khoang(quy)[0]:
        return 'sau'
    n = mt_so.nhip(quy) if nhip is None else nhip
    return 'chua' if p is None else 'kip' if p >= n - 4 else 'cham' if p >= n * .6 else 'nguy'


def muc_kq(p, k, nhip):
    """Mức của một kết quả. Giới hạn thì không theo nhịp thời gian: trong mức là được, vượt tới một phần mười là hơi chậm."""
    m = muc(p, k['quy'], nhip)
    return ('kip' if p == 100 else 'cham' if p >= 90 else 'nguy') if k['giu'] and m not in ('sau', 'chua') else m


def gop_muc_tieu(kq, quy):
    """(phần trăm, mức, số kết quả chưa có số) của cả mục tiêu. Giới hạn không cộng vào phần trăm, nhưng vượt mức thì mục tiêu không còn là kịp nhịp."""
    tinh = [k for k in kq if not k['giu']] or kq
    co = [k for k in tinh if k['p'] is not None]
    p = round(sum(k['p'] for k in co) / len(co)) if co else None
    m = muc(p, quy, sum(k['nhip'] for k in co) / len(co) if co else None)
    return p, 'cham' if m == 'kip' and any(k['giu'] and k['muc'] in ('cham', 'nguy') for k in kq) else m, len(tinh) - len(co)


# ---------- Ai thấy gì ----------
def xem_so(u):
    """Hàm: người này có được thấy con số của kết quả k không. Số nhập tay của mục tiêu một dự án cũng là số của dự án đó."""
    if u['vai_he_thong'] == 'chu':
        return lambda k: True
    cua = {r[0] for r in nen.db().execute('SELECT d.ma FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.tai_khoan_id=? AND v.mo>0', (u['id'],))}
    het = set(mt_so.cac_du_an('')) <= cua

    def thay(k):
        if u['id'] in (k['ai'], k['mt_ai']):
            return True
        ma = k['ma'] if k['nguon'] else k['mt_ma']
        return ma in cua if ma else het if k['nguon'] else True
    return thay


def thay_mt(u):
    """Hàm: người này có thấy mục tiêu m không. Mục tiêu cá nhân chỉ người đó, cấp trên, người giữ mục tiêu cha thấy."""
    if u['vai_he_thong'] in ('chu', *DAT):
        return lambda m: True
    from . import giao_viec
    duoi = giao_viec.duoi(u) | {u['id']}
    return lambda m: m['cap'] != 'ng' or m['ai'] in duoi or m.get('cha_ai') == u['id']


def _nhap_duoc(u, k):
    return not k['nguon'] and (u['vai_he_thong'] in ('chu', *DAT) or u['id'] in (k['ai'], k['mt_ai']))


def hien(ds, u, ng=None):
    """Kết quả trả cho trình duyệt: thêm phần trăm, mức nhịp, giấu số nếu người xem không thuộc dự án."""
    thay, ten, nhip = xem_so(u), {r[0]: r[1] for r in nen.db().execute('SELECT ma,ten FROM du_an')}, mt_nhip.nhip(ds)
    ng, kq = ng or nguoi({k['ai'] for k in ds}), []
    for k in ds:
        p, an, n = phan_tram(k), not thay(k), nhip[k['id']]
        kq.append({i: k[i] for i in ('id', 'muc_tieu_id', 'ten', 'dv', 'nguon', 'ma', 'quy', 'mt_ten', 'giu', 'rieng', 'gop')} | {'ai': ng.get(k['ai']), 'p': p, 'muc': muc_kq(p, k, n), 'an': an, 'luc': k['luc'], 'nhap': _nhap_duoc(u, k),
                  'nhip': n, 'cong': mt_nhip.la_cong(k), 'du_an': ten.get(k['ma'], k['ma']) if k['ma'] else '', 'nguon_ten': mt_so.NGUON[k['nguon']][0] if k['nguon'] in mt_so.NGUON else '',
                  'loi': mt_so.ly_do(k['id']) if k['nguon'] and not an else ''} | {i: None if an else k[i] for i in ('dau', 'dich', 'nay')})
    return kq


def cua_nguoi(ids, quy=None):
    """Các kết quả của quý đang chạy mà những người này đứng tên."""
    ids = list(ids)
    return rows(nen.db().execute(f"{COT} AND m.quy=? AND k.ai IN({','.join('?' * len(ids))}) ORDER BY m.id,k.thu_tu,k.id", (quy or mt_so.quy_cua(N.nay()), *ids)))


# ---------- Xem ----------
def quy_mo(q):
    """Quý mở lên đầu tiên. Quý này chưa đặt gì mà quý sau đã đặt, hoặc quý sắp hết, thì mở quý sau."""
    if q:
        return mt_so.doc_ky(q)
    nay = mt_so.quy_cua(N.nay())
    sau, co = mt_so.cong_quy(nay, 1), {r[0] for r in nen.db().execute('SELECT DISTINCT quy FROM muc_tieu WHERE bo=0')}
    return sau if nay not in co and (sau in co or mt_so.nhip(nay) >= 78) else nay


def doc_mt(quy):
    """Các mục tiêu của những kỳ này, kèm tên phòng, người giữ mục tiêu cha. Mỗi phạm vi tối đa 3 mục tiêu một quý nên không cần phân trang; chặn 400 để an toàn."""
    ds = rows(nen.db().execute(f"SELECT m.*,c.ai cha_ai FROM muc_tieu m LEFT JOIN muc_tieu c ON c.id=m.cha_id WHERE m.bo=0 AND m.quy IN({','.join('?' * len(quy))}) ORDER BY m.quy,m.id LIMIT 400", quy))
    phong = {r[0]: r[1] for r in N.db().execute('SELECT id,ten FROM phong')} if any(m['phong_id'] for m in ds) else {}
    return [m | {'phong': phong.get(m['phong_id'], '')} for m in ds]


def mot_mt(u, id_):
    """Một mục tiêu đang có hiệu lực mà người này được thấy."""
    m = one(nen.db().execute('SELECT m.*,c.ai cha_ai FROM muc_tieu m LEFT JOIN muc_tieu c ON c.id=m.cha_id WHERE m.bo=0 AND m.id=?', (so_nguyen(id_, 'Mục tiêu'),)))
    if not m or not thay_mt(u)(m):
        raise Loi('Không tìm thấy mục tiêu này', 404)
    return m


def dem_viec(quy):
    """{id kết quả: {mo, xong, tre}} việc đang gắn với các kết quả của những kỳ này."""
    return {r['kq_id']: {'mo': r['mo'], 'xong': r['xong'], 'tre': r['tre']} for r in nen.db().execute(f"""SELECT v.kq_id,SUM(v.tt<3) mo,SUM(v.tt=3) xong,SUM(v.tt<2 AND v.han<?) tre FROM giao_viec v JOIN ket_qua k ON k.id=v.kq_id JOIN muc_tieu m ON m.id=k.muc_tieu_id
        WHERE v.bo=0 AND m.quy IN({','.join('?' * len(quy))}) GROUP BY 1""", (N.nay(), *quy))}


def day_du(u, quy):
    """(các mục tiêu người này thấy, kèm kq đã hiện; người theo mã; các dòng kết quả gốc)."""
    thay = thay_mt(u)
    mt = [m for m in doc_mt(quy) if thay(m)]
    co = {m['id'] for m in mt}
    goc = [k for k in rows(nen.db().execute(f"{COT} AND m.quy IN({','.join('?' * len(quy))}) ORDER BY k.thu_tu,k.id", quy)) if k['muc_tieu_id'] in co]
    viec, ng = dem_viec(quy), nguoi({i['ai'] for i in (*mt, *goc)})
    theo = {}
    for k in hien(goc, u, ng):
        theo.setdefault(k['muc_tieu_id'], []).append(k | {'viec': viec.get(k['id'], {'mo': 0, 'xong': 0, 'tre': 0})})
    ten = {r[0]: r[1] for r in nen.db().execute('SELECT ma,ten FROM du_an')}
    for m in mt:
        m['kq'] = theo.get(m['id'], [])
        m['p'], m['muc'], m['thieu'] = gop_muc_tieu(m['kq'], m['quy'])
        m['du_an'], m['ai_id'], m['ai'] = ten.get(m['ma'], '') if m['ma'] else '', m['ai'], ng.get(m['ai'])
    return mt, ng, goc


CHO_MAN = ('id', 'ten', 'ai', 'kq', 'p', 'muc', 'thieu', 'quy', 'cap', 'cha_id', 'ma', 'du_an', 'phong_id', 'phong', 'vi_sao', 'ban')


@route('GET', '/tt/api/muc-tieu')
def xem(x):
    """?quy=2027-1. Mọi mục tiêu của quý mà người xem được thấy."""
    quy, sua_duoc = quy_mo(x.q.get('quy')), x.la('chu', *DAT)
    mt = [{k: m[k] for k in CHO_MAN} for m in day_du(x.user, (quy,))[0]]
    tu, den = mt_so.khoang(quy)
    nay = mt_so.quy_cua(N.nay())
    return {'quy': quy, 'nay': nay, 'tu': tu, 'den': den, 'nhip': mt_so.nhip(quy), 'ds': mt, 'sua': sua_duoc, 'tuan': N.nay() if nay == quy else ''} | (de_dat(x) if sua_duoc else {})


# ---------- Dữ liệu để đặt ----------
def du_an_dat(x, dv=False):
    """Các dự án người này được lấy số; thêm 'mọi dự án' nếu thuộc hết. dv=True: dự án Dịch vụ."""
    ds = [d for d in du_an.danh_sach() if d['bat'] and (d['loai'] == 'dich_vu') == dv and (x.la('chu') or tai_khoan.la_thanh_vien(x.user['id'], d['ma']))]
    return [{'ma': d['ma'], 'ten': d['ten']} for d in ds], len(ds) == len(mt_so.cac_du_an('', dv)) and bool(ds)


def de_dat(x):
    """Dữ liệu cho hộp đặt mục tiêu: người, dự án, nguồn số."""
    (ds, het), (dv, _) = du_an_dat(x), du_an_dat(x, True)
    nguon = [{'khoa': k, 'ten': v[0], 'dv': v[1], 'cong': v[2], 'mo': v[3], 'loai': 'dich_vu' if k in mt_so.DV else 'ban_le', 'nhom': mt_so.NHOM.get(k, 'dan'), 'xuong': k in mt_so.XUONG, 'rieng': k in mt_so.RIENG}
             for k, v in mt_so.NGUON.items() if (dv if k in mt_so.DV else ds)]
    return {'nguoi': list(nguoi().values()), 'du_an': ds, 'du_an_dv': dv, 'moi_du_an': het, 'nguon': nguon}


def doc_nguon(x, nguon, ma):
    nguon, ma = str(nguon or ''), str(ma or '')
    if not nguon:
        return '', ''
    ds, het = du_an_dat(x, nguon in mt_so.DV)
    if nguon not in mt_so.NGUON or not (ma in {d['ma'] for d in ds} if ma else het and nguon not in mt_so.DV):
        raise Loi('Chọn lại nguồn số và dự án cho kết quả này')
    return nguon, ma


@route('GET', '/tt/api/muc-tieu/so', vai=DAT)
def thu_so(x):
    """Số quý trước và quý này của một chỉ số, để điền sẵn mức đầu quý. ?nguon=&ma=&quy="""
    nguon, ma = doc_nguon(x, x.q.get('nguon'), x.q.get('ma'))
    quy, nay = mt_so.doc_ky(x.q.get('quy')), N.nay()
    kq = {}
    for ten, q in (('truoc', mt_so.cong_quy(quy, -1)), ('nay', quy)):
        tu, den = mt_so.khoang(q)
        kq[ten] = None if tu > nay or nguon == 'mua_lai' and den < nay else mt_so.tinh(nguon, ma, tu, min(den, nay))[0]
    return kq


def so(v, ten):
    if type(v) not in (int, float) or not abs(v) <= 1e12:
        raise Loi(ten + ' phải là con số')
    return round(float(v), 3)


def mot_kq(u, id_):
    """Một kết quả đang có hiệu lực mà người này được thấy."""
    k = one(nen.db().execute(f'{COT} AND k.id=?', (so_nguyen(id_, 'Kết quả'),)))
    if not k or not thay_mt(u)({'cap': k['cap'], 'ai': k['mt_ai'], 'cha_ai': _cha_ai(k)}) and k['ai'] != u['id']:
        raise Loi('Không tìm thấy kết quả này', 404)
    return k


def _cha_ai(k):
    r = k['cha_id'] and nen.db().execute('SELECT ai FROM muc_tieu WHERE id=?', (k['cha_id'],)).fetchone()
    return r[0] if r else None


@route('POST', '/tt/api/muc-tieu/nhap')
def nhap(x):
    """{id, gia_tri}: số mới nhất của một kết quả nhập tay. Người đứng tên, người chịu trách nhiệm mục tiêu, Giám đốc, Chủ hệ thống."""
    k = mot_kq(x.user, x.body.get('id'))
    if k['nguon']:
        raise Loi('Kết quả này CRM tự lấy số, không nhập tay')
    if not _nhap_duoc(x.user, k):
        raise Loi('Chỉ người đứng tên kết quả này nhập được số', 403)
    v, (tu, den) = so(x.body.get('gia_tri'), 'Con số'), mt_so.khoang(k['quy'])
    if N.nay() < tu:
        raise Loi('Quý chưa bắt đầu, chưa nhập được số')
    mt_so.dat(k['id'], min(N.nay(), den), v, x.user['id'])
    nhat_ky(x.user['id'], 'Nhập số mục tiêu', f"{k['ten']}: {v:g} {k['dv']}".strip())
