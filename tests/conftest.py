import pytest
from inspect_ai import eval as inspect_eval
from inspect_ai.model import get_model


@pytest.fixture
def run(tmp_path):
    """Run a task against a scripted mock model. No network, no API key, no cost."""

    def _run(task, mock):
        [log] = inspect_eval(
            task,
            model=get_model("mockllm/model", custom_outputs=mock),
            log_dir=str(tmp_path),
            display="none",
        )
        assert log.status == "success", log.error
        return log

    return _run
