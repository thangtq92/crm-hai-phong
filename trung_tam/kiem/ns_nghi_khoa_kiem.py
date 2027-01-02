"""Kiểm nghỉ việc tự khóa tài khoản: đúng từ 0 giờ ngày sau ngày làm cuối, kể cả phiên đang mở và khi vòng nền chưa chạy; ai không bị khóa; người ghi nghỉ từ trước được báo rồi mới khóa.
Chạy: python -X utf8 -B trung_tam/kiem/ns_nghi_khoa_kiem.py"""
import os
import subprocess
import sys
import tempfile

os.environ['HP_TB_NHIP'] = '3600'  # vòng nền coi như không chạy: phần máy chủ thật dưới đây chỉ dựa vào cửa vào
from ns_chung import GOC, May, Nguoi  # noqa: E402

H, TK = '/tt/api/ns/ho-so/', '/tt/api/nhan-su/'
# Vòng nền: chạy thẳng trong tiến trình, dự án giả để có khách, chuông ghi lại
NEN = r'''
import datetime as dt, json, os, sys
sys.path.insert(0, sys.argv[1])
from trung_tam import nen, ns_nen as N
nen.khoi_tao(); N.khoi_tao()
from trung_tam import tai_khoan as T, thong_bao as TB, ns_nghi_khoa as K, nghi_khoa_nen as V, viec_them
K.khoi_tao()
kq, tin, dat_, da = {}, [], [], {}
def gio(s): open(os.path.join(os.path.dirname(nen.DB_PATH), 'gio-gia.txt'), 'w').write(s)
def bao(loai, ai, tieu, nd='', *a, khoa=None, **k):
    if khoa and any(t['khoa'] == khoa for t in tin): return 0
    tin.append({'ai': sorted(ai), 'tieu': tieu, 'nd': nd, 'khoa': khoa}); return len(ai)
TB.bao = bao
T.cho_trong = lambda i, mo=1: [dict(ma=m, ten=m.upper(), mo=1, nguoi_id=i, du_an_id=1) for m in da.get(i, ())]
T._con_khach = lambda v: {'ma': v['ma'], 'ten': v['ten'], 'loi': 'Dự án đang tắt' if v['ma'] == 'tat' else '', 'so_khach': 4 if v['ma'] == 'ban' else 0, 'nguoi': []}
def _dat(v, doi):
    dat_.append((v['nguoi_id'], v['ma'], doi.get('active'), nen.db().in_transaction or N.db().in_transaction)); return []
T._dat = _dat
def nguoi(i, ten, vai='thanh_vien', nghi=''):
    nen.chen(nen.db(), 'tai_khoan', dict(id=i, ten=ten, ten_dang_nhap=ten, mk='x', vai_he_thong=vai, tao='x'))
    nen.chen(nen.db(), 'phien', dict(ma_bam=ten, tai_khoan_id=i, het_han='2999-01-01', vao='2999-01-01'))
    nv = nen.chen(N.db(), 'nhan_vien', dict(ma=ten, ten=ten, tai_khoan_id=i, ngay_vao='2025-01-01', nghi_viec=int(bool(nghi)), ngay_nghi=nghi))
    nen.chen(N.db(), 'viec_nv', dict(nv_id=nv, nhom='nghi', ten='Khóa tài khoản CRM và giao lại khách'))
    return nv
mo = lambda i: nen.db().execute('SELECT hoat_dong,(SELECT COUNT(*) FROM phien WHERE tai_khoan_id=t.id) FROM tai_khoan t WHERE id=?', (i,)).fetchone()[:]
viec = lambda nv: bool(N.db().execute('SELECT xong_luc FROM viec_nv WHERE nv_id=?', (nv,)).fetchone()[0])
gio('2027-01-10T20:00:00')
nguoi(1, 'chu', 'chu'); nguoi(2, 'hr', 'nhan_su')
cu1, cu2 = nguoi(3, 'cu1', nghi='2026-11-30'), nguoi(4, 'cu2', nghi='2026-12-15')
sap = nguoi(5, 'sap', nghi='2027-01-10')
da.update({3: ['ban'], 4: [], 5: ['tat']})
V.soi(); V.soi()
kq['cu: chưa khóa ngay'] = mo(3) == (1, 1) and mo(4) == (1, 1)
kq['cu: Chủ nhận một tin có đủ hai tên, nêu giờ khóa'] = len(tin) == 1 and tin[0]['ai'] == [1] and 'cu1' in tin[0]['nd'] and 'cu2' in tin[0]['nd'] and 'sap' not in tin[0]['nd'] and '20:00 11/01/2027' in tin[0]['nd'], tin
kq['cu: cửa vào cũng chưa chặn'] = not K.dang_khoa({'id': 3, 'vai_he_thong': 'thanh_vien'})
gio('2027-01-11T00:00:00')
V.soi()
kq['ngày cuối 10/01: 0 giờ ngày 11 thì khóa, xóa phiên'] = mo(5) == (0, 0) and mo(3) == (1, 1), (mo(5), mo(3))
kq['dự án đang tắt: nói chưa đếm được khách, việc khóa và giao khách chưa tự đánh dấu xong'] = 'TAT' in tin[-1]['nd'] and not viec(sap), tin[-1]
gio('2027-01-11T19:59:59'); V.soi()
kq['cu: chưa đủ 24 giờ thì chưa khóa'] = mo(3)[0] == 1
n = len(tin)
gio('2027-01-11T20:00:00'); V.soi(); V.soi()
kq['cu: đủ 24 giờ thì khóa cả hai'] = mo(3) == (0, 0) and mo(4) == (0, 0)
kq['mỗi người một tin tới Chủ và Quản trị nhân sự, chạy lại không báo thêm'] = [t['ai'] for t in tin[n:]] == [[1, 2]] * 2, tin[n:]
kq['tin nhắc đúng số khách cần chia lại'] = '4 khách ở BAN' in tin[n]['nd'] and 'khách nào' in tin[n + 1]['nd'], tin[n:]
kq['không còn khách thì việc Khóa tài khoản tự đánh dấu xong'] = viec(cu2) and not viec(cu1)
kq['khóa cả hồ sơ trong dự án, không giữ khóa ghi lúc gọi'] = {(a, b) for a, b, c, d in dat_} == {(3, 'ban'), (5, 'tat')} and not any(d for *_, d in dat_) and all(c == 0 for _, _, c, _ in dat_), dat_
c1 = N.db().execute('SELECT id FROM nhan_vien WHERE tai_khoan_id=1').fetchone()[0]
def nghi(nv, ngay, giu=False):
    with N.ghi() as d:
        nen.sua(d, 'nhan_vien', nv, {'nghi_viec': 1, 'ngay_nghi': ngay}); K.dat(d, nv, ngay, 2, giu)
nghi(c1, '2027-01-10'); n = len(tin); V.soi(); V.soi()
kq['Chủ hệ thống duy nhất: không khóa, báo một lần'] = mo(1) == (1, 1) and len(tin) == n + 1 and 'duy nhất' in tin[-1]['nd'] and not K.dang_khoa({'id': 1, 'vai_he_thong': 'chu'}), tin[n:]
c2 = nguoi(6, 'chu2', 'chu'); V.soi()
kq['có Chủ khác rồi thì khóa'] = mo(1) == (0, 0) and mo(6) == (1, 1), (mo(1), mo(6))
nguoi(7, 'chu3', 'chu'); nghi(c2, '2027-01-10', True); n = len(tin); V.soi(); V.soi()
kq['Quản trị nhân sự ghi Chủ hệ thống nghỉ: không tự khóa, báo Chủ'] = mo(6) == (1, 1) and len(tin) == n + 1, tin[n:]
x = nguoi(8, 'lai'); nghi(x, '2027-01-10')
with N.ghi() as d:
    nen.sua(d, 'nhan_vien', x, {'nghi_viec': 0, 'ngay_nghi': ''}); K.bo(d, x)
V.soi()
kq['đã ghi đi làm lại thì không khóa'] = mo(8) == (1, 1)
y = nguoi(9, 'hong'); nghi(y, '2027-01-10'); da[9] = ['ban']
that = T._dat
def hong(v, doi): raise RuntimeError('dự án hỏng')
T._dat = hong
try: V.soi()
except RuntimeError: pass
T._dat = that; n = len(tin); V.soi(); V.soi()
kq['hỏng giữa chừng: đã mất quyền vào, lượt sau vẫn nhắc khách, đúng một tin'] = mo(9) == (0, 0) and len(tin) == n + 1 and '4 khách' in tin[-1]['nd'], tin[n:]
TB.bao = lambda *a, **k: 0
z = nguoi(10, 'cu3', nghi='2026-12-01'); V.soi(); gio('2027-02-11T20:00:00'); V.soi()
kq['chưa báo được Chủ thì chưa khóa người ghi nghỉ từ trước'] = mo(10) == (1, 1)
print(json.dumps({k: v if isinstance(v, bool) else [bool(v[0]), v[1:]] if isinstance(v, tuple) else bool(v) for k, v in kq.items()}, ensure_ascii=False, default=str))
'''

with May(0) as m:
    kt, nv = m.kt, m.nv
    chu, hr, a, b, c, gd = (m.nguoi(t) for t in ('chu', 'hr', 'a', 'b', 'c', 'gd'))
    db = m.db()
    db.isolation_level = None

    def vao(ten):
        return Nguoi(m.cong).post('/tt/api/vao', {'ten_dang_nhap': ten, 'mat_khau': m.mk})
    toi = lambda n: bool(n.get('/tt/api/toi')[1].get('user'))  # noqa: E731
    nghi = lambda n, ten, ngay, **k: n.post(H + 'nghi-viec', {'id': nv[ten], 'ngay': ngay, 'ly_do': 'Chuyển việc', **k})  # noqa: E731
    m.gio('2027-01-05T09:00:00')
    r = nghi(hr, 'a', '2027-01-10')
    kt('ghi nghỉ việc nói rõ lúc tự khóa', r[0] == 200 and any('0 giờ ngày 11/01/2027' in i for i in r[1]['bao']), r)
    kt('chưa tới ngày: vẫn dùng được', toi(a) and vao('a')[0] == 200)
    m.gio('2027-01-10T23:59:59')
    kt('ngày làm cuối: phiên đang mở và đăng nhập mới đều được tới hết ngày', toi(a) and vao('a')[0] == 200)
    m.gio('2027-01-11T00:01:00')
    kt('0 giờ 01 hôm sau: phiên đang mở bị thoát dù vòng nền chưa chạy', not toi(a) and a.get('/tt/api/ns/don')[0] == 401, a.get('/tt/api/toi'))
    r = vao('a')
    kt('không đăng nhập lại được, câu báo nói rõ vì sao và nhờ ai', r[0] == 403 and 'Quản trị nhân sự' in r[1].get('loi', ''), r)
    r = Nguoi(m.cong).post('/tt/api/vao', {'ten_dang_nhap': 'a', 'mat_khau': 'sai-hoan-toan'})
    kt('sai mật khẩu thì không lộ người này đã nghỉ', r[0] == 401 and 'làm việc cuối' not in str(r), r)
    kt('người khác không ảnh hưởng', toi(b) and toi(hr))
    i_a, i_b = (chu.get(H + f'mot?id={nv[t]}')[1]['nv']['tai_khoan_id'] for t in ('a', 'b'))
    r = hr.post(TK + 'mo', {'id': i_a})
    kt('không mở khóa vòng qua hồ sơ', r[0] == 409 and 'đi làm lại' in r[1]['loi'], r)
    r = hr.post(H + 'luu', {'id': nv['a'], 'tai_khoan_id': None})
    kt('không gỡ tài khoản khỏi hồ sơ đã nghỉ để né khóa', r[0] == 400 and not toi(a), r)
    kt('đi làm lại thì vào được ngay', hr.post(H + 'di-lam-lai', {'id': nv['a']})[0] == 200 and vao('a')[0] == 200)
    r = nghi(hr, 'b', '2027-01-09')
    kt('ghi ngày đã qua: khóa ngay, câu báo nói vậy', r[0] == 200 and any('khóa ngay' in i for i in r[1]['bao']) and not toi(b), r)
    kt('ghi lại hai lần không đổi gì', nghi(hr, 'b', '2027-01-20')[0] == 400 and not toi(b))
    kt('ai không phải Nhân sự thì không ghi nghỉ được', nghi(c, 'hr', '2027-01-01')[0] == 403 and toi(hr))
    r = nghi(hr, 'chu', '2027-01-09', giao_cho=0)
    kt('Quản trị nhân sự ghi Chủ hệ thống nghỉ: Chủ không bị khóa, câu báo nói rõ', r[0] == 200 and any('Chủ hệ thống' in i for i in r[1]['bao']) and toi(chu) and vao('chu')[0] == 200, r)
    kt('lịch khóa chỉ một dòng mỗi người', db.execute('SELECT COUNT(*),COUNT(DISTINCT nv_id) FROM nghi_khoa').fetchone()[:] == (2, 2) if db.execute("SELECT 1 FROM sqlite_master WHERE name='nghi_khoa'").fetchone() else False)
    db.execute("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi='2026-12-01' WHERE id=?", (nv['c'],))
    kt('người ghi nghỉ từ trước khi lên bản: chưa báo Chủ thì chưa bị chặn', toi(c))

    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, 'trung-tam'))
        p = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', NEN, GOC], capture_output=True, text=True, encoding='utf-8', env={**os.environ, 'HP_DU_LIEU': t, 'HP_NS_KIEM': '1'})
    import json
    try:
        kq = json.loads(p.stdout.splitlines()[-1])
    except (ValueError, IndexError):
        kq = {}
    kt('vòng nền chạy hết', bool(kq), p.stderr[-900:])
    for ten, v in kq.items():
        kt('nền: ' + ten, v if isinstance(v, bool) else v[0], v)
