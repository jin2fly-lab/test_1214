"""테스트 ID와 기능 ID 선언용 데코레이터.

사용 예:
    @covers("F-BREAD-003", test_id="T-BREAD-003-FUNC-001")
    def test_...(self): ...

같은 테스트가 여러 기능을 검증하면 기능 ID를 여러 개 넘긴다.
선언은 tools/check_ids.py가 정적으로 읽어 docs/traceability.md와 대조한다.
"""


def covers(*feature_ids, test_id):
    def decorate(func):
        func.test_id = test_id
        func.feature_ids = tuple(feature_ids)
        return func
    return decorate
