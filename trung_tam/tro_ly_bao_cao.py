"""Trợ lý Văn phòng: báo cáo cuối ngày vào chuông, và ô "Trợ lý" ở màn Văn phòng (ai đang cần giúp).
Chỉ đọc và tổng hợp bằng luật, không gọi AI. Báo cáo chỉ ghi vào tb_tin; ô Trợ lý không tự nhắc, tự giao, người bấm mới gửi.
Tin chỉ có tên nhân viên và số việc. KHÔNG chép tên việc, vì tên việc là chữ tự do, có thể lẫn tên hay số điện thoại khách."""
import datetime as dt
import json
import logging
import sqlite3

from . import giao_viec, gui_tin, muc_tieu, nen, su_dung, thong_bao, tin_du_an, tro_ly, viec_chat, viec_phan_hoi
from . import ns_nen as N
from .nen import route, rows

TU, DEN = '17:30', '20:00'  # khoảng gửi trong ngày; mở máy sau 20 giờ thì thôi
KE = 5          # số tên kể ra trong một dòng tin
CHO_MO = 30     # phút: ca bắt đầu quá ngần này mới nêu ở ô Trợ lý là chưa mở CRM
O_TOI_DA = 30   # số người ở ô Trợ lý
NHAC_TOI_DA = 5  # một lần bấm Nhắc gửi nhiều nhất ngần này tin cho một người
_da_gui = ['']


# ---------- Ai đã mở CRM ----------
def _vao(luc):
    """{'nay': {tài khoản đã mở CRM hôm nay}, 'cuoi': {tài khoản: lần cuối}, 'tu': bắt đầu ghi lượt mở từ lúc nào}.
    Ghép lượt mở (su_dung), lần đăng nhập và lần bấm chấm công trên web, để không nêu nhầm ai. None: kho lượt mở hỏng, hoặc cả công ty chưa có lượt nào hôm nay thì coi như không biết."""
    hom = luc.date().isoformat()
    a, b = hom, hom + 'T23:59:59'
    try:
        c = su_dung.mo()
        try:
            ds = [tuple(r) for r in c.execute('SELECT tk_id,MAX(cuoi),MAX(cuoi>=? AND dau<=?),MIN(dau) FROM phien GROUP BY 1', (a, b))]
        finally:
            c.close()
    except (sqlite3.Error, OSError):
        logging.exception('Trợ lý không đọc được lượt mở CRM')
        return None
    if not any(r[2] for r in ds):
        return None
    tu = min(r[3] for r in ds)
    ds += [(*r, '') for r in nen.db().execute("SELECT tai_khoan_id,MAX(luc),MAX(luc BETWEEN ? AND ?) FROM nhat_ky WHERE viec='Đăng nhập' GROUP BY 1", (a, b))]
    ds += [(*r, '') for r in N.db().execute("SELECT n.tai_khoan_id,MAX(c.luc),MAX(c.ngay=?) FROM cham c JOIN nhan_vien n ON n.id=c.nv_id WHERE c.nguon='web' AND c.bo=0 AND c.ngay>=? AND n.tai_khoan_id IS NOT NULL GROUP BY 1",
                                            (hom, (luc.date() - dt.timedelta(days=31)).isoformat()))]
    cuoi = {}
    for i, l, *_ in ds:
        cuoi[i] = max(cuoi.get(i, ''), l or '')
    return {'nay': {r[0] for r in ds if r[2]}, 'cuoi': cuoi, 'tu': tu}


def _phai_cham(ids):
    """{tài khoản có hồ sơ nhân viên: phải chấm công hay không}."""
    return {r[0]: bool(r[1]) for r in N.db().execute(f"SELECT tai_khoan_id,cham FROM nhan_vien WHERE tai_khoan_id IN({','.join('?' * len(ids))})", ids)} if ids else {}


# ---------- Báo cáo cuối ngày ----------
def _ke(so, ten):
    """'An 4, Bình 2 và 3 người khác'. so: {tài khoản: số việc, hoặc None nếu chỉ kể tên}."""
    ds = sorted(so, key=lambda i: (-(so[i] or 0), ten[i]))
    return ', '.join(ten[i][:40] + (f' {so[i]}' if so[i] else '') for i in ds[:KE]) + (f' và {len(ds) - KE} người khác' if len(ds) > KE else '')


def _so_viec(u, ids, da_id, hom):
    """{'xong' | 'tre' | 'cho': {tài khoản: số việc}} của những người này, chỉ gồm việc u vốn được thấy. da_id: bỏ hạng mục của dự án khác."""
    dk, ts = giao_viec._loc(u)
    if da_id:
        dk, ts = dk + ' AND (v.hm_id IS NULL OR v.da_id=?)', (*ts, da_id)
    kq = {'xong': {}, 'tre': {}, 'cho': {}}
    for r in nen.db().execute(f"""SELECT v.ai,SUM(v.tt=3) xong,SUM(v.tt<2 AND v.han<?) tre,SUM(v.tt=2) cho FROM giao_viec v
            WHERE ({dk}) AND (v.tt<3 OR v.xong_luc BETWEEN ? AND ?) AND v.ai IN({','.join('?' * len(ids))}) GROUP BY 1""", (hom, *ts, hom, hom + 'T99', *ids)):
        for k in kq:
            if r[k]:
                kq[k][r['ai']] = r[k]
    return kq


def _tin(u, ids, da_id, c):
    """(tiêu đề, nội dung) cho một người nhận. ids: những người thuộc phạm vi. c: phần tính chung một lần cho cả công ty."""
    v, ten = _so_viec(u, ids, da_id, c['hom']), c['ten']
    tong = {k: sum(o.values()) for k, o in v.items()}
    minh = sum(1 for w in c['duyet'](u) if w['ai'] in ids and (not da_id or not w['hm_id'] or w['da_id'] == da_id))
    thay = None if giao_viec.het(u) else giao_viec.duoi(u) | {u['id']}
    chat = [i for i in ids if thay is None or i in thay]
    chat_xong, chat_tre = sum(c['chat_xong'].get(i, 0) for i in chat), sum(c['chat'].get(i, {}).get('tre', 0) for i in chat)
    dong = [f"Xong hôm nay {tong['xong']} việc: {_ke(v['xong'], ten)}." if tong['xong'] else 'Hôm nay chưa có việc nào xong.',
            f"Trễ hạn {tong['tre']} việc: {_ke(v['tre'], ten)}." if tong['tre'] else 'Không có việc trễ hạn.']
    if tong['cho']:
        dong.append(f"Chờ duyệt {tong['cho']} việc" + (f', trong đó {minh} việc chờ bạn duyệt.' if minh else '.'))
    if chat_xong or chat_tre:
        dong.append('Việc giao trong chat: ' + ', '.join(f'{n} việc {t}' for n, t in ((chat_xong, 'xong hôm nay'), (chat_tre, 'quá hạn')) if n) + '.')
    if c['chua_mo'] is None:
        dong.append('Chưa lấy được số lượt mở CRM hôm nay.')
    elif chua := {i: None for i in ids if i in c['chua_mo'] and i != u['id']}:
        dong.append(f'Có ca hôm nay, chưa mở CRM: {_ke(chua, ten)}.')
    return f"Cuối ngày {int(c['hom'][8:])}/{int(c['hom'][5:7])}: xong {tong['xong']} việc, trễ {tong['tre']} việc", '\n'.join(dong)


def _nguoi_nhan():
    """(tài khoản nhận cả công ty, [(dự án, {thành viên}, {quản lý nhận tin})])."""
    sep, d, tv = set(thong_bao.vai('chu', 'lanh_dao')), nen.db(), {}
    for r in d.execute('SELECT v.du_an_id,v.tai_khoan_id,v.nguoi_id FROM thanh_vien v JOIN tai_khoan t ON t.id=v.tai_khoan_id WHERE v.mo=1 AND t.hoat_dong=1'):
        tv.setdefault(r[0], []).append((r[1], r[2]))
    kq = []
    for da in rows(d.execute('SELECT d.id,d.ma,d.ten,b.nhan FROM du_an d JOIN tb_du_an b ON b.ma=d.ma WHERE d.bat=1 ORDER BY d.thu_tu,d.id')):
        nhan, ds = set(json.loads(da['nhan'] or '{}').get('tom_tat', [])), tv.get(da['id'], [])
        kq.append((da, {i for i, _ in ds}, {i for i, n in ds if n is not None and n in nhan} - sep))
    return sep, kq


def bao_cao(luc):
    """Gửi báo cáo của ngày này. Mỗi người mỗi dự án một tin, khóa theo ngày nên gọi lại không gửi đôi. Trả số tin vừa gửi, None nếu Trợ lý chưa bật cho ai trong số người nhận."""
    hom, d = luc.date().isoformat(), nen.db()
    sep, da = _nguoi_nhan()
    bat = tro_ly.duoc_bat(sep.union(*(q for *_, q in da)))
    if not bat:
        return None
    tk = {r['id']: r for r in rows(d.execute('SELECT * FROM tai_khoan WHERE hoat_dong=1'))}
    het, vao, nho = sorted(tk), _vao(luc), {}
    cham = [i for i, c in _phai_cham(het).items() if c]
    ca = tro_ly.ca_nay(cham, luc) if vao else {}

    def duyet(u):
        if u['id'] not in nho:
            nho[u['id']] = giao_viec.cho_duyet(u)
        return nho[u['id']]
    c = {'hom': hom, 'ten': {i: t['ten'] for i, t in tk.items()}, 'duyet': duyet, 'chat': tro_ly.chat_can(het, luc),
         'chat_xong': dict(tuple(r) for r in d.execute(f"SELECT w.tk_id,COUNT(*) {viec_chat._TU} WHERE w.xong BETWEEN ? AND ? GROUP BY 1", (hom, hom + 'T99'))),
         'chua_mo': {i for i, k in ca.items() if k['da_toi'] and i not in vao['nay']} if vao else None}
    so = 0
    for i in sorted(sep & bat):
        so += thong_bao.bao('cuoi_ngay', [i], *_tin(tk[i], het, None, c), 'van-phong', 'Mở Văn phòng', 'Cả công ty', khoa=f'cuoi-ngay:tat-ca:{hom}')
    for p, tv, ql in da:
        for i in sorted(ql & bat):
            if tv - {i} and tro_ly.du_an_bat(p['ma'], i):
                so += thong_bao.bao('cuoi_ngay', [i], *_tin(tk[i], sorted(tv), p['id'], c), 'muc-tieu?tab=giao', 'Xem việc', p['ten'], khoa=f"cuoi-ngay:{p['ma']}:{hom}")
    return so


def soi():
    """Vòng nền của thong_bao gọi mỗi phút: ngày làm việc, từ 17:30 tới trước 20:00."""
    luc = N.gio()
    hom = luc.date().isoformat()
    if not TU <= luc.strftime('%H:%M') < DEN or _da_gui[0] == hom or not tin_du_an.di_lam(hom):
        return
    if bao_cao(luc) is not None:  # chưa bật cho ai thì phút sau xem lại, bật lúc 18 giờ vẫn kịp nhận
        _da_gui[0] = hom


# ---------- Ô Trợ lý ở Văn phòng ----------
def _dong_nhac(viec):
    """{mã việc: id dòng tb_tin 'viec-moi:<id>'} để nút Nhắc gọi POST /tt/api/gui-tb/nhac. viec: {tài khoản: [mã việc]}."""
    khoa = [f'viec-moi:{v}' for ds in viec.values() for v in ds]
    if not khoa:
        return {}
    o = lambda ds: ','.join('?' * len(ds))  # noqa: E731
    return {int(r[1][9:]): r[0] for r in nen.db().execute(f'SELECT id,khoa FROM tb_tin WHERE tai_khoan_id IN({o(viec)}) AND khoa IN({o(khoa)})', (*viec, *khoa))}


def _ly_do(i, s):
    """[[màu, chữ]] vì sao người này cần giúp, và độ nặng để xếp. s: các con số đã tính chung cho cả danh sách."""
    v, ca = s['viec'].get(i, {}), s['ca'].get(i, {})
    tre, nhan, nay, chat = (len(v.get('tre', ())), len(v.get('nhan', ())), len(v.get('nay', ())), s['chat'].get(i, {}).get('tre', 0))
    cham = s['cham'].get(i, {}).get('cham', 0)
    mo = ''
    if s['vao'] and i in s['ho_so'] and ca.get('da_toi') and i not in s['vao']['nay']:  # người nghỉ, chưa tới ca thì không nêu
        cuoi = s['vao']['cuoi'].get(i, '')
        if not cuoi:
            mo = 'chưa vào CRM lần nào'
        elif max(cuoi, s['vao']['tu']) < s['moc_lau']:
            mo = f"{(dt.date.fromisoformat(s['hom']) - dt.date.fromisoformat(cuoi[:10])).days} ngày chưa vào CRM"
        elif s['ho_so'][i]:
            mo = 'hôm nay chưa mở CRM'
    ly = [(tre, 'do', f'trễ {tre} việc'), (chat, 'do', f'trễ {chat} việc trong chat'), (nhan, 'vang', f'chưa nhận {nhan} việc'), (mo, 'vang', mo),
          (nay, 'vang', f'{nay} việc hạn hôm nay chưa cập nhật'), (cham >= s['lan'] and cham, 'xam', f'chậm phản hồi {cham} lần trong tháng')]
    return [[mau, chu] for co, mau, chu in ly if co], (-(tre + chat), -nhan, not mo, -nay, -cham)


@route('GET', '/tt/api/tro-ly', vai=('lanh_dao', 'ke_toan'))
def xem(x):
    """{ds: [{id, ten, anh, gioi, chuc, ly: [[màu, chữ]], nghi, dong: [id dòng để nhắc]}], tong, pham_vi: số người được xem}. Chỉ gồm người mà người xem thấy việc được."""
    tro_ly.can_bat(x)
    u, luc, ng = x.user, N.gio(), muc_tieu.nguoi()
    hom, thay = luc.date().isoformat(), None if giao_viec.het(u) else giao_viec.duoi(u)
    ids = [i for i in ng if i != u['id'] and (thay is None or i in thay)]
    if not ids:
        return {'ds': [], 'tong': 0, 'pham_vi': 0}
    c = viec_phan_hoi.cai()
    s = {'hom': hom, 'viec': tro_ly.viec_can(ids, hom), 'chat': tro_ly.chat_can(ids, luc), 'vao': _vao(luc), 'ho_so': _phai_cham(ids), 'lan': c['lan'],
         'ca': tro_ly.ca_nay(ids, max(luc - dt.timedelta(minutes=CHO_MO), dt.datetime.combine(luc.date(), dt.time()))),
         'cham': viec_phan_hoi.dem(ids, *N.dau_cuoi(hom[:7])) if c['bat'] else {}, 'moc_lau': (luc - dt.timedelta(days=su_dung.LAU)).isoformat()}
    ds = []
    for i in ids:
        ly, nang = _ly_do(i, s)
        if ly:
            ds.append((nang, ng[i]['ten'], i, ly))
    ds.sort()
    tong, ds = len(ds), ds[:O_TOI_DA]
    viec = {i: [*s['viec'][i]['tre'], *s['viec'][i]['nhan']] for *_, i, _ in ds if i in s['viec']} if u['vai_he_thong'] in ('chu', *gui_tin.GUI) else {}
    dong, lam = _dong_nhac(viec), tin_du_an.di_lam(hom)
    return {'tong': tong, 'pham_vi': len(ids), 'ds': [{k: ng[i][k] for k in ('id', 'ten', 'anh', 'gioi', 'chuc')} | {
        'ly': ly, 'nghi': lam and not s['ca'].get(i, {}).get('co', True), 'dong': [dong[v] for v in viec.get(i, ()) if v in dong][:NHAC_TOI_DA]} for *_, i, ly in ds]}
