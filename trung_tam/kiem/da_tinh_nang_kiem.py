"""Bật tính năng riêng của dự án trong CRM (api_da_tinh_nang.py), trên dự án thật chép từ kho: ai bật được, bật xong màn chạy được, dữ liệu và khai báo cũ còn nguyên, bật hỏng thì tự trả bản cũ, dự án khác không bị đụng.
Chạy: python3 -X utf8 -B trung_tam/kiem/da_tinh_nang_kiem.py"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.dirname(os.path.abspath(__file__))]
from ns_chung import May  # noqa: E402

D, DS = '/tt/api/du-an/tinh-nang', '/tt/api/du-an/ds'


class MayDuAn(May):
    """Trung tâm thử có hai dự án Dịch vụ thật chép từ kho."""
    CAC = ('eia', 'vinalift')

    def gio(self, s):
        """Khung gọi hàm này ngay trước khi mở máy: chép dự án vào đúng lúc đó."""
        self.da = os.path.join(self.tam, 'du_an')
        for x in (*self.CAC, '_mau'):
            if not os.path.isdir(os.path.join(self.da, x)):
                shutil.copytree(os.path.join(GOC, 'du_an', x), os.path.join(self.da, x), ignore=shutil.ignore_patterns('__pycache__', 'lich-su'))
        return super().gio(s)


with MayDuAn(1) as m:
    kt = m.kt
    tep = os.path.join(m.da, 'vinalift', 'du_an.json')
    doc = lambda: json.load(open(tep, encoding='utf-8'))  # noqa: E731
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    chu = m.nguoi('chu')
    kt('Chủ hệ thống không phải người giao việc: không thấy, không bật được', chu.get(D) == (200, {'ds': [], 'san': []}) and chu.post(D, {'ma_da': 'vinalift', 'ma': 'kinh-doanh', 'mat_khau': m.mk})[0] == 403)
    kt('nhân viên bị chặn', [m.nguoi('a').get(D)[0], m.nguoi('a').post(D, {})[0]] == [403, 403])
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')

    def cho(ma):
        for _ in range(100):
            if (d := next((d for d in q.get(DS)[1]['ds'] if d['ma'] == ma), {})).get('trang_thai') in ('chay', 'loi'):
                return d['trang_thai']
            time.sleep(.2)
        return 'hết giờ'

    for x in m.CAC:
        q.post('/tt/api/du-an/bat', {'ma': x, 'bat': True})
    kt('hai dự án chạy với khai báo ở kho', [cho(x) for x in m.CAC] == ['chay', 'chay'])
    r = q.get(D)[1]['ds']
    t = r[0] if len(r) == 1 else {}
    kt('thấy đúng một tính năng chưa bật, kể đủ quyền và vai trò sẽ thêm', t.get('ma_da') == 'vinalift' and not t['co'] and len(t['quyen']) == 4 and [len(v['quyen']) for v in t['vai']] == [2, 4], r)
    goi = lambda **k: q.post(D, {'ma_da': 'vinalift', 'ma': 'kinh-doanh', 'phien': t['phien'], 'mat_khau': m.mk, **k})  # noqa: E731
    cu, db = doc(), os.path.join(m.tam, 'vinalift', 'crm.db')
    kt('sai mật khẩu, thiếu mật khẩu: không bật', [goi(mat_khau='sai')[0], goi(mat_khau=None)[0]] == [400, 400] and doc() == cu)
    kt('tên lạ, đường dẫn lạ, phiên cũ: không bật', [goi(ma='la')[0], goi(ma_da='../eia')[0], goi(ma_da='eia')[0], goi(phien='x')[0]] == [404, 404, 404, 409] and doc() == cu)
    kt('gửi kèm nội dung riêng cũng không được dùng', goi(them={'quyen': []}, phien='x')[0] == 409 and doc() == cu)

    # Bật hỏng: tệp API của tính năng có lỗi thì trả đúng khai báo cũ, dự án chạy lại
    api_ = os.path.join(m.da, 'vinalift', 'api_kinh_doanh.py')
    goc = open(api_, encoding='utf-8').read()
    open(api_, 'w', encoding='utf-8').write('raise RuntimeError("thử")\n')
    ma, kq = goi()
    kt('bật hỏng thì báo rõ, khai báo về như cũ, dự án chạy lại', ma == 502 and 'trả lại bản cũ' in kq['loi'] and doc() == cu and cho('vinalift') == 'chay', (ma, kq))
    open(api_, 'w', encoding='utf-8').write(goc)

    truoc_eia = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db')).execute('SELECT COUNT(*) FROM du_an WHERE bat=1').fetchone()
    ma, kq = goi()
    moi = doc()
    kt('bật được', (ma, kq) == (200, {'doi': True}) and cho('vinalift') == 'chay', (ma, kq))
    kt('chỉ thêm, phần cũ giữ nguyên', all(moi[k] == cu[k] for k in cu if k not in ('quyen', 'vai_tro', 'api', 'js', 'css', 'js_sau')) and moi['api'] == ['api_kinh_doanh'], [k for k in cu if moi.get(k) != cu[k]])
    ls = os.path.join(m.da, 'vinalift', 'lich-su')
    kt('khai báo cũ được cất lại', any(json.load(open(os.path.join(ls, x, 'du_an.json'), encoding='utf-8')) == cu for x in os.listdir(ls)))
    vai = {x[0] for x in sqlite3.connect(db).execute('SELECT id FROM vai_tro')}
    kt('hai vai trò mới đã vào dữ liệu, chưa gán cho ai', {'kinh_doanh', 'truong_kd'} <= vai and not sqlite3.connect(db).execute("SELECT COUNT(*) FROM users WHERE role IN('kinh_doanh','truong_kd')").fetchone()[0], vai)
    kt('dự án khác vẫn chạy', cho('eia') == 'chay')
    r = q.get(D)[1]['ds'][0]
    kt('đã bật thì ghi là đã bật, bấm lại không đổi gì', r['co'] and goi(phien=r['phien']) == (200, {'doi': False}))
    subprocess.run([sys.executable, '-I', '-X', 'utf8', os.path.join(GOC, 'ban-cat', 'cau-hinh-vinalift-kd.py'), os.path.join(m.da, 'msmile')], check=True, stdout=subprocess.DEVNULL)
    kt('giống hệt cách khai cũ của len.cmd: chạy lệnh cũ sau đó không đổi thêm', doc() == moi)
    with open(os.path.join(m.da, 'vinalift', 'tinh_nang.json'), 'w', encoding='utf-8') as f:
        f.write('[{"ma":"x","them":{"ket_noi":{}}}, 5, {"ma":"y"}, {"ma":"z","them":{"quyen":5}}]')
    kt('tệp tính năng khai mục lạ thì bị bỏ, màn vẫn mở', q.get(D)[0] == 200 and q.get(D)[1]['ds'] == [])

    # Dự án soạn sẵn: tạo đúng bằng thân mà màn gửi
    s = q.get(D)[1]['san'][0]
    ma, kq = q.post('/tt/api/du-an/tao', {**s, 'nguoi': [], 'quan_ly': q.get('/tt/api/toi')[1]['user']['id'], 'kem_toi': True})
    kt('dự án Hải Phong Global tạo được từ bản soạn sẵn, chạy ngay', ma == 200 and cho('hai-phong-global') == 'chay', (ma, kq))
    c2 = sqlite3.connect(os.path.join(m.tam, 'hai-phong-global', 'crm.db'))
    kt('đủ 3 giai đoạn, 8 hạng mục', [c2.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ('dv_gd', 'dv_hm')] == [3, 8])
    kt('tạo rồi thì không mời tạo nữa', q.get(D)[1]['san'] == [])
