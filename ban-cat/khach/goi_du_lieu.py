"""Đụng vào tệp của người khác thì chạy bằng chính tài khoản của người đó, không bao giờ bằng quyền quản trị (khach-crm gọi qua runuser).
  lay <thư mục>   in các yêu cầu đang chờ rồi xóa tệp, mỗi dòng một JSON (tài khoản crm)
  dem <thư mục>   {nguoi, byte, lan_dung, dung_7, ai}: chỉ số đếm, ngày và tiền của một khách, không tên người, không nội dung (tài khoản của khách)
  sao <thư mục>   gói cả kho của khách thành .tgz ra stdout, tệp dữ liệu chép bằng cách an toàn khi đang chạy"""
import datetime as dt
import io
import json
import os
import re
import sqlite3
import sys
import tarfile
import tempfile

viec, goc = sys.argv[1], os.path.abspath(sys.argv[2])
BO = re.compile(r'\.(db-wal|db-shm|db-journal|log(\.\d+)?|tam)$|[\\/]noi-rieng\.db$')  # noi-rieng.db: ghi chú chỉ hai người đọc, không vào gói nào


def lay():
    for t in sorted(os.listdir(goc))[:50] if os.path.isdir(goc) else ():
        f = os.path.join(goc, t)
        if not re.fullmatch(r'\d{14}-[0-9a-f]{8}\.json', t) or os.path.islink(f) or not os.path.isfile(f):
            continue
        if os.path.getsize(f) <= 8192:
            with open(f, encoding='utf-8') as h:
                chu = h.read()
            try:
                print(json.dumps(json.loads(chu)))
            except ValueError:
                pass
        os.remove(f)


def cac_tep():
    for d, con, tep in os.walk(goc):
        con[:] = sorted(c for c in con if not os.path.islink(os.path.join(d, c)) and c not in ('sao-luu', '__pycache__'))
        for t in sorted(tep):
            f = os.path.join(d, t)
            if not os.path.islink(f) and os.path.isfile(f):
                yield f


def mo_doc(tep):
    return sqlite3.connect('file:' + tep.replace('\\', '/') + '?mode=ro', uri=True, timeout=5)


def nguoi_dung(tt, c, nay):
    """Ngày dùng gần nhất ('' là chưa ai vào) và số người đang mở tài khoản có dùng trong 7 ngày, tính cả hôm nay.
    su-dung.db ghi lúc dùng thật; vao_luc chỉ có lúc đăng nhập, nên người vào một lần rồi dùng cả tuần phải xem ở su-dung.db."""
    cuoi = {i: (luc or '', mo) for i, luc, mo in c.execute('SELECT id,vao_luc,hoat_dong FROM tai_khoan')}
    sd = os.path.join(tt, 'su-dung.db')
    if os.path.isfile(sd):
        s = mo_doc(sd)
        try:
            for i, luc in s.execute('SELECT tk_id,MAX(cuoi) FROM phien GROUP BY tk_id'):
                if i in cuoi:
                    cuoi[i] = max(cuoi[i][0], luc or ''), cuoi[i][1]
        except sqlite3.DatabaseError:
            pass  # tệp thống kê chưa tạo xong hay hỏng: còn giờ đăng nhập
        finally:
            s.close()
    tu = (nay - dt.timedelta(days=6)).isoformat()
    return {'lan_dung': max((l for l, _ in cuoi.values()), default='')[:10], 'dung_7': sum(bool(mo) and luc[:10] >= tu for luc, mo in cuoi.values())}


# Các sổ đếm AI trong dữ liệu một dự án: bảng, nơi đặt trần, trần mặc định (như ai_chat.MAC_DINH, dv_tc.MAC_DINH), câu lấy từng ngày (ngày, lượt, token vào, token ra, USD, lần gọi chưa có giá).
# dv_tc_goi: một vòng của một lượt là một lượt như màn của khách; từ mã 900000000 là lần nhờ AI điền phiếu, không ăn vào trần lượt nhưng vẫn là một lần dùng
SO_AI = (
    ('chat_ai_ngay', 'nguon_chat', 'ai', (300, 3), 'SELECT ngay,lan,0,vao,ra,usd,0 FROM chat_ai_ngay WHERE ngay>=? AND ngay<=?'),
    ('dv_tc_goi', 'dv_tc', '', (40, 5), """SELECT ngay,COUNT(DISTINCT CASE WHEN luot_id<900000000 THEN luot_id*100+vong END),COUNT(DISTINCT CASE WHEN luot_id>=900000000 THEN luot_id END),
        SUM(vao),SUM(ra),COALESCE(SUM(usd),0),SUM(usd IS NULL) FROM dv_tc_goi WHERE ngay>=? AND ngay<=? GROUP BY ngay"""),
)


def dem_ai(nay):
    """Lượt, token, tiền AI từ đầu tháng của mọi dự án. pt: phần trăm trần ngày cao nhất hôm nay; ngay_80: số ngày trong tháng có nơi dùng từ 80% trần. Trần là trần đang đặt, chỉ đọc."""
    o, ngay80, goc_dl = dict(thang=nay.isoformat()[:7], ngay=nay.isoformat(), lan=0, vao=0, ra=0, usd=0.0, thieu=0, hong=0, pt=0), set(), os.path.join(goc, 'du-lieu')
    for ma in sorted(os.listdir(goc_dl)) if os.path.isdir(goc_dl) else ():
        tep = os.path.join(goc_dl, ma, 'crm.db')
        if ma == 'trung-tam' or os.path.islink(os.path.dirname(tep)) or os.path.islink(tep) or not os.path.isfile(tep):
            continue
        try:
            c = mo_doc(tep)
            try:
                co, mot = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}, []
                for bang, khoa, con, tran, cau in SO_AI:
                    if bang not in co:
                        continue
                    r = c.execute('SELECT value FROM settings WHERE key=?', (khoa,)).fetchone()
                    d = json.loads(r[0]) if r else {}
                    d = (d.get(con) or {}) if con else d
                    tl, tu = float(d.get('tran_lan', tran[0])), float(d.get('tran_usd', tran[1]))
                    for ngay, lan, le, vao, ra, usd, thieu in c.execute(cau, (o['thang'] + '-01', o['ngay'])):
                        ty = [x / t if t > 0 else float(x > 0) for x, t in ((lan, tl), (usd, tu))]
                        mot.append((ngay, int(lan + le), int(vao), int(ra), float(usd), int(thieu), int(max(ty) * 100 + 1e-6)))
            finally:
                c.close()
        except (sqlite3.DatabaseError, ValueError, TypeError, AttributeError, OverflowError):
            o['hong'] += 1  # dự án không đọc được thì nói ra, không lặng lẽ thiếu tiền
            continue
        for ngay, lan, vao, ra, usd, thieu, pt in mot:
            for k, v in (('lan', lan), ('vao', vao), ('ra', ra), ('usd', usd), ('thieu', thieu)):
                o[k] += v
            if pt >= 80:
                ngay80.add(ngay)
            if ngay == o['ngay']:
                o['pt'] = max(o['pt'], min(pt, 999))
    return o | {'usd': round(o['usd'], 4), 'ngay_80': len(ngay80)}


def dem():
    tt = os.path.join(goc, 'du-lieu', 'trung-tam')
    db, nay = os.path.join(tt, 'crm.db'), dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date()  # máy chủ có thể để giờ quốc tế, sổ của khách ghi giờ Việt Nam
    o = {'nguoi': 0, 'byte': sum(os.path.getsize(f) for f in cac_tep())}
    if os.path.isfile(db):
        c = mo_doc(db)
        try:
            o['nguoi'] = c.execute('SELECT COUNT(*) FROM tai_khoan WHERE hoat_dong=1').fetchone()[0]
            o |= nguoi_dung(tt, c, nay)
        except sqlite3.OperationalError:
            pass  # vừa mở, chưa tạo xong bảng
        finally:
            c.close()
    print(json.dumps(o | {'ai': dem_ai(nay)}))


def sao():
    with tarfile.open(fileobj=sys.stdout.buffer, mode='w|gz') as goi, tempfile.TemporaryDirectory() as tam:
        so = 0
        for f in cac_tep():
            ten = os.path.relpath(f, goc).replace(os.sep, '/')
            if BO.search(f):
                continue
            if f.endswith('.db'):
                b_tep = os.path.join(tam, 'b.db')
                a, b = sqlite3.connect('file:' + f.replace('\\', '/') + '?mode=ro', uri=True, timeout=30), sqlite3.connect(b_tep)
                try:
                    a.backup(b)
                    if b.execute('PRAGMA quick_check(1)').fetchone()[0] != 'ok':
                        raise SystemExit(f'{ten} bị hỏng')
                finally:
                    a.close()
                    b.close()
                goi.add(b_tep, ten)
                os.remove(b_tep)
                so += 1
            else:
                goi.add(f, ten, recursive=False)
        chu = json.dumps({'so_db': so}).encode()
        t = tarfile.TarInfo('KIEM.json')
        t.size = len(chu)
        goi.addfile(t, io.BytesIO(chu))  # có tệp này ở cuối là gói đã ghi trọn


{'lay': lay, 'dem': dem, 'sao': sao}[viec]()
