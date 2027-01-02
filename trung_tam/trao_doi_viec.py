"""Chat nội bộ: giao việc ngay trong cuộc trò chuyện, có người nhận, hạn, tự nhắc trước hạn và khi quá hạn. Việc nhẹ trong chat, không phải mục tiêu OKR; hiện thêm ở Việc của tôi và thẻ Văn phòng qua viec_chat.py."""
import datetime as dt
import json

from . import gio_nghi, nen, thong_bao, trao_doi_anh, trao_doi_du_an, trao_doi_link, trao_doi_phieu, viec_chat, viec_nguoi, viec_phan_hoi, yc_anh
from . import trao_doi as T
from .nen import Loi, bay_gio, chuoi, ghi, route, rows, so_nguyen
from .trao_doi_tin import khoa_gui, _loi_tin, _nguoi_nhan_con, _qua_nhanh, _xem

NHAC_TRUOC = 30  # phút
_don = [None]     # ngày đã dọn ảnh thừa



def giao_viec(boi, pid, nd, ai, han='', lo='', khoa=None):
    """Kho việc chung của Trung tâm: ghi một việc vào cuộc trò chuyện pid, báo người nhận, trả mã tin. Nơi gọi đã kiểm quyền và dữ liệu.
    boi: {id, ten}. lo: mã lần gửi, để gom khi giao cùng một việc cho nhiều người qua nhiều cuộc trò chuyện riêng. khoa: gửi lại cùng khóa thì trả việc đã ghi."""
    uid = boi['id']
    with ghi() as d:
        cu = khoa and d.execute('SELECT id FROM tc_tin WHERE tk_id=? AND khoa=?', (uid, khoa)).fetchone()
        if cu:
            return cu[0]
        tid, _ = T.ghi_tin(d, pid, uid, nd, 'viec', khoa=khoa)
        d.executemany('INSERT INTO tc_viec(tin_id,tk_id,boi,han,lo) VALUES(?,?,?,?,?)', [(tid, i, uid, han, lo) for i in ai])
        d.executemany('INSERT OR IGNORE INTO tc_nhac VALUES(?,?)', [(tid, i) for i in ai if i != uid])
        viec_phan_hoi.them(d, 'chat', tid, ai, uid)
    T.danh_thuc(T.nguoi_trong(pid))
    thong_bao.bao('viec_chat', gio_nghi.can_ghi(set(ai) - {uid}, T.dang_mo()), f"{boi['ten']} giao việc cho bạn", T.chu_thuong(nd)[:200], f'chat-nb?p={pid}&tin={tid}', 'Xem việc', 'Chat nội bộ', khoa=f'tcv:{tid}')
    return tid


def kiem_han(han):
    if not han:
        return
    try:
        h = dt.datetime.strptime(han, '%Y-%m-%dT%H:%M')
    except ValueError:
        raise Loi('Hạn chưa đúng') from None
    if not dt.datetime.now() < h < dt.datetime.now() + dt.timedelta(days=732):
        raise Loi('Hạn phải sau lúc này')


@route('POST', '/tt/api/tc/viec')
def giao(x):
    """{p, nd, ai: [id], han: 'YYYY-MM-DDTHH:MM' hoặc rỗng, chi_tiet?: {xong_khi, mo_ta, muc, con, phoi, anh, link}}. Người nhận phải đang ở trong cuộc trò chuyện. Có chi tiết thì mở luôn phiếu cho từng người."""
    b, uid = x.body, x.user['id']
    p = T.trong_phong(uid, so_nguyen(b.get('p'), 'Cuộc trò chuyện'))
    _nguoi_nhan_con(x, p)
    nd, han, trong = _loi_tin(b.get('nd')), str(b.get('han') or ''), T.nguoi_trong(p['id'])
    if len(nd) > 500:
        raise Loi('Tên việc tối đa 500 chữ')
    if not isinstance(b.get('ai'), list) or not 0 < len(b['ai']) <= 50:
        raise Loi('Chọn người làm việc này')
    ai = sorted({so_nguyen(i, 'Người') for i in b['ai']})
    if set(ai) - set(trong) or x.db.execute(f'SELECT 1 FROM tai_khoan WHERE hoat_dong=0 AND id IN({T.dau_hoi(ai)})', ai).fetchone():
        raise Loi('Người nhận việc phải còn dùng CRM và ở trong cuộc trò chuyện này')
    kiem_han(han)
    ct, khoa = trao_doi_phieu.doc(b.get('chi_tiet')), khoa_gui(b['khoa']) if b.get('khoa') else None
    _qua_nhanh(uid, nd)
    if not ct:
        return {'tin': _xem(uid, giao_viec(x.user, p['id'], nd, ai, han, khoa=khoa))}
    with ghi():
        tid = giao_viec(x.user, p['id'], nd, ai, han, khoa=khoa)
        trao_doi_phieu.mo(x, tid, nd, ai, han, ct)
    T.danh_thuc(trong)  # lần báo trong khóa ghi tới trước khi việc được lưu
    return {'tin': _xem(uid, tid)}



def _tin_nhac(d, t):
    """Các tin CRM đã nhắc hạn của một việc, trong cùng phòng."""
    return [r[0] for r in d.execute("SELECT id FROM tc_tin WHERE phong_id=? AND id>? AND kieu='ht' AND chuyen=? AND xoa=''", (t['phong_id'], t['id'], json.dumps({'viec': t['id']})))]


def khoa_chuong(t):
    return [f"{k}:{t['id']}" for k in ('tcv', 'tcv1', 'tcv2')]


def doi_ten(d, t, nd):
    """Sửa lời việc: chuông của người còn trong nhóm đổi theo, người nhận việc vẫn được tính là có nhắc tên."""
    d.execute('INSERT OR IGNORE INTO tc_nhac SELECT tin_id,tk_id FROM tc_viec WHERE tin_id=? AND tk_id<>boi', (t['id'],))
    d.execute("UPDATE tb_tin SET nd=? WHERE khoa IN(?,?,?) AND tai_khoan_id IN(SELECT tk_id FROM tc_tv WHERE phong_id=? AND ra='')", (T.chu_thuong(nd)[:200], *khoa_chuong(t), t['phong_id']))
    for i in _tin_nhac(d, t):  # tin nhắc của bản trước còn chép lời việc ở dòng hai: bỏ đi
        d.execute('UPDATE tc_tin SET nd=SUBSTR(nd,1,INSTR(nd||CHAR(10),CHAR(10))-1),stt=? WHERE id=?', (T.stt(d), i))


def go(d, t):
    """Thu hồi việc: gỡ luôn tin trên chuông và các tin nhắc hạn, vì đều nói về việc này."""
    d.execute('DELETE FROM tb_tin WHERE khoa IN(?,?,?)', khoa_chuong(t))
    for i in _tin_nhac(d, t):
        d.execute("UPDATE tc_tin SET nd='',tim='',chuyen='',xoa=?,stt=? WHERE id=?", (bay_gio(), T.stt(d), i))


@route('POST', '/tt/api/tc/viec/xong')
def xong(x):
    """{id: mã tin, nguoi, xong, kq?, anh?}: người nhận tự đánh dấu, hoặc người giao đánh dấu giúp. Đánh dấu xong phải kèm kết quả: lời ghi hoặc ảnh. Ảnh gửi vào chủ đề của việc."""
    t, p = T.tin_cua(x.user['id'], so_nguyen(x.body.get('id'), 'Việc'))
    i, co = so_nguyen(x.body.get('nguoi') or x.user['id'], 'Người'), x.body.get('xong')
    r = x.db.execute('SELECT boi,xong,viec_id FROM tc_viec WHERE tin_id=? AND tk_id=?', (t['id'], i)).fetchone()
    if not r or not isinstance(co, bool):
        raise Loi('Không thấy việc này')
    if x.user['id'] not in (i, r['boi']):
        raise Loi('Chỉ người nhận hoặc người giao đánh dấu được', 403)
    if r['viec_id']:
        raise Loi('Việc này đã có phiếu chi tiết. Mở phiếu để báo xong', 409)
    if bool(r['xong']) != co:
        kq, anh = chuoi(x.body.get('kq'), 500) if co else '', trao_doi_anh.anh_gui(x.body.get('anh') or [], tran=viec_nguoi.ANH, noi='kết quả') if co else []
        if co and len(kq) < 2 and not anh:
            raise Loi('Ghi kết quả hoặc ghi chú rồi mới đánh dấu xong')
        with ghi() as d:
            if not d.execute("UPDATE tc_viec SET xong=?,xong_boi=?,kq=?,dong=0 WHERE tin_id=? AND tk_id=? AND (xong<>'')<>? AND viec_id IS NULL", (bay_gio() if co else '', x.user['id'] if co else None, kq or ('Đã gửi ảnh kết quả' if anh else ''), t['id'], i, co)).rowcount:
                raise Loi('Việc này vừa đổi, tải lại để xem', 409)
            if anh:
                T.ghi_tin(d, p['id'], x.user['id'], 'Kết quả: ' + (kq or 'xem ảnh'), goc=t['goc_id'] or t['id'], anh=anh)
            if co:
                viec_phan_hoi.tra(d, 'chat', t['id'], i)
            else:  # mở lại việc: người làm lỡ xóa tin ở phía mình thì thấy lại, không thì việc còn đếm mà không mở được
                d.execute('DELETE FROM tc_an WHERE tk_id=? AND tin_id=?', (i, t['id']))
            d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), t['id']))
        T.danh_thuc(T.nguoi_trong(p['id']))
        if co:
            thong_bao.xong([i], khoa=f"tcv:{t['id']}")
            thong_bao.xong([i], khoa=f"tcv1:{t['id']}")
            thong_bao.xong([i], khoa=f"tcv2:{t['id']}")
            if x.user['id'] != r['boi'] and r['boi'] not in T.dang_mo():
                ra = (x.db.execute('SELECT ra FROM tc_tv WHERE phong_id=? AND tk_id=?', (p['id'], r['boi'])).fetchone() or [''])[0]  # người giao đã rời nhóm: biết việc xong, không đọc kết quả ghi trong nhóm
                loi = T.chu_thuong(viec_chat.loi_xem(t['nd'], t['sua'], ra))[:200]
                thong_bao.bao('viec_chat', [r['boi']], f"{x.user['ten']} đã làm xong việc bạn giao", loi if ra else loi + (f'\nKết quả: {kq}' if kq else ''), '' if ra else f"chat-nb?p={p['id']}&tin={t['id']}", '' if ra else 'Xem việc', 'Chat nội bộ')
    return {'tin': _xem(x.user['id'], t['id'])}


@route('GET', '/tt/api/tc/viec')
def ds(x):
    """?cua=toi (việc tôi nhận) | giao (việc tôi giao); xong=1: đã xong. Việc gần hạn lên trước. Việc đã có phiếu thì nằm ở viec/gon. da=<dự án đang mở>: bỏ nhóm của dự án khác."""
    uid, da = x.user['id'], x.q.get('xong') == '1'
    bo = trao_doi_du_an.o_ngoai(uid, x.q.get('da'))
    moi, t = thong_bao.trang(x.q)
    cot, ngoai = ('boi', ' AND w.tk_id<>w.boi') if x.q.get('cua') == 'giao' else ('tk_id', '')
    # CROSS JOIN: đi từ vài việc của tôi, không để SQLite đọc hết tin của mọi phòng
    tu = f"""FROM (SELECT w.tin_id,MIN(w.han) han,SUM(w.xong='') con,MAX(w.xong) luc FROM tc_viec w WHERE w.{cot}=?{ngoai} AND w.viec_id IS NULL GROUP BY 1) g CROSS JOIN tc_tin t ON t.id=g.tin_id
        JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0 WHERE t.xoa='' AND g.con{'=' if da else '>'}0 AND p.id NOT IN({T.dau_hoi(bo)})"""
    tong = x.db.execute('SELECT COUNT(*) ' + tu, (uid, uid, *bo)).fetchone()[0]
    return {'tong': tong, 'ds': T.xep_tin(rows(x.db.execute(f"SELECT t.* {tu} ORDER BY {'g.luc DESC' if da else chr(39) + chr(39) + '=g.han,g.han'},t.id DESC LIMIT ? OFFSET ?", (uid, uid, *bo, moi, (t - 1) * moi))))}


# ---------- Nhắc việc ----------
def nhac(nay=None):
    """Vòng của thong_bao gọi mỗi phút: việc còn dưới 30 phút thì nhắc, quá hạn thì nhắc thêm một lần. Nhắc cả trong cuộc trò chuyện lẫn trên chuông của người chưa làm xong. Người đã rời nhóm chỉ được nhắc trên chuông, mở Việc của tôi."""
    nay = nay or dt.datetime.now()
    if _don[0] != nay.date():
        _don[0] = nay.date()
        trao_doi_anh.don()
        trao_doi_link.don()
        viec_nguoi.don()
        yc_anh.don()
    moc = lambda ph: (nay + dt.timedelta(minutes=ph)).strftime('%Y-%m-%dT%H:%M')  # noqa: E731
    ds_ = rows(nen.db().execute("""SELECT w.tin_id,w.tk_id,w.han,w.nhac,t.phong_id,t.nd,t.sua,t.luc,v.ra FROM tc_viec w JOIN tc_tin t ON t.id=w.tin_id AND t.xoa='' JOIN tc_phong p ON p.id=t.phong_id AND p.an=0
        JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=w.tk_id AND (v.ra='' OR w.boi<>w.tk_id) JOIN tai_khoan k ON k.id=w.tk_id AND k.hoat_dong=1 WHERE w.xong='' AND w.viec_id IS NULL AND w.nhac<2 AND w.han<>'' AND w.han<=? LIMIT 500""", (moc(NHAC_TRUOC),)))
    nhom = {}
    for r in ds_:
        qua = r['han'] <= moc(0)
        if qua or not r['nhac']:
            nhom.setdefault((r['tin_id'], 2 if qua else 1), []).append(r)
    for (tid, muc), v in nhom.items():
        r, o, roi = v[0], [i['tk_id'] for i in v if not i['ra']], [i['tk_id'] for i in v if i['ra']]
        che = [i['tk_id'] for i in v if viec_chat.loi_xem('', i['sua'], i['ra'])]  # lời việc sửa sau lúc họ rời nhóm
        lau = muc == 2 and r['han'] < moc(-1440)  # máy tắt lâu: việc quá hạn hơn một ngày thì thôi không nhắc dồn
        gap = muc == 1 and (dt.datetime.fromisoformat(r['han']) - dt.datetime.fromisoformat(r['luc'])).total_seconds() < NHAC_TRUOC * 60 + 60  # vừa giao đã sát hạn: chỉ nhắc lúc tới hạn
        with ghi() as d:
            d.executemany('UPDATE tc_viec SET nhac=? WHERE tin_id=? AND tk_id=?', [(muc, tid, i) for i in o + roi])
            if o and not lau and not gap:
                gio = f"{r['han'][11:16]}" + ('' if r['han'][:10] == nay.date().isoformat() else f" ngày {int(r['han'][8:10])}/{int(r['han'][5:7])}")
                T.ghi_tin(d, r['phong_id'], None, (f'Việc tới hạn lúc {gio}: ' if muc == 2 else f'Sắp tới hạn {gio}: ') + ' '.join(f'<@{i}>' for i in o), 'ht', chuyen=json.dumps({'viec': tid}))
        if lau or gap:
            continue
        if o:
            T.danh_thuc(T.nguoi_trong(r['phong_id']))
        cua_toi = f'muc-tieu?tab=toi&tin={tid}'
        for nguoi, duong, nd in ((o, f"chat-nb?p={r['phong_id']}&tin={tid}", r['nd']), ([i for i in roi if i not in che], cua_toi, r['nd']), (che, cua_toi, viec_chat.DA_DOI)):
            thong_bao.bao('viec_chat', nguoi, 'Việc trong chat đã tới hạn' if muc == 2 else 'Việc trong chat sắp tới hạn', T.chu_thuong(nd)[:200], duong, 'Xem việc', 'Chat nội bộ', khoa=f'tcv{muc}:{tid}')

