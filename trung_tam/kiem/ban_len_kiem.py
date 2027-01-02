"""Bản lên thì báo đúng người: người mở được màn vừa đổi, người gửi yêu cầu, cấp quản lý; mỗi người một tin. Chạy: python3 -X utf8 -B trung_tam/kiem/ban_len_kiem.py"""
import datetime as dt
import json
import os
import re
import sys
import tempfile

os.environ['HP_TB_NHIP'] = '3600'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_t = tempfile.TemporaryDirectory(prefix='ban-len-')
TT = os.path.join(_t.name, 'tinh-trang.json')
os.environ.update(HP_LEN_TT=TT, HP_LEN_YC=os.path.join(_t.name, 'len-ban'))
import ns_du_an  # noqa: E402
from ns_chung import GOC  # noqa: E402

sys.path.insert(0, GOC)

BANG = {'bai': {}, 'man': {'don': {'bl': ['don']}, 'khach': {'bl': ['khach']}, 'ke-hoach': {'dv': ['ke-hoach']}, 'cham-cong': {'tt': ['cham-cong']}, 'so-yeu-cau': {'tt': ['so-yeu-cau']}}}
QUYEN = {'mot': {'loai': 'bl', 'tat': [], 'quyen': {'sale': ['don', 'khach'], 'marketing': [], 'quanly': ['don', 'khach']}},
         'hai': {'loai': 'dv', 'tat': [], 'quyen': {'nv': ['ke-hoach']}}}
LS = '''| Phiên bản | Lên lúc | Nội dung | Gói |
|---|---|---|---|
| **9.2 (đang chạy)** | 29/12/2026 02:00 | Tóm tắt thử | gx |

## 9.2, 29/12/2026 02:00

**Cập nhật**
- Đơn hàng có nút lọc mới. [màn: don; dự án: mot; yêu cầu: YC-91001]
- Kế hoạch xem được theo tuần. [màn: ke-hoach; dự án: tat-ca]
- Máy chủ sao lưu nhanh hơn.
- Vá lỗ hổng ở màn đơn. [màn: don; dự án: mot]

**Đã sửa lỗi**
- Khách mới hiện đúng thứ tự. [màn: khach; dự án: mot]
'''

with ns_du_an.May360(0) as m:
    kt = m.kt
    N = {t: m.nguoi(t) for t in ('chu', 'hr', 'gd', 'tn', 'a', 'b', 'c', 'la')}
    I = {t: u.get('/tt/api/toi')[1]['user']['id'] for t, u in N.items()}
    VAI = {'a': ('mot', 'sale'), 'b': ('hai', 'nv'), 'c': ('mot', 'marketing'), 'tn': ('mot', 'quanly')}
    for t, (ma, v) in VAI.items():
        m.crm('INSERT INTO thanh_vien(tai_khoan_id,du_an_id,nguoi_id,mo) SELECT ?,id,?,1 FROM du_an WHERE ma=?', I[t], 100 + I[t], ma)
        QUYEN[ma].setdefault('vai', {})[str(100 + I[t])] = v
    for i, (t, tieu) in enumerate((('a', 'Lọc đơn theo ngày'), ('b', 'Góp ý khác'), ('la', 'Việc chưa xong')), 91001):
        m.crm("INSERT INTO yc_muc(id,khoa,nguon,hoi,tieu,loai,nguoi,tt,luc) VALUES(?,?,'nv',?,?,'sua',?,'hang','2026-12-28T08:00:00')", i, f'nv:{i}', tieu, tieu, I[t])
    from trung_tam import ban_len as B, golive, huong_dan_quyen as Q, len_ban as L, nen, yc_duyet as Y, yc_nv  # noqa: E402
    nen.DB_PATH, nen.DU_LIEU = os.path.join(m.tam, 'trung-tam', 'crm.db'), m.tam
    ls = os.path.join(_t.name, 'ls.md')

    def ban(so='9.2', chu=LS):
        with open(ls, 'w', encoding='utf-8') as f:
            f.write(chu.replace('9.2', so))

    def may(chay, phut=1, **k):
        with open(TT, 'w', encoding='utf-8') as f:
            json.dump({'dang': 'a' * 40, 'viec': 'len', 'chay': chay, 'bat_dau': (dt.datetime.now() - dt.timedelta(minutes=phut)).isoformat(), 'moi': None, **k}, f)

    def tin(so='9.2'):
        return {(r[0], r[1]): r[2:] for r in m.crm("SELECT tai_khoan_id,loai,tieu,nd,duong,muc FROM tb_tin WHERE khoa GLOB ? OR khoa GLOB ?", f'ban-len:{so}*', f'golive-{so}')}
    golive.tep_nguon, Q.bang, hoi = lambda: ls, lambda: BANG, {'mot': QUYEN['mot'], 'hai': None}
    Q.quyen_da, L._quan_ly = lambda ma: hoi.get(ma), lambda: {I['chu'], I['tn']}
    Y._da_xong = lambda: {91001, 91002}

    # ---------- Đọc phần khai ----------
    man, da = BANG['man'], ('mot', 'hai')
    dung = ['Dòng thường.', 'A [màn: don; dự án: mot]', 'A [màn: don, khach; dự án: tat-ca; yêu cầu: YC-1, YC-2]', 'A [màn: cham-cong; dự án: trung-tam]']
    kt('dòng khai đúng, dòng chưa khai đều qua', [B.loi_khai(d, man, da) for d in dung] == [''] * 4, [B.loi_khai(d, man, da) for d in dung])
    sai = ['A [màn: khong-co; dự án: mot]', 'A [màn: don; dự án: la]', 'A [màn: don]', 'A [dự án: mot]', 'A [màn: don; dự án: mot; yêu cầu: 12]', 'A [màn: don; dự án: trung-tam]', 'A [màn: cham-cong; dự án: tat-ca]',
           'Vá lỗ hổng [màn: don; dự án: mot]', 'Sửa don.js [màn: don; dự án: mot]', 'A [màn: don; dự án: mot] rồi']
    kt('khai sai màn, dự án, mã, nói chuyện bảo mật, tên tệp: bắt được hết', all(B.loi_khai(d, man, da) for d in sai), [d for d in sai if not B.loi_khai(d, man, da)])
    ban()
    chu = json.dumps(golive.doc_chu(LS), ensure_ascii=False)
    kt('Lịch sử Golive không hiện phần khai', '[màn' not in chu and 'nút lọc mới' in chu)

    # ---------- Chưa tới lúc báo ----------
    for t in ('dang', 'hong'):
        may(t)
        L.soi()
    kt('đang lên hoặc lên hỏng: không ai nhận tin bản mới', not tin())
    may('dang')
    kt('đang lên: tin yêu cầu đã xong đứng chờ, không báo sớm', yc_nv.bao_xong() == 0)
    may('', viec='', bat_dau='', moi={'ma': 'b' * 40, 'so': '9.3', 'tom': 'Thử', 'hoi': 'quyền', 'ghi': 'A [màn: don; dự án: mot]'})
    L.soi()
    kt('bản còn chờ duyệt: không báo người dùng, màn duyệt không hiện phần khai', not tin() and not tin('9.3') and L.ra(L.tinh_trang())['moi']['ghi'] == 'A')
    may('xong')
    L.soi()
    kt('dự án vừa mở lại chưa trả lời quyền: chờ vòng sau, chưa báo ai', not tin() and yc_nv.bao_xong() == 0)

    # ---------- Báo ----------
    hoi['hai'] = QUYEN['hai']
    for _ in range(3):
        L.soi()
        yc_nv.bao_xong()
    r = tin()
    ai = lambda t: {k[1]: v for k, v in r.items() if k[0] == I[t]}  # noqa: E731
    kt('mỗi người nhiều nhất một tin, soi nhiều lượt không báo lại', len({k[0] for k in r}) == len(r) == len(m.crm("SELECT 1 FROM tb_tin WHERE khoa GLOB 'ban-len:*' OR khoa GLOB 'golive-*'")), r)
    a = ai('a').get('yc_kq')
    kt('người gửi: đúng yêu cầu, đã sửa gì, bản nào, mở thẳng màn', a and a[0] == 'Yêu cầu của bạn đã lên bản 9.2: Lọc đơn theo ngày' and 'Đã sửa: Đơn hàng có nút lọc mới.' in a[1] and a[2] == '/mot/#don', a)
    kt('người gửi: phần khác mình dùng gộp chung tin đó', a and 'Khách mới hiện đúng thứ tự' in a[1] and 'ban_len' not in ai('a'))
    b = ai('b').get('yc_kq')
    kt('yêu cầu không gắn dòng nào: vẫn báo, mở Sổ yêu cầu', b and b[2] == 'yeu-cau?cua=toi' and 'Kế hoạch xem được theo tuần' in b[1], b)
    kt('không mở được màn, không thuộc dự án: không nhận', not any(ai(t) for t in ('c', 'la', 'hr', 'gd')), {t: ai(t) for t in ('c', 'la', 'hr', 'gd')})
    kt('quản lý nhận tin cả bản như cũ, không nhận thêm', set(ai('chu')) == set(ai('tn')) == {'cong_ty'} and 'sao lưu nhanh' in ai('tn')['cong_ty'][1], (ai('chu'), ai('tn')))
    tat = json.dumps([v for k, v in r.items()], ensure_ascii=False)
    kt('không tin nào còn phần khai; chuyện bảo mật không tới người dùng', '[màn' not in tat and not any('lỗ hổng' in v[1] for k, v in r.items() if k[1] != 'cong_ty'))
    kt('mức Để biết', all(v[3] == 'biet' for k, v in r.items() if k[1] != 'cong_ty'), r)
    kt('yêu cầu đã báo không báo lần hai', yc_nv.bao_xong() == 0 and not m.crm("SELECT 1 FROM yc_muc WHERE id IN(91001,91002) AND bao=''") and not m.crm("SELECT 1 FROM tb_tin WHERE tieu LIKE '%đã xong%'"))
    d = [t for t in N['a'].get('/tt/api/tb')[1]['ds'] if t['loai'] == 'yc_kq']
    kt('tin người gửi có nút Còn lỗi, tin khác không có', d and d[0]['con_loi'] == 'yeu-cau?cua=toi&loi=91001' and not any(t['con_loi'] for t in N['tn'].get('/tt/api/tb')[1]['ds']), d)
    kt('gõ mã yêu cầu của người khác thì không ra', [len(N[t].get('/tt/api/so-yeu-cau/nv?id=91001')[1]['ds']) for t in ('a', 'b')] == [1, 0])

    # ---------- Link tới màn vừa đổi, ở hộp duyệt và Lịch sử Golive ----------
    U = lambda t: nen.one(nen.db().execute('SELECT * FROM tai_khoan WHERE id=?', (I[t],)))  # noqa: E731
    D1, D2, D3, D4 = 'A [màn: don, khach; dự án: mot]', 'B [màn: cham-cong; dự án: trung-tam]', 'C [màn: man-chua-co; dự án: trung-tam]', 'D không khai'
    lk = B.lien_ket(U('a'), [D1, D2, D3, D4])
    kt('link: mỗi màn mở được một link đúng dự án, đúng màn', [i['duong'] for i in lk[D1]['mo']] == ['/mot/#don', '/mot/#khach'] and all(': ' in i['ten'] for i in lk[D1]['mo']) and [i['duong'] for i in lk[D2]['mo']] == ['/admin#cham-cong'], lk)
    kt('link: màn bản đang chạy chưa có thì không có link, báo có sau khi lên; dòng không khai thì bỏ qua', lk[D3] == {'mo': [], 'sau': True} and D4 not in lk, lk)
    kt('link: người không mở được màn, không thuộc dự án thì không có link', [B.lien_ket(U(t), [D1])[D1]['mo'] for t in ('b', 'c', 'la')] == [[], [], []])
    hoi['mot'] = None
    kt('link: dự án không trả lời thì không có link, không hỏng', B.lien_ket(U('a'), [D1])[D1] == {'mo': [], 'sau': False})
    hoi['mot'] = QUYEN['mot']
    may('', viec='', bat_dau='', moi={'ma': 'b' * 40, 'so': '9.3', 'tom': 'Thử', 'ghi': f'**Cập nhật**\n- Mục mới {D1}\n- Mục mới {D4}'})
    g = L.ra(L.tinh_trang(), U('a'))['moi']['gon']['moi']
    kt('hộp duyệt: mục có khai kèm link, mục không khai thì không', [len(i['mo']) for i in g] == [2, 0], g)
    may('dang', moi={'ma': 'b' * 40, 'so': '9.3', 'tom': 'Thử', 'ghi': f'**Cập nhật**\n- Mục mới {D1}'})
    kt('đang đổi bản: không hỏi dự án, không có link', L.ra(L.tinh_trang(), U('a'))['moi']['gon']['moi'][0]['mo'] == [])
    lech = '## 9.1, 01/01/2027 08:00\n\n**Cập nhật**\n- Không có [màn: don; dự án: mot]\n- Dòng thường\n- Đơn mới [màn: don; dự án: mot]\n'
    kt('đọc có và không có phần khai: cùng số dòng, cùng vị trí', [B.tach(d)[0] for d in golive.doc_chu(lech, khai=True)[0]['moi']] == golive.doc_chu(lech)[0]['moi'] == ['Dòng thường', 'Đơn mới'], golive.doc_chu(lech, khai=True))
    h = golive.xem(type('X', (), {'user': U('a')}))['ds'][0]
    kt('Lịch sử Golive: link đúng vị trí dòng, chữ vẫn không có phần khai', [i['duong'] for i in h['link']['moi'][0]] == ['/mot/#don'] and [i['duong'] for i in h['link']['sua'][0]] == ['/mot/#khach'] and 2 not in h['link']['moi'] and '[màn' not in json.dumps(h, ensure_ascii=False), h)

    # ---------- Bản sau: không có yêu cầu, có người tắt ----------
    def ban_sau(so):
        ban(so)
        may('xong')
        L.soi()
        return tin(so)
    r = ban_sau('9.4')
    a = ai('a').get('ban_len')
    kt('người dùng màn vừa đổi: một tin gộp, đúng số dòng', a and a[0] == 'Bản 9.4 có 2 thay đổi ở phần bạn dùng' and a[2] == '/mot/#don' and 'Kế hoạch' not in a[1] and 'sao lưu' not in a[1], a)
    m.crm("INSERT INTO tb_tat_da VALUES(?,'mot','ban_len')", I['a'])
    r = ban_sau('9.5')
    kt('tắt ở dự án đó thì không nhận, người khác vẫn nhận', not ai('a') and ai('b'))
    m.crm("INSERT INTO tb_tat VALUES(?,'ban_len')", I['b'])
    r = ban_sau('9.6')
    kt('tắt ở mọi nơi thì không nhận', not ai('b'))
    m.crm('DELETE FROM tb_tat')
    m.crm('DELETE FROM tb_tat_da')
    ban('9.7', re.sub(r' \[màn:[^\]]*\]', '', LS))
    may('xong')
    L.soi()
    kt('bản không khai dòng nào: chỉ quản lý nhận', {k[1] for k in tin('9.7')} == {'cong_ty'})
    ban('9.8')
    may('xong', phut=60 * 30)
    L.soi()
    kt('bản lên từ hôm trước: không báo muộn', not tin('9.8'))
    c = {i['loai'] for i in N['a'].get('/tt/api/tb/cach')[1]['ds']}
    kt('Cách nhận có dòng để tắt', 'ban_len' in c, c)
