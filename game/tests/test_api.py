import json

from django.core.management import call_command
from django.test import TestCase

from game.models import Card, GameSession


class ApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_cards", verbosity=0)

    def post(self, url, data=None):
        return self.client.post(url, json.dumps(data or {}), content_type="application/json")

    def new_game(self, category="pessoa"):
        res = self.post("/api/games/", {"category": category})
        self.assertEqual(res.status_code, 201)
        return res.json()

    def test_seed_is_idempotent(self):
        before = Card.objects.count()
        call_command("seed_cards", verbosity=0)
        self.assertEqual(Card.objects.count(), before)
        self.assertGreaterEqual(before, 10)

    def test_healthz_and_index(self):
        self.assertEqual(self.client.get("/healthz").content, b"ok")
        self.assertContains(self.client.get("/"), "Dica")
        self.assertEqual(self.client.get("/sw.js")["Content-Type"], "application/javascript")

    def test_categories(self):
        names = [c["name"] for c in self.client.get("/api/categories/").json()["categories"]]
        self.assertIn("Pessoa", names)

    def test_new_game_hides_answer(self):
        game = self.new_game()
        self.assertEqual(len(game["clues"]), 1)
        self.assertIsNone(game["answer"])
        self.assertEqual(game["status"], "playing")

    def test_reveal_and_win(self):
        game = self.new_game()
        game = self.post(f"/api/games/{game['id']}/clue/").json()
        self.assertEqual(game["revealed"], 2)
        answer = GameSession.objects.get(id=game["id"]).card.answer
        res = self.post(f"/api/games/{game['id']}/guess/", {"answer": answer.upper()}).json()
        self.assertTrue(res["correct"])
        self.assertEqual(res["status"], "won")
        self.assertEqual(res["answer"], answer)
        self.assertGreater(res["score"], 0)
        # Rodada encerrada não aceita mais ações
        self.assertEqual(self.post(f"/api/games/{game['id']}/clue/").status_code, 409)

    def test_wrong_guesses_lose(self):
        game = self.new_game()
        for _ in range(3):
            res = self.post(f"/api/games/{game['id']}/guess/", {"answer": "zzz não é"}).json()
        self.assertEqual(res["status"], "lost")
        self.assertIsNotNone(res["answer"])

    def test_give_up(self):
        game = self.new_game()
        res = self.post(f"/api/games/{game['id']}/give-up/").json()
        self.assertEqual(res["status"], "gave_up")

    def test_exclude_avoids_repeats_when_possible(self):
        ids = list(Card.objects.filter(category__slug="pessoa").values_list("id", flat=True))
        res = self.post("/api/games/", {"category": "pessoa", "exclude": ids[1:]}).json()
        self.assertEqual(res["card_id"], ids[0])

    def test_validation(self):
        game = self.new_game()
        self.assertEqual(self.post(f"/api/games/{game['id']}/guess/", {"answer": "  "}).status_code, 400)
        bad = self.client.post("/api/games/", "{nope", content_type="application/json")
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(self.client.get("/api/games/00000000-0000-0000-0000-000000000000/").status_code, 404)
        self.assertEqual(self.post("/api/games/", {"category": "inexistente"}).status_code, 404)
