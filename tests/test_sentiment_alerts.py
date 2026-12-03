"""Emailurile de frica / frica extrema: o data pe episod si nivel, fara retea si fara data/."""
from datetime import date

import pytest

import sentiment_alerts as sa


def _alert(region, level, start="2026-11-12", fear_start="2026-11-10"):
    return (region, level, f"**{level}** text", {"start": date.fromisoformat(start), "fear_start": date.fromisoformat(fear_start)})


def test_to_send_new_episode_then_escalation_then_quiet():
    out, state = sa.to_send([_alert("us", "fear")], {})
    assert [a[1] for a in out] == ["fear"] and state == {"us": {"episode": "2026-11-10", "level": "fear"}}
    out, state = sa.to_send([_alert("us", "fear")], state)                       # acelasi episod: nimic
    assert out == []
    out, state = sa.to_send([_alert("us", "extreme")], state)                    # mai grav: email
    assert [a[1] for a in out] == ["extreme"] and state["us"]["level"] == "extreme"
    out, state = sa.to_send([_alert("us", "fear")], state)                       # inapoi la frica: nimic
    assert out == [] and state["us"]["level"] == "extreme"
    out, state = sa.to_send([], state)                                           # iesire din frica: starea dispare
    assert out == [] and state == {}
    out, _ = sa.to_send([_alert("us", "fear", "2026-12-20", "2026-12-20")], state)   # episod nou: email din nou
    assert len(out) == 1


def test_to_send_markets_are_independent():
    out, state = sa.to_send([_alert("us", "fear"), _alert("eu", "extreme", fear_start="2026-11-11")], {})
    assert {(a[0], a[1]) for a in out} == {("us", "fear"), ("eu", "extreme")} and set(state) == {"us", "eu"}


@pytest.fixture
def mail(monkeypatch, tmp_path):
    import lang_prefs
    import notify
    import users
    import events
    prefs, sent = {}, []
    monkeypatch.setattr(sa, "STATE_FILE", str(tmp_path / "state.json"))
    monkeypatch.setattr(lang_prefs, "load_pref", lambda k: prefs.get(k))
    monkeypatch.setattr(lang_prefs, "save_pref", lambda k, v: prefs.__setitem__(k, v))
    monkeypatch.setattr(users, "email", lambda u: "ana@example.com")
    monkeypatch.setattr(events, "_user_lang", lambda: "RO")
    monkeypatch.setattr(notify, "notify", lambda event, subject, body, **kw: sent.append((event, subject, body, kw)) or True)
    return prefs, sent


def test_check_and_notify_sends_once_per_level(mail):
    prefs, sent = mail
    assert sa.check_and_notify("ana", alerts=[_alert("us", "fear")]) == 1
    event, subject, body, kw = sent[0]
    assert event == "sentiment" and subject == "Bursa americană a intrat în zona de frică" and kw["to"] == ["ana@example.com"]
    assert "**" not in body and "GoldRetriever" in body
    assert sa.check_and_notify("ana", alerts=[_alert("us", "fear")]) == 0
    assert sa.check_and_notify("ana", alerts=[_alert("us", "extreme")]) == 1
    assert sent[1][1] == "Frică extremă pe bursa americană"


def test_check_and_notify_respects_the_user_switch(mail):
    prefs, sent = mail
    sa.set_email_enabled(False)
    assert sa.check_and_notify("ana", alerts=[_alert("us", "fear")]) == 0 and sent == []
    sa.set_email_enabled(True)
    assert sa.email_enabled() and sa.check_and_notify("ana", alerts=[_alert("us", "fear")]) == 1


def test_failed_send_is_retried(mail, monkeypatch):
    import notify
    prefs, sent = mail
    monkeypatch.setattr(notify, "notify", lambda *a, **k: False)
    assert sa.check_and_notify("ana", alerts=[_alert("eu", "fear")]) == 0
    monkeypatch.setattr(notify, "notify", lambda *a, **k: True)
    assert sa.check_and_notify("ana", alerts=[_alert("eu", "fear")]) == 1
