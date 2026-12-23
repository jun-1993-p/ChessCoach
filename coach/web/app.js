const $ = (selector) => document.querySelector(selector);
const GLYPHS = { p: "♟", n: "♞", b: "♝", r: "♜", q: "♛", k: "♚" };
const SVG = "http://www.w3.org/2000/svg";

let game = null;
let ply = 0; // 지금까지 둔 수의 개수예요. 0이면 시작 국면이에요.
let flipped = false;
let color = null; // 내 색이에요. 그래프와 실수는 이 색을 기준으로 해요.
let analysis = null;
let hovered = null; // 그래프에서 마우스가 가리키는 수예요.
let revealed = new Map(); // 최선의 수를 본 실수마다의 수순이에요. 열쇠는 몇 번째 수인지예요.
let answers = new Map(); // 실수마다 한 답이에요. 다시 분석해도 남아요.
let questions = new Map(); // 실수마다의 질문 양식이에요. 다른 수를 보고 와도 고르던 답이 남아요.
let saving = Promise.resolve(); // 놓친 이유를 고른 순서대로 보내요.
let step = 0; // 좁은 화면에서 보는 단계예요. 0은 최선의 수를 보기 전이에요.
let playing = null; // 판에서 재생하는 수순이에요. { name: "played" | "best", index: 지금까지 둔 수의 개수 }
let expanded = new Set(); // 6수 뒤까지 펼친 수순의 이름이에요.

const NO_SERVER = "코치 서버에 연결할 수 없어요. 서버가 켜져 있는지 확인해 주세요.";
const PIECES = { N: "나이트", B: "비숍", R: "룩", Q: "퀸", K: "킹" };
const AIMS = { not_found: "둘 만한 수를 못 찾았어요", forgotten: "기억 안 나요" };
const MAX_TEXT = 500; // server/questions.py의 값과 같아요.
const NEED_LLM = "설명을 보려면 LLM을 연결해 주세요. 연결하는 기능은 아직 준비하고 있어요. 승률과 실수, 수순은 그대로 볼 수 있어요.";
const LAST_STEP = 4;
const SHORT = 6; // 수순은 처음에 여기까지만 보여줘요.
const WIDE = matchMedia("(min-width: 960px)"); // style.css의 기준과 같아요.

function make(name, attributes, text) {
  const node = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

/** 칸의 가운데를 잇는 화살표예요. */
function arrow([x1, y1], [x2, y2], name) {
  const length = Math.hypot(x2 - x1, y2 - y1);
  const [dx, dy] = [(x2 - x1) / length, (y2 - y1) / length];
  const point = (along, side) => `${x1 + dx * along - dy * side},${y1 + dy * along + dx * side}`;
  const neck = length - 38;
  const points = [point(0, 7), point(neck, 7), point(neck, 22), point(length, 0), point(neck, -22), point(neck, -7), point(0, -7)];
  return make("polygon", { points: points.join(" "), class: `arrow ${name}` });
}

function drawBoard({ fen, last: lastMove, arrows }) {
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
  const middle = (square) => place("abcdefgh".indexOf(square[0]), square[1] - 1).map((edge) => edge + 50);
  for (const [uci, name] of arrows) svg.append(arrow(middle(uci.slice(0, 2)), middle(uci.slice(2, 4)), name));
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
function moveName(target, san = game.moves[target - 1].san) {
  const { number, white } = numbering(target - 1);
  return `${number}수째 ${white ? "백" : "흑"} ${san}`;
}

/** 글에서 쓰는 수의 이름이에요. `Na3`은 "나이트 a3", `h8=Q`는 "폰 h8 퀸 승진"이에요. */
function spoken(san) {
  if (san.startsWith("O-O-O")) return "퀸사이드 캐슬링";
  if (san.startsWith("O-O")) return "킹사이드 캐슬링";
  const [, square, promoted] = san.match(/([a-h][1-8])(?:=([NBRQ]))?[+#]?$/);
  return `${PIECES[san[0]] ?? "폰"} ${square}${promoted ? ` ${PIECES[promoted]} 승진` : ""}`;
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
    button.onclick = () => pick(index + 1);
    row.append(button);
  });
}

function clockText(seconds) {
  const whole = Math.floor(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

/** 대국의 `target`수째로 가요. 재생하던 수순에서는 나와요. */
function go(target) {
  ply = Math.max(0, Math.min(game.moves.length, target));
  playing = null;
  expanded = new Set();
  step = revealed.has(ply) ? 1 : 0;
  write("#reveal-error", "");
  write("#why-error", "");
  draw();
}

/** 목록이나 그래프에서 수를 골라요. 좁은 화면에서는 판이 위에 있어서 판까지 올라가요. */
function pick(target) {
  go(target);
  if (!WIDE.matches) $("#board").scrollIntoView({ block: "nearest" });
}

/** 같은 국면에서 시작하는 두 수순이에요. 내 수순은 실제로 둔 수부터 시작해요. */
function lineMoves(name) {
  const lines = revealed.get(ply);
  if (!lines) return [];
  return name === "best" ? lines.best : [game.moves[ply - 1], ...lines.played];
}

function shownMoves(name) {
  return expanded.has(name) ? lineMoves(name) : lineMoves(name).slice(0, SHORT);
}

function play(name, index) {
  playing = { name, index: Math.max(0, Math.min(shownMoves(name).length, index)) };
  step = name === "played" ? 2 : 3; // 창이 좁아져도 재생하는 수순이 보이는 단계예요.
  draw();
}

function leaveLine() {
  playing = null;
  draw();
  // 초점이 수순에 남으면 화살표 키가 다시 수순을 재생해요.
  if (document.activeElement.closest(".sequence")) $("#title").focus();
}

/** 버튼과 키보드로 넘겨요. 수순을 재생하고 있으면 그 수순 안에서 움직여요. */
function move(where) {
  const [now, end] = playing ? [playing.index, shownMoves(playing.name).length] : [ply, game.moves.length];
  const target = { first: 0, back: now - 1, next: now + 1, last: end }[where];
  if (playing) play(playing.name, target);
  else go(target);
}

function fenAfter(target) {
  return target ? game.moves[target - 1].fen : game.start;
}

/** 지금 판에 보여줄 국면과 화살표예요. */
function position() {
  if (playing?.index) {
    const { fen, uci } = lineMoves(playing.name)[playing.index - 1];
    return { fen, last: uci, arrows: [[uci, playing.name]] };
  }
  if (playing) return { fen: fenAfter(ply - 1), arrows: [] };
  const played = game.moves[ply - 1];
  // 실수는 두기 전의 국면에서 봐야 최선의 수와 비교할 수 있어요.
  if (mistakeAt(ply)) {
    const best = revealed.get(ply)?.best[0];
    return { fen: fenAfter(ply - 1), arrows: [[played.uci, "played"], ...(best ? [[best.uci, "best"]] : [])] };
  }
  return { fen: fenAfter(ply), last: played?.uci, arrows: [] };
}

function nowText() {
  if (playing) {
    const label = playing.name === "best" ? "최선의 수 수순" : "내 수 수순";
    const { index, name } = playing;
    return `${label} ${index}/${shownMoves(name).length} · ${index ? moveName(ply + index - 1, lineMoves(name)[index - 1].san) : "두기 전 국면"}`;
  }
  if (!game.moves.length) return `${game.start.split(" ")[1] === "w" ? "백" : "흑"}이 둘 차례예요.`;
  if (!ply) return "시작 국면이에요.";
  const { clock } = game.moves[ply - 1];
  return [moveName(ply), ...(mistakeAt(ply) ? ["두기 전 국면"] : []), ...(clock === null ? [] : [`남은 시간 ${clockText(clock)}`])].join(" · ");
}

/** 같은 글을 다시 넣으면 화면 낭독기가 또 읽을 수 있어서, 바뀔 때만 넣어요. */
function write(selector, text) {
  if ($(selector).textContent !== text) $(selector).textContent = text;
}

/** 목록에서 지금 수를 표시해요. Tab으로는 목록마다 한 번만 멈추고, 그 안에서는 화살표 키로 움직여요. */
function markCurrent(buttons, current) {
  const focused = [...buttons].includes(document.activeElement);
  buttons.forEach((button, index) => {
    if (index === current) button.setAttribute("aria-current", "true");
    else button.removeAttribute("aria-current");
    button.tabIndex = index === Math.max(0, current) ? 0 : -1;
  });
  if (focused) buttons[Math.max(0, current)].focus({ preventScroll: true });
}

function drawMoves() {
  const list = $("#moves");
  const buttons = list.querySelectorAll("button");
  markCurrent(buttons, ply - 1);
  const current = buttons[ply - 1];
  if (!current) { list.scrollTop = 0; return; }
  const offset = current.getBoundingClientRect().top - list.getBoundingClientRect().top;
  if (offset < 0 || offset > list.clientHeight - 40) list.scrollTop += offset - list.clientHeight / 2;
}

function drawLines() {
  $("#lines").hidden = !(mistakeAt(ply) && revealed.has(ply));
  $("#lines").dataset.step = step;
  if ($("#lines").hidden) return;
  for (const box of document.querySelectorAll(".sequence")) {
    const name = box.dataset.line;
    const moves = shownMoves(name);
    const list = box.querySelector("ol");
    // 버튼을 다시 만들면 키보드 초점을 잃어서, 수순이 바뀔 때만 만들어요.
    const key = `${game.id} ${ply} ${moves.length}`;
    if (list.dataset.key !== key) {
      list.dataset.key = key;
      list.replaceChildren(...moves.map(({ san }, index) => {
        const item = document.createElement("li");
        const button = Object.assign(document.createElement("button"), { type: "button", textContent: san });
        button.setAttribute("aria-label", moveName(ply + index, san));
        button.onclick = () => play(name, index + 1);
        item.append(button);
        return item;
      }));
    }
    markCurrent(list.querySelectorAll("button"), playing?.name === name ? playing.index - 1 : -1);
    const rest = lineMoves(name).length - SHORT;
    const more = box.querySelector(".more");
    more.hidden = rest <= 0;
    more.textContent = expanded.has(name) ? "접기" : `${rest}수 더 보기`;
    more.setAttribute("aria-expanded", expanded.has(name));
  }
}

/** 노린 의도의 후보를 사람 말로 바꿔요. 타깃의 칸은 실수를 두기 전 국면의 칸이에요. */
function aimText(target, { kind, target: square }) {
  if (kind === "mate") return "체크메이트 위협하기";
  const rank = fenAfter(target - 1).split(" ")[0].split("/")[8 - square[1]].replace(/\d/g, (count) => " ".repeat(count));
  const letter = rank["abcdefgh".indexOf(square[0])].toUpperCase();
  if (letter === "K") return kind === "attack" ? "체크하기" : "체크 막기";
  const name = `${PIECES[letter] ?? "폰"} ${square}`;
  if (kind === "capture") return `상대 ${name} 잡기`;
  if (kind === "attack") return `상대 ${name} 공격하기`;
  return game.moves[target - 1].uci.startsWith(square) ? `공격받는 ${name} 살리기` : `내 ${name} 지키기`;
}

function makeQuestion({ ply: target, aims, hurried }) {
  const form = $("#question").content.cloneNode(true).querySelector("form");
  const { text } = form.elements;
  form.querySelector("legend").after(...aims.map((each, index) => {
    const label = document.createElement("label");
    label.append(Object.assign(document.createElement("input"), { type: "radio", name: "aim", value: index }), ` ${aimText(target, each)}`);
    return label;
  }));
  form.elements.hurried.checked = hurried;
  text.maxLength = MAX_TEXT;
  text.oninput = () => { form.querySelector("[value=written]").checked = true; };
  form.onsubmit = (event) => {
    event.preventDefault();
    const chosen = form.elements.aim.value;
    if (chosen === "written" && !text.value.trim()) {
      write("#reveal-error", "노린 것을 적거나 다른 답을 골라 주세요.");
      text.focus();
      return;
    }
    const answer = chosen === "" ? null : chosen === "written" ? { kind: chosen, text: text.value } : aims[chosen] ?? { kind: chosen };
    reveal({ aim: answer, hurried: form.elements.hurried.checked, slipped: form.elements.slipped.checked });
  };
  form.querySelector(".skip").onclick = () => reveal({ aim: null, hurried: false, slipped: false });
  return form;
}

/** 최선의 수를 보기 전이에요. 자세히 볼 실수면 먼저 물어요. */
function drawQuestion(moment) {
  const early = analysis.state !== "done";
  const asking = Boolean(moment) && moment.order !== null && !answers.has(ply);
  $("#too-early").hidden = !early;
  $("#ask").hidden = !asking;
  $("#reveal").hidden = early || asking;
  if (!asking) return;
  if (!questions.has(ply)) questions.set(ply, makeQuestion(moment));
  const form = questions.get(ply);
  if ($("#ask").firstChild !== form) $("#ask").replaceChildren(form);
}

/** 최선의 수를 보기 전에 한 답과, 본 뒤의 질문이에요. */
function drawThought() {
  const answer = answers.get(ply);
  $("#thought").hidden = !answer;
  if (!answer) return;
  const { aim, hurried, slipped, reason } = answer;
  write("#aim", !aim ? "노린 의도를 답하지 않았어요." : aim.kind === "written" ? aim.text : AIMS[aim.kind] ?? aimText(ply, aim));
  write("#checks", [...(hurried ? ["시간이 부족했어요"] : []), ...(slipped ? ["잘못 눌렀어요"] : [])].join(" · "));
  for (const input of $("#why").elements.reason) input.checked = input.value === reason;
}

function drawPanel() {
  const mistake = mistakeAt(ply);
  const moments = analysis?.moments;
  const picked = pickedMistakes();
  const order = picked.findIndex((moment) => moment.ply === ply);
  $("#panel").hidden = !game.moves.length;
  $("#overview").hidden = ply > 0;
  $("#detail").hidden = ply === 0;
  if (!ply) {
    write("#title", moments ? "자세히 볼 수" : "대국 훑어보기");
    $("#waiting").hidden = Boolean(moments);
    write("#waiting", !analysis || analysis.state === "running"
      ? "분석이 끝나면 자세히 볼 수를 골라 드려요. 그동안 대국을 넘겨 봐도 돼요."
      : "분석이 끝나지 않아서 자세히 볼 수를 고르지 못했어요.");
    return;
  }

  write("#title", moveName(ply));
  const [before, after] = [analysis?.win[ply - 1] ?? null, analysis?.win[ply] ?? null];
  const mine = numbering(ply - 1).white === (color === "white");
  const label = mistake ? "실수" : mine ? "내 수" : "상대의 수";
  write("#change", `${label} · ${before === null || after === null ? "아직 분석하지 않았어요" : `내 승률 ${before}% → ${after}%`}`);
  const moment = moments?.mistakes.find((each) => each.ply === ply);
  write("#reason", moment ? mistakeReason(moment) : moments?.good?.ply === ply ? goodReason(moments.good) : "");
  $("#reason").hidden = !$("#reason").textContent;
  $("#good-llm").hidden = moments?.good?.ply !== ply;

  const lines = mistake && revealed.get(ply);
  $("#steps").hidden = !mistake;
  $("#steps").dataset.step = step;
  // 넓은 화면에서는 최선의 수를 본 뒤의 단계를 한꺼번에 보여줘요.
  for (const section of $("#steps").querySelectorAll("section")) section.hidden = (section.dataset.step === "0") === Boolean(lines);
  $("#pager").hidden = !lines;
  if (!lines) {
    if (mistake) drawQuestion(moment);
    return;
  }
  drawThought();
  const [played, reply] = lineMoves("played");
  const best = lines.best[0];
  write("#summary", `${spoken(played.san)} 대신 ${spoken(best.san)}, 승률 ${mistake.drop}%p 차이예요.`);
  write("#missed", reply ? `상대의 가장 좋은 응수: ${spoken(reply.san)}` : "이 수로 대국이 끝났어요.");
  write("#does", `최선의 수: ${spoken(best.san)}`);
  write("#wrap", !moments ? "분석이 끝나면 자세히 볼 실수를 골라 드려요." : order < 0 ? "자세히 보려고 고른 실수는 아니에요." : `자세히 볼 실수 ${picked.length}개 가운데 ${order + 1}번째예요.`);
  write("#onward", nextPicked() ? "다음 실수" : "자세히 볼 수 목록");
  write("#place", `${step}/${LAST_STEP}`);
  $("#previous").hidden = step === 1;
  $("#following").hidden = step === LAST_STEP;
}

function draw() {
  const focused = document.activeElement;
  drawGraph();
  drawBoard(position());
  drawMoves();
  drawLines();
  drawPanel();
  write("#now", nowText());
  $("#leave").hidden = !playing;
  // 누른 버튼이 사라졌으면 키보드 초점을 제목으로 옮겨요.
  if (focused !== document.body && !focused.checkVisibility()) $("#title").focus();
}

/** 좁은 화면에서 단계를 넘기고, 단계에 맞는 수를 판에 보여줘요. */
function showStep(target) {
  step = target;
  playing = null;
  if (step === 2) play("played", 2); // 상대의 응수예요.
  else if (step === 3) play("best", 1);
  else draw();
}

async function askMistake(target, action, body = {}) {
  try {
    const reply = await fetch(`/api/games/${game.id}/analysis/mistakes/${target}/${action}`, { method: "POST", body: JSON.stringify(body) });
    return await reply.json();
  } catch {
    return { error: NO_SERVER };
  }
}

/** 최선의 수를 받아요. 질문에 한 답이 있으면 함께 보내요. */
async function reveal(answer) {
  const [current, target, found] = [game, ply, revealed];
  if (found.has(target)) { showStep(1); return; }
  write("#reveal-error", "");
  const value = await askMistake(target, answer ? "answer" : "reveal", answer);
  if (game !== current) return; // 다른 대국을 넣었어요.
  if (value.answer) answers.set(target, { ...value.answer, saved: value.answer.reason });
  if (revealed !== found) return; // 다시 분석했어요.
  if (value.best) {
    // 이 실수의 최선의 수가 들어 있어서 서버가 잘라서 보낸 수순이 있을 수 있어요. 앞에서 본 수순을 다시 받아요.
    if (answer) for (const other of found.keys()) refresh(other);
    found.set(target, value);
  }
  if (ply !== target) return; // 기다리는 동안 다른 수로 갔어요.
  if (value.best) showStep(1);
  else write("#reveal-error", value.error);
}

async function refresh(target) {
  const found = revealed;
  const value = await askMistake(target, "reveal");
  if (!game || revealed !== found || !value.best) return;
  found.set(target, value);
  if (ply === target) draw();
}

/** 왜 놓쳤는지 고르면 바로 남겨요. */
function saveReason(reason) {
  const [target, all] = [ply, answers];
  const answer = all.get(target); // `reason`은 고른 이유이고 `saved`는 서버에 남은 이유예요.
  answer.reason = reason;
  write("#why-error", "");
  saving = saving.then(async () => {
    if (!game || answers !== all) return; // 다른 대국을 넣으러 갔어요.
    const value = await askMistake(target, "reason", { reason });
    if (value.answer) answer.saved = reason;
    if (value.answer || answer.reason !== reason) return;
    answer.reason = answer.saved;
    if (!game || answers !== all || ply !== target) return;
    draw();
    write("#why-error", value.error);
  });
}

/** 자세히 볼 실수를 볼 순서대로 알려줘요. */
function pickedMistakes() {
  return (analysis?.moments?.mistakes ?? []).filter(({ order }) => order !== null).sort((a, b) => a.order - b.order);
}

/** 지금 실수 다음에 볼 실수예요. 없으면 undefined예요. */
function nextPicked() {
  const picked = pickedMistakes();
  const index = picked.findIndex((moment) => moment.ply === ply);
  return index < 0 ? undefined : picked[index + 1];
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
  if (!game || !analysis || $("#flow").hidden) return;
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

function goodReason({ gap }) {
  return `유일하게 좋은 수였어요. 다른 수를 뒀으면 승률이 ${gap}%p 이상 낮았어요.`;
}

function momentItem(target, kind, label, reason) {
  const item = document.createElement("li");
  const button = Object.assign(document.createElement("button"), { type: "button", textContent: moveName(target) });
  button.onclick = () => pick(target);
  item.append(button, Object.assign(document.createElement("strong"), { className: kind, textContent: label }), reason);
  return item;
}

function showMoments() {
  const moments = analysis.moments;
  $("#moments").hidden = !moments;
  if (!moments) return;
  const item = (moment) => momentItem(moment.ply, "mistake", `실수 −${mistakeAt(moment.ply).drop}%p`, mistakeReason(moment));
  const picked = pickedMistakes();
  const rest = moments.mistakes.filter(({ order }) => order === null);
  const { good } = moments;
  $("#picked").replaceChildren(
    ...(picked.length ? picked.map(item) : [Object.assign(document.createElement("li"), { textContent: "자세히 볼 실수가 없어요." })]),
    ...(good ? [momentItem(good.ply, "good", "잘 둔 수", goodReason(good))] : []),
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
  $("#review").dataset.state = state;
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
  markMistakes();
  showMoments();
  draw();
}

async function askAnalysis(method, body) {
  const total = game.moves.length + 1;
  let value;
  try {
    const reply = await fetch(`/api/games/${game.id}/analysis`, { method, body: body && JSON.stringify(body) });
    value = await reply.json();
  } catch {
    value = { error: NO_SERVER };
  }
  // 요청이 실패해도 지금까지 그린 그래프는 남겨 둬요.
  return value.state ? value : { win: Array(total).fill(null), mistakes: [], moments: null, done: 0, total, ...analysis, state: "failed", error: value.error };
}

async function analyse() {
  const current = game;
  analysis = null;
  revealed = new Map();
  questions = new Map();
  $("#analysis").hidden = false;
  $("#flow").hidden = false;
  go(ply);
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
    $("#error").textContent = NO_SERVER;
    return;
  } finally {
    $("#begin").disabled = false;
  }
  color = chosen ?? game.color;
  flipped = color === "black";
  analysis = null;
  revealed = new Map();
  answers = new Map();
  hovered = null;
  $("#analysis").hidden = true;
  $("#flow").hidden = true;
  $("#moments").hidden = true;
  $("#list").hidden = !game.moves.length;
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
$("#graph").onclick = () => { if (hovered !== null) pick(hovered); };
new ResizeObserver(() => { if (game) drawGraph(); }).observe($("#graph"));

$("#again").onclick = () => { if (analysis?.state === "running") askAnalysis("DELETE"); game = null; $("#start").reset(); show(false); $("#source").focus(); };
$("#flip").onclick = () => { flipped = !flipped; draw(); };
$("#leave").onclick = leaveLine;
$("#back").onclick = () => go(0);
$("#reveal").onclick = () => reveal();
$("#why").onchange = (event) => saveReason(event.target.value);
$("#why").onsubmit = (event) => event.preventDefault();
for (const notice of document.querySelectorAll(".llm")) notice.textContent = NEED_LLM;
$("#previous").onclick = () => showStep(step - 1);
$("#following").onclick = () => showStep(step + 1);
$("#onward").onclick = () => pick(nextPicked()?.ply ?? 0);
for (const button of document.querySelectorAll(".more")) {
  button.onclick = () => {
    const { line: name } = button.closest(".sequence").dataset;
    if (!expanded.delete(name)) expanded.add(name);
    if (playing?.name === name) play(name, playing.index);
    else draw();
  };
}
for (const button of document.querySelectorAll("[data-go]")) button.onclick = () => move(button.dataset.go);

const fitList = () => { $("#list").open = WIDE.matches; };
WIDE.addEventListener("change", fitList);
fitList();

document.addEventListener("keydown", (event) => {
  if ($("#review").hidden || event.ctrlKey || event.altKey || event.metaKey || event.target.matches("input, textarea")) return;
  if (event.key === "Escape" && playing) { leaveLine(); return; }
  const where = { ArrowLeft: "back", ArrowRight: "next", Home: "first", End: "last" }[event.key];
  if (!where) return;
  event.preventDefault();
  // 초점이 있는 목록을 움직여요. 다른 곳에 있으면 재생하던 수순이나 대국을 움직여요.
  if (event.target.closest("#moves")) playing = null;
  const name = event.target.closest(".sequence ol")?.parentElement.dataset.line;
  if (name && playing?.name !== name) playing = { name, index: 0 };
  move(where);
});
