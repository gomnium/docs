import { createTetris } from "./tetris.js";

const art = document.querySelector(".terminal-stage");
const hero = art.closest(".site-hero");
const commands = JSON.parse(art.querySelector("script").textContent).commands;
const history = art.querySelector(".terminal-history");
const help = art.querySelector(".terminal-help");
const prompt = art.querySelector("input");
const replay = art.querySelector(".terminal-replay");
const dialog = art.querySelector("dialog");
const machine = art.querySelector(".terminal-machine");
const feed = art.querySelector(".terminal-feed");
const panel = art.querySelector(".terminal-game");
const form = art.querySelector(".terminal-prompt");
const mode = art.querySelector(".terminal-mode");
const game = createTetris(panel, exitGame);

function showGame(active) {
  help.hidden = true;
  form.hidden = history.hidden = replay.hidden = active;
  mode.textContent = active ? "Tetris" : "Terminal";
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
function openTerminal(event) {
  event.preventDefault();
  if (!dialog.open) dialog.showModal();
  prompt.focus();
}
machine.addEventListener("click", openTerminal);
hero.querySelector(".terminal-open").addEventListener("click", openTerminal);
const motion = matchMedia("(prefers-reduced-motion: reduce)");
let timer;
let blameTimer;
function append(text) {
  history.textContent = (history.textContent + text).split("\n").slice(-60).join("\n");
  history.scrollTop = history.scrollHeight;
  feed.textContent = history.textContent + "▌";
  feed.scrollTop = feed.scrollHeight;
}
function stop() {
  clearTimeout(timer);
  clearTimeout(blameTimer);
  timer = undefined;
}
function clearScreen() {
  history.textContent = "";
  append("");
}
function play() {
  stop();
  showGame(false);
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
help.addEventListener("click", event => {
  const button = event.target.closest(".terminal-command");
  if (!button) return;
  prompt.value = button.value;
  form.requestSubmit();
});
form.addEventListener("submit", event => {
  event.preventDefault();
  const command = prompt.value.trim();
  if (!command) return;
  stop();
  if (!help.hidden) {
    showGame(false);
    prompt.focus();
  }
  prompt.value = "";
  if (command === "clear") { clearScreen(); return; }
  if (command === "replay") { play(); return; }
  append("$ " + command + "\n");
  if (command === "help") {
    const names = Array.from(help.querySelectorAll(".terminal-command"), button => button.value);
    append(names.join("\n") + "\n");
    history.hidden = true;
    help.hidden = false;
    help.scrollTop = 0;
    mode.textContent = "Commands";
    prompt.focus();
    return;
  }
  if (command === "git blame") {
    append("Checking who wired the orange cable…\n");
    blameTimer = setTimeout(() => {
      append("Let’s talk about something else.\n");
      blameTimer = setTimeout(clearScreen, 2400);
    }, 1000);
    return;
  }
  if (command === "tetris") {
    showGame(true);
    game.start();
    return;
  }
  const entry = commands.find(item => item.command === command);
  const lines = entry ? entry.output : ["Unknown command. Type help to see available commands."];
  if (lines.length) append(lines.join("\n") + "\n");
});
replay.addEventListener("click", play);
motion.addEventListener("change", () => { if (timer !== undefined && motion.matches) play(); });
play();
