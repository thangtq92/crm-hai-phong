"""Màn Kết nối và khóa: chạy Trung tâm cùng hai dự án thật (bán lẻ có POS, dịch vụ có AI), POS và AI giả ở 127.0.0.1. Dữ liệu, khóa đều bịa.
Chạy: python trung_tam/kiem/khoa_ket_noi_kiem.py   Thêm --giu <tệp> để giữ máy mở cho việc soi màn hình, ghi cổng ra tệp."""
import datetime as dt
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, Nguoi  # noqa: E402

sys.path.insert(0, os.path.join(GOC, 'loi'))
from kiem.pancake import KHOA as KHOA_POS, Gia as Pos  # noqa: E402
from kiem.tc_gia import KHOA as KHOA_AI, Gia as Ai  # noqa: E402

MK, D = 'thu-khoa-ket-noi-26', '/tt/api/khoa-ket-noi'
sai, so = [], 0


def kt(ten, dung, them=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  SAI  ', ten, str(them)[:600])


pos, ai, tam = Pos(), Ai(), tempfile.mkdtemp(prefix='khoa-kn-')
da, dl = os.path.join(tam, 'du_an'), os.path.join(tam, 'dl')
shutil.copytree(os.path.join(GOC, 'du_an', '_mau'), os.path.join(da, '_mau'))
for ma, khai in (('dich-vu', {'ten': 'Việc Mẫu', 'loai': 'dich_vu', 'dich_vu': {'khach': 'Khách Mẫu', 'doi_lam': '', 'nhom': ['Video']}}), ('ban-le', {'ten': 'Bán Mẫu', 'ket_noi': {'pancake': {}}})):
    os.makedirs(os.path.join(da, ma))
    with open(os.path.join(da, ma, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump({'ma': ma, **khai}, f, ensure_ascii=False)
os.makedirs(dl)
with socket.socket() as s:
    s.bind(('127.0.0.1', 0))
    cong = s.getsockname()[1]
mt = {k: v for k, v in os.environ.items() if k not in ('CRM_DU_AN', 'KIEM_DU_AN')} | {'HP_PORT': str(cong), 'HP_HOST': '127.0.0.1', 'HP_DU_LIEU': dl, 'HP_DU_AN': da, 'HP_NHIP_GOM': '3600',
                                                                                     'PANCAKE_GOC': pos.goc, 'CLAUDE_GOC': ai.goc, 'OPENAI_GOC': ai.goc, 'GEMINI_GOC': ai.goc}
log = open(os.path.join(tam, 'ra.log'), 'wb')
p = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', os.path.join(GOC, 'chay.py')], env=mt, stdout=log, stderr=log, cwd=GOC)
tt_db = os.path.join(dl, 'trung-tam', 'crm.db')


def sql(s, *a):
    c = sqlite3.connect(tt_db, timeout=10)
    try:
        r = c.execute(s, a).fetchall()
        c.commit()
        return r
    finally:
        c.close()


def o(kq, ma, noi):
    return next((n for h in kq['ds'] if h['ma'] == ma for n in h['ds'] if n['ma'] == noi), {})


try:
    u = Nguoi(cong)
    for _ in range(200):
        try:
            if u.get('/tt/api/toi')[0] == 200:
                break
        except OSError:
            pass
        time.sleep(.1)
    u.post('/tt/api/cai', {'ten': 'Chủ Thử', 'ten_dang_nhap': 'quyetthang@vi.du.vn', 'mat_khau': MK})
    if not u.get('/tt/api/toi')[1].get('user'):
        u.post('/tt/api/vao', {'ten_dang_nhap': 'quyetthang@vi.du.vn', 'mat_khau': MK})
    kq = {}
    for _ in range(40):
        kq = u.get(D)[1]
        if kq.get('ds') is not None and not kq['tat']:
            break
        time.sleep(.5)
    kt('hai dự án đều trả lời', kq.get('tat') == [], kq)
    co = {(h['ma'], n['ma']) for h in kq['ds'] for n in h['ds'] if n.get('dat')}
    kt('mỗi dự án chỉ hiện khóa nó dùng', co == {('pancake', 'ban-le'), ('claude', 'dich-vu'), ('gpt', 'dich-vu'), ('gemini', 'dich-vu')}, co)
    kt('có đủ khóa ở Trung tâm và ba khóa CRM cấp', {'drive', 'thu', 'giao-doi'} <= {h['ma'] for h in kq['ds']} and [k['ma'] for k in kq['cap']] == ['xem_tu_xa', 'yc_tu_xa', 'phong_claude'], kq)
    kt('người chưa đăng nhập không xem, không đổi được', [Nguoi(cong).get(D)[0], Nguoi(cong).post(D, {'ma': 'gpt'})[0]] == [401, 401])

    luu = dict(ma='pancake', du_an='ban-le', viec='luu', khoa=KHOA_POS)
    kt('sai mật khẩu, thiếu mật khẩu thì không lưu', all(u.post(D, {**luu, **b})[0] == 400 for b in ({'mat_khau': 'sai-roi'}, {}, {'mat_khau': None})) and not o(u.get(D)[1], 'pancake', 'ban-le')['co'])
    ma, r = u.post(D, {**luu, 'khoa': 'khoa-cua-hang-khac-0123456789', 'mat_khau': MK})
    kt('khóa bên kia không nhận thì không lưu, báo rõ', ma == 400 and r.get('loi') and not o(u.get(D)[1], 'pancake', 'ban-le')['co'], r)
    ma, r = u.post(D, {**luu, 'mat_khau': MK})
    d = o(u.get(D)[1], 'pancake', 'ban-le')
    kt('khóa đúng thì lưu, hiện 4 chữ cuối, người đổi', ma == 200 and d['co'] and d['duoi'] == KHOA_POS[-4:] and d['doi']['ai'] == 'Chủ Thử', (r, d))
    kt('thử khóa đang dùng không cần mật khẩu', u.post(D, dict(ma='pancake', du_an='ban-le', viec='thu'))[0] == 200)
    for m in ('claude', 'gpt', 'gemini'):
        ma, r = u.post(D, dict(ma=m, du_an='dich-vu', viec='luu', khoa=KHOA_AI[m], mat_khau=MK))
        kt(f'{m}: lưu được', ma == 200 and o(u.get(D)[1], m, 'dich-vu').get('duoi') == KHOA_AI[m][-4:], r)
    kt('có khóa AI mà chưa chọn loại AI: Có thể bỏ; Claude đang bật: Đang chạy', [o(u.get(D)[1], m, 'dich-vu').get('nhom') for m in ('gpt', 'gemini', 'claude')] == ['bo', 'bo', 'chay'], u.get(D)[1]['ds'])
    that = KHOA_AI['claude']
    time.sleep(1.1)  # giờ ghi tới giây: lượt sau phải mới hơn hẳn
    ma, r = u.post(D, dict(ma='claude', du_an='dich-vu', viec='luu', khoa='sk-ant-' + 'z' * 40, mat_khau=MK))
    d = o(u.get(D)[1], 'claude', 'dich-vu')
    kt('dán thử khóa AI sai: không lưu, khóa đang tốt vẫn ở Đang chạy', ma == 400 and (d['nhom'], d['muc'], d['duoi']) == ('chay', 'tot', that[-4:]), (r, d))
    KHOA_AI['claude'] = 'sk-ant-' + 'y' * 40  # bên kia thôi nhận khóa đang dùng
    u.post(D, dict(ma='claude', du_an='dich-vu', viec='thu'))
    KHOA_AI['claude'] = that
    d = o(u.get(D)[1], 'claude', 'dich-vu')
    kt('khóa AI đang dùng bị từ chối thật: Cần làm ngay, nút Đổi khóa, không nói tự thử lại', (d['nhom'], d['nut']) == ('lam', 'luu') and 'tự thử lại' not in d['can_lam'], d)
    ma, r = u.post(D, dict(ma='claude', du_an='dich-vu', viec='luu', khoa=that, mat_khau=MK))
    d = o(u.get(D)[1], 'claude', 'dich-vu')
    kt('đổi sang khóa tốt: về Đang chạy ngay', ma == 200 and d['nhom'] == 'chay', (r, d))
    kt('dự án Dịch vụ hiện thêm website, lịch chạy, khóa phiên', [o(u.get(D)[1], m, 'dich-vu').get('nhom') for m in ('website', 'lich-tro-ly', 'phien-tro-ly')] == ['trong'] * 3, u.get(D)[1]['ds'])
    chu = json.dumps(u.get(D)[1], ensure_ascii=False)
    kt('không trả khóa nào ra màn hình', not any(k[4:-4] in chu for k in (KHOA_POS, *KHOA_AI.values())))
    for b in ({}, dict(ma='pancake', du_an='dich-vu', viec='thu'), dict(ma='gpt', du_an='ban-le', viec='luu', khoa=KHOA_AI['gpt'], mat_khau=MK), dict(ma='pancake', du_an='../trung-tam', viec='bo', mat_khau=MK),
              dict(ma='pancake', du_an='ban-le', viec='la', mat_khau=MK), dict(ma=['pancake'], du_an='ban-le', viec='thu'), dict(ma='pancake', du_an={}, viec='thu'), dict(ma='pancake', du_an='ban-le', viec='luu', khoa=['x'], mat_khau=MK),
              dict(ma='pancake', du_an='ban-le', viec='luu', khoa='x' * 3000, mat_khau=MK)):
        ma, r = u.post(D, b)
        kt(f"từ chối yêu cầu lạ {str(b)[:60]}", 400 <= ma < 500, (ma, r))
    ma, r = u.post(D, dict(ma='gemini', du_an='dich-vu', viec='bo', mat_khau='sai'))
    kt('bỏ khóa cũng cần mật khẩu', ma == 400 and o(u.get(D)[1], 'gemini', 'dich-vu')['co'], r)
    ma, r = u.post(D, dict(ma='gemini', du_an='dich-vu', viec='bo', mat_khau=MK))
    kt('bỏ khóa', ma == 200 and not o(u.get(D)[1], 'gemini', 'dich-vu')['co'], r)
    # Đổi khóa ngay trong dự án: cũng hỏi mật khẩu, cũng thử khóa trước. Trung tâm kiểm mật khẩu rồi bỏ nó khỏi gói
    chu_dl = sql("SELECT id,ten FROM tai_khoan WHERE ten_dang_nhap='quyetthang@vi.du.vn'")[0]
    for da_ma in ('ban-le', 'dich-vu'):
        if u.get(f'/{da_ma}/api/me')[0] != 200:
            r = u.post('/tt/api/nhan-su/du-an', {'id': chu_dl[0], 'ma': da_ma, 'vai_tro': 'quanly'})
            kt('thêm Chủ vào dự án ' + da_ma, r[0] == 200, r)
    kt('Chủ vào được hai dự án', [u.get(f'/{m}/api/me')[1].get('user', {}).get('chu') for m in ('ban-le', 'dich-vu')] == [True, True], u.get('/ban-le/api/me'))
    B, V = '/ban-le/api/nguon/pancake/', '/dich-vu/api/dv/tc/cong'
    co_pos = lambda: o(u.get(D)[1], 'pancake', 'ban-le')  # noqa: E731
    kt('trong dự án: thiếu, sai mật khẩu thì không đổi, không bỏ được khóa', [u.post(B + p, b)[0] for p, g in (('khoa', {'khoa': KHOA_POS}), ('xoa_khoa', {})) for b in (g, {**g, 'mat_khau': 'sai-roi'}, {**g, 'mk': True})] == [400] * 6 and co_pos()['co'])
    ma, r = u.post(B + 'khoa', {'khoa': 'khoa-cua-hang-khac-0123456789', 'mat_khau': MK})
    kt('trong dự án: khóa POS Cake không nhận thì khóa đang chạy còn nguyên', ma == 400 and co_pos()['duoi'] == KHOA_POS[-4:], r)
    kt('trong dự án: đúng mật khẩu, khóa tốt thì lưu', u.post(B + 'khoa', {'khoa': KHOA_POS, 'mat_khau': MK})[0] == 200)
    kt('trong dự án dịch vụ: thiếu mật khẩu bị chặn, đúng thì bỏ và đặt lại được', [u.post(V, {'ma': 'gpt', 'khoa': ''})[0], u.post(V, {'ma': 'gpt', 'khoa': '', 'mat_khau': MK})[0], u.post(V, {'ma': 'gpt', 'khoa': KHOA_AI['gpt'], 'mat_khau': MK})[0]] == [400, 200, 200])
    W = '/dich-vu/api/dv/web/'  # địa chỉ nội bộ nên không gọi ra ngoài: qua được bước mật khẩu thì câu từ chối phải là về địa chỉ
    noi = lambda **b: u.post(W + 'noi', dict(dia_chi='https://127.0.0.1/', tai_khoan='crm-thu', khoa='abcd efgh ijkl mnop qrst uvwx', **b))  # noqa: E731
    thieu, lech, dung = noi(), noi(mat_khau='sai-roi'), noi(mat_khau=MK)
    kt('nối website: thiếu, sai mật khẩu bị chặn, đúng thì qua bước mật khẩu', [x[0] for x in (thieu, lech, dung)] == [400] * 3 and all('ật khẩu của bạn' in str(x[1]) for x in (thieu, lech)) and 'ật khẩu của bạn' not in str(dung[1]), (thieu, lech, dung))
    cu = [u.post(W + 'bo-cu', {'id': 1, **k}) for k in ({}, {'mat_khau': 'sai-roi'}, {'mat_khau': MK})]
    kt('bỏ theo dõi website cũ: đường này nhận mật khẩu do Trung tâm kiểm, chưa nối thì báo chưa nối', [x[0] for x in cu] == [400, 400, 409] and 'Chưa nối' in str(cu[2][1]), cu)
    kt('bỏ nối website: thiếu mật khẩu bị chặn, đúng thì được', [u.post(W + 'bo', {})[0], u.post(W + 'bo', {'mat_khau': MK})[0]] == [400, 200])
    kt('sửa phần không phải khóa thì không hỏi mật khẩu', u.post(V, {'ma': 'gpt', 'gia_vao': 1, 'gia_ra': 2})[0] == 200)
    nk = sql("SELECT chi_tiet FROM nhat_ky WHERE viec='Kết nối và khóa'")
    tin = sql("SELECT * FROM tb_tin WHERE duong LIKE '%khoa-ket-noi%'")
    kt('mỗi lần đổi, bỏ có một dòng nhật ký và chuông cho Chủ', len(nk) == 6 and len(tin) == 6, (nk, tin))
    het = b''
    for g, _, ds in os.walk(tam):
        for t in ds:
            if t != 'bi-mat.json':
                with open(os.path.join(g, t), 'rb') as f:
                    het += f.read()
    kt('khóa chỉ nằm trong tệp khóa của dự án, không ở nhật ký, CSDL, tệp ghi lỗi', not any(k.encode() in het for k in (KHOA_POS, *KHOA_AI.values(), MK)))
    kt('tệp khóa chỉ máy chủ đọc được', os.name == 'nt' or all(os.stat(os.path.join(g, t)).st_mode & 0o077 == 0 for g, _, ds in os.walk(dl) for t in ds if t == 'bi-mat.json'))

    u.post('/tt/api/so-loi/khoa', {'viec': 'tao', 'mat_khau': MK})
    k = json.loads(sql("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'")[0][0])
    han = lambda ngay: sql("UPDATE rieng SET gia_tri=? WHERE khoa='xem_tu_xa'", json.dumps(k | {'het': (dt.datetime.now() + dt.timedelta(days=ngay, hours=1)).isoformat(timespec='seconds')}))  # noqa: E731
    muc = lambda: next(c for c in u.get(D)[1]['cap'] if c['ma'] == 'xem_tu_xa')  # noqa: E731
    kt('khóa CRM cấp còn dài hạn', muc()['muc'] == 'tot' and 88 <= muc()['con'] <= 90, muc())
    han(5)
    kt('sắp hết hạn thì nhắc trên màn', (muc()['muc'], muc()['con']) == ('canh', 5), muc())
    ra = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', f"import sys; sys.path.insert(0,{GOC!r})\nfrom trung_tam import khoa_ket_noi as K, thong_bao as T\nds=[]\nT.bao=lambda *a, **k: ds.append(k['khoa'])\nK.nhac_het_han()\nprint(ds)"], env=mt, capture_output=True, text=True, encoding='utf-8')
    kt('chuông nhắc trước khi hết hạn, mỗi mốc một khóa chống báo lặp', ra.stdout.count('khoa-het:xem_tu_xa') == 1 and ":14'" in ra.stdout, ra.stdout + ra.stderr[-300:])
    han(-1)
    kt('quá hạn thì báo đỏ', muc()['muc'] == 'nguy', muc())

    CH = '/tt/api/cau-hinh'
    gt = lambda ma: next(c for c in u.get(CH)[1]['ds'] if c['ma'] == ma)  # noqa: E731
    cu = gt('tai_lieu')['gia_tri']
    moi = 'https://docs.google.com/document/d/' + 'a1B2' * 8
    for v in ('http://127.0.0.1:8686/', 'https://docs.google.com.xau.vn/document/d/' + 'a' * 30, moi + '@xau.vn', 'javascript:alert(1)', moi.replace('docs', 'x@docs'), ' ' * 3 + 'abc'):
        kt(f'thông số: từ chối địa chỉ lạ {v[:40]}', u.post(CH, dict(ma='tai_lieu', gia_tri=v, mat_khau=MK))[0] == 400 and gt('tai_lieu')['gia_tri'] == cu)
    kt('thông số: sai mật khẩu, yêu cầu lạ thì không đổi', all(u.post(CH, b)[0] == 400 for b in (dict(ma='tai_lieu', gia_tri=moi, mat_khau='sai'), dict(ma='la', gia_tri=moi, mat_khau=MK), dict(ma=['tai_lieu'], gia_tri=moi, mat_khau=MK), dict(ma='tai_lieu', gia_tri=5, mat_khau=MK))) and gt('tai_lieu')['gia_tri'] == cu)
    r = u.post(CH, dict(ma='tai_lieu', gia_tri=moi + '/edit?usp=sharing', mat_khau=MK))
    kt('thông số: đổi được, bỏ đuôi thừa', r[0] == 200 and gt('tai_lieu') | {'gia_tri': moi, 'da_doi': True} == gt('tai_lieu'), (r, gt('tai_lieu')))
    sql("UPDATE rieng SET gia_tri=? WHERE khoa='cau_hinh'", json.dumps({'tai_lieu': 'https://xau.vn/'}))
    kt('thông số: ô lưu bị sửa sang nơi lạ thì không dùng', gt('tai_lieu')['gia_tri'] == cu)
    kt('thông số: xóa trắng thì về giá trị sẵn có', u.post(CH, dict(ma='tai_lieu', gia_tri='', mat_khau=MK))[0] == 200 and not gt('tai_lieu')['da_doi'])

    if '--giu' in sys.argv:
        han(5)
        with open(sys.argv[sys.argv.index('--giu') + 1], 'w') as f:
            f.write(str(cong))
        time.sleep(100)
    sql("UPDATE tai_khoan SET ten_dang_nhap='chu2@vi.du.vn' WHERE ai=''")
    kq = u.get(D)[1]
    kt('Chủ khác không xem, không đổi được thông số', [u.get(CH)[0], u.post(CH, dict(ma='tai_lieu', gia_tri='', mat_khau=MK))[0]] == [403, 403])
    kt('Chủ khác không thấy khóa của người duyệt bản', kq['cap'] == [] and not {'giao-doi', 'phien-tro-ly'} & {h['ma'] for h in kq['ds']}, kq['cap'])
    sql("UPDATE tai_khoan SET vai_he_thong='lanh_dao'")
    kt('lãnh đạo, không phải Chủ, thì không xem, không đổi được', [u.get(D)[0], u.post(D, {'ma': 'pancake', 'du_an': 'ban-le', 'viec': 'bo', 'mat_khau': MK})[0]] == [403, 403])
finally:
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    else:
        p.terminate()
    p.wait()
    log.close()
vet = ''
for g, _, ds in os.walk(tam):
    for t in ds:
        if t.endswith('.log'):
            with open(os.path.join(g, t), encoding='utf-8', errors='replace') as f:
                c = f.read()
            vet += c[-1500:] if 'Traceback' in c else ''
kt('nhật ký không có lỗi lập trình', not vet, vet)
shutil.rmtree(tam, ignore_errors=True)
print(f'khoa_ket_noi_kiem.py: {so - len(sai)}/{so} đạt')
sys.stdout.flush()
os._exit(1 if sai else 0)
