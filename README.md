# StudyFlow

한국어 개인 공부 플래너. 과목과 할 일, 월·주 캘린더, 서버 타이머와 뽀모도로, 반복 일정, 공부 기록, 통계, 주간 회고·히트맵, 일정 재배치, 설정, 목표·마일스톤, 복습 알림, JSON 백업·복원과 공부 계획 CSV 이동을 제공합니다.

## 실행

Docker가 실행 중인 환경에서:

```bash
cp .env.example .env
docker compose up --build
```

브라우저에서 http://localhost:5173 을 엽니다. API 문서는 http://localhost:8000/docs 입니다. PostgreSQL 데이터는 `pgdata` 볼륨에 보존됩니다. **기존 데이터가 있는 볼륨을 삭제하지 마세요.**

로컬 개발은 PostgreSQL을 준비하고 `DATABASE_URL`을 설정한 후 다음을 실행합니다.

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

별도 터미널에서:

```bash
cd frontend
npm ci
npm run dev
```

## 검증

```bash
cd frontend && npm run build && npm run lint && npm test
cd ../backend && pytest
```

## 환경 변수

- `POSTGRES_PASSWORD`: DB 비밀번호. `.env`에 실제 로컬 값을 설정합니다.
- `API_PORT`, `FRONTEND_PORT`: 호스트 포트, 기본 8000/5173.
- `DATABASE_URL`: 로컬 API의 PostgreSQL 연결 주소.
- `CORS_ORIGINS`: 허용할 프론트엔드 출처. 기본 `http://localhost:5173`.
- `VITE_API_BASE_URL`: 별도 프론트엔드 배포 시 API 경로. 기본 `/api/v1`.

## API와 데이터

`/api/v1` 아래에 `subjects`, `tasks`, `timer`, `schedule-rules`, `sessions`, `dashboard`, `analytics`, `settings`, `goals`, `reviews`, `schedule/reschedule-preview`, `schedule/reschedule-apply`, `reminders`, `import/preview`, `import/apply`, `export/tasks.csv`, `import/tasks-csv/preview`, `import/tasks-csv/apply`, `export`가 있습니다. 입력 검증 및 API 스키마는 `/docs`에서 확인할 수 있습니다. UTC 시각을 저장하고 날짜별 통계는 `Asia/Seoul` 기준입니다. JSON 백업에는 `schema_version`과 생성 시각이 포함되며 개인 공부 기록과 메모가 들어 있습니다.

## 구현 범위

Phase 0~3 MVP 기능과 Phase 4의 목표·마일스톤, 뽀모도로, 반복 일정, 주간 회고·히트맵, 승인형 일정 재배치를 구현했습니다. JSON 백업·복원, 복습 알림, 공부 계획 CSV 내보내기·가져오기도 제공합니다. 기존 DB는 `alembic upgrade head`로 새 테이블과 컬럼을 추가합니다. JSON 백업 스키마는 버전 5이며 목표·마일스톤·반복 규칙·회고·알림을 포함합니다. 복원은 버전 1~5의 10MB 이하 백업을 읽고 현재 데이터를 전체 교체합니다. 실시간 외부 서비스 동기화는 [연동 검토](docs/INTEGRATIONS.md)에 정리했습니다. 설계 선택은 [docs/DECISIONS.md](docs/DECISIONS.md)에 있습니다.

인증이 없는 1인 앱이므로 Compose는 localhost에만 바인딩됩니다. 외부 공개 시 인증, TLS, 접근 제어를 추가해야 합니다.

## 검증 결과 (2026-11-18)

- Compose 빌드 및 PostgreSQL 마이그레이션 기동 확인.
- 백엔드 pytest 2개 통과, 프론트엔드 Vitest 1개 통과, ESLint 및 Vite 빌드 통과.
- Playwright에서 과목·할 일 생성, 대시보드 완료 토글, 캘린더 날짜 이동, 타이머 새로고침 복원·일시정지·종료, 통계 표시, 다크 테마 지속, 360px 가로 넘침 없음 확인.
- API에서 타이머 종료 멱등성 및 JSON 백업 데이터 확인. 검증 데이터는 삭제하고 기본 설정을 복구했다.
- 캘린더는 현재 모든 할 일을 읽어 클라이언트에서 기간을 표시한다. 대량 데이터용 기간별 요청 최적화는 후속 작업이다.
- 집중 기록의 메모·집중도 수정은 API로 제공되며 현재 화면에서 직접 편집하는 UI는 후속 작업이다.

## Phase 4 진행 (2026-12-19)

- 목표·마일스톤 DB/API/화면을 추가했다. 목표 기간과 상태를 수정하고, 마일스톤 완료 상태를 관리할 수 있다.
- 신규 PostgreSQL에 마이그레이션을 적용하고 목표 생성·조회·마일스톤 완료·백업·삭제 API를 검증했다.
- 뽀모도로, 반복 일정, 주간 회고·히트맵, 자동 재배치는 당시 아직 진행하지 않았다.

## Phase 4 진행 (2026-12-20)

- 뽀모도로는 25분 집중/5분 휴식을 기본으로 하며 시간을 바꿀 수 있다. 서버가 집중 종료 시각에서 기록을 끊고 휴식은 통계에서 제외한다. 다음 집중은 휴식이 끝난 뒤 수동으로 시작한다.
- 반복 규칙은 선택 요일과 시작·종료일(최대 1년)에 해당하는 할 일을 생성한다. 만든 할 일은 개별 수정할 수 있고 규칙 삭제 후에도 유지된다. 규칙 자체의 수정·자동 연장은 제공하지 않는다.
- 신규 DB 마이그레이션, 반복 일정·뽀모도로 API, 프론트 빌드·린트·테스트를 검증했다.

## Phase 4 진행 (2026-12-20, 추가)

- `/reviews`에서 월요일 시작 주의 회고를 저장·수정·삭제하고 최근 12주의 실제 집중 시간을 히트맵으로 본다. 날짜별 집중 시간은 한국 시간 기준이다.
- `/plans`의 재배치 미리보기는 기준일 이전·당일 미완료 할 일을 선택한 종료일까지 배치한다. 일일 상한에서 기존 미완료 계획 시간을 빼고 우선순위 순으로 분할 없이 배치하며 미배치 작업을 표시한다. 적용은 별도 버튼과 확인을 거친다.
- 미리보기 이후 할 일의 내용·상태·일정이 바뀌면 적용 API가 409를 반환한다. 적용은 DB 트랜잭션에서 수행된다.
- 신규 DB 마이그레이션, API 시나리오, 백엔드 테스트 6개, 프론트 빌드·린트·테스트를 검증했다.

## Phase 4 후속 진행

- `/settings`에서 JSON 백업을 미리보고 “복원” 확인 뒤 전체 교체할 수 있다. 백업 스키마와 참조 관계를 검증하며, 활성 타이머가 있거나 미리보기 후 현재 데이터가 바뀌면 거부한다. 복원은 하나의 DB 트랜잭션에서 수행한다. 복원 전 현재 백업을 별도로 보관하는 것이 좋다.
- 복습 알림은 예정일과 1~365일 반복 간격을 저장한다. 완료하면 다음 예정일로 이동하고 같은 예정일의 중복 완료는 거부한다. 브라우저 알림은 선택 기능이며 권한을 허용하고 앱이 열려 있는 동안만 동작한다.
- 공부 계획 CSV는 내보내기와 추가형 가져오기를 지원한다. 가져오기는 현재 과목 이름과 연결하고 같은 과목·제목·날짜를 건너뛴다. 미리보기 후 현재 데이터가 바뀌면 적용을 거부한다. CSV에는 공부 기록·목표·알림이 포함되지 않는다. CSV 가져오기는 2MB·5000개 할 일까지 지원한다.
- 백엔드 테스트 13개, 프론트 빌드·린트·테스트, 새 PostgreSQL 마이그레이션과 전체 백업 복원·CSV API 시나리오를 검증했다.
