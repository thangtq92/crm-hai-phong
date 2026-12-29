"""Bảng sản xuất nội dung của dự án Dịch vụ: bài website, case study, video, sale kit, tin tức, tư liệu. API ở api_dv_sx.py, câu đọc ở dv_sx_doc.py.

Mỗi loại có chuỗi bước riêng, khai ở LOAI. Bước 'lam' là có người đang làm, 'duyet' là chờ duyệt, 'xong' là bước cuối. Bước chỉ đổi qua buoc().
Bước làm có 'can' thì phải có link đó mới đi tiếp. Đã qua bước nào thì link nộp ở bước đó bị khóa, để thứ đem dùng đúng là thứ đã duyệt."""
import json

from . import core, dv_ben_khach as bk, dv_mkt as M, quyen
from .core import Loi, bay_gio, bo_dau_cau, chuoi, doc_int, doc_ngay, hom_nay, nhat_ky, one, sua

core.SCHEMA += """
CREATE TABLE IF NOT EXISTS dv_sx(id INTEGER PRIMARY KEY, loai TEXT NOT NULL, ten TEXT NOT NULL, tt INTEGER NOT NULL DEFAULT 0, xong INTEGER NOT NULL DEFAULT 0, nd TEXT NOT NULL DEFAULT '{}', ghi_chu TEXT NOT NULL DEFAULT '',
  hm_id INTEGER, lam_id INTEGER, lam2_id INTEGER, dang_id INTEGER, duyet_id INTEGER, tu TEXT NOT NULL DEFAULT '', han TEXT NOT NULL DEFAULT '', ngay TEXT NOT NULL DEFAULT '', xong_ngay TEXT NOT NULL DEFAULT '',
  tra TEXT NOT NULL DEFAULT '', gui_luc TEXT NOT NULL DEFAULT '', khach_ten TEXT NOT NULL DEFAULT '', khach_ngay TEXT NOT NULL DEFAULT '', dt TEXT NOT NULL DEFAULT '{}',
  boi INTEGER, created TEXT NOT NULL, updated TEXT NOT NULL, bo INTEGER NOT NULL DEFAULT 0, mau INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS dvsx_loai ON dv_sx(bo, loai, tt, han);
CREATE INDEX IF NOT EXISTS dvsx_lam ON dv_sx(lam_id);
CREATE INDEX IF NOT EXISTS dvsx_hm ON dv_sx(hm_id) WHERE hm_id IS NOT NULL;
"""
M.BANG['sx'] = ('dv_sx', 'mục sản xuất')

# cột: (khóa, tên, kiểu chu|dai|link|chon). Kiểu chon thêm danh sách lựa chọn (xếp từ tốt tới không có) và tên gọn để hiện ở danh sách. bước: (tên, kiểu lam|duyet|xong, link phải có để đi tiếp)
_BAI = [('Ý tưởng', 'lam', ''), ('Đang viết', 'lam', 'ban_viet'), ('Chờ duyệt', 'duyet', ''), ('Chờ đăng', 'lam', 'link_dang'), ('Đã đăng', 'xong', '')]
_KB = [('Brief', 'lam', ''), ('Viết kịch bản', 'lam', 'kich_ban'), ('Duyệt kịch bản', 'duyet', '')]
_NGANH = ('nganh', 'Ngành', 'chu')  # loại có ô này thì xem, lọc được theo ngành
_VIET = {'lam_id': 'Người viết', 'dang_id': 'Người đăng'}
LOAI = {
    'web': dict(ten='Bài website', icon='dich', nguoi=_VIET, buoc=_BAI,
                cot=[('tu_khoa', 'Từ khóa chính', 'chu'), ('tu_khoa_phu', 'Từ khóa phụ', 'dai'), ('nhom_tk', 'Nhóm từ khóa', 'chu'), ('intent', 'Ý định tìm kiếm', 'chu'), ('persona', 'Người đọc', 'chu'), ('muc_tieu', 'Mục tiêu bài', 'chu'), ('chu_de', 'Chủ đề', 'chu'),
                     ('ban_viet', 'Bài tiếng Việt', 'link'), ('ban_en', 'Bài tiếng Anh', 'link'), ('hinh', 'Hình ảnh', 'link'), ('link_dang', 'Link đã đăng', 'link')]),
    'case': dict(ten='Case study', icon='viec', nguoi=_VIET, buoc=_BAI, cot=[_NGANH, ('nguon', 'Nguồn tư liệu', 'link'), ('ban_viet', 'Bài viết', 'link'), ('ban_en', 'Bản tiếng Anh', 'link'), ('hinh', 'Hình ảnh', 'link'), ('link_dang', 'Link đã đăng', 'link')]),
    'video': dict(ten='Video', icon='loa', nguoi={'lam_id': 'Người viết kịch bản', 'lam2_id': 'Người làm video', 'dang_id': 'Người đăng'},
                  buoc=[*_KB, ('Dựng video', 'lam', 'ban_nhap'), ('Duyệt video', 'duyet', ''), ('Chờ đăng', 'lam', 'link_dang'), ('Đã đăng', 'xong', '')],
                  cot=[_NGANH, ('brief', 'Đề bài', 'link'), ('kich_ban', 'Kịch bản', 'link'), ('ban_nhap', 'Bản dựng thử', 'link'), ('ban_cuoi', 'Bản cuối', 'link'), ('nguon', 'Tài nguyên', 'link'), ('kenh', 'Kênh phân phối', 'chu'), ('link_dang', 'Link đã đăng', 'link')]),
    'kit': dict(ten='Sale kit', icon='hop', nguoi={'lam_id': 'Người viết kịch bản', 'lam2_id': 'Người làm sale kit', 'dang_id': 'Người phát hành'},
                buoc=[*_KB, ('Làm bản nháp', 'lam', 'ban_nhap'), ('Duyệt bản nháp', 'duyet', ''), ('Ra bản cuối', 'lam', 'ban_cuoi'), ('Dùng được', 'xong', '')],
                cot=[('nganh', 'Nhóm ngành', 'chu'), ('brief', 'Đề bài', 'link'), ('kich_ban', 'Kịch bản', 'link'), ('ban_nhap', 'Bản nháp', 'link'), ('ban_cuoi', 'Bản cuối', 'link'), ('nguon', 'Tài nguyên', 'link'), ('kenh', 'Kênh phân phối', 'chu')]),
    'tin': dict(ten='Tin tức, sự kiện', icon='chuong', nguoi=_VIET, buoc=_BAI, cot=[_NGANH, ('brief', 'Đề bài', 'link'), ('nguon', 'Nguồn tư liệu', 'link'), ('ban_viet', 'Bài viết', 'link'), ('ban_en', 'Bản tiếng Anh', 'link'), ('hinh', 'Hình ảnh', 'link'), ('link_dang', 'Link đã đăng', 'link')]),
    'tu_lieu': dict(ten='Tư liệu dự án', icon='kho', nguoi={'lam_id': 'Người thu thập'}, buoc=[('Cần thu thập', 'lam', ''), ('Đang thu thập', 'lam', 'thu_muc'), ('Chờ kiểm', 'duyet', ''), ('Dùng được', 'xong', '')],
                    cot=[('nganh', 'Nhóm dự án (ngành)', 'chu'),
                         ('ky_thuat', 'Dữ liệu kỹ thuật', 'link'), ('ky_thuat_tt', 'Trạng thái tài liệu kỹ thuật', 'chon', ('Đã có', 'Chưa có', 'Không có'), 'Kỹ thuật'),
                         ('hien_truong', 'Tư liệu hiện trường', 'link'), ('hien_truong_tt', 'Trạng thái tư liệu hiện trường', 'chon', ('Đã thu thập', 'Chưa thu thập', 'Không thể thu thập'), 'Hiện trường'),
                         ('marketing', 'Tư liệu marketing', 'link'), ('khach', 'Chủ đầu tư, tổng thầu', 'chu'), ('dia_diem', 'Địa điểm', 'chu'), ('nam', 'Năm', 'chu'), ('thiet_bi', 'Thiết bị', 'dai'), ('thu_muc', 'Thư mục ảnh, tài liệu', 'link'), ('quyen_dung', 'Được dùng công khai', 'chu')]),
}
BUOC = {'toi': 'Chuyển bước', 'duyet': 'Duyệt', 'tra': 'Trả sửa', 'rut': 'Rút về để sửa', 'mo_lai': 'Mở lại để sửa'}
NGUOI = ('lam_id', 'lam2_id', 'dang_id')
DAI = {'chu': 300, 'dai': 4000}


def khai():
    """Khai báo các loại cho màn hình."""
    return [dict(ma=k, ten=v['ten'], icon=v['icon'], nguoi=v['nguoi'], buoc=[dict(ten=t, kieu=ki, can=c) for t, ki, c in v['buoc']], cot=[dict(khoa=c[0], ten=c[1], kieu=c[2]) | (dict(chon=c[3], gon=c[4]) if c[2] == 'chon' else {}) for c in v['cot']]) for k, v in LOAI.items()]


def lua_chon(cot, v):
    """Lựa chọn khớp với chữ gửi lên, không kể hoa thường, dấu. None: không có trong danh sách."""
    k = bo_dau_cau(v or '')
    return next((c for c in cot[3] if bo_dau_cau(c) == k), None) if k else ''


def doc_loai(v):
    return M.doc_chon(v, LOAI, 'Loại')


def pham_vi(x):
    if x.co('xem_het'):
        return 's.bo=0', []
    return 's.bo=0 AND ? IN(s.lam_id,s.lam2_id,s.dang_id,s.duyet_id,s.boi)', [x.user['id']]


def lay(x, id_):
    dk, a = pham_vi(x)
    r = one(x.db.execute(f'SELECT s.* FROM dv_sx s WHERE s.id=? AND {dk}', (doc_int(id_, 'Mã'), *a)))
    if not r:
        raise Loi('Không có mục này, hoặc bạn không được xem', 404)
    return r


def duoc_lam(s, user, duyet):
    """Nút người này bấm được. duyet: tập người duyệt được. Người làm không tự duyệt, trừ khi dự án không còn ai khác duyệt được."""
    co, ds = (lambda k: quyen.co(user, k)), []
    if not co('ghi'):
        return ds
    lam, ql, kieu = user['id'] in [s[k] for k in NGUOI], co('hm_giao'), LOAI[s['loai']]['buoc'][s['tt']][1]
    minh = lam or s['boi'] == user['id'] and not any(s[k] for k in NGUOI)
    if kieu == 'lam' and (minh or ql):
        ds.append('toi')
    if kieu == 'duyet':
        if co('hm_duyet') and (not lam or not duyet - {user['id']}):
            ds += ['duyet', 'tra']
        if minh or ql:
            ds.append('rut')
    if (ql or co('hm_duyet')) and kieu != 'duyet' and _lui(s) is not None:
        ds.append('mo_lai')
    if minh or ql:
        ds.append('sua')
    if ql or minh and s['tt'] < 2:
        ds.append('bo')
    return ds


def _lui(s):
    """Bước làm ngay trước lần duyệt gần nhất đã qua, hoặc None khi chưa qua lần duyệt nào."""
    b = LOAI[s['loai']]['buoc']
    qua = [i for i in range(s['tt']) if b[i][1] == 'duyet']
    return qua[-1] - 1 if qua else None


def doc_nd(loai, v, cu=None):
    """Các ô riêng của loại này. Ô không gửi thì giữ nguyên."""
    from .dich_vu import doc_link
    v, kq = v if v is not None else {}, dict(cu or {})
    if not isinstance(v, dict) or set(v) - {c[0] for c in LOAI[loai]['cot']}:
        raise Loi('Có ô không thuộc loại này')
    for cot in LOAI[loai]['cot']:
        k, ten, kieu = cot[:3]
        if k not in v:
            continue
        kq[k] = doc_link(v[k], ten) if kieu == 'link' else lua_chon(cot, chuoi(v[k], 80)) if kieu == 'chon' else chuoi(v[k], DAI[kieu])
        if kq[k] is None:
            raise Loi(f"{ten}: chọn một trong {', '.join(cot[3])}")
    return {k: t for k, t in kq.items() if t}


def luu(x, b):
    from . import dich_vu
    cu, db, uid = lay(x, b['id']) if b.get('id') else None, x.db, x.user['id']
    if cu and 'sua' not in duoc_lam(cu, x.user, set()):
        raise Loi('Bạn chỉ sửa được phần của mình', 403)
    M.khop_ban(cu, b, 'Mục này')
    loai, g = cu['loai'] if cu else doc_loai(b.get('loai')), cu or {}
    nd_cu = json.loads(g.get('nd') or '{}')
    nd, L = doc_nd(loai, b.get('nd'), nd_cu), LOAI[loai]
    d = dict(ten=chuoi(b.get('ten'), 200), ghi_chu=chuoi(b.get('ghi_chu'), 4000), tu=doc_ngay(b.get('tu'), 'Ngày bắt đầu', False), han=doc_ngay(b.get('han'), 'Hạn', False), ngay=doc_ngay(b.get('ngay'), 'Ngày đăng dự kiến', False),
             hm_id=M.doc_gan(db, 'hm', b.get('hm_id'), g.get('hm_id')), duyet_id=M.doc_nguoi(db, b.get('duyet_id'), 'Người duyệt', g.get('duyet_id')),
             dt=bk.doc(db, x.user, bk.vai_sx(L), b.get('dt'), g.get('dt') or '{}'), **{k: M.doc_nguoi(db, b.get(k), t, g.get(k)) for k, t in L['nguoi'].items()})
    if not d['ten']:
        raise Loi('Nhập tên')
    if d['tu'] and d['han'] and d['tu'] > d['han']:
        raise Loi('Hạn phải sau ngày bắt đầu')
    if not x.co('hm_giao'):  # người làm chỉ sửa nội dung, không tự giao cho người khác, không gắn vào hạng mục không thấy
        d |= {k: g.get(k) for k in (*L['nguoi'], 'duyet_id', 'hm_id')} | {'dt': g.get('dt') or '{}'}
        if not cu:
            d['lam_id'] = uid
    if d['duyet_id'] and d['duyet_id'] in [d.get(k) for k in L['nguoi']]:
        raise Loi('Người duyệt phải khác người làm')
    if d['duyet_id'] and d['duyet_id'] != g.get('duyet_id') and d['duyet_id'] not in dich_vu.nguoi_duyet(db):
        raise Loi('Người được chọn chưa có quyền duyệt')
    ten = {c[0]: c[1] for c in L['cot']}
    if cu and (khoa := [ten[c] for _, _, c in L['buoc'][:cu['tt']] if c and nd.get(c, '') != nd_cu.get(c, '')]):
        raise Loi(f"{', '.join(khoa)} đã nộp nên không đổi được. Rút về hoặc mở lại rồi hãy sửa", 409)
    i = M.ghi(db, 'sx', cu, d | dict(nd=json.dumps(nd, ensure_ascii=False)) | ({} if cu else dict(loai=loai)), uid)
    M.nk(db, 'sx', i, uid, 'Sửa' if cu else 'Tạo mới', ', '.join(ten[k] for k in ten if nd.get(k, '') != nd_cu.get(k, '')) if cu else '')
    if not cu:
        nhat_ky(db, uid, f"Thêm {L['ten'].lower()}", d['ten'])
    return i


def buoc(x, b):
    """{id, viec, nd, link, han, xong_ngay, khach_ten, khach_ngay}: nơi duy nhất đổi bước."""
    from . import dich_vu
    s, viec, db, uid = lay(x, b.get('id')), b.get('viec'), x.db, x.user['id']
    L = LOAI[s['loai']]
    ten_buoc, kieu, can = L['buoc'][s['tt']]
    if viec not in BUOC:
        raise Loi('Thao tác không hợp lệ')
    if viec not in duoc_lam(s, x.user, dich_vu.nguoi_duyet(db)):
        if viec == 'duyet' and kieu == 'duyet' and uid in [s[k] for k in NGUOI]:
            raise Loi('Người làm không tự duyệt phần của mình', 403)
        raise Loi(f'Mục đang ở bước "{ten_buoc}", hoặc bạn không có quyền làm bước này', 409)
    nd, link, o = chuoi(b.get('nd'), 2000), dich_vu.doc_link(b.get('link')), json.loads(s['nd'])
    han = doc_ngay(b.get('han'), 'Hạn bước sau', False)
    d = {}
    if viec in ('toi', 'duyet'):
        toi = s['tt'] + 1
        if viec == 'toi' and can:
            o[can] = link or o.get(can, '')
            if not o[can]:
                raise Loi(f"Dán link {next(c[1] for c in L['cot'] if c[0] == can).lower()} trước khi chuyển bước")
        if viec == 'toi' and not any(s[k] for k in NGUOI) and not set(json.loads(s['dt'])) - {'duyet'}:
            raise Loi('Chưa có người làm. Chọn người trước')
        d = dict(tt=toi, tra='', nd=json.dumps(o, ensure_ascii=False), **({'han': han} if han else {}), **({'gui_luc': bay_gio()} if L['buoc'][toi][1] == 'duyet' else {}))
        if viec == 'duyet' and (ai := chuoi(b.get('khach_ten'), 80)):  # ghi lại người phía khách đã đồng ý
            ngay = doc_ngay(b.get('khach_ngay') or hom_nay(), 'Ngày khách duyệt')
            if not x.co('hm_khach'):
                raise Loi('Bạn chưa có quyền ghi kết quả khách duyệt', 403)
            if ngay > hom_nay():
                raise Loi('Ngày khách duyệt không được ở tương lai')
            if not (link or nd):
                raise Loi('Cần bằng chứng khách duyệt: dán link, hoặc ghi khách xác nhận ở đâu')
            d |= dict(khach_ten=ai, khach_ngay=ngay)
            nd = f'{dich_vu.TEN_KHACH} duyệt: {ai}, {core.ngay_vn(ngay)}. {nd} {link}'.strip()
        if L['buoc'][toi][1] == 'xong':
            xong = doc_ngay(b.get('xong_ngay') or hom_nay(), 'Ngày hoàn thành')
            if xong > hom_nay():
                raise Loi('Ngày hoàn thành không được ở tương lai')
            d |= dict(xong=1, xong_ngay=xong)
    else:
        if viec != 'rut' and len(nd) < 5:
            raise Loi('Ghi rõ lý do để người làm biết phải sửa gì')
        d = dict(tt=_lui(s) if viec == 'mo_lai' else s['tt'] - 1, xong=0, xong_ngay='', khach_ten='', khach_ngay='', **({} if viec == 'rut' else {'tra': nd}), **({'han': han} if han else {}))
    sua(db, 'dv_sx', s['id'], d | dict(updated=bay_gio()))
    ten = f"{BUOC[viec]}: {L['buoc'][d['tt']][0]}" if viec == 'toi' else f'{BUOC[viec]} ({ten_buoc.lower()})'
    M.nk(db, 'sx', s['id'], uid, ten, nd)
    nhat_ky(db, uid, ten, s['ten'])
    return d['tt']


def them(x, ds):
    """Thêm nd dạng bảng, nut, tre. Trễ: quá hạn khi đang ở bước làm, hoặc quá ngày đăng dự kiến mà chưa xong."""
    from . import dich_vu
    duyet, nay = dich_vu.nguoi_duyet(x.db), hom_nay()
    for s in ds:
        s['nut'] = duoc_lam(s, x.user, duyet)
        s['nd'] = json.loads(s['nd'])
        s['cho'] = LOAI[s['loai']]['buoc'][s['tt']][1] == 'duyet'
        s['tre'] = not s['xong'] and (bool(s['han']) and s['han'] < nay and not s['cho'] or bool(s['ngay']) and s['ngay'] < nay)
    return bk.hien(x.db, ds)
