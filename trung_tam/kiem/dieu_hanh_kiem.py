"""Kiểm màn Điều hành (dieu_hanh.py, dieu_hanh_chon.py): số ở đây bằng số ở màn gốc, hỏng một nguồn thì chỉ nguồn đó Chưa có số, thứ tự việc, quyền, không lộ tên khách.
Chạy: python3 -X utf8 -B trung_tam/kiem/dieu_hanh_kiem.py. Kho tạm, giờ giả, dự án là hàm giả trả số dựng sẵn; phần quyền mở máy chủ thật. Không gọi ra ngoài, không gọi AI."""
import datetime as dt
import json
import logging
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAM = tempfile.mkdtemp(prefix='dieu-hanh-')
os.environ.update(HP_DU_LIEU=TAM, HP_DU_AN=os.path.join(TAM, 'du_an'))
DU_AN = {'mot': (1, 'Dự án Một'), 'hai': (2, 'Dự án Hai'), 'ba': (3, 'Dự án Ba')}
os.makedirs(os.path.join(TAM, 'trung-tam'))
for _ma, (_, _ten) in DU_AN.items():
    os.makedirs(os.path.join(TAM, 'du_an', _ma))
    with open(os.path.join(TAM, 'du_an', _ma, 'du_an.json'), 'w', encoding='utf-8') as f:
        json.dump({'ma': _ma, 'ten': _ten}, f)
sys.path[:0] = [GOC, os.path.join(GOC, 'trung_tam', 'kiem')]
from trung_tam import nen  # noqa: E402

GIO = ['2026-12-16T11:00:00']
nen.bay_gio, nen.hom_nay = lambda: GIO[0], lambda: GIO[0][:10]  # đặt trước khi các tệp khác chép tên hàm
from ns_chung import May, Nguoi  # noqa: E402
from trung_tam import bao_cao_sang as BS, dieu_hanh as D, dieu_hanh_chon as L, du_an, goi_thue, gom, khoa_ket_noi as KN, kiem_so as K, kiem_so_phep as P, ns_nen, nv_ai_khoa as AI, so_loi, so_yeu_cau as S, toan_canh as tc, van_hanh as V, yc_duyet as Y  # noqa: E402

so, sai, TR, LO = 0, [], 1_000_000, ('Nguyễn Khách Thật', '0912345678', 'sk-khoa-that')


def kt(ten, dung, ct=''):
    global so
    so += 1
    if not dung:
        sai.append(ten)
        print('  HỎNG ', ten, str(ct)[:700])


def ng(n):
    return (dt.date.fromisoformat(GIO[0][:10]) + dt.timedelta(n)).isoformat()


# ---------- Dự án giả ----------
SO_DA, TAT, PHEP = {}, set(), {}


def goi(ma, method, duong, body=None, cho=10):
    if nen.db().in_transaction:
        raise AssertionError('đang giữ khóa ghi mà hỏi dự án')
    if ma in TAT:
        raise nen.Loi('Dự án đang tắt', 503)
    if duong.startswith('/noi-bo/so-ngay'):
        tu, den = duong.split('tu=')[1].split('&den=')
        return {'ngay': {n: dict(o) for n, o in SO_DA.get(ma, {}).items() if tu <= n <= den}, 'nay': {}}
    if duong.startswith('/noi-bo/kiem-so'):
        return PHEP.get(ma) or {'luc': GIO[0], 'dang': False, 'ds': []}
    raise nen.Loi('Dự án chưa có phần này', 404)


def phep(ma, muc, tt, so_=None, tien=None, nhom='tien'):
    return {'ma': ma, 'ten': f'Phép {ma}', 'nhom': nhom, 'muc': muc, 'tt': tt, 'so': so_, 'tien': tien, 'loi': '', 'vi_sao': LO[0], 'cach_sua': LO[1]}


def X(u=None, **q):
    return nen.Ctx(u or CHU, {}, q, b'', '')


moi, xem = D._kho.clear, lambda u=None: D.xem(X(u))


CHU = {'id': 1, 'ten': 'Chủ', 'ten_dang_nhap': sorted(S.NGUOI_XEM)[0], 'vai_he_thong': 'chu'}


def dat_muc(**m):
    nen.db().execute("INSERT OR REPLACE INTO rieng VALUES('toan_canh',?)", (json.dumps({k: tc.DAT0 | {'muc_tieu': v} for k, v in m.items()}),))


def gom_het():
    for ma in DU_AN:
        if ma not in TAT:
            gom._lay(ma, ng(-44))


def _khong():
    (t := threading.Thread(target=lambda: None)).start()
    return t


def loi_moi(ma, muc, van):
    c = so_loi.mo()
    try:
        so_loi.ghi(c, ma, {'van': van, 'nguon': 'may', 'muc': muc, 'loai': 'KeyError', 'noi': van, 'loi': f'{LO[0]} {LO[1]} {LO[2]}', 'dau': []})
    finally:
        c.close()


def so_sanh():
    """Từng số trên màn bằng đúng số của màn gốc, đọc ngay lúc này."""
    moi()
    d = xem()
    p, tq = d['phan'], gom.tong_quan(X(tu=ng(0)[:8] + '01', den=ng(0)), cho=0)
    ids = {r['ma']: r['id'] for r in du_an.danh_sach()}
    t = tc._thang(X(), [r | {'id': ids[r['ma']]} for r in tq['ds']], lambda ma: tc.DAT0 | tc._dat().get(ma, {}))
    kt('bán, dự báo, mục tiêu tháng bằng Tổng quan', p['thang']['thang'] == t and t['du_bao'], (p['thang'], t))
    kt('cộng từng ngày bằng số đã bán của dự án đang bật', sum(n['so'] for n in p['thang']['ngay']) == t['da_bat'], p['thang']['ngay'])
    kt('từng dự án bằng Tổng quan', {r['ma']: (r['da'], r['du_bao'], r['muc_tieu']) for r in d['du_an']} == {r['ma']: (r['da'], r['du_bao'], r['muc_tieu']) for r in t['theo']}, d['du_an'])
    dem = Y.danh_sach('moi', 1, 10)['dem']
    kt('chờ duyệt, chờ đội nhận bằng Duyệt việc', (p['duyet']['moi'], p['duyet']['hang']) == (dem['moi'], dem['hang']) and dem['moi'] == 2, (p['duyet'], dem))
    v = V.tong(0)['so']
    kt('việc đội bằng Vận hành', (p['doi']['dang'], p['doi']['cho_len'], p['doi']['giao'], p['doi']['chua_doc']) == (v['tt:dang'], v['tt:cho_len'], v['giao'], v['nhan:thieu']), p['doi'])
    k = K.tom_tat(X())
    lech = [i for i in k['ds'] if i['tt'] == 'co']
    kt('số đang lệch bằng màn Số liệu', (p['so_lieu']['lech'], p['so_lieu']['dong']) == (len(lech), sum(i['so'] or 0 for i in lech)) and len(lech) >= 2, (p['so_lieu'], len(lech)))
    kt('từng dự án lệch bao nhiêu cộng lại bằng tổng', sum(r['lech'] for r in p['so_lieu']['theo'].values()) == p['so_lieu']['lech'])
    s = so_loi.xem(X())
    kt('lỗi bằng Sổ lỗi, cả tổng lẫn từng dự án', (p['loi']['mo'], p['loi']['phan_mem']) == (s['dem']['mo'], s['dem']['phan_mem']) and p['loi']['mo'] == 3 and {r['ma']: r['loi'] for r in d['du_an']} == {m: s['hinh']['theo_da'].get(m, 0) for m in DU_AN}, p['loi'])
    n = KN.xem(X())
    kt('khóa cần làm bằng Kết nối và khóa', p['khoa']['lam'] == sum(i['nhom'] == 'lam' for h in n['ds'] for i in h['ds']) + sum(i['nhom'] == 'lam' for i in n['cap']), p['khoa'])
    a = AI.tinh_trang()
    kt('tiền AI bằng Phòng Công nghệ', all(p['ai_doi'][i] == a[i] for i in ('tran', 'dung', 'co')), p['ai_doi'])
    return d


def chay():
    # Kho trống: chưa gom, chưa kiểm, chưa có gì
    d = xem()
    kt('kho trống vẫn mở, không kết luận', d['ket_luan']['tt'] == 'thieu' and d['phan']['thang']['ngay'] == [], d['ket_luan'])
    kt('kho trống thì dự án chưa có số là None, không phải 0', len(d['du_an']) == 3 and all(r['du_bao'] is None and r['gan'] is None for r in d['du_an']), d['du_an'])
    kt('kho trống thì việc đầu là lấy số', d['uu_tien']['ds'][0]['ten'].startswith('Gom lại số'), d['uu_tien'])

    for ma, tien_ in (('mot', 10 * TR), ('hai', 6 * TR), ('ba', 4 * TR)):
        SO_DA[ma] = {ng(-i): {'khach_moi': 3, 'don_moi': 4, 'doanh_so': tien_, 'don_hoan': 0, 'lien_he': 5} for i in range(45)}
    gom_het()
    PHEP.update(mot={'luc': GIO[0], 'dang': False, 'ds': [phep('chua_thu', 'nguy', 'co', 14, 8 * TR), phep('khop', 'canh', 'dat', 0, 0)]}, hai={'luc': GIO[0], 'dang': False, 'ds': [phep('ton_am', 'canh', 'co', 3, 0, 'kho')]})
    K._kho.clear()
    K.tom_tat(X())
    for _ in range(100):
        if not K.tom_tat(X())['dang']:
            break
        time.sleep(.1)
    for i in (1, 2):
        nen.db().execute('INSERT INTO yc_muc(khoa,nguon,hoi,tt,luc,uu) VALUES(?,?,?,?,?,?)', (f'dh-{i}', 'tay', f'{LO[0]} {LO[1]}', 'moi', GIO[0], i))
    loi_moi('mot', 'loi', 'v1')
    loi_moi('mot', 'loi', 'v2')
    loi_moi('hai', 'canh', 'v3')

    dat_muc(mot=350 * TR, hai=150 * TR, ba=100 * TR)  # nhịp 31 ngày: 310, 186, 124 triệu
    d = so_sanh()
    kl = d['ket_luan']
    kt('vượt: đúng số tiền, đúng dự án kéo lên', kl['tt'] == 'vuot' and kl['lech'] == d['phan']['thang']['thang']['du_bao'] - 600 * TR and 'Dự án Hai kéo lên' in kl['cau'], kl)
    dat_muc(mot=400 * TR, hai=150 * TR, ba=130 * TR)
    moi()
    d = xem()
    kl = d['ket_luan']
    kt('hụt: nêu dự án kéo xuống nhiều nhất', kl['tt'] == 'hut' and 'Dự án Một kéo xuống' in kl['cau'] and 'Dự án Hai vượt' in kl['phu'], kl)
    bac = [v['bac'] for v in d['uu_tien']['ds']]
    kt('số hỏng trước, rồi lỗi chặn người dùng, rồi tiền', bac == sorted(bac) and set(bac) == {0, 1, 2, 3}, d['uu_tien'])
    kt('việc nào cũng có lý do, nguồn, nút', all(v['vi_sao'] and v['nguon'] and v['duong'] and v['nut'] for v in d['uu_tien']['ds']))
    kt('việc số liệu giữ đúng số tiền của phép kiểm', d['uu_tien']['ds'][0]['tien'] == 8 * TR and d['uu_tien']['ds'][0]['duong'] == '#kiem-so?da=mot&tt=lech', d['uu_tien']['ds'][0])
    kt('không lộ câu yêu cầu, nội dung lỗi, tên khách, số điện thoại, khóa', not [t for t in LO if t in json.dumps(d, ensure_ascii=False)])
    thang = {'theo': [{'ma': m, 'du_bao': 1, 'muc_tieu': 1 + t, 'tat': False} for m, t in (('a', 2 * TR), ('b', 90 * TR), ('c', 9 * TR))]}
    p = {k: {} for k in D.NGUON} | {'thang': {'thang': thang, 'du_an': [{'ma': m, 'ten': m, 'tre': False} for m in 'abc']}}
    kt('cùng nhóm tiền thì nhiều tiền đứng trước', [v['da'] for v in L.uu_tien(p, 15)['ds']] == ['b', 'c', 'a'], L.uu_tien(p, 15))
    nhieu = {'thang': {'theo': [{'ma': str(i), 'du_bao': 1, 'muc_tieu': 1 + 9 * TR, 'tat': False} for i in range(8)]}, 'du_an': [{'ma': str(i), 'ten': 'x', 'tre': False} for i in range(8)]}
    kt('chỉ hiện tối đa năm việc, vẫn nói tổng', [(len(u['ds']), u['tong']) for u in [L.uu_tien(p | {'thang': nhieu}, 15)]] == [(5, 8)])
    p['sang'] = {'viec': [{'da': 'b', 'ten_da': 'b', 'loai': 'doanh_so', 'cau': 'Chưa đạt', 'tien': 5 * TR, 'chu': 'x', 'duong': '#a', 'nut': 'Mở', 'chua_chot': ''}]}
    kt('Báo cáo sáng đã nói dự án đó thì không nêu hai lần', sorted(v['da'] for v in L.uu_tien(p, 15)['ds']) == ['a', 'b', 'c'] and next(v['tien'] for v in L.uu_tien(p, 15)['ds'] if v['da'] == 'b') == 5 * TR)

    dat_muc(mot=400 * TR, hai=150 * TR)
    moi()
    kl = xem()['ket_luan']
    kt('thiếu mục tiêu một dự án thì không nói vượt hay hụt', kl['tt'] == 'thieu' and 'Dự án Ba chưa đặt mục tiêu' in kl['cau'] and kl['lech'] is None, kl)
    dat_muc(mot=400 * TR, hai=150 * TR, ba=130 * TR)
    moi()
    kl = L.ket_luan(D.lay(X())[0]['thang'], 1)
    kt('tháng mới qua một ngày thì chưa kết luận', kl['tt'] == 'som' and 'còn sớm' in kl['cau'], kl)

    # Ví dụ trong phiếu: một dự án chưa gom từ 08:00
    TAT.add('hai')
    nen.db().execute("UPDATE so_nay SET luc=? WHERE du_an_id=2", (ng(0) + 'T08:00:00',))
    moi()
    d = xem()
    kt('thiếu dự án nào thì nói tên dự án đó', d['ket_luan']['tt'] == 'thieu' and 'thiếu Dự án Hai' in d['ket_luan']['cau'] and '08:00' in d['ket_luan']['phu'], d['ket_luan'])
    kt('việc đầu tiên là gom lại dự án đó', d['uu_tien']['ds'][0]['da'] == 'hai' and d['uu_tien']['ds'][0]['ten'] == 'Gom lại số của Dự án Hai', d['uu_tien']['ds'][0])
    r = next(r for r in d['du_an'] if r['ma'] == 'hai')
    kt('dòng dự án ghi số lúc 08:00', r['luc'].endswith('T08:00:00') and r['tre'], r)
    nen.db().execute('UPDATE du_an SET bat=0 WHERE id=2')
    moi()
    d = xem()
    r = d['du_an'][-1]
    kt('dự án đã tắt: đứng cuối, ghi rõ, không tính thiếu, không giục gom', r['ma'] == 'hai' and r['tat'] and not r['tre'] and d['ket_luan']['tt'] != 'thieu' and all(v['da'] != 'hai' for v in d['uu_tien']['ds']), (r, d['ket_luan']))
    nen.db().execute('UPDATE du_an SET bat=1 WHERE id=2')
    TAT.clear()
    gom_het()

    # Từng nguồn hỏng, chậm
    cu = dict(D.NGUON)
    logging.disable(logging.CRITICAL)
    for ma in cu:
        def hong(x):
            raise ValueError(LO[2])
        D.NGUON[ma] = (hong, *cu[ma][1:])
        moi()
        d = xem()
        kt(f'hỏng nguồn {ma}: chỉ phần đó chưa có số', d['phan'][ma]['tt'] == 'loi' and d['phan'][ma]['ly'] and [k for k, v in d['phan'].items() if v['tt'] != 'ok' and k not in (ma, 'sang')] == [] and LO[2] not in json.dumps(d), {k: v['tt'] for k, v in d['phan'].items()})
        kt(f'hỏng nguồn {ma}: không có số 0 thay cho không biết', set(d['phan'][ma]) == {'tt', 'ly', 'luc'}, d['phan'][ma])
        if ma == 'loi':
            kt('Sổ lỗi hỏng thì cột lỗi của dự án là None', all(r['loi'] is None for r in d['du_an']))
        D.NGUON[ma] = cu[ma]
    logging.disable(logging.NOTSET)
    D.CHO, cho_cu, tha = .3, D.CHO, threading.Event()
    D.NGUON['khoa'] = (lambda x: tha.wait(10) and cu['khoa'][0](x), *cu['khoa'][1:])
    moi()
    t0 = time.monotonic()
    d = xem()
    kt('nguồn chậm: màn vẫn trả lời ngay, báo đang lấy tiếp', time.monotonic() - t0 < 4 and d['phan']['khoa']['tt'] == 'cho' and 'khoa' in d['dang'] and d['phan']['duyet']['tt'] == 'ok', (time.monotonic() - t0, d['phan']['khoa']))
    tha.set()
    for _ in range(50):
        d = xem()
        if d['phan']['khoa']['tt'] == 'ok':
            break
        time.sleep(.1)
    kt('nguồn chậm trả lời xong thì có số', d['phan']['khoa']['tt'] == 'ok')
    D.CHO = cho_cu
    D.NGUON['khoa'] = cu['khoa']
    with D._khoa:
        D._kho[1, 'khoa'] = (time.monotonic() - 60, D._kho[1, 'khoa'][1] | {'lam': 77, 'luc': '2026-12-16T10:00:00'})
    d = xem()
    kt('số lấy gần đây được đưa ra kèm giờ lấy, rồi tính lại ở nền', d['phan']['khoa']['lam'] == 77 and d['phan']['khoa']['luc'] == '2026-12-16T10:00:00' and 'khoa' in d['dang'], d['phan']['khoa'])
    for _ in range(50):
        if xem()['phan']['khoa']['lam'] != 77:
            break
        time.sleep(.1)
    kt('tính lại xong thì thay số cũ', xem()['phan']['khoa']['lam'] != 77)

    # Mở màn này không được tính là đã mở Báo cáo sáng
    hom = ns_nen.gio().date().isoformat()
    nen.db().execute('INSERT OR REPLACE INTO bao_sang(ngay,tai_khoan_id,viec,thieu,luc) VALUES(?,?,?,?,?)', (hom, 1, json.dumps([{'da': 'ba', 'ten_da': 'Dự án Ba', 'loai': 'treo:cho', 'cau': 'Đơn để lâu', 'tien': 7 * TR, 'chu': 'đang treo', 'duong': '#a', 'nut': 'Mở', 'chua_chot': '', 'can': ''}]), '[]', GIO[0]))
    moi()
    d = D.lay(X())[0]
    kt('đọc được việc của Báo cáo sáng, giữ đúng số tiền', d['sang']['tt'] == 'ok' and d['sang']['viec'][0]['tien'] == 7 * TR, d['sang'])
    kt('không ghi là đã mở Báo cáo sáng', not BS._dong(1, hom)['mo_luc'], dict(BS._dong(1, hom)))

    # Quyền
    moi()
    la = CHU | {'id': 2, 'ten_dang_nhap': 'chu-khac'}
    d = xem(la)
    kt('Chủ không giao việc cho đội: phần của đội ghi rõ không được xem, phần còn lại đủ', {k for k, v in d['phan'].items() if v['tt'] == 'khong'} == {'duyet', 'doi', 'ai_doi'} and d['phan']['thang']['tt'] == 'ok' and 'moi' not in d['phan']['duyet'], d['phan'])
    goi_thue.LA_KHACH, kh = True, goi_thue.LA_KHACH
    try:
        D.xem(X())
        kt('bản khách thuê bị từ chối', False)
    except nen.Loi as e:
        kt('bản khách thuê bị từ chối', 'Không tìm thấy' in str(e), e)
    finally:
        goi_thue.LA_KHACH = kh
    kt('khách thuê bị chặn cả màn lẫn đường gọi', 'dieu-hanh' in goi_thue.CAM_MAN and '/tt/api/dieu-hanh' in goi_thue.CAM_API)


try:
    nen.khoi_tao()
    ns_nen.khoi_tao()
    for m in (Y, BS, so_loi, KN, K, AI):
        getattr(m, 'khoi_tao', lambda: None)()
    du_an.goi, K.CHO_DA = goi, 1
    for m in [m for m in P.SO if not m.startswith('khop_')]:  # phép nhân sự, quyền có bài riêng
        P.SO.pop(m)
    du_an._khai.update({ma: {'ma': ma, 'ten': ten} for ma, (_, ten) in DU_AN.items()})
    gom.lay = lambda ma, tu=None: _khong()  # số chỉ đổi khi bài gọi gom_het
except Exception:  # noqa: BLE001
    traceback.print_exc()
    sai.append('dựng kho')


if not sai:
    try:
        nen.db().execute('INSERT INTO tai_khoan(id,ten,ten_dang_nhap,vai_he_thong,tao) VALUES(1,?,?,?,?)', ('Chủ', CHU['ten_dang_nhap'], 'chu', 'x'))
        for ma, (i, ten) in DU_AN.items():
            nen.db().execute('INSERT OR REPLACE INTO du_an(id,ma,ten,bat) VALUES(?,?,?,1)', (i, ma, ten))
        nen.db().execute("INSERT INTO yc_muc(id,khoa,nguon,hoi,tt,luc) VALUES(900000,'moc','tay','mốc','loai','2026-01-01')")
        chay()
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        sai.append('bài dừng giữa chừng')
nen.nha()
shutil.rmtree(TAM, ignore_errors=True)
os.environ.pop('HP_DU_LIEU'), os.environ.pop('HP_DU_AN')

with May(0) as m:
    A = '/tt/api/dieu-hanh'
    kq = {t: m.nguoi(t).get(A)[0] for t in ('a', 'tn', 'hr', 'gd', 'chu')}
    m.kt('chỉ Chủ hệ thống xem được', kq == {'a': 403, 'tn': 403, 'hr': 403, 'gd': 403, 'chu': 200}, kq)
    m.kt('chưa đăng nhập thì không xem được', Nguoi(m.cong).get(A)[0] == 401)
    quyen = {t: 'dieu-hanh' in m.nguoi(t).get('/tt/api/toi')[1]['user']['quyen'] for t in ('a', 'gd', 'chu')}
    m.kt('menu chỉ hiện với Chủ hệ thống', quyen == {'a': False, 'gd': False, 'chu': True}, quyen)
    m.sai += sai
    m.so += so
