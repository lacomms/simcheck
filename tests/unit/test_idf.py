import math

import pytest

from simcheck.idf import build_idf, document_frequency, idf_weight


def test_df_counts_a_file_once():
    df = document_frequency([[1, 1, 1, 2], [1, 3]])
    assert df[1] == 2 and df[2] == 1 and df[3] == 1


def test_idf_formula_values():
    assert idf_weight(3, 3) == pytest.approx(1.0)
    assert idf_weight(2, 3) == pytest.approx(math.log(4 / 3) + 1)  # 1.2877
    assert idf_weight(1, 3) == pytest.approx(math.log(2) + 1)  # 1.6931


def test_idf_is_never_below_one_and_rarer_is_larger():
    assert idf_weight(1, 10) > idf_weight(5, 10) > idf_weight(10, 10) >= 1.0


def test_idf_rejects_bad_input():
    with pytest.raises(ValueError):
        idf_weight(1, 0)
    with pytest.raises(ValueError):
        idf_weight(4, 3)
    with pytest.raises(ValueError):
        idf_weight(-1, 3)


def test_build_idf_uses_n_from_list_count():
    idf, df = build_idf([[1, 2], [1, 3], [1, 4]])
    assert df[1] == 3 and idf[1] == pytest.approx(1.0)
    assert idf[2] == pytest.approx(math.log(4 / 2) + 1)
