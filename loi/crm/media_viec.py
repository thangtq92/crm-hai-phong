"""Phòng Media, lệnh làm video: soạn lệnh để người làm chép sang Claude, duyệt chi. Trạm dựng tự động chưa mở nên chỉ có cách chép lệnh.
Lệnh dùng công cụ tốn tiền phải có người duyệt trần chi trước; chưa duyệt thì không đọc được chữ lệnh."""
import json

from . import media_kb, media_lenh, media_mau, media_nghe
from . import media as M
from .core import KetNoiDoc, Loi, bay_gio, chen, chuoi, doc_int, nhat_ky, one, rows, sua

CACH = {'chep': 'Chép lệnh'}
VIEC_LAM = ('hinh', 'dung', 'sua')  # việc ghi vào hàng đợi; viết kịch bản thì chỉ chép lệnh


def skill(k):
    return {**media_nghe.SKILL, **(M.rieng().get('skill') or {})}.get(k) or {}


def cach_dung(v, viec='dung'):
    """Các cách làm được việc này cho video, cách đã chọn đứng đầu, rồi theo điểm hợp. Cách đã chọn có thể chỉ viết kịch bản nên không có ở đây."""
    hop = [k for k, _ in media_nghe.chon_skill(viec, v['dang'], M.bai_dict(v), M.rieng())] if v['dang'] else []
    return sorted(hop, key=lambda k: k != v['skill']) or ['tu_lam']


def soan(db, v, viec, kb=None, sk='', tran=None, nhan_xet=()):
    """Chữ lệnh dán vào Claude."""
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
    sk = b.get('skill') or cach_dung(v, viec)[0]
    s = skill(sk)
    if not s:
        raise Loi('Chọn cách làm video trước')
    if viec not in s.get('viec', VIEC_LAM):
        raise Loi(f"\"{s['ten']}\" không làm được việc này. Chọn cách khác")
    if v['buoc'] < M.LAM:
        raise Loi('Duyệt kịch bản trước rồi mới làm video', 409)
    if v['buoc'] > M.XEM:  # làm lại mà giữ lời duyệt cũ thì bước và phiên bản nói hai điều khác nhau
        raise Loi('Video này đã duyệt. Rút lời duyệt trước, hoặc nhân bản thành video mới, rồi mới tạo lệnh', 409)
    kb = kb_duyet(db, v, b.get('kb_id'))
    from . import media_noi
    if san := media_noi.lay_tu(db, v['id'], kb['id'], viec):  # CRM đã tạo sẵn lúc duyệt kịch bản: cùng cách làm thì dùng luôn, chọn cách khác thì thay
        if san['skill'] == sk and san['tt'] == 'dang_lam':
            sua(db, 'md_lenh', san['id'], dict(tu=0, boi=uid, updated=bay_gio()))
            return dict(id=san['id'], tt=san['tt'], chu=san['chu'])
        sua(db, 'md_lenh', san['id'], dict(tt='huy', tu=0, bao='Thay bằng lệnh người dùng tạo', updated=bay_gio()))
    if db.execute(f"SELECT 1 FROM md_lenh WHERE bai_id=? AND kb_id=? AND viec=? AND tt IN({','.join('?' * len(M.DANG_CHAY))})", (v['id'], kb['id'], viec, *M.DANG_CHAY)).fetchone():
        raise Loi(f"Kịch bản {kb['ban']} đang có một lệnh cùng việc chưa xong. Hủy lệnh đó trước nếu muốn làm lại", 409)
    ton, tran = bool(s.get('ton_tien')), M.so_dem(b.get('tran_chi'), 'Trần chi phí', 10**9)
    duyet_ = ton and x.co(M.DUYET) and tran is not None and tran > 0
    tt = 'cho_duyet_chi' if ton and not duyet_ else 'dang_lam'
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
    if r['tu']:  # có người lấy về làm rồi thì không coi là lệnh tự tạo bỏ đi được nữa
        lenh = 'UPDATE md_lenh SET tu=0 WHERE id=?', (r['id'],)
        x.db.cho_ghi.append(lenh) if isinstance(x.db, KetNoiDoc) else x.db.execute(*lenh)
    return r['chu']


def duyet_chi(x, b):
    """{id, dong_y, tran_chi, ly_do}: người có quyền duyệt đặt trần chi rồi lệnh mới đọc được."""
    r, v = lay(x, b.get('id'))
    db, uid = x.db, x.user['id']
    if r['tt'] != 'cho_duyet_chi':
        raise Loi('Lệnh này không còn chờ duyệt chi', 409)
    if not b.get('dong_y'):
        sua(db, 'md_lenh', r['id'], dict(tt='huy', bao=chuoi(b.get('ly_do'), 300) or 'Không duyệt chi', updated=bay_gio()))
        return M.nk(db, v['id'], uid, 'Không duyệt chi', chuoi(b.get('ly_do'), 300))
    if v['buoc'] > M.LAM:
        raise Loi('Video đã có bản để xem hoặc đã duyệt nên không duyệt chi cho lệnh này nữa. Hủy lệnh, hoặc yêu cầu sửa video trước', 409)
    tran = M.so_dem(b.get('tran_chi'), 'Trần chi phí', 10**9)
    if not tran:
        raise Loi('Nhập số tiền tối đa được chi cho lệnh này')
    kb = one(db.execute('SELECT * FROM md_kb WHERE id=?', (r['kb_id'],)))
    if not kb or kb['tt'] != media_kb.DUYET:
        raise Loi('Kịch bản của lệnh này không còn ở trạng thái đã duyệt', 409)
    from . import media_kq
    sua(db, 'md_lenh', r['id'], dict(tt='dang_lam', tu=0, tran_chi=tran, duyet_boi=uid, duyet_luc=bay_gio(), updated=bay_gio(), chu=soan(db, v, r['viec'], kb, r['skill'], tran, media_kq.nhan_xet(db, v['id']) if r['viec'] == 'sua' else ())))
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
