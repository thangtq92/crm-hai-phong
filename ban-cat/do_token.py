"""Đo token của từng agent từ nhật ký phiên con Claude Code trên máy này. CHỈ in số, tên việc, model và tên công cụ, không in nội dung lệnh hay kết quả.
  python3 -X utf8 -B ban-cat/do_token.py                     mọi nhật ký dưới ~/.claude/projects/**/subagents/
  python3 -X utf8 -B ban-cat/do_token.py <tệp hoặc thư mục>  chỉ những nhật ký đó"""
import glob
import json
import os
import sys

COT = (('moi', 'token mới', ('input_tokens', 'cache_creation_input_tokens')), ('lai', 'đọc lại', ('cache_read_input_tokens',)), ('ra', 'ra', ('output_tokens',)))


def tim(duong):
    """Các tệp nhật ký, mỗi tệp thật một lần (liên kết trỏ cùng chỗ chỉ tính một)."""
    if not duong:
        duong = glob.glob(os.path.expanduser('~/.claude/projects/**/subagents/*.jsonl'), recursive=True)
    ds = []
    for d in duong:
        ds += glob.glob(os.path.join(glob.escape(d), '**', '*.jsonl'), recursive=True) if os.path.isdir(d) else [d]
    return sorted({os.path.realpath(t) for t in ds if os.path.isfile(t)})


def ten_viec(tep):
    try:
        with open(os.path.splitext(tep)[0] + '.meta.json', encoding='utf-8') as f:
            m = json.load(f)
        return ' '.join(str(m.get('description') or m.get('agentType') or '').split())[:80]
    except (OSError, ValueError, AttributeError):
        return ''


def do(tep):
    """Số đo của một nhật ký, hoặc None khi tệp không phải nhật ký. Một message.id lặp nhiều dòng thì lấy số lớn nhất, không cộng."""
    luot, lenh, dai, model = {}, {}, {}, []
    try:
        with open(tep, encoding='utf-8', errors='replace') as f:
            for dong in f:
                try:
                    m = json.loads(dong)['message']
                    noi = m.get('content')
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
                u = m.get('usage')
                if isinstance(u, dict) and m.get('id'):
                    cu = luot.setdefault(m['id'], {})
                    for k, v in u.items():
                        if isinstance(v, int):
                            cu[k] = max(cu.get(k, 0), v)
                    if m.get('model') and not m['model'].startswith('<') and m['model'] not in model:
                        model.append(m['model'])
                for c in noi if isinstance(noi, list) else ():
                    if not isinstance(c, dict):
                        continue
                    if c.get('type') == 'tool_use':
                        lenh[c.get('id')] = str(c.get('name'))
                    elif c.get('type') == 'tool_result':
                        r = c.get('content')
                        chu = r if isinstance(r, str) else ''.join(str(x.get('text', '')) for x in r or () if isinstance(x, dict))
                        dai[c.get('tool_use_id')] = len(chu)
    except OSError:  # tệp tạm bị dọn giữa chừng
        return None
    if not luot:
        return None
    so = {k: sum(u.get(t, 0) for u in luot.values() for t in ds) for k, _, ds in COT}
    hai = sorted(dai.items(), key=lambda x: -x[1])[:2]
    return so | {'viec': ten_viec(tep), 'tep': os.path.basename(tep), 'model': ', '.join(model) or 'không rõ', 'luot': len(luot), 'lenh': len(lenh),
                 'dai': [(lenh.get(i, 'không rõ'), n) for i, n in hai]}


def so_(n):
    return f'{n:,}'.replace(',', '.')


def main(duong):
    ds = sorted(filter(None, map(do, tim(duong))), key=lambda a: -a['moi'])
    if not ds:
        print('Không thấy nhật ký agent nào.')
        return 1
    for a in ds:
        print(f"{a['viec'] or a['tep']}\n  model {a['model']} | lượt {a['luot']} | lệnh {a['lenh']} | " + ' | '.join(f'{t} {so_(a[k])}' for k, t, _ in COT))
        if a['dai']:
            print('  kết quả dài nhất: ' + ', '.join(f'{ten} {so_(n)} ký tự' for ten, n in a['dai']))
    print(f'Tổng {len(ds)} agent: ' + ' | '.join(f'{t} {so_(sum(a[k] for a in ds))}' for k, t, _ in COT))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
