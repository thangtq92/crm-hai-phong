"""Nhân sự AI: 15 agent của Đội agent có tài khoản riêng, sổ việc riêng và tự duyệt chéo cho nhau. Chủ dự án yêu cầu 31/12/2026.

Tài khoản: tai_khoan.ai là mã agent, hoat_dong=0 và không có mật khẩu, nên không đăng nhập được, không chấm công, không tính lương, không tính vào số người dùng.
Sổ việc (ai_viec): mỗi luồng Claude báo về có thẻ [mã agent] là một việc, giữ lâu dài để làm báo cáo tuần, tháng, quý, năm. Luồng không ghi thẻ thì không tính cho ai, không đoán.
Duyệt chéo: việc xong thì máy chọn người duyệt theo NGUOI_DUYET, không ai tự duyệt việc của mình. Chỉ ghi là đạt khi chính agent duyệt có luồng báo xong sau đó.
Hai cổng của Chủ hệ thống (duyệt yêu cầu, duyệt đưa lên) giữ nguyên, agent không duyệt thay."""
import datetime as dt
import re

from . import doi_lap_trinh as DOI, goi_thue, nen, nv_ai_ca as CA, nv_ai_chat as CHAT, nv_ai_khoa as KHOA, nv_ai_phong as PH, nv_ai_phu_trach as PT, phong_claude as P, phong_lap_trinh as PLT, yc_tl_ghi
from .nen import bay_gio, chen, lui_ngay, rows, sua

TEN = {v['ma']: v['nguoi'] for v in DOI.VAI}  # tên người, ten_ai.py
VAI = {v['ma']: v['ngan'] for v in (*DOI.VAI, *CA.VAI.values())}
# Việc của ai thì ai duyệt. Việc đụng quyền, khóa của người viết mã thì Bảo mật duyệt; Leader dự án không có người duyệt trong đội, kết quả nộp thẳng cho Chủ hệ thống
NGUOI_DUYET = {'lap-trinh-may': 'kiem-thu', 'lap-trinh-man': 'trai-nghiem', 'phan-tich-nghiep-vu': 'kien-truc', 'kien-truc': 'bao-mat', 'thiet-ke': 'trai-nghiem', 'trai-nghiem': 'phan-tich-nghiep-vu',
               'kiem-thu': 'pho-chat-luong', 'bao-mat': 'pho-chat-luong', 'dua-len': 'pho-chat-luong', 'pho-xay-dung': 'pho-chat-luong', 'pho-chat-luong': 'truong', 'dieu-phoi': 'truong', 'so-cuu': 'pho-chat-luong', 'canh-han-muc': 'truong'}
NGUOI_SOAT = set(NGUOI_DUYET.values())
VIET_MA = ('lap-trinh-may', 'lap-trinh-man')
SOAT, KHONG_SOAT = re.compile(r'\b(kiểm|duyệt|soát|rà|xem lại|dùng thử)\b', re.I), re.compile(r'\s*(viết|sửa|thêm|đổi|dựng|tạo|chạy)\b', re.I)  # tên việc nào là lượt duyệt
GIU_NGAY, TOI_DA, MOI = 800, 50_000, 30  # MOI: việc báo trễ hơn chừng này phút thì ghi sổ, không nhắn vào nhóm
_YC = re.compile(r'YC-\d{1,9}(?!\d)', re.I)


def khoi_tao():
    d = nen.db()
    d.executescript("""
-- tt: lam | cho | vuong | duyet (chờ duyệt chéo) | tra (bị trả lại) | xong. soat=1: chính việc này là lượt duyệt cho việc khác. tin: tin mở đầu trong nhóm chat
CREATE TABLE IF NOT EXISTS ai_viec(id INTEGER PRIMARY KEY, phien TEXT NOT NULL, luong TEXT NOT NULL, ma TEXT NOT NULL, ten TEXT NOT NULL, yc TEXT NOT NULL DEFAULT '', tt TEXT NOT NULL,
  tu TEXT NOT NULL, luc TEXT NOT NULL, nop TEXT NOT NULL DEFAULT '', xong TEXT NOT NULL DEFAULT '', ghi TEXT NOT NULL DEFAULT '', duyet TEXT NOT NULL DEFAULT '', duyet_luc TEXT NOT NULL DEFAULT '',
  duyet_ghi TEXT NOT NULL DEFAULT '', vong INTEGER NOT NULL DEFAULT 0, soat INTEGER NOT NULL DEFAULT 0, tin INTEGER, UNIQUE(phien,luong,ma));
CREATE INDEX IF NOT EXISTS ai_viec_mo ON ai_viec(duyet,tt) WHERE tt<>'xong';
CREATE INDEX IF NOT EXISTS ai_viec_xong ON ai_viec(xong) WHERE xong<>'';""")
    if goi_thue.LA_KHACH:  # đội agent là của Hải Phong, không có ở bản cho thuê
        return
    PH.khoi_tao()
    PT.khoi_tao()
    KHOA.khoi_tao()
    yc_tl_ghi.chuyen_cu(CA.VAI)
    them_tk(d)
    P.SAU.append(nhan)
    CHAT.chay()


def them_tk(d):
    """Đủ mỗi agent một tài khoản. Gọi lúc mở máy và lúc chọn nhóm chat."""
    co = {r[0]: r[1] for r in d.execute("SELECT ai,ten FROM tai_khoan WHERE ai<>''")}
    from .trao_doi import bo_dau
    nguoi = {bo_dau(r[0]) for r in d.execute("SELECT ten FROM tai_khoan WHERE ai='' AND hoat_dong=1")}
    for ma, ten in (TEN | {m: v['nguoi'] for m, v in CA.VAI.items()}).items() if d.execute("SELECT 1 FROM tai_khoan WHERE ai=''").fetchone() else ():  # nơi mới cài: Chủ hệ thống tạo tài khoản đầu tiên trước, lần mở sau mới thêm đội
        ten += f' ({VAI[ma]})' if bo_dau(ten) in nguoi else ''  # trùng họ tên với nhân viên thật
        if ma not in co:
            chen(d, 'tai_khoan', dict(ten=ten, ten_dang_nhap=f'ai:{ma}', mk=None, hoat_dong=0, tao=bay_gio(), ai=ma))
        elif co[ma] != ten:
            d.execute('UPDATE tai_khoan SET ten=? WHERE ai=?', (ten, ma))


def nguoi_duyet(ma, ten):
    return 'bao-mat' if ma in VIET_MA and PLT.KHOA.search(ten) else NGUOI_DUYET.get(ma, '')


# ---------- Nhận tin đội báo ----------
def nhan(ds=None, chot=None):
    """Gọi sau mỗi lần đội báo tiến độ (phong_claude.luu), hoặc với các luồng đọc từ GitHub (nv_ai_git.py). Ghi sổ xong mới nhắn vào nhóm, cùng một giao dịch nên không nhắn hai lần."""
    if not chot and not (ds := _luong()):
        return
    ds = [r | {'ten': CHAT.sach(r['ten'], 200), 'ghi': CHAT.sach(r['ghi'], 200)} for r in _xep(ds)]
    with nen.ghi() as d:
        su = [s for r in ds if (s := _mot(d, r))]
        if chot:
            chot(d)
        d.execute("DELETE FROM ai_viec WHERE luc<? AND tt='xong' OR id IN(SELECT id FROM ai_viec ORDER BY id DESC LIMIT -1 OFFSET ?)", (lui_ngay(GIU_NGAY), TOI_DA))
        moc = (dt.datetime.now() - dt.timedelta(minutes=MOI)).isoformat(timespec='seconds')
        ai = CHAT.nhan(d, [s for s in su if s['luc'] >= moc])
    CHAT.danh_thuc(ai)


def _luong():
    """Các luồng có thẻ [mã agent], việc cũ trước; cùng giờ thì người làm trước, người duyệt sau."""
    ds = []
    for r in rows(nen.db().execute('SELECT phien,ma,ten,buoc,tu,luc,ghi FROM pc_luong LIMIT ?', (P.GIU_PHIEN * P.TRAN['luong'],))):
        ma, ten, suy = PLT.cua_ai(r)
        if not suy:
            m = _YC.search(f"{ten} {r['ghi']}")
            ds.append(r | {'luong': r['ma'], 'ma': ma, 'ten': CHAT.sach(ten, 120), 'yc': m[0].upper() if m else ''})
    return ds


def _xep(ds):
    return sorted(ds, key=lambda r: (r['luc'], len(r.get('truoc') or ()), r['ma'] in NGUOI_SOAT))


def _mot(d, r):
    """Một luồng làm sổ đổi thế nào. Trả việc cần nhắn {kieu, luc, viec, ...} hoặc None."""
    v = nen.one(d.execute('SELECT * FROM ai_viec WHERE phien=? AND luong=? AND ma=?', (r['phien'], r['luong'], r['ma'])))
    b = r['buoc']
    if v and b in ('xong', 'loi') and r['phien'].startswith('git:'):  # giờ bước ghi tới phút, có thể trước lần đẩy cuối
        r['luc'] = max(r['luc'], v['luc'])
    tt = 'lam' if b in P.LAM else 'cho' if b == 'cho' else 'vuong' if b == 'loi' else 'het'
    if v and v['tt'] == 'xong' and r['luc'] > v['luc'] and not r['phien'].startswith('git:') and (tt == 'lam' or r['ten'] != v['ten']):  # mã luồng dùng lại cho việc mới: việc đã xong giữ nguyên trong báo cáo
        sua(d, 'ai_viec', v['id'], {'luong': f"{v['luong']}#{v['id']}"})
        v = None
    if v and (v['tt'] == 'xong' or r['luc'] < v['luc'] or r['luc'] == v['luc'] and tt == v['tt'] or tt == 'het' and v['tt'] in ('duyet', 'tra') or v['tt'] == 'tra' and r['luc'] <= v['duyet_luc']):
        return None  # tin cũ, tin lặp; việc bị trả lại phải có lúc làm lại rồi mới nộp được
    chung = {'ten': r['ten'], 'luc': r['luc'], 'ghi': r['ghi'], 'yc': r['yc'] or (v['yc'] if v else '')}
    moi = not v
    if moi:
        d.execute("UPDATE ai_viec SET tt='xong',duyet_ghi='Đã làm lại ở việc sau' WHERE phien=? AND ma=? AND yc=? AND tt='tra'", (r['phien'], r['ma'], r['yc']))  # bước sửa lại là một luồng mới
        v = {'id': chen(d, 'ai_viec', {'phien': r['phien'], 'luong': r['luong'], 'ma': r['ma'], 'tt': 'lam', 'tu': r['tu'], **chung}), 'ma': r['ma'], 'tt': 'lam', 'vong': 0, 'duyet': '', 'tin': None}
    truoc, v = v['tt'], v | chung
    if tt in ('het', 'vuong') and r.get('xet', True) and (cho := _cho_duyet(d, v | {k: r.get(k, '') for k in ('phien', 'tu', 'buoc_ten', 'truoc')})):  # đây là lượt duyệt cho việc của người khác
        dat = tt == 'het'
        for c in cho:
            sua(d, 'ai_viec', c['id'], {'tt': 'xong', 'xong': r['luc'], 'duyet': r['ma'], 'duyet_luc': r['luc'], 'duyet_ghi': r['ghi']} if dat else {'tt': 'tra', 'duyet': r['ma'], 'duyet_luc': r['luc'], 'duyet_ghi': r['ghi'], 'vong': c['vong'] + 1})
        sua(d, 'ai_viec', v['id'], chung | {'tt': 'xong', 'xong': r['luc'], 'soat': 1})
        return {'kieu': 'dat' if dat else 'tra', 'luc': r['luc'], 'viec': v, 'cho': [c | {'vong': c['vong'] + (not dat)} for c in cho]}
    if tt == 'het':
        if ai := nguoi_duyet(r['ma'], r.get('buoc_ten') or r['ten']):
            sua(d, 'ai_viec', v['id'], chung | {'tt': 'duyet', 'nop': r['luc'], 'duyet': ai})
            return {'kieu': 'nop', 'luc': r['luc'], 'viec': v | {'duyet': ai}, 'moi': moi}
        sua(d, 'ai_viec', v['id'], chung | {'tt': 'xong', 'nop': r['luc'], 'xong': r['luc']})
        return {'kieu': 'xong', 'luc': r['luc'], 'viec': v, 'moi': moi}
    sua(d, 'ai_viec', v['id'], chung | {'tt': tt, 'xong': '', 'nop': ''})
    if tt == 'vuong' and truoc != 'vuong':
        return {'kieu': 'vuong', 'luc': r['luc'], 'viec': v, 'moi': moi}
    return {'kieu': 'nhan', 'luc': r['luc'], 'viec': v} if moi else {'kieu': 'lai', 'luc': r['luc'], 'viec': v} if truoc in ('tra', 'vuong') and tt == 'lam' else None


def _cho_duyet(d, v):
    """Việc mà lượt này đang duyệt. Tên lượt phải nói rõ là kiểm, soát, duyệt; bắt đầu sau khi việc kia nộp; cùng mã YC, hoặc cùng phiên khi một bên không ghi mã.
    Cùng phiên mà có nhiều việc chờ thì chỉ nhận việc được gọi đúng tên. Trên GitHub các bước nối tiếp nhau trong một nhánh nên tính theo thứ tự bước."""
    ten = v['buoc_ten'] or v['ten']
    if not SOAT.search(ten) or KHONG_SOAT.match(ten):
        return []
    if v['phien'].startswith('git:'):  # bước kiểm ghi rõ tên người kiểm trong cùng nhánh thì ai trong nhóm soát cũng được, trừ việc phải qua Bảo mật
        ds = rows(d.execute("SELECT * FROM ai_viec WHERE phien=? AND tt='duyet' AND ma<>? ORDER BY id", (v['phien'], v['ma'])))
        return [c for c in ds if c['luong'] in v['truoc'] and (c['duyet'] == v['ma'] or c['duyet'] != 'bao-mat' and v['ma'] in NGUOI_SOAT)]
    ds = rows(d.execute("SELECT * FROM ai_viec WHERE duyet=? AND tt='duyet' AND id<>? ORDER BY id LIMIT 200", (v['ma'], v['id'])))
    ds = [c for c in ds if c['nop'] <= v['tu']]
    ro = [c for c in ds if c['yc'] and c['yc'] == v['yc']]
    chung = [c for c in ds if not (c['yc'] and v['yc']) and c['phien'] == v['phien']]
    return ro or (chung if len(chung) == 1 else [c for c in chung if c['ten'].lower() in ten.lower()])


# ---------- Hồ sơ ----------
def so():
    return nen.db().execute("SELECT COUNT(*) FROM tai_khoan WHERE ai<>''").fetchone()[0]


def ho_so():
    """Danh sách nhân sự AI cho màn Nhân viên. Chỉ có số việc, không có tên việc vì người quản lý nhân sự không xem được Phòng phát triển hệ thống.
    bao: ba đội Marketing, Media, Quảng cáo chỉ có số chỗ kẹt đã báo cho người phụ trách trong 30 ngày. Hết kẹt là do người làm, không tính là nhân sự AI xong việc."""
    d = nen.db()
    dem = {r[0]: r[1:] for r in d.execute("SELECT ma,SUM(tt<>'xong'),SUM(xong>=?) FROM ai_viec GROUP BY ma", (lui_ngay(30),))}
    bao = {r[0]: r[1] for r in d.execute("SELECT ma,COUNT(*) FROM ai_ca WHERE doi<>'yc' AND nhe=0 AND nguoi IS NOT NULL AND tu>=? GROUP BY ma", (lui_ngay(30),))}
    co = {r[0] for r in d.execute("SELECT ai FROM tai_khoan WHERE ai<>''")}
    return [{'ma': v['ma'], 'ten': v['nguoi'], 'chuc': v['ten'], 'viec': v['viec'], 'duyet': TEN.get(NGUOI_DUYET.get(v['ma'], ''), ''), 'mo': dem.get(v['ma'], (0, 0))[0], 'xong': dem.get(v['ma'], (0, 0))[1]} for v in DOI.VAI if v['ma'] in co] + [
        {'ma': m, 'ten': v['nguoi'], 'chuc': v['ten'], 'viec': v['viec'], 'duyet': CA.VAI[CA.nguoi_soat(v['doi'], m)]['nguoi'] if m != CA.TRUONG[v['doi']] else '', 'mo': 0, 'xong': 0, 'bao': bao.get(m, 0)} for m, v in CA.VAI.items() if m in co]
