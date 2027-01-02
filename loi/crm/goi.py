"""Gộp và nén tệp giao diện, dùng chung cho dự án (giao_dien.py) và Trung tâm (trung_tam/tep.py). Tệp này đứng riêng, không nạp gì của dự án.
Trang ghi từng thẻ css, js như lúc chưa gộp. BoGoi đổi chúng thành: gói nền (ít đổi), gói màn, css; mỗi gói tên là mã băm nên trình duyệt giữ mãi.
Màn ít mở khai ở `sau`: gói đầu chỉ giữ tên, icon, quyền; mở màn mới tải phần còn lại, css của màn nằm luôn trong gói đó.
Css chỉ được đi cùng gói tải sau khi không luật nào của nó chạm tới chỗ khác (_rieng); còn chạm thì cả tệp ở lại css đầu, tự nhận, không cần khai.
Mã gửi đi đã bỏ chú thích, tên tệp gốc (gon_ma.py). Cần biết dòng nào của gói là tệp nào thì hỏi BoGoi.noi_goc.
Sửa tệp nguồn thì lần mở trang sau tự gộp lại."""
import bisect
import gzip
import hashlib
import importlib.util
import json
import os
import re
import threading
import time

_s = importlib.util.spec_from_file_location('gon_ma_giao_dien', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gon_ma.py'))
gon_ma = importlib.util.module_from_spec(_s)
_s.loader.exec_module(gon_ma)

MIME = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
        '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.ico': 'image/x-icon', '.webmanifest': 'application/manifest+json', '.json': 'application/json; charset=utf-8'}
MAI, HOI_LAI = 'private, max-age=31536000, immutable', 'no-cache'  # private: chỉ trình duyệt của người đã đăng nhập giữ, máy trung gian không được giữ
CSS = re.compile(r'<link rel="stylesheet" href="(/(?:da/|tt/)?css/[^"?]+)">\n?')
JS = re.compile(r'<script src="(/(?:da/|tt/)?js/[^"?]+)"></script>\n?')
NEN = ('/cot.js', '/huong-dan.js')  # hết phần nền (Trung tâm tải cot.js, theo-doi.js sau nên dừng ở huong-dan.js): ít đổi nên đứng gói riêng, bản mới lên thì máy người dùng khỏi tải lại
DUOI = 'cham-nhanh.css'  # từ tệp này trở đi được đè lên css của màn; css tải sau chen vào ngay trước nó
_CHUNG = re.compile(r'^(?:const|let|var|class|function|async function)\b', re.M)  # có khai báo dùng chung cho tệp khác
_MAN = re.compile(r"App\.page\(\s*('[\w-]+'|MAN)\s*,\s*\{(.*?)(?:\basync )?\brender\(", re.S)
_GHI_CHU = re.compile(r'/\*.*?\*/', re.S)
_TU = re.compile(r'[\w-]+')
_LE = re.compile(r'le-(\d{1,3})\.js')
# Một tệp js sai cú pháp làm hỏng cả gói. Khi đó nạp lại từng tệp như lúc chưa gộp, để các màn khác vẫn dùng được.
_DU_PHONG = """if (typeof App === 'undefined') { const [d, n] = document.currentScript.dataset.le.split(' '); for (let i = 0; i < n; i++) { const e = document.createElement('script'); e.src = d + i + '.js'; e.async = false; document.body.append(e); } }"""
# Hàm nằm ở gói tải sau: lần gọi đầu tải gói rồi mới chạy
_HAM_SAU = """const _hamSau = (ten, url) => {
  _goiSau.add(url);
  const gia = App[ten] = async (...a) => {
    try { await taiJs(url); if (App[ten] === gia) throw new Error('Phần này tải chưa đủ. Bấm Tải lại bản mới nhất'); }
    catch (e) { if (!tuTaiLai()) App.toast(e.message, 'loi'); return; }
    return App[ten](...a);
  };
};
"""
# Mở thẳng vào màn tải sau: tải gói của màn cùng lúc với lần hỏi đầu tiên, không đợi khung vẽ xong
_TAI_SOM = "{ const m = App.pages[location.hash.slice(1).split('?')[0]]; if (m?._sau) taiJs(m._sau).catch(() => { }); }\n"
# Css của gói tải sau: xếp đúng thứ tự gốc (số), trước hay sau css đuôi như khi còn nằm chung
_CSS_SAU = "for (const [so, truoc, chu] of %s) { const s = document.createElement('style'), duoi = document.querySelector('link[data-duoi]'); s.dataset.so = so; s.textContent = chu; const ke = [...document.querySelectorAll('style[data-so]')].find(x => +x.dataset.so > so) || (truoc ? duoi : null); ke ? ke.before(s) : document.head.append(s); }\n"


class Phan:
    """Một phần sẵn sàng gửi: bản nén (nếu đáng nén) hoặc dữ liệu gốc, loại, dấu ETag. Đã có bản nén thì không giữ bản gốc trong RAM: hầu như trình duyệt nào cũng nhận bản nén."""
    __slots__ = 'mime', 'nen', 'the', 'dai', '_goc'

    def __init__(self, data, mime):
        self.mime, self.dai = mime, len(data)
        self.nen = gzip.compress(data, 9) if len(data) > 1000 and mime not in ('image/png', 'image/jpeg', 'image/webp') else None
        self._goc = None if self.nen else data
        self.the = '"' + hashlib.md5(data).hexdigest()[:16] + '"'

    @property
    def data(self):
        return gzip.decompress(self.nen) if self.nen else self._goc

    @property
    def gui(self):
        """Số byte gửi đi."""
        return len(self.nen or self._goc)


def dau(f):
    s = os.stat(f)
    return s.st_mtime_ns, s.st_size


def ten(p):
    """'/tt/js/ns-luong.js' -> 'ns-luong'"""
    return p.rsplit('/', 1)[1].rsplit('.', 1)[0]


def gop_js(ds):
    """ds = [(đường dẫn, nội dung)]. Khai báo const, class ở ngoài cùng vẫn thấy nhau vì nằm chung một tệp, đúng thứ tự cũ.
    Tệp không khai báo gì dùng chung thì bọc lại: lỗi lúc chạy của nó không kéo theo tệp sau. Trả (chữ, [(dòng đầu, đường dẫn)])."""
    kq, noi, dong = ["'use strict';\n"], [], 1
    for p, chu in ds:
        chu = f'{gon_ma.js(chu)}\n;\n' if _CHUNG.search(chu) else f'try {{\n{gon_ma.js(chu)}\n}} catch (e) {{ console.error(e); }}\n'
        noi.append((dong + (0 if chu.endswith('\n;\n') else 1), p))
        dong += chu.count('\n')
        kq.append(chu)
    return ''.join(kq), noi


def tim_dong(ds, dong):
    """ds: [(dòng đầu, đường dẫn)] của gop_js. Trả (tên tệp, dòng trong tệp gốc), không biết thì None."""
    i = bisect.bisect_right([d for d, _ in ds], dong) - 1
    return (ds[i][1].rsplit('/', 1)[1], dong - ds[i][0] + 1) if i >= 0 else None


def _doi(kq):
    return kq[0], '.js', kq[1]


def khai_man(chu):
    """Phần khai báo (tên, icon, quyền) của các màn trong một tệp. None nếu có màn không đọc được: khi đó tệp ở lại gói đầu."""
    ds = [(chu_ma if (chu_ma := m[1]) != 'MAN' else (re.search(r"\bMAN = ('[\w-]+')", chu) or [0, ''])[1], m[2]) for m in _MAN.finditer(chu)]
    return ds if len(ds) == chu.count('App.page(') and all(ma for ma, _ in ds) else None


def _tach_phay(s):
    """Tách theo dấu phẩy ngoài ngoặc."""
    kq, sau, bd = [], 0, 0
    for i, c in enumerate(s):
        sau += (c in '([') - (c in ')]')
        if c == ',' and not sau:
            kq.append(s[bd:i])
            bd = i + 1
    return [*kq, s[bd:]]


def _chon_rieng(s, ngoai):
    """Bộ chọn này chỉ trúng phần tử của gói: có ít nhất một lớp, mã mà nơi khác không dùng."""
    con, n = [], 1
    while n:  # gỡ dần từ ngoặc trong cùng ra; ngoặc :is, :has, :where riêng khi mọi nhánh đều riêng, :not thì không tính
        s, n = re.subn(r':([\w-]+)\(([^()]*)\)', lambda m: con.append(m[1] in ('is', 'has', 'where') and all(_chon_rieng(x, ngoai) for x in _tach_phay(m[2]))) or (' .\x01' if con[-1] else ' '), s)
    return '\x01' in s or any(not ngoai(x) for x in re.findall(r'[.#]([a-zA-Z][\w-]*)', s))


def rieng(css, ngoai):
    """Mọi luật của tệp css đều chỉ dành cho gói. ngoai(chữ) = chữ đó có trong mã ở ngoài gói."""
    css = _GHI_CHU.sub('', css)
    for m in re.finditer(r'([^{};]+)\{', css):
        s = m[1].strip()
        if s.startswith('@keyframes') and ngoai(s.split()[1]):
            return False
        if s.startswith('@') or re.fullmatch(r'(?:from|to|[\d.]+%|[\s,])+', s):
            continue
        if not all(_chon_rieng(x, ngoai) for x in _tach_phay(s)):
            return False
    return True


class BoGoi:
    """trang() -> chữ html có từng thẻ css, js. doc(p) -> nội dung tệp. moc(p) -> dấu của tệp. phu() -> dấu của thứ khác ảnh hưởng tới gói (ảnh).
    anh() -> hàm gắn mã phiên bản vào đường dẫn ảnh. chu_quyen: dòng bản quyền ở đầu mỗi gói. goc: tiền tố ghi trước đường dẫn trong trang. dau_goi: đường của gói.
    sau() -> {tên gói: (tên tệp...)}: tệp trong cùng gói dùng lẫn nhau được; nơi khác không được gọi hàm nằm trong đó, trừ khi đang ở màn thuộc gói hoặc hàm có khai ở ham.
    ham: {tên tệp: (tên hàm App...)}, chỉ cho hàm mà nơi gọi không dùng ngay kết quả. cuoi: js chạy sau cùng."""
    def __init__(self, trang, doc, moc, phu, anh, sau, ham=None, goc='', dau_goi='/goi/', cuoi='', chu_quyen='Phần mềm có bản quyền. Không sao chép, dịch ngược, dùng để huấn luyện máy.'):
        self._html, self._doc, self._moc, self._phu, self._anh, self._sau = trang, doc, moc, phu, anh, sau
        self._ham, self._goc, self._dau_goi, self._cuoi, self._quyen = ham or {}, goc, dau_goi, cuoi, f' /*! {chu_quyen} */'
        self._khoa, self._goi, self._trang, self._ban = threading.Lock(), {}, None, (0, '', None)
        self._khoa_ban = threading.Lock()
        self.trong, self._le = {}, []  # đường của gói -> [(dòng đầu, tệp)], xếp theo dòng; các tệp js của trang, cho mã dự phòng
        self.so = {'tep_dau': 0, 'tep_sau': 0, 'tep_goc': 0}  # cỡ sau nén của gói đầu, gói tải sau; cỡ trước nén

    def tach(self, js, nd):
        """[(tên gói, [tệp])] các gói tải sau, đúng thứ tự tệp trong trang."""
        ds = [(k, [p for p in js if ten(p) in v]) for k, v in self._sau().items()]
        return [(k, v) for k, v in ds if v and all(khai_man(nd[p]) is not None for p in v)]

    def _dung(self, html, css, js):
        """Gộp lại từ đầu. Trả (trang, các gói)."""
        goc, goi, anh, trong = self._goc, {}, self._anh(), {}

        def them(chu, duoi, noi=(), chen=''):
            """chen: đoạn mã đứng ngay sau dòng đầu."""
            if duoi == '.js':
                dau_, _, con = chu.partition('\n')
                chu = f'{dau_}{self._quyen}\n{chen}{con}'
            else:
                chu = f'{self._quyen.strip()}\n{chu}'
            p = Phan(anh(chu).encode(), MIME[duoi])
            t = f'{self._dau_goi}{p.the[1:-1]}{duoi}'
            goi[t], trong[t] = p, [(d + 1 + chen.count('\n'), f) for d, f in noi]
            return t

        def thay(mau, chu, moi):
            """Thẻ đầu tiên thành thẻ của gói, các thẻ sau bỏ."""
            lan = iter((moi,))
            return mau.sub(lambda m: next(lan, ''), chu)
        nd, cua, css_sau = {p: self._doc(p) for p in js}, {}, set()
        tu, khai, tach = {p: set(_TU.findall(nd[p])) for p in js}, self._sau(), self.tach(js, nd)
        cd = {p: gon_ma.css(self._doc(p)) for p in css}
        cat_css = next((i for i, p in enumerate(css) if p.endswith('/' + DUOI)), len(css))
        for k, ds in tach:
            dung = set().union(*(tu[p] for p in js if p not in ds))
            man = {'trang-' + ma[1:-1] for p in ds for ma, _ in khai_man(nd[p])}  # core.js gắn lớp trang-<mã màn> cho mọi màn
            tien_to = tuple(t for t in dung if len(t) > 2 and t.endswith('-') and t != 'trang-')  # lớp ghép lúc chạy, vd 'qd-' + nhóm
            ngoai = lambda t, dung=dung, tien_to=tien_to, man=man: t not in man if t.startswith('trang-') else t in dung or t.startswith(tien_to)
            kieu = [(i, p) for i, p in enumerate(css) if ten(p) in khai[k] and rieng(cd[p], ngoai)]
            css_sau.update(p for _, p in kieu)
            url = goc + them(*_doi(gop_js([(p, nd[p]) for p in ds])), chen=_CSS_SAU % json.dumps([(i, i < cat_css, cd[p]) for i, p in kieu], ensure_ascii=False) if kieu else '')
            cua.update({p: '\n'.join([f"App.manSau({ma}, {{{x}}}, '{url}');" for ma, x in khai_man(nd[p])] + [f"_hamSau('{h}', '{url}');" for h in self._ham.get(ten(p), ())]) for p in ds})
        sau = sum(p.gui for p in goi.values())
        dau_ = [(p, cua.get(p, nd[p])) for p in js if cua.get(p) != '']
        cat = next((i + 1 for t in NEN for i, (p, _) in enumerate(dau_) if p.endswith(t)), 0)
        nen = dau_[:cat]
        chu_man, noi_man = gop_js(dau_[cat:])
        j = [*([them(*_doi(gop_js(nen)))] if nen else []),
             them(chu_man + _TAI_SOM * bool(cua) + gon_ma.js(self._cuoi), '.js', noi_man, _HAM_SAU if any('_hamSau(' in x for x in cua.values()) else '')]
        c = [them(''.join(cd[p] for p in ds), '.css', [(1 + sum(cd[q].count('\n') for q in ds[:i]), p) for i, p in enumerate(ds)]) for x in (css[:cat_css], css[cat_css:]) if (ds := [p for p in x if p not in css_sau])]
        d = them("'use strict';\n" + _DU_PHONG, '.js')
        self.trong, self._le = {**dict(list(self.trong.items())[-48:]), **trong}, js
        self.so = {'tep_dau': sum(goi[t].gui for t in (*c, *j)), 'tep_sau': sau, 'tep_goc': sum(p.dai for p in goi.values())}
        html = thay(CSS, html, ''.join(f'<link rel="stylesheet" href="{goc}{t}"{" data-duoi" if i else ""}>\n' for i, t in enumerate(c)))
        html = thay(JS, html, ''.join(f'<script src="{goc}{t}"></script>\n' for t in j) + f'<script src="{goc}{d}" data-le="{goc}{self._dau_goi}le- {len(js)}"></script>\n')
        return Phan(anh(html).encode(), MIME['.html']), goi

    def _dau_nay(self):
        """(trang chưa gộp, css, js, dấu của mọi tệp nguồn)."""
        html = self._html()
        css, js = CSS.findall(html), JS.findall(html)
        return html, css, js, [html, *(self._moc(p) for p in css + js), *self._phu()]

    def trang(self):
        """Trang chính. Xem ngày sửa của mọi tệp nguồn, có tệp đổi thì gộp lại."""
        try:
            html, css, js, moc = self._dau_nay()
            with self._khoa:
                if self._trang is None or self._trang[0] != moc:
                    p, goi = self._dung(html, css, js)
                    self._goi = {**dict(list(self._goi.items())[-24:]), **goi}  # giữ các gói cũ cho máy vừa mở trang ngay trước lúc đổi
                    self._trang = (moc, p)
                return self._trang[1]
        except FileNotFoundError:
            return Phan(self._html().encode(), MIME['.html'])  # thiếu tệp: trình duyệt nạp từng tệp, báo đúng tệp thiếu

    def goi(self, p):
        """Gói theo đường dẫn, None nếu không có. <dau_goi>le-<số>.js: một tệp lẻ, chỉ mã dự phòng gọi khi gói hỏng."""
        if p not in self._goi:
            self.trang()  # phần mềm vừa mở lại
            if (m := _LE.fullmatch(p.removeprefix(self._dau_goi))) and int(m[1]) < len(self._le):
                return Phan(self._anh()(gon_ma.js(self._doc(self._le[int(m[1])]))).encode(), MIME['.js'])
        return self._goi.get(p)

    def noi_goc(self, ma, dong):
        """('0123456789abcdef.js', 120) -> ('ns-luong.js', 35): dòng này của gói nằm ở đâu trong mã gốc. Không biết thì None."""
        return tim_dong(self.trong.get(self._dau_goi + ma) or [], dong)

    def ban(self):
        """Dấu của bản giao diện đang chạy, nhớ 10 giây. Mọi trang đang mở hỏi câu này đều đặn nên tính thẳng từ chữ của các tệp nguồn, không chờ gộp và nén. Chữ như cũ thì mở lại máy vẫn ra dấu cũ."""
        if time.monotonic() - self._ban[0] > 10 or not self._ban[1]:
            with self._khoa_ban:
                luc, dau_, cu = self._ban
                if time.monotonic() - luc > 10 or not dau_:
                    try:
                        html, css, js, moc = self._dau_nay()
                        if moc != cu or not dau_:
                            dau_ = self._dau_chu([html, *map(self._doc, css + js)])
                    except FileNotFoundError:
                        moc, dau_ = None, self.trang().the[1:9]
                    self._ban = time.monotonic(), dau_, moc
        return self._ban[1]

    def _dau_chu(self, chu):
        """Dấu của mọi thứ làm nên các gói: chữ nguồn kèm mã của ảnh, cách chia gói, và chính mã gộp."""
        h = hashlib.sha256(self._anh()('\0'.join(chu)).encode())
        h.update(repr((sorted((k, sorted(v)) for k, v in self._sau().items()), sorted(self._ham.items()), self._goc, self._cuoi, self._quyen)).encode())
        for t in (__file__, gon_ma.__file__):
            with open(t, 'rb') as f:
                h.update(f.read())
        return h.hexdigest()[:8]

    def so_lieu(self):
        self.trang()
        return dict(self.so)

    def xoa_nho(self):
        with self._khoa:
            self._trang, self._ban = None, (0, '', None)
