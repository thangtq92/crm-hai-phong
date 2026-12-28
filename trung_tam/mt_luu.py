"""Đặt, sửa, bỏ mục tiêu: chỉ Chủ hệ thống và các vai trong muc_tieu.DAT. Đề xuất, duyệt ở mt_duyet.py, cùng dùng ghi_het() ở đây.
Kiểm hết rồi mới ghi, một lần ghi cả mục tiêu, kết quả, mốc và các mục tiêu con."""
import json

from . import mt_nhip, mt_so, mt_tien, nen, thong_bao
from . import muc_tieu as T
from . import ns_nen as N
from .nen import Loi, bay_gio, chen, chuoi, ghi, khong_dau, nhat_ky, one, route, rows, so_nguyen, sua

BAC = {'cty': 0, 'da': 1, 'ph': 1, 'ng': 2}  # con không được rộng hơn cha
TOI_DA, SAU, TOI_DA_CON = 3, 6, 20  # mục tiêu mỗi kỳ của một phạm vi; số tầng; số mục tiêu con đặt cùng lúc
CHO, TRA = 2, 3


# ---------- Đọc, kiểm ----------
def _tk(v, ten):
    if not nen.db().execute('SELECT 1 FROM tai_khoan WHERE id=? AND hoat_dong=1', (so_nguyen(v, ten),)).fetchone():
        raise Loi(ten + ' chưa đúng')
    return int(v)


def _ten(v, loi, dai=120):
    v = chuoi(v, dai)
    if len(v) < 3:
        raise Loi(loi)
    return v


def _chon(v, duoc, ten):
    if type(v) is not int or v not in duoc:
        raise Loi(ten + ' chưa đúng')
    return v


def _hop_le(ten, nguon, dv, dau, dich, giu):
    """Chỉ chặn số sai kiểu. Đích dễ quá, khó quá thì mt_soi.py nhắc, không chặn."""
    for v in (dau, dich):
        if mt_tien.nham_dong(v, dv):
            raise Loi(f'"{ten}" tính bằng triệu mà ghi {mt_tien.viet(v)}, tức {mt_tien.chu(v)}. Có phải bạn muốn {mt_tien.chu(mt_tien.sua(v, dv))}?')
        if nguon and v < 0:
            raise Loi(f'"{ten}": số không được âm')
    if nguon and dv == '%' and max(dau, dich) > 100:
        raise Loi(f'"{ten}" là phần trăm, không vượt quá 100')
    if nguon and mt_so.NGUON[nguon][2] and dich <= 0:
        raise Loi(f'Đích của "{ten}" phải lớn hơn 0')
    if dau == dich and not giu and not (nguon and mt_so.NGUON[nguon][2]):
        raise Loi(f'"{ten}": đích phải khác mức đầu quý')


def _doc_kq(x, k, cu, giau, quy, cap):
    """giau: id các kết quả mà người sửa không được thấy số."""
    if not isinstance(k, dict):
        raise Loi('Kết quả chưa đúng')
    ten = _ten(k.get('ten'), 'Đặt tên cho từng kết quả')
    ai, giu_cu = k.get('ai'), cu.get(k.get('id')) if isinstance(k.get('id'), int) else None
    khoa = str(k.get('nguon') or ''), str(k.get('ma') or '')
    # Giữ nguyên nguồn cũ thì không xét lại quyền: Giám đốc sửa tên mà không thuộc dự án đó vẫn lưu được
    nguon, ma = khoa if giu_cu and (giu_cu['nguon'], giu_cu['ma']) == khoa else T.doc_nguon(x, *khoa)
    giu, rieng = _chon(k.get('giu', giu_cu['giu'] if giu_cu else 0), (0, 1, 2), f'Kiểu đích của "{ten}"'), k.get('rieng', bool(giu_cu and giu_cu['rieng']))
    if type(rieng) not in (bool, int):
        raise Loi(f'Cách tính của "{ten}" chưa đúng')
    rieng = int(bool(rieng) and cap in ('ph', 'ng') and nguon in mt_so.RIENG)
    dv = mt_so.NGUON[nguon][1] if nguon else chuoi(k.get('dv'), 16)
    if giu_cu and giu_cu['id'] in giau and (nguon, ma) == (giu_cu['nguon'], giu_cu['ma']):  # không thấy số thì chỉ sửa được tên và người đứng tên
        if ai == x.user['id']:
            raise Loi(f'Bạn không thuộc dự án của "{ten}" nên không tự đứng tên được. Nhờ Chủ hệ thống thêm bạn vào dự án trước')
        dau, dich, moc, giu, rieng = giu_cu['dau'], giu_cu['dich'], False, giu_cu['giu'], giu_cu['rieng']
    else:
        cong = nguon and mt_so.NGUON[nguon][2]
        dau, dich = T.so(0 if cong and k.get('dau') is None else k.get('dau'), f'Mức đầu quý của "{ten}"'), T.so(k.get('dich'), f'Đích của "{ten}"')
        _hop_le(ten, nguon, dv, dau, dich, giu)
        moc = mt_nhip.doc_moc(k['moc'], quy, dich, ten) if cong and 'moc' in k else False  # False: không nhắc tới thì giữ mốc cũ
    ai = giu_cu['ai'] if giu_cu and giu_cu['ai'] == ai else _tk(ai, f'Người đứng tên "{ten}"')
    return giu_cu and giu_cu['id'], {'ten': ten, 'dau': dau, 'dich': dich, 'dv': dv, 'ai': ai, 'nguon': nguon, 'ma': ma, 'giu': giu, 'rieng': rieng}, moc, k.get('gop', -1)


def _pham_vi(x, b, cu, duoc):
    """{cap, ma, phong_id} đã kiểm. duoc: phạm vi được đề xuất, None nếu là người đặt được."""
    cap = str(b.get('cap', cu['cap'] if cu else 'cty'))
    if cap not in T.CAP:
        raise Loi('Chọn lại mục tiêu này của ai')
    ma, phong = str(b.get('ma', cu['ma'] if cu else '') or ''), b.get('phong_id', cu['phong_id'] if cu else None)
    if ma and not (cu and cu['ma'] == ma) and ma not in {d['ma'] for dv in (False, True) for d in T.du_an_dat(x, dv)[0]} or cap == 'da' and not ma:
        raise Loi('Chọn dự án cho mục tiêu này')
    if cap == 'ph':
        phong = so_nguyen(phong, 'Phòng')
        if not N.db().execute('SELECT 1 FROM phong WHERE id=? AND an=0', (phong,)).fetchone():
            raise Loi('Chọn phòng cho mục tiêu này')
    if duoc is not None and not (cap == 'ph' and phong in duoc['phong'] or cap == 'ng' and b.get('ai') in duoc['nguoi']):
        raise Loi('Bạn chỉ đề xuất được mục tiêu cho phòng mình và người mình quản lý', 403)
    return {'cap': cap, 'ma': ma, 'phong_id': phong if cap == 'ph' else None}


def _nguoc(v):
    """Giả định lúc tính ngược, giữ để sau này so mắt xích nào hụt."""
    if not isinstance(v, dict):
        return ''
    from .mt_nguoc import CHINH
    return json.dumps({k: round(float(v[k]), 4) for k in CHINH if type(v.get(k)) in (int, float) and 0 <= v[k] <= 1e12})


def _doc(x, b, mt, duoc, la_con=False):
    """Đọc và kiểm một mục tiêu. Trả {o: cột của mục tiêu, kq, cu: kết quả cũ, cha_id}."""
    quy = mt['quy'] if mt else mt_so.doc_ky(b.get('quy'))
    if not mt and mt_so.khoang(quy)[1] < N.nay():
        raise Loi('Quý này đã qua, chọn quý khác')
    o = _pham_vi(x, b, mt, duoc)
    cha = b.get('cha_id', mt['cha_id'] if mt else None)
    cha = so_nguyen(cha, 'Mục tiêu cha') if cha else None
    ds, it = b.get('kq'), 1 if la_con or cha or o['cap'] in ('ph', 'ng') else 2
    if not isinstance(ds, list) or not it <= len(ds) <= 4:
        raise Loi('Mỗi mục tiêu cần từ 2 tới 4 kết quả đo được' if it == 2 else 'Mỗi mục tiêu cần từ 1 tới 4 kết quả đo được')
    cu = {k['id']: k for k in rows(nen.db().execute('SELECT * FROM ket_qua WHERE muc_tieu_id=? AND bo=0', (mt['id'],)))} if mt else {}
    o |= {'ten': _ten(b.get('ten'), 'Đặt tên cho mục tiêu'), 'ai': mt['ai'] if mt and mt['ai'] == b.get('ai') else _tk(b.get('ai'), 'Người chịu trách nhiệm')}
    if 'vi_sao' in b:
        o['vi_sao'] = chuoi(b['vi_sao'], 200)
    if 'nguoc' in b:
        o['nguoc'] = _nguoc(b['nguoc'])
    thay = T.xem_so(x.user)
    giau = {i for i, k in cu.items() if not thay(k | {'mt_ai': mt['ai'], 'mt_ma': mt['ma']})}
    if giau and o['ai'] == x.user['id']:  # người chịu trách nhiệm thấy mọi con số của mục tiêu
        raise Loi('Mục tiêu này có số của dự án bạn không thuộc nên bạn không tự nhận được. Nhờ Chủ hệ thống thêm bạn vào dự án trước')
    kq = [_doc_kq(x, k, cu, giau, quy, o['cap']) for k in ds]
    giu = [i for i, *_ in kq if i]
    if len(giu) != len(set(giu)):
        raise Loi('Kết quả bị trùng, tải lại màn rồi thử lại')
    return {'quy': quy, 'o': o, 'kq': kq, 'cu': cu, 'cha': cha, 'giu': giu}


# ---------- Ghi ----------
def xet_cha(d, id_, cha, quy, cap):
    """Mục tiêu cha phải còn, rộng hơn hoặc bằng, cùng quý hoặc là mục tiêu năm, và không nằm bên dưới chính mình."""
    c = one(d.execute('SELECT * FROM muc_tieu WHERE id=? AND bo=0', (cha,)))
    if not c or c['quy'] not in (quy, quy[:4] + '-0'):
        raise Loi('Mục tiêu cha không còn, chọn lại')
    if BAC[c['cap']] > BAC[cap]:
        raise Loi(f'Mục tiêu {T.CAP[cap].lower()} không góp vào mục tiêu {T.CAP[c["cap"]].lower()} được, chọn mục tiêu rộng hơn')
    tren = {r[0] for r in d.execute('WITH RECURSIVE t(id) AS (SELECT ? UNION SELECT m.cha_id FROM muc_tieu m JOIN t ON m.id=t.id WHERE m.cha_id IS NOT NULL) SELECT id FROM t', (cha,))}
    if id_ in tren:
        raise Loi('Mục tiêu cha đang nằm bên dưới mục tiêu này nên thành vòng tròn. Chọn mục tiêu khác')
    if len(tren) >= SAU:
        raise Loi(f'Cây mục tiêu tối đa {SAU} tầng, càng sâu càng khó theo')


def con_cho(d, quy, o, bo, tru=0):
    """Tối đa 3 mục tiêu mỗi kỳ cho một phạm vi: công ty, một dự án, một phòng, một người."""
    dk = {'cty': '', 'da': ' AND ma=?', 'ph': ' AND phong_id=?', 'ng': ' AND ai=?'}[o['cap']]
    ts = {'cty': (), 'da': (o['ma'],), 'ph': (o['phong_id'],), 'ng': (o['ai'],)}[o['cap']]
    if d.execute(f'SELECT COUNT(*) FROM muc_tieu WHERE quy=? AND bo=? AND cap=? AND id<>?{dk}', (quy, bo, o['cap'], tru, *ts)).fetchone()[0] >= TOI_DA:
        raise Loi(('Mỗi quý tối đa 3 mục tiêu, để cả công ty dồn sức. ' if o['cap'] == 'cty' else f'Mỗi {T.CAP[o["cap"]].lower()} tối đa 3 mục tiêu một kỳ. ') + 'Sửa hoặc bỏ bớt một mục tiêu trước')


def _noi(kq, goc):
    """Kết quả này góp vào kết quả nào của cha: cùng cách lấy số, hoặc cùng tên và đơn vị khi nhập tay."""
    k = kq[1]
    if kq[3] is None or k['giu']:
        return None
    for g in goc:
        if type(kq[3]) is int and kq[3] == g['id'] or kq[3] == -1 and not g['giu'] and (k['nguon'] and g['nguon'] == k['nguon'] and g['ma'] in ('', k['ma']) or not k['nguon'] and not g['nguon'] and g['dv'] == k['dv'] and khong_dau(g['ten']) == khong_dau(k['ten'])):
            return g['id']
    if type(kq[3]) is int and kq[3] > 0:
        raise Loi(f'"{k["ten"]}": kết quả của mục tiêu cha không còn, chọn lại')
    return None


COT_MT = ('ten', 'ai', 'vi_sao', 'nguoc', 'cap', 'ma', 'phong_id', 'cha_id', 'quy', 'tao', 'tao_boi', 'ban', 'bo', 'tra')
COT_KQ = ('ten', 'dau', 'dich', 'dv', 'ai', 'nguon', 'ma', 'giu', 'rieng', 'thu_tu', 'gop', 'muc_tieu_id')


def _cot(o, cho):
    """Chỉ giữ cột có trong danh sách cố định, vì tên cột được ghép vào câu lệnh."""
    return {k: o[k] for k in cho if k in o}


def _ghi_mot(d, u, m, mt, bo):
    """Ghi một mục tiêu đã kiểm. Trả (mã mục tiêu, [mã kết quả])."""
    o = m['o'] | {'cha_id': m['cha']}
    if m['cha']:
        xet_cha(d, mt['id'] if mt else 0, m['cha'], m['quy'], o['cap'])
    if mt:
        con = [r[0] for r in d.execute('SELECT cap FROM muc_tieu WHERE cha_id=? AND bo<>1', (mt['id'],))]
        if any(BAC[c] < BAC[o['cap']] for c in con):
            raise Loi('Mục tiêu này đang có mục tiêu con rộng hơn, chuyển mục tiêu con trước')
        if (o['cap'], o['ma'], o['phong_id'], o['ai'] if o['cap'] == 'ng' else 0) != (mt['cap'], mt['ma'], mt['phong_id'], mt['ai'] if o['cap'] == 'ng' else 0):
            con_cho(d, m['quy'], o, bo, mt['id'])
        sua(d, 'muc_tieu', mt['id'], _cot(o | {'ban': mt['ban'] + 1, 'bo': bo, 'tra': ''}, COT_MT))
        id_ = mt['id']
    else:
        con_cho(d, m['quy'], o, bo)
        id_ = chen(d, 'muc_tieu', _cot(o | {'quy': m['quy'], 'tao': bay_gio(), 'tao_boi': u['id'], 'bo': bo}, COT_MT))
    d.executemany('UPDATE ket_qua SET bo=1 WHERE id=?', [(i,) for i in m['cu'] if i not in m['giu']])
    goc, moi = rows(d.execute('SELECT * FROM ket_qua WHERE muc_tieu_id=? AND bo=0', (m['cha'],))) if m['cha'] else [], []
    for tt, k in enumerate(m['kq']):
        i, cot = k[0], k[1] | {'thu_tu': tt, 'gop': _noi(k, goc)}
        if i:
            sua(d, 'ket_qua', i, _cot(cot, COT_KQ))
            cu = m['cu'][i]
            if (cu['nguon'], cu['ma'], cu['rieng']) != (cot['nguon'], cot['ma'], cot['rieng']):  # đổi cách đo thì số cũ không còn nghĩa
                d.execute('DELETE FROM ket_qua_so WHERE kq_id=?', (i,))
            if k[2] is False and cu['dich'] != cot['dich']:  # đổi đích mà không nói tới mốc: mốc cũ không còn cộng ra đích mới
                d.execute('DELETE FROM mt_moc WHERE kq_id=?', (i,))
        else:
            i = chen(d, 'ket_qua', _cot(cot | {'muc_tieu_id': id_}, COT_KQ))
        if k[2] is not False:
            mt_nhip.ghi_moc(d, i, k[2])
        moi.append(i)
    if mt:
        _noi_lai(d, id_, moi)
    return id_, moi


def _noi_lai(d, id_, con_lai):
    """Mục tiêu cha vừa đổi các kết quả: phần con đang góp vào kết quả đã bỏ thì nối sang kết quả cùng cách đo."""
    goc = rows(d.execute('SELECT * FROM ket_qua WHERE muc_tieu_id=? AND bo=0', (id_,)))
    ds = rows(d.execute('SELECT k.* FROM ket_qua k JOIN muc_tieu m ON m.id=k.muc_tieu_id WHERE m.cha_id=? AND m.bo=0 AND k.bo=0', (id_,)))
    d.executemany('UPDATE ket_qua SET gop=? WHERE id=?', [(_noi((0, k, 0, -1), goc), k['id']) for k in ds if k['gop'] not in con_lai])


def ghi_het(x, bo, duoc):
    """Ghi mục tiêu và các mục tiêu con đi kèm (b['con']) trong một lần. duoc: phạm vi được đề xuất, None là người đặt được."""
    b = x.body
    mt = mot(b['id'], (0,) if duoc is None else (CHO, TRA)) if b.get('id') else None
    if mt and duoc is not None and mt['tao_boi'] != x.user['id']:
        raise Loi('Chỉ người đề xuất sửa được đề xuất này', 403)
    if mt and 'ban' in b and b['ban'] != mt['ban']:
        raise Loi('Mục tiêu này vừa có người sửa. Tải lại màn để xem bản mới rồi sửa tiếp', 409)
    m = _doc(x, b, mt, duoc)
    con = b.get('con') or []
    if not isinstance(con, list) or len(con) > TOI_DA_CON or any(not isinstance(c, dict) or c.get('id') for c in con):
        raise Loi(f'Mỗi lần chia cho tối đa {TOI_DA_CON} người hoặc phòng')
    con = [_doc(x, c | {'quy': m['quy'], 'cha_id': None}, None, duoc, True) for c in con]
    with ghi() as d:
        if mt and d.execute('SELECT ban FROM muc_tieu WHERE id=?', (mt['id'],)).fetchone()[0] != mt['ban']:
            raise Loi('Mục tiêu này vừa có người sửa. Tải lại màn để xem bản mới rồi sửa tiếp', 409)
        id_, kq = _ghi_mot(d, x.user, m, mt, bo)
        if mt and bo:  # gửi lại đề xuất: phần chia cũ được thay bằng phần chia mới, không gửi phần chia thì giữ
            d.execute('UPDATE muc_tieu SET bo=? WHERE cha_id=? AND bo>1', (1 if 'con' in b else bo, id_))
        moi = []
        for c in con:
            if BAC[c['o']['cap']] < BAC[m['o']['cap']]:
                raise Loi('Phần chia xuống không được rộng hơn mục tiêu đang đặt')
            moi.append(_ghi_con(d, x.user, c, id_, bo))
    if not bo:
        mt_so.lam_tuoi({*kq, *(i for c in moi for i in c[1])})
    return {'id': id_, 'kq': kq, 'con': [c[0] for c in moi], 'con_kq': [c[1] for c in moi]}, m, con, mt


def _ghi_con(d, u, c, cha, bo):
    """Mục tiêu con đi cùng cha vừa ghi trong lượt này, nên không cần xét vòng tròn."""
    goc = rows(d.execute('SELECT * FROM ket_qua WHERE muc_tieu_id=? AND bo=0', (cha,)))
    con_cho(d, c['quy'], c['o'], bo)
    id_ = chen(d, 'muc_tieu', _cot(c['o'] | {'cha_id': cha, 'quy': c['quy'], 'tao': bay_gio(), 'tao_boi': u['id'], 'bo': bo}, COT_MT))
    kq = []
    for tt, k in enumerate(c['kq']):
        kq.append(chen(d, 'ket_qua', _cot(k[1] | {'thu_tu': tt, 'gop': _noi(k, goc), 'muc_tieu_id': id_}, COT_KQ)))
        mt_nhip.ghi_moc(d, kq[-1], k[2] or None)
    return id_, kq


def mot(id_, bo=(0,)):
    m = one(nen.db().execute(f"SELECT * FROM muc_tieu WHERE id=? AND bo IN({','.join('?' * len(bo))})", (so_nguyen(id_, 'Mục tiêu'), *bo)))
    if not m:
        raise Loi('Không tìm thấy mục tiêu này', 404)
    return m


def _bao_nguoi(x, id_, m, con, cu):
    """Người vừa được đứng tên thì biết ngay."""
    moi = {m['o']['ai'], *(k[1]['ai'] for k in m['kq'])} - ({cu['ai'], *(k['ai'] for k in m['cu'].values())} if cu else set())
    thong_bao.bao('mt_tin', moi - {x.user['id']}, 'Bạn đứng tên một mục tiêu', f"{mt_so.chu_ky(m['quy'])}: {m['o']['ten']}", f'muc-tieu?tab=muc-tieu&quy={m["quy"]}&mt={id_}', 'Xem mục tiêu', 'Mục tiêu')
    rieng = {c['o']['ai'] for c in con} - moi - {x.user['id']}
    thong_bao.bao('mt_tin', rieng, 'Bạn có mục tiêu riêng', f"Góp vào: {m['o']['ten']}", f'muc-tieu?tab=muc-tieu&quy={m["quy"]}', 'Xem mục tiêu', 'Mục tiêu')


# ---------- API ----------
@route('POST', '/tt/api/muc-tieu', vai=T.DAT)
def luu(x):
    """{id?, ban?, quy, ten, ai, cap?, ma?, phong_id?, cha_id?, vi_sao?, nguoc?, kq: [{id?, ten, dau, dich, dv, ai, nguon, ma, giu?, rieng?, moc?, gop?}], con?: [mục tiêu con]}. Lưu cả một lần."""
    kq, m, con, cu = ghi_het(x, 0, None)
    nhat_ky(x.user['id'], 'Sửa mục tiêu' if cu else 'Đặt mục tiêu', f"{mt_so.chu_ky(m['quy'])}: {m['o']['ten']}" + (f', chia cho {len(con)} phần' if con else ''))
    _bao_nguoi(x, kq['id'], m, con, cu)
    return kq


def bo_mot(id_):
    """Bỏ một mục tiêu; mục tiêu con còn lại, chuyển lên góp thẳng vào mục tiêu ông."""
    with ghi() as d:
        d.execute('UPDATE muc_tieu SET cha_id=(SELECT cha_id FROM muc_tieu WHERE id=?) WHERE cha_id=? AND bo=0', (id_, id_))
        d.execute('UPDATE ket_qua SET gop=NULL WHERE gop IN(SELECT id FROM ket_qua WHERE muc_tieu_id=?)', (id_,))
        d.execute('UPDATE muc_tieu SET bo=1,ban=ban+1 WHERE id=? OR cha_id=? AND bo>1', (id_, id_))


@route('POST', '/tt/api/muc-tieu/bo', vai=T.DAT)
def bo(x):
    """Bỏ một mục tiêu. Việc đã giao, mục tiêu con đang chạy vẫn còn."""
    m = mot(x.body.get('id'), (0, CHO, TRA))
    bo_mot(m['id'])
    nhat_ky(x.user['id'], 'Bỏ mục tiêu', f"{mt_so.chu_ky(m['quy'])}: {m['ten']}")
