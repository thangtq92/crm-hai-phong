"""Chia một loạt việc cho đội agent, tốn ít token nhất. Chỉ đọc, không gọi AI, xong trong vài giây.
  python3 -X utf8 -B ban-cat/chia_viec.py viec.json        tệp là danh sách [{ma, hoi, muc}] hoặc {ds: [...]} như đường đọc yêu cầu trả về
                                                           việc phải nhìn ảnh mới hiểu: thêm "cho": ["don.js"], biết chắc trùng: thêm "trung": "YC-74"
  python3 -X utf8 -B ban-cat/chia_viec.py - < viec.json    đọc từ ống
  thêm --json để lấy bảng cho máy đọc
Bảng là gợi ý: tệp đoán theo chữ trong câu nên có lúc sai. Trưởng dự án đọc lại trước khi gọi agent.
Mã thoát: 0 có bảng, 2 gọi sai hoặc tệp không đúng dạng."""
import glob
import json
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
from trung_tam import pl_chia as C, pl_dau_vao as V  # noqa: E402

TEP = ('loi/web/js/*.js', 'loi/*.py', 'loi/crm/**/*.py', 'trung_tam/*.py', 'trung_tam/web/js/*.js', 'du_an/*/*.py')
BO = {'man_hinh.py', 'tinh_nang.py', 'da-nhanh.js', 'pl_chia.py', 'viec_mau.py'}  # bảng liệt kê mọi chức năng: câu nào cũng khớp mà không phải chỗ sửa


def doc_ma():
    ra = {}
    for t in sorted({t for m in TEP for t in glob.glob(os.path.join(GOC, m), recursive=True) if os.path.basename(t) not in BO}):
        with open(t, encoding='utf-8', errors='replace') as f:
            ra[os.path.relpath(t, GOC).replace(os.sep, '/')] = f.read()
    return ra


def tim_cho(ma, ds):
    """Tên tệp gọn hoặc đủ đường dẫn -> đường dẫn có trong kho. Gõ sai thì báo, không lặng lẽ bỏ qua."""
    ra = []
    for c in ds or ():
        co = [t for t in ma if t == c or t.endswith('/' + c)] or ([c] if os.path.exists(os.path.join(GOC, c)) else [])
        if not co:
            raise ValueError(f'không có tệp {c}')
        ra += co
    return ra


def lam(ds):
    ma = doc_ma()
    return C.xep(C.lap_chi_muc(ma), [{'ma': str(v['ma']), 'hoi': v['hoi'], 'muc': C.MUC.get(v.get('muc'), 3), 'co': V.doi(v['hoi'], '')['co'],
                                      'cho': tim_cho(ma, v.get('cho')), 'trung': v.get('trung')} for v in ds])


def in_bang(r):
    so = 0
    for i, lo in enumerate(r['luot'], 1):
        print(f'\nLượt {i}: {len(lo)} người chạy cùng lúc')
        for g in lo:
            so += 1
            print(f"  {so}. {', '.join(' = '.join(v) for v in g['viec'])}: khoảng {g['luot']} lượt gọi, {g['model']}" + (', việc lớn: phân tích trước' if g['lon'] else ''))
            print('     ' + ', '.join(g['tep']))
    if r['chua_ro']:
        print(f"\nChưa rõ chỗ sửa, xem ảnh rồi thêm \"cho\" trước khi giao: {', '.join(r['chua_ro'])}")
    if r['gia_rieng']:
        print(f"\nDấu = là yêu cầu trùng, làm một lần. Ước tính viết mã {r['gia'] // 1000} nghìn token quy đổi, mỗi yêu cầu một người là {r['gia_rieng'] // 1000} nghìn, "
              f"bớt {round(100 - r['gia'] * 100 / r['gia_rieng'])}%. Chưa tính kiểm thử và bảo mật.")


def main(a):
    ten = [x for x in a if x != '--json']
    if len(ten) != 1:
        print(__doc__)
        return 2
    try:
        d = json.loads(sys.stdin.read() if ten[0] == '-' else open(ten[0], encoding='utf-8').read())
        r = lam([v for v in (d['ds'] if isinstance(d, dict) else d) if v['ma'] and isinstance(v['hoi'], str)])
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f'Tệp việc không đúng dạng: {e}')
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=1)) if '--json' in a else in_bang(r)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
