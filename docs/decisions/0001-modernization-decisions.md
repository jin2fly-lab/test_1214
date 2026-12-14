# 0001 — 현대화 로드맵 결정 (D-1 ~ D-11)

결정일 2026-12-14. 근거: `docs/ROADMAP.md` §3의 권장안에 사용자가 「추천방향으로 진행」으로 승인했다. 최종 목적은 GitHub 반영이며, **push 직전까지** 준비한다(push는 사용자 확인 후).

| # | 결정 | 내용 |
|---|---|---|
| D-1 | 목표 버전 | Python 3.12 · Django 5.2 LTS · Wagtail 7.0 LTS |
| D-2 | 마이그레이션 예외(CLAUDE.md §4) | 옛 마이그레이션의 `wagtail.core` 임포트 경로는 **공식 `wagtail updatemodulepaths`가 만든 기계적 치환만** 허용한다. 그 밖의 옛 마이그레이션 수정은 금지 |
| D-3 | modeladmin 제거(6.0) 대응 | 외부 패키지 `wagtail-modeladmin`을 추가한다(F-ADMIN-005 보존이 목적) |
| D-4 | 테스트 인프라 호환 예외 | 테스트의 임포트 경로·베이스 클래스 이름만 고칠 수 있다. 단언·기대 값·테스트 데이터는 불변 |
| D-5 | ⚠️S 의심 동작 16건 | 현재 동작을 고정하고 의도 값은 `note`에 기록한다. 업그레이드 중에는 고치지 않는다 |
| D-6 | 신규 DOMAIN | NAV · BLOCK · ERROR · DATA 승인 |
| D-7 | 설치 도구 | `.tools/bootstrap/Scripts/uv.exe` 사용, 캐시는 `.tools` 밖(스크래치패드) |
| D-8 | `blog/0004` 불일치 | Wagtail 4.0(taggit 3.x) 단계에서 새 마이그레이션으로 정리 |
| D-9 | 외부 패키지 비호환 | 비호환이 확인될 때마다 보고하고 단계 안에서 처리 |
| D-10 | `bakerydemo/.git_nested_bak/` | 추적 해제 커밋만 한다(히스토리 유지, force push 하지 않음) |
| D-11 | Git 운영 | 단계마다 브랜치 `modernize/sN-<이름>`을 직전 브랜치에서 분기하고 **로컬 커밋만** 한다. 태그와 push는 하지 않는다(사용자 요청 시) |

추가 해석(명시): F-DATA-001(파괴적 명령)은 별도 승인 대상이라 S1에서 만들지 않는다.
