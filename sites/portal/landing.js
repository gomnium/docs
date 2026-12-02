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
if (typeof document$ !== "undefined") document$.subscribe(refreshDesk);
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", refreshDesk);
else refreshDesk();
if (document.querySelector("[data-product][data-feed]")) window.setInterval(refreshDesk, 60000);
