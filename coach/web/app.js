const $ = (selector) => document.querySelector(selector);
const GLYPHS = { p: "♟", n: "♞", b: "♝", r: "♜", q: "♛", k: "♚" };
const SVG = "http://www.w3.org/2000/svg";

let game = null;
let ply = 0; // 지금까지 둔 수의 개수예요. 0이면 시작 국면이에요.
let flipped = false;
let color = null; // 내 색이에요. 그래프와 실수는 이 색을 기준으로 해요.
let analysis = null;
let hovered = null; // 그래프에서 마우스가 가리키는 수예요.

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

/** `target`수째에 둔 수를 "3수째 백 Nf3"처럼 불러요. */
function moveName(target) {
  const { number, white } = numbering(target - 1);
  return `${number}수째 ${white ? "백" : "흑"} ${game.moves[target - 1].san}`;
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
  drawGraph();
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
  $("#now").textContent = moveName(ply) + (move.clock === null ? "" : ` · 남은 시간 ${clockText(move.clock)}`);
}

function mistakeAt(target) {
  return analysis?.mistakes.find((mistake) => mistake.ply === target);
}

function graphScale() {
  const [left, right, top, bottom] = [44, 10, 10, 10];
  const { clientWidth: width, clientHeight: height } = $("#graph");
  return {
    width, height, left, right,
    x: (target) => left + (target / game.moves.length) * (width - left - right),
    y: (win) => top + (1 - win / 100) * (height - top - bottom),
  };
}

function drawGraph() {
  if (!game || !analysis) return;
  const { width, height, left, right, x, y } = graphScale();
  const svg = make("svg", { width, height, role: "img", "aria-label": "수마다의 내 승률 그래프예요. 수 목록에서도 실수를 볼 수 있어요." });
  for (const win of [0, 50, 100]) {
    svg.append(make("line", { x1: left, x2: width - right, y1: y(win), y2: y(win), class: "grid" }));
    svg.append(make("text", { x: left - 6, y: y(win) + 4 }, `${win}%`));
  }
  const upright = (target, name) => svg.append(make("line", { x1: x(target), x2: x(target), y1: y(100), y2: y(0), class: name }));
  upright(ply, "now");
  if (hovered !== null) upright(hovered, "hover");
  // 아직 분석하지 않은 국면에서는 선을 끊어요.
  let path = "";
  analysis.win.forEach((win, target) => {
    if (win === null) return;
    path += `${target > 0 && analysis.win[target - 1] !== null ? "L" : "M"}${x(target)} ${y(win)}`;
  });
  svg.append(make("path", { d: path, class: "line" }));
  for (const { ply: target } of analysis.mistakes) svg.append(make("circle", { cx: x(target), cy: y(analysis.win[target]), r: 6, class: "mistakes" }));
  if (analysis.win[ply] !== null && !mistakeAt(ply)) svg.append(make("circle", { cx: x(ply), cy: y(analysis.win[ply]), r: 4, class: "point" }));
  $("#graph svg")?.remove();
  $("#graph").prepend(svg);

  const tip = $("#tip");
  tip.hidden = hovered === null;
  if (hovered === null) return;
  const win = analysis.win[hovered];
  const mistake = mistakeAt(hovered);
  tip.textContent = [
    hovered ? moveName(hovered) : "시작 국면",
    win === null ? "아직 분석하지 않았어요" : `내 승률 ${win}%`,
    ...(mistake ? [`실수 −${mistake.drop}%p`] : []),
  ].join(" · ");
  tip.style.left = `${Math.max(0, Math.min(width - tip.offsetWidth, x(hovered) + 8))}px`;
}

function markMistakes() {
  $("#moves").querySelectorAll("button").forEach((button, index) => {
    const mistake = mistakeAt(index + 1);
    button.classList.toggle("mistake", Boolean(mistake));
    button.setAttribute("aria-label", moveName(index + 1) + (mistake ? `, 실수, 승률 ${mistake.drop}%p 하락` : ""));
  });
}

/** 이 실수를 고른 이유나 미룬 이유예요. */
function mistakeReason({ ply: target, order, same_as: same, decided, hurried }) {
  if (same !== null) return `${moveName(same)}와 원인이 같아서 함께 묶었어요.`;
  const postponed = [
    ...(decided ? [`두기 전에 이미 크게 이기고 있었어요(내 승률 ${analysis.win[target - 1]}%).`] : []),
    ...(hurried ? [`두기 전에 시간이 거의 없었어요(남은 시간 ${clockText(game.moves[target - 3].clock)}).`] : []),
  ].join(" ");
  if (order === null) return postponed ? `${postponed} 그래서 뒤로 미뤘어요.` : "승률이 더 크게 떨어진 실수를 먼저 골랐어요.";
  return postponed ? `${postponed} 먼저 볼 실수가 모자라서 골랐어요.` : "승률이 크게 떨어져서 골랐어요.";
}

function momentItem(target, kind, label, reason) {
  const item = document.createElement("li");
  const button = Object.assign(document.createElement("button"), { type: "button", textContent: moveName(target) });
  button.onclick = () => go(target);
  item.append(button, Object.assign(document.createElement("strong"), { className: kind, textContent: label }), reason);
  return item;
}

function showMoments() {
  const moments = analysis.moments;
  $("#moments").hidden = !moments;
  if (!moments) return;
  const item = (moment) => momentItem(moment.ply, "mistake", `실수 −${mistakeAt(moment.ply).drop}%p`, mistakeReason(moment));
  const picked = moments.mistakes.filter(({ order }) => order !== null).sort((a, b) => a.order - b.order);
  const rest = moments.mistakes.filter(({ order }) => order === null);
  const { good } = moments;
  $("#picked").replaceChildren(
    ...(picked.length ? picked.map(item) : [Object.assign(document.createElement("li"), { textContent: "자세히 볼 실수가 없어요." })]),
    ...(good ? [momentItem(good.ply, "good", "잘 둔 수", `유일하게 좋은 수였어요. 다른 수를 뒀으면 승률이 ${good.gap}%p 이상 낮았어요.`)] : []),
  );
  $("#rest").hidden = !rest.length;
  $("#rest summary").textContent = `나머지 실수 ${rest.length}개`;
  $("#rest ul").replaceChildren(...rest.map(item));
}

function duration(seconds) {
  const whole = Math.round(seconds);
  return whole < 60 ? `${whole}초` : `${Math.floor(whole / 60)}분 ${whole % 60}초`;
}

function showAnalysis(value) {
  analysis = value;
  const { state, done, total, mistakes, seconds, engine } = value;
  const running = state === "running";
  const found = mistakes.length ? `실수 ${mistakes.length}개를 찾았어요.` : "실수가 없어요.";
  $("#progress").hidden = !running;
  $("#progress").max = total;
  $("#progress").value = done;
  $("#stop").hidden = !running;
  $("#retry").hidden = state === "done" || running;
  $("#status").textContent = {
    running: `분석하는 중이에요 (${done}/${total})`,
    done: `${found} 분석하는 데 ${duration(seconds)} 걸렸어요 (${engine}).`,
    stopped: `분석을 멈췄어요 (${done}/${total}).`,
    failed: value.error,
  }[state];
  drawGraph();
  markMistakes();
  showMoments();
}

async function askAnalysis(method, body) {
  const total = game.moves.length + 1;
  let value;
  try {
    const reply = await fetch(`/api/games/${game.id}/analysis`, { method, body: body && JSON.stringify(body) });
    value = await reply.json();
  } catch {
    value = { error: "코치 서버에 연결할 수 없어요. 서버가 켜져 있는지 확인해 주세요." };
  }
  // 요청이 실패해도 지금까지 그린 그래프는 남겨 둬요.
  return value.state ? value : { win: Array(total).fill(null), mistakes: [], moments: null, done: 0, total, ...analysis, state: "failed", error: value.error };
}

async function analyse() {
  const current = game;
  analysis = null;
  $("#analysis").hidden = false;
  let value = await askAnalysis("POST", { color });
  while (game === current) {
    showAnalysis(value);
    if (value.state !== "running") return;
    await new Promise((resolve) => setTimeout(resolve, 400));
    if (game === current) value = await askAnalysis("GET");
  }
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
  color = chosen ?? game.color;
  flipped = color === "black";
  analysis = null;
  hovered = null;
  $("#analysis").hidden = true;
  show(true);
  listMoves();
  markMistakes();
  go(0);
  if (game.moves.length) analyse();
};

$("#stop").onclick = () => askAnalysis("DELETE");
$("#retry").onclick = analyse;
$("#graph").onpointermove = (event) => {
  const { x } = graphScale();
  const place = event.clientX - $("#graph").getBoundingClientRect().left;
  const target = Math.round((place - x(0)) / (x(1) - x(0)));
  hovered = Math.max(0, Math.min(game.moves.length, target));
  drawGraph();
};
$("#graph").onpointerleave = () => { hovered = null; drawGraph(); };
$("#graph").onclick = () => { if (hovered !== null) go(hovered); };
new ResizeObserver(() => { if (game) drawGraph(); }).observe($("#graph"));

$("#again").onclick = () => { if (analysis?.state === "running") askAnalysis("DELETE"); game = null; $("#start").reset(); show(false); $("#source").focus(); };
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
