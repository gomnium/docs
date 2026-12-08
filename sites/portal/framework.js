(function linkInstallerTabs() {
  const section = document.getElementById("mcp");
  const tabs = section?.querySelector(".mcp-installer .tabbed-set");
  if (!tabs) return;

  // Public fragments stay stable when the display name or tab order changes.
  const clients = new Map([
    ["Codex", "codex"],
    ["Gemini CLI", "gemini-cli"],
    ["Claude Code", "claude"],
    ["Ollama / Open WebUI", "ollama"],
    ["ChatGPT", "chatgpt"],
  ]);
  const inputs = new Map();
  for (const label of tabs.querySelectorAll(".tabbed-labels label")) {
    const slug = clients.get(label.textContent.trim());
    const input = label.control;
    if (!slug || !input || document.getElementById(slug)) continue;
    input.id = label.htmlFor = slug;
    label.querySelector("a")?.setAttribute("href", "#" + slug);
    inputs.set(slug, input);
  }

  function record(input) {
    const hash = "#" + input.id;
    if (location.hash !== hash) history.pushState(history.state, "", hash);
  }

  // Zensical normally replaces history on a label link. Keep a visit per client,
  // including an explicit click on the default tab when it is already selected.
  tabs.addEventListener("click", event => {
    const label = event.target.closest("label");
    if (!label || !inputs.has(label.htmlFor)) return;
    if (event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    event.stopPropagation();
    label.control.click();
    record(label.control);
  }, true);
  tabs.addEventListener("change", event => {
    if (event.isTrusted && inputs.get(event.target.id) === event.target) record(event.target);
  });

  function openFragment(event) {
    const slug = location.hash.slice(1);
    const restoreDefault = !slug && event?.type === "hashchange";
    const input = inputs.get(slug === "mcp" || restoreDefault ? "codex" : slug);
    if (!input) return;
    if (!input.checked) {
      input.checked = true;
      input.dispatchEvent(new Event("change", { bubbles: true }));
    }
    if (!restoreDefault) section.scrollIntoView({ block: "start" });
  }
  window.addEventListener("hashchange", openFragment);
  openFragment();
})();

(function enableModuleScroll() {
  const link = document.querySelector('.site-hero .landing-guide[href="#modules"]');
  const modules = document.getElementById("modules");
  if (!link || !modules) return;

  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let activeScroll;
  link.addEventListener("click", event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey ||
        event.altKey || event.shiftKey) return;
    activeScroll?.abort();
    if (reducedMotion.matches) return;
    event.preventDefault();

    const controller = new AbortController();
    activeScroll = controller;
    const startY = window.scrollY;
    const margin = parseFloat(getComputedStyle(modules).scrollMarginTop) || 0;
    const distance = modules.getBoundingClientRect().top - margin;
    const startTime = performance.now();
    const durationMs = 900;
    if (location.hash !== link.hash) history.pushState(history.state, "", link.hash);

    // Hand control back as soon as the user begins another gesture or navigation.
    const stop = () => controller.abort();
    for (const type of ["wheel", "touchstart", "pointerdown", "keydown", "popstate", "pagehide"]) {
      window.addEventListener(type, stop, { passive: true, signal: controller.signal });
    }

    function tick(now) {
      if (controller.signal.aborted) return;
      const progress = reducedMotion.matches ? 1 : Math.min(1, (now - startTime) / durationMs);
      const eased = progress * progress * (3 - 2 * progress);
      window.scrollTo({ top: startY + distance * eased, behavior: "instant" });
      if (progress < 1) {
        requestAnimationFrame(tick);
      } else {
        modules.focus({ preventScroll: true });
        stop();
      }
    }
    requestAnimationFrame(tick);
  });
})();

(async function showFrameworkCoverage() {
  const section = document.querySelector("#coverage");
  const remote = "https://raw.githubusercontent.com/gomnium/Gomnium/coverage-badge/go-coverage";
  const counters = [...section.querySelectorAll("[data-count]")];
  const format = new Intl.NumberFormat(document.documentElement.lang || "en");
  const percent = /^(?:100(?:\.0+)?|\d{1,2}(?:\.\d+)?)%$/;

  function displayCoverage(value, stats) {
    const watermark = section.querySelector(".coverage-watermark");
    const number = document.createTextNode("");
    const sign = document.createElement("small");
    sign.textContent = "%";
    watermark.setAttribute("role", "img");
    watermark.setAttribute("aria-label", value + " Go statement coverage");
    const label = document.createElement("span");
    label.append(number, sign);
    watermark.replaceChildren(label);
    const target = Number.parseFloat(value);
    const decimals = (value.slice(0, -1).split(".")[1] || "").length;
    if (stats) section.querySelector(".coverage-counts").hidden = false;
    let countsComplete = !stats;
    function paint(progress) {
      number.data = progress === 1 ? value.slice(0, -1) : (target * progress).toFixed(decimals);
      if (!countsComplete) {
        for (const field of counters) {
          field.textContent = format.format(Math.round(stats[field.dataset.count] * progress));
        }
      }
    }

    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    if (motion.matches || !window.IntersectionObserver) {
      paint(1);
      return;
    }
    let frame;
    function finish() {
      cancelAnimationFrame(frame);
      paint(1);
      countsComplete = true;
    }
    function start() {
      const durationMs = 1800;
      const startTime = performance.now();
      paint(0);
      function tick(now) {
        const elapsed = Math.max(0, now - startTime);
        if (elapsed >= durationMs) {
          finish();
          return;
        }
        paint(1 - (1 - elapsed / durationMs) ** 2);
        frame = requestAnimationFrame(tick);
      }
      frame = requestAnimationFrame(tick);
    }
    paint(0);
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) start();
        else cancelAnimationFrame(frame);
      }
    });
    observer.observe(section);
    motion.addEventListener("change", () => {
      if (motion.matches) {
        observer.disconnect();
        finish();
      } else {
        observer.observe(section);
      }
    });
  }

  const sources = [remote + ".json"];
  if (["localhost", "127.0.0.1", "[::1]"].includes(location.hostname)) {
    sources.unshift("assets/local-coverage.json");
  }
  for (const url of sources) {
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(4500) });
      if (!response.ok) continue;
      const stats = await response.json();
      if (!percent.test(stats.percentage) ||
          !counters.every(({ dataset }) => Number.isSafeInteger(stats[dataset.count]) && stats[dataset.count] >= 0)) continue;
      displayCoverage(stats.percentage, stats);
      return;
    } catch { /* Continue to the next coverage source. */ }
  }
  try {
    const response = await fetch(remote + ".svg", { signal: AbortSignal.timeout(4500) });
    if (!response.ok) return;
    const svg = new DOMParser().parseFromString(await response.text(), "image/svg+xml");
    const label = svg.documentElement.getAttribute("aria-label") || "";
    const value = label.replace(/^Go coverage: /, "");
    if (percent.test(value)) displayCoverage(value);
  } catch { /* Keep the static coverage description when offline. */ }
})();
