"""Kiểm bảng so tính năng giữa các dự án (ct_tinh_nang.py, man_du_an.py): mỗi ô phải khớp với chính phần mềm của dự án đó.
Đối chiếu độc lập: nạp lõi với du_an.json thật, đọc trang dự án gửi cho trình duyệt xem có tệp màn nào, rồi hỏi bảng quyền xem có ai mở được không.
Chạy: python3 -X utf8 -B trung_tam/kiem/tinh_nang_kiem.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [GOC, os.path.dirname(os.path.abspath(__file__))]
from ns_chung import May, Nguoi  # noqa: E402

A = '/tt/api/cau-truc/tinh-nang'
DUNG = os.path.join(GOC, 'huong-dan', 'dung.py')
if os.path.isfile(DUNG) and not any(os.path.isfile(os.path.join(GOC, *d, 'quyen-bai.json')) for d in (('trung_tam', 'web', 'huong-dan'), ('huong-dan', 'ra', 'trong-crm'))):
    subprocess.run([sys.executable, '-X', 'utf8', '-B', DUNG], check=True, stdout=subprocess.DEVNULL)
CAC = sorted(d for d in os.listdir(os.path.join(GOC, 'du_an')) if d != '_mau' and os.path.isfile(os.path.join(GOC, 'du_an', d, 'du_an.json')))
# Trong tiến trình của dự án: {màn: có ai mở được không}, đọc từ trang thật và bảng quyền thật. Hai màn tính quyền lúc chạy thì tính lại đúng như tệp màn
THAT = r'''
import ast, json, re, sys
sys.path.insert(0, sys.argv[1])
from crm import du_an as d, giao_dien as g, quyen as q
ra, ket = {}, d.D['ket_noi']
for t in re.findall(r'<script src="/([^"]+\.js)"', g._doc('index.html')):
    s = re.sub(r'/\*.*?\*/', '', g._doc(t), flags=re.S)
    for m in re.finditer(r"App\.page\((?:'([\w-]+)'|(\w+)),\s*\{", s):
        k = m[1] or re.search(rf"\b{m[2]}\s*=\s*'([\w-]+)'", s)[1]
        khai = re.split(r'\brender\b', s[m.end():m.end() + 900])[0]
        v = re.search(r'\bquyen: (\[[^\]]*\])', khai)
        can = ast.literal_eval(v[1]) if v else [k]
        co = bool(re.search(r'\bchung: true', khai)) or bool(set(can) & set(q.TAT_CA))
        if k == 'dong-bo':
            co = (ket.get('pancake') or {}).get('day') is True
        if k == 'pos-doi-chieu':
            co = {'xem_het', 'bc_hieu_qua'} <= set(q.TAT_CA)
        ra[k] = {'mo': co and k not in d.D['tat_man'], 'ngoai': 'ngoaiMenu: true' in khai}
print(json.dumps({'man': ra, 'ket': ket, 'dv': d.DV}))
'''


def that(thu_muc):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', THAT, os.path.join(GOC, 'loi')], capture_output=True, text=True, encoding='utf-8',
                       env={**{k: v for k, v in os.environ.items() if not k.startswith(('CRM_', 'HP_'))}, 'CRM_DU_AN': thu_muc})
    assert not r.returncode, r.stderr[-800:]
    return json.loads(r.stdout)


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


with MayDuAn(0) as m:
    kt, chu = m.kt, m.nguoi('chu')
    kt('chỉ Chủ hệ thống xem được: nhân viên, trưởng phòng, nhân sự, Giám đốc bị chặn', [m.nguoi(t).get(A)[0] for t in ('a', 'tn', 'hr', 'gd')] == [403] * 4)
    kt('chưa đăng nhập thì không xem được', Nguoi(m.cong).get(A)[0] == 401)

    def so(nhan):
        """Từng ô của từng dự án so với phần mềm thật của dự án đó."""
        ma, r = chu.get(A)
        kt(f'{nhan}: đọc được bảng, đủ dự án', ma == 200 and {d['ma'] for d in r['du_an']} == set(CAC), r if ma != 200 else [d['ma'] for d in r['du_an']])
        dong = {x['ma']: x for x in r['ds']}
        for i, d in enumerate(r['du_an']):
            t = that(os.path.join(m.da, d['ma']))
            mo = {k for k, v in t['man'].items() if v['mo'] and not v['ngoai']}
            bat = {k for k, x in dong.items() if x['o'][i][0] == 'bat' and not k.startswith('noi-')}
            kt(f"{nhan}, {d['ma']}: ô Bật đúng bằng các màn có người mở được", bat == mo, {'thừa': sorted(bat - mo), 'thiếu': sorted(mo - bat)})
            khong = {k for k, x in dong.items() if x['o'][i][0] == 'khong' and not k.startswith('noi-')}
            kt(f"{nhan}, {d['ma']}: ô Chưa có thì trang dự án không có màn đó", not khong & set(t['man']), sorted(khong & set(t['man'])))
            pk = t['ket'].get('pancake') or {}
            cho = {'noi-pos': 'pancake' in t['ket'], 'noi-day': bool(pk.get('day')), 'noi-chat': 'chat' in t['ket'], 'noi-cho': bool(pk.get('cho_rieng')), 'noi-ads': bool(pk.get('ads_can_id'))}
            kt(f"{nhan}, {d['ma']}: phần nối nơi bán khớp khai báo", all(dong[k]['o'][i][0] == ('khong' if t['dv'] else 'bat' if v else 'tat') for k, v in cho.items()), {k: dong[k]['o'][i] for k in cho})
            kt(f"{nhan}, {d['ma']}: số ở đầu cột bằng số ô", all(d[k] == sum(x['o'][i][0] == k for x in r['ds']) for k in ('bat', 'tat', 'khong')))
        return r, dong, {d['ma']: i for i, d in enumerate(r['du_an'])}

    r, dong, cot = so('khai báo ở kho')
    kt('ô nào cũng có lý do, hàng nào cũng có tên, mỗi hàng một lần', all(len(x['o']) == len(CAC) and all(k in ('bat', 'tat', 'khong') and ly for k, ly in x['o']) and x['ten'] and x['nhom'] for x in r['ds']) and len(dong) == len(r['ds']) == r['tong'] > 50)
    kt('màn riêng đã viết mà chưa bật thì ghi Tắt kèm vì sao', dong['kinh-doanh']['o'][cot['vinalift']] == ['tat', 'Đã viết sẵn cho dự án này, chưa bật'], dong['kinh-doanh']['o'])
    kt('màn bị tắt trong thiết lập thì ghi đúng', dong['bao-cao']['o'][cot['msmile']][0] == 'tat' and dong['bao-cao']['o'][cot['an-cung']][0] == 'bat')
    kt('màn viết riêng nói rõ của dự án nào', 'Msmile' in dong['dao-ads']['o'][cot['an-cung']][1], dong['dao-ads']['o'])

    # Đổi khai báo thật rồi so lại: bảng đi theo khai báo, không theo bản nhớ
    def doi(ma, lam):
        p = os.path.join(m.da, ma, 'du_an.json')
        with open(p, encoding='utf-8-sig') as f:
            k = json.load(f)
        lam(k)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(k, f, ensure_ascii=False)
    doi('an-cung', lambda k: k.update(tat_man=['ban-do', 'cham-diem'], ket_noi={}))
    doi('thezela', lambda k: k.update(ket_noi={'pancake': {'shop': ''}, 'chat': {}}))
    doi('eia', lambda k: k.update(tat_man=['website']))
    with open(os.path.join(m.da, 'vinalift', 'tinh_nang.json'), encoding='utf-8') as f:
        them = json.load(f)[0]['them']
    doi('vinalift', lambda k: k.update({x: them[x] for x in ('quyen', 'vai_tro', 'api', 'js', 'css', 'js_sau')}))
    m.mo_lai()
    chu = m.nguoi('chu')
    r, dong, cot = so('khai báo đã đổi')
    kt('bỏ nối POS Cake thì các màn cần nối chuyển sang Tắt', dong['pos-kho']['o'][cot['an-cung']] == ['tat', 'Dự án chưa khai nối POS Cake'] and dong['ban-do']['o'][cot['an-cung']][0] == 'tat')
    kt('bật tính năng viết sẵn thì ô chuyển sang Bật', dong['kinh-doanh']['o'][cot['vinalift']][0] == 'bat')

    ma, r2 = chu.get(A + '?trang=2&moi=10')
    kt('chia trang đúng', ma == 200 and [x['ma'] for x in r2['ds']] == [x['ma'] for x in r['ds'][10:20]] and r2['tong'] == r['tong'])
    kt('số dòng, số trang lạ thì từ chối', [chu.get(A + x)[0] for x in ('?moi=201', '?moi=-1', '?trang=x', '?trang=0')] == [400] * 4)

    from trung_tam import man_du_an as M  # noqa: E402
    ngoai = set()
    for noi in ('loi', 'du_an'):
        for p, _, ds in os.walk(os.path.join(GOC, noi)):
            for t in ds:
                if t.endswith('.js'):
                    with open(os.path.join(p, t), encoding='utf-8') as f:
                        ngoai |= set(re.findall(r"App\.page\('([\w-]+)', \{\s*ngoaiMenu: true", f.read()))
    kt('danh sách màn mở từ màn khác còn đúng', ngoai == M.CON, ngoai ^ M.CON)
