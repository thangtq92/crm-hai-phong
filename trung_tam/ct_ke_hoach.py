"""Kế hoạch tái cấu trúc tổng thể: gom mọi chỗ nên sửa của cả hệ thống thành các đợt nối nhau, đợt sau dựa vào đợt trước. Duyệt là duyệt cả gói.
Không giao sửa lẻ từng tệp: tệp dính nhau nằm chung một cụm, tệp gốc nhiều nơi dựa vào làm riêng và làm sau cùng của đợt."""
import collections
import hashlib
import os

from . import ct_phan_tich as P, ct_sua as X, so_yeu_cau as S, yc_duyet as Y, yc_sua as YS
from .cau_truc import _co
from .nen import Loi, route

# (mã, tên, mục tiêu, vì sao ở vị trí này, điều kiện để sang đợt sau)
DOT = (
    ('luoi', 'Dựng lưới an toàn', 'Đường ghi dữ liệu và tệp hay lỗi đều có phép kiểm. Chụp lại số đang chạy để đối chiếu.', 'Chưa có phép kiểm mà dời mã thì hỏng cũng không biết. Đợt này không đổi cách chạy.', 'Mọi đường ghi mà các đợt sau đụng tới đã có phép kiểm.'),
    ('don', 'Dọn mã thừa', 'Bỏ phần không ai dùng.', 'Bớt mã trước thì các đợt sau ít thứ phải dời hơn.', 'Không còn hàm, kiểu, đường API thừa chưa rõ lý do giữ.'),
    ('chieu', 'Gỡ vòng, đưa về một chiều', 'Màn hình gọi vào nghiệp vụ, không gọi ngược.', 'Còn gọi vòng thì tách tệp nào cũng kéo theo cả vòng.', 'Không còn vòng và không còn gọi ngược.'),
    ('chung', 'Gom phần dùng chung', 'Mỗi quy tắc nằm ở một nơi.', 'Phải có lớp trong một chiều rồi mới có chỗ đúng để đặt phần chung.', 'Không còn hàm chép giống nhau, kết quả các màn không đổi.'),
    ('du_lieu', 'Gom việc đọc, ghi dữ liệu', 'Mỗi bảng có một nơi giữ việc ghi, câu hỏi lấy theo lô.', 'Dựa vào phần chung vừa gom. Làm trước khi tách tệp để khỏi dời câu lệnh hai lần.', 'Số liệu trước và sau khớp nhau, đường chậm không chậm thêm.'),
    ('tach', 'Tách tệp và hàm lớn', 'Tệp gọn theo từng việc.', 'Làm sau cùng vì lúc này ranh giới đã rõ, mỗi tệp chỉ phải tách một lần.', 'Tệp hay sửa về dưới mức dài, trọn bộ kiểm đạt.'))
CHUNG = ('Cả kế hoạch là một gói, làm đúng thứ tự. Đợt trước chưa đạt điều kiện thì không mở đợt sau.',
         'Trong một đợt, mỗi cụm tệp dính nhau sửa trọn trong một bản. Không để cụm dở dang trên trang chính.',
         'Tệp gốc nhiều nơi dựa vào làm riêng một bản, sau các cụm khác của đợt.',
         'Giữ nguyên cách chạy, dạng trả về và dữ liệu. Không lồng tính năng mới vào bản tái cấu trúc.',
         'Trước khi lên: trọn bộ kiểm của mọi dự án, thử tấn công, mở lại các chức năng bị ảnh hưởng.',
         'Lên rồi theo dõi Báo cáo ổn định một ngày. Có lỗi mới thì lùi về bản trước, tìm ra nguyên nhân mới đi tiếp.')
_nho = {}


def _cum(d, teps):
    """Nhóm tệp gọi thẳng nhau, không nối qua tệp gốc. Trong cụm: tệp ít gọi ra ngoài đứng trước, là lớp trong."""
    ke = collections.defaultdict(set)
    for a, b, *_ in d['day']:
        if a in teps and b in teps and a != b:
            ke[a].add(b)
            ke[b].add(a)
    ra, da = [], set()
    for goc in sorted(teps):
        if goc in da:
            continue
        cum, cho = set(), [goc]
        while cho:
            t = cho.pop()
            if t not in cum:
                cum.add(t)
                cho += ke[t] - cum
        da |= cum
        ra.append(sorted(cum, key=lambda t: (d['tep'][t]['goi'], t)))
    return sorted(ra, key=lambda c: (-len(c), c[0]))


def lap(d):
    """{dot, tong, luat, dau}. dau đổi khi nội dung đổi: người duyệt chỉ duyệt đúng bản mình đã đọc."""
    if _nho.get('d') is d:
        return _nho['kq']
    phep = {p['k']: p for p in d['phep']}
    cua = {(m['vung'], m['id']): (m['ten'], P.tep_cua(d, m)) for m in d['man']}
    dot, moi_tep, het_man, truoc = [], collections.Counter(), set(), ''
    for i, (ma, ten, dich, vi, qua) in enumerate(DOT, 1):  # đợt đã sạch thì bỏ qua nhưng giữ số thứ tự
        viec = [dict(k=k, ten=phep[k]['ten'], lam=phep[k]['lam'], so=phep[k]['so']) for k in P.DOT[ma] if phep[k]['so']]
        if not viec:
            continue
        teps = {t for k in P.DOT[ma] for t in d['het'][k]} & set(d['tep'])
        chi_kiem = ma == 'luoi'  # chỉ viết phép kiểm, không đổi mã đang chạy
        goc = [] if chi_kiem else sorted((t for t in teps if d['tep'][t]['noi'] >= P.NHIEU_NOI), key=lambda t: d['tep'][t]['noi'])
        cum = [] if chi_kiem else _cum(d, teps - set(goc))
        man = {k for k, (_, ts) in cua.items() if ts & teps}
        het_man |= man
        moi_tep.update(teps)
        dot.append(dict(ma=ma, so=i, ten=ten, dich=dich, vi=vi, qua=qua, viec=viec, tep=len(teps), man=len(man), goc=goc, cum=[c for c in cum if len(c) > 1][:12], so_cum=sum(len(c) > 1 for c in cum), le=sum(len(c) == 1 for c in cum),
                        hoi=[] if chi_kiem else sorted(t for t in teps if X.HOI_TRUOC.search(t)), rui='thap' if chi_kiem else 'cao' if goc or len(man) * 2 > len(cua) else 'vua' if len(teps) > 8 else 'thap'))
        dot[-1]['chu'], truoc = _chu(dot[-1], truoc), f'{i} ({ten})'
    nhieu = [[t, n] for t, n in sorted(moi_tep.items(), key=lambda r: (-r[1], -d['tep'][r[0]]['noi'], r[0])) if n >= 3][:10]
    kq = dict(dot=dot, luat=CHUNG, nhieu=nhieu, tong=dict(tep=len(moi_tep), het_tep=len(d['tep']), man=len(het_man), het_man=len(cua)), dau=hashlib.sha256('\n'.join(x['chu'] for x in dot).encode()).hexdigest()[:16])
    _nho.update(d=d, kq=kq)
    return kq


def _chu(x, truoc):
    """Câu giao việc của một đợt, luôn nhắc nó nằm trong gói nào."""
    gon = lambda ds, m: ', '.join(ds[:m]) + (f' và {len(ds) - m} tệp nữa' if len(ds) > m else '')  # noqa: E731
    dau = [f'Tái cấu trúc tổng thể, đợt {x["so"]}/{len(DOT)}: {x["ten"]}.', f'Mục tiêu: {x["dich"]}', f'Chỉ bắt đầu khi đợt {truoc} đã lên và đạt điều kiện.' if truoc else 'Đây là đợt mở đầu.']
    dau += [f'- {v["ten"]} ({v["so"]} chỗ): {v["lam"]}' for v in x['viec']]
    cuoi = [f'Phạm vi: {x["tep"]} tệp, {x["man"]} chức năng chịu ảnh hưởng. Danh sách ở Cấu trúc mã, thẻ Kế hoạch tổng thể.']
    if x['cum']:
        cuoi.append('Cụm phải sửa trọn cùng nhau: ' + '; '.join(gon([os.path.basename(t) for t in c], 6) for c in x['cum'][:3]) + '.')
    if x['goc']:
        cuoi.append(f'Tệp gốc, làm riêng và sau cùng: {gon(x["goc"], 4)}.')
    if x['hoi']:
        cuoi.append(f'Hỏi chủ dự án trước khi đưa lên: {gon(x["hoi"], 4)}.')
    cuoi += [f'Xong khi: {x["qua"]}', 'Trước khi viết mã: đọc các tệp, trình cách chia bản của đợt. Giữ nguyên cách chạy và dạng trả về. Chạy trọn bộ kiểm mọi dự án và thử tấn công. Lên rồi theo dõi một ngày, có lỗi mới thì lùi bản.']
    chu = '\n'.join(dau + cuoi)
    if len(chu) > Y.DAI:
        raise ValueError(f'Câu giao việc đợt {x["ma"]} dài {len(chu)}')
    return chu


@route('GET', '/tt/api/cau-truc/ke-hoach', vai=('chu',))
def xem(x):
    """-> {dot: [...], luat, nhieu, tong, dau, giao, da: {mã đợt: {id, ma, tt, ten_tt}}}."""
    X.chan_khach()
    d, _ = _co()
    giao = S.duoc_xem(x.user)
    return lap(d) | dict(giao=giao, da={k[3:]: v for k, v in X.da_giao().items() if k.startswith('ke:')} if giao else {})


@route('POST', '/tt/api/cau-truc/ke-hoach', vai=('chu',))
def duyet(x):
    """{dau} -> {ids, ma, khoa_doc}. Duyệt cả gói: mỗi đợt một việc, đúng thứ tự, vào ngăn Chờ gọi Claude cùng lúc."""
    Y._quyen(x)
    X.chan_khach()
    d, _ = _co()
    k = lap(d)
    if x.body.get('dau') != k['dau']:
        raise Loi('Kế hoạch vừa đổi theo mã mới. Tải lại, đọc lại rồi duyệt', 409)
    if any(m.startswith('ke:') and v['tt'] != 'xong' for m, v in X.da_giao().items()):
        raise Loi('Kế hoạch trước chưa làm xong. Làm xong hoặc loại trừ các đợt đó ở Sổ yêu cầu rồi duyệt lại', 409)
    if not k['dot']:
        raise Loi('Không còn chỗ nào cần tái cấu trúc')
    ds = YS.them_nhieu(x.user['id'], [(t['chu'], 3, 'hang', f"{X.DAU}ke:{t['ma']}") for t in k['dot']])
    return dict(ids=[r['id'] for r in ds], ma=[r['ma'] for r in ds], khoa_doc=X.co_khoa(x))
