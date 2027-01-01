"""Đo token của từng agent từ nhật ký phiên con Claude Code trên máy này. CHỈ in số, tên việc, model và tên công cụ, không in nội dung lệnh hay kết quả.
  python3 -X utf8 -B ban-cat/do_token.py                     mọi nhật ký dưới ~/.claude/projects/**/subagents/
  python3 -X utf8 -B ban-cat/do_token.py <tệp hoặc thư mục>  chỉ những nhật ký đó
  python3 -X utf8 -B ban-cat/do_token.py --phien             phiên đang mở (phiên chính và các agent của nó): số đo, tối đa 3 chỗ phí, và trường "do" để dán vào dòng Sổ yêu cầu"""
import glob
import json
import os
import sys

# Ngưỡng báo phí. Kết quả lệnh dài nằm lại trong phiên và bị đọc lại ở mọi lượt sau, nên một lần in thừa phải trả nhiều lần
DAI_QUA, NHIEU_LUOT = 20_000, 25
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
                if isinstance(u, dict) and m.get('id') and isinstance(m['id'], str):
                    cu = luot.setdefault(m['id'], {})
                    for k, v in u.items():
                        if isinstance(v, int):
                            cu[k] = max(cu.get(k, 0), v)
                    if isinstance(m.get('model'), str) and m['model'] and not m['model'].startswith('<') and m['model'] not in model:
                        model.append(m['model'])
                for c in noi if isinstance(noi, list) else ():
                    if not isinstance(c, dict):
                        continue
                    if c.get('type') == 'tool_use':
                        lenh[str(c.get('id'))] = str(c.get('name'))
                    elif c.get('type') == 'tool_result':
                        r = c.get('content')
                        chu = r if isinstance(r, str) else ''.join(str(x.get('text', '')) for x in (r if isinstance(r, list) else ()) if isinstance(x, dict))
                        dai[str(c.get('tool_use_id'))] = len(chu)
    except OSError:  # tệp tạm bị dọn giữa chừng
        return None
    if not luot:
        return None
    so = {k: sum(u.get(t, 0) for u in luot.values() for t in ds) for k, _, ds in COT}
    hai, to = sorted(dai.items(), key=lambda x: -x[1])[:2], [n for n in dai.values() if n > DAI_QUA]
    return so | {'viec': ten_viec(tep), 'tep': os.path.basename(tep), 'model': ', '.join(model) or 'không rõ', 'luot': len(luot), 'lenh': len(lenh),
                 'dai': [(lenh.get(i, 'không rõ'), n) for i, n in hai], 'to': (len(to), sum(to))}


def so_(n):
    return f'{n:,}'.replace(',', '.')


def phien():
    """Nhật ký của phiên đang mở: tệp phiên chính mới ghi nhất và các agent của đúng phiên đó. Máy không lưu nhật ký thì trả rỗng."""
    goc = os.path.expanduser('~/.claude/projects')
    ma = os.environ.get('CLAUDE_CODE_SESSION_ID') or os.environ.get('CLAUDE_SESSION_ID')
    ds = glob.glob(os.path.join(goc, '*', f'{glob.escape(ma)}.jsonl')) if ma else []
    if not ma:  # máy không nói mã phiên thì mới lấy tệp ghi gần nhất. Có mã mà không thấy tệp là không đo được, đừng lấy số của phiên khác
        ds = glob.glob(os.path.join(goc, '*', '*.jsonl'))
    try:
        chinh = max(ds, key=os.path.getmtime)
    except (OSError, ValueError):
        return '', []
    return chinh, tim([os.path.join(chinh[:-6], 'subagents')]) if os.path.isdir(os.path.join(chinh[:-6], 'subagents')) else []


def phi(chinh, con):
    """Tối đa 3 chỗ phí, nặng trước, mỗi chỗ kèm số và cách sửa."""
    ra, ds = [], [*([chinh] if chinh else []), *con]
    n, chu = (sum(a['to'][i] for a in ds) for i in (0, 1))
    if n:
        ra.append((chu, f'{n} lần in kết quả dài hơn {so_(DAI_QUA)} ký tự, cộng {so_(chu)}. Lọc bằng grep, head, hoặc đọc đúng đoạn'))
    if dai := [a for a in con if a['luot'] > NHIEU_LUOT]:
        ra.append((sum(a['lai'] for a in dai) // 20, f"{len(dai)} agent chạy quá {NHIEU_LUOT} lượt, dài nhất {max(a['luot'] for a in dai)}. Kết thúc rồi giao người mới bằng bản tóm tắt"))
    if chinh and chinh['luot'] > 4 * NHIEU_LUOT:
        ra.append((chinh['lai'] // 40, f"phiên chính đã {chinh['luot']} lượt, đọc lại {so_(chinh['lai'])} token. Xong việc này thì mở phiên mới cho việc khác"))
    return [c for _, c in sorted(ra, reverse=True)[:3]]


def tom(im=False):
    """In số đo của phiên đang mở. im: không có nhật ký thì không nói gì (bộ kiểm gọi kèm)."""
    chinh, con = phien()
    c, ds = do(chinh) if chinh else None, [a for a in map(do, con) if a]
    if not c and not ds:
        if not im:
            print('Máy này không lưu nhật ký phiên nên không đo được. Để trống trường do, đừng ước.')
        return 1
    het = [*([c] if c else []), *ds]
    so = {k: sum(a[k] for a in het) for k in ('moi', 'lai', 'ra', 'luot')}
    print(f'PHIÊN NÀY: {len(ds)} agent | lượt {so_(so["luot"])} | ' + ' | '.join(f'{t} {so_(so[k])}' for k, t, _ in COT))
    for p in phi(c, ds):
        print('  Phí: ' + p)
    print('  Ghi vào dòng Sổ: "do": ' + json.dumps(so | {'agent': len(ds)}))
    return 0


def main(duong):
    if duong == ['--phien']:
        return tom()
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
