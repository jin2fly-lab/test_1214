"""테스트 데이터 생성 공통 헬퍼 (Given 단계에서 사용)."""
import datetime

from django.core.files.base import ContentFile
from wagtail.core.models import Page, Site

from bakerydemo.base.models import (
    FormField, FormPage, GalleryPage, HomePage, People, StandardPage,
)
from bakerydemo.blog.models import BlogIndexPage, BlogPage, BlogPeopleRelationship
from bakerydemo.breads.models import BreadPage, BreadsIndexPage
from bakerydemo.locations.models import (
    LocationOperatingHours, LocationPage, LocationsIndexPage,
)


def make_site():
    """기본 Site의 루트를 빈 HomePage로 교체하고 HomePage를 돌려준다."""
    root = Page.objects.get(depth=1)
    site = Site.objects.get(is_default_site=True)
    old_root = site.root_page
    home = root.add_child(instance=HomePage(title="Home", slug="home-test", hero_text="Welcome", hero_cta="Visit"))
    site.root_page = home
    site.save()
    if old_root.depth == 2:
        old_root.delete()
    return home


def add_child(parent, model, **fields):
    """공개 상태 페이지를 parent 아래에 만든다."""
    fields.setdefault("slug", fields["title"].lower().replace(" ", "-"))
    return parent.add_child(instance=model(**fields))


def make_person(first="Ada", last="Baker", job="Baker"):
    return People.objects.create(first_name=first, last_name=last, job_title=job)


def make_blog_index(home, title="Blog"):
    return add_child(home, BlogIndexPage, title=title)


def make_blog_post(index, title, published=None, tags=(), body=None):
    post = add_child(index, BlogPage, title=title, date_published=published or datetime.date(2022, 1, 1))
    BlogPeopleRelationship.objects.create(page=post, people=make_person())
    for tag in tags:
        post.tags.add(tag)
    post.save_revision().publish()
    return post


def make_bread_index(home, title="Breads"):
    return add_child(home, BreadsIndexPage, title=title)


def make_bread(index, title, **fields):
    return add_child(index, BreadPage, title=title, **fields)


def make_location_index(home, title="Locations"):
    return add_child(home, LocationsIndexPage, title=title)


def make_location(index, title="Downtown", address="1 Main St", lat_long="37.5, 127.0"):
    return add_child(index, LocationPage, title=title, address=address, lat_long=lat_long)


def add_hours(location, day, opening, closing):
    return LocationOperatingHours.objects.create(
        location=location, day=day, opening_time=opening, closing_time=closing, closed=False,
    )


def make_standard_page(home, title="About"):
    return add_child(home, StandardPage, title=title)


def make_gallery_page(home, title="Gallery"):
    return add_child(home, GalleryPage, title=title)


def make_form_page(home, title="Contact"):
    page = add_child(
        home, FormPage, title=title, to_address="a@example.com",
        from_address="b@example.com", subject="hi", body="[]", thank_you_text="Thanks!",
    )
    FormField.objects.create(
        page=page, sort_order=1, label="Your name", field_type="singleline", required=True,
    )
    return page


# ---- ADMIN / SEARCH 도메인 헬퍼 ----

ADMIN_TEST_PASSWORD = "pw-for-tests-only"


def make_admin_user(username="admin_su"):
    """슈퍼유저(관리자 화면 전권)를 만든다."""
    from django.contrib.auth import get_user_model
    return get_user_model().objects.create_superuser(
        username=username, email=username + "@example.com", password=ADMIN_TEST_PASSWORD,
    )


def make_editor_user(username="admin_editor"):
    """관리자 접근 권한(wagtailadmin.access_admin)만 가진 일반 사용자를 만든다."""
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import Permission
    user = get_user_model().objects.create_user(
        username=username, email=username + "@example.com", password=ADMIN_TEST_PASSWORD,
    )
    user.user_permissions.add(Permission.objects.get(content_type__app_label="wagtailadmin", codename="access_admin"))
    return user


def make_staff_user_without_admin_access(username="admin_staff_only"):
    """is_staff 이지만 wagtailadmin.access_admin 권한이 없는 사용자를 만든다."""
    from django.contrib.auth import get_user_model
    return get_user_model().objects.create_user(
        username=username, email=username + "@example.com", password=ADMIN_TEST_PASSWORD, is_staff=True,
    )


def make_draft(parent, model, **fields):
    """비공개(live=False) 페이지를 parent 아래에 만든다."""
    return add_child(parent, model, live=False, **fields)


def make_api_image(title="Test image"):
    """작은 PNG 이미지 한 장을 만든다(MEDIA_ROOT는 호출 쪽이 임시 폴더로 바꿔 둬야 한다)."""
    from wagtail.images.models import Image
    from wagtail.images.tests.utils import get_test_image_file
    return Image.objects.create(title=title, file=get_test_image_file(filename=title.replace(" ", "_") + ".png"))


def make_api_document(title="Test document"):
    """작은 텍스트 문서 한 건을 만든다(MEDIA_ROOT는 호출 쪽이 임시 폴더로 바꿔 둬야 한다)."""
    from wagtail.documents.models import Document
    return Document.objects.create(title=title, file=ContentFile(b"hello", name=title.replace(" ", "_") + ".txt"))


def make_block_page(home, blocks, title="Block page", **fields):
    """StreamField 본문(blocks=[{"type":..., "value":...}, ...])을 가진 공개 StandardPage를 만든다."""
    import json
    return add_child(home, StandardPage, title=title, body=json.dumps(blocks), **fields)


def make_block_image(title="Block image"):
    """블록 테스트용 작은 PNG 이미지 한 건(MEDIA_ROOT는 호출 쪽이 임시 폴더로 바꿔 둬야 한다)."""
    import io
    from PIL import Image as PILImage
    from wagtail.images.models import Image
    buf = io.BytesIO()
    PILImage.new("RGB", (60, 40), "red").save(buf, "PNG")
    return Image.objects.create(title=title, file=ContentFile(buf.getvalue(), name="block_test.png"))


def make_block_embed_cache(url, html):
    """네트워크 없이 임베드가 렌더되도록 get_embed가 먼저 보는 DB 캐시 행을 만든다."""
    from wagtail.embeds.embeds import get_embed_hash
    from wagtail.embeds.models import Embed
    return Embed.objects.create(
        url=url, max_width=None, type="video", html=html, title="cached", hash=get_embed_hash(url),
    )


def make_nav_footer(body):
    """푸터 문구 스니펫 한 건을 만든다(생성 순서가 곧 pk 순서)."""
    from bakerydemo.base.models import FooterText
    return FooterText.objects.create(body=body)
