import pytest

from finance_analyzer.generate import generate


@pytest.fixture(scope="session")
def sample(tmp_path_factory):
    folder = tmp_path_factory.mktemp("sample")
    generate(folder, 1)
    return folder
