"""Mở CRM MẪU riêng cho một luồng, chạy mã đang sửa trên bản chép dữ liệu bịa. Dùng: python -X utf8 -B may-mau.py <cổng> <thư mục tạm riêng> [--moi]
Chạy nền; dừng thì dừng đúng tác vụ nền này. --moi: chép lại dữ liệu. Sửa .py thì mở lại; sửa js/css chỉ cần tải lại trang."""
import os, shutil, subprocess, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(os.path.dirname(H), 'slide-crm-hai-phong')
cong, tam = sys.argv[1], os.path.abspath(sys.argv[2]); dl = os.path.join(tam, 'du-lieu')
assert 8800 <= int(cong) < 8900 and 'scratchpad' in tam.lower()
if '--moi' in sys.argv or not os.path.isdir(dl):
    shutil.rmtree(dl, ignore_errors=True); shutil.copytree(os.path.join(W, 'du-lieu'), dl)
da = os.path.join(tam, 'du_an'); os.makedirs(da, exist_ok=True)
for m in ('an-cung', 'msmile'):  # nối thẳng vào mã đang sửa, không chép
    if not os.path.exists(os.path.join(da, m)): subprocess.run(['cmd', '/c', 'mklink', '/J', os.path.join(da, m), os.path.join(H, 'du_an', m)], check=True, stdout=subprocess.DEVNULL)
env = {**os.environ, 'HP_PORT': cong, 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': dl, 'HP_DU_AN': da, 'PYTHONUTF8': '1'}
sys.exit(subprocess.run([sys.executable, '-X', 'utf8', '-B', os.path.join(H, 'chay.py')], cwd=H, env=env).returncode)
