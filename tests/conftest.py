import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import collections

import pytest


@pytest.fixture(autouse=True)
def _isolated_health(tmp_path, monkeypatch):
    """Starea serviciilor se scrie in data/; in teste merge intr-un director temporar, cu stare goala."""
    import health
    monkeypatch.setattr(health, "HEALTH_FILE", str(tmp_path / "service_status.json"))
    monkeypatch.setattr(health, "_events", {s: collections.deque(maxlen=health.KEEP) for s in health.SOURCES})
    monkeypatch.setattr(health, "_last", {s: {"ok": None, "fail": None, "error": None} for s in health.SOURCES})
    monkeypatch.setattr(health, "_saved", {"at": 0.0, "loaded": True})


@pytest.fixture(autouse=True)
def _isolated_strategies(tmp_path, monkeypatch):
    """Cache-ul lentilelor de strategie se scrie in data/; in teste merge intr-un director temporar."""
    import strategies
    monkeypatch.setattr(strategies, "STRATEGY_CACHE_FILE", str(tmp_path / "strategy_cache.json"))
    monkeypatch.setattr(strategies, "STRATEGY_STATUS_FILE", str(tmp_path / "strategy_status.json"))
    monkeypatch.setattr(strategies, "fetch_rf", lambda: None)
    import signals
    # fara retea si fara data/users.json in teste
    monkeypatch.setattr(signals, "fetch_news", lambda *a, **kw: [])
    monkeypatch.setattr(signals, "market_context", lambda: {"vix": None, "spx_vs_sma200": None})
    monkeypatch.setattr(signals, "ua_email", lambda: None)
    monkeypatch.setattr(signals, "SEC_TICKERS_FILE", str(tmp_path / "sec_tickers.json"))
    monkeypatch.setattr(strategies, "PROFILE_FILE", str(tmp_path / "strategy_profile.json"))


@pytest.fixture(autouse=True)
def _isolated_privacy(tmp_path, monkeypatch):
    """Setarea de confidentialitate se scrie in data/; in teste merge intr-un director temporar."""
    import privacy
    monkeypatch.setattr(privacy, "PRIVACY_FILE", str(tmp_path / "privacy.json"))


@pytest.fixture(autouse=True)
def _isolated_autorefresh(tmp_path, monkeypatch):
    import autorefresh
    monkeypatch.setattr(autorefresh, "SETTINGS_FILE", str(tmp_path / "autorefresh.json"))


@pytest.fixture(autouse=True)
def _isolated_users(tmp_path, monkeypatch):
    """Conturile se scriu in data/users.json; in teste merg intr-un director temporar, fara blocari ramase."""
    import auth
    import users
    monkeypatch.setattr(users, "DATA_ROOT", str(tmp_path))
    monkeypatch.setattr(users, "USERS_FILE", str(tmp_path / "users.json"))
    monkeypatch.setattr(users, "SECRET_FILE", str(tmp_path / "auth_secret"))
    monkeypatch.setattr(auth, "_fails", {})
    monkeypatch.setattr(auth, "_ip_fails", {})
    monkeypatch.setattr(auth, "_acct_fails", {})
    monkeypatch.setattr(auth, "_blocked", {})
    monkeypatch.setattr(auth, "_FAIL_DELAY", 0)


@pytest.fixture(autouse=True)
def _isolated_presence(tmp_path, monkeypatch):
    """Registrul de prezenta se scrie in data/; in teste merge intr-un director temporar, fara limitari ramase."""
    import presence
    monkeypatch.setattr(presence, "PRESENCE_FILE", str(tmp_path / "presence.json"))
    monkeypatch.setattr(presence, "_written", {})


@pytest.fixture(autouse=True)
def _isolated_session_policy(tmp_path, monkeypatch):
    """Limitele si activitatea sesiunilor se scriu in data/; in teste merg intr-un director temporar."""
    import session_policy
    monkeypatch.setattr(session_policy, "POLICY_FILE", str(tmp_path / "session_policy.json"))
    monkeypatch.setattr(session_policy, "ACTIVITY_FILE", str(tmp_path / "session_activity.json"))
    monkeypatch.setattr(session_policy, "_written", {})
    monkeypatch.setattr(session_policy, "_cache", {"key": None, "val": None})


@pytest.fixture(autouse=True)
def _isolated_known_devices(tmp_path, monkeypatch):
    """Dispozitivele cunoscute se scriu in data/; in teste merg intr-un director temporar, fara e-mailuri."""
    import known_devices
    monkeypatch.setattr(known_devices, "DEVICES_FILE", str(tmp_path / "known_devices.json"))
    monkeypatch.setattr(known_devices, "_alerts", {})


@pytest.fixture(autouse=True)
def _isolated_fx(tmp_path, monkeypatch):
    """Ultimele cursuri bune se scriu in data/; in teste merg intr-un director temporar, cu stare goala."""
    import t212_api
    monkeypatch.setattr(t212_api, "FX_LAST_GOOD_FILE", str(tmp_path / "fx_last_good.json"))
    monkeypatch.setattr(t212_api, "_fx_last_good", {})
    monkeypatch.setattr(t212_api, "_fx_saved", {})
    monkeypatch.setattr(t212_api, "_fx_state", {"loaded": False, "failures": 0})


@pytest.fixture(autouse=True)
def _isolated_twofa(tmp_path, monkeypatch):
    """Politica 2FA se scrie in data/; in teste merge intr-un director temporar."""
    import twofa
    monkeypatch.setattr(twofa, "POLICY_FILE", str(tmp_path / "twofa_policy.json"))


class _NoRealSMTP:
    def __init__(self, *a, **k):
        raise AssertionError("tests must not open a real SMTP connection")


@pytest.fixture(autouse=True)
def _isolated_notify(tmp_path, monkeypatch):
    """notify citeste data/mail.json (SMTP real) si scrie data/notify_state.json: in teste totul merge intr-un
    director temporar, fara setari SMTP, iar o conexiune SMTP reala pica testul in loc sa trimita email."""
    import notify
    monkeypatch.setattr(notify, "MAIL_FILE", str(tmp_path / "mail.json"))
    monkeypatch.setattr(notify, "STATE_FILE", str(tmp_path / "notify_state.json"))
    monkeypatch.setattr(notify, "USERS_FILE", str(tmp_path / "users.json"))
    monkeypatch.setattr(notify.smtplib, "SMTP", _NoRealSMTP)
    monkeypatch.setattr(notify.smtplib, "SMTP_SSL", _NoRealSMTP)


_DATA_DIR = os.path.realpath(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"))


def _in_data(path):
    try:
        p = os.path.realpath(os.fspath(path))
    except TypeError:
        return False
    return p == _DATA_DIR or p.startswith(_DATA_DIR + os.sep)


@pytest.fixture(autouse=True)
def _no_writes_to_data(monkeypatch):
    """Un test care ar scrie in data/ (datele reale ale utilizatorilor) pica, in loc sa le modifice."""
    import builtins
    import tempfile
    real_open, real_replace, real_mkstemp = builtins.open, os.replace, tempfile.mkstemp

    def guarded_open(file, mode="r", *a, **k):
        if any(c in mode for c in "wax+") and _in_data(file):
            raise AssertionError("test wrote to data/: %s" % file)
        return real_open(file, mode, *a, **k)

    def guarded_replace(src, dst, *a, **k):
        if _in_data(dst):
            raise AssertionError("test wrote to data/: %s" % dst)
        return real_replace(src, dst, *a, **k)

    def guarded_mkstemp(*a, **k):
        if _in_data(k.get("dir") or (a[2] if len(a) > 2 else "") or ""):
            raise AssertionError("test wrote to data/: %s" % k.get("dir"))
        return real_mkstemp(*a, **k)

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(os, "replace", guarded_replace)
    monkeypatch.setattr(tempfile, "mkstemp", guarded_mkstemp)


@pytest.fixture(autouse=True)
def _isolated_backup_request(tmp_path, monkeypatch):
    import backup_ui
    monkeypatch.setattr(backup_ui, "REQUEST_FILE", str(tmp_path / "backup_request.json"))


@pytest.fixture(autouse=True)
def _isolated_symbol_resolver(tmp_path, monkeypatch):
    import symbol_resolver
    monkeypatch.setattr(symbol_resolver, "AUTO_MAP_FILE", str(tmp_path / "yahoo_auto_map.json"))
    monkeypatch.setattr(symbol_resolver, "_cache", {"mtime": None, "data": {}})


@pytest.fixture(autouse=True)
def _isolated_weekly_report(tmp_path, monkeypatch):
    import weekly_report
    monkeypatch.setattr(weekly_report, "PREFS_FILE", str(tmp_path / "weekly_report.json"))
    monkeypatch.setattr(weekly_report, "STATE_FILE", str(tmp_path / "weekly_report_state.json"))


@pytest.fixture(autouse=True)
def _isolated_logstore(tmp_path, monkeypatch):
    """Logul pe disc si setarile lui se scriu in data/; in teste merg intr-un director temporar."""
    import logstore
    monkeypatch.setattr(logstore, "LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setattr(logstore, "SETTINGS_FILE", str(tmp_path / "log_settings.json"))
    monkeypatch.setattr(logstore, "_fh", {"day": None, "f": None})
    monkeypatch.setattr(logstore, "_state", {"last_check": 0.0})


@pytest.fixture(autouse=True)
def _isolated_tsauth(tmp_path, monkeypatch):
    """Secretul Tailscale se scrie in data/; in teste merge intr-un director temporar."""
    import tsauth
    monkeypatch.setattr(tsauth, "SECRET_FILE", str(tmp_path / "ts_secret"))
    monkeypatch.setattr(tsauth, "_cache", {"secret": None, "checked": 0.0})


@pytest.fixture(autouse=True)
def _isolated_pace_target(tmp_path, monkeypatch):
    """Starea alertei de ritm lunar se scrie in data/users/<nume>/; in teste merge intr-un director temporar."""
    import pace_target
    monkeypatch.setattr(pace_target, "STATE_FILE", str(tmp_path / "pace_alert_state.json"))


@pytest.fixture(autouse=True)
def _isolated_logos(tmp_path, monkeypatch):
    """Logo-urile se pastreaza in data/logos/; in teste merg intr-un director temporar, fara descarcari."""
    import logos
    monkeypatch.setattr(logos, "LOGO_DIR", str(tmp_path / "logos"))
    monkeypatch.setattr(logos, "INDEX_FILE", str(tmp_path / "logos" / "index.json"))
    monkeypatch.setattr(logos, "_index_cache", {"mtime": None, "data": {}})
    monkeypatch.setattr(logos, "prefetch", lambda tickers: [])


@pytest.fixture(autouse=True)
def _isolated_pension(tmp_path, monkeypatch):
    """Setarile de pensie se scriu in data/users/<nume>/; in teste merg intr-un director temporar."""
    import pension
    monkeypatch.setattr(pension, "PENSION_FILE", str(tmp_path / "pension.json"))


@pytest.fixture(autouse=True)
def _isolated_eu_sentiment(tmp_path, monkeypatch):
    """Fear & Greed European se scrie in data/; in teste merge intr-un director temporar."""
    import eu_sentiment
    monkeypatch.setattr(eu_sentiment, "EU_FG_FILE", str(tmp_path / "eu_fear_greed.json"))


@pytest.fixture(autouse=True)
def _isolated_sentiment_alerts(tmp_path, monkeypatch):
    """Starea emailurilor Fear & Greed se scrie in data/; in teste merge intr-un director temporar."""
    import sentiment_alerts
    monkeypatch.setattr(sentiment_alerts, "STATE_FILE", str(tmp_path / "sentiment_alert_state.json"))
