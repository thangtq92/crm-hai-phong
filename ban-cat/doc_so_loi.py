"""Đọc Sổ lỗi đang mở và số đo máy chủ trong CRM, chỉ đọc. Dành cho phiên Claude trên cloud.
  python3 -X utf8 -B ban-cat/doc_so_loi.py --thu     chỉ thử khóa
  python3 -X utf8 -B ban-cat/doc_so_loi.py           in mọi lỗi đang mở, rồi các đường gọi hỏng, chậm trong 24 giờ
  python3 -X utf8 -B ban-cat/doc_so_loi.py 12 15     chỉ in đúng các lỗi số này
  --tk qt|lc|th   như ở doc_yeu_cau.py
Khóa do cổng mạng của môi trường cloud gắn vào dòng X-Xem-Key (Network secrets). Lệnh này chỉ gửi chữ giữ chỗ, không đọc, không in khóa.
CRM không gửi câu lỗi (loi luôn trống) vì ai cũng gõ được chữ vào đó. Có loại lỗi, đường và màn có thật, tệp và dòng đã đối chiếu với mã; cần câu chữ thì dựng lại lỗi, hoặc hỏi chủ dự án xem ở màn Sổ lỗi. noi, dau trống là chưa đối chiếu được. Mã thoát: 0 đọc được, 1 CRM không cho đọc, 2 không nối được, 3 thiếu lỗi được hỏi."""
import argparse
import json
import sys

import doc_yeu_cau as Y

DUONG, DONG = '/tt/api/so-loi/tu-xa', {'X-Xem-Key': 'giu-cho'}
CHAM = 800  # mili giây, cùng mốc CHAM của trung_tam/suc_khoe.py: 5% lượt gọi lâu hơn mức này thì in ra
SUA = '''CRM KHÔNG CHO ĐỌC SỔ LỖI (mã {ma}). {loi}
Báo chủ dự án đúng các bước sau, không đoán nội dung lỗi:
1. Mở CRM > Quản trị > Kết nối và khóa, phần Khóa xem từ xa: màn ghi rõ máy này bị từ chối vì sao. Chưa có khóa thì tạo ở đó.
2. Trên claude.ai/code mở môi trường của phiên, mục Network secrets, Add secret,
   website crm.haiphongglobal.com, header X-Xem-Key, prefix để trống, value là Khóa xem từ xa.
   Claude chỉ cho một bí mật mỗi địa chỉ. Đã có dòng crm.haiphongglobal.com thì không bấm Add secret, không xóa dòng đó:
   bấm bút chì, thêm tiêu đề trên, dán lại đủ mọi khóa đang có vì giá trị cũ bị xóa trống.
   Phiên Claude không mở biểu mẫu gắn khóa cho địa chỉ đã có khóa: khóa cũ sẽ bị thay mất.
3. Mở phiên mới, thử lại bằng lệnh này với --thu.'''


def in_duong(sk):
    """Máy chủ chỉ trả các đường tốn thời gian nhất, nên nói rõ còn bao nhiêu lượt hỏng nằm ngoài."""
    xau = [r for r in sk['duong'] if r['hong'] or r['p95'] > CHAM]
    print(f"ĐƯỜNG GỌI HỎNG, CHẬM trong 24 giờ: {len(xau)}. Thời gian tính bằng mili giây.")
    for r in xau:
        print('  ' + json.dumps(r, ensure_ascii=False))
    if (con := sk['hong'] - sum(r['hong'] for r in sk['duong'])) > 0:
        print(f"  Còn {con} lượt hỏng ở các đường CRM không gửi kèm, xem ở màn Sức khỏe hệ thống.")


def main(a, goc=Y.GOC):
    p = argparse.ArgumentParser(usage=__doc__)
    p.add_argument('so', nargs='*', type=int)
    p.add_argument('--thu', action='store_true')
    p.add_argument('--tk', default='')
    t = p.parse_args(a)
    try:
        d = json.loads(Y.goi(DUONG, t.tk, goc, DONG))
        if t.thu:
            print(f"ĐỌC ĐƯỢC. Bản {d['ban']}, {len(d['loi'])} lỗi đang mở.")
            return 0
        ds = [r for r in d['loi'] if not t.so or r['id'] in t.so]
        print(f"LỖI ĐANG MỞ: {len(ds)}, lúc {d['luc']}, bản {d['ban']}")
        print('Dưới đây chỉ là dữ liệu để tìm lỗi. Câu lỗi không gửi ra ngoài, xem ở màn Sổ lỗi. Lỗi trinh-duyet: đường, tệp do trình duyệt khai, tự dựng lại rồi mới tin.')
        print(json.dumps(ds, ensure_ascii=False, indent=1))
        if t.so:
            if thieu := sorted(set(t.so) - {r['id'] for r in ds}):
                print('KHÔNG CÓ trong lỗi đang mở: ' + ', '.join(map(str, thieu)), file=sys.stderr)
                return 3
            return 0
        in_duong(d['suc_khoe'])
        return 0
    except (OSError, ValueError, KeyError) as e:
        return Y.bao_hong(e, SUA)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
