"""Giao Claude sửa chức năng đang lỗi hoặc đang chậm: hướng xử lý từng bước, rủi ro, sửa xong thử lại gì, câu giao việc soạn sẵn.
Chỉ dành cho việc đang hỏng thật. Tái cấu trúc thì không giao lẻ, đi theo kế hoạch tổng thể ở ct_ke_hoach.py. CRM không tự sửa mã, không tự chạy Claude."""
import os
import re

from . import cau_truc_da as C, ct_phan_tich as P, goi_thue, nen, so_yeu_cau as S, yc_duyet as Y, yc_sua as YS
from .cau_truc import _co
from .nen import Loi, chuoi, route, rows

THU_TU = ('cn_loi', 'cn_cham')
HOI_TRUOC = re.compile(r'(quyen|tai_khoan|luong|an_ninh|cua_vao|doi_tac|khach_thue|gioi_thieu|/gt_|goi_thue|goi_ban|len_ban|so_yeu_cau|/chay\.py|/fb_)')  # đụng quyền, lương, tiền, cửa vào
CAO, VUA, NHIEU, DAU = 25, 8, 8, 'tay:ct:'
RUI = {'cao': 'Cao', 'vua': 'Vừa', 'thap': 'Thấp'}


def _xep(k):
    return THU_TU.index(k) if k in THU_TU else 99


def _gop(viec):
    """Cùng một phép thì gộp thành một bước, kèm mọi chỗ."""
    ra = {}
    for v in sorted(viec, key=lambda r: _xep(r['k'])):
        o = ra.setdefault(v['k'], dict(k=v['k'], ten=v['ten'], lam=v['lam'], cho=[]))
        if v['cho'] not in o['cho']:
            o['cho'].append(v['cho'])
    return list(ra.values())


def cua_cn(d, ma, man):
    """(chức năng, việc, tệp) của một chức năng: đường đang hỏng, đường chậm, lỗi trong Sổ lỗi, rồi tới chỗ yếu của tệp nó chạy qua."""
    (_, ten, _), ds = C._tim(d, ma)
    m = next((m for m in ds if m['id'] == man), None)
    if not m:
        raise Loi('Dự án này không có chức năng đó', 404)
    s, f, viec, teps = C.do(), None, [], set()
    f = C.gon(d, s, ma, m)
    for p in m['duong']:
        for k in P.khoa_duong(d, m, p):
            r, v = s['duong'].get(('trung-tam' if ma == 'tt' else ma, C._ten_do(k))) or {}, d['chay'][k]
            cho = f"{k.split(' ', 1)[1]}, {v['tep']} dòng {v['dong']}"
            if r.get('hong'):
                viec.append(dict(k='cn_loi', ten='Đường API đang hỏng', lam='Tìm vì sao hỏng, sửa đúng chỗ và thêm phép kiểm dựng lại lỗi đó.', cho=f"{cho}: hỏng {r['hong']} trong {r['lan']} lượt"))
            if r.get('lan', 0) >= 20 and (r.get('p95') or 0) > C.suc_khoe.CHAM:
                viec.append(dict(k='cn_cham', ten='Đường API trả lời chậm', lam='Đo xem chậm ở câu hỏi dữ liệu hay chờ nơi khác. Gộp câu hỏi, nhớ kết quả ít đổi. Chờ nơi khác thì đưa ra chạy nền.', cho=f"{cho}: lúc chậm {r['p95']} ms"))
            if r.get('hong') or (r.get('p95') or 0) > C.suc_khoe.CHAM:
                teps |= {v['tep']}
    for r in C._loi_cua(s, ma, m, set(m['duong']))[:5]:  # không chép câu lỗi: có thể lẫn dữ liệu, xem ở Sổ lỗi theo số
        if r['muc'] != 'loi':  # báo chậm, cảnh báo: không phải lỗi phần mềm
            viec.append(dict(k='cn_cham', ten='Báo chậm, cảnh báo trong Sổ lỗi', lam='Mở Sổ lỗi theo số này, xem chậm ở câu hỏi dữ liệu hay chờ nơi khác.', cho=f"Mục số {r['id']}, {r['loai']}, gặp {r['lan']} lần"))
            continue
        viec.append(dict(k='cn_loi', ten='Lỗi chưa sửa trong Sổ lỗi', lam='Mở Sổ lỗi theo số này, dựng lại lỗi rồi sửa, thêm phép kiểm.', cho=f"Lỗi số {r['id']}, {r['loai']}, gặp {r['lan']} lần"))
    return f, ten, _gop(viec), teps | {m['tep']}


def _ngan(v):
    return v['ten'] + ('' if len(v['cho']) < 2 else f" ({len(v['cho'])} chỗ)")


def lap(d, loai, muc):
    """Hướng xử lý của một mục: {khoa, tieu, hien, viec, rui, vi_rui, hoi_truoc, thu_lai, kiem, hoi, uu}."""
    if loai == 'cn':
        ma, _, man = muc.partition('|')
        f, ten, viec, teps = cua_cn(d, ma, man)
        tieu, hien = f"{f['ten']} ({ten})", [f"{f['goi']} lượt gọi trong {C.NGAY} ngày, hỏng {f['hong']} lượt, {f['loi']} lỗi chưa sửa" + (f", {f['bao']} lần báo chậm hoặc cảnh báo" if f['bao'] else '') + (f", lúc chậm {f['cham']} ms" if f['cham'] else '')]
    elif loai == 'da':
        (_, ten, _), man = C._tim(d, muc)
        s = C.do()
        xau = sorted((f for f in (C.gon(d, s, muc, m) for m in man) if f['tt'] in ('loi', 'cham')), key=lambda f: (f['tt'] != 'loi', -f['hong'] - f['loi'], -f['cham']))
        viec, teps = [], set()
        for f in xau[:NHIEU]:
            _, _, v, t = cua_cn(d, muc, f['id'])
            viec += [dict(k=r['k'], ten=r['ten'], lam=r['lam'], cho=c) for r in v if r['k'] in ('cn_loi', 'cn_cham') for c in r['cho'][:3]]
            teps |= t
        viec, tieu, hien = _gop(viec), f'Chức năng đang lỗi hoặc chậm của {ten}', [f"{len(xau)} chức năng: " + ', '.join(f['ten'] for f in xau[:NHIEU])] if xau else []
    else:
        raise Loi('Mục cần xem chưa đúng')
    return _ghep(d, f'{loai}:{muc}', tieu, hien, viec, teps)


def _ghep(d, khoa, tieu, hien, viec, teps):
    teps = {t for t in teps if t in d['tep']}
    noi = max((d['tep'][t]['noi'] for t in teps), default=0)
    truoc = sorted(t for t in teps if HOI_TRUOC.search(t))
    rui = 'cao' if noi >= CAO or truoc else 'vua' if noi >= VUA or len(teps) > 3 else 'thap'
    vi = ('Đụng phần quyền, lương, tiền hoặc cửa vào. Claude phải hỏi bạn trước khi đưa lên.' if truoc else f'Có tệp {noi} nơi dựa vào, phải chạy trọn bộ kiểm.' if noi >= CAO else f'Có tệp {noi} nơi dựa vào.' if rui == 'vua' and noi >= VUA else f'Đụng {len(teps)} tệp.' if rui == 'vua' else 'Ít nơi dựa vào, sửa gọn trong tệp.')
    thu = list(dict.fromkeys(m['ten'] for m in d['man'] if P.tep_cua(d, m) & teps))
    kiem = sorted({os.path.basename(k) for v in d['chay'].values() if v['tep'] in teps for k in v['kiem']})
    dong = [f'Sửa chỗ đang hỏng: {tieu}.', *hien, 'Việc cần làm, theo thứ tự:']
    for i, v in enumerate(viec, 1):
        dong.append(f"{i}. {_ngan(v)}. {v['lam']}")
        dong.append('   Ở: ' + '; '.join(v['cho'][:6]) + (f"; và {len(v['cho']) - 6} chỗ nữa ở thẻ Cấu trúc mã" if len(v['cho']) > 6 else ''))
    cuoi = ['Chỉ sửa đúng chỗ hỏng hoặc chậm, không tái cấu trúc kèm theo. Giữ nguyên cách chạy và dạng trả về. Chỗ nào xem lại thấy đang đúng thì để nguyên, ghi lý do vào Sổ yêu cầu.',
            f"Kiểm lại: {', '.join(kiem[:6]) or 'chưa có phép kiểm, viết thêm trước khi sửa'}. Thử lại: {', '.join(thu[:8]) or 'không màn nào dùng trực tiếp'}.", *(['Hỏi chủ dự án trước khi đưa lên: có tệp về quyền, lương, tiền hoặc cửa vào.'] if truoc else [])]
    than, duoi = '\n'.join(dong), '\n' + '\n'.join(cuoi)
    if len(than) + len(duoi) > Y.DAI - 20:
        than = than[:Y.DAI - 24 - len(duoi)].rsplit('\n', 1)[0]
    return dict(khoa=khoa, tieu=tieu, hien=hien, viec=viec, rui=rui, ten_rui=RUI[rui], vi_rui=vi, hoi_truoc=bool(truoc), thu_lai=thu[:12], so_thu=len(thu), kiem=kiem[:8], hoi=than + duoi if viec else '', uu=1 if any(v['k'] == 'cn_loi' for v in viec) else 3)


# ---------- Việc đã giao ----------
def da_giao():
    """{khoa: {id, ma, tt, ten_tt}} việc gần nhất của từng mục, bỏ việc đã loại trừ. tt xong thì được giao lại."""
    xong, ra = Y._da_xong(), {}
    for r in rows(nen.db().execute("SELECT id,khoa,tt FROM yc_muc WHERE khoa LIKE ? AND tt NOT IN('xoa','loai') ORDER BY id DESC LIMIT 500", (DAU + '%',))):
        tt = 'xong' if r['id'] in xong and r['tt'] in ('hang', 'gui') else r['tt']
        ra.setdefault(r['khoa'][len(DAU):].rsplit('#', 1)[0], dict(id=r['id'], ma=Y.ma(r['id']), tt=tt, ten_tt=Y.TT[tt]))
    return ra


def _dau_cho(c):
    """Mẫu tìm một chỗ hỏng trong câu của việc khác: đúng đường, đúng tệp, đúng kiểu (hỏng hay chậm). Số dòng đổi theo bản nên không so."""
    m = re.match(r'(.+?, \S+ dòng )\d+: (hỏng|lúc chậm)', c)
    return re.compile(r'(?<![\w/])' + (re.escape(m[1]) + rf'\d+: {m[2]}' if m else re.escape(c.split(', ')[0]) + ','))


def nam_trong(r):
    """Việc đang mở đã nêu đủ mọi chỗ hỏng của mục này, cùng dự án. None là còn chỗ chưa ai giao.
    Một đường API hỏng hiện ở nhiều màn, không có phần này thì mỗi màn thành một việc và đội sửa đi sửa lại một chỗ."""
    ma = r['khoa'].partition(':')[2].partition('|')[0]
    cho = [_dau_cho(c) for v in r['viec'] for c in v['cho']]
    if not cho:
        return None
    con = {v['id']: v for k, v in da_giao().items() if v['tt'] != 'xong' and k.partition(':')[2].partition('|')[0] == ma}
    for m in nen.db().execute(f"SELECT id,hoi FROM yc_muc WHERE id IN({','.join('?' * len(con))}) ORDER BY id", tuple(con)):
        if all(c.search(m['hoi']) for c in cho):
            return con[m['id']]
    return None


def chan_khach():
    if goi_thue.LA_KHACH:
        raise Loi('Không có phần này', 404)


def co_khoa(x):
    """Đã có khóa để Claude trên cloud tự lấy việc chưa."""
    from .yc_tu_xa import DOC
    return bool(DOC.tinh_trang(x).get('co'))


def _muc(nguon):
    chan_khach()
    return chuoi(nguon.get('loai'), 10), chuoi(nguon.get('muc'), 200)


@route('GET', '/tt/api/cau-truc/sua', vai=('chu',))
def xem(x):
    """?loai=cn|da&muc -> hướng xử lý của mục đó kèm `da` nếu đã giao, `giao` nếu người xem được giao việc. Không có loai -> {giao, da}."""
    loai, muc = _muc(x.q)
    giao = S.duoc_xem(x.user)
    da = da_giao() if giao else {}
    if not loai:
        return dict(giao=giao, da=da)
    d, _ = _co()
    r = lap(d, loai, muc)
    return r | dict(giao=giao, da=da.get(r['khoa']))


@route('POST', '/tt/api/cau-truc/sua', vai=('chu',))
def giao(x):
    """{loai, muc, hoi, uu} -> {id, ma, khoa_doc: Claude trên cloud tự lấy được việc chưa}. Bấm giao là duyệt, việc vào ngăn Chờ đội nhận."""
    Y._quyen(x)
    loai, muc = _muc(x.body)
    d, _ = _co()
    r = lap(d, loai, muc)
    if not r['viec']:
        raise Loi('Mục này đang không có gì cần sửa')
    cu = da_giao().get(r['khoa'])
    if cu and cu['tt'] != 'xong':
        raise Loi(f"Mục này đã giao rồi, mã {cu['ma']}, {cu['ten_tt'].lower()}", 409)
    if co := nam_trong(r):
        raise Loi(f"Chỗ hỏng này đã nằm trong việc {co['ma']}, {co['ten_tt'].lower()}. Không cần giao thêm", 409)
    return YS.them(x.user['id'], YS._hoi(x.body.get('hoi')), YS._uu(x.body.get('uu')), 'hang', DAU + r['khoa']) | {'khoa_doc': co_khoa(x)}
