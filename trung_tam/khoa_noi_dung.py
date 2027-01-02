"""Khóa CRM cấp cho máy ngoài: nơi nào vừa gọi, được hay bị từ chối, vì sao. Cho màn Kết nối và khóa và hộp Giao cho đội. Chủ dự án yêu cầu 30/12/2026.

cua_vao.sau() gọi ghi_lai() sau mỗi lượt vào một đường đã khai ở Khoa.loi_doc, loi_ghi, nên thấy cả lượt bị chặn ngay ở cửa. Không lưu khóa, dấu băm hay nguyên dòng tiêu đề, chỉ lưu lý do.
Máy gọi tự khai mình là ai ở dòng X-CRM-Noi (ban-cat/doc_yeu_cau.py). CRM không có cách nào khác để biết tài khoản Claude, nên lời khai chỉ để xem, không dùng để xét quyền. Ai cũng gọi được đường này: mọi chữ nhận vào phải đúng mẫu, số nơi và số lần ghi có trần."""
import hashlib
import json
import logging
import re
import threading
import time
from urllib.parse import unquote

from . import dai_nuoc, nen
from .nen import bay_gio, lui_ngay

O = 'khoa_noi_dung'  # ô trong bảng rieng: {ô của khóa: [nơi gọi]}
GIU_TOT, GIU_HONG, GIU_LA, GIU_NGAY = 8, 6, 4, 30  # giữ cho mỗi khóa: nơi dùng được, nơi cầm khóa thật mà bị từ chối, nơi chưa xác minh; ngày
NHAC_LAI, HONG_MOI_PHUT = 60, 20  # giây mới ghi lại cùng một nơi, cùng kết quả; số lần ghi lượt hỏng mỗi phút, máy cầm khóa thật và máy chưa xác minh tính riêng
TOT = 'tot'
THAT = (TOT, 'cu', 'het', 'cam', 'don')  # máy gọi đã cầm một khóa thật của CRM, nên lời khai đáng tin. Còn lại ai gọi cũng ra được: chưa xác minh
_KHAI = re.compile(r'([a-z]{2})?\|(cloud|may)\|(?:(?:session|cse)_([A-Za-z0-9]{6,80}))?\|([^|]{0,240})')
_TEN = re.compile(r'[\w -]{1,40}')  # không có dấu chấm, gạch chéo: người lạ không nhét được địa chỉ web vào màn của Chủ
_khoa, _nho, _hong = threading.Lock(), {}, {True: [], False: []}


def khai(h):
    """{tk, may, phien, ten} máy gọi tự khai. {} khi không khai, khai lặp hay sai mẫu."""
    ds = h.get_all('X-CRM-Noi') or []
    m = _KHAI.fullmatch(ds[0]) if len(ds) == 1 and len(ds[0]) <= 400 else None
    if not m:
        return {}
    ten = ' '.join(unquote(m[4]).split())
    return {'tk': m[1] or '', 'may': m[2], 'phien': f'session_{m[3]}' if m[3] else '', 'ten': ten if _TEN.fullmatch(ten) else ''}


def ly_do(k, h, ma):
    """Vì sao lượt này được hay không. k: xem_tu_xa.Khoa, h: các dòng tiêu đề, ma: mã đã trả lời."""
    rieng, chung = (h.get_all(k.dong) or [] if k.dong else []), h.get_all('Authorization') or []
    if k.khop_dau(h):
        return 'cam' if ma == 403 else 'don' if ma == 429 else TOT
    if len(rieng) > 1 or len(chung) > 1:
        return 'lap'
    if k.dong:  # khóa có dòng riêng: Authorization thường mang khóa khác, chỉ xét khi đúng là khóa loại này
        chung = [c for c in chung if c.removeprefix('Bearer ').startswith(k.dau)]
    v = (rieng or chung or [''])[0].removeprefix('Bearer ').strip()
    if not v:
        return 'khong'
    if v == 'giu-cho':  # chữ giữ chỗ còn nguyên: cổng mạng của môi trường chưa gắn khóa cho địa chỉ CRM
        return 'giu_cho'
    if not re.fullmatch(k.dau + r'[\w-]{43}', v, re.A):
        return 'nham' if re.match(r'hp[a-z]_', v) and not v.startswith(k.dau) else 'dang'
    d, bam = k.doc(), hashlib.sha256(v.encode()).hexdigest()
    return 'het' if bam == d.get('bam') else 'cu' if bam in (d.get('cu') or []) else 'la' if d else 'chua'


def ghi_lai(k, h):
    """h: lượt gọi vừa trả lời xong. Hỏng ở đây không được làm hỏng lượt gọi."""
    try:
        kq, ip, ai = ly_do(k, h.headers, h.ma_tra), h.ip(), khai(h.headers)
        that = kq in THAT
        if not that:
            ai.pop('phien', None)  # không đưa link do người lạ chọn lên màn của Chủ
        noi = ('' if that else 'la|') + '|'.join((ai.get('tk', ''), ai['may'], ai['ten'])) if ai else dai_nuoc_mang(ip)
        nay = time.monotonic()
        with _khoa:
            cu = _nho.get((k.o, noi))
            if cu and cu[0] == (kq, ai.get('phien')) and nay - cu[1] < NHAC_LAI:
                return
            if kq != TOT:
                ds = _hong[that] = [t for t in _hong[that] if t > nay - 60]
                if len(ds) >= HONG_MOI_PHUT:
                    return
                ds.append(nay)
            if len(_nho) > 500:
                _nho.clear()
            _nho[k.o, noi] = (kq, ai.get('phien')), nay
        nuoc = dai_nuoc.nuoc(ip) if dai_nuoc.CO else ('', '')
        with nen.ghi() as c:
            tat = _doc(c)
            ds = [r for r in tat.get(k.o, []) if r['noi'] != noi and r['luc'] > lui_ngay(GIU_NGAY)]
            truoc = next((r for r in tat.get(k.o, []) if r['noi'] == noi), {})
            luc = bay_gio()
            ds.insert(0, {'noi': noi, 'kq': kq, 'luc': luc, 'tot_luc': luc if kq == TOT else truoc.get('tot_luc', ''), 'ip': ip, 'nuoc': dai_nuoc.ten(nuoc[1]) if nuoc[0] == dai_nuoc.NGOAI else 'Việt Nam' if nuoc[1] == 'VN' else '', **ai})
            tat[k.o] = [r for r in ds if r['kq'] == TOT][:GIU_TOT] + [r for r in ds if r['kq'] != TOT and r['kq'] in THAT][:GIU_HONG] + [r for r in ds if r['kq'] not in THAT][:GIU_LA]
            c.execute('INSERT OR REPLACE INTO rieng VALUES(?,?)', (O, json.dumps(tat, ensure_ascii=False)))
    except Exception:  # noqa: BLE001
        logging.warning('Không ghi được nơi dùng khóa', exc_info=True)


def dai_nuoc_mang(ip):
    """Máy không tự khai thì gộp theo địa chỉ."""
    return 'ip:' + str(dai_nuoc.chuan(ip) or 'la')


def _doc(c):
    r = c.execute('SELECT gia_tri FROM rieng WHERE khoa=?', (O,)).fetchone()
    try:
        d = json.loads(r[0]) if r else {}
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def cua(o):
    """-> {noi: [{kq, luc, tot_luc, ip, nuoc, tk?, may?, phien?, ten?}] mới nhất trước, vuong: dòng bị từ chối cần xử lý hoặc None}.
    Cần xử lý: bị từ chối sau lần dùng được gần nhất, và máy cầm khóa thật của CRM, hoặc gửi chữ giữ chỗ của dự án (môi trường chưa gắn khóa). Chữ đó công khai trong mã nên trường hợp sau có la=true: màn ghi rõ là chưa xác minh.
    Máy đã xác minh đứng trước: máy lạ gọi sau không được che mất máy thật đang hỏng."""
    ds = sorted(_doc(nen.db()).get(o, []), key=lambda r: r['luc'], reverse=True)
    tot = max((r['tot_luc'] for r in ds), default='')
    cua_minh = lambda r: not r['la'] or r['kq'] == 'giu_cho' and r.get('may')  # noqa: E731
    noi = [{k: v for k, v in r.items() if k != 'noi'} | {'la': r['kq'] not in THAT} for r in ds]
    cho = [r for r in noi if r['kq'] != TOT and r['luc'] > tot and cua_minh(r)]
    return {'noi': noi, 'vuong': next((r for r in cho if not r['la']), cho[0] if cho else None)}
