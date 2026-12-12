import pytest

from simcheck.models import Settings, Status, min_tokens


def test_min_tokens():
    assert min_tokens(3, 3) == 5
    assert min_tokens(5, 4) == 8


def test_settings_defaults():
    s = Settings()
    assert (s.n, s.w, s.tau, s.floor) == (5, 4, None, None)


@pytest.mark.parametrize(
    "kwargs",
    [{"n": 0}, {"w": 0}, {"tau": 1.5}, {"floor": -0.1}, {"tau": 0.4, "floor": 0.5}],
)
def test_settings_rejects_bad_values(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)


def test_status_values_are_strings():
    assert Status.TOO_SHORT_NGRAM == "TOO_SHORT_NGRAM"
