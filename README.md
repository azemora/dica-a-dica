# Dica a Dica

Jogo de adivinhação por dicas: aparece uma dica por vez e você tenta descobrir a **pessoa, lugar, coisa ou animal**. Quanto menos dicas usar, mais pontos ganha.

- **Backend:** Python 3.12 + Django 5.2 LTS + PostgreSQL
- **Web + Android + iOS:** PWA instalável (no celular: *Adicionar à tela inicial*)
- **Deploy grátis:** Render (web) + Neon (Postgres)

> ⚠️ Antes de contribuir, leia **[regras.md](regras.md)**. Segredos (`.env` etc.) nunca entram no git.

## Rodando localmente

```bash
git config core.hooksPath .githooks        # ativa o bloqueio de segredos
cp .env.example .env                       # e gere uma DJANGO_SECRET_KEY
docker compose up -d                       # Postgres local na porta 5437
uv venv --python 3.12 .venv && uv pip install --python .venv -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_cards
.venv/bin/python manage.py createsuperuser # opcional, para usar o /admin
.venv/bin/python manage.py runserver
```

Abra http://localhost:8000. Para os testes: `.venv/bin/python manage.py test`.

## Arquitetura

```
config/          settings (tudo via variável de ambiente), urls, wsgi
game/
  engine.py      framework do jogo: regras, pontuação e validação de resposta (Python puro)
  models.py      Category, Card, Clue, GameSession, Guess
  views.py       API JSON + página da PWA
  data/cards.json  cartas iniciais (seed idempotente)
templates/game/  index.html e sw.js (service worker)
static/game/     app.js, style.css, manifest e ícones
```

### O framework (`game/engine.py`)

- `Rules`: pontos por dica não usada, pontuação mínima, penalidade por erro, máximo de tentativas e tolerância a erro de digitação. Para criar um modo novo, basta instanciar outro `Rules`.
- `Round`: estado da rodada (`reveal_next()`, `guess()`, `give_up()`).
- `is_correct()`: ignora maiúsculas, acentos, pontuação e artigos, aceita apelidos (`aliases`) e pequenos erros de digitação.

Pontuação padrão: `10 + 10 × dicas ainda escondidas − 5 × erros` (mínimo 10). Três erros encerram a rodada.

### API

| Método | Rota | O que faz |
|---|---|---|
| GET | `/api/categories/` | lista categorias |
| POST | `/api/games/` `{category?, exclude?: [card_id]}` | nova partida, com a 1ª dica |
| GET | `/api/games/<id>/` | estado da partida |
| POST | `/api/games/<id>/clue/` | revela a próxima dica |
| POST | `/api/games/<id>/guess/` `{answer}` | faz um palpite |
| POST | `/api/games/<id>/give-up/` | desiste |
| GET | `/healthz` | health check |

A resposta (`answer`) só vem preenchida quando a partida termina.

## Deploy grátis (Render + Neon)

1. **Neon** (https://neon.tech): crie um projeto free e copie a *connection string* (`postgresql://...?sslmode=require`).
2. **Render** (https://render.com): *New → Blueprint* → selecione este repositório. O `render.yaml` cria o serviço free.
3. No painel do Render, preencha `DATABASE_URL` com a string do Neon. A `DJANGO_SECRET_KEY` é gerada automaticamente.
4. Todo push na `main` gera deploy. Migrações e cartas rodam no start.

Observação: o seed sobrescreve as dicas das cartas que estão em `cards.json`. Cartas criadas só pelo admin não são tocadas.

## Próximos passos sugeridos

- Contas e ranking global
- Modo multiplayer (salas)
- Empacotar para as lojas com Capacitor (o `app.js` já aceita `window.DICA_API_BASE`)
