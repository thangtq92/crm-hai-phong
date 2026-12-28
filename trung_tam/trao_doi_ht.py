"""Chat nội bộ: đưa tin hệ thống của dự án vào nhóm chat. Trưởng nhóm chọn; chỉ chọn được loại tin mà chính người đó đang được nhận, vì cả nhóm sẽ cùng thấy.
Chỉ số lượng và nơi mở, không có tên, số điện thoại khách."""
import datetime as dt
import json
import logging

from . import nen
from . import trao_doi as T
from .nen import Loi, bay_gio, ghi, one, route, rows, so_nguyen

NGHI = 60  # phút: cùng một loại, báo lại cách nhau ít nhất chừng này
# loại: (tên trên màn chọn, câu gửi vào nhóm)
LOAI = {
    'chua_nhan': ('Khách mới chưa có ai nhận', '{n} khách mới chưa có ai nhận'),
    'don_vuong': ('Đơn giao lỗi, đang hoàn', '{n} đơn giao chưa được hoặc đang hoàn về'),
    'khong_sang': ('Đơn chưa sang được POS Cake', '{n} đơn chưa sang được POS Cake'),
    'pos_dung': ('POS Cake ngừng đồng bộ', ''),
    'pos_lech': ('Đơn lệch với POS Cake để lâu', '{n} đơn lệch với POS Cake chưa xử lý xong'),
    'loi_lo': ('Nhiều khách cùng báo một lỗi', 'Có {n} sản phẩm nhiều khách cùng báo một lỗi'),
    'camp': ('Camp cần xử lý', ''),
    'khoa_fb': ('Khóa Facebook hỏng', ''),
    'tom_tat': ('Tóm tắt buổi sáng, có doanh số', ''),
}


def chon_duoc(u):
    """[{ma, ten, loai: [[mã, tên]]}]: loại tin người này được đưa vào nhóm mình làm trưởng."""
    kq, het = [], u['vai_he_thong'] in ('chu', 'lanh_dao')
    for r in rows(nen.db().execute("""SELECT d.ma,d.ten,b.nhan,v.nguoi_id FROM du_an d JOIN tb_du_an b ON b.ma=d.ma LEFT JOIN thanh_vien v ON v.du_an_id=d.id AND v.tai_khoan_id=? AND v.mo=1 AND v.nguoi_id IS NOT NULL
            WHERE d.bat=1 ORDER BY d.thu_tu,d.id""", (u['id'],))):
        nhan = json.loads(r['nhan'] or '{}')
        l = [[k, v[0]] for k, v in LOAI.items() if k in nhan and (het or r['nguoi_id'] in nhan[k])]
        if l:
            kq.append({'ma': r['ma'], 'ten': r['ten'], 'loai': l})
    return kq


@route('POST', '/tt/api/tc/nhom/tin-ht')
def dat(x):
    """{id, ds: [[mã dự án, loại]]}: thay cả danh sách. Loại người khác đã bật mà mình không có quyền thì giữ hoặc bỏ được, không bật mới được."""
    p, v = T.trong_phong(x.user['id'], so_nguyen(x.body.get('id'), 'Nhóm')), x.body.get('ds')
    if p['kieu'] != 'nhom' or not p['truong']:
        raise Loi('Chỉ trưởng nhóm chọn được tin hệ thống cho nhóm', 403)
    if not isinstance(v, list) or len(v) > 100 or any(not isinstance(i, list) or len(i) != 2 or not all(isinstance(k, str) for k in i) for i in v):
        raise Loi('Danh sách tin chưa đúng')
    moi, cu = {tuple(i) for i in v}, {(r[0], r[1]) for r in x.db.execute('SELECT ma,loai FROM tc_ht WHERE phong_id=?', (p['id'],))}
    if p['da'] and any(i[0] != p['da'] for i in moi):
        raise Loi('Nhóm của dự án chỉ nhận tin hệ thống của chính dự án đó')
    if moi - cu - {(d['ma'], k[0]) for d in chon_duoc(x.user) for k in d['loai']}:
        raise Loi('Bạn chỉ đưa vào nhóm được loại tin mà chính bạn đang được nhận', 403)
    with ghi() as d:
        d.executemany('DELETE FROM tc_ht WHERE phong_id=? AND ma=? AND loai=?', [(p['id'], *i) for i in cu - moi])
        d.executemany('INSERT INTO tc_ht(phong_id,ma,loai,boi) VALUES(?,?,?,?)', [(p['id'], *i, x.user['id']) for i in moi - cu])
        d.execute('UPDATE tc_phong SET stt=? WHERE id=?', (T.stt(d), p['id']))
        if moi != cu:
            T.ghi_tin(d, p['id'], x.user['id'], f"đã {'chọn ' + str(len(moi)) + ' loại' if moi else 'tắt'} tin hệ thống cho nhóm", 'dong')
    T.danh_thuc(T.nguoi_trong(p['id']))
    return {'phong': T.xep_phong(x.user['id'], [p['id']])[0]}


def _con_quyen(r, ma, ten):
    """Người đã bật loại tin này còn dùng CRM, còn trong nhóm và còn được nhận nó không. Không thì tắt và báo cho nhóm."""
    u = one(nen.db().execute("SELECT k.id,k.vai_he_thong FROM tai_khoan k JOIN tc_tv v ON v.tk_id=k.id AND v.phong_id=? AND v.ra='' WHERE k.id=? AND k.hoat_dong=1", (r['phong_id'], r['boi'])))
    if u and any(d['ma'] == ma and r['loai'] == k[0] for d in chon_duoc(u) for k in d['loai']):
        return True
    with ghi() as d:
        d.execute('DELETE FROM tc_ht WHERE phong_id=? AND ma=? AND loai=?', (r['phong_id'], ma, r['loai']))
        d.execute('UPDATE tc_phong SET stt=? WHERE id=?', (T.stt(d), r['phong_id']))
        T.ghi_tin(d, r['phong_id'], None, f"Đã ngừng đưa tin “{LOAI[r['loai']][0]}” vào nhóm, vì người bật không còn được xem. Trưởng nhóm có quyền xem bật lại được.", 'ht', chuyen=json.dumps({'noi': ten}, ensure_ascii=False))
    T.danh_thuc(T.nguoi_trong(r['phong_id']))
    return False


def _gui(pid, tieu, nd, duong, nut, ten, truoc=None):
    """truoc(d): việc ghi cùng lúc với tin, trả False thì thôi không gửi."""
    with ghi() as d:
        if truoc and not truoc(d):
            return
        T.ghi_tin(d, pid, None, tieu + ('\n' + nd if nd else ''), 'ht', chuyen=json.dumps({'duong': duong, 'nut': nut, 'noi': ten}, ensure_ascii=False))
    T.danh_thuc(T.nguoi_trong(pid))


def du_an(ma, ten, kq):
    """Gọi mỗi phút sau khi dự án trả lời (tin_du_an.nhan). Chỉ gửi khi có việc mới so với lần trước."""
    try:
        can = rows(nen.db().execute('SELECT h.phong_id,h.loai,h.ids,h.luc,h.boi FROM tc_ht h JOIN tc_phong p ON p.id=h.phong_id AND p.an=0 WHERE h.ma=?', (ma,)))
        if not can:
            return
        gom = {}
        for t in kq['tin']:
            g = gom.setdefault(t['loai'], {'ids': set(), 't': {}})
            g['ids'] |= {f"{t['khoa']}:{i}" for i in t['ids']}
            if len(t['ids']) > len(g['t'].get(t['khoa'], {'ids': ()})['ids']):  # cùng một việc có bản cho sale, bản cho quản lý: lấy bản đủ nhất
                g['t'][t['khoa']] = t
        han = (dt.datetime.now() - dt.timedelta(minutes=NGHI)).isoformat(timespec='seconds')
        for r in can:
            g, da = gom.get(r['loai']), set(json.loads(r['ids']))
            ids = g['ids'] if g else set()
            moi = bool(ids - da) and r['luc'] <= han
            if g is None and kq.get('hong') or not moi and ids >= da:
                continue
            if moi and not _con_quyen(r, ma, ten):
                continue
            nen.db().execute('UPDATE tc_ht SET ids=?,luc=? WHERE phong_id=? AND ma=? AND loai=?', (json.dumps(sorted(ids if moi else ids & da)), bay_gio() if moi else r['luc'], r['phong_id'], ma, r['loai']))
            if moi:
                ds_, cau = list(g['t'].values()), LOAI[r['loai']][1]
                t = ds_[0]
                d_ = str(t.get('duong') or '')
                _gui(r['phong_id'], cau.replace('{n}', str(len(ids))) if cau else t['tieu'], '' if cau else '\n'.join([t['nd'], *(i['tieu'] for i in ds_[1:])]), f'/{ma}/{d_}' if d_.startswith('#') else '', t['nut'], ten)
    except Exception:  # noqa: BLE001 - chat hỏng thì chuông vẫn chạy
        logging.exception('Không đưa được tin dự án vào nhóm chat')


def tom_tat(ma, ten, tieu, nd, duong):
    try:
        for r in rows(nen.db().execute("SELECT h.phong_id,h.loai,h.boi FROM tc_ht h JOIN tc_phong p ON p.id=h.phong_id AND p.an=0 WHERE h.ma=? AND h.loai='tom_tat'", (ma,))):
            if _con_quyen(r, ma, ten):
                nay = nen.hom_nay()  # nhớ ngày đã gửi, để mở lại máy chủ trong buổi sáng không gửi lần nữa
                _gui(r['phong_id'], tieu, nd, duong, 'Xem số', ten, lambda d, r=r: d.execute("UPDATE tc_ht SET luc=? WHERE phong_id=? AND ma=? AND loai='tom_tat' AND luc<>?", (nay, r['phong_id'], ma, nay)).rowcount)
    except Exception:  # noqa: BLE001
        logging.exception('Không đưa được tóm tắt vào nhóm chat')
