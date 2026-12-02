# Chapter 5. Implementation

This chapter presents how the design in Chapter 4 is realized as a prototype: the technologies and the organization of the source code (Sections 5.1 and 5.2), the conversation service (Section 5.3), the five business services (Section 5.4), the driver app (Section 5.5), the AWS infrastructure together with the actual deployment status (Section 5.6), a table mapping each design decision to its location in the source code (Section 5.7), and the demonstration videos together with the installation and operation documents (Section 5.8). The chapter describes only the implementation aspects that affect the evaluation results in Chapter 6; the remaining details are in the source code repository.

## 5.1. Technologies Used

The technologies are chosen according to the role of each architectural layer (Table 5.1). The STT, LLM and TTS providers are declared through configuration (Section 5.3.4), so they can be changed without modifying the architecture.

**Table 5.1.** Technologies used by architectural layer

| Layer | Technology | Role |
|---|---|---|
| Client | React Native (Expo), TypeScript, Tamagui; React (Vite) | Driver app; admin console |
| AI conversation | Python, LiveKit Agents | STT, LLM with tool calls, TTS |
| Microservices | Node.js 20, TypeScript, Express, serverless-http | Business services, running locally and on Lambda |
| Real-time communication | LiveKit Cloud (WebRTC, SIP); Twilio (SIP trunk, SMS) | Conversation rooms; outbound calls to the telephone network |
| Maps | Goong Maps API; Google Maps Platform | Addresses, routes, ETA, distance matrix |
| Data | Amazon DynamoDB; Redis (optional) | Business data; short-term cache |
| Knowledge retrieval | LlamaIndex, Markdown handbook | Answering questions about how to use the app |
| Infrastructure as code | AWS SAM, CloudFormation, Docker | Defining and deploying AWS resources |

## 5.2. Source Code Organization

The source code is in the GitHub repository https://github.com/nexgenspeak-max/AI-Powered-Driver-Assistant (tag thesis-final) and is organized as a single code repository (monorepo). The src/backend folder contains six services: llm-orchestrator, identity-service, external-api-service, external-channel-service, call-records-service and ops-service, which are, respectively, the Real-time Conversational Communication Service, the Identity Service, the Trip and Dispatch Service, the Messaging Service, the Call Records Service and the Operations Monitoring Service. The src/frontend folder contains the driver app (driver-app, written in React Native), the admin console (admin-panel) and the monitoring console (super-admin-panel). The src/e2e folder contains the end-to-end tests, and the infra folder contains the infrastructure as code. Each Node.js service shares one codebase between two entry points: an Express server when running locally and a Lambda function when running on AWS.

## 5.3. Implementation of the Real-time Conversational Communication Service

### 5.3.1. Session Initialization and Room Classification

The agent classifies the session by the room's name and metadata (Table 4.8), then loads the corresponding tool set in both language packs. Room names with the old "trip" prefix are still accepted for backward compatibility. For a driver session, the agent registers the session, plays a fixed greeting, preloads the context and then asks what the driver needs (sequence diagram S2).

### 5.3.2. Turn Processing and Filler Phrases

Every utterance is passed to the LLM together with the set of tools allowed for the session type. The intent recognition module does not call tools; it only assigns labels, which are used to remove leftover text fragments at the end of a sentence and to recognize an utterance that agrees to an action awaiting confirmation. The intent-based shortcut branch (calling a tool directly, without going through the LLM) was used in the measurement run of 5–6 September 2026 and has been removed from the source code. The filler phrase (Section 4.6.2) is implemented directly in the response stream. The agent wraps the LLM's text stream; if no token has arrived 1.6 s after the driver finishes speaking, it inserts the filler phrase at the beginning of the stream and pushes it to TTS immediately, following the pattern that LiveKit recommends for playing a short sentence early. The first implementation sent the filler phrase with a separate speak command at the 2 s mark. Because LiveKit plays only one sentence at a time, this filler phrase was queued behind the pending answer and was almost never played; after the first measurement run on 15 November 2026, it therefore ceased to be the main mechanism (Section 6.4). The code still keeps this separate speak command as a backup at the 1.8 s mark; in the second measurement run, it was triggered 40 times and canceled 39 times. Filler phrases are filtered out of the conversation history sent to the LLM so that the model does not imitate them.

Because a call to the customer cannot be undone, in addition to the two-step confirmation mechanism, the system also has a blocking layer. This layer was added after the utterance "Ok.", which was a reply to a different topic, triggered a call in a test session on 18 October 2026. With this layer, the customer call tool runs only when the driver has just clearly stated the intent to call or has just agreed to the pending action; the pending action is canceled after 30 s or when the driver changes the topic. The driver can cancel the call with the Czen button; in agent-call mode, the cancel command is sent over a separate data channel.

### 5.3.3. Calling Business APIs

All data operations go through a single API call module. This module applies the timeouts in Table 4.9, attaches the service token and logs the processing time. The agent does not connect directly to the database (CON-01) and confirms to the driver only after the API returns success. Table 5.2 illustrates a turn on 6 September 2026 in which sending an SMS failed but the session still continued; this turn was slow mainly because of the LLM's time to first token.

**Table 5.2.** An actual turn in which the driver asks to text the customer while the SMS sending service fails

| Stage | Data in the log |
|---|---|
| Speech recognition | "Nhắn cho khách là 15 phút nữa tôi đến đón." (Text the customer that I will pick them up in 15 minutes.); end of utterance detected after 1.54 s |
| LLM | Chooses the SMS sending tool; first token after 3.48 s |
| Business API call | SMS could not be forwarded; code 503 returned after 1.31 s |
| Error handling in the tool | Catches the HTTP error, logs it, returns a predefined sentence |
| Speech synthesis, session continues | "Không thể gửi tin nhắn lúc này. Vui lòng thử lại." (Unable to send the message right now. Please try again.); first audio after 0.17 s |

Questions about how to use the app are answered with the answer_app_faq tool. This tool retrieves the relevant passage from the Markdown handbook with LlamaIndex and then summarizes it into one sentence; the vector index is automatically rebuilt when the handbook changes.

### 5.3.4. AI Provider Abstraction Layer and Fallback

The STT, LLM and TTS providers are instantiated from configuration through a common factory function. When there is a fallback provider, the provider chain is wrapped with the LiveKit Agents FallbackAdapter. Each STT and LLM attempt waits at most 5 s; a failing provider is marked unavailable, the request is passed to the next provider and the event is logged.

Before being passed to TTS, the answer generated by the LLM is normalized into a spoken form, while the version displayed in the app is kept unchanged. Phone numbers are read digit by digit, amounts of money are converted to words, and abbreviations, units, times and vehicle license plates are converted according to a pronunciation dictionary file. For example, "30A-123.45" is read as "ba mươi a, một hai ba, bốn năm" (thirty A, one two three, four five). This step is placed before every TTS provider, so the primary voice and the fallback voice read the same way.

The current configuration uses ElevenLabs (model eleven_v4_turbo, Southern female voice "Kiều Linh") as the primary TTS and Google TTS as the fallback. The latency measurement run of 15 November 2026 (Section 6.4) used this configuration; the remaining measurements in Chapter 6 were performed earlier, when the primary TTS was Google (Table 6.2). The assistant keeps a serious tone when reporting errors, confirming operations and reading amounts of money and phone numbers, as well as in sessions with customers.

### 5.3.5. Silence Handling and Session End

The agent handles silence according to Table 4.9; the 15 s threshold is raised to 60 s when the driver turns off the microphone to type text. The record and summary are sent to the Call Records Service with a timeout of 10 s and a limited number of retries; an error while sending does not interrupt the session (sequence diagram S6).

### 5.3.6. Session Quality Metrics

Each session has its own metrics collector, which serves the daily operations report (FR-O01) and records the latency of each turn, HTTP calls, filler phrases, fallback switches, errors and tool results. The aggregate (number of turns, mean, P50, P95, tools and errors by name, number of fallbacks) and the per-turn latencies are sent along with the record, so the P95 of the whole day is computed directly over all turns of that day.

## 5.4. Implementation of the Backend Services

### 5.4.1. Trip and Dispatch Service

This service holds the master copy of the trip data and also initiates voice sessions and calls (Table 5.3).

**Table 5.3.** API groups of the Trip and Dispatch Service serving the assistant

| Group | Purpose |
|---|---|
| Voice sessions; context | Issue LiveKit tokens, register and end sessions; preload trips, earnings, settings |
| Trips; incidents | Look up trips, update status, offer trips; report customer no-shows and incidents, extend waiting time |
| Calls, messages | Call the customer, end background calls, look up the latest call, send SMS |
| Earnings, status, reminders | Earnings today and by period; turn trip acceptance on/off; create reminders |

Statuses that require the driver to be on site (arrived at the pickup point, picked up, completed) are recorded only when the driver's latest GPS position is no more than 200 m from the pickup point (for the completed status, the distance is measured to the drop-off point instead). This rule is applied even when the agent updates the status on behalf of the driver. Outside this radius, the API returns code 409 together with the remaining distance; only the customer call operation is still allowed.

The service also reminds the customer when the driver is about to arrive. If the driver has turned this option on and has just entered the chosen radius (500 m to 3 km, default 1 km) around the first stop of the optimized route, the service opens a background call to the customer (once per trip); if the customer does not answer, it calls again at most twice, 60 s apart.

Voice calls are made through LiveKit Cloud SIP and the Twilio SIP trunk. At the time of evaluation, SMS could not yet be delivered to Vietnamese subscribers because the sender name had not been registered (Section 6.13). New trip notifications are played directly in the open voice room, or are stored temporarily and played when the driver opens the assistant.

### 5.4.2. Identity Service

The Identity Service implements sequence diagram S1 (Section 4.5.1). The driver's settings, including the default customer call mode, are stored in a separate table and are included in the session context.

### 5.4.3. Messaging Service, Call Records Service and Operations Monitoring Service

The Messaging Service sends SMS through Twilio and receives webhooks reporting delivery status and incoming messages; the webhook endpoints do not require a JWT, while all other APIs do. Events are fully written before the webhook is answered, because on Lambda a task that runs after the response has been sent may be stopped midway.

The Call Records Service stores records in a separate DynamoDB table (Table 5.4); queries by date use a secondary index and pagination.

**Table 5.4.** Structure of a call record

| Field | Meaning |
|---|---|
| call_id; caller | Session ID (primary key); driver's phone number |
| started_at, ended_at, duration_seconds; record_date | Start time, end time, duration; date in Vietnam time |
| turns | The speaking turns: speaker role, content, time |
| summary | Summary generated by the LLM when the session ends |
| stt_provider, llm_provider, llm_model | Provider and model used |
| mode, metrics; ttl | Session type, session metrics (Section 5.3.6); automatic deletion time |

The Operations Monitoring Service, intended only for the system administrator, periodically checks the health of the services and provides logs, agent configuration and daily reports to the monitoring console. The report module implements sequence diagram S7 (Section 4.5.7), uses the LLM to grade a sample of answers chosen at random but fixed per day, and reads records from the Call Records Service instead of from CloudWatch Logs. On the monitoring console, the "Báo cáo ngày" (Daily report) section shows the metric groups, the answers graded as wrong and the 7-day trend (Figure C.15, Figure C.16). The data in the two figures come from a test account on 18 October 2026; they are for illustration only and are not used for the evaluation in Chapter 6. Even so, the answers graded as wrong helped detect and fix two real bugs.

### 5.4.4. Map Service Integration

In the backend, only the Trip and Dispatch Service calls the external map services (Figure 4.1). The driver app loads only the base map layer directly from Goong (flow ㉕, Table E.1); address search, directions and the distance matrix all go through the backend (flow ㉓), which has adapters for both Goong and Google Maps Platform. In the experiments, the system used Goong.

The map integration serves four functions: (1) finding and normalizing addresses; (2) retrieving the route and traffic conditions when a trip is created, stored with the trip for the get_trip_traffic tool (FR-T07); (3) ordering the stops to visit according to the road distance matrix (nearest-neighbor heuristic followed by 2-opt improvement), with the pickup point of each trip always placed before its drop-off point, and caching the resulting order, which is updated according to the GPS position and shared by the stop card, the Trips tab and the assistant (get_optimal_route, suggest_next_stop, UC16); (4) displaying the map and directions in the app (Figure 5.1c), while the voice assistant does not read turn-by-turn directions (Section 3.5).

Map service errors do not stop the business operations (NFR-04). When the matrix cannot be obtained, the visiting order is computed by straight-line distance with an assumed speed of 25 km/h and labeled as an estimate. When directions cannot be obtained, the navigation API returns code 502, but the trip is still created. The quality of the visiting order is evaluated in Table 6.14; the accuracy of the estimated time of arrival on real roads has not been measured.

## 5.5. Implementation of the Driver App

The driver app implements the design in Section 4.8 under the Czen brand; the screen codes in the captions (D, A, S) match the screen flow diagram in Figure 4.13. Figure 5.1 shows the landing screen, the home page (with the map and the next-stop card) and the Trips tab with the optimized route.

![Figure 5.1|row=4.6](../../design/screens/driver/D01_landing.jpg;../../design/screens/driver/D04_home_map.jpg;../../design/screens/driver/D06_trips.jpg)

**Figure 5.1.** Driver app: (a) D01 landing screen, (b) D04 home page with map, (c) D06 Trips tab with optimized route

Figure 5.2 records a real trip acceptance by voice. The full-screen trip offer sheet has the estimated fare, a 30 s countdown ring and two buttons, "Từ chối" (Decline) and "Nhận chuyến" (Accept trip) (Figure 5.2a). The time limit was raised from 20 s to 30 s because joining the voice room before the assistant read out the trip sometimes took 10–16 s. The assistant reads out the trip and the driver accepts by voice (Figure 5.2b). When the driver reports having arrived at the pickup point while still 1.9 km away, the system rejects the report under the 200 m rule (Figure 5.2c). The chat panel has an input bar consisting of a microphone button and the Czen button; the driver taps the Czen button to start or end a session.

![Figure 5.2|row=4.6](../../design/screens/driver/D20_trip_offer_sheet.jpg;../../design/screens/driver/D21_accept_trip_by_voice.jpg;../../design/screens/driver/D21c_rule_200m.jpg)

**Figure 5.2.** Accepting a trip by voice: (a) D20 trip offer sheet, (b) D21 the assistant reading out the trip and the driver accepting by voice, (c) the 200 m rule rejecting an arrival report made while the driver is still far from the pickup point

The assistant settings screen allows the driver to choose the language, the default customer call mode and the customer reminder radius. The wake word is recognized on the device with the Vosk library; when the wake word is recognized, the app opens a session in the same way as when the driver taps the Czen button.

The two web pages share the driver app's color palette (Figure 5.3). On the dispatcher console, the dispatcher filters trips by status, assigns drivers and sends offers. On the monitoring console, the system administrator views each turn of a session: the speech, the request sent to the LLM, the tools called and the latency per stage. The other interface screenshots are presented in Appendix C.

![Figure 5.3|row=7.4](../../design/screens/dispatcher/A02_trip_board.jpg;../../design/screens/sysadmin/S08_traces.jpg)

**Figure 5.3.** Web pages: (a) A02 dispatcher's trip board, (b) S08 conversation and prompt on the monitoring console

## 5.6. Deployment on AWS

### 5.6.1. Infrastructure as Code

Each service has its own infrastructure-as-code stack in the infra folder and is deployed independently (Table 5.5). API Gateway forwards all paths to the Express application, so adding a new API does not require changing the template. Secret parameters are loaded from an environment file outside the code repository (NFR-05).

**Table 5.5.** AWS resources by stack

| Stack | AWS resources | Requirements |
|---|---|---|
| identity-service | API Gateway; Lambda; DynamoDB accounts, driver-settings | NFR-03, NFR-05 |
| external-api-service | API Gateway REST, WebSocket; Lambda; DynamoDB trips, ws-connections | NFR-02, NFR-03 |
| external-channel-service | API Gateway; Lambda; DynamoDB channel-events (TTL 90 days) | NFR-04 |
| call-records-service | API Gateway; Lambda; DynamoDB call-records (date index) | NFR-04, FR-O01 |
| ops-service | API Gateway; Lambda; DynamoDB daily-reports; EventBridge Scheduler 00:15 | FR-O01, NFR-04 |
| llm-orchestrator | ECR; ECS on Fargate (1 vCPU, 2 GB), outbound connections only | NFR-02, NFR-03, NFR-04 |
| frontend | Amazon S3 (static admin console and monitoring console) | FR-Q, FR-S |

**Deployment status at the time of evaluation.** The infrastructure code has been fully written, but the experimental prototype has not yet run on the full AWS architecture: the AWS account check on 13 October 2026 recorded only the DynamoDB tables of the development environment (774 call records), two old-version Lambda stacks and no ECS cluster. In the experiments, the services and the agent ran on the development machine, so the results in Chapter 6 reflect the architecture and the source code, not yet the behavior of Lambda, API Gateway and Fargate (Section 6.13).

### 5.6.2. Development and Test Environment

In the experiments, the Node.js services ran locally with Express on the DynamoDB tables of the development environment; the agent ran locally and connected to LiveKit Cloud. Secret keys are stored in a .env file outside the code repository, and the repository includes a sample file for reproducing the environment. The main configuration table is in the file docs/thesis/supplement/cau_hinh_va_tai_lap.md in the source code repository. Running the system end to end requires at least the Identity Service, the Trip and Dispatch Service, the agent and the driver app; the Twilio SIP trunk is needed only when making phone calls.

## 5.7. Mapping Between Design and Implementation

Table 5.6 maps the design decisions in Chapter 4 to their implementation locations in the source code, serving as the basis for localizing faults in Chapter 6.

**Table 5.6.** Mapping between design decisions and implementation

| Design decision | Implementation (path in the code repository) |
|---|---|
| The agent only calls APIs (CON-01) | llm-orchestrator/app/services/backend_api.py |
| Session initialization, greeting, preloading; token issuance, room reuse (S2) | llm-orchestrator/app/agent/session.py, voicebot/processors/prefetch.py; external-api-service/src/routes/voice.ts |
| A single LLM stream (ADR-02); filler phrases in the response stream | llm-orchestrator/app/voicebot/processors/spoken_intent.py, intent_classify.py, turn_filler.py |
| AI provider fallback | llm-orchestrator/app/providers/__init__.py, fallback.py |
| Components of the conversational agent (Section 4.6.1, Figure 4.10) | llm-orchestrator/app/; the location of each component is recorded in docs/diagrams/gen_drawio_agent.py |
| Session classification and tool sets | session.py; voicebot/locales/{vn,en}/agent.py |
| Trip offers (S4); customer calls in three modes (S5) | external-api-service/src/services/dispatchService.ts, callService.ts, telephony/livekit.ts |
| Call records (S6); queries by date | llm-orchestrator/app/services/conversation_service.py; call-records-service/src/services/recordService.ts |
| Login, JWT (S1) | identity-service/src/routes/auth.ts |
| Wake word | driver-app/src/features/assistant-wakeword/wakeWordService.ts |
| Answering frequently asked questions | The answer_app_faq tool; llm-orchestrator/app/rag/, llm-orchestrator/requirements/knowledge/ |
| Session metrics; voice provider events | llm-orchestrator/app/services/session_metrics.py; external-channel-service/src/services/events/ |
| Daily operations report (S7) | ops-service/src/services/reports/; super-admin-panel/src/pages/ReportsPage.tsx |
| AWS infrastructure | infra/<service>/sam.yaml, infra/llm-orchestrator/cfn.yaml, infra/deploy-all.sh |
| Interface and screen flow for each user group (Section 4.8) | design/ (README.md, screenshots, screen flow diagrams); view on Figma: https://www.figma.com/design/LpzMSR0au7GgBAxSu5NkZ7 |

## 5.8. Demonstration Videos and Installation and Operation Guides

Table 5.7 links to the videos and documents accompanying the thesis. The demonstration video was recorded on the real system, including a real phone call to the customer, and covers a complete trip. In it, the driver registers and turns on trip acceptance, the dispatcher creates a trip, the assistant reads out the trip and the driver accepts it by voice; the video then shows questions and answers, navigation, the assistant calling the customer on behalf of the driver, the pickup and drop-off of the customer and finally the dispatcher console and the monitoring console. In the recording, the questions to the assistant were typed instead of spoken. The real voice interaction demo video supplements this point: the student speaks directly to the assistant on the driver app, the assistant answers and makes a real phone call to the customer, and the subtitles in the video are taken from the system's conversation log. Only the driving segments (simulated GPS position) are fast-forwarded and the waits between turns are cut; within each question–answer turn, the latency is kept unchanged. The user guide video goes through each of the driver's operations. The video on installing and running the system was recorded in the exact order of the document docs/SETUP_AND_RUN.md, with the commands actually run on the machine and their real output. It covers the tools to install, the source code, dependencies, the environment file and the DynamoDB tables. It then shows starting each service with the launcher, checking service health and the JWTs exchanged between services, the monitoring console and the dispatcher console at startup, the driver app in the iOS Simulator and a smoke-test assistant session together with the session's record; it ends with stopping the system. Secret keys and passwords are masked in the video. The document docs/SETUP_AND_RUN.md also contains the table creation commands and a troubleshooting table for common issues; the recording scripts and timestamps of the videos are in the file docs/video/README.md. The four videos are published on YouTube as unlisted videos for online viewing; the original of each video is stored in the docs/video folder of the source code repository.

**Table 5.7.** Demonstration videos and installation and operation guides

| Document | Main content | Link |
|---|---|---|
| Video 1. System demonstration (13 minutes) | A complete trip on the real system: driver registration, creating and offering a trip, accepting the trip by voice, questions and answers, navigation, calling the customer, completing the trip; dispatcher console and monitoring console | https://youtu.be/icUE5bAgQas |
| Video 2. User guide (10 minutes) | The driver's main operations: accepting trips, questions and answers, the 200 m rule, navigation and customer reminder calls, earnings; dispatcher console and monitoring console | https://youtu.be/2lrMi-UO1QY |
| Video 3. Installing and running the system (6 minutes) | Tools, source code, dependencies, environment file; DynamoDB tables; starting each service with the launcher and checking health; monitoring console (6/6 services running) and dispatcher console; driver app in the iOS Simulator; smoke-test assistant session and record; stopping the system | https://youtu.be/asnaeHi93qI |
| Video 4. Real voice interaction demo (8 minutes) | The driver speaks directly to the assistant: turning trip acceptance on and off; accepting a trip by voice; questions and answers; the system automatically makes a customer reminder call when the driver is 1 km away; the 200 m rule; the assistant makes a real phone call to the customer; completing the trip, earnings; dispatcher console and call records | https://youtu.be/fMdNHyvYEnI |
| Interface design and screen flow | 43 screens of the driver app, the dispatcher console and the monitoring console together with the screen flow diagrams of the four user groups (Section 4.8) | https://www.figma.com/design/LpzMSR0au7GgBAxSu5NkZ7 |
| Installation and operation guide | Environment setup (Node.js, Python, external service keys); creating DynamoDB tables and test accounts; commands to start each service; monitoring console showing the health of all services | https://github.com/nexgenspeak-max/AI-Powered-Driver-Assistant/blob/master/docs/SETUP_AND_RUN.md |

## Chapter Summary

The prototype has implemented the design decisions in Chapter 4: six services, the driver app and a conversational agent shared by the app and phone calls (Table 5.6). The AWS infrastructure code has been written, but at the time of evaluation the prototype still ran on the development machine, not yet on the full AWS architecture (Section 5.6.1). This limitation is taken into account when interpreting the results. Chapter 6 evaluates the prototype against the requirements in Chapter 3.
