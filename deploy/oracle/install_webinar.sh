#!/usr/bin/env bash
set -euo pipefail

# Run on the same Oracle Cloud VM where telegram-expense-bot is installed:
#   chmod +x deploy/oracle/install_webinar.sh
#   sudo ./deploy/oracle/install_webinar.sh
#
# Then fill in the settings:
#   sudo nano /etc/telegram-webinar-bot.env
# and restart:
#   sudo systemctl restart telegram-webinar-bot

APP_DIR="/opt/telegram-expense-bot"
DATA_DIR="/var/lib/telegram-webinar-bot"
ENV_FILE="/etc/telegram-webinar-bot.env"
SERVICE_NAME="telegram-webinar-bot"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run with sudo: sudo ./deploy/oracle/install_webinar.sh"
  exit 1
fi

if [[ ! -d "$APP_DIR/.git" ]]; then
  echo "Repository not found at $APP_DIR. Install telegram-expense-bot first (deploy/oracle/install.sh)."
  exit 1
fi

install -d -o expensebot -g expensebot "$DATA_DIR"

if [[ ! -f "$ENV_FILE" ]]; then
  cat > "$ENV_FILE" <<'EOF'
WEBINAR_BOT_TOKEN=PASTE_NEW_TOKEN_HERE
WEBINAR_DB_PATH=/var/lib/telegram-webinar-bot/webinar.db
WEBINAR_START_AT=2026-12-10T19:00:00+03:00
WEBINAR_LINK=PASTE_WEBINAR_LINK_HERE
CHECKLIST_LINK=https://raw.githubusercontent.com/melnikovad74/telegram-expense-bot/main/webinar_assets/checklist.pdf
EOF
  chmod 600 "$ENV_FILE"
  chown root:root "$ENV_FILE"
  echo
  echo "Created $ENV_FILE. Fill in:"
  echo "  WEBINAR_BOT_TOKEN   - new token from @BotFather (/newbot)"
  echo "  WEBINAR_START_AT    - webinar start, ISO 8601 with timezone (Moscow is +03:00)"
  echo "  WEBINAR_LINK        - link to the broadcast"
  echo " CHECKLIST_LINK      - prefilled: checklist PDF from this public repo (works after merge to main)"
fi

cat > "/etc/systemd/system/$SERVICE_NAME.service" <<EOF
[Unit]
Description=Telegram Webinar Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=expensebot
Group=expensebot
WorkingDirectory=$APP_DIR
EnvironmentFile=$ENV_FILE
ExecStart=$APP_DIR/.venv/bin/python $APP_DIR/webinar_bot.py
Restart=always
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full
ReadWritePaths=$DATA_DIR

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable "$SERVICE_NAME"
echo
echo "Installation prepared."
echo "1) Edit settings: sudo nano $ENV_FILE"
echo "2) Start:         sudo systemctl start $SERVICE_NAME"
echo "3) Status:        sudo systemctl status $SERVICE_NAME --no-pager"
echo "4) Logs:          sudo journalctl -u $SERVICE_NAME -n 50 --no-pager"
