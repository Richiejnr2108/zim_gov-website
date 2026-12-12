"""
Rule-based conversational engine for the passport assistant.

- Scores the user's message against keyword intents in knowledge.py.
- Runs a small multi-turn flow for tracking an application
  (ask reference -> ask national ID -> look up status).
- Conversation state lives in the Django session, so no login is needed.
"""
import re

from django.urls import reverse

from passports.models import RenewalApplication

from .knowledge import FALLBACK, INTENTS, QUICK_REPLIES_MAIN

STATE_KEY = "chatbot_state"
REF_PATTERN = re.compile(r"\bZP-\d{4}-[A-Z0-9]{6}\b", re.IGNORECASE)
CANCEL_WORDS = {"cancel", "stop", "menu", "start over", "restart", "exit"}


def _normalise(text):
    text = text.lower().strip()
    text = re.sub(r"[^\w\s'-]", " ", text)
    return re.sub(r"\s+", " ", text)


def _score(message, keywords):
    """Longer phrase matches count more than single-word matches."""
    score = 0
    padded = f" {message} "
    for kw in keywords:
        if f" {kw} " in padded:
            score += len(kw.split()) * 2
    return score


def match_intent(message):
    msg = _normalise(message)
    best, best_score = None, 0
    for name, intent in INTENTS.items():
        s = _score(msg, intent["keywords"])
        if s > best_score:
            best, best_score = name, s
    return best


def _reply(text, quick_replies=None, link=None):
    data = {"reply": text, "quick_replies": quick_replies or []}
    if link:
        data["link"] = link
    return data


def _lookup(reference, national_id):
    app = (
        RenewalApplication.objects.filter(reference=reference, national_id_number=national_id)
        .select_related("collection_office")
        .first()
    )
    if not app:
        return _reply(
            "I couldn't find an application with that reference and ID number. "
            "Please check both and try again, or use the Track page.",
            ["Track my application", "How do I renew?"],
        )
    lines = [
        f"Application {app.reference}",
        f"Status: {app.get_status_display()}",
        f"Collection office: {app.collection_office}",
    ]
    if app.biometrics_appointment:
        lines.append(f"Biometrics appointment: {app.biometrics_appointment:%d %b %Y, %H:%M}")
    if app.staff_notes:
        lines.append(f"Note from the office: {app.staff_notes}")
    return _reply("\n".join(lines), QUICK_REPLIES_MAIN)


def respond(session, message):
    message = (message or "").strip()[:500]
    if not message:
        return _reply("Please type a question or pick an option below.", QUICK_REPLIES_MAIN)

    state = session.get(STATE_KEY, {})
    norm = _normalise(message)

    if norm in CANCEL_WORDS:
        session[STATE_KEY] = {}
        return _reply("No problem — what would you like to do?", QUICK_REPLIES_MAIN)

    # --- Multi-turn tracking flow ---------------------------------------
    if state.get("flow") == "track":
        if state.get("step") == "reference":
            m = REF_PATTERN.search(message)
            if not m:
                return _reply(
                    "That doesn't look like a reference number. It looks like ZP-2026-ABC123. "
                    "Please type it again, or say 'cancel'."
                )
            session[STATE_KEY] = {"flow": "track", "step": "national_id", "reference": m.group(0).upper()}
            return _reply("Thanks. Now type the national ID number you used on the application.")

        if state.get("step") == "national_id":
            national_id = message.upper().replace(" ", "")
            session[STATE_KEY] = {}
            return _lookup(state.get("reference", ""), national_id)

    # --- Start of tracking flow ------------------------------------------
    if any(w in norm for w in ("track", "status", "check my application", "where is my passport", "progress")):
        m = REF_PATTERN.search(message)
        if m:
            session[STATE_KEY] = {"flow": "track", "step": "national_id", "reference": m.group(0).upper()}
            return _reply(
                f"Got your reference {m.group(0).upper()}. To protect your privacy, "
                "please type the national ID number you used on the application."
            )
        session[STATE_KEY] = {"flow": "track", "step": "reference"}
        return _reply("Sure. What's your application reference number? It starts with ZP- (e.g. ZP-2026-ABC123).")

    # --- Shortcut to the form --------------------------------------------
    if norm in ("start my application", "apply now", "start application", "open the form"):
        return _reply(
            "Great — the form takes about 10 minutes. Have your scans and photo ready.",
            ["Documents needed", "Photo rules"],
            link={"label": "Open the application form", "url": reverse("passports:apply")},
        )

    if norm in ("passport offices",):
        intent = "offices"
    else:
        intent = match_intent(message)

    if intent:
        data = INTENTS[intent]
        link = None
        if intent == "steps":
            link = {"label": "Start my application", "url": reverse("passports:apply")}
        elif intent in ("offices", "documents"):
            link = {"label": "See full requirements", "url": reverse("passports:requirements")}
        return _reply(data["answer"], data.get("quick_replies"), link)

    return _reply(FALLBACK, QUICK_REPLIES_MAIN)
