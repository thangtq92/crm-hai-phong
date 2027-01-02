"""Việc giao cho agent đội Marketing, Media, Quảng cáo trong nhóm chat: hỏi đủ ô trước khi ghi, người duyệt bấm Duyệt thì mở một lượt ở Trợ lý chuyên môn của dự án, báo lại trong đúng chủ đề khi đã mở, chờ duyệt, đạt, hỏng. Chủ dự án yêu cầu 01/01/2027.

Dự án tự kiểm quyền người đứng tên. Người đứng tên là người giao; người giao chưa từng có hồ sơ ở dự án thì là người đã duyệt, màn Duyệt việc nói trước điều đó. Người giao thiếu quyền, hoặc hồ sơ đã bị đóng, thì không mượn quyền người duyệt.
Mỗi việc gửi kèm ma_gui 'yc-<số>': dự án trả lại đúng lượt cũ khi gửi lại, nên đứt mạng, mở lại máy chủ vẫn chỉ một lượt. Gọi mạng xong mới mở phần ghi."""
import datetime as dt
import logging
import re

from . import nen, nv_ai_ca as CA, nv_ai_phong as PH, thong_bao, yc_bao, yc_duyet as Y, yc_ls_ghi as G, yc_tl_ghi as TL
from .nen import Loi, bay_gio, ghi, nhat_ky, one, route, rows, so_nguyen
from .yc_tl_o import CHO, DUONG, chon_du_an, goi, hoi_o, ho_so, sach, tach, ten_da, thieu

MOT_LAN, LO = 20, 50
DUOI = re.compile(r'\n?Giao trong nhóm chat [^\n]*$')  # dòng nv_ai_nghe tự thêm cho người duyệt đọc
TAM = (502, 503, 504)  # dự án tắt, chậm, đứt: tự hết
TT = {'lam', 'cho_duyet', 'dat', 'dung', 'loi', 'chep'}


# ---------- Trước khi ghi yêu cầu ----------
def dang_hoi(d, goc, ma):
    """Các tin người giao đã viết mà agent hỏi lại ô thiếu, chưa ghi thành việc: [{tk_id, nd}]."""
    return rows(d.execute("""SELECT g.tk_id,g.nd FROM tc_tin a JOIN tc_tin g ON g.id=CAST(substr(a.khoa,5) AS INTEGER) WHERE a.goc_id=? AND a.khoa GLOB 'hoi:*' AND a.tk_id=? AND g.xoa=''
        AND a.id>COALESCE((SELECT MAX(id) FROM tc_tin WHERE goc_id=? AND tk_id=a.tk_id AND (khoa GLOB 'ghi:*' OR khoa GLOB 'bo:*')),0) ORDER BY a.id LIMIT 10""", (goc, PH.CHAT.tai_khoan(d, None).get(ma), goc)))


def xem_truoc(uid, ma, cu, chu):
    """Trước khi ghi yêu cầu -> {da, chu: lời giao đã gộp, hoi: câu hỏi lại hoặc '', ly: vì sao chưa kiểm được ô}. Người giao thiếu quyền ở dự án thì ném Loi 403.
    cu: các tin trước còn thiếu ô. Câu trả lời không ghi tên ô mà chỉ còn thiếu một ô thì là nội dung của ô đó."""
    truoc, r = '\n'.join(cu), {'chu': '\n'.join([*cu, chu]), 'hoi': '', 'ly': ''}
    r['da'] = da = chon_du_an(r['chu'], uid)
    if not da:
        return r | {'ly': 'Chưa có dự án nào để tôi làm việc này'}
    ai = ho_so(da, uid)
    if not ai:
        return r | {'ly': f'Người giao chưa có hồ sơ ở dự án {ten_da(da)} nên việc sẽ chạy dưới tên người duyệt'}
    try:
        o = hoi_o(da, ma, ai)
    except Loi as e:
        if e.code == 403:
            raise
        return r | {'ly': e.msg}
    if cu and not tach(chu, o)[1] and len(con := thieu(o, tach(truoc, o)[1])) == 1:
        r['chu'] = f"{truoc}\n{con[0]['ten']}: {chu}"
    de, co = tach(r['chu'], o)
    if con := thieu(o, co):
        r['hoi'] = f"Việc này chạy ở dự án {ten_da(da)}. Tôi cần thêm {len(con)} ô nữa mới ghi được:\n" + '\n'.join(f"- {i['ten']}" for i in con) + '\nNhắc tên tôi hoặc trả lời tin này, mỗi ô một dòng theo mẫu Tên ô: nội dung. Không làm nữa thì trả lời Bỏ.'
    elif not de:
        r['hoi'] = 'Tôi có đủ ô rồi nhưng chưa thấy bạn muốn làm gì. Viết thêm một câu nói rõ việc cần làm.'
    return r


def ghi_noi(d, yc, ma, da, tk, phong, goc):
    """Gọi trong cùng lần ghi yêu cầu, để không có lúc nào việc này lọt sang đội phần mềm."""
    d.execute('INSERT INTO yc_tro_ly(khoa,ma,da,tk,phong,goc,luc) SELECT khoa,?,?,?,?,?,? FROM yc_muc WHERE id=?', (ma, da, tk, phong, goc, bay_gio(), yc))


# ---------- Mở việc ----------
def _bao(d, v, nd, duong=''):
    """Một tin của agent trong chủ đề đã giao. Trả phòng cần đánh thức."""
    return v['phong'] if v['phong'] and PH.noi(d, v['phong'], v['ma'], nd[:1400], v['goc'], duong, 'Mở ở dự án') else None


def _duong(da, s):
    return f'/{da}/{s}' if isinstance(s, str) and re.fullmatch(r'#[\w?=&-]{1,80}', s) else ''


def _soan(v):
    """(dự án, gói gửi sang). Hỏng thì ném Loi."""
    da = v['da'] or chon_du_an(v['hoi'], v['tk'])
    if not da:
        raise Loi('Chưa có dự án nào để tôi làm việc này', 404)
    ai = ho_so(da, v['tk']) or ho_so(da, v['bam'] or v['doi_boi'])
    if not ai:
        raise Loi(f'Người giao và người duyệt đều chưa có hồ sơ ở dự án {ten_da(da)}. Thêm một trong hai vào dự án', 403)
    o = hoi_o(da, v['ma'], ai)
    chu = DUOI.sub('', v['hoi']).strip()
    dong = chu.split('\n')
    if len(dong) > 1 and dong[1].startswith(dong[0].rstrip('…')):  # tiêu đề là bản cắt ngắn của chính dòng sau
        chu = '\n'.join(dong[1:])
    de, co = tach(chu, o)
    if con := thieu(o, co):
        raise Loi('Còn thiếu: ' + ', '.join(i['ten'] for i in con) + '. Sửa yêu cầu, thêm mỗi ô một dòng theo mẫu Tên ô: nội dung')
    return da, {'nguoi_id': ai, 'ma_gui': f"yc-{v['id']}", 'skill': v['ma'], 'de': (de or dong[0])[:4000], 'o': co, 'chuoi': v['ma'] in CA.TRUONG.values()}


def _dau(v, da=None):
    """da: ghi dấu sắp gửi, chỉ khi việc còn đúng câu chữ vừa đọc và vẫn đang được duyệt. Không có da: bỏ dấu, dự án chắc chắn chưa mở."""
    with ghi() as d:
        if da is None:
            return d.execute("UPDATE yc_tro_ly SET da_gui='' WHERE khoa=? AND tt='cho'", (v['khoa'],)).rowcount
        return d.execute("UPDATE yc_tro_ly SET da_gui=?,da=? WHERE khoa=? AND tt='cho' AND EXISTS(SELECT 1 FROM yc_muc m WHERE m.khoa=yc_tro_ly.khoa AND m.tt='hang' AND m.hoi=?)", (bay_gio(), da, v['khoa'], v['hoi'])).rowcount


def _tim(v):
    """Lượt trước đã gửi mà chưa rõ kết quả: hỏi dự án đã có chưa. None là chắc chắn chưa."""
    r = next((r for r in goi(v['da'], 'GET', f"{DUONG}?ma_gui=yc-{v['id']}").get('ds') or [] if isinstance(r, dict) and r.get('ma_gui') == f"yc-{v['id']}" and type(r.get('id')) is int), None)
    return r and {'id': r['id'], 'duong': r.get('duong'), 'cong': 'chep' if r.get('tt') == 'chep' else ''}


def _gui(v):
    """Gọi dự án mở việc -> (dự án, trả lời), None khi việc vừa đổi. Hỏng thì ném Loi."""
    if v['da_gui'] and (r := _tim(v)):
        return v['da'], r
    da, than = _soan(v)
    if not _dau(v, da):
        return None
    try:
        r = goi(da, 'POST', DUONG, than, CHO * 2)
    except Loi as e:
        if e.code not in TAM:
            _dau(v)
        raise
    if type(r.get('id')) is not int:
        raise Loi('Dự án trả lời chưa đúng', 502)
    return da, r


def _ghi_mo(v, da, r):
    """Dự án đã mở: ghi lại và báo. Trong lúc gọi mà việc bị bỏ duyệt, loại, xóa thì báo người duyệt vào hủy. Trả phòng cần đánh thức."""
    chep, duong, ma = r.get('cong') == 'chep', r.get('duong') if _duong(da, r.get('duong')) else '', f"YC-{v['id']}"
    nd = f'{ma} đã mở ở dự án {ten_da(da)}' + (', chạy lần lượt cả chuỗi.' if r.get('chuoi') else '.') + (' Dự án chưa nối AI nên việc đang chờ người mở ra, chép tay.' if chep else '') + (' Tôi làm kịch bản, đề bài, không tự dựng ra tệp video.' if r.get('loai') == 'video' else '') + ' Chờ duyệt hay xong tôi báo ở đây.'
    with ghi() as d:
        if not d.execute("UPDATE yc_tro_ly SET tt='mo',da=?,luot=?,duong=?,moc=?,ly='',lan=0,thu_luc='',da_gui='' WHERE khoa=? AND tt='cho'", (da, r['id'], duong, 'chep' if chep else 'lam', v['khoa'])).rowcount:
            return None
        rut = d.execute('SELECT tt FROM yc_muc WHERE khoa=?', (v['khoa'],)).fetchone()
        rut = not rut or rut[0] != 'hang'
        if rut:
            nd = f'{ma} đã mở ở dự án {ten_da(da)} đúng lúc bị bỏ duyệt. Người duyệt mở dự án, hủy lượt này để khỏi tốn tiền AI.'
        else:
            _sang_gui(d, v)
        p = _bao(d, v, nd, _duong(da, duong))
    if rut:
        thong_bao.bao('he_thong', yc_bao.nguoi_giao(), f'{ma} vẫn đang chạy ở dự án', 'Việc đã mở đúng lúc bị bỏ duyệt. Mở dự án, hủy lượt này để khỏi tốn tiền AI.', _duong(da, duong) or f'/{da}/', 'Mở ở dự án', 'Đội AI', khoa=f"tl-huy:{v['khoa']}")
    return p


def lac():
    """Gửi sang dự án mà chưa rõ kết quả, rồi bị bỏ duyệt: hỏi lại, đã mở thật thì báo người duyệt vào hủy."""
    can = set()
    for v in rows(nen.db().execute("SELECT t.*,m.id FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa WHERE t.tt='cho' AND t.da_gui<>'' AND m.tt<>'hang' LIMIT ?", (MOT_LAN,))):
        try:
            r = _tim(v)
        except Loi:  # dự án tắt: lượt sau hỏi lại
            continue
        can.add(_ghi_mo(v, v['da'], r)) if r else _dau(v)
    return can


def _hong(v, e):
    """Ghi lý do, hẹn thử lại. Lỗi tự hết thì thử lại sớm và chỉ báo từ lần thứ ba; lỗi cần người xử lý thì báo ngay, nửa giờ thử lại một lần. Một lý do báo một lần."""
    tam, lan = e.code in TAM, v['lan'] + 1
    sau = (dt.datetime.now() + dt.timedelta(minutes=min(2 * lan, 15) if tam else 30)).isoformat(timespec='seconds')
    with ghi() as d:
        if r := d.execute("SELECT 1 FROM yc_tro_ly WHERE khoa=? AND tt='cho' AND da_gui<>''", (v['khoa'],)).fetchone():
            e.msg = TL.CHUA_RO
        noi = e.msg != v['ly'] and (not tam or lan >= 3)
        d.execute('UPDATE yc_tro_ly SET lan=?,thu_luc=?,doi=?,ly=CASE WHEN ? THEN ? ELSE ly END WHERE khoa=?', (lan, sau, v['doi'], noi, e.msg, v['khoa']))
        return _bao(d, v, f"YC-{v['id']} đã được duyệt nhưng tôi chưa mở được việc. {e.msg}." + ('' if r else ' Xong là tôi tự thử lại.')) if noi else None


def _sang_gui(d, v):
    if d.execute("UPDATE yc_muc SET tt='gui',gui=? WHERE khoa=? AND tt='hang'", (bay_gio(), v['khoa'])).rowcount:
        G.ghi_doi(d, [v], 'gui', v['doi_boi'], bay_gio())


def mo(mot=None, loi=None):
    """Mở các việc vừa được duyệt. Việc duyệt từ trước khi có phần này (TL.CU) thì bỏ qua tới khi có người bấm. mot: chỉ mở đúng việc đó, ngay lúc này; lý do hỏng thêm vào loi. Việc đã mở rồi mà được duyệt lại thì chỉ trả về ngăn Đã giao, không mở thêm."""
    ds, can = rows(nen.db().execute(f"""SELECT t.*,m.id,m.hoi,m.nguon,m.tt ytt,m.doi mdoi,m.doi_boi FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa WHERE m.tt='hang' AND NOT {TL.CU} AND (? IS NULL OR m.id=?) AND (? IS NOT NULL OR t.tt<>'cho' OR t.thu_luc<=? OR t.doi<>m.doi) ORDER BY m.uu,m.doi,m.id LIMIT ?""", (mot, mot, mot, bay_gio(), MOT_LAN))), set()
    for v in ds:
        v['doi'], cu = v['mdoi'], v['tt']
        v['tt'] = v['ytt']  # G.ghi_doi đọc ngăn cũ ở đây
        if cu != 'cho':
            with ghi() as d:
                _sang_gui(d, v)
            continue
        try:
            kq = _gui(v)
        except Loi as e:
            if loi is not None:
                loi.append(e)
            can.add(_hong(v, e))
            continue
        if kq:
            can.add(_ghi_mo(v, *kq))
    return can


# ---------- Hỏi trạng thái ----------
def _cau(v, r):
    """Không chép lý do của dự án vào nhóm: chữ đó có thể có tên khách."""
    return {'cho_duyet': f"YC-{v['id']} đang chờ duyệt ở bước {sach(r.get('buoc'), 80) or 'này'}. Mở ra đọc rồi bấm duyệt hoặc trả lại.", 'dat': f"YC-{v['id']} đã xong, đạt yêu cầu. Mở ra xem kết quả.",
            'dung': f"YC-{v['id']} đã dừng ở dự án. Mở ra xem lý do.", 'loi': f"YC-{v['id']} đang vướng ở dự án. Mở ra xem lý do.", 'chep': f"YC-{v['id']} đang chờ người chép tay ở dự án."}.get(r['tt'])


def hoi():
    """Hỏi các dự án việc đang chạy tới đâu, mỗi lần tối đa LO việc. Chỉ nhắn khi sang mốc mới."""
    theo, can = {}, set()
    for v in rows(nen.db().execute("SELECT t.*,m.id FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa WHERE t.tt='mo' AND m.tt IN('hang','gui','tam') ORDER BY m.id DESC LIMIT 500")):
        theo.setdefault(v['da'], []).append(v)
    for da, ds in theo.items():
        for i in range(0, len(ds), LO):
            lo = {f"yc-{v['id']}": v for v in ds[i:i + LO]}
            try:
                kq = goi(da, 'GET', f"{DUONG}?ma_gui={','.join(lo)}", cho=CHO).get('ds') or []
            except Loi:  # dự án tắt, bận: lượt sau hỏi lại
                break
            with ghi() as d:
                for r in kq:
                    v = isinstance(r, dict) and lo.get(r.get('ma_gui'))
                    if not v or r.get('tt') not in TT:
                        continue
                    moc = f"cho_duyet:{sach(r.get('buoc'), 80)}" if r['tt'] == 'cho_duyet' else r['tt']
                    duong = r.get('duong') if _duong(da, r.get('duong')) else v['duong']
                    if (moc, duong) != (v['moc'], v['duong']) and d.execute("UPDATE yc_tro_ly SET moc=?,duong=?,tt=CASE ? WHEN 'dat' THEN 'xong' ELSE tt END WHERE khoa=? AND tt='mo'", (moc, duong, moc, v['khoa'])).rowcount and moc != v['moc'] and (nd := _cau(v, r)):
                        can.add(_bao(d, v, nd, _duong(da, duong)))
    return can


def mot_luot():
    """Gọi từ vòng của đội AI (nv_ai_chat._vong), hai phút một lần."""
    can = set()
    for lam in (lac, mo, hoi):
        try:
            can |= lam()
        except Exception:
            logging.exception('Việc của nhân sự AI ở dự án bị lỗi (%s)', lam.__name__)
    TL.ghi_dau()
    _danh_thuc(can)


def _danh_thuc(can):
    from . import trao_doi as T
    for p in can - {None}:
        T.danh_thuc(T.nguoi_trong(p))


def bam(uid, i):
    """Người duyệt bấm mở việc i. Ghi ai bấm, rồi mới gọi dự án."""
    loi = []
    with ghi() as d:
        r = one(d.execute("SELECT t.khoa,t.tt,m.tt ytt FROM yc_tro_ly t JOIN yc_muc m ON m.khoa=t.khoa WHERE m.id=? AND m.tt<>'xoa'", (i,)))
        if not r:
            raise Loi('Việc này không chạy ở dự án hoặc không còn. Tải lại trang', 404)
        if r['tt'] != 'cho':
            raise Loi('Việc này đã mở ở dự án rồi. Tải lại trang', 409)
        if r['ytt'] != 'hang':
            raise Loi('Việc này chưa được duyệt. Duyệt trước rồi mới mở', 409)
        d.execute('UPDATE yc_tro_ly SET bam=? WHERE khoa=?', (uid, r['khoa']))
        nhat_ky(uid, 'Sổ yêu cầu', f'Mở ở dự án: {Y.ma(i)}')
    _danh_thuc(mo(i, loi))  # gọi dự án sau khi đã ghi xong
    if loi:
        raise Loi(loi[0].msg if loi[0].msg == TL.CHUA_RO else f'{loi[0].msg}. CRM sẽ tự thử lại', loi[0].code if loi[0].code in (400, 403, 404, 409, 429) else 502)
    r = one(nen.db().execute("SELECT da,duong FROM yc_tro_ly WHERE khoa=? AND tt<>'cho'", (r['khoa'],)))
    if not r:
        raise Loi('Việc vừa đổi trong lúc mở. Tải lại trang rồi xem lại', 409)
    return {'ma': Y.ma(i), 'duong': _duong(r['da'], r['duong'])}


@route('POST', '/tt/api/so-yeu-cau/tro-ly', vai=('chu',))
def bam_mo(x):
    """{id}: người duyệt bấm mở một việc đã duyệt ở dự án, mỗi lần một việc -> {ma, duong}. Chưa mở được thì báo lý do, CRM tự thử lại như việc mới duyệt."""
    Y._quyen(x)
    return bam(x.user['id'], so_nguyen(x.body.get('id'), 'Yêu cầu'))
