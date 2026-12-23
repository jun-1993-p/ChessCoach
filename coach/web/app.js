const $ = (selector) => document.querySelector(selector);
const GLYPHS = { p: "♟", n: "♞", b: "♝", r: "♜", q: "♛", k: "♚" };
const SVG = "http://www.w3.org/2000/svg";

let game = null;
let ply = 0; // 지금까지 둔 수의 개수예요. 0이면 시작 국면이에요.
let flipped = false;

function make(name, attributes, text) {
  const node = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

function drawBoard(fen, lastMove) {
  const svg = make("svg", { viewBox: "0 0 830 830", role: "img", "aria-label": flipped ? "흑 쪽에서 본 체스판" : "백 쪽에서 본 체스판" });
  const place = (file, rank) => (flipped ? [30 + (7 - file) * 100, rank * 100] : [30 + file * 100, (7 - rank) * 100]);
  const last = lastMove ? [lastMove.slice(0, 2), lastMove.slice(2, 4)] : [];
  for (let rank = 0; rank < 8; rank++) {
    for (let file = 0; file < 8; file++) {
      const [x, y] = place(file, rank);
      const box = { x, y, width: 100, height: 100 };
      svg.append(make("rect", { ...box, class: (file + rank) % 2 ? "light" : "dark" }));
      if (last.includes("abcdefgh"[file] + (rank + 1))) svg.append(make("rect", { ...box, class: "last" }));
    }
  }
  fen.split(" ")[0].split("/").forEach((row, index) => {
    let file = 0;
    for (const letter of row) {
      if (/\d/.test(letter)) { file += Number(letter); continue; }
      const [x, y] = place(file++, 7 - index);
      const color = letter === letter.toUpperCase() ? "white" : "black";
      svg.append(make("text", { x: x + 50, y: y + 80, "font-size": 84, class: `piece ${color}` }, GLYPHS[letter.toLowerCase()] + "\uFE0E"));
    }
  });
  for (let i = 0; i < 8; i++) {
    svg.append(make("text", { x: 14, y: place(0, i)[1] + 58, class: "name" }, i + 1));
    svg.append(make("text", { x: place(i, 0)[0] + 50, y: 824, class: "name" }, "abcdefgh"[i]));
  }
  $("#board").replaceChildren(svg);
}

/** 시작 국면이 중간이어도 맞는 수 번호와 차례를 알려줘요. */
function numbering(index) {
  const [, turn, , , , number] = game.start.split(" ");
  const half = index + (turn === "b" ? 1 : 0);
  return { number: Number(number) + Math.floor(half / 2), white: half % 2 === 0 };
}

function listMoves() {
  const list = $("#moves");
  list.replaceChildren();
  let row;
  game.moves.forEach((move, index) => {
    const { number, white } = numbering(index);
    if (white || !row) {
      row = document.createElement("li");
      const label = document.createElement("span");
      label.textContent = `${number}.`;
      row.append(label);
      if (!white) row.append(Object.assign(document.createElement("span"), { textContent: "…" }));
      list.append(row);
    }
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = move.san;
    button.setAttribute("aria-label", `${number}수째 ${white ? "백" : "흑"} ${move.san}`);
    button.onclick = () => go(index + 1);
    row.append(button);
  });
}

function clockText(seconds) {
  const whole = Math.floor(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

function go(target) {
  ply = Math.max(0, Math.min(game.moves.length, target));
  const move = game.moves[ply - 1];
  drawBoard(move ? move.fen : game.start, move?.uci);
  const buttons = $("#moves").querySelectorAll("button");
  buttons.forEach((button, index) => button.toggleAttribute("aria-current", index === ply - 1));
  const list = $("#moves");
  const current = buttons[ply - 1];
  if (current) {
    const offset = current.getBoundingClientRect().top - list.getBoundingClientRect().top;
    if (offset < 0 || offset > list.clientHeight - 40) list.scrollTop += offset - list.clientHeight / 2;
  } else list.scrollTop = 0;
  if (!move) { $("#now").textContent = game.moves.length ? "시작 국면이에요." : `${game.start.split(" ")[1] === "w" ? "백" : "흑"}이 둘 차례예요.`; return; }
  const { number, white } = numbering(ply - 1);
  $("#now").textContent = `${number}수째 ${white ? "백" : "흑"}: ${move.san}` + (move.clock === null ? "" : ` · 남은 시간 ${clockText(move.clock)}`);
}

function show(reviewing) {
  $("#start").hidden = reviewing;
  $("#review").hidden = !reviewing;
  $("#again").hidden = !reviewing;
}

$("#start").onsubmit = async (event) => {
  event.preventDefault();
  $("#error").textContent = "";
  const chosen = new FormData(event.target).get("color");
  $("#begin").disabled = true;
  try {
    const reply = await fetch("/api/games", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: $("#source").value }),
    });
    const value = await reply.json();
    if (!reply.ok) { $("#error").textContent = value.error; return; }
    if (!chosen && !value.color) {
      $("#error").textContent = "이 대국에서 내 색을 알 수 없어요. 백이나 흑을 골라 주세요.";
      return;
    }
    game = value;
  } catch {
    $("#error").textContent = "코치 서버에 연결할 수 없어요. 서버가 켜져 있는지 확인해 주세요.";
    return;
  } finally {
    $("#begin").disabled = false;
  }
  flipped = (chosen ?? game.color) === "black";
  show(true);
  listMoves();
  go(0);
};

$("#again").onclick = () => { $("#start").reset(); show(false); $("#source").focus(); };
$("#flip").onclick = () => { flipped = !flipped; go(ply); };
for (const button of document.querySelectorAll("[data-go]")) {
  button.onclick = () => go({ first: 0, back: ply - 1, next: ply + 1, last: game.moves.length }[button.dataset.go]);
}
document.addEventListener("keydown", (event) => {
  if ($("#review").hidden || event.ctrlKey || event.altKey || event.metaKey) return;
  const target = { ArrowLeft: ply - 1, ArrowRight: ply + 1, Home: 0, End: game.moves.length }[event.key];
  if (target === undefined) return;
  event.preventDefault();
  go(target);
});
