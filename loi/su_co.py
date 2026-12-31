"""Ghi lại lỗi của máy chủ ra một tệp nhỏ, để Trung tâm gom vào Sổ lỗi. Dùng chung cho Trung tâm và từng dự án.

Nguyên tắc: không bao giờ làm hỏng hay làm chậm việc đang chạy. Mọi trục trặc ở đây đều bị bỏ qua, tệp có trần dung lượng,
một lỗi lặp dồn dập chỉ ghi một dòng mỗi 30 giây kèm số lần. Không ghi nội dung người dùng nhập, tên hay số điện thoại khách."""
import json
import logging
import os
import re
import threading
import time
import traceback

TEN, TRAN, GIAN = 'su-co.jsonl', 2_000_000, 30
# Một đoạn trong nháy, kể cả nháy viết kèm dấu gạch chéo như repr của Python, và có xuống dòng
_NHAY = re.compile(r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|“[^”]*”|`(?:[^`\\]|\\.)*`""", re.S)
_RUT = re.compile(r"(?i)\b((?:ca|do|is|does|could|wo|did|are|was|has|have|would|should)n|it|that|there)'(?=[ts]\b)")  # can't, it's: dấu rút gọn, không phải nháy
_DAU, _TRONG = re.compile(r"""['"“”`]"""), '‹…›'


def _che_nhay(chu, cut):
    """Che chữ trong nháy. Không chắc đâu là trong, đâu là ngoài thì che thừa: nháy lẻ hoặc dính vào chữ thì từ nháy đầu tới hết câu."""
    dau = _DAU.search(chu)
    if not dau:
        return chu
    doan, le = list(_NHAY.finditer(chu)), bool(_DAU.search(_NHAY.sub('', chu)))
    if le or cut or not doan:
        return chu[:dau.start()] + _TRONG
    if any(re.search(r'\w$', re.sub(r'(?<!\w)[bBrRuUfF]{1,2}$', '', chu[max(0, m.start() - 3):m.start()])) or re.match(r'\w', chu[m.end():m.end() + 1]) for m in doan):
        return chu[:dau.start()] + _TRONG
    # giữa hai đoạn chỉ là chữ thường không dấu của câu báo lỗi máy; có hoa, số, tiếng Việt thì có thể là dữ liệu bị lộ ra ngoài nháy
    if any(re.search(r'[A-Z0-9]|[^\x00-\x7f]', chu[a.end():b.start()]) for a, b in zip(doan, doan[1:])):
        return chu[:dau.start()] + _TRONG + chu[doan[-1].end():]
    return _NHAY.sub(_TRONG, chu)


def che(chu, dai=300):
    """Bỏ mọi thứ có thể là dữ liệu khách: chữ trong ngoặc kép, email, dãy số."""
    chu = str(chu if chu is not None else '')
    chu = _che_nhay(_RUT.sub('\\1\x01', chu[:4000].replace('\x01', ' ')), len(chu) > 4000).replace('\x01', "'")
    chu = re.sub(r'[\w.+-]+@[\w-]+\.[\w.-]+', '‹email›', chu)
    chu = re.sub(r'(?i)\b(EAA|eyJ|sk-|Bearer\s)[\w.\-]+', '‹khóa›', chu)
    chu = re.sub(r'\bhp[a-z]_[\w-]{16,}', '‹khóa›', chu)  # khóa CRM cấp cho máy ngoài
    chu = re.sub(r'(?i)(mật khẩu|mat khau|password|token|api[ _-]?key)(\s*[:=]\s*)[^\s,;)]+', r'\1\2‹khóa›', chu)
    chu = re.sub(r'\+?\d(?:[ .\-]?\d){3,}', '#', chu)
    return re.sub(r'\s+', ' ', chu).strip()[:dai]


def cac_chang(tb):
    """['loi/crm/api_don.py:120 ds_don', ...], chỗ hỏng nằm cuối. Chỉ có tên tệp, dòng, tên hàm; không có giá trị biến."""
    kq = []
    for f in traceback.extract_tb(tb)[-14:]:
        p = f.filename.replace('\\', '/')
        m = re.search(r'/((?:loi|trung_tam|du_an)/.*)$', p)
        kq.append(f"{m[1] if m else 'thư viện ' + p.rsplit('/', 1)[-1]}:{f.lineno} {f.name}")
    return kq


class SoLoi(logging.Handler):
    def __init__(self, thu_muc):
        super().__init__(logging.WARNING)
        self.tep, self.nho, self.khoa = os.path.join(thu_muc, TEN), {}, threading.Lock()

    def emit(self, r):
        try:
            e = r.exc_info[1] if r.exc_info else None
            dau = cac_chang(e.__traceback__) if e else []
            # Có báo lỗi thì r.args là lệnh và đường dẫn (không kèm tham số); còn lại chỉ lấy câu mẫu và chữ đã che
            noi = che(r.getMessage(), 200)
            loai = type(e).__name__ if e else 'Lỗi chạy nền' if r.levelno >= logging.ERROR else 'Cảnh báo'
            nha = next((c for c in reversed(dau) if not c.startswith('thư viện')), '')
            van = '|'.join((loai, che(r.msg if not e else noi, 120), re.sub(r':\d+ ', ' ', nha)))
            nay = time.time()
            with self.khoa:
                truoc, bo = self.nho.get(van, (0, 0))
                if nay - truoc < GIAN:
                    self.nho[van] = (truoc, bo + 1)
                    return
                if len(self.nho) > 500:
                    self.nho.clear()
                self.nho[van] = (nay, 0)
                if os.path.exists(self.tep) and os.path.getsize(self.tep) > TRAN:
                    return
                with open(self.tep, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(dict(luc=time.strftime('%Y-%m-%dT%H:%M:%S', time.localtime(r.created)), nguon='may-chu', muc='loi' if r.levelno >= logging.ERROR else 'canh-bao',
                                            loai=loai, noi=noi, loi=che(e) if e else '', dau=dau, van=van, lan=1 + bo), ensure_ascii=False) + '\n')
        except Exception:  # noqa: BLE001 - ghi sổ hỏng thì thôi, việc của người dùng vẫn phải chạy
            pass


def gan(thu_muc):
    """Thêm sổ lỗi vào nơi nhận nhật ký. Gọi sau logging.basicConfig."""
    try:
        logging.getLogger().addHandler(SoLoi(thu_muc))
    except Exception:  # noqa: BLE001
        pass