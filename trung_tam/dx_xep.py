"""Ghép chứng cứ, xếp mức quan trọng và gắn nhãn cho từng đề xuất. Luật xếp nằm cả ở muc(), màn hiện đúng lý do đã xếp.

Rất quan trọng: có từ hai căn cứ, và người dùng đang chịu với một số đo ở mức nặng, hoặc chủ dự án đang chịu với hai số đo ở mức nặng.
Quan trọng: có số đo ở mức nặng; có số đo vượt mốc mà người dùng đang chịu; hoặc từ hai căn cứ trong đó có số đo. Nên làm: còn lại.
Câu hỏi trong Sổ đếm theo từ khóa nên chỉ là dấu hiệu, một mình nó không đưa đề xuất lên khỏi mức Nên làm."""
import re

from . import dx_bai as D, dx_do, kinh_nghiem as K, nen, tri_thuc as T, yc_duyet as Y
from .nen import bay_gio, rows

MUC = {'rat': 'Rất quan trọng', 'quan': 'Quan trọng', 'nen': 'Nên làm'}
IT_CAU, NHIEU_CAU = 2, 15  # từ hai câu hỏi mới tính là một căn cứ; từ chừng này câu thì gắn nhãn hỏi nhiều lần
MA = 'Mã đề xuất: '  # dòng ghi trong mô tả việc để nhận lại đúng đề xuất, kể cả khi tiêu đề bị sửa
MOC = 'Số lúc đề xuất: '  # dòng ghi trong mô tả việc, để sau này so trước và sau
CHIU = {'dung': 'người dùng đang chịu', 'chu': 'bạn đang chịu', 'doi': 'chỉ đội làm phần mềm chịu'}
MO = ('moi', 'tam', 'hang', 'gui')


def muc(ai, can):
    """(mức, lý do). can: các căn cứ đã vượt mốc."""
    so, nang = [c for c in can if c['loai'] == 'do'], [c for c in can if c['nang']]
    if nang and len(can) >= 2 and (ai == 'dung' or ai == 'chu' and len(nang) >= 2):
        return 'rat', f'{len(can)} căn cứ vượt mốc, {len(nang)} ở mức nặng, và {CHIU[ai]}'
    if nang:
        return 'quan', f'{len(nang)} số đo ở mức nặng, ' + ('mới có một căn cứ' if len(can) < 2 else CHIU[ai])
    if so and ai == 'dung':
        return 'quan', f'Có số đo vượt mốc và {CHIU[ai]}'
    if so and len(can) >= 2:
        return 'quan', f'{len(can)} căn cứ vượt mốc, chưa số đo nào ở mức nặng'
    return 'nen', 'Mới có một số đo vượt mốc, chưa nặng' if so else 'Mới có câu hỏi trong Sổ, chưa có số đo'


def _can_cu(r, do, moc):
    """(căn cứ đã vượt mốc, số đo đã xem mà chưa vượt, tên số đo chưa đọc được)"""
    can, duoi, thieu = [], [], []
    for k in r['do']:
        ten, ky, tu, nang, vi, nguon, link = dx_do.SO_DO[k]
        if k not in do:
            thieu.append(ten)
            continue
        c = {'loai': 'do', 'ten': ten, 'so': do[k]['so'], 'ky': ky, 'moc': tu, 'muc_nang': nang, 'vi': vi, 'nguon': nguon, 'link': '#' + link, 'vd': [{'chu': T.che(v)} for v in do[k]['vd']], 'nang': do[k]['so'] >= nang, 'truoc': moc.get(ten)}
        (can if c['so'] >= tu else duoi).append(c)
    if r['hoi']:
        ds = T._tim_dong(r['hoi'])
        if len(ds) >= IT_CAU:
            can.append({'loai': 'hoi', 'ten': 'Câu đã hỏi, đã giao về chuyện này', 'so': len(ds), 'ky': 'Từ đầu Sổ', 'moc': IT_CAU, 'muc_nang': None, 'vi': 'Đếm theo từ khóa nên có thể nhầm vài câu, chỉ coi là dấu hiệu', 'nguon': 'Sổ yêu cầu', 'link': '#so-yeu-cau',
                        'vd': [{'chu': d['hoi'], 'luc': d['luc'], 'link': d['link']} for d in T._can_cu(ds)], 'nang': False, 'truoc': None})
    return can, duoi, thieu


def nhan(r, can, duoi, thieu, tt):
    """Nhãn phụ cạnh mức quan trọng: [chữ, kiểu]."""
    ra = []
    if tt == 'xong' and any(c['loai'] == 'do' for c in can):
        ra.append(['Đã làm, số chưa hết', 'xau'])
    elif tt == 'xong' and thieu:  # nguồn đo đang hỏng thì không kết luận là đã hết
        ra.append(['Đã làm, chưa đo lại được', ''])
    elif tt == 'xong' and duoi:
        ra.append(['Đã làm, số đã hết', 'tot'])
    if r['ai'] == 'dung' and any(c['nang'] for c in can):
        ra.append(['Người dùng đang gặp', 'xau'])
    if any(c['loai'] == 'hoi' and c['so'] >= NHIEU_CAU for c in can):
        ra.append(['Hỏi nhiều lần', ''])
    if r['cong'] == 'nho':
        ra.append(['Ít công', 'tot'])
    if r.get('rieng'):
        ra.append(['Cần bạn duyệt kỹ', 'chu-y'])
    if r.get('chung'):
        ra.append(['Mọi dự án cùng hưởng', ''])
    if len(can) == 1:
        ra.append(['Căn cứ còn ít', ''])
    return ra


def _moc_cu(hoi):
    """{tên số đo: số} đã ghi trong mô tả việc lúc đề xuất."""
    dong = next((d[len(MOC):] for d in hoi.split('\n') if d.startswith(MOC)), '')
    return {m[1]: int(m[2]) for p in dong.split('; ') if (m := re.fullmatch(r'(.+) (\d{1,9})\.?', p.strip()))}


def mo_ta(r, ly, can):
    """Chữ điền sẵn khi đưa vào Sổ: người nhận việc đọc là đủ căn cứ, không phải mở lại màn này."""
    do = [c for c in can if c['loai'] == 'do']
    y, nguon, link = D.CO_SO[r['co']]
    dong = [r['lam'], f"Vì sao: {ly}.", *(f"- {c['ten']}: {c['so']}, {c['ky'].lower()}. Nguồn: {c['nguon']}." for c in can), f"Không làm thì: {r['rui']}", f"Xong khi: {r['dich']}", f"Hiện có: {r['vi']}", f'Cơ sở: {y} ({nguon}, {link})']
    vd = [f"- {v['chu']}" for c in do for v in c['vd'][:2]]
    moc = [MOC + '; '.join(f"{c['ten']} {c['so']}" for c in do)] if do else []
    while vd and len('\n'.join([*dong, 'Ví dụ:', *vd, *moc])) > 1700:
        vd.pop()
    return '\n'.join([*dong, *(['Ví dụ:', *vd] if vd else []), *moc, MA + r['ma']])


def _so_viec():
    """(việc đã tạo từ đề xuất theo mã hoặc tiêu đề, việc mới nhất thắng; việc đang mở để tìm trùng ý)"""
    het = Y._da_xong()
    ds = rows(nen.db().execute("SELECT id,tieu,hoi,tt,doi,luc FROM yc_muc WHERE tt<>'xoa' ORDER BY id"))
    for r in ds:
        r['tt'] = 'xong' if r['tt'] in ('hang', 'gui') and r['id'] in het else r['tt']
    theo = {r['tieu']: r for r in ds if r['tieu']} | {m[1]: r for r in ds if (m := re.search(f'^{MA}([a-z-]+)$', r['hoi'], re.M))}
    return theo, [(r, K.bo_dau((r['tieu'] or '') + ' ' + r['hoi'].split('\n')[0])) for r in ds if r['tt'] in MO]


def _viec(r):
    return {'ma': Y.ma(r['id']), 'tt': r['tt'], 'ten': Y.TT.get(r['tt'], 'Đang chờ')}


def danh_sach():
    do, (theo, mo) = dx_do.do(), _so_viec()
    ra, chua = [], []
    for r in D.DE_XUAT:
        cu = theo.get(r['ma']) or theo.get(r['ten'])
        can, duoi, thieu = _can_cu(r, do, _moc_cu(cu['hoi']) if cu else {})
        giu = cu and cu['tt'] != 'loai'  # đã thành việc thì giữ thẻ để còn so trước và sau
        if not giu and (not can or r.get('sua') and not any(k['loai'] == 'do' for k in can)):
            chua.append({'ten': r['ten'], 'nhom': r['nhom'], 'ly': 'Chưa đo được: ' + ', '.join(t[0].lower() + t[1:] for t in thieu) if thieu else 'Số đo đang dưới mốc' if duoi else 'Chưa có câu hỏi nào về chuyện này'})
            continue
        m, ly = muc(r['ai'], can) if not giu or any(k['loai'] == 'do' for k in can) else ('nen', 'Chưa đo lại được' if thieu else 'Số đo đã xuống dưới mốc' if duoi else 'Chưa có số đo')
        trung = [] if cu and cu['tt'] in MO else [_viec(v) for v, chu in mo if r['viec'] and re.search(r['viec'], chu) and v is not cu][:3]
        y, nguon, link = D.CO_SO[r['co']]
        ra.append({k: r[k] for k in ('ma', 'nhom', 'ten', 'lam', 'duoc', 'rui', 'vi', 'dich')} | {
            'cong': D.CONG[r['cong']], 'ai': D.AI[r['ai']], 'muc': m, 'ly': ly, 'nhan': nhan(r, can, duoi, thieu, cu['tt'] if cu else ''), 'can': can, 'duoi': duoi, 'thieu': thieu, 'co_so': {'y': y, 'nguon': nguon, 'link': link},
            'viec': _viec(cu) if cu else None, 'trung': trung, 'mo': mo_ta(r, ly, can)})
    hang = list(MUC)
    ra.sort(key=lambda r: (bool(r['viec'] and r['viec']['tt'] == 'loai'), hang.index(r['muc']), -sum(c['nang'] for c in r['can']), -len(r['can']), -max((c['so'] for c in r['can']), default=0), r['ma']))
    return {'ds': ra, 'chua': chua, 'nhom': [[k, t] for k, t in D.NHOM], 'muc': [[k, t] for k, t in MUC.items()], 'luc': bay_gio()[:16]}


T.PHAN['de-xuat'] = danh_sach
