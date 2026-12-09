#!/bin/bash
# Instala o mancer-linux como serviço systemd. Rodar: sudo bash install.sh
set -e
[ "$(id -u)" = 0 ] || { echo "rode com sudo"; exit 1; }
cd "$(dirname "$0")"
sed -i 's/\r$//' mancer-linux.py   # caso tenha vindo do Windows com CRLF
install -m 755 mancer-linux.py /usr/local/bin/mancer-linux
cat > /etc/systemd/system/mancer-linux.service <<'EOF'
[Unit]
Description=MANCER: temperatura da CPU no display do water cooler
After=multi-user.target

[Service]
ExecStart=/usr/bin/python3 /usr/local/bin/mancer-linux
Restart=always
RestartSec=5
# Calibração (descomente e ajuste):
#Environment=MANCER_CPU_OFFSET=0

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now mancer-linux
sleep 3
systemctl --no-pager status mancer-linux | head -12
