"""Emailul "piata a intrat in frica / frica extrema" (Fear & Greed SUA si Europa), fara UI.

Ruleaza din schedulerul fiecarui utilizator (background.py), cel mult o data la CHECK_INTERVAL. Trimite un email
la intrarea intr-un nivel (frica sub 45, frica extrema sub 25) pentru o piata, o singura data pe episod si nivel:
starea (ultimul nivel anuntat si inceputul episodului) se tine per utilizator in STATE_FILE. Trimite si iesirile,
tot o data pe episod: din frica extrema inapoi in frica ("extreme_exit") si din frica peste 45 ("exit"); dupa
iesirea din frica starea se sterge, ca urmatorul episod sa fie anuntat din nou.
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


def to_send(alerts, state, exits=None):
    """Ce anunturi merita email, dupa starea salvata. Un episod = perioada de la intrarea sub 45 (frica extrema e un
    nivel mai grav al aceluiasi episod). Email la un episod nou, la un nivel mai grav in acelasi episod, la prima
    revenire din frica extrema in frica ("extreme_exit") si la iesirea din frica ("exit", doar daca intrarea a fost
    anuntata). alerts: [(region, nivel, text, episod)]; exits: [(region, text, episod)] = pietele iesite din frica
    (market_sentiment.market_exits). Cu exits=None, piata care lipseste din alerts isi pierde starea fara email;
    cu exits dat, o piata care lipseste din ambele (date lipsa) isi pastreaza starea.
    Intoarce (de_trimis, stare_noua); in de_trimis nivelul poate fi si "extreme_exit" sau "exit"."""
    new_state, out = {}, []
    for region, level, text, cur in alerts:
        episode = str(cur.get("fear_start") or cur["start"])
        old = state.get(region) or {}
        same = old.get("episode") == episode
        old_level = old.get("level") if same else None
        if _RANK[level] > _RANK[old_level]:
            out.append((region, level, text, cur))
            new_state[region] = {"episode": episode, "level": level}
        elif old_level == "extreme" and level == "fear" and not old.get("extreme_exit"):
            out.append((region, "extreme_exit", text, cur))
            new_state[region] = {"episode": episode, "level": old_level, "extreme_exit": True}
        else:
            new_state[region] = dict(old)
    if exits is not None:
        gone = set()
        for region, text, ext in exits:
            gone.add(region)
            if region not in new_state and (state.get(region) or {}).get("level"):
                out.append((region, "exit", text, ext))
        for region, old in state.items():
            if region not in new_state and region not in gone:
                new_state[region] = old   # fara date acum: nu stim daca a iesit, pastram starea
    return out, new_state


def _plain(text):
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


def check_and_notify(user, alerts=None, exits=None):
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
        exits = market_sentiment.market_exits(lang_now=lang)
    state = load_json_file(STATE_FILE, {}) or {}
    send, new_state = to_send(alerts, state, exits)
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
