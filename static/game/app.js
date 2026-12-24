// Cliente da PWA. Fala só com a API JSON, então o mesmo código pode ir para um
// app nativo (ex.: Capacitor) apontando API_BASE para o servidor público.
(() => {
  const API_BASE = window.DICA_API_BASE || "";
  const $ = (id) => document.getElementById(id);
  const store = {
    get total() { return Number(localStorage.getItem("dica.total") || 0); },
    set total(v) { localStorage.setItem("dica.total", String(v)); },
    get played() { try { return JSON.parse(localStorage.getItem("dica.played") || "[]"); } catch { return []; } },
    set played(v) { localStorage.setItem("dica.played", JSON.stringify(v.slice(-200))); },
  };
  let game = null;
  let category = null;

  async function api(path, body) {
    const res = await fetch(API_BASE + path, {
      method: body === undefined ? "GET" : "POST",
      headers: { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "Falha de conexão.");
    return data;
  }

  function show(screen) {
    for (const s of ["start", "game", "result"]) $("screen-" + s).hidden = s !== screen;
  }

  function renderTotal() { $("total").textContent = store.total; }

  async function loadCategories() {
    const box = $("categories");
    box.textContent = "Carregando…";
    try {
      const { categories } = await api("/api/categories/");
      box.textContent = "";
      const all = [{ slug: "", name: "Tudo", emoji: "🎲" }, ...categories];
      for (const c of all) {
        const b = document.createElement("button");
        const e = document.createElement("span");
        e.className = "emoji";
        e.textContent = c.emoji || "❓";
        b.append(e, document.createTextNode(c.name));
        b.onclick = () => start(c.slug);
        box.append(b);
      }
    } catch (err) {
      box.textContent = err.message;
    }
  }

  function renderGame() {
    $("game-category").textContent = `${game.category.emoji} ${game.category.name}`;
    $("potential").textContent = game.potential_score;
    const left = game.max_wrong_guesses - game.wrong_guesses;
    $("lives").textContent = "❤️".repeat(left) + "🖤".repeat(game.wrong_guesses);
    const list = $("clues");
    while (list.children.length < game.clues.length) {
      const li = document.createElement("li");
      li.textContent = game.clues[list.children.length];
      list.append(li);
    }
    $("clue-progress").textContent = `Dica ${game.revealed} de ${game.total_clues}`;
    $("btn-clue").disabled = game.revealed >= game.total_clues;
  }

  function renderResult() {
    const won = game.status === "won";
    $("result-emoji").textContent = won ? "🎉" : game.status === "lost" ? "😵" : "🏳️";
    $("result-title").textContent = won ? "Acertou!" : game.status === "lost" ? "Acabaram as tentativas" : "Você desistiu";
    $("result-answer").textContent = game.answer;
    $("result-score").textContent = won ? `+${game.score} pontos com ${game.revealed} dica(s)` : "Sem pontos desta vez";
    if (won) { store.total = store.total + game.score; renderTotal(); }
    show("result");
  }

  async function start(slug) {
    category = slug;
    try {
      game = await api("/api/games/", { category: slug || undefined, exclude: store.played });
      store.played = [...store.played, game.card_id];
      $("clues").textContent = "";
      $("feedback").textContent = "";
      $("guess-input").value = "";
      renderGame();
      show("game");
      $("guess-input").focus();
    } catch (err) {
      alert(err.message);
    }
  }

  async function act(path, body) {
    try {
      game = await api(`/api/games/${game.id}/${path}/`, body ?? {});
      if (game.status !== "playing") return renderResult();
      renderGame();
      return game;
    } catch (err) {
      $("feedback").textContent = err.message;
    }
  }

  $("guess-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const input = $("guess-input");
    const answer = input.value.trim();
    if (!answer) return;
    const g = await act("guess", { answer });
    if (g && g.correct === false) {
      const fb = $("feedback");
      fb.textContent = `“${answer}” não é. Tente de novo!`;
      fb.className = "feedback bad";
      input.classList.remove("shake"); void input.offsetWidth; input.classList.add("shake");
      input.select();
    }
  });
  $("btn-clue").onclick = () => { $("feedback").textContent = ""; act("clue"); };
  $("btn-give-up").onclick = () => act("give-up");
  $("btn-again").onclick = () => start(category);
  $("btn-menu").onclick = () => show("start");

  renderTotal();
  loadCategories();
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
})();
