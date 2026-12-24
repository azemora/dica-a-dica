import uuid

from django.db import models

from . import engine


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=60, unique=True)
    emoji = models.CharField(max_length=8, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "categoria"

    def __str__(self):
        return self.name


class Card(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="cards")
    answer = models.CharField("resposta", max_length=120)
    aliases = models.JSONField("respostas aceitas", default=list, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category", "answer"]
        constraints = [models.UniqueConstraint(fields=["category", "answer"], name="unique_card_per_category")]
        verbose_name = "carta"

    def __str__(self):
        return f"{self.answer} ({self.category})"

    @property
    def accepted_answers(self):
        return [self.answer, *self.aliases]


class Clue(models.Model):
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="clues")
    order = models.PositiveSmallIntegerField()
    text = models.CharField("dica", max_length=255)

    class Meta:
        ordering = ["card", "order"]
        constraints = [models.UniqueConstraint(fields=["card", "order"], name="unique_clue_order")]
        verbose_name = "dica"

    def __str__(self):
        return f"{self.order}. {self.text}"


class GameSession(models.Model):
    STATUS_CHOICES = [
        (engine.PLAYING, "Jogando"),
        (engine.WON, "Acertou"),
        (engine.LOST, "Errou"),
        (engine.GAVE_UP, "Desistiu"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="sessions")
    revealed = models.PositiveSmallIntegerField(default=1)
    wrong_guesses = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=engine.PLAYING)
    score = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]
        verbose_name = "partida"

    def to_round(self) -> engine.Round:
        return engine.Round(
            answers=self.card.accepted_answers,
            clues=list(self.card.clues.values_list("text", flat=True)),
            revealed=self.revealed,
            wrong_guesses=self.wrong_guesses,
            status=self.status,
            score=self.score,
        )

    def apply_round(self, rnd: engine.Round):
        from django.utils import timezone

        self.revealed = rnd.revealed
        self.wrong_guesses = rnd.wrong_guesses
        self.status = rnd.status
        self.score = rnd.score
        if rnd.finished and not self.finished_at:
            self.finished_at = timezone.now()


class Guess(models.Model):
    session = models.ForeignKey(GameSession, on_delete=models.CASCADE, related_name="guesses")
    text = models.CharField(max_length=120)
    correct = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "palpite"
