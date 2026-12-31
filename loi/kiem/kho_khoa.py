"""Kho khóa (crm/kho_khoa.py): đọc hỏng không làm mất khóa khác, chỉ tài khoản chạy phần mềm đọc được, đường lưu khóa báo lỗi rõ."""
import json
import os
import subprocess
import sys

from .pancake import KHOA, Gia

THU = r'''
import json, os, sys, tempfile, threading
sys.path.insert(0, sys.argv[1])
import logging; logging.disable(logging.CRITICAL)
from crm import kho_khoa as K
kq = {}
with tempfile.TemporaryDirectory() as goc:
    tep = os.path.join(goc, 'moi', 'k.json')
    quyen = lambda: os.stat(tep).st_mode & 0o777
    nguyen = lambda: open(tep, 'rb').read()
    kq['chua_co'] = K.doc(tep) == {} and not os.path.exists(tep)
    K.sua(tep, lambda d: d.update(a='1', b='2'))
    kq['luu'] = K.doc(tep) == {'a': '1', 'b': '2'} and not os.path.exists(tep + '.tam')
    kq['rieng'] = os.name == 'nt' or quyen() == 0o600
    if os.name != 'nt':
        os.chmod(tep, 0o644); K.doc(tep); kq['dong_tep_cu'] = quyen() == 0o600
        open(tep + '.tam', 'w').close(); os.chmod(tep + '.tam', 0o666)
        K.sua(tep, lambda d: d.update(c='3')); kq['tam_sot'] = quyen() == 0o600 and K.doc(tep)['c'] == '3'
    l = [threading.Thread(target=K.sua, args=(tep, lambda d, i=i: d.update({f'l{i}': str(i)}))) for i in range(24)]
    [x.start() for x in l]; [x.join() for x in l]
    kq['cung_luc'] = all(K.doc(tep).get(f'l{i}') == str(i) for i in range(24)) and K.doc(tep)['a'] == '1'
    def hong(chu):
        with open(tep, 'wb') as f: f.write(chu)
        try: K.sua(tep, lambda d: d.update(moi='x')); return False
        except K.DocHong as e: return K.doc(tep) == {} and nguyen() == chu and 'KHOA' not in str(e)
    kq['hong'] = [hong(c) for c in (b'{"a": "KHOA-1', b'["KHOA"]', b'', b'\xff\xfe')]
    la = os.path.join(goc, 'thu-muc'); os.mkdir(la)  # mở được tên nhưng không đọc được: như máy hết tay mở tệp
    try: K.sua(la, lambda d: d.update(moi='x')); kq['khong_doc'] = False
    except K.DocHong: kq['khong_doc'] = os.path.isdir(la) and K.doc(la) == {}
print(json.dumps(kq))
'''


def kiem(t):
    goc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', THU, goc], capture_output=True, text=True, encoding='utf-8', timeout=60)
    kq = json.loads(r.stdout) if r.returncode == 0 else {}
    t.ok('kho khóa: lưu, đóng quyền, xếp hàng, hỏng thì không ghi đè', kq and all(all(v) if isinstance(v, list) else v for v in kq.values()), kq or r.stderr[-800:])
    if not t.kb.get('ket_noi', {}).get('pancake'):
        return
    tep, duong, khoa = os.path.join(os.path.dirname(t.db_path), 'bi-mat.json'), 'nguon/pancake/khoa', KHOA
    t.mo_lai(PANCAKE_GOC=Gia().goc)  # lưu khóa thì hỏi thử POS Cake trước
    with open(tep, 'wb') as f:
        f.write(b'{"claude": "KHOA-KHAC-DANG-DUNG"')  # thiếu ngoặc
    st, d = t.ql.post(duong, khoa=khoa)
    with open(tep, 'rb') as f:
        con = f.read()
    t.ok('tệp khóa hỏng: lưu khóa bị từ chối có lời, khóa khác còn nguyên', st == 503 and 'chưa lưu' in d.get('loi', '') and b'KHOA-KHAC-DANG-DUNG' in con, (st, d))
    t.ok('lời báo không lộ khóa', khoa not in str(d) and 'KHOA-KHAC' not in str(d), d)
    st = [t.ql.get('nguon/pancake')[0], t.ql.get('me')[0]]
    t.ok('tệp khóa hỏng: màn khác vẫn mở được', st[1] == 200 and st[0] < 500, st)
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump({'claude': 'KHOA-KHAC-DANG-DUNG'}, f)
    st, d = t.ql.post(duong, khoa=khoa)
    with open(tep, encoding='utf-8') as f:
        moi = json.load(f)
    t.ok('lưu một khóa thì khóa khác giữ nguyên', st == 200 and moi == {'claude': 'KHOA-KHAC-DANG-DUNG', 'pancake': khoa}, (st, list(moi)))
    with open(tep, 'w', encoding='utf-8') as f:
        f.write('{}')
