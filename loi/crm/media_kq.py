"""Phòng Media, kết quả: phiên bản video (link và ảnh bìa nhỏ), nhận xét theo giây, duyệt, đưa vào lịch đăng, nhập số, công thức nào đang thắng."""
import json
from urllib.parse import urlsplit

from . import du_an, media_nghe, media_tep, media_viec
from . import media as M
from .core import Loi, bay_gio, chen, chuoi, doc_gio, doc_int, doc_ngay, hom_nay, nhat_ky, one, rows, sua

CHO, DUYET, SUA = range(3)
TT = ['Chờ xem', 'Đã duyệt', 'Yêu cầu sửa']
DU_KET_LUAN = 5  # dưới từng này video thì không kết luận công thức nào thắng
# Phải trả lời đủ trước khi duyệt video
NGUON = {'hinh': ('Hình lấy từ đâu', {'tu_quay': 'Đội tự quay, tự chụp', 'khach_cho': 'Khách gửi, đã đồng ý cho dùng', 'mua': 'Mua hoặc kho có phép', 'ai': 'Tạo bằng AI'}),
         'nhac': ('Nhạc lấy từ đâu', {'kho': 'Kho nhạc thương mại của nền tảng', 'mua': 'Mua hoặc được phép dùng', 'khong': 'Không có nhạc'}),
         'giong': ('Giọng đọc của ai', {'nguoi': 'Người thật, đã đồng ý', 'ai': 'Giọng AI được phép dùng', 'khong': 'Không có giọng đọc'}),
         'nguoi_that': ('Người thật trong hình', {'khong': 'Không có ai', 'dong_y': 'Có, đã đồng ý bằng chữ'}),
         'ai': ('AI tạo người hoặc cảnh như thật', {'khong': 'Không', 'co': 'Có, sẽ gắn nhãn nội dung AI khi đăng'})}
SO = (('xem', 'Lượt xem'), ('bam', 'Lượt bấm'), ('tin', 'Tin nhắn'), ('don', 'Đơn'), ('chi', 'Tiền chi'))
KENH_DV = {'linkedin': 'in', 'zalo': 'zalo', 'web': 'web', 'tiktok': 'tt', 'facebook': 'fb', 'youtube': 'yt'}  # khóa kênh, hoặc nền tảng của kênh -> kênh ở Lịch nội dung


def cua(db, bai_id):
    ds = rows(db.execute('SELECT * FROM md_kq WHERE bai_id=? ORDER BY phien DESC', (bai_id,)))
    gop = {}
    for g in rows(db.execute('SELECT g.* FROM md_gop g JOIN md_kq k ON k.id=g.kq_id WHERE k.bai_id=? ORDER BY g.giay IS NULL,g.giay,g.id', (bai_id,))):
        gop.setdefault(g['kq_id'], []).append(g)
    for k in ds:
        k['nguon'], k['gop'] = json.loads(k['nguon']), gop.get(k['id'], [])
    return ds


def lay(x, id_, sua_=True):
    k = one(x.db.execute('SELECT * FROM md_kq WHERE id=?', (doc_int(id_, 'Mã phiên bản'),)))
    if not k:
        raise Loi('Không có phiên bản này', 404)
    return k, (M.lay_sua if sua_ else M.lay)(x, k['bai_id'])


# ---------- Nhận phiên bản ----------
def _https(link):
    if link and urlsplit(link).scheme != 'https':  # lịch đăng chỉ nhận https, báo ngay lúc này để không kẹt sau khi đã duyệt
        raise Loi('Link video phải bắt đầu bằng https://')
    return link


def _them(db, v, link, bia, ghi_chu, uid, lenh=None):
    kb = one(db.execute('SELECT id,mo FROM md_kb WHERE id=?', (lenh['kb_id'],))) if lenh and lenh['kb_id'] else None
    if not kb:
        k = media_viec.kb_duyet(db, v)
        kb = dict(id=k['id'], mo=k['mo'])
    phien = db.execute('SELECT COALESCE(MAX(phien),0)+1 FROM md_kq WHERE bai_id=?', (v['id'],)).fetchone()[0]
    i = chen(db, 'md_kq', dict(bai_id=v['id'], lenh_id=lenh['id'] if lenh else None, kb_id=kb['id'], phien=phien, link=link, bia=bia, ghi_chu=ghi_chu, dang=v['dang'], skill=(lenh or v)['skill'], mo=kb['mo'], boi=uid, created=bay_gio()))
    if lenh:
        sua(db, 'md_lenh', lenh['id'], dict(tt='cho_xem', phan_tram=100, bao='Đã trả kết quả', link=link, updated=bay_gio()))
    M.dat(db, v, dict(buoc=M.XEM, tra='', **({'bia': bia} if bia else {})), uid, f'Có phiên bản {phien}', 'Trạm dựng gửi về' if uid is None else '')
    return i


def nhan_tu_lenh(db, lenh, link, bia, ghi_chu):
    """Trạm trả kết quả. Mỗi lệnh chỉ có một phiên bản: gọi lại thì bổ sung phần còn thiếu, hoặc thay link khi chưa ai duyệt."""
    v = one(db.execute('SELECT * FROM md_bai WHERE id=? AND bo=0', (lenh['bai_id'],)))
    if not v:
        raise Loi('Video này đã bỏ trên CRM', 409)
    _https(link)
    if lenh['viec'] == 'hinh':  # bộ hình là nguyên liệu, chưa phải video để duyệt
        if not link:
            raise Loi('Gửi link thư mục hình')
        sua(db, 'md_lenh', lenh['id'], dict(tt='xong', phan_tram=100, link=link, bao=ghi_chu or 'Đã có bộ hình', updated=bay_gio()))
        if lenh['tt'] != 'xong':
            M.nk(db, v['id'], None, 'Trạm gửi bộ hình', link)
        return {'ok': True, 'phien': None}
    k = one(db.execute('SELECT * FROM md_kq WHERE lenh_id=? ORDER BY id LIMIT 1', (lenh['id'],)))
    if k:
        d = {a: g for a, g in (('link', link), ('bia', bia), ('ghi_chu', ghi_chu)) if g and g != k[a]}
        if d and k['tt'] != CHO:
            raise Loi(f"Phiên bản {k['phien']} đã được xem xong trên CRM nên không thay nữa. Chờ lệnh sửa mới", 409)
        if d:
            sua(db, 'md_kq', k['id'], d)
            if bia:
                sua(db, 'md_bai', v['id'], dict(bia=bia))
        return {'ok': True, 'phien': k['phien'], 'lap': True}
    if lenh['tt'] != 'dang_lam':
        raise Loi('Việc này không còn ở trạng thái đang làm', 409)
    i = _them(db, v, link, bia, ghi_chu, None, lenh)
    return {'ok': True, 'phien': db.execute('SELECT phien FROM md_kq WHERE id=?', (i,)).fetchone()[0]}


def them(x, b):
    """{id: mã video, link, bia (base64), ghi_chu, lenh_id}: người dán link phiên bản mới."""
    v, db = M.lay_sua(x, b.get('id')), x.db
    if v['buoc'] not in (M.LAM, M.XEM):
        raise Loi('Video chưa tới bước làm, hoặc đã duyệt xong', 409)
    link = _https(M.doc_link(b.get('link'), 'Link video', bat_buoc=True))
    if db.execute('SELECT 1 FROM md_kq WHERE bai_id=? AND link=?', (v['id'], link)).fetchone():
        raise Loi('Link này đã có ở một phiên bản trước', 409)
    bia = media_tep.ghi_anh(media_tep.giai_ma(b['bia'], 'Ảnh bìa'), x.user['id']) if b.get('bia') else ''
    lenh = one(db.execute("SELECT * FROM md_lenh WHERE bai_id=? AND tt='dang_lam' AND cach='chep' AND viec<>'hinh' ORDER BY id DESC LIMIT 1", (v['id'],)))
    return _them(db, v, link, bia, chuoi(b.get('ghi_chu'), 1000), x.user['id'], lenh)


# ---------- Nhận xét, duyệt ----------
def gop(x, b):
    """{id: mã phiên bản, giay?, nd}. Ai xem được video đều góp ý được."""
    k, v = lay(x, b.get('id'), sua_=False)
    if not x.co('ghi', M.DUYET):
        raise Loi('Bạn chỉ được xem, chưa góp ý được', 403)
    if k['tt'] != CHO:
        raise Loi('Phiên bản này đã xem xong. Góp ý ở phiên bản mới hơn', 409)
    nd, s = chuoi(b.get('nd'), 500), str(b.get('giay') if b.get('giay') is not None else '').strip()
    if not nd:
        raise Loi('Ghi điều cần sửa')
    chen(x.db, 'md_gop', dict(kq_id=k['id'], giay=_giay(s) if s else None, nd=nd, boi=x.user['id'], luc=bay_gio()))


def _giay(s):
    """'12', '12,5' hoặc '1:05' -> giây."""
    try:
        p = [float(t) for t in s.replace(',', '.').split(':')]
    except ValueError:
        p = []
    if not 1 <= len(p) <= 2 or any(t < 0 for t in p) or (g := p[-1] + (p[0] * 60 if len(p) == 2 else 0)) > 3600:
        raise Loi('Giây ghi dạng 12 hoặc 1:05')
    return round(g, 1)


def bo_gop(x, id_):
    g = one(x.db.execute('SELECT * FROM md_gop WHERE id=?', (doc_int(id_, 'Mã góp ý'),)))
    if not g:
        raise Loi('Không có góp ý này', 404)
    k, _ = lay(x, g['kq_id'], sua_=False)
    if not (g['boi'] == x.user['id'] or x.co(M.DUYET)) or k['tt'] != CHO:
        raise Loi('Không xóa được góp ý này', 403)
    x.db.execute('DELETE FROM md_gop WHERE id=?', (g['id'],))


def nhan_xet(db, bai_id):
    """Góp ý chưa sửa của phiên bản gần nhất bị trả, đưa vào lệnh sửa."""
    k = one(db.execute(f'SELECT id FROM md_kq WHERE bai_id=? AND tt={SUA} ORDER BY phien DESC LIMIT 1', (bai_id,)))
    return [dict(giay=g[0], nd=g[1]) for g in db.execute('SELECT giay,nd FROM md_gop WHERE kq_id=? ORDER BY giay IS NULL,giay,id', (k['id'],))] if k else []


def doc_nguon(d):
    """Bảng nguồn hình, nhạc, giọng. Thiếu mục nào nói đúng mục đó."""
    d = d if isinstance(d, dict) else {}
    ra = {k: M.khoa_trong(d.get(k), ds, ten) for k, (ten, ds) in NGUON.items()}
    con = [ten for k, (ten, _) in NGUON.items() if not ra[k]]
    if con:
        raise Loi(f"Trả lời đủ trước khi duyệt: {', '.join(t if t[:2].isupper() else t[0].lower() + t[1:] for t in con)}")
    if ra['hinh'] == 'ai' and ra['ai'] == 'khong':
        raise Loi('Hình tạo bằng AI thì chọn có gắn nhãn nội dung AI')
    if d.get('that') is not True:
        raise Loi('Xác nhận lời khách và số liệu trong video là thật, có nguồn')
    return {**ra, 'that': True}


def duyet(x, b):
    """{id: mã phiên bản, nguon}: duyệt video. Phải có link xem được và trả lời đủ bảng nguồn."""
    k, v = lay(x, b.get('id'))
    db, uid = x.db, x.user['id']
    if v['buoc'] != M.XEM or k['tt'] != CHO:
        raise Loi('Phiên bản này không còn chờ duyệt', 409)
    if not k['link']:
        raise Loi('Phiên bản này chưa có link video nên chưa duyệt được')
    nguon = doc_nguon(b.get('nguon'))
    sua(db, 'md_kq', k['id'], dict(tt=DUYET, nguon=json.dumps(nguon), duyet_boi=uid, duyet_luc=bay_gio()))
    db.execute('UPDATE md_gop SET xong=1 WHERE kq_id=?', (k['id'],))
    db.execute("UPDATE md_lenh SET tt='xong',updated=? WHERE bai_id=? AND tt IN('cho_xem','sua_lai')", (bay_gio(), v['id']))
    M.dat(db, v, dict(buoc=M.DANG, tra=''), uid, f"Duyệt video, phiên bản {k['phien']}")
    nhat_ky(db, uid, 'Duyệt video', f"{v['ten']}, phiên bản {k['phien']}")


def yeu_cau_sua(x, b):
    """{id: mã phiên bản, nd?, cach, skill, tran_chi}: trả lại kèm góp ý, tạo sẵn lệnh sửa. Trả lệnh mới."""
    k, v = lay(x, b.get('id'))
    db, uid = x.db, x.user['id']
    if v['buoc'] != M.XEM or k['tt'] != CHO:
        raise Loi('Phiên bản này không còn chờ duyệt', 409)
    if chuoi(b.get('nd'), 500):
        gop(x, dict(id=k['id'], nd=b['nd']))
    if not db.execute('SELECT 1 FROM md_gop WHERE kq_id=?', (k['id'],)).fetchone():
        raise Loi('Ghi ít nhất một điều cần sửa')
    sua(db, 'md_kq', k['id'], dict(tt=SUA, duyet_boi=uid, duyet_luc=bay_gio()))
    if k['lenh_id']:
        sua(db, 'md_lenh', k['lenh_id'], dict(tt='sua_lai', updated=bay_gio()))
    v = M.dat(db, v, dict(buoc=M.LAM, tra=f"Sửa phiên bản {k['phien']}"), uid, f"Yêu cầu sửa phiên bản {k['phien']}")
    return media_viec.tao(x, dict(id=v['id'], viec='sua', cach=b.get('cach') or 'chep', skill=b.get('skill') or media_viec.cach_dung({**v, 'skill': k['skill'] or v['skill']}, 'sua')[0], kb_id=k['kb_id'], tran_chi=b.get('tran_chi')), nhan_xet(db, v['id']))


def mo_lai(x, b):
    """{id: mã phiên bản}: rút lời duyệt khi phát hiện sai trước lúc đăng."""
    k, v = lay(x, b.get('id'))
    if k['tt'] != DUYET or v['buoc'] != M.DANG or k['lich_id'] or k['so_luc']:
        raise Loi('Chỉ rút được khi video vừa duyệt, chưa đưa vào lịch đăng', 409)
    sua(x.db, 'md_kq', k['id'], dict(tt=CHO, duyet_boi=None, duyet_luc=''))
    M.dat(x.db, v, dict(buoc=M.XEM), x.user['id'], f"Rút lời duyệt phiên bản {k['phien']}")


# ---------- Đưa vào lịch đăng, nhập số ----------
def kenh_dang(x):
    """{duoc, ds: [{id, ten, nen}]}: kênh đang chạy của dự án bán lẻ. Dự án Dịch vụ không chọn kênh ở đây (lấy theo đề bài)."""
    if du_an.DV:
        return dict(duoc=x.co('lich-noi-dung'), ds=[])
    return dict(duoc=x.co('mkt-noi-dung'), ds=rows(x.db.execute("SELECT id,ten,nen FROM mkt_kenh WHERE trang_thai='Đang chạy' ORDER BY thu_tu,id LIMIT 100")))


def dua_lich(x, b):
    """{id: mã phiên bản, kenh:[mã kênh] (bán lẻ), ngay, gio, caption}: tạo bài ở Nội dung và kênh, hoặc Lịch nội dung của dự án Dịch vụ. Bài mới vẫn phải được duyệt bên đó. Trả {bai}."""
    k, v = lay(x, b.get('id'))
    db, uid = x.db, x.user['id']
    if k['tt'] != DUYET:
        raise Loi('Duyệt video trước rồi mới đưa vào lịch đăng', 409)
    if k['lich_id']:
        return {'bai': k['lich_id'], 'lap': True}
    if not x.co('lich-noi-dung' if du_an.DV else 'mkt-noi-dung'):
        raise Loi('Bạn chưa được mở màn lịch nội dung nên chưa đưa vào được. Nhờ quản lý mở quyền', 403)
    nhan_ai = json.loads(k['nguon']).get('ai') == 'co'
    ghi_chu, cap = 'Từ Phòng Media. ' + ('Nhớ gắn nhãn nội dung AI khi đăng.' if nhan_ai else ''), chuoi(b.get('caption'), 5000)
    ngay, gio = doc_ngay(b.get('ngay') or v['han'], 'Ngày đăng', False), doc_gio(b.get('gio'))
    if du_an.DV:
        from . import dv_bai
        i = dv_bai.luu(x, dict(ten=v['ten'], kenh=KENH_DV.get(v['kenh']) or KENH_DV.get(media_nghe.KENH.get(v['kenh'], {}).get('nen'), 'khac'), nd=cap or v['thong_diep'], thiet_ke=k['link'], ghi_chu=ghi_chu.strip(), viet_id=v['giu_id'], ngay=ngay, gio=gio))
    else:
        i = _bai_ban_le(db, uid, v, k, b.get('kenh'), cap, f"{ngay}T{gio or '09:00'}" if ngay else '', ghi_chu.strip())
    sua(db, 'md_kq', k['id'], dict(lich_id=i, lich_luc=bay_gio()))
    M.nk(db, v['id'], uid, 'Đưa vào lịch đăng')
    return {'bai': i}


def _bai_ban_le(db, uid, v, k, kenh, cap, hen, ghi_chu):
    ids = sorted({doc_int(i, 'Kênh') for i in kenh}) if isinstance(kenh, list) else []
    if not ids:
        raise Loi('Chọn ít nhất một kênh để đăng')
    co = [r[0] for r in db.execute(f"SELECT id FROM mkt_kenh WHERE id IN({','.join('?' * len(ids))})", ids)]
    if len(co) != len(ids):
        raise Loi('Có kênh không còn trong danh sách. Tải lại trang rồi chọn lại')
    muc = dict(media_nghe.MUC_TIEU).get(v['muc_tieu'], '')
    i = chen(db, 'mkt_bai', dict(chu_de=v['ten'], muc_tieu=muc, loai='Video', link=k['link'], ghi_chu=ghi_chu, nguoi=uid, created=bay_gio(), updated=bay_gio(), mau=v['mau']))
    db.executemany('INSERT INTO mkt_dang(bai_id,kenh_id,caption,tieu_de,hen) VALUES(?,?,?,?,?)', [(i, c, cap, v['ten'], hen) for c in co])
    return i


def nhap_so(x, b):
    """{id: mã phiên bản, xem, giu3 (%), xem_het (%), bam, tin, don, chi, link_dang}. Ô trống là chưa có số, không tính là 0."""
    k, v = lay(x, b.get('id'))
    if k['tt'] != DUYET:
        raise Loi('Video chưa duyệt thì chưa có số để nhập', 409)
    d = {c: M.so_dem(b.get(c), t) for c, t in SO} | dict(giu3=M.phan_tram(b.get('giu3'), 'Còn xem sau 3 giây'), xem_het=M.phan_tram(b.get('xem_het'), 'Xem hết'), link_dang=M.doc_link(b.get('link_dang'), 'Link bài đã đăng'))
    if d['xem'] is None:
        raise Loi('Nhập ít nhất lượt xem')
    if d['bam'] is not None and d['bam'] > d['xem']:
        raise Loi('Lượt bấm không thể nhiều hơn lượt xem')
    if None not in (d['giu3'], d['xem_het']) and d['xem_het'] > d['giu3']:
        raise Loi('Phần trăm xem hết không thể lớn hơn phần trăm còn xem sau 3 giây')
    sua(x.db, 'md_kq', k['id'], d | dict(so_luc=bay_gio()))
    M.dat(x.db, v, dict(buoc=M.XONG), x.user['id'], 'Nhập số sau khi đăng')


# ---------- Kết quả, công thức thắng ----------
def lich_su(db):
    """Số của các video đã đăng, cho media_nghe.goi_y cộng trừ điểm gợi ý."""
    return rows(db.execute("SELECT k.dang,k.skill,k.xem,k.giu3,k.tin,k.don FROM md_kq k JOIN md_bai b ON b.id=k.bai_id AND b.bo=0 AND b.mau=0 WHERE k.so_luc<>'' ORDER BY k.so_luc DESC LIMIT 500"))


def danh_sach(x):
    """Video đã duyệt: chờ đăng, chờ nhập số, đã có số. ?tt=cho_so|co_so, phân trang."""
    dk, a = M.pham_vi(x)
    dk += f' AND k.tt={DUYET}'
    dem = one(x.db.execute(f"SELECT COALESCE(SUM(k.so_luc=''),0) cho_so,COALESCE(SUM(k.so_luc<>''),0) co_so FROM md_kq k JOIN md_bai b ON b.id=k.bai_id WHERE {dk}", a))
    dk += {'cho_so': " AND k.so_luc=''", 'co_so': " AND k.so_luc<>''"}.get(x.q.get('tt'), '')
    moi, trang, tu = M.trang(x)
    tong = x.db.execute(f'SELECT COUNT(*) FROM md_kq k JOIN md_bai b ON b.id=k.bai_id WHERE {dk}', a).fetchone()[0]
    ds = rows(x.db.execute(f"""SELECT k.id,k.bai_id,b.ten,b.kenh,b.kho,b.giu_id,k.phien,k.link,k.link_dang,k.bia,k.dang,k.skill,k.mo,k.lich_id,k.duyet_luc,k.xem,k.giu3,k.xem_het,k.bam,k.tin,k.don,k.chi,k.so_luc,b.mau
        FROM md_kq k JOIN md_bai b ON b.id=k.bai_id WHERE {dk} ORDER BY k.so_luc='' DESC,k.duyet_luc DESC,k.id DESC LIMIT ? OFFSET ?""", [*a, moi, tu]))
    return dict(ds=ds, tong=tong, trang=trang, moi=moi, dem=dem, thang=cong_thuc(x), hom_nay=hom_nay())


def _tb(ds, o):
    co = [d[o] for d in ds if d[o] is not None]
    return round(sum(co) / len(co), 1) if co else None


def cong_thuc(x):
    """Trung bình theo dạng, kiểu mở đầu, cách làm. Dưới 5 video thì đánh dấu chưa đủ để kết luận. Số mẫu không trộn với số thật."""
    dk, a = M.pham_vi(x)
    ds = rows(x.db.execute(f"SELECT k.dang,k.skill,k.mo,k.xem,k.giu3,k.xem_het,k.tin,k.don,k.chi,b.mau FROM md_kq k JOIN md_bai b ON b.id=k.bai_id WHERE {dk} AND k.so_luc<>'' ORDER BY k.so_luc DESC LIMIT 1000", a))
    that = [d for d in ds if not d['mau']]
    ds, ra = that or ds, {}
    ten = {'dang': {k: v['ten'] for k, v in {**media_nghe.DANG, **(M.rieng().get('dang') or {})}.items()}, 'mo': M.MO_DAU, 'skill': {k: v['ten'] for k, v in {**media_nghe.SKILL, **(M.rieng().get('skill') or {})}.items()}}
    for cot in ten:
        nhom = {}
        for d in ds:
            if d[cot]:
                nhom.setdefault(d[cot], []).append(d)
        ra[cot] = sorted(({'khoa': k, 'ten': ten[cot].get(k, k), 'so': len(g), 'du': len(g) >= DU_KET_LUAN, 'xem': _tb(g, 'xem'), 'giu3': _tb(g, 'giu3'), 'xem_het': _tb(g, 'xem_het'), 'tin': sum(d['tin'] or 0 for d in g), 'don': sum(d['don'] or 0 for d in g),
                          'chi_tin': round(sum(d['chi'] or 0 for d in g) / t) if (t := sum(d['tin'] or 0 for d in g)) and any(d['chi'] for d in g) else None} for k, g in nhom.items()), key=lambda r: (not r['du'], -(r['giu3'] or 0), -(r['xem'] or 0)))
    return dict(ra, so=len(ds), du=DU_KET_LUAN, mau=bool(ds and not that))
