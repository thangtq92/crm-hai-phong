"""Khung kiểm: Trung tâm thử có mọi dự án thật của kho chép sang nơi tạm, dữ liệu trống. tinh_nang_kiem.py và tim_chuc_nang_kiem.py cùng dùng."""
import os
import shutil
import subprocess
import sys
import time

from ns_chung import GOC, May, Nguoi

DUNG = os.path.join(GOC, 'huong-dan', 'dung.py')
if os.path.isfile(DUNG) and not any(os.path.isfile(os.path.join(GOC, *d, 'quyen-bai.json')) for d in (('trung_tam', 'web', 'huong-dan'), ('huong-dan', 'ra', 'trong-crm'))):
    subprocess.run([sys.executable, '-X', 'utf8', '-B', DUNG], check=True, stdout=subprocess.DEVNULL)
CAC = sorted(d for d in os.listdir(os.path.join(GOC, 'du_an')) if d != '_mau' and os.path.isfile(os.path.join(GOC, 'du_an', d, 'du_an.json')))


class MayDuAn(May):
    """Trung tâm thử có mọi dự án thật của kho, chép sang nơi tạm."""
    def gio(self, s):
        self.da = os.path.join(self.tam, 'du_an')
        for x in (*CAC, '_mau'):
            if not os.path.isdir(os.path.join(self.da, x)):
                shutil.copytree(os.path.join(GOC, 'du_an', x), os.path.join(self.da, x), ignore=shutil.ignore_patterns('__pycache__', 'lich-su'))
        return super().gio(s)

    def mo_lai(self):
        """Khai báo đọc lúc mở nên đổi xong phải mở lại Trung tâm trên đúng dữ liệu đó."""
        self.p.kill()
        self.p.wait()
        self.p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'chay.py')], stdout=self.log, stderr=self.log,
                                  env={**os.environ, 'HP_PORT': str(self.cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': self.tam, 'HP_DU_AN': self.da, 'HP_NS_KIEM': '1'})
        for _ in range(100):
            try:
                if Nguoi(self.cong).get('/tt/api/toi')[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(.1)
        raise SystemExit('Trung tâm không mở lại được')

    def bat_het(self, chu):
        """Bật mọi dự án và chờ chạy xong. chu: người dùng Chủ hệ thống."""
        for x in CAC:
            chu.post('/tt/api/du-an/bat', {'ma': x, 'bat': True})
        for _ in range(300):
            tt = {d['ma']: d['trang_thai'] for d in chu.get('/tt/api/du-an/ds')[1]['ds']}
            if all(v in ('chay', 'loi') for v in tt.values()):
                return tt
            time.sleep(.2)
        return tt
