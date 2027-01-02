"""Gửi tin và giao việc cho nhiều người một lần: chọn nơi nhận, mức gấp, hẹn giờ, lặp lại, mẫu dùng lại.
Việc nằm ở kho chung giao_viec.py, mỗi người một việc riêng; ở đây chỉ gom thành một lần gửi (tb_ban_tin). Phát tin ở thong_bao.py, bảng theo dõi ở theo_doi_tin.py."""
import datetime as dt
import json
import re

from . import giao_viec, nen, thong_bao, viec_phan_hoi
from . import ns_nen as N
from .nen import Loi, bay_gio, chen, chuoi, ghi, nhat_ky, one, route, rows, so_nguyen

GUI = ('nhan_su', 'lanh_dao')  # Chủ hệ thống luôn được
PHAM_VI = {'cong-ty': 'Cả công ty', 'du-an': 'Dự án', 'phong': 'Phòng', 'nguoi': ''}
LAP = {'ngay': 1, 'tuan': 7}
MAU_TOI_DA = 30


# ---------- Nơi nhận ----------
def _noi_nhan():
    """Những nhóm chọn được: dự án, phòng, người; kèm id tài khoản của từng nhóm."""
    d = nen.db()
    tk = rows(d.execute('SELECT id,ten,anh,gioi,vai_he_thong FROM tai_khoan WHERE hoat_dong=1 ORDER BY ten'))
    co = {t['id'] for t in tk}
    da = {}
    for ma, i in d.execute('SELECT d.ma,v.tai_khoan_id FROM thanh_vien v JOIN du_an d ON d.id=v.du_an_id WHERE v.mo=1 AND v.nguoi_id IS NOT NULL AND d.bat=1'):
        da.setdefault(ma, []).append(i)
    ph = {}
    # UNION bỏ dòng trùng: người vừa thuộc phòng chính vừa kiêm nhiệm cùng phòng chỉ có một tên
    for p, i in N.db().execute("""SELECT phong_id,tai_khoan_id FROM nhan_vien WHERE nghi_viec=0 AND tai_khoan_id IS NOT NULL AND phong_id IS NOT NULL
        UNION SELECT k.phong_id,n.tai_khoan_id FROM kiem_nhiem k JOIN nhan_vien n ON n.id=k.nv_id WHERE n.nghi_viec=0 AND n.tai_khoan_id IS NOT NULL AND k.tu<=? AND (k.den='' OR k.den>=?)""", (N.nay(), N.nay())):
        ph.setdefault(p, []).append(i)
    return {'du-an': [{'id': m['ma'], 'ten': m['ten'], 'ai': [i for i in da.get(m['ma'], []) if i in co]} for m in rows(d.execute('SELECT ma,ten FROM du_an WHERE bat=1 ORDER BY thu_tu,id'))],
            'phong': [{'id': p['id'], 'ten': p['ten'], 'ai': [i for i in ph.get(p['id'], []) if i in co]} for p in rows(N.db().execute('SELECT id,ten FROM phong WHERE an=0 ORDER BY thu_tu,ten'))],
            'nguoi': [{'id': t['id'], 'ten': t['ten'], 'ai': [t['id']], 'anh': t['anh'], 'gioi': t['gioi']} for t in tk], 'cong-ty': [t['id'] for t in tk]}


def _nguoi_nhan(pham_vi, chon, gui):
    """(id người nhận, câu tả nơi nhận). Người gửi không tự nhận."""
    n = _noi_nhan()
    if pham_vi == 'cong-ty':
        return [i for i in n['cong-ty'] if i != gui], PHAM_VI[pham_vi]
    co = [m for m in n[pham_vi] if m['id'] in chon]
    ten = ', '.join(m['ten'] for m in co[:3]) + (f' và {len(co) - 3} nơi khác' if len(co) > 3 and pham_vi != 'nguoi' else f' và {len(co) - 3} người khác' if len(co) > 3 else '')
    return sorted({i for m in co for i in m['ai'] if i != gui}), f'{PHAM_VI[pham_vi]} {ten}'.strip()


def _giao_duoc(u):
    """Id những người mà tài khoản này được giao việc: đúng luật của kho việc, trừ chính mình."""
    return {n['id'] for n in giao_viec._giao_cho(u)} - {u['id']}


# ---------- Phát ----------
def phat(b):
    """Gửi một bản tin đã lưu. Đánh dấu trước khi phát để hai vòng cùng chạy không gửi đôi. Trả (số người nhận, số người bị hạ từ ưu tiên xuống bình thường)."""
    if not nen.db().execute("UPDATE tb_ban_tin SET gui_luc=? WHERE id=? AND gui_luc='' AND bo=0", (bay_gio(), b['id'])).rowcount:
        return 0, 0
    if b.get('lap'):
        _hen_lan_sau(b)
    ai, _ = _nguoi_nhan(b['pham_vi'], json.loads(b['chon']), b['nguoi_gui'])
    if b.get('kieu') == 'viec':
        return _giao(b, ai)
    return thong_bao.bao('cong_ty', ai, b['tieu'], b['nd'], b['link'], 'Mở link' if b['link'] else '', 'Công ty', xac_nhan=b['xac_nhan'], ban_tin=b['id'], muc=b.get('muc') or ''), 0


def _giao(b, ai):
    u = one(nen.db().execute('SELECT * FROM tai_khoan WHERE id=? AND hoat_dong=1', (b['nguoi_gui'],)))
    if not u:  # hẹn giờ xong thì nghỉ việc: không giao thay
        return 0, 0
    v, duoc = json.loads(b['viec']), _giao_duoc(u)
    han = (dt.date.fromisoformat(N.nay()) + dt.timedelta(days=v['so_ngay'])).isoformat()
    so, ha, ai = 0, 0, [i for i in ai if i in duoc]
    cho = viec_phan_hoi.han_san(ai)  # tính một lượt, trước khi giữ khóa ghi
    for i in ai:
        with ghi() as d:
            uu = v['uu'] and not giao_viec._da_du(d, i, han)
            ha += bool(v['uu'] and not uu)
            id_ = chen(d, 'giao_viec', {'ten': b['tieu'], 'xong_khi': v['xong_khi'], 'han': han, 'uu': int(uu), 'duyet': v['duyet'], 'giao': u['id'], 'ai': i, 'tt': giao_viec.CHO, 'tao': bay_gio()})
            giao_viec._buoc(d, id_, u['id'], 'giao', ' '.join(t for t in (b['nd'], b['link']) if t))
            viec_phan_hoi.them(d, 'phieu', id_, [i], u['id'], cho)
        thong_bao.bao('viec_moi', [i], f'Bạn có việc mới, hạn {giao_viec._ngay(han)}', b['tieu'] + (f"\n{b['nd']}" if b['nd'] else ''), f'muc-tieu?tab=toi&viec={id_}', 'Xem việc', u['ten'], khoa=f'viec-moi:{id_}', ban_tin=b['id'], muc=b.get('muc') or '')
        so += 1
    return so, ha


def _hen_lan_sau(b):
    """Tin lặp: gửi xong lần này thì hẹn sẵn lần kế, cùng giờ. Lặp mỗi ngày thì bỏ Chủ nhật."""
    moc = dt.datetime.fromisoformat(b['hen'] or bay_gio()[:16])
    while moc <= dt.datetime.now() or b['lap'] == 'ngay' and moc.weekday() == 6:
        moc += dt.timedelta(days=LAP[b['lap']])
    with ghi() as d:
        chen(d, 'tb_ban_tin', {k: b[k] for k in ('nguoi_gui', 'pham_vi', 'chon', 'cho', 'tieu', 'nd', 'link', 'xac_nhan', 'kieu', 'muc', 'lap', 'viec')} | {'tao': bay_gio(), 'hen': moc.isoformat(timespec='minutes')})


# ---------- Soạn, gửi ----------
def _link(v):
    v = chuoi(v, 500)
    if v and not re.fullmatch(r'(https?://[^\s<>"]+|/(?!/)[^\s<>"\\]*)', v):
        raise Loi('Link phải bắt đầu bằng https://')
    return v


def _hen(v):
    v = str(v or '')
    if v:
        try:
            m = dt.datetime.strptime(v, '%Y-%m-%dT%H:%M')
        except ValueError:
            raise Loi('Giờ hẹn chưa đúng') from None
        if not dt.datetime.now() < m < dt.datetime.now() + dt.timedelta(days=365):
            raise Loi('Giờ hẹn phải sau lúc này và trong một năm tới')
    return v


def _doc_viec(b, hen):
    """Phần riêng khi giao việc. Hạn lưu thành số ngày sau lúc gửi, để tin lặp lần nào cũng có hạn đúng."""
    han, dau = N.ngay(b.get('han'), 'Hạn'), hen[:10] or N.nay()
    so = (dt.date.fromisoformat(han) - dt.date.fromisoformat(dau)).days
    if not 0 <= so <= 366:
        raise Loi('Hạn phải từ ngày gửi tới một năm sau')
    xk = chuoi(b.get('xong_khi'), 200)
    if len(xk) < 3:
        raise Loi('Ghi thế nào là xong, để hai bên hiểu giống nhau')
    return {'so_ngay': so, 'xong_khi': xk, 'uu': b.get('uu') is True, 'duyet': int(b.get('duyet') is not False)}


@route('GET', '/tt/api/gui-tb', vai=GUI)
def xem_gui(x):
    moi, t = thong_bao.trang(x.q)
    dk, ts = ('', ()) if x.la('chu') else ('AND b.nguoi_gui=?', (x.user['id'],))
    tong = x.db.execute(f'SELECT COUNT(*) FROM tb_ban_tin b WHERE bo=0 {dk}', ts).fetchone()[0]
    con = 'i.id IS NOT NULL AND v.bo IS NOT 1'  # việc đã hủy không đếm, như bảng theo dõi
    ds = rows(x.db.execute(f"""SELECT b.id,b.tieu,b.cho,b.hen,b.gui_luc,b.nhac_luc,b.xac_nhan,b.kieu,b.muc,b.lap,t.ten nguoi_gui,COALESCE(SUM({con}),0) tong,COALESCE(SUM({con} AND (i.nhan<>'' OR i.xem<>'' OR i.doc<>'')),0) da_nhan,
        COALESCE(SUM({con} AND (i.xem<>'' OR i.doc<>'')),0) da_xem,COALESCE(SUM({con} AND i.doc<>''),0) da_doc,COALESCE(SUM(v.tt=3 AND v.bo=0),0) xong,COALESCE(SUM(v.tt<2 AND v.bo=0 AND v.han<?),0) tre
        FROM (SELECT * FROM tb_ban_tin b WHERE b.bo=0 {dk} ORDER BY b.gui_luc<>'',CASE WHEN b.gui_luc='' THEN b.hen END,b.id DESC LIMIT ? OFFSET ?) b LEFT JOIN tai_khoan t ON t.id=b.nguoi_gui
        LEFT JOIN tb_tin i ON i.ban_tin_id=b.id LEFT JOIN giao_viec v ON b.kieu='viec' AND v.id=CAST(SUBSTR(i.khoa,10) AS INTEGER)
        GROUP BY b.id ORDER BY b.gui_luc<>'',CASE WHEN b.gui_luc='' THEN b.hen END,b.id DESC""", (N.nay(), *ts, moi, (t - 1) * moi)))
    n, duoc = _noi_nhan(), _giao_duoc(x.user)
    mau = rows(x.db.execute('SELECT id,ten,nd FROM tb_mau WHERE tai_khoan_id=? ORDER BY ten', (x.user['id'],)))
    return {'ds': ds, 'tong': tong, 'toi': x.user['id'], 'chon': {k: n[k] for k in ('du-an', 'phong', 'nguoi')}, 'cong_ty': len([i for i in n['cong-ty'] if i != x.user['id']]), 'gio': bay_gio()[:16],
            'giao': sorted(duoc), 'mau': [{'id': m['id'], 'ten': m['ten'], **json.loads(m['nd'])} for m in mau]}


@route('POST', '/tt/api/gui-tb', vai=GUI)
def gui(x):
    """{kieu: tin | viec, pham_vi, chon: [...], tieu, nd, link, muc: gap | lam | biet, xac_nhan, hen: '' hoặc 'YYYY-MM-DDTHH:MM', lap: '' | ngay | tuan, thu: true = chỉ gửi cho mình;
    riêng việc: han, xong_khi, uu, duyet}. Trả {nguoi, ha: số người đã đủ việc ưu tiên nên nhận ở mức bình thường, bo: số người không thuộc quyền giao}."""
    b, u = x.body, x.user
    kieu, pv, chon, muc, lap = b.get('kieu') or 'tin', b.get('pham_vi'), b.get('chon') or [], b.get('muc') or '', b.get('lap') or ''
    tieu, nd, link, xn = chuoi(b.get('tieu'), 120), chuoi(b.get('nd'), 1000), _link(b.get('link')), b.get('xac_nhan') is True
    if kieu not in ('tin', 'viec') or muc not in ('', *thong_bao.MUC) or lap not in ('', *LAP):
        raise Loi('Yêu cầu chưa đúng')
    if len(tieu) < 3:
        raise Loi('Nhập tiêu đề thông báo' if kieu == 'tin' else 'Ghi việc cần làm')
    if b.get('thu') is True:
        thong_bao.bao('cong_ty', [u['id']], tieu, nd, link, 'Mở link' if link else '', 'Gửi thử', xac_nhan=xn, muc=muc, khoa=f'thu:{bay_gio()}')
        return {'nguoi': 1}
    if not isinstance(pv, str) or pv not in PHAM_VI or not isinstance(chon, list) or len(chon) > 500 or any(not isinstance(i, (str, int)) for i in chon):
        raise Loi('Chọn nơi nhận')
    hen = _hen(b.get('hen'))
    viec = _doc_viec(b, hen) if kieu == 'viec' else {}
    ai, cho = _nguoi_nhan(pv, chon, u['id'])
    if not ai:
        raise Loi('Chưa có ai ở nơi nhận này' if chon or pv == 'cong-ty' else 'Chọn ít nhất một nơi nhận')
    tong = len(ai)
    if kieu == 'viec':
        ai = [i for i in ai if i in _giao_duoc(u)]
        if not ai:
            raise Loi('Bạn chỉ giao được cho người mình quản lý trực tiếp hoặc gián tiếp', 403)
    o = dict(nguoi_gui=u['id'], pham_vi=pv, chon=json.dumps(chon, ensure_ascii=False), cho=cho, tieu=tieu, nd=nd, link=link, xac_nhan=int(xn and kieu == 'tin'), tao=bay_gio(), hen=hen, kieu=kieu, muc=muc, lap=lap, viec=json.dumps(viec, ensure_ascii=False) if viec else '')
    # Bấm đúp: cùng người, cùng nội dung trong một phút thì coi là một
    with ghi() as d:
        if d.execute('SELECT 1 FROM tb_ban_tin WHERE nguoi_gui=? AND tieu=? AND nd=? AND chon=? AND pham_vi=? AND kieu=? AND bo=0 AND tao>?',
                     (o['nguoi_gui'], tieu, nd, o['chon'], pv, kieu, (dt.datetime.now() - dt.timedelta(seconds=60)).isoformat(timespec='seconds'))).fetchone():
            raise Loi('Bạn vừa giao đúng việc này' if kieu == 'viec' else 'Bạn vừa gửi đúng thông báo này', 409)
        o['id'] = chen(d, 'tb_ban_tin', o)
    ha = 0 if hen else phat(o)[1]
    viec_ = 'Giao việc' if kieu == 'viec' else 'Gửi thông báo'
    nhat_ky(u['id'], f'Hẹn {viec_[0].lower()}{viec_[1:]}' if hen else viec_, f"{tieu}. {cho}, {len(ai)} người" + (f", lúc {hen[11:]} {hen[8:10]}/{hen[5:7]}" if hen else '') + (', lặp mỗi ' + ('ngày' if lap == 'ngay' else 'tuần') if lap else ''))
    return {'nguoi': len(ai)} | ({'ha': ha, 'bo': tong - len(ai)} if kieu == 'viec' else {})


def ban_tin(x):
    b = one(x.db.execute('SELECT * FROM tb_ban_tin WHERE id=? AND bo=0', (so_nguyen(x.body.get('id') or x.q.get('id'), 'Thông báo'),)))
    if not b or not x.la('chu') and b['nguoi_gui'] != x.user['id']:
        raise Loi('Không tìm thấy thông báo này', 404)
    return b


@route('POST', '/tt/api/gui-tb/huy', vai=GUI)
def huy(x):
    b = ban_tin(x)
    if not x.db.execute("UPDATE tb_ban_tin SET bo=1 WHERE id=? AND gui_luc=''", (b['id'],)).rowcount:
        raise Loi('Thông báo này đã gửi rồi', 409)
    nhat_ky(x.user['id'], 'Hủy thông báo hẹn giờ', b['tieu'])


# ---------- Mẫu dùng lại ----------
@route('POST', '/tt/api/gui-tb/mau', vai=GUI)
def luu_mau(x):
    """{ten, kieu, tieu, nd, link, muc, xac_nhan, xong_khi, so_ngay} lưu mẫu của riêng mình, cùng tên thì thay; {id, xoa: true} để xóa."""
    b, uid = x.body, x.user['id']
    if b.get('xoa') is True:
        x.db.execute('DELETE FROM tb_mau WHERE id=? AND tai_khoan_id=?', (so_nguyen(b.get('id'), 'Mẫu'), uid))
        return
    ten, sn = chuoi(b.get('ten'), 60), b.get('so_ngay')
    if len(ten) < 2:
        raise Loi('Đặt tên cho mẫu')
    nd = {'kieu': 'viec' if b.get('kieu') == 'viec' else 'tin', 'tieu': chuoi(b.get('tieu'), 120), 'nd': chuoi(b.get('nd'), 1000), 'link': _link(b.get('link')), 'muc': b['muc'] if b.get('muc') in ('gap', 'lam', 'biet') else 'lam',
          'xac_nhan': b.get('xac_nhan') is True, 'xong_khi': chuoi(b.get('xong_khi'), 200), 'so_ngay': sn if type(sn) is int and 0 <= sn <= 366 else 3}
    with ghi() as d:
        if d.execute('SELECT COUNT(*) FROM tb_mau WHERE tai_khoan_id=? AND ten<>?', (uid, ten)).fetchone()[0] >= MAU_TOI_DA:
            raise Loi(f'Tối đa {MAU_TOI_DA} mẫu, xóa bớt mẫu cũ')
        d.execute('INSERT INTO tb_mau(tai_khoan_id,ten,nd) VALUES(?,?,?) ON CONFLICT(tai_khoan_id,ten) DO UPDATE SET nd=excluded.nd', (uid, ten, json.dumps(nd, ensure_ascii=False)))


# ---------- Vòng nền ----------
def hen_gio():
    for b in rows(nen.db().execute("""SELECT b.*,COALESCE(t.hoat_dong,0) con_lam,COALESCE(t.ten,'') ten_gui FROM tb_ban_tin b LEFT JOIN tai_khoan t ON t.id=b.nguoi_gui
            WHERE b.gui_luc='' AND b.bo=0 AND b.hen<=?""", (bay_gio()[:16],))):
        _dung_lap(b) if b['lap'] and not b['con_lam'] else phat(b)


def _dung_lap(b):
    """Người hẹn tin lặp đã nghỉ: dừng hẳn, báo Chủ hệ thống một lần để ai còn cần thì hẹn lại bằng tên mình."""
    if nen.db().execute("UPDATE tb_ban_tin SET bo=1 WHERE id=? AND gui_luc='' AND bo=0", (b['id'],)).rowcount:
        nhat_ky(None, 'Dừng thông báo lặp', f"{b['tieu']}. {b['ten_gui']} không còn dùng CRM")
        thong_bao.bao('cong_ty', thong_bao.vai('chu'), 'Đã dừng một tin lặp vì người hẹn đã nghỉ', f"{b['tieu']}\n{b['ten_gui']} đã hẹn, lặp mỗi {'ngày' if b['lap'] == 'ngay' else 'tuần'}. Còn cần thì hẹn lại.", 'gui-tb', 'Mở Gửi thông báo', 'Hệ thống', khoa=f"lap-dung:{b['id']}")
