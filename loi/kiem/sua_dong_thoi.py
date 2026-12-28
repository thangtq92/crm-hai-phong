"""Hai người cùng sửa một hồ sơ, kể cả khi ô chọn nhiều (tình trạng tóc, màu thích...) lưu khác thứ tự chuẩn. Và cùng sửa thông tin giao của một đơn."""
import json
import os
import re
import shutil
import subprocess

JS = r"""
const [ham, d, nhap] = JSON.parse(process.argv[1]); let gui, hop;
const html = () => '', o = html, oNgay = html, icon = html, homNay = html, congNgay = html, ETA_TOI_DA = 60, $ = () => null, khiDong = () => { };
const o1 = { receiver: d.receiver, phone: d.phone, address: d.address, eta: d.eta, note: d.note }, App = { modal: h => { hop = h; }, form: () => ({ ...o1 }) };
const guiDon = async (_, du) => { gui = du; };
eval(ham + ';suaDon(d, () => { })'); hop.mo?.({});
hop.luu({ ...o1, ...nhap }, {}).then(() => console.log(JSON.stringify(gui)));
"""


JS_LOI = r"""
const [ham] = JSON.parse(process.argv[1]), tre = f => f, oLoi = {}, dlg = { open: true }, KHONG_UD = {}, api = { get: async () => ({}) };
let khoaUD = '{}', ud, dangUD; const capNhatForm = () => { oLoi.hidden = true; };
const thu = async an => { oLoi.hidden = an; await goiUD('{}'); return oLoi.hidden; };
eval(ham.replace('const goiUD', 'globalThis.goiUD'));
(async () => console.log(JSON.stringify([await thu(false), await thu(true)])))();
"""


def _chay_js(js, mau, *them):
    """Chạy một đoạn của don.js (cắt theo mau) trong Node với trang giả js. None nếu máy không có Node."""
    node = shutil.which('node')
    if not node:
        return None
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'web', 'js', 'don.js'), encoding='utf-8') as f:
        ham = re.search(mau, f.read(), re.S)[0]
    r = subprocess.run([node, '-e', js, json.dumps([ham, *them])], capture_output=True, text=True, encoding='utf-8', timeout=60)
    return json.loads(r.stdout) if r.stdout.strip() else {'loi': r.stderr[-400:]}


def _hop_sua(d, **nhap):
    """Chạy đúng hàm suaDon của màn Đơn hàng: mở hộp trên đơn d, sửa các ô nhap, bấm Lưu. Trả thân gửi lên máy chủ, None nếu máy không có Node."""
    return _chay_js(JS, r'\n  function suaDon\(.*?\n  }\n', d, nhap)


def loi_con_tren_man(t):
    """Máy chủ báo đơn đã tạo ở lần bấm trước, ngay sau đó màn tự hỏi lại ưu đãi: câu báo không được tắt theo."""
    kq = _chay_js(JS_LOI, r'const goiUD = tre\(.*?\n        }, 150\);')
    if kq is not None:
        t.ok('lên đơn: hỏi lại ưu đãi xong thì câu lỗi đang hiện vẫn còn, đang ẩn vẫn ẩn', kq == [False, True], kq)


def don_dang_giao(t):
    oid = t.don(t.khach())[1]['id']
    t.giao(oid, st='Đang giao')
    cu = t.s1.get('don/sua_xem', id=oid)[1]['d']  # người thứ nhất mở hộp
    gui = _hop_sua(cu, note='gọi trước')
    if gui is None:
        print('  sửa thông tin giao cùng lúc: CHƯA thử, máy này không có Node')
        return
    t.ql.post('don/sua', id=oid, address='9 Phố Người Kia', phone='0900000009')  # người thứ hai lưu trước
    st, r = t.s1.post('don/sua', **gui)
    sau = t.sql('SELECT address,phone,note FROM orders WHERE id=?', oid)[0]
    t.ok('hai người sửa hai ô khác nhau của một đơn: giữ được cả hai', st == 200 and sau == ('9 Phố Người Kia', '0900000009', 'gọi trước'), (gui, r, sau))


def kiem(t):
    don_dang_giao(t)
    loi_con_tren_man(t)
    o = next((o for o in t.truong.values() if o['kieu'] == 'nhieu' and len(o.get('lua_chon') or {}) >= 3), None)
    if not o:
        return  # dự án không có ô chọn nhiều
    k, ds = o['khoa'], list(o['lua_chon'])[:3]
    c = t.khach(**{k: ds[:2]})
    t.sql(f'UPDATE customers SET {k}=? WHERE id=?', json.dumps(ds[1::-1], ensure_ascii=False), c)
    st, d = t.s1.post('khach/luu', id=c, **{k: ds[:1]}, goc={k: ds[1::-1]})
    t.ok('ô chọn nhiều lưu khác thứ tự vẫn sửa được', st == 200, d)
    st, d = t.s1.post('khach/luu', id=c, **{k: ds[2:]}, goc={k: ds[:2]})
    t.ok('người khác vừa sửa ô chọn nhiều thì báo, không ghi đè', st == 409, d)
