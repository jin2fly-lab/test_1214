"""결과 검증(Then 단계) 공통 헬퍼."""


def assert_ok_with_text(case, response, *texts):
    case.assertEqual(response.status_code, 200)
    for text in texts:
        case.assertContains(response, text)


def search_result_labels(response):
    """검색 결과 화면의 {결과 제목: 유형 라벨} 을 본문 HTML 에서 읽는다 (라벨은 공백 정리)."""
    import re
    body = response.content.decode()
    pattern = re.compile(r'<h4>\s*(.*?)\s*<a href="[^"]*">([^<]*)</a>', re.DOTALL)
    return {title: " ".join(label.split()) for label, title in pattern.findall(body)}


def assert_order(case, response, *texts):
    """본문에서 texts가 주어진 순서대로 나타나는지 확인한다."""
    body = response.content.decode()
    positions = [body.find(t) for t in texts]
    case.assertNotIn(-1, positions, "본문에 없는 항목: %r" % (texts,))
    case.assertEqual(positions, sorted(positions))


def nav_menu_items(response):
    """상단 메뉴 최상위 항목을 {클래스 접미(제목 소문자·공백 제거): 클래스 집합}으로 돌려준다."""
    import re
    body = response.content.decode()
    nav = body.split('id="main-navigation"', 1)[1].split("</nav>", 1)[0]
    items = {}
    for classes in re.findall(r'<li class="presentation ([^"]*)">', nav):
        parts = classes.split()
        items[parts[0]] = set(parts[1:])
    return items
