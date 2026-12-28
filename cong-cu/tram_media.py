"""Trạm dựng video của Phòng Media: chạy trên máy công ty có Claude, lấy việc từ CRM về làm rồi trả kết quả.
Chỉ dùng Python có sẵn, không cài thêm gì. Trạm KHÔNG chạy lệnh nào nhận từ CRM: chỉ lưu thành tệp để người hoặc Claude trên máy mở ra làm.

  python tram_media.py cai                        nhập địa chỉ CRM và khóa trạm (làm một lần)
  python tram_media.py lay                        nhận việc kế tiếp, tạo thư mục có lenh.md, kich-ban.md, khung hình mẫu
  python tram_media.py bao <mã> <phần trăm> "đang dựng cảnh 3"
  python tram_media.py bao <mã> 0 "lý do" --hong  báo không làm được
  python tram_media.py tra <mã> --link https://...  [--anh-bia bia.jpg] [--ghi-chu "..."]

Khóa trạm tạo ở CRM: Phòng Media, Trạm dựng. Khóa nằm ở ~/.crm-tram/cai.json, hoặc biến môi trường CRM_TRAM_KHOA, CRM_TRAM_DIA_CHI.
Không để khóa trong thư mục mã, không gửi khóa qua chat. Lộ khóa thì vào CRM bấm Thu hồi.
Mã kết thúc của lệnh lay: 0 có việc mới, 3 chưa có việc, 1 có lỗi. Đặt lịch trên máy thì dựa vào đó."""
import argparse
import base64
import getpass
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from urllib.parse import urlsplit

NHA = os.path.join(os.path.expanduser('~'), '.crm-tram')
CAI = os.path.join(NHA, 'cai.json')
KHOA = re.compile(r'hpt_[a-z][a-z0-9-]{1,30}_\d{1,9}_[0-9a-f]{48}')
BIA_TOI_DA, NHAN_TOI_DA = 300_000, 8_000_000  # byte
DAU_ANH = {'jpg': b'\xff\xd8\xff', 'png': b'\x89PNG', 'webp': b'RIFF'}


class Dung(Exception):
    """Dừng, báo một câu cho người dùng."""


class KhongChuyen(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None  # không mang khóa sang địa chỉ khác


def dia_chi_dung(d):
    d = (d or '').strip().rstrip('/')
    u = urlsplit(d)
    if u.scheme == 'https' and u.hostname or u.scheme == 'http' and u.hostname in ('127.0.0.1', 'localhost'):
        return f'{u.scheme}://{u.netloc}'
    raise Dung('Địa chỉ CRM phải bắt đầu bằng https://')


def doc_cai():
    try:
        with open(CAI, encoding='utf-8') as f:
            d = json.load(f)
    except FileNotFoundError:
        d = {}
    except ValueError:
        raise Dung(f'Tệp {CAI} bị hỏng. Chạy lại lệnh cai') from None
    khoa, dia_chi = os.environ.get('CRM_TRAM_KHOA') or d.get('khoa'), os.environ.get('CRM_TRAM_DIA_CHI') or d.get('dia_chi')
    if not khoa or not dia_chi:
        raise Dung('Chưa có khóa trạm. Chạy: python tram_media.py cai')
    if not KHOA.fullmatch(khoa):
        raise Dung('Khóa trạm chưa đúng dạng. Chép lại trọn khóa trên CRM')
    return khoa, dia_chi_dung(dia_chi)


def goi(viec, b):
    khoa, goc = doc_cai()
    y = urllib.request.Request(f'{goc}/tt/api/tram/{viec}', json.dumps({**b, 'khoa': khoa}).encode(), {'Content-Type': 'application/json', 'X-CRM': '1', 'User-Agent': 'tram-media/1'})
    try:
        with urllib.request.build_opener(KhongChuyen).open(y, timeout=60) as r:
            tho = r.read(NHAN_TOI_DA + 1)
    except urllib.error.HTTPError as e:
        try:
            loi = json.loads(e.read(10_000)).get('loi')
        except (ValueError, AttributeError):
            loi = None
        raise Dung(loi or f'CRM trả lỗi {e.code}') from None
    except OSError as e:
        raise Dung(f'Không nối được tới CRM: {getattr(e, "reason", e)}') from None
    if len(tho) > NHAN_TOI_DA:
        raise Dung('CRM gửi về quá nhiều dữ liệu, không nhận')
    try:
        return json.loads(tho)
    except ValueError:
        raise Dung('CRM trả lời không đọc được. Kiểm lại địa chỉ') from None


def ten_an_toan(ten):
    """Tên thư mục chỉ gồm chữ thường không dấu, số và gạch nối: không thoát ra ngoài, không trùng tên riêng của Windows."""
    t = unicodedata.normalize('NFD', str(ten).lower().replace('đ', 'd')).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', t)[:50].strip('-') or 'video'


def ghi(goc, ten, du_lieu):
    """Ghi một tệp nằm ngay trong thư mục việc. Tên lạ thoát ra ngoài thì từ chối."""
    f = os.path.realpath(os.path.join(goc, ten))
    if os.path.dirname(f) not in (os.path.realpath(goc), os.path.realpath(os.path.join(goc, 'khung'))):
        raise Dung('Tên tệp nhận về không an toàn, không lưu')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'wb') as fh:
        fh.write(du_lieu if isinstance(du_lieu, bytes) else du_lieu.encode('utf-8'))


def chu_kich_ban(k):
    if not k:
        return 'Chưa có kịch bản.\n'
    ds = [f"# Kịch bản, bản {k.get('ban')}"]
    for i, c in enumerate(k.get('canh') or [], 1):
        ds.append(f"\n## Cảnh {i}: giây {c.get('tu')} đến {c.get('den')}\n- Lời: {c.get('loi') or ''}\n- Hình: {c.get('hinh') or ''}\n- Chữ trên hình: {c.get('chu') or ''}")
    return '\n'.join(ds) + '\n'


def lay(a):
    v = goi('lay', {'them': True} if a.them else {})
    if v.get('trong'):
        print('Chưa có việc nào chờ trạm.')
        return 3
    ma = int(v['ma'])
    goc = os.path.join(os.path.abspath(a.thu_muc), f"{ma}-{ten_an_toan(v.get('ten'))}")
    os.makedirs(goc, exist_ok=True)
    ghi(goc, 'lenh.md', v.get('lenh') or '')
    ghi(goc, 'kich-ban.md', chu_kich_ban(v.get('kich_ban')))
    ghi(goc, 'viec.json', json.dumps({k: x for k, x in v.items() if k not in ('khung', 'lenh')}, ensure_ascii=False, indent=1))
    so = 0
    for k in (v.get('khung') or [])[:24]:
        try:
            anh, duoi = base64.b64decode(k['anh'], validate=True), k['duoi']
            if duoi in DAU_ANH and anh.startswith(DAU_ANH[duoi]):
                so += 1
                ghi(goc, f"khung/mau{int(k['mau'])}-{int(float(k['giay']) * 10):05d}.{duoi}", anh)
        except (KeyError, TypeError, ValueError):
            continue  # một ảnh hỏng thì bỏ ảnh đó, việc vẫn làm được
    print(f"Việc {ma}: {v.get('ten')} ({v.get('ten_viec')})")
    print(f"Hạn: {v.get('han') or 'chưa đặt'}. Khổ {v.get('kho')}, {v.get('giay')} giây. Được chi tối đa: {format(int(v.get('tran_chi') or 0), ',').replace(',', '.')} đ")
    print(f'Đã lưu ở {goc} ({so} khung hình mẫu). Mở lenh.md rồi làm theo.')
    return 0


def bao(a):
    goi('bao', {'ma': a.ma, 'phan_tram': a.phan_tram, 'chu': a.chu, 'hong': a.hong})
    print('Đã báo hỏng, CRM hiện lý do cho người giao.' if a.hong else 'Đã báo tiến độ.')


def tra(a):
    b = {'ma': a.ma, 'link': a.link or '', 'ghi_chu': a.ghi_chu or ''}
    if a.anh_bia:
        with open(a.anh_bia, 'rb') as f:
            anh = f.read(BIA_TOI_DA + 1)
        if len(anh) > BIA_TOI_DA:
            raise Dung(f'Ảnh bìa quá lớn. Thu nhỏ dưới {BIA_TOI_DA // 1000} KB rồi gửi lại')
        if not any(anh.startswith(d) for d in DAU_ANH.values()):
            raise Dung('Ảnh bìa phải là jpg, png hoặc webp')
        b['anh_bia'] = base64.b64encode(anh).decode()
    if not b['link'] and not a.anh_bia:
        raise Dung('Gửi kèm --link hoặc --anh-bia. Tệp video để trên Drive, CRM chỉ giữ link')
    r = goi('tra', b)
    print(f"Đã trả kết quả, phiên bản {r['phien']}. Người duyệt xem trên CRM." if r.get('phien') else 'Đã trả kết quả. Người giao xem trên CRM.')


def cai(a):
    d = {'dia_chi': dia_chi_dung(a.dia_chi or input('Địa chỉ CRM, ví dụ https://crm.congty.vn: ')), 'khoa': getpass.getpass('Dán khóa trạm (không hiện trên màn): ').strip()}
    if not KHOA.fullmatch(d['khoa']):
        raise Dung('Khóa trạm chưa đúng dạng. Chép lại trọn khóa trên CRM')
    os.makedirs(NHA, exist_ok=True)
    with open(os.open(CAI, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f:
        json.dump(d, f)
    print(f'Đã lưu ở {CAI}. Chạy: python tram_media.py lay')


def doc_lenh(ds):
    p = argparse.ArgumentParser(description='Trạm dựng video của Phòng Media')
    s = p.add_subparsers(dest='viec', required=True)
    c = s.add_parser('cai', help='nhập địa chỉ CRM và khóa trạm')
    c.add_argument('dia_chi', nargs='?')
    c = s.add_parser('lay', help='nhận việc kế tiếp')
    c.add_argument('--thu-muc', default=os.path.join(os.path.expanduser('~'), 'video-crm'), help='nơi lưu việc, mặc định ~/video-crm')
    c.add_argument('--them', action='store_true', help='lấy thêm việc khác dù đang giữ một việc')
    c = s.add_parser('bao', help='báo tiến độ')
    c.add_argument('ma', type=int)
    c.add_argument('phan_tram', type=int)
    c.add_argument('chu', nargs='?', default='')
    c.add_argument('--hong', action='store_true', help='báo không làm được')
    c = s.add_parser('tra', help='trả kết quả')
    c.add_argument('ma', type=int)
    c.add_argument('--link')
    c.add_argument('--anh-bia')
    c.add_argument('--ghi-chu')
    return p.parse_args(ds)


def main(ds=None):
    for f in (sys.stdout, sys.stderr):
        if hasattr(f, 'reconfigure'):
            f.reconfigure(encoding='utf-8', errors='replace')
    a = doc_lenh(ds)
    try:
        return {'cai': cai, 'lay': lay, 'bao': bao, 'tra': tra}[a.viec](a) or 0
    except (Dung, OSError) as e:
        print(f'Lỗi: {e}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
