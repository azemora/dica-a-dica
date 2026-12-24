from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("healthz", views.healthz, name="healthz"),
    path("sw.js", views.service_worker, name="service-worker"),
    path("api/categories/", views.categories, name="categories"),
    path("api/games/", views.new_game, name="new-game"),
    path("api/games/<uuid:session_id>/", views.game_detail, name="game-detail"),
    path("api/games/<uuid:session_id>/clue/", views.reveal_clue, name="reveal-clue"),
    path("api/games/<uuid:session_id>/guess/", views.guess, name="guess"),
    path("api/games/<uuid:session_id>/give-up/", views.give_up, name="give-up"),
]
