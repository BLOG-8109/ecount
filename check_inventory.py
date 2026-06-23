import os
import sys
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

from ecount_client import get_inventory_items

load_dotenv()

KST = timezone(timedelta(hours=9))

COM_CODE = os.getenv("ECOUNT_COM_CODE")
USER_ID = os.getenv("ECOUNT_USER_ID")
API_CERT_KEY = os.getenv("ECOUNT_API_KEY")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")
WH_CD = os.getenv("ECOUNT_WH_CD") or "200"
THRESHOLD = int(os.getenv("LOW_STOCK_THRESHOLD") or "100")
SLACK_SECTION_CHAR_LIMIT = 2900


def parse_qty(item: dict) -> int:
    return int(float(item.get("BAL_QTY", 0)))


def find_low_stock(items: list[dict], threshold: int) -> list[dict]:
    low_stock = [item for item in items if parse_qty(item) < threshold]
    return sorted(low_stock, key=parse_qty)


def format_qty(qty: int) -> str:
    return f"{qty:,}개"


def format_item_line(item: dict) -> str:
    prod_name = item.get("PROD_DES", "-")
    prod_cd = item.get("PROD_CD", "")
    qty = parse_qty(item)
    return f"• `{prod_cd}` {prod_name} | *{format_qty(qty)}*"


def chunk_lines(lines: list[str], max_chars: int = SLACK_SECTION_CHAR_LIMIT) -> list[list[str]]:
    chunks: list[list[str]] = []
    current: list[str] = []
    current_len = 0

    for line in lines:
        line_len = len(line) + 1
        if current and current_len + line_len > max_chars:
            chunks.append(current)
            current = [line]
            current_len = line_len
        else:
            current.append(line)
            current_len += line_len

    if current:
        chunks.append(current)

    return chunks


def build_slack_message(low_stock: list[dict], threshold: int) -> dict:
    now = datetime.now(KST).strftime("%Y-%m-%d %H:%M")
    count = len(low_stock)

    summary = f":urgent: 재고 {threshold}개 미만 알림 (기준: {now}) / 입고일정 문의 : SCM\n"
    item_lines = [format_item_line(item) for item in low_stock]

    blocks: list[dict] = [
        {
            "type": "section",
            "text": {"type": "mrkdwn", "text": summary},
        },
    ]

    for chunk in chunk_lines(item_lines):
        blocks.append(
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": "\n".join(chunk)},
            }
        )

    return {
        "text": f":urgent:재고 {threshold}개 미만 알림 (기준: {now})",
        "blocks": blocks,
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

        payload = build_slack_message(low_stock, THRESHOLD)
        send_slack_alert(payload)
        print(f"Slack alert sent for {len(low_stock)} items.")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
