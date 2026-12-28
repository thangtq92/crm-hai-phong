"""Soi máy trước khi chạy bộ kiểm: CPU đang bận quá 60% thì nói rõ chương trình nào đang chiếm rồi chờ. Không tắt chương trình của ai.
Lý do: máy nặng thì phép có đo giờ hỏng oan, phải chạy lại cả lượt (28/12: 13 phút)."""
import json
import subprocess
import time

import chay_kiem

NGUONG, CHO = 60, 600  # %; chờ nhiều nhất mấy giây
_PS = r"""$ErrorActionPreference='SilentlyContinue'; $n=[Environment]::ProcessorCount; $a=@{}; Get-Process | %{ $a[$_.Id]=$_.CPU }; Start-Sleep 2
$r = Get-Process | ?{ $a.ContainsKey($_.Id) -and $_.CPU -gt $a[$_.Id] } | %{ [pscustomobject]@{ id=$_.Id; ten=$_.ProcessName; cpu=[math]::Round(($_.CPU-$a[$_.Id])/2/$n*100,1) } } | Sort-Object cpu -Descending | Select-Object -First 12
$l=@{}; Get-CimInstance Win32_Process | %{ $l[[int]$_.ProcessId]=$_.CommandLine }; ConvertTo-Json -Compress @($r | %{ [pscustomobject]@{ ten=$_.ten; cpu=$_.cpu; lenh=[string]$l[[int]$_.id] } })"""


def ten_goi(ten, lenh):
    """Tên dễ hiểu của một chương trình: tệp đang chạy và việc nó thuộc về. Không in cả dòng lệnh, vì trong đó có thể có thứ không nên hiện."""
    import re
    tep = re.search(r'([\w.-]+\.(?:py|mjs|cjs|js|sh|ps1))(?=["\s]|$)', lenh or '')
    viec = re.search(r'crm-viec[\\/]+([\w-]+)', lenh or '')
    return ten + (f' {tep[1]}' if tep else '') + (f' (việc {viec[1]})' if viec and not viec[1].startswith('_') else '')


def dang_chiem(it_nhat=2, nhieu=6):
    """[(tên, % CPU cả máy)] chiếm nhiều nhất, gộp các tiến trình cùng tên."""
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-Command', '[Console]::OutputEncoding=[Text.Encoding]::UTF8; ' + _PS], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        ds = json.loads(r.stdout or '[]')
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []
    gom = {}
    for x in ds if isinstance(ds, list) else [ds]:
        if x['ten'] not in ('Idle', 'powershell'):
            t = ten_goi(x['ten'], x['lenh'])
            gom[t] = gom.get(t, 0) + x['cpu']
    return [(t, c) for t, c in sorted(gom.items(), key=lambda x: -x[1]) if c >= it_nhat][:nhieu]


def do_cpu(giay=3):
    m = chay_kiem.May()
    time.sleep(giay)
    return m.cpu()


def cho(noi=print, toi_da=CHO, nguong=NGUONG, do=do_cpu, ke=dang_chiem, ngu=time.sleep):
    """Chờ tới khi CPU xuống dưới ngưỡng hai lần đo liền. Trả True nếu máy rảnh, False nếu hết giờ chờ mà vẫn bận."""
    bd, bao, ranh = 0, None, 0
    while True:
        c = do()
        ranh = ranh + 1 if c <= nguong else 0
        if ranh and (bao is None or ranh > 1):
            if bao is not None:
                noi(f'Máy đã rảnh: CPU {c:.0f}%, chờ hết {bd:.0f} giây')
            return True
        if not ranh and (bao is None or bd - bao >= 60):
            noi(f'Máy đang bận: CPU {c:.0f}%, ngưỡng {nguong}%. Đang chiếm: ' + (', '.join(f'{t} {x:.0f}%' for t, x in ke()) or 'không đọc được danh sách'))
            if bao is None:
                noi(f'Chờ máy rảnh, nhiều nhất {toi_da // 60} phút. Việc nào của bạn thì tự dừng cho nhanh, lệnh này không tắt của ai')
            bao = bd
        if bd >= toi_da:
            noi('Máy vẫn bận, chạy luôn. Phép có đo giờ hỏng thì xem lại trên máy rảnh trước khi kết luận')
            return False
        ngu(10)
        bd += 13
