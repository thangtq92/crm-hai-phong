#!/bin/bash
# Cai phan khoi tao khach thue len may chu. Chay lai duoc nhieu lan. Khong tao khach nao, khong dung CRM dang chay.
# Dung: cai.sh <dia chi may chu> <duoi ten mien>   (cac tep cung thu muc voi tep nay)
set -euo pipefail
IP=${1:?thieu dia chi}; DUOI=${2:?thieu duoi ten mien}; D=$(cd "$(dirname "$0")" && pwd); C=/etc/caddy/Caddyfile
[[ $IP =~ ^[0-9.]{7,15}$ && $DUOI =~ ^[a-z0-9.-]{4,60}$ ]] || { echo "dia chi hoac ten mien khong dung"; exit 1; }
install -d -m 711 -o root -g root /etc/crm-khach /var/lib/crm-khach
install -d -m 750 -o root -g crm /var/lib/crm-khach/_ket-qua
install -d -m 700 -o root -g root /var/backups/crm-khach
install -d -m 755 -o root -g root /etc/caddy/khach /usr/local/lib/crm-khach
install -d -m 700 -o crm -g crm /var/lib/crm-hai-phong/khach /var/lib/crm-hai-phong/khach/yeu-cau
install -m 755 -o root -g root "$D/khach_crm.py" /usr/local/sbin/khach-crm
install -m 755 -o root -g root "$D/goi_du_lieu.py" /usr/local/lib/crm-khach/goi-du-lieu.py
install -m 644 -o root -g root "$D/khach_nen.py" /usr/local/lib/crm-khach/khach_nen.py
printf '{"ip": "%s", "duoi": ["%s"]}\n' "$IP" "$DUOI" > /etc/crm-khach/may-chu.json; chmod 600 /etc/crm-khach/may-chu.json
don_vi() { cat > "/etc/systemd/system/$1"; }
don_vi crm-khach@.service <<'HET'
[Unit]
Description=CRM khach thue %i
After=network.target

[Service]
User=kh-%i
Group=kh-%i
WorkingDirectory=/opt/crm-hai-phong
Environment=HP_HOST=127.0.0.1 HP_PROXY=1 PYTHONUTF8=1 LANG=C.UTF-8 TZ=Asia/Ho_Chi_Minh HP_KHACH=%i HP_GOI=/etc/crm-khach/%i.json
Environment=HP_DU_LIEU=/var/lib/crm-khach/%i/du-lieu HP_DU_AN=/var/lib/crm-khach/%i/du_an
EnvironmentFile=/etc/crm-khach/%i.env
ExecStart=/usr/bin/python3 -X utf8 -B /opt/crm-hai-phong/chay.py
Restart=always
RestartSec=5
KillMode=mixed
TimeoutStopSec=30
UMask=0077
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
RestrictSUIDSGID=yes
CapabilityBoundingSet=
ReadWritePaths=/var/lib/crm-khach/%i
InaccessiblePaths=-/var/lib/crm-hai-phong -/var/lib/crm-demo -/var/lib/crm-khach/_ket-qua -/var/backups
MemoryMax=400M
TasksMax=300
CPUWeight=50

[Install]
WantedBy=multi-user.target
HET
don_vi khach-crm.service <<< $'[Unit]\nDescription=Lam yeu cau khach thue\n[Service]\nType=oneshot\nExecStart=/usr/local/sbin/khach-crm xu-ly\nTimeoutStartSec=20min'
don_vi khach-crm.path <<< $'[Unit]\nDescription=Cho yeu cau khach thue\n[Path]\nPathExistsGlob=/var/lib/crm-hai-phong/khach/yeu-cau/*.json\n[Install]\nWantedBy=multi-user.target'
don_vi khach-crm-gio.service <<< $'[Unit]\nDescription=Tinh trang khach thue\n[Service]\nType=oneshot\nExecStart=/usr/local/sbin/khach-crm cap-nhat'
don_vi khach-crm-gio.timer <<< $'[Unit]\nDescription=Tinh trang khach thue, 5 phut mot lan\n[Timer]\nOnBootSec=2min\nOnUnitActiveSec=5min\n[Install]\nWantedBy=timers.target'
don_vi khach-crm-sao.service <<< $'[Unit]\nDescription=Sao luu khach thue\n[Service]\nType=oneshot\nNice=15\nExecStart=/usr/local/sbin/khach-crm sao\nTimeoutStartSec=2h'
don_vi khach-crm-sao.timer <<< $'[Unit]\nDescription=Sao luu khach thue hang ngay\n[Timer]\nOnCalendar=*-*-* 03:20:00 Asia/Ho_Chi_Minh\nPersistent=true\n[Install]\nWantedBy=timers.target'
if ! grep -q '^import /etc/caddy/khach/' $C; then
  cp -p $C "$C.truoc-khach"; printf '\nimport /etc/caddy/khach/*.caddy\n' >> $C
  if ! runuser -u caddy -- env HOME=/var/lib/caddy /usr/local/bin/caddy validate --adapter caddyfile --config $C >/tmp/caddy-kiem.txt 2>&1; then
    cp -p "$C.truoc-khach" $C; tail -5 /tmp/caddy-kiem.txt; echo "Khai bao web khong hop le, da tra ban cu"; exit 1
  fi
  systemctl reload caddy-crm
fi
systemctl daemon-reload
systemctl enable --now khach-crm.path khach-crm-gio.timer khach-crm-sao.timer
/usr/local/sbin/khach-crm cap-nhat
cat /var/lib/crm-khach/_ket-qua/_may.json; echo; echo "XONG, chua co khach nao duoc tao"
