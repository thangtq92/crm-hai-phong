"""Chặn tệp mã dài thêm. Tệp mới không quá 300 dòng. Tệp cũ đã dài nằm ở moc_dai.json: chỉ được bớt, thêm quá 30 dòng so với mốc là hỏng.
Tách bớt xong thì chạy: python3 -X utf8 -B trung_tam/kiem/do_dai_kiem.py ghi   (chỉ hạ mốc hoặc bỏ tệp đã ngắn, không nâng, không thêm)"""
import json
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'moc_dai.json')
TRAN, CHO_THEM = 300, 30
NOI = ('loi', 'trung_tam', 'du_an', 'cong_api', 'huong-dan')  # mã chạy thật. Bài kiểm, công cụ nội bộ không tính


def dem():
    kq = {}
    for n in NOI:
        for d, con, tep in os.walk(os.path.join(GOC, n)):
            con[:] = [c for c in con if c not in ('kiem', 'ra', '__pycache__', 'landing') and not c.startswith('.')]
            for t in tep:
                if t.endswith(('.py', '.js', '.css')) and not t.endswith('_kiem.py') and not t.startswith('kiem_tra'):
                    with open(os.path.join(d, t), encoding='utf-8') as f:
                        so = sum(1 for _ in f)
                    if so > TRAN:
                        kq[os.path.relpath(os.path.join(d, t), GOC).replace(os.sep, '/')] = so
    return kq


def sai(that, moc):
    return [f'{t}: {n} dòng, tệp mới không quá {TRAN}, tách theo nghiệp vụ' if t not in moc else f'{t}: {n} dòng, mốc {moc[t]}, tách bớt trước khi thêm'
            for t, n in sorted(that.items()) if n > moc.get(t, 0) + (CHO_THEM if t in moc else 0)]


def main():
    that = dem()
    with open(MOC, encoding='utf-8') as f:
        moc = json.load(f)
    if sys.argv[1:] == ['ghi']:
        moi = {t: min(n, that[t]) for t, n in moc.items() if t in that}
        with open(MOC, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(moi, ensure_ascii=False, indent=1, sort_keys=True) + '\n')
        return print(f'Mốc: {len(moc)} tệp thành {len(moi)} tệp')
    phep = [('không tệp nào dài thêm', not (s := sai(that, moc)), s),
            ('phép này bắt được tệp mới dài và tệp cũ phình', len(sai({'a.py': 301, 'b.py': 431, 'c.py': 430}, {'b.py': 400, 'c.py': 400})) == 2, '')]
    for ten, dat, them in phep:
        print('  ' + ('đạt  ' if dat else 'SAI  '), ten, '' if dat else them)
    d = sum(p[1] for p in phep)
    print(f'do_dai_kiem.py: {d}/{len(phep)} đạt')
    sys.exit(d != len(phep))


if __name__ == '__main__':
    main()
