"""Phòng Media nối với Trung tâm: trạm dựng đi trọn đường (lấy, báo, trả) bằng đúng chương trình cong-cu/tram_media.py, kiến thức từ Bộ não, phiếu giao việc.
Dự án thật của lõi, dữ liệu bịa. Người làm ở máy trạm là Claude giả: đọc thư mục việc rồi trả link, không gọi ra ngoài.
Chạy: python -X utf8 -B trung_tam/kiem/media_kiem.py"""
import base64
import datetime as dt
import http.client
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ns_chung as C  # noqa: E402

TRAM = os.path.join(C.GOC, 'cong-cu', 'tram_media.py')
LINK = 'https://drive.google.com/file/d/thu{}/view'
ANH = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
BAN = {'ma': 'khach-m', 'ten': 'Khách M', 'ban': '1-a', 'link': '', 'chan': '', 'quyet': [], 'vung': [{'id': 'v1', 'ten': 'Vùng một', 'mo': '', 'x': .2, 'y': .3, 'muc': [
    {'id': 'a1', 'tt': 'c', 'ten': 'Mục một', 'mo': 'Khách hay hỏi về giờ mở cửa. Ngân sách 25 triệu, gọi 0912 345 678', 'noi': [], 'link': ''}, {'id': 'b1', 'tt': 'd', 'ten': 'Mục đề xuất', 'mo': 'Chưa chốt', 'noi': [], 'link': ''}]}]}


def ng(n):
    return (dt.date.today() + dt.timedelta(days=n)).isoformat()


with C.May(8733) as m:
    kt, chu, gd, tn, a, b = m.kt, *(m.nguoi(t) for t in ('chu', 'gd', 'tn', 'a', 'b'))
    I = {t: n.get('/tt/api/toi')[1]['user']['id'] for t, n in (('chu', chu), ('gd', gd), ('tn', tn), ('a', a), ('b', b))}
    goc = {'loai': 'dich_vu', 'ma': 'khach-m', 'ten': 'Dự án Khách M', 'khach': 'Khách M', 'doi_lam': '', 'nhom': ['Video'], 'quan_ly': I['chu'], 'giai_doan': [{'ten': 'Nền tảng', 'tu': ng(-9), 'den': ng(60)}], 'hang_muc': [], 'cau_cam': [],
           'nguoi': [{'id': I['gd'], 'vai': 'pho_ql'}, {'id': I['a'], 'vai': 'nv'}, {'id': I['b'], 'vai': 'nv'}]}
    r = chu.post('/tt/api/du-an/tao', goc)
    kt('tạo dự án', r[0] == 200, r)
    P = '/khach-m/api/media/'
    N = {n['name']: n['id'] for n in chu.get('/khach-m/api/nhan_vien')[1]['ds']}
    db = lambda: sqlite3.connect(next(os.path.join(g, t) for g, _, ds in os.walk(m.tam) for t in ds if t.endswith('.db') and 'khach-m' in g), timeout=10)  # noqa: E731

    def video(ten, tien=False):
        """Một video có kịch bản đã duyệt và lệnh gửi trạm. Trả (mã video, kết quả tạo lệnh)."""
        v = chu.post(P + 'bai', {'ten': ten, 'san_pham': 'Gói thử', 'muc_tieu': 'tin_nhan', 'khach': 'Người 30 tuổi', 'noi_dau': 'Làm mãi chưa xong', 'thong_diep': 'Làm gọn trong một buổi', 'kenh': 'tiktok', 'giay': 30, 'han': ng(20), 'nguyen_lieu': []})[1]['id']
        g, sk = chu.get(P + f'bai/goi_y?id={v}')[1]['ds'], chu.get(P + 'chon')[1]['skill']
        g = next(s for s in g if not sk[s['skill_dung']]['ton_tien'])
        chu.post(P + 'bai', {'id': v, 'dang': g['dang'], 'skill': g['skill_dung']})
        chu.post(P + 'kb/tao', {'id': v, 'kieu': 'khung'})
        k = chu.get(P + f'bai?id={v}')[1]['kb'][0]
        canh = [{**c, 'loi': 'Xem thử nhé.', 'hinh': 'Quay cận', 'chu': 'Xem thử'} for c in k['canh']]
        canh[0].update(loi='Bạn làm mãi chưa xong phải không?', chu='Làm mãi chưa xong?')
        canh[-1].update(loi='Nhắn tin để được tư vấn.', chu='Nhắn tin ngay')
        chu.post(P + 'kb/luu', {'id': k['id'], 'canh': canh})
        chu.post(P + 'kb/gui', {'id': v})
        d = chu.post(P + 'kb/duyet', {'id': k['id'], 'dong_y': True})
        kt(f'{ten}: kịch bản duyệt xong', d[0] == 200, d)
        ton = next(s for s, y in sk.items() if y['ton_tien'] and 'dung' in y['viec'])
        return v, chu.post(P + 'lenh', {'id': v, 'cach': 'tram', **({'skill': ton} if tien else {})})

    # ---------- Khóa trạm ----------
    khoa = chu.post(P + 'tram/tao', {'ten': 'Máy phòng Media'})[1]['khoa']
    khoa2 = chu.post(P + 'tram/tao', {'ten': 'Máy hai'})[1]['khoa']

    def goi(viec, **than):
        c = http.client.HTTPConnection('127.0.0.1', m.cong, timeout=30)
        c.request('POST', '/tt/api/tram/' + viec, json.dumps(than), {'X-CRM': '1', 'Content-Type': 'application/json'})
        r = c.getresponse()
        kq = r.status, json.loads(r.read())
        c.close()
        return kq

    def may(*ds, khoa_=khoa, noi=None):
        mt = {**os.environ, 'CRM_TRAM_KHOA': khoa_, 'CRM_TRAM_DIA_CHI': f'http://127.0.0.1:{m.cong}', 'USERPROFILE': m.tam, 'HOME': m.tam, 'PYTHONUTF8': '1'}
        r = subprocess.run([sys.executable, '-X', 'utf8', '-B', TRAM, *map(str, ds), *(['--thu-muc', noi] if noi else [])], env=mt, capture_output=True, text=True, encoding='utf-8')
        return r.returncode, r.stdout + r.stderr

    noi = os.path.join(m.tam, 'viec-tram')
    kt('chưa có việc thì trạm nói chưa có, mã thoát 3', may('lay', noi=noi)[0] == 3)
    v, r = video('../../..\\Video: "thử" <1>')
    kt('lệnh vào hàng chờ trạm', r[0] == 200 and r[1]['tt'] == 'cho_tram', r)
    vt, rt = video('Video tốn tiền', True)
    kt('lệnh tốn tiền chờ duyệt chi', rt[1].get('tt') == 'cho_duyet_chi' and 'chu' not in rt[1], rt)

    # ---------- Claude giả làm trọn một việc ----------
    ma, chu_ = may('lay', noi=noi)
    tm = os.listdir(noi) if os.path.isdir(noi) else []
    kt('trạm nhận việc, thư mục nằm gọn trong nơi lưu', ma == 0 and len(tm) == 1 and re.fullmatch(r'\d+-[a-z0-9-]+', tm[0]) is not None, (ma, chu_, tm))
    viec = json.load(open(os.path.join(noi, tm[0], 'viec.json'), encoding='utf-8')) if tm else {}
    lenh = open(os.path.join(noi, tm[0], 'lenh.md'), encoding='utf-8').read() if tm else ''
    kt('lệnh đủ lời kịch bản, có tệp kịch bản riêng', 'Xem thử nhé' in lenh and 'Xem thử nhé' in open(os.path.join(noi, tm[0], 'kich-ban.md'), encoding='utf-8').read())
    kt('khóa không nằm trong tệp nào của việc', all(khoa not in open(os.path.join(g, t), encoding='utf-8', errors='replace').read() for g, _, ds in os.walk(noi) for t in ds))
    may('lay', noi=noi)
    kt('gọi lấy lần nữa khi chưa trả thì vẫn đúng việc đó', os.listdir(noi) == tm)
    kt('trạm thứ hai không thấy việc đã có người lấy, cũng không thấy lệnh chưa duyệt chi', goi('lay', khoa=khoa2) == (200, {'trong': True}))
    kt('trạm khác không báo, không trả hộ được', goi('bao', khoa=khoa2, ma=viec['ma'], phan_tram=5)[0] == 404 and goi('tra', khoa=khoa2, ma=viec['ma'], link=LINK.format(9))[0] == 404)
    kt('báo tiến độ hiện trên bảng', may('bao', viec['ma'], 40, 'đang dựng cảnh 3')[0] == 0 and chu.get(P + f'bai?id={v}')[1]['lenh'][0]['phan_tram'] == 40)
    bia = os.path.join(m.tam, 'bia.png')
    with open(bia, 'wb') as f:
        f.write(ANH)
    kt('tệp không phải ảnh thì trạm không gửi', may('tra', viec['ma'], '--anh-bia', TRAM)[0] == 1)
    kt('link độc bị chặn ở máy chủ', goi('tra', khoa=khoa, ma=viec['ma'], link='javascript:alert(1)')[0] == 400)
    r = may('tra', viec['ma'], '--link', LINK.format(1), '--anh-bia', bia, '--ghi-chu', 'Bản đầu')
    x = chu.get(P + f'bai?id={v}')[1]
    kt('trả kết quả thành phiên bản 1, sang Duyệt video', r[0] == 0 and 'phiên bản 1' in r[1] and x['bai']['buoc'] == 4 and len(x['kq']) == 1 and x['kq'][0]['bia'], (r, x['kq']))
    goi('tra', khoa=khoa, ma=viec['ma'], link=LINK.format(1))
    kt('gửi lại vẫn một phiên bản', len(chu.get(P + f'bai?id={v}')[1]['kq']) == 1)
    kt('trả rồi thì không báo tiến độ nữa', goi('bao', khoa=khoa, ma=viec['ma'], phan_tram=50)[0] == 409)

    # ---------- Duyệt chi, hai trạm lấy cùng lúc ----------
    kt('duyệt chi xong lệnh mới vào hàng chờ', chu.post(P + 'lenh/duyet_chi', {'id': rt[1]['id'], 'dong_y': True, 'tran_chi': '200000'})[0] == 200)
    kq = []
    ls = [threading.Thread(target=lambda k=k: kq.append(goi('lay', khoa=k))) for k in (khoa, khoa2)]
    [t.start() for t in ls]
    [t.join() for t in ls]
    co = [k for k in kq if k[0] == 200 and k[1].get('ma')]
    kt('hai trạm gọi cùng lúc, chỉ một trạm được việc, kèm trần chi', len(kq) == 2 and len(co) == 1 and co[0][1]['tran_chi'] == 200000, str(kq)[:300])
    d = db()
    giu = d.execute("SELECT tram_id FROM md_lenh WHERE tt='dang_lam' AND cach='tram'").fetchone()[0]
    d.execute("UPDATE md_lenh SET bao_luc='2026-01-01T00:00:00' WHERE tt='dang_lam' AND cach='tram'")
    d.commit()
    kia = khoa2 if f'_{giu}_' in khoa else khoa
    r = goi('lay', khoa=kia)
    kt('quá 6 giờ không báo thì trạm khác lấy được', r[1].get('ma') == rt[1]['id'], str(r)[:200])
    kt('trạm cũ báo muộn thì được nói rõ', goi('bao', khoa=khoa if kia == khoa2 else khoa2, ma=rt[1]['id'], phan_tram=9)[0] == 404)
    chu.post(P + 'lenh/huy', {'id': rt[1]['id']})
    kt('hủy trên CRM thì trạm được bảo dừng', goi('bao', khoa=kia, ma=rt[1]['id'], phan_tram=9)[0] == 409)

    # ---------- Kiến thức từ Bộ não ----------
    mt = {**os.environ, 'HP_DU_LIEU': m.tam, 'HP_DU_AN': os.path.join(m.tam, 'du_an'), 'PYTHONUTF8': '1'}
    tep = os.path.join(m.tam, 'goi.json')
    with open(tep, 'w', encoding='utf-8') as f:
        json.dump({'ban': [BAN]}, f)
    subprocess.run([sys.executable, '-X', 'utf8', '-B', '-m', 'trung_tam.bo_nao', 'nap', tep], cwd=C.GOC, env=mt, check=True, capture_output=True)
    B = f'/tt/api/media/bo-nao?ma=khach-m&bai={v}'
    r = chu.get(B)
    muc = [k for g in r[1].get('vung', []) for k in g['muc']]
    kt('chỉ đưa ra mục đã chốt', r[0] == 200 and [k['id'] for k in muc] == ['a1'], r)
    kt('số tiền, số máy đã che', '25 triệu' not in str(muc) and '0912' not in str(muc))
    gui = lambda n, ds, bai=v: n.post('/tt/api/media/bo-nao', {'ma': 'khach-m', 'bai': bai, 'muc': ds})[0]  # noqa: E731
    kt('nhân viên không xem, không đưa được', a.get(B)[0] == 403 and gui(a, ['a1']) == 403)
    kt('mục đề xuất, mục bịa không đưa được', gui(chu, ['b1']) == 409 and gui(chu, ['zz']) == 409 and gui(chu, 'a1') == 400)
    kt('video bịa bị chặn', gui(chu, ['a1'], 99999) == 404)
    kt('Giám đốc chưa có quyền duyệt video ở dự án thì không đưa được', gui(gd, ['a1']) == 403)
    kt('đưa mục vào video', gui(chu, ['a1']) == 200 and [k['ten'] for k in chu.get(P + f'bai?id={v}')[1]['ngu_canh']] == ['Mục một'])
    kt('mở lại thấy mục đã chọn', [k['chon'] for g in chu.get(B)[1]['vung'] for k in g['muc']] == [True])
    kt('kiến thức nằm trong lệnh gửi Claude', 'Mục một' in chu.get(P + f'kb/lenh?id={v}')[1]['chu'])
    kt('bỏ hết được', gui(chu, []) == 200 and not chu.get(P + f'bai?id={v}')[1]['ngu_canh'])

    # ---------- Phiếu giao việc ----------
    v3 = chu.post(P + 'bai', {'ten': 'Loạt thử', 'san_pham': 'Gói thử', 'muc_tieu': 'tin_nhan', 'khach': 'Người 30 tuổi', 'noi_dau': 'Làm mãi chưa xong', 'thong_diep': 'Làm gọn', 'kenh': 'tiktok', 'giay': 30, 'nguyen_lieu': []})[1]['id']
    chu.post(P + 'bai', {'id': v3, 'dang': chu.get(P + f'bai/goi_y?id={v3}')[1]['ds'][0]['dang']})
    r = chu.post(P + 'loat', {'id': v3, 'so_ban': 5, 'nhip': 3, 'han': ng(40), 'nguoi': {'viet': N['Người a'], 'dung': N['Người b']}})
    kt('lập loạt', r[0] == 200, r)
    F = {'ma': 'khach-m', 'bai': v3, 'loat': True}
    kt('người không có quyền Media không tạo được phiếu', a.post('/tt/api/media/phieu', F)[0] == 403)
    r = chu.post('/tt/api/media/phieu', F)
    ds = [i for c in a.get('/tt/api/viec')[1].values() if isinstance(c, list) for i in c if isinstance(i, dict)] or a.get('/tt/api/viec')[1]
    kt('cả loạt chỉ ra một phiếu cho mỗi người mỗi loại việc', r[0] == 200 and r[1] == {'so': 2, 'bo_qua': []}, r)
    kt('phiếu tới đúng người, ghi đủ video', '5 video, Loạt thử' in str(ds), str(ds)[:400])
    kt('bấm lại không tạo trùng', chu.post('/tt/api/media/phieu', F)[1]['so'] == 0)
    kt('bước đã có phiếu hiện trên kế hoạch', sum(bool(k['phieu']) for k in chu.get(P + f'bai?id={v3}')[1]['ke']) == 2)
    chu.post(P + 'ke/giao', {'id': v3, 'thu_tu': 0, 'nguoi_id': N['Người b']})
    kt('đổi người thì bước đó cần phiếu mới', chu.post('/tt/api/media/phieu', F)[1]['so'] == 1)

    # ---------- Khóa sai, thu hồi, gọi dồn (để cuối vì khóa sai nhiều thì máy này bị chặn) ----------
    chu.post(P + 'tram/thu_hoi', {'id': int(re.search(r'_(\d+)_', khoa2)[1])})
    sai = [goi('lay', khoa=k) for k in (khoa2, khoa[:-1] + ('0' if khoa[-1] != '0' else '1'), khoa.replace('khach-m', 'khong-co'), 'x', None, ['a'])]
    kt('khóa thu hồi, sai, dự án lạ đều trả cùng một câu', len({json.dumps(s) for s in sai}) == 1 and sai[0][0] == 403, sai)
    kt('trạm báo lỗi dễ hiểu khi khóa đã thu hồi', may('lay', khoa_=khoa2, noi=noi)[0] == 1)
    for _ in range(4):
        goi('lay', khoa='sai')
    kt('sai nhiều lần thì chặn cả máy đó, kể cả khóa đúng', goi('lay', khoa=khoa)[0] == 429)
    kt('gói trả kết quả quá lớn bị chặn', goi('tra', khoa=khoa, anh_bia=base64.b64encode(b'x' * 900_000).decode())[0] == 413)
    kt('nhật ký máy chủ không có khóa', khoa.encode() not in open(os.path.join(m.tam, 'ra.log'), 'rb').read())
