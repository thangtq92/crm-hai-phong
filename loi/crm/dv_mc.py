"""Master Context của dự án Dịch vụ: 14 phần cố định, mỗi phần có trạng thái, nguồn, người chốt, ngày rà lại và mọi phiên bản. API ở api_dv_ho_so.py, bảng ở dv_hs.py.

Ba luật: phần đã chốt là sự thật chung cho cả đội và cho AI. Sửa phần đã chốt thì về đề xuất, giữ bản cũ. Không tự duyệt: người viết bản đang xem không tự chốt khi còn người khác chốt được, kể cả khi khách đã xác nhận, xem tu_chot(). Người phía khách xác nhận phải chọn trong danh sách đang dùng, không gõ tên.
Câu cấm và số liệu vẫn nằm ở Kho tri thức (dv_tri), ở đây chỉ đọc sang.
Nơi khác cần ngữ cảnh cho AI thì gọi cho_ai(db, phan), không tự ghép từ bảng dv_mc."""
import difflib
import re

from . import che_lien_lac, dich_vu, dv_chia_lai, dv_cong, dv_hs, marketing, dv_mkt as M  # noqa: F401 dv_hs khai bảng
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, rows, sua

# (khóa, tên, câu hỏi gợi ý, bắt buộc). Đổi tên, câu hỏi thì được; không đổi khóa vì dữ liệu cũ và skill trỏ vào khóa
PHAN = [
    ('dn', 'Doanh nghiệp là ai', 'Làm gì, bán gì, cho ai, ở đâu, bao lâu, quy mô thế nào? Một người ngoài đọc xong phải kể lại được.', 1),
    ('loi', 'Năng lực lõi', 'Việc gì họ làm tốt mà bên khác khó làm được? Có người, máy móc, quy trình hay giấy phép nào đứng sau?', 1),
    ('khach', 'Khách mục tiêu', 'Ngành nào, cỡ nào, ở đâu, lúc nào thì họ cần mua? Ai KHÔNG phải khách? Có cả doanh nghiệp lẫn khách lẻ thì tách hai đoạn.', 1),
    ('hoi_dong', 'Người trong hội đồng mua', 'Ai dùng, ai đề xuất, ai soi kỹ thuật, ai giữ tiền, ai ký? Mỗi người sợ điều gì nhất? Bán lẻ thì ghi ai mua, ai dùng, ai ảnh hưởng.', 1),
    ('van_de', 'Vấn đề của khách', 'Khách đang khó chịu vì chuyện gì, đang làm tạm cách nào, để vậy thì mất gì? Ghi nguyên lời khách nếu có.', 1),
    ('dinh_vi', 'Định vị', 'Khách đang dùng cách nào thay cho mình, mình khác ở điểm nào, nhờ vậy khách được gì, ai cần điều đó nhất? Điểm khác phải có bằng chứng.', 1),
    ('thong_diep', 'Thông điệp chính', 'Một câu chính và tối đa ba ý đỡ. Ý nào cũng phải có bằng chứng ở phần Bằng chứng.', 1),
    ('bang_chung', 'Bằng chứng', 'Dự án đã làm, chứng nhận, số đo, lời khách nói: mỗi cái ghi ngày, còn hạn tới bao giờ, được công khai hay phải xin phép?', 1),
    ('giong', 'Giọng nói và thuật ngữ', 'Xưng hô thế nào, nghiêm hay gần gũi, từ chuyên môn viết ra sao, dịch thế nào? Dán một đoạn đúng giọng và một đoạn sai giọng.', 0),
    ('doi_thu', 'Đối thủ và cách khách đang làm tạm', 'Khách hay so với ai? Họ mạnh gì, yếu gì? Nhớ cả lựa chọn không mua gì.', 0),
    ('phap_ly', 'Giới hạn pháp lý và cam kết', 'Điều gì không được nói, từ như "tốt nhất", "duy nhất", "số một" có tài liệu nào chứng minh và còn hạn không, cam kết nào không được đưa ra, ai phải xem trước khi đăng?', 1),
    ('quy_trinh', 'Quy trình bán', 'Từ lúc khách hỏi tới lúc ký: mấy bước, bao lâu, ai làm, hay rớt ở bước nào? Khách để lại thông tin thì ai gọi, trong mấy giờ?', 1),
    ('tai_khoan', 'Tài khoản và dữ liệu đứng tên ai', 'Website, tên miền, Page, tài khoản quảng cáo, số liệu truy cập, danh sách khách: ai đứng tên, ai giữ quyền cao nhất? Không ghi mật khẩu ở đây.', 1),
    ('chua_biet', 'Điều chưa biết', 'Còn phải hỏi khách điều gì, ai hỏi, bao giờ? Dự án nào cũng có, để trống là chưa nghĩ tới.', 0),
]
KHOA = {p[0]: p for p in PHAN}
THEO_KHI_GOI = {'tai_khoan'}  # không tự đưa vào lệnh cho AI, chỉ đưa khi người soạn chọn đích danh
SOI_CAM = ('loi', 'dinh_vi', 'thong_diep', 'bang_chung')  # phần hay được chép thẳng vào bài. Phần Giới hạn pháp lý được phép nhắc lại câu cấm
TUYET_DOI = ('tốt nhất', 'duy nhất', 'số một', 'số 1', 'hàng đầu')  # từ cần tài liệu chứng minh còn hạn mới được dùng khi quảng cáo
DAI = 6000  # chữ mỗi phần. Dài hơn thì nên để ở tài liệu gốc và dán link ở ô nguồn
RA_LAI = 90  # ngày: chốt mà không chọn ngày rà lại thì hẹn một quý
TRONG, DE, CHOT = range(3)
_MK = re.compile(r'(?i)(mật khẩu|mat khau|password|passcode|\bpass\b|\bmk\b|\botp\b|token|api key|secret)\s*(là|la|is)?\s*[:=]\s*\S{4,}')


# ---------- Đọc dữ liệu vào ----------
def doc_phan(v):
    if not isinstance(v, str) or v not in KHOA:
        raise Loi('Không có phần này trong Master Context', 404)
    return v


def cam_mat_khau(*ds):
    """Hồ sơ là chỗ cả đội và khách cùng đọc: không nhận mật khẩu, mã đăng nhập."""
    if any(_MK.search(s) for s in ds if s):
        raise Loi('Không ghi mật khẩu hay mã đăng nhập vào hồ sơ. Chỉ ghi ai đứng tên, ai giữ quyền')


def doc_dai(v, ten, dai):
    """Dán quá dài thì báo, không cắt lặng lẽ mất phần cuối."""
    s = chuoi(v, dai + 1)
    if len(s) > dai:
        raise Loi(f'{ten} dài quá {dai:,} chữ cái. Rút gọn, phần chi tiết để ở tài liệu gốc'.replace(',', '.'))
    return s


def thoi_chia(x, cu, d):
    """Người không quản lý phần chia mà đổi mục khách đang thấy thì mục về nội bộ, chờ chia lại."""
    if cu and cu['chia'] and not x.co('dt_moi') and any(cu[k] != v for k, v in d.items()):
        d['chia'] = 0
    return d


def _dong(db, k):
    return one(db.execute('SELECT * FROM dv_mc WHERE phan=?', (k,)))


def _khop(cu, b):
    """Có hai người cùng sửa một phần thì người lưu sau phải xem bản mới trước."""
    M.khop_ban(cu, b, 'Phần này')
    if cu and b.get('pb') is not None and doc_int(b['pb'], 'Phiên bản') != cu['pb']:
        raise Loi('Phần này vừa có bản mới. Mở lại để xem', 409)


# ---------- Ghi ----------
def luu(x, b):
    """{id: khóa phần, nd, nguon, giu_id, ly_do, updated, pb}. Đổi nội dung hoặc nguồn thì thành bản mới; phần đã chốt mà đổi thì về đề xuất và phải có lý do."""
    db, k, uid = x.db, doc_phan(b.get('id')), x.user['id']
    cu, luc = _dong(db, k), bay_gio()
    _khop(cu, b)
    c = cu or dict(nd='', nguon='', tt=TRONG, pb=0, giu_id=None, chia=0)
    d = dict(nd=doc_dai(b.get('nd'), 'Nội dung', DAI), nguon=doc_dai(b.get('nguon'), 'Nguồn', 500), giu_id=M.doc_nguoi(db, b.get('giu_id'), 'Người giữ', c['giu_id']))
    cam_mat_khau(d['nd'], d['nguon'])
    if not cu and not any(d.values()):
        raise Loi('Viết nội dung cho phần này')
    ly_do, doi = chuoi(b.get('ly_do'), 500), d['nd'] != c['nd'] or d['nguon'] != c['nguon']
    if doi and c['tt'] == CHOT and len(ly_do) < 5:
        raise Loi('Phần này đã chốt. Ghi vì sao phải đổi, rồi nhờ người có quyền chốt lại')
    if doi:
        d |= dict(tt=DE if d['nd'] else TRONG, pb=c['pb'] + 1, boi=uid, chot_boi=None, chot_ten='', chot_ngay='', ra_lai='')
        thoi_chia(x, cu, d)
    if cu and all(cu[i] == v for i, v in d.items()):
        return cu['id']
    if cu:
        sua(db, 'dv_mc', cu['id'], d | dict(updated=luc))
    else:
        cu = dict(id=chen(db, 'dv_mc', d | dict(phan=k, updated=luc)))
    if doi:
        chen(db, 'dv_mc_pb', dict(mc_id=cu['id'], pb=d['pb'], nd=d['nd'], tt=d['tt'], nguon=d['nguon'], ly_do=ly_do, boi=uid, luc=luc))
        M.nk(db, 'mc', cu['id'], uid, f"{'Sửa phần đã chốt, về đề xuất' if c['tt'] == CHOT else 'Viết'}, bản {d['pb']}", ly_do)
        nhat_ky(db, uid, 'Sửa Master Context', KHOA[k][1])
        if c['chia'] and d.get('chia') == 0:
            dv_chia_lai.tu_ve(x, 'mc', cu['id'])
    elif d['giu_id'] != c['giu_id']:
        M.nk(db, 'mc', cu['id'], uid, 'Đổi người giữ')
    return cu['id']


def tu_chot(db, boi, uid):
    """Người này chốt được bản do `boi` viết không → {duoc, mot_minh: người viết tự chốt vì không còn ai khác, ai: [mã những người chốt được]}."""
    co = dich_vu.nguoi_duyet(db, 'hs_chot')
    khac = co - {boi}
    return {'duoc': uid in co and (uid != boi or not khac), 'mot_minh': uid in co and uid == boi and not khac, 'ai': sorted(khac or co)}


def khach_chot(db):
    """Người phía khách đang dùng, có vai quyết được cho cả hồ sơ: người quyết định, đầu mối."""
    return rows(db.execute(f"SELECT id,ten,vai FROM dv_dt WHERE bo=0 AND vai IN({','.join('?' * len(dv_cong.CHINH))}) ORDER BY ten,id LIMIT 200", dv_cong.CHINH))


def _khach_xac_nhan(db, b):
    """Tên người phía khách đã xác nhận, lấy từ danh sách ở máy chủ. Không chọn ai thì trả ''."""
    i = doc_int(b.get('chot_dt'), 'Người phía khách') or None
    if not i:
        if chuoi(b.get('chot_ten'), 80):
            raise Loi('Chọn người phía khách trong danh sách, không gõ tên. Chưa có thì thêm ở Phối hợp, vai Người quyết định hoặc Đầu mối')
        return ''
    r = one(db.execute('SELECT ten,vai FROM dv_dt WHERE id=? AND bo=0', (i,)))
    if not r or r['vai'] not in dv_cong.CHINH:
        raise Loi('Người này không còn trong danh sách phía khách, chọn người khác' if not r else 'Người phía khách này chưa có vai quyết định. Chọn người quyết định hoặc đầu mối')
    return r['ten']


def chot(x, b):
    """{id, pb: bản đang xem, chot_dt: mã người phía khách đã xác nhận, nguon, ra_lai}. Phần đã chốt mà gọi lại là rà lại, vẫn đúng: không chọn ai thì giữ tên cũ, nhật ký không ghi là khách vừa xác nhận."""
    db, k, uid, nay = x.db, doc_phan(b.get('id')), x.user['id'], hom_nay()
    cu = _dong(db, k)
    if not cu or not cu['nd']:
        raise Loi('Phần này còn trống, viết nội dung trước')
    if doc_int(b.get('pb'), 'Phiên bản') != cu['pb']:
        raise Loi('Phần này vừa có bản mới. Mở lại, đọc bản mới rồi hãy chốt', 409)
    lai, ai, tu = cu['tt'] == CHOT, _khach_xac_nhan(db, b), tu_chot(db, cu['boi'], uid)
    nguon = cu['nguon'] if lai else doc_dai(b.get('nguon'), 'Nguồn', 500) or cu['nguon']  # đã chốt thì đổi nguồn phải qua luu(), thành bản mới
    ra_lai = doc_ngay(b.get('ra_lai'), 'Ngày rà lại', False) or cong_ngay(nay, RA_LAI)
    cam_mat_khau(nguon)
    if not nguon:
        raise Loi('Ghi nguồn: lấy từ đâu, ai nói, link tài liệu nào. Không có nguồn thì chưa chốt được')
    if ra_lai <= nay:
        raise Loi('Ngày rà lại phải sau hôm nay')
    if not tu['duoc']:
        raise Loi(f"Bạn là người viết bản này nên không tự {'rà lại' if lai else 'chốt'}. Nhờ người khác có quyền chốt làm")
    sua(db, 'dv_mc', cu['id'], dict(tt=CHOT, nguon=nguon, chot_ten=ai or cu['chot_ten'], ra_lai=ra_lai, updated=bay_gio()) | ({} if lai else dict(chot_boi=uid, chot_ngay=nay)))
    db.execute('UPDATE dv_mc_pb SET tt=2,nguon=? WHERE mc_id=? AND pb=?', (nguon, cu['id'], cu['pb']))
    M.nk(db, 'mc', cu['id'], uid, f"{'Rà lại, vẫn đúng' if lai else 'Chốt'}, bản {cu['pb']}", f"{'Người viết tự làm vì không còn người khác chốt được. ' if tu['mot_minh'] else ''}{ai + ' phía khách xác nhận. ' if ai else ''}Rà lại {ngay_vn(ra_lai)}")
    nhat_ky(db, uid, 'Rà lại Master Context' if lai else 'Chốt Master Context', KHOA[k][1] + (', tự chốt vì không còn người khác' if tu['mot_minh'] else ''))


def ghi_chu(x, b):
    k = doc_phan(b.get('id'))
    if not chuoi(b.get('nd')):
        raise Loi('Chưa nhập ghi chú')
    cam_mat_khau(chuoi(b['nd']))
    M.loi_ghi(x, 'mc', (_dong(x.db, k) or dict(id=0))['id'] or chen(x.db, 'dv_mc', dict(phan=k, updated=bay_gio())))


# ---------- Đọc ----------
def ds(db):
    """Đủ 14 phần theo thứ tự, phần chưa viết cũng có dòng. chot_cu: bản đã chốt gần nhất khi phần đang được sửa lại."""
    co = {r['phan']: r for r in rows(db.execute('SELECT id mc_id,phan,nd,tt,nguon,giu_id,chot_boi,chot_ten,chot_ngay,ra_lai,pb,chia,boi,updated FROM dv_mc'))}
    cu = dict(db.execute('SELECT mc_id,MAX(pb) FROM dv_mc_pb WHERE tt=2 GROUP BY mc_id').fetchall())
    nay, ra = hom_nay(), []
    for k, ten, hoi, bat in PHAN:
        r = co.get(k) or dict(mc_id=None, nd='', tt=TRONG, nguon='', giu_id=None, chot_boi=None, chot_ten='', chot_ngay='', ra_lai='', pb=0, chia=0, boi=None, updated='')
        ra.append(r | dict(id=k, phan=k, ten=ten, hoi=hoi, bat=bat, qua_ra=r['tt'] == CHOT and bool(r['ra_lai']) and r['ra_lai'] < nay, chot_cu=cu.get(r['mc_id'], 0) if r['tt'] == DE else 0))
    return ra


def dem(ds_):
    return dict(tong=len(ds_), chot=sum(r['tt'] == CHOT for r in ds_), de=sum(r['tt'] == DE for r in ds_), trong=sum(r['tt'] == TRONG for r in ds_), ra=sum(r['qua_ra'] for r in ds_),
                bat=sum(r['bat'] for r in ds_), bat_chot=sum(r['bat'] and r['tt'] == CHOT for r in ds_))


def tri(db):
    """Đếm câu cấm và số liệu theo tình trạng, đọc sang từ Kho tri thức."""
    return one(db.execute("SELECT COALESCE(SUM(loai='cam'),0) cam, COALESCE(SUM(loai='so' AND tt='dung'),0) dung, COALESCE(SUM(loai='so' AND tt<>'dung'),0) cho FROM dv_tri WHERE bo=0"))


def mot(db, k):
    r = next(p for p in ds(db) if p['id'] == doc_phan(k))
    return r | dict(ban=rows(db.execute('SELECT pb,tt,nguon,ly_do,boi,luc FROM dv_mc_pb WHERE mc_id=? ORDER BY pb DESC LIMIT 100', (r['mc_id'],))), lich_su=M.ds_nk(db, 'mc', r['mc_id']))


def khac(db, k, a, b):
    """So hai bản theo từng chữ: doan [[-1 bỏ | 0 giữ | 1 thêm, chữ]]."""
    co = {r['pb']: r for r in rows(db.execute('SELECT p.pb,p.nd,p.nguon,p.luc FROM dv_mc_pb p JOIN dv_mc m ON m.id=p.mc_id WHERE m.phan=? AND p.pb IN(?,?)', (doc_phan(k), doc_int(a, 'Phiên bản'), doc_int(b, 'Phiên bản'))))}
    if len(co) < 2:
        raise Loi('Chọn hai bản khác nhau để so')
    x, y = (co[p] for p in sorted(co))
    cu, moi, doan, bo, them = re.findall(r'\s+|\S+', x['nd']), re.findall(r'\s+|\S+', y['nd']), [], '', ''
    lenh = difflib.SequenceMatcher(None, cu, moi, autojunk=False).get_opcodes()
    for v, (viec, i, j, m, n) in enumerate(lenh):
        chu = ''.join(cu[i:j])
        if viec == 'equal' and not (chu.isspace() and 0 < v < len(lenh) - 1):  # khoảng trắng giữa hai chỗ đổi thì gộp, cho dễ đọc
            doan += [[d, s] for d, s in ((-1, bo), (1, them), (0, chu)) if s]
            bo = them = ''
        else:
            bo, them = bo + chu, them + ''.join(moi[m:n])
    doan += [[d, s] for d, s in ((-1, bo), (1, them)) if s]
    return dict(a=x['pb'], b=y['pb'], doan=doan, nd_cu=x['nd'], nguon=[x['nguon'], y['nguon']])


# ---------- Ngữ cảnh cho AI ----------
def _che(db):
    """Hàm bỏ số điện thoại, email, tên người phía khách khỏi chữ trước khi đưa cho AI."""
    ten = sorted((r[0] for r in db.execute('SELECT ten FROM dv_dt WHERE bo=0 LIMIT 200') if len(r[0]) > 3), key=len, reverse=True)
    ng = re.compile('|'.join(rf'(?<!\w){re.escape(t)}(?!\w)' for t in ten)) if ten else None  # phân biệt hoa thường: tên Thảo không đụng chữ hội thảo

    def che(s):
        s = che_lien_lac.che(s, '[số điện thoại đã ẩn]', '[email đã ẩn]')
        return ng.sub('[người phía khách]', s) if ng else s
    return che


def cho_ai(db, phan=None):
    """Chuỗi ngữ cảnh để ghép vào lệnh cho AI. phan: None = mọi phần, hoặc danh sách khóa, hoặc chuỗi 'dn,khach'. Khóa lạ thì bỏ qua.
    Phần đã chốt là sự thật; đề xuất ghi rõ chưa chốt; phần trống liệt kê để AI không tự bịa. Luôn kèm câu cấm, số được dùng. Không có số điện thoại, email, tên người phía khách."""
    chon = {s.strip() for s in (phan.split(',') if isinstance(phan, str) else phan or ()) if isinstance(s, str)} & KHOA.keys()
    che, nay = _che(db), hom_nay()
    d = [r for r in ds(db) if (r['id'] in chon if chon else r['id'] not in THEO_KHI_GOI)]
    biet = [r for r in d if r['id'] != 'chua_biet']
    ra = [f'NGỮ CẢNH DỰ ÁN (Master Context, bản ngày {ngay_vn(nay)})']

    def muc(tieu, ds_, trong=''):
        if ds_ or trong:
            ra.append(f'{tieu}\n' + ('\n'.join(ds_) if ds_ else trong))
    muc('SỰ THẬT ĐÃ CHỐT. Được dùng, giữ đúng nghĩa:',
        [f"## {r['ten']} (bản {r['pb']}, chốt {ngay_vn(r['chot_ngay'])}{', ĐÃ QUÁ NGÀY RÀ LẠI, việc quan trọng thì hỏi lại trước' if r['qua_ra'] else ''})\n{che(r['nd'])}" for r in biet if r['tt'] == CHOT], 'Chưa có phần nào được chốt. Mọi điều bên dưới chỉ là giả định.')
    muc('ĐỀ XUẤT, CHƯA CHỐT. Chỉ dùng như giả định, dùng tới đâu phải ghi rõ "chưa chốt" tới đó:',
        [f"## {r['ten']} (bản {r['pb']}, CHƯA CHỐT{', đang sửa lại bản đã chốt trước đây' if r['chot_cu'] else ''})\n{che(r['nd'])}" for r in biet if r['tt'] == DE])
    muc('CÒN TRỐNG. KHÔNG ĐƯỢC TỰ BỊA, cần tới thì dừng lại hỏi:', [f"- {r['ten']}" for r in biet if r['tt'] == TRONG])
    muc('ĐIỀU CHÍNH DOANH NGHIỆP CHƯA BIẾT. Không trả lời thay, không suy đoán:', [che(r['nd']) for r in d if r['id'] == 'chua_biet' and r['nd']])
    goi = rows(db.execute('SELECT ten,cho_ai,ket_qua FROM dv_goi WHERE bo=0 AND tt=1 ORDER BY thu_tu,id LIMIT 10'))
    muc('GÓI ĐANG BÁN. Không tự thêm gói, không tự nêu giá:', [f"- {g['ten']}" + ''.join(f'. {t}: {che(v)}' for t, v in (('Cho', g['cho_ai']), ('Khách nhận được', g['ket_qua'])) if v) for g in goi])
    t = rows(db.execute("SELECT loai,ten,nd,tt FROM dv_tri WHERE bo=0 AND loai IN('so','cam') ORDER BY id LIMIT 600"))
    muc('SỐ LIỆU ĐƯỢC DÙNG. Viết đúng như dưới, không làm tròn, không suy thêm số khác:', [f"- {r['ten']}: {che(r['nd'])}" for r in t if r['loai'] == 'so' and r['tt'] == 'dung'], 'Chưa có số nào được phép dùng. Không đưa con số nào về doanh nghiệp vào bài.')
    muc('SỐ LIỆU CHƯA ĐƯỢC DÙNG, còn chờ bằng chứng hoặc đang lệch nhau:', [f"- {r['ten']}" for r in t if r['loai'] == 'so' and r['tt'] != 'dung'])
    muc('CÂU CẤM. Không viết, không viết lại bằng từ gần nghĩa:', [f"- {r['ten']}" + (f" (gợi ý: {che(r['nd'])})" if r['nd'] else '') for r in t if r['loai'] == 'cam'])
    ra.append('KHI VIẾT: câu nào nói về doanh nghiệp thì ghi tên phần đã lấy ở trên. Không tìm thấy nguồn thì đừng viết, liệt kê chỗ thiếu ở cuối.')
    return che('\n\n'.join(ra))  # cả tên mục người dùng đặt


# ---------- Điểm mù ----------
def diem_mu(db):
    """[{muc: do|cam, chu, duong}] những chỗ hồ sơ còn hở, để người phụ trách không phải tự nhớ."""
    d, ra = ds(db), []

    def them(muc, ds_, cau, loc=''):
        if ds_:
            ten = ', '.join(r['ten'] for r in ds_[:3]) + (f' và {len(ds_) - 3} phần khác' if len(ds_) > 3 else '')
            ra.append(dict(muc=muc, chu=f'{len(ds_)} phần {cau}: {ten}', duong='#ho-so-da?' + (f'mo={ds_[0]["id"]}' if len(ds_) == 1 else f'loc={loc}')))
    them('do', [r for r in d if r['bat'] and r['tt'] == TRONG], 'bắt buộc còn trống', 0)
    them('cam', [r for r in d if r['bat'] and r['tt'] == DE], 'bắt buộc mới là đề xuất', 1)
    them('cam', [r for r in d if r['qua_ra']], 'đã quá ngày rà lại', 'ra')
    them('cam', [r for r in d if r['tt'] == CHOT and not r['chot_ten']], 'đã chốt nhưng chưa có ai phía khách xác nhận', 2)
    them('cam', [r for r in d if r['tt'] == CHOT and not r['giu_id']], 'đã chốt nhưng không có người giữ', 2)
    if not next(r for r in d if r['id'] == 'chua_biet')['nd']:
        ra.append(dict(muc='cam', chu='Phần Điều chưa biết để trống: chưa ai ghi còn phải hỏi khách điều gì', duong='#ho-so-da?mo=chua_biet'))
    cam = [r[0] for r in db.execute("SELECT ten FROM dv_tri WHERE bo=0 AND loai='cam' LIMIT 1000")]
    for r in d:
        if not r['nd'] or r['id'] not in SOI_CAM:
            continue
        if thay := [c for c in cam if marketing.soi(r['nd'], [c], gia=False)]:
            ra.append(dict(muc='do', chu=f'Phần {r["ten"]} đang chứa câu cấm "{thay[0]}"', duong=f'#ho-so-da?mo={r["id"]}'))
        elif thay := [c for c in TUYET_DOI if marketing.soi(r['nd'], [c], gia=False)]:
            ra.append(dict(muc='cam', chu=f'Phần {r["ten"]} dùng từ "{thay[0]}": phải có tài liệu chứng minh còn hạn mới được đưa vào quảng cáo', duong=f'#ho-so-da?mo={r["id"]}'))
    return ra
