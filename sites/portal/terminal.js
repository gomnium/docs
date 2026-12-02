import { createTetris } from "./tetris.js";

const art = document.querySelector(".terminal-stage");
const hero = art.closest(".site-hero");
const commands = JSON.parse(art.querySelector("script").textContent).commands;
const history = art.querySelector(".terminal-history");
const prompt = art.querySelector("input");
const replay = art.querySelector(".terminal-replay");
const dialog = art.querySelector("dialog");
const glass = art.querySelector(".terminal-glass");
const feed = art.querySelector(".terminal-feed");
const panel = art.querySelector(".terminal-game");
const form = art.querySelector(".terminal-prompt");
const mode = art.querySelector(".terminal-mode");
const game = createTetris(panel, exitGame);

function showGame(active) {
  form.hidden = history.hidden = replay.hidden = active;
  mode.textContent = active ? "Tetris" : "Demo";
}

function exitGame() {
  game.stop();
  showGame(false);
  if (dialog.open) prompt.focus();
}

dialog.addEventListener("cancel", event => {
  if (!panel.hidden) {
    event.preventDefault();
    exitGame();
  }
});
dialog.addEventListener("close", exitGame);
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
form.addEventListener("submit", event => {
  event.preventDefault();
  const command = prompt.value.trim();
  if (!command) return;
  stop();
  prompt.value = "";
  if (command === "clear") { history.textContent = ""; append(""); return; }
  if (command === "replay") { play(); return; }
  append("$ " + command + "\n");
  if (command === "tetris") {
    showGame(true);
    game.start();
    return;
  }
  const entry = commands.find(item => item.command === command);
  const lines = command === "help"
    ? [...commands.map(item => item.command), "tetris · clear · replay"]
    : entry ? entry.output : ["Unknown demo command. Type help."];
  if (lines.length) append(lines.join("\n") + "\n");
});
replay.addEventListener("click", play);
motion.addEventListener("change", () => { if (timer !== undefined && motion.matches) play(); });
play();
