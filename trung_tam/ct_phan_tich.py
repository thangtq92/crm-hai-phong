"""Từ bản đồ mã (ct_quet.py) và lịch sử git (ct_git.json) tìm chỗ nên tối ưu. Mỗi phép: chỗ nào, vì sao đáng làm, làm thế nào.
Không chấm điểm chung: mỗi con số đều đếm được và bấm ra đúng tệp. 'Nên làm trước' xếp theo tệp vừa dài, vừa hay sửa, vừa nhiều nơi dựa vào."""
import collections
import json
import os

DAI, HAM_DAI, NHIEU_NOI, HAY_SUA, CUNG_SUA, NHIEU_GHI, HAY_LOI = 300, 80, 25, 12, 6, 5, 5
TOI_DA = 60
GIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ct_git.json')
VAI = (('dev', 'Dev'), ('leader', 'Leader'), ('ba', 'BA'), ('qa', 'QA, Tester'), ('qc', 'QC'))
# k: (tên, mức, vai cần xem, vì sao, làm thế nào). Phép 'song' lấy số lúc phần mềm chạy, tính ở cau_truc_song.py
PHEP = {
    'can_thu': ('Chức năng cần thử lại ở bản này', 'xem', 'qa leader ba', 'Tệp của chức năng này vừa đổi so với bản đang chạy lúc chuẩn bị.', 'Thử theo thứ tự trên xuống, chức năng đổi nhiều tệp trước.'),
    'chua_kiem': ('Đường API chưa có phép kiểm', 'canh', 'qa qc dev', 'Sửa hỏng đường này thì máy không báo, chỉ người dùng phát hiện.', 'Viết phép kiểm cho đường ghi dữ liệu trước, đường chỉ đọc sau.'),
    'hay_loi': ('Tệp hay phải sửa lỗi', 'canh', 'qa leader', 'Lỗi thường quay lại đúng chỗ đã từng lỗi.', 'Thêm phép kiểm cho từng lỗi đã sửa ở tệp này, và thử kỹ mỗi khi nó đổi.'),
    'ham_thua': ('Hàm không nơi nào gọi', 'canh', 'dev leader', 'Mã chết vẫn tốn công đọc, dễ hiểu nhầm là đang chạy.', 'Bỏ hàm rồi chạy trọn bộ kiểm. Tên không xuất hiện ở bất kỳ tệp nào khác.'),
    'css_thua': ('Kiểu giao diện không ai dùng', 'xem', 'dev', 'Trang tải thừa, và sửa giao diện dễ sửa nhầm chỗ không tác dụng.', 'Bỏ dòng kiểu đó, mở lại màn liên quan để nhìn.'),
    'api_thua': ('Đường API không màn nào gọi', 'xem', 'dev leader', 'Mã không ai dùng vẫn phải giữ an toàn và vẫn phải kiểm.', 'Xem có chương trình ngoài nào gọi không. Không có thì bỏ.'),
    'mo_coi': ('Tệp không tệp nào gọi', 'xem', 'dev', 'Có thể là phần cũ còn sót.', 'Xem có chạy riêng hay được nạp theo tên không. Không thì bỏ.'),
    'trung': ('Hàm chép giống hệt nhau', 'canh', 'dev', 'Sửa một chỗ mà quên chỗ kia thì hai màn ra hai kết quả.', 'Giữ một hàm ở lớp dùng chung, các nơi còn lại gọi vào.'),
    'lap': ('Hỏi dữ liệu trong vòng lặp', 'canh', 'dev qc', 'Càng nhiều đơn, nhiều khách thì càng chậm, vì hỏi từng dòng một.', 'Lấy cả lô bằng một câu, rồi ghép trong bộ nhớ. Vòng lặp chỉ vài phần tử cố định thì để nguyên.'),
    'vong': ('Tệp gọi vòng nhau', 'canh', 'dev leader', 'Sửa một tệp phải hiểu cả vòng, và thứ tự nạp sai là phần mềm không mở được.', 'Dời phần hai bên cùng cần sang một tệp ở lớp trong.'),
    'nguoc': ('Nghiệp vụ gọi ngược ra đường API', 'canh', 'dev', 'Phép tính dính vào màn hình nên không dùng lại được ở nơi khác.', 'Dời hàm đang cần từ tệp api_ vào tệp nghiệp vụ, tệp api_ gọi lại nó.'),
    'nong': ('Tệp dài mà sửa liên tục', 'canh', 'leader dev', 'Đây là chỗ tốn công nhất và dễ sinh lỗi nhất.', 'Tách phần hay sửa ra tệp riêng trước mọi chỗ khác.'),
    'cung': ('Hai tệp luôn phải sửa cùng nhau', 'xem', 'leader dev', 'Không gọi nhau mà lần nào cũng sửa cả hai, nghĩa là chung một quy tắc nằm ở hai nơi.', 'Tìm quy tắc chung đó và đặt vào một chỗ.'),
    'dai': (f'Tệp dài quá {DAI} dòng', 'xem', 'dev', 'Tệp càng dài càng khó tìm đúng chỗ, hai người dễ sửa đè nhau.', 'Tách theo từng việc khi có dịp sửa nhiều ở đó, đã có phép kiểm che trước.'),
    'ham_dai': (f'Hàm dài quá {HAM_DAI} dòng', 'xem', 'dev qa', 'Hàm làm nhiều việc một lúc thì khó kiểm và khó sửa.', 'Tách từng bước thành hàm nhỏ có tên rõ.'),
    'bang_im': ('Bảng ghi vào mà không nơi nào đọc', 'xem', 'ba dev', 'Dữ liệu lưu mà không màn nào hiện thì hoặc thừa, hoặc thiếu một báo cáo.', 'Hỏi lại nghiệp vụ: cần xem thì thêm chỗ hiện, không cần thì thôi ghi.'),
    'nhieu_ghi': (f'Bảng có từ {NHIEU_GHI} tệp cùng ghi', 'xem', 'ba leader qa', 'Nhiều nơi cùng sửa một dữ liệu thì khó biết con số cuối do ai đổi.', 'Gom việc ghi vào một tệp, nơi khác gọi vào. Khi thử, thử cả các chức năng cùng ghi.'),
    'chi_dang_nhap': ('Đường ghi dữ liệu không khai quyền ngay ở cửa', 'biet', 'qc ba', 'Ai đăng nhập cũng gọi tới được, việc chặn nằm bên trong hàm.', 'Đọc hàm xem đã chặn đúng người chưa. Chưa thì khai quyền ở đường API.'),
    'nut': (f'Tệp có từ {NHIEU_NOI} nơi dựa vào', 'biet', 'leader qa', 'Sửa sai ở đây là hỏng nhiều màn cùng lúc.', 'Không cần tách. Sửa ở đây thì chạy trọn bộ kiểm.')}

# Trông như thừa nhưng cố ý giữ, kèm lý do. Nằm ở tệp dữ liệu vì ghi tên vào mã thì bộ quét lại tưởng có nơi gọi. Hết lý do thì xóa dòng, bài kiểm chặn dòng cũ
with open(os.path.join(os.path.dirname(GIT), 'ct_giu.json'), encoding='utf-8') as _f:
    GIU = {(r['phep'], r['tep'], r['ten']): r['ly_do'] for r in json.load(_f)}

# Các đợt của kế hoạch tổng thể (ct_ke_hoach.py), đợt sau dựa vào đợt trước
DOT = {'luoi': ('chua_kiem', 'hay_loi'), 'don': ('ham_thua', 'css_thua', 'api_thua', 'mo_coi'), 'chieu': ('vong', 'nguoc'), 'chung': ('trung', 'cung'), 'du_lieu': ('nhieu_ghi', 'lap', 'bang_im'), 'tach': ('nong', 'dai', 'ham_dai')}
SO_DOT = {k: i for i, ks in enumerate(DOT.values(), 1) for k in ks}


def vong(canh):
    """Các vòng gọi nhau: nhóm tệp mà từ tệp nào cũng đi được tới mọi tệp còn lại (Tarjan, không đệ quy)."""
    ra, thu, thap, chong, tren, i = [], {}, {}, [], set(), 0
    for goc in sorted(canh):
        if goc in thu:
            continue
        viec = [(goc, iter(sorted(canh[goc])))]
        thu[goc] = thap[goc] = i
        i += 1
        chong.append(goc)
        tren.add(goc)
        while viec:
            v, tiep = viec[-1]
            for w in tiep:
                if w not in thu:
                    thu[w] = thap[w] = i
                    i += 1
                    chong.append(w)
                    tren.add(w)
                    viec.append((w, iter(sorted(canh.get(w, ())))))
                    break
                if w in tren:
                    thap[v] = min(thap[v], thu[w])
            else:
                viec.pop()
                if viec:
                    thap[viec[-1][0]] = min(thap[viec[-1][0]], thap[v])
                if thap[v] == thu[v]:
                    nhom = []
                    while True:
                        w = chong.pop()
                        tren.discard(w)
                        nhom.append(w)
                        if w == v:
                            break
                    if len(nhom) > 1:
                        ra.append(sorted(nhom))
    return ra


def doc_git():
    try:
        with open(GIT, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def thua(d):
    """Mã không ai dùng và truy vấn trong vòng lặp, từ ct_thua.tim."""
    lap = collections.defaultdict(list)
    for t, _, dg, _ in d['thua']['lap']:
        lap[t].append(dg)
    css = collections.defaultdict(list)
    for t, ten, dg, _ in d['thua']['css']:
        css[t].append(f'{ten} ({dg})')
    return {'ham_thua': [dict(tep=t, so=dai, ct=f'{ten}, dòng {dg}') for t, ten, dg, dai in d['thua']['ham'] + d['thua']['js']],
            'css_thua': [dict(tep=t, so=len(ds), ct=', '.join(ds[:12])) for t, ds in css.items()],
            'lap': [dict(tep=t, so=len(ds), ct='Dòng ' + ', '.join(map(str, ds[:12]))) for t, ds in lap.items()]}


def nghiep_vu(d):
    """Bảng dữ liệu và quyền, nhìn từ phía nghiệp vụ."""
    doc, ghi = collections.defaultdict(set), collections.defaultdict(set)
    for a, b, loai, _ in d['day']:
        if loai in ('doc', 'ghi'):
            (doc if loai == 'doc' else ghi)[b].add(a)
    gon = lambda ds: ', '.join(sorted(os.path.basename(t) for t in ds)[:8])  # noqa: E731
    return {'bang_im': [dict(tep=d['bang'][b], so=len(ds), ct=f"{b.removeprefix('tt:')}, ghi ở {gon(ds)}") for b, ds in ghi.items() if not doc[b] and b in d['bang'] and b.removeprefix('tt:') not in d['chu']],
            'nhieu_ghi': [dict(tep=d['bang'][b], so=len(ds), ct=f"{b.removeprefix('tt:')}: {gon(ds)}") for b, tat in ghi.items() if len(ds := {t for t in tat if not os.path.basename(t).startswith('mau')}) >= NHIEU_GHI and b in d['bang']],
            'chi_dang_nhap': [dict(tep=v['tep'], so=v['dong'], ct=k.split(' ', 1)[1]) for k, v in d['chay'].items() if ' POST ' in k and not v['ai'] and 'ghi' in v['bang'].values()]}


def can_thu(d, git):
    """Phần cho người thử: bản này đụng chức năng nào, đường nào chưa có phép kiểm, tệp nào hay lỗi."""
    doi, kiem = set(git.get('doi', [])), git.get('kiem')
    thu = []
    for m in d['man']:
        cua = tep_cua(d, m) & doi
        if cua:
            thu.append(dict(tep=m['tep'], so=len(cua), ct=f"{m['ten']}: " + ', '.join(sorted(os.path.basename(t) for t in cua)[:8]), man=m['id'], vung=m['vung']))
    chua = [] if kiem is None else [dict(tep=t, so=2 if c == 'POST' else 1, ct=f'{c} {p}, dòng {dg}') for c, p, t, dg, _ in d['duong'] if p not in kiem]
    return {'can_thu': thu, 'chua_kiem': chua, 'hay_loi': [dict(tep=t, so=v[1], ct=f'{v[0]} lần sửa, trong đó {v[1]} lần sửa lỗi') for t, v in git.get('tep', {}).items() if v[1] >= HAY_LOI and t in d['tep']]}


def khoa_duong(d, m, p):
    """Các dòng trong `chay` của đường p khi màn m gọi."""
    return [k for v in dict.fromkeys((m['vung'], 'tt' if m['vung'] == 'tt' else 'loi')) for c in ('GET', 'POST') if (k := f'{v} {c} {p}') in d['chay']]


def tep_cua(d, m):
    """Mọi tệp một chức năng chạy qua."""
    ra = set(m['js'])
    for p in m['duong']:
        for k in khoa_duong(d, m, p):
            ra |= {d['chay'][k]['tep'], *d['chay'][k]['qua']}
    return ra


def mang(d):
    """Chia tệp và bảng về mảng nghiệp vụ theo màn dùng nó nhiều nhất, rồi đếm mảng nào nói chuyện với mảng nào.
    {'ten': [...], 'cua': {tệp hoặc bảng: số thứ tự mảng}, 'o': [[từ, tới, lần gọi, lần đọc, lần ghi]]}"""
    dem = collections.defaultdict(collections.Counter)
    for m in d['man']:
        if m['nhom'] not in ('Khác', 'Dùng chung nhiều màn'):
            for t in tep_cua(d, m):
                dem[t][m['nhom']] += 3 if t in m['js'] else 1
    cua = {t: (c[0][0] if (c := dem[t].most_common(1)) and c[0][1] * 2 > sum(dem[t].values()) else 'Dùng chung' if dem[t] or x['lop'] == 'man' else 'Chạy nền, tiện ích') for t, x in d['tep'].items()}
    chu = collections.defaultdict(collections.Counter)
    for a, b, loai, _ in d['day']:
        if loai in ('doc', 'ghi') and b in d['bang']:
            chu[b][cua[a]] += 3 if loai == 'ghi' else 1
    cua |= {b: c.most_common(1)[0][0] for b, c in chu.items()}
    ten = [n for n in dict.fromkeys([*d['thu_tu'], 'Dùng chung', 'Chạy nền, tiện ích']) if n in set(cua.values())]
    o = collections.defaultdict(lambda: [0, 0, 0])
    for a, b, loai, _ in d['day']:
        if a in cua and b in cua and cua[a] != cua[b]:
            o[ten.index(cua[a]), ten.index(cua[b])][{'doc': 1, 'ghi': 2}.get(loai, 0)] += 1
    return dict(ten=ten, cua={t: ten.index(n) for t, n in cua.items()}, o=[[*k, *v] for k, v in sorted(o.items())])


def phan_tich(d, git):
    tep, sua = d['tep'], git.get('tep', {})
    toi = collections.defaultdict(set)
    canh = collections.defaultdict(set)
    for a, b, loai, _ in d['day']:
        if b in tep:
            toi[b].add(a)
    for a, b in d['dau']:
        canh[a].add(b)
    nhac = set(d['nhac'])
    lan = {t: sua.get(t, [0])[0] for t in tep}
    ra = {k: [] for k in PHEP}
    ra['vong'] = [dict(tep=n[0], so=len(n), ct=', '.join(n[1:9]), het=n) for n in sorted(vong(canh), key=len, reverse=True)]
    # Trung tâm đặt đường API ngay cạnh nghiệp vụ, nên quy tắc này chỉ xét tệp mang tên api_
    ra['nguoc'] = [dict(tep=a, so=n, ct=b) for a, b, loai, n in d['day'] if loai == 'nap' and os.path.basename(b).startswith('api_') and not os.path.basename(a).startswith('api_') and tep[a]['duong'] == 0]
    giong = collections.defaultdict(list)
    for t, ds in d['ham'].items():
        for ten, dong, dai, dau in ds:
            if dau:
                giong[dau].append((t, ten, dong, dai))
            if dai > HAM_DAI:
                ra['ham_dai'].append(dict(tep=t, so=dai, ct=f'{ten}, dòng {dong}'))
    ra['trung'] = [dict(tep=n[0][0], so=n[0][3] * (len(n) - 1), ct=f'{n[0][1]}, dòng {n[0][2]}. Giống ở ' + ', '.join(f'{t}:{g}' for t, _, g, _ in n[1:5])) for n in giong.values() if len(n) > 1]
    for t, x in tep.items():
        if x['dong'] > DAI:
            ra['dai'].append(dict(tep=t, so=x['dong'], ct=f"{x['ham']} hàm" if t.endswith('.py') else ''))
        if lan[t] >= HAY_SUA and x['dong'] > DAI:
            ra['nong'].append(dict(tep=t, so=lan[t], ct=f"{x['dong']} dòng, {len(toi[t])} nơi dựa vào"))
        if len(toi[t]) >= NHIEU_NOI:
            ra['nut'].append(dict(tep=t, so=len(toi[t]), ct=f"{x['dong']} dòng"))
        if x['lop'] == 'trong' and not toi[t] and not t.endswith('__init__.py') and not x['duong'] and t not in nhac:
            ra['mo_coi'].append(dict(tep=t, so=x['dong'], ct=''))
    ra['api_thua'] = [dict(tep=t, so=dg, ct=f'{c} {p}') for c, p, t, dg, n in d['duong'] if not n]
    noi = {frozenset((a, b)) for a, b, *_ in d['day']}
    ra['cung'] = [dict(tep=a, so=n, ct=b, het=[a, b]) for a, b, n in git.get('cap', []) if n >= CUNG_SUA and a in tep and b in tep and frozenset((a, b)) not in noi]
    ra |= thua(d) | nghiep_vu(d) | can_thu(d, git)
    for k in {g[0] for g in GIU}:
        ra[k] = [r for r in ra[k] if (k, r['tep'], r['ct'].split(', dòng')[0]) not in GIU]
    phep, het = [], {k: sorted({t for r in ds for t in r.pop('het', [r['tep']])}) for k, ds in ra.items()}  # mọi tệp, kể cả ngoài TOI_DA dòng hiện
    for k, (ten, muc, vai, vi, lam) in PHEP.items():
        ds = sorted(ra[k], key=lambda r: (-r['so'], r['tep']))
        phep.append(dict(k=k, ten=ten, muc=muc if ds else 'tot', vai=vai.split(), vi=vi, lam=lam, so=len(ds), ds=ds[:TOI_DA]))
    # Nên làm trước: ba lý do nhân với nhau, tệp nào thiếu hẳn một lý do thì không lên đầu
    dau = sorted((t for t in tep if tep[t]['dong'] > DAI), key=lambda t: -(tep[t]['dong'] / DAI) * (1 + lan[t]) * (1 + len(toi[t]) / 10))[:5]
    return phep, het, [dict(tep=t, dong=tep[t]['dong'], sua=lan[t], noi=len(toi[t])) for t in dau]


def dung(d):
    """Gói gọn cho màn hình: bỏ phần chỉ dùng để tính."""
    git = doc_git()
    phep, het, truoc = phan_tich(d, git)
    dai = {t: sorted(((n, g, x) for n, g, x, _ in ds if x > HAM_DAI), key=lambda r: -r[2])[:6] for t, ds in d['ham'].items()}
    kiem = git.get('kiem') or {}
    return dict(man=d['man'], chung=d['chung'], thu_tu=d['thu_tu'], mang=mang(d), chay={k: v | {'kiem': kiem.get(k.split(' ', 2)[2], [])} for k, v in d['chay'].items()},
                thua=sum(r['so'] for p in phep if p['k'] == 'ham_thua' for r in p['ds']) + len(d['thua']['css']), tep=d['tep'], day=d['day'], bang=d['bang'], duong=d['duong'], phep=phep, het=het, truoc=truoc, chu=sorted(d['chu']), ham_dai={t: v for t, v in dai.items() if v})
