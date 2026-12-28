"""Nhớ kết quả từng bài kiểm theo đúng những tệp mã mà bài đó đã đọc, để một bài hỏng không kéo theo chạy lại cả lượt. Dùng trong chot.py.

Bài được dùng lại kết quả khi đủ cả năm điều: từng đạt; mọi tệp nó đọc còn nguyên từng byte; không tệp mã nào được thêm, bớt, đổi tên;
cùng lệnh, cùng bản Python, cùng phiên bản bộ chạy kiểm; mới trong vòng 12 giờ. Thiếu một điều là chạy lại.
Bài có mở chương trình ngoài Python (node, trình duyệt, powershell), bài đo tốc độ, bài không theo dõi được: luôn chạy lại khi mã có bất kỳ thay đổi nào."""
import hashlib
import json
import os
import re
import shutil
import tempfile
import time

import ph_so

H = os.path.dirname(os.path.abspath(__file__))
THEO = os.path.join(H, 'theo-doc')
HAN, GIU = 12 * 3600, 4  # giây còn dùng được; mỗi bài nhớ mấy lần đạt gần nhất (nhiều phiên, mỗi phiên một bản mã)


def _bam_chu(*a):
    return hashlib.sha256('\0'.join(map(str, a)).encode()).hexdigest()


class Nho:
    def __init__(self, tep, ban, nguon, chinh, *phien_ban):
        """tep: nơi nhớ. ban: thư mục mã đang kiểm. nguon: kho mã nó được chép từ đó. chinh: thư mục bản chính. phien_ban: thứ đổi là bỏ hết điều đã nhớ."""
        self.tep, self.goc, self.tam, self.noi = tep, {'B': ban, 'N': nguon, 'C': chinh}, tempfile.mkdtemp(prefix='nho-kiem-'), {}
        ten = sorted(os.path.relpath(os.path.join(g, f), ban).replace(os.sep, '/').lower() for g, thu, ds in os.walk(ban) if '__pycache__' not in g for f in ds)
        self.ten_tep = _bam_chu(*ten)
        may = [os.path.join(H, f) for f in ('chot.py', 'chay_kiem.py', 'nho_kiem.py', 'theo-doc/sitecustomize.py')]
        self.phien_ban = ph_so.ma_bo_kiem(*phien_ban, *may)
        self._bam = {}
        for x in ten:  # chụp dấu mọi tệp trước khi chạy: bài nào lỡ sửa mã lúc chạy cũng không đổi được dấu
            self.dau('B/' + x)
        d = ph_so._doc(tep)
        self.d = d if d and d.get('dau') == ph_so._dau(d) and d.get('phien_ban') == self.phien_ban else dict(phien_ban=self.phien_ban, ten=[], bai={})
        self.so_ten = {t: i for i, t in enumerate(self.d['ten'])}
        self.mu = {}  # bài -> vì sao không nhớ được

    def dau(self, x):
        """Dấu băm của một tệp theo tên trong sổ, '' nếu không có."""
        if x not in self._bam:
            p = os.path.join(self.goc[x[0]], x[2:])
            try:
                with open(p, 'rb') as f:
                    self._bam[x] = hashlib.file_digest(f, 'sha1').hexdigest()
            except OSError:
                self._bam[x] = ''
        return self._bam[x]

    def _lenh(self, bo):
        s = json.dumps([bo.lenh, os.path.abspath(bo.cwd), sorted(bo.env.items())], ensure_ascii=False)
        for k, g in self.goc.items():
            s = s.replace(json.dumps(g, ensure_ascii=False)[1:-1], '{' + k + '}')
        return _bam_chu(re.sub(r'"\d{4,5}"', '"cổng"', s))

    def _gop(self, ds):
        return _bam_chu(*(f'{t}={self.dau(t)}' for t in ds))

    def con_dung(self, bo):
        """Lần đạt còn dùng được của bài này trên mã đang kiểm, None nếu phải chạy."""
        for x in self.d['bai'].get(bo.ten, []) if not bo.mot_minh else []:
            if 0 <= time.time() - x['luc'] < HAN and x['lenh'] == self._lenh(bo) and x['ten_tep'] == self.ten_tep and x['ma'] == self._gop([self.d['ten'][i] for i in x['tep']]):
                return x
        return None

    def moi_truong(self, bo):
        """Biến môi trường để bài này được theo dõi. Bài đo tốc độ thì không gắn thêm gì."""
        if bo.mot_minh:
            return {}
        self.noi[bo.ten] = noi = tempfile.mkdtemp(dir=self.tam)
        return dict(HP_THEO_NOI=noi, PYTHONPATH=THEO, **{'HP_THEO_' + k: g for k, g in self.goc.items()})

    def ghi(self, bo, kq):
        """Gọi khi bài vừa đạt, bo là bài gốc, chưa thêm môi trường."""
        noi, doc, mu = self.noi.get(bo.ten), set(), set()
        for f in os.listdir(noi) if noi else ():
            with open(os.path.join(noi, f), encoding='utf-8') as t:
                for d in t.read().splitlines():
                    (doc if d[:2] == 'D ' else mu).add(d[2:])
        doc.discard('.')
        for x in [x for x in doc if os.path.isdir(os.path.join(self.goc[x[0]], x[2:]))]:  # chép cả thư mục là dùng mọi tệp trong đó
            doc.discard(x)
            doc |= {x.rstrip('/') + '/' + os.path.relpath(os.path.join(g, f), os.path.join(self.goc[x[0]], x[2:])).replace(os.sep, '/').lower() for g, _, ds in os.walk(os.path.join(self.goc[x[0]], x[2:])) for f in ds}
        doc = sorted(x for x in doc if self.dau(x))
        if mu or not doc:
            self.mu[bo.ten] = ', '.join(sorted(mu)) or 'không theo dõi được'
            return
        for x in doc:
            if x not in self.so_ten:
                self.so_ten[x] = len(self.d['ten'])
                self.d['ten'].append(x)
        moi = dict(luc=time.time(), lenh=self._lenh(bo), ten_tep=self.ten_tep, ma=self._gop(doc), tep=[self.so_ten[x] for x in doc], phep=kq.phep, giay=round(kq.giay, 1), cpu=round(kq.cpu, 1), cuoi=kq.cuoi())
        self.d['bai'][bo.ten] = [moi, *[x for x in self.d['bai'].get(bo.ten, []) if x['ma'] != moi['ma'] and time.time() - x['luc'] < HAN]][:GIU]
        self.d['dau'] = ph_so._dau(self.d)
        with open(self.tep + '.moi', 'w', encoding='utf-8', newline='\n') as f:
            json.dump(self.d, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(self.tep + '.moi', self.tep)

    def dong(self):
        shutil.rmtree(self.tam, ignore_errors=True)
