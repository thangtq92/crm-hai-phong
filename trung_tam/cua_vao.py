"""Cửa vào của CRM: ai được đi tiếp trước khi hệ thống làm bất cứ việc gì khác. Bốn lớp, theo thứ tự:
1. địa chỉ Chủ hệ thống chặn tay   2. máy quét, máy gom dữ liệu cho AI tự khai tên   3. địa chỉ vừa dò phá, đang bị khóa tạm   4. địa chỉ ngoài Việt Nam.
Ngoại lệ: vài đường chỉ đọc cho phiên Claude trên cloud (LOI_DOC), đúng khóa thì chỉ còn xét lớp 1. Sai khóa thì đi đủ bốn lớp như mọi người.
Thêm đúng một đường ghi cho phiên đó báo tiến độ (LOI_GHI), khóa riêng, khai riêng cả phương thức: khóa đọc không ghi được, khóa ghi không đọc được. Chủ dự án duyệt 29/12/2026.
Và một đường trong dự án Dịch vụ (LOI_DU_AN) để phiên đó lấy, nộp bước của Trợ lý chuyên môn bằng khóa hpa_ của chính dự án. Chủ dự án duyệt 01/01/2027.
Gọi thẳng trên máy chủ (127.0.0.1, không qua máy chủ web) thì không xét: canh CRM, đưa bản mới lên và các bộ kiểm đi đường đó.
Lớp 2 và 3 chung một mức (chan_may), lớp 4 mức riêng (chan_nuoc): tắt, chỉ ghi lại, chặn. Mặc định chỉ ghi lại: không từ chối ai, chỉ đánh dấu may_ghi, khoa_ghi, nuoc_ghi để đếm.
Cổng đối tác (/doi-tac, /dt/) đi qua cùng bốn lớp, riêng lớp 4 có mức riêng (chan_nuoc_dt) và dấu riêng nuoc_dt: khách của dự án có thể đang ở nước ngoài. Cổng đang tắt thì theo mức chung.
Đếm hành vi chỉ nằm trong bộ nhớ, có trần. Cài đặt nằm trong bảng rieng. Chặn ở đây chứ không ở tường lửa: chứng chỉ https được gia hạn từ nước ngoài."""
import datetime as dt
import functools
import hashlib
import hmac
import json
import logging
import re
import threading
import time
from collections import OrderedDict

from . import cai_dat_ht, dai_nuoc, nen, tai_khoan

TAT, GHI, CHAN = 0, 1, 2
# Trang xem trước link: chỉ được thẻ tên, ảnh của màn. Tên máy giả được nên các máy này cũng không bao giờ nhận mã giao diện
XEM_TRUOC = re.compile(r'facebookexternalhit|facebookcatalog|facebot|twitterbot|slackbot|slack-imgproxy|telegrambot|whatsapp|skypeuripreview|linkedinbot|discordbot|viber|zalobot|zalo(?:spider|crawler|-?preview)', re.I)
AI = ('gptbot', 'chatgpt', 'oai-searchbot', 'openai', 'claudebot', 'claude-user', 'claude-web', 'claude-searchbot', 'claude-code', 'anthropic', 'ccbot', 'bytespider', 'tiktokspider', 'perplexity', 'amazonbot', 'applebot-extended', 'meta-externalagent',
      'meta-externalfetcher', 'facebookbot', 'cohere', 'diffbot', 'imagesiftbot', 'omgili', 'webzio', 'timpibot', 'youbot', 'ai2bot', 'google-extended', 'google-cloudvertexbot', 'gemini-deep', 'mistralai', 'deepseek', 'petalbot', 'pangubot', 'sbintuitions',
      'velenpublicwebcrawler', 'kangaroo bot', 'firecrawl', 'duckassistbot', 'iaskspider', 'phindbot', 'devinai', 'cursor/', 'ahrefsbot', 'semrushbot', 'mj12bot', 'dotbot', 'dataforseo', 'blexbot', 'barkrowler', 'serpstat', 'img2dataset')
QUET = ('curl/', 'wget/', 'python-requests', 'python-urllib', 'python-httpx', 'python/', 'aiohttp', 'scrapy', 'httpx', 'go-http-client', 'libwww-perl', 'lwp::', 'java/', 'apache-httpclient', 'axios/', 'node-fetch', 'undici', 'guzzlehttp', 'postman',
        'insomnia', 'httpie', 'headlesschrome', 'phantomjs', 'puppeteer', 'playwright', 'selenium', 'nikto', 'sqlmap', 'nmap', 'zgrab', 'masscan', 'nuclei', 'gobuster', 'dirbuster', 'ffuf', 'feroxbuster', 'wfuzz', 'wpscan', 'burp', 'zaproxy',
        'acunetix', 'nessus', 'openvas', 'qualys', 'censys', 'shodan', 'expanse', 'internetmeasurement', 'internet-measurement', 'netcraft', 'leakix', 'l9explore', 'l9tcpid', 'projectdiscovery', 'modatscanner', 'jndi:', 'arachni', 'whatweb', 'httrack', 'webcopier')
_TEN_XAU = re.compile('|'.join(map(re.escape, AI + QUET)), re.I)
# Đường không có ở CRM mà máy dò hay thử. Người thật không bao giờ gõ
BAY = re.compile(r'\.(?:php\d?|aspx?|jsp|cgi|env|git|svn|sql|bak|old|swp|zip|tar|gz|tgz|rar|7z|db|sqlite|log|ini|ya?ml|pem|key|py|pyc|map|sh|conf)(?:$|[/~.])|/\.|/(?:wp-|wordpress|phpmyadmin|pma|mysql|cgi-bin|vendor/|actuator|solr|jenkins|manager/html|boaform|hnap1|owa/|ecp/|autodiscover|telescope|_ignition|xmlrpc|console/|debug/|server-status|graphql|swagger|api-docs|backup)', re.I)
CUA_SO, DIEM_KHOA, KHAC_DUONG, MOI_PHUT = 300, 30, 60, 600  # giây; điểm; số đường khác nhau bị từ chối; lượt mỗi phút khi chưa ai đăng nhập
MUC_KHOA = (600, 1800, 7200, 43200, 86400)  # giây, lần khóa sau lâu hơn lần trước
TRANG_DT = ('/doi-tac', '/doi-tac/')
TEP_DT, ANH_DT = (*TRANG_DT, '/tt/js/doi-tac.js', '/tt/css/doi-tac.css'), ('/tt/img/logo-trang.png', '/tt/img/icon-192.png', '/favicon.ico')  # ảnh dùng chung với trang đăng nhập
GIU_QUEN, GIU_SO = 1800, 2000  # giây một địa chỉ được miễn khóa sau lượt gọi có đăng nhập; số địa chỉ giữ trong bộ nhớ
KHACH_NGOAI = 'Khách đối tác vào từ ngoài Việt Nam'
LY_DO = {'cam_tay': 'Chủ hệ thống chặn', 'may_quet': 'Máy quét, máy AI', 'khoa': 'Khóa tạm vì dò phá', 'nuoc': 'Ngoài Việt Nam'}
_so, _quen, _da_ghi, _khoa = OrderedDict(), OrderedDict(), OrderedDict(), threading.Lock()
_kho = None
LOI_DOC = {}  # {đường GET chỉ đọc: hàm nhận các dòng tiêu đề, so khóa}, do xem_tu_xa.loi_doc khai. Đúng khóa còn hạn thì qua lớp 2, 3, 4; lớp 1 vẫn chặn được
LOI_GHI = {}  # {(phương thức, đường): xem_tu_xa.Khoa}, do Khoa.loi_ghi khai. Chỉ có đường báo tiến độ; thêm đường khác phải được chủ dự án duyệt
LOI_DU_AN = {}  # {đường trong dự án: hàm(h, mã dự án) hỏi dự án khóa có đúng không}, do tc_tu_xa khai, GET và POST. Thêm đường khác phải được chủ dự án duyệt
_DU_AN = re.compile(r'/([a-z][a-z0-9-]{1,30})(/.+)')
THEO = {}  # {(phương thức, đường): hàm nhận lượt gọi vừa xong}, do xem_tu_xa.Khoa khai: ghi nơi nào vừa dùng khóa, được hay bị từ chối
mang = functools.lru_cache(4096)(tai_khoan._mang)


@functools.lru_cache(1024)
def loai_may(may):
    """'xem_truoc', 'xau' hoặc ''. Nhớ kết quả: so hơn trăm tên mất 0,3 ms, mà trình duyệt của mọi người chỉ có vài chục kiểu."""
    if XEM_TRUOC.search(may) and 'mobile' not in may.lower():
        return 'xem_truoc'
    return 'xau' if _TEN_XAU.search(may) else ''


# ---------- Cài đặt ----------
def lay():
    """{cho: [{id, dai, ghi, het, ai, luc}], cam: [như cho], ct: [{id, tk, het, ai, luc}]}. ct: tài khoản đi công tác nước ngoài."""
    global _kho
    if _kho is None:
        r = nen.db().execute("SELECT gia_tri FROM rieng WHERE khoa='cua_vao'").fetchone()
        d = {'cho': [], 'cam': [], 'ct': []} | (json.loads(r[0]) if r else {})
        _kho = d | {'_cho': [_dai(i) for i in d['cho']], '_cam': [_dai(i) for i in d['cam']]}
    return _kho


def _dai(i):
    import ipaddress
    n = ipaddress.ip_network(i['dai'])
    return n.version, int(n.network_address), int(n.broadcast_address), i['het']


def dat(ham):
    """ham(d) sửa bản chép của cài đặt. Bỏ luôn mục đã hết hạn quá 30 ngày."""
    global _kho
    with nen.ghi() as db:
        _kho = None
        d = json.loads(json.dumps({k: v for k, v in lay().items() if k[0] != '_'}))
        ham(d)
        cu = nen.lui_ngay(30)
        d = {k: [i for i in v if i['het'] > cu] for k, v in d.items()}
        db.execute("INSERT OR REPLACE INTO rieng VALUES('cua_vao',?)", (json.dumps(d, ensure_ascii=False),))
    _kho = None


def _trong(ds, ip):
    a = dai_nuoc.chuan(ip) if ds else None
    if a is None:
        return False
    v, n, nay = a.version, int(a), nen.bay_gio()
    return any(d[0] == v and d[1] <= n <= d[2] and d[3] > nay for d in ds)


def muc():
    """Mức chặn theo nước đang có hiệu lực. Chưa có bảng địa chỉ thì luôn là tắt."""
    return cai_dat_ht.lay()['chan_nuoc'] if dai_nuoc.CO else TAT


def muc_may():
    """Mức với máy quét, máy AI và địa chỉ dò phá."""
    return cai_dat_ht.lay()['chan_may']


def muc_dt():
    """Mức với khách của đối tác ở ngoài Việt Nam."""
    return cai_dat_ht.lay()['chan_nuoc_dt'] if dai_nuoc.CO else TAT


def la_ngoai(ip, m=None):
    """Địa chỉ ngoài Việt Nam và không nằm trong danh sách cho qua. m: mức đang xét, bỏ trống là mức chung."""
    return (muc() if m is None else m) != TAT and dai_nuoc.nuoc(ip)[0] == dai_nuoc.NGOAI and not _trong(lay()['_cho'], ip)


def cong_tac(uid=None):
    nay = nen.bay_gio()
    return any(i['het'] > nay and uid in (None, i['tk']) for i in lay()['ct'])


def ma_bao(ip, ngay=None):
    """Mã ngắn để người bị chặn đọc cho quản trị. Cùng một nơi trong ngày thì cùng một mã, không suy ngược ra địa chỉ được."""
    return hmac.new(nen.khoa_rieng(), f'cua|{mang(ip)}|{ngay or time.strftime("%Y%m%d")}'.encode(), hashlib.sha256).hexdigest()[:8].upper()


# ---------- Xét ----------
def xet(h, method, d):
    """None: đi tiếp. 'xem_truoc': chỉ trả thẻ tên và ảnh. Hoặc (mã trả lời, lý do, số giây chờ)."""
    ip = h.ip()
    if ip in tai_khoan.MAY_NAY:
        return None
    may = h.headers.get('User-Agent') or ''
    loai = loai_may(may) if len(may) < 1000 else 'xau'  # trình duyệt thật khai tên dài nhất khoảng 500 chữ
    if _trong(lay()['_cam'], ip):
        return 403, 'cam_tay', 0
    if method == 'GET' and (khop := LOI_DOC.get(d)) and khop(h.headers) or (khoa := LOI_GHI.get((method, d))) and khoa.khop_dau(h.headers):
        h.ly_do = ''
        return None
    if method in ('GET', 'POST') and (p := _DU_AN.fullmatch(d or '')) and (khop := LOI_DU_AN.get(p[2])) and khop(h, p[1]):
        h.ly_do = ''
        return None
    m, ghi = muc_may(), []
    dt_ = (d.startswith('/dt/') or d in TEP_DT) and cai_dat_ht.lay()['cong_dt']
    if loai == 'xem_truoc' and CHAN in (m, muc()):  # máy của Facebook ở nước ngoài: bật chặn theo nước thì vẫn phải đọc được thẻ
        return 'xem_truoc'
    if m != TAT and (loai == 'xau' or not may.strip() and not h.headers.get('Cookie')):
        if m == CHAN:
            return 403, 'may_quet', 0
        ghi.append('may_ghi')
    if m != TAT and (con := con_khoa(ip, m == CHAN)) and not (h.headers.get('Cookie') and (h.khach_dt() if dt_ else h.nguoi())):
        if m == CHAN:
            return 429, 'khoa', con
        ghi.append('khoa_ghi')
    chung = d in ANH_DT and cai_dat_ht.lay()['cong_dt']  # một trong hai trang còn mở thì ảnh phải tải được
    mn = min(muc(), muc_dt()) if chung else muc_dt() if dt_ else muc()
    if la_ngoai(ip, mn):
        h.ngoai = True
        if mn == GHI:
            ghi += [] if chung else ['nuoc_dt' if dt_ else 'nuoc_ghi']
        elif dt_ or not (h.headers.get('Cookie') and h.nguoi()) and not (cong_tac() and _cua_dang_nhap(h, method, d)):
            return 403, 'nuoc', 0
    h.ly_do = ','.join(ghi)
    return None


def _cua_dang_nhap(h, method, d):
    """Có người đang đi công tác: ngoài nước mở được đúng trang đăng nhập và lệnh đăng nhập. Vào được hay không do vao_duoc() quyết."""
    return (method, d) == ('POST', '/tt/api/vao') or method == 'GET' and (d == '/tt/api/toi' or h.la_cong_khai(d))


def vao_duoc(ip, uid):
    """Đăng nhập từ nơi này được không, hỏi sau khi mật khẩu đã đúng."""
    return muc() != CHAN or not la_ngoai(ip) or cong_tac(uid)


def _lan_dau(khoa):
    with _khoa:
        if khoa in _da_ghi:
            return False
        _da_ghi[khoa] = 1
        if len(_da_ghi) > GIU_SO:
            _da_ghi.popitem(last=False)
        return True


def ghi_khach(u, ip):
    """Khách đối tác đang dùng từ nước ngoài: mỗi người, mỗi nơi, mỗi ngày một dòng nhật ký, để Chủ hệ thống biết là ai trước khi quyết có chặn không."""
    if _lan_dau(f"dt:{u['id']}:{mang(ip)}:{nen.hom_nay()}"):
        nen.nhat_ky(None, KHACH_NGOAI, f"{u['ten']}, từ {dai_nuoc.ten(dai_nuoc.nuoc(ip)[1])}, địa chỉ {ip}")


def giu_phien(u, tk, ip):
    """Phiên đang dùng mà nhảy sang địa chỉ ngoài nước: bỏ phiên, bắt đăng nhập lại. Mỗi nơi mới chỉ hỏi một lần vì đăng nhập đúng ở đâu thì nơi đó thành quen.
    Mức chỉ ghi lại: để nguyên phiên, ghi vào nhật ký mỗi người, mỗi nơi, mỗi ngày một dòng."""
    if not la_ngoai(ip):
        return True
    khoa = f"nhay:{u['id']}:{mang(ip)}:{nen.hom_nay()}"
    if muc() != CHAN:
        if _lan_dau(khoa) and not tai_khoan._la_quen(u['id'], ip):
            nen.nhat_ky(u['id'], 'Phiên nhảy ra ngoài Việt Nam', f'Mới ghi lại, chưa đăng xuất, địa chỉ {ip} ({dai_nuoc.ten(dai_nuoc.nuoc(ip)[1])})')
        return True
    ct = cong_tac(u['id'])
    if ct and tai_khoan._la_quen(u['id'], ip):
        return True
    nen.db().execute('DELETE FROM phien WHERE ma_bam=?', (tai_khoan.bam_tk(tk),))
    nen.nhat_ky(u['id'], 'Phiên nhảy ra ngoài Việt Nam', f'Đã đăng xuất, địa chỉ {ip} ({dai_nuoc.ten(dai_nuoc.nuoc(ip)[1])})')
    if not ct:  # người đã báo đi công tác thì chỉ hỏi lại mật khẩu, không làm phiền ai
        from . import thong_bao
        noi = dai_nuoc.ten(dai_nuoc.nuoc(ip)[1])
        thong_bao.bao('may_la', [u['id']], 'Tài khoản vừa được dùng từ ngoài Việt Nam', f'Lúc {nen.bay_gio()[11:16]}, từ {noi}. CRM đã đăng xuất lượt đó. Không phải bạn thì đổi mật khẩu ngay.', 'thong-bao?may=1', 'Xem máy đang vào', 'Tài khoản', khoa=khoa)
        thong_bao.bao('he_thong', [i for i in thong_bao.vai('chu') if i != u['id']], f"Tài khoản {u['ten']} vừa được dùng từ ngoài Việt Nam", f'Lúc {nen.bay_gio()[11:16]}, từ {noi}. CRM đã đăng xuất lượt đó. Hỏi người này có đang ở nước ngoài không.', 'suc-khoe', 'Xem bảo mật', 'Bảo mật', khoa=khoa)
    return False


def bao_lo_mk(uid, ip):
    """Có người gõ đúng mật khẩu từ nước ngoài khi tài khoản chưa được mở. Mỗi nơi mỗi ngày báo một lần."""
    from . import thong_bao
    noi, khoa, gio = dai_nuoc.ten(dai_nuoc.nuoc(ip)[1]), f'lomk:{uid}:{mang(ip)}:{nen.hom_nay()}', nen.bay_gio()[11:16]
    ten = nen.db().execute('SELECT ten FROM tai_khoan WHERE id=?', (uid,)).fetchone()[0]
    nen.nhat_ky(uid, 'Đúng mật khẩu từ ngoài Việt Nam, đã chặn', f'Địa chỉ {ip} ({noi})')
    thong_bao.bao('may_la', [uid], 'Có người gõ đúng mật khẩu của bạn từ ngoài Việt Nam', f'Lúc {gio}, từ {noi}. CRM không cho vào. Không phải bạn thì đổi mật khẩu ngay.', 'thong-bao?may=1', 'Xem máy đang vào', 'Tài khoản', khoa=khoa)
    thong_bao.bao('he_thong', [i for i in thong_bao.vai('chu') if i != uid], f'Có người gõ đúng mật khẩu của {ten} từ ngoài Việt Nam', f'Lúc {gio}, từ {noi}. CRM không cho vào. Người này đi công tác thì mở ở Cài đặt hệ thống, không thì đặt lại mật khẩu.', 'cai-dat-ht?muc=bm', 'Mở cài đặt', 'Bảo mật', khoa=khoa)


# ---------- Hành vi ----------
def con_khoa(ip, that=True):
    """Số giây còn bị khóa, 0 nếu không. that=False: khóa trên giấy ở mức chỉ ghi lại, đổi sang mức chặn thì không thành khóa thật."""
    r = _so.get(mang(ip))
    return max(0, int(r['den'] - time.time())) if r and r['that'] == that else 0


def sau(h, method):
    """Sau mỗi lượt: đếm điểm nghi ngờ của địa chỉ chưa đăng nhập. Có người của mình đang dùng ở đó thì không bao giờ khóa."""
    if theo := THEO.get((method, h.sach)):
        theo(h)
    ip = h.ip()
    muc_ = muc_may()
    if muc_ == TAT or ip in tai_khoan.MAY_NAY or h.sach == '/healthz':
        return
    m, nay, that = mang(ip), time.time(), muc_ == CHAN
    if (h.co_nguoi or 0) < 0:
        return  # khách đối tác đang đăng nhập: có trần nhịp riêng, và không xóa được điểm dò phá của địa chỉ
    if h.co_nguoi:
        with _khoa:
            _quen[m] = nay
            _quen.move_to_end(m)
            if len(_quen) > GIU_SO:
                _quen.popitem(last=False)
            _so.pop(m, None)
        return
    if h.ly_do in LY_DO:
        return  # đã bị chặn ở cửa, đếm thêm không để làm gì
    d, tu_choi, sang = h.sach, h.ma_tra in (400, 401, 403, 404, 405), h.ma_tra == 302  # sang: đoán tên dự án, tên có thật hay không đều được đưa về trang đăng nhập
    diem = 10 if d is None or BAY.search(d) else 2 if h.ma_tra in (400, 404, 405) else 0
    with _khoa:
        r = _so.get(m)
        if r is None or nay - r['tu'] > CUA_SO:
            r = _so[m] = dict(tu=nay, diem=0, duong=set(), phut=nay, lan=0, khoa=r['khoa'] if r else 0, den=r['den'] if r else 0, that=r['that'] if r else that)
            _so.move_to_end(m)
            while len(_so) > GIU_SO:
                _so.popitem(last=False)
        if nay - r['phut'] > 60:
            r['phut'], r['lan'] = nay, 0
        r['lan'] += 1
        r['diem'] += diem
        if (tu_choi or sang) and d and len(r['duong']) <= KHAC_DUONG:
            r['diem'] += 2 if sang and hash(d) not in r['duong'] else 0  # mở lại đúng một dự án nhiều lần thì không sao, thử nhiều tên mới tính
            r['duong'].add(hash(d))
        if r['that'] != that:  # vừa đổi mức: lần khóa trên giấy không tính cho khóa thật, và ngược lại
            r['that'], r['den'], r['khoa'] = that, 0, 0
        if r['den'] > nay or not (r['diem'] >= DIEM_KHOA or len(r['duong']) > KHAC_DUONG or r['lan'] > MOI_PHUT) or nay - _quen.get(m, 0) < GIU_QUEN:
            return
        if nay - r['den'] > 172_800:
            r['khoa'] = 0
        r['den'] = nay + MUC_KHOA[min(r['khoa'], len(MUC_KHOA) - 1)]
        r['khoa'] += 1
        r['diem'], r['duong'], r['lan'] = 0, set(), 0
        lau = r['den'] - nay
    try:
        if noi_quen(ip):  # văn phòng, nhà của nhân viên: từng đăng nhập đúng trong 90 ngày
            mo_khoa(ip)
            return
        nen.nhat_ky(None, 'Khóa tạm một địa chỉ' if that else 'Địa chỉ dò phá, mới ghi lại', f'{ip} dò phá, khóa {round(lau / 60)} phút' if that else f'{ip}, mức chặn thì đã khóa {round(lau / 60)} phút')
    except Exception:  # noqa: BLE001 - không ghi được thì vẫn khóa
        logging.warning('Không ghi được lần khóa tạm', exc_info=True)


def noi_quen(ip):
    return nen.db().execute('SELECT 1 FROM dia_chi_quen WHERE dau=? AND luc>? LIMIT 1', (tai_khoan._dau(ip), nen.lui_ngay(tai_khoan.GIU_QUEN))).fetchone() is not None


def mo_khoa(ip):
    with _khoa:
        return _so.pop(mang(ip), None) is not None


def dang_khoa():
    """{địa chỉ mạng: giờ mở lại}, chỉ những nơi đang bị khóa thật"""
    if muc_may() != CHAN:
        return {}
    nay = time.time()
    with _khoa:
        return {k: dt.datetime.fromtimestamp(r['den']).isoformat(timespec='seconds') for k, r in _so.items() if r['that'] and r['den'] > nay}
