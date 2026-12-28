"""Dựng một máy Linux giả bằng tệp (/proc và cgroup thu nhỏ) để thử phần đọc RAM trên máy nào cũng được. Dùng: may_o_dau_kiem.py, hoặc đặt HP_PROC, HP_CG cho máy mẫu."""
import os

# MB, gần với một máy chủ 2 GB thật
TONG, TRONG, SAN_DUNG = 1962, 231, 931
DICH_VU = {'system.slice/crm.service': 380, 'system.slice/crm-demo.service': 185, 'system.slice/system-crm\\x2dkhach.slice/crm-khach@mot.service': 64, 'system.slice/fail2ban.service': 38, 'system.slice/fwupd.service': 38,
           'system.slice/systemd-journald.service': 24, 'system.slice/caddy-crm.service': 21, 'system.slice/cron.service': 1, 'user.slice/user-0.slice/session-9.scope': 14}


def ghi(tep, chu):
    os.makedirs(os.path.dirname(tep), exist_ok=True)
    with open(tep, 'w') as f:
        f.write(chu)


def chuong_trinh(goc, pid, mb):
    ghi(f'{goc}/proc/{pid}/smaps_rollup', f'00-ff ---p 0 00:00 0 [rollup]\nRss: {(mb + 9) * 1024} kB\nPss: {(mb + 4) * 1024} kB\nPss_Anon: {(mb - 1) * 1024} kB\nPss_File: 4096 kB\nPss_Shmem: 1024 kB\n')


def dung(goc, pid):
    """pid: {mã tiến trình: MB}. Trả (thư mục proc, thư mục cgroup)."""
    ghi(f'{goc}/proc/meminfo', f'MemTotal: {TONG * 1024} kB\nMemFree: {TRONG * 1024} kB\nMemAvailable: {SAN_DUNG * 1024} kB\nSwapTotal: 4093952 kB\nSwapFree: 4026368 kB\n')
    ghi(f'{goc}/proc/swaps', 'Filename Type Size Used Priority\n/swapfile file 4093948 67584 -2\n')
    ghi(f'{goc}/proc/self/cgroup', '0::/system.slice/crm.service\n')
    for p, mb in pid.items():
        chuong_trinh(goc, p, mb)
    for d, mb in DICH_VU.items():
        ghi(f'{goc}/cg/{d.replace(chr(92) + "x2d", "-")}/memory.stat', f'anon {mb * 2**20}\nfile {500 * 2**20}\nkernel_stack 0\npagetables 0\n')
    return f'{goc}/proc', f'{goc}/cg'
