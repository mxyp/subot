import pytest

from subot_core.images import image_fields


@pytest.mark.parametrize("item, expected", [
    ({"images":[{"urls":{"medium":"https://images.subito.it/a"}}]}, "https://images.subito.it/a"),
    ({"photo":{"url":"https://images1.vinted.net/b"}}, "https://images1.vinted.net/b"),
    ({"images":[{"urls":{"big":"https://cdn.wallapop.com/c"}}]}, "https://cdn.wallapop.com/c"),
    ({"photo":{"url":"https://evilvinted.net/b"}}, None),
    ({"images":["https://images.subito.it@other.org/x"]}, None),
    ({"photo":{}}, None),
])
def test_previews(item, expected):
    assert image_fields(item).get("image_url") == expected
