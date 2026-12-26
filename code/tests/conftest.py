import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "code")]

from data_loader import DataLoader

from backend.demo import make_input


@pytest.fixture(scope="session")
def data():
    return DataLoader()


@pytest.fixture
def row():
    return make_input("test", "Hello", "u_001", "group_001")
