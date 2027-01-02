"""Bản mới đã chạy trên trang chính thì báo người dùng phần vừa đổi và người gửi yêu cầu. len_ban.soi gọi.

Dòng Cập nhật, Đã sửa lỗi trong BAN-TIEP.md khai ở cuối dòng: [màn: don, khach; dự án: msmile; yêu cầu: YC-12]
- màn: mã màn. dự án: mã dự án, 'trung-tam', hoặc 'tat-ca' là mọi dự án có màn đó. yêu cầu: bỏ trống được.
- Dòng chưa khai: chỉ cấp quản lý nhận như trước, không gửi cả công ty.
Mỗi người nhiều nhất một tin cho một bản. Có yêu cầu của mình thì nhận tin người gửi, là quản lý thì nhận tin quản lý, còn lại nhận tin của phần mình dùng."""
import datetime as dt
import functools
import json
import os
import re

from . import golive, goi_thue, huong_dan_quyen as Q, man_hinh, nen, phan_luong, tai_khoan, thong_bao, yc_duyet as Y, yc_nv
from .nen import bay_gio, ghi, one, rows

TT, HET = 'trung-tam', 'tat-ca'
NHOM = ('moi', 'sua', 'ton', 'nguy')
KHAI = re.compile(r'\s*\[(màn:[^\[\]]*)\]\s*$', re.I)
# Chuyện bảo mật và tên tệp mã không gửi cho mọi người. Bài kiểm ghi_chu_ban_kiem chặn từ lúc viết, chỗ này chặn lần nữa
KIN = re.compile(r'lỗ hổng|tấn công|vượt quyền|bảo mật|mật khẩu|token|mã độc|chèn mã|\blộ\b|đọc được tin|xem được .*(?:của người khác|dự án khác)|\w\.(?:py|js|css|html|md|json|db)\b|\bviec/', re.I)
CHO, TOI_DA = 30, 6  # phút chờ dự án trả lời quyền; số dòng nhiều nhất trong một tin


def tach(dong):
    """(chữ, khai) của một dòng ghi chú. khai: {man, da, yc} hoặc None khi chưa khai."""
    m = KHAI.search(dong)
    if not m:
        return dong, None
    o = {'man': [], 'da': [], 'yc': []}
    for phan in m[1].split(';'):
        k, _, v = phan.partition(':')
        if (k := {'màn': 'man', 'dự án': 'da', 'yêu cầu': 'yc'}.get(k.strip().lower())):
            o[k] += [i.strip() for i in v.split(',') if i.strip()]
    return dong[:m.start()].rstrip(), o


def loi_khai(dong, man, du_an):
    """Câu nói dòng khai sai chỗ nào, '' là đúng hoặc chưa khai. man: {mã màn: {nơi: quyền}}. du_an: các mã dự án trong kho mã."""
    chu, k = tach(dong)
    if not k:
        return 'khai chưa đúng dạng [màn: ...; dự án: ...]' if re.search(r'\[[^\]]*(?:màn|dự án) *:', dong, re.I) else ''
    if not k['man'] or not k['da']:
        return 'phải khai đủ màn và dự án'
    if la := [i for i in k['man'] if i not in man]:
        return 'không có màn ' + ', '.join(la)
    if la := [i for i in k['da'] if i not in (TT, HET, *du_an)]:
        return 'không có dự án ' + ', '.join(la)
    if any(not re.fullmatch(r'YC-\d{1,9}', i) for i in k['yc']):
        return 'yêu cầu phải là mã YC-<số>'
    for i in k['man']:
        if not any('tt' in man[i] if d == TT else set(man[i]) - {'tt'} for d in k['da']):
            return f'màn {i} không có ở nơi đã khai'
    return 'dòng gửi cho mọi người không nói chuyện bảo mật, tên tệp' if KIN.search(chu) else ''


@functools.lru_cache(4)
def _da_co(p, _moc):
    """(số bản đang chạy, {nhóm: các dòng từng có trong Lịch sử Golive}). _moc: giờ sửa tệp, đổi thì đọc lại."""
    with open(p, encoding='utf-8') as f:
        ds = golive.doc_chu(f.read())
    return ds[0]['so'] if ds else '', {n: {golive.khoa(t) for b in ds for t in b[n]} for n in NHOM}


def lien_ket(u, dong):
    """{dòng có khai: {mo: [{ten, duong}] màn người này mở được ở bản đang chạy, sau: có màn mới, lên bản xong mới mở được}}. dong: các dòng ghi chú còn phần khai."""
    co = {d: k for d in dong if (k := tach(d)[1])}
    if not co:
        return {}
    du_an = {d['ma'] for d in tai_khoan.du_an_cua(u['id'])}
    if can := [ma for ma in du_an if any(HET in k['da'] or ma in k['da'] for k in co.values())]:
        phan_luong.hoi(can, Q.quyen_da, Q.CHO + 1, 'Link ở ghi chú bản mới')  # hỏi cùng lúc để quyen_da nhớ sẵn, một dự án chậm không làm cả hộp chờ lâu
    kq = {}
    thay, ten = _cho_thay(u, [((d, k), '') for d, k in co.items()], Q.bang(), set())
    noi = {d: n for d, n, _ in thay}
    for d, k in co.items():
        mo = [{'ten': (f'{ten[ma]}: ' if ma else '') + man_hinh.MAN[i][0], 'duong': f'/{ma}/#{i}' if ma else f'/admin#{i}'} for ma, i in noi.get(d, ()) if i in man_hinh.MAN]
        kq[d] = {'mo': mo, 'sau': any(i not in man_hinh.MAN for i in k['man'])}
    return kq


def tom_tat(m, u=None):
    """Bản đang chờ, so với những gì đã lên, cho hộp duyệt: {tu: số bản đang chạy, tom, moi|sua|ton|nguy: [{ten, ct, noi, hinh: biểu tượng của màn được nhắc tới, mo, sau: xem lien_ket}] chỉ dòng lần đầu có, cu: [dòng đã có từ bản trước]}.
    Ghi chú chép lại dòng của các bản trước, nên in cả ra thì người duyệt không thấy đâu là phần mới."""
    p = golive.tep_nguon()
    tu, da = _da_co(p, os.path.getmtime(p)) if p else ('', {n: set() for n in NHOM})
    b = next(iter(golive.doc_chu(f"## 0.0, nay\n{m.get('ghi') or ''}\n", khai=True)), {n: [] for n in NHOM})
    ten_da = {TT: 'Quản trị', HET: 'Mọi dự án', **dict(nen.db().execute('SELECT ma,ten FROM du_an').fetchall())}
    kq = {'tu': tu, 'tom': golive.tom_gon(m.get('tom')), 'cu': []}
    lk = lien_ket(u, [d for n in ('moi', 'sua') for d in b[n] if golive.khoa(tach(d)[0]) not in da[n]]) if u else {}
    for n in NHOM:
        kq[n] = []
        for dong in b[n]:
            chu, k = tach(dong)
            if golive.khoa(chu) in da[n]:
                kq['cu'].append(chu)
                continue
            c = re.match(r'(.{24,120}?)(?::|\.)\s+(.+)$', chu, re.S)  # cụm quá ngắn trước dấu hai chấm không đủ làm tên, hai dòng dễ trùng tên nhau
            kq[n].append({'ten': (c[1] if c else chu).rstrip('.'), 'ct': c[2][:1].upper() + c[2][1:] if c else '', 'noi': [ten_da[d] for d in (k or {}).get('da', []) if d in ten_da],
                          'hinh': next((man_hinh.MAN[i][2] for i in (k or {}).get('man', []) if i in man_hinh.MAN), ''), **lk.get(dong, {'mo': [], 'sau': False})})
    return kq


def _ban():
    """Bản mới nhất trong Lịch sử Golive: {so, tom, moi, sua} còn nguyên phần khai."""
    p = golive.tep_nguon()
    if not p:
        return None
    with open(p, encoding='utf-8') as f:
        return next(iter(golive.doc_chu(f.read(), khai=True)), None)


def _dong(b):
    return [(tach(d), n) for n in ('moi', 'sua') for d in b[n]]


def _luu(k, v):
    with ghi() as d:
        d.execute("INSERT OR REPLACE INTO rieng VALUES('ban_len',?)", (json.dumps({k: v}),))


def _nho():
    r = one(nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='ban_len'"))
    try:
        return json.loads(r['gia_tri']) if r else {}
    except ValueError:
        return {}


def con_cho(t):
    """Vừa lên bản mà chưa báo xong: yc_nv.bao_xong đứng chờ, để người gửi không nhận hai tin cho một việc."""
    return bool(t) and t.get('viec') == 'len' and t.get('chay') in ('dang', 'xong') and (t.get('bat_dau') or '') > _cu(1440) and _nho().get('xong') != t['bat_dau']


def _cu(phut):
    return (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat()


def _tat(uid):
    """(tắt tin yêu cầu, tắt tin bản mới ở mọi nơi, {dự án đã tắt})."""
    d = nen.db()
    loai = {r[0] for r in d.execute("SELECT loai FROM tb_tat WHERE tai_khoan_id=? AND loai IN('yc_kq','ban_len')", (uid,))}
    return 'yc_kq' in loai, 'ban_len' in loai, {r[0] for r in d.execute("SELECT ma FROM tb_tat_da WHERE tai_khoan_id=? AND loai='ban_len'", (uid,))}


def _cho_thay(u, dong, bang, hong):
    """[(chữ, dự án, màn)] các dòng thuộc màn người này đang mở được. hong: gom dự án chưa trả lời được quyền."""
    tt, da = set(tai_khoan.man_tt(u)), {}
    can = {d for (_, k), _ in dong if k for d in k['da']}
    for d in tai_khoan.du_an_cua(u['id']):
        if HET in can or d['ma'] in can:
            q = Q.quyen_da(d['ma'])
            if q is None:
                hong.add(d['ma'])
            da[d['ma']] = d['ten'], Q.man_o(u, d['ma'], q, bang)
    kq = []
    for (chu, k), _ in dong:
        if not k or KIN.search(chu):
            continue
        noi = [(ma, m) for ma, (_, co) in da.items() if HET in k['da'] or ma in k['da'] for m in k['man'] if m in co]
        noi += [('', m) for m in k['man'] if TT in k['da'] and m in tt]
        if noi:
            kq.append((chu, noi, k['yc']))
    return kq, {ma: ten for ma, (ten, _) in da.items()}


def _duong(noi):
    ma, m = noi
    return f'/{ma}/#{m}' if ma else m


def _than(ds, ten):
    """Các dòng của tin. Dòng chỉ thuộc một phần dự án của người đó thì ghi tên dự án."""
    ra = []
    for chu, noi, _ in ds[:TOI_DA]:
        o = list(dict.fromkeys(ten[ma] for ma, _ in noi if ma))
        ra.append(f"- {', '.join(o)}: {chu}" if o and len(ten) > 1 and len(o) < len(ten) else f'- {chu}')
    return ra + ([f'Và {len(ds) - TOI_DA} thay đổi khác.'] if len(ds) > TOI_DA else [])


def _yeu_cau():
    """{tài khoản: [yêu cầu đã xong mà người gửi chưa được báo]}."""
    kq = {}
    for r in rows(nen.db().execute(f"SELECT id,tieu,nguoi FROM yc_muc {yc_nv.CHUA_BAO}", (json.dumps(sorted(Y._da_xong())),))):
        if r['nguoi']:
            kq.setdefault(r['nguoi'], []).append(r)
    return kq


def _tin_gui(so, yc, dong, thay, ten):
    """Tin của người gửi: (tiêu đề, nội dung, đường, nút, khóa)."""
    nd, noi = [], None
    theo = {m: chu for (chu, k), _ in dong if k and not KIN.search(chu) for m in k['yc']}
    cho = {m: n[0] for _, n, cac in thay for m in cac}
    for r in yc:
        ma = Y.ma(r['id'])
        noi = noi or cho.get(ma)
        nd.append(('' if len(yc) == 1 else f"{ma} {r['tieu']}. ") + (f'Đã sửa: {theo[ma]}' if ma in theo else 'Đã làm xong, mở lại phần bạn góp ý để xem thử.'))
    cua = {Y.ma(r['id']) for r in yc}
    if khac := [i for i in thay if not cua & set(i[2])]:
        nd += ['Phần khác bạn đang dùng cũng đổi:', *_than(khac, ten)]
    tieu = f"Yêu cầu của bạn đã lên bản {so}: {yc[0]['tieu']}" if len(yc) == 1 else f'{len(yc)} yêu cầu của bạn đã lên bản {so}'
    return tieu, '\n'.join(nd), _duong(noi) if noi else yc_nv.MAN_CUA_TOI, 'Mở màn vừa sửa' if noi else 'Mở Sổ yêu cầu', f"ban-len:{so}:{'.'.join(str(r['id']) for r in yc)}"


def bao(t, quan_ly):
    """Gọi mỗi vòng khi bản mới đã chạy. Mỗi lần lên chỉ báo một lượt. Trả False khi còn chờ dự án trả lời quyền."""
    bd = t['bat_dau']
    if goi_thue.LA_KHACH or _nho().get('xong') == bd:
        return True
    b = _ban()
    if not b:
        return True
    dong, bang, hong, gui = _dong(b), Q.bang(), set(), []
    yc, co_khai = _yeu_cau(), any(k for (_, k), _ in dong)
    for u in rows(nen.db().execute('SELECT * FROM tai_khoan WHERE hoat_dong=1')):
        cua = yc.get(u['id'], [])
        if not cua and (not co_khai or u['id'] in quan_ly):
            continue
        im_yc, im, im_da = _tat(u['id'])
        thay, ten = _cho_thay(u, dong, bang, hong) if co_khai else ([], {})
        thay = [] if im else [(c, n, y) for c, noi, y in thay if (n := [i for i in noi if i[0] not in im_da])]
        if cua and not im_yc:
            gui.append(('yc_kq', u['id'], *_tin_gui(b['so'], cua, dong, thay, ten)))
        elif thay and u['id'] not in quan_ly:
            gui.append(('ban_len', u['id'], f"Bản {b['so']} có {len(thay)} thay đổi ở phần bạn dùng", '\n'.join(_than(thay, ten)), _duong(thay[0][1][0]), 'Mở xem', f"ban-len:{b['so']}"))
    if hong and bd > _cu(CHO):
        return False  # dự án vừa mở lại chưa kịp trả lời: để vòng sau, không báo thiếu người
    _luu('xong', bd)  # ghi trước khi gửi: tắt máy giữa chừng thì thà sót còn hơn báo đôi
    with ghi() as d:
        d.executemany('UPDATE yc_muc SET bao=? WHERE id=?', [(bay_gio(), r['id']) for ds in yc.values() for r in ds])
    nguoi_gui = {g[1] for g in gui if g[0] == 'yc_kq'}
    if con := set(quan_ly) - nguoi_gui:
        chu = [c for c in (tach(d)[0] for d in b['moi'][:8])]
        thong_bao.bao('cong_ty', con, f"CRM đã lên bản {b['so']}", '\n'.join([b['tom'], *('- ' + c for c in chu)]), '', '', 'Bản mới CRM', khoa=f"golive-{b['so']}")
    for loai, uid, tieu, nd, duong, nut, khoa in gui:
        thong_bao.bao(loai, [uid], tieu, nd, duong, nut, 'Bản mới CRM', khoa=khoa)
    return True


def con_loi(khoa):
    """Đường của nút Còn lỗi trên tin người gửi, '' là tin khác."""
    m = re.fullmatch(r'ban-len:[\d.]+:([\d.]+)', khoa or '')
    return '' if not m else yc_nv.MAN_CUA_TOI + (f'&loi={m[1]}' if '.' not in m[1] else '&tt=xong')
