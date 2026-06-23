# Ecount 재고 부족 Slack 알림 — 운영 SOP

Ecount ERP 재고를 조회하여 **100개 미만 품목**을 Slack으로 알리는 자동화 도구입니다.

- **알림 시각 (KST):** 매일 **10:00**, **14:00** (총 2회)
- **대상 창고:** 인천창고 (`WH_CD=200`)
- **실행 위치:** 회사 PC (Ecount API IP 등록 필요)
- **코드 저장소:** https://github.com/BLOG-8109/ecount

---

## 1. 목적

| 항목 | 내용 |
|------|------|
| 목적 | 재고 100개 미만 품목을 Slack으로 공유 |
| 알림 채널 | Slack Incoming Webhook 연결 채널 |
| 후속 조치 | 입고일정 문의 → **SCM팀** |

---

## 2. 폴더 구성

```
ecount/
├── README.md              ← 본 SOP
├── .env                   ← API/Slack 설정 (직접 작성, Git 업로드 금지)
├── .env.example           ← 설정 예시
├── check_inventory.py     ← 재고 조회 + Slack 알림 (자동 실행용)
├── ecount_client.py       ← Ecount API 공통 모듈
├── zone.py                ← 재고 전체 목록 수동 조회 (테스트용)
├── run_alert.bat          ← 더블클릭 / 작업 스케줄러 실행 파일
├── requirements.txt       ← Python 패키지 목록
└── .venv/                 ← Python 가상환경 (설치 시 자동 생성)
```

---

## 3. 사전 준비

### 3-1. PC 요구사항

- Windows 10 이상
- Python 3.11 설치  
  https://www.python.org/downloads/  
  (설치 시 **Add Python to PATH** 체크)
- 인터넷 연결
- **Ecount API IP 등록된 회사 PC**에서만 동작

### 3-2. Ecount API 설정

1. Ecount ERP → **API인증키발급**
2. API 인증키 발급
3. **IP등록**에 해당 PC(또는 사무실) 공인 IP 등록
4. 아래 정보 확보

| 항목 | 설명 |
|------|------|
| 회사코드 (`ECOUNT_COM_CODE`) | 6자리 |
| API 아이디 (`ECOUNT_USER_ID`) | API 전용 ID |
| API 인증키 (`ECOUNT_API_KEY`) | 발급받은 키 |

> **테스트용 인증키**는 `ECOUNT_USE_TEST_SERVER=true` 필수  
> **운영용 인증키**는 `ECOUNT_USE_TEST_SERVER=false`

### 3-3. Slack Webhook 설정

1. https://api.slack.com/apps → 앱 생성
2. **Incoming Webhooks** 활성화
3. 알림 받을 채널 선택 후 Webhook URL 복사
4. `.env` 파일의 `SLACK_WEBHOOK_URL`에 입력

---

## 4. 최초 설치 (1회)

### 4-1. 폴더 배치

프로젝트 폴더를 고정 경로에 둡니다. (예: `C:\ecount`)

> Desktop 등 사용자별 경로보다 **고정 경로**를 권장합니다.

### 4-2. 가상환경 및 패키지 설치

PowerShell에서 프로젝트 폴더로 이동 후 실행:

```powershell
cd C:\ecount

python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### 4-3. `.env` 파일 작성

`.env.example`을 복사하여 `.env` 생성 후 값 입력:

```powershell
copy .env.example .env
notepad .env
```

```env
ECOUNT_COM_CODE=회사코드
ECOUNT_USER_ID=API아이디
ECOUNT_API_KEY=API인증키
ECOUNT_WH_CD=200
ECOUNT_USE_TEST_SERVER=true

SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...

LOW_STOCK_THRESHOLD=100
ALERT_SCHEDULE_HOURS=10,14
```

---

## 5. 수동 테스트

### 5-1. 재고 알림 테스트

```powershell
cd C:\ecount
.\run_alert.bat
```

또는:

```powershell
cd C:\ecount
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe check_inventory.py
```

### 5-2. 정상 출력 예시

```
Ecount server: test (sboapi)
Fetching inventory (WH_CD=200)...
Total items: 220
Low stock (< 100): 32
Slack alert sent for 32 items.
```

### 5-3. 재고 전체 목록 확인 (선택)

```powershell
.\.venv\Scripts\python.exe zone.py
```

---

## 6. 자동 실행 등록 (작업 스케줄러)

**매일 KST 10:00, 14:00**에 `run_alert.bat` 실행

### 6-1. 등록 절차

1. **작업 스케줄러** 실행 (`taskschd.msc`)
2. **작업 만들기** → 이름: `Ecount 재고 Slack 알림`
3. **트리거** 탭 → **새로 만들기**
   - 시작: **매일**
   - 시간: **10:00:00** → 확인
4. 동일하게 **14:00:00** 트리거 추가
5. **동작** 탭 → **새로 만들기**
   - 프로그램/스크립트: `C:\ecount\run_alert.bat`
   - 시작 위치: `C:\ecount`
6. **조건** 탭 → "컴퓨터의 AC 전원이 켜져 있을 때만" 필요 시 해제
7. **설정** 탭 → "놓친 경우 가능한 한 빨리 실행" 체크 권장
8. 저장

### 6-2. PC 유의사항

| 항목 | 내용 |
|------|------|
| PC 전원 | 알림 시각에 PC가 **켜져 있어야** 함 |
| 절전/hibernate | 알림 누락 가능 → 절전 해제 권장 |
| IP 변경 | 공인 IP 변경 시 Ecount **IP 재등록** 필요 |

---

## 7. Slack 알림 형식

```
:urgent: 재고 100개 미만 알림 (기준: 2026-06-23 10:00) / 입고일정 문의 : SCM

• `21490R` 어니언뉴페어_스팟 패치_베이직(24매)_유럽용 | *-5,268개*
• `12345` 품목명 | *58개*
...
```

| 규칙 | 설명 |
|------|------|
| 알림 조건 | 재고 **100개 미만** (0, 마이너스 포함) |
| 수량 표시 | 천 단위 콤마 (예: `53,459개`) |
| 미발송 | 100개 미만 품목이 **없으면** Slack 전송 안 함 |

---

## 8. 설정 변경

`.env` 수정 후 저장. 다음 실행부터 적용됩니다.

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `ECOUNT_WH_CD` | `200` | 창고 코드 (인천창고) |
| `LOW_STOCK_THRESHOLD` | `100` | 알림 기준 수량 |
| `ECOUNT_USE_TEST_SERVER` | `true` | 테스트 서버 사용 여부 |
| `ALERT_SCHEDULE_HOURS` | `10,14` | 알림 시각 (KST, 참고용) |

---

## 9. 장애 대응

| 증상 | 원인 | 조치 |
|------|------|------|
| `Missing env vars` | `.env` 미작성/누락 | `.env` 항목 확인 |
| `허용되지 않은 IP` | PC IP 미등록 | Ecount ERP → API인증키 → **IP등록** |
| `테스트용 인증키입니다` | 운영 서버 접속 | `.env` → `ECOUNT_USE_TEST_SERVER=true` |
| `Login failed` | 아이디/키 오류 | Ecount API 설정 재확인 |
| Slack 미수신 | Webhook 오류 | `SLACK_WEBHOOK_URL` 재확인, 채널 권한 확인 |
| 알림 없음 (에러 없음) | 100개 미만 품목 없음 | 정상 (전송 생략) |
| `ModuleNotFoundError` | 패키지 미설치 | `pip install -r requirements.txt` 재실행 |

---

## 10. 보안 수칙

- `.env` 파일은 **GitHub/Git에 업로드 금지** (`.gitignore` 처리됨)
- API 키, Slack Webhook URL **외부 공유 금지**
- 키 유출 시 Ecount **인증키 재발급**, Slack **Webhook 재생성**

---

## 11. GitHub Actions (참고)

저장소에 GitHub Actions 워크플로가 포함되어 있으나, Ecount **IP 고정 등록**이 필요해 **GitHub 클라우드 runner IP는 사용 불가**합니다.

→ **회사 PC + 작업 스케줄러** 방식으로 운영합니다.

---

## 12. 담당 및 문의

| 구분 | 담당 |
|------|------|
| 입고일정 / 재고 보충 | **SCM팀** |
| 프로그램 설치·오류 | IT / 자동화 담당자 |
| Ecount API·IP 등록 | ERP 관리자 |

---

## 13. 변경 이력

| 날짜 | 내용 |
|------|------|
| 2026-06-23 | 최초 SOP 작성 — KST 10시/14시 Slack 재고 알림 |
