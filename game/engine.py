"""Motor do jogo "Dica a Dica" — Python puro, sem dependência do Django.

Regras de uma rodada:
- Uma carta tem uma resposta (com apelidos aceitos) e uma lista ordenada de dicas.
- A primeira dica é revelada ao começar. O jogador pode pedir mais dicas ou chutar.
- Acertar vale mais pontos quanto menos dicas foram reveladas.
- Errar custa pontos; esgotar as tentativas encerra a rodada sem pontos.

Para criar variações (modo difícil, modo festa etc.), basta instanciar outro `Rules`.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher

PLAYING = "playing"
WON = "won"
LOST = "lost"
GAVE_UP = "gave_up"
FINISHED = {WON, LOST, GAVE_UP}

_ARTICLES = {"o", "a", "os", "as", "um", "uma", "the", "el", "la"}


class GameError(Exception):
    """Ação inválida para o estado atual da rodada."""


@dataclass(frozen=True)
class Rules:
    points_per_hidden_clue: int = 10  # pontos por dica que NÃO precisou ser revelada
    min_points: int = 10  # acertar na última dica ainda vale isto
    wrong_guess_penalty: int = 5
    max_wrong_guesses: int = 3
    fuzzy_threshold: float = 0.85  # tolerância a erros de digitação (0..1)
    fuzzy_min_length: int = 5  # respostas curtas exigem acerto exato

    def score(self, total_clues: int, revealed: int, wrong_guesses: int) -> int:
        hidden = max(total_clues - revealed, 0)
        base = self.min_points + hidden * self.points_per_hidden_clue
        return max(base - wrong_guesses * self.wrong_guess_penalty, self.min_points)


DEFAULT_RULES = Rules()


def normalize(text: str) -> str:
    """Minúsculas, sem acentos, sem pontuação e sem artigos iniciais."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9 ]+", " ", text.lower())
    words = text.split()
    while words and words[0] in _ARTICLES:
        words.pop(0)
    return " ".join(words)


def is_correct(guess: str, answers: list[str], rules: Rules = DEFAULT_RULES) -> bool:
    g = normalize(guess)
    if not g:
        return False
    for answer in answers:
        a = normalize(answer)
        if not a:
            continue
        if g == a:
            return True
        if len(a) >= rules.fuzzy_min_length and SequenceMatcher(None, g, a).ratio() >= rules.fuzzy_threshold:
            return True
    return False


@dataclass
class Round:
    """Estado de uma rodada. O banco persiste estes campos; a lógica fica aqui."""

    answers: list[str]
    clues: list[str]
    revealed: int = 1
    wrong_guesses: int = 0
    status: str = PLAYING
    score: int = 0
    rules: Rules = field(default=DEFAULT_RULES)

    def __post_init__(self):
        if not self.answers or not self.clues:
            raise ValueError("Uma carta precisa de ao menos uma resposta e uma dica.")
        self.revealed = min(max(self.revealed, 1), len(self.clues))

    @property
    def total_clues(self) -> int:
        return len(self.clues)

    @property
    def finished(self) -> bool:
        return self.status in FINISHED

    @property
    def visible_clues(self) -> list[str]:
        return self.clues[: self.revealed]

    @property
    def potential_score(self) -> int:
        return self.rules.score(self.total_clues, self.revealed, self.wrong_guesses)

    def _ensure_playing(self):
        if self.finished:
            raise GameError("A rodada já terminou.")

    def reveal_next(self) -> str:
        self._ensure_playing()
        if self.revealed >= self.total_clues:
            raise GameError("Não há mais dicas.")
        self.revealed += 1
        return self.clues[self.revealed - 1]

    def guess(self, text: str) -> bool:
        self._ensure_playing()
        if is_correct(text, self.answers, self.rules):
            self.score = self.potential_score
            self.status = WON
            return True
        self.wrong_guesses += 1
        if self.wrong_guesses >= self.rules.max_wrong_guesses:
            self.status = LOST
        return False

    def give_up(self):
        self._ensure_playing()
        self.status = GAVE_UP
