import json
import os
from datetime import datetime

import requests

HEADERS = {"Content-Type": "application/json"}


def _base_domain() -> str:
    # 테스트 인증키는 sboapi 전용. Secret 미설정 시 테스트 서버 사용.
    use_test = os.getenv("ECOUNT_USE_TEST_SERVER", "true").lower() == "true"
    return "sboapi" if use_test else "oapi"


def get_zone(com_code: str) -> str:
    base_domain = _base_domain()
    url = f"https://{base_domain}.ecount.com/OAPI/V2/Zone"
    response = requests.post(url, json={"COM_CODE": com_code}, headers=HEADERS, timeout=30)
    data = response.json()

    if str(data.get("Status")) != "200":
        raise RuntimeError(f"Zone lookup failed: {data}")

    return data["Data"]["ZONE"]


def login(com_code: str, user_id: str, api_cert_key: str, zone: str) -> str:
    base_domain = _base_domain()
    url = f"https://{base_domain}{zone}.ecount.com/OAPI/V2/OAPILogin"
    payload = {
        "COM_CODE": com_code,
        "USER_ID": user_id,
        "API_CERT_KEY": api_cert_key,
        "LAN_TYPE": "ko-KR",
        "ZONE": zone,
    }
    response = requests.post(url, json=payload, headers=HEADERS, timeout=30)
    data = response.json()

    if str(data.get("Status")) != "200":
        raise RuntimeError(f"Login failed: {data}")

    data_block = data.get("Data", {})
    login_code = str(data_block.get("Code", ""))
    if login_code and login_code not in ("00", "0"):
        message = data_block.get("Message") or data
        raise RuntimeError(
            f"Login rejected (Code={login_code}): {message}. "
            "테스트 인증키면 ECOUNT_USE_TEST_SERVER=true 로 설정하세요."
        )

    datas = data_block.get("Datas") if isinstance(data_block, dict) else None
    if isinstance(datas, dict):
        session_id = datas.get("SESSION_ID")
    else:
        session_id = None

    if not session_id and isinstance(data_block, dict):
        session_id = data_block.get("SESSION_ID") or data_block.get("SessionId")

    if not session_id:
        raise RuntimeError(
            f"SESSION_ID not found in login response: {data_block}. "
            "테스트 인증키면 ECOUNT_USE_TEST_SERVER=true 로 설정하세요."
        )

    return session_id


def fetch_inventory(
    session_id: str,
    zone: str,
    wh_cd: str = "",
    base_date: str | None = None,
) -> list[dict]:
    base_domain = _base_domain()
    if base_date is None:
        base_date = datetime.now().strftime("%Y%m%d")

    url = (
        f"https://{base_domain}{zone}.ecount.com/OAPI/V2/"
        f"InventoryBalance/GetListInventoryBalanceStatusByLocation"
        f"?SESSION_ID={session_id}"
    )
    payload = {
        "BASE_DATE": base_date,
        "WH_CD": wh_cd,
        "PROD_CD": "",
        "BAL_FLAG": "N",
        "DEL_GUBUN": "N",
        "DEL_LOCATION_YN": "N",
    }
    response = requests.post(url, data=json.dumps(payload), headers=HEADERS, timeout=60)
    data = response.json()

    if str(data.get("Status")) != "200":
        raise RuntimeError(f"Inventory lookup failed: {data.get('Errors', data)}")

    return data["Data"].get("Result", [])


def get_inventory_items(
    com_code: str,
    user_id: str,
    api_cert_key: str,
    wh_cd: str = "",
) -> list[dict]:
    zone = get_zone(com_code)
    session_id = login(com_code, user_id, api_cert_key, zone)
    return fetch_inventory(session_id, zone, wh_cd=wh_cd)
