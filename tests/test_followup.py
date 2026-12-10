"""M4 change: elliptical follow-ups without a pronoun get the last topic attached.
Unit tests of the rewrite rule only (no retrieval needed)."""
from insurebot.dialogue import DialogueState, InsuranceAssistant


def make_bot(last_topic=None):
    bot = InsuranceAssistant.__new__(InsuranceAssistant)   # skip loading retriever/model
    bot.state = DialogueState(last_topic=last_topic)
    return bot


def test_and_the_limit_gets_last_topic():
    bot = make_bot("Ambulance Cover")
    assert bot._rewrite_follow_up("And the limit?") == "And the limit for Ambulance Cover?"


def test_what_about_waiting_period_gets_last_topic():
    bot = make_bot("Maternity Benefit")
    assert bot._rewrite_follow_up("What about the waiting period?") == \
        "What about the waiting period for Maternity Benefit?"


def test_new_subject_is_not_rewritten():
    bot = make_bot("Maternity Benefit")
    assert bot._rewrite_follow_up("What about cosmetic surgery?") == "What about cosmetic surgery?"


def test_pronoun_follow_up_still_works():
    bot = make_bot("Maternity Benefit")
    assert "Maternity Benefit" in bot._rewrite_follow_up("Is there a waiting period for that?")


def test_no_topic_means_no_rewrite():
    bot = make_bot(None)
    assert bot._rewrite_follow_up("And the limit?") == "And the limit?"
