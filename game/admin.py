from django.contrib import admin

from .models import Card, Category, Clue, GameSession, Guess


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "emoji", "slug"]
    prepopulated_fields = {"slug": ["name"]}


class ClueInline(admin.TabularInline):
    model = Clue
    extra = 3
    ordering = ["order"]


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ["answer", "category", "is_active", "created_at"]
    list_filter = ["category", "is_active"]
    search_fields = ["answer"]
    inlines = [ClueInline]


class GuessInline(admin.TabularInline):
    model = Guess
    extra = 0
    readonly_fields = ["text", "correct", "created_at"]


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = ["id", "card", "status", "revealed", "wrong_guesses", "score", "started_at"]
    list_filter = ["status", "card__category"]
    readonly_fields = ["card", "revealed", "wrong_guesses", "status", "score", "started_at", "finished_at"]
    inlines = [GuessInline]
