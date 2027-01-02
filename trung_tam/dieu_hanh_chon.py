"""Màn Điều hành, phần luật: câu kết luận và Nên xử lý trước. Chỉ nhận số dieu_hanh.py đã lấy về, không đọc kho, không hỏi dự án, không gọi AI.

Câu kết luận chỉ nói vượt hay hụt bao nhiêu và dự án nào kéo nhiều nhất, không nói vì sao. Còn dự án thiếu số, chưa đặt mục tiêu, hoặc tháng mới qua ít ngày thì nói đúng điều đó, không kết luận.
Thứ tự việc: số liệu hỏng, rồi việc đang chặn người dùng, rồi việc có số tiền (nhiều tiền trước), rồi việc mức nguy không kèm tiền, cuối cùng là việc chờ bạn.
Số liệu hỏng chỉ là dự án chưa gom số và phép trong VIEC_TT, VIEC_DA: hai con số phải bằng nhau mà khác nhau. Phép mức nguy khác nói về việc chưa làm, không phải số sai. Chỗ đang chờ đồng bộ (tt cho) không lên đây. Không nguồn nào có số tiền thì để trống, không ước thêm."""
from . import bao_sang_chon as chon
from .kiem_so_khop import GOC
from .kiem_so_viec import VIEC_DA, VIEC_TT
from .toan_canh import tien

SO_VIEC, NGAY_IT = 5, 3  # số việc hiện; dưới ngần này ngày đã qua thì dự báo còn lệch nhiều, cùng mốc với Tổng quan và Báo cáo sáng
CACH_XEP = ('Số liệu hỏng đứng trước, vì số sai thì quyết sai. Chỉ gồm dự án chưa gửi số và chỗ hai con số phải bằng nhau mà khác nhau.', 'Rồi tới việc đang chặn người dùng: lỗi gặp hôm nay, khóa bị từ chối. Mục Sức khỏe hệ thống báo nguy đứng cùng nhóm này.',
            'Rồi tới việc có số tiền, nhiều tiền đứng trước.', 'Rồi tới việc Số liệu báo phải xử lý ngay mà không kèm số tiền.', 'Cuối cùng là việc đang chờ bạn duyệt hoặc xem lại.')
DICH = '#tong-quan?ky=thang'  # đường dẫn của việc dự báo thiếu mục tiêu trong bao_sang_chon._tu_so
NGUON = {'Số liệu': 'so_lieu', 'Tổng quan': 'thang', 'Báo cáo sáng': 'sang', 'Sổ lỗi': 'loi', 'Kết nối và khóa': 'khoa', 'Sức khỏe hệ thống': 'he', 'Duyệt việc': 'duyet', 'Vận hành': 'doi'}  # tên nguồn -> mã phần
BAC = ('Số liệu hỏng', 'Chặn người dùng', 'Tiền', 'Cần xử lý ngay', 'Chờ bạn')

CHAY, TAI = 'Dự án đang chạy', 'Lỗi phần mềm chưa sửa'  # tên hai mục của suc_khoe.soi có thể trùng với dòng riêng ở đây
SO_SAI = (*VIEC_TT, *VIEC_DA)  # phép nói số sai


def gio(luc):
    return f'{luc[11:16]} ngày {chon.ngay_ngan(luc)}' if luc else ''


def _ke(ds):
    return ds[0] if len(ds) == 1 else ', '.join(ds[:-1]) + ' và ' + ds[-1]


def chua_ban(t, d):
    """Dự án đang bật, đã lấy đủ số mà chưa có đồng doanh số nào. t: dòng của toan_canh._thang, d: dòng dự án."""
    return not t['tat'] and not d['tre'] and t['du_bao'] is None and t['da'] == 0


def _dau(ds):
    """(tên, số tiền) của nơi đứng đầu danh sách [(chênh, tên)] đã xếp; số tiền viết ra bằng nhau thì nêu đủ tên. Danh sách rỗng thì ('', 0, 0)."""
    ten = [t for v, t in ds if tien(v) == tien(ds[0][0])]
    return (_ke(ten), ds[0][0], len(ten)) if ds else ('', 0, 0)


# ---------- Câu kết luận ----------
def ket_luan(p, da_qua):
    """p: phần 'thang' của dieu_hanh. da_qua: số ngày đã trọn của tháng. -> {tt: vuot|hut|dat|thieu|som, cau, phu, lech}."""
    def ra(tt, cau, phu='', lech=None):
        return {'tt': tt, 'cau': cau, 'phu': phu, 'lech': lech}
    if p['tt'] != 'ok':
        return ra('thieu', 'Chưa có số bán hàng nên chưa kết luận được', p['ly'])
    t, ten, thang = p['thang'], {d['ma']: d['ten'] for d in p['du_an']}, f"Tháng {int(p['thang']['thang'][5:])}"
    bat = [r for r in t['theo'] if not r['tat']]
    if not bat:
        return ra('thieu', 'Chưa dự án nào đang bật có doanh số nên chưa kết luận được')
    tre = [d for d in p['du_an'] if d['tre'] and d['ma'] in {r['ma'] for r in bat}]
    dong = {d['ma']: d for d in p['du_an']}
    khong = [ten[r['ma']] for r in bat if chua_ban(r, dong[r['ma']])]
    thieu = list(dict.fromkeys([d['ten'] for d in tre] + t['chua_du'] + ([n for n in t['chua_bao'] if n not in khong] if t['du_bao'] is None else [])))
    if thieu or t['du_bao'] is None:
        moi = [(f"{d['ten']} mới có số tới {gio(d['luc'])}" if d['luc'] else f"{d['ten']} chưa gửi số lần nào") + (', vừa mở lại nên đang chờ lượt lấy số' if d.get('cho_mo') else '') for d in tre]
        moi += ['Dự án chưa đủ ngày có số để dự báo'] if thieu and not tre else []
        rieng = [ten[r['ma']] for r in bat if r['du_bao'] is not None]
        moi += [f'{_ke(khong)} chưa bán nên chưa có gì để dự báo' + (f'. Dự báo riêng của {_ke(rieng)} xem ở Từng dự án' if rieng else '')] if khong else []
        return ra('thieu', 'Chưa đủ số để kết luận tháng này' + (f', thiếu {_ke(thieu)}' if thieu else '') + (f', {_ke(khong)} chưa có đơn nào' if khong else ''), '. '.join(moi) + '.' if moi else '')
    chua_dat = [ten[r['ma']] for r in bat if r['muc_tieu'] is None]
    if chua_dat:
        return ra('thieu', 'Chưa biết tháng này vượt hay hụt, ' + ('chưa dự án nào đặt mục tiêu' if len(chua_dat) == len(bat) else f'{_ke(chua_dat)} chưa đặt mục tiêu'), f"Dự báo cả tháng là {tien(t['du_bao'])}" + (f', chưa gồm {_ke(khong)} vì chưa có đơn nào' if khong else '') + '. Đặt mục tiêu ở Tổng quan.')
    lech = t['du_bao'] - t['muc_tieu']
    so = f"Dự báo {tien(t['du_bao'])}, mục tiêu {tien(t['muc_tieu'])}"
    if da_qua < NGAY_IT:
        return ra('som', f"{thang} mới qua {da_qua} ngày, còn sớm để kết luận" if da_qua else f'{thang} vừa bắt đầu, còn sớm để kết luận', f'{so}. Dự báo mấy ngày đầu còn lệch nhiều.', lech)
    rieng = sorted(((r['du_bao'] - r['muc_tieu'], ten[r['ma']]) for r in bat if r['du_bao'] is not None), key=lambda r: r[0])
    hut, vuot = [r for r in rieng if r[0] < 0], [r for r in rieng if r[0] > 0][::-1]
    (th, sh, nh), (tv, sv, nv) = _dau(hut), _dau(vuot)
    moi = lambda n: 'mỗi dự án ' if n > 1 else ''  # noqa: E731
    con = f' Riêng {th} {moi(nh)}còn thiếu {tien(-sh)}.' if hut else ' Không dự án nào thiếu.'
    if not lech:
        return ra('dat', f'{thang} dự kiến vừa đúng mục tiêu', so + '.' + (con if hut else ''), 0)
    if lech < 0:
        return ra('hut', f'{thang} dự kiến hụt {tien(-lech)}' + (f", {th} {'cùng ' if nh > 1 else ''}kéo xuống nhiều nhất" if hut else ''), f'{so}.' + (f' Riêng {th} {moi(nh)}thiếu {tien(-sh)} so với mục tiêu của mình.' if hut else '') + (f' {tv} {moi(nv)}vượt {tien(sv)}.' if vuot else ''), lech)
    return ra('vuot', f'{thang} dự kiến vượt {tien(lech)}' + (f", {tv} {'cùng ' if nv > 1 else ''}kéo lên nhiều nhất" if vuot else ''), so + '.' + con, lech)


# ---------- Nên xử lý trước ----------
def _viec_phep(l):
    """Một phép mức nguy đang lệch thành một việc."""
    return {'ten': l['ten'] + (f", {l['ten_da']}" if l['da'] else ''), 'vi_sao': f"{l['so'] or 0} dòng, mức cần xử lý ngay.", 'tien': abs(l['tien']) if l['tien'] else None, 'chu': 'liên quan' if l['tien'] else '',
            'nguon': 'Số liệu', 'duong': f"#kiem-so?da={l['da'] or 'tt'}&ma={l['ma']}", 'nut': 'Xem từng dòng', 'da': l['da'], 'luc': l.get('luc', '')}


def _phep_sang(p):
    """[(mã phép, việc)] của Báo cáo sáng lấy từ phép kiểm, chỉ khi bây giờ chưa biết phép đó ra sao. Biết rồi thì số mới ở Số liệu thay cho số lúc sáng."""
    k = p['so_lieu']
    for v in p['sang'].get('viec', ()):
        if (ma := _ma_phep(v)) and (k.get('tt') != 'ok' or v['da'] not in k['theo'] or k['theo'][v['da']]['loi']):
            yield ma, _viec_sang(v)


def _ma_phep(v):
    return v['duong'].partition('&ma=')[2] if v['duong'].startswith('#kiem-so') else ''


def _viec_sang(v):
    return {'ten': f"{v['cau']}, {v['ten_da']}", 'vi_sao': f"Chưa chốt: {v['chua_chot']}." if v['chua_chot'] else 'Tính trên các ngày đã trọn.', 'tien': v['tien'], 'chu': v['chu'], 'nguon': 'Báo cáo sáng', 'duong': v['duong'], 'nut': v['nut'], 'da': v['da']}


def _so_lieu(p):
    """Dự án chưa gom số, rồi chỗ hai con số phải bằng nhau mà khác nhau. Phép khop_gom nói đúng chuyện dự án chưa gom, đã nêu từng dự án thì không nêu lại."""
    tre = 0
    for d in p['thang'].get('du_an', ()):
        if d['tre'] and not d.get('cho_mo'):  # vừa mở lại thì chờ lượt lấy số, như màn Số liệu
            tre += 1
            chet = not d['chay']
            sao = 'Dự án đang không chạy, người dùng không vào được' if chet else 'Dự án vẫn chạy nhưng Trung tâm chưa lấy được số mới'
            yield {'ten': f"Gom lại số của {d['ten']}", 'vi_sao': f"{sao}. Số mới có tới {gio(d['luc'])}." if d['luc'] else f'{sao}. Chưa lấy được số lần nào.', 'nguon': 'Tổng quan', 'duong': '#du-an' if chet else '#tong-quan', 'nut': 'Mở dự án' if chet else 'Mở Tổng quan', 'da': d['ma']}
    ds = [_viec_phep(l) for l in p['so_lieu'].get('nguy', ()) if l['ma'] in SO_SAI and not (l['ma'] == GOC and (l['so'] or 0) <= tre)]
    yield from sorted(ds + [v for ma, v in _phep_sang(p) if ma in SO_SAI], key=lambda v: (-(v['tien'] or 0), v['da'], v['ten']))


def _da_co_dong(v, p):
    """Mục nguy v của Sức khỏe đã được nêu thành dòng riêng đủ cả chưa. So đúng việc, không so màn mở ra: ba mục cùng mở màn Dự án có thể là ba việc khác nhau."""
    if v['ten'] == CHAY:
        return set(v['ct'].removesuffix(' đang không chạy').split(', ')) <= {d['ten'] for d in p['thang'].get('du_an', ()) if d['tre'] and not d.get('cho_mo')}
    return v['ten'] == TAI and bool(p['loi'].get('tai')) and set(p['loi']['tai']) <= {r['ma'] for r in p['loi']['hom_nay']}


def _chan(p):
    for r in sorted(p['loi'].get('hom_nay', ()), key=lambda r: (-r['nguoi'], -r['so'], r['ma'])):
        yield {'ten': f"Sửa lỗi phần mềm ở {r['ten']}", 'vi_sao': f"{r['so']} lỗi chưa sửa vừa gặp lại hôm nay" + (f", lỗi nhiều nhất có {r['nguoi']} người gặp." if r['nguoi'] else '.'), 'nguon': 'Sổ lỗi', 'duong': f"#so-loi?ma={r['ma']}", 'nut': 'Mở Sổ lỗi', 'da': r['ma']}
    k = p['khoa']
    if k.get('nguy'):
        yield {'ten': f"Làm lại {len(k['nguy'])} khóa kết nối đang hỏng", 'vi_sao': ', '.join(k['nguy'][:3]) + (f" và {len(k['nguy']) - 3} khóa khác" if len(k['nguy']) > 3 else '') + '. Hỏng khóa thì số liệu hoặc tin nhắn ngừng về.', 'nguon': 'Kết nối và khóa', 'duong': '#khoa-ket-noi', 'nut': 'Mở chỗ sửa', 'da': ''}
    for v in p['he'].get('nguy', ()):
        if not _da_co_dong(v, p):
            yield {'ten': v['ten'], 'vi_sao': v['ct'].rstrip('.') + '.', 'nguon': 'Sức khỏe hệ thống', 'duong': v['man'], 'nut': 'Xem cách xử lý', 'da': '', 'ten_bac': 'Máy chủ báo nguy'}


def _sang_con_dung(p, da_qua):
    """Việc của Báo cáo sáng, trừ việc lấy từ phép kiểm. Việc về doanh số thì tính lại bằng đúng luật đó trên số lúc này: hết đúng thì bỏ, còn đúng thì lấy số mới. Chưa tính lại được thì giữ số lúc soạn."""
    k = p['thang']
    theo, tuan = {r['ma']: r for r in (k.get('thang') or {}).get('theo', ())}, k.get('tuan') or {}
    for v in p['sang'].get('viec', ()):
        if _ma_phep(v):
            continue
        r, t = _viec_sang(v) | {'loai': v['loai']}, theo.get(v['da'])
        thang, tinh = v['duong'] == DICH, None
        if thang and t:
            if not t['muc_tieu'] or t['tat'] or (t['da'] or 0) >= t['muc_tieu']:
                continue
            tinh = ({}, t) if t['du_bao'] is not None else None
        elif v['loai'] == 'doanh_so' and v['duong'].startswith('#tong-quan') and v['da'] in tuan:
            tinh = tuan, None
        if tinh:
            con = next(iter(chon._tu_so({'ma': v['da']}, {}, *tinh, da_qua, '', lambda *a: '')), None)
            if not con:
                continue
            r |= {'tien': round(con[2]), 'luc': k.get('luc', '')} | ({'vi_sao': _dich(t)} if thang else {})
        yield r


def _dich(t):
    return f"Dự báo {tien(t['du_bao'])}, mục tiêu {tien(t['muc_tieu'])}."


def _tien(p, da_qua):
    """Việc có số tiền: Báo cáo sáng hôm nay, phép mức nguy còn lại của Số liệu, dự án dự báo thiếu mục tiêu mà báo cáo chưa nói tới (bằng đúng luật của Báo cáo sáng)."""
    sang = list(_sang_con_dung(p, da_qua))
    co = {v['da'] for v in sang if v['loai'] == 'doanh_so'}
    de_xuat = {(v['da'], v['loai']) for v in sang}  # đề xuất đơn để lâu nói cùng chuyện với phép kiểm: Báo cáo sáng coi là một, ở đây cũng vậy
    ds = [{k: s for k, s in v.items() if k != 'loai'} for v in sang] + [v for ma, v in _phep_sang(p) if ma not in SO_SAI]
    ds += [_viec_phep(l) for l in p['so_lieu'].get('nguy', ()) if l['ma'] not in SO_SAI and l['tien'] and (l['da'], chon.CHU_DE_KIEM.get(l['ma'])) not in de_xuat]
    theo = {r['ma']: r for r in (p['thang'].get('thang') or {}).get('theo', ())}
    for d in p['thang'].get('du_an', ()):
        t = theo.get(d['ma'])
        if t and not d['tre'] and not t['tat'] and d['ma'] not in co:
            for _, cau, so, chu, duong, nut, _ in chon._tu_so(d, {}, {}, t, da_qua, '', lambda *a: ''):
                ds.append({'ten': f"{cau}, {d['ten']}", 'vi_sao': _dich(t), 'tien': round(so), 'chu': chu, 'nguon': 'Tổng quan', 'duong': duong, 'nut': nut, 'da': d['ma']})
    return sorted(ds, key=lambda v: (-v['tien'], v['da'], v['ten']))


def _cho(p):
    d, v = p['duyet'], p['doi']
    if d.get('moi'):
        yield {'ten': f"Duyệt {d['moi']} việc đang chờ", 'vi_sao': (f"{d['gap']} việc mức Gấp. " if d['gap'] else '') + ('Có thể còn việc chưa thấy, vì CRM chưa đọc được tài liệu yêu cầu.' if d.get('doc_loi') else 'Chưa duyệt thì đội chưa làm.'), 'nguon': 'Duyệt việc', 'duong': '#so-yeu-cau?tab=duyet&ngan=moi', 'nut': 'Mở để duyệt', 'da': ''}
    if v.get('chua_doc'):
        yield {'ten': f"Xem lại {v['chua_doc']} việc đã giao mà chưa ai nhận", 'vi_sao': (f"Trên {v['giao']} việc đã giao. " if v.get('giao') else '') + "Chưa thấy đội đọc hay ghi vào Sổ.", 'nguon': 'Vận hành', 'duong': '#van-hanh?ngay=0&o=nhan:thieu', 'nut': 'Xem từng việc', 'da': ''}


def _ngay(p):
    return [_viec_phep(l) for l in sorted(p['so_lieu'].get('nguy', ()), key=lambda l: (-(l['so'] or 0), l['da'], l['ma'])) if l['ma'] not in SO_SAI and not l['tien']]


def _moc(v, p):
    """Giờ của số trong việc này: giờ soạn với việc lấy nguyên từ Báo cáo sáng, còn lại là giờ lấy số."""
    k = p[NGUON[v['nguon']]]
    luc, soan = v.pop('luc', ''), v['nguon'] == 'Báo cáo sáng'
    return f"số lúc {gio(luc)}" if luc else f"soạn lúc {gio(k['soan_luc'])}" if soan and k.get('soan_luc') else f"số lúc {gio(k['luc'])}" if k.get('luc') and not soan else ''


def uu_tien(p, da_qua):
    """-> {ds: tối đa SO_VIEC việc, con: các việc còn lại để không việc nào bị giấu, tong, cach}. Mỗi việc {bac, ten_bac, ten, vi_sao, tien|None, chu, nguon, duong, nut, da, moc: giờ của số}."""
    ra = [{'tien': None, 'chu': '', 'bac': b, 'ten_bac': BAC[b]} | v for b, ds in enumerate((_so_lieu(p), _chan(p), _tien(p, da_qua), _ngay(p), _cho(p))) for v in ds]
    for v in ra:
        v['moc'] = _moc(v, p)
    return {'ds': ra[:SO_VIEC], 'con': ra[SO_VIEC:], 'tong': len(ra), 'cach': CACH_XEP}
