# Chapter 6. Experiments and Evaluation

This chapter evaluates the prototype described in Chapter 5 against the Given–When–Then acceptance criteria fixed in advance (Table 3.8) and answers the four research questions RQ1–RQ4. The chapter presents only results and observations; the scripts, data and raw results of each measurement are in the source code repository, in the docs/thesis/experiments folder, where the README.md file lists the evidence for each acceptance criterion.

## 6.1. Objectives and Evaluation Matrix

Table 6.1 links each requirement to its research question, criterion, scenario, metric, threshold and results section. The scope of the evaluation does not include a survey of real customers, field measurement of traffic safety, a large-scale comparison of STT, LLM and TTS providers, or load testing on real AWS infrastructure.

**Table 6.1.** Evaluation matrix by requirement

| Requirement | RQ | Criterion | Scenario | Metric | Threshold | Section |
|---|---|---|---|---|---|---|
| NFR-02 Performance | RQ2 | AC-15 | 22 lookup and question-answering utterances (UC01, UC07, UC08, call summary of UC04); UC03 and the calling and messaging part of UC04 not yet measured | P50, P95 latency | P95 ≤ 2 s | 6.4 |
| Speech recognition | RQ3 | AC-19 | 22 utterances, two conditions | Word error rate | Relative comparison | 6.5 |
| Driver FRs | RQ4 | AC-01–AC-08 | UC01–UC09 (pooled sample, not split by use case) | Correct tool; completion | Reported by group | 6.6 |
| NFR-01 Usability | RQ4 | AC-14 | UC01–UC06, UC09 | Checklist of behaviors while driving | 100% of risky actions confirmed | 6.7 |
| NFR-03 Scalability | RQ1 | AC-16 | SC-01, SC-02, SC-03 | P95, error rate by number of sessions | P95 increase ≤ 20%; errors < 1% | 6.8 |
| NFR-04 Resilience | RQ1 | AC-17 | RS-01–RS-05 | Sessions maintained; recovery time | 100% of sessions maintained | 6.9 |
| NFR-05 Security | Compliance | AC-18 | Source code, configuration, logs | Checklist | 100% of items passed | 6.10 |
| Customer flow (FR-K) | RQ4 | AC-10, AC-11 | Customer-side tests | Pass rate of test cases | Pass / fail | 6.11 |
| FR-T07 Stop ordering | RQ4 | Supplementary | 600 simulated datasets | Gap to optimum | Reported | 6.11 |
| FR-O01, FR-O02 | Compliance | AC-13 | Session metrics, daily report | Pass rate of test cases | Pass / fail | 6.11 |

## 6.2. Experimental Environment

The data come from four sources: two latency measurement runs on 15 November 2026, before and after fixing the filler phrase mechanism (Section 6.4); logs of conversation sessions carried out by the author, mainly on 5 and 6 September 2026 (Sections 6.5 and 6.6); the automated test suites of the services; and controlled experiments in a local simulated environment (Sections 6.8 and 6.9). All sessions used internal test accounts and trips; phone numbers were masked.

### 6.2.1. Conversation Measurement Environment

Table 6.2 gives the measurement configuration; gpt-5.6-luna is a model in the GPT family. In the two latency measurement runs on 15 November 2026, the speaker was a "virtual driver": a program that joins the LiveKit room as the driver app and plays Vietnamese utterances read by a synthetic voice. The first run comprised 12 sessions with 120 turns; the second run, after the filler phrase fix, comprised 20 sessions with 200 turns. Each session had 10 turns, taken from 22 lookup and question-answering utterances (trip schedule, earnings, how to use the app, call summary) used in rotation; no utterance placed a call, sent an SMS or changed a trip's status. All turns were kept, including slow ones.

**Table 6.2.** Conversation measurement environment

| Component | Configuration |
|---|---|
| Real-time Conversational Communication Service | Runs on the development machine, connects to LiveKit Cloud over WebRTC |
| Backend services | Run locally (Section 5.6.2) |
| Speaker | Two runs on 15 November 2026: virtual driver playing a Vietnamese synthetic voice. Earlier runs: the author reading on a real device or an emulator |
| AI models | LLM gpt-5.6-luna; STT Google chirp_3 (vi-VN); TTS ElevenLabs eleven_v4_turbo in the two runs on 15 November 2026, Google vi-VN-Chirp3-HD-Kore in earlier runs. In the conversation measurement runs, only TTS had a fallback provider configured (Google); the LLM fallback was tested separately with a simulated provider (RS-05, Section 6.9) |
| Data | Internal test accounts and trips |

### 6.2.2. Simulated Environment for Load Testing and Fault Injection

Scalability and resilience were evaluated on one development machine (Apple M4 Pro, 14 cores, 48 GB RAM), with external components simulated: a fault injection server in place of the business services (returning 503, hanging or refusing connections); STT, LLM and TTS simulators with fixed latencies of 0.3 / 0.8 / 0.2 s; the open-source LiveKit server running in Docker together with 1, 2 or 4 real agent processes; and a load generator playing the role of drivers. Because the simulated latencies are fixed, any change in latency with the number of sessions comes from the system under test itself. The scripts and run commands are in the docs/thesis/experiments folder of the source code repository.

## 6.3. Metric Definitions

**Response latency** is the time from when the agent detects that the driver has finished speaking to when the agent starts playing the first audio, whether that is the answer or a filler phrase, exactly as in the Then column of AC-15 (P50, P95); per-stage latency is used to analyze bottlenecks (Table 6.4). **Word error rate** is WER = (S + D + I) / N, where S, D and I are the numbers of words substituted, deleted and inserted relative to a reference utterance of N words. **Tool call accuracy**: a turn is correct when the tool name belongs to the expected set, the main parameters are correct and no call causes a business error. **Business task completion rate**: a turn is completed when the request achieves the result in the Then column of the corresponding criterion (Table 3.8) on the first attempt, judged by the state of the backend data rather than by the spoken answer. **Scalability** is measured by the relative increase in P95 and in the session error rate with the number of concurrent sessions; **resilience** is measured by the proportion of sessions that do not end abnormally under fault injection and by the time until new sessions are served after a replica is stopped.

The data processing rules were fixed in advance: conversation metrics are computed per turn; outliers are kept; percentiles are computed by linear interpolation; rates are given with 95% Wilson confidence intervals. A criterion is considered "passed" when it meets the threshold in Table 3.8, and is marked "small sample" when the sample size is smaller than planned.

## 6.4. Performance Results

This section checks the performance requirement NFR-02 (criterion AC-15) and answers research question RQ2. Latency was measured in two runs on 15 November 2026. The first run failed; after the cause was found and the filler phrase mechanism was fixed, the second run passed narrowly. Each run has three measures: measure A is the AC-15 measure; measure B is the time to the actual answer, ignoring the filler phrase; measure C is taken from the virtual driver's side, including round-trip network transmission, and is therefore an upper bound on the wait the driver perceives.

**First run: failed.** Over 120 turns, measure A had a P50 of 1.83 s and a P95 of 2.58 s; 87 turns (72.5%) were within the 2 s threshold (Table 6.5). In the design at that time, the filler phrase was sent by a separate speak command at the 2 s mark. The logs show that this mechanism had almost no effect: the LiveKit platform plays only one utterance at a time, so the filler phrase was queued behind the answer, which was still waiting for the LLM, and was canceled when the answer started. Of the 33 times the filler phrase was triggered, 25 were canceled in this way.

**Fix round.** The filler phrase was moved into the answer stream itself, following the pattern LiveKit recommends for playing a short phrase early. If the LLM has not yet generated any output 1.6 s after the driver finishes speaking, the agent opens the answer with the filler phrase and pushes it to TTS immediately, then continues with the content when the LLM output arrives (Section 5.3.2). The 1.6 s mark was chosen so that the audio of the filler phrase, which needs about 0.2 s to synthesize, would arrive before the 2 s mark.

**Second run: passed narrowly.** Table 6.3 presents the results after the fix.

**Table 6.3.** Response latency after the filler phrase fix (seconds; 15 November 2026; 200 turns in 20 sessions)

| Measure | How measured | n | P50 | P90 | P95 | Max | Turns ≤ 2 s |
|---|---|---|---|---|---|---|---|
| A (AC-15) | Agent detects the driver has finished speaking → first audio of the agent | 200 | 1.79 | 1.92 | 1.99 | 2.22 | 190/200 (95.0%) |
| B | Sum of the three stages up to the actual answer | 173 | 2.27 | 2.68 | 2.90 | 3.88 | 41/173 (23.7%) |
| C | Virtual driver finishes playing the utterance → receives first audio | 200 | 2.82 | 3.13 | 3.36 | 3.61 | 2/200 (1.0%) |

Measure B is available for only 173 turns, because in the remaining 27 turns the tool read out the result itself and the logs could not separate the three stages.

**Table 6.4.** Per-stage latency within one turn (seconds; second run; n = 173)

| Stage | P50 | P95 | Remark |
|---|---|---|---|
| End-of-utterance detection | 0.97 | 1.22 | Almost entirely the time waiting for STT to return the final result of the utterance |
| LLM generates first token | 1.11 | 1.69 | Attributable to the LLM provider |
| TTS to first audio | 0.18 | 0.21 | Negligible |

![P50 P95 latency chart before and after the filler phrase fix|h=8](thesis_screenshots/H6_1_latency.png)

**Figure 6.1.** P50 and P95 response latency: measure A before and after the filler phrase fix; measures B and C after the fix (15 November 2026)

**AC-15 passed narrowly after one fix round:** the P95 of measure A was 1.99 s against the 2 s threshold, and 190 of 200 turns (95.0%) were within the threshold. The remaining ten turns exceeded it slightly, from 2.01 to 2.22 s. Four observations follow.

First, the pass is due to the filler phrase, not to faster answers. The filler phrase was played in 89 of 200 turns (44.5%). The time to the actual answer (measure B) did not decrease: P50 2.27 s, P95 2.90 s. In turns with a filler phrase, the driver hears "Đợi mình một chút…" (Give me a moment…), which lasts about 1.2–1.4 s, before hearing the content, so the content arrives later than without the filler phrase.

Second, the safety margin is extremely narrow. The P95 was only 0.01 s below the threshold; another measurement run, with a slightly slower network or provider, could exceed the threshold.

Third, no single stage exceeded the threshold on its own, but the first two stages together already consumed the entire budget. End-of-utterance detection and the LLM's first token each took about 1 s at the median. The length of the first stage was not caused by an overly long silence timeout: the agent waits for only 0.25–0.55 s of silence, and the rest is the time the STT provider takes to return the final result of the utterance. Both large stages are therefore attributable to external AI providers. The filler phrase also cannot rescue a turn in which the first stage alone already exceeds 1.6 s, because the LLM has not yet started running at that point. The short silence timeout also has a cost: in the second run, 24 of the virtual driver's 200 utterances were split into two turns because the agent closed the turn at a pause in mid-utterance (224 turns recorded for 200 utterances). For these utterances, measure A is still recorded only once for the whole utterance, so Table 6.3 has exactly 200 values.

Fourth, the wait the driver perceives is longer than measure A. The clock of measure A starts when the agent detects that the driver has finished speaking, that is, some time after the driver actually stops talking; measure C includes this interval and the network transmission, giving a P50 of 2.82 s.

**Comparison of three measurement runs.** Table 6.5 places the two runs of 15 November 2026 next to the run of 5–6 September 2026, when the prototype still had the intent-based shortcut branch (removed under ADR-02, Section 4.2.2). The September run differs in design, speaker and utterance set, so it is used for reference only; the original logs of this run were not retained, and the figures for the shortcut branch (P50 0.21 s over 167 turns) are not used as results because they cannot be re-checked (Section 6.13). The LLM's first-token time in the two later runs was clearly shorter, even though the model name was the same; the thesis could not determine the cause.

**Table 6.5.** Comparison of three latency measurement runs by measure A (seconds)

| Measurement run | Design and speaker | n | P50 | P95 | Turns ≤ 2 s | LLM first token P50 / P95 | End-of-utterance detection P50 / P95 |
|---|---|---|---|---|---|---|---|
| 5–6 September 2026 (reference only, cannot be re-checked) | Shortcut branch still present, only turns through the LLM counted; read by the author | 174 | 1.54 | 3.75 | 69.5% | 1.25 / 2.49 | 0.94 / 1.70 |
| 15 November 2026, first run | All turns through the LLM; filler phrase by a separate speak command at the 2 s mark; virtual driver | 120 | 1.83 | 2.58 | 72.5% | 1.04 / 1.32 | 0.95 / 1.23 |
| 15 November 2026, second run | All turns through the LLM; filler phrase in the answer stream at 1.6 s; virtual driver | 200 | 1.79 | 1.99 | 95.0% | 1.11 / 1.69 | 0.97 / 1.22 |

## 6.5. Speech Recognition Results

This section measures the word error rate (criterion AC-19) and answers research question RQ3. The set of 22 utterances (trip lookup, confirmation, calling and messaging customers, addresses with house numbers, times) was read once in each condition, with the same device and microphone; in condition B, car cabin noise was played from another device so that the echo canceler would not filter it out. The recognized text was normalized for digits and punctuation and then compared with the reference utterance.

**Table 6.6.** Word error rate by acoustic condition (one reader, one pass per condition)

| Condition | Utterances / words | S / D / I | WER |
|---|---|---|---|
| A — Quiet | 22 / 192 | 1 / 5 / 0 | 3.1% |
| B — Simulated car cabin noise | 22 / 192 | 3 / 5 / 6 | 7.3% |
| Difference B − A | Same utterance set | +2 / 0 / +6 | +4.2 percentage points |

![WER chart for conditions A and B|h=8](thesis_screenshots/H6_2_wer.png)

**Figure 6.2.** Word error rate in the quiet condition and the simulated car cabin noise condition

With noise, the word error rate more than doubled because of increased insertion and substitution errors, including substitutions of meaning-bearing words, such as "thu nhập" (earnings) becoming "phim Nhật" (Japanese film), and wrong digits in addresses; deletion errors (such as dropped short function words) did not change. In this sample, recognition is still usable for short commands but its reliability decreases. The thesis does not retrain the recognition model (Section 1.5.3).

## 6.6. Functional Correctness Results

This section evaluates the driver's functional requirements (AC-01 to AC-08) and answers research question RQ4. Table 6.7 reports the results of manually grading a sample of turns from the 5–6 September 2026 logs according to the definitions in Section 6.3.

**Table 6.7.** Tool call accuracy and business task completion rate (one grader, 43 turns in 13 sessions, logs of 5–6 September 2026)

| Grading result | Turns | Rate |
|---|---|---|
| Correct tool, completed on the first attempt | 32 | 74.4% |
| Correct tool, completed after self-correction | 5 | 11.6% |
| Wrong tool or wrong parameter | 6 | 14.0% |
| Total | 43 | 100% |

The correct tool selection rate was 37/43 = 86.0% (95% Wilson confidence interval: 72.7%–93.4%); the proportion of turns completed on the first attempt was 32/43 = 74.4% (59.8%–85.1%). Because the sample size is small, the confidence intervals are still wide and the business groups cannot yet be compared; the incorrect turns were concentrated in customer calls and earnings lookups (Table 6.8). The E-INTENT errors in UC04 arose from the since-removed shortcut branch; the test test_spoken_intent confirms that a question about how to call a customer no longer triggers the call tool. Separate figures for UC03, UC05 and UC06 would require a labeled evaluation round with at least two graders (Section 6.13).

**Table 6.8.** Classification of errors observed in the graded sample (43 turns; one turn may carry several codes)

| Code | Error group | Example | Suspected stage | Count |
|---|---|---|---|---|
| E-INTENT | Correct recognition, wrong action chosen | Asking how to call a customer became a call command | Shortcut branch (removed) | 4 |
| E-PARAM | Correct tool, wrong parameter | "Tháng vừa rồi" (Last month) returned today's earnings | Context, LLM | 2 |
| E-UX | Completed but hard to follow while driving | Address cut off; message with wrong meaning | Prompt, TTS | 3 |
| E-CONFIRM | Replied but did not call the tool | "Vâng" (Yes) but executed only when asked again | Action awaiting confirmation | 2 |
| E-STT | Proper name recognized incorrectly | "NexGen Speak" became "Nick Jan Speed" | STT, noise | 2 |
| E-API | Correct tool but API error | Outside the sample: SMS returned 503 on 6 September 2026 (Table 5.2) | Messaging Service | 0 |

## 6.7. Usability Results

This section checks the usability requirement NFR-01. Table 6.9 presents the checklist of behaviors while driving used for AC-14.

**Table 6.9.** Checklist of behaviors while driving

| No. | Criterion | UC | Result |
|---|---|---|---|
| 1 | Core tasks require no screen touches | UC01–UC04 | Passed (sample) |
| 2 | One main idea per utterance (median 44 characters, 93% ≤ 120 characters, n = 2,638) | UC01, UC03 | Passed |
| 3 | Risky actions are confirmed | UC05, UC06 | Passed |
| 4 | No data stated without a source | UC01, UC08 | Passed (sample) |
| 5 | Silence triggers a prompt, then the session ends | UC09 | Passed |
| 6 | Error messages contain no technical information | UC04, UC09 | Failed (11 October 2026); passed after fix (13 October 2026) |

"Passed (sample)" in Table 6.9 and Table 6.12 means that the item has so far been checked only on sample sessions. On 11 October 2026, the quantitative part of AC-14 passed (100% of risky actions had a confirmation step) but the checklist passed only 5/6, because the error message shown when a customer call failed contained technical information: "Kiểm tra trip-service (:8002) và SIP_TRUNK_ID." (Check trip-service (:8002) and SIP_TRUNK_ID.). The defect lay in a text string in four calling tools, not in the architecture. Following the build–evaluate loop (Peffers et al., 2007), this string was changed to "Bạn thử lại sau ít phút nhé." (Please try again in a few minutes.), and the change was verified by test_call_error_message and RS-04 (20/20). The re-check on 13 October 2026 passed 6/6, so AC-14 **passed after one fix round**. This is a design checklist, not yet a user study (Section 6.13).

## 6.8. Scalability Results

This section checks the scalability requirement NFR-03 (criterion AC-16), which is one half of research question RQ1. Scalability was evaluated at the conversation session level (SC-01, SC-02, Table 6.10): each load level lasted 90 s; SC-01 used one agent replica with 1–40 sessions; SC-02 used two and four replicas with 20 and 40 sessions.

The load test at the business API level (SC-03, 11 October 2026) serves only as a reference and is not used to assess AC-16. The Trip and Dispatch Service had no failed requests up to 100 virtual users; at 200 virtual users, 7.95% of requests failed, but the database simulator was already saturated at the 100-virtual-user level (106–113% CPU), while the service at that level used only 19–28% of one CPU core. The test therefore could not measure the load limit or the auto-scaling capability of Lambda and DynamoDB; the full figures are in the source code repository.

**Table 6.10.** Concurrent conversation sessions (13 October 2026, simulated AI providers)

| ID | Replicas | Sessions | Served | Turns | Latency P50 / P95 (s) | Session join P50 / max (s) | Peak RAM (MB) |
|---|---|---|---|---|---|---|---|
| SC-01 | 1 | 1 | 1/1 | 13 | 1.53 / 1.54 | 0.42 / 0.42 | 1,315 |
| SC-01 | 1 | 5 | 5/5 | 62 | 1.51 / 1.52 | 1.27 / 1.37 | 2,820 |
| SC-01 | 1 | 10 | 10/10 | 115 | 1.50 / 1.51 | 1.37 / 1.44 | 4,965 |
| SC-01 | 1 | 20 | 20/20 | 208 | 1.50 / 1.51 | 1.44 / 1.61 | 7,173 |
| SC-01 (extended) | 1 | 40 | 40/40 | 337 | 1.50 / 1.51 | 1.53 / 1.80 | 10,139 |
| SC-02 | 2 | 20 | 20/20 | 221 | 1.50 / 1.51 | 0.89 / 1.53 | 8,599 |
| SC-02 | 2 | 40 | 40/40 | 394 | 1.50 / 1.51 | 1.22 / 1.90 | 11,375 |
| SC-02 | 4 | 20 | 20/20 | 229 | 1.50 / 1.51 | 0.48 / 1.51 | 10,062 |
| SC-02 | 4 | 40 | 40/40 | 419 | 1.50 / 1.51 | 0.47 / 1.77 | 13,309 |

P95 did not increase with the number of sessions (1.54 s at 1 session, 1.51 s from 20 to 40 sessions) and every session was served, so AC-16 (P95 increase of no more than 20%, session errors below 1%) **passed in the simulated environment**. Adding replicas shortened the session join time (20 sessions: P50 fell from 1.44 s to 0.48 s when going from 1 to 4 replicas) because each replica keeps an idle process ready; this is consistent with the multi-replica tactic of AC-16 (Table 3.8). Memory is the main limiting resource: each added session increased RAM by about 150–430 MB depending on the load level (an average of 225 MB going from 1 to 40 sessions, but about 380–430 MB in the first ten sessions), while the agent's peak CPU rose by only about 9% of one core per session. With a 1-vCPU, 2 GB Fargate task (Table 5.5), one replica can therefore hold only about 2–3 sessions: one session already used 1,315 MB, and 5 sessions needed 2,820 MB. Auto-scaling should be based on memory or on the number of sessions. The results do not yet reflect load capacity on AWS (Section 6.13).

## 6.9. Resilience Results

This section checks the resilience requirement NFR-04 (criterion AC-17), which is the other half of research question RQ1. Table 6.11 summarizes the fault injection results (Section 6.2.2); each fault type was repeated 20 times (RS-05: 30; RS-03: 10). A turn "passes" when the error does not escape the tool as an exception and the agent reports that the action could not be performed; for RS-01, when a failure to write the record does not let an exception escape into the conversation; for RS-05, when an answer is still received from the fallback provider.

**Table 6.11.** Fault injection results (RS-01, RS-02, RS-04, RS-05 on 11 October 2026; RS-03 on 13 October 2026; CI = 95% Wilson confidence interval)

| ID | Injected fault | Expected | Turns passed (CI) | Time to finish handling the fault | Passed |
|---|---|---|---|---|---|
| RS-01 | Call Records Service refuses connections | Session unaffected | 20/20 (84–100%) | Median 4.01 s (2 retries) | Passed |
| RS-01 | Call Records Service returns 503 | Same as above | 20/20 (84–100%) | Median 4.02 s | Passed |
| RS-02 | Business service returns 503 | Error reported; session continues | 20/20 (84–100%) | < 0.01 s | Passed |
| RS-02 | Business service hangs | Same as above | 20/20 (84–100%) | Median 8.01 s (8 s timeout) | Passed |
| RS-02 | Business service refuses connections | Same as above | 20/20 (84–100%) | < 0.01 s | Passed |
| RS-03 | SIGKILL of a replica with an active session (two replicas) | Other replica serves new sessions | New 10/10 (72–100%); running 0/10 | New session served after a median of 0.1 s, max 0.4 s | Partially passed |
| RS-04 | Messaging channel returns an error | Reports that the message could not be sent | 20/20 (84–100%) | < 0.01 s | Passed |
| RS-04 | Call initiation returns an error | Reports that the call could not be made | 20/20 (84–100%) | < 0.01 s | Passed (technical details exposed, Section 6.7) |
| RS-05 | Primary LLM returns an error immediately | Switch to fallback | 30/30 (89–100%) | First token 1.05 s (baseline 1.00 s) | Passed |
| RS-05 | Primary LLM hangs | Same as above | 30/30 (89–100%) | First token 6.00 s (5 s timeout + 1 s fallback) | Passed (budget exceeded) |

In the 200 component-level fault injection turns, no turn let an exception escape into the conversation flow; this result confirms the non-risk NR-1 (Table 4.12) and matches the real failure on 6 September 2026, when SMS returned 503 and the session still continued (Table 5.2). The area for improvement is that when a hang occurs, the driver must wait until the timeout expires (8 s for the business API; 6 s for the primary LLM), a wait that exceeds the 2 s budget of NFR-02. These are the two tradeoff points TP-2 and TP-3 in Table 4.12: shortening the timeout would increase false error reports when the network is slow.

In RS-03 (two replicas), each turn abruptly stopped the replica serving a session and then immediately opened a new session; the new session was always served by the remaining replica (Table 6.11). In contrast, the sessions running on the stopped replica were all lost (0/10) because LiveKit does not reassign sessions automatically. The recovery path at the application layer (when the driver reopens the assistant, the token-issuing API reassigns an agent; sequence diagram S2, Table 4.9) has not been measured end to end. In an additional turn with no replica left, a session opened during that time was still not served within 30 s after the new replica had finished starting. The system therefore needs at least two replicas, and AC-17 **partially passed** for RS-03.

## 6.10. Security Results

This section checks the security requirement NFR-05. Table 6.12 presents the security checklist used for AC-18.

**Table 6.12.** Security checklist

| No. | Check | Result |
|---|---|---|
| 1 | Login JWTs are issued only by the Identity Service | Passed |
| 2 | Secrets are not in the source code | Passed |
| 3 | Logs contain no tokens or passwords | Passed |
| 4 | Logs contain no full phone numbers | Failed (11 October 2026); passed after fix (13 October 2026) |
| 5 | The agent does not access the database (CON-01) | Passed |
| 6 | Customer location is taken only from trip data | Passed (sample) |

On 11 October 2026, the checklist passed only 5/6 because the logs recorded full phone numbers (2,352 times in 5 of the agent's 19 scanned log files and 10 times in the Trip and Dispatch Service log), so AC-18 **failed**. This was an implementation defect: the limit-exposure tactic (Table 3.8) had been chosen but had not been applied at the logging layer. Afterwards, phone numbers were masked directly in the shared log formatter of the agent and the five Node.js services (0888123798 became 0888xxx798), and the change was verified by test_log_phone_mask and verify:logger. The re-check on 13 October 2026 recorded 0 full numbers in 5,335 DEBUG lines, so AC-18 **passed after one fix round**. Twilio events in the channel-events table still contain phone numbers because these are business data, accessible only to the Messaging Service (CON-02).

## 6.11. Results for the Customer Flow, Operations Monitoring and Stop Ordering

Table 6.13 gives the automated test results used for AC-10, AC-11 and AC-13; the name of each test case is in the README.md file of the evidence folder.

**Table 6.13.** Results of the customer-side and operations monitoring test cases

| Group | What is checked | Result |
|---|---|---|
| Customer calls initiated by the driver | Correct mode; no dialing when the trip is missing | Passed |
| Agent talks with the customer | Correct opening; no invented arrival time or price; summary sent to the driver | Passed |
| Recording customer requests | Saves extra-waiting-time requests and notes; sends a summary | Passed |
| Session metrics (FR-O01) | Latency, filler phrases, tools, HTTP errors, fallback | Passed |
| Daily report (FR-O01) | Number of sessions, mean/P95 latency, tools, failed APIs, graded sample | Passed |
| Report on real data (FR-O01, FR-O02) | 5 days with data (30 August–10 September 2026) from call records | Passed |
| Sending SMS to the customer (FR-C03, FR-K03, AC-11) | Correct content, correct customer; 09… becomes +84…; reports an error on failure | Passed at test level |
| Querying records by date | Conversion to Vietnam time, UTC day boundaries | Passed |

In the run of 15 November 2026, after the filler phrase fix, the agent passed 741/741 unit test cases. The tool selection evaluation with the real model (25 October 2026) passed 276/276 turns (23 utterances × 12 runs); earlier runs helped fix two defects in tool ordering and default parameter values. The customer call guard layer (7 situations × 3 runs) was correct in 20/21 turns: no ambiguous utterance triggered a call, and the only incorrect turn asked again about a request that was already clear. The customer flow works correctly within the scope of testing, but these results do not indicate how satisfied real customers are.

**Quality of stop ordering (FR-T07).** The nearest-neighbor heuristic combined with 2-opt (Section 5.4.4) was compared with the optimal solution obtained by exhaustive search, under the same pickup-before-drop-off constraint. The comparison used 600 datasets (200 datasets for each problem size of 2, 3 and 4 trips) randomly generated in a 15 km × 15 km area around the center of Ho Chi Minh City. The cost is straight-line distance × 1.3, and the baseline is the "as listed" order.

**Table 6.14.** Quality of stop ordering compared with the optimal solution (13 October 2026, 200 datasets per row)

| Trips (stops) | Equal to the optimal solution | Mean gap | Maximum gap | As listed: mean gap | Mean computation time |
|---|---|---|---|---|---|
| 2 (4) | 171/200 (85.5%) | 1.2% | 46.7% | 22.9% | 0.004 ms |
| 3 (6) | 108/200 (54.0%) | 3.7% | 37.6% | 41.3% | 0.004 ms |
| 4 (8) | 80/200 (40.0%) | 6.3% | 49.5% | 62.2% | 0.007 ms |

No dataset violated the pickup-before-drop-off constraint. A few cases were up to about 50% longer than optimal because the heuristic became trapped in a local minimum; with at most 8 stops, exhaustive search can be used (taking a few milliseconds). Arrival times on real roads have not been measured.

## 6.12. Synthesis and Discussion by Research Question

Table 6.15 summarizes the results for each acceptance criterion.

**Table 6.15.** Summary of results by acceptance criterion

| Requirement | Criterion | Main result | Status |
|---|---|---|---|
| NFR-02 Performance | AC-15 | Before the filler phrase fix: P95 2.58 s (n = 120). After the fix: P50 1.79 s, P95 1.99 s (n = 200), 95.0% of turns ≤ 2 s; filler phrase in 44.5% of turns; time to the actual answer did not decrease (P95 2.90 s) | Passed after one fix round (narrowly) |
| Speech recognition | AC-19 | WER 3.1% (quiet), 7.3% (noise); 1 reader, 22 utterances | Measured (small sample) |
| Driver FRs | AC-01–AC-08 | Correct tool 37/43 (86.0%; CI 72.7–93.4%); completed on the first attempt 32/43 (74.4%; 59.8–85.1%) | Measured (small sample) |
| NFR-01 Usability | AC-14 | 100% of risky actions confirmed; checklist 5/6, 6/6 after fix | Passed after one fix round |
| NFR-03 Scalability | AC-16 | P95 1.54 s (1 session), 1.51 s (20 sessions); 100% of sessions served up to 40 sessions; RAM increases by 150–430 MB per session | Passed (simulated environment) |
| NFR-04 Resilience | AC-17 | 200/200 component-level turns; hangs cause 6–8 s delays; RS-03: new sessions 10/10, running sessions lost | Passed at the component level; partially passed when a replica is stopped |
| NFR-05 Security | AC-18 | 5/6 (logs contain phone numbers); 6/6 after masking numbers | Passed after one fix round |
| Customer flow (FR-K) | AC-10, AC-11 | Customer call and SMS tests passed (Table 6.13); SMS not yet delivered to Vietnamese subscribers (Section 6.13) | Passed at test level |
| FR-O01, FR-O02 | AC-13 | Tests passed; report built on real data for 5 days (interface illustrated in Figure C.15) | Passed |
| FR-A01, FR-Q02 | AC-09, AC-12 | Functional testing on a real device by the author: saying the wake word opens a session just as pressing the button does; the driver receives the dispatcher's trip offer (Section 5.5, Figure 4.5). Correct wake and false wake rates not yet measured | Passed (testing on a real device) |
| FR-T07 Stop ordering | Supplementary | 1.2–6.3% longer than optimal; as listed 22.9–62.2% (Table 6.14) | Measured (simulation) |

**RQ1 – Does the microservices architecture provide scalability and resilience?** Yes, at the component level and in the simulated environment: 200/200 fault injection turns did not break the conversation flow and P95 did not increase as the number of sessions rose from 1 to 40 (Table 6.10, Table 6.11). The limitations are that running sessions are lost when a replica is stopped, hangs last 6–8 s and the results have not been verified on AWS with real AI providers.

**RQ2 – What level does response latency reach and which component dominates it?** After the filler phrase fix, over 200 turns, the P50 to the first audio was 1.79 s and the P95 was 1.99 s, narrowly passing the 2 s threshold; 95.0% of turns were within the threshold (Table 6.3). Before the fix, the P95 was 2.58 s. This pass comes from the filler phrase, played in 44.5% of turns; the time to the actual answer still had a P50 of 2.27 s and a P95 of 2.90 s. Latency is dominated by two stages in almost equal measure: end-of-utterance detection (P50 0.97 s) and the LLM's first token (P50 1.11 s) (Table 6.4). Both are attributable to external AI providers: the first stage is almost entirely the time for STT to return the final result of the utterance, and the second stage is the LLM's time (sensitivity points SP-1, SP-2, risk R-1, Table 4.12). The decomposition into services is not the cause: with simulated AI providers, latency did not change as the number of sessions increased (Table 6.10).

**RQ3 – How does the word error rate change with noise?** It rose from 3.1% to 7.3%, owing to an increase in insertion and substitution errors (Section 6.5); with one reader and 22 utterances, this is only a trend.

**RQ4 – What are the correct tool selection rate and the business task completion rate, and which errors are common?** Over 43 turns, the correct tool was chosen in 86.0% of turns and 74.4% were completed on the first attempt, although the confidence intervals remain wide because of the small sample size. The main errors were choosing the wrong action (E-INTENT, from the removed shortcut branch), passing wrong parameters (E-PARAM) and replying without executing (E-CONFIRM) (Table 6.8). The results are consistent with the observation of Yao et al. (2024) that tool-calling agents still lack stability, and reinforce the decision to use two-step confirmation for risky actions.

**Comparison with published benchmarks.** Table 6.16 places the results next to the standard benchmarks in Section 2.9.1 for positioning only, because the tasks, languages, sample sizes and calculation methods differ.

**Table 6.16.** Position of the thesis results relative to published benchmarks

| Aspect | Thesis | Published benchmark | Differences to note |
|---|---|---|---|
| Business task completion | 74.4% completed on the first attempt; 86.0% correct tool (43 turns) | τ-bench: GPT-4o completes fewer than 50% of tasks; pass^8 below 25% in the retail domain (Yao et al., 2024) | τ-bench counts by multi-turn task; the thesis by turn |
| Single-turn tool selection | 276/276 (23 utterances × 12 runs) | BFCL: strong models are good at single turns, weak at multiple steps (Patil et al., 2025) | Single utterances, read-only tools |
| Response latency | To first audio: P50 1.79 s, P95 1.99 s; to the actual answer: P50 2.27 s | Moshi: 160 ms theoretical, 200 ms in practice (Défossez et al., 2024); natural turn-taking 0–200 ms (Stivers et al., 2009) | Moshi is full-duplex and has no tool calls |
| Vietnamese word error rate | 3.1% (quiet); 7.3% (noise) | Whisper large-v2 on FLEURS Vietnamese: 10.3% (Radford et al., 2023) | FLEURS is multi-topic; the thesis has 22 short in-domain utterances, 1 reader |

The completion rate is higher than that of τ-bench partly because it is counted per turn; in multi-step tasks, E-CONFIRM and E-PARAM errors would accumulate. The latency of the cascaded processing pipeline is about one order of magnitude higher than that of full-duplex models (P50 1.79 s to the first audio, 2.27 s to the actual answer, compared with about 0.2 s); this is the trade-off a cascaded pipeline makes in exchange for the ability to replace each processing stage (Section 2.9.1). A WER lower than that of Whisper on FLEURS is not enough to conclude that the recognition stage is better.

## 6.13. Threats to the Validity of the Results

The limitations are analyzed according to the four types of validity threats of Wohlin et al. (2012), together with the measures applied and the remaining risks.

**Internal validity.** The latency figures come from two runs on the same day (120 and 200 turns), with one test account, one machine and one network path. The 1.6 s filler phrase mark was chosen after the results of the first run and of an 8-turn trial run were already known, so the second run is a re-check after the fix, not an independent measurement. With the P95 only 0.01 s below the threshold, the measurement needs to be repeated on another day. Before the first run, the agent's measurement clock had a defect: in turns where the tool read out the result itself, the source code restarted the timer just before speaking, so the logs recorded about 0.2 s instead of the actual wait time and the P95 was biased low (2.23 s). The defect was fixed on the same day and all figures in Tables 6.3–6.5 for 15 November 2026 were taken after the fix; the figures of the defective run are kept in the source code repository for comparison. The 5–6 September 2026 measurement run may have suffered from the same defect in similar turns, but the original logs are no longer available, so this cannot be re-checked. Tool call accuracy was assessed by one grader (who knew the expected results beforehand) according to criteria fixed in advance; the remaining risk is grader bias. The detailed grading sheet is missing the rows of one of the 13 sessions (lost when the data were copied to the grading file); the turns of this session are counted only in the total of 43 turns. The next evaluation round needs at least two independent graders and an inter-rater agreement coefficient.

**External validity.** Load testing and fault injection were run on one machine with simulated AI providers; Lambda cold starts, API Gateway limits, replica scaling on Fargate and rate limits of real AI providers have not been observed (Section 5.6.1). The results are tied to the STT, LLM and TTS configuration at the time of measurement (Table 6.2), and the simulated noise does not represent every car cabin. The latency measurement runs used a synthetic voice, which articulates more clearly and evenly than real speakers; they included only lookup and question-answering utterances and ran on a test account with no trips that day, so the returned data were minimal. The latency of turns that place calls, send SMS or change a trip's status, as well as that of real speakers in a car cabin, has not been measured on the current design. SMS has so far been checked only with a simulated Twilio: Vietnamese carriers accept international SMS only from registered sender names and message templates (Twilio, n.d.), and a real sending test on 12 October 2026 was rejected with error code 21612, so AC-11 is assessed only at test level. English conversation is supported only at the functional level; its accuracy and latency have not been measured. The services were measured while running locally on Node.js 26.10, whereas the Lambda configuration uses the nodejs20.x runtime (Table 5.1), so performance on AWS may differ.

**Construct validity.** Response latency measures the conversational experience, not traffic safety in the field (Section 2.9.1). The AC-15 measure starts counting from when the agent detects that the driver has finished speaking, so it is lower than the wait the driver actually perceives; the client-side measurement (measure C, Table 6.3) was about 1 s higher at the median. This measure also counts the filler phrase as a response, so passing AC-15 does not mean the driver receives the answer content within 2 s. In addition, the checklist of behaviors while driving (Table 6.9) measures the design's compliance with principles and does not replace a user study. The webhooks receiving events from Twilio (Section 5.4.3) do not yet verify the X-Twilio-Signature header, so forged events could enter the channel-events table; Table 6.12 could not measure this risk because it used a simulated Twilio.

**Conclusion validity.** Each load test level and each latency measurement configuration was run only once, so the variability between runs could not yet be estimated. With small sample sizes (22 utterances; 43 graded turns), the thesis reports confidence intervals, notes "small sample" and does not claim differences when confidence intervals overlap. The scripts are in the docs/thesis/experiments folder of the source code repository; the data processing rules are given in Section 6.3.

## Chapter Summary

All 19 acceptance criteria (Table 6.15) have been evaluated; AC-09 (wake word) and AC-12 (dispatcher offers a trip to the driver) passed in functional testing on a real device, with no quantitative measurement yet of correct wake and false wake rates. Resilience and scalability passed at the component level, in the simulated environment; two implementation defects in usability and log security were fixed, and the affected checks passed on re-check. Response latency (AC-15) failed in the first measurement run (P95 2.58 s) and passed narrowly after the filler phrase fix (P95 1.99 s), but the time to the actual answer did not decrease; in addition, RS-03 passed only partially (running sessions lost when a replica is stopped) and AC-11 has so far passed only at test level.
