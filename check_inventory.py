import os
import sys
from datetime import datetime

import requests
from dotenv import load_dotenv

from ecount_client import get_inventory_items

load_dotenv()

COM_CODE = os.getenv("ECOUNT_COM_CODE")
USER_ID = os.getenv("ECOUNT_USER_ID")
API_CERT_KEY = os.getenv("ECOUNT_API_KEY")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")
WH_CD = os.getenv("ECOUNT_WH_CD") or "200"
THRESHOLD = int(os.getenv("LOW_STOCK_THRESHOLD") or "100")
MAX_SLACK_ITEMS = int(os.getenv("MAX_SLACK_ITEMS") or "30")


def parse_qty(item: dict) -> int:
    return int(float(item.get("BAL_QTY", 0)))


def find_low_stock(items: list[dict], threshold: int) -> list[dict]:
    low_stock = [item for item in items if parse_qty(item) < threshold]
    return sorted(low_stock, key=parse_qty)


def build_slack_message(low_stock: list[dict], threshold: int, wh_cd: str) -> dict:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    count = len(low_stock)

    lines = [
        f"*{count}개 품목*이 재고 {threshold}개 미만입니다. (기준: {now})",
        f"창고 코드: `{wh_cd or '전체'}`",
        "",
    ]

    shown = low_stock[:MAX_SLACK_ITEMS]
    for item in shown:
        wh_name = item.get("WH_DES", "-")
        prod_name = item.get("PROD_DES", "-")
        prod_cd = item.get("PROD_CD", "")
        qty = parse_qty(item)
        lines.append(f"• `{prod_cd}` {prod_name} | {wh_name} | *{qty}개*")

    if count > MAX_SLACK_ITEMS:
        lines.append(f"\n... 외 {count - MAX_SLACK_ITEMS}개 품목")

    return {
        "text": f"[재고 부족 알림] {count}개 품목이 {threshold}개 미만",
        "blocks": [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": "재고 부족 알림"},
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": "\n".join(lines)},
            },
        ],
    }


def send_slack_alert(payload: dict) -> None:
    response = requests.post(SLACK_WEBHOOK_URL, json=payload, timeout=30)
    response.raise_for_status()


def main() -> int:
    missing = [
        name
        for name, value in [
            ("ECOUNT_COM_CODE", COM_CODE),
            ("ECOUNT_USER_ID", USER_ID),
            ("ECOUNT_API_KEY", API_CERT_KEY),
            ("SLACK_WEBHOOK_URL", SLACK_WEBHOOK_URL),
        ]
        if not value
    ]
    if missing:
        print(f"Missing env vars: {', '.join(missing)}")
        return 1

    use_test = os.getenv("ECOUNT_USE_TEST_SERVER", "true")
    print(f"Ecount server: {'test (sboapi)' if use_test.lower() == 'true' else 'production (oapi)'}")

    try:
        print(f"Fetching inventory (WH_CD={WH_CD or 'all'})...")
        items = get_inventory_items(COM_CODE, USER_ID, API_CERT_KEY, wh_cd=WH_CD)
        print(f"Total items: {len(items)}")

        low_stock = find_low_stock(items, THRESHOLD)
        print(f"Low stock (< {THRESHOLD}): {len(low_stock)}")

        if not low_stock:
            print("No low stock items. Slack alert skipped.")
            return 0

        payload = build_slack_message(low_stock, THRESHOLD, WH_CD)
        send_slack_alert(payload)
        print(f"Slack alert sent for {len(low_stock)} items.")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
