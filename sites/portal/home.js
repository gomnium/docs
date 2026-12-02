(() => {
  const theme = document.querySelector(".site-theme");
  const nextMode = {system: "light", light: "dark", dark: "system"};
  const system = matchMedia("(prefers-color-scheme: dark)");
  const key = "gomnium-site-theme";
  let choice = "system";

  function applyTheme() {
    const dark = choice === "dark" || (choice === "system" && system.matches);
    document.documentElement.dataset.mdColorScheme = dark ? "slate" : "default";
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
  }
  theme.addEventListener("click", () => {
    choice = nextMode[choice];
    try { localStorage.setItem(key, choice); } catch {}
    applyTheme();
  });

  system.addEventListener("change", applyTheme);
  window.addEventListener("pageshow", restore);
  restore();

  function initTerminal() {
    const art = document.querySelector(".terminal-stage");
    const commands = JSON.parse(art.querySelector("script").textContent).commands;
    const history = art.querySelector(".terminal-history");
    const prompt = art.querySelector("input");
    const replay = art.querySelector(".terminal-replay");
    const dialog = art.querySelector("dialog");
    const glass = art.querySelector(".terminal-glass");
    const feed = art.querySelector(".terminal-feed");
    const launch = document.querySelector(".terminal-open");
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

  const choices = document.querySelectorAll(".choices a")
  const sections = document.querySelectorAll(".guides section")

  function showProject() {
    const current = Array.from(sections).find(section => "#" + section.id === location.hash) || sections[0]
    for (const section of sections) section.hidden = section !== current
    for (const choice of choices) {
      if (choice.hash === "#" + current.id) choice.setAttribute("aria-current", "location")
      else choice.removeAttribute("aria-current")
    }
  }

  showProject()
  window.addEventListener("hashchange", showProject)
})();
