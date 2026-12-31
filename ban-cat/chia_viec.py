"""Chia một loạt việc cho đội agent, tốn ít token nhất. Chỉ đọc, không gọi AI, xong trong vài giây.
  python3 -X utf8 -B ban-cat/chia_viec.py viec.json        tệp là danh sách [{ma, hoi, muc}] hoặc {ds: [...]} như đường đọc yêu cầu trả về
                                                           việc phải nhìn ảnh mới hiểu: thêm "cho": ["don.js"], biết chắc trùng: thêm "trung": "YC-74"
  python3 -X utf8 -B ban-cat/chia_viec.py - < viec.json    đọc từ ống
  thêm --json để lấy bảng cho máy đọc
Bảng là gợi ý: tệp đoán theo chữ trong câu nên có lúc sai. Trưởng dự án đọc lại trước khi gọi agent.
Mã thoát: 0 có bảng, 2 gọi sai hoặc tệp không đúng dạng."""
import json
import os
import sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GOC)
from trung_tam import pl_chia as C, pl_dau_vao as V, pl_dinh_bien as B  # noqa: E402
from trung_tam.pl_nhom_quet import doc_ma  # noqa: E402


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
    doi = {str(v['ma']): V.doi(v['hoi'], '')['vai'] for v in ds}
    r = C.xep(C.lap_chi_muc(ma), [{'ma': str(v['ma']), 'hoi': v['hoi'], 'muc': C.MUC.get(v.get('muc'), 3), 'co': V.doi(v['hoi'], '')['co'],
                                      'cho': tim_cho(ma, v.get('cho')), 'trung': v.get('trung')} for v in ds])
    # yêu cầu trùng chỉ tính một lần; chưa rõ chỗ sửa thì chưa giao nên chưa tính người
    r['quan_so'] = B.tinh(B.dem(doi[k[0]] for lo in r['luot'] for g in lo for k in g['viec']), max(map(len, r['luot']), default=0))
    return r


def in_bang(r):
    so = 0
    for i, lo in enumerate(r['luot'], 1):
        print(f'\nLượt {i}: {len(lo)} người chạy cùng lúc')
        for g in lo:
            so += 1
            print(f"  {so}. {', '.join(' = '.join(v) for v in g['viec'])}: khoảng {g['luot']} lượt gọi, {g['model']}" + (', việc lớn: phân tích trước' if g['lon'] else ''))
            print('     ' + ', '.join(g['tep']))
    if r['luot']:
        print(f"\nQuân số cần: {B.cau(r['quan_so'])}. Vai không có tên thì không gọi.")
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
