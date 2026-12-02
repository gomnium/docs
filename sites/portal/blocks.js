const WIDTH = 10;
const HEIGHT = 20;
const TILE = 24;
const COLORS = ["", "#78dae8", "#deb0f5", "#ffba75", "#ecd77f", "#84dcac", "#ef9398", "#9ebeff"];
const SHAPES = [
  ["....", "####", "....", "...."],
  [".#.", "###", "..."],
  ["..#", "###", "..."],
  ["##", "##"],
  [".##", "##.", "..."],
  ["##.", ".##", "..."],
  ["#..", "###", "..."],
];
const emptyRow = () => Array(WIDTH).fill(0);

function cells(piece) {
  const result = [];
  piece.shape.forEach((row, y) => {
    for (let x = 0; x < row.length; x++) {
      if (row[x] === "#") result.push([piece.x + x, piece.y + y]);
    }
  });
  return result;
}

class Game {
  constructor() {
    this.board = Array.from({length: HEIGHT}, emptyRow);
    this.bag = [];
    this.score = 0;
    this.lines = 0;
    this.spawn();
  }

  spawn() {
    if (!this.bag.length) this.bag = SHAPES.map((_, i) => i);
    const index = Math.floor(Math.random() * this.bag.length);
    const [type] = this.bag.splice(index, 1);
    const shape = SHAPES[type];
    this.piece = {type, shape, x: Math.floor((WIDTH - shape.length) / 2), y: 0};
    this.over = !this.fits(this.piece);
  }

  fits(piece) {
    return cells(piece).every(([x, y]) =>
      x >= 0 && x < WIDTH && y >= 0 && y < HEIGHT && !this.board[y][x]);
  }

  move(dx, dy, shape = this.piece.shape) {
    const next = {...this.piece, x: this.piece.x + dx, y: this.piece.y + dy, shape};
    if (!this.fits(next)) return false;
    this.piece = next;
    return true;
  }

  rotate() {
    const {shape} = this.piece;
    const rotated = shape.map((_, x) => shape.map(row => row[x]).reverse().join(""));
    for (const offset of [0, -1, 1, -2, 2]) {
      if (this.move(offset, 0, rotated)) return;
    }
  }

  lock() {
    for (const [x, y] of cells(this.piece)) this.board[y][x] = this.piece.type + 1;
    this.board = this.board.filter(row => row.includes(0));
    const cleared = HEIGHT - this.board.length;
    this.score += [0, 100, 300, 500, 800][cleared] * (1 + Math.floor(this.lines / 10));
    this.lines += cleared;
    this.board.unshift(...Array.from({length: cleared}, emptyRow));
    this.spawn();
  }

  step() {
    if (!this.move(0, 1)) this.lock();
  }

  drop() {
    while (this.move(0, 1)) this.score += 2;
    this.lock();
  }
}

export function createBlocks(panel, onExit) {
  const canvas = panel.querySelector("canvas");
  const ctx = canvas.getContext("2d");
  const status = panel.querySelector("output");
  const banner = panel.querySelector(".blocks-game-over");
  const toggle = panel.querySelector('[data-action="pause"]');
  let game;
  let paused;
  let timer;

  function tile(x, y, color) {
    ctx.fillStyle = COLORS[color];
    ctx.fillRect(x * TILE + 1, y * TILE + 1, TILE - 2, TILE - 2);
    ctx.fillStyle = "rgba(255,255,255,.35)";
    ctx.fillRect(x * TILE + 2, y * TILE + 2, TILE - 4, 2);
  }

  function draw() {
    ctx.fillStyle = "#071d25";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    game.board.forEach((row, y) => row.forEach((color, x) => { if (color) tile(x, y, color); }));
    if (!game.over) for (const [x, y] of cells(game.piece)) tile(x, y, game.piece.type + 1);
    banner.hidden = !game.over;
    const message = (paused ? "Paused · " : "") +
      "Score " + game.score + " · Lines " + game.lines;
    if (status.textContent !== message) status.textContent = message;
    toggle.textContent = game.over ? "Play again" : paused ? "Resume" : "Pause";
  }

  function schedule() {
    clearTimeout(timer);
    if (!game || paused || game.over) return;
    timer = setTimeout(() => {
      game.step();
      draw();
      schedule();
    }, Math.max(100, 700 - 55 * Math.floor(game.lines / 10)));
  }

  function start() {
    game = new Game();
    paused = false;
    panel.hidden = false;
    canvas.focus();
    draw();
    schedule();
  }

  function stop() {
    clearTimeout(timer);
    game = null;
    panel.hidden = true;
  }

  function pause() {
    if (!game || game.over || paused) return;
    paused = true;
    draw();
    schedule();
  }

  function act(action) {
    if (!game) return;
    if (action === "exit") { onExit(); return; }
    if (action === "pause") {
      if (game.over) { start(); return; }
      paused = !paused;
      schedule();
    } else {
      if (paused || game.over) return;
      switch (action) {
        case "left": game.move(-1, 0); break;
        case "right": game.move(1, 0); break;
        case "rotate": game.rotate(); break;
        case "down": game.step(); break;
        case "drop": game.drop(); schedule(); break;
        default: return;
      }
    }
    draw();
  }

  const keys = {ArrowLeft:"left", ArrowRight:"right", ArrowUp:"rotate", ArrowDown:"down", " ":"drop", p:"pause", P:"pause"};
  canvas.addEventListener("keydown", event => {
    const action = keys[event.key];
    if (!action || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    if (event.repeat && ["pause", "rotate", "drop"].includes(action)) return;
    act(action);
  });
  panel.addEventListener("click", event => {
    const button = event.target.closest("[data-action]");
    if (button) {
      act(button.dataset.action);
      if (event.detail && game) canvas.focus();
    }
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  window.addEventListener("blur", pause);
  return {start, stop};
}
