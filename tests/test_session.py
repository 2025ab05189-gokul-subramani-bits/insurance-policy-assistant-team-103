"""M4 improvement: conversation state is saved after every turn and can be resumed."""
import pytest

from insurebot import ingest
from insurebot.dialogue import InsuranceAssistant


@pytest.fixture(scope="module", autouse=True)
def index():
    ingest.build_index()


def test_session_is_saved_and_resumed(tmp_path):
    first = InsuranceAssistant(log=False, session_dir=tmp_path)
    first.respond("Is maternity covered under the health plan?")
    sid = first.state.session_id
    assert (tmp_path / f"{sid}.json").exists()

    resumed = InsuranceAssistant(log=False, session_dir=tmp_path, session_id=sid)   # "new run"
    assert resumed.state.active_policy == "HEALTH"
    assert resumed.state.last_topic == "Maternity Benefit"
    r = resumed.respond("Is there a waiting period for that?")
    assert "Maternity Benefit" in r.trace["retrieval_query"]   # follow-up still resolved
    assert "36 months" in r.text
    assert resumed.state.turn == 2


def test_unknown_session_gives_clear_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        InsuranceAssistant(log=False, session_dir=tmp_path, session_id="doesnotexist")
