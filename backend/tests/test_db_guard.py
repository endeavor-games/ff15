from tests.conftest import _is_test_database


def test_only_databases_named_test_may_be_truncated():
    assert _is_test_database("ff15_test")
    assert _is_test_database("ff15_test2")
    assert not _is_test_database("ff15")
    assert not _is_test_database("ff15_real")
    assert not _is_test_database(None)
