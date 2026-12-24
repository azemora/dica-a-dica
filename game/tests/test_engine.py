from django.test import SimpleTestCase

from game import engine


def make_round(**kw):
    return engine.Round(answers=["Santos Dumont", "Alberto Santos-Dumont"], clues=["a", "b", "c", "d"], **kw)


class NormalizeTests(SimpleTestCase):
    def test_removes_accents_case_punctuation_and_articles(self):
        self.assertEqual(engine.normalize("  A Torre-Eiffel! "), "torre eiffel")
        self.assertEqual(engine.normalize("Relógio"), "relogio")


class MatchTests(SimpleTestCase):
    def test_exact_alias_and_typo(self):
        answers = ["Santos Dumont", "Alberto Santos-Dumont"]
        self.assertTrue(engine.is_correct("santos dumont", answers))
        self.assertTrue(engine.is_correct("alberto santos dumont", answers))
        self.assertTrue(engine.is_correct("santos dumon", answers))  # erro de digitação
        self.assertFalse(engine.is_correct("einstein", answers))
        self.assertFalse(engine.is_correct("", answers))

    def test_short_answers_require_exact_match(self):
        self.assertTrue(engine.is_correct("bike", ["Bike"]))
        self.assertFalse(engine.is_correct("bika", ["Bike"]))


class RoundTests(SimpleTestCase):
    def test_starts_with_one_clue(self):
        rnd = make_round()
        self.assertEqual(rnd.visible_clues, ["a"])

    def test_fewer_clues_score_more(self):
        early, late = make_round(), make_round()
        late.reveal_next()
        late.reveal_next()
        early.guess("santos dumont")
        late.guess("santos dumont")
        self.assertEqual(early.status, engine.WON)
        self.assertGreater(early.score, late.score)
        self.assertEqual(early.score, 40)  # 10 + 3 dicas escondidas * 10

    def test_wrong_guesses_penalize_and_end_round(self):
        rnd = make_round()
        rnd.guess("x")
        self.assertEqual(rnd.potential_score, 35)
        rnd.guess("y")
        rnd.guess("z")
        self.assertEqual(rnd.status, engine.LOST)
        self.assertEqual(rnd.score, 0)
        with self.assertRaises(engine.GameError):
            rnd.guess("santos dumont")

    def test_cannot_reveal_past_last_clue(self):
        rnd = make_round(revealed=4)
        with self.assertRaises(engine.GameError):
            rnd.reveal_next()

    def test_last_clue_still_scores_minimum(self):
        rnd = make_round(revealed=4)
        rnd.guess("santos dumont")
        self.assertEqual(rnd.score, engine.DEFAULT_RULES.min_points)

    def test_custom_rules(self):
        rules = engine.Rules(points_per_hidden_clue=1, min_points=1, max_wrong_guesses=1)
        rnd = make_round(rules=rules)
        rnd.guess("errado")
        self.assertEqual(rnd.status, engine.LOST)
