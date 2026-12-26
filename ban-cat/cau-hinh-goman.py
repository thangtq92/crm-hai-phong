"""Gỡ 6 màn thừa của Msmile khỏi du_an.json trên máy chủ. Chạy lại nhiều lần vẫn đúng. Tham số: thư mục du_an/msmile.
Chỉ sửa: tat_man, api, js, css, quyen, vai_tro, luu_y_bao_cao. Mục khác, kể cả phần quản trị đã sửa, giữ nguyên.
Chạy CÙNG LÚC với gói mã (len.sh tự chạy khi máy chủ đang dừng, sau khi chép mã). Không chạy trước gói mã: mã cũ thiếu kinh-doanh.js thì Phân tích Ads hỏng."""
import json
import os
import sys

p = os.path.join(sys.argv[1], 'du_an.json')
with open(p, encoding='utf-8-sig') as f:
    d = json.load(f)
truoc = json.dumps(d, ensure_ascii=False)
assert d['ma'] == 'msmile', 'không phải dự án Msmile'

BO_MAN = ('kinh-doanh', 'ma-win', 'camp-chay', 'doanh-so', 'bao-cao-hang')
BO = {'api': {'api_doanh_so', 'api_bao_cao_hang'}, 'js': {m + '.js' for m in BO_MAN}, 'css': {m + '.css' for m in BO_MAN}}
BO_QUYEN = {'ms_doanh_so', 'ms_bc_hang'}
TEN = {'Kinh doanh, Phân tích Ads, Mã win': 'Phân tích Ads, Ads từ POS, Facebook', 'Lên camp, Camp đang chạy': 'Tăng, tắt, lên camp', 'Quảng cáo và doanh số': 'Quảng cáo'}

for k, bo in BO.items():
    d[k] = [x for x in d[k] if x not in bo]
if 'bao-cao' not in d.setdefault('tat_man', []):
    d['tat_man'].append('bao-cao')
d['quyen'] = [[TEN.get(n, n), [[q[0], TEN.get(q[1], q[1]), *q[2:]] for q in ds if q[0] not in BO_QUYEN]] for n, ds in d['quyen']]
d['quyen'] = [x for x in d['quyen'] if x[1]]
for v in d['vai_tro'].values():
    for k in ('them', 'bot', 'quyen'):
        if k in v:
            v[k] = [q for q in v[k] if q not in BO_QUYEN]
if d.get('luu_y_bao_cao'):
    d['luu_y_bao_cao'] = d['luu_y_bao_cao'].replace('xem ở Kinh doanh và Doanh số hàng ngày', 'xem ở Phân tích Ads')

assert 'api_ads' in d['api'] and d['js'][0] == 'chung-ms.js', 'khai báo khác dự kiến, chưa sửa gì'
doi = json.dumps(d, ensure_ascii=False) != truoc
if doi:
    with open(p + '.moi', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(p + '.moi', p)
print('đã gỡ 6 màn khỏi khai báo Msmile' if doi else 'đã gỡ từ trước, không đổi gì')
