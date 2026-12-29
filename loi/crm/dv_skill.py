"""Thư viện skill của dự án Dịch vụ: cách làm đã chuẩn hóa, dùng lại được cho người và cho AI, kèm sổ ghi mỗi lần dùng. Ghép lệnh ở dv_lenh.py, sáu bộ mẫu ở dv_sk_mau.py, API ở api_dv_skill.py.

Không tự duyệt: skill mới, hoặc skill đang dùng mà đổi cách làm, đều về nháp. Người viết muốn tự bật thì bản đó phải có một lần dùng thử đã ghi kết quả; người khác bật thì được ngay.
Kết quả chưa đạt thì bắt chọn lý do, vì hai loại sửa khác nhau: sai sự thật thì sửa Master Context, sai cách làm mới sửa skill."""
from . import dich_vu as dv, dv_hs, dv_mc as mc, dv_mkt as M  # noqa: F401 dv_hs khai bảng
from .core import Loi, bay_gio, bo_dau, chen, chuoi, cong_ngay, doc_int, hom_nay, nhat_ky, one, rows, sua

NHOM = ('Nội dung', 'Thiết kế', 'Báo cáo', 'Nghiên cứu', 'Kế hoạch', 'Kiểm duyệt', 'Khác')
TT = ('Nháp', 'Đang dùng', 'Ngừng')
NHAP, DUNG, NGUNG = range(3)
KQ = {2: 'Dùng ngay', 1: 'Phải sửa', 0: 'Bỏ'}
# lý do: (tên, sửa ở đâu)
LY = {'su_that': ('Sai hoặc thiếu sự thật', 'Sửa ở Hồ sơ dự án, không phải ở skill'), 'cach_lam': ('Sai cách làm, sai dạng', 'Sửa các bước, đầu ra của skill'), 'giong': ('Không đúng giọng', 'Bổ sung phần Giọng nói và ví dụ đạt'),
      'dau_vao': ('Đề bài thiếu', 'Ghi rõ hạng mục: mục tiêu, xong khi nào, tài liệu'), 'khac': ('Lý do khác', 'Xem nhận xét từng lần')}
# phần quyết định cách làm, đổi là thành bản mới: khóa -> (tên, dài tối đa)
THAN = {'khi': ('Dùng khi', 500), 'khong': ('Không dùng khi', 500), 'vao': ('Đầu vào cần có', 2000), 'buoc': ('Các bước', 4000), 'ra': ('Đầu ra', 2000), 'kiem': ('Tự kiểm', 2000), 'vd': ('Ví dụ đạt', 4000)}
CAN_CO = ('khi', 'vao', 'buoc', 'ra', 'kiem')
IT_LAN = 5       # dùng ít hơn ngần này lần thì chưa kết luận
DAT = 50         # % dùng ngay. Dưới mức này sau IT_LAN lần thì nhắc sửa
CHO_NGAY = 3     # chép lệnh quá ngần này ngày mà chưa ghi kết quả thì nhắc
BO_QUEN = 90     # ngày không ai dùng
SO = """(SELECT sk_id,COALESCE(SUM(d.kq IS NOT NULL),0) lan,COALESCE(SUM(d.kq=2),0) ngay,COALESCE(SUM(d.kq=1),0) sua,COALESCE(SUM(d.kq=0),0) bo_,SUM(d.phut) phut FROM dv_sk_dung d JOIN dv_sk k ON k.id=d.sk_id AND k.pb=d.pb GROUP BY sk_id)"""
YEU = f'(k.tt=1 AND COALESCE(s.lan,0)>={IT_LAN} AND s.ngay*100<{DAT}*s.lan)'


def lay(db, id_):
    return M.lay(db, 'sk', id_)


# ---------- Ghi skill ----------
def luu(x, b):
    """{id, ten, nhom, khi, khong, vao, buoc, ra, kiem, vd, mc: 'dn,khach' | [..], link, giu_id, duyet, updated, pb}"""
    db, uid, cu = x.db, x.user['id'], lay(x.db, b['id']) if b.get('id') else None
    M.khop_ban(cu, b, 'Skill này')
    if cu and b.get('pb') is not None and doc_int(b['pb'], 'Phiên bản') != cu['pb']:  # hai lần lưu trong cùng một giây thì giờ lưu giống nhau
        raise Loi('Skill này vừa có bản mới. Mở lại để xem', 409)
    phan = b.get('mc').split(',') if isinstance(b.get('mc'), str) else b.get('mc') or []
    if not isinstance(phan, list) or any(not isinstance(p, str) or p not in mc.KHOA for p in phan if p):
        raise Loi('Phần hồ sơ đã chọn không có, tải lại rồi chọn lại')
    xep = lambda ds: ','.join(p for p in mc.KHOA if p in ds)  # noqa: E731
    than = {k: mc.doc_dai(b.get(k), t, dai) for k, (t, dai) in THAN.items()} | dict(mc=xep(phan))
    d = dict(ten=chuoi(b.get('ten'), 120), nhom=M.doc_chon(b.get('nhom') or 'Khác', NHOM, 'Nhóm'), link=dv.doc_link(b.get('link')), giu_id=M.doc_nguoi(db, b.get('giu_id'), 'Người giữ', (cu or {}).get('giu_id')), duyet=int(b.get('duyet') not in (False, 0, '0', '', None))) | than
    if not d['ten'] or not d['khi']:
        raise Loi('Ghi tên skill và dùng khi nào')
    if db.execute('SELECT 1 FROM dv_sk WHERE bo=0 AND id<>? AND bo_dau(ten)=bo_dau(?)', (cu['id'] if cu else 0, d['ten'])).fetchone():
        raise Loi('Đã có skill tên này. Mở ra sửa, đừng thêm bản thứ hai')
    mc.cam_mat_khau(*than.values())
    doi = [k for k in than if cu and than[k] != (xep(cu[k].split(',')) if k == 'mc' else cu[k])]  # bộ mẫu ghi các phần theo thứ tự khác thì không phải là đổi
    if doi:  # đã có người dùng bản này, hoặc đang dùng chung: tách bản để số đo không lẫn
        moi = cu['tt'] == DUNG or db.execute('SELECT 1 FROM dv_sk_dung WHERE sk_id=? AND pb=?', (cu['id'], cu['pb'])).fetchone()
        d |= dict(boi=uid, pb=cu['pb'] + bool(moi), tt=NHAP if cu['tt'] == DUNG else cu['tt'])
    i = M.ghi(db, 'sk', cu, d, uid)
    if not cu or doi:
        ten = {k: t[0] for k, t in THAN.items()} | {'mc': 'Phần hồ sơ cần'}
        M.nk(db, 'sk', i, uid, 'Viết skill' if not cu else f"Sửa {', '.join(ten[k].lower() for k in doi)}, bản {d['pb']}", '\n'.join(f'{ten[k]}, trước đó: {cu[k] or "trống"}' for k in doi))
        nhat_ky(db, uid, 'Sửa skill' if cu else 'Thêm skill', d['ten'])
    return i


def thieu_bat(k, uid, thu):
    """Vì sao người này chưa bật skill được, '' là bật được. thu: số lần dùng thử bản này đã ghi kết quả dùng ngay hoặc phải sửa."""
    if trong := [THAN[c][0].lower() for c in CAN_CO if not k[c]]:
        return f"Còn thiếu {', '.join(trong)}"
    return 'Bạn là người viết bản này. Dùng thử một lần rồi ghi kết quả, hoặc nhờ người khác bật' if k['boi'] == uid and not thu else ''


def _thu(db, k):
    return db.execute('SELECT COUNT(*) FROM dv_sk_dung WHERE sk_id=? AND pb=? AND kq>0', (k['id'], k['pb'])).fetchone()[0]


def doi_tt(x, b):
    """{id, tt, updated}"""
    db, k, tt = x.db, lay(x.db, b.get('id')), doc_int(b.get('tt'), 'Trạng thái', 0, 2)
    M.khop_ban(k, b, 'Skill này')
    if tt == k['tt']:
        return
    if tt == DUNG and (vi := thieu_bat(k, x.user['id'], _thu(db, k))):
        raise Loi(vi)
    sua(db, 'dv_sk', k['id'], dict(tt=tt, updated=bay_gio()))
    M.nk(db, 'sk', k['id'], x.user['id'], f'{TT[k["tt"]]} thành {TT[tt].lower()}, bản {k["pb"]}')
    nhat_ky(db, x.user['id'], f'Skill: {TT[tt].lower()}', k['ten'])


def them_mau(x, b):
    """{ma: [khóa bộ mẫu]}: chép bộ mẫu thành skill nháp của dự án. Đã có tên đó thì bỏ qua. Trả số skill thêm."""
    from .dv_sk_mau import MAU
    ma, luc, n = b.get('ma'), bay_gio(), 0
    if not isinstance(ma, list) or not ma or any(not isinstance(m, str) or m not in MAU for m in ma):
        raise Loi('Chọn ít nhất một skill mẫu')
    co = {r[0] for r in x.db.execute('SELECT bo_dau(ten) FROM dv_sk WHERE bo=0')}
    for m in dict.fromkeys(ma):
        if x.db.execute('SELECT bo_dau(?)', (MAU[m]['ten'],)).fetchone()[0] in co:
            continue
        i = chen(x.db, 'dv_sk', MAU[m] | dict(tt=NHAP, boi=x.user['id'], giu_id=x.user['id'], created=luc, updated=luc))
        M.nk(x.db, 'sk', i, x.user['id'], 'Thêm từ bộ mẫu')
        n += 1
    if n:
        nhat_ky(x.db, x.user['id'], 'Thêm skill mẫu', f'{n} skill')
    return n


def ds_mau(db):
    from .dv_sk_mau import MAU
    co = {r[0] for r in db.execute('SELECT bo_dau(ten) FROM dv_sk WHERE bo=0')}  # so như them_mau
    return {'ds': [dict(ma=k, ten=m['ten'], nhom=m['nhom'], khi=m['khi'], co=bo_dau(m['ten']) in co) for k, m in MAU.items()], 'phan': [[p[0], p[1]] for p in mc.PHAN], 'nhom': NHOM}


# ---------- Ghi mỗi lần dùng ----------
def _kq(b):
    if b.get('kq') in (None, ''):
        raise Loi('Chọn kết quả: dùng ngay, phải sửa hay bỏ')
    d = dict(kq=doc_int(b['kq'], 'Kết quả', 0, 2), ly=M.doc_chon(b.get('ly') or '', ('', *LY), 'Lý do'), nx=chuoi(b.get('nx'), 1000), phut=None if b.get('phut') in (None, '') else doc_int(b['phut'], 'Số phút', -600, 2400))
    if d['kq'] == 2:
        d['ly'] = ''
    elif not d['ly']:
        raise Loi('Chọn vì sao chưa dùng ngay được, để biết phải sửa skill hay sửa hồ sơ')
    return d


def dung(x, b):
    """{id: skill, hm, kq, ly, phut, nx}. Không gửi kq: vừa chép lệnh, để dòng chờ ghi kết quả; chép lại cùng skill, cùng hạng mục thì dùng lại dòng đó."""
    db, uid, k = x.db, x.user['id'], lay(x.db, b.get('id'))
    if k['tt'] == NGUNG:
        raise Loi('Skill này đã ngừng dùng')
    if k['tt'] == NHAP and not x.co('hs_sua'):
        raise Loi('Skill này còn là nháp, chưa dùng chung được', 403)
    hm = dv.lay(db, b['hm'], *dv.pham_vi(x))['id'] if b.get('hm') else None
    d = _kq(b) if b.get('kq') not in (None, '') else {}
    cho = db.execute('SELECT id FROM dv_sk_dung WHERE sk_id=? AND pb=? AND hm_id IS ? AND user_id=? AND kq IS NULL', (k['id'], k['pb'], hm, uid)).fetchone()
    if cho:
        sua(db, 'dv_sk_dung', cho[0], d | dict(luc=bay_gio()))
        return cho[0]
    return chen(db, 'dv_sk_dung', d | dict(sk_id=k['id'], pb=k['pb'], hm_id=hm, user_id=uid, luc=bay_gio()))


def _lan(x, id_):
    """Lần dùng của chính mình. Người sửa được hồ sơ và xem được cả dự án thì ghi thay được."""
    dk, a = ('1', []) if x.co('xem_het') and x.co('hs_sua') else ('user_id=?', [x.user['id']])
    r = one(x.db.execute(f'SELECT * FROM dv_sk_dung WHERE id=? AND {dk}', (doc_int(id_, 'Lần dùng'), *a)))
    if not r:
        raise Loi('Không có lần dùng này, hoặc không phải của bạn', 404)
    return r


def ket_qua(x, b):
    """{id: lần dùng, kq, ly, phut, nx}"""
    sua(x.db, 'dv_sk_dung', _lan(x, b.get('id'))['id'], _kq(b))


def khong_dung(x, b):
    """Chép lệnh nhưng không dùng tới: bỏ dòng đang chờ. Đã ghi kết quả thì không bỏ được, để số đo không bị làm đẹp."""
    r = _lan(x, b.get('id'))
    if r['kq'] is not None:
        raise Loi('Lần này đã có kết quả, chỉ sửa được, không bỏ')
    x.db.execute('DELETE FROM dv_sk_dung WHERE id=?', (r['id'],))


# ---------- Đọc ----------
def _gon(k):
    k['ty'] = round(k['ngay'] * 100 / k['lan']) if k['lan'] else None
    k['yeu'] = k['tt'] == DUNG and k['lan'] >= IT_LAN and k['ngay'] * 100 < DAT * k['lan']
    return k


def ds(x):
    """?q= &nhom= &tt=0|1|2|yeu|cho &trang= : {ds, tong, trang, moi, so, cho [lần dùng của tôi chưa ghi kết quả]}"""
    db, uid, (moi, trang) = x.db, x.user['id'], M.trang(x.q, 20)
    dk, a = ['k.bo=0'], []
    if x.q.get('tt') in ('0', '1', '2'):
        dk, a = [*dk, 'k.tt=?'], [int(x.q['tt'])]
    elif x.q.get('tt') == 'yeu':
        dk.append(YEU)
    if x.q.get('nhom'):
        dk, a = [*dk, 'k.nhom=?'], [*a, x.q['nhom'][:60]]
    if tim := (x.q.get('q') or '')[:60]:
        dk, a = [*dk, "(instr(bo_dau(k.ten),bo_dau(?))>0 OR instr(bo_dau(k.khi),bo_dau(?))>0)"], [*a, tim, tim]
    tu, loc = f'FROM dv_sk k LEFT JOIN {SO} s ON s.sk_id=k.id WHERE ', ' AND '.join(dk)
    so = one(db.execute(f'SELECT COUNT(*) tat_ca,COALESCE(SUM(k.tt=1),0) dung,COALESCE(SUM(k.tt=0),0) nhap,COALESCE(SUM({YEU}),0) yeu,COALESCE(SUM(s.lan),0) lan,COALESCE(SUM(s.ngay),0) ngay,SUM(s.phut) phut {tu} k.bo=0'))
    d = rows(db.execute(f"""SELECT k.id,k.ten,k.khi,k.nhom,k.tt,k.pb,k.duyet,k.giu_id,k.updated,COALESCE(s.lan,0) lan,COALESCE(s.ngay,0) ngay,COALESCE(s.sua,0) sua,COALESCE(s.bo_,0) bo_,s.phut
        {tu}{loc} ORDER BY k.tt=2,k.tt=0,k.nhom,k.ten,k.id LIMIT ? OFFSET ?""", (*a, moi, (trang - 1) * moi)))
    cho = rows(db.execute('SELECT d.id,d.sk_id,d.luc,k.ten sk,h.ten hm FROM dv_sk_dung d JOIN dv_sk k ON k.id=d.sk_id AND k.bo=0 LEFT JOIN dv_hm h ON h.id=d.hm_id WHERE d.user_id=? AND d.kq IS NULL ORDER BY d.id DESC LIMIT 20', (uid,)))
    return {'ds': [_gon(k) for k in d], 'tong': db.execute(f'SELECT COUNT(*) {tu}{loc}', a).fetchone()[0], 'trang': trang, 'moi': moi, 'so': so, 'cho': cho, 'nhom': NHOM, 'sua': x.co('hs_sua'), 'it': IT_LAN, 'dat': DAT}


def mot(x):
    """Một skill: số đo của bản hiện tại và mọi bản, lý do chưa đạt, 30 lần dùng gần nhất. Không xem được cả dự án thì chỉ thấy lần dùng của mình, số tổng vẫn đủ."""
    db, uid = x.db, x.user['id']
    k = lay(db, x.q.get('id'))
    ban = rows(db.execute('SELECT pb,COALESCE(SUM(kq IS NOT NULL),0) lan,COALESCE(SUM(kq=2),0) ngay,COALESCE(SUM(kq=1),0) sua,COALESCE(SUM(kq=0),0) bo_,SUM(phut) phut FROM dv_sk_dung WHERE sk_id=? GROUP BY pb ORDER BY pb DESC LIMIT 20', (k['id'],)))
    nay = next((b for b in ban if b['pb'] == k['pb']), dict(lan=0, ngay=0, sua=0, bo_=0, phut=None))
    ly = [dict(ten=LY[r[0]][0], sua=LY[r[0]][1], n=r[1]) for r in db.execute("SELECT ly,COUNT(*) n FROM dv_sk_dung WHERE sk_id=? AND pb=? AND ly<>'' GROUP BY ly ORDER BY n DESC", (k['id'], k['pb'])) if r[0] in LY]
    rieng, a = ('', []) if x.co('xem_het') else (' AND d.user_id=?', [uid])
    lan = rows(db.execute(f'SELECT d.id,d.pb,d.hm_id,d.user_id,d.luc,d.kq,d.ly,d.phut,d.nx,h.ten hm FROM dv_sk_dung d LEFT JOIN dv_hm h ON h.id=d.hm_id AND h.bo=0 WHERE d.sk_id=?{rieng} ORDER BY d.id DESC LIMIT 30', (k['id'], *a)))
    phan = {p['id']: p['tt'] for p in mc.ds(db)}
    return _gon(k | {i: nay[i] for i in ('lan', 'ngay', 'sua', 'bo_', 'phut')}) | {'ban': ban, 'ly': ly, 'cac_lan': lan, 'phan': [dict(id=p, ten=mc.KHOA[p][1], tt=phan[p]) for p in k['mc'].split(',') if p in mc.KHOA],
        'thieu_bat': thieu_bat(k, uid, _thu(db, k)) if k['tt'] != DUNG else '', 'quyen_sua': x.co('hs_sua'), 'lich_su': M.ds_nk(db, 'sk', k['id'])}


def diem_mu(db):
    """[{muc, chu, duong}] những chỗ skill đang làm phí công."""
    ra, nay = [], hom_nay()
    r = one(db.execute(f"""SELECT COALESCE(SUM(k.tt=1),0) dung,COALESCE(SUM(k.tt=1 AND k.giu_id IS NULL),0) khong_giu,COALESCE(SUM(k.tt=1 AND k.updated<:cu AND NOT EXISTS(SELECT 1 FROM dv_sk_dung d WHERE d.sk_id=k.id AND d.luc>=:cu)),0) quen FROM dv_sk k WHERE k.bo=0""", dict(cu=cong_ngay(nay, -BO_QUEN))))
    cho = db.execute('SELECT COUNT(*) FROM dv_sk_dung d JOIN dv_sk k ON k.id=d.sk_id AND k.bo=0 WHERE d.kq IS NULL AND d.luc<?', (cong_ngay(nay, -CHO_NGAY),)).fetchone()[0]
    yeu = rows(db.execute(f"""SELECT k.id,k.ten,s.lan,s.ngay,(SELECT COUNT(*) FROM dv_sk_dung d WHERE d.sk_id=k.id AND d.pb=k.pb AND d.ly='su_that') st,s.lan-s.ngay hong FROM dv_sk k JOIN {SO} s ON s.sk_id=k.id WHERE k.bo=0 AND {YEU} ORDER BY s.ngay*1.0/s.lan LIMIT 5"""))
    for k in yeu:
        dau = 'phần lớn do sai sự thật, sửa Hồ sơ dự án trước' if k['st'] * 2 > k['hong'] else 'cần sửa lại các bước'
        ra.append(dict(muc='do', chu=f"Skill {k['ten']} chỉ {k['ngay']}/{k['lan']} lần dùng được ngay: {dau}", duong=f"#skill?mo={k['id']}"))
    chua = {p['id'] for p in mc.ds(db) if p['tt'] != mc.CHOT}
    dua = [k for k in rows(db.execute("SELECT id,ten,mc FROM dv_sk WHERE bo=0 AND tt=1 AND mc<>'' ORDER BY ten LIMIT 200")) if chua & set(k['mc'].split(','))]
    for so, muc, chu, duong in ((not r['dung'], 'cam', 'Chưa có skill nào đang dùng: mỗi người đang ra lệnh cho AI một kiểu', '#skill'), (dua, 'cam', f'{len(dua)} skill đang dùng dựa vào phần hồ sơ chưa chốt', '#ho-so-da'), (cho, 'cam', f'{cho} lần chép lệnh quá {CHO_NGAY} ngày chưa ghi kết quả, nên chưa biết skill có ích không', '#skill'),
                                (r['khong_giu'], 'cam', f"{r['khong_giu']} skill đang dùng không có người giữ", '#skill?tt=1'), (r['quen'], 'cam', f"{r['quen']} skill {BO_QUEN} ngày không ai dùng: sửa hoặc ngừng", '#skill?tt=1')):
        if so:
            ra.append(dict(muc=muc, chu=chu, duong=duong))
    return ra
