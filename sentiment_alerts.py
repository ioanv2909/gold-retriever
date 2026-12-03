"""Emailul "piata a intrat in frica / frica extrema" (Fear & Greed SUA si Europa), fara UI.

Ruleaza din schedulerul fiecarui utilizator (background.py), cel mult o data la CHECK_INTERVAL. Trimite un email
la intrarea intr-un nivel (frica sub 45, frica extrema sub 25) pentru o piata, o singura data pe episod si nivel:
starea (ultimul nivel anuntat si inceputul episodului) se tine per utilizator in STATE_FILE. Iesirea din frica nu
trimite nimic, doar sterge starea, ca urmatorul episod sa fie anuntat din nou.
Evenimentul de notificare "sentiment" (Setari > Notificari) il poate opri adminul pentru toti; fiecare utilizator
il poate opri pentru sine din pagina de istoric Fear & Greed (preferinta fg_alert_email, pornit implicit)."""
import re

from core import load_json_file, save_json_file
from i18n import t
from userctx import UPath

STATE_FILE = UPath("sentiment_alert_state.json")
CHECK_INTERVAL = 3600
PREF = "fg_alert_email"
_RANK = {None: 0, "fear": 1, "extreme": 2}


def email_enabled():
    from lang_prefs import load_pref
    return load_pref(PREF) is not False


def set_email_enabled(on):
    from lang_prefs import save_pref
    save_pref(PREF, bool(on))


def to_send(alerts, state):
    """Ce anunturi merita email, dupa starea salvata. Un episod = perioada de la intrarea sub 45 (frica extrema e un
    nivel mai grav al aceluiasi episod). Email la un episod nou sau la un nivel mai grav in acelasi episod.
    alerts: [(region, nivel, text, episod)]; piata care nu mai e in frica isi pierde starea.
    Intoarce (de_trimis, stare_noua)."""
    new_state, out = {}, []
    for region, level, text, cur in alerts:
        episode = str(cur.get("fear_start") or cur["start"])
        old = state.get(region) or {}
        old_level = old.get("level") if old.get("episode") == episode else None
        if _RANK[level] > _RANK[old_level]:
            out.append((region, level, text, cur))
            new_state[region] = {"episode": episode, "level": level}
        else:
            new_state[region] = {"episode": episode, "level": old_level}
    return out, new_state


def _plain(text):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


def check_and_notify(user, alerts=None):
    """Verifica piata si trimite emailurile noi utilizatorului. Intoarce cate s-au trimis."""
    import notify
    import users
    from events import _user_lang
    if not email_enabled():
        return 0
    email = users.email(user) if user else None
    if not email:
        return 0
    lang = _user_lang()
    if alerts is None:
        import market_sentiment
        alerts = market_sentiment.market_alerts(lang_now=lang)
    state = load_json_file(STATE_FILE, {}) or {}
    send, new_state = to_send(alerts, state)
    sent = 0
    for region, level, text, cur in send:
        subject = t(f"fg_alert.mail_subject_{level}_{region}", _lang=lang)
        body = _plain(text) + "\n\n" + t("fg_alert.mail_footer", _lang=lang)
        if notify.notify("sentiment", subject, body, to=[email], sync=True, min_hours=0,
                         key=f"sentiment:{user}:{region}:{level}:{cur['start']}"):
            sent += 1
        elif state.get(region):
            new_state[region] = state[region]   # netrimis: incercam din nou la urmatoarea verificare
        else:
            new_state.pop(region, None)
    if new_state != state:
        save_json_file(STATE_FILE, new_state)
    return sent
