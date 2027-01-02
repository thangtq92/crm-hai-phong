"""Chốt chặn: lệnh giao cho agent phải là phiếu chuẩn đã điền đủ (CLAUDE.md mục 9, chủ dự án dặn 02/01/2027). Claude Code tự gọi trước mỗi lần giao, xem .claude/settings.json.
Vào: JSON của lời gọi ở stdin. Ra: mã 0 cho giao, mã 2 chặn và in mục còn thiếu để người giao viết lại.
Lệnh được chứa thẳng phiếu, hoặc dẫn tới một tệp phiếu .md có thật. Agent chỉ tra cứu thì không cần phiếu."""
import json
import os
import re
import sys

MUC = ('## GOAL', '## You MUST', '## You MUST NOT', '## ACCEPTANCE CRITERIA', '<examples>', '<user_request>')
TEP_TOI_DA = 8  # số tệp mã khác nhau nêu ở mục phải làm. Đo 02/01/2027: agent ôm nhiều tệp chạy quá dài, chiếm 63% token mới của cả đội
TRA_CUU = {'Explore', 'Plan', 'web-fetch', 'claude-code-guide', 'statusline-setup'}


def thieu(chu):
    """Các mục một phiếu còn thiếu hoặc để trống. Rỗng là đủ."""
    chu = chu.replace('\r\n', '\n')
    phan = chu[chu.find('<task id='):] if '<task id=' in chu else ''  # phần luật đứng trước cũng nhắc <task>, <examples>
    ra = []
    for m in MUC:
        dong = re.search(r'(?m)^' + re.escape(m) + r'[ \t]*\n\s*(.*)$', phan)
        nd = dong[1].strip() if dong else ''
        if not nd or nd.startswith(('## ', '</', '<user_request>')) or '[MISSING]' in nd:
            ra.append(m)
    return ra


def qua_to(chu):
    """Các tệp mã nêu ở mục ## You MUST khi nhiều hơn TEP_TOI_DA. Mục MUST NOT không tính, vì đó là tệp cấm đụng."""
    m = re.search(r'(?ms)^## You MUST[ \t]*\n(.*?)(?=^## |\Z)', chu[chu.find('<task id='):] if '<task id=' in chu else '')
    ds = sorted(set(re.findall(r'(?<![\w./-])(?:[\w-]+/)*[\w-]+\.(?:py|js|css)\b', m[1]))) if m else []
    return ds if len(ds) > TEP_TOI_DA else []  # tính cả tệp chỉ đọc: đọc nhiều tệp cũng nặng như sửa


def soat(vao, goc='.'):
    """Câu báo lỗi cho một lời gọi Agent, rỗng là được giao."""
    t = vao.get('tool_input') or {}
    if t.get('subagent_type') in TRA_CUU:
        return ''
    chu = str(t.get('prompt') or '')
    ban = [chu]
    for p in re.findall(r'(?<![\w./~-])[\w./~-]{1,400}\.md\b', chu):
        p = os.path.join(goc, p)
        if os.path.isfile(p) and os.path.getsize(p) < 200_000:
            with open(p, encoding='utf-8', errors='replace') as f:
                ban.append(f.read())
    if ds := qua_to(chu):
        return f'CHƯA ĐƯỢC GIAO: phiếu nêu {len(ds)} tệp mã, quá {TEP_TOI_DA}. Một agent sửa tối đa 3 tới 4 tệp. Chia thành nhiều phiếu, mỗi phiếu một cụm tệp, rồi giao lại.'
    it = min((thieu(b) for b in ban), key=len)
    return '' if not it else ('CHƯA ĐƯỢC GIAO: lệnh cho agent chưa phải phiếu chuẩn, còn thiếu ' + ', '.join(it)
                              + '. Chạy python3 -X utf8 -B ban-cat/phieu_lenh.py "<câu của User>", điền đủ rồi giao lại.')


def main():
    try:
        vao = json.load(sys.stdin)
    except ValueError:
        return 0  # không đọc được lời gọi thì không chặn nhầm việc khác
    loi = soat(vao, os.environ.get('CLAUDE_PROJECT_DIR') or '.')
    if loi:
        print(loi, file=sys.stderr)
    return 2 if loi else 0


if __name__ == '__main__':
    raise SystemExit(main())
