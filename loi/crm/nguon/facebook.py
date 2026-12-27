"""Nối Facebook (Marketing API). Lớp Goi chỉ đọc. Lớp GoiLenh ở cuối tệp là nơi duy nhất đổi được tài khoản quảng cáo, chỉ gồm bật, tắt, đổi tên, đổi ngân sách ngày, nhân bản, tạo bài từ mẫu hoặc bài viết có sẵn; không có lệnh xóa.

Khóa do người dùng tự dán, nằm trong bi-mat.json như khóa POS Cake, luôn gửi ở đầu thư chứ không nằm trên đường dẫn."""
import datetime as dt
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode, urlsplit

from . import nhip_api

NGUON, BAN = 'facebook', 'v26.0'
CHUNG = {4, 17, 32, 341, 429, 613}  # giới hạn chung cho cả ứng dụng hoặc người dùng; mã 800xx chỉ riêng một tài khoản quảng cáo
QUA_NHANH = {4, 17, 32, 341, 613, *range(80000, 80015)}
THIEU_QUYEN = {3, 10, *range(200, 300)}
MOI_TRANG, NGHI = 500, (2, 6)
TIN = 'onsite_conversion.messaging_conversation_started_7d'
MUA = ('omni_purchase', 'purchase', 'onsite_conversion.purchase')  # cùng một đơn có thể nằm ở cả ba tên: chỉ lấy tên đầu tiên có số
COT = 'ad_id,ad_name,adset_id,adset_name,campaign_id,campaign_name,spend,impressions,inline_link_clicks,actions,action_values'


class LoiFacebook(Exception):
    """msg: lời cho người dùng, không bao giờ chứa khóa. khoa=True: khóa hỏng, phải chờ người sửa. nhieu=True: hỏi quá nhiều số một lần.
    loai: su_co (máy Facebook lỗi hoặc quá tải), gioi_han, quyen, het_han, mang, cham, khac. ma: mã lỗi của Facebook."""
    def __init__(self, msg, khoa=False, nhieu=False, tam=False, loai='khac', ma='', phu=0, mo_ho=False):
        super().__init__(msg)
        self.msg, self.khoa, self.nhieu, self.tam, self.loai, self.ma = msg, khoa, nhieu, tam, loai, ma
        self.phu, self.mo_ho = phu, mo_ho  # phu: mã con. mo_ho=True: lệnh có thể đã tới Facebook, phải đọc lại mới biết


def goc():
    """Địa chỉ API. Chỉ bài kiểm được đổi, và chỉ đổi về chính máy này."""
    g = os.environ.get('FACEBOOK_GOC', '').rstrip('/')
    try:
        u = urlsplit(g)
        if u.scheme == 'http' and u.hostname == '127.0.0.1' and not u.username:
            return g
    except ValueError:
        pass
    return f'https://graph.facebook.com/{BAN}'


class _KhongChuyenHuong(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None  # đi theo chuyển hướng là đưa khóa cho máy khác


_mo = nhip_api.Cua('facebook', urllib.request.build_opener(_KhongChuyenHuong, *([urllib.request.ProxyHandler({})] if goc().startswith('http:') else [])))


def so(v):
    try:
        return max(int(round(float(v or 0))), 0)
    except (TypeError, ValueError, OverflowError):
        return 0


def _loi(ma, than, khoa):
    try:
        e = json.loads(than).get('error')
    except (ValueError, AttributeError):
        e = None
    e = e if isinstance(e, dict) else {}
    c, phu = so(e.get('code')), so(e.get('error_subcode'))
    chu = re.sub(r'\s+', ' ', str(e.get('error_user_msg') or e.get('message') or '').replace(khoa, ''))[:200]
    if c == 190 or c == 102 or ma == 401:
        return LoiFacebook('Khóa Facebook đã hết hạn hoặc bị thu hồi. Tạo khóa mới rồi dán lại', khoa=True, loai='het_han', ma=str(c or ma))
    if phu == 1487534 or 'reduce the amount of data' in chu.lower():
        return LoiFacebook('Facebook báo hỏi quá nhiều số một lần', nhieu=True)
    if c in QUA_NHANH or ma == 429:
        return LoiFacebook('Facebook đang giới hạn số lần đọc. CRM sẽ tự thử lại sau', tam=True, loai='gioi_han', ma=str(c or ma))
    if c in THIEU_QUYEN or ma == 403:
        return LoiFacebook('Khóa Facebook chưa được xem tài khoản quảng cáo này. Cấp quyền ads_read rồi thử lại', khoa=True, loai='quyen', ma=str(c or ma))
    if c in (1, 2) or ma >= 500:
        return LoiFacebook('Facebook đang quá tải hoặc gặp sự cố. CRM sẽ tự thử lại sau', tam=True, loai='su_co', ma=str(c or ma))
    return LoiFacebook('Facebook không trả số: ' + (chu or f'mã {ma}'), ma=str(c or ma))


def doc_muc(dau, tk=''):
    """Mức đã dùng Facebook gửi kèm mỗi lần trả lời: {'' là chung, còn lại là ID tài khoản: [phần trăm, số giây nữa mới lấy lại được]}."""
    kq = {}

    def them(ai, pct, cho=0):
        try:
            pct, cho = min(max(float(pct or 0), 0), 999), min(max(float(cho or 0), 0), 86400)
        except (TypeError, ValueError):
            return
        cu = kq.get(ai, [0, 0])
        kq[ai] = [max(cu[0], round(pct)), max(cu[1], round(cho))]

    def doc(ten):
        try:
            d = json.loads(dau.get(ten) or '{}')
        except (ValueError, TypeError, AttributeError):
            d = {}
        return d if isinstance(d, dict) else {}
    lon = lambda d: max((so(d.get(k)) for k in ('call_count', 'total_time', 'total_cputime')), default=0)  # noqa: E731
    d = doc('X-App-Usage')
    if d:
        them('', lon(d))
    d = doc('X-FB-Ads-Insights-Throttle')
    if d:
        them('', d.get('app_id_util_pct'))
        them(tk, d.get('acc_id_util_pct'))
    d = doc('X-Ad-Account-Usage')
    if d:  # giây; chỉ là lúc bộ đếm về 0, nên chưa đầy thì không phải chờ
        them(tk, d.get('acc_id_util_pct'), d.get('reset_time_duration') if so(d.get('acc_id_util_pct')) >= 100 else 0)
    for ds in doc('X-Business-Use-Case-Usage').values():
        for e in ds if isinstance(ds, list) else []:
            if isinstance(e, dict) and str(e.get('type')).startswith('ads_'):
                them(tk, lon(e), so(e.get('estimated_time_to_regain_access')) * 60)  # phút
    return kq


class Goi:
    def __init__(self, khoa, han=None):
        self.khoa, self.het = khoa, time.monotonic() + han if han else None
        self.muc = {}  # {ai: dict(pct, het)}, mức mới nhất Facebook báo; het: lúc lấy lại được, '' là không phải chờ

    def _ghi_muc(self, dau, duong):
        m = re.match(r'/act_(\d+)', duong)
        for ai, (pct, cho) in doc_muc(dau, m[1] if m else '').items():
            nay = dt.datetime.now()
            self.muc[ai] = dict(pct=pct, luc=nay.isoformat(timespec='seconds'), het=(nay + dt.timedelta(seconds=cho)).isoformat(timespec='seconds') if cho else '')

    def hoi_han(self):
        """Hỏi một câu nhẹ nhất để biết Facebook có đang giới hạn không. Trả True nếu đang bị giới hạn chung. Trục trặc khác thì để lượt lấy số tự báo."""
        try:
            self.get('/me', fields='id')
        except LoiFacebook as e:
            return e.loai == 'gioi_han'
        return False

    def get(self, duong, **q):
        url = f'{goc()}{duong}?{urlencode(q)}'
        for lan in range(3):
            con = self.het - time.monotonic() if self.het else 90
            if con <= 0:
                raise LoiFacebook('Facebook trả lời quá chậm. Thử lại sau ít phút', tam=True, loai='cham')
            lai = True
            try:
                with _mo.open(urllib.request.Request(url, headers={'Authorization': 'Bearer ' + self.khoa, 'Accept': 'application/json', 'User-Agent': 'CRM'}), timeout=min(con, 90)) as r:
                    self._ghi_muc(r.headers, duong)
                    d = json.loads(r.read(50_000_001))
                if isinstance(d, dict):
                    return d
                loi = LoiFacebook('Facebook trả về nội dung không đọc được', tam=True)
            except urllib.error.HTTPError as e:
                self._ghi_muc(e.headers, duong)
                try:
                    than = e.read(100_000)
                except (OSError, http.client.HTTPException):
                    than = b''
                loi = _loi(e.code, than, self.khoa)
                lai = loi.tam and 'giới hạn' not in loi.msg  # bị giới hạn mà gọi tiếp thì càng bị khóa lâu
                e.close()
            except ValueError:
                loi = LoiFacebook('Facebook trả về nội dung không đọc được', tam=True)
            except (OSError, http.client.HTTPException):
                loi = LoiFacebook('Không kết nối được tới Facebook. Kiểm tra mạng của máy chủ CRM', tam=True, loai='mang')
            if not lai or lan == 2 or (self.het and time.monotonic() + NGHI[lan] >= self.het):
                break
            time.sleep(NGHI[lan] if goc().startswith('https:') else 0)
        raise loi from None

    def het_trang(self, duong, **q):
        """Đọc hết các trang bằng dấu trang. Không dùng đường dẫn "next" Facebook trả về vì trong đó có khóa."""
        kq, sau = [], ''
        for _ in range(400):
            d = self.get(duong, **q, **({'after': sau} if sau else {}))
            ds = d.get('data')
            if not isinstance(ds, list):
                raise LoiFacebook('Facebook trả về nội dung không đọc được')
            kq += [x for x in ds if isinstance(x, dict)]
            trang = d.get('paging') if isinstance(d.get('paging'), dict) else {}
            moi = (trang.get('cursors') or {}).get('after') if trang.get('next') else ''
            if not moi or moi == sau:
                return kq
            sau = moi
        raise LoiFacebook('Facebook trả về quá nhiều trang', nhieu=True)

    def tai_khoan(self):
        """Mọi tài khoản quảng cáo khóa này xem được."""
        return [dict(id=re.sub(r'\D', '', str(x['id'])), ten=str(x.get('name') or x['id'])[:120], tien_te=str(x.get('currency') or ''), chay=x.get('account_status') == 1)
                for x in self.het_trang('/me/adaccounts', fields='id,name,account_status,currency', limit=200) if x.get('id')]

    def theo_ngay(self, tk, tu, den, chia=2):
        """Số từng mẩu quảng cáo, từng ngày. Khoảng nào nhiều số quá thì tự chia đôi. Facebook hay trả "sự cố" khi câu hỏi quá nặng, nên lỗi đó cũng chia, tối đa `chia` lần."""
        try:
            ds = self.het_trang(f'/act_{tk}/insights', level='ad', time_increment=1, time_range=json.dumps(dict(since=tu, until=den)), fields=COT,
                                use_unified_attribution_setting='true', limit=MOI_TRANG)
        except LoiFacebook as e:
            a, b = dt.date.fromisoformat(tu), dt.date.fromisoformat(den)
            nang = e.loai == 'su_co' and chia > 0
            if not (e.nhieu or nang) or a >= b:
                raise
            chia -= nang
            giua = a + (b - a) // 2
            return self.theo_ngay(tk, tu, giua.isoformat(), chia) + self.theo_ngay(tk, (giua + dt.timedelta(1)).isoformat(), den, chia)
        kq = []
        for x in ds:
            if x.get('ad_id') and x.get('campaign_id') and x.get('date_start'):
                sl, gt = ({str(a.get('action_type')): a.get('value') for a in x.get(k) or [] if isinstance(a, dict)} for k in ('actions', 'action_values'))
                mua = next((m for m in MUA if so(sl.get(m))), MUA[0])
                kq.append(dict(ngay=str(x['date_start'])[:10], id=str(x['ad_id']), ten=str(x.get('ad_name') or ''), nhom_id=str(x.get('adset_id') or ''), nhom=str(x.get('adset_name') or ''),
                               camp_id=str(x['campaign_id']), camp=str(x.get('campaign_name') or x['campaign_id']), chi=so(x.get('spend')), hien_thi=so(x.get('impressions')),
                               click=so(x.get('inline_link_clicks')), tin_nhan=so(sl.get(TIN)), don_fb=so(sl.get(mua)), dt_fb=so(gt.get(mua))))
        return kq

    def dang_bat(self, tk):
        """(chiến dịch, nhóm) đang chạy lúc này, kèm ngân sách ngày. Tiền Việt không có phần lẻ nên ngân sách là số đồng."""
        loc = dict(effective_status='["ACTIVE"]', limit=200)
        return (self.het_trang(f'/act_{tk}/campaigns', fields='id,name,daily_budget', **loc),
                self.het_trang(f'/act_{tk}/adsets', fields='id,name,campaign_id,daily_budget,optimization_goal', **loc))

    def tra_id(self, ds, con=60):
        """{ID quảng cáo: thông tin}; ID Facebook không cho xem thì None. Một ID hỏng làm hỏng cả lượt hỏi nên chia nhỏ dần, tối đa `con` lượt."""
        kq, cho = {}, [ds[i:i + 50] for i in range(0, len(ds), 50)]
        while cho and con > 0:
            lo, con = cho.pop(0), con - 1
            try:
                d = self.get('/', ids=','.join(lo), fields='name,account_id,campaign{id,name},adset{id,name}')
                kq.update({i: d.get(i) if isinstance(d.get(i), dict) and isinstance(d[i].get('campaign'), dict) else None for i in lo})
            except LoiFacebook as e:
                if e.tam or (e.khoa and 'hết hạn' in e.msg):
                    raise
                if len(lo) == 1:
                    kq[lo[0]] = None
                else:
                    cho += [lo[:len(lo) // 2], lo[len(lo) // 2:]]
        return kq


# ---------- Lệnh thay đổi ----------
COT_SUA = {'status', 'daily_budget', 'name'}
COT_CHEP = {'deep_copy', 'status_option', 'rename_options', 'start_time', 'campaign_id', 'adset_id'}
COT_TAO = {'name', 'adset_id', 'creative', 'status', 'execution_options'}
NUT_NHAN = {'MESSENGER': 'MESSAGE_PAGE', 'WHATSAPP': 'WHATSAPP_MESSAGE', 'INSTAGRAM_DIRECT': 'INSTAGRAM_MESSAGE'}  # nơi nhận tin của nhóm: loại nút bài viết phải mang theo
CHI_KIEM = ['validate_only']  # Facebook kiểm như thật, có lỗi thì báo, nhưng không tạo gì
BAI_KHAC_TRANG = {1885557, 1885029, 1487346}  # bài viết không thuộc Page của quảng cáo, hoặc khóa không thấy được bài đó
QUYEN_TRANG = ('pages_show_list', 'pages_read_engagement', 'pages_manage_ads')


def _mau_duoc(m):
    if not isinstance(m, dict):
        return False
    if set(m) == {'object_story_id', 'call_to_action'}:
        return any(m['call_to_action'] == nut_nhan(noi) for noi in NUT_NHAN)
    return set(m) in ({'creative_id'}, {'object_story_id'})


def nut_nhan(noi):
    """Nút nhắn tin cho bài viết có sẵn, theo nơi nhận tin của nhóm. Nhóm không nhận tin nhắn thì None."""
    return dict(type=NUT_NHAN[noi], value=dict(app_destination=noi)) if noi in NUT_NHAN else None


def _duoc(duong, d):
    """Chỉ cho qua đúng các lệnh phần mềm cần. Viết nhầm chỗ khác cũng không xóa hay sửa thứ khác được."""
    m = re.fullmatch(r'/([0-9]+)(/copies)?', duong)
    if m:
        cho = COT_CHEP if m[2] else COT_SUA
        tt = d.get('status_option' if m[2] else 'status', 'PAUSED')
    else:
        m = re.fullmatch(r'/act_[0-9]+/ads', duong)
        cho, tt = COT_TAO, d.get('status', 'PAUSED')
        if m and (not _mau_duoc(d.get('creative')) or d.get('execution_options', CHI_KIEM) != CHI_KIEM):
            return False
    return bool(m) and set(d) <= cho and tt in ('ACTIVE', 'PAUSED')


def _loi_lenh(ma, than, khoa):
    try:
        e = json.loads(than).get('error')
    except (ValueError, AttributeError):
        e = None
    e = e if isinstance(e, dict) else {}
    c, phu = so(e.get('code')), so(e.get('error_subcode'))
    chu = re.sub(r'\s+', ' ', ' '.join(str(e.get(k) or '') for k in ('error_user_title', 'error_user_msg')).strip() or str(e.get('message') or '')).replace(khoa, '')[:300]
    kq = lambda msg, **k: LoiFacebook(msg, ma=str(c or ma), phu=phu, **k)  # noqa: E731
    if c in (190, 102) or ma == 401:
        return kq('Khóa Facebook đã hết hạn hoặc bị thu hồi. Tạo khóa mới rồi dán lại', khoa=True, loai='het_han')
    if phu == 1487632:
        return kq('Facebook chỉ cho đổi ngân sách một nhóm 4 lần mỗi giờ. Đợi một giờ rồi làm lại', loai='gioi_han')
    if phu == 4841018:
        return kq('Facebook chỉ cho sửa mỗi camp 30 giây một lần. Đợi chút rồi làm lại', tam=True, loai='cho_30')
    if {c, phu} & BAI_KHAC_TRANG or re.search(r"owned by the Page|Page permission|access to create ads for this Page", chu, re.I):
        return kq(f'Facebook không cho chạy quảng cáo bằng Page này. Facebook báo: {chu}', loai='quyen_trang')
    if c in QUA_NHANH or ma == 429:
        return kq('Facebook đang giới hạn số lần gọi. Đợi ít phút rồi làm lại', loai='gioi_han')
    if c in THIEU_QUYEN or ma == 403:
        return kq('Khóa Facebook chưa có quyền sửa quảng cáo này. Khóa cần quyền ads_management và được giao tài khoản với quyền quản lý chiến dịch' + (f'. Facebook báo: {chu}' if chu else ''), loai='quyen')
    if c in (1, 2) or ma >= 500 or not e:
        return kq('Facebook gặp sự cố khi đang nhận lệnh', tam=True, loai='su_co', mo_ho=True)
    return kq('Facebook không nhận lệnh: ' + (chu or 'không nói lý do') + f' (mã {c or ma}' + (f'/{phu}' if phu else '') + ')')


class GoiLenh(Goi):
    def post(self, duong, **d):
        """Gửi một lệnh, không bao giờ tự gửi lại: gửi lại lệnh nhân bản là ra hai camp. Lỗi mo_ho=True thì nơi gọi phải đọc lại để biết đã chạy chưa."""
        if not _duoc(duong, d):
            raise ValueError('Lệnh Facebook ngoài danh sách cho phép')
        than = urlencode({k: json.dumps(v) if isinstance(v, (dict, list, bool)) else v for k, v in d.items()}).encode()
        con = min(self.het - time.monotonic(), 60) if self.het else 60
        if con <= 1:
            raise LoiFacebook('Facebook trả lời quá chậm. Thử lại sau ít phút', tam=True, loai='cham')
        yc = urllib.request.Request(goc() + duong, than, {'Authorization': 'Bearer ' + self.khoa, 'Accept': 'application/json', 'User-Agent': 'CRM', 'Content-Type': 'application/x-www-form-urlencoded'}, method='POST')
        try:
            with _mo.open(yc, timeout=con) as r:
                self._ghi_muc(r.headers, duong)
                kq = json.loads(r.read(5_000_001))
            if isinstance(kq, dict):
                return kq
        except urllib.error.HTTPError as e:
            self._ghi_muc(e.headers, duong)
            try:
                than = e.read(100_000)
            except (OSError, http.client.HTTPException):
                than = b''
            e.close()
            raise _loi_lenh(e.code, than, self.khoa) from None
        except ValueError:
            pass
        except (OSError, http.client.HTTPException):
            raise LoiFacebook('Mất kết nối khi đang gửi lệnh tới Facebook', tam=True, loai='mang', mo_ho=True) from None
        raise LoiFacebook('Facebook trả về nội dung không đọc được', tam=True, mo_ho=True)

    def quyen(self):
        """{tên quyền: đã cấp}. Khóa loại không hỏi được thì trả {}."""
        try:
            return {str(x.get('permission')): x.get('status') == 'granted' for x in self.het_trang('/me/permissions')}
        except LoiFacebook as e:
            if e.tam or e.loai in ('het_han', 'gioi_han'):
                raise
            return {}

    def trang(self):
        """{ID Page: dict(ten, duoc)} những Page khóa này thấy. duoc: được giao việc tạo quảng cáo. Có khóa không thấy Page dù vẫn chạy được, nên chỉ dùng để giải thích, không dùng để chặn."""
        return {str(x['id']): dict(ten=str(x.get('name') or x['id'])[:120], duoc='ADVERTISE' in (x.get('tasks') or [])) for x in self.het_trang('/me/accounts', fields='id,name,tasks', limit=100) if x.get('id')}
