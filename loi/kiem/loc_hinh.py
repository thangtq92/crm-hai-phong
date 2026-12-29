"""Hình trong bộ lọc và luật xếp thanh công cụ: có ở mọi loại dự án và ở Trung tâm, nạp đúng thứ tự, biểu tượng khai trong bảng đều có thật."""
import os
import re

from crm import giao_dien

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _doc(*p):
    with open(os.path.join(GOC, *p), encoding='utf-8') as f:
        return f.read()


def kiem(t):
    trang = giao_dien._doc('index.html')
    js, css = giao_dien._JS.findall(trang), giao_dien._CSS.findall(trang)
    ma, kieu, loi = giao_dien._doc('/js/loc-hinh.js'), giao_dien._doc('/css/loc-hinh.css'), giao_dien._doc('/js/core.js')
    t.ok('dự án nào cũng nạp phần hình bộ lọc, sau core.js', '/js/loc-hinh.js' in js and js.index('/js/loc-hinh.js') > js.index('/js/core.js') and '/css/loc-hinh.css' in css, js[:4])
    t.ok('luật xếp thanh đứng sau css chung nên không bị đè', css.index('/css/loc-hinh.css') > css.index('/css/chung.css'))
    tt = _doc('trung_tam', 'tep.py')
    t.ok('Trung tâm dùng chung tệp này, không chép riêng', "loc-hinh.js" in tt and "loc-hinh.css" in tt and not os.path.exists(os.path.join(GOC, 'trung_tam', 'web', 'js', 'loc-hinh.js')))

    # Biểu tượng gõ sai tên thì màn vẫn chạy nhưng ra hình phễu vô nghĩa, nên soi ở đây
    co = set(re.findall(r"(?:^|[\s{,])'?(\w+)'?: '[Mm][\d .-]", loi)) | set(re.findall(r"(\w+): 'M", ma.split('const THEM = {')[1].split('};')[0]))
    mau = set(re.findall(r"(\w+): \['(?:#|var\()", ma.split('const MAU = {')[1].split('};')[0]))
    bang = {ten: ma.split(f'const {ten} = [')[1].split('];\n')[0] for ten in ('TT', 'XEP', 'LOAI')}
    dung = re.findall(r"/, '(\w+)', '(\w+)'\]", bang['TT'] + bang['XEP']) + re.findall(r"/, '\w+', '(\w+)', '(\w+)'\]", bang['LOAI']) + re.findall(r"net\('(\w+)', '(\w+)'\)", ma)
    t.ok('đọc được đủ bảng hình', len(dung) > 70, len(dung))
    t.ok('biểu tượng nào khai cũng có hình vẽ', not {b for b, _ in dung} - co, {b for b, _ in dung} - co)
    t.ok('màu nào khai cũng có trong bảng màu', not {m for _, m in dung} - mau, {m for _, m in dung} - mau)
    t.ok('không lấy hình từ ngoài về', not re.search(r'(?:https?:)?//(?!www\.w3\.org/2000/svg)[\w-]+\.\w+', re.sub(r'/\*.*?\*/', '', ma + kieu, flags=re.S)))
    t.ok('chữ của lựa chọn đi qua esc trước khi vào hình', '>${esc(t)}</text>' in ma)
    t.ok('chiều cao thanh: máy tính 38, điện thoại 44 đủ chạm', re.findall(r'--cao-loc: (\d+)px', kieu) == ['38', '44'], re.findall(r'--cao-loc: (\d+)px', kieu))

    # Danh sách tự vẽ phải cư xử như ô chọn thật
    t.ok('đổi ô chọn trong hộp thoại vẫn được tính là đang nhập dở', 'nguoiChon: true' in ma and 'e.isTrusted || e.nguoiChon' in loi)
    t.ok('màn vẽ lại lúc danh sách đang mở thì danh sách tự đóng, không chọn nhầm', 'dangMo._o.isConnected' in ma.split('const soiO')[1].split('};')[0])
    t.ok('chạm lại ô đang mở thì đóng, chạm ra ngoài không bấm trúng thứ phía sau', 'if (lai) return' in ma and '_ghiDong()' in ma and 'const _ghiDong' in loi)
    de = [(p, k) for g in ('loi', 'trung_tam') for p in sorted(os.listdir(os.path.join(GOC, g, 'web', 'css'))) if p != 'loc-hinh.css'
          for k in re.findall(r'([^{}]*)\{[^{}]*padding(?:-left|-inline)?:[^;}]*!important', _doc(g, 'web', 'css', p)) if re.search(r'\bselect\b', k)]
    t.ok('không css nào đè lề trái của ô chọn làm hình chồng lên chữ', not de, de)


kiem.dich_vu = True
