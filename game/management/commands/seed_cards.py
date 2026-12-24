"""Carrega/atualiza as cartas de game/data/cards.json. Idempotente: pode rodar em todo deploy."""
import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from game.models import Card, Category, Clue

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "cards.json"


class Command(BaseCommand):
    help = "Carrega as cartas iniciais do jogo."

    def add_arguments(self, parser):
        parser.add_argument("--file", default=str(DATA_FILE))

    @transaction.atomic
    def handle(self, *args, **opts):
        data = json.loads(Path(opts["file"]).read_text(encoding="utf-8"))
        created = updated = 0
        for cat in data["categories"]:
            category, _ = Category.objects.update_or_create(
                slug=slugify(cat["name"]), defaults={"name": cat["name"], "emoji": cat.get("emoji", "")}
            )
            for item in cat["cards"]:
                card, was_created = Card.objects.update_or_create(
                    category=category, answer=item["answer"], defaults={"aliases": item.get("aliases", [])}
                )
                created += was_created
                updated += not was_created
                card.clues.all().delete()
                Clue.objects.bulk_create(
                    Clue(card=card, order=i, text=text) for i, text in enumerate(item["clues"], start=1)
                )
        self.stdout.write(self.style.SUCCESS(f"Cartas: {created} criadas, {updated} atualizadas."))
