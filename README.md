# 성신여대 졸업요건 안내 API

입학년도 · 단과대 · 학과별 졸업요건과 이수 유형(전공심화 / 부전공 / 복수전공 / 교직이수)을 조회하고,
학생이 입력한 항목별 이수 학점을 기준 학점과 비교해 **항목 단위로 충족 여부를 규칙 기반으로 판정**하는 백엔드 API 서버입니다.

프런트엔드(학생용 졸업요건 계산기 UI)와 AI 챗봇 서버가 이 백엔드를 호출해 데이터를 가져가는 구조이며, 졸업요건 "데이터"와 "판정 규칙"을 한 곳에서 관리해 여러 클라이언트가 같은 기준으로 동작하도록 하는 것이 핵심입니다.

## 1. 배경

| 문제 상황 | 이 프로젝트의 대응 |
|---|---|
| 단과대 공통 요건인 학과도 있고, 학과별로 학점 배분이 다른 단과대도 있음 | 학과 단위로 데이터를 관리하고, 학과 구분이 없으면 자동으로 단과대 공통 요건을 반환 |
| 교양/전공이 "핵심+심화"로 쪼개진 학과와, 세부 구분 없이 합계만 있는 학과가 혼재 | `CurriculumLeafResolver`가 두 경우를 하나의 규칙으로 자동 판별 |
| 전공심화/부전공/복수전공/교직이수는 선택 사항이며, 학과마다 선택 가능 여부·요구 학점이 다름 | `Track` 단위로 선택 가능 여부·판정 항목을 학과별로 동적 계산 |
| 입학년도별로 적용 교육과정(편성표)이 달라 기준 학점이 다름 | 연도 범위를 문서 단위로 매핑해 연도별 기준을 자동 선택 |

## 2. 핵심 기능

| 기능 | 설명 |
|---|---|
| 졸업요건 조회 | 입학년도·단과대·학과 지정 시 총 이수학점과 항목별 기준 학점 반환 |
| 이수 유형 조회 | 학과에서 선택 가능한 전공심화/부전공/복수전공/교직이수와 유형별 기준 학점 반환 |
| 졸업요건 판정 | 항목별 이수 학점 + 총 이수 학점 입력 → 항목별/총점 충족 여부 계산 (저장 없이 요청 단위 계산) |
| 근거 문서 조회 | 졸업요건의 근거가 되는 연도별 교육과정 편성표 메타데이터 제공 |
| 항목 코드 조회 | 전체 `RequirementCode`와 한글 명칭·그룹을 메타데이터로 제공 |
| AI 챗봇 연동 | 자연어 질의를 AI 서버로 위임하고, AI 서버 오류를 백엔드 오류 코드 체계로 변환 |
| 서버 상태 확인 | 헬스체크 엔드포인트 |
| 기동 시 데이터 검증 | 졸업요건 데이터의 중복/누락/합계 불일치를 기동 시점에 걸러내 서버가 잘못된 데이터로 뜨지 않도록 함 |

## 3. 기술 스택

| 구성 요소 | 내용 |
|---|---|
| 언어 / 런타임 | Java 21 (Gradle Toolchain) |
| 프레임워크 | Spring Boot 4.1.2 (Spring MVC, `spring-boot-starter-webmvc`) |
| 빌드 도구 | Gradle (Wrapper 포함, `./gradlew`) |
| API 문서화 | springdoc-openapi 3.2.0 (Swagger UI / OpenAPI 3) |
| 데이터 파싱 | Apache Commons CSV 1.14.1 |
| 테스트 | JUnit 5 + AssertJ (`spring-boot-starter-webmvc-test`) |
| 데이터 저장소 | 별도 DB 없음 — 기동 시 졸업요건 데이터를 메모리에 적재, 판정은 요청마다 무상태 계산 |

## 4. 아키텍처

### 4-1. 요청 처리 흐름

```
Client (프런트엔드 / verify.html / AI 서버)
        │  HTTP (JSON)
        ▼
 *Controller   — 요청 파싱, Swagger 문서화, ApiResponse로 응답 래핑
        ▼
 *Service      — 입력 검증 → 도메인 로직 호출 → 응답 DTO 조립
        ▼
 CurriculumRepository (interface)
        ▼
 CurriculumLeafResolver  — 어떤 항목이 "판정 대상"인지 결정하는 공용 알고리즘
```

| 계층 | 역할 |
|---|---|
| Controller | HTTP 요청/응답 매핑, Swagger 스펙 정의 |
| Service | 입력 검증, 오류 판단(`ApiException`), 도메인 호출, 응답 조립 |
| `CurriculumRepository` | 데이터 접근 인터페이스 — 구현 교체 가능 |
| `CurriculumLeafResolver` | 학과별 판정 대상/참고 항목 자동 분류 (전 서비스 공통 사용) |
| `GlobalExceptionHandler` | 모든 예외를 공통 응답 포맷 + HTTP 상태로 변환 |

### 4-2. 패키지별 책임

| 패키지 | 책임 |
|---|---|
| `curriculum` | 도메인 핵심 — 데이터 모델, 로딩/검증, 판정 대상 결정 로직 |
| `requirement` | `GET /api/years`, `/api/colleges`, `/api/departments`, `/api/requirements` |
| `track` | `GET /api/tracks` — 선택 이수 유형 조회 |
| `check` | `POST /api/graduation/check` — 졸업요건 판정 (핵심 비즈니스 로직) |
| `source` | `GET /api/sources`, `/api/codes` — 근거 문서/코드 메타데이터 |
| `chat` | `POST /api/chat` — AI 서버 연동, 오류 코드 변환 |
| `health` | `GET /api/health` — 헬스체크 |
| `common` | 공통 응답(`ApiResponse`), 오류 코드, 전역 예외 처리, CORS, Swagger 설정 |

각 도메인 패키지는 `Controller → Service → curriculum` 구조를 동일하게 따르며, `requirement`/`track`/`check`/`source`/`chat`는 서로를 참조하지 않고 `common`·`curriculum`만 공유합니다.

## 5. 도메인 모델

### 5-1. 졸업요건 항목 코드 — `RequirementCode`

| 그룹 | 코드 | 한글 명칭 |
|---|---|---|
| LIB (교양) | `LIB_COMMON` | 교양 공통 |
| LIB | `LIB_CORE` | 교양 핵심 |
| LIB | `LIB_CAREER` | 진로소양 |
| LIB | `LIB_TOTAL` | 교양 계 |
| MAJOR (전공) | `MAJOR_CORE` | 전공 핵심 |
| MAJOR | `MAJOR_ADV` | 전공 심화 |
| MAJOR | `MAJOR_TOTAL` | 전공 계 |
| DEEP (전공심화) | `DEEP_CORE` | 심화전공 핵심 |
| DEEP | `DEEP_ADV` | 심화전공 심화 |
| DEEP | `DEEP_TOTAL` | 심화전공 계 |
| MINOR (부전공) | `MINOR` | 부전공 |
| DOUBLE (복수전공) | `DOUBLE_CORE` | 복수전공 핵심 |
| DOUBLE | `DOUBLE_ADV` | 복수전공 심화 |
| DOUBLE | `DOUBLE_TOTAL` | 복수전공 계 |
| TEACHING (교직) | `TEACHING` | 교직 |

> `GET /api/codes`로 이 표 전체를 그대로 조회할 수 있어, 프런트엔드는 매핑을 하드코딩하지 않아도 됩니다.

### 5-2. 선택 이수 유형 — `Track`

| 코드 | 한글 명칭 | 연계 `RequirementCode` |
|---|---|---|
| `DEEP` | 전공심화 | `DEEP_CORE`, `DEEP_ADV` 또는 `DEEP_TOTAL` |
| `MINOR` | 부전공 | `MINOR` |
| `DOUBLE` | 복수전공 | `DOUBLE_CORE`, `DOUBLE_ADV` 또는 `DOUBLE_TOTAL` |
| `TEACHING` | 교직이수 | `TEACHING` |

학과별로 선택 가능한 Track 집합이 다릅니다 (예: 간호학과는 4가지 모두 선택 불가, 사범대학은 `MINOR`만 없음).

### 5-3. 핵심 모델 구성

| 타입 | 설명 |
|---|---|
| `Curriculum` | 학과(또는 단과대) 1건의 졸업요건. `credits`는 `코드 → 기준 학점` 맵이며, 값이 없는 코드는 "해당 없음"(0학점과 구분) |
| `SourceDocument` | 교육과정 편성표 1건. `yearFrom~yearTo` 구간과 `covers(year)`로 연도 포함 여부 판정 |
| `SourceDocuments` | 근거 문서 목록 정의부 (현재 4건: 2021~2022 / 2023 / 2024 / 2025). title/page/url은 추후 확정 시 이 목록만 수정하면 전체 응답에 반영 |
| `SupportedYears` | 지원 입학년도 범위 **2021~2025** 상수 + 검증 (범위 밖은 `INVALID_YEAR`) |
| `CurriculumRepository` | 데이터 접근 인터페이스 (구현체 교체 가능하도록 분리) |

### 5-4. 판정 대상 결정 규칙 — `CurriculumLeafResolver`

같은 "교양"이라도 학과마다 세부 항목 구성이 다릅니다. 이 로직이 "입력칸을 몇 개 보여줄지, 그중 무엇이 실제 판정 대상인지"를 자동으로 정합니다.

| 보유한 코드 | 리프(판정 대상) | 참고 항목(조회 전용) |
|---|---|---|
| `LIB_COMMON`/`LIB_CORE`/`LIB_CAREER` 중 하나 이상 | 존재하는 것 전부 | `LIB_TOTAL`(있다면) |
| `LIB_TOTAL`만 존재 | `LIB_TOTAL` | 없음 |
| `MAJOR_CORE`/`MAJOR_ADV` 중 하나 이상 | 존재하는 것 전부 | `MAJOR_TOTAL`(있다면) |
| `MAJOR_TOTAL`만 존재 | `MAJOR_TOTAL` | 없음 |

Track(`DEEP`/`DOUBLE`)도 동일한 규칙(core/adv 우선, 없으면 total)을 따르고, `MINOR`/`TEACHING`은 값이 있으면 그 자체가 리프입니다. 리프가 하나도 없는 Track은 그 학과에서 "선택 불가"로 처리됩니다.

**예시 (2023학년도 기준)**

| 학과 | 교양 리프 | 전공 리프 | 비고 |
|---|---|---|---|
| 컴퓨터공학과 | 공통(15)·핵심(15)·진로소양(3) | 핵심(27)·심화(21) | 교양 계(33)·전공 계(48)는 참고 항목으로만 노출 |
| 간호학과 | 공통(15)·핵심(9)·진로소양(1) | 전공 계(102) 단일 리프 | 핵심/심화 분리 없이 `MAJOR_CORE` 입력 시 `INVALID_INPUT` |

이 구조로 FE·판정 로직을 학과별로 분기하지 않고도 "분리형"과 "통합형" 학과를 같은 코드 경로로 처리합니다.

## 6. 졸업요건 데이터 관리

졸업요건 원본 데이터는 내부 데이터 파일로 관리되며, 기동 시 한 번 읽어 메모리에 적재하고 이후 요청은 메모리 기준으로 처리합니다. 현재 2021/2023/2024/2025학년도 편성표 기준 총 113개 학과·단과대 데이터를 포함합니다.

기동 시 아래 항목을 자동 검증하며, 하나라도 실패하면 서버가 기동되지 않습니다.

| 검증 항목 | 실패 조건 |
|---|---|
| 출처 문서 정합성 | `doc_key` 중복, `yearFrom > yearTo` |
| 연도 커버리지 | 지원 범위(2021~2025) 중 문서가 0개 또는 2개 이상 겹치는 연도 존재 |
| 항목 코드 정의 | 정의되지 않은 코드명 사용 |
| 문서 참조 무결성 | 존재하지 않는 `doc_key` 참조 |
| 행 중복 | (문서, 단과대, 학과) 조합 중복 |
| 총 학점 범위 | 130/120 이외의 값 |
| 그룹 합계 | 핵심 + 심화(+진로소양) ≠ 계 |

## 7. API 명세

Base URL: `http://localhost:8080`

### 요약

| Method | Path | 설명 |
|---|---|---|
| GET | `/api/years` | 조회 가능한 입학년도 목록 |
| GET | `/api/colleges?year=` | 입학년도별 단과대 목록 |
| GET | `/api/departments?year=&college=` | 단과대별 학과 목록 |
| GET | `/api/requirements?year=&college=&department=` | 졸업요건 조회 (입력 항목/참고 항목) |
| GET | `/api/tracks?year=&college=&department=` | 선택 가능한 이수 유형 조회 |
| POST | `/api/graduation/check` | 이수 학점 입력 → 항목별/총점 충족 여부 판정 |
| GET | `/api/sources?year=` | 졸업요건 근거 문서 조회 |
| GET | `/api/codes` | 졸업요건 항목 코드 전체 목록 조회 |
| POST | `/api/chat` | AI 챗봇 질의 연동 |
| GET | `/api/health` | 서버 상태 확인 |

### 7-1. `GET /api/years`

```json
{ "success": true, "data": [2021, 2022, 2023, 2024, 2025], "error": null }
```

### 7-2. `GET /api/colleges?year=2023`

```json
{ "success": true, "data": [
  { "name": "인문과학대학", "hasDepartments": false },
  { "name": "지식서비스공과대학", "hasDepartments": true }
], "error": null }
```

### 7-3. `GET /api/departments?year=&college=`

| 케이스 | 응답 |
|---|---|
| 학과 구분 있는 단과대 | 학과명 배열 |
| 학과 구분 없는 단과대 | 빈 배열 (정상) |
| 존재하지 않는 단과대 | `NOT_FOUND`(404) |

### 7-4. `GET /api/requirements?year=&college=&department=`

```
GET /api/requirements?year=2023&college=지식서비스공과대학&department=컴퓨터공학과
```
```json
{
  "success": true,
  "data": {
    "year": 2023, "college": "지식서비스공과대학", "department": "컴퓨터공학과", "totalCredits": 130,
    "inputFields": [
      { "code": "LIB_COMMON", "label": "교양 공통", "required": 15 },
      { "code": "LIB_CORE", "label": "교양 핵심", "required": 15 },
      { "code": "LIB_CAREER", "label": "진로소양", "required": 3 },
      { "code": "MAJOR_CORE", "label": "전공 핵심", "required": 27 },
      { "code": "MAJOR_ADV", "label": "전공 심화", "required": 21 }
    ],
    "referenceItems": [
      { "code": "LIB_TOTAL", "label": "교양 계", "credits": 33 },
      { "code": "MAJOR_TOTAL", "label": "전공 계", "credits": 48 }
    ],
    "notes": null,
    "source": { "title": "2023학년도 성신여자대학교 교육과정 편성표 (졸업이수요건)", "page": null, "url": "" }
  },
  "error": null
}
```

`inputFields`는 판정 대상(입력칸), `referenceItems`는 조회 전용 항목입니다. 전공심화/부전공/복수전공/교직이수는 여기 포함되지 않고 `/api/tracks`에서 조회합니다.

### 7-5. `GET /api/tracks?year=&college=&department=`

```
GET /api/tracks?year=2023&college=지식서비스공과대학&department=컴퓨터공학과
```
```json
{ "success": true, "data": [
  { "track": "DEEP", "label": "전공심화", "items": [
      { "code": "DEEP_CORE", "label": "심화전공 핵심", "required": 12 },
      { "code": "DEEP_ADV", "label": "심화전공 심화", "required": 12 } ] },
  { "track": "MINOR", "label": "부전공", "items": [
      { "code": "MINOR", "label": "부전공", "required": 24 } ] },
  { "track": "DOUBLE", "label": "복수전공", "items": [
      { "code": "DOUBLE_CORE", "label": "복수전공 핵심", "required": 27 },
      { "code": "DOUBLE_ADV", "label": "복수전공 심화", "required": 18 } ] }
], "error": null }
```

선택 가능한 유형이 없으면 빈 배열(예: 간호학과).

### 7-6. `POST /api/graduation/check` ⭐ 핵심 API

이수 내역은 저장하지 않고 요청마다 계산만 수행합니다.

**요청**
```json
{
  "year": 2023, "college": "지식서비스공과대학", "department": "컴퓨터공학과", "track": "DOUBLE",
  "completed": { "LIB_COMMON": 15, "LIB_CORE": 15, "LIB_CAREER": 3, "MAJOR_CORE": 27, "MAJOR_ADV": 21,
                 "DOUBLE_CORE": 27, "DOUBLE_ADV": 18 },
  "totalCredits": 130
}
```

**응답**
```json
{
  "success": true,
  "data": {
    "track": "DOUBLE",
    "results": [
      { "code": "LIB_COMMON", "label": "교양 공통", "required": 15, "completed": 15, "shortage": 0, "met": true },
      { "code": "MAJOR_ADV", "label": "전공 심화", "required": 21, "completed": 21, "shortage": 0, "met": true },
      { "code": "DOUBLE_ADV", "label": "복수전공 심화", "required": 18, "completed": 18, "shortage": 0, "met": true }
    ],
    "total": { "required": 130, "completed": 130, "shortage": 0, "met": true },
    "overallMet": true,
    "source": { "title": "2023학년도 성신여자대학교 교육과정 편성표 (졸업이수요건)", "page": null, "url": "" },
    "notice": "항목별 기준으로 판정하며 초과 학점은 다른 항목으로 이월되지 않습니다. 최종 확인은 학교 공식 안내를 따르세요."
  },
  "error": null
}
```

**판정 절차**

| 단계 | 내용 |
|---|---|
| 1 | `year` 검증, `(year, college, department)`로 `Curriculum` 조회 (없으면 `NOT_FOUND`) |
| 2 | `totalCredits` 필수·음수 불가 검증 |
| 3 | `track` 정규화 — `null`/빈값/`"NONE"`은 미선택, 그 외는 해당 학과가 제공하는 Track이어야 함 |
| 4 | 기본 리프 + (선택 시) 트랙 리프를 합쳐 이번 요청의 허용 코드 집합 산출 |
| 5 | `completed`의 코드별 유효성 검증 — 미지 코드/허용되지 않은 코드/음수는 모두 모아 `INVALID_INPUT` |
| 6 | `completed` 합이 `totalCredits`보다 크면 `INVALID_INPUT` |
| 7 | 항목별 `shortage = max(0, required - completed)`, `met = shortage == 0` 계산 |
| 8 | 총 학점 `totalShortage = max(0, totalRequired - totalCreditsCompleted)` 별도 판정 |
| 9 | `overallMet = 모든 항목 met && 총학점 met` |

**설계 원칙**: 초과 학점은 다른 항목으로 이월되지 않습니다 — 각 항목은 독립적으로 판정됩니다.

| 상황 | `track` | `results` 포함 항목 | `overallMet` |
|---|---|---|---|
| 미선택 | `null` | 기본 항목만 | 선택 이수 유형은 판정에서 제외 |
| 트랙 선택(예: `DOUBLE`) | `"DOUBLE"` | 기본 항목 + 해당 트랙 항목(뒤에 추가) | 트랙 항목 미달 시 `false` |

### 7-7. `GET /api/sources?year=`

```json
{ "success": true, "data": [
  { "title": "2023학년도 성신여자대학교 교육과정 편성표 (졸업이수요건)", "yearFrom": 2023, "yearTo": 2023, "page": null, "url": "" }
], "error": null }
```

### 7-8. `GET /api/codes`

`RequirementCode` 전체(15개)와 한글 명칭·그룹을 반환 (5-1 표와 동일).

### 7-9. `POST /api/chat` — AI 챗봇 연동

자연어 질의를 AI 서버로 위임하고 답변을 받아 전달하는 API입니다.

**요청/응답 예시**
```json
// 요청
{ "question": "전공 심화를 못 채우면 졸업이 안 되나요?", "year": 2023, "college": "지식서비스공과대학", "department": "컴퓨터공학과" }
```
```json
// 응답
{ "success": true, "data": { "answer": "...", "sources": [ { "title": "졸업가이드", "page": 16, "url": null } ] }, "error": null }
```

**AI 서버 상태 → 백엔드 오류 코드 매핑**

| AI 서버 상태 | 백엔드 오류 코드 |
|---|---|
| HTTP 400 | `INVALID_INPUT` |
| HTTP 503 | `AI_UNAVAILABLE` |
| HTTP 504 | `AI_TIMEOUT` |
| HTTP 500 / 기타 | 그대로 전파 → 공통 `INTERNAL_ERROR`(500) 처리 |
| 연결 거부 / DNS 실패 | `AI_UNAVAILABLE` |
| 읽기 타임아웃 초과 | `AI_TIMEOUT` |
| 연결 자체 지연 초과 | `AI_UNAVAILABLE` |
| `ai.server.url` 미설정 | `AI_UNAVAILABLE` (외부 호출 자체를 시도하지 않음) |

### 7-10. `GET /api/health`

```json
{ "success": true, "data": { "status": "UP" }, "error": null }
```

## 8. 공통 응답 형식

| 상황 | 형식 |
|---|---|
| 성공 | `{ "success": true, "data": {...}, "error": null }` |
| 실패 | `{ "success": false, "data": null, "error": { "code": "...", "message": "..." } }` |

## 9. 오류 코드

| 코드 | HTTP 상태 | 발생 상황 |
|---|---|---|
| `INVALID_YEAR` | 400 | 2021~2025 범위를 벗어난 입학년도 |
| `INVALID_INPUT` | 400 | 필수값 누락, 음수 학점, 허용되지 않는 항목/이수 유형, 항목 합 > 총 학점 등 |
| `NOT_FOUND` | 404 | 존재하지 않는 단과대/학과/졸업요건, 존재하지 않는 경로 |
| `AI_UNAVAILABLE` | 503 | AI 서버 미설정·연결 실패 |
| `AI_TIMEOUT` | 504 | AI 서버 응답 지연 |
| `INTERNAL_ERROR` | 500 | 그 외 예상치 못한 오류 (서버 로그 기록) |

## 10. 설정 (`application.yml`)

| 키 | 설명 | 기본값 |
|---|---|---|
| `app.cors.allowed-origins` | `/api/**` CORS 허용 Origin | `localhost:3000`, `localhost:5173` |
| `ai.server.url` | AI 챗봇 연동 대상 서버 URL | 빈 문자열 (비면 `AI_UNAVAILABLE`) |
| `ai.server.connect-timeout-ms` | AI 서버 연결 제한 시간 | 3,000ms |
| `ai.server.read-timeout-ms` | AI 서버 응답 대기 제한 시간 | 180,000ms |
| `springdoc.swagger-ui.path` | Swagger UI 경로 | `/swagger-ui.html` |

## 11. 실행 방법

```bash
cd graduation-guide
./gradlew bootRun       # Windows: gradlew.bat bootRun
```

| 항목 | 값 |
|---|---|
| 기본 포트 | 8080 |
| Swagger UI | http://localhost:8080/swagger-ui.html |
| OpenAPI 스펙(JSON) | http://localhost:8080/v3/api-docs |
| 수동 검증 페이지 | http://localhost:8080/verify.html |

`verify.html`은 백엔드만으로 전체 흐름을 눌러볼 수 있는 정적 테스트 페이지이며, 아래 순서로 API를 호출합니다.

| 순서 | 동작 | 호출 API |
|---|---|---|
| 1 | 입학년도 선택 | `GET /api/years` |
| 2 | 단과대 선택 | `GET /api/colleges` |
| 3 | 학과 선택 | `GET /api/departments` |
| 4 | 졸업요건/이수 유형 조회 | `GET /api/requirements`, `GET /api/tracks` |
| 5 | 이수 학점 입력 후 판정 | `POST /api/graduation/check` |
| 6 | AI 챗봇 질의(선택) | `POST /api/chat` |

## 12. 테스트

```bash
cd graduation-guide
./gradlew test
```

총 10개 테스트 클래스, 약 60개 테스트 케이스.

| 테스트 클래스 | 검증 내용 |
|---|---|
| `CheckServiceTest` (23) | 정상 판정/미입력/초과학점 비이월/총점 부족/통합형 학과 분리코드 거부/음수·미지코드 거부/연도범위 밖 거부/트랙 선택 반영·순서/트랙 미제공 거부/`"NONE"` 처리 |
| `ChatServiceTest` (9) | URL 미설정 즉시 실패/정상 매핑/AI 400·503·504·500 변환/연결 거부/읽기 타임아웃 |
| `CsvCurriculumRepositoryTest` | 데이터 정상 로드, 합계 불일치 데이터 주입 시 기동 실패 |
| `CurriculumLeafResolverTest` | 분리형/통합형 리프 판정, 트랙별 리프, 선택 가능 트랙 목록 |
| `RequirementServiceTest` | 연도 검증, 학과 존재/미존재, 입력/참고 항목 분리 |
| `TrackServiceTest` | 트랙 목록, 빈 목록 처리 |
| `SourceServiceTest` | 연도별 출처 문서, 전체 코드 목록 |
| `GlobalExceptionHandlerIntegrationTest` | 예외 → 공통 응답 변환 통합 검증 |
| `HealthControllerTest`, `GraduationGuideApplicationTests` | 헬스체크, 컨텍스트 로딩 |

## 13. 알려진 제한사항

| 항목 | 내용 |
|---|---|
| 근거 문서 `page`/`url` | 아직 미확정 (현재 빈 값) — 확정 시 문서 목록만 수정하면 전체 응답에 반영 |
| 데이터 특이사항 | 일부 학과는 원본 자료 재확인이 필요하다는 비고가 남아 있음 |
| 이수 내역 저장 | 저장/로그인 기능 없음 — 모든 판정은 요청 단위 무상태 계산 |
| 초과 학점 이월 | 의도적으로 미지원 (항목 간 이월 불인정 사례가 많아 보수적으로 설계) |

## 14. 프로젝트 구조

```
graduation-guide/                                  # 저장소 루트
└── graduation-guide/                               # Gradle 프로젝트 루트
    ├── build.gradle / settings.gradle / gradlew(.bat)
    └── src
        ├── main
        │   ├── java/com/example/graduation_guide/
        │   │   ├── GraduationGuideApplication.java
        │   │   ├── chat/        (ChatController, ChatService, dto/)
        │   │   ├── check/       (CheckController, CheckService, dto/)
        │   │   ├── common/      (ApiResponse, ApiException, ErrorCode, GlobalExceptionHandler,
        │   │   │                 CorsConfig, CorsProperties, OpenApiConfig, SourceDto)
        │   │   ├── curriculum/  (Curriculum, CurriculumRepository, CurriculumLeafResolver,
        │   │   │                 ResolvedRequirements, RequirementCode, Track, SourceDocument,
        │   │   │                 SourceDocuments, SupportedYears, CurriculumDataException)
        │   │   ├── health/      (HealthController, dto/)
        │   │   ├── requirement/ (RequirementController, RequirementService, dto/)
        │   │   ├── source/      (SourceController, SourceService, dto/)
        │   │   └── track/       (TrackController, TrackService, dto/)
        │   └── resources/ (application.yml, data/, static/verify.html)
        └── test
            └── java/com/example/graduation_guide/   (각 패키지별 테스트, 12장 참고)
```
