# Shower Care User Flow

본 문서는 현재 `frontend_merged/`와 `backend/` 구현 기준의 최종 사용자 흐름이다. 상담정보/clinic/consultation 단계는 최종 서비스 flow에 포함되지 않는다.

## 1. Happy Path

```mermaid
flowchart TD
    A[Welcome] --> B[Skin Concerns]
    B --> C[POST /api/shower-plan]
    C --> D{AI plan success?}
    D -->|Yes| E[Save recommended_seconds<br/>Save recommendation_reason]
    D -->|No| F[Fallback recommended_seconds<br/>480 or 420]
    E --> G[Permission Screen]
    F --> G
    G --> H{Microphone permission}
    H -->|Granted| I[Home]
    H -->|Denied| J[Permission Denied]
    I --> K[User taps Shower Start]
    K --> L[Active Screen<br/>Start water monitoring]
    L --> M[CALIBRATING<br/>3s ambient baseline<br/>timer 00:00]
    M --> N[WAITING<br/>timer 00:00]
    N --> O{Water START condition<br/>detectedFrames >= 6}
    O -->|No| N
    O -->|Yes| P[WATER<br/>actual shower started<br/>timer starts]
    P --> Q{Water continues?}
    Q -->|Yes| P
    Q -->|No| R[SILENCE<br/>timer continues]
    R --> S{Water returns<br/>before 20s?}
    S -->|Yes| P
    S -->|No| T[20s silence timeout]
    T --> U[Auto finish<br/>reason water_silence<br/>grace excluded]
    P --> V[Manual Finish<br/>reason manual]
    U --> W[Summary]
    V --> W
    W --> X[POST /api/shower-feedback]
    X --> Y[AI or fallback feedback shown]
    Y --> Z[Post Shower Skin Check]
    Z --> AA[Save skin_condition or skip]
    AA --> AB[POST /api/pith-recommend]
    AB --> AC[Pith Recommendation]
    AC --> AD[End]
```

## 2. Permission Denied Flow

```mermaid
flowchart TD
    A[Permission Screen] --> B[Allow Microphone CTA]
    B --> C[navigator.mediaDevices.getUserMedia]
    C -->|Success| D[Home]
    C -->|Failure| E[Denied Screen]
    E --> F[Try Again]
    F --> C
```

정책:

- permission 성공만으로 timer나 water monitoring이 시작되지 않는다.
- 사용자가 Home에서 샤워 시작 CTA를 눌러야 active monitoring이 시작된다.

## 3. AI Shower Plan Fallback Flow

```mermaid
flowchart TD
    A[Skin Concerns Selected] --> B[POST /api/shower-plan]
    B --> C[Backend OpenAI shower plan]
    C --> D{Valid response?}
    D -->|Yes| E[recommended_seconds 300-600<br/>30s unit<br/>reason non-empty Korean]
    D -->|No| F[Deterministic Fallback]
    F --> G{Contains dry/tight/sensitive/itchy?}
    G -->|Yes| H[420 seconds]
    G -->|No| I[480 seconds]
    E --> J[Save to sessionStorage]
    H --> J
    I --> J
```

Frontend 저장:

- `sessionStorage.skin_concerns`
- `sessionStorage.recommended_seconds`
- `sessionStorage.recommendation_reason`

## 4. No Water Detected Flow

```mermaid
flowchart TD
    A[User taps Shower Start] --> B[Active Screen]
    B --> C[CALIBRATING 3s]
    C --> D[WAITING]
    D --> E{Water detected?}
    E -->|No| D
```

상태:

- active 화면은 유지된다.
- timer는 `00:00`으로 유지된다.
- waiting 시간은 실제 샤워 시간에 포함되지 않는다.

## 5. Water Detected / Timer Start Flow

```mermaid
flowchart TD
    A[WAITING] --> B[Water candidate 1/6]
    B --> C[Candidate frames accumulate]
    C --> D{detectedFrames >= 6?}
    D -->|No| A
    D -->|Yes| E[WAITING -> WATER]
    E --> F[water monitoring armed]
    F --> G[actual shower started]
    G --> H[Parent timer starts at 00:00]
```

START condition 현재 구현:

- `fftSize = 2048`
- frequency range: `250~5000Hz`
- `frequency[i] > 24`
- `average > 18`
- `spread > 0.18`
- `average > baselineAverage + 18`
- `spread > baselineSpread + 0.12`
- `detectedFrames >= 6`

## 6. Temporary Silence / Water Resume Flow

```mermaid
flowchart TD
    A[WATER] --> B[Water sound drops]
    B --> C[nonWaterFrames increase]
    C --> D{nonWaterFrames >= 4?}
    D -->|No| A
    D -->|Yes| E[WATER -> SILENCE]
    E --> F{Water returns before 20s?}
    F -->|Yes| G[SILENCE -> WATER<br/>water resumed]
    G --> H[Same timer continues]
    F -->|No| I[Auto finish flow]
```

정책:

- 짧은 물 끔은 같은 샤워 세션으로 유지한다.
- SILENCE 중 timer는 pause하지 않는다.
- WATER resume 시 timer를 새로 시작하지 않는다.

## 7. 20s Silence Auto Finish Flow

```mermaid
flowchart TD
    A[WATER confirmed once] --> B[SILENCE]
    B --> C{Date.now - lastWaterDetectedAt >= 20000ms?}
    C -->|No| B
    C -->|Yes| D[finishShowerSession water_silence]
    D --> E[actualEndAt = lastWaterDetectedAt]
    E --> F[shower_time = actualEndAt - sessionStartedAt]
    F --> G[Save shower_end_reason water_silence]
    G --> H[Summary]
```

핵심 정책:

- 20초는 종료 확인용 grace period다.
- 마지막 20초는 실제 `shower_time`에서 제외한다.

## 8. Manual Finish Flow

```mermaid
flowchart TD
    A[Active Screen] --> B[User taps Shower Finish]
    B --> C[finishShowerSession manual]
    C --> D{sessionStartedAt exists?}
    D -->|Yes| E[shower_time = now - sessionStartedAt]
    D -->|No| F[shower_time = 0]
    E --> G[Save shower_end_reason manual]
    F --> G
    G --> H[Summary]
```

## 9. Shower Result / AI Feedback Flow

```mermaid
flowchart TD
    A[Summary Screen] --> B[Read time from URL ?time]
    B --> C{time exists?}
    C -->|Yes| D[Use URL time]
    C -->|No| E[Use sessionStorage.shower_time]
    D --> F[Read recommended_seconds]
    E --> F
    F --> G[Read skin_concerns]
    G --> H[Read recommendation_reason]
    H --> I[POST /api/shower-feedback]
    I --> J{OpenAI success?}
    J -->|Yes| K[Show personalized feedback]
    J -->|No| L[Show deterministic/static fallback]
    K --> M[Post Shower Skin Check]
    L --> M
```

Request:

```json
{
  "measured_seconds": 462,
  "recommended_seconds": 390,
  "concerns": ["dry", "tight"],
  "plan_reason": "..."
}
```

## 10. AI Feedback Fallback Flow

```mermaid
flowchart TD
    A[POST /api/shower-feedback] --> B[OpenAI feedback]
    B --> C{Valid Korean feedback?}
    C -->|Yes| D[Return feedback]
    C -->|No| E[Deterministic fallback]
    E --> F{difference classification}
    F --> G[significantly shorter]
    F --> H[slightly shorter]
    F --> I[close]
    F --> J[slightly over]
    F --> K[over]
```

Classification:

| difference | 의미 |
|---|---|
| `<= -60` | significantly shorter |
| `-59 ~ -31` | slightly shorter |
| `-30 ~ 30` | close |
| `31 ~ 90` | slightly over |
| `>= 91` | over |

## 11. Post Shower Skin Check Flow

```mermaid
flowchart TD
    A[Post Shower Skin Check] --> B{User selects condition?}
    B -->|Yes| C[Save sessionStorage.skin_condition]
    B -->|Skip| D[Remove skin_condition]
    C --> E[Pith Recommendation]
    D --> E
```

Mapping:

- 당김 → `tight`
- 건조함 → `dry`
- 민감함 → `sensitive`
- 가려움 → `itchy`
- 보통 → `normal`
- 매우 좋아요 → `great`

## 12. Pith Recommendation Flow

```mermaid
flowchart TD
    A[Pith Recommendation Screen] --> B[Read sessionStorage.skin_condition]
    B --> C{skin_condition exists?}
    C -->|Yes| D[Use selected value]
    C -->|No| E[Use normal]
    D --> F[POST /api/pith-recommend]
    E --> F
    F --> G{OpenAI success and 3 recommendations?}
    G -->|Yes| H[Insert recommendations 0,1,2]
    G -->|No| I[Keep static fallback copy]
    H --> J[End]
    I --> J
```

제품 순서:

1. 아우라 하이드레이터
2. 실크 클렌저
3. 카밍 세럼

## 13. Production Request Flow

```mermaid
flowchart LR
    A[User Browser] --> B[Netlify Static Frontend]
    B --> C[Relative fetch /api/*]
    C --> D[Netlify _redirects proxy]
    D --> E[Gabia FastAPI Backend<br/>http://1.201.116.160:8000]
    E --> F[OpenAI API]
```

`_redirects`:

```txt
/api/*  http://1.201.116.160:8000/api/:splat  200
/health  http://1.201.116.160:8000/health  200
```

## 14. Final End State

```mermaid
flowchart TD
    A[Pith Recommendation] --> B[End]
```

최종 사용자 flow에는 상담정보, clinic, consultation 단계가 없다.
