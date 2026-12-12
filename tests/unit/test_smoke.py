import sys

import simcheck


def test_python_version_is_3_12():
    assert sys.version_info[:2] == (3, 12), "Table 3 requires Python 3.12"


def test_package_imports():
    assert simcheck.__version__ == "0.1.0"
