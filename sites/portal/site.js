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
})();
