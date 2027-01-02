"""Kiểm mấy màn điều hành từng chậm: hỏi nhịp không chờ gộp giao diện, lịch sử truy cập không hỏi kho từng dòng mà nhãn vẫn đúng, số giờ cộng khớp, Văn phòng Agent thiếu quyền thì vẫn mở.
Chạy: python -X utf8 -B trung_tam/kiem/toc_do_man_kiem.py. Dữ liệu dựng trong thư mục tạm. Đếm số câu hỏi kho, không đo bằng đồng hồ vì máy chạy kiểm nhanh chậm khác nhau."""
import datetime as dt
import json
import os
import random
import subprocess
import sys
import tempfile
import threading
import types

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAM = tempfile.mkdtemp(prefix='toc-do-man-')
os.environ.update(HP_DU_LIEU=TAM, HP_DU_AN=os.path.join(TAM, 'du_an'))
for d in ('trung-tam', 'du_an'):
    os.makedirs(os.path.join(TAM, d))
sys.path.insert(0, GOC)
from trung_tam import may_chu  # noqa: E402,F401 - nạp đủ mọi phần
from trung_tam import hieu_nang, nen, suc_khoe, su_dung as sd, tep  # noqa: E402

sai, so = [], 0


def kt(ten, dung, them=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[:400])


# ---------- Hỏi nhịp không chờ gộp giao diện ----------
bo, cho, kq = tep._bo, threading.Event(), []
that = bo._dung
bo._dung = lambda *a: (cho.wait(20), that(*a))[1]  # lượt gộp đang chạy dở, như lúc máy vừa mở lại
gop = threading.Thread(target=bo.trang, daemon=True)
gop.start()
hoi = threading.Thread(target=lambda: kq.append(bo.ban()), daemon=True)
hoi.start()
hoi.join(8)
kt('máy vừa mở lại, giao diện còn đang gộp: hỏi nhịp vẫn có câu trả lời', bool(kq) and bool(kq[0]), kq)
cho.set()
gop.join()
hoi.join()
bo._dung = that
b1 = bo.ban()
bo.xoa_nho()
kt('mở lại máy mà mã không đổi thì dấu bản không đổi, không mời tải lại', bo.ban() == b1 == (kq or [''])[0], (b1, kq))
doc, moc = bo._doc, bo._moc
bo._doc, bo._moc = lambda p: doc(p) + ('\n/* đổi */' if p.endswith('core.js') else ''), lambda p: (moc(p), 1)
bo.xoa_nho()
kt('đổi chữ một tệp thì dấu bản đổi', bo.ban() != b1)
bo._doc, bo._moc = doc, moc
bo.xoa_nho()

# ---------- Lịch sử truy cập ----------
nen.khoi_tao()
db, nay = nen.db(), dt.datetime.now().replace(microsecond=0)
for i in range(1, 7):
    nen.chen(db, 'tai_khoan', {'id': i, 'ten': f'Người {i}', 'ten_dang_nhap': f'n{i}', 'mk': 'x', 'vai_he_thong': 'chu' if i == 1 else 'thanh_vien', 'tao': 'x'})
kho = sd.mo()
r = random.Random(7)
IP = ['10.0.0.5', '10.0.0.9', '10.0.7.1', '10.9.1.1', '172.16.3.4', '2001:db8:1:2::5', '2001:db8:1:3::5', '2001:db9:1:2::5', '']
cot = [c['name'] for c in kho.execute('PRAGMA table_info(phien)')]
for k in range(600):
    dau = nay - dt.timedelta(minutes=r.randrange(60 * 24 * 80))
    v = {'tk_id': r.randrange(1, 7), 'ip': f'10.{r.randrange(60)}.{r.randrange(3)}.1' if k % 4 == 0 else r.choice(IP[:5] if k % 3 else IP), 'may': 'Chrome', 'dt': r.randrange(2), 'dau': dau.isoformat(), 'cuoi': (dau + dt.timedelta(minutes=r.randrange(300))).isoformat(), 'giay': 60, 'lan': 2, 'viec': 1, 'cac_ma': ' tt '}
    v = {c: v[c] for c in cot if c in v}
    kho.execute(f"INSERT INTO phien({','.join(v)}) VALUES({','.join('?' * len(v))})", list(v.values()))
for k in range(600):
    db.execute("INSERT INTO nhat_ky(luc,tai_khoan_id,viec,chi_tiet) VALUES(?,?,'Đăng nhập',?)", ((nay - dt.timedelta(minutes=r.randrange(60 * 24 * 110))).isoformat(), r.randrange(1, 7), 'Từ máy ' + r.choice(IP[:8])))


def mau_cu(v):
    """Cách tính nhãn từng dòng như bản 14.4, để so. Chậm, chỉ dùng ở đây."""
    gio, la, ip = int(v['dau'][11:13]), [], v['ip']
    if gio < 7 or gio >= 21:
        la.append('ngoai_gio')
    if ip:
        n = 2 if v['dt'] else 3
        m, tu, truoc = ':'.join(ip.split(':')[:n]) + ':' if ':' in ip else '.'.join(ip.split('.')[:n]) + '.', nen.lui_ngay(30, v['dau']), nen.lui_ngay(10 / 1440, v['dau'])
        cu = [p[0] for p in kho.execute('SELECT ip FROM phien WHERE tk_id=? AND cuoi>=? AND dau<?', (v['tk_id'], tu, v['dau']))]
        cu += [p[0][7:] for p in db.execute("SELECT chi_tiet FROM nhat_ky WHERE tai_khoan_id=? AND viec='Đăng nhập' AND luc>=? AND luc<? AND chi_tiet LIKE 'Từ máy %'", (v['tk_id'], tu, truoc))]
        if cu and not any(i.startswith(m) for i in cu):
            la.append('noi_moi')
    return la


class Dem:
    """Kho có đếm số câu hỏi."""
    def __init__(self, c):
        self.c, self.n = c, 0

    def execute(self, *a):
        self.n += 1
        return self.c.execute(*a)


def x(**q):
    return types.SimpleNamespace(q={'tu': nen.lui_ngay(75)[:10], 'den': nen.hom_nay(), **q}, db=Dem(db), user=dict(db.execute('SELECT * FROM tai_khoan WHERE id=1').fetchone()), la=lambda *v: True, body={})


def truy_cap(moi):
    o, c = x(), Dem(kho)
    tong, ds = sd._truy_cap(o, c, moi, 0)
    return ds, o.db.n + c.n


(it, n1), (nhieu, n2) = truy_cap(5), truy_cap(500)
kt('số câu hỏi kho không tăng theo số dòng', len(nhieu) > 300 and n2 == n1 < 20, (n1, n2))
goc = {(v['tk_id'], v['dau'], v['ip']): dict(v) for v in kho.execute('SELECT * FROM phien')}
lech = [(v['luc'] if 'luc' in v else v.get('dau'), v['la'], m) for v in nhieu if (g := goc.get((v.get('tk_id'), v.get('dau'), v.get('ip')))) and (m := mau_cu(g)) != v['la']]
co = [v for v in nhieu if (v.get('tk_id'), v.get('dau'), v.get('ip')) in goc]
kt('nhãn từng dòng y như cách tính cũ', len(co) > 300 and not lech and sum('noi_moi' in v['la'] for v in co) > 5, (len(co), lech[:3], list(nhieu[0])))
ke = ' '.join(v[3] for v in db.execute("EXPLAIN QUERY PLAN SELECT MAX(luc) FROM nhat_ky WHERE tai_khoan_id=1 AND viec='Đăng nhập'"))
kt('tìm lần đăng nhập cuối đi theo chỉ mục', 'nk_ai' in ke, ke)
kt('lần đăng nhập cuối đúng từng người', sd._vao_cuoi(x()) == dict(db.execute("SELECT tai_khoan_id,MAX(luc) FROM nhat_ky WHERE viec='Đăng nhập' GROUP BY 1").fetchall()))

# ---------- Khóa một tài khoản: ô tổng vẫn cộng khớp ----------
for i, g in ((2, 600), (3, 1200)):
    kho.execute('INSERT INTO dung(ngay,gio,tk_id,ma,man,giay,lan,viec) VALUES(?,?,?,?,?,?,?,?)', (nen.hom_nay(), 9, i, 'tt', 'nhat-ky', g, 3, 1))
db.execute('UPDATE tai_khoan SET hoat_dong=0 WHERE id=3')
t = sd._tong(x(tu=nen.hom_nay()), kho)
kt('ô tổng bằng danh sách cộng dòng tài khoản đã khóa', t.get('khoa') == {'nguoi': 1, 'giay': 1200, 'lan': 3, 'viec': 1} and t['so']['giay'] == sum(n['giay'] for n in t['nguoi']) + t['khoa']['giay'] == 1800, (t['so'], t.get('khoa')))
db.execute('UPDATE tai_khoan SET hoat_dong=1 WHERE id=3')
kt('không ai bị khóa thì dòng đó bằng không', sd._tong(x(tu=nen.hom_nay()), kho).get('khoa', {}).get('nguoi') == 0)
kho.close()

# ---------- Hiệu năng, số nhớ sẵn ----------
c = suc_khoe.mo()
if hasattr(suc_khoe, 'nho_san'):
    suc_khoe._ngay_cu.clear()
    suc_khoe.nho_san(c)
kt('mở máy một phút thì các ngày đã qua đã cộng sẵn', len(suc_khoe._ngay_cu) == suc_khoe.NHO_NGAY, len(suc_khoe._ngay_cu))
c.close()
with open(hieu_nang.__file__, encoding='utf-8') as f:
    kt('Hiệu năng không đọc lại bảng đường lần nữa để cộng ô đếm', 'SELECT o FROM duong' not in f.read())

# ---------- Văn phòng Agent ----------
GIA = r"""
const fs = require('fs'), vm = require('vm'), [tep, ma, vai, loi] = process.argv.slice(2);
const chu = v => v instanceof Array ? v.map(chu).join('') : v == null || v === false || typeof v === 'function' ? '' : String(v);
let man, nhip = 0, ba = 0; const el = { innerHTML: '' }, nut = { innerHTML: '', scrollIntoView() { } };
const w = { console, Promise, Object, Array, String, Error, html: (s, ...v) => s.reduce((a, t, i) => a + t + (i < v.length ? chu(v[i]) : ''), ''), ve: (e, t) => { e.innerHTML = chu(t); }, icon: () => '', $: () => nut, on() { }, plVa: (e, t) => { e.innerHTML = chu(t); }, plMat: () => '', plLuc() { }, plHoi() { nhip++; },
  PLT: { css: async () => { }, js: async () => { ba++; throw new Error('3D'); }, anh: async () => { ba++; } }, VP: {},
  App: { me: { vai }, pages: { 'phong-lap-trinh': { ten: 'Phòng Công nghệ' }, 'phong-media': { ten: 'Phòng Media' } }, duocVao: i => i === 'phong-media', page: (m, k) => { man = k; } },
  api: { _goi: async () => { if (ma !== '200') throw Object.assign(new Error(loi || 'Bạn không có quyền'), { ma: +ma }); return { dau: 'x', phong: [] }; } } };
w.window = w; vm.runInContext(fs.readFileSync(tep, 'utf8'), vm.createContext(w));
man.render(el).then(() => new Promise(r => setTimeout(r, 20))).then(() => console.log(JSON.stringify({ chu: el.innerHTML, nhip, ba })), e => console.log(JSON.stringify({ loi: e.message })));
"""


def man(ma, vai='lanh_dao', loi=''):
    r = subprocess.run(['node', '-', os.path.join(GOC, 'trung_tam', 'web', 'js', 'van-phong-ai.js'), ma, vai, loi], input=GIA, capture_output=True, text=True, encoding='utf-8', timeout=60)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout else {'loi': r.stderr}


k = man('403')
kt('thiếu quyền ở nguồn số: màn vẫn mở, nói rõ không có quyền ở phần đó', 'Văn phòng Agent' in k.get('chu', '') and 'không có quyền' in k['chu'], k)
kt('thiếu quyền: chỉ hiện phòng vào được, không hỏi nhịp, không tải phần 3D', 'Phòng Media' in k.get('chu', '') and 'Phòng Công nghệ' not in k['chu'] and (k['nhip'], k['ba']) == (0, 0), k)
kt('người quản trị khác vẫn được chỉ hỏi Chủ hệ thống', 'hỏi Chủ hệ thống' in k.get('chu', ''), k)
# Chủ hệ thống không nằm trong danh sách giao việc cho Claude: nói tên người xem được, không bảo hỏi Chủ hệ thống
from trung_tam import pl_dau_vao, so_yeu_cau  # noqa: E402
for i, (ten, tk, vai, mo) in enumerate((('Chủ Một', so_yeu_cau.NGUOI_XEM[0], 'chu', 1), ('Chủ Hai', 'chuhai', 'chu', 1), ('Người Khóa', so_yeu_cau.NGUOI_XEM[0] + '@cu', 'chu', 0))):
    db.execute('DELETE FROM tai_khoan WHERE ten_dang_nhap=?', (tk,))
    nen.chen(db, 'tai_khoan', {'id': 900 + i, 'ten': ten, 'ten_dang_nhap': tk, 'mk': 'x', 'vai_he_thong': vai, 'hoat_dong': mo, 'tao': 'x'})


def tu_choi(vai, tk):
    try:
        pl_dau_vao._quyen(types.SimpleNamespace(user={'id': 901, 'vai_he_thong': vai, 'ten_dang_nhap': tk}))
    except nen.Loi as e:
        return e.code, e.msg
    return 200, ''


r = tu_choi('chu', 'chuhai')
kt('máy chủ nói đúng ai xem được, không kể người đã khóa', r[0] == 403 and 'Chủ Một' in r[1] and 'Chủ Hai' not in r[1] and 'Người Khóa' not in r[1], r)
kt('người không phải Chủ hệ thống thì không lộ tên', (q := tu_choi('lanh_dao', 'gd'))[0] == 403 and 'Chủ Một' not in q[1], q)
k = man('403', 'chu', r[1])
kt('Chủ hệ thống thấy tên người xem được, không bị bảo hỏi Chủ hệ thống', 'Chủ Một' in k.get('chu', '') and 'hỏi Chủ hệ thống' not in k['chu'], k)
k = man('200')
kt('đủ quyền thì như cũ', k.get('nhip') == 1 and 'không có quyền' not in k['chu'], k)
kt('lỗi khác 403 vẫn báo như cũ để bấm Thử lại', man('502').get('loi'))

nen.nha()
print(f'toc_do_man_kiem.py: {so - len(sai)}/{so} đạt', flush=True)  # os._exit không tự đẩy chữ ra tệp
os._exit(1 if sai else 0)
