"""Bỏ chú thích và khoảng trắng thừa khỏi mã giao diện trước khi gửi đi, không đổi cách chạy. Tệp đứng riêng, goi.py và trung_tam/tep.py nạp thẳng.
Giữ nguyên số dòng: Sổ lỗi ghi dòng nào thì tìm lại đúng dòng đó trong mã gốc. Chuỗi, mẫu chuỗi `...${}...`, biểu thức chính quy không bị đụng tới.
Đọc không trọn (mã lạ) thì trả nguyên bản, thà lộ chú thích còn hơn hỏng trang. Phép kiểm: trung_tam/kiem/gon_ma_kiem.py so cây cú pháp mọi tệp."""
import re

_GHI_CHU_CSS = re.compile(r'("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\')|/\*.*?\*/', re.S)
_THUONG = re.compile(r"""[^/'"`(){}\[\]]+""")  # đoạn mã không có gì phải xét
_GHI = re.compile(r'//[^\n]*|/\*.*?\*/', re.S)
_CHUOI = re.compile(r"""'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*\"""", re.S)
_CHINH_QUY = re.compile(r'/(?:[^/\\\[\n]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*')
_MAU = re.compile(r'(?:[^`\\$]|\\.|\$(?!\{))*', re.S)
_CUOI = re.compile(r'(\.?)\s*([\w$\u0080-\U0010ffff]+|\+\+|--|[^\w\s])\s*$')
_TRUOC_CQ = {'return', 'typeof', 'case', 'in', 'of', 'delete', 'void', 'throw', 'new', 'else', 'do', 'instanceof', 'await', 'yield', 'default'}
_CHO, _MO = '\x01', '\x02'  # đánh dấu chỗ của chuỗi, mẫu chuỗi, biểu thức chính quy trong lúc gọn khoảng trắng; ngay sau dấu ${
# Cạnh các dấu này bỏ dấu cách được. Không có + - . / < ! vì dính vào nhau thì đổi nghĩa
_GON = ((re.compile(r'[ \t\r]+'), ' '), (re.compile(r' ?([(){}\[\];,:?=>&|*%^]) ?'), r'\1'), (re.compile(r'(?m)^ | $'), ''))


def js(s):
    if _CHO in s or _MO in s:
        return s
    ma, giu, i, n = [], [], 0, len(s)
    ngoac, vua_dong = [], None  # ngoặc đang mở: (dấu, chỗ trong ma); ngoặc mở của dấu đóng vừa gặp

    def cat(t):
        ma.append(_CHO)
        giu.append(t)

    def cuoi(k=None):
        """(có dấu chấm đứng trước không, chữ có nghĩa cuối cùng) của phần mã đã đọc, tới chỗ k."""
        k = len(ma) if k is None else k
        t, a = '', k
        while a > 0 and len(t.strip()) < 24:
            a -= 1
            t = ma[a] + t
        m = _CUOI.search(t[-400:])
        return (m[1], m[2]) if m else ('', '')

    def la_chinh_quy():
        """Dấu / ở đây mở biểu thức chính quy hay là phép chia."""
        cham, t = cuoi()
        if not t:
            return True
        if t == ')':
            return cuoi(vua_dong[1])[1] in ('if', 'while', 'for', 'with')
        if t == '}':
            return cuoi(vua_dong[1])[1] not in ('=', '(', ',', ':', '?', '[', '&', '|', 'return')
        return t in _TRUOC_CQ and not cham if re.match(r'[\w$\u0080-\U0010ffff]', t) else t not in (']', '++', '--', _CHO)

    def mau(i, dau):
        """Phần chữ của mẫu chuỗi từ i, tới dấu đóng hoặc tới ${."""
        k = _MAU.match(s, i).end()
        if s.startswith('`', k):
            cat(dau + s[i:k + 1])
            return k + 1
        if not s.startswith('${', k):
            raise ValueError('mẫu chuỗi chưa đóng')
        cat(dau + s[i:k + 2])
        ngoac.append(('$', len(ma)))
        ma.append(_MO)
        return k + 2
    try:
        while i < n:
            if m := _THUONG.match(s, i):
                ma.append(m[0])
                i = m.end()
                if i == n:
                    break
            c = s[i]
            if c in '([{':
                ngoac.append((c, len(ma)))
                ma.append(c)
                i += 1
            elif c in ')]}':
                vua_dong = ngoac.pop()
                if vua_dong[0] == '$' and c == '}':
                    i = mau(i + 1, '}')
                    continue
                if vua_dong[0] + c not in ('()', '[]', '{}'):
                    raise ValueError('ngoặc lệch')
                ma.append(c)
                i += 1
            elif c == '`':
                i = mau(i + 1, c)
            elif c == '/':
                if m := _GHI.match(s, i):
                    ma.append('\n' * m[0].count('\n') or ' ')
                elif la_chinh_quy():
                    m = _CHINH_QUY.match(s, i)
                    cat(m[0])
                else:
                    ma.append(c)
                    i += 1
                    continue
                i = m.end()
            else:
                m = _CHUOI.match(s, i)
                cat(m[0])
                i = m.end()
        if ngoac:
            raise ValueError('ngoặc chưa đóng')
    except (ValueError, IndexError, TypeError, AttributeError):
        return s
    t = ''.join(ma).replace(_MO, '')
    for mau_, thay in _GON:
        t = mau_.sub(thay, t)
    g = iter(giu)
    return re.sub(_CHO, lambda _: next(g), t)


def css(s):
    """Bỏ chú thích, thụt dòng. Dấu cách giữa các bộ chọn có nghĩa nên chỉ gộp, không bỏ."""
    s = _GHI_CHU_CSS.sub(lambda m: m[1] or '', s)
    return re.sub(r'\n[ \t]*(?=\n|$)', '', re.sub(r'(?m)^[ \t]+|[ \t]+$', '', s)).strip('\n') + '\n'
