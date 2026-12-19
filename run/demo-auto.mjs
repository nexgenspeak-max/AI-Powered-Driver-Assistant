#!/usr/bin/env node
// Auto demo: plays the six live-demo steps (slide 20) on the running system by itself.
//   bash run/demo.sh auto          # continuous
//   bash run/demo.sh auto --step   # wait for Enter before each step (to explain to the committee)
//   bash run/demo.sh auto --no-call  # skip step 3 (no real phone call), for rehearsals
//   bash run/demo.sh auto --cancel   # create -> accept -> customer cancels on the way -> Czen tells the driver
//
// Each driver line is injected into the app's chat (dev-say deep link), so it goes through the
// real LLM, tools, business APIs and TTS; only speech recognition is skipped. The script follows
// the agent's own log (logs/demo/launcher.log) to know when Czen has finished each reply and
// when the real phone call to DEMO_CUSTOMER_PHONE has ended. The presenter only answers the phone.
import { spawnSync } from 'node:child_process';
import { closeSync, openSync, readFileSync, readSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { createInterface } from 'node:readline';
import { fileURLToPath } from 'node:url';

const repo = join(dirname(fileURLToPath(import.meta.url)), '..');
const LOG = join(repo, 'logs/demo/launcher.log');
const SIM = (() => { try { return readFileSync(join(repo, 'logs/demo/sim.udid'), 'utf8').trim(); } catch { return 'booted'; } })();
const STEP_MODE = process.argv.includes('--step');
const NO_CALL = process.argv.includes('--no-call'); // rehearse without phoning the customer
const CANCEL = process.argv.includes('--cancel'); // other scenario: the customer cancels while the driver is on the way
const tty = process.stdout.isTTY;
const c = (code, s) => (tty ? `\x1b[${code}m${s}\x1b[0m` : s);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const t0 = Date.now();
const clock = () => `${String(Math.round((Date.now() - t0) / 1000)).padStart(3)}s`;

// ------------------------------------------------------------------ log follower
// One line per event: the "dev room=driver-…" form (the same event is also logged in two other formats).
const EVENT = /INFO llm-orchestrator dev room=driver-\S+ conv=\S+ — DEV ok=\w+ event=(\w+)\s*(.*)$/;
const CALL = /processors\.call_state room=driver-\S+ .*call_state published \| active=(True|False)/;
const ANSI = /\x1b\[[0-9;]*m/g;
const NEAR = /trip-service \w+ .*checking candidates=(\S+)/;
const st = {
  state: 'idle', session: false, lastEvent: 0, tools: [], spokeSince: 0, call: null, callEnded: 0, starts: 0,
  dist: {}, distAt: 0, // distance (m) from the last location the app reported, per pickup/dropoff
};
// Read the log once from the start (quietly) so a session opened before this script is known.
let offset = 0;
let carry = '';
let quiet = true;

function pump() {
  const size = statSync(LOG).size;
  if (size < offset) offset = 0; // log was truncated by a restart
  if (size === offset) return;
  const fd = openSync(LOG, 'r');
  const buf = Buffer.alloc(size - offset);
  readSync(fd, buf, 0, buf.length, offset);
  closeSync(fd);
  offset = size;
  const lines = (carry + buf.toString('utf8')).split('\n');
  carry = lines.pop();
  for (const raw of lines) {
    const line = raw.replace(ANSI, '');
    const m = line.match(EVENT);
    if (m) {
      const [, ev, rest] = m;
      st.lastEvent = Date.now();
      if (ev === 'agent_state') {
        st.state = (rest.match(/new=(\w+)/) || [])[1] || st.state;
        if (st.state === 'speaking') st.spokeSince = Date.now();
      } else if (ev === 'session_start') {
        st.session = true; st.starts += 1; st.state = 'initializing';
      } else if (ev === 'session_close') {
        st.session = false; st.state = 'idle';
      } else if (ev === 'tool') {
        const name = (rest.match(/name=(\w+)/) || [])[1];
        if (name && !quiet) { st.tools.push(name); console.log(c(90, `        ${clock()}  công cụ: ${name}`)); }
      }
      continue;
    }
    const d = line.match(NEAR);
    if (d) {
      st.dist = {};
      for (const [, kind, m] of d[1].matchAll(/(pickup|dropoff):\w+\((\d+)m\)/g)) st.dist[kind] = Number(m);
      st.distAt = Date.now();
      continue;
    }
    const k = line.match(CALL);
    if (k) {
      st.call = k[1] === 'True';
      if (!st.call) st.callEnded = Date.now();
      st.lastEvent = Date.now();
    }
  }
}

async function until(pred, timeoutMs, what) {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) {
    pump();
    if (pred()) return true;
    await sleep(250);
  }
  console.log(c(33, `        ${clock()}  ! quá ${Math.round(timeoutMs / 1000)} s chờ ${what}, đi tiếp`));
  return false;
}

/** Czen has spoken since `mark` and is back to listening with no new event for `quietMs`. */
function replied(mark, quietMs = 1800) {
  return () => st.spokeSince > mark && st.state === 'listening' && Date.now() - st.lastEvent > quietMs;
}

// ------------------------------------------------------------------ actions
function openUrl(query) {
  spawnSync('xcrun', ['simctl', 'openurl', SIM, `driver-app:///(app)/dev-say?${query}`], { stdio: 'ignore' });
}
function demo(args) {
  return (spawnSync('bash', [join(repo, 'run/demo.sh'), ...args], { encoding: 'utf8' }).stdout || '').trim();
}

/** Move the simulator and wait until the server has the new position (the app reports about every 15 s). */
async function moveTo(kind) {
  const mark = Date.now();
  console.log(c(90, `        ${clock()}  ` + demo(['gps', kind]).split('\n').pop() + ', chờ app gửi vị trí mới'));
  if (await until(() => st.distAt > mark && st.dist[kind] <= 150, 35000, `máy chủ nhận vị trí ở điểm ${kind === 'pickup' ? 'đón' : 'trả'}`)) {
    console.log(c(90, `        ${clock()}  máy chủ thấy xe cách điểm ${kind === 'pickup' ? 'đón' : 'trả'} ${st.dist[kind]} m`));
  }
}

async function ensureSession() {
  pump();
  if (st.session) return;
  console.log(c(90, `        ${clock()}  phiên Czen đã đóng, mở lại`));
  const mark = Date.now();
  const starts = st.starts;
  openUrl('open=1');
  await until(() => st.starts > starts, 20000, 'phiên Czen mở');
  await until(replied(mark), 20000, 'Czen chào');
}

async function driverSays(text, { waitTool, timeout = 45000 } = {}) {
  await ensureSession();
  console.log(`        ${clock()}  ${c(36, 'Tài xế:')} “${text}”`);
  const mark = Date.now();
  const nTools = st.tools.length;
  openUrl(`text=${encodeURIComponent(text)}`);
  if (waitTool) await until(() => st.tools.slice(nTools).includes(waitTool), timeout, `công cụ ${waitTool}`);
  await until(replied(mark), timeout, 'Czen trả lời xong');
}

let rl;
async function step(n, title) {
  console.log(`\n${c(1, `Bước ${n}/${CANCEL ? 4 : 6} · ${title}`)}`);
  if (STEP_MODE) {
    rl ??= createInterface({ input: process.stdin, output: process.stdout });
    await new Promise((r) => rl.question(c(90, '        (Enter để chạy) '), r));
  } else {
    await sleep(1500);
  }
}

// ------------------------------------------------------------------ the demo
async function main() {
  console.log(c(1, 'Czen — demo tự động') + c(90, `  (${new Date().toLocaleTimeString('vi-VN')})`));
  if (spawnSync('bash', [join(repo, 'run/demo.sh'), 'status'], { stdio: 'ignore' }).status !== 0) {
    console.log(c(31, 'Hệ thống chưa chạy đủ. Chạy trước: bash run/demo.sh'));
    process.exit(1);
  }
  pump();
  quiet = false;
  st.call = null;
  console.log(c(90, '        ' + demo(['reset'])));
  console.log(c(90, '        ' + demo(['gps', 'far'])));
  spawnSync('xcrun', ['simctl', 'launch', SIM, 'com.david.thesis.driverapp'], { stdio: 'ignore' }); // to the front
  await sleep(1500);
  pump();

  await step(1, 'Điều phối viên tạo chuyến, Czen tự đọc lời mời');
  const mark1 = Date.now();
  const starts = st.starts;
  const trip = spawnSync('node', [join(repo, 'run/demo-trip.mjs')], { encoding: 'utf8', env: process.env });
  if (trip.status !== 0) { console.log(c(31, trip.stderr || trip.stdout)); process.exit(1); }
  console.log(c(90, '        ' + trip.stdout.trim()));
  // A new session, or the one already open, starts reading the offer.
  if (!(await until(() => st.starts > starts || st.spokeSince > mark1, 30000, 'Czen đọc lời mời'))) await ensureSession();
  await until(replied(mark1, 2200), 60000, 'Czen đọc xong chuyến');

  await step(2, 'Nhận chuyến bằng giọng nói');
  await driverSays('Nhận chuyến này nhé', { waitTool: 'confirm_trip' });

  if (CANCEL) {
    await step(3, 'Tài xế đang tới điểm đón thì khách hủy chuyến');
    await ensureSession();
    const markC = Date.now();
    const out = demo(['cancel']);
    console.log(c(90, '        ' + (out || 'hủy chuyến không thành công')));
    await until(replied(markC), 30000, 'Czen báo khách đã hủy');
    await step(4, 'Tài xế hỏi lại lịch: chuyến đã hủy không còn trong lịch');
    await driverSays('Giờ mình còn chuyến nào không?');
    console.log(`\n${c(32, `Xong sau ${Math.round((Date.now() - t0) / 1000)} s.`)} Công cụ Czen đã gọi: ${[...new Set(st.tools)].join(', ')}`);
    rl?.close();
    return;
  }

  await step(3, 'Czen gọi điện thoại thật cho khách');
  if (NO_CALL) console.log(c(90, '        (bỏ qua: --no-call)'));
  else {
  await driverSays('Gọi cho khách báo giúp mình là mình tới trễ khoảng 5 phút nhé', { timeout: 30000 });
  if (st.call !== true && !(await until(() => st.call === true, 8000, 'cuộc gọi bắt đầu'))) {
    // Czen asked to confirm or for the message: answer once.
    await driverSays('Đúng rồi, bạn gọi luôn giúp mình', { timeout: 30000 });
    await until(() => st.call === true, 20000, 'cuộc gọi bắt đầu');
  }
  if (st.call) {
    console.log(`        ${clock()}  ${c(33, '📞 Czen đang gọi tới điện thoại khách — mời nghe máy')}`);
    await until(() => st.call === false, 180000, 'cuộc gọi kết thúc');
    console.log(c(90, `        ${clock()}  cuộc gọi đã kết thúc`));
    await until(replied(st.callEnded || Date.now()), 40000, 'Czen báo kết quả cuộc gọi');
  }
  }

  await step(4, 'Quy tắc 200 m: báo đón khách khi còn cách khoảng 2 km');
  await driverSays('Mình đón khách rồi nhé');
  await moveTo('pickup');
  await driverSays('Mình tới điểm đón rồi, đón khách lên xe rồi nhé');

  await step(5, 'Tới nơi, hoàn thành chuyến');
  await moveTo('dropoff');
  await driverSays('Tới nơi rồi, hoàn thành chuyến giúp mình');

  await step(6, 'Hỏi thu nhập hôm nay');
  await driverSays('Hôm nay mình kiếm được bao nhiêu?');

  const used = [...new Set(st.tools)].join(', ') || 'không ghi nhận';
  console.log(`\n${c(32, `Xong sau ${Math.round((Date.now() - t0) / 1000)} s.`)} Công cụ Czen đã gọi: ${used}`);
  rl?.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
