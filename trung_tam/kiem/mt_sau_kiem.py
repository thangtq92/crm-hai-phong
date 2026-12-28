"""Kiểm phần sâu của Mục tiêu: cây cha con, tính ngược, mốc, đề xuất, phiếu rà, giấu số ở mọi đường, sửa chồng, mục tiêu cũ sau nâng cấp.
Giờ giả đặt ở năm 2031 để ngày trong quý không đổi theo ngày chạy bài. Dữ liệu bịa. Chạy: python -X utf8 -B trung_tam/kiem/mt_sau_kiem.py"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

os.environ['HP_TB_NHIP'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_du_an import May360, goi, ky, ng  # noqa: E402

T, MT = '/tt/api/', '/tt/api/muc-tieu'
Q1, Q2, NAM = '2031-1', '2031-2', '2031-0'


# Chạy đúng mã màn bằng Node, thứ không cần thì là vật rỗng; lấy ra nội dung hộp vừa mở
WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web')
HOP = r"""
const fs = require('fs'), vm = require('vm'), [, , LOI, BANG, GIAO] = process.argv;
const rong = () => new Proxy(function () { }, { get: (o, k) => k === Symbol.toPrimitive ? () => '' : k === 'then' ? undefined : k === Symbol.iterator ? function* () { } : k in o && k !== 'name' && k !== 'length' ? o[k] : (o[k] = rong()), apply: () => rong(), set: (o, k, v) => (o[k] = v, true) });
const K = (id, quy, mt_id) => ({ id, ten: 'Video', quy, mt_id, mt_ten: 'Ra nhiều video' });
const chay = async (tep, kq, lam) => {
  let than = ''; const bam = {}, nen = { api: { get: async d => d.endsWith('/giao') ? { nay: '2031-02-12', nguoi: [{ id: 1, ten: 'Người a', uu: {} }], kq } : { cot: [], tong: 0 } }, App: new Proxy({ me: { id: 1 }, viecChung: async () => { }, modal: o => { than = String(o.than); return rong(); } }, { get: (o, k) => k in o ? o[k] : rong() }) };
  nen.MT = new Proxy({ V: { U: '/viec', TT: [], the: () => '', gan() { }, hanGon: () => '' }, chuQuy: q => 'Quý ' + q.slice(5) + '/' + q.slice(0, 4) }, { get: (o, k) => k in o ? o[k] : rong() });
  Object.assign(nen, { on: (el, ev, s, f) => { bam[ev + s] = f; }, ve() { }, $: () => rong(), $$: () => [], o: (t, v) => v, chon: (ten, ds) => nen.html`${ds.map(i => nen.html`<option value="${i[0]}">${i[1]}</option>`)}`, congNgay: d => d, thu2: d => d, soDong: () => 20, console, URLSearchParams });
  for (const k of ['icon', 'fmt', 'oNgay', 'phanTrang', 'trong', 'Tam', 'dem', 'document', 'location', 'window', 'setTimeout']) nen[k] = rong();
  const c = vm.createContext(nen), loi = fs.readFileSync(LOI, 'utf8'); vm.runInContext(['class An ', 'const esc ', 'const _v ', 'const html '].map(d => loi.split('\n').find(x => x.startsWith(d))).join('\n') + ';globalThis.html = html', c);
  vm.runInContext(fs.readFileSync(tep, 'utf8'), c); try { await lam(nen.MT, bam); } catch (e) { if (!than) throw e; } return than;
};
(async () => { const mo = async (MT, bam) => { await MT.veBang(rong(), {}); bam['click[data-loc]'](); };
  console.log(JSON.stringify({ nam: await chay(GIAO, [K(5, '2031-1', 2)], MT => MT.giao({ kq_id: 9, kq_ten: 'Video cả năm' })), rong: await chay(GIAO, [], MT => MT.giao({ kq_id: 9, kq_ten: 'Video cả năm' })), quy: await chay(GIAO, [K(5, '2031-1', 2)], MT => MT.giao({ kq_id: 5, kq_ten: 'Video' })), loc: await chay(BANG, [K(5, '2031-1', 2), K(8, '2031-2', 3)], mo), mot: await chay(BANG, [K(5, '2031-1', 2)], mo) }));
})().catch(e => { console.error(e); process.exit(1); });
"""


def doc_web(d):
    return open(os.path.join(WEB, d), encoding='utf-8').read()


def gan(a, b, lech=.02):
    return a is not None and abs(a - b) <= max(abs(b) * lech, .11)


with May360(0) as m:
    kt = m.kt
    m.gio('2031-02-12T09:00:00')  # thứ Tư; quý 1 có 90 ngày, đã qua 42 ngày
    so = ky(don=90, tien=90_000_000, hoan=6, huy=4, tien_cu=36_000_000, don_cu=30, don_dem=90, viec_han=40, dung_hen=30, ads={'chi': 18_000_000, 'dt': 1, 'don': 1, 'tin': 500})
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'Người a', tien=30_000_000, don=25), ng(2, 'Người b', tien=10_000_000, don=8)], nay=so, khach={'da_mua': 200, 'mua_lai': 50, 'tong': 300, 'ngu': 1, 'chua_giao': 0}))
    chu, hr, gd, tn, a, b, c, la = (m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'))
    I = {t: u.get(T + 'toi')[1]['user']['id'] for t, u in dict(chu=chu, hr=hr, gd=gd, tn=tn, a=a, b=b, c=c, la=la).items()}
    D = dict(m.crm('SELECT ma,id FROM du_an'))
    m.crm('DELETE FROM thanh_vien')
    for ai, ma, noi in ((('gd'), 'hai', None), ('tn', 'mot', None), ('a', 'mot', 1), ('b', 'mot', 2)):  # gd KHÔNG thuộc dự án mot
        m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id) VALUES(?,?,?)', I[ai], D[ma], noi)
    # Lúc máy vừa mở, luồng nền lấy số của từng dự án rồi ghi đè so_ngay, so_nay. Chờ đủ cả bốn dự án mới chèn số mẫu, không thì số mẫu bị xóa mất
    for _ in range(200):
        if m.crm('SELECT COUNT(*) FROM so_nay WHERE toan_bo IS NOT NULL')[0][0] >= len(D):
            break
        time.sleep(.1)
    kt('các dự án đã được lấy số lần đầu', m.crm('SELECT COUNT(*) FROM so_nay WHERE toan_bo IS NOT NULL')[0][0] >= len(D), D)
    # 10 triệu, 10 đơn, 4 khách mỗi ngày, từ giữa năm trước tới hết hôm qua
    m.crm("""WITH RECURSIVE n(i) AS (SELECT 0 UNION ALL SELECT i+1 FROM n WHERE i<?) INSERT OR REPLACE INTO so_ngay(du_an_id,ngay,khoa,gia_tri,luc)
        SELECT d.id,date('2030-07-01','+'||i||' day'),k.a,k.b,'x' FROM n,(SELECT 'doanh_so' a,10000000 b UNION SELECT 'don_moi',10 UNION SELECT 'khach_moi',4) k,du_an d WHERE d.ma IN('mot','hai')""", (dt.date(2031, 2, 11) - dt.date(2030, 7, 1)).days)
    ban_dau = m.crm("SELECT du_an_id,khoa FROM so_nay")
    for i, k in ban_dau:
        if 'khach_moi' not in k:
            m.crm('UPDATE so_nay SET khoa=? WHERE du_an_id=?', json.dumps({**json.loads(k), 'khach_moi': 1}) if k.startswith('{') else json.dumps(json.loads(k) + ['khach_moi']), i)
    phong = {p['ten']: p['id'] for p in chu.get(f'{MT}/dat')[1]['phong']}

    def kq(ten='Doanh số', nguon='doanh_so', ma='mot', dich=900, ai='a', dau=0, dv='triệu', **k):
        return {'ten': ten, 'dau': dau, 'dich': dich, 'dv': dv, 'ai': I[ai], 'nguon': nguon, 'ma': ma if nguon else ''} | k

    HOAN = kq('Tỷ lệ hoàn', 'hoan', dich=12, dau=12, dv='%', giu=1)

    def mt(ten='Bán 900 triệu', ai='tn', k=None, quy=Q1, **o):
        return {'quy': quy, 'ten': ten, 'ai': I[ai], 'kq': k or [kq(), HOAN]} | o

    def cay(u, quy=Q1):
        return u.get(f'{MT}/cay?quy={quy}')[1]

    def tim(u, id_, quy=Q1):
        return next((i for i in cay(u, quy)['ds'] if i['id'] == id_), None)

    # ---------- Đơn vị, tiến độ cộng dồn ----------
    s, r = chu.post(MT, mt(k=[kq(dich=840_000_000), HOAN]))
    kt('gõ đủ đồng vào ô triệu bị chặn, câu báo nói số đúng', s == 400 and '840 triệu' in r['loi'], r)
    s, r = chu.post(MT, mt(cap='da', ma='mot', k=[kq(dau=284.77), HOAN]))
    kt('đặt được mục tiêu dự án', s == 200 and len(r['kq']) == 2, r)
    goc = r['id']
    k0 = tim(chu, goc)['kq'][0]
    kt('cộng dồn tính từ 0, không trừ số quý trước', k0['nay'] == 420 and k0['p'] == 47, k0)
    kt('nhịp theo ngày của kỳ', k0['nhip'] == 47 and k0['muc'] == 'kip', k0)
    kt('giới hạn: còn trong mức là 100, không cộng vào phần trăm mục tiêu', tim(chu, goc)['kq'][1]['p'] == 100 and tim(chu, goc)['p'] == 47, tim(chu, goc))
    d = chu.get(f'{MT}/mot?id={goc}')[1]
    bao = d['kq'][0]['bao']
    kt('mỗi ngày còn cần bao nhiêu', bao['con'] == 48 and gan(bao['can'], 480 / 48) and bao['moi'] == 10, bao)
    kt('ước tính cuối kỳ theo nhịp 28 ngày', bao['du'] == 900 and bao['du_p'] == 100, bao)
    kt('đường thực tế và kế hoạch', d['kq'][0]['duong']['ke'][-1] == 900 and max(i for i in d['kq'][0]['duong']['that'] if i is not None) == 420, d['kq'][0]['duong'])
    kt('dải tháng cộng đúng đích', sum(i['dich'] for i in d['kq'][0]['dai']) == 900 and [i['tt'] for i in d['kq'][0]['dai']] == ['qua', 'nay', 'sau'], d['kq'][0]['dai'])
    # ---------- Mốc ----------
    lech = kq(moc={'2031-01': 100, '2031-02': 100, '2031-03': 100})
    kt('mốc không cộng ra đích thì bị chặn', chu.post(MT, mt(cap='da', ma='mot', k=[lech, HOAN]))[0] == 400)
    ban = tim(chu, goc)['ban']
    s, r = chu.post(MT, mt(id=goc, ban=ban, cap='da', ma='mot', k=[kq(id=k0['id'], moc={'2031-01': 200, '2031-02': 300, '2031-03': 400}), HOAN]))
    kt('đặt mốc riêng từng tháng thì nhịp đổi theo mốc', s == 200 and tim(chu, goc)['kq'][0]['nhip'] == round((200 + 300 * 11 / 28) / 9), tim(chu, goc)['kq'][0])
    # ---------- Sửa chồng, bấm hai lần ----------
    s, r = chu.post(MT, mt('Tên của người thứ hai', id=goc, ban=ban, cap='da', ma='mot'))
    kt('hai người cùng sửa: người sau được báo, không ghi đè', s == 409 and tim(chu, goc)['ten'] == 'Bán 900 triệu', r)
    dau_lan = {'X-Lan': 'lanKiem1234567890'}
    hai = [chu.goi('POST', MT, mt('Bấm hai lần', cap='da', ma='hai', k=[kq(ma='hai')]) | {'kq': [kq(ma='hai'), HOAN | {'ma': 'hai'}]}, dau_lan) for _ in range(2)]
    kt('bấm hai lần chỉ có một mục tiêu', hai[0][0] == 200 and sum(i['ten'] == 'Bấm hai lần' for i in cay(chu)['ds']) == 1, hai)
    m2 = hai[0][1]['id']
    # ---------- Cây ----------
    s, r = chu.post(MT, mt('Cả năm 4 tỷ', 'chu', [kq('Doanh số năm', dich=4000, ai='chu'), kq('Khách mới', 'khach_moi', dich=1500, dv='khách', ai='chu')], NAM, cap='da', ma='mot'))
    nam = r['id']
    kt('mục tiêu năm', s == 200 and tim(chu, nam)['quy'] == NAM, r)
    con = [{'ten': 'Phần của a', 'ai': I['a'], 'cap': 'ng', 'kq': [kq('Doanh số của a', dich=400, rieng=True)]}, {'ten': 'Phần của b', 'ai': I['b'], 'cap': 'ng', 'kq': [kq('Doanh số của b', dich=350, ai='b', rieng=True)]}]
    ban = tim(chu, goc)['ban']
    s, r = chu.post(MT, mt(id=goc, ban=ban, cap='da', ma='mot', cha_id=nam, k=[kq(id=k0['id']), HOAN], con=con))
    kt('chia cho người ngay lúc đặt', s == 200 and len(r['con']) == 2, r)
    ca, cb = r['con']
    x = tim(chu, goc)
    kt('tổng con so cha: còn thiếu 150', x['cha_id'] == nam and x['kq'][0]['chia'] == [{'cap': 'ng', 'ten': 'từng người', 'dv': 'triệu', 'so': 2, 'an': False, 'dich': 900.0, 'tong': 750.0, 'thieu': 150.0}], x['kq'][0]['chia'])
    kt('thiếu phần chia thì nằm trong danh sách cần xử lý', any(i['khoa'] == 'con_thieu' and i['mt'] == goc for i in cay(chu)['can']), cay(chu)['can'])
    kt('phần của riêng một người lấy đúng số người đó', tim(chu, ca)['kq'][0]['nay'] == 30 and tim(chu, cb)['kq'][0]['nay'] == 10, tim(chu, ca))
    vong = [chu.post(MT, mt('Cả năm 4 tỷ', 'chu', [kq('Doanh số năm', dich=4000, ai='chu'), HOAN], NAM, id=nam, cap='da', ma='mot', cha_id=i))[0] for i in (nam, goc)]
    kt('vòng cha con bị chặn', vong == [400, 400], vong)
    kt('mục tiêu dự án không góp ngược vào mục tiêu cá nhân', chu.post(MT, mt(id=goc, cap='da', ma='mot', cha_id=ca, k=[kq(id=k0['id']), HOAN]))[0] == 400)
    kt('tối đa 3 mục tiêu một người một quý', [chu.post(MT, mt(f'Thêm {i}', 'a', [kq()], cap='ng', cha_id=goc))[0] for i in range(3)] == [200, 200, 400])
    # ---------- Ai thấy gì ----------
    kt('người khác không thấy mục tiêu cá nhân', tim(b, ca) is None and tim(c, ca) is None and b.get(f'{MT}/mot?id={ca}')[0] == 404 and tim(tn, ca) is not None and tim(a, ca)['cua'] == 'toi')
    x = tim(gd, goc)
    kt('Giám đốc ngoài dự án: thấy mục tiêu, không thấy số', x and x['kq'][0]['an'] and x['kq'][0]['nay'] is None and x['kq'][0]['dich'] is None, x)
    kt('cũng không lộ qua tổng phần chia', x['kq'][0]['chia'][0]['an'] and x['kq'][0]['chia'][0]['tong'] is None and x['kq'][0]['chia'][0]['dich'] is None, x['kq'][0]['chia'])
    kt('không lộ qua chi tiết, dự báo, đường', gd.get(f'{MT}/mot?id={goc}')[1]['kq'] == [] and all(not i['bao'] for i in gd.get(f'{MT}/theo-sat?quy={Q1}')[1]['ds'] if i['id'] == goc))
    kt('không lộ qua cảnh báo', not any(i['mt'] == goc and i['khoa'] != 'cham' for i in cay(gd)['can']), cay(gd)['can'])
    kt('không lộ qua mắt xích, tính ngược, bộ chỉ số', [gd.get(f'{MT}/mat-xich?id={k0["id"]}')[0], gd.post(f'{MT}/tinh', {'ma': 'mot', 'quy': Q1, 'dich': 900})[0], gd.get(f'{MT}/bo-so?ma=mot')[0]] == [403, 400, 400])
    kt('không lộ qua dữ liệu để đặt', all(k['dich'] is None for i in gd.get(f'{MT}/dat?quy={Q1}')[1]['cha'] if i['id'] in (goc, nam) for k in i['kq']) and all(d['ma'] != 'mot' for d in gd.get(f'{MT}/dat')[1]['du_an']))
    kt('không lộ qua kiểm logic', not any(k['khoa'] in ('de', 'kho') for k in gd.post(f'{MT}/kiem', mt(cap='da', ma='mot', k=[kq(dich=5), HOAN]))[1]['ds']))
    # ---------- Kiểm logic ----------
    def soi(u=chu, **o):
        return {i['khoa'] for i in u.post(f'{MT}/kiem', mt(**o))[1]['ds']}
    kt('bắt tên và số không khớp', 'ten_so' in soi(ten='Đạt doanh số 800tr') and 'ten_so' not in soi(ten='Đạt doanh số 900tr'))
    kt('bắt hai kết quả trùng chỉ số', 'trung' in soi(k=[kq(dich=840), kq(dich=900)]) and 'trung' not in soi())
    kt('bắt thiếu việc dẫn dắt, thiếu giới hạn chất lượng', {'thieu_dan', 'thieu_giu'} <= soi(k=[kq(), kq('Doanh số khách cũ', 'tien_cu')]) and not {'thieu_dan', 'thieu_giu'} & soi(k=[kq(), kq('Khách mới', 'khach_moi', dich=400, dv='khách'), HOAN]))
    kt('đích thấp hơn nhịp đang chạy', 'de' in soi(k=[kq(dich=850), HOAN]) and 'de' not in soi(k=[kq(dich=950), HOAN]))
    kt('đích vượt xa quý tốt nhất', 'kho' in soi(k=[kq(dich=1500), HOAN], quy=Q2) and 'kho' not in soi(k=[kq(dich=1300), HOAN], quy=Q2))
    kt('một người đứng tên quá nhiều', any(i['khoa'] == 'nguoi' for i in chu.post(f'{MT}/kiem', mt(ai='a', k=[kq(), HOAN, kq('Đơn', 'don'), kq('Khách', 'khach_moi')]))[1]['ds']))
    # ---------- Tính ngược, đối chiếu tay ----------
    r = chu.post(f'{MT}/tinh', {'ma': 'mot', 'quy': Q2, 'dich': 400})[1]
    kt('mức thật 90 ngày', r['that']['ty_cu'] == 40 and r['that']['gia_moi'] == 900_000 and r['that']['gia_cu'] == 1_200_000 and r['that']['hoan'] == 10 and gan(r['that']['chot'], 60 / .9 / 360 * 100) and r['that']['cp_khach'] == 50_000, r['that'])
    kt('400 triệu cần 134 đơn khách cũ, 267 đơn khách mới', r['buoc']['don_cu'] == 134 and r['buoc']['don_moi'] == 267 and r['buoc']['don'] == 400, r['buoc'])
    kt('cần khoảng 1.600 khách mới, 80 triệu quảng cáo', gan(r['buoc']['khach'], 1600) and gan(r['buoc']['chi'], 80) and not r['thieu'], r['buoc'])
    r2 = chu.post(f'{MT}/tinh', {'ma': 'mot', 'quy': Q2, 'dich': 400, 'thu': {'chot': 37}})[1]
    kt('thử chốt gấp đôi thì cần nửa số khách', gan(r2['buoc']['khach'], r['buoc']['khach'] / 2) and r2['that'] == r['that'], r2['buoc'])
    r3 = chu.post(f'{MT}/tinh', {'ma': 'mot', 'quy': Q1, 'dich': 900})[1]
    kt('quý đang chạy chỉ tính phần còn thiếu', r3['da'] == 420 and r3['con'] == 48 and gan(r3['buoc']['ngay']['tien'], 10), r3)
    m.ghi_so('ba', goi([], nay=ky(don=5, tien=1_000_000, tien_cu=None)))
    r4 = chu.post(f'{MT}/tinh', {'ma': 'ba', 'quy': Q2, 'dich': 400})[1]
    kt('thiếu số thì nói thiếu, không đoán', {'ty_cu', 'chot', 'cp_khach'} <= set(r4['thieu']) and r4['buoc']['khach'] is None and r4['buoc']['chi'] is None, r4)
    kt('mức thử sai kiểu bị từ chối', [chu.post(f'{MT}/tinh', {'ma': 'mot', 'quy': Q2, 'dich': 400, 'thu': t})[0] for t in ({'chot': 'x'}, {'chot': 101}, {'la': 1}, [1], {'gia_moi': -1})] == [400] * 5)
    r = chu.get(f'{MT}/mat-xich?id={k0["id"]}')
    kt('mắt xích xếp chỗ hụt nhất lên đầu', r[0] == 200 and [i['lech'] for i in r[1]['ds']] == sorted(i['lech'] for i in r[1]['ds']) and {'khach_ngay', 'chot', 'hoan'} <= {i['khoa'] for i in r[1]['ds']}, r)
    r = chu.get(f'{MT}/bo-so?ma=mot')[1]
    kt('suy bộ chỉ số từ số thật, nói vì sao', r['bo']['kieu'] == 'mua_lai' and '40%' in r['bo']['vi'] and not r['bo']['tay'], r['bo'])
    kt('chọn lại bộ chỉ số', chu.post(f'{MT}/bo-so', {'ma': 'mot', 'kieu': 'quang_cao', 'kq': [{'nguon': 'doanh_so', 'giu': 0}, {'nguon': 'hoan', 'giu': 1}]})[1]['bo']['tay'] and chu.get(f'{MT}/bo-so?ma=mot')[1]['bo']['kieu'] == 'quang_cao' and tn.post(f'{MT}/bo-so', {'ma': 'mot', 'kieu': ''})[0] == 403)
    # ---------- Đề xuất ----------
    dx = lambda **o: mt('Phòng Sale chăm khách cũ', 'tn', [kq('Doanh số khách cũ', 'tien_cu', dich=200, ai='tn')], cap='ph', phong_id=phong['Sale'], cha_id=goc) | o  # noqa: E731
    kt('nhân viên, người ngoài không đề xuất được', [u.post(f'{MT}/de-xuat', dx())[0] for u in (a, c, la)] == [403] * 3)
    kt('trưởng phòng không đặt thẳng, không đề xuất cho phòng khác hay cả công ty', [tn.post(MT, dx())[0], tn.post(f'{MT}/de-xuat', dx(phong_id=phong['Marketing']))[0], tn.post(f'{MT}/de-xuat', mt())[0], tn.post(f'{MT}/de-xuat', dx(cap='ng', ai=I['c']))[0]] == [403] * 4)
    s, r = tn.post(f'{MT}/de-xuat', dx())
    e = r['id']
    kt('đề xuất chưa có hiệu lực', s == 200 and tim(chu, e) is None and [i['id'] for i in cay(chu)['cho']] == [e] and cay(chu)['cho'][0]['duyet'], r)
    kt('người ngoài không thấy đề xuất', cay(a)['cho'] == [] and cay(c)['cho'] == [] and not cay(tn)['cho'][0]['duyet'])
    kt('đề xuất giấu số với người duyệt ngoài dự án, và họ không duyệt được', cay(gd)['cho'][0]['kq'][0]['dich'] is None and gd.post(f'{MT}/duyet', {'id': e, 'dong_y': True})[0] == 403)
    kt('trưởng phòng không tự duyệt', tn.post(f'{MT}/duyet', {'id': e, 'dong_y': True})[0] == 403)
    kt('trả lại phải có lý do', chu.post(f'{MT}/duyet', {'id': e, 'dong_y': False})[0] == 400 and chu.post(f'{MT}/duyet', {'id': e, 'dong_y': False, 'ly_do': 'Đích còn thấp'})[0] == 200 and cay(tn)['cho'][0]['tra'] == 'Đích còn thấp')
    kt('sửa rồi gửi lại, duyệt thì có hiệu lực', tn.post(f'{MT}/de-xuat', dx(id=e, ban=cay(tn)['cho'][0]['ban']))[0] == 200 and chu.post(f'{MT}/duyet', {'id': e, 'dong_y': True})[0] == 200 and tim(tn, e)['cha_id'] == goc and cay(tn)['cho'] == [])
    kt('duyệt hai lần thì lần sau báo đã xử lý', chu.post(f'{MT}/duyet', {'id': e, 'dong_y': True})[0] == 404)
    m.crm("UPDATE tai_khoan SET vai_he_thong='lanh_dao' WHERE id=?", I['tn'])
    m.crm('INSERT INTO muc_tieu(id,quy,ten,ai,bo,tao,tao_boi,cap,phong_id) VALUES(900,?,?,?,2,?,?,?,?)', Q1, 'Tự đề xuất', I['tn'], '2031-01-01', I['tn'], 'ph', phong['Sale'])
    kt('lên chức rồi cũng không tự duyệt đề xuất cũ của mình', m.nguoi('tn').post(f'{MT}/duyet', {'id': 900, 'dong_y': True})[0] == 403)
    m.crm("UPDATE tai_khoan SET vai_he_thong='thanh_vien' WHERE id=?", I['tn'])
    tn = m.nguoi('tn')
    kt('rút đề xuất: chỉ người gửi', a.post(f'{MT}/rut', {'id': 900})[0] == 403 and tn.post(f'{MT}/rut', {'id': 900})[0] == 200 and tn.post(f'{MT}/rut', {'id': goc})[0] == 404)
    # ---------- Phiếu rà ----------
    def tin(u, loai):
        return [i for i in u.get(T + 'tb?loc=chua&moi=100')[1]['ds'] if i['loai'] == loai]
    r = tn.get(f'{MT}/ra')[1]
    kt('phiếu rà có đúng mục tiêu mình giữ', {i['id'] for i in r['ds'] if i['can']} == {goc, e, m2} and not r['qua'], r)
    p = lambda i, t=3, **o: {'ds': [{'id': i, 'tin': t, 'vuong': '', 'toi': 'Gọi lại khách cũ'} | o]}  # noqa: E731
    kt('vàng, đỏ phải ghi vướng gì', tn.post(f'{MT}/ra', p(goc, 2))[0] == 400 and tn.post(f'{MT}/ra', p(goc, 5))[0] == 400 and tn.post(f'{MT}/ra', p(goc, toi=''))[0] == 400)
    kt('không rà thay mục tiêu của người khác', c.post(f'{MT}/ra', p(goc))[0] == 403 and tn.post(f'{MT}/ra', p(nam))[0] == 403)
    kt('rà xong thì người xem thấy', tn.post(f'{MT}/ra', p(goc, 1, vuong='Thiếu hàng 390 triệu'))[0] == 200 and tim(chu, goc)['ra'][-1] == 1 and not tim(chu, goc)['chua_ra'] and tim(chu, e)['chua_ra'])
    v = [i for i in gd.get(f'{MT}/mot?id={goc}')[1]['ra']]
    kt('lời trong phiếu có thể nhắc số nên giấu với người ngoài dự án', v and v[0]['an'] and v[0]['vuong'] == '' and chu.get(f'{MT}/mot?id={goc}')[1]['ra'][0]['vuong'] == 'Thiếu hàng 390 triệu', v)
    kt('báo đỏ thì quản lý trực tiếp biết, không kèm lời nếu ngoài dự án', any('báo đỏ' in i['tieu'] for i in tin(gd, 'mt_tin')) and not any('390' in json.dumps(i, ensure_ascii=False) for i in tin(gd, 'mt_tin')), tin(gd, 'mt_tin'))
    kt('chưa tới hạn thì chưa nhắc', not tin(tn, 'mt_ra'))
    m.gio('2031-02-14T13:00:00')
    import time
    for _ in range(80):
        if tin(tn, 'mt_ra'):
            break
        time.sleep(.25)
    kt('quá hạn rà: một tin gộp cho mỗi người', len(tin(tn, 'mt_ra')) == 1 and '2 mục tiêu' in tin(tn, 'mt_ra')[0]['tieu'], tin(tn, 'mt_ra'))
    tn.post(f'{MT}/ra', {'ds': p(e)['ds'] + p(m2)['ds']})
    kt('rà đủ thì chuông tự hết', not tin(tn, 'mt_ra'))
    # ---------- Góc nhìn ----------
    r = a.get(f'{MT}/cua-toi')[1]
    kt('mục tiêu của tôi: có đường lên tới mục tiêu năm', any(i['id'] == ca and [d['id'] for d in i['duong']] == [goc, nam] for i in r['ds']) and all(i['kq'] for i in r['ds']), r['ds'])
    kt('vai của người xem', [cay(u)['vai'] for u in (chu, gd, tn, a)] == ['het', 'het', 'phong', 'toi'])
    # ---------- Mục tiêu cũ còn nguyên, sửa đơn vị một chạm ----------
    m.crm('INSERT INTO muc_tieu(id,quy,ten,ai,tao,tao_boi) VALUES(950,?,?,?,?,?)', '2031-3', 'Đạt doanh số 800tr', I['gd'], '2030-12-27 09:00:00', I['chu'])
    for i, dich in ((950, 840_000_000), (951, 900_000_000)):
        m.crm("INSERT INTO ket_qua(id,muc_tieu_id,ten,dau,dich,dv,ai,nguon,ma) VALUES(?,950,'Doanh số',284770000,?,'triệu',?,'doanh_so','mot')", i, dich, I['tn'])
    x = tim(chu, 950, '2031-3')
    kt('mục tiêu kiểu cũ vẫn mở được, thành mục tiêu công ty', x and x['cap'] == 'cty' and x['cha_id'] is None and len(x['kq']) == 2, x)
    can = {i['khoa'] for i in cay(chu, '2031-3')['can'] if i['mt'] == 950}
    kt('bắt đủ ba lỗi của mục tiêu cũ', {'don_vi', 'ten_so', 'trung'} <= can, can)
    kt('người ngoài dự án không thấy số trong cảnh báo, không sửa được', not any(i['mt'] == 950 and '840' in json.dumps(i) for i in cay(b, '2031-3')['can']) and b.post(f'{MT}/sua-don-vi', {'id': 950})[0] == 403)
    kt('chỉ sửa khi người dùng bấm, một chạm là đúng', x['kq'][0]['dich'] == 840_000_000 and chu.post(f'{MT}/sua-don-vi', {'id': 950})[1] == {'dau': 284.77, 'dich': 840.0} and tim(chu, 950, '2031-3')['kq'][0]['dich'] == 840 and chu.post(f'{MT}/sua-don-vi', {'id': 950})[0] == 409)
    # ---------- Bỏ ----------
    kt('bỏ mục tiêu: con chuyển lên góp vào mục tiêu ông', chu.post(f'{MT}/bo', {'id': goc})[0] == 200 and tim(chu, goc) is None and tim(chu, ca)['cha_id'] == nam and a.post(f'{MT}/bo', {'id': ca})[0] == 403)
    # ---------- Sai kiểu không ra 500 ----------
    xau = ([], {'a': [1]}, 'x', 1.5, 10 ** 30)
    ma_loi = [(d, v, k) for d in ('', '/de-xuat', '/kiem', '/tinh', '/duyet', '/rut', '/bo', '/bo-so', '/ra', '/sua-don-vi') for k in ('id', 'quy', 'kq', 'con', 'ds', 'ma', 'dich', 'cha_id', 'phong_id', 'cap', 'thu', 'kieu', 'ai', 'ban') for v in xau
              if chu.post(MT + d, mt(cap='ph', phong_id=phong['Sale']) | {'ma': 'mot', 'dich': 5, 'id': 987654} | {k: v})[0] >= 500]
    kt('gửi sai kiểu không ra lỗi máy chủ (POST)', not ma_loi, ma_loi[:4])
    kq_xau = [(k, v) for k in ('ten', 'dau', 'dich', 'dv', 'ai', 'nguon', 'ma', 'giu', 'rieng', 'moc', 'gop', 'id') for v in xau for d in ('', '/kiem') if chu.post(MT + d, mt('Sai kiểu', cap='ph', phong_id=phong['Vận hành'], k=[kq() | {k: v}]))[0] >= 500]
    kt('gửi kết quả sai kiểu không ra lỗi máy chủ', not kq_xau, kq_xau[:4])
    get_xau = [d for d in ('/cay?quy=', '/dat?quy=', '/mot?id=', '/mat-xich?id=', '/bo-so?ma=', '/theo-sat?quy=', '/so?nguon=') for v in ('x', '-1', '%27', '9' * 30, '2031-9') if chu.get(MT + d + v)[0] >= 500]
    kt('đường xem gửi sai kiểu không ra lỗi máy chủ', not get_xau, get_xau)
    # ---------- Hộp Giao việc, Bộ lọc, tên dài ----------
    r = subprocess.run(['node', '-', os.path.join(WEB, '../../loi/web/js/core.js'), os.path.join(WEB, 'js/viec-bang.js'), os.path.join(WEB, 'js/viec-giao.js')], input=HOP, capture_output=True, text=True, encoding='utf-8', timeout=60)
    hop = json.loads(r.stdout) if r.returncode == 0 else dict.fromkeys(('nam', 'rong', 'quy', 'loc', 'mot'), r.stderr[-300:])
    kt('giao việc từ mục tiêu cả năm: hộp giữ đúng kết quả đó', all('<option value="9" selected>Video cả năm</option>' in hop[k] for k in ('nam', 'rong')), hop['nam'][:200])
    kt('giao việc từ mục tiêu quý: chọn đúng một dòng, không lặp', hop['quy'].count('value="5"') == 1 and re.search('value="5" selected', hop['quy']), hop['quy'][:200])
    goi_giao = [x for d in ('mt-cay', 'mt-chi-tiet') for x in re.findall(r'MT\.giao\(\{ kq_id:[^}]*', doc_web(f'js/{d}.js'))]
    kt('nút Giao việc ở màn Mục tiêu gửi kèm tên kết quả', len(goi_giao) == 2 and all('kq_ten:' in x for x in goi_giao), goi_giao)
    kt('hai quý có mục tiêu trùng tên: bộ lọc đủ cả hai, ghi rõ quý', all(f'<option value="{i}">Quý {q}/2031: Ra nhiều video</option>' in hop['loc'] for i, q in ((2, 1), (3, 2))), hop['loc'][:300])
    kt('chỉ một quý thì bộ lọc giữ tên gọn', '<option value="2">Ra nhiều video</option>' in hop['mot'], hop['mot'][:300])
    kt('tên dài viết liền ở cột Mục tiêu của tôi được ngắt dòng', re.search(r'\.mt-hai aside \{[^}]*overflow-wrap: anywhere', doc_web('css/muc-tieu.css')))
