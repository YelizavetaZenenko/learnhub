"""TC-11: нагадування лише тим, хто не здав і ще не отримав нагадування (Ярослав)."""
from app.modules.communication.handlers import who_to_remind


def test_only_not_submitted_get_reminder():
    assert who_to_remind([1, 2, 3, 4], submitted={2, 4}, already=set()) == [1, 3]


def test_no_second_reminder():
    assert who_to_remind([1, 2, 3], submitted={2}, already={1}) == [3]


def test_everyone_submitted():
    assert who_to_remind([1, 2], submitted={1, 2}, already=set()) == []
