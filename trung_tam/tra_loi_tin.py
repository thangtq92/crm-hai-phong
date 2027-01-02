"""Xử lý gọn ngay trên một tin: nút của việc đi kèm, hỏi lại người gửi, trả lời, xin lùi hạn và duyệt lùi hạn. Bốn bước chính của việc vẫn ở giao_viec.py."""
import datetime as dt
import re

from . import giao_viec, nen, thong_bao, viec_them
from . import ns_nen as N
from .nen import Loi, bay_gio, chen, chuoi, ghi, one, route, rows, so_nguyen, sua

DAI = 20000   # chữ một câu hỏi, câu trả lời; bằng một tin trong Chat nội bộ
MOI_GIO = 20  # câu hỏi, lần xin lùi hạn tối đa mỗi người mỗi giờ
_VIEC = re.compile(r'[?&]viec=(\d{1,15})$')
_HOI = re.compile(r'hoi:(\d{1,15})$')


def kem(ds, u):
    """Gắn vào từng tin phần bấm được ngay: viec {id, tt, han, tre, duyet, lam: [...], lui}, hoi: mã câu hỏi chờ mình trả lời. Hỏi một lần cho cả danh sách."""
    ma = {t['id']: int(m[1]) for t in ds if (m := _VIEC.search(t['duong']))}
    hoi = {t['id']: int(m[1]) for t in ds if (m := _HOI.match(t.pop('khoa', None) or ''))}
    viec = {}
    if ma:
        dk, ts = giao_viec._loc(u)
        ids = sorted(set(ma.values()))
        o = ','.join('?' * len(ids))
        tho = rows(nen.db().execute(f'{giao_viec.COT} WHERE {dk} AND v.id IN({o})', (*ts, *ids)))
        lui = {r['viec_id']: {'id': r['id'], 'han': r['han'], 'nd': r['nd']} for r in rows(nen.db().execute(f"SELECT id,viec_id,han,nd FROM tb_hoi WHERE kieu='lui' AND xu='' AND viec_id IN({o})", ids))}
        cap = giao_viec.duoi(u) if tho else set()
        for v in giao_viec.hien(tho, u):
            r = next(i for i in tho if i['id'] == v['id'])
            minh, l = r['ai'] == u['id'], lui.get(v['id']) if r['tt'] < giao_viec.DUYET else None
            lam = [k for k in v['lam'] if k not in ('sua', 'bo')]
            if minh and r['tt'] < giao_viec.DUYET and r['giao'] != u['id']:
                lam += ['hoi'] + ([] if l or r['hm_id'] else ['lui'])
            if l and not minh and giao_viec._sua_duoc(u, r, cap):
                lam += ['lui_duoc', 'lui_khong']
            viec[v['id']] = {k: v[k] for k in ('id', 'ten', 'tt', 'han', 'tre', 'duyet', 'xong_khi')} | {'lam': lam, 'lui': l}
    cho = {r[0] for r in nen.db().execute(f"SELECT id FROM tb_hoi WHERE den=? AND tra_luc='' AND id IN({','.join('?' * len(hoi))})", (u['id'], *hoi.values()))} if hoi else set()
    for t in ds:
        t['viec'] = viec.get(ma.get(t['id']))
        t['hoi'] = hoi[t['id']] if hoi.get(t['id']) in cho else None
    return ds


def _loi(v):
    nd = chuoi(v, DAI + 1)
    if len(nd) > DAI:
        raise Loi(f'Dài quá {DAI:,} chữ, chia làm nhiều lần'.replace(',', '.'))
    return nd


def _ghi(d, uid, o):
    if d.execute('SELECT COUNT(*) FROM tb_hoi WHERE ai=? AND luc>?', (uid, (dt.datetime.now() - dt.timedelta(hours=1)).isoformat(timespec='seconds'))).fetchone()[0] >= MOI_GIO:
        raise Loi('Bạn hỏi hơi nhiều trong một giờ, gọi trực tiếp người giao cho nhanh', 429)
    return chen(d, 'tb_hoi', o | {'ai': uid, 'luc': bay_gio()})


def _viec_cua(x):
    """Việc đang mở mà người gọi là người làm."""
    v = one(x.db.execute('SELECT * FROM giao_viec WHERE id=? AND ai=? AND bo=0', (so_nguyen(x.body.get('viec'), 'Việc'), x.user['id'])))
    if not v:
        raise Loi('Không tìm thấy việc này', 404)
    if v['tt'] >= giao_viec.DUYET:
        raise Loi('Việc này đã gửi duyệt hoặc đã xong', 409)
    return v


@route('POST', '/tt/api/tb/hoi')
def hoi(x):
    """{viec} hoặc {tin}, nd: hỏi lại người giao việc, người gửi thông báo. Người đó đã nghỉ thì câu hỏi tới người duyệt thay, như xin lùi hạn; không còn ai thì 409, không lưu."""
    u, nd = x.user, _loi(x.body.get('nd'))
    if len(nd) < 2:
        raise Loi('Ghi điều bạn muốn hỏi')
    if x.body.get('viec'):
        v = _viec_cua(x)
        den, ten, duong, o = v['giao'], v['ten'], f"muc-tieu?tab=toi&viec={v['id']}", {'viec_id': v['id']}
    else:
        t = one(x.db.execute('SELECT b.id,b.nguoi_gui,b.tieu FROM tb_tin i JOIN tb_ban_tin b ON b.id=i.ban_tin_id WHERE i.id=? AND i.tai_khoan_id=?', (so_nguyen(x.body.get('tin'), 'Thông báo'), u['id'])))
        if not t:
            raise Loi('Tin này không hỏi lại được', 404)
        den, ten, duong, o = t['nguoi_gui'], t['tieu'], '', {'ban_tin_id': t['id']}
    if den == u['id']:
        raise Loi('Đây là việc của chính bạn')
    if not x.db.execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (den,)).fetchone():
        den = next((i for i in giao_viec._nguoi_duyet({'ai': u['id'], 'giao': den}) if i != u['id']), None)
        if not den:
            raise Loi('Người này không còn dùng CRM và chưa có ai thay. Hỏi trực tiếp quản lý của bạn', 409)
    with ghi() as d:
        i = _ghi(d, u['id'], o | {'kieu': 'hoi', 'den': den, 'nd': nd})
        if o.get('viec_id'):
            giao_viec._buoc(d, o['viec_id'], u['id'], 'hoi', nd)
    thong_bao.bao('hoi_dap', [den], f"{u['ten']} hỏi về: {ten}", nd, duong, 'Xem việc' if duong else '', 'Hỏi lại', khoa=f'hoi:{i}')


@route('POST', '/tt/api/tb/tra-loi')
def tra_loi(x):
    """{id: mã câu hỏi, nd}: chỉ người được hỏi trả lời, một lần."""
    u, nd = x.user, _loi(x.body.get('nd'))
    if not nd:
        raise Loi('Ghi câu trả lời')
    h = one(x.db.execute("SELECT * FROM tb_hoi WHERE id=? AND den=? AND kieu='hoi'", (so_nguyen(x.body.get('id'), 'Câu hỏi'), u['id'])))
    if not h:
        raise Loi('Không tìm thấy câu hỏi này', 404)
    with ghi() as d:
        if not d.execute("UPDATE tb_hoi SET tra=?,tra_luc=? WHERE id=? AND tra_luc=''", (nd, bay_gio(), h['id'])).rowcount:
            raise Loi('Câu này đã trả lời rồi', 409)
        if h['viec_id']:
            giao_viec._buoc(d, h['viec_id'], u['id'], 'dap', nd)
    thong_bao.xong([u['id']], khoa=f"hoi:{h['id']}")
    thong_bao.bao('hoi_dap', [h['ai']], f"{u['ten']} trả lời bạn", f"{nd}\nBạn hỏi: {h['nd'][:300]}", f"muc-tieu?tab=toi&viec={h['viec_id']}" if h['viec_id'] else '', 'Xem việc' if h['viec_id'] else '', 'Trả lời', khoa=f"dap:{h['id']}")


@route('POST', '/tt/api/viec/lui')
def xin_lui(x):
    """{viec, han, ly_do}: người làm xin lùi hạn. Xin lại thì thay lần trước."""
    u, v, ly_do, han = x.user, _viec_cua(x), chuoi(x.body.get('ly_do'), 300), N.ngay(x.body.get('han'), 'Hạn mới')
    if v['hm_id']:
        raise Loi('Hạn này theo kế hoạch của dự án. Hỏi lại người giao để họ đổi ở hạng mục', 409)
    if not max(v['han'], N.nay()) <= han <= nen.lui_ngay(-366, N.nay())[:10] or han == v['han']:
        raise Loi('Hạn mới phải sau hạn đang có')
    if len(ly_do) < 3:
        raise Loi('Ghi lý do xin lùi')
    ai = [i for i in giao_viec._nguoi_duyet(v) if i != u['id']]
    with ghi() as d:
        viec_them.giu_han(d, v, han)
        cu = [r[0] for r in d.execute("SELECT id FROM tb_hoi WHERE viec_id=? AND kieu='lui' AND xu=''", (v['id'],))]
        d.execute("UPDATE tb_hoi SET xu='thay' WHERE viec_id=? AND kieu='lui' AND xu=''", (v['id'],))
        i = _ghi(d, u['id'], {'viec_id': v['id'], 'kieu': 'lui', 'den': ai[0] if ai else v['giao'], 'nd': ly_do, 'han': han})
        giao_viec._buoc(d, v['id'], u['id'], 'xin_lui', f'Tới {giao_viec._ngay(han)}: {ly_do}')
    for c in cu:
        thong_bao.xong(ai, khoa=f'lui:{c}')
    thong_bao.bao('hoi_dap', ai, f"{u['ten']} xin lùi hạn tới {giao_viec._ngay(han)}", f"{v['ten']}\nLý do: {ly_do}", f"muc-tieu?tab=toi&viec={v['id']}", 'Xem việc', 'Xin lùi hạn', khoa=f'lui:{i}')


@route('POST', '/tt/api/viec/lui-duyet')
def duyet_lui(x):
    """{id: mã lần xin, dong_y}: người giao hoặc người duyệt việc quyết."""
    u, dong_y = x.user, x.body.get('dong_y')
    h = one(x.db.execute("SELECT * FROM tb_hoi WHERE id=? AND kieu='lui'", (so_nguyen(x.body.get('id'), 'Lần xin'),)))
    v = h and one(x.db.execute('SELECT * FROM giao_viec WHERE id=? AND bo=0', (h['viec_id'],)))
    if not v or v['ai'] == u['id'] or not giao_viec._sua_duoc(u, v, giao_viec.duoi(u)):
        raise Loi('Không tìm thấy lần xin lùi hạn này', 404)
    if not isinstance(dong_y, bool):
        raise Loi('Chọn đồng ý hoặc không')
    with ghi() as d:
        v = giao_viec._con(d, v['id'])
        if v['tt'] >= giao_viec.DUYET or not d.execute("UPDATE tb_hoi SET xu=?,tra_luc=? WHERE id=? AND xu=''", ('co' if dong_y else 'khong', bay_gio(), h['id'])).rowcount:
            raise Loi('Lần xin này đã được xử lý', 409)
        if dong_y:
            viec_them.giu_han(d, v, h['han'])
            sua(d, 'giao_viec', v['id'], {'han': h['han'], 'uu': int(v['uu'] and not giao_viec._da_du(d, v['ai'], h['han'], v['id']))})
        giao_viec._buoc(d, v['id'], u['id'], 'lui_duoc' if dong_y else 'lui_khong', f"Hạn {giao_viec._ngay(v['han'])} thành {giao_viec._ngay(h['han'])}" if dong_y else '')
    thong_bao.xong({u['id'], h['den'], *giao_viec._nguoi_duyet(v)}, khoa=f"lui:{h['id']}")
    thong_bao.bao('hoi_dap', [v['ai']], f"Đã lùi hạn tới {giao_viec._ngay(h['han'])}" if dong_y else f"Chưa lùi hạn được, vẫn là {giao_viec._ngay(v['han'])}", v['ten'], f"muc-tieu?tab=toi&viec={v['id']}", 'Xem việc', u['ten'], khoa=f"lui-kq:{h['id']}")
