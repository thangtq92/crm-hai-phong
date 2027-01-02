"""Người nhận việc rời nhóm chat: việc vẫn ở danh sách của họ và vẫn nhắc hạn, tới khi người giao đánh dấu xong, đổi sang phiếu hoặc thu hồi; nhóm chat thì không đọc lại được.
Dữ liệu dựng trong kho tạm. Chạy: python -X utf8 -B trung_tam/kiem/roi_nhom_kiem.py"""
import datetime as dt
import os
import sys

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ns_chung import GOC  # noqa: E402
from ns_du_an import May360, goi, ng  # noqa: E402

T, C = '/tt/api/', '/tt/api/tc/'
I = {t: i for i, t in enumerate(('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la'), 1)}
with May360(0) as m:
    kt = m.kt
    for ma in ('mot', 'hai', 'ba', 'bon'):
        m.ghi_so(ma, goi([ng(1, 'x')]))
    os.environ.update(HP_DU_LIEU=m.tam, HP_DU_AN=os.path.join(m.tam, 'du_an'), HP_NS_KIEM='1')
    sys.path.insert(0, GOC)
    from trung_tam import trao_doi_viec as TV
    tn, a, b, gd = (m.nguoi(t) for t in ('tn', 'a', 'b', 'gd'))
    nay = dt.datetime.now()
    nhom = tn.post(C + 'nhom', {'ten': 'Nhóm thử', 'nguoi': [I['a'], I['b'], I['gd']]})[1]['phong']['id']

    def viec(boi, nd, ai):
        return boi.post(C + 'viec', {'p': nhom, 'nd': nd, 'ai': ai, 'han': (nay + dt.timedelta(days=2)).strftime('%Y-%m-%dT%H:%M')})[1]['tin']['id']
    v1, v2, tu, cu = viec(tn, 'Dọn kho hàng', [I['a'], I['b']]), viec(tn, 'Gọi lại nhà in', [I['a']]), viec(a, 'Tự nhớ', [I['a']]), viec(tn, 'Việc bỏ lâu', [I['a']])
    chat = lambda u: u.get(T + 'viec/toi')[1]['chat']  # noqa: E731
    the = lambda: next(p for p in gd.get(T + 'van-phong')[1]['nguoi'] if p['tk'] == I['a'])['giao']  # noqa: E731
    kt('lúc còn trong nhóm: đủ bốn việc, không việc nào ghi đã rời', chat(a)['tong'] == 4 and not any(v.get('roi') for v in chat(a)['ds']), chat(a))
    kt('rời nhóm được', a.post(C + 'nhom/roi', {'id': nhom})[0] == 200)
    r = chat(a)
    kt('rời nhóm: việc người khác giao vẫn ở Việc của tôi, việc tự ghi thì thôi', {v['tin'] for v in r['ds']} == {v1, v2, cu} and r['tong'] == 3, r)
    kt('việc có ghi đã rời nhóm, còn tên người giao để liên hệ', len(r['ds']) == 3 and all(v.get('roi') and v['giao'] for v in r['ds']), r)
    kt('thẻ Văn phòng vẫn đếm', (the() or {}).get('chat', {}).get('so') == 3, the())
    kt('không đọc lại được nhóm, không đụng được tin qua đường chat', [a.get(f'{C}tin?p={nhom}')[0], a.get(f'{T}viec/tu-chat?tin={v1}')[0], a.post(C + 'viec/xong', {'id': v1, 'xong': True, 'kq': 'Xong'})[0]] == [404] * 3)

    # ---------- Nhắc hạn ----------
    m.crm('UPDATE tc_viec SET han=? WHERE tin_id=?', (nay - dt.timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M'), v1)
    m.crm('UPDATE tc_viec SET han=? WHERE tin_id IN(?,?)', (nay - dt.timedelta(days=3)).strftime('%Y-%m-%dT%H:%M'), cu, tu)
    m.crm('DELETE FROM tb_tin')
    dau = m.crm('SELECT MAX(id) FROM tc_tin')[0][0]
    for _ in range(3):
        TV.nhac(nay)
    tb = m.crm("SELECT tai_khoan_id,khoa,duong FROM tb_tin WHERE khoa LIKE 'tcv%' ORDER BY tai_khoan_id")
    kt('tới hạn: người đã rời và người còn ở đều được nhắc đúng một lần; việc quá hạn từ lâu không nhắc dồn', [x[:2] for x in tb] == [(I['a'], f'tcv2:{v1}'), (I['b'], f'tcv2:{v1}')], tb)
    duong = {x[0]: x[2] for x in tb}
    kt('chuông của người đã rời mở Việc của tôi, không mở nhóm chat', 'chat-nb' not in duong.get(I['a'], 'chat-nb') and 'chat-nb' in duong.get(I['b'], ''), duong)
    dong = [x[0] for x in m.crm("SELECT nd FROM tc_tin WHERE id>? AND kieu='ht'", dau)]
    kt('trong nhóm chỉ nhắc tên người còn ở', len(dong) == 1 and f"<@{I['b']}>" in dong[0] and f"<@{I['a']}>" not in dong[0], dong)

    # ---------- Hết việc ----------
    kt('người giao đánh dấu xong thì rời danh sách', tn.post(C + 'viec/xong', {'id': v1, 'nguoi': I['a'], 'xong': True, 'kq': 'Đã xong'})[0] == 200 and chat(a)['tong'] == 2, chat(a))
    kt('người giao thu hồi thì hết việc', tn.post(C + 'thu-hoi', {'id': v2})[0] == 200 and chat(a)['tong'] == 1, chat(a))
    kt('người còn trong nhóm không đổi', chat(b)['tong'] == 1 and not chat(b)['ds'][0].get('roi'), chat(b))
