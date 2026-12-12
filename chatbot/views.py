import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST

from . import engine
from .models import ChatMessage


@require_POST
def chat_api(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    message = str(payload.get("message", ""))
    # Was the bot waiting for a national ID number? If so, don't log it.
    awaiting_id = request.session.get(engine.STATE_KEY, {}).get("step") == "national_id"
    data = engine.respond(request.session, message)

    if not request.session.session_key:
        request.session.save()

    logged = "[redacted ID number]" if awaiting_id else message[:500]
    ChatMessage.objects.create(
        session_key=request.session.session_key,
        user_message=logged,
        bot_reply=data["reply"][:2000],
    )
    return JsonResponse(data)
