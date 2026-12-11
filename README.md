# 성신여대 졸업요건 안내 API

입학년도·단과대·학과별 졸업요건과 이수 유형(전공심화/부전공/복수전공/교직이수)을 조회하고,
이수 학점을 입력하면 항목별 충족 여부를 규칙 기반으로 판정하는 백엔드 API 서버입니다.

## 기술 스택

- Java 21
- Spring Boot 4.1.2 (Spring MVC)
- Gradle (Wrapper 포함)
- springdoc-openapi (Swagger UI)
- Apache Commons CSV — 졸업요건 데이터 소스로 CSV 파일 사용

## 프로젝트 구조

```
graduation-guide/              # 저장소 루트
└── graduation-guide/          # Gradle 프로젝트 루트
    └── src/main/java/com/example/graduation_guide/
        ├── requirement/   # 입학년도·단과대·학과·졸업요건 조회
        ├── track/         # 전공심화/부전공/복수전공/교직이수 이수 유형 조회
        ├── check/         # 이수 학점 입력 → 요건 충족 여부 판정
        ├── source/        # 근거 문서 및 항목 코드 조회
        ├── chat/          # AI 챗봇 질의 위임
        ├── curriculum/    # CSV 기반 졸업요건 데이터 저장소/해석 로직
        ├── health/        # 서버 상태 확인
        └── common/        # 공통 응답 포맷, 예외 처리, CORS, OpenAPI 설정
```

## 실행 방법

```bash
cd graduation-guide
./gradlew bootRun       # Windows: gradlew.bat bootRun
```

기본 포트는 `8080`입니다.

## API 문서 (Swagger)

서버 실행 후 아래 주소에서 확인할 수 있습니다.

- Swagger UI: http://localhost:8080/swagger-ui.html
- OpenAPI 스펙(JSON): http://localhost:8080/v3/api-docs

## 주요 API

| Method | Path | 설명 |
|---|---|---|
| GET | `/api/years` | 조회 가능한 입학년도 목록 |
| GET | `/api/colleges?year=` | 입학년도별 단과대 목록 |
| GET | `/api/departments?year=&college=` | 단과대별 학과 목록 |
| GET | `/api/requirements?year=&college=&department=` | 졸업요건 조회 |
| GET | `/api/tracks?year=&college=&department=` | 선택 가능한 이수 유형(전공심화/부전공/복수전공/교직이수) 조회 |
| POST | `/api/graduation/check` | 이수 학점 입력 → 항목별 충족 여부 판정 |
| GET | `/api/sources?year=` | 졸업요건 근거 문서 조회 |
| GET | `/api/codes` | 졸업요건 항목 코드 목록 조회 |
| POST | `/api/chat` | AI 챗봇 질의 위임 (`ai.server.url` 미설정 시 비활성) |
| GET | `/api/health` | 서버 상태 확인 |

전체 요청/응답 스키마는 Swagger UI에서 확인하세요.

## 공통 응답 형식

모든 API는 다음 형식으로 응답합니다.

```json
{
  "success": true,
  "data": { },
  "error": null
}
```

실패 시:

```json
{
  "success": false,
  "data": null,
  "error": { "code": "NOT_FOUND", "message": "..." }
}
```

### 오류 코드

| 코드 | HTTP 상태 |
|---|---|
| `INVALID_YEAR` | 400 |
| `INVALID_INPUT` | 400 |
| `NOT_FOUND` | 404 |
| `AI_UNAVAILABLE` | 503 |
| `AI_TIMEOUT` | 504 |

## 설정

`src/main/resources/application.yml`

- `app.cors.allowed-origins`: CORS 허용 Origin 목록 (기본: `localhost:3000`, `localhost:5173`)
- `ai.server.url`: AI 챗봇 위임 대상 서버 URL (비어 있으면 `/api/chat`이 `AI_UNAVAILABLE` 반환)
- `ai.server.connect-timeout-ms` / `ai.server.read-timeout-ms`: AI 서버 호출 연결/응답 대기 제한 (기본 3초 / 180초)
- `springdoc.swagger-ui.path`: Swagger UI 경로

## 테스트

```bash
cd graduation-guide
./gradlew test
```
