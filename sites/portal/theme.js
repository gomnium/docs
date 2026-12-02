(() => {
  const button = document.querySelector(".site-theme");
  const system = matchMedia("(prefers-color-scheme: dark)");
  const key = "gomnium-site-theme";
  let choice;
  function restore() {
    try { choice = localStorage.getItem(key); } catch {}
    apply();
  }
  function apply() {
    const dark = choice ? choice === "dark" : system.matches;
    document.body.dataset.mdColorScheme = dark ? "slate" : "default";
    document.documentElement.style.colorScheme = dark ? "dark" : "light";
    button.title = button.ariaLabel = dark ? "Switch to light theme" : "Switch to dark theme";
    button.firstElementChild.textContent = dark ? "☀" : "☾";
  }
  button.addEventListener("click", () => {
    choice = document.body.dataset.mdColorScheme === "slate" ? "light" : "dark";
    try { localStorage.setItem(key, choice); } catch {}
    apply();
  });
  system.addEventListener("change", apply);
  window.addEventListener("pageshow", restore);
  window.addEventListener("storage", event => { if (event.key === key) restore(); });
  restore();
})();
