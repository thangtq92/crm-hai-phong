"""Kiểm phân quyền bài hướng dẫn: mục lục, bài, ô tìm, ảnh, nút trên màn, link trong chat đều theo quyền mở màn. Dự án giả trả quyền thật của lõi. Chạy: python -X utf8 -B trung_tam/kiem/huong_dan_quyen_kiem.py"""
import json
import os
import re
import subprocess
import sys
import time

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ns_du_an  # noqa: E402
from ns_chung import GOC  # noqa: E402

DUNG = os.path.join(GOC, 'huong-dan', 'dung.py')
if os.path.isfile(DUNG) and not any(os.path.isfile(os.path.join(GOC, *d, 'quyen-bai.json')) for d in (('trung_tam', 'web', 'huong-dan'), ('huong-dan', 'ra', 'trong-crm'))):
    subprocess.run([sys.executable, '-X', 'utf8', '-B', DUNG], check=True, stdout=subprocess.DEVNULL)
# Dự án giả trả thêm /noi-bo/quyen đọc từ quyen.json, không có tệp thì báo lỗi như dự án bản cũ
ns_du_an.GIA = ns_du_an.GIA.replace("    if o and o.get('nb') and self.path.startswith('/noi-bo/toan-canh?'):", """    if o and o.get('nb') and self.path == '/noi-bo/quyen':
        Q = os.path.join(os.path.dirname(os.environ['CRM_DB']), 'quyen.json')
        return self.json(json.load(open(Q, encoding='utf-8'))) if os.path.exists(Q) else self.json({'loi': 'Không có'}, 404)
    if o and o.get('nb') and self.path.startswith('/noi-bo/toan-canh?'):""")
MA = "import json,sys; sys.path.insert(0, sys.argv[1]); from crm import quyen as q, du_an as d; print(json.dumps({'loai': 'dv' if d.DV else 'bl', 'tat': d.D['tat_man'], 'quyen': {k: sorted(q.TAT_CA if k == 'quanly' else q.hieu_luc(v[2])) for k, v in q.CO_SAN.items()}}))"
CHI_CHU = {'suc-khoe-he-thong', 'ket-noi-va-khoa', 'giu-ban-sao-du-lieu', 'khach-thue-phan-mem', 'so-cuu-khach-thue', 'doi-tac-gioi-thieu'}
LOI = {'trang-cua-toi', 'cham-cong', 'don-tu', 'trao-doi-noi-bo', 'thong-bao', 'viec-duoc-giao', 'dung-chung-moi-du-an'}


def quyen_that(du_an):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', MA, os.path.join(GOC, 'loi')], capture_output=True, text=True, encoding='utf-8', check=True,
                       env={**{k: v for k, v in os.environ.items() if not k.startswith(('CRM_', 'HP_'))}, 'CRM_DU_AN': os.path.join(GOC, 'du_an', du_an)})
    return json.loads(r.stdout)


def chu(d):
    return d.decode('utf-8') if isinstance(d, bytes) else json.dumps(d, ensure_ascii=False)


# tài khoản: dự án giả, vai. mot: bán hàng, hai: dịch vụ, ba: không trả lời quyền
VAI = {'a': ('mot', 'sale'), 'b': ('hai', 'nv'), 'c': ('mot', 'marketing'), 'tn': ('mot', 'quanly'), 'gd': ('ba', 'quanly')}
with ns_du_an.May360(0) as m:
    kt = m.kt
    N = {t: m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la')}
    I = {t: u.get('/tt/api/toi')[1]['user']['id'] for t, u in N.items()}
    for ma, mau in (('mot', 'an-cung'), ('hai', 'vinalift')):
        cua = {t: v for t, (d, v) in VAI.items() if d == ma}
        q = quyen_that(mau)
        assert set(cua.values()) <= set(q['quyen']), (ma, sorted(q['quyen']))
        os.makedirs(os.path.join(m.tam, ma), exist_ok=True)
        with open(os.path.join(m.tam, ma, 'quyen.json'), 'w', encoding='utf-8') as f:
            json.dump(q | {'vai': {str(100 + I[t]): v for t, v in cua.items()}}, f)
    for t, (ma, _) in VAI.items():
        m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) SELECT ?,id,?,1 FROM du_an WHERE ma=?', I[t], 100 + I[t], ma)

    def bai(t):
        ma, kq = N[t].get('/huong-dan/')
        assert ma == 200, ma
        return set(re.findall(r'href="([a-z0-9-]+)\.html"', chu(kq))) - {'index'}
    B = {t: bai(t) for t in N}
    tat_ca = B['chu']
    print('  số bài đọc được:', {t: len(b) for t, b in B.items()})
    kt('Chủ hệ thống đọc đủ mọi bài', len(tat_ca) > 60 and CHI_CHU | LOI <= tat_ca, len(tat_ca))
    kt('phần lõi ai cũng đọc được', all(LOI <= b for b in B.values()), {t: LOI - b for t, b in B.items()})
    kt('bài vận hành chỉ Chủ hệ thống đọc, kể cả Giám đốc mở được màn Sức khỏe', not any(b & CHI_CHU for t, b in B.items() if t != 'chu'), {t: b & CHI_CHU for t, b in B.items()})
    kt('sale: có bài khách, đơn; không có bài dịch vụ, quảng cáo, phân quyền, nhân sự', {'len-don-dung', 'khach-khong-nghe-may', 'lich-cham-soc'} <= B['a'] and not B['a'] & {'du-an-dich-vu', 'hop-dong-cam-ket', 'quang-cao-co-lai-khong', 'ai-xem-duoc-gi', 'chia-khach-cu', 'ho-so-nhan-vien', 'tai-khoan-du-an'}, B['a'])
    kt('dự án dịch vụ: có bài dịch vụ, không có bài khách, đơn, kho', {'du-an-dich-vu', 'phoi-hop-hai-ben', 'skill-soan-lenh-ai'} <= B['b'] and not B['b'] & {'len-don-dung', 'don-dang-o-dau', 'ton-kho-dut-hang', 'khach-khong-nghe-may', 'hop-dong-cam-ket', 'ai-xem-duoc-gi'}, B['b'])
    kt('marketing: có bài quảng cáo, không có bài đơn', {'quang-cao-co-lai-khong', 'ke-hoach-noi-dung'} <= B['c'] and 'len-don-dung' not in B['c'], B['c'])
    kt('quản lý bán hàng: có bài phân quyền, chia khách; không có bài màn riêng của dự án khác', {'ai-xem-duoc-gi', 'chia-khach-cu', 'len-don-dung'} <= B['tn'] and not B['tn'] & {'tang-tat-len-camp', 'khai-thac-khach', 'du-an-dich-vu'}, B['tn'])
    kt('Giám đốc: có bài màn quản trị; dự án không trả lời quyền thì không mở thêm bài nào của dự án', {'nhin-ca-cong-ty', 'bao-cao-sang'} <= B['gd'] and 'len-don-dung' not in B['gd'], B['gd'])
    kt('quản trị nhân sự: có bài hồ sơ, tài khoản', {'ho-so-nhan-vien', 'tai-khoan-du-an'} <= B['hr'] and 'nhin-ca-cong-ty' not in B['hr'], B['hr'])

    ds_chu = N['chu'].get('/huong-dan/man.json')[1]
    hinh = {x: set(re.findall(r'src="([a-z0-9-]+\.jpg)"', chu(N['chu'].get(f'/huong-dan/{x}.html')[1]))) for x in tat_ca}
    for t in ('a', 'b', 'la'):
        an, hong = tat_ca - B[t], []
        for x in sorted(tat_ca):
            ma, kq = N[t].get(f'/huong-dan/{x}.html')
            if ma != (404 if x in an else 200):
                hong.append((x, ma))
            elif ma == 200:
                s = chu(kq)
                chet = set(re.findall(r'href="([a-z0-9-]+)\.html', s)) & an
                if chet or '<!--' in s or s.count('<ul') != s.count('</ul>') or s.count('<details') != s.count('</details>') or s.count('<section') != s.count('</section>'):
                    hong.append((x, chet))
        kt(f'{t}: gõ thẳng địa chỉ bài ngoài quyền bị chặn, bài đọc được không còn link tới bài ẩn', an and not hong, hong[:5])
        tim = N[t].get('/huong-dan/tim.json')[1]
        kt(f'{t}: ô tìm chỉ có bài đọc được', {x[0] for x in tim} == B[t], len(tim))
        kin = set().union(*(hinh[x] for x in an)) - set().union(*(hinh[x] for x in B[t]))
        kt(f'{t}: ảnh của bài ẩn không tải được, ảnh của bài đọc được thì tải được', kin and all(N[t].get('/huong-dan/' + h)[0] == 404 for h in sorted(kin)[:12]) and all(N[t].get('/huong-dan/' + h)[0] == 200 for x in list(B[t])[:8] for h in hinh[x]), len(kin))
        sai = []
        for k, (x, _) in ds_chu.items():
            N[t].get('/huong-dan/man/' + k)
            dich = N[t].td.get('location', '')
            if (dich.split('#')[0] != f'/huong-dan/{x}.html') if x in B[t] else dich != '/huong-dan/':
                sai.append((k, x, dich))
        kt(f'{t}: nút Hướng dẫn mở đúng bài, bài ngoài quyền thì về mục lục', not sai, sai[:5])
        kt(f'{t}: bảng nối màn không kể bài ẩn', not {v[0] for v in N[t].get('/huong-dan/man.json')[1].values()} & an)
    kt('bảng quyền của máy chủ không gửi cho ai', [u.get('/huong-dan/quyen-bai.json')[0] for u in N.values()] == [404] * len(N))

    # Trợ lý hỏi đáp, link trong chat
    N['chu'].post('/tt/api/tro-ly/cai', {'cty': True})
    hoi = lambda t, q: {re.match(r'/huong-dan/([a-z0-9-]+)', x['duong'])[1] for x in N[t].get('/tt/api/tro-ly/hoi?q=' + q)[1]['ds']}  # noqa: E731
    kt('trợ lý chỉ trả lời từ bài đọc được', 'khach-thue-phan-mem' in hoi('chu', 'mo+crm+cho+cong+ty+thue+phan+mem') and hoi('a', 'mo+crm+cho+cong+ty+thue+phan+mem') <= B['a'] and 'len-don-dung' in hoi('a', 'len+don+moi+the+nao') and 'len-don-dung' not in hoi('b', 'len+don+moi+the+nao'))
    T = '/tt/api/tc/'
    P = N['chu'].post(T + 'rieng', {'nguoi': I['a']})[1]['phong']['id']
    nha = f'127.0.0.1:{m.cong}'
    the = {}
    for x in ('khach-thue-phan-mem', 'len-don-dung'):
        r = N['chu'].post(T + 'gui', {'p': P, 'nd': f'https://{nha}/huong-dan/{x}.html', 'khoa': 'link' + x.replace('-', '')})
        assert r[0] == 200, r
        the[x] = r[1]['tin'].get('lk'), N['a'].get(f'{T}tin?p={P}')[1]['ds'][-1].get('lk')
    if the['len-don-dung'][0]:
        kt('link bài trong chat: người đọc được thấy tên bài, người không đọc được chỉ thấy thẻ chung', 'thuê' in the['khach-thue-phan-mem'][0]['tieu'] and the['khach-thue-phan-mem'][1]['tieu'] == 'CRM Hải Phong' and '/huong-dan/' not in the['khach-thue-phan-mem'][1]['anh'] and the['len-don-dung'][0]['tieu'] == the['len-don-dung'][1]['tieu'], the)
    else:
        kt('link bài trong chat có thẻ', False, the)

    # Bản của công ty thuê: chủ công ty đọc bài của màn trong gói, không thấy phần của đơn vị vận hành và tính năng ngoài gói
    goi = os.path.join(m.tam, 'goi.json')
    with open(goi, 'w', encoding='utf-8') as f:
        json.dump({'ma': 'thue-thu', 'ten': 'Công ty thử', 'so_nguoi': 5, 'het_han': '2099-01-01', 'tinh_nang': ['bao-cao']}, f)
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"""
import json,sys; sys.path.insert(0,{GOC!r})
from trung_tam import nen, ns_nen, huong_dan_quyen as Q
print(json.dumps({{t: sorted(Q.thay(Q.nguoi(i))) for t, i in {I!r}.items()}}))"""], capture_output=True, text=True, encoding='utf-8',
                       env={**os.environ, 'HP_KHACH': 'thue-thu', 'HP_GOI': goi, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an')})
    kt('bản công ty thuê tính được quyền', r.returncode == 0, r.stderr[-600:])
    K = {t: set(v) for t, v in json.loads(r.stdout or '{}').items()}
    print('  công ty thuê, số bài:', {t: len(v) for t, v in K.items()})
    ngoai = {'khach-thue-phan-mem', 'so-cuu-khach-thue', 'doi-tac-gioi-thieu', 'suc-khoe-he-thong', 'ket-noi-va-khoa', 'ban-do-bo-nao', 'gop-y-phan-mem', 'ban-do-giao-hang', 'quang-cao-co-lai-khong', 'trao-doi-noi-bo'}
    kt('chủ công ty thuê có bài khách, đơn, cài đặt; không ai ở đó thấy phần vận hành hay ngoài gói', K and {'len-don-dung', 'giu-ban-sao-du-lieu', 'doc-so-moi-sang'} <= K['chu'] and not any(v & ngoai for v in K.values()), {t: v & ngoai for t, v in K.items()})

    # Bị rút khỏi dự án thì hết đọc ngay ở lần tính sau
    m.crm('UPDATE thanh_vien SET mo=0 WHERE tai_khoan_id=?', I['a'])
    time.sleep(16)
    sau = bai('a')
    kt('rút khỏi dự án thì chỉ còn phần lõi', 'len-don-dung' not in sau and LOI <= sau, sau)
