# Dica a Dica — instruções para agentes

Leia e siga **regras.md** antes de qualquer commit. Em resumo:
- Nunca commite `.env`/`.env.*` (exceto `.env.example`), chaves, tokens ou `DATABASE_URL` real.
- Hook obrigatório: `git config core.hooksPath .githooks`. Nunca use `--no-verify`.
- Projeto pessoal: push só para github.com/azemora, nunca com conta de empresa.
- MVP precisa continuar 100% grátis (Render free + Neon free + PWA).

Comandos: `docker compose up -d`, `.venv/bin/python manage.py test`, `.venv/bin/python manage.py runserver`.
Lógica de jogo em `game/engine.py` (com testes em `game/tests/`); views só persistem e serializam.
Para tarefas rotineiras (subir o ambiente, rodar testes, smoke test), use o subagente `dica-runner`.
