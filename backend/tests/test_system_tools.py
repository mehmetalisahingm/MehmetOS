import pytest

from app.tools.system_tools import get_status, kill_process, list_processes
from app.utils.errors import PolicyViolation


def test_system_status_has_expected_metrics() -> None:
    status = get_status()
    assert 0 <= status["cpu_percent"] <= 100
    assert status["memory"]["total_bytes"] > 0
    assert status["disk"]["total_bytes"] > 0
    assert status["process_count"] > 0


def test_process_list_is_bounded() -> None:
    assert len(list_processes(limit=5)) <= 5


@pytest.mark.parametrize("pid", [0, 4])
def test_system_process_kill_is_blocked(pid: int) -> None:
    with pytest.raises(PolicyViolation, match="cannot be terminated"):
        kill_process(pid)

