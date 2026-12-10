"""Granola's voice matching can name someone who was not on the call
(incident 2026-12-09: Anastasiia's lines labelled "Laura Fischer Esq.")."""
from granola_organizer.api import Meeting
from granola_organizer.writer import render

OWN = ["walk.adm@gmail.com", "adam@atlanticlabs.ai"]


def meeting(emails, names, speakers):
    return Meeting(
        id="not_x",
        title="Call",
        created_at="2026-12-09T21:00:00Z",
        updated_at="2026-12-09T22:00:00Z",
        attendee_emails=emails,
        attendee_names=names,
        transcript_entries=[
            {"text": f"line {i}", "speaker": sp} for i, sp in enumerate(speakers)
        ],
    )


THEM = {"attribution": "them", "source": "speaker"}
WRONG = {"attribution": "them", "source": "speaker", "name": "Laura Fischer Esq."}
ME = {"attribution": "me", "source": "microphone"}


def test_sole_guest_names_every_other_line():
    m = meeting(
        ["walk.adm@gmail.com", "anastasiia@fhalawfirm.com"],
        ["Adam Walker", "Anastasiia Repina"],
        [ME, THEM, WRONG],
    )
    out = render(m, own_name="Adam", own_emails=OWN)
    assert "**Anastasiia Repina:** line 1" in out
    assert "**Anastasiia Repina:** line 2" in out
    assert "Laura" not in out
    assert "**Adam:** line 0" in out


def test_group_call_drops_names_not_on_the_invite():
    m = meeting(
        ["walk.adm@gmail.com", "a@x.com", "b@x.com"],
        ["Adam Walker", "Ann", "Bob"],
        [WRONG, {"attribution": "them", "name": "Bob"}],
    )
    out = render(m, own_name="Adam", own_emails=OWN)
    assert "**Them:** line 0" in out
    assert "**Bob:** line 1" in out


def test_without_own_emails_behaviour_is_unchanged():
    m = meeting(["a@x.com"], ["Ann"], [WRONG])
    assert "**Laura Fischer Esq.:** line 0" in render(m, own_name="Adam")
