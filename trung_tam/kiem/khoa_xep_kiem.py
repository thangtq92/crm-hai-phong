"""Kiểm cách xếp khóa vào bốn nhóm ở màn Kết nối và khóa (khoa_xep.py): luật từng nhóm, mốc 14 và 30 ngày, không bịa hạn, người không được xem thì không thấy. Dữ liệu đều dựng.
Chạy: python -X utf8 -B trung_tam/kiem/khoa_xep_kiem.py"""
import datetime as dt
import json
import os
import shutil
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC, May  # noqa: E402

D, NAY = '/tt/api/khoa-ket-noi', '2027-01-02T10:00:00'
NHOM = {'lam', 'chay', 'bo', 'trong'}


def luc(ngay=0, gio=0, goc=NAY):
    return (dt.datetime.fromisoformat(goc) + dt.timedelta(days=ngay, hours=gio)).isoformat(timespec='seconds')


def thu_luat(kt, X):
    """Luật xếp, không cần máy chủ."""
    def ra(ma='pancake', **v):
        return X.goi_ra(ma, dict(noi=True, muc='tot', chu='', ct='', luc=luc(0, -1), duong='', dat=True, co=True) | v)

    def vao(**v):
        return X.goi_vao('yc_tu_xa', dict(tao=luc(-60), het=luc(30), dung=luc(-1), noi=[], vuong=None) | v, NAY)

    def may(kq='tot', ngay=0, **v):
        return dict(kq=kq, luc=luc(ngay, -1), la=False) | v

    k = ra()
    kt('đang bật, chạy được: Đang chạy, có lần chạy', (k['nhom'], k['tt'], k['chay']) == ('chay', 'Đang chạy', luc(0, -1)), k)
    k = ra(luc='')
    kt('không rõ lần chạy thì không nói là đang chạy, để rỗng', (k['nhom'], k['tt'], k['chay']) == ('chay', 'Đang bật', ''), k)
    kt('khóa gọi ra ngoài không có ngày hạn nào', all(x['han'] is None for x in (ra(), ra(muc='nguy'), ra(noi=False), ra(co=False, noi=False))))
    k = ra(noi=False, muc='tat')
    kt('có khóa mà chưa bật: Có thể bỏ, có lý do, không mất gì', k['nhom'] == 'bo' and 'chưa bật' in k['ly_do'] and k['mat'] == X.KHONG_MAT and k['nut'] == 'bo', k)
    k = ra(noi=False, co=False, muc='tat')
    kt('chưa có khóa: Chưa nối, nút dán khóa', (k['nhom'], k['nut']) == ('trong', 'luu'), k)
    kt('kết nối không đổi được ở màn này thì dẫn tới chỗ cài', ra('sheet', dat=False, noi=False, co=False)['nut'] == 'mo' and ra('drive', dat=False, muc='nguy')['nut'] == 'mo')
    k = ra(muc='nguy', chu='Đã dừng', ct='Bên kia không nhận khóa này')
    kt('bên kia không nhận khóa: phải đổi khóa', (k['nhom'], k['nut']) == ('lam', 'luu') and k['can_lam'], k)
    kt('dừng vì lý do khác thì thử trước, lượt hỏng cũng vậy', [(ra(muc=m, chu='x', ct='Hết tiền')['nhom'], ra(muc=m, chu='x', ct='Hết tiền')['nut']) for m in ('nguy', 'canh')] == [('lam', 'thu')] * 2)
    k = ra('chat', dat=False, luc='', gui=True, chi_gui=True)
    kt('Page tắt lấy tin mà vẫn trả lời khách: Đang chạy, nói rõ, không khuyên bỏ', (k['nhom'], k['ly_do']) == ('chay', 'Đã tắt lấy tin, vẫn dùng để trả lời khách') and 'trả lời khách' in k['mat'] and 'không về CRM' not in k['mat'], k)
    k = ra('chat', dat=False, gui=True, chi_gui=False)
    kt('Page đang lấy tin và cho trả lời: bỏ thì mất cả hai', k['nhom'] == 'chay' and 'không về CRM' in k['mat'] and 'trả lời khách' in k['mat'], k)
    k = ra('chat', dat=False, noi=False, muc='tat', gui=False, chi_gui=False)
    kt('tắt cả lấy tin và trả lời: mới là Có thể bỏ', (k['nhom'], k['mat']) == ('bo', X.KHONG_MAT) and 'trả lời khách' in k['ly_do'], k)
    TC = 'Không nhận khóa, hoặc khóa thiếu quyền'
    for ma in ('claude', 'gpt', 'gemini'):
        k = [ra(ma, muc=m, chu='x', ct=TC, duong='/a/#tro-ly-cm?tab=cong') for m in ('canh', 'nguy')]
        kt(f'{ma}: khóa bị từ chối 401, 403 thì nút chính là Đổi khóa', [(x['nhom'], x['nut']) for x in k] == [('lam', 'luu')] * 2 and all('tự thử lại' not in x['can_lam'] for x in k), k)
        k = ra(ma, muc='canh', chu='x', ct='Không kết nối được', duong='/a/#tro-ly-cm?tab=cong')
        kt(f'{ma}: lượt hỏng vì lý do khác thì bấm Thử, không nói CRM tự thử lại', k['nut'] == 'thu' and 'tự thử lại' not in k['can_lam'], k)
    k = ra('website', dat=False, muc='nguy', chu='x', ct=TC)
    kt('website bị từ chối khóa: mở chỗ cài để dán khóa mới, không nói tự thử lại', k['nut'] == 'mo' and 'khóa mới' in k['can_lam'], k)
    kt('kết nối có vòng tự lấy thì vẫn nói đang tự thử lại', all('tự thử lại' in ra(m, muc='canh', chu='x', ct='Máy chủ bận')['can_lam'] for m in ('pancake', 'facebook')))
    kt('AI trò chuyện: có khóa chưa bật thì bỏ được, hết mức tiền thì cần làm mà không đòi đổi khóa', ra('ai-noi', dat=False, muc='tat')['nhom'] == 'bo' and ra('ai-noi', dat=False, muc='tot')['nhom'] == 'chay'
       and (lambda k: k['nhom'] == 'lam' and k['nut'] == 'mo' and 'nâng mức tiền' in k['can_lam'])(ra('ai-noi', dat=False, muc='canh', chu='Hết mức tiền tháng này')))
    kt('lịch giao đội không lấy giờ nối làm giờ chạy', ra('giao-doi', dat=False)['chay'] == '')

    kt('còn 14 ngày: Cần làm ngay, còn 15 ngày: Đang chạy', [(vao(het=luc(n, 1))['nhom'], vao(het=luc(n, 1))['han']['con']) for n in (14, 15)] == [('lam', 14), ('chay', 15)])
    k = vao(het=luc(9, 1))
    kt('nói còn mấy ngày và phải làm gì', k['can_lam'].startswith('Còn 9 ngày. Tạo khóa mới') and k['han'] == {'ngay': luc(9)[:10], 'con': 9}, k)
    k = vao(het=luc(-2))
    kt('hết hạn mà còn người dùng: Cần làm ngay', k['nhom'] == 'lam' and k['tt'] == 'Đã hết hạn', k)
    k = vao(het=luc(-2), dung=luc(-31), tao=luc(-92))
    kt('hết hạn, 30 ngày không ai dùng: Có thể bỏ', k['nhom'] == 'bo' and 'hết hạn' in k['ly_do'] and k['nut'] == 'bo', k)
    kt('còn hạn: gọi 29 ngày trước là đang chạy, 31 ngày là có thể bỏ', [vao(dung=luc(n))['nhom'] for n in (-29, -31)] == ['chay', 'bo'])
    kt('không ai dùng mà sắp hết hạn: bỏ, không bắt làm mới', vao(dung=luc(-31), het=luc(5))['nhom'] == 'bo')
    kt('chưa ai gọi: tạo 29 ngày thì giữ, 31 ngày thì có thể bỏ', [(vao(dung='', tao=luc(n))['nhom'], vao(dung='', tao=luc(n))['tt']) for n in (-29, -31)] == [('chay', 'Còn hạn, chưa ai gọi'), ('bo', 'Không ai dùng')])
    v = may('cu')
    k = vao(vuong=v, noi=[v], dung=luc(-31))
    kt('máy vừa bị từ chối: Cần làm ngay, nút xem cách sửa', (k['nhom'], k['nut']) == ('lam', 'sua'), k)
    kt('hết hạn mà máy cầm khóa đó vẫn gọi: không xếp vào bỏ', vao(het=luc(-2), dung=luc(-31), noi=[may('het')])['nhom'] == 'lam')
    kt('máy lạ gọi bừa không làm khóa bỏ không thành đang dùng', vao(dung=luc(-31), noi=[may('la', la=True)])['nhom'] == 'bo')
    kt('chưa có khóa', (vao(het='', tao='', dung='')['nhom'], vao(het='', tao='', dung='')['han']) == ('trong', None))
    k = [X.goi_vao('yc_tu_xa', dict(tao='', het='', dung='', noi=[], vuong=may('cu')), NAY, bo_luc=b)['nhom'] for b in ('', luc(-1), luc())]
    kt('chưa có khóa mà máy đang gọi: phải làm; đã bỏ khóa sau lượt đó: thôi', k == ['lam', 'lam', 'trong'], k)

    la = may('giu_cho', la=True, may='cloud')
    k = X.goi_vao('yc_tu_xa', dict(tao='', het='', dung='', noi=[la], vuong=la), NAY)
    kt('máy chưa xác minh gọi khi chưa có khóa: không bắt làm, không có nút Tạo khóa', (k['nhom'], k['nut'], k['can_lam']) == ('trong', '', ''), k)
    k = X.goi_vao('yc_tu_xa', dict(tao='', het='', dung='', noi=[la, may('cu', -3)], vuong=may('cu', -3)), NAY, bo_luc=luc(-2))
    kt('máy thật bị từ chối từ trước lúc bỏ khóa, máy lạ đang gọi: vẫn không mời tạo khóa', (k['nhom'], k['nut']) == ('trong', ''), k)
    k = vao(vuong=la, noi=[la])
    kt('máy chưa xác minh không đẩy khóa đang tốt vào Cần làm ngay', (k['nhom'], k['nut']) == ('chay', ''), k)
    kt('máy chưa xác minh không làm khóa bỏ không thành đang dùng', vao(vuong=la, noi=[la], dung=luc(-31))['nhom'] == 'bo')
    kt('máy chưa xác minh không che việc thật: sắp hết hạn vẫn phải làm', vao(vuong=la, noi=[la], het=luc(5))['tt'] == 'Sắp hết hạn')

    he = {'chat': dict(ma='chat', ten='Tin nhắn', viec='', ds=[dict(ma='p1', ten='A', noi=True, muc='tot', chu='', ct='', luc='', duong='')])}
    dong = dict(ma='chat', ten='Tin nhắn', viec='v', man='tin-nhan', noi=True, muc='tot', chu='', ct='', luc='', co=True)
    phien = dong | dict(ma='phien-tro-ly', cap=dict(tao=luc(-1), het=luc(89), dung=''))
    X.them_dong(he, 'p1', 'A', [dong | {'page': 'Một'}, dong | {'page': 'Hai', 'gui': True, 'chi_gui': True}, dong | {'page': 'Ba', 'noi': False, 'gui': False, 'chi_gui': False}, phien], False)
    X.xep(he.values())
    kt('mỗi Page một dòng, thay dòng chung', [(d['page'], d['nhom']) for d in he['chat']['ds']] == [('Một', 'chay'), ('Hai', 'chay'), ('Ba', 'bo')], he)
    kt('Page chỉ còn trả lời khách giữ lời giải thích khi qua Trung tâm', he['chat']['ds'][1]['ly_do'] == 'Đã tắt lấy tin, vẫn dùng để trả lời khách', he)
    kt('khóa dự án cấp cho máy khác chỉ người được xem mới có', 'phien-tro-ly' not in he)
    X.them_dong(he, 'p1', 'A', [phien], True)
    X.xep(he.values())
    d = he['phien-tro-ly']['ds'][0]
    kt('khóa dự án cấp: ghi đúng chiều, có hạn', (d['chieu'], bool(d['han'])) == ('vao', True), d)


def thu_man(kt):
    """Chi tiết nơi gọi và dải đầu màn, chạy mã thật của màn bằng Node."""
    if not shutil.which('node'):
        return print('Phần màn của máy chưa xác minh: CHƯA thử, máy này không có Node')
    js = """
    const fs = require('fs'); class An { constructor(s) { this.s = s; } toString() { return this.s; } }
    const v = x => Array.isArray(x) ? x.map(v).join('') : x == null || x === false ? '' : String(x), html = (s, ...a) => new An(s.reduce((t, x, i) => t + x + (i < a.length ? v(a[i]) : ''), ''));
    const icon = () => '', fmt = { gio: x => x }, location = { hostname: 'crm.vi.du' };
    const ra = eval(fs.readFileSync(process.argv[2], 'utf8').replace("'use strict';", '') + `;[true, false].map(la => { const r = { kq: 'giu_cho', luc: '2027-01-02T09:00:00', tot_luc: '', ip: '', may: 'cloud', ten: 'X', la }, k = { ma: 'yc_tu_xa', ten: 'Khóa', co: false, noi: [r], vuong: r };
      const s = String(kknNoi(k, '2027-01-02T10:00:00')); return [s.includes('Không phải máy của bạn thì bỏ qua'), s.includes('kkn-la'), s.includes('data-kkn-tao'), kknDau([k]).length]; })`);
    console.log(JSON.stringify(ra));"""
    r = subprocess.run(['node', '-', os.path.join(GOC, 'trung_tam', 'web', 'js', 'khoa-ket-noi-noi.js')], input=js, capture_output=True, text=True, encoding='utf-8', timeout=60)
    kt('màn: máy chưa xác minh vẫn hiện kèm câu bỏ qua, không nút Tạo khóa, không dải đỏ; máy cầm khóa thật thì có đủ', r.stdout.strip() == '[[true,true,false,0],[false,false,true,1]]', r.stdout + r.stderr[-600:])


with May(8771) as m:
    kt = m.kt
    thu_man(kt)
    os.environ['HP_DU_LIEU'] = m.tam
    sys.path.insert(0, GOC)
    from trung_tam import khoa_xep as X
    thu_luat(kt, X)

    chu = m.nguoi('chu')
    kq = chu.get(D)[1]
    dong = [n for h in kq['ds'] for n in h['ds']] + kq['cap']
    kt('Chủ không duyệt bản: không có khóa CRM cấp trong dòng nào nên không có trong bốn số', kq['cap'] == [] and all(n['chieu'] == 'ra' for n in dong) and 'giao-doi' not in {h['ma'] for h in kq['ds']}, kq)
    c = sqlite3.connect(os.path.join(m.tam, 'trung-tam', 'crm.db'), timeout=10, isolation_level=None)
    c.execute("UPDATE tai_khoan SET ten_dang_nhap='quyetthang' WHERE ten_dang_nhap='chu'")
    q = m.nguoi('quyetthang')
    q.post('/tt/api/so-loi/khoa', {'viec': 'tao', 'mat_khau': m.mk})
    nay = json.loads(c.execute("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'").fetchone()[0])['tao']

    def dat(**v):
        k = json.loads(c.execute("SELECT gia_tri FROM rieng WHERE khoa='xem_tu_xa'").fetchone()[0])
        c.execute("UPDATE rieng SET gia_tri=? WHERE khoa='xem_tu_xa'", (json.dumps(k | v),))
        return next(k for k in q.get(D)[1]['cap'] if k['ma'] == 'xem_tu_xa')

    k = dat()
    kt('khóa vừa tạo: Đang chạy', k['nhom'] == 'chay', k)
    kt('qua đường thật: 14 ngày phải làm, 15 ngày thì chưa', [dat(het=luc(n, 1, nay))['nhom'] for n in (14, 15)] == ['lam', 'chay'])
    k = dat(tao=luc(-40, 0, nay), dung=luc(-35, 0, nay))
    kt('qua đường thật: lâu không ai dùng thì có thể bỏ', k['nhom'] == 'bo' and k['ly_do'], k)
    kq = q.get(D)[1]
    dong = [n for h in kq['ds'] for n in h['ds']] + kq['cap']
    kt('mỗi dòng đúng một nhóm, đủ trường, có câu tương ứng', all(n['nhom'] in NHOM and {'tt', 'nut', 'can_lam', 'ly_do', 'han', 'mat', 'chay', 'chieu'} <= n.keys() and (n['nhom'] != 'lam' or n['can_lam']) and (n['nhom'] != 'bo' or n['ly_do']) for n in dong), dong)
    kt('đường hỏi lại mỗi 20 giây trả cùng nhóm', [(k['ma'], k['nhom']) for k in q.get(D + '/noi')[1]['cap']] == [(k['ma'], k['nhom']) for k in kq['cap']])
    kt('không trả dấu băm', 'bam' not in json.dumps(kq))
    q.post('/tt/api/so-loi/khoa', {'viec': 'bo', 'mat_khau': m.mk})
    kt('bỏ rồi thì về Chưa nối', next(k for k in q.get(D)[1]['cap'] if k['ma'] == 'xem_tu_xa')['nhom'] == 'trong')
