#!/usr/bin/env bash
# Wrapper around Karim's own run command. It does not read Dubizzle itself.
# It runs KARIM_CMD, then emails Mohamed when the run fails or hits a bot check,
# so a silent stop can't happen. All secrets come from /etc/karim.env (never the repo).
#
# /etc/karim.env (root:karim, chmod 640):
#   KARIM_CMD="..."           Karim's run command (taken from the laptop task)
#   ALERT_TO="..."            where failure emails go
#   ALERT_FROM="..."          verified sender
#   RESEND_API_KEY="..."      used only for failure emails
set -u
LOG_DIR=/var/log/karim
mkdir -p "$LOG_DIR"
STAMP=$(date -u +%Y-%m-%dT%H%MZ)
LOG="$LOG_DIR/run-$STAMP.log"

bash -c "$KARIM_CMD" >"$LOG" 2>&1
CODE=$?

REASON=""
if grep -qiE 'security check|captcha|verify (you are|that you are) human|access denied' "$LOG"; then
  REASON="دوبيزل طلّع فحص «إنت مش روبوت» للسيرفر، والتشغيل وقف من غير ما يحاول يعدّيه."
elif [ "$CODE" -ne 0 ]; then
  REASON="التشغيل وقف بخطأ (كود $CODE)."
fi

if [ -n "$REASON" ]; then
  BODY=$(printf '%s\nوقت التشغيل: %s UTC\nآخر سطور السجل:\n%s' "$REASON" "$STAMP" "$(tail -n 15 "$LOG")")
  python3 - "$BODY" <<'PY'
import json, os, sys, urllib.request
body = sys.argv[1]
req = urllib.request.Request(
    "https://api.resend.com/emails",
    data=json.dumps({
        "from": os.environ["ALERT_FROM"],
        "to": [os.environ["ALERT_TO"]],
        "subject": "⚠️ كريم وقف",
        "text": body,
    }).encode(),
    headers={"Authorization": "Bearer " + os.environ["RESEND_API_KEY"],
             "Content-Type": "application/json"},
)
urllib.request.urlopen(req, timeout=30)
PY
  exit 1
fi
exit 0
