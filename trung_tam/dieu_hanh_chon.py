"""Màn Điều hành, phần luật: câu kết luận và Nên xử lý trước. Chỉ nhận số dieu_hanh.py đã lấy về, không đọc kho, không hỏi dự án, không gọi AI.

Câu kết luận chỉ nói vượt hay hụt bao nhiêu và dự án nào kéo nhiều nhất, không nói vì sao. Còn dự án thiếu số, chưa đặt mục tiêu, hoặc tháng mới qua ít ngày thì nói đúng điều đó, không kết luận.
Thứ tự việc: số liệu hỏng, rồi việc đang chặn người dùng, rồi việc có số tiền (nhiều tiền trước), cuối cùng là việc chờ bạn. Không nguồn nào có số tiền thì để trống, không ước thêm."""
from . import bao_sang_chon as chon
from .kiem_so_viec import VIEC_DA, VIEC_TT
from .toan_canh import tien

SO_VIEC, NGAY_IT = 5, 3  # số việc hiện; dưới ngần này ngày đã qua thì dự báo còn lệch nhiều, cùng mốc với Tổng quan và Báo cáo sáng
CACH_XEP = ('Số liệu hỏng đứng trước, vì số sai thì quyết sai.', 'Rồi tới việc đang chặn người dùng: lỗi gặp hôm nay, khóa bị từ chối. Mục Sức khỏe hệ thống báo nguy đứng cùng nhóm này.',
            'Rồi tới việc có số tiền, nhiều tiền đứng trước.', 'Cuối cùng là việc đang chờ bạn duyệt hoặc xem lại.')
BAC = ('Số liệu hỏng', 'Chặn người dùng', 'Tiền', 'Chờ bạn')


def gio(luc):
    return f'{luc[11:16]} ngày {chon.ngay_ngan(luc)}' if luc else ''


def _ke(ds):
    return ds[0] if len(ds) == 1 else ', '.join(ds[:-1]) + ' và ' + ds[-1]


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
    thieu = list(dict.fromkeys([d['ten'] for d in tre] + t['chua_du'] + (t['chua_bao'] if t['du_bao'] is None else [])))
    if thieu:
        moi = [f"{d['ten']} mới có số tới {gio(d['luc'])}" if d['luc'] else f"{d['ten']} chưa gửi số lần nào" for d in tre]
        return ra('thieu', f'Chưa đủ số để kết luận tháng này, thiếu {_ke(thieu)}', '. '.join(moi) + '.' if moi else 'Dự án chưa đủ ngày có số để dự báo.')
    chua_dat = [ten[r['ma']] for r in bat if r['muc_tieu'] is None]
    if chua_dat:
        return ra('thieu', 'Chưa biết tháng này vượt hay hụt, ' + ('chưa dự án nào đặt mục tiêu' if len(chua_dat) == len(bat) else f'{_ke(chua_dat)} chưa đặt mục tiêu'), f"Dự báo cả tháng là {tien(t['du_bao'])}. Đặt mục tiêu ở Tổng quan.")
    lech = t['du_bao'] - t['muc_tieu']
    so = f"Dự báo {tien(t['du_bao'])}, mục tiêu {tien(t['muc_tieu'])}"
    if da_qua < NGAY_IT:
        return ra('som', f"{thang} mới qua {da_qua} ngày, còn sớm để kết luận" if da_qua else f'{thang} vừa bắt đầu, còn sớm để kết luận', f'{so}. Dự báo mấy ngày đầu còn lệch nhiều.', lech)
    rieng = sorted(((r['du_bao'] - r['muc_tieu'], ten[r['ma']]) for r in bat if r['du_bao'] is not None), key=lambda r: r[0])
    hut, vuot = [r for r in rieng if r[0] < 0], [r for r in rieng if r[0] > 0][::-1]
    if not lech:
        return ra('dat', f'{thang} dự kiến vừa đúng mục tiêu', so + '.', 0)
    if lech < 0:
        return ra('hut', f'{thang} dự kiến hụt {tien(-lech)}, {hut[0][1]} kéo xuống nhiều nhất', f'{so}. Riêng {hut[0][1]} thiếu {tien(-hut[0][0])} so với mục tiêu của mình.' + (f' {vuot[0][1]} vượt {tien(vuot[0][0])}.' if vuot else ''), lech)
    return ra('vuot', f'{thang} dự kiến vượt {tien(lech)}, {vuot[0][1]} kéo lên nhiều nhất', f'{so}.' + (f' Riêng {hut[0][1]} còn thiếu {tien(-hut[0][0])}.' if hut else ' Không dự án nào thiếu.'), lech)


# ---------- Nên xử lý trước ----------
def _so_lieu(p):
    """Dự án chưa gom số, rồi phép kiểm số liệu mức nguy đang lệch. Dự án chưa gom thì các chỗ lệch của nó nằm chung một gốc, không nêu thêm."""
    tre = set()
    for d in p['thang'].get('du_an', ()):
        if d['tre']:
            tre.add(d['ma'])
            chet = not d['chay']
            sao = 'Dự án đang không chạy, người dùng không vào được' if chet else 'Dự án vẫn chạy nhưng Trung tâm chưa lấy được số mới'
            yield {'ten': f"Gom lại số của {d['ten']}", 'vi_sao': f"{sao}. Số mới có tới {gio(d['luc'])}." if d['luc'] else f'{sao}. Chưa lấy được số lần nào.', 'nguon': 'Tổng quan', 'duong': '#du-an' if chet else '#tong-quan', 'nut': 'Mở dự án' if chet else 'Mở Tổng quan', 'da': d['ma']}
    gom = {}
    for l in p['so_lieu'].get('nguy', ()):
        if l['ma'] in (*VIEC_TT, *VIEC_DA) and l['da'] not in tre:
            gom.setdefault(l['da'], []).append(l)
    for da, ds in gom.items():
        dau = max(ds, key=lambda l: (l['tien'] or 0, l['so'] or 0))
        yield {'ten': dau['ten'] + (f", {dau['ten_da']}" if da else ''), 'vi_sao': f"{dau['so'] or 0} dòng đang lệch" + (f', cùng {len(ds) - 1} phép kiểm khác cũng báo cần xử lý ngay.' if len(ds) > 1 else ', mức cần xử lý ngay.'),
               'tien': abs(dau['tien']) if dau['tien'] else None, 'chu': 'liên quan' if dau['tien'] else '', 'nguon': 'Số liệu', 'duong': f"#kiem-so?da={da or 'tt'}&tt=lech", 'nut': 'Xem chỗ lệch', 'da': da}


def _chan(p):
    for r in sorted(p['loi'].get('hom_nay', ()), key=lambda r: (-r['nguoi'], -r['so'], r['ma'])):
        yield {'ten': f"Sửa lỗi phần mềm ở {r['ten']}", 'vi_sao': f"{r['so']} lỗi chưa sửa vừa gặp lại hôm nay" + (f", lỗi nhiều nhất có {r['nguoi']} người gặp." if r['nguoi'] else '.'), 'nguon': 'Sổ lỗi', 'duong': f"#so-loi?ma={r['ma']}", 'nut': 'Mở Sổ lỗi', 'da': r['ma']}
    k = p['khoa']
    if k.get('nguy'):
        yield {'ten': f"Làm lại {len(k['nguy'])} khóa kết nối đang hỏng", 'vi_sao': ', '.join(k['nguy'][:3]) + (f" và {len(k['nguy']) - 3} khóa khác" if len(k['nguy']) > 3 else '') + '. Hỏng khóa thì số liệu hoặc tin nhắn ngừng về.', 'nguon': 'Kết nối và khóa', 'duong': '#khoa-ket-noi', 'nut': 'Mở chỗ sửa', 'da': ''}
    for v in p['he'].get('nguy', ()):
        yield {'ten': v['ten'], 'vi_sao': v['ct'].rstrip('.') + '.', 'nguon': 'Sức khỏe hệ thống', 'duong': v['man'], 'nut': 'Xem cách xử lý', 'da': '', 'ten_bac': 'Máy chủ báo nguy'}


def _tien(p, da_qua, da_so):
    """Việc của Báo cáo sáng hôm nay, giữ nguyên số tiền ở đó. Dự án nào báo cáo chưa nói tới doanh số mà dự báo thiếu mục tiêu thì thêm một dòng, bằng đúng luật của Báo cáo sáng."""
    ds, co = [], set()
    for v in p['sang'].get('viec', ()):
        if v['loai'] == 'doanh_so':
            co.add(v['da'])
        if not (v['duong'].startswith('#kiem-so') and v['da'] in da_so):
            ds.append({'ten': f"{v['cau']}, {v['ten_da']}", 'vi_sao': f"Chưa chốt: {v['chua_chot']}." if v['chua_chot'] else 'Tính trên các ngày đã trọn.', 'tien': v['tien'], 'chu': v['chu'], 'nguon': 'Báo cáo sáng', 'duong': v['duong'], 'nut': v['nut'], 'da': v['da']})
    theo = {r['ma']: r for r in (p['thang'].get('thang') or {}).get('theo', ())}
    for d in p['thang'].get('du_an', ()):
        t = theo.get(d['ma'])
        if t and not d['tre'] and not t['tat'] and d['ma'] not in co:
            for _, cau, so, chu, duong, nut, _ in chon._tu_so(d, {}, {}, t, da_qua, '', lambda *a: ''):
                ds.append({'ten': f"{cau}, {d['ten']}", 'vi_sao': f"Dự báo {tien(t['du_bao'])}, mục tiêu {tien(t['muc_tieu'])}.", 'tien': round(so), 'chu': chu, 'nguon': 'Tổng quan', 'duong': duong, 'nut': nut, 'da': d['ma']})
    return sorted(ds, key=lambda v: (-v['tien'], v['da'], v['ten']))


def _cho(p):
    d, v = p['duyet'], p['doi']
    if d.get('moi'):
        yield {'ten': f"Duyệt {d['moi']} việc đang chờ", 'vi_sao': (f"{d['gap']} việc mức Gấp. " if d['gap'] else '') + 'Chưa duyệt thì đội chưa làm.', 'nguon': 'Duyệt việc', 'duong': '#so-yeu-cau?tab=duyet&ngan=moi', 'nut': 'Mở để duyệt', 'da': ''}
    if v.get('chua_doc'):
        yield {'ten': f"Xem lại {v['chua_doc']} việc đã giao mà chưa ai nhận", 'vi_sao': f"Trên {v['giao']} việc đã giao. Chưa thấy đội đọc hay ghi vào Sổ.", 'nguon': 'Vận hành', 'duong': '#van-hanh?ngay=0&o=nhan:thieu', 'nut': 'Xem từng việc', 'da': ''}


def uu_tien(p, da_qua):
    """-> {ds: tối đa SO_VIEC việc, tong: tất cả việc tìm được, cach}. Mỗi việc {bac, ten_bac, ten, vi_sao, tien|None, chu, nguon, duong, nut, da}."""
    so = list(_so_lieu(p))
    ra = [{'tien': None, 'chu': '', 'bac': b, 'ten_bac': BAC[b]} | v for b, ds in enumerate((so, _chan(p), _tien(p, da_qua, {v['da'] for v in so}), _cho(p))) for v in ds]
    return {'ds': ra[:SO_VIEC], 'tong': len(ra), 'cach': CACH_XEP}
