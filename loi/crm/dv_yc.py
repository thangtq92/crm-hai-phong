"""Yêu cầu của khách ở dự án Dịch vụ: ghi lại, trả lời, nhận hay từ chối, sinh hạng mục. Câu đọc ở dv_yc_doc.py, API ở api_dv_yc.py. Cổng đối tác gọi tu_khach, khach_bo_sung.

0 mới -> 2 đã nhận -> 4 xong. Từ 0 hỏi thêm thì sang 1, khách bổ sung thì về 0. Từ chối (3) phải có lý do. Trạng thái chỉ đổi qua buoc(), không có gì tự nhận.
Nhận là bước duy nhất sinh việc: phải nói rõ trong hay ngoài phạm vi. Ngoài phạm vi thì cần điều khoản của phụ lục đang hiệu lực, hoặc người có quyền duyệt xác nhận làm thêm không tính phí.
Ngày khách mong (mong) và ngày mình hẹn (hen) là hai ngày riêng, không ghi đè nhau. Yêu cầu khách tự gửi (boi trống) thì lời khách giữ nguyên, chỉ được nối thêm."""
from . import core, dich_vu as dv, dv_hd_ky, dv_ht as H, dv_mkt as M, dv_quan_ly
from .core import Loi, bay_gio, chuoi, cong_ngay, doc_int, doc_ngay, hom_nay, ngay_vn, nhat_ky, one, rows

core.CHI_MUC += """
CREATE INDEX IF NOT EXISTS dvh_yc ON dv_hm(yc_id) WHERE yc_id IS NOT NULL;
"""
MOI, HOI, NHAN, TU_CHOI, XONG = range(5)
TT = ['Mới, chờ trả lời', 'Chờ khách bổ sung', 'Đã nhận', 'Từ chối', 'Xong']
PHAM_VI = {'trong': 'Trong phạm vi', 'ngoai': 'Ngoài phạm vi'}
GAP = 2
TRA_LOI = 1  # số ngày làm việc phải trả lời khách, kể từ lúc nhận yêu cầu hoặc nhận phần bổ sung
CHO_TOI_DA = 30  # một người phía khách có tối đa ngần này yêu cầu chưa được trả lời, để cổng đối tác không bị gửi dồn
LUI_TOI_DA = 20  # số việc được lùi trong một lần nhận yêu cầu gấp
CHO_BO_SUNG = 3  # khách chưa bổ sung sau ngần này ngày làm việc thì nhắc mình hỏi lại, không tự khép yêu cầu
# bước: các trạng thái được bấm
BUOC = {'nhan': (MOI, HOI), 'hoi': (MOI,), 'bo_sung': (HOI,), 'tu_choi': (MOI, HOI), 'xong': (NHAN,), 'doi_hen': (NHAN,), 'mo_lai': (TU_CHOI, XONG)}
CAN_CHU = {'hoi': 'Ghi rõ cần khách bổ sung gì', 'bo_sung': 'Ghi lại phần khách bổ sung', 'tu_choi': 'Ghi lý do từ chối để trả lời khách', 'mo_lai': 'Ghi lý do mở lại', 'doi_hen': 'Ghi lý do đổi ngày hẹn để báo khách'}


# ---------- Ai thấy, ai làm được gì ----------
def pham_vi(x):
    """(điều kiện SQL, tham số). Không xem cả dự án thì chỉ thấy yêu cầu mình xử lý, mình ghi, hoặc sinh ra việc mình làm."""
    if x.co('xem_het'):
        return 'y.bo=0', []
    return """y.bo=0 AND (y.xl_id=? OR y.boi=? OR y.id IN(SELECT yc_id FROM dv_hm WHERE bo=0 AND lam_id=? AND yc_id IS NOT NULL)
        OR y.hm_id IN(SELECT id FROM dv_hm WHERE bo=0 AND lam_id=?))""", [x.user['id']] * 4


def lay(x, id_):
    dk, a = pham_vi(x)
    y = one(x.db.execute(f'SELECT y.* FROM dv_yc y WHERE y.id=? AND {dk}', (doc_int(id_, 'Mã'), *a)))
    if not y:
        raise Loi('Không có yêu cầu này, hoặc bạn không được xem', 404)
    return y


def duoc(x, y):
    """Các nút người này bấm được lúc này. Màn và máy chủ cùng đọc từ đây."""
    if not x.co('ghi'):
        return []
    ql, minh = x.co('hm_giao'), x.user['id']
    ds = [v for v, tu in BUOC.items() if ql and y['tt'] in tu]
    if not ql:  # người được giao xử lý thì hỏi thêm, ghi phần bổ sung; nhận hay từ chối là việc của người lập kế hoạch
        ds += [v for v in ('hoi', 'bo_sung') if y['xl_id'] == minh and y['tt'] in BUOC[v]]
    if y['tt'] < TU_CHOI and ql or y['tt'] < NHAN and y['boi'] == minh:
        ds.append('sua')
    return ds + ['bo'] * ql


# ---------- Ghi ----------
def _noi_dung(b, cu=None):
    d = dict(ten=chuoi(b.get('ten'), 160), nd=chuoi(b.get('nd'), 12000 if cu else 4000), link=dv.doc_link(b.get('link')), nhom=chuoi(b.get('nhom'), 40), mong=doc_ngay(b.get('mong'), 'Ngày khách mong', False), uu=doc_int(b.get('uu') or 0, 'Mức gấp', 0, 2))
    if not d['ten']:
        raise Loi('Ghi ngắn gọn cần làm gì')
    if d['mong'] and d['mong'] < hom_nay() and not (cu and cu['mong'] == d['mong']):
        raise Loi('Ngày khách mong phải từ hôm nay')
    return d


def _han_tra():
    return dict(tra_han=H.lam_viec(hom_nay(), TRA_LOI), tra_luc='')


def luu(x, b):
    """Ghi hộ khách một yêu cầu, hoặc sửa. Người ghi không tự nhận: vẫn phải có người trả lời."""
    db, uid, ql = x.db, x.user['id'], x.co('hm_giao')
    cu = lay(x, b['id']) if b.get('id') else None
    if cu and 'sua' not in duoc(x, cu):
        raise Loi('Yêu cầu đã khép lại, hoặc bạn không được sửa', 403)
    M.khop_ban(cu, b, 'Yêu cầu này')
    if cu and cu['boi'] is None:  # khách tự gửi: không ai được đổi lời khách
        b = b | {k: cu[k] for k in ('ten', 'nd', 'link', 'mong', 'dt_id')}
    d = _noi_dung(b, cu) | dict(dt_id=H.doc_dt(db, b.get('dt_id'), 'Người gửi yêu cầu', cu and cu['dt_id']))
    d['xl_id'] = M.doc_nguoi(db, b.get('xl_id'), 'Người xử lý', cu and cu['xl_id']) if ql else cu and cu['xl_id']
    if not cu:
        i = M.ghi(db, 'yc', None, d | _han_tra(), uid)
        M.nk(db, 'yc', i, uid, 'Ghi yêu cầu của khách')
        nhat_ky(db, uid, 'Ghi yêu cầu của khách', d['ten'])
        return i
    doi = [t for k, t in (('ten', 'tên'), ('nd', 'nội dung'), ('link', 'link'), ('nhom', 'loại việc'), ('mong', 'ngày khách mong'), ('uu', 'mức gấp'), ('dt_id', 'người gửi'), ('xl_id', 'người xử lý')) if d[k] != cu[k]]
    if doi:
        M.ghi(db, 'yc', cu, d, uid)
        M.nk(db, 'yc', cu['id'], uid, 'Sửa', ', '.join(doi))
    return cu['id']


def dk_hieu_luc(db):
    """Điều khoản phạm vi mình phải làm, đang hiệu lực (luật ở dv_hd_ky.nap) và chưa qua ngày hết hợp đồng. loai='pl': thuộc phụ lục."""
    nay = hom_nay()
    return [dict(id=d['id'], so=d['so'], ten=d['ten'], loai=d['hd_loai'], hd=d['hd_so'] or d['hd_ten'], chu_ky=d['chu_ky'], sl=d['sl'], don_vi=d['don_vi'])
            for d in dv_hd_ky.nap(db)[0] if d['hl'] and d['nhom'] == 'pham_vi' and d['ben'] != 'khach' and (not d['kt'] or d['kt'] >= nay)]


def _pham_vi_nhan(x, b):
    """(phạm vi, điều khoản, câu ghi lịch sử). Chặn việc ngoài hợp đồng lọt vào kế hoạch mà không ai quyết."""
    pv, dk, co = b.get('pham_vi'), doc_int(b.get('dk_id'), 'Điều khoản') or None, {}
    if not isinstance(pv, str) or pv not in PHAM_VI:
        raise Loi('Chọn yêu cầu này trong hay ngoài phạm vi hợp đồng')
    if dk:
        co = next((d for d in dk_hieu_luc(x.db) if d['id'] == dk), None)
        if not co:
            raise Loi('Điều khoản này không còn hiệu lực, hoặc không phải điều khoản về phạm vi công việc')
        if pv == 'ngoai' and co['loai'] != 'pl':
            raise Loi('Ngoài phạm vi thì phải gắn điều khoản của một phụ lục đang hiệu lực')
    if pv == 'trong' or dk:
        return pv, dk, PHAM_VI[pv] + (', theo ' + ' '.join(t for t in (co['so'], co['ten']) if t) if dk else ', chưa gắn điều khoản')
    if b.get('lam_them') is not True:
        raise Loi('Ngoài phạm vi: gắn điều khoản của phụ lục đang hiệu lực, hoặc nhờ người có quyền duyệt xác nhận làm thêm, không tính phí')
    if not x.co('hm_duyet'):
        raise Loi('Chỉ người có quyền duyệt mới xác nhận được làm thêm, không tính phí', 403)
    ly_do = chuoi(b.get('ly_do'), 500)
    if len(ly_do) < 5:
        raise Loi('Ghi rõ vì sao làm thêm mà không tính phí')
    return pv, None, f'Làm thêm, không tính phí: {ly_do}'


def _lui(x, y, b):
    """Nhận việc gấp thì việc khác phải nhường chỗ: chọn việc nào lùi mấy ngày, hoặc xác nhận không ảnh hưởng. Trả câu ghi lịch sử."""
    ids = b.get('lui_ids') or []
    if not ids:
        if y['uu'] == GAP and b.get('khong_anh_huong') is not True:
            raise Loi('Yêu cầu gấp: chọn việc nào lùi lại, hoặc xác nhận không ảnh hưởng việc nào')
        return 'Không ảnh hưởng việc khác' if y['uu'] == GAP else ''
    if not isinstance(ids, list) or len(ids) > LUI_TOI_DA:
        raise Loi(f'Chọn tối đa {LUI_TOI_DA} việc để lùi')
    n, ids, (dk, a) = doc_int(b.get('lui_ngay'), 'Số ngày lùi', 1, 60), list(dict.fromkeys(doc_int(i, 'Mã hạng mục') for i in ids)), dv.pham_vi(x)
    ds = rows(x.db.execute(f"SELECT h.id,h.ten FROM dv_hm h WHERE {dk} AND h.tt<2 AND h.ben='hp' AND h.han<>'' AND h.id IN({','.join('?' * len(ids))}) ORDER BY h.han,h.id", (*a, *ids)))
    if len(ds) != len(ids) or doc_int(b.get('hm_id'), 'Mã hạng mục') in ids:
        raise Loi('Có việc đã xong, chưa có hạn hoặc chính là việc của yêu cầu này. Chọn lại việc để lùi')
    dv_quan_ly.loat(x.db, x.user, {'ids': ids, 'lui': n})
    for h in ds:
        dv.ghi_buoc(x.db, h['id'], x.user['id'], f'Lùi {n} ngày để nhường yêu cầu gấp', y['ten'])
    return f"Lùi {n} ngày: {', '.join(h['ten'] for h in ds)}"[:900]


def _hang_muc(x, y, b, dk, hen):
    """Hạng mục thực hiện yêu cầu: gắn cái đang có, hoặc tạo mới. Hạn làm xong không được muộn hơn ngày đã hẹn với khách."""
    db, m = x.db, b.get('hm') or {}
    if b.get('hm_id'):
        h = dv.lay(db, b['hm_id'], *dv.pham_vi(x))
        if h['tt'] == dv.XONG:
            raise Loi('Hạng mục này đã xong. Chọn hạng mục đang mở, hoặc tạo hạng mục mới')
        if h['han'] > hen:
            raise Loi(f"Hạng mục đang có hạn {ngay_vn(h['han'])}, sau ngày hẹn với khách. Đổi ngày hẹn, hoặc đổi hạn của hạng mục trước")
        if dk and not h['dk_id']:
            dv.luu(db, x.user, h | dict(khach_duyet=bool(h['khach_duyet']), updated=None, dk_id=dk))
        i = h['id']
    else:
        if not isinstance(m, dict):
            raise Loi('Phần hạng mục chưa đúng')
        han = doc_ngay(m.get('han'), 'Hạn làm xong', False) or hen
        if han > hen:
            raise Loi('Hạn làm xong phải trước hoặc đúng ngày hẹn với khách')
        d = dict(ten=chuoi(m.get('ten'), 160) or y['ten'], nhom=y['nhom'], mo_ta='\n\n'.join(t for t in (y['nd'][:3400], y['link'] and 'Link khách gửi: ' + y['link']) if t), gd_id=m.get('gd_id'), lam_id=m.get('lam_id'), duyet_id=m.get('duyet_id'),
                 han=han, xong_khi=m.get('xong_khi'), khach_duyet=m.get('khach_duyet') is not False, uu=y['uu'], dk_id=dk)
        if m.get('chia') is True:  # khách theo dõi được ở cổng; người gửi mà duyệt được thì đứng tên duyệt luôn
            r = one(db.execute('SELECT vai FROM dv_dt WHERE id=? AND bo=0', (y['dt_id'],)))
            d |= dict(chia=1, **({'dt_duyet': y['dt_id']} if r and H.VAI[r['vai']][2] else {}))
        i = dv.luu(db, x.user, d)
    db.execute('UPDATE dv_hm SET yc_id=? WHERE id=? AND yc_id IS NULL', (y['id'], i))
    return i


def viec_cua(db, ds):
    """{mã yêu cầu: [hạng mục còn dùng]}. Một hạng mục có thể phục vụ nhiều yêu cầu nên đọc cả hm_id của từng yêu cầu."""
    kq, tay = {y['id']: [] for y in ds}, {}
    for y in ds:
        if y['hm_id']:
            tay.setdefault(y['hm_id'], []).append(y['id'])
    if kq:
        for h in rows(db.execute(f"SELECT id,yc_id,ten,lam_id,lam_ngoai,ben,han,tt FROM dv_hm WHERE bo=0 AND (yc_id IN({','.join('?' * len(kq))}) OR id IN({','.join('?' * len(tay))})) ORDER BY id", (*kq, *tay))):
            for i in dict.fromkeys([*tay.get(h['id'], []), h['yc_id']]):
                if i in kq:
                    kq[i].append(h)
    return kq


def buoc(x, b):
    """{id, viec, ...}: nơi duy nhất đổi trạng thái. Trả {tt, hm_id}."""
    db, uid, y, viec = x.db, x.user['id'], lay(x, b.get('id')), b.get('viec')
    if not isinstance(viec, str) or viec not in BUOC:
        raise Loi('Thao tác không hợp lệ')
    if y['tt'] not in BUOC[viec]:
        raise Loi(f'Yêu cầu đang ở bước "{TT[y["tt"]]}", tải lại để xem bản mới', 409)
    if viec not in duoc(x, y):
        raise Loi('Bạn không có quyền làm bước này', 403)
    M.khop_ban(y, b, 'Yêu cầu này')
    nd, luc = chuoi(b.get('nd'), 2000), bay_gio()
    if viec in CAN_CHU and len(nd) < 5:
        raise Loi(CAN_CHU[viec])
    if viec in ('nhan', 'doi_hen'):
        if not b.get('hen'):
            raise Loi('Chọn ngày mình hẹn khách')
        hen = doc_ngay(b.get('hen'), 'Ngày mình hẹn')
        if hen < hom_nay():
            raise Loi('Ngày mình hẹn phải từ hôm nay')
    if viec == 'nhan':
        pv, dk, chu = _pham_vi_nhan(x, b)
        chu = '. '.join(t for t in (chu, _lui(x, y, b)) if t)
        d = dict(tt=NHAN, hen=hen, pham_vi=pv, dk_id=dk, hm_id=_hang_muc(x, y, b, dk, hen), xl_id=y['xl_id'] or uid, tra_loi=nd, tra_luc=y['tra_luc'] or luc)
        ten, nd = f'Nhận, hẹn khách {ngay_vn(hen)}', chu + (f'\nTrả lời khách: {nd}' if nd else '')
        if pv == 'ngoai' and not dk:
            nhat_ky(db, uid, 'Nhận việc ngoài phạm vi, không tính phí', f"{y['ten']}: {chu}")
    elif viec == 'doi_hen':
        if muon := [h for h in viec_cua(db, [y])[y['id']] if h['tt'] != dv.XONG and h['han'] > hen]:
            raise Loi(f"{', '.join(h['ten'] + ' hạn ' + ngay_vn(h['han']) for h in muon[:3])}{f' và {len(muon) - 3} việc khác' if len(muon) > 3 else ''}: sau ngày hẹn mới. Đổi hạn của hạng mục trước, hoặc chọn ngày hẹn muộn hơn")
        ten, d = f"Đổi ngày hẹn từ {ngay_vn(y['hen'])} sang {ngay_vn(hen)}", dict(hen=hen, tra_loi=nd)
    elif viec == 'hoi':
        ten, d = 'Hỏi khách thêm', dict(tt=HOI, tra_loi=nd, tra_luc=luc)
    elif viec == 'bo_sung':
        return _bo_sung(db, y, nd, dv.doc_link(b.get('link')), uid)
    elif viec == 'tu_choi':
        ten, d = 'Từ chối', dict(tt=TU_CHOI, tra_loi=nd, tra_luc=y['tra_luc'] or luc)
    elif viec == 'xong':
        hm = viec_cua(db, [y])[y['id']]
        if any(h['tt'] != dv.XONG for h in hm):
            raise Loi('Còn hạng mục của yêu cầu này chưa xong. Xong hết rồi mới khép lại được', 409)
        if not hm and len(nd) < 5:
            raise Loi('Hạng mục của yêu cầu này đã bị bỏ. Ghi rõ vì sao vẫn tính là xong')
        ten, d = 'Đã xong, báo lại khách', dict(tt=XONG, **({'tra_loi': nd} if nd else {}))
    else:
        ten, d = 'Mở lại', dict(tt=MOI, hen='', **_han_tra())
    M.ghi(db, 'yc', y, d, uid)
    M.nk(db, 'yc', y['id'], uid, ten, nd)
    nhat_ky(db, uid, 'Yêu cầu của khách: ' + ten[0].lower() + ten[1:], y['ten'])
    return {'tt': d.get('tt', y['tt']), 'hm_id': d.get('hm_id', y['hm_id'])}


def _bo_sung(db, y, nd, link, uid, ten=''):
    """Nối thêm vào yêu cầu, không ghi đè lời cũ. Đồng hồ trả lời chạy lại từ đầu."""
    them = f"Bổ sung {ngay_vn(hom_nay())}: {nd}" + (f'\n{link}' if link else '')
    if len(y['nd']) + len(them) > 11000:
        raise Loi('Yêu cầu này đã quá dài. Gửi phần mới thành một yêu cầu khác')
    M.ghi(db, 'yc', y, dict(tt=MOI, nd=f"{y['nd']}\n\n{them}".strip(), **_han_tra()), uid)
    M.nk(db, 'yc', y['id'], uid, 'Ghi phần khách bổ sung' if uid else 'Nhận phần khách bổ sung từ cổng đối tác', nd if uid else f'{ten}: {nd}')
    return {'tt': MOI, 'hm_id': y['hm_id']}


# ---------- Cổng đối tác gọi ----------
def _nguoi_gui(db, dt_id):
    p = one(db.execute('SELECT id,ten,vai FROM dv_dt WHERE id=? AND bo=0', (dt_id,)))
    if not p or not H.VAI[p['vai']][3]:
        raise Loi('Bạn chưa được gửi yêu cầu. Nhờ đầu mối phía bạn gửi giúp', 403)
    return p


def tu_khach(db, dt_id, b):
    """Khách gửi yêu cầu ở cổng đối tác. Chỉ nhận ten, nd, link, nhom, mong, uu; người xử lý, phạm vi, ngày hẹn là việc của mình. Trả mã yêu cầu.
    Gửi lại y hệt khi yêu cầu cũ còn chờ trả lời thì trả mã cũ, không ghi thêm."""
    p, d = _nguoi_gui(db, dt_id), _noi_dung({k: b.get(k) for k in ('ten', 'nd', 'link', 'nhom', 'mong', 'uu')})
    cho = rows(db.execute('SELECT id,ten,nd FROM dv_yc WHERE bo=0 AND tt=0 AND dt_id=? AND boi IS NULL ORDER BY id DESC LIMIT ?', (p['id'], CHO_TOI_DA)))
    if trung := next((y['id'] for y in cho if (y['ten'], y['nd']) == (d['ten'], d['nd'])), None):
        return trung
    if len(cho) >= CHO_TOI_DA:
        raise Loi(f'Bạn đang có {CHO_TOI_DA} yêu cầu chưa được trả lời. Chờ trả lời bớt rồi gửi tiếp', 429)
    i = M.ghi(db, 'yc', None, d | dict(dt_id=p['id']) | _han_tra(), None)
    M.nk(db, 'yc', i, None, 'Nhận yêu cầu từ cổng đối tác', p['ten'])
    return i


def khach_bo_sung(db, dt_id, id_, b):
    """Khách trả lời câu hỏi thêm ở cổng. Người gửi, người quyết định hoặc đầu mối bổ sung được."""
    p = _nguoi_gui(db, dt_id)
    y = one(db.execute('SELECT * FROM dv_yc WHERE id=? AND bo=0', (doc_int(id_, 'Mã'),)))
    if not y or not (y['dt_id'] == p['id'] or p['vai'] in ('quyet', 'dau_moi')):
        raise Loi('Không có yêu cầu này', 404)
    if y['tt'] != HOI:
        raise Loi('Yêu cầu này không còn chờ bổ sung, tải lại để xem bản mới', 409)
    nd = chuoi(b.get('nd'), 2000)
    if len(nd) < 5:
        raise Loi('Ghi rõ phần bổ sung')
    return _bo_sung(db, y, nd, dv.doc_link(b.get('link')), None, p['ten'])


# ---------- Chuông ----------
def can_nhac(db):
    """{'moi': chờ trả lời, còn hạn; 'qua': quá hạn trả lời; 'im': khách chưa bổ sung quá lâu; 'bao': việc đã xong hết, chưa báo khách; 'hen': đã qua ngày hẹn mà chưa xong}.
    Mỗi dòng {id, ten, xl_id}. xl_id trống thì nhắc người có quyền hm_giao."""
    nay, kq = hom_nay(), {k: [] for k in ('moi', 'qua', 'im', 'bao', 'hen')}
    ds = rows(db.execute('SELECT id,ten,xl_id,tt,hen,hm_id,tra_han,tra_luc FROM dv_yc WHERE bo=0 AND tt<3 ORDER BY id'))
    hm = viec_cua(db, [y for y in ds if y['tt'] == NHAN])
    for y in ds:
        if y['tt'] == MOI:
            k = 'qua' if y['tra_han'] and y['tra_han'] < nay else 'moi'
        elif y['tt'] == HOI:
            k = 'im' if y['tra_luc'] and H.lam_viec(y['tra_luc'][:10], CHO_BO_SUNG) < nay else ''
        else:
            v = hm[y['id']]
            k = 'bao' if v and all(h['tt'] == dv.XONG for h in v) else 'hen' if y['hen'] and y['hen'] < nay else ''
        if k:
            kq[k].append({n: y[n] for n in ('id', 'ten', 'xl_id')})
    return kq


def lam_them(db, ngay=90):
    """Số yêu cầu ngoài phạm vi đã nhận mà không có điều khoản trả tiền trong `ngay` ngày qua."""
    return db.execute("SELECT COUNT(*) FROM dv_yc WHERE bo=0 AND tt IN(2,4) AND pham_vi='ngoai' AND dk_id IS NULL AND created>=?", (cong_ngay(hom_nay(), -ngay),)).fetchone()[0]
