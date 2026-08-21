# Shower Care 기능 명세서

본 문서는 현재 `frontend_merged/`와 `backend/` 구현 기준으로 작성되었다.

## 기능 목록

| 기능 ID | 기능명 |
|---|---|
| F-01 | Welcome |
| F-02 | Skin Concern Selection |
| F-03 | AI Shower Plan |
| F-04 | Microphone Permission |
| F-05 | Home / Recommended Time |
| F-06 | Shower Monitoring Start |
| F-07 | Ambient Calibration |
| F-08 | Water Waiting |
| F-09 | Water Detection / Actual Timer Start |
| F-10 | Water Visual Feedback |
| F-11 | Temporary Silence / Resume |
| F-12 | Zero-UI Auto Finish |
| F-13 | Manual Finish |
| F-14 | Target Reached |
| F-15 | Shower Result |
| F-16 | AI Shower Feedback |
| F-17 | Post Shower Skin Check |
| F-18 | Pith Recommendation |
| F-19 | Navigation Shell / ScreenBridge |
| F-20 | Netlify Proxy |

## F-01 Welcome

| 항목 | 내용 |
|---|---|
| 목적 | 사용자를 Shower Care 시작 플로우로 진입시킨다. |
| 진입 조건 | 사용자가 `index.html` 또는 welcome screen에 접근한다. |
| 사용자 입력 | 시작 CTA |
| Frontend 처리 | parent shell의 `show('concerns')` 또는 ScreenBridge navigation |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | 없음 |
| 정상 결과 | 피부 고민 선택 화면으로 이동 |
| Fallback | 없음 |
| 예외 상황 | 없음 |

## F-02 Skin Concern Selection

| 항목 | 내용 |
|---|---|
| 목적 | 샤워 전 피부 고민을 수집한다. |
| 진입 조건 | Welcome 이후 |
| 사용자 입력 | 피부 고민 카드 복수 선택 |
| Frontend 처리 | 선택 카드에 `selected` class 적용, 1개 이상 선택 시 계속 버튼 활성화 |
| Backend 처리 | 없음 |
| API | 다음 단계에서 `/api/shower-plan` 호출 |
| 저장 데이터 | `sessionStorage.skin_concerns` |
| 정상 결과 | 선택값 저장 후 AI 샤워 플랜 요청 |
| Fallback | API 실패 시 권장시간 `480` 저장 |
| 예외 상황 | 미선택 시 계속 진행 불가 |

Mapping:

| 화면 value | 저장/API value |
|---|---|
| `dryness` | `dry` |
| `tightness` | `tight` |
| `sensitivity` | `sensitive` |
| `redness` | `redness` |
| `acne` | `acne` |
| `dullness` | `dullness` |

## F-03 AI Shower Plan

| 항목 | 내용 |
|---|---|
| 목적 | 피부 고민 기반 권장 샤워 시간과 추천 이유 생성 |
| 진입 조건 | 피부 고민 1개 이상 선택 후 계속 |
| 사용자 입력 | `concerns` 배열 |
| Frontend 처리 | `fetch('/api/shower-plan')` 호출 |
| Backend 처리 | OpenAI 호출 후 validation, 실패 시 fallback |
| API | `POST /api/shower-plan` |
| 저장 데이터 | `recommended_seconds`, `recommendation_reason` |
| 정상 결과 | `recommended_seconds`, `reason` 반환 |
| Fallback | `dry/tight/sensitive/itchy` 포함 시 `420`, 그 외 `480` |
| 예외 상황 | OpenAI 오류, invalid seconds, malformed output |

Request:

```json
{
  "concerns": ["dry", "tight"]
}
```

Response:

```json
{
  "recommended_seconds": 390,
  "reason": "..."
}
```

Validation:

- 허용 범위: `300~600초`
- 단위: `30초`
- 허용값: `300, 330, 360, 390, 420, 450, 480, 510, 540, 570, 600`

## F-04 Microphone Permission

| 항목 | 내용 |
|---|---|
| 목적 | 물소리 감지를 위한 브라우저 마이크 권한 요청 |
| 진입 조건 | AI 샤워 플랜 저장 후 permission 화면 |
| 사용자 입력 | 마이크 접근 허용 버튼 |
| Frontend 처리 | `navigator.mediaDevices.getUserMedia()` 호출 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | media stream 변수 |
| 정상 결과 | 권한 성공 시 Home 화면 |
| Fallback | 권한 실패 시 denied 화면 |
| 예외 상황 | 브라우저 권한 거부, 디바이스 없음 |

정책:

- permission 성공만으로 water monitoring이나 timer가 시작되지 않는다.

## F-05 Home / Recommended Time

| 항목 | 내용 |
|---|---|
| 목적 | AI 권장 샤워 시간을 사용자에게 보여준다. |
| 진입 조건 | 마이크 권한 성공 |
| 사용자 입력 | 샤워 시작 CTA |
| Frontend 처리 | `sessionStorage.recommended_seconds`를 읽어 `N분` 또는 `N분 M초` 표시 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | 기존 `recommended_seconds` 사용 |
| 정상 결과 | 샤워 시작 CTA로 active 이동 |
| Fallback | `recommended_seconds` 없으면 `480` |
| 예외 상황 | history/settings 클릭은 timer 시작 안 함 |

## F-06 Shower Monitoring Start

| 항목 | 내용 |
|---|---|
| 목적 | 실제 샤워 시작 전 물소리 monitoring 준비 |
| 진입 조건 | Home에서 샤워 시작 CTA 클릭 |
| 사용자 입력 | `start-shower-btn` 또는 `startSimBtn` |
| Frontend 처리 | `startShowerMonitoring()` 실행, `show('active')`, `startWaterDetection()` |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | `sessionStorage.shower_time = '0'` |
| 정상 결과 | active 화면에서 calibration 시작 |
| Fallback | water detection init error는 console error |
| 예외 상황 | 이미 detector가 있으면 중복 시작 방지 |

중요:

- 이 단계에서는 `startShowerTimer()`를 호출하지 않는다.
- timer는 `00:00` 유지.

## F-07 Ambient Calibration

| 항목 | 내용 |
|---|---|
| 목적 | 현재 환경의 주변 소음 baseline 측정 |
| 진입 조건 | water monitoring 시작 |
| 사용자 입력 | 없음 |
| Frontend 처리 | 3초 동안 `average`, `spread` 누적 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | runtime local `baselineAverage`, `baselineSpread` |
| 정상 결과 | `audioState = 'waiting'` |
| Fallback | sample 없으면 현재 average/spread 사용 |
| 예외 상황 | 없음 |

상수:

- `WATER_CALIBRATION_MS = 3000`

상태 문구:

- `주변 소리를 확인하고 있어요...`

## F-08 Water Waiting

| 항목 | 내용 |
|---|---|
| 목적 | 실제 물소리 최초 감지 대기 |
| 진입 조건 | calibration 완료 |
| 사용자 입력 | 없음 |
| Frontend 처리 | detector loop 유지, START condition 확인 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | 없음 |
| 정상 결과 | 물소리 candidate 누적 또는 waiting 유지 |
| Fallback | 없음 |
| 예외 상황 | 물소리 없으면 `00:00` 유지 |

상태 문구:

- `물소리를 기다리고 있어요...`

## F-09 Water Detection / Actual Timer Start

| 항목 | 내용 |
|---|---|
| 목적 | 실제 샤워 시작 시점 확정 및 timer 시작 |
| 진입 조건 | WAITING 상태 |
| 사용자 입력 | 실제 물소리 |
| Frontend 처리 | Web Audio frequency 분석, START condition, `detectedFrames >= 6` |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | `sessionStartedAt`, `shower_time` |
| 정상 결과 | `WAITING -> WATER`, parent timer 시작 |
| Fallback | 없음 |
| 예외 상황 | false candidate는 reset |

Web Audio 설정:

- `AudioContext`
- `Analyser`
- `fftSize = 2048`
- range: `250~5000Hz`
- active band: `frequency[i] > 24`
- absolute candidate: `average > 18 && spread > 0.18`
- baseline START:
  - `average > baselineAverage + 18`
  - `spread > baselineSpread + 0.12`
- `detectedFrames >= 6`

로그:

- `audio transition: WAITING -> WATER`
- `water monitoring armed`
- `actual shower started`

## F-10 Water Visual Feedback

| 항목 | 내용 |
|---|---|
| 목적 | 물소리 상태와 강도를 active 화면에서 시각적으로 표현 |
| 진입 조건 | active 화면 |
| 사용자 입력 | 실제 audio level |
| Frontend 처리 | parent가 state/intensity postMessage, iframe이 CSS variables 업데이트 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | 없음 |
| 정상 결과 | 물소리 강도에 따라 aqua/glow 강화 |
| Fallback | intensity 없으면 0 |
| 예외 상황 | reduced motion 환경에서는 animation 최소화 |

Message:

```js
{
  type: 'shower-care:water-visual-state',
  state,
  intensity,
  average,
  spread
}
```

Intensity:

- relative: `(average - baselineAverage) / 50`
- absolute: `(average - 20) / 80`
- spread: `(spread - 0.20) / 0.80`
- final: `max(relative, absolute * 0.8 + spread * 0.2)`
- WATER minimum: `0.45`

Smoothing:

- `displayedIntensity += (targetIntensity - displayedIntensity) * 0.12`

## F-11 Temporary Silence / Resume

| 항목 | 내용 |
|---|---|
| 목적 | 샤워 중 잠깐 물을 끄는 상황 지원 |
| 진입 조건 | WATER 상태 |
| 사용자 입력 | 물소리 일시 감소 |
| Frontend 처리 | `nonWaterFrames` 누적 후 SILENCE 전환 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | runtime `lastWaterDetectedAt` |
| 정상 결과 | SILENCE 상태, timer 유지 |
| Fallback | 없음 |
| 예외 상황 | 20초 전 resume 시 WATER 복귀 |

상수:

- `WATER_NON_WATER_FRAMES_TO_SILENCE = 4`
- `WATER_CONTINUE_AVERAGE_MARGIN = 8`
- `WATER_CONTINUE_SPREAD_MARGIN = 0.05`

Resume:

- `SILENCE -> WATER`
- `water resumed`
- timer 재시작 없음

## F-12 Zero-UI Auto Finish

| 항목 | 내용 |
|---|---|
| 목적 | 물소리가 일정 시간 없으면 자동 샤워 종료 |
| 진입 조건 | WATER 확정 이후 SILENCE 상태 |
| 사용자 입력 | 없음 |
| Frontend 처리 | `lastWaterDetectedAt` 기준 20초 경과 확인 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | `shower_time`, `shower_end_reason = water_silence` |
| 정상 결과 | summary 화면 이동 |
| Fallback | 없음 |
| 예외 상황 | 20초 전 WATER resume 시 종료 취소 |

상수:

- `WATER_SILENCE_GRACE_MS = 20_000`

시간 계산:

- 자동 종료는 `lastWaterDetectedAt`을 실제 종료 시점으로 사용한다.
- 마지막 20초 grace period는 `shower_time`에서 제외한다.

## F-13 Manual Finish

| 항목 | 내용 |
|---|---|
| 목적 | 사용자가 직접 샤워 측정을 종료 |
| 진입 조건 | active 화면 |
| 사용자 입력 | `finishShowerBtn` |
| Frontend 처리 | `finishShowerSession('manual')` |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | `shower_time`, `shower_end_reason = manual` |
| 정상 결과 | summary 화면 이동 |
| Fallback | 최초 WATER 전이면 0초 |
| 예외 상황 | 중복 클릭은 `isFinishingShower`로 방지 |

## F-14 Target Reached

| 항목 | 내용 |
|---|---|
| 목적 | 권장시간 도달 시 별도 target reached 화면 표시 |
| 진입 조건 | parent timer가 `recommended_seconds`만큼 경과 |
| 사용자 입력 | target reached 화면 CTA |
| Frontend 처리 | `show('reached')`, 이후 summary 이동 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | `shower_time = recommended_seconds`, `shower_end_reason = target_reached` |
| 정상 결과 | target reached 화면 |
| Fallback | 없음 |
| 예외 상황 | 현재 구현상 timer timeout 기반 |

## F-15 Shower Result

| 항목 | 내용 |
|---|---|
| 목적 | 실제 샤워 결과와 권장 시간을 비교 표시 |
| 진입 조건 | 자동/수동/target 종료 후 |
| 사용자 입력 | 다음 CTA |
| Frontend 처리 | URL `?time` 우선, 없으면 `sessionStorage.shower_time`; progress 계산 |
| Backend 처리 | `/api/shower-feedback` |
| API | `POST /api/shower-feedback` |
| 저장 데이터 | 기존 sessionStorage 읽기 |
| 정상 결과 | 실제 시간, 권장 시간, 피드백 표시 |
| Fallback | API 실패 시 기존 정적 문구 유지 |
| 예외 상황 | malformed `skin_concerns`는 `[]` |

Progress:

- `measured_seconds / recommended_seconds * 100`
- UI width는 `0~100%`로 clamp

## F-16 AI Shower Feedback

| 항목 | 내용 |
|---|---|
| 목적 | 실제 샤워 결과 기반 개인화 피드백 생성 |
| 진입 조건 | summary 화면 load |
| 사용자 입력 | 없음 |
| Frontend 처리 | `skin_concerns`, `recommendation_reason` 읽어 request body 구성 |
| Backend 처리 | OpenAI 호출, 실패 시 fallback |
| API | `POST /api/shower-feedback` |
| 저장 데이터 | 없음 |
| 정상 결과 | `feedback` 표시 |
| Fallback | deterministic feedback |
| 예외 상황 | OpenAI 오류, 빈 응답, 한국어 검증 실패 |

Request:

```json
{
  "measured_seconds": 462,
  "recommended_seconds": 390,
  "concerns": ["dry", "tight"],
  "plan_reason": "..."
}
```

Classification:

| 조건 | 상태 |
|---|---|
| `difference <= -60` | significantly shorter |
| `-59 <= difference <= -31` | slightly shorter |
| `-30 <= difference <= 30` | close |
| `31 <= difference <= 90` | slightly over |
| `difference >= 91` | over |

## F-17 Post Shower Skin Check

| 항목 | 내용 |
|---|---|
| 목적 | 샤워 후 현재 피부 상태 수집 |
| 진입 조건 | summary CTA 이후 |
| 사용자 입력 | 상태 카드 1개 선택 또는 skip |
| Frontend 처리 | 선택 시 `skin_condition` 저장, skip 시 제거 |
| Backend 처리 | 없음 |
| API | 다음 단계에서 `/api/pith-recommend` |
| 저장 데이터 | `sessionStorage.skin_condition` |
| 정상 결과 | recommendation 화면 이동 |
| Fallback | 추천 화면에서 없으면 `normal` |
| 예외 상황 | 저장 없이 skip 가능 |

Mapping:

| 화면 의미 | 저장 value |
|---|---|
| 당김 | `tight` |
| 건조함 | `dry` |
| 민감함 | `sensitive` |
| 가려움 | `itchy` |
| 보통 | `normal` |
| 매우 좋아요 | `great` |

## F-18 Pith Recommendation

| 항목 | 내용 |
|---|---|
| 목적 | 샤워 후 피부 상태 기반 Pith 제품 추천 이유 생성 |
| 진입 조건 | post shower skin check 이후 |
| 사용자 입력 | `skin_condition` |
| Frontend 처리 | `fetch('/api/pith-recommend')`, 추천 3개를 DOM에 삽입 |
| Backend 처리 | OpenAI 호출, 실패 시 fallback |
| API | `POST /api/pith-recommend` |
| 저장 데이터 | `skin_condition` 읽기 |
| 정상 결과 | 제품 3개 추천 이유 표시 |
| Fallback | 기존 static 설명 유지 또는 backend fallback |
| 예외 상황 | response recommendations가 3개가 아니면 DOM 변경 안 함 |

제품 순서:

1. 아우라 하이드레이터
2. 실크 클렌저
3. 카밍 세럼

## F-19 Navigation Shell / ScreenBridge

| 항목 | 내용 |
|---|---|
| 목적 | iframe 기반 화면 전환을 parent shell이 관리 |
| 진입 조건 | 모든 screen |
| 사용자 입력 | link/button click |
| Frontend 처리 | `screen-bridge.js`가 iframe 내부 navigation을 parent message로 전달 |
| Backend 처리 | 없음 |
| API | 없음 |
| 저장 데이터 | 없음 |
| 정상 결과 | parent `show(screen)`으로 hash와 화면 동기화 |
| Fallback | standalone 실행 시 기존 href navigation |
| 예외 상황 | 앱 내부 iframe에서는 기본 anchor navigation preventDefault |

## F-20 Netlify Proxy

| 항목 | 내용 |
|---|---|
| 목적 | Netlify frontend에서 Gabia backend API로 proxy |
| 진입 조건 | production API call |
| 사용자 입력 | 각 기능 요청 |
| Frontend 처리 | 상대경로 `/api/...` 호출 |
| Backend 처리 | Gabia FastAPI |
| API | `/api/*`, `/health` |
| 저장 데이터 | 없음 |
| 정상 결과 | Netlify `_redirects`를 통해 backend 접근 |
| Fallback | backend fallback 정책 |
| 예외 상황 | backend unreachable 시 frontend fallback UI |

`frontend_merged/_redirects`:

```txt
/api/*  http://1.201.116.160:8000/api/:splat  200
/health  http://1.201.116.160:8000/health  200
```
