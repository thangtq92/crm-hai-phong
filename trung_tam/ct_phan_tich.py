"""Từ bản đồ mã (ct_quet.py) và lịch sử git (ct_git.json) tìm chỗ nên tối ưu. Mỗi phép: chỗ nào, vì sao đáng làm, làm thế nào.
Không chấm điểm chung: mỗi con số đều đếm được và bấm ra đúng tệp. 'Nên làm trước' xếp theo tệp vừa dài, vừa hay sửa, vừa nhiều nơi dựa vào."""
import collections
import json
import os

DAI, HAM_DAI, NHIEU_NOI, HAY_SUA, CUNG_SUA = 300, 80, 25, 12, 6
TOI_DA = 60
GIT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ct_git.json')
# k: (tên, mức, vì sao, làm thế nào)
PHEP = {
    'vong': ('Tệp gọi vòng nhau', 'canh', 'Sửa một tệp phải hiểu cả vòng, và thứ tự nạp sai là phần mềm không mở được.', 'Dời phần hai bên cùng cần sang một tệp ở lớp trong.'),
    'nguoc': ('Nghiệp vụ gọi ngược ra đường API', 'canh', 'Phép tính dính vào màn hình nên không dùng lại được ở nơi khác.', 'Dời hàm đang cần từ tệp api_ vào tệp nghiệp vụ, tệp api_ gọi lại nó.'),
    'trung': ('Hàm chép giống hệt nhau', 'canh', 'Sửa một chỗ mà quên chỗ kia thì hai màn ra hai kết quả.', 'Giữ một hàm ở lớp dùng chung, các nơi còn lại gọi vào.'),
    'dai': (f'Tệp dài quá {DAI} dòng', 'xem', 'Tệp càng dài càng khó tìm đúng chỗ, hai người dễ sửa đè nhau.', 'Tách theo từng việc khi có dịp sửa nhiều ở đó, đã có phép kiểm che trước.'),
    'ham_dai': (f'Hàm dài quá {HAM_DAI} dòng', 'xem', 'Hàm làm nhiều việc một lúc thì khó kiểm và khó sửa.', 'Tách từng bước thành hàm nhỏ có tên rõ.'),
    'nong': ('Tệp dài mà sửa liên tục', 'canh', 'Đây là chỗ tốn công nhất và dễ sinh lỗi nhất.', 'Tách phần hay sửa ra tệp riêng trước mọi chỗ khác.'),
    'cung': ('Hai tệp luôn phải sửa cùng nhau', 'xem', 'Không gọi nhau mà lần nào cũng sửa cả hai, nghĩa là chung một quy tắc nằm ở hai nơi.', 'Tìm quy tắc chung đó và đặt vào một chỗ.'),
    'nut': (f'Tệp có từ {NHIEU_NOI} nơi dựa vào', 'biet', 'Sửa sai ở đây là hỏng nhiều màn cùng lúc.', 'Không cần tách. Sửa ở đây thì chạy trọn bộ kiểm.'),
    'api_thua': ('Đường API không màn nào gọi', 'xem', 'Mã không ai dùng vẫn phải giữ an toàn và vẫn phải kiểm.', 'Xem có chương trình ngoài nào gọi không. Không có thì bỏ.'),
    'mo_coi': ('Tệp không tệp nào gọi', 'xem', 'Có thể là phần cũ còn sót.', 'Xem có chạy riêng hay được nạp theo tên không. Không thì bỏ.')}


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
    ra['vong'] = [dict(tep=n[0], so=len(n), ct=', '.join(n[1:9])) for n in sorted(vong(canh), key=len, reverse=True)]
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
            ra['dai'].append(dict(tep=t, so=x['dong'], ct=f"{x['ham']} hàm"))
        if lan[t] >= HAY_SUA and x['dong'] > DAI:
            ra['nong'].append(dict(tep=t, so=lan[t], ct=f"{x['dong']} dòng, {len(toi[t])} nơi dựa vào"))
        if len(toi[t]) >= NHIEU_NOI:
            ra['nut'].append(dict(tep=t, so=len(toi[t]), ct=f"{x['dong']} dòng"))
        if x['lop'] == 'trong' and not toi[t] and not t.endswith('__init__.py') and not x['duong'] and t not in nhac:
            ra['mo_coi'].append(dict(tep=t, so=x['dong'], ct=''))
    ra['api_thua'] = [dict(tep=t, so=dg, ct=f'{c} {p}') for c, p, t, dg, n in d['duong'] if not n]
    noi = {frozenset((a, b)) for a, b, *_ in d['day']}
    ra['cung'] = [dict(tep=a, so=n, ct=b) for a, b, n in git.get('cap', []) if n >= CUNG_SUA and a in tep and b in tep and frozenset((a, b)) not in noi]
    phep = []
    for k, (ten, muc, vi, lam) in PHEP.items():
        ds = sorted(ra[k], key=lambda r: (-r['so'], r['tep']))
        phep.append(dict(k=k, ten=ten, muc=muc if ds else 'tot', vi=vi, lam=lam, so=len(ds), ds=ds[:TOI_DA]))
    # Nên làm trước: ba lý do nhân với nhau, tệp nào thiếu hẳn một lý do thì không lên đầu
    dau = sorted((t for t in tep if tep[t]['dong'] > DAI), key=lambda t: -(tep[t]['dong'] / DAI) * (1 + lan[t]) * (1 + len(toi[t]) / 10))[:5]
    return phep, [dict(tep=t, dong=tep[t]['dong'], sua=lan[t], noi=len(toi[t])) for t in dau]


def dung(d):
    """Gói gọn cho màn hình: bỏ phần chỉ dùng để tính."""
    git = doc_git()
    phep, truoc = phan_tich(d, git)
    dai = {t: sorted(((n, g, x) for n, g, x, _ in ds if x > HAM_DAI), key=lambda r: -r[2])[:6] for t, ds in d['ham'].items()}
    return dict(tep=d['tep'], day=d['day'], bang=d['bang'], duong=d['duong'], phep=phep, truoc=truoc, ham_dai={t: v for t, v in dai.items() if v})
