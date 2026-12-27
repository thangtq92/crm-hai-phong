"""Chạy đúng như bố trí trên máy chủ: gói mã một nơi, thư mục dự án một nơi, trong gói không có du_an. Mọi màn Trung tâm hỏi dự án phải đọc được, cả dự án Dịch vụ không có kịch bản gọi riêng.
Chạy trên máy phát triển thì cạnh mã luôn có sẵn du_an/_mau nên các bài khác không thấy loại lỗi này. Dữ liệu bịa. Chạy: python trung_tam/kiem/goi_rieng_kiem.py"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, Nguoi  # noqa: E402

tam, sai, so = tempfile.mkdtemp(prefix='goi-rieng-'), [], 0
bo = shutil.ignore_patterns('__pycache__', 'kiem', 'huong-dan')


def kt(ten, dung, them=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[:600])


goi, da, dl = (os.path.join(tam, t) for t in ('goi', 'du_an', 'dl'))
for t in ('loi', 'trung_tam'):
    shutil.copytree(os.path.join(GOC, t), os.path.join(goi, t), ignore=bo)
shutil.copy(os.path.join(GOC, 'chay.py'), goi)
shutil.copytree(os.path.join(GOC, 'du_an', '_mau'), os.path.join(da, '_mau'))
for ma, khai in (('dich-vu', {'ten': 'Việc Mẫu', 'loai': 'dich_vu', 'dich_vu': {'khach': 'Khách Mẫu', 'doi_lam': '', 'nhom': ['Video']}}), ('ban-le', {'ten': 'Bán Mẫu'})):
    os.makedirs(os.path.join(da, ma))
    with open(os.path.join(da, ma, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump({'ma': ma, **khai}, f, ensure_ascii=False)
os.makedirs(dl)
with socket.socket() as s:
    s.bind(('127.0.0.1', 0))
    cong = s.getsockname()[1]
mt = {k: v for k, v in os.environ.items() if k not in ('CRM_DU_AN', 'KIEM_DU_AN')} | {'HP_PORT': str(cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': dl, 'HP_DU_AN': da, 'HP_NHIP_GOM': '3600'}
log = open(os.path.join(tam, 'ra.log'), 'wb')
p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(goi, 'chay.py')], env=mt, stdout=log, stderr=log, cwd=goi)
try:
    u = Nguoi(cong)
    for _ in range(200):
        try:
            if u.get('/tt/api/toi')[0] == 200:
                break
        except OSError:
            pass
        time.sleep(.1)
    ma, kq = u.post('/tt/api/cai', {'ten': 'Chủ Thử', 'ten_dang_nhap': 'chu@vi.du.vn', 'mat_khau': 'thu-goi-rieng-26'})
    kt('gói không kèm thư mục dự án', ma == 200 and not os.path.exists(os.path.join(goi, 'du_an')), kq)
    if not u.get('/tt/api/toi')[1].get('user'):
        u.post('/tt/api/vao', {'ten_dang_nhap': 'chu@vi.du.vn', 'mat_khau': 'thu-goi-rieng-26'})
    vp = {}
    for _ in range(30):
        vp = u.get('/tt/api/van-phong')[1]
        if len(vp.get('du_an', [])) == 2 and not any(d['loi'] for d in vp['du_an']):
            break
        time.sleep(.5)
    kt('Văn phòng đọc được cả hai loại dự án', len(vp.get('du_an', [])) == 2 and not any(d['loi'] for d in vp['du_an']), vp.get('du_an', vp))
    for d in ('/tt/api/toan-canh', '/tt/api/trang-toi', '/tt/api/vinh-danh', '/tt/api/tong-quan'):
        ma, kq = u.get(d)
        kt('đọc được ' + d, ma == 200 and 'gặp lỗi' not in json.dumps(kq, ensure_ascii=False), kq)
finally:
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    else:
        p.kill()
    p.wait()
    log.close()
vet = ''
for g, _, ds in os.walk(tam):
    for t in ds:
        if t.endswith('.log'):  # nhật ký của Trung tâm và của từng dự án
            with open(os.path.join(g, t), encoding='utf-8', errors='replace') as f:
                c = f.read()
            vet += c[-1500:] if 'Traceback' in c else ''
kt('nhật ký không có lỗi lập trình', not vet, vet)
shutil.rmtree(tam, ignore_errors=True)
print(f'goi_rieng_kiem.py: {so - len(sai)}/{so} đạt')
sys.exit(1 if sai else 0)
