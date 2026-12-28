"""Khách nhắn mà chưa ai trả lời. Dự án trả mốc giờ khách bắt đầu chờ (loi/crm/cho_khach.py); ở đây biết ca của từng người nên tính phút chờ trong giờ làm và chọn người báo:
- Quá 5 phút: người phụ trách nếu đang trong ca. Khách chưa ai phụ trách thì mọi người trực tin nhắn đang trong ca.
- Quá 15 phút: thêm trưởng nhóm (người chia khách), ưu tiên trưởng nhóm đang trong ca.
Mỗi người một dòng tin gộp mọi khách, tự hết khi khách đã được trả lời (tin_du_an.py lo). Ngoài giờ làm không báo, khách nhắn lúc đó tính từ đầu ca sau.
Hết ca cuối trong ngày thì gửi một tin tổng kết số khách bị bỏ sót theo ca. Không giữ bảng riêng: số theo ca tính lại từ tin nhắn, nên xem lại được 60 ngày."""
import datetime as dt
import json
import logging
import statistics

from . import du_an, nen, thong_bao, tro_ly, viec_phan_hoi
from . import ns_nen as N
from .nen import Loi, route, rows

NGUONG, NGUONG_TRUONG = 5, 15  # phút chờ trong giờ làm. Quá mức sau mà chưa ai trả lời thì tính là bỏ sót
NGHI, NGHI_TRUONG = 5, 15      # phút: có thêm khách mới chờ thì cách tin trước ít nhất chừng này mới báo lại
KHOA = ('cho5', 'cho15')
LUI, TOI = 5, 3                # ngày: khách nhắn trước kỳ nghỉ dồn sang ca đầu tiên sau đó; chờ quá 3 ngày thì thôi đếm
GIU = 60                       # ngày, bằng thời gian dự án giữ nội dung tin nhắn
SAU_CA = 5                     # phút sau ca cuối thì tổng kết


def _cong(ngay, n):
    return (dt.date.fromisoformat(ngay) + dt.timedelta(days=n)).isoformat()


def _phut(t):
    return t.hour * 60 + t.minute + t.second / 60


def _luc(ngay, phut):
    return dt.datetime.fromisoformat(ngay) + dt.timedelta(minutes=phut)


class Lich:
    """Giờ làm của cả đội trong một khoảng ngày: có ai trong ca là đội đang làm. Đã trừ ngày lễ, nghỉ trưa, đơn nghỉ được duyệt."""
    def __init__(self, tks, tu, den):
        d, tks = N.db(), sorted(set(tks)) or [0]  # 0: chưa nối được ai với tài khoản, tính theo ca đầu tiên
        o = ','.join('?' * len(tks))
        nv = {n['tai_khoan_id']: n for n in rows(d.execute(f'SELECT * FROM nhan_vien WHERE tai_khoan_id IN({o})', tks))}
        don, le, ca = {}, {r[0] for r in d.execute('SELECT ngay FROM ngay_le WHERE ngay BETWEEN ? AND ?', (tu, den))}, N.lich_ca()
        for r in rows(d.execute("SELECT * FROM don WHERE trang_thai='duyet' AND den>=? AND tu<=?", (tu, den))):
            don.setdefault(r['nv_id'], []).append(r)
        self.ca, self.doi = {}, {}  # ca: {ngày: {tên ca: [(phút đầu, phút cuối)]}}; doi: {ngày: các khoảng đã gộp}
        while tu <= den and ca:
            o_ca = self.ca[tu] = {}
            for i in tks:
                n = nv.get(i)
                if b := viec_phan_hoi._buoi(n, tu, ca, don.get(n['id'], []) if n else [], le):
                    o_ca.setdefault((N.ca_cua(n, ca) if n else ca[min(ca)])['ten'], set()).update(b)
            self.ca[tu] = dict(sorted(((k, sorted(v)) for k, v in o_ca.items()), key=lambda i: (i[1][0][0], i[0])))
            gop = self.doi[tu] = []
            for a, b in sorted(k for v in o_ca.values() for k in v):
                if gop and a <= gop[-1][1]:
                    gop[-1][1] = max(gop[-1][1], b)
                else:
                    gop.append([a, b])
            tu = _cong(tu, 1)

    def dang(self, t):
        return any(a <= _phut(t) < b for a, b in self.doi.get(t.date().isoformat(), ()))

    def bat_dau(self, t):
        """Lúc bắt đầu tính chờ: chính lúc khách nhắn, hoặc đầu ca kế tiếp nếu nhắn ngoài giờ. None: không có ca nào trong khoảng."""
        ngay = t.date().isoformat()
        for n in sorted(k for k in self.doi if k >= ngay):
            for a, b in self.doi[n]:
                if n > ngay or _phut(t) < b:
                    return max(t, _luc(n, a))
        return None

    def phut(self, tu, den):
        """Số phút trong giờ làm giữa hai lúc."""
        dau, cuoi = tu.date().isoformat(), den.date().isoformat()
        return sum(max(0, ((min(den, _luc(n, b)) - max(tu, _luc(n, a))).total_seconds()) / 60) for n, ds in self.doi.items() if dau <= n <= cuoi for a, b in ds)

    def ten_ca(self, t):
        """Lúc t thuộc ca nào. Hai ca chồng giờ nhau thì tính cho ca bắt đầu trước."""
        return next((k for k, ds in self.ca.get(t.date().isoformat(), {}).items() if any(a <= _phut(t) < b for a, b in ds)), '')


# ---------- Báo khi khách chờ ----------
def _lau(phut):
    return f'{int(phut)} phút' if phut < 60 else f'{int(phut // 60)} giờ' + (f' {int(phut % 60)} phút' if phut % 60 >= 1 else '')


def _tin(khoa, loai, ai, ds, tieu, them, duong, nut, nghi):
    """ds: [(phút chờ, mã)]. Cùng khuôn với bao_tin.mo ở dự án."""
    return dict(khoa=khoa, loai=loai, ai=ai, ids=[k for _, k in ds], tieu=tieu, nd=f'Khách chờ lâu nhất {_lau(max(ds)[0])}. {them}'.strip(), duong=duong, nut=nut, nghi=nghi, chu=False)


def tin(c, ng, luc):
    """Các tin đang mở từ phần `cho` của dự án. ng: {mã người trong dự án: tài khoản}."""
    if not c['ds']:
        return []
    ca = tro_ly.ca_nay({ng[u] for k in ('sale', 'truong') for u in c[k] if u in ng}, luc)
    trong = {u for k in ('sale', 'truong') for u in c[k] if u in ng and ca.get(ng[u], {}).get('dang')}
    lich = Lich([ng[u] for u in c['sale'] if u in ng], min(t[1][:10] for t in c['ds']), luc.date().isoformat())
    if not lich.dang(luc) and not trong:
        return []
    sale = [u for u in c['sale'] if u in trong]
    truong = [u for u in c['truong'] if u in trong] or c['truong']
    rieng, nang, chua = {}, [], 0
    for ma, tu, phu in c['ds']:
        phut = lich.phut(dt.datetime.fromisoformat(tu[:19]), luc)
        if phut < NGUONG:
            continue
        k = (phut, f'{ma}:{tu}')
        # Người phụ trách đã hết ca: người trong ca thấy được khách đó, không có ai thì trưởng nhóm
        ai = [phu] if phu in trong else (sale if phu is None else [u for u in sale if u in c['het']]) or truong
        if phut >= NGUONG_TRUONG:
            nang.append(k)
            chua += phu is None
            ai = [u for u in ai if u not in truong]  # trưởng nhóm đã có khách này ở tin quá 15 phút
        for u in ai:
            rieng.setdefault(u, []).append((*k, phu == u))
    kq = [_tin('cho5', 'cho_tra_loi', [u], [i[:2] for i in ds], f'{len(ds)} khách chờ trả lời quá {NGUONG} phút', 'Khách không cần trả lời thì bấm Xong.',
               '#tin-nhan?cho=lau&loai=INBOX' + ('&toi=1' if all(i[2] for i in ds) else ''), 'Trả lời khách', NGHI) for u, ds in rieng.items()]
    if nang:
        kq.append(_tin('cho15', 'cho_lau', truong, nang, f'{len(nang)} khách chờ quá {NGUONG_TRUONG} phút chưa ai trả lời', f'{chua} khách chưa có ai nhận.' if chua else '',
                       '#tin-nhan?cho=lau&loai=INBOX', 'Xem khách chờ', NGHI_TRUONG))
    return kq


def them(kq, ng, chi_cho=False):
    """Đưa tin khách chờ vào câu trả lời của dự án. chi_cho: chỉ giữ phần này. Phần này hỏng thì các tin khác vẫn đi."""
    if chi_cho:
        kq['tin'] = []
    if 'cho' in kq:
        try:
            kq['tin'] += tin(kq['cho'], ng, N.gio())
        except (KeyError, TypeError, ValueError, IndexError):
            logging.exception('Chưa tính được khách nhắn đang chờ')
            kq['hong'] = [*kq.get('hong', ()), 'cho']


def _doi(ma):
    """(quyền nhận tin đã ghi lần trước, {mã người trong dự án: tài khoản})."""
    from .tin_du_an import _nguoi  # nạp muộn: tin_du_an nạp tệp này
    r = nen.db().execute('SELECT nhan FROM tb_du_an WHERE ma=?', (ma,)).fetchone()
    return json.loads(r['nhan']) if r else {}, _nguoi(ma)


def _co_du_an(ma):
    return bool(nen.db().execute('SELECT 1 FROM du_an WHERE ma=? AND bat=1', (ma,)).fetchone())


def _truc(nhan, ng):
    """Tài khoản của người trực tin nhắn. Quản lý, trưởng nhóm chỉ tính khi dự án không có ai khác."""
    het = set(nhan.get('cho_tra_loi', ()))
    return [ng[u] for u in (nhan.get('cho_truc') or het) if u in ng]


def con_ca(ma):
    """Ngoài giờ hỏi thường ngày có cần hỏi dự án không: còn người trực trong ca, hoặc còn tin khách chờ phải dọn."""
    nhan, ng = _doi(ma)
    if not nhan.get('cho_tra_loi'):
        return False
    return any(v['dang'] for v in tro_ly.ca_nay(_truc(nhan, ng)).values()) or bool(nen.db().execute('SELECT 1 FROM tb_theo WHERE ma=? AND khoa IN(?,?)', (ma, *KHOA)).fetchone())


# ---------- Số theo ca ----------
def theo_ca(ma, ngay, luc=None):
    """{ngay, tong, ca: [{ten, gio, khach, qua, sot, con, phut}]}. khach: khách phải trả lời trong ca; qua: chờ quá 5 phút; sot: chờ quá 15 phút mà chưa ai trả lời, kể cả sau đó mới trả lời;
    con: tới giờ vẫn chưa ai trả lời; phut: số phút tới lần trả lời đầu tiên, lấy mức giữa. Mỗi khách đếm một lần trong mỗi ca."""
    luc, (nhan, ng) = luc or N.gio(), _doi(ma)
    dau, cuoi = _cong(ngay, -LUI), _cong(ngay, TOI)
    lich = Lich(_truc(nhan, ng), dau, cuoi)
    het_dem = min(luc, _luc(cuoi, 1440))
    o = {k: [] for k in lich.ca.get(ngay, ())}
    for ma_hoi, cho, tra, xong in du_an.goi(ma, 'GET', f'/noi-bo/cho-tra-loi?tu={dau}&den={ngay}', cho=15)['ds']:
        bd = lich.bat_dau(dt.datetime.fromisoformat(cho[:19]))
        if not bd or bd.date().isoformat() != ngay or bd > luc:
            continue
        ket = dt.datetime.fromisoformat((tra or xong)[:19]) if tra or xong else het_dem
        if ket < bd:  # đã trả lời từ ngoài giờ, trước khi vào ca
            continue
        o[lich.ten_ca(bd)].append((ma_hoi, lich.phut(bd, ket), bool(tra), bool(xong)))

    def so(ds):
        dem = lambda dk: len({i[0] for i in ds if dk(i)})  # noqa: E731
        tra_ = [i[1] for i in ds if i[2]]
        return {'khach': dem(lambda i: True), 'qua': dem(lambda i: i[1] >= NGUONG), 'sot': dem(lambda i: i[1] >= NGUONG_TRUONG), 'con': dem(lambda i: not i[2] and not i[3]), 'phut': round(statistics.median(tra_), 1) if tra_ else None}
    gio = lambda b: ', '.join(f'{a // 60:02}:{a % 60:02} đến {c // 60:02}:{c % 60:02}' for a, c in b)  # noqa: E731
    return {'ngay': ngay, 'tong': so([i for ds in o.values() for i in ds]), 'ca': [{'ten': k, 'gio': gio([(b[0][0], max(i[1] for i in b))]), **so(o[k])} for k, b in lich.ca.get(ngay, {}).items()]}


def _cau(c):
    return f"{c['ten']}: {'bỏ sót ' + str(c['sot']) if c['sot'] else 'không bỏ sót'} trên {c['khach']} khách" + (f", trả lời sau {str(c['phut']).replace('.', ',').removesuffix(',0')} phút" if c['phut'] is not None else '') + '.'


_da_gui = {}  # {mã dự án: ngày đã tổng kết}


def cuoi_ngay():
    """Vòng nền gọi mỗi phút: ca cuối của dự án xong thì tổng kết một lần. Khóa theo ngày nên mở lại máy chủ không gửi đôi."""
    luc = N.gio()
    hom = luc.date().isoformat()
    for r in rows(nen.db().execute("SELECT d.ma,d.ten FROM du_an d JOIN tb_du_an b ON b.ma=d.ma WHERE d.bat=1 AND b.nhan LIKE '%\"cho_ca\"%'")):
        if _da_gui.get(r['ma']) == hom:
            continue
        nhan, ng = _doi(r['ma'])
        doi = Lich(_truc(nhan, ng), hom, hom).doi.get(hom)
        if not doi or _phut(luc) < min(doi[-1][1] + SAU_CA, 24 * 60 - 5) or not du_an.dang_chay(r['ma']):
            continue
        try:
            s = theo_ca(r['ma'], hom, luc)
        except Loi:
            continue  # dự án đang bận: phút sau hỏi lại
        _da_gui[r['ma']] = hom
        if s['tong']['khach']:
            ai = {ng[u] for u in nhan['cho_ca'] if u in ng} | set(thong_bao.vai('chu'))
            thong_bao.bao('cho_ca', ai, f"Hôm nay bỏ sót {s['tong']['sot']} khách nhắn tin" if s['tong']['sot'] else 'Hôm nay không bỏ sót khách nhắn tin nào', '\n'.join(_cau(c) for c in s['ca'] if c['khach']),
                          f"/{r['ma']}/#tin-nhan?ca={hom}", 'Xem theo ca', r['ten'], khoa=f"cho-ca:{r['ma']}:{hom}")


@route('GET', '/tt/api/cho-khach')
def xem(x):
    """?ma= dự án &ngay= mặc định hôm nay. Kèm trong_ca: mã trong dự án của người trực đang trong ca. Chỉ Chủ hệ thống và người chia khách của chính dự án đó."""
    ma = nen.chuoi(x.q.get('ma'), 40)
    if not _co_du_an(ma):
        raise Loi('Không tìm thấy dự án', 404)
    nhan, ng = _doi(ma)
    if not x.la('chu') and x.user['id'] not in {ng.get(u) for u in nhan.get('cho_ca', ())}:
        raise Loi('Bạn chưa có quyền xem phần này', 403)
    hom = N.nay()
    ngay = N.ngay(x.q['ngay'], 'Ngày') if x.q.get('ngay') else hom
    if not _cong(hom, -GIU) <= ngay <= hom:
        raise Loi(f'Chỉ xem được {GIU} ngày gần đây')
    ca = tro_ly.ca_nay(_truc(nhan, ng))
    return theo_ca(ma, ngay) | {'nguong': [NGUONG, NGUONG_TRUONG], 'trong_ca': sorted(u for u, t in ng.items() if ca.get(t, {}).get('dang'))}
