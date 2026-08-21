# Shower Care PRD

## 1. 제품 개요

Shower Care는 사용자의 샤워 전 피부 고민을 기반으로 개인화된 샤워 권장 시간을 제안하고, 샤워 중에는 브라우저 마이크와 Web Audio API로 물소리를 감지해 실제 샤워 시작과 종료를 판단하는 Zero-UI 샤워 케어 서비스다.

샤워 종료 후에는 실제 샤워 시간과 AI 권장 시간을 비교해 개인화 피드백을 제공하고, 샤워 후 피부 상태에 따라 Pith 케어 제품 추천 이유를 생성한다.

현재 구현 기준의 핵심 흐름은 다음과 같다.

`Welcome → 피부 고민 선택 → AI 샤워 플랜 → 마이크 권한 → Home → 샤워 모니터링 → 실제 물소리 감지 → 타이머 시작 → 자동/수동 종료 → 결과 피드백 → 샤워 후 피부 체크 → Pith 추천`

## 2. 프로젝트 배경

해커톤용 Zero-UI 맞춤형 샤워 케어 웹앱으로, 사용자가 샤워 중 화면을 조작하기 어렵다는 상황을 전제로 한다. Shower Care는 사용자가 버튼을 누르는 순간이 아니라 실제 물소리가 감지되는 순간부터 샤워 시간을 측정하고, 마지막 물소리 이후 20초 동안 다시 물이 감지되지 않으면 자동으로 샤워가 끝났다고 판단한다.

## 3. 문제 정의

- 사용자는 자신의 피부 고민에 맞는 샤워 시간을 직관적으로 알기 어렵다.
- 샤워 중에는 손이 젖어 화면 조작이 불편하다.
- 일반 타이머는 버튼 클릭 시점부터 시간을 재므로 실제 샤워 시간과 차이가 생긴다.
- 샤워 후 피드백이 고정 문구이면 사용자의 피부 고민과 실제 행동을 충분히 반영하지 못한다.

## 4. 제품 목표

- 피부 고민 기반 개인화 샤워 권장 시간을 제공한다.
- 물소리 감지를 통해 샤워 중 조작을 최소화한다.
- 실제 물소리가 최초 확정된 순간부터 샤워 시간을 측정한다.
- 마지막 20초 무음 확인 시간은 실제 샤워 시간에서 제외한다.
- 샤워 결과와 피부 고민을 반영한 한국어 웰니스 피드백을 제공한다.
- 샤워 후 피부 상태를 기반으로 Pith 제품 추천 이유를 제공한다.

## 5. 핵심 가치 제안

- **개인화**: 샤워 전 피부 고민을 OpenAI가 해석해 `recommended_seconds`와 `reason`을 생성한다.
- **Zero-UI**: 샤워 중 직접 조작 없이 물소리 기반으로 WATER/SILENCE 상태를 판단한다.
- **정확한 측정**: 버튼 클릭 시간이 아니라 최초 WATER 확정 시점부터 측정한다.
- **현실적인 종료 판단**: 마지막 물소리 이후 20초 grace period로 자동 종료하되, 이 20초는 실제 샤워 시간에서 제외한다.
- **연결된 AI 경험**: 샤워 전 계획, 샤워 후 피드백, 케어 추천까지 3단계 개인화가 이어진다.

## 6. 타깃 사용자

- 피부 건조함, 당김, 민감함 등 샤워 후 피부 컨디션을 신경 쓰는 사용자
- 샤워 시간을 과하게 길게 가져가거나 관리하고 싶은 사용자
- 샤워 중 화면 조작 없이 자동 측정을 원하는 사용자
- 샤워 후 간단한 케어 루틴 추천을 받고 싶은 사용자

## 7. 핵심 사용자 시나리오

1. 사용자는 Welcome 화면에서 시작한다.
2. 샤워 전 피부 고민을 최소 1개 선택한다.
3. 프론트엔드는 `/api/shower-plan`을 호출하고 결과를 `sessionStorage`에 저장한다.
4. 사용자는 마이크 권한을 허용한다.
5. Home 화면에서 AI 권장 시간을 확인하고 “샤워 시작”을 누른다.
6. active 화면은 3초 calibration 후 WAITING 상태가 된다.
7. 실제 물소리가 `detectedFrames >= 6` 조건으로 확정되면 WATER 상태가 되고 실제 타이머가 시작된다.
8. 물소리가 잠시 멈추면 SILENCE 상태가 되지만 같은 샤워 세션의 timer는 유지된다.
9. 20초 안에 물소리가 돌아오면 WATER로 복귀한다.
10. 20초 이상 물소리가 없으면 자동 종료되고 summary 화면으로 이동한다.
11. summary 화면은 `/api/shower-feedback`을 호출해 개인화 피드백을 표시한다.
12. 사용자는 샤워 후 피부 상태를 선택하고 Pith 추천 화면으로 이동한다.
13. 추천 화면은 `/api/pith-recommend`를 호출해 제품 3개 추천 이유를 표시한다.

## 8. 핵심 기능

### Welcome

최초 진입 화면이다. 시작 CTA를 통해 피부 고민 선택 화면으로 이동한다.

### 피부 고민 선택

샤워 전 피부 고민을 복수 선택한다. 최소 1개 이상 선택해야 계속할 수 있다.

현재 mapping:

| UI value | API value |
|---|---|
| `dryness` | `dry` |
| `tightness` | `tight` |
| `sensitivity` | `sensitive` |
| `redness` | `redness` |
| `acne` | `acne` |
| `dullness` | `dullness` |

저장 key:

- `sessionStorage.skin_concerns`

### AI 맞춤 샤워 플랜

Endpoint:

`POST /api/shower-plan`

Request:

```json
{
  "concerns": ["dry", "tight", "sensitive"]
}
```

Response:

```json
{
  "recommended_seconds": 390,
  "reason": "..."
}
```

`recommended_seconds`는 backend에서 `300~600초`, `30초 단위`만 허용한다. OpenAI 응답이 유효하지 않으면 fallback을 사용한다.

Fallback 정책:

- `dry`, `tight`, `sensitive`, `itchy` 중 하나 이상 포함: `420초`
- 그 외: `480초`

저장 key:

- `sessionStorage.recommended_seconds`
- `sessionStorage.recommendation_reason`

### 마이크 권한

마이크 권한 허용 성공 시 Home 화면으로 이동한다. 권한 실패 시 denied 화면으로 이동한다. 권한 허용만으로 샤워 측정이 시작되지는 않는다.

### Home / 측정 대기

Home 화면은 `recommended_seconds`를 표시한다. 예를 들어 `390초`는 `6분 30초`로 표시한다.

현재 구현 기준으로 “샤워 시작” 버튼은 실제 timer 시작 버튼이 아니라 water monitoring 준비 시작 버튼이다.

### Ambient Calibration

샤워 시작 버튼 클릭 후 active 화면으로 이동하고, Web Audio monitoring이 시작된다.

Calibration:

- `WATER_CALIBRATION_MS = 3000`
- `baselineAverage`
- `baselineSpread`

이 시점의 timer는 `00:00`을 유지한다.

### Water Waiting

Calibration 완료 후 WAITING 상태가 된다. 아직 최초 WATER가 확정되지 않았으므로 timer는 계속 `00:00`이다.

### Water Detection

브라우저 내부 Web Audio API로 처리한다. raw audio는 backend/OpenAI로 전송하지 않는다.

주요 구현:

- `AudioContext`
- `Analyser`
- `fftSize = 2048`
- frequency range: `250~5000Hz`
- `average`
- `spread`
- active band 조건: `frequency[i] > 24`

START condition:

- `average > 18`
- `spread > 0.18`
- `average > baselineAverage + WATER_START_AVERAGE_MARGIN`
- `spread > baselineSpread + WATER_START_SPREAD_MARGIN`
- `WATER_START_AVERAGE_MARGIN = 18`
- `WATER_START_SPREAD_MARGIN = 0.12`
- `detectedFrames >= 6`

최초 WATER 확정 시:

- `audio transition: WAITING -> WATER`
- `water monitoring armed`
- `actual shower started`
- parent timer 시작

### 실제 샤워 타이머

실제 샤워 시간은 샤워 시작 버튼 클릭 시점이 아니라 최초 WATER 확정 시점부터 측정한다.

`sessionStartedAt`은 `startShowerTimer()`에서 설정되며, 이 함수는 최초 `detectedFrames >= 6` 이후 호출된다.

### 실시간 Water Visual Feedback

active 화면은 부모 index에서 전달받은 visual state와 intensity로 배경과 glow를 조절한다.

전달 메시지:

```js
{
  type: 'shower-care:water-visual-state',
  state,
  intensity,
  average,
  spread
}
```

상태:

- `calibrating`: 주변 소리를 확인하고 있어요...
- `waiting`: 물소리를 기다리고 있어요...
- `water`: 물소리가 감지되고 있어요
- `silence`: 물소리가 잠시 멈췄어요

Intensity는 detector 판정에 사용하지 않고 시각화 전용으로만 사용한다.

Visual intensity 계산은 relative, absolute, spread 값을 조합한다.

- relative: `(average - baselineAverage) / 50`
- absolute: `(average - 20) / 80`
- spread: `(spread - 0.20) / 0.80`
- final: `max(relativeIntensity, absoluteIntensity * 0.8 + spreadIntensity * 0.2)`
- WATER 상태 최소 intensity: `0.45`

active 화면은 CSS variables와 `requestAnimationFrame` smoothing으로 aqua overlay, radial gradient, timer glow, dot glow를 부드럽게 변화시킨다.

### 일시적 Silence / Resume

WATER 이후 물소리가 잠시 사라지면 `nonWaterFrames`가 증가한다. 한두 frame만으로 SILENCE가 되지 않도록 `WATER_NON_WATER_FRAMES_TO_SILENCE = 4`가 적용되어 있다.

SILENCE 중 timer는 같은 샤워 세션의 경과 시간으로 계속 유지된다. 20초 전에 물소리가 다시 감지되면 `SILENCE -> WATER`로 복귀하고 기존 timer를 유지한다.

### Zero-UI 자동 종료

최초 WATER 확정 이후 SILENCE가 `WATER_SILENCE_GRACE_MS = 20_000` 이상 지속되면 자동 종료한다.

자동 종료:

- `finishShowerSession('water_silence')`
- 실제 종료 기준: `lastWaterDetectedAt`
- 마지막 20초 grace period는 `shower_time`에서 제외

예:

- 최초 WATER: 10초
- 마지막 WATER: 70초
- timeout: 90초
- 저장 shower_time: 약 60초

### 수동 종료

active 화면의 `finishShowerBtn`을 누르면 `finishShowerSession('manual')`이 실행된다. 수동 종료는 클릭 시점 기준으로 `shower_time`을 계산한다. 최초 WATER 전 수동 종료 시 `0초`로 처리된다.

### Shower Result

summary 화면은 다음을 표시한다.

- 실제 샤워 시간
- AI 권장 시간
- progress ratio: `measured_seconds / recommended_seconds`
- OpenAI 또는 fallback 피드백

`recommended_seconds`는 `sessionStorage.recommended_seconds`를 사용한다. progress는 최대 `100%`로 clamp된다.

### AI Shower Feedback

Endpoint:

`POST /api/shower-feedback`

Request:

```json
{
  "measured_seconds": 462,
  "recommended_seconds": 390,
  "concerns": ["dry", "tight"],
  "plan_reason": "건조함과 당김을 고려한 샤워 루틴이에요."
}
```

Response:

```json
{
  "feedback": "..."
}
```

Backend는 `difference = measured_seconds - recommended_seconds`를 계산하고 다음 상황을 OpenAI prompt context로 전달한다.

| 구간 | 의미 |
|---|---|
| `difference <= -60` | 권장 시간보다 상당히 짧음 |
| `-59 <= difference <= -31` | 권장 시간보다 약간 짧음 |
| `-30 <= difference <= 30` | 권장 시간과 비슷함 |
| `31 <= difference <= 90` | 권장 시간보다 약간 김 |
| `difference >= 91` | 권장 시간보다 많이 김 |

OpenAI 실패 시 deterministic fallback을 사용한다.

### Post Shower Skin Check

샤워 후 현재 피부 상태를 1개 선택한다.

현재 mapping:

| UI 순서 | 저장 value |
|---|---|
| 당김 | `tight` |
| 건조함 | `dry` |
| 민감함 | `sensitive` |
| 가려움 | `itchy` |
| 보통 | `normal` |
| 매우 좋아요 | `great` |

저장 key:

- `sessionStorage.skin_condition`

`skin_concerns`는 샤워 전 고민이고, `skin_condition`은 샤워 후 상태다.

### Pith Product Recommendation

Endpoint:

`POST /api/pith-recommend`

Request:

```json
{
  "skin_condition": "dry"
}
```

Response:

```json
{
  "recommendations": ["...", "...", "..."]
}
```

제품 순서:

1. 아우라 하이드레이터: 샤워 후 수분 공급 및 보습 관리
2. 실크 클렌저: 부드러운 세정, 피부 장벽을 고려한 세정
3. 카밍 세럼: 민감함과 붉어짐을 편안하게 진정시키는 관리

OpenAI 실패 시 deterministic fallback을 사용한다.

## 9. AI 활용 영역

OpenAI는 단순 문구 생성이 아니라 3단계 개인화에 사용된다.

1. **샤워 전**: `skin_concerns → recommended_seconds + reason`
2. **샤워 후**: `measured_seconds + recommended_seconds + concerns + plan_reason → personalized feedback`
3. **케어 추천**: `skin_condition → Pith 제품별 추천 이유`

Backend는 OpenAI 응답을 그대로 무조건 신뢰하지 않는다. `/api/shower-plan`은 structured output과 validation을 사용하고, 모든 AI 기능은 실패 시 deterministic fallback으로 전환된다.

## 10. Zero-UI Water Detection

Zero-UI는 AI와 별개의 핵심 기술이다. 마이크 입력은 브라우저 내부에서만 분석된다.

처리 구조:

`Web Audio → Calibration → WAITING → WATER → SILENCE → Resume or Auto Finish`

마이크 raw audio는 backend나 OpenAI로 전송하지 않는다.

## 11. 데이터 / 상태 관리

주요 `sessionStorage` key:

| Key | 용도 |
|---|---|
| `skin_concerns` | 샤워 전 피부 고민 배열 |
| `recommended_seconds` | AI 또는 fallback 권장 샤워 시간 |
| `recommendation_reason` | AI 또는 fallback 샤워 플랜 이유 |
| `shower_time` | 실제 측정된 샤워 시간 |
| `shower_end_reason` | `manual`, `water_silence`, `target_reached` 등 종료 사유 |
| `skin_condition` | 샤워 후 피부 상태 |

## 12. 시스템 구조

Frontend:

- Static HTML/CSS/JavaScript
- iframe 기반 screen shell
- `screen-bridge.js`와 `postMessage` 기반 navigation
- Web Audio API
- `sessionStorage`
- Netlify 배포

Backend:

- FastAPI
- Python
- OpenAI API
- deterministic fallback
- Gabia Cloud Ubuntu Server 배포

Production architecture:

`User Browser → Netlify Frontend → Netlify /api proxy → Gabia FastAPI Backend → OpenAI API`

Netlify `_redirects`:

```txt
/api/*  http://1.201.116.160:8000/api/:splat  200
/health  http://1.201.116.160:8000/health  200
```

## 13. API

| Method | Path | 목적 |
|---|---|---|
| GET | `/health` | backend health check |
| POST | `/api/shower-plan` | 피부 고민 기반 권장 샤워 시간 생성 |
| POST | `/api/shower-feedback` | 실제 샤워 결과 기반 개인화 피드백 생성 |
| POST | `/api/pith-recommend` | 샤워 후 피부 상태 기반 Pith 추천 이유 생성 |

## 14. 예외 / Fallback

- `/api/shower-plan`: OpenAI key 없음, SDK import 실패, API 오류, malformed output, invalid seconds, empty reason이면 fallback.
- `/api/shower-feedback`: OpenAI 실패 또는 유효하지 않은 짧은 한국어 응답이면 fallback.
- `/api/pith-recommend`: OpenAI 실패, JSON parse 실패, 추천 배열이 정확히 3개가 아니면 fallback.
- Frontend API 실패 시 기존 정적 문구 또는 fallback 저장값을 유지한다.
- 마이크 권한 실패 시 denied flow로 이동한다.

## 15. Non-Goals

- 의료 진단, 피부 질환 판단, 치료 효과 주장
- 마이크 raw audio의 backend/OpenAI 전송
- 샤워 중 사용자 입력을 요구하는 복잡한 UI
- 상담정보/clinic/consultation flow
- water-on 총 누적 시간 별도 계산

## 16. 성공 기준

- 사용자가 샤워 전 피부 고민을 선택하고 AI 권장 시간을 받을 수 있다.
- 권장 시간은 `300~600초`, `30초 단위` 범위 안에서 검증된다.
- 마이크 권한 허용 후에도 샤워 시작 버튼 전에는 측정이 시작되지 않는다.
- 샤워 시작 버튼 후에도 최초 WATER 전까지 timer는 `00:00`을 유지한다.
- 최초 WATER 확정 순간부터 실제 샤워 시간이 측정된다.
- WATER/SILENCE/RESUME/20초 자동 종료가 동작한다.
- 마지막 20초 silence grace는 `shower_time`에서 제외된다.
- summary에서 AI 개인화 피드백이 표시된다.
- 샤워 후 피부 상태에 따라 Pith 제품 추천 3개가 표시된다.
