"""Quay về bản trước: mặc định chỉ in lệnh và điều sẽ xảy ra, có --that mới làm. Đổi chỗ hai bản mã đang nằm sẵn trên máy chủ (quay-lai.sh), KHÔNG lùi dữ liệu."""
import contextlib
import hashlib
import os
import re
import time

import ph_len
import ph_so
import viec as V

KB = os.path.join(ph_len.H, 'quay-lai.sh')
SE = ['CRM ngắt khoảng nửa phút, người đang dùng thấy dải "đang lên bản mới" rồi tự nối lại',
      'Dữ liệu KHÔNG lùi: đơn, khách, tin nhắn có sau khi lên bản mới còn nguyên. Máy chủ sao lưu thêm một bản trước khi đổi',
      'Khai báo dự án, kịch bản, ảnh đã sửa trên máy chủ giữ nguyên; chỉ phần mã về bản trước',
      'Bản cũ không chạy được thì tự trở lại bản đang dùng',
      'Bản chính trên máy này vẫn giữ mã mới: sửa lỗi xong thì lên bản tiếp theo như thường',
      'Chỉ cất một bản trước đó. Gọi lệnh này lần nữa là trở lại bản vừa bỏ']


def ghi_lich_su(nk, ban, ve, so_ban, so_ve, duyet):
    d = os.path.join(V.CHINH, '.git', 'tam-quay')
    V.git('worktree', 'remove', '--force', d, ok=False)
    V.git('worktree', 'add', '--detach', d, 'main')
    try:
        p, luc = os.path.join(d, 'LICH-SU-GOLIVE.md'), time.strftime('%d/%m/%Y %H:%M')
        with open(p, encoding='utf-8', newline='') as f:
            x = V.lich_su_goc(f.read())
        x = x.replace(f'**{so_ban} (đang chạy)**', f'{so_ban} (đã quay lại)', 1)
        x, n = re.subn(rf'(?m)^\| {re.escape(so_ve)}(?: \(đã quay lại\))? \|', f'| **{so_ve} (đang chạy)** |', x, count=1)
        x, k = re.subn(rf'(?m)(^## {re.escape(so_ban)}, [\s\S]*?\*\*Lỗi phát hiện, chưa sửa\*\*[^\n]*\n)', lambda m: m[1] + f'- {luc}: đã quay lại bản {so_ve}, dữ liệu giữ nguyên.\n', x, count=1)
        if n + k != 2:
            V.dung('ĐÃ QUAY LẠI nhưng không ghi được lịch sử, ghi tay vào LICH-SU-GOLIVE.md')
        with open(p, 'w', encoding='utf-8', newline='') as f:
            f.write(x)
        V.git('commit', '-qam', f'Quay lại {so_ve} từ {so_ban}\n\nNgười dùng duyệt: {duyet}\nTừ {ban[:8]} về {ve[:8]}', o=d)
        with contextlib.redirect_stdout(ph_so.Ra(nk)):
            V.dua_vao_main(V.git('rev-parse', 'HEAD', o=d))
            V.gui_lich_su(p, 'quay-' + ve[:8])
    finally:
        V.git('worktree', 'remove', '--force', d, ok=False)


def quay_lai(a, nk, may, thu_so, cu=None):
    noi, tt = (lambda s: nk.noi('      ' + s)), ph_so.TrangThai(thu_so)
    if cu:
        ban, ve, luot, a.duyet = cu['ban'], cu['ve'], cu.get('luot') or '', cu['duyet']
    else:
        ht = may.hien_trang()
        ban, ve, luot = ht['ban'], ht['truoc'], ''
        if not re.fullmatch(r'[0-9a-f]{40}', ve):
            V.dung('máy chủ không cất bản trước nào có ghi mã, không quay lại bằng lệnh này được')
        if ht['khoa'] == 'ban':
            V.dung('máy chủ đang chuyển bản, đợi xong rồi gọi lại')
    so_b, so_v = ph_len.so_ban(ban), ph_len.so_ban(ve)
    with open(KB, 'rb') as f:
        bam = hashlib.file_digest(f, 'sha256').hexdigest()
    nk.noi(f'Đang chạy {so_b} ({ban[:8]}). Sẽ về {so_v} ({ve[:8]}).')
    if not cu and V.git('merge-base', '--is-ancestor', ban, ve, ok=False).returncode == 0:
        nk.noi('LƯU Ý: bản cất là bản MỚI hơn, vì lần trước đã quay lại. Lệnh này trở lại bản mới đó.')
    if not a.that and not cu:
        nk.noi('Điều sẽ xảy ra:')
        for x in SE:
            noi('- ' + x)
        nk.noi('Lệnh để làm thật:')
        noi('.\\len.cmd --quay-lai --that --duyet "nguyên văn lời người dùng"')
        noi(f'trên máy chủ sẽ chạy: BAN={ban} VE={ve} bash quay-lai.sh   (sha256 {bam[:16]})')
        nk.noi(f'Muốn lùi cả dữ liệu thì mất mọi đơn, tin từ lúc lên {so_b}: phải làm tay từ /root/truoc-g{ban[:8]}.tgz, hỏi chủ dự án trước.')
        return
    if vi := V.ngung_len():
        if not a.duyet.strip():
            V.dung(vi + '. Quay lại lúc này cần thêm --duyet "nguyên văn lời người dùng"')
        nk.noi('LƯU Ý: ' + vi)
    b = ph_so.Buoc(nk, ['Chép kịch bản quay lại', 'Đổi về bản trước', 'Xác nhận, ghi lịch sử'])

    def chep():
        may.chep(os.path.join(ph_len.H, 'len-mot-lan.sh'), '/tmp/len-mot-lan.sh')
        may.chep(KB, '/tmp/quay-lai.sh')

    def doi():
        nonlocal luot
        if luot and ph_len.theo_luot(may, luot, ve, ban, noi, tt):
            return
        luot = luot or f"ql-{ve[:8]}-{time.strftime('%d%H%M%S')}"
        tt.ghi(luot=luot)
        may.bat(luot, KB, '/tmp/quay-lai.sh', dict(BAN=ban, VE=ve))
        if not ph_len.theo_luot(may, luot, ve, ban, noi, tt):
            V.dung('máy chủ nói chưa hề nhận lượt này, gọi --tiep để làm lại')

    def xac_nhan():
        ht = ph_len.cho_khoe(may, ve)
        if ht['ban'] != ve or not ht['khoe']:
            V.dung(f"máy chủ ở bản {ht['ban'][:8]}, dịch vụ {ht['dv']}, healthz {ht['song']}: xem ngay")
        noi(f"máy chủ chạy bản {so_v} ({ve[:8]}), healthz {ht['song']}")
        ph_len.xem_tep_mo(ht, noi)
        ghi_lich_su(nk, ban, ve, so_b, so_v, a.duyet or 'không ghi')
        may.don('/tmp/quay-lai.sh')
    try:
        with V.Khoa('gop'):
            if not cu:
                tt.xoa()
                tt.ghi(kieu='quay', ban=ban, ve=ve, duyet=a.duyet, a={})
            b.chay(1, chep)
            b.chay(2, doi)
            b.chay(3, xac_nhan)
            tt.xoa()
    finally:
        b.bang([('Kết quả', 'ĐÃ QUAY LẠI' if len([x for x in b.do if x[1] == 'OK']) == 3 else 'CHƯA XONG'), ('Bản trước', f'{so_b} ({ban[:8]})'), ('Bản sau', f'{so_v} ({ve[:8]})'), ('Trở lại bản vừa bỏ', '.\\len.cmd --quay-lai')])
