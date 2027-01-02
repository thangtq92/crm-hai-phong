"""Báo cáo tuần gửi khách của dự án Dịch vụ: CRM soạn sẵn, người sửa, người khác duyệt, rồi người tự chép hoặc tải về để gửi. Không có đường nào ở đây gửi ra ngoài hay đưa lên cổng đối tác.

Luật:
- Chỉ lấy những cột khai tay trong soan(). Hạn gốc, số lần lùi, người làm, ghi chú, chỗ vướng, giờ, tiền, rủi ro không nằm trong câu hỏi nào nên không thể lọt ra.
- Chỉ hạng mục cần khách duyệt hoặc đã chia cho khách, bài đã đăng hoặc đã duyệt lịch, chỉ số đã bật chia. Họ tên nhân viên lỡ nằm trong chữ thì thay bằng tên công ty, cả lúc soạn lẫn lúc người sửa lưu.
- Một tuần một bản (dv_bct.tuan là thứ Hai, không trùng). Sửa sau khi duyệt thì về đang soạn. Mỗi lần duyệt chép nguyên văn sang dv_bct_ban, không câu lệnh nào sửa lại dòng đó.
- Báo cáo tháng (dv_bct_thang.py), quý, năm, cả hợp đồng (dv_bct_ky.py) nằm chung bảng, chung luật, chung đường ghi; khác nhau ở KY, tra theo loai_ky() của cột tuan.
- Báo cáo tháng đã lấy đủ số của tuần nào thì phần việc xong, bài đăng của tuần đó trích từ bản tháng, và chỉ trích khi bản tháng đang ở Đã duyệt. Chưa duyệt thì để trống, nhắc người soạn, xem trich(). Bản tuần có rồi thì không tự đổi theo bản tháng.
- Ai đã đụng vào bản đang soạn thì không tự duyệt khi còn người duyệt khác, xem _duyet_duoc()."""
import json
import re

from . import bao_tin, dich_vu as dv, dv_cong, dv_ky, dv_mkt as M, dv_suc, du_an, marketing, nhan, quyen
from .core import Loi, bay_gio, chen, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, rows, sua

SOAN, CHO, DUYET = range(3)
TT = ['Đang soạn', 'Chờ duyệt', 'Đã duyệt']
# (khóa, tên khách đọc, dài nhất, lời nhắc cho người soạn). Mục 'mo', 'nhan' là chữ tự viết, CRM không điền
PHAN = [('mo', 'Lời mở đầu', 1000, 'Không bắt buộc'), ('xong', 'Đã xong trong tuần', 6000, 'Mỗi dòng một việc'), ('bai', 'Bài đã đăng', 6000, 'Mỗi dòng một bài'), ('so', 'Chỉ số', 4000, 'Chỉ gồm chỉ số đã bật cho khách xem'),
        ('cho', 'Đang chờ anh chị', 6000, 'Việc khách cần duyệt hoặc cần gửi'), ('toi', 'Việc sắp tới', 6000, 'Tới hết tuần sau'), ('nhan', 'Lời nhắn thêm', 1000, 'Không bắt buộc')]
TU_VIET = ('mo', 'nhan')
TRONG = {'xong': 'Tuần này chưa có hạng mục nào xong.', 'bai': 'Tuần này chưa có bài nào đăng.', 'so': 'Chưa có số.', 'cho': 'Hiện chưa có việc nào chờ anh chị.', 'toi': 'Chưa có việc nào đã hẹn ngày.'}
DAI = 60  # dòng mỗi mục, quá thì ghi "và N mục khác"
KHACH = 'h.bo=0 AND (h.khach_duyet=1 OR h.chia=1)'
NOI_BO = re.compile(r'(?<!\w)(giá vốn|giá sàn|lương|thưởng|giờ công|giờ làm|số giờ|hạn gốc|hạn cũ|hạn ban đầu|lùi hạn|dời hạn|nội bộ|lợi nhuận|ngân sách)(?!\w)', re.I)
MAU = re.compile(r'\(mẫu\)', re.I)


# ---------- Soạn ----------
def _ngay(s):
    return ngay_vn(s)[:5]


def _so(n):
    return f'{n:,.2f}'.rstrip('0').rstrip('.').translate(str.maketrans(',.', '.,'))


def _hm(db, dk, a, xep):
    """[(tên, hạn hiện tại, hạn khách trả lời, link, trạng thái)] và số dòng thật có."""
    n = db.execute(f'SELECT COUNT(*) FROM dv_hm h WHERE {KHACH} AND {dk}', a).fetchone()[0]
    return rows(db.execute(f'SELECT h.ten,h.han,h.khach_han,h.link,h.tt FROM dv_hm h WHERE {KHACH} AND {dk} ORDER BY {xep},h.id LIMIT {DAI}', a)), n


def _bai(db, dk, a, xep):
    n = db.execute(f'SELECT COUNT(*) FROM dv_bai WHERE bo=0 AND {dk}', a).fetchone()[0]
    return rows(db.execute(f'SELECT ten,kenh,ngay,dang_ngay,link FROM dv_bai WHERE bo=0 AND {dk} ORDER BY {xep},id LIMIT {DAI}', a)), n


def _dong(ds, n, viet):
    return [viet(d) for d in ds] + ([f'Và {n - len(ds)} mục khác'] if n > len(ds) else [])


def _chi_so(db, ky, loai='thang'):
    """Chỉ số đã bật chia của một kỳ, mặc định là tháng. Chưa nhập số thì ghi chưa có, tuần đã qua còn thiếu số thì ghi chưa đủ, không suy ra."""
    ten = f'tháng {int(ky[5:])}' if loai == 'thang' else f'quý {ky[6:]}/{ky[:4]}' if loai == 'quy' else f'năm {ky}'
    for k in [k for k in dv_ky.tong_hop(db, loai, ky)['ds'] if k['hs'] and k['hs']['chia']][:DAI]:
        dv_, dau = f" {k['don_vi']}" if k['don_vi'] else '', f"{k['ten']}, {ten}: "
        yield dau + (f"{_so(k['thuc'])}{dv_}" if k['thuc'] is not None else 'chưa có số') + (f", mục tiêu {_so(k['muc'])}{dv_}" if k['muc'] is not None else '') + (', chưa đủ số các tuần' if k['thieu'] and k['thuc'] is not None else '')


thang_cua = dv_suc.thang_cua


TRICH = ('xong', 'bai')  # mục của báo cáo tuần trích từ báo cáo tháng


def trich(db, tu):
    """Phần của tuần này trong báo cáo tháng → (đã duyệt chưa, {xong, bai}). Bản tháng chưa duyệt thì hai mục để trống, không lấy chữ đang soạn.
    Chưa có bản tháng, hoặc bản tháng lấy số khi tuần chưa hết, thì không có gì để trích: trả None, tuần tự lấy số gốc."""
    r = one(db.execute('SELECT nd,lay_ngay,tt FROM dv_bct WHERE tuan=?', (thang_cua(tu),)))
    nd = json.loads(r['nd']) if r and r['lay_ngay'] > cong_ngay(tu, 6) else {}
    if f'xong_{tu}' not in nd:
        return None
    return r['tt'] == DUYET, {k: (nd[f'{k}_{tu}'] or TRONG[k]) if r['tt'] == DUYET else '' for k in TRICH}


def _thieu_thang(db, tu, nd):
    """Lời nhắc khi báo cáo tuần còn trống mục đáng lẽ trích từ báo cáo tháng, hoặc đang có chữ trong khi bản tháng chưa duyệt: bản soạn từ trước có thể đã chép chữ của bản tháng. Không so từng chữ, vì bản tháng có thể đã sửa tiếp.
    Chỉ người soạn, người duyệt đọc, không nằm trong bản gửi khách."""
    t = trich(db, tu)
    if not t:
        return []
    ten, co = f'báo cáo tháng {int(thang_cua(tu)[5:])}', [p[1] for p in PHAN if p[0] in TRICH and nd[p[0]] not in ('', TRONG[p[0]])]
    ra = [f'{ten.capitalize()} chưa duyệt mà mục {", ".join(co)} đang có chữ, có thể lấy từ bản tháng đang soạn. Đối chiếu từng dòng trước khi duyệt'] if co and not t[0] else []
    return ra if all(nd[k] for k in TRICH) else ra + [f'{ten.capitalize()} đã duyệt mà mục việc đã xong hoặc bài đã đăng còn trống, bấm Lấy lại số mới để trích' if t[0] else f'Chưa có {ten} đã duyệt nên việc đã xong, bài đã đăng không tự điền. Duyệt báo cáo tháng rồi bấm Lấy lại số mới, hoặc bấm Sửa để tự ghi']


def _kem(h):
    return f": {h['link']}" if h['link'] else ''


def _kenh(b):
    return f"{b['ten']} ({M.KENH.get(b['kenh'], 'Khác')})"


def viec_tuan(db, tu):
    """Dòng việc đã xong, bài đã đăng của một tuần. Báo cáo tuần và báo cáo tháng cùng lấy ở đây."""
    return {'xong': _dong(*_hm(db, 'h.tt=3 AND h.xong_luc>=? AND h.xong_luc<?', (tu, cong_ngay(tu, 7)), 'h.xong_luc'), lambda h: h['ten'] + _kem(h)),
            'bai': _dong(*_bai(db, 'tt=5 AND dang_ngay>=? AND dang_ngay<=?', (tu, cong_ngay(tu, 6)), 'dang_ngay'), lambda b: f"{_kenh(b)}, {_ngay(b['dang_ngay'])}{_kem(b)}")}


def cho_khach(db):
    return _dong(*_hm(db, "(h.tt=2 OR h.ben='khach' AND h.tt=0)", (), 'h.tt DESC,h.khach_han,h.han'),
                 lambda h: ('' if h['ten'].lower().startswith('duyệt ') else 'Duyệt: ') + h['ten'] + (f", hẹn trả lời {_ngay(h['khach_han'])}" if h['khach_han'] else '') + _kem(h) if h['tt'] == dv.KHACH else h['ten'] + (f", hẹn {_ngay(h['han'])}" if h['han'] else ''))


def sap_toi(db, tu, den):
    return (_dong(*_hm(db, "h.ben='hp' AND h.tt<2 AND h.han>=? AND h.han<=?", (tu, den), 'h.han'), lambda h: f"{h['ten']}, hẹn {_ngay(h['han'])}")
            + _dong(*_bai(db, 'tt=4 AND ngay>=? AND ngay<=?', (tu, den), 'ngay'), lambda b: f"Đăng bài {_kenh(b)}, {_ngay(b['ngay'])}"))


def ghep(ds, trong=TRONG):
    return {k: '\n'.join(' '.join(d.split()) for d in v) or trong.get(k, '') for k, v in ds.items()} | dict.fromkeys(TU_VIET, '')


def soan(db, tu):
    """Chữ soạn sẵn cho tuần bắt đầu thứ Hai `tu` → {mục: chữ}. Trạng thái chờ và việc sắp tới tính lúc soạn."""
    den, nay = cong_ngay(tu, 6), hom_nay()
    ds = viec_tuan(db, tu) | {'so': list(_chi_so(db, dv_suc.thang_so(tu, nay))), 'cho': cho_khach(db), 'toi': sap_toi(db, max(tu, nay), cong_ngay(den, 7))}
    return _che(db, ghep(ds) | (trich(db, tu) or (0, {}))[1])


def _che(db, nd):
    return dv_cong._che(db, nd)


def viet(tu, lay_ngay, nd):
    """Nguyên văn bản khách nhận. Mục để trống thì không có trong bản."""
    return viet_khoi(f'Báo cáo tuần {_ngay(tu)} đến {ngay_vn(cong_ngay(tu, 6))}', lay_ngay, nd, PHAN)


def viet_khoi(tieu, lay_ngay, nd, phan, trong=TRONG):
    khoi = [f"{tieu}, {du_an.D['ten']}\nSố liệu tính tới {ngay_vn(lay_ngay)}"]
    for k, ten, _, _ in phan:
        if nd.get(k):
            khoi.append(nd[k] if k in TU_VIET else ten + '\n' + (nd[k] if nd[k] == trong.get(k.split('_')[0]) else '\n'.join('- ' + d for d in nd[k].split('\n'))))
    return '\n\n'.join(khoi)


def loai_ky(khoa):
    """Loại kỳ của cột tuan: 2026-12-28 (thứ Hai) | 2026-12 | 2026-Q4 | 2026 | HD-<mã hợp đồng gốc>"""
    return next((k for k, mau in MAU_KY.items() if re.fullmatch(mau, khoa)), '')


MAU_KY = {'tuan': r'\d{4}-\d\d-\d\d', 'thang': r'\d{4}-\d\d', 'quy': r'\d{4}-Q[1-4]', 'nam': r'\d{4}', 'hd': r'HD-[1-9]\d{0,9}'}
# loại kỳ → cách soạn(db, ky, có quyền Hợp đồng), cách viết(db, ky, ngày lấy số, nd), các phần(ky, nd), tên gọi. dv_bct_thang.py, dv_bct_ky.py thêm loại
KY = {'tuan': dict(soan=lambda db, ky, hop: soan(db, ky), viet=lambda db, *a: viet(*a), phan=lambda ky, nd=None: PHAN, ten=lambda ky: f'tuần {_ngay(ky)}')}


def _ky(bc):
    return KY[loai_ky(bc['tuan'])]


def _viet_bc(db, bc):
    return _ky(bc)['viet'](db, bc['tuan'], bc['lay_ngay'], bc['nd'])


def _canh_bc(db, bc):
    return (_thieu_thang(db, bc['tuan'], bc['nd']) if loai_ky(bc['tuan']) == 'tuan' else []) + canh(db, bc['nd'])


# ---------- Đọc ----------
def _tuan(ngay):
    tu = dv_suc._tuan(doc_ngay(ngay, 'Ngày', False) or hom_nay())[0]
    if tu > hom_nay():
        raise Loi('Tuần này chưa tới')
    return tu


def _lay(db, id_):
    r = one(db.execute('SELECT * FROM dv_bct WHERE id=?', (doc_int(id_, 'Mã báo cáo'),)))
    if not r:
        raise Loi('Không có báo cáo này', 404)
    return r | {'nd': json.loads(r['nd']), 'tay': json.loads(r['tay'])}


def mo(x, id_):
    """Mở theo mã người dùng gửi lên. Báo cáo cả hợp đồng chỉ người xem được Hợp đồng mở."""
    bc = _lay(x.db, id_)
    if loai_ky(bc['tuan']) == 'hd' and not x.co('hop-dong'):
        raise Loi('Phần theo hợp đồng cần quyền xem Hợp đồng', 403)
    return bc


def _duyet_duoc(bc, uid, duyet):
    """Chưa đụng vào thì duyệt được. Người duyệt nào cũng đã đụng vào thì chỉ người sửa sau cùng không được, trừ khi chỉ có một mình họ."""
    khac = duyet - {uid}
    return uid not in bc['tay'] or not khac or not khac - set(bc['tay']) and bc['sua_boi'] != uid


def nut(db, bc, user):
    """Việc người này bấm được. Màn và máy chủ cùng đọc từ đây."""
    co = lambda k: quyen.co(user, k)  # noqa: E731
    if not co('ghi'):
        return []
    ds = ['sua', 'lay_lai'] if co('hm_giao') else []
    if bc['tt'] == SOAN and co('hm_giao'):
        ds.append('gui')
    if bc['tt'] == CHO and co('hm_duyet'):
        ds.append('tra')
        if _duyet_duoc(bc, user['id'], dv.nguoi_duyet(db)):
            ds.append('duyet')
    return ds


def canh(db, nd):
    """Chỗ nên đọc lại trước khi duyệt. Máy chỉ bắt được chữ quen, người duyệt vẫn phải đọc hết."""
    chu, ra = '\n'.join(v for v in nd.values() if v), []
    if tu := sorted({t.lower() for t in NOI_BO.findall(chu)}):
        ra.append('Có chữ hay dùng trong nội bộ: ' + ', '.join(tu))
    if dv_cong._TIEN.search('\n'.join(v for k, v in nd.items() if k != 'so')):
        ra.append('Có số tiền ngoài mục Chỉ số')
    goi = {n.split()[-1] for (n,) in db.execute('SELECT name FROM users WHERE active=1') if n.split() and n.split()[-1].isalpha()}
    if goi and (ten := sorted(set(re.findall(r'(?<!\w)(?:[Aa]nh|[Cc]hị|[Ee]m|[Bb]ạn|[Cc]ô|[Cc]hú)\s+(' + '|'.join(map(re.escape, goi)) + r')(?!\w)', chu)))):
        ra.append('Có thể đang nhắc tên người trong nhóm: ' + ', '.join(ten))
    cam = [r[0] for r in db.execute("SELECT ten FROM dv_tri WHERE bo=0 AND loai='cam' LIMIT 1000")]
    ra += marketing.soi(chu, cam, gia=False)
    if MAU.search(chu):
        ra.append('Có dòng lấy từ dữ liệu mẫu')
    return ra


def _nhac(db):
    """Lời nhắc riêng cho người soạn, không nằm trong bản gửi khách."""
    n = db.execute(f"SELECT COUNT(*) FROM dv_hm h WHERE {KHACH} AND h.ben='hp' AND h.tt<2 AND h.han<>'' AND h.han<?", (hom_nay(),)).fetchone()[0]
    return f'{n} hạng mục của khách đang quá hạn. Bản soạn sẵn không nhắc tới, cân nhắc nói với khách ở Lời nhắn thêm.' if n else ''


def xem(x, ngay=''):
    """Bản của một tuần. `duyet` là lần duyệt gần nhất, nguyên văn; chỉ bản này được chép, tải khi tt là đã duyệt.
    trich: tháng mà tuần này trích được, trich_cho: tháng có bản nhưng chưa duyệt nên chưa trích được."""
    tu = _tuan(ngay)
    t = trich(x.db, tu)
    return {'tu': tu, 'den': cong_ngay(tu, 6), 'nay': hom_nay(), 'trich': thang_cua(tu) if t and t[0] else '', 'trich_cho': thang_cua(tu) if t and not t[0] else ''} | xem_ky(x, tu)


def xem_ky(x, tu):
    db = x.db
    r = db.execute('SELECT id FROM dv_bct WHERE tuan=?', (tu,)).fetchone()
    bc = _lay(db, r[0]) if r else None
    kq = {'phan': [dict(khoa=k, ten=t, dai=d, nhac=n) for k, t, d, n in KY[loai_ky(tu)]['phan'](tu, bc and bc['nd'])], 'bc': None, 'duyet': None, 'cu': [], 'lich_su': [], 'soan': x.co('hm_giao') and x.co('ghi')}
    if not bc:
        return kq
    lan = rows(db.execute('SELECT lan,luc,duyet_ten ten FROM dv_bct_ban WHERE bct_id=? ORDER BY lan DESC LIMIT 50', (bc['id'],)))
    mo = bc['tt'] != DUYET
    kq['bc'] = {k: bc[k] for k in ('id', 'so', 'tt', 'nd', 'tra', 'lay_ngay', 'sua_boi', 'updated')} | {'ten_tt': TT[bc['tt']], 'chu': _viet_bc(db, bc), 'nut': nut(db, bc, x.user), 'canh': _canh_bc(db, bc) if mo else [], 'nhac': _nhac(db) if mo else ''}
    return kq | {'duyet': ban(db, bc['id'], lan[0]['lan']) if lan else None, 'cu': lan, 'lich_su': M.ds_nk(db, 'bct', bc['id'])}


def ban(db, id_, lan):
    r = one(db.execute('SELECT lan,luc,duyet_ten ten,chu FROM dv_bct_ban WHERE bct_id=? AND lan=?', (doc_int(id_, 'Mã báo cáo'), doc_int(lan, 'Lần duyệt'))))
    if not r:
        raise Loi('Không có bản duyệt này', 404)
    return r


# ---------- Báo ở chuông ----------
def tin(db, ng):
    """Báo cáo chờ duyệt báo mọi người duyệt được nó; bị trả sửa thì báo người soạn, người đó nghỉ hay hết quyền thì báo mọi người soạn được. Không kèm nội dung, lời trả sửa.
    Dùng loại tin dv_duyet: loại Trung tâm chưa khai thì bị bỏ qua. Mã tin có số bản nên gửi lại thì chuông reo lại."""
    ds = rows(db.execute(f"SELECT id,tuan,so,tt,tay,sua_boi FROM dv_bct WHERE tt={CHO} OR tt={SOAN} AND tra<>'' ORDER BY id DESC LIMIT 100"))
    if not ds:
        return []
    duyet, hop, cho, tra = set(ng.co('hm_duyet')), set(ng.co('hop-dong')), {}, {}
    xem_duyet, xem_soan = set(ng.co('hm_duyet', 'xem_het', 'ghi')), set(ng.co('hm_giao', 'xem_het', 'ghi'))
    for bc in ds:
        bc['tay'], thay = json.loads(bc['tay']), (lambda ai, hd=loai_ky(bc['tuan']) == 'hd': ai & hop if hd else ai)
        if bc['tt'] == CHO:
            cua, ai = cho, {u for u in thay(xem_duyet) if _duyet_duoc(bc, u, duyet)}
        else:
            cua, ai = tra, thay(xem_soan) & {bc['sua_boi']} or thay(xem_soan)
        for u in ai:
            cua.setdefault(u, []).append(bc)
    return [bao_tin.mo(khoa, 'dv_duyet', [u], [f"bct{b['id']}.{b['so']}" for b in bs], f'{len(bs)} {tieu}', nd, f"#bao-cao-tuan?ban={loai_ky(bs[0]['tuan'])}&ky={bs[0]['tuan']}", nut_, 30)
            for khoa, cua, tieu, nd, nut_ in (('dv_bct_cho', cho, 'báo cáo gửi khách chờ bạn duyệt', 'Đọc hết bản khách nhận rồi bấm Duyệt hoặc Trả sửa.', 'Duyệt ngay'), ('dv_bct_tra', tra, 'báo cáo gửi khách bị trả sửa', 'Mở ra xem cần sửa gì, sửa xong thì gửi duyệt lại.', 'Xem')) for u, bs in cua.items()]


# ---------- Ghi ----------
def _khop(bc, b):
    if doc_int(b.get('so'), 'Số bản') != bc['so']:
        raise Loi('Báo cáo vừa được người khác sửa. Tải lại để xem bản mới', 409)


def _ghi(x, bc, viec, ghi_them='', **d):
    sua(x.db, 'dv_bct', bc['id'], d | dict(so=bc['so'] + 1, updated=bay_gio()))
    M.nk(x.db, 'bct', bc['id'], x.user['id'], viec, ghi_them)


def tao(x, b):
    """{ngay}: soạn bản của tuần đó. Đã có thì trả bản đang có, không soạn đè."""
    tu = _tuan(b.get('ngay'))
    t, so = trich(x.db, tu), int(thang_cua(tu)[5:])
    return tao_ky(x, tu, '' if not t else f'Việc đã xong, bài đã đăng trích từ báo cáo tháng {so}' if t[0] else f'Chưa có báo cáo tháng {so} đã duyệt, việc đã xong và bài đã đăng để trống')


def tao_ky(x, tu, ghi=''):
    luc = bay_gio()
    r = x.db.execute('SELECT id FROM dv_bct WHERE tuan=?', (tu,)).fetchone()
    if r:
        return {'id': r[0], 'moi': False}
    i = chen(x.db, 'dv_bct', dict(tuan=tu, nd=json.dumps(KY[loai_ky(tu)]['soan'](x.db, tu, x.co('hop-dong')), ensure_ascii=False), lay_ngay=hom_nay(), tay=json.dumps([x.user['id']]), sua_boi=x.user['id'], created=luc, updated=luc))
    M.nk(x.db, 'bct', i, x.user['id'], 'Soạn báo cáo', ghi)
    return {'id': i, 'moi': True}


def _doc_nd(b, phan):
    if not isinstance(b, dict) or set(b) != {p[0] for p in phan} or not all(isinstance(v, str) for v in b.values()):
        raise Loi('Nội dung gửi lên chưa đúng')
    nd = {}
    for k, ten, dai, _ in phan:
        s = chuoi(b.get(k), dai + 1)
        if len(s) > dai:
            raise Loi(f'{ten} dài quá {dai:,} chữ cái, rút gọn bớt'.replace(',', '.'))
        dong = [' '.join(d.split()) for d in s.split('\n')]
        nd[k] = re.sub(r'\n{3,}', '\n\n', '\n'.join(dong)) if k in TU_VIET else '\n'.join(t for t in (re.sub(r'^[-•*]\s+', '', d) for d in dong) if t)
    return nd


def _doi(x, bc, nd, viec, **d):
    """Nội dung đổi thì về đang soạn, phải duyệt lại. Người đã đụng vào kể từ lần duyệt trước được ghi ở `tay`."""
    tay = [] if bc['tt'] == DUYET else bc['tay']
    _ghi(x, bc, viec, nd=json.dumps(nd, ensure_ascii=False), tt=SOAN, tay=json.dumps(sorted({*tay, x.user['id']})), sua_boi=x.user['id'], **d)


def luu(x, b):
    """{id, so, nd: {mục: chữ}}, đủ mọi mục của PHAN"""
    bc = mo(x, b.get('id'))
    _khop(bc, b)
    nd = _che(x.db, _doc_nd(b.get('nd'), _ky(bc)['phan'](bc['tuan'], bc['nd'])))
    if nd != bc['nd']:
        _doi(x, bc, nd, 'Sửa, phải duyệt lại' if bc['tt'] == DUYET else 'Sửa')


def lay_lai(x, b):
    """{id, so}: lấy số mới nhất vào bản đang có. Lời mở đầu, lời nhắn người viết thì giữ."""
    bc = mo(x, b.get('id'))
    _khop(bc, b)
    hop = x.co('hop-dong')  # không có quyền thì giữ nguyên mục cam kết hợp đồng (hd), không xóa phần người khác đã lấy
    nd = _ky(bc)['soan'](x.db, bc['tuan'], hop) | {k: bc['nd'][k] for k in (*TU_VIET, *([] if hop else ['hd'])) if k in bc['nd']}
    if nd != bc['nd'] or bc['lay_ngay'] != hom_nay():
        _doi(x, bc, nd, 'Lấy lại số mới', lay_ngay=hom_nay())


def buoc(x, b):
    """{id, so, viec: gui|duyet|tra, nd, da_xem}. da_xem: người duyệt đã đọc các chỗ CRM nhắc."""
    bc, viec, uid = mo(x, b.get('id')), b.get('viec'), x.user['id']
    if viec not in ('gui', 'duyet', 'tra'):
        raise Loi('Thao tác không hợp lệ')
    _khop(bc, b)
    if viec not in nut(x.db, bc, x.user):
        raise Loi('Bạn đã sửa bản này nên cần người khác duyệt' if viec == 'duyet' and bc['tt'] == CHO and uid in bc['tay'] else 'Bạn không có quyền làm bước này, hoặc báo cáo đã sang bước khác', 403)
    if viec == 'gui':
        if not any(bc['nd'].values()):
            raise Loi('Báo cáo đang trống')
        return _ghi(x, bc, 'Gửi duyệt', tt=CHO, tra='')
    if viec == 'tra':
        ly = chuoi(b.get('nd'), 1000)
        if len(ly) < 5:
            raise Loi('Ghi rõ cần sửa gì')
        return _ghi(x, bc, 'Trả sửa', ly, tt=SOAN, tra=ly)
    if (c := _canh_bc(x.db, bc)) and b.get('da_xem') is not True:
        raise Loi('Còn chỗ cần đọc lại: ' + '. '.join(c), 409)
    lan = x.db.execute('SELECT COALESCE(MAX(lan),0)+1 FROM dv_bct_ban WHERE bct_id=?', (bc['id'],)).fetchone()[0]
    chen(x.db, 'dv_bct_ban', dict(bct_id=bc['id'], lan=lan, nd=json.dumps(bc['nd'], ensure_ascii=False), chu=_viet_bc(x.db, bc), duyet_id=uid, duyet_ten=x.user['name'], luc=bay_gio()))
    _ghi(x, bc, f'Duyệt lần {lan}', '. '.join(c), tt=DUYET, tra='')
    nhat_ky(x.db, uid, 'Duyệt báo cáo gửi khách', f"{_ky(bc)['ten'](bc['tuan']).capitalize()}, lần {lan}")
