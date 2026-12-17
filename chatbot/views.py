"""Vues de l'assistant IA TaskFlow.

Sécurité :
- toutes les vues exigent une authentification ;
- chaque conversation est récupérée avec ``user=request.user`` : un
  utilisateur ne peut jamais lire ni supprimer la conversation d'un autre
  (cela renvoie un 404) ;
- le contexte de données envoyé au modèle est construit côté serveur avec
  le périmètre de permissions existant (``reports.utils.get_scope``) ;
- l'identifiant de conversation fourni par le navigateur est toujours
  revérifié côté serveur.
"""

import json

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from .models import ChatConversation, ChatMessage
from .services import (
    AIConfigError,
    AIRequestError,
    SYSTEM_PROMPT,
    ask_nemotron,
    build_context,
    is_configured,
    missing_settings,
    render_context,
)

MAX_QUESTION_LENGTH = 2000
HISTORY_LIMIT = 6  # anciens messages renvoyés au modèle


@login_required
def assistant_page(request, pk=None):
    """Page de l'assistant IA (liste + conversation active)."""
    conversations = ChatConversation.objects.filter(user=request.user)

    active = None
    messages = []
    if pk is not None:
        # Filtre sur l'utilisateur : 404 pour la conversation d'autrui
        active = get_object_or_404(conversations, pk=pk)
        messages = active.messages.all()

    return render(
        request,
        "chatbot/index.html",
        {
            "conversations": conversations,
            "active_conversation": active,
            "chat_messages": messages,
            "ai_configured": is_configured(),
            "ai_missing": missing_settings(),
        },
    )


@login_required
@require_POST
def assistant_send(request):
    """Reçoit une question, renvoie la réponse de l'assistant (JSON)."""
    question, conversation, error = _parse_request(request)
    if error:
        return error

    try:
        if conversation is None:
            return _ask_new_conversation(request.user, question)
        return _ask_existing_conversation(conversation, question)
    except AIConfigError as exc:        # transaction.atomic : la conversation/message nouvellement créé est
        # annulé, on ne laisse aucune donnée orpheline
        return JsonResponse({"error": str(exc)}, status=503)
    except AIRequestError as exc:
        return JsonResponse({"error": str(exc)}, status=502)


@login_required
@require_POST
def assistant_delete(request, pk):
    """Supprime sa propre conversation."""
    conversation = get_object_or_404(
        ChatConversation, pk=pk, user=request.user
    )
    conversation.delete()
    return JsonResponse({"success": True, "deleted": pk})


def _parse_request(request):
    """Valide la requête JSON. Retourne (question, conversation, erreur)."""
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None, None, JsonResponse(
            {"error": "Requête invalide."}, status=400
        )

    question = (payload.get("message") or "").strip()
    if not question:
        return None, None, JsonResponse(
            {"error": "Votre message est vide."}, status=400
        )
    if len(question) > MAX_QUESTION_LENGTH:
        return None, None, JsonResponse(
            {
                "error": (
                    f"Message trop long ({len(question)} caractères). "
                    f"Maximum {MAX_QUESTION_LENGTH}."
                )
            },
            status=400,
        )

    conversation = None
    conversation_id = payload.get("conversation_id")
    if conversation_id:
        conversation = get_object_or_404(
            ChatConversation, pk=conversation_id, user=request.user
        )
    return question, conversation, None


def _ask_new_conversation(user, question):
    """Crée la conversation et répond, ou annule tout en cas d'erreur IA."""
    with transaction.atomic():
        conversation = ChatConversation.objects.create(
            user=user, title=_title_from(question)
        )
        reply = _call_ai(conversation, question)
        ChatMessage.objects.create(
            conversation=conversation,
            role=ChatMessage.Role.USER,
            content=question,
        )
        ChatMessage.objects.create(
            conversation=conversation,
            role=ChatMessage.Role.ASSISTANT,
            content=reply,
        )
        conversation_id = conversation.pk
        title = conversation.title

    return JsonResponse(
        {
            "conversation_id": conversation_id,
            "title": title,
            "reply": reply,
        }
    )


def _ask_existing_conversation(conversation, question):
    """Répond dans une conversation existante (question conservée si erreur)."""
    reply = _call_ai(conversation, question)
    ChatMessage.objects.create(
        conversation=conversation,
        role=ChatMessage.Role.USER,
        content=question,
    )
    ChatMessage.objects.create(
        conversation=conversation,
        role=ChatMessage.Role.ASSISTANT,
        content=reply,
    )
    conversation.save()  # rafraîchit updated_date (tri de l'historique)

    return JsonResponse(
        {
            "conversation_id": conversation.pk,
            "title": conversation.title,
            "reply": reply,
        }
    )


def _call_ai(conversation, question):
    """Construit le contexte vérifié et interroge le modèle."""
    messages = _build_messages(conversation, question)
    return ask_nemotron(messages)


def _build_messages(conversation, question):
    """Messages envoyés au modèle : système + historique + contexte + question."""
    context_text = render_context(build_context(conversation.user))

    # Historique récent (le message courant n'est pas encore en base)
    history = list(
        conversation.messages.order_by("-created_date")[:HISTORY_LIMIT]
    )

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for old in reversed(history):
        messages.append({"role": old.role, "content": old.content})

    messages.append(
        {
            "role": "user",
            "content": (
                "CONTEXTE DE DONNÉES VÉRIFIÉ (extrait de la base PostgreSQL, "
                "limité au périmètre que j'ai le droit de voir) :\n"
                f"{context_text}\n\n"
                f"QUESTION :\n{question}"
            ),
        }
    )
    return messages


def _title_from(question):
    """Titre de conversation : début de la première question."""
    title = " ".join(question.split())
    return title[:80] + ("…" if len(title) > 80 else "")
