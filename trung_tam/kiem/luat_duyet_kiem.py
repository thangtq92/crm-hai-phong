"""Kiểm các luật tính chủ dự án duyệt ngày 02/01/2027 ở phía Trung tâm: một luật thì mọi màn ra cùng một số. Dữ liệu bịa.
YC-204 xong đúng hạn theo lúc nộp, YC-208 thiếu giờ thì không xếp hạng Chuyên cần, YC-211 phiếu theo người mở nhánh làm thay.
Chạy: python -X utf8 -B trung_tam/kiem/luat_duyet_kiem.py"""
import datetime as dt
import json
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC  # noqa: E402
from ns_du_an import May360, goi, ng  # noqa: E402

T, THANG = '/tt/api/', '2026-11'


def ngay(n):
    return (dt.date.today() + dt.timedelta(n)).isoformat()


with May360(0) as m:
    kt = m.kt
    m.gio(ngay(0) + 'T09:00:00')
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'x')]))
    chu, tn, a = (m.nguoi(t) for t in ('chu', 'tn', 'a'))
    I = {k: u.get(T + 'toi')[1]['user']['id'] for k, u in dict(tn=tn, a=a).items()}
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import nen, ns_diem_tc, vinh_danh

    # ---------- YC-204: xong đúng hạn theo lúc nộp ----------
    def viec(ten, han, nop, duyet=None, nop_dau=None):
        """Việc tn giao cho a: nộp ngày nop, duyệt ngày duyet (None: còn chờ duyệt)."""
        m.crm("INSERT INTO giao_viec(ten,giao,ai,han,tt,tao,xong_luc) VALUES(?,?,?,?,?,?,?)", ten, I['tn'], I['a'], ngay(han), 2 if duyet is None else 3, ngay(-6) + 'T08:00:00', '' if duyet is None else ngay(duyet) + 'T16:00:00')
        i = m.crm('SELECT MAX(id) FROM giao_viec')[0][0]
        for v, n in (('gui', nop_dau), ('tra', nop_dau), ('gui', nop), ('duyet', duyet)):
            if n is not None:
                m.crm('INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) VALUES(?,?,?,?)', i, I['a'] if v == 'gui' else I['tn'], v, ngay(n) + 'T10:00:00')
        m.crm("INSERT INTO tb_tin(tai_khoan_id,loai,muc,tieu,nd,duong,nut,noi,luc,gui,khoa) VALUES(?,'viec_moi','lam',?,'','','','x',?,?,?)", I['a'], ten, ngay(0) + 'T08:00:00', ngay(0) + 'T08:00:00', f'viec-moi:{i}')
        return i
    viec('Nộp đúng hạn, duyệt chậm', -2, -2, -1)
    viec('Nộp trễ', -2, -1, -1)
    viec('Nộp đúng hạn, còn chờ duyệt', -2, -2)
    viec('Nộp đúng hạn, bị trả, nộp lại trễ', -3, -1, 0, -3)
    tu, den, d = ngay(-6), ngay(0), nen.db()
    vp = next(p['giao_xong'] for p in chu.get(T + 'van-phong')[1]['nguoi'] if p['tk'] == I['a'])
    diem = ns_diem_tc._viec_toi_han(d, [I['a']], tu, den, den, {I['a']: set()})[I['a']]
    vd = next(r[3] for r in vinh_danh._viec_giao(vinh_danh._Nguoi(d), d, tu, den) if r[4] == I['a'])
    kt('YC-204: Điểm, Vinh danh, Văn phòng cùng ra 2 trên 4 việc đúng hạn', (vp['dung'], vp['han']) == tuple(vd[::-1]) == (diem[1], diem[0]) == (2, 4), (vp, vd, diem))
    tong = tn.get(T + 'viec/tong')[1]
    td = chu.get(f'{T}gui-tb/theo-doi?tu={den}&den={den}&kieu=viec')[1]['tong']
    kt('YC-204: Tổng hợp việc và Theo dõi tin cùng ra 1 trên 3 việc đã xong', (tong['dung'], tong['xong']) == (td['dung_han'], td['viec_xong']) == (1, 3), (tong, td))

    # Người đã nghỉ (tài khoản khóa): việc cũ vẫn nằm trong Tổng hợp việc với đúng kết quả lúc nộp, chỉ thôi lên bảng Vinh danh
    I['b'] = m.nguoi('b').get(T + 'toi')[1]['user']['id']
    for n in range(vinh_danh.IT_VIEC):
        m.crm("INSERT INTO giao_viec(ten,giao,ai,han,tt,tao,xong_luc) VALUES(?,?,?,?,3,?,?)", f'Việc của người sắp nghỉ {n}', I['tn'], I['b'], ngay(0), ngay(-1) + 'T08:00:00', ngay(0) + 'T08:30:00')
        m.crm("INSERT INTO giao_viec_buoc(viec_id,ai,viec,luc) SELECT MAX(id),?,'gui',? FROM giao_viec", I['b'], ngay(0) + 'T08:00:00')
    len_bang = lambda: [(p['ten'], s) for p, s, _ in vinh_danh._tinh(nen.db(), 'thang')['mat']['viec'][1] if p['tk'] == I['b']]  # noqa: E731
    con, tong_con = len_bang(), tn.get(T + 'viec/tong')[1]
    m.crm('UPDATE tai_khoan SET hoat_dong=0 WHERE id=?', I['b'])
    nghi, tong_nghi = len_bang(), tn.get(T + 'viec/tong')[1]
    m.crm('UPDATE tai_khoan SET hoat_dong=1 WHERE id=?', I['b'])
    kt('YC-204: người đã nghỉ thôi lên bảng Việc đúng hẹn, Tổng hợp việc không đổi số đúng hạn', con == [('Người b', [10, 10])] and nghi == [] and (tong_con['dung'], tong_con['xong']) == (tong_nghi['dung'], tong_nghi['xong']) == (11, 13), (con, nghi, tong_con, tong_nghi))

    # ---------- YC-208: thiếu giờ thì không xếp hạng Chuyên cần ----------
    nsu, nv = m.db(), m.nv
    nsu.isolation_level = None
    for n in range(1, 31):
        i = f'{THANG}-{n:02d}'
        for t in ('tn', 'b', 'c'):
            for loai, g in (('vao', '08:30'), ('ra', '17:30')):
                if not (t == 'b' and n == 10 and loai == 'ra') and not (t == 'c' and n == 11 and loai == 'vao'):
                    nsu.execute("INSERT INTO cham(nv_id,ngay,luc,loai,nguon,tao) VALUES(?,?,?,?,'web','x')", (nv[t], i, f'{i}T{g}:00', loai))
    bang = {r['nv']['ten']: r['tong'] for r in chu.get(f'{T}ns/bang/thang?thang={THANG}&moi=100')[1]['ds']}
    hang = {p['ten'] for p, *_ in vinh_danh._chuyen_can(vinh_danh._Nguoi(d), THANG + '-01', THANG + '-30')[1]}
    du = {t for t, g in bang.items() if g['cong'] and not (g['vang'] or g['lan_muon'] or g['thieu'])} - {'Người chu'}  # Chủ không phải chấm công
    kt('YC-208: dữ liệu thử có hai người thiếu giờ một ngày, không vắng, không muộn', all(bang[f'Người {t}']['thieu'] == 1 and not bang[f'Người {t}']['vang'] and not bang[f'Người {t}']['lan_muon'] for t in 'bc'), bang)
    kt('YC-208: hạng Chuyên cần đúng bằng những người Bảng công không ghi Thiếu giờ', hang == du == {'Người tn'}, (hang, du))
    # tn nghỉ giữa tháng: Bảng công giữ đủ các ngày đã làm, không ghi thiếu giờ, nhưng cuối tháng không còn làm nên không xếp hạng
    nsu.execute("UPDATE nhan_vien SET nghi_viec=1,ngay_nghi=? WHERE id=?", (THANG + '-20', nv['tn']))
    g = next(r['tong'] for r in chu.get(f'{T}ns/bang/thang?thang={THANG}&moi=100')[1]['ds'] if r['nv']['ten'] == 'Người tn')
    hang = {p['ten'] for p, *_ in vinh_danh._chuyen_can(vinh_danh._Nguoi(d), THANG + '-01', THANG + '-30')[1]}
    kt('YC-208: người đã nghỉ giữa tháng không lên hạng Chuyên cần, Bảng công vẫn giữ công và không báo thiếu giờ', g['cong'] > 0 and not g['thieu'] and not g['vang'] and hang == set(), (g, hang))
    nsu.execute("UPDATE nhan_vien SET nghi_viec=0,ngay_nghi='' WHERE id=?", (nv['tn'],))
    nsu.close()

    # ---------- YC-211: người khác mở nhánh làm thay thì phiếu sang tên người đó ----------
    from trung_tam import may_chu, pl_dieu_phoi as DP, pl_git  # noqa: F401  may_chu nạp mọi phần như máy chủ thật
    utc = lambda p: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=p)).strftime('%Y-%m-%dT%H:%M:%SZ')  # noqa: E731
    phut = lambda p: (dt.datetime.now() - dt.timedelta(minutes=p)).isoformat(timespec='seconds')  # noqa: E731
    nhanh, sha = {}, {}

    def tai(u):
        if '/info/refs' in u:
            return ''.join(f'003f{s} refs/heads/{t}\n' for t, s in {'main': 'f' * 40, **sha}.items()).encode()
        if '/actions/runs' in u:
            return b'{"workflow_runs": []}'
        cm = lambda p: {'commit': {'committer': {'date': utc(p)}}}  # noqa: E731
        mo, day, n = nhanh[u.split('...')[1]]
        return json.dumps({'ahead_by': n, 'commits': [cm(mo)] + [cm(day)] * (n - 1), 'merge_base_commit': cm(mo), 'files': []}).encode()

    def doc(**ds):
        """Kho mã có thêm các nhánh: tên = (phút từ lúc mở, phút từ lần đẩy cuối, số commit)."""
        for t, v in ds.items():
            t = 'viec/' + t.replace('_', '-')
            nhanh[t], sha[t] = v, f'{len(sha) + 1:040x}'
        for _ in range(4):  # mỗi lượt chỉ hỏi vài nhánh
            kt('YC-211: đọc được kho mã', pl_git.mot_lan(), pl_git.da_biet()['loi'])
    that, pl_git.TAI = pl_git.TAI, tai
    for i in range(1, 7):
        m.crm("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc,doi) VALUES(?,?,'tay',?,'hang',?,?)", 91000 + i, f'kt#{i}', f'Việc thử {i}', phut(60), phut(60))
        m.crm("INSERT INTO dp_phieu(id,tk,yc_id,viec,boi,luc) VALUES(?,'lc',?,?,?,?)", i, 91000 + i, f'Việc thử {i}', I['tn'], phut(60))
    doc(th_yc_91001_nut=(30, 5, 2), th_yc_91002_cu=(900, 300, 2), lc_yc_91003_a=(40, 30, 2), th_yc_91003_b=(20, 5, 2), th_yc_91004_x=(20, 5, 2), qt_yc_91004_y=(30, 4, 2), th_yc_910051_khac=(20, 5, 2))
    giu = DP.cho_coder()['yc']
    kt('YC-211: th mở nhánh làm thay thì phiếu sang tên th', giu[91001] == 'th', giu)
    kt('YC-211: nhánh bỏ dở từ trước lúc giao, số gần giống, người được giao đã có nhánh: phiếu giữ nguyên', [giu[91000 + i] for i in (2, 3, 5, 6)] == ['lc'] * 4, giu)
    kt('YC-211: hai người cùng làm thay thì theo người mở nhánh trước', giu[91004] == 'qt', giu)
    nk = [r[0] for r in m.crm("SELECT chi_tiet FROM nhat_ky WHERE chi_tiet LIKE 'Phiếu YC-91%' ORDER BY id")]
    kt('YC-211: Nhật ký ghi ai giao cho ai, đọc lại không ghi lặp', len(nk) == 2 and sum('YC-91001' in x and 'từ lc sang th' in x for x in nk) == 1, nk)
    gh = {'ref': {'main': 'f' * 40, **sha}, 'thay': {}, 'du': [], 'luc': phut(0), 'loi': '', 'so': {}, 'chay': {}}
    m.crm('INSERT OR REPLACE INTO rieng VALUES(?,?)', 'pl_github', json.dumps(gh))
    dp = DP.tong()
    the = {v['ma']: v for v in dp['viec']}
    kt('YC-211: thẻ Điều phối và lệnh đọc việc cùng một người giữ, thẻ nói chuyển từ ai', (the['th-yc-91001-nut']['tk'], the['th-yc-91001-nut']['tu_tk']) == (giu[91001], 'lc') and 'p1' not in the, the.get('th-yc-91001-nut'))
    kt('YC-211: nhánh làm thay vẫn tính là lần đẩy cuối của th', next(t['phut'] for t in dp['tk'] if t['ma'] == 'th') <= 6, dp['tk'])
    m.crm("UPDATE dp_phieu SET tk='lc',tu_tk='',luc=? WHERE id=1", phut(0))
    doc()
    kt('YC-211: chủ dự án giao lại sau đó thì theo chủ dự án, tới khi có lần đẩy mới', DP.cho_coder()['yc'][91001] == 'lc')
    pl_git.TAI = that
print(f'luat_duyet_kiem.py: {m.so - len(m.sai)}/{m.so} đạt')
sys.exit(bool(m.sai))
