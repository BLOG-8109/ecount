import os
from dotenv import load_dotenv
import requests
import json
from datetime import datetime
import sys

# ==========================================
# 0. .env 파일 세팅
# ==========================================
load_dotenv() 

COM_CODE = os.getenv("ECOUNT_COM_CODE")
USER_ID = os.getenv("ECOUNT_USER_ID")
API_CERT_KEY = os.getenv("ECOUNT_API_KEY")

if not all([COM_CODE, USER_ID, API_CERT_KEY]):
    print("❌ .env 설정 오류")
    sys.exit()

IS_TEST_SERVER = True 
BASE_DOMAIN = "sboapi" if IS_TEST_SERVER else "oapi"

headers = {'Content-Type': 'application/json'}

# ==========================================
# [STEP 1] Zone 정보 조회
# ==========================================
print("1. Zone 정보를 조회합니다...")
zone_url = f"https://{BASE_DOMAIN}.ecount.com/OAPI/V2/Zone"
zone_payload = {"COM_CODE": COM_CODE}

zone_response = requests.post(zone_url, json=zone_payload, headers=headers)
zone_data = zone_response.json()

if str(zone_data.get("Status")) == "200":
    ZONE = zone_data["Data"]["ZONE"]
    print(f"✅ Zone 확인 완료: {ZONE}\n")
else:
    print("❌ Zone 조회 실패")
    sys.exit()

# ==========================================
# [STEP 2] 로그인 및 Session ID 발급
# ==========================================
print("2. 로그인을 시도합니다...")
login_url = f"https://{BASE_DOMAIN}{ZONE}.ecount.com/OAPI/V2/OAPILogin" 
login_payload = {
    "COM_CODE": COM_CODE,
    "USER_ID": USER_ID,
    "API_CERT_KEY": API_CERT_KEY,
    "LAN_TYPE": "ko-KR",
    "ZONE": ZONE
}

login_response = requests.post(login_url, json=login_payload, headers=headers)
login_data = login_response.json()

if str(login_data.get("Status")) == "200":
    data_block = login_data.get("Data", {})
    
    # ★ 수정된 부분: Data 안에 있는 Datas 폴더를 먼저 열고 그 안에서 찾습니다.
    if isinstance(data_block, dict) and "Datas" in data_block:
        session_id = data_block["Datas"].get("SESSION_ID")
    else:
        # 혹시 모를 예외 상황 대비
        session_id = data_block.get("SESSION_ID") or data_block.get("SessionId")
        
    if session_id:
        print(f"✅ 로그인 성공! 세션ID 발급 완료.\n")
    else:
        print("❌ 로그인은 200을 반환했으나, 세션 ID를 찾을 수 없습니다.")
        sys.exit()
else:
    print("❌ 로그인 실패!")
    sys.exit()

# ==========================================
# [STEP 3] 창고별 재고현황 조회
# ==========================================
today = datetime.now().strftime("%Y%m%d")
print(f"3. [{today}] 기준 재고 데이터를 요청합니다...\n")

api_url = f"https://{BASE_DOMAIN}{ZONE}.ecount.com/OAPI/V2/InventoryBalance/GetListInventoryBalanceStatusByLocation?SESSION_ID={session_id}"

api_payload = {
    "BASE_DATE": today,
    "WH_CD": "200",      
    "PROD_CD": "",    
    "BAL_FLAG": "N",
    "DEL_GUBUN": "N",
    "DEL_LOCATION_YN": "N"
}

api_response = requests.post(api_url, data=json.dumps(api_payload), headers=headers)
result_data = api_response.json()

if str(result_data.get("Status")) == "200":
    inventory_list = result_data["Data"].get("Result", [])
    total_count = result_data["Data"].get("TotalCnt", 0)
    
    print(f"🎉 총 {total_count}건의 재고 조회 완료!")
    print("-" * 60)
    print(f"{'창고명':<15} | {'품목명':<20} | {'재고수량':<10}")
    print("-" * 60)
    
    if total_count > 0:
        for item in inventory_list:
            wh_name = item.get('WH_DES', '')
            prod_name = item.get('PROD_DES', '')
            qty = int(float(item.get('BAL_QTY', 0))) 
            print(f"{wh_name:<15} | {prod_name:<20} | {qty}개")
    else:
        print("조회된 재고 데이터가 없습니다.")
        
else:
    print("❌ 재고 조회 실패!")
    print(json.dumps(result_data.get("Errors"), indent=4, ensure_ascii=False))