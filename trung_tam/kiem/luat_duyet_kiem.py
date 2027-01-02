"""Kiểm các luật tính chủ dự án duyệt ngày 02/01/2027 ở phía Trung tâm: một luật thì mọi màn ra cùng một số. Dữ liệu bịa.
YC-204 xong đúng hạn theo lúc nộp.
Chạy: python -X utf8 -B trung_tam/kiem/luat_duyet_kiem.py"""
import datetime as dt
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC  # noqa: E402
from ns_du_an import May360, goi, ng  # noqa: E402

T = '/tt/api/'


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
print(f'luat_duyet_kiem.py: {m.so - len(m.sai)}/{m.so} đạt')
sys.exit(bool(m.sai))
