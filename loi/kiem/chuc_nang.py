"""Hộp Tìm chức năng (js/chuc-nang.js) và menu tự gập: lối tắt nào cũng trỏ tới màn, thẻ có thật; quyền là quyền có thật."""
import glob
import os
import re

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MAN = re.compile(r"App\.page\(\s*(?:'([a-z0-9-]+)'|(MAN)\b)")
_DONG = re.compile(r"^    '([a-z0-9-]+)': \[(.*)\],$", re.M)
_PHU = re.compile(r"\['([^']+)', '([^']+)'(?:, '([^']*)')?(?:, '([^']*)')?\]")
_CUNG = {'phong-marketing': {'pmk'}}  # tệp khai màn: các họ tệp vẽ thẻ của màn đó
_MAY = {'san-xuat': 'loi/crm/dv_sx.py'}  # màn lấy danh sách thẻ từ máy chủ
_NOI = {'PHU_DA': ('loi/web/js', 'du_an/*/web/js'), 'PHU_TT': ('loi/web/js', 'trung_tam/web/js')}


def _doc(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def _man(noi):
    """{mã màn: tên tệp khai màn đó} và {tên tệp: chữ} của một khu."""
    chu = {os.path.basename(p)[:-3]: _doc(p) for n in noi for p in sorted(glob.glob(os.path.join(GOC, *n.split('/'), '*.js')))}
    chu.pop('chuc-nang', None)
    return {m[1] or re.search(r"\bMAN = '([a-z0-9-]+)'", s)[1]: t for t, s in chu.items() for m in _MAN.finditer(s)}, chu


def danh_muc(js):
    """{khu: {màn: [(tên, tham số, quyền)]}} đọc từ hai hằng PHU_DA, PHU_TT."""
    ra = {}
    for khu in _NOI:
        khoi = js.split(f'const {khu} = {{', 1)[1].split('\n  };', 1)[0]
        ra[khu] = {m: [(a, b, d) for a, b, _, d in _PHU.findall(ds)] for m, ds in _DONG.findall(khoi)}
    return ra


def sai(khu, muc):
    """Lối tắt trỏ tới màn không có, hoặc giá trị thẻ không thấy ở tệp của màn và các tệp cùng họ tên."""
    man, chu = _man(_NOI[khu])
    ra = [f'{khu} không có màn {m}' for m in muc if m not in man]
    for m, ds in muc.items():
        if m not in man:
            continue
        ho = {man[m], m, man[m].split('-')[0]} | _CUNG.get(man[m], set())
        gan = ''.join(s for t, s in chu.items() if any(t == h or t.startswith(h + '-') for h in ho)) + (_doc(os.path.join(GOC, *_MAY[m].split('/'))) if m in _MAY else '')
        for ten, q, _ in ds:
            for k, v in (c.split('=', 1) for c in q.split('&')):
                co_khoa = re.search(rf"\bq\.{k}\b|\{{[^}}]*\b{k}\b[^}}]*\}} = q\b", gan)
                if not co_khoa or not re.search(rf"(['\"`]){re.escape(v)}\1|[{{,\s]{re.escape(v)}:|\[{re.escape(v)},", gan):
                    ra.append(f'{m}?{k}={v} ({ten})')
    return ra


def kiem(t):
    ok, js = t.ok, _doc(os.path.join(GOC, 'loi', 'web', 'js', 'chuc-nang.js'))
    muc = danh_muc(js)
    dem = js.split('const gon =', 1)[0].count("', '")
    ok('đọc được danh mục của hai khu', all(len(v) > 10 and all(v.values()) for v in muc.values()) and dem > 100, {k: len(v) for k, v in muc.items()})
    for khu, v in muc.items():
        s = sai(khu, v)
        ok(f'{khu}: lối tắt nào cũng mở đúng màn, đúng thẻ', not s, s)
    ok('phép soát bắt được lối tắt hỏng', len(sai('PHU_DA', {'khong-co': [('x', 'tab=y', '')], 'san-pham': [('x', 'tab=khong-co-the-nay', '')]})) == 2)
    trung = [m for v in muc.values() for m, ds in v.items() if len({a for a, _, _ in ds}) < len(ds) or len({b for _, b, _ in ds}) < len(ds)]
    ok('một màn không có hai lối tắt trùng tên, trùng chỗ', not trung, trung)
    ma = _doc(os.path.join(GOC, 'loi', 'crm', 'quyen.py')) + _doc(os.path.join(GOC, 'loi', 'crm', 'dv_quyen.py')) + ''.join(_doc(p) for p in glob.glob(os.path.join(GOC, 'du_an', '*', 'du_an.json')))
    la = [q for ds in muc['PHU_DA'].values() for _, _, q in ds if q and q != 'quanly' and f"'{q}'" not in ma and f'"{q}"' not in ma]
    ok('quyền khai ở lối tắt là quyền có thật', not la, la)

    hay = re.findall(r"'([a-z0-9-]+)': '", js.split('const HAY_GO = {', 1)[1].split('};', 1)[0])
    co = set(_man(_NOI['PHU_DA'])[0]) | set(_man(_NOI['PHU_TT'])[0])
    ok('chữ hay gõ khai cho màn có thật, mỗi màn một dòng', len(hay) == len(set(hay)) and not set(hay) - co, [h for h in hay if h not in co or hay.count(h) > 1])

    # ---- Menu dài tự gập, vào màn nào thì nhóm đó mở ----
    loi, khung = _doc(os.path.join(GOC, 'loi', 'web', 'js', 'core.js')), _doc(os.path.join(GOC, 'loi', 'web', 'js', 'khung-app.js'))
    for ten, noi in (('dự án', 'loi'), ('Trung tâm', 'trung_tam')):
        k = _doc(os.path.join(GOC, noi, 'web', 'js', 'khoi-dong.js'))
        ok(f'{ten}: có nút Tìm chức năng, menu tự gập, nhóm của màn đang mở tự bung', all(x in k for x in ('data-chuc-nang', 'App.moChucNang = ', 'MenuGap.san(', 'MenuGap.theo(')))
    ok('người đã tự gập, mở nhóm thì giữ theo người đó', "nho.lay('nhom-dong') == null" in loi.split('theo(id)', 1)[1].split('\n', 1)[0])
    ok('Ctrl K không giành phím của màn đã dùng phím đó', '!e.defaultPrevented' in khung and "$('dialog[open]')" in khung)


kiem.dich_vu = True
