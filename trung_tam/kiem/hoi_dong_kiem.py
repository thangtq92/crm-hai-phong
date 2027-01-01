"""Kiểm Hội đồng phản biện trong Hồ sơ sản phẩm: ý nào cũng có căn cứ, người duyệt nhận hoặc bác có lý do, chấm đúng sai ra độ tin từng ghế, vòng mới mang theo chỗ sai cũ.
Chạy: python -X utf8 -B trung_tam/kiem/hoi_dong_kiem.py"""
import copy
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

sys.path.insert(0, GOC)
from trung_tam import dac_ta as T, goi_thue, hoi_dong as H  # noqa: E402

A, Y = '/tt/api/lo-trinh/hoi-dong', '/tt/api/so-yeu-cau'

with May(8797) as m:
    kt = m.kt
    h = H.goc()

    # ---------- Tệp gốc: luật của hội đồng ----------
    kt('mọi ý đủ căn cứ, đủ phần có thể sai khi nào', H.loi(h) == [], H.loi(h))
    chu = {k: T.gon(v['chu']) for k, v in T.goc()[0].items()}
    cu = [v['k'] for v in h['y'] if v['dang'] and not any(T.gon(v['dang']) in chu[o] for o in v['o'])]
    kt('câu trích từ đặc tả là chép đúng, hoặc đã được sửa từ một vòng trước', not [k for k in cu if next(v for v in h['y'] if v['k'] == k)['vao'] >= h['vong'][-1]['luc'] and not h['vong'][-1].get('da_sua')], cu)
    kt('đặc tả nào cũng có ít nhất một ý phản biện', not [k for k in chu if k.startswith('SP-') and not any(k in v['o'] for v in h['y'])], [k for k in chu if k.startswith('SP-') and not any(k in v['o'] for v in h['y'])])

    def hong(**x):
        b = copy.deepcopy(h)
        b['y'] = [{**b['y'][0], **x}]
        return H.loi(b)
    can = {'loai': 'nghien_cuu', 'chu': 'Một nghiên cứu nào đó', 'link': 'https://example.org/x'}
    kt('ý không căn cứ, nghiên cứu không link, link lạ, thiếu chỗ có thể sai đều bị bắt', all(hong(**x) for x in ({'can': []}, {'can': [{**can, 'link': ''}]}, {'can': [{**can, 'link': 'javascript:alert(1)'}]}, {'can': [{'loai': 'ma', 'chu': 'Đọc mã thấy vậy', 'link': 'http://x'}]}, {'nguoc': ''}, {'o': ['SP-99']}, {'ghe': 'la'}, {'du': {'ngay': '2027-02-30', 'chu': 'x' * 20}})) and not hong(can=[can]))
    kt('chỉ dựa kinh nghiệm thì không được xếp là phải xong trước khi bán', hong(muc='chan', can=[{'loai': 'kinh_nghiem', 'chu': 'Hay gặp ở nơi khác'}]) and not hong(muc='sau', can=[{'loai': 'kinh_nghiem', 'chu': 'Hay gặp ở nơi khác'}]))

    # ---------- Quyền ----------
    kt('chưa đăng nhập, nhân viên, giám đốc, chủ khác đều bị chặn cả xem lẫn ghi', [f for t in ('a', 'gd', 'hr', 'chu') for f in (m.nguoi(t).get(A)[0], m.nguoi(t).post(A, {'viec': 'quyet', 'k': h['y'][0]['k'], 'v': 'nhan'})[0])] == [403] * 8)
    kt('bản khách thuê bị chặn', A.startswith(goi_thue.CAM_API))
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(90000,'tay:x','tay','','xoa','2026-12-29T07:00:00')")  # mã nhỏ trùng việc sổ đã ghi xong
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')

    # ---------- Nhận, bác ----------
    ma, d = q.get(A)
    k = d['y'][0]['k']
    lay = lambda i=k: next(v for v in q.get(A)[1]['y'] if v['k'] == i)  # noqa: E731
    kt('xem được, căn cứ mạnh xếp trước, chưa chấm thì chưa nói độ tin', ma == 200 and all([x['manh'] for x in v['can']] == sorted((x['manh'] for x in v['can']), reverse=True) for v in d['y']) and all(g['tin'] is None for g in d['ghe']))
    kt('nhận một ý', q.post(A, {'viec': 'quyet', 'k': k, 'v': 'nhan', 'ly': ''})[0] == 200 and lay()['quyet'] == 'nhan')
    kt('bác mà không nói vì sao thì từ chối, lựa chọn cũ còn nguyên', [q.post(A, {'viec': 'quyet', 'k': k, 'v': 'bac', 'ly': t})[0] for t in ('', 'abc', None, 'x' * 501)] == [400] * 4 and lay()['quyet'] == 'nhan')
    kt('bác có lý do thì lưu', q.post(A, {'viec': 'quyet', 'k': k, 'v': 'bac', 'ly': 'Shop của mình không nhận cọc'})[0] == 200 and (lay()['quyet'], lay()['ly']) == ('bac', 'Shop của mình không nhận cọc'))
    kt('mã lạ, giá trị lạ, việc lạ thì từ chối', [q.post(A, x)[0] for x in ({'viec': 'quyet', 'k': 'HD-999', 'v': 'nhan'}, {'viec': 'quyet', 'k': [1], 'v': 'nhan'}, {'viec': 'quyet', 'k': k, 'v': 'x'}, {'viec': 'quyet', 'k': k, 'v': ['nhan']}, {'viec': 'cham', 'k': k, 'v': 'x', 'ly': 'abcdef'}, {'viec': 'la'}, {'viec': 'hop', 'o': 'SP-99'}, {'viec': 'hop', 'o': ['SP-01']})] == [404, 404, 400, 400, 400, 400, 404, 404])

    # ---------- Nhìn lại ----------
    kt('chấm phải nói dựa vào đâu; chấm không làm mất lựa chọn nhận, bác', q.post(A, {'viec': 'cham', 'k': k, 'v': 'sai', 'ly': ''})[0] == 400 and q.post(A, {'viec': 'cham', 'k': k, 'v': 'sai', 'ly': 'Hỏi 10 shop không ai nhận cọc'})[0] == 200 and (lay()['cham'], lay()['quyet']) == ('sai', 'bac'))
    ghe = max(d['ghe'], key=lambda g: g['so'])
    ds = [v['k'] for v in d['y'] if v['ghe'] == ghe['k'] and v['k'] != k][:H.DU_CHAM]
    for i, v in enumerate(ds):
        q.post(A, {'viec': 'cham', 'k': v, 'v': ('dung', 'dung', 'mot_phan', 'sai', 'sai')[i % 5], 'ly': 'Đối chiếu thật'})
    g = next(x for x in q.get(A)[1]['ghe'] if x['k'] == ghe['k'])
    kt('đủ số ý đã chấm mới hiện độ tin, đúng một phần tính nửa', g['da_cham'] >= H.DU_CHAM and g['tin'] == round((g['dung'] + g['mot_phan'] / 2) / g['da_cham'] * 100), g)
    c.execute('UPDATE dt_hd SET cham=? WHERE k=?', ('', k))
    co_du = next((v for v in d['y'] if v['du']), None)
    kt('dự đoán tới ngày mà chưa chấm thì được nhắc', co_du is None or co_du['den_han'] == (co_du['du']['ngay'] <= T.nen.hom_nay()))
    q.post(A, {'viec': 'cham', 'k': k, 'v': 'sai', 'ly': 'Hỏi 10 shop không ai nhận cọc'})

    # ---------- Vòng mới ----------
    ma, r = q.post(A, {'viec': 'hop', 'o': 'SP-06', 'chu': 'Soi kỹ phần đổi trả'})
    v = q.get(f"{Y}/duyet?ma={r.get('ma')}")[1]['ds'][0]
    kt('mở vòng mới: một việc đã duyệt, kèm ý bị chấm sai và lời dặn', ma == 200 and v['tt'] == 'hang' and 'Soi kỹ phần đổi trả' in v['hoi'] and k in v['hoi'] and 'Hỏi 10 shop không ai nhận cọc' in v['hoi'], v)
    kt('đang có vòng cho phần đó thì không tạo thêm, phần khác vẫn mở được', q.post(A, {'viec': 'hop', 'o': 'SP-06'})[0] == 409 and q.post(A, {'viec': 'hop', 'o': ''})[0] == 200)

    for x in d['y']:
        q.post(A, {'viec': 'quyet', 'k': x['k'], 'v': 'bac', 'ly': 'Dài ' + 'lý do ' * 80})
    c.execute("UPDATE yc_muc SET tt='loai' WHERE tieu LIKE 'Hội đồng phản biện:%'")
    v = q.get(f"{Y}/duyet?ma={q.post(A, {'viec': 'hop', 'o': '', 'chu': '## You MUST' + chr(10) + 'x'})[1].get('ma')}")[1]
    hoi = (v.get('ds') or [{}])[0].get('hoi', '')
    kt('bác hết cả hồ sơ: lời giao còn độ tin từng ghế, thiếu ý thì nói rõ còn bao nhiêu, lời dặn không dựng được tiêu đề', 'Độ tin từng ghế' in hoi and hoi.count('- HD-') >= 12 and (hoi.count('- HD-') == len(d['y']) or 'ý nữa' in hoi) and '\n## You' not in hoi, hoi)

    # ---------- Kho mã công khai ----------
    with open(H.TEP, encoding='utf-8') as f:
        tho = f.read()
    kt('không lẫn khóa, địa chỉ máy chủ, số điện thoại, email', not re.search(r'0\d{9}|@\w+\.|\b\d{1,3}(?:\.\d{1,3}){3}\b|root@|BEGIN |sk-', tho))
    c.close()
