// `node tools/check_screen.mjs`로 복기 화면을 실제 Chrome에서 눌러 봐요. 스크린샷은 tools/screenshots/에 남아요.
// 서버와 Chrome을 직접 켜고 끝나면 꺼요. 탐색량을 줄여서 분석하니 실수의 개수나 승률은 확인하지 않아요.

import { spawn, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const COACH = join(import.meta.dirname, "..");
const SHOTS = join(import.meta.dirname, "screenshots");
const CHROME = process.env.CHROME ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
const GAME = readFileSync(join(COACH, "positions/games.txt"), "utf8").split("\n").find((line) => line.startsWith("2|")).split("|")[4];
const WRITTEN = `<img src=x onerror="throw 1"> 중앙을\n${"길게".repeat(60)}`;
const KEYS = { Tab: 9, Enter: 13, Escape: 27, End: 35, Home: 36, ArrowLeft: 37, ArrowRight: 39 };

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const started = [];
const failures = [];

/** 프로그램을 켜고, 출력에서 `pattern`이 나오면 그 값을 돌려줘요. */
function start(command, args, pattern) {
  const child = spawn(command, args, { cwd: COACH, env: { ...process.env, PYTHONUTF8: "1" } });
  started.push(child);
  return new Promise((resolve, reject) => {
    let output = "";
    const read = (data) => {
      output += data;
      const match = output.match(pattern);
      if (match) resolve(match[0]);
    };
    child.stdout.on("data", read);
    child.stderr.on("data", read);
    child.on("error", reject);
    child.on("exit", () => reject(new Error(`${command}이(가) 꺼졌어요.\n${output}`)));
    setTimeout(() => reject(new Error(`${command}이(가) 켜지지 않아요.\n${output}`)), 20_000).unref();
  });
}

function check(name, passed, detail) {
  console.log(`${passed ? "ok  " : "FAIL"} ${name}`);
  if (passed) return;
  failures.push(name);
  if (detail !== undefined) console.log(`     ${JSON.stringify(detail)}`);
}

async function connect(port) {
  const tabs = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
  const socket = new WebSocket(tabs.find(({ type }) => type === "page").webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  const waiting = new Map();
  socket.onmessage = ({ data }) => {
    const { id, result, error, method, params } = JSON.parse(data);
    if (id) {
      const { resolve, reject } = waiting.get(id);
      waiting.delete(id);
      if (error) reject(new Error(error.message));
      else resolve(result);
    } else if (method === "Runtime.exceptionThrown") check("화면에서 오류가 나지 않아요", false, params.exceptionDetails.exception?.description);
  };
  let last = 0;
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    waiting.set(++last, { resolve, reject });
    socket.send(JSON.stringify({ id: last, method, params }));
  });

  const run = async (code) => {
    const { result, exceptionDetails } = await send("Runtime.evaluate", { expression: code, returnByValue: true, awaitPromise: true });
    if (exceptionDetails) throw new Error(`${code}\n${exceptionDetails.exception?.description}`);
    return result.value;
  };
  return {
    send,
    run,
    async until(code, seconds = 40) {
      const end = Date.now() + seconds * 1000;
      while (!(await run(code))) {
        if (Date.now() > end) throw new Error(`기다려도 되지 않아요: ${code}`);
        await sleep(100);
      }
    },
    async key(name, times = 1) {
      const key = { key: name, code: name, windowsVirtualKeyCode: KEYS[name] };
      for (let i = 0; i < times; i++) {
        await send("Input.dispatchKeyEvent", { type: "keyDown", ...key, ...(name === "Enter" ? { text: "\r" } : {}) });
        await send("Input.dispatchKeyEvent", { type: "keyUp", ...key });
      }
    },
    /** Tab만 눌러서 `selector`까지 가요. */
    async tabTo(selector) {
      for (let i = 0; i < 60; i++) {
        if (await run(`document.activeElement.matches(${JSON.stringify(selector)})`)) return;
        await this.key("Tab");
      }
      throw new Error(`Tab으로 갈 수 없어요: ${selector}`);
    },
    focus: (selector) => run(`document.querySelector(${JSON.stringify(selector)}).focus()`),
    size: async (width, height) => {
      await send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
      await sleep(200);
    },
    shot: async (name) => {
      const { data } = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
      writeFileSync(join(SHOTS, `${name}.png`), Buffer.from(data, "base64"));
    },
    see: () => run(`(() => {
      const shown = (selector) => [...document.querySelectorAll(selector)].filter((node) => node.checkVisibility());
      return {
        now: document.querySelector("#now").textContent,
        title: document.querySelector("#title").textContent,
        areas: shown("#graph svg, #moves, #board svg, #panel").length,
        arrows: shown(".arrow").map((node) => node.classList[1]).join(" "),
        lines: shown(".sequence").map((node) => node.dataset.line).join(" "),
        steps: shown("#steps section").map((node) => node.dataset.step).join(""),
        focused: document.activeElement !== document.body,
        overflow: document.documentElement.scrollWidth > innerWidth,
      };
    })()`),
  };
}

async function open(page, address, source, color) {
  await page.send("Page.navigate", { url: address });
  await page.until(`document.readyState === "complete" && Boolean(document.querySelector("#start")?.onsubmit)`);
  await page.run(`document.querySelector("#source").value = ${JSON.stringify(source)}; document.querySelector("[value=${color}]").checked = true`);
  await page.focus("#begin");
  await page.key("Enter");
  await page.until(`!document.querySelector("#review").hidden`);
}

async function checkWide(page) {
  let seen = await page.see();
  check("넓은 화면에서 그래프, 수 목록, 판, 오른쪽 칸이 함께 보여요", seen.areas === 4 && !seen.overflow, seen);
  await page.shot("wide-list");

  await page.tabTo("#picked button");
  await page.key("Enter");
  seen = await page.see();
  check("최선의 수를 보기 전에는 내 수만 보여요", seen.arrows === "played" && !seen.lines && seen.steps === "0", seen);
  const mistake = seen.now;
  const aims = await page.run(`document.querySelectorAll("#ask .aims label").length`);
  check("노린 의도의 후보를 3개까지 물어봐요", aims >= 3 && aims <= 6, aims);
  await page.shot("wide-question");

  await page.tabTo("#ask .aims input");
  await page.focus("#ask textarea");
  await page.send("Input.insertText", { text: WRITTEN });
  await page.key("ArrowLeft");
  await page.run(`document.querySelector("#moves button").click(); document.querySelector("#back").click(); document.querySelector("#picked button").click()`);
  const kept = await page.run(`[document.querySelector("#ask textarea").value, document.querySelector("#ask [value=written]").checked]`);
  check("다른 수를 보고 와도 쓰던 답이 남아요", kept[0] === WRITTEN && kept[1], kept);
  await page.tabTo("#ask .primary");
  await page.key("Enter");
  await page.until(`!document.querySelector("#lines").hidden`);
  seen = await page.see();
  check("최선의 수를 보면 두 수순과 모든 단계가 보여요", seen.arrows === "played best" && seen.lines === "played best" && seen.steps === "11234", seen);
  check("누른 버튼이 사라져도 키보드 초점이 남아요", seen.focused, seen);
  const aim = await page.run(`[document.querySelector("#aim").textContent, document.querySelector("#aim").children.length]`);
  check("직접 쓴 답이 그대로 보이고 화면을 깨뜨리지 않아요", aim[0] === WRITTEN && aim[1] === 0 && !seen.overflow, aim);
  check("설명 자리에 LLM 연결 안내가 보여요", await page.run(`document.querySelector("#steps .llm").checkVisibility() && document.querySelector("#steps .llm").textContent.includes("LLM을 연결해 주세요")`));
  await page.run(`document.querySelector("#why [value=threat]").click()`);
  await page.run("new Promise((resolve) => setTimeout(resolve, 300))");
  const why = await page.run(`[document.querySelector("#why").elements.reason.value, document.querySelector("#why-error").textContent]`);
  check("왜 놓쳤는지 답할 수 있어요", why[0] === "threat" && why[1] === "", why);
  await page.shot("wide-revealed");

  const lengths = () => page.run(`[...document.querySelectorAll(".sequence ol")].map((list) => list.children.length)`);
  const before = await lengths();
  check("수순은 처음에 6수까지만 보여요", before.every((length) => length > 0 && length <= 6), before);
  await page.tabTo(".more");
  await page.key("Enter");
  const after = await lengths();
  check("수순을 펼칠 수 있어요", after.some((length) => length > 6), after);

  await page.focus(".sequence[data-line=best] li button");
  await page.key("ArrowRight", 2);
  seen = await page.see();
  check("초점이 있는 수순을 화살표 키로 재생해요", seen.now.startsWith("최선의 수 수순 2/") && seen.arrows === "best", seen);
  await page.shot("wide-playing");
  await page.key("Escape");
  seen = await page.see();
  check("Esc로 수순에서 나와요", seen.now === mistake, seen);
  await page.key("ArrowRight");
  seen = await page.see();
  check("수순에서 나온 뒤에는 화살표 키가 대국을 넘기고, 상대의 수도 볼 수 있어요", !seen.now.includes("수순") && seen.now !== mistake && !seen.lines, seen);

  await page.focus("#moves button[tabindex='0']");
  await page.key("ArrowLeft");
  seen = await page.see();
  check("수 목록에서 화살표 키로 대국을 넘겨요", seen.now === mistake && seen.focused, seen);
}

async function checkNarrow(page) {
  await page.run(`document.querySelector("#back").click()`);
  let seen = await page.see();
  check("좁은 화면에서는 수 목록이 접혀 있어요", seen.areas === 3 && !seen.overflow, seen);
  await page.shot("narrow-list");

  await page.run(`document.querySelector("#picked button").click()`);
  await page.focus("#reveal, #following");
  const steps = [];
  // 넓은 화면에서 이미 최선의 수를 본 실수라서 요약부터 시작해요.
  for (let i = 0; i < 4; i++) {
    seen = await page.see();
    if (i < 3) check(`좁은 화면의 ${i + 1}단계에도 LLM 연결 안내가 보여요`, await page.run(`[...document.querySelectorAll("#steps .llm")].filter((node) => node.checkVisibility()).length === 1`));
    steps.push([seen.steps, seen.lines, seen.arrows].join("|"));
    await page.shot(`narrow-step-${i + 1}`);
    if (i < 3) await page.run(`document.querySelector("#following").click()`);
  }
  const expected = ["11||played best", "2|played|played", "3|best|best", "4||played best"];
  check("좁은 화면에서는 한 단계씩, 단계에 맞는 수순과 화살표를 보여줘요", steps.join() === expected.join(), steps);

  await page.tabTo("#list summary");
  await page.key("Enter");
  await page.tabTo("#moves button");
  await page.key("ArrowRight");
  seen = await page.see();
  check("접힌 수 목록을 키보드로 펼쳐서 수를 골라요", seen.areas === 4 && seen.steps === "", seen);
}

async function checkOthers(page, address) {
  await page.size(390, 844);
  await open(page, address, '[TimeControl "300+0"]\n\n1. f3 { [%clk 0:00:10] } e5 2. g4 { [%clk 0:00:05] } Qh4#', "white");
  await page.until(`document.querySelector("#review").dataset.state === "done"`);
  await page.run(`document.querySelector("#picked button").click()`);
  const asked = await page.run(`(({ hurried, slipped }) => [hurried.checked, slipped.checked])(document.querySelector("#ask form").elements)`);
  check("시간이 거의 없었으면 미리 체크해요", asked[0] && !asked[1], asked);
  check("좁은 화면에서 질문이 넘치지 않아요", !(await page.see()).overflow);
  await page.shot("narrow-question");
  await page.run(`document.querySelector("#ask .skip").click()`);
  await page.until(`!document.querySelector("#lines").hidden`);
  await page.size(1280, 800);
  const played = await page.run(`document.querySelector(".sequence[data-line=played] ol").innerText.trim().split(/\\s+/).join(" ")`);
  check("건너뛰어도 볼 수 있고, 메이트로 끝난 수순도 보여요", played === "g4 Qh4#", played);

  await open(page, address, "r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3", "white");
  const seen = await page.see();
  check("FEN을 넣으면 판만 보여요", seen.areas === 1, seen);
}

const profile = mkdtempSync(join(tmpdir(), "coach-chrome-"));
mkdirSync(SHOTS, { recursive: true });
try {
  const [address, debug] = await Promise.all([
    start("uv", ["run", "python", "-m", "server", "--port", "0", "--no-browser", "--nodes", "60000"], /http:\/\/127\.0\.0\.1:\d+\//),
    start(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "about:blank"], /ws:\/\/127\.0\.0\.1:\d+/),
  ]);
  const page = await connect(debug.split(":").at(-1));
  await page.send("Runtime.enable");
  await page.size(1280, 800);
  await open(page, address, GAME, "black");
  await page.until(`document.querySelector("#review").dataset.state === "done"`);
  await checkWide(page);
  await page.size(390, 844);
  await checkNarrow(page);
  await page.size(1280, 800);
  await checkOthers(page, address);
} catch (error) {
  check("끝까지 확인했어요", false);
  console.log(error.message);
} finally {
  // uv와 Chrome은 다른 프로세스를 또 켜서, 여기서 켠 것의 자식까지 함께 꺼요.
  for (const { pid } of started) if (pid) spawnSync("taskkill", ["/PID", String(pid), "/T", "/F"]);
  rmSync(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
}
console.log(failures.length ? `\n${failures.length}개가 실패했어요.` : `\n모두 통과했어요. 스크린샷: ${SHOTS}`);
process.exit(failures.length ? 1 : 0);
