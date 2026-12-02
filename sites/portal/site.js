(() => {
  const header = document.querySelector(".site-header");
  const theme = header.querySelector(".site-theme");
  const nextMode = {system: "light", light: "dark", dark: "system"};
  const system = matchMedia("(prefers-color-scheme: dark)");
  const key = "gomnium-site-theme";
  let choice = "system";

  function applyTheme() {
    const dark = choice === "dark" || (choice === "system" && system.matches);
    document.body.dataset.mdColorScheme = dark ? "slate" : "default";
    document.documentElement.style.colorScheme = dark ? "dark" : "light";
    theme.dataset.mode = choice;
    theme.title = theme.ariaLabel = "Theme: " + choice + ". Switch to " + nextMode[choice];
  }
  function restore() {
    try {
      const value = localStorage.getItem(key);
      choice = ["light", "dark"].includes(value) ? value : "system";
    } catch {}
    applyTheme();
    updateHeader();
  }
  function updateHeader() {
    header.classList.toggle("is-scrolled", window.scrollY > 8);
  }
  theme.addEventListener("click", () => {
    choice = nextMode[choice];
    try { localStorage.setItem(key, choice); } catch {}
    applyTheme();
  });

  const guides = header.querySelector(".site-guides");
  if (guides) {
    const drawer = document.getElementById("__drawer");
    function syncDrawer() {
      guides.setAttribute("aria-expanded", String(drawer.checked));
      guides.title = guides.ariaLabel = drawer.checked ? "Close guides" : "Open guides";
    }
    guides.addEventListener("click", () => drawer.click());
    drawer.addEventListener("change", syncDrawer);
    matchMedia("(min-width: 56em)").addEventListener("change", event => {
      if (event.matches && drawer.checked) drawer.click();
    });
    syncDrawer();
  }
  system.addEventListener("change", applyTheme);
  window.addEventListener("storage", event => { if (!event.key || event.key === key) restore(); });
  window.addEventListener("scroll", updateHeader, { passive: true });
  window.addEventListener("pageshow", restore);
  restore();

  const dialog = document.querySelector("#site-search");
  const input = dialog.querySelector("input");
  const results = dialog.querySelector("ul");
  const status = dialog.querySelector('[role="status"]');
  let index;
  let loading;

  function renderResults() {
    const terms = input.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    results.replaceChildren();
    if (!index || !terms.length) {
      if (index) status.textContent = "";
      return;
    }
    const matches = [];
    for (const [title, path, text, project] of index) {
      const heading = title.toLowerCase();
      const body = (project + " " + text).toLowerCase();
      if (terms.every(term => heading.includes(term) || body.includes(term))) {
        const score = terms.filter(term => heading.includes(term)).length;
        matches.push({title, path, project, score});
      }
    }
    matches.sort((a, b) => b.score - a.score);
    status.textContent = matches.length > 12 ? "Showing the first 12 matches" :
      matches.length ? "" : "No results";
    for (const match of matches.slice(0, 12)) {
      const link = document.createElement("a");
      link.href = dialog.dataset.root + match.path;
      link.textContent = match.project + " · " + match.title;
      const item = document.createElement("li");
      item.append(link);
      results.append(item);
    }
  }
  async function openSearch() {
    if (!dialog.open) dialog.showModal();
    input.focus();
    if (!loading) {
      status.textContent = "Loading documentation…";
      loading = fetch(dialog.dataset.root + "portal/search.json").then(response => {
        if (!response.ok) throw new Error("Index unavailable");
        return response.json();
      });
    }
    try {
      index = await loading;
      renderResults();
    } catch {
      loading = undefined;
      status.textContent = "Search could not load. Close and reopen to retry.";
    }
  }
  header.querySelector(".site-search").addEventListener("click", openSearch);
  input.addEventListener("input", renderResults);
  document.addEventListener("keydown", event => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      openSearch();
    }
  });

  // Rotate the project landing page messages.
  // The first line is rendered by Zensical, including when scripts are disabled.
  function initLanding() {
    const copy = document.querySelector(".landing-copy");
    if (!copy || copy.querySelector(".landing-typed")) return;
    const messages = Array.from(copy.querySelectorAll(".landing-measure"), line =>
      line.textContent
    ).filter(Boolean);
    if (messages.length < 2) return;

    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const line = document.createElement("span");
    line.className = "landing-typed";
    line.setAttribute("aria-hidden", "true");
    copy.append(line);
    const first = copy.querySelector(".landing-first");
    let timer;
    function start() {
      clearTimeout(timer);
      first.style.opacity = motion.matches ? "1" : "0";
      line.hidden = motion.matches;
      if (motion.matches) return;
      let index = 0;
      let length = messages[0].length;
      let deleting = true;
      line.textContent = messages[0];
      function tick() {
        if (!line.isConnected) return;
        length += deleting ? -1 : 1;
        line.textContent = messages[index].slice(0, length);
        let delay = deleting ? 22 : 48;
        if (!length) {
          index = (index + 1) % messages.length;
          deleting = false;
          delay = 350;
        } else if (length === messages[index].length) {
          deleting = true;
          delay = 3200;
        }
        timer = setTimeout(tick, delay);
      }
      timer = setTimeout(tick, 3200);
    }
    start();
    motion.addEventListener("change", start);
  }
  initLanding();
  function initTerminal() {
    const art = document.querySelector(".terminal-stage");
    if (!art) return;
    const hero = art.closest(".site-hero");
    const commands = JSON.parse(art.querySelector("script").textContent).commands;
    const history = art.querySelector(".terminal-history");
    const prompt = art.querySelector("input");
    const replay = art.querySelector(".terminal-replay");
    const dialog = art.querySelector("dialog");
    const glass = art.querySelector(".terminal-glass");
    const feed = art.querySelector(".terminal-feed");
    const launch = document.createElement("button");
    launch.type = "button";
    launch.className = "terminal-open";
    launch.textContent = "Try the terminal";
    launch.setAttribute("aria-haspopup", "dialog");
    hero.querySelector(".hero-actions").append(launch);
    function openTerminal() {
      dialog.showModal();
      prompt.focus();
    }
    glass.addEventListener("click", openTerminal);
    launch.addEventListener("click", openTerminal);
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    let timer;
    function append(text) {
      history.textContent = (history.textContent + text).split("\n").slice(-60).join("\n");
      history.scrollTop = history.scrollHeight;
      feed.textContent = history.textContent + "▌";
      feed.scrollTop = feed.scrollHeight;
    }
    function stop() {
      clearTimeout(timer);
      timer = undefined;
    }
    function play() {
      stop();
      prompt.value = "";
      history.textContent = "";
      const script = commands.map(({command, output}) => ["$ " + command, ...output].join("\n")).join("\n") + "\n";
      if (motion.matches) { append(script); return; }
      if (!script) { append(""); return; }
      let pos = 0;
      function tick() {
        append(script[pos++]);
        timer = pos < script.length ? setTimeout(tick, script[pos - 1] === "\n" ? 280 : 28) : undefined;
      }
      tick();
    }
    prompt.addEventListener("focus", () => {
      if (timer !== undefined) { stop(); append("\n"); }
    });
    art.querySelector(".terminal-prompt").addEventListener("submit", event => {
      event.preventDefault();
      const command = prompt.value.trim();
      if (!command) return;
      stop();
      prompt.value = "";
      if (command === "clear") { history.textContent = ""; append(""); return; }
      if (command === "replay") { play(); return; }
      append("$ " + command + "\n");
      const entry = commands.find(item => item.command === command);
      const lines = command === "help"
        ? [...commands.map(item => item.command), "clear · replay"]
        : entry ? entry.output : ["Unknown demo command. Type help."];
      if (lines.length) append(lines.join("\n") + "\n");
    });
    replay.addEventListener("click", play);
    motion.addEventListener("change", () => { if (timer !== undefined && motion.matches) play(); });
    play();
  }
  initTerminal();
})();
