"""API JSON do jogo + página da PWA.

A API não usa cookies nem login: a partida é identificada por um UUID impossível de adivinhar.
Por isso dispensa CSRF, e o mesmo backend serve a web e futuros apps nativos (Android/iOS).
A resposta da carta só é exposta depois que a rodada termina.
"""
import json
import random

from django.db import transaction
from django.db.models import Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from . import engine
from .models import Card, Category, GameSession, Guess

MAX_GUESS_LENGTH = 120


def _error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def _body(request):
    try:
        return json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _serialize(session: GameSession, rnd: engine.Round, **extra):
    data = {
        "id": str(session.id),
        "category": {"name": session.card.category.name, "emoji": session.card.category.emoji},
        "status": rnd.status,
        "clues": rnd.visible_clues,
        "revealed": rnd.revealed,
        "total_clues": rnd.total_clues,
        "wrong_guesses": rnd.wrong_guesses,
        "max_wrong_guesses": rnd.rules.max_wrong_guesses,
        "potential_score": rnd.potential_score,
        "score": rnd.score,
        "answer": session.card.answer if rnd.finished else None,
    }
    data.update(extra)
    return data


def index(request):
    return render(request, "game/index.html")


@require_GET
def healthz(request):
    return HttpResponse("ok", content_type="text/plain")


@require_GET
def service_worker(request):
    # Servido na raiz para que o escopo do service worker cubra o site inteiro.
    response = render(request, "game/sw.js", content_type="application/javascript")
    response["Cache-Control"] = "no-cache"
    return response


@require_GET
def categories(request):
    qs = Category.objects.annotate(n=Count("cards", distinct=True)).filter(n__gt=0)
    return JsonResponse({"categories": [{"slug": c.slug, "name": c.name, "emoji": c.emoji} for c in qs]})


@csrf_exempt
@require_POST
@never_cache
def new_game(request):
    body = _body(request)
    if body is None:
        return _error("JSON inválido.")
    cards = Card.objects.filter(is_active=True).annotate(n=Count("clues")).filter(n__gt=0)
    if body.get("category"):
        cards = cards.filter(category__slug=body["category"])
    exclude = [i for i in body.get("exclude", []) if isinstance(i, int)][:500]
    ids = list(cards.values_list("id", flat=True))
    fresh = [i for i in ids if i not in set(exclude)]
    if not ids:
        return _error("Nenhuma carta disponível.", status=404)
    card = Card.objects.select_related("category").get(id=random.choice(fresh or ids))
    session = GameSession.objects.create(card=card)
    return JsonResponse(_serialize(session, session.to_round(), card_id=card.id), status=201)


def _load(session_id):
    return get_object_or_404(GameSession.objects.select_related("card__category"), id=session_id)


@require_GET
@never_cache
def game_detail(request, session_id):
    session = _load(session_id)
    return JsonResponse(_serialize(session, session.to_round()))


def _act(session_id, action):
    with transaction.atomic():
        session = get_object_or_404(
            GameSession.objects.select_for_update().select_related("card__category"), id=session_id
        )
        rnd = session.to_round()
        try:
            extra = action(session, rnd) or {}
        except engine.GameError as exc:
            return _error(str(exc), status=409)
        session.apply_round(rnd)
        session.save()
    return JsonResponse(_serialize(session, rnd, **extra))


@csrf_exempt
@require_POST
def reveal_clue(request, session_id):
    return _act(session_id, lambda s, rnd: {"new_clue": rnd.reveal_next()})


@csrf_exempt
@require_POST
def guess(request, session_id):
    body = _body(request)
    if body is None:
        return _error("JSON inválido.")
    text = str(body.get("answer", "")).strip()[:MAX_GUESS_LENGTH]
    if not text:
        return _error("Digite um palpite.")

    def action(session, rnd):
        correct = rnd.guess(text)
        Guess.objects.create(session=session, text=text, correct=correct)
        return {"correct": correct}

    return _act(session_id, action)


@csrf_exempt
@require_POST
def give_up(request, session_id):
    return _act(session_id, lambda s, rnd: rnd.give_up())
