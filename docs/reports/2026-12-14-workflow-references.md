# 워크플로우 단계별 참조 DOCS · MCP 추천 보고서

작성일: 2026-12-14 · 성격: 분석과 근거 기반 추천만 담았다. 적용은 사용자 판단 후 지시한다.
저장 위치: 요청의 `~~~`가 미지정이라 `docs/reports/`에 두었다(§2.2 보고서 위치). 옮겨야 하면 알려 달라.

표기: ✅ 이번 조사에서 URL 존재와 내용을 확인 / ⚠️ 표준 URL이나 이번에 직접 확인하지 못함(적용 전 열어 볼 것)

---

## 0. 판단에 필요한 현황

| 항목 | 내용 |
|---|---|
| 문제 | 2022년 Wagtail 2.16 / Django 4.0 / Python 3.10 기반이라 낡았고, 기능 명세와 자동화 테스트가 없었다(지금은 기능 23개, 테스트 24개 확보) |
| 목표 | 테스트 안전망 위에서 Wagtail과 Django를 단계적으로 현대화한다 |
| 완료 조건(제안) | ① 대상 버전에서 `check_ids.py` 통과 ② 전체 회귀 통과 ③ `manage.py check` 경고 없음 ④ 폐기 예정 경고 0 ⑤ 서버 기동과 `/` 200 ⑥ 단계마다 사용자 승인 |
| 이미 알려진 위험 | Django 4.0은 지원이 끝났다. Python 3.10도 2026-10에 지원이 끝난 것으로 알고 있다(⚠️ 아래 7번 링크로 확인). 업그레이드 대상 버전은 아직 미정이며 사용자 결정 사항이다 |

핵심 조사 결과(✅): Wagtail과 Django 모두 **기능 릴리스를 한 단계씩** 올리라고 안내한다. Django 문서는 **폐기 경고를 먼저 해소**하라고 한다. 현재 Django 5.2 LTS의 확장 지원은 2028-04, 6.1은 2027-12까지다. Wagtail 쪽은 릴리스마다 호환 Django·Python 표가 있다.

---

## 1. 체크리스트 설계 (기능 명세 · 영향 기능 목록)

**참고**: A. Wagtail 릴리스 노트의 Upgrade considerations ✅ https://docs.wagtail.org/en/stable/releases/upgrading.html · B. Django 릴리스 노트(Backwards incompatible 절) ✅ https://docs.djangoproject.com/en/6.1/releases/6.1/ · C. 이 저장소 기존 `docs/features.md`

- A·B는 버전마다 동작이 바뀌는 항목을 공식 목록으로 준다. 이 목록으로 「지켜야 할 기능」 후보를 코드 읽기 전에 뽑을 수 있다.
- 현재 코드가 쓰는 API(StreamField, `ImageChooserPanel`, `wagtail.core` 임포트 등)와 대조하면 영향 기능이 누락되지 않는다.

## 2. 테스트 구축 기준 설계

**참고**: D. Django 테스트 문서 ✅ https://docs.djangoproject.com/en/stable/topics/testing/ · E. Wagtail 테스트 문서 ✅ https://docs.wagtail.org/en/stable/advanced_topics/testing.html · F. Python unittest `subTest` ⚠️ https://docs.python.org/3/library/unittest.html

- D는 현재 쓰는 `TestCase` 기준과 테스트 DB 동작의 근거다. F는 매개변수화(표 행 추가 방식) 표준의 근거다.
- E는 페이지 전용 검증(`WagtailPageTestCase`의 `assertPageIsRenderable` 등)과 폼 데이터 도우미를 준다. 단, 클래스 이름과 임포트 경로가 버전마다 달라 대상 버전 문서를 따라야 한다.

## 3. 실제 테스트 구축

**참고**: E. Wagtail 테스트 문서 ✅ · D. Django 테스트 문서 ✅ · G. Playwright MCP ✅ https://github.com/microsoft/playwright-mcp (선택)

- E의 `assertPageIsRenderable`, `assertCanCreateAt`은 페이지 계층 제약(F-BLOG-004 등)과 렌더링 테스트를 적은 코드로 만든다. 현재 24개 테스트에서 이 도구는 아직 쓰지 않았다.
- G는 관리자 화면과 JS가 필요한 동작을 실제 브라우저로 확인할 때만 가치가 있다. 현재 커버하지 않은 「관리자 편집」 기능용이며, 서버 렌더링 테스트가 목표면 불필요하다.

## 4. 체크리스트 기반 기능-코드-테스트 매핑

**참고**: H. Django `check` 프레임워크 ⚠️ https://docs.djangoproject.com/en/stable/topics/checks/ · I. Wagtail 모델 레퍼런스(Page, 계층 제약) ✅ https://docs.wagtail.org/en/stable/reference/pages/model_reference.html · J. 이 저장소 `tools/check_ids.py`

- 코드 칸은 모델·뷰·템플릿 경로로 적는다. I는 `parent_page_types`, `subpage_types` 같은 구조 근거를 확인할 때 쓴다.
- 매핑 정합성 검증은 이미 J가 한다. 별도 외부 도구는 불필요하다고 판단한다. H는 설정 오류를 기능 단위 회귀 신호로 쓰는 용도다.

## 5. 하네스 구축

**참고**: K. Claude Code 훅 ✅ https://code.claude.com/docs/en/hooks · L. Claude Code 스킬 ✅ https://code.claude.com/docs/en/skills · M. Claude Code 서브에이전트 ✅ https://code.claude.com/docs/en/sub-agents · N. Django 배포 체크리스트 ⚠️ https://docs.djangoproject.com/en/stable/howto/deployment/checklist/

- K는 「테스트 전에 `check_ids.py` 실행」, 「`.claude/`·마이그레이션 쓰기 차단」을 에이전트 의지가 아니라 **결정적 규칙**으로 강제하는 수단이다(공식 문서도 결정적 동작은 훅, 추론 작업은 스킬로 구분한다).
- L·M은 CLAUDE.md §8의 스킬 표준과 서브에이전트 병렬 규칙의 형식 근거다. N은 `manage.py check --deploy` 기준을 하네스 완료 조건에 넣는 근거다.

## 6. 안전한 이관을 위한 단계별 수정 워크플로우

**참고**: O. Django 업그레이드 가이드 ✅ https://docs.djangoproject.com/en/stable/howto/upgrade-version/ · A. Wagtail 업그레이드 가이드 ✅ · P. django-upgrade ⚠️ https://github.com/adamchainz/django-upgrade · Q. Python 버전 지원표 ⚠️ https://devguide.python.org/versions/

- O는 경고를 켠 채(`-Wa`) 테스트를 돌려 폐기 항목을 먼저 해소한 뒤 한 릴리스씩 올리라고 한다. 이것이 단계 쪼개기의 기준이다.
- A의 호환표로 「Wagtail 버전 ↔ Django·Python 버전」 경로를 정한다. 2.16에서 현재 버전까지는 한 번에 갈 수 없으므로 중간 경로가 여러 단계가 될 수 있다.
- P는 알려진 문법 변경을 자동 수정한다. 수정 범위가 커지므로 적용 여부는 사용자 승인 후로 둔다. Q는 Python 상향 순서를 정한다.
- 선택 MCP: R. Context7 ✅ https://github.com/upstash/context7 — 버전별 최신 문서를 에이전트가 직접 조회한다. 에이전트의 2022년대 지식이 낡은 API를 쓰는 위험을 줄이지만, 위 공식 문서를 직접 읽는 것으로도 대체된다.

## 7. 코드 리뷰 설계

**참고**: S. Django 보안 릴리스 목록 ⚠️ https://docs.djangoproject.com/en/stable/releases/security/ · T. OWASP ASVS ⚠️ https://owasp.org/www-project-application-security-verification-standard/ · U. pip-audit ⚠️ https://github.com/pypa/pip-audit · V. GitHub MCP ✅ https://github.com/github/github-mcp-server

- S는 낡은 버전이 가진 알려진 취약점을 리뷰 체크 항목으로 바꾸는 근거다. T는 SECRET_KEY 하드코딩, DEBUG, 허용 호스트 같은 설정 점검 기준이다. U는 의존성 취약점 스캔을 하네스에 넣을 때 쓴다.
- V는 PR 코멘트와 이슈 연동을 자동화한다. 다만 `gh`가 이미 설치·인증되어 있어 필수는 아니다. 외부로 나가는 쓰기 작업이 늘어나므로 읽기 전용 도구 세트부터 쓰는 것이 안전하다.

---

## 8. MCP 판단 요약

| MCP | 효용 | 필요성 | 주의 |
|---|---|---|---|
| Context7 | 버전별 문서 조회로 낡은 지식 보정 | 중 | 외부 서비스 호출(API 키 필요할 수 있음). 질문에 프로젝트 정보를 넣지 않는다 |
| Playwright | 관리자 화면, JS 동작 검증 | 하 (관리자 기능을 테스트할 때만) | 브라우저 설치와 실행 부담 |
| GitHub | PR, 이슈 연동 | 하 (`gh`로 대체 가능) | 쓰기 권한은 최소화하고 읽기 위주로 시작 |

추천 우선순위: **공식 문서 URL 매핑을 먼저**(MCP 없이 가능), MCP는 Context7만 선택적으로 검토.

## 9. 적용 시 결정 필요 사항

1. 대상 버전(Wagtail, Django, Python)을 어디까지 올릴지
2. MCP를 설치할지, 설치한다면 어느 것부터 할지
3. django-upgrade 같은 자동 수정 도구를 허용할지

## 10. 조사의 한계

- Wagtail 상위 버전 정보는 문서 스냅샷마다 현재 버전 표기가 달라, 대상 버전 확정 전에 호환표를 직접 열어 확인해야 한다.
- Context7·Playwright의 도구 이름과 옵션은 버전마다 바뀐다는 검색 결과가 있어, 설치 시점의 README를 다시 확인해야 한다.
- ⚠️ 표시 URL은 이번에 검색 결과로 직접 확인하지 못했다.
