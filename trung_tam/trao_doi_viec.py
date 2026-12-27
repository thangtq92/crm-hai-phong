"""Chat nội bộ: giao việc ngay trong cuộc trò chuyện, có người nhận, hạn, tự nhắc trước hạn và khi quá hạn. Việc nhẹ trong chat, không phải mục tiêu OKR."""
import datetime as dt
import json

from . import nen, thong_bao
from . import trao_doi as T
from .nen import Loi, bay_gio, ghi, route, rows, so_nguyen
from .trao_doi_tin import _loi_tin, _nguoi_nhan_con, _qua_nhanh, _xem

NHAC_TRUOC = 30  # phút



def giao_viec(boi, pid, nd, ai, han='', lo=''):
    """Kho việc chung của Trung tâm: ghi một việc vào cuộc trò chuyện pid, báo người nhận, trả mã tin. Nơi gọi đã kiểm quyền và dữ liệu.
    boi: {id, ten}. lo: mã lần gửi, để gom khi giao cùng một việc cho nhiều người qua nhiều cuộc trò chuyện riêng."""
    uid = boi['id']
    with ghi() as d:
        tid, _ = T.ghi_tin(d, pid, uid, nd, 'viec')
        d.executemany('INSERT INTO tc_viec(tin_id,tk_id,boi,han,lo) VALUES(?,?,?,?,?)', [(tid, i, uid, han, lo) for i in ai])
        d.executemany('INSERT OR IGNORE INTO tc_nhac VALUES(?,?)', [(tid, i) for i in ai if i != uid])
    T.danh_thuc(T.nguoi_trong(pid))
    thong_bao.bao('viec_chat', set(ai) - set(T.dang_mo()) - {uid}, f"{boi['ten']} giao việc cho bạn", T.chu_thuong(nd)[:200], f'chat-nb?p={pid}&tin={tid}', 'Xem việc', 'Chat nội bộ', khoa=f'tcv:{tid}')
    return tid


@route('POST', '/tt/api/tc/viec')
def giao(x):
    """{p, nd, ai: [id], han: 'YYYY-MM-DDTHH:MM' hoặc rỗng}. Người nhận phải đang ở trong cuộc trò chuyện."""
    b, uid = x.body, x.user['id']
    p = T.trong_phong(uid, so_nguyen(b.get('p'), 'Cuộc trò chuyện'))
    _nguoi_nhan_con(x, p)
    nd, han, trong = _loi_tin(b.get('nd')), str(b.get('han') or ''), T.nguoi_trong(p['id'])
    if len(nd) > 500:
        raise Loi('Tên việc tối đa 500 chữ')
    if not isinstance(b.get('ai'), list) or not 0 < len(b['ai']) <= 50:
        raise Loi('Chọn người làm việc này')
    ai = sorted({so_nguyen(i, 'Người') for i in b['ai']})
    if set(ai) - set(trong):
        raise Loi('Người nhận việc phải ở trong cuộc trò chuyện này')
    if han:
        try:
            h = dt.datetime.strptime(han, '%Y-%m-%dT%H:%M')
        except ValueError:
            raise Loi('Hạn chưa đúng') from None
        if not dt.datetime.now() < h < dt.datetime.now() + dt.timedelta(days=732):
            raise Loi('Hạn phải sau lúc này')
    _qua_nhanh(uid)
    return {'tin': _xem(uid, giao_viec(x.user, p['id'], nd, ai, han))}


@route('POST', '/tt/api/tc/viec/xong')
def xong(x):
    """{id: mã tin, nguoi, xong}: người nhận tự đánh dấu, hoặc người giao đánh dấu giúp."""
    t, p = T.tin_cua(x.user['id'], so_nguyen(x.body.get('id'), 'Việc'))
    i, co = so_nguyen(x.body.get('nguoi') or x.user['id'], 'Người'), x.body.get('xong')
    r = x.db.execute('SELECT boi,xong FROM tc_viec WHERE tin_id=? AND tk_id=?', (t['id'], i)).fetchone()
    if not r or not isinstance(co, bool):
        raise Loi('Không thấy việc này')
    if x.user['id'] not in (i, r['boi']):
        raise Loi('Chỉ người nhận hoặc người giao đánh dấu được', 403)
    if bool(r['xong']) != co:
        with ghi() as d:
            d.execute('UPDATE tc_viec SET xong=?,xong_boi=? WHERE tin_id=? AND tk_id=?', (bay_gio() if co else '', x.user['id'] if co else None, t['id'], i))
            d.execute('UPDATE tc_tin SET stt=? WHERE id=?', (T.stt(d), t['id']))
        T.danh_thuc(T.nguoi_trong(p['id']))
        if co:
            thong_bao.xong([i], khoa=f"tcv:{t['id']}")
            thong_bao.xong([i], khoa=f"tcv1:{t['id']}")
            thong_bao.xong([i], khoa=f"tcv2:{t['id']}")
            if x.user['id'] != r['boi'] and r['boi'] not in T.dang_mo():
                thong_bao.bao('viec_chat', [r['boi']], f"{x.user['ten']} đã làm xong việc bạn giao", T.chu_thuong(t['nd'])[:200], f"chat-nb?p={p['id']}&tin={t['id']}", 'Xem việc', 'Chat nội bộ')
    return {'tin': _xem(x.user['id'], t['id'])}


@route('GET', '/tt/api/tc/viec')
def ds(x):
    """?cua=toi (việc tôi nhận) | giao (việc tôi giao); xong=1: đã xong. Việc gần hạn lên trước."""
    uid, da = x.user['id'], x.q.get('xong') == '1'
    moi, t = thong_bao.trang(x.q)
    cot, ngoai = ('boi', ' AND w.tk_id<>w.boi') if x.q.get('cua') == 'giao' else ('tk_id', '')
    tu = f"""FROM tc_tin t JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=? AND v.ra='' JOIN tc_phong p ON p.id=v.phong_id AND p.an=0
        JOIN (SELECT w.tin_id,MIN(w.han) han,SUM(w.xong='') con,MAX(w.xong) luc FROM tc_viec w WHERE w.{cot}=?{ngoai} GROUP BY 1) g ON g.tin_id=t.id WHERE t.xoa='' AND g.con{'=' if da else '>'}0"""
    tong = x.db.execute('SELECT COUNT(*) ' + tu, (uid, uid)).fetchone()[0]
    return {'tong': tong, 'ds': T.xep_tin(rows(x.db.execute(f"SELECT t.* {tu} ORDER BY {'g.luc DESC' if da else chr(39) + chr(39) + '=g.han,g.han'},t.id DESC LIMIT ? OFFSET ?", (uid, uid, moi, (t - 1) * moi))))}


# ---------- Nhắc việc ----------
def nhac(nay=None):
    """Vòng của thong_bao gọi mỗi phút: việc còn dưới 30 phút thì nhắc, quá hạn thì nhắc thêm một lần. Nhắc cả trong cuộc trò chuyện lẫn trên chuông của người chưa làm xong."""
    nay = nay or dt.datetime.now()
    moc = lambda ph: (nay + dt.timedelta(minutes=ph)).strftime('%Y-%m-%dT%H:%M')  # noqa: E731
    ds_ = rows(nen.db().execute("""SELECT w.tin_id,w.tk_id,w.han,w.nhac,t.phong_id,t.nd,t.luc FROM tc_viec w JOIN tc_tin t ON t.id=w.tin_id AND t.xoa='' JOIN tc_phong p ON p.id=t.phong_id AND p.an=0
        JOIN tc_tv v ON v.phong_id=t.phong_id AND v.tk_id=w.tk_id AND v.ra='' JOIN tai_khoan k ON k.id=w.tk_id AND k.hoat_dong=1 WHERE w.xong='' AND w.nhac<2 AND w.han<>'' AND w.han<=? LIMIT 500""", (moc(NHAC_TRUOC),)))
    nhom = {}
    for r in ds_:
        qua = r['han'] <= moc(0)
        if qua or not r['nhac']:
            nhom.setdefault((r['tin_id'], 2 if qua else 1), []).append(r)
    for (tid, muc), v in nhom.items():
        r, ai = v[0], [i['tk_id'] for i in v]
        lau = muc == 2 and r['han'] < moc(-1440)  # máy tắt lâu: việc quá hạn hơn một ngày thì thôi không nhắc dồn
        gap = muc == 1 and (dt.datetime.fromisoformat(r['han']) - dt.datetime.fromisoformat(r['luc'])).total_seconds() < NHAC_TRUOC * 60 + 60  # vừa giao đã sát hạn: chỉ nhắc lúc tới hạn
        with ghi() as d:
            d.executemany('UPDATE tc_viec SET nhac=? WHERE tin_id=? AND tk_id=?', [(muc, tid, i) for i in ai])
            if not lau and not gap:
                gio = f"{r['han'][11:16]}" + ('' if r['han'][:10] == nay.date().isoformat() else f" ngày {int(r['han'][8:10])}/{int(r['han'][5:7])}")
                T.ghi_tin(d, r['phong_id'], None, (f'Việc tới hạn lúc {gio}: ' if muc == 2 else f'Sắp tới hạn {gio}: ') + ' '.join(f'<@{i}>' for i in ai) + '\n' + r['nd'], 'ht', chuyen=json.dumps({'viec': tid}))
        if lau or gap:
            continue
        T.danh_thuc(T.nguoi_trong(r['phong_id']))
        thong_bao.bao('viec_chat', ai, 'Việc trong chat đã tới hạn' if muc == 2 else 'Việc trong chat sắp tới hạn', T.chu_thuong(r['nd'])[:200], f"chat-nb?p={r['phong_id']}&tin={tid}", 'Xem việc', 'Chat nội bộ', khoa=f'tcv{muc}:{tid}')

