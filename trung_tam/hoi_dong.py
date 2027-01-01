"""Hội đồng phản biện của Hồ sơ sản phẩm (màn #dac-ta): mỗi phần đặc tả có ý phản biện của nhiều ghế để so với nội dung đang viết. Chủ dự án yêu cầu 01/01/2027.

Ý của hội đồng nằm ở ho-so-san-pham/hoi-dong.json trong kho mã, ý nào cũng phải có căn cứ (hàm loi). Người duyệt nhận hoặc bác, kèm lý do; tới hẹn thì chấm ý đó đúng hay sai.
Kết quả chấm tính thành điểm từng ghế. Mở vòng mới thì các ý bị bác, bị chấm sai đi kèm lời giao, để vòng sau học từ chỗ sai của vòng trước.
Cách mở một vòng, luật của từng ghế: .claude/commands/hoi-dong.md. Kho mã công khai: lỗ hổng, giá, tên khách không ghi vào tệp này."""
import functools
import json
import os
import re

from . import dac_ta as T, nen, yc_duyet as Y
from .nen import Loi, bay_gio, chuoi, ghi, nhat_ky, route, rows

TEP = os.path.join(T.NOI, 'hoi-dong.json')
KIEU = {'sai': 'Nói sai', 'thieu': 'Còn thiếu', 'rui_ro': 'Rủi ro', 'nguoc': 'Nghĩ khác', 'giu': 'Nên giữ'}
MUC = {'chan': 'Phải xong trước khi bán', 'nen': 'Nên làm sớm', 'sau': 'Để sau'}
# loại căn cứ: (tên, phải có link, độ mạnh 3 mạnh nhất)
CAN = {'nghien_cuu': ('Nghiên cứu khoa học', True, 3), 'luat': ('Văn bản luật', True, 3), 'do': ('Chạy thử, đo thật', False, 3), 'tieu_chuan': ('Tiêu chuẩn chuyên ngành', True, 3),
       'ma': ('Đọc mã phần mềm', False, 2), 'bao_cao': ('Báo cáo, tài liệu ngành', True, 2), 'ca_that': ('Ca thật của công ty khác', True, 2), 'khung': ('Khung kinh doanh', True, 2),
       'kinh_nghiem': ('Kinh nghiệm, chưa có nghiên cứu', False, 1)}
QUYET, CHAM = ('nhan', 'bac'), ('dung', 'mot_phan', 'sai')
DU_CHAM, DAI_LY = 5, 500  # dưới số ý đã chấm này thì chưa nói ghế đó đáng tin tới đâu


def khoi_tao():
    nen.db().execute("""CREATE TABLE IF NOT EXISTS dt_hd(k TEXT PRIMARY KEY, quyet TEXT NOT NULL DEFAULT '', ly TEXT NOT NULL DEFAULT '', luc TEXT NOT NULL DEFAULT '',
  cham TEXT NOT NULL DEFAULT '', cham_ly TEXT NOT NULL DEFAULT '', cham_luc TEXT NOT NULL DEFAULT '', boi INTEGER)""")


@functools.lru_cache(1)
def goc():
    with open(TEP, encoding='utf-8') as f:
        return json.load(f)


def _ngay(t):
    return isinstance(t, str) and bool(re.fullmatch(r'\d{4}-\d\d-\d\d', t)) and T._ngay(t)


def loi(h):
    """Các chỗ chưa đạt luật của hội đồng, rỗng là đạt. Ý không có căn cứ thì không được lên màn."""
    ra, ma, thay = [], T.goc()[0], set()
    for y in h['y']:
        k, can = y.get('k', '?'), y.get('can') or []
        bao = lambda t: ra.append(f'{k}: {t}')  # noqa: E731,B023
        if k in thay or not re.fullmatch(r'HD-\d{3}', k):
            bao('mã trùng hoặc sai dạng')
        thay.add(k)
        if not y.get('o') or set(y['o']) - set(ma):
            bao('phần đặc tả không có thật')
        if y.get('ghe') not in h['ghe'] or set(y.get('dong') or []) - set(h['ghe']) or y['ghe'] in (y.get('dong') or []):
            bao('ghế không có thật')
        if y.get('kieu') not in KIEU or y.get('muc') not in MUC:
            bao('kiểu hoặc mức chưa đúng')
        if any(not isinstance(y.get(t), str) or not 10 <= len(y[t]) <= 600 for t in ('y', 'sua')):
            bao('ý và đề nghị phải từ 10 tới 600 ký tự')
        if not isinstance(y.get('dang'), str) or len(y['dang']) > 300:
            bao('câu đặc tả đang viết tối đa 300 ký tự')
        if not can or any(c.get('loai') not in CAN or len(c.get('chu') or '') < 10 for c in can):
            bao('thiếu căn cứ, hoặc căn cứ chưa nói rõ')
            continue
        if any(CAN[c['loai']][1] and not str(c.get('link') or '').startswith('https://') or c.get('link') and not str(c['link']).startswith('https://') for c in can):
            bao('nghiên cứu, luật, tiêu chuẩn, báo cáo phải kèm link')
        if y['muc'] == 'chan' and max(CAN[c['loai']][2] for c in can) < 2:
            bao('chỉ dựa vào kinh nghiệm thì không được xếp là phải xong trước khi bán')
        if not isinstance(y.get('nguoc'), str) or len(y['nguoc']) < 10:
            bao('thiếu phần: ý này có thể sai khi nào')
        if (d := y.get('du')) and (not _ngay(d.get('ngay')) or len(d.get('chu') or '') < 10):
            bao('dự đoán phải kiểm được và có ngày kiểm lại')
    return ra


def _quyet():
    return {r['k']: r for r in rows(nen.db().execute('SELECT * FROM dt_hd'))}


def tat_ca():
    """-> {y, ghe, bai, vong}: ý kèm quyết định của người duyệt, ghế kèm điểm."""
    h, co, nay = goc(), _quyet(), nen.hom_nay()
    chu = {p['ma']: T.gon(p['chu']) for p in T.tat_ca()[0]}
    y = []
    for v in h['y']:
        r = co.get(v['k'])
        y.append({**v, 'can': sorted(({**c, 'ten': CAN[c['loai']][0], 'manh': CAN[c['loai']][2]} for c in v['can']), key=lambda c: -c['manh']),
                  **{t: r[t] if r else '' for t in ('quyet', 'ly', 'luc', 'cham', 'cham_ly')}, 'cu': bool(v['dang'] and not any(T.gon(v['dang']) in chu[o] for o in v['o'])), 'den_han': bool(v.get('du') and v['du']['ngay'] <= nay and not (r and r['cham']))})
    ghe = []
    for k, g in h['ghe'].items():
        ds = [v for v in y if v['ghe'] == k]
        dem = {t: sum(v['cham'] == t for v in ds) for t in CHAM}
        da = sum(dem.values())
        ghe.append({'k': k, **g, 'so': len(ds), 'nhan': sum(v['quyet'] == 'nhan' for v in ds), 'bac': sum(v['quyet'] == 'bac' for v in ds), **dem, 'da_cham': da,
                    'tin': round((dem['dung'] + dem['mot_phan'] / 2) / da * 100) if da >= DU_CHAM else None})
    return {'y': y, 'ghe': ghe, 'bai': h['bai'], 'vong': h['vong']}


def _co(k):
    v = next((v for v in goc()['y'] if v['k'] == k), None) if isinstance(k, str) else None
    if not v:
        raise Loi('Không có ý này', 404)
    return v


def _ly(t, bat):
    t = chuoi(t.replace('\r', '') if isinstance(t, str) else '', DAI_LY + 1)
    if len(t) > DAI_LY or bat and len(t) < 5:
        raise Loi(f'Ghi lý do, từ 5 tới {DAI_LY} ký tự, để vòng sau hội đồng học được' if bat else f'Lý do dài quá {DAI_LY} ký tự')
    return t


def quyet(uid, k, v, ly):
    """Nhận, bác, hoặc bỏ chọn một ý. Bác thì phải nói vì sao: đó là thứ vòng sau học."""
    _co(k)
    if v not in (*QUYET, ''):
        raise Loi('Chọn nhận hoặc bác')
    ly = _ly(ly, v == 'bac')
    with ghi() as d:
        d.execute('INSERT INTO dt_hd(k,quyet,ly,luc,boi) VALUES(?,?,?,?,?) ON CONFLICT(k) DO UPDATE SET quyet=excluded.quyet,ly=excluded.ly,luc=excluded.luc,boi=excluded.boi', (k, v, ly, bay_gio(), uid))
        nhat_ky(uid, 'Hội đồng phản biện', f"{ {'nhan': 'Nhận', 'bac': 'Bác', '': 'Bỏ chọn'}[v] } {k}")
    return {}


def cham(uid, k, v, ly):
    """Nhìn lại một ý khi đã có kết quả thật: đúng, đúng một phần, sai. Nói rõ dựa vào đâu."""
    _co(k)
    if v not in (*CHAM, ''):
        raise Loi('Chọn đúng, đúng một phần hoặc sai')
    ly = _ly(ly, bool(v))
    with ghi() as d:
        d.execute('INSERT INTO dt_hd(k,cham,cham_ly,cham_luc,boi) VALUES(?,?,?,?,?) ON CONFLICT(k) DO UPDATE SET cham=excluded.cham,cham_ly=excluded.cham_ly,cham_luc=excluded.cham_luc,boi=excluded.boi', (k, v, ly, bay_gio(), uid))
        nhat_ky(uid, 'Hội đồng phản biện', f"Chấm {k}: { {'dung': 'đúng', 'mot_phan': 'đúng một phần', 'sai': 'sai', '': 'bỏ chấm'}[v] }")
    return {}


def _rut(t, n=90):
    t = ' '.join(t.split())
    return t if len(t) <= n else t[:n].rsplit(' ', 1)[0] + '...'


def hop(uid, o, chu):
    """Mở vòng phản biện mới cho một phần, hoặc cả hồ sơ khi o rỗng: thành một việc đã duyệt, kèm những ý bị bác, bị chấm sai của các vòng trước."""
    if o and (not isinstance(o, str) or o not in T.goc()[0]):
        raise Loi('Không có phần này', 404)
    chu, a = ' '.join(_ly(chu, False).split()), tat_ca()
    noi = f"{o} {T.goc()[0][o]['ten']}" if o else 'cả hồ sơ sản phẩm'
    tieu = f'Hội đồng phản biện: {noi}'[:T.yc_sua.TIEU]
    hoc = [f"- {v['k']} ({v['ghe']}) {'bị chấm sai' if v['cham'] == 'sai' else 'bị bác'}: {_rut(v['cham_ly'] if v['cham'] == 'sai' else v['ly'])}" for v in a['y'] if (v['cham'] == 'sai' or v['quyet'] == 'bac') and (not o or o in v['o'])]
    diem = [f"- {g['ten']}: {g['tin']}% đúng trên {g['da_cham']} ý đã chấm" for g in a['ghe'] if g['tin'] is not None]
    dau = [f'Lời dặn: {chu}' if chu else 'Mở vòng phản biện mới.', 'Cách làm: .claude/commands/hoi-dong.md.', *(['Độ tin từng ghế:', *diem] if diem else []), *(['Học từ vòng trước:'] if hoc else [])]
    vua = len(hoc)
    while len(hoi := Y.ghep(tieu, '\n'.join([*dau, *hoc[:vua], *([f'Còn {len(hoc) - vua} ý nữa, lý do đầy đủ xem ở màn Hội đồng phản biện.'] if vua < len(hoc) else [])]))) > Y.DAI and vua:
        vua -= 1
    hoi = hoi[:Y.DAI]
    phieu = {'muc_tieu': f'Phản biện {noi} từ nhiều góc nhìn độc lập', 'pham_vi': 'trung_tam/ho-so-san-pham/hoi-dong.json', 'vi_du': '',
             'phai': ['Mỗi ghế làm riêng, chưa xem ý ghế khác', 'Ý nào cũng có căn cứ mở ra xem được', 'Đọc các ý bị bác, bị chấm sai trước khi viết', 'Ghi ý này có thể sai khi nào'],
             'khong': ['Bịa nguồn hoặc con số', 'Ghi lỗ hổng, giá, tên khách vào kho mã', 'Tự sửa đặc tả theo ý hội đồng khi User chưa nhận'],
             'xong': ['Phép kiểm trung_tam/kiem/hoi_dong_kiem.py đạt hết', 'Màn Hồ sơ sản phẩm hiện ý mới ở đúng phần']}
    with ghi() as d:
        khoa = [r['khoa'] for r in rows(d.execute("SELECT khoa FROM yc_muc WHERE tieu=? AND tt<>'xoa'", (tieu,)))]
        if t := next((t for t in T._tien_do(khoa).values() if t[1] not in ('loai', 'xong')), None):
            raise Loi(f'Vòng này đã giao rồi, xem {t[0]} ở Duyệt việc', 409)
        k = T._tao(d, uid, hoi, tieu, 'de_xuat', phieu)
        nhat_ky(uid, 'Hội đồng phản biện', f'Mở vòng mới cho {noi}')
    return {'ma': k['ma']}


@route('GET', '/tt/api/lo-trinh/hoi-dong', vai=('chu',))
def xem(x):
    """-> {y:[{k, o:[mã phần], ghe, kieu, muc, dang, y, sua, can:[{loai, ten, manh, chu, link}], nguoc, du:{chu, ngay}|null, dong:[ghế], vao, quyet, ly, luc, cham, cham_ly, cu: câu đặc tả ấy đã đổi, den_han: tới ngày kiểm lại}],
    ghe:[{k, ten, soi, so, nhan, bac, dung, mot_phan, sai, da_cham, tin: %|null}], bai:[{luc, chu}], vong:[{luc, ten, chu}], kieu, muc, du_cham}"""
    Y._quyen(x)
    return tat_ca() | {'kieu': KIEU, 'muc': MUC, 'du_cham': DU_CHAM}


@route('POST', '/tt/api/lo-trinh/hoi-dong', vai=('chu',))
def lam(x):
    """{viec:'quyet', k, v: nhan|bac|'', ly} | {viec:'cham', k, v: dung|mot_phan|sai|'', ly} -> {}; {viec:'hop', o, chu} -> {ma}"""
    Y._quyen(x)
    b, uid = x.body, x.user['id']
    if b.get('viec') == 'quyet':
        return quyet(uid, b.get('k'), b.get('v'), b.get('ly'))
    if b.get('viec') == 'cham':
        return cham(uid, b.get('k'), b.get('v'), b.get('ly'))
    if b.get('viec') == 'hop':
        return hop(uid, b.get('o') or '', b.get('chu'))
    raise Loi('Việc cần làm chưa đúng')
