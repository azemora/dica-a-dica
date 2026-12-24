# Regras do repositório

Leia antes do primeiro commit. Valem para pessoas e para agentes de IA (Claude, Copilot etc.).

## 1. Segredos nunca entram no git

**Proibido commitar:**

- `.env`, `.env.local`, `.env.production` ou qualquer `.env.*` (a única exceção é `.env.example`)
- chaves e certificados: `*.pem`, `*.key`, `*.p12`, `*.keystore`, `*.jks`
- `credentials*.json`, `service-account*.json` e a pasta `secrets/`
- `.claude/settings.local.json`
- tokens de API, senhas, `DJANGO_SECRET_KEY` de produção, `DATABASE_URL` com senha real (Neon, Render etc.)
- dumps de banco com dados de usuários

**Onde cada segredo fica:**

| Ambiente | Onde |
|---|---|
| Sua máquina | arquivo `.env` (copiado de `.env.example`, já está no `.gitignore`) |
| Produção/teste (Render) | painel do Render → *Environment* |
| CI (GitHub Actions) | *Settings → Secrets and variables → Actions* |

**Regras práticas:**

1. Em cada clone novo, ative o hook que bloqueia segredos: `git config core.hooksPath .githooks`
2. Variável nova? Adicione no `.env.example` **com valor falso** e documente o que ela é.
3. Leia no código com `os.environ` (ver `config/settings.py`). Nunca escreva um valor real como padrão no código.
4. Rode `git status` e `git diff --cached` antes de todo commit. Nada de `git add -A` sem conferir.
5. Nunca use `--no-verify` para pular o hook.
6. Nunca cole segredo em issue, PR, commit, log, print ou conversa com IA.

**Se um segredo vazar** (mesmo que o commit seja apagado logo depois):

1. **Revogue ou troque a credencial na hora** (Neon: *Reset password*; Render: gere outra `DJANGO_SECRET_KEY`; tokens: revogue no provedor). Apagar o commit não basta, porque o histórico e os forks continuam com ela.
2. Depois limpe o histórico (`git filter-repo`) e avise o dono do repositório.

## 2. Contas e identidade

- Este é um projeto **pessoal**. O repositório fica em **github.com/azemora**, e os commits usam a identidade pessoal configurada **localmente** no repo (`git config user.name` / `user.email`, sem `--global`).
- Nunca faça push com contas de empresa. Antes do push, confira `gh auth status` e `git remote -v`.

## 3. Fluxo de trabalho

- A branch `main` é o que está no ar: todo push nela gera deploy automático no Render.
- Trabalhe em branches (`feat/...`, `fix/...`) e abra PR. O CI precisa passar: testes, varredura de segredos (gitleaks) e `check --deploy`.
- Mudou um model? Rode `python manage.py makemigrations` e commite a migração junto.
- Lógica de jogo vai em `game/engine.py` (Python puro, com testes). As views só persistem e serializam.
- A resposta da carta só pode aparecer na API quando a rodada terminar.

## 4. Custo zero no MVP

O MVP precisa continuar rodando **sem custo**. Antes de adicionar serviço ou dependência paga, discuta.

| Peça | Serviço | Limite do free |
|---|---|---|
| Web (Django) | Render, plano *Free* | dorme após ~15 min sem acesso; a primeira visita leva ~30–60 s |
| Banco | Neon, plano *Free* | 0,5 GB de armazenamento; suspende quando ocioso |
| Android/iOS | PWA ("Adicionar à tela inicial") | lojas custam: Google Play US$ 25 uma vez; Apple US$ 99/ano |
| CI | GitHub Actions | repositório privado: 2.000 min/mês grátis (a CI usa ~1 min por push) |

## 5. Conteúdo do jogo

- O jogo é original. Não copie nome, cartas, textos ou arte de jogos comerciais.
- Dicas precisam ser fatos verificáveis, sem conteúdo ofensivo, e devem ir da mais difícil para a mais fácil.
- Cartas novas entram em `game/data/cards.json` (carregadas com `python manage.py seed_cards`) ou pelo `/admin`.
