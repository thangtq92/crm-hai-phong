"""Phòng Media, lệnh làm video: soạn lệnh cho Claude, duyệt chi, hàng đợi cho trạm dựng, khóa trạm.
Trạm dựng là máy của công ty có Claude, gọi vào qua Trung tâm (trung_tam/media_tram.py) bằng khóa riêng, chỉ làm được ba việc: lấy, báo, trả.
Lệnh dùng công cụ tốn tiền phải có người duyệt trần chi trước; chưa duyệt thì trạm không thấy."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import re
import secrets

from . import du_an, media_kb, media_lenh, media_mau, media_nghe, media_tep
from . import media as M
from .core import Loi, bay_gio, chen, chuoi, doc_int, nhat_ky, one, rows, sua

CACH = {'tram': 'Gửi trạm dựng', 'chep': 'Chép lệnh'}
VIEC_LAM = ('hinh', 'dung', 'sua')  # việc ghi vào hàng đợi; viết kịch bản thì chỉ chép lệnh
QUA_HAN = 6  # giờ không báo gì thì trả việc về hàng đợi
LAN_TOI_DA = 3  # lấy từng này lần mà không xong thì coi là hỏng, để người xem
KHOA_TOI_DA = 10  # trạm đang mở cùng lúc
SAI = 'Khóa trạm không đúng hoặc đã bị thu hồi'
DANG_KHOA = re.compile(r'hpt_([a-z][a-z0-9-]{1,30})_(\d{1,9})_([0-9a-f]{48})')


def skill(k):
    return {**media_nghe.SKILL, **(M.rieng().get('skill') or {})}.get(k) or {}


def cach_dung(v):
    """Các cách dựng được video này, cách đã chọn đứng đầu, rồi theo điểm hợp. Cách đã chọn có thể chỉ viết kịch bản nên không có ở đây."""
    hop = [k for k, _ in media_nghe.chon_skill('dung', v['dang'], M.bai_dict(v), M.rieng())] if v['dang'] else []
    return sorted(hop, key=lambda k: k != v['skill']) or ['tu_lam']


def soan(db, v, viec, kb=None, sk='', tran=None, nhan_xet=()):
    """Chữ lệnh dán vào Claude hoặc đưa cho trạm."""
    bai = M.bai_dict(v) | ({'tran_chi': tran} if tran is not None else {})
    return media_lenh.soan(viec, bai, kb=dict(dang=v['dang'], ban=kb['ban'], canh=json.loads(kb['canh']) if isinstance(kb['canh'], str) else kb['canh']) if kb else None, mau=media_mau.cho_lenh(media_mau.cua_bai(db, v['id'])),
                           ngu_canh=[dict(muc=n['ten'], nd=n['nd'], nguon=n['nguon']) for n in db.execute('SELECT ten,nd,nguon FROM md_ngu_canh WHERE bai_id=? ORDER BY id', (v['id'],))], skill=sk or v['skill'] or None, rieng=M.rieng(), nhan_xet=nhan_xet)


def lenh_viet(x, id_, viec='kich_ban'):
    """Lệnh viết kịch bản để dán vào Claude khi chưa có khóa dùng chung. Không tốn tiền nên không cần duyệt."""
    v = M.lay_sua(x, id_)
    if viec != 'kich_ban':
        raise Loi('Việc này phải ghi vào hàng đợi')
    return soan(x.db, v, viec, next((k for k in media_kb.cua(x.db, v['id'])), None))


def kb_duyet(db, v, kb_id=None):
    ds = [k for k in media_kb.cua(db, v['id']) if k['tt'] == media_kb.DUYET and (not kb_id or k['id'] == doc_int(kb_id, 'Mã kịch bản'))]
    if not ds:
        raise Loi('Chưa có kịch bản nào được duyệt. Duyệt kịch bản trước rồi mới làm video', 409)
    return ds[0]


def tao(x, b, nhan_xet=()):
    """{id: mã video, viec, cach, skill, kb_id, tran_chi}. Công cụ tốn tiền thì vào Chờ duyệt chi; người có quyền duyệt gửi kèm tran_chi thì duyệt luôn. Trả {id, tt, chu?}."""
    v, db, uid = M.lay_sua(x, b.get('id')), x.db, x.user['id']
    viec, cach = M.khoa_trong(b.get('viec') or 'dung', {k: 1 for k in VIEC_LAM}, 'Việc', rong=False), M.khoa_trong(b.get('cach') or 'chep', CACH, 'Cách làm', rong=False)
    sk = b.get('skill') or (cach_dung(v)[0] if viec == 'dung' else v['skill'])
    s = skill(sk)
    if not s:
        raise Loi('Chọn cách làm video trước')
    if viec not in s.get('viec', VIEC_LAM):
        raise Loi(f"\"{s['ten']}\" không làm được việc này. Chọn cách khác")
    if v['buoc'] < M.LAM:
        raise Loi('Duyệt kịch bản trước rồi mới làm video', 409)
    kb = kb_duyet(db, v, b.get('kb_id'))
    if db.execute(f"SELECT 1 FROM md_lenh WHERE bai_id=? AND kb_id=? AND viec=? AND tt IN({','.join('?' * len(M.DANG_CHAY))})", (v['id'], kb['id'], viec, *M.DANG_CHAY)).fetchone():
        raise Loi(f"Kịch bản {kb['ban']} đang có một lệnh cùng việc chưa xong. Hủy lệnh đó trước nếu muốn làm lại", 409)
    ton, tran = bool(s.get('ton_tien')), M.so_dem(b.get('tran_chi'), 'Trần chi phí', 10**9)
    duyet_ = ton and x.co(M.DUYET) and tran is not None and tran > 0
    tt = 'cho_duyet_chi' if ton and not duyet_ else 'cho_tram' if cach == 'tram' else 'dang_lam'
    d = dict(bai_id=v['id'], kb_id=kb['id'], viec=viec, skill=sk, cach=cach, ton_tien=int(ton), tran_chi=tran if ton else 0, tt=tt, boi=uid, created=bay_gio(), updated=bay_gio(), chu=soan(db, v, viec, kb, sk, tran if ton else 0, nhan_xet),
             **(dict(duyet_boi=uid, duyet_luc=bay_gio()) if duyet_ else {}))
    i = chen(db, 'md_lenh', d)
    M.dat(db, v, dict(skill=sk, **({'buoc': M.LAM} if v['buoc'] > M.LAM else {})), uid, f'Tạo lệnh: {media_lenh.VIEC[viec].lower()}', f"{s['ten']}, {M.TT_LENH[tt].lower()}")
    return dict(id=i, tt=tt, **({} if tt == 'cho_duyet_chi' else {'chu': d['chu']}))


def lay(x, id_):
    r = one(x.db.execute('SELECT * FROM md_lenh WHERE id=?', (doc_int(id_, 'Mã lệnh'),)))
    if not r:
        raise Loi('Không có lệnh này', 404)
    return r, M.lay(x, r['bai_id'])


def chu(x, id_):
    """Chữ của lệnh để chép. Lệnh chưa duyệt chi thì chỉ người duyệt đọc được."""
    r, _ = lay(x, id_)
    if r['tt'] == 'cho_duyet_chi' and not x.co(M.DUYET):
        raise Loi('Lệnh này chờ duyệt chi. Người duyệt đồng ý rồi mới chép được', 403)
    return r['chu']


def duyet_chi(x, b):
    """{id, dong_y, tran_chi, ly_do}: người có quyền duyệt đặt trần chi rồi lệnh mới vào hàng đợi."""
    r, v = lay(x, b.get('id'))
    db, uid = x.db, x.user['id']
    if r['tt'] != 'cho_duyet_chi':
        raise Loi('Lệnh này không còn chờ duyệt chi', 409)
    if not b.get('dong_y'):
        sua(db, 'md_lenh', r['id'], dict(tt='huy', bao=chuoi(b.get('ly_do'), 300) or 'Không duyệt chi', updated=bay_gio()))
        return M.nk(db, v['id'], uid, 'Không duyệt chi', chuoi(b.get('ly_do'), 300))
    tran = M.so_dem(b.get('tran_chi'), 'Trần chi phí', 10**9)
    if not tran:
        raise Loi('Nhập số tiền tối đa được chi cho lệnh này')
    kb = one(db.execute('SELECT * FROM md_kb WHERE id=?', (r['kb_id'],)))
    if not kb or kb['tt'] != media_kb.DUYET:
        raise Loi('Kịch bản của lệnh này không còn ở trạng thái đã duyệt', 409)
    from . import media_kq
    sua(db, 'md_lenh', r['id'], dict(tt='cho_tram' if r['cach'] == 'tram' else 'dang_lam', tran_chi=tran, duyet_boi=uid, duyet_luc=bay_gio(), updated=bay_gio(), chu=soan(db, v, r['viec'], kb, r['skill'], tran, media_kq.nhan_xet(db, v['id']) if r['viec'] == 'sua' else ())))
    M.nk(db, v['id'], uid, 'Duyệt chi', f'Tối đa {tran:,} đ'.replace(',', '.'))
    nhat_ky(db, uid, 'Duyệt chi làm video', f"{v['ten']}, tối đa {tran:,} đ".replace(',', '.'))


def huy(x, b):
    r, v = lay(x, b.get('id'))
    if not (x.co(M.DUYET) or r['boi'] == x.user['id']):
        raise Loi('Chỉ người tạo lệnh hoặc người duyệt hủy được', 403)
    if r['tt'] not in M.DANG_CHAY:
        raise Loi('Lệnh này đã xong hoặc đã hủy', 409)
    sua(x.db, 'md_lenh', r['id'], dict(tt='huy', updated=bay_gio()))
    M.nk(x.db, v['id'], x.user['id'], 'Hủy lệnh', media_lenh.VIEC[r['viec']])


def cua(db, bai_id):
    ds = rows(db.execute("""SELECT l.id,l.kb_id,k.ban,l.viec,l.skill,l.cach,l.ton_tien,l.tran_chi,l.tt,l.phan_tram,l.bao,l.link,l.lay_luc,l.bao_luc,l.boi,l.created,l.duyet_boi,l.duyet_luc,t.ten tram
        FROM md_lenh l LEFT JOIN md_kb k ON k.id=l.kb_id LEFT JOIN md_tram t ON t.id=l.tram_id WHERE l.bai_id=? ORDER BY l.id DESC LIMIT 30""", (bai_id,)))
    for r in ds:
        s = skill(r['skill'])
        r.update(ten_viec=media_lenh.VIEC.get(r['viec'], r['viec']), ten_skill=s.get('ten', r['skill']))
    return ds


# ---------- Khóa trạm (chỉ người có quyền duyệt) ----------
def ds_tram(db):
    return rows(db.execute("""SELECT t.id,t.ten,t.duoi,t.tao,t.dung,t.thu_hoi,(SELECT COUNT(*) FROM md_lenh l WHERE l.tram_id=t.id AND l.tt='dang_lam') dang FROM md_tram t ORDER BY t.thu_hoi<>'',t.id DESC LIMIT 30"""))


def tao_khoa(x, ten):
    """Trả khóa đúng một lần. Máy chủ chỉ giữ băm nên mất là phải tạo khóa khác."""
    ten = chuoi(ten, 60)
    if not ten:
        raise Loi('Đặt tên trạm, ví dụ Máy phòng Media')
    if x.db.execute("SELECT COUNT(*) FROM md_tram WHERE thu_hoi=''").fetchone()[0] >= KHOA_TOI_DA:
        raise Loi(f'Đang mở {KHOA_TOI_DA} khóa rồi. Thu hồi khóa không dùng trước')
    i = chen(x.db, 'md_tram', dict(ten=ten, bam=secrets.token_hex(32), tao=bay_gio(), boi=x.user['id']))
    khoa = f'hpt_{du_an.MA}_{i}_{secrets.token_hex(24)}'
    sua(x.db, 'md_tram', i, dict(bam=_bam(khoa), duoi=khoa[-4:]))
    nhat_ky(x.db, x.user['id'], 'Tạo khóa trạm dựng video', ten)
    return {'id': i, 'khoa': khoa}


def thu_hoi(x, id_):
    t = one(x.db.execute('SELECT id,ten FROM md_tram WHERE id=? AND thu_hoi=\'\'', (doc_int(id_, 'Mã trạm'),)))
    if not t:
        raise Loi('Khóa này đã thu hồi rồi', 409)
    sua(x.db, 'md_tram', t['id'], dict(thu_hoi=bay_gio()))
    x.db.execute("UPDATE md_lenh SET tt='cho_tram',tram_id=NULL,phan_tram=0,bao='Khóa trạm đã thu hồi, chờ trạm khác',updated=? WHERE tram_id=? AND tt='dang_lam'", (bay_gio(), t['id']))
    nhat_ky(x.db, x.user['id'], 'Thu hồi khóa trạm dựng video', t['ten'])


def _bam(khoa):
    return hashlib.sha256(khoa.encode()).hexdigest()  # khóa ngẫu nhiên 192 bit nên băm nhanh là đủ, không phải mật khẩu người đặt


def xac_thuc(db, khoa):
    m = DANG_KHOA.fullmatch(khoa) if isinstance(khoa, str) else None
    t = one(db.execute('SELECT * FROM md_tram WHERE id=?', (int(m[2]),))) if m and m[1] == du_an.MA else None
    dung = hmac.compare_digest(_bam(khoa if m else ''), t['bam'] if t else '0' * 64)  # luôn so, để thời gian trả lời không cho biết mã trạm có thật hay không
    if not t or not dung or t['thu_hoi']:
        raise Loi(SAI, 403)
    db.execute('UPDATE md_tram SET dung=? WHERE id=?', (bay_gio(), t['id']))
    return t


# ---------- Ba việc của trạm ----------
def tra_ve_hang_doi(db):
    """Việc trạm giữ quá lâu không báo gì thì cho trạm khác lấy; lấy nhiều lần vẫn không xong thì đánh dấu hỏng."""
    cu = (dt.datetime.now() - dt.timedelta(hours=QUA_HAN)).isoformat(timespec='seconds')
    db.execute(f"""UPDATE md_lenh SET tt=CASE WHEN lan>={LAN_TOI_DA} THEN 'hong' ELSE 'cho_tram' END,phan_tram=0,updated=?,
        bao=CASE WHEN lan>={LAN_TOI_DA} THEN 'Trạm nhận {LAN_TOI_DA} lần nhưng không trả kết quả' ELSE 'Trạm quá {QUA_HAN} giờ không báo, chờ trạm lấy lại' END,tram_id=NULL
        WHERE tt='dang_lam' AND cach='tram' AND bao_luc<?""", (bay_gio(), cu))


def tram_lay(db, tram, them=False):
    """Việc kế tiếp cho trạm. Trạm đang giữ việc chưa trả thì đưa lại đúng việc đó (lượt trước rớt mạng thì không mất), trừ khi xin thêm."""
    tra_ve_hang_doi(db)
    r = None if them else one(db.execute("SELECT id FROM md_lenh WHERE tt='dang_lam' AND tram_id=? ORDER BY id LIMIT 1", (tram['id'],)))
    if not r:
        while True:
            r = one(db.execute("SELECT l.id FROM md_lenh l JOIN md_bai b ON b.id=l.bai_id AND b.bo=0 WHERE l.tt='cho_tram' ORDER BY b.han='',b.han,l.id LIMIT 1"))
            if not r:
                return {'trong': True}
            if db.execute("UPDATE md_lenh SET tt='dang_lam',tram_id=?,lay_luc=?,bao_luc=?,phan_tram=0,bao='Trạm đã nhận',lan=lan+1,updated=? WHERE id=? AND tt='cho_tram'", (tram['id'], *[bay_gio()] * 3, r['id'])).rowcount:
                break
    l_ = one(db.execute('SELECT l.*,b.ten,b.han,b.kho,b.giay,b.kenh FROM md_lenh l JOIN md_bai b ON b.id=l.bai_id WHERE l.id=?', (r['id'],)))
    kb = one(db.execute('SELECT ban,canh FROM md_kb WHERE id=?', (l_['kb_id'],)))
    khung = []
    for m in media_mau.cua_bai(db, l_['bai_id'])[:2]:
        for k in json.loads(m['khung'])[:6]:
            try:
                d = media_tep.doc_anh(k['ma'])
            except Loi:
                continue  # ảnh mẫu mất thì vẫn giao việc
            khung.append({'mau': m['id'], 'giay': k['giay'], 'duoi': 'png' if d[:4] == b'\x89PNG' else 'webp' if d[:4] == b'RIFF' else 'jpg', 'anh': base64.b64encode(d).decode()})
    return dict(ma=l_['id'], ten=l_['ten'], viec=l_['viec'], ten_viec=media_lenh.VIEC[l_['viec']], han=l_['han'], kho=l_['kho'], giay=l_['giay'], tran_chi=l_['tran_chi'], lenh=l_['chu'], kich_ban=dict(ban=kb['ban'], canh=json.loads(kb['canh'])) if kb else None, khung=khung)


def _cua_tram(db, tram, ma):
    r = one(db.execute('SELECT * FROM md_lenh WHERE id=? AND tram_id=?', (doc_int(ma, 'Mã việc'), tram['id'])))
    if not r:
        raise Loi('Trạm này không giữ việc đó. Có thể việc đã về hàng đợi vì quá lâu không báo', 404)
    return r


def tram_bao(db, tram, b):
    """{ma, phan_tram, chu, hong}: cập nhật tiến độ. hong=true: báo làm không được, kèm lý do."""
    r = _cua_tram(db, tram, b.get('ma'))
    if r['tt'] != 'dang_lam':
        raise Loi('Lệnh này đã hủy trên CRM. Dừng làm' if r['tt'] == 'huy' else 'Việc này đã trả kết quả rồi', 409)
    d = dict(phan_tram=doc_int(b.get('phan_tram') or 0, 'Phần trăm', 0, 100), bao=chuoi(b.get('chu'), 300), bao_luc=bay_gio(), updated=bay_gio())
    if b.get('hong'):
        d.update(tt='hong', bao=d['bao'] or 'Trạm báo không làm được')
        M.nk(db, r['bai_id'], None, 'Trạm báo hỏng', d['bao'])
    sua(db, 'md_lenh', r['id'], d)
    return {'ok': True}


def tram_tra(db, tram, b):
    """{ma, link, anh_bia (base64), ghi_chu}: trả kết quả. Gọi lại nhiều lần vẫn chỉ là một phiên bản."""
    from . import media_kq
    r = _cua_tram(db, tram, b.get('ma'))
    if r['tt'] == 'huy':
        raise Loi('Lệnh này đã hủy trên CRM. Không nhận kết quả nữa', 409)
    link = M.doc_link(b.get('link'), 'Link kết quả')
    bia = media_tep.ghi_anh(media_tep.giai_ma(b['anh_bia'], 'Ảnh bìa'), f"tram{tram['id']}") if b.get('anh_bia') else ''
    if not link and not bia:
        raise Loi('Gửi kèm link kết quả hoặc ảnh bìa')
    return media_kq.nhan_tu_lenh(db, r, link, bia, chuoi(b.get('ghi_chu'), 1000))
