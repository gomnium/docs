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

  // Hero text and the live revision labels on the Skeleton desk.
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
  async function readBuild(feed, project) {
    const url = new URL(feed, location.href);
    if (url.origin !== location.origin) throw new Error("Unexpected feed origin");
    const response = await fetch(url, {
      credentials: "same-origin", cache: "no-store", signal: AbortSignal.timeout(10000)
    });
    if (!response.ok) throw new Error("Feed unavailable");
    const data = await response.json();
    if (data.project !== project || !/^(?:[0-9a-f]{40}|[0-9a-f]{64})$/.test(data.commit)
        || (data.tag != null && typeof data.tag !== "string")
        || !Number.isSafeInteger(data.pipeline) || data.pipeline < 1) throw new Error("Invalid build");
    return data;
  }

  async function refreshDeskLabel(label) {
    if (label.dataset.checking) return;
    label.dataset.checking = "true";
    const { feed, repository, product } = label.dataset;
    try {
      const data = await readBuild(feed, product);
      const version = label.querySelector(".desk-version");
      const build = label.querySelector(".desk-build");
      version.textContent = data.tag || data.commit.slice(0, 8);
      version.href = repository + "/commit/" + data.commit;
      build.textContent = "#" + data.pipeline;
      build.href = "https://github.com/gomnium/Docs/actions/runs/" + data.pipeline;
      label.title = "Latest published default-branch build";
    } catch {
      label.title = "Open GitHub for current build details";
    } finally {
      delete label.dataset.checking;
    }
  }

  function refreshDesk() {
    if (!document.hidden) document.querySelectorAll("[data-product][data-feed]").forEach(refreshDeskLabel);
  }
  window.addEventListener("pageshow", refreshDesk);
  document.addEventListener("visibilitychange", refreshDesk);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", refreshDesk);
  else refreshDesk();
  if (document.querySelector("[data-product][data-feed]")) window.setInterval(refreshDesk, 60000);
})();
