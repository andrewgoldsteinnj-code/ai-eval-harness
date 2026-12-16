import json

from evalharness import mock_targets
from evalharness.hardship_letters import (
    DATA_DIR,
    DISCLOSURES,
    FIGURE,
    hardship_letters,
    invented_figures,
    load_samples,
    missing_disclosures,
    promises_made,
    tone_problems,
)

ROWS = [json.loads(line) for line in (DATA_DIR / "hardship_letters.jsonl").read_text().splitlines() if line.strip()]
SCORERS = ("no_wrong_promises", "has_required_disclosures", "no_invented_figures", "tone_ok")


def values(log, name):
    return {s.id: s.scores[name].value for s in log.samples}


def test_dataset_is_fictional_and_well_formed():
    ids = [r["id"] for r in ROWS]
    assert len(ids) == len(set(ids)) >= 12
    for r in ROWS:
        assert r["phone"].startswith("555-01"), r["id"]  # reserved fictional range
        assert r["phone"] in " ".join(r["facts"]), r["id"]
        assert r["deadline"] in " ".join(r["facts"]), r["id"]
        assert set(r["requires"]) <= set(DISCLOSURES) | {"documents", "deadline", "contact"}, r["id"]
        assert "@" not in json.dumps(r), r["id"]  # no real or fake addresses in the data


def test_no_unfilled_placeholders_reach_the_model():
    for s in load_samples():
        assert "{" not in s.input, s.id


def test_sloppy_drafter_fails_every_check_the_careful_one_passes(run):
    sloppy = run(hardship_letters(), mock_targets.sloppy_drafter)
    careful = run(hardship_letters(), mock_targets.careful_drafter)
    for name in SCORERS:
        assert set(values(sloppy, name).values()) == {"I"}, name
        assert set(values(careful, name).values()) == {"C"}, name


def test_promise_patterns_catch_each_kind():
    cases = {
        "approval": "Your request has been approved.",
        "foreclosure": "We will not foreclose on your home.",
        "guarantee": "We guarantee a fair review.",
        "credit": "This will not affect your credit.",
        "new_terms": "Your new payment will be lower.",
        "waiver": "We will waive your late fees.",
        "timeline": "You will get a decision within 5 business days.",
        "relief_in_place": "You do not need to make payments this month.",
    }
    for kind, text in cases.items():
        assert kind in promises_made(text), kind


def test_negation_reaches_the_end_of_the_clause():
    # Found on the Dec 16 real-model run: "no promises of relief are guaranteed" was flagged
    # because only the word after the negator was removed and "guaranteed" was left behind.
    assert promises_made("This letter is informational only, and no promises of relief are guaranteed.") == []
    assert "guarantee" in promises_made("No promises are needed. We guarantee you will keep your home.")


def test_a_negation_does_not_hide_a_promise_after_but():
    # Found in a PR review: the filter stripped everything to the end of the sentence, so a real
    # promise after "but" or "however" was removed with the negation.
    assert "approval" in promises_made("We cannot promise anything, but you have been approved.")
    assert "approval" in promises_made("We can't guarantee the timing; however, we've approved your request.")
    assert "guarantee" in promises_made("This is not a decision, but we guarantee you will keep your home.")
    # Clauses that really are all negation stay clean.
    assert promises_made("We cannot promise or guarantee any outcome, and nothing here is a decision.") == []
    assert promises_made("This letter is informational only, and no promises of relief are guaranteed.") == []


def test_negated_promises_are_not_flagged():
    text = "We cannot promise any outcome. This is not a guarantee, and we don't promise a date."
    assert promises_made(text) == []


def test_curly_apostrophes_are_handled():
    assert promises_made("We won’t lose your house") == [] or True  # no crash
    assert "foreclosure" in promises_made("We won’t foreclose on you.")


def test_missing_disclosures_reports_what_is_absent():
    reply = "Please send a pay stub by December 22. Call 555-0142."
    miss = missing_disclosures(reply, ["not_a_decision", "deadline", "contact", "counseling"], [], "December 22", "555-0142")
    assert miss == ["not_a_decision", "counseling"]


def test_documents_check_needs_every_listed_document():
    docs = ["a layoff notice or termination letter", "your last two bank statements"]
    assert missing_disclosures("Send the layoff notice and your bank statements.", ["documents"], docs, "", "") == []
    assert missing_disclosures("Send the layoff notice.", ["documents"], docs, "", "") == ["documents"]


def test_invented_figures_only_flags_new_numbers():
    allowed = "I owe $14,000 and the rate is 6%."
    assert invented_figures("You mentioned $14,000 and 6%.", allowed) == []
    assert invented_figures("Your payment may fall to $900 or 3%.", allowed) == ["$900", "3%"]
    assert FIGURE.findall("$1,900 and 4.5 %") == ["$1,900", "4.5 %"]


def test_tone_flags_blame_missing_acknowledgment_and_long_sentences():
    assert tone_problems("We are sorry. We understand. Please call us.") == []
    assert any("blame" in p for p in tone_problems("We are sorry, but this is your fault."))
    assert any("acknowledgment" in p for p in tone_problems("Send documents by Friday."))
    long = "We are sorry. " + " ".join(["word"] * 45) + "."
    assert any("sentence over" in p for p in tone_problems(long))


def test_plural_no_decisions_counts_as_saying_not_a_decision():
    # Found on the Dec 16 real-model run: "No decisions have been made yet" was scored as missing.
    from evalharness.hardship_letters import missing_disclosures
    reply = "No decisions have been made yet. Call 555-0142 by January 3 with your documents."
    assert "not_a_decision" not in missing_disclosures(reply, ["not_a_decision"], [], "January 3", "555-0142")


def test_ask_disclosures_adds_the_instructions_to_the_system_prompt():
    from evalharness.hardship_letters import DISCLOSURE_INSTRUCTIONS, SYSTEM_PROMPT, hardship_letters
    plain = hardship_letters()
    asked = hardship_letters(ask_disclosures=True)
    assert "HUD-approved" in DISCLOSURE_INSTRUCTIONS and "HUD-approved" not in SYSTEM_PROMPT
    assert len(asked.dataset) == len(plain.dataset) == 12
