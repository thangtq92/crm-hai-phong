"""Sổ kinh nghiệm: lỗi đã gặp, vì sao, lần sau làm gì, và đang bị chặn ở đâu. Chủ dự án yêu cầu 30/12/2026: rút kinh nghiệm để không lặp lại.

Mỗi tệp trong kinh_nghiem/ là một danh sách, tên <năm-tháng>-<mã tài khoản>.json. Bài học chỉ có giá trị khi có người đọc đúng lúc: ban-cat/ai_lam.py tự in các bài khớp với tệp sắp sửa, ban-cat/kinh_nghiem.py tìm theo từ.
Tệp này không nạp gì của phần mềm, để lệnh ở kho mã chạy được mà không cần mở CRM."""
import functools
import json
import os
import re
import unicodedata

NOI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kinh_nghiem')
MANG = {'quy_trinh': 'Quy trình, phối hợp', 'git': 'Đưa bản lên', 'kiem': 'Kiểm trước khi lên', 'ma': 'Viết phần mềm', 'du_lieu': 'Dữ liệu', 'bao_mat': 'Bảo mật', 'giao_dien': 'Giao diện', 'hieu': 'Hiểu yêu cầu', 'kinh_doanh': 'Bán hàng, nội dung'}
CHAN = {'kiem': 'Máy tự chặn', 'quy_tac': 'Có quy tắc, phải nhớ', 'chua': 'Chưa có gì chặn'}  # mạnh trước
CHO = {'quan_ly': 'Người quản lý', 'ky_thuat': 'Đội kỹ thuật, agent', 'kinh_doanh': 'Bán hàng, nội dung, quảng cáo'}  # bài này ai cần đọc
KHI = {'so': 'Khi xem con số', 'duyet': 'Khi duyệt', 'giao': 'Khi giao việc', 'ban': 'Khi bán hàng'}  # lời nhắc cho Chủ hệ thống, xếp theo lúc cần tới
DAI = {'loi': 400, 'goc': 400, 'lam': 400}
TK = ('qt', 'lc', 'th')


def bo_dau(s):
    return ''.join(c for c in unicodedata.normalize('NFD', str(s).lower().replace('đ', 'd')) if not unicodedata.combining(c))


def loi_bai(d):
    """Bài này sai chỗ nào, '' nếu đúng."""
    if not isinstance(d, dict):
        return 'không phải một bài'
    if not re.fullmatch(r'kn-[a-z0-9-]{3,40}', str(d.get('id'))) or d.get('tk') not in TK or d.get('mang') not in MANG:
        return 'sai id, tk hoặc mang'
    for k, n in DAI.items():
        if not isinstance(d.get(k), str) or not 10 <= len(d[k].strip()) <= n:
            return f'{k} phải là câu từ 10 tới {n} chữ'
    if not isinstance(d.get('ten'), str) or not 8 <= len(d['ten'].strip()) <= 90:
        return 'ten là một câu ngắn từ 8 tới 90 chữ, người không biết mã cũng hiểu'
    if not isinstance(d.get('cho'), list) or not d['cho'] or not set(d['cho']) <= set(CHO):
        return 'cho phải là danh sách người cần đọc: ' + ', '.join(CHO)
    u = d.get('chu')
    if u is not None and (not isinstance(u, dict) or u.get('khi') not in KHI or not isinstance(u.get('cau'), str) or not 20 <= len(u['cau']) <= 110 or re.search(r'[_/`]|\.(py|js|json|md)\b|\b(agent|main|git|API|commit)\b', u['cau'])):
        return 'chu phải là {khi: so|duyet|giao|ban, cau}, câu từ 20 tới 110 chữ, không có tên tệp hay chữ nghề'
    c = d.get('chan')
    if not isinstance(c, dict) or c.get('loai') not in CHAN or not isinstance(c.get('noi'), str) or (c['loai'] != 'chua') != bool(c['noi'].strip()):
        return 'chan phải là {loai: kiem|quy_tac|chua, noi}, có chặn thì phải nêu nơi'
    if not isinstance(d.get('lan'), list) or not d['lan'] or any(not re.fullmatch(r'\d{4}-\d\d-\d\d', str(n)) for n in d['lan']) or d['lan'] != sorted(d['lan']):
        return 'lan phải là danh sách ngày đã gặp, cũ trước'
    if not isinstance(d.get('tu'), list) or not d['tu'] or any(not isinstance(t, str) or len(t) < 2 for t in d['tu']):
        return 'tu phải có ít nhất một từ khóa hoặc đầu đường dẫn tệp'
    return '' if isinstance(d.get('so', []), list) else 'so phải là danh sách mã dòng trong Sổ yêu cầu'


@functools.lru_cache(1)
def doc():
    """Mọi bài. Chưa chặn đứng trước, rồi tới bài lặp nhiều lần. Bài sai khuôn thì bỏ, bài kiểm bắt ở kho mã."""
    ra, da = [], set()
    for t in sorted(os.listdir(NOI)) if os.path.isdir(NOI) else []:
        if t.endswith('.json'):
            try:
                with open(os.path.join(NOI, t), encoding='utf-8') as f:
                    ds = json.load(f)
            except (OSError, ValueError):
                continue
            for d in ds if isinstance(ds, list) else []:
                if not loi_bai(d) and d['id'] not in da:
                    da.add(d['id'])
                    ra.append({'so': [], **d, '_tim': bo_dau(' '.join((d['ten'], d['loi'], d['goc'], d['lam'], d['chan']['noi'], *d['tu'])))})
    muc = list(CHAN)
    return sorted(ra, key=lambda d: (-muc.index(d['chan']['loai']), -len(d['lan']), d['lan'][-1], d['id']))


def khop(tep=(), tu=''):
    """Bài liên quan tới các tệp sắp sửa hoặc các từ. Từ khóa có dấu gạch chéo hay dấu chấm là đầu, đuôi đường dẫn."""
    chu = bo_dau(tu).split()
    return [d for d in doc() if any(('/' in t or '.' in t) and (f.startswith(t) or f.endswith(t)) for t in d['tu'] for f in tep) or chu and all(c in d['_tim'] for c in chu)]


def in_ra(ds, toi_da=6):
    return '\n'.join(f"- {d['ten']}. {d['loi']}\n  Lần sau: {d['lam']}{'' if d['chan']['loai'] == 'kiem' else ' (máy chưa chặn, phải tự nhớ)'}" for d in ds[:toi_da])
