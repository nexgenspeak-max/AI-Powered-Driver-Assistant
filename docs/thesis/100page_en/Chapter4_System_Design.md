# Chapter 4. System Design

This chapter moves from the requirements in Chapter 3 to the design, in the following order: the requirements that drive the architecture (Section 4.1); the two main architectural decisions, each recorded together with the alternatives considered (Section 4.2); the overall architecture and the division into services (Sections 4.3 and 4.4); seven main flows in the form of sequence diagrams (Section 4.5); the detailed design of the conversation service, including the design of the conversational agent and the two connection channels, WebRTC and SIP (Section 4.6); the mechanisms for each non-functional requirement (Sections 4.7 and 4.8); and the self-assessment of the architecture (Sections 4.9 and 4.10). Each architectural decision is written up as an Architecture Decision Record (ADR) consisting of the context, the alternatives, the decision and the consequences.

## 4.1. Architectural Drivers

Architectural drivers are the set of requirements and constraints that have a decisive influence on the structure of the system (Bass et al., 2021). Table 4.1 summarizes the drivers derived from Chapter 3; the tactic corresponding to each non-functional requirement (Table 3.8) is given in parentheses. In the table and throughout the chapter, the "agent" is the conversational agent developed in this thesis on top of the open-source LiveKit Agents library, not a ready-made assistant product; the design of the agent is presented in Section 4.6.1.

**Table 4.1.** Architectural drivers

| Type | ID | Content | Influence on the architecture |
|---|---|---|---|
| Functional | FR-T, FR-C, FR-K | Carry out business operations through tool calls, in the app and over phone calls | Separate business logic from the conversational agent (Section 4.6.1); both channels share the same business logic |
| Functional | FR-Q, FR-S, FR-O | Dispatching; monitoring, daily report | The admin console shares the same API; a separate, read-only monitoring service |
| Non-functional | NFR-02 | P95 latency ≤ 2 s | Long-running agent; context preloading (control resource demand) |
| Non-functional | NFR-03 | Scale with the number of sessions | The agent and the API scale independently (increase resources, multiple replicas) |
| Non-functional | NFR-04 | The session does not stop when a supporting service or the AI fails | Fault isolation (graceful degradation); provider fallback (redundant spare) |
| Non-functional | NFR-05 | Centralized identity, protection of secrets | A single identity service; separate permissions for each service (authenticate actors) |
| Non-functional | NFR-01 | Confirmation of risky operations; tools by session type | Session classification and session state (task model, system model) |
| Constraint | CON-01 to CON-04 | The agent only calls APIs; separate data; JWT issued by Identity; logs tagged with the room ID | Mandatory service boundaries |
| Environment | Project context | External STT, LLM, TTS and communications; small team, low cost | Managed cloud services, pay-per-use |

## 4.2. Architectural Decisions

### 4.2.1. Choice of Architectural Style

The decision in this section is labeled ADR-01.

**Context.** The system has two kinds of workload: the conversational agent, which runs for long periods, holds audio connections and uses AI libraries written in Python; and fast, stateless business APIs that are called by the app, the admin console and the agent alike.

**Alternatives.** (A) monolith; (B) modular monolith; (C) microservices, in which the agent and each business capability are separate services; (D) pure serverless, that is, every component is a function run on demand (Function as a Service, FaaS). Table 4.2 evaluates the four alternatives; the table does not consider NFR-01 because the tactics for this requirement lie in the agent and do not depend on the architectural style (Section 3.4.3).

**Table 4.2.** Evaluation of the architectural alternatives against the non-functional requirements

| Requirement | (A) Monolith | (B) Modular monolith | (C) Microservices | (D) Pure serverless |
|---|---|---|---|---|
| NFR-02 Performance | Partial: resource contention | Partial | Met: the agent runs in a container and the API is separate | No: execution time limit, cold starts |
| NFR-03 Scalability | No: the whole application is replicated | No | Met: independent replication | Partial: a long-running agent does not suit FaaS |
| NFR-04 Resilience | No: one failure stops everything | Partial: code-level isolation | Met: failures of supporting services do not spread | Partial |
| NFR-05 Security | Partial: shared permissions | Partial | Met: separate permissions | Met |
| Operational complexity | Low | Low | High | Medium |

**Decision.** Choose (C): the business APIs run on AWS Lambda behind Amazon API Gateway; the agent runs in a container on Amazon ECS with AWS Fargate; each service has its own tables on Amazon DynamoDB.

**Consequences and mitigation.** Microservices increase operational complexity and network latency, and at the same time make data consistency harder to ensure (Soldani et al., 2018). Mitigation: each service has its own infrastructure as code (AWS SAM, CloudFormation) and automated deployment scripts; session context is preloaded and HTTP connections are reused; only one service holds the authoritative copy of the trip data; every log line is tagged with the room ID.

### 4.2.2. Choice of Conversation Turn Processing Flow

The decision in this section is labeled ADR-02.

**Context.** The latency of one turn consists of three stages: detecting that the driver has finished speaking, waiting for the LLM to generate the first token and waiting for TTS to play the first audio. The first two stages take up almost all of the time, about 1 s each at the median, while TTS takes about 0.2 s (Section 6.4). How a conversation turn is organized therefore determines whether the 2 s threshold is met. Table 4.3 compares four alternatives.

**Table 4.3.** Alternatives for the conversation turn processing flow

| Alternative | Advantages | Disadvantages | Conclusion |
|---|---|---|---|
| (1) Every utterance goes through the LLM, no filler phrase | A single flow | The driver hears silence while waiting | Not chosen |
| (2) Intent-based shortcut branch, combined with the LLM | Utterances that match a pattern are answered immediately, without waiting for the LLM | Prone to choosing the wrong tool; utterance patterns are hard to maintain | Not chosen; tried and then dropped (Section 5.3.2) |
| (3) End-to-end speech model (speech-to-speech), without separating STT, LLM and TTS | Much lower latency than the cascaded pipeline (Section 2.9.1) | Individual stages cannot be replaced and there is no separate fallback for each stage; the thesis has not verified it for Vietnamese with 42 tools | Not chosen; future work |
| (4) Cascaded pipeline: every utterance goes through the LLM with tool calls; filler phrase before the 2 s mark; context preloading | A single flow; answers only when there is a real result; each stage can be replaced and has a fallback | Latency still depends on the first two stages | **Chosen** |

**Decision and consequences.** Alternative (4) is chosen so that the assistant confirms only when there is a real result and so that each AI stage has a fallback provider (Section 4.7). The cost is that latency cannot be lower than the total time of the first two stages and is only partly offset by filler phrases (TP-1, Section 4.10). The measurements in Section 6.4 show that this cost is real: the criterion is only just met, and it is met thanks to the filler phrases.

## 4.3. Overall Architecture on AWS

Following the distinction Bass et al. (2021) draw between static structure and dynamic behavior, the architecture is presented through a structural model (Figure 4.1) and a behavioral flow model (Table 4.4; diagrams in Appendix E). This is the target architecture; the actual deployment status is given in Section 5.6.1.

### 4.3.1. Overall Architecture

Figure 4.1 is drawn following the AWS architecture diagram conventions: six layers are arranged in six columns along the path of a request, the seventh column holds the external services, and shared components lie in the Cross-cutting Concerns band. Dashed lines are auxiliary connections, and gray boxes with dashed borders are systems outside AWS.

![Figure 4.1](../diagrams/H4_1_aws_architecture_thesis_en.png)

**Figure 4.1.** Overall microservices architecture of the system on AWS

The **client layer** consists of the driver app, the admin console and the monitoring console (static files on Amazon S3); customers use ordinary phones. The **real-time communication layer** lies outside AWS: LiveKit Cloud carries audio to and from the app (WebRTC) and connects phone calls through Twilio (SIP), with details in Figure 4.9. In the **AI conversation layer**, the Real-time Conversational Communication Service runs on ECS Fargate and calls the STT, LLM and TTS of external AI providers; each stage can declare a primary and a fallback provider. In the **API gateway layer**, API Gateway is the single entry point, together with a WebSocket gateway for pushing notifications. The **microservices layer** consists of five business services running on Lambda; counting the conversation service, the system has six services (Table 4.5). The **data layer** consists of each service's own DynamoDB tables and Redis (optional), which serves as a short-term cache for the Trip and Dispatch Service between Lambda invocations (open sessions, pending notifications, context). The session state of the agent (Section 4.6.3) is not stored in Redis. The Cross-cutting Concerns band consists of CloudWatch Logs, IAM and JWT, EventBridge Scheduler and CloudFormation.

**Connection protocols.** Calls between services also go through API Gateway with a service JWT and are authenticated in the same way as calls from users. AWS resources are located in the ap-southeast-1 region; the agent opens only outbound connections. Because Lambda does not hold state, the ws-connections table stores pairs of WebSocket connection IDs and user identities.

### 4.3.2. Behavioral Flow Model by User Group

The behavioral flow model shows which components of Figure 4.1 each user group passes through. Table 4.4 summarizes it by group and points to the corresponding sequence diagrams in Section 4.5. The diagrams for each group, drawn over the overall architecture, together with the table of 29 numbered flows, are in Appendix E (Figure E.1 to Figure E.4, Table E.1).

**Table 4.4.** Main behavioral flows by user group

| User group | Main tasks | Components passed through | Figure | Sequence diagram |
|---|---|---|---|---|
| Driver | Log in; open an assistant session; converse and carry out business operations; call and text the customer; listen to call summaries | App, API gateway, five services (except Operations Monitoring), LiveKit, AI providers | E.1 | S1, S2, S3, S5, S6 |
| Customer | Answer calls from the driver or the agent; receive SMS messages | Ordinary phone, Twilio, LiveKit, agent | E.2 | S5 |
| Dispatcher | Manage accounts and trips; offer trips to drivers; view call records | Admin console, API gateway, Identity, Trip and Dispatch, Call Records | E.3 | S4, S6 |
| System administrator | View service status and logs; view daily reports | Monitoring console, API gateway, Operations Monitoring | E.4 | S7 |

**Driver flow.** When the driver says "nhận chuyến này" (accept this trip), the model chooses a tool and the agent calls the API. The Trip and Dispatch Service records the confirmed status and then pushes a notification to the app; only when the API succeeds does the agent confirm verbally.

**Customer flow.** The customer books a ride through the call center and the dispatcher creates the trip on the admin console. After that, the customer interacts only through an ordinary phone; in agent-call or background-call mode, the agent talks with the customer through Twilio and saves the record.

**Dispatcher flow.** Every operation on the admin console goes through the API gateway; the operation of offering a trip to a driver initiates a call or sends a notification into the open session (S4).

**System administrator flow.** The monitoring console reads service status, agent configuration, logs and daily reports through the Operations Monitoring Service. The administrator does not take part in conversations and does not read trip data directly.

## 4.4. Division of the System into Services

Service boundaries are defined by business capability (Newman, 2021): each service owns one capability together with the corresponding data, and other services access it only through the API (Table 4.5). The Operations Monitoring Service stores only aggregate reports; the source data belongs to the Call Records Service.

**Table 4.5.** Division into services

| Service | Business capability | Owned data | Platform | Requirements |
|---|---|---|---|---|
| Identity | Accounts, login, settings, account locking | accounts, driver-settings | Lambda | FR-Q03; NFR-05; CON-03 |
| Trip and Dispatch | Trips, context, sessions, trip offers, calls, reminders, push notifications | trips, ws-connections; Redis | Lambda; API Gateway WebSocket | FR-T, FR-C, FR-W, FR-I, FR-E, FR-K, FR-Q01, FR-Q02, FR-Q04; NFR-02, NFR-03 |
| Messaging | SMS; voice provider events | channel-events | Lambda | FR-C03, FR-K03; NFR-04 |
| Call Records | Records, summaries, session metrics | call-records | Lambda | FR-C05, FR-Q05, FR-O01; NFR-04 |
| Operations Monitoring | Service status, agent configuration, logs, daily reports | daily-reports | Lambda; EventBridge Scheduler | FR-S01 to FR-S03, FR-O01, FR-O02; CON-04 |
| Real-time Conversational Communication | STT – LLM with tool calls – TTS | Session state only | ECS Fargate | FR-T, FR-C, FR-W, FR-I, FR-E, FR-F, FR-L, FR-K, FR-A02; NFR-01 to NFR-04; CON-01 |

FR-A01 (wake word) does not belong to any service: the app recognizes the wake word on the device itself and then opens a session in the same way as when the Czen button is tapped (Section 5.5).

## 4.5. Sequence Diagrams for the Main Flows

Seven sequence diagrams, labeled S1 to S7, describe the seven main flows in Sections 4.5.1 to 4.5.7 respectively; the label is given in the figure caption. The service that leads each flow is as follows: Identity (S1); Trip and Dispatch (S2, S4, S5, with Messaging also involved in S5); Real-time Conversational Communication (S3); Call Records (S6); Operations Monitoring (S7). Each diagram shows the messages, error codes and timeouts; the implementation location of each flow is given in Table 5.6.

### 4.5.1. Login

![Figure 4.2](../diagrams/H4_S1_identity_login_thesis_en.png)

**Figure 4.2.** Sequence diagram S1: driver login and JWT issuance

The app sends the role, phone number and password; the service verifies the password against the bcrypt hash, signs an access token (valid for 15 minutes) and a refresh token (valid for 30 days); the hash of the refresh token is stored so that the token can be revoked. A wrong password and a nonexistent account both return the same error so as not to reveal whether the account exists.

### 4.5.2. Initializing an Assistant Session in the App

![Figure 4.3](../diagrams/H4_S2_voice_session_thesis_en.png)

**Figure 4.3.** Sequence diagram S2: initializing an assistant session in the app

When the app requests a voice token, the service reuses the open session or creates a new room on LiveKit Cloud, dispatches an agent and then signs a LiveKit token. The agent classifies the session (Section 4.6.4), greets the driver immediately and then loads the trips, earnings and settings into the session state; if loading fails, the agent still answers and reloads when needed.

### 4.5.3. Processing a Conversation Turn

![Figure 4.4](../diagrams/H4_S3_voice_turn_thesis_en.png)

**Figure 4.4.** Sequence diagram S3: a conversation turn with a tool call, a filler phrase and a fallback

When the driver reports having picked up the customer, the agent sends the conversation history and the list of tools to the LLM; if the LLM has not generated anything by the 1.6 s mark, the agent opens the answer with a filler phrase (Section 4.6.2). The model chooses the update_trip_status tool; the service checks that the driver's GPS position is no more than 200 m from the pickup point before writing to the trips table. The agent confirms only when there is a real result. If STT, LLM or TTS fails, the agent switches to the fallback provider; if the API fails, the agent reports that it could not perform the update and the session continues.

### 4.5.4. Trip Offer by Phone Call

![Figure 4.5](../diagrams/H4_S4_trip_offer_thesis_en.png)

**Figure 4.5.** Sequence diagram S4: offering a trip to a driver by phone call

When the dispatcher assigns a trip to a driver who has an open session, the new trip is announced in the existing room. Otherwise, the service creates a room carrying the trip metadata, dispatches an agent and creates a SIP participant so that LiveKit dials out through Twilio. The agent reads out the pickup point and asks the driver whether they accept the trip. This session has only two tools, confirm_trip and reject_trip; the result is written to the trip and pushed to the app.

### 4.5.5. Calling the Customer and Sending Messages

![Figure 4.6](../diagrams/H4_S5_customer_call_thesis_en.png)

**Figure 4.6.** Sequence diagram S5: calling the customer in three modes and sending SMS messages

In *agent-call* and *direct-talk* modes, the customer is connected to the driver's room; in *background-call* mode, the call uses a separate room and a summary is sent back when it ends. Messages go through the Messaging Service to Twilio, and the delivery status comes back through a webhook. A phone number not linked to the trip must first be confirmed by the driver. When sending an SMS fails, the service returns an error with the Twilio code (if any) and the agent reports that it could not send the message (Table 5.2 illustrates one instance that returned code 503).

### 4.5.6. Call Logging and Summarization

![Figure 4.7](../diagrams/H4_S6_call_records_thesis_en.png)

**Figure 4.7.** Sequence diagram S6: saving the conversation record and looking up call summaries

When the session ends, the agent sends the record, the LLM-generated summary and the session metrics (Section 5.3.6) to the Call Records Service to be saved in the call-records table, with the date recorded in Vietnam time. A summary query retrieves only the latest record of that same driver. If the service fails, the record is written to the agent's log and the session is not affected.

### 4.5.7. Generating the Daily Operations Report

![Figure 4.8](../diagrams/H4_S7_daily_report_thesis_en.png)

**Figure 4.8.** Sequence diagram S7: generating the daily operations report from records and session metrics

EventBridge Scheduler triggers the service every day at 00:15 Vietnam time (the administrator can also request a regeneration). The service aggregates the number of sessions, the mean latency, P50, P95, the tool call success rate and errors by type; a sample of question–answer pairs is labeled correct, incorrect or unclear by a judge model (LLM). The report is stored under the report_date key; the monitoring console shows the report and the 7-day trend (Figure C.15, Figure C.16). If the judge model's API key is missing, the judging part is skipped and noted in the report.

## 4.6. Design of the Real-time Conversational Communication Service

The driver uses the assistant through two channels, and the two channels differ only in the connection layer (Figure 4.9). In the app, audio travels between the driver's phone and LiveKit Cloud over WebRTC. For phone calls (calling a driver with a trip offer in S4, calling the customer in S5), LiveKit dials out through Twilio's SIP trunk, and the call is connected to the room over SIP. Both paths lead into one LiveKit room, where the conversational agent takes part as one of the room's participants.

![Figure 4.9|h=6.5](../diagrams/H4_3_channels_en.png)

**Figure 4.9.** Two connection channels (WebRTC and SIP) leading to the same LiveKit room and the same conversational agent

WebRTC and SIP only transport audio. The agent calls STT, LLM and TTS through the AI providers' APIs; business operations are carried out through tool calls to the business services via API Gateway (CON-01). As a result, the processing pipeline (Section 4.6.2), the session state (Section 4.6.3) and the tools are shared by both channels; the only difference is the tool set by session type (Section 4.6.4). Section 4.6.1 presents the internal structure of the agent.

### 4.6.1. Design of the Conversational Agent

The conversational agent, called the agent for short, is the program that runs in the Real-time Conversational Communication Service. The agent joins the LiveKit room as one party to the conversation, listens to the driver, decides what needs to be done, calls tools and answers by voice. The agent was developed in Python in this thesis and does not use any ready-made assistant or agent product. The thesis reuses two groups of existing components. The first group is the open-source LiveKit Agents library (LiveKit Inc., n.d.), which provides the runtime framework. This framework comprises the worker process that takes jobs when a new room appears, the AgentSession that connects voice activity detection (VAD), STT, LLM and TTS in a streaming fashion, the interruption mechanism, the tool declaration mechanism and the FallbackAdapter fallback switch. The second group is the providers' STT, LLM and TTS models (Table 6.2), which are called through APIs; the thesis does not retrain or fine-tune any model. The remaining components, which specialize the runtime framework into an assistant for drivers, were designed and implemented in this thesis (Table 4.6, Figure 4.10).

**Table 4.6.** Existing components versus components developed in this thesis within the agent

| Component | In Figure 4.10 | Existing (reused) | Developed in this thesis |
|---|---|---|---|
| Runtime framework and processing pipeline | Base | LiveKit Agents: worker (job-taking process), AgentSession, Silero VAD, interruption, preemptive answer generation | Conversation turn configuration for Vietnamese (silence wait of 0.25–0.55 s, Section 4.10); preloading VAD and the language pack when the process starts |
| Session routing | ① | – | Session classification by room name and metadata; choice of agent, tool set and language (Section 4.6.4) |
| The agents | ② | Base Agent class | Three agents (driver, customer call, listener), each with Vietnamese and English prompts and its own tool set; handoff between agents |
| Turn control | ③ | – | Filler phrases (Section 4.6.2); two-step confirmation, wrong-call blocking layer (Section 5.3.2); silence handling (Section 5.3.5) |
| Tools | ④ | Tool declaration mechanism | The driver's 42 tools (Appendix A) |
| Session state | ⑤ | Session data area | Content, preloading and refreshing (Section 4.6.3) |
| API call module | ⑥ | – | A single module that calls the business services via API Gateway (Section 5.3.3) |
| Voice output | ⑦ | The provider's TTS | Normalizing text into spoken form: phone numbers, amounts of money, license plates, abbreviations (Section 5.3.4) |
| Observation | ⑧ | – | Session metrics, records, logs tagged with the room ID (Section 5.3.6) |
| AI provider layer | ⑨ | The providers' STT, LLM, TTS; FallbackAdapter | Configuration-based factory functions; fallback chain for each stage (Section 5.3.4) |

![Figure 4.10|h=11](../diagrams/H4_agent_components_thesis_en.png)

**Figure 4.10.** Components of the conversational agent: the existing runtime framework and the nine components developed in this thesis

Figure 4.10 divides the agent into nine components developed in this thesis, placed on top of the LiveKit Agents framework. The session router (①) reads the room name and metadata to determine the session type and the language. From this, the agent corresponding to the session type (②) is initialized together with its system prompt and its set of permitted tools. The tool set (④) reads the session state (⑤) first; when data is missing or when a write is needed, a tool calls the business services through the API call module (⑥), so the agent does not access the database (CON-01). The turn controller (③) intervenes in each turn. It inserts a filler phrase into the answer stream when the LLM has not yet generated content and blocks risky operations that have not been confirmed; when the driver is silent, it asks again or ends the session. Before reaching TTS, the answer is normalized into spoken form (⑦). The AI provider layer (⑨) decouples the agent from any specific provider, and the observer (⑧) logs metrics and conversation records for the daily report.

Each session has exactly one active agent at any time. The driver agent is used for both the in-app session and the trip offer session; these two sessions differ in their prompts and tool sets. The thesis does not use a multi-agent coordination model, because each pass through an intermediate agent adds another LLM call to the turn latency (NFR-02). Handoff occurs only when the driver calls the customer from within their own room (Section 3.3.1, S5), with two modes. In agent-call mode, the session is handed to the customer call agent, which has its own prompt and tools for talking with the customer. In direct-talk mode, the session is handed to the listener agent, which stays silent while the driver and the customer talk and has only one tool, for ending the call when the driver says the closing phrase. When the call ends, the session returns to the driver agent together with a call summary. In background-call mode, the customer call agent runs in a separate room, that is, a different session, so the driver's session is not handed off.

The lifecycle of a session consists of four steps. (1) When the room is created, LiveKit assigns the job to a worker process; this process has already preloaded VAD and the language pack. (2) The router determines the session type; the agent initializes an AgentSession with STT, LLM, TTS and the fallback chains, then preloads the context into the session state (S2). (3) In each turn, the driver's speech goes through STT; the LLM receives the conversation history and the tool set, and chooses a tool or answers directly; the tool result is passed back to the LLM to compose the answer, and the answer is normalized and then passed to TTS (S3). (4) When the session ends, the agent sends the record, the summary and the session metrics to the Call Records Service (S6), and then deletes the session state. The source code of the agent is in the src/backend/llm-orchestrator folder of the repository; the location of each component is recorded in the source file of Figure 4.10 (docs/diagrams/gen_drawio_agent.py).

### 4.6.2. Processing Pipeline and Filler Phrases

Each utterance goes through the pipeline of STT, LLM with tool calls and TTS (Figure 4.11). If the LLM has not generated anything 1.6 s after the driver stops speaking, the agent opens the answer with a short filler phrase and then continues with the content when it is available. The filler phrase is chosen at random from five phrases such as "Đợi mình một chút" (Give me a moment), "Để mình xem nhé" (Let me take a look) and "Mình kiểm tra ngay" (I'll check right away), and it never repeats the phrase just used, so that the driver does not hear the same monotonous phrase on every slow turn. If the LLM answers before this mark, no filler phrase is played. Filler phrases contain no business data and are played at most once per turn. Besides this main mechanism, each turn also schedules a backup filler phrase at the 1.8 s mark, played as a separate utterance; the backup filler phrase cancels itself when the main filler phrase has already been played or when the answer has already started. The 1.6 s mark was chosen so that the audio of the filler phrase arrives before the 2 s threshold of NFR-02 (Section 6.4). The session context and the language pack are preloaded so that the first turn is not slow.

![Figure 4.11](../diagrams/H4_2_turn_pipeline_thesis_en.png)

**Figure 4.11.** Processing pipeline of one turn: STT, LLM with tool calls, TTS, filler phrase, fallback

### 4.6.3. Conversation Session State

The session state is the data the agent keeps in memory for the duration of the session and deletes when the session ends (Table 4.7); the source data resides in the business services. Lookup tools read the session state first and call the API only when data is missing; write tools always call the API. The agent does not create business data by itself.

**Table 4.7.** Contents of the conversation session state

| Group | Content | Purpose |
|---|---|---|
| Profile and settings | Default call mode, customer reminder when near the pickup point | Personalization |
| Trips | Upcoming and current trips, recent history | Answering, trip updates |
| Earnings | For the day, by period | Answering about earnings |
| Calls | Ongoing, most recent | Avoiding overlapping calls; reading summaries |
| Actions awaiting confirmation | Trip cancellation, phone number awaiting confirmation | Two-step confirmation |

### 4.6.4. Session Classification and Tool Sets

The agent determines the session type from the room name and metadata; each type has its own tool set (Table 4.8). This approach implements FR-L03 and reduces the risk of choosing the wrong tool; for example, the trip offer session has no trip cancellation tool.

**Table 4.8.** Session types and tool sets

| Session type | Identification | Tool set |
|---|---|---|
| Driver in the app | Room driver-… without trip metadata | The driver's 42 tools (Appendix A) |
| Trip offer | Room driver-… with trip metadata (via SIP with sip_identity) | confirm_trip, reject_trip |
| Background customer call | Room custcall-… | A separate agent that talks with the customer |
| Customer self-booking on the web (out of scope) | Room customer-… | 7 tools; outside the business model |

Of the three customer call modes (Section 3.3.1, S5), direct-talk mode differs from the other two in that the agent stays silent until the driver says the closing phrase.

## 4.7. Design for Resilience, Security and Observability

Table 4.9 summarizes the mechanisms that meet NFR-04, NFR-05, CON-03, CON-04, FR-L02 and FR-O01, together with the corresponding tactics (Table 3.8).

**Table 4.9.** Design mechanisms for resilience, security and observability

| Mechanism | Description | Tactic | Requirement |
|---|---|---|---|
| Timeouts for API calls | 8 s for most trip APIs, 25 s for the call initiation API; errors are converted into a short notification sentence | Limit execution time | NFR-04 |
| AI provider fallback | STT, LLM and TTS have fallback chains; on failure, switch and log | Redundant spare | NFR-04 |
| Isolation of supporting services | Failures in records, messages or agent dispatch do not stop the conversation | Graceful degradation | NFR-04 |
| Self-recovery of agent replicas | ECS maintains the number of replicas; a room that loses its agent is assigned a new agent when the token is requested again (S2); not yet measured end to end (Section 6.9) | Heartbeat; redundancy | NFR-04 |
| Silence handling | After 15 s of silence, the agent asks again once; if there is still silence, the session ends | Session monitoring | FR-L02, NFR-04 |
| Centralized identity | Only Identity issues login JWTs; verification with a shared key; internal calls use short-lived service tokens | Authenticate and authorize actors | NFR-05, CON-03 |
| Protection of secrets | Secret parameters hidden in infrastructure as code; separate IAM for each service | Limit access, limit exposure | NFR-05 |
| Logs tagged with the room ID | Every log line is tagged with the room ID; personal data is masked (Section 6.10) | Audit trail | CON-04, NFR-05 |
| Session metrics and daily report | Session metrics sent along with the record, aggregated by day | Monitoring | NFR-04, FR-O01 |

## 4.8. Design for Usability

Usability (NFR-01) is addressed in the design at two levels: the architectural level uses the usability tactics in Table 3.8 (cancel, task model, user model, system model); the interaction level is checked against Nielsen's (1994) 10 heuristics and is implemented mainly through dialogue (Table 4.10, Figure 4.12).

**Table 4.10.** Mapping of the assistant design to Nielsen's 10 usability heuristics

| No. | Heuristic | Corresponding design |
|---|---|---|
| 1 | Visibility of system status | Status icon (Figure 4.12a); filler phrase when the answer is not yet ready |
| 2 | Match between system and the real world | Using wording familiar to drivers; Vietnamese or English (Figure 4.12c) |
| 3 | User control and freedom | The driver can decline at the confirmation step, end the session verbally and exit direct talk with the closing phrase |
| 4 | Consistency and standards | The same business operations in the app, over phone calls and in both languages; the same confirmation pattern |
| 5 | Error prevention | Two-step confirmation when canceling a trip, reporting a no-show customer or contacting a number not linked to the trip; tools by session type |
| 6 | Recognition rather than recall | The session state keeps the trip and customer at hand; the dialogue is displayed (Figure 4.12b) |
| 7 | Flexibility and efficiency of use | Wake word (Figure 4.12d); default call mode (Figure 4.12c) |
| 8 | Aesthetic and minimalist design | One idea per turn; when the driver looks up the schedule, the assistant states only the number of trips first |
| 9 | Help users recognize, diagnose and recover from errors | A short notification when the API fails; a repeated question when speech is unclear |
| 10 | Help and documentation | Asking verbally how to use the app; answers based on the handbook |

![Figure 4.12|h=7](thesis_screenshots/H4_ux_usability.png)

**Figure 4.12.** Assistant interface: (a) status, (b) dialogue, (c) settings, (d) wake word

The full set of interfaces and the screen flows for each user group (actor) of the system are organized in the design folder of the repository (https://github.com/nexgenspeak-max/AI-Powered-Driver-Assistant/tree/master/design), together with a README.md file. The same set of screenshots and these four flow diagrams are arranged by user group on Figma (https://www.figma.com/design/LpzMSR0au7GgBAxSu5NkZ7) for online viewing. Each screen has a code: the driver app has 21 screens (D01–D21, including two overlays, namely the trip offer sheet and the assistant panel), the dispatcher's admin console has 7 screens (A01–A07), and the system administrator's monitoring console has 10 screens (S01–S10). Within the scope of the thesis, customers do not use an app but interact through phone calls and SMS, so the customer flow is drawn as the states of a call (C1–C6). In the diagrams of the three applications, each arrow corresponds to a navigation command in the source code; the customer diagram shows the states of a call, because customers do not use an app. Figure 4.13 is the screen flow of the driver app; the diagrams of the other three groups and the screenshot of each screen are in the design folder.

![Figure 4.13|h=17](../../design/flows/screen_flow_driver_en.png)

**Figure 4.13.** Screen flow of the driver app (D01–D21)

## 4.9. Mapping Requirements to the Design

Table 4.11 links each non-functional requirement, as well as FR-O01 and FR-O02, to the design decisions and the evaluation scenarios in Chapter 6.

**Table 4.11.** Mapping of non-functional requirements to the design

| Requirement | Design decision | Component / flow | Evaluation scenario |
|---|---|---|---|
| NFR-01 Usability | Session classification; two-step confirmation; Nielsen (Table 4.10) | Agent; app | AC-14: while-driving checklist (Section 6.7) |
| NFR-02 Performance | ADR-02; context preloading; long-running agent on Fargate | S2, S3 | AC-15: P50 and P95 latency (Section 6.4) |
| NFR-03 Scalability | ADR-01; agent replication; Lambda and DynamoDB scale automatically | ECS, Lambda | AC-16: SC-01 to SC-03 (Section 6.8) |
| NFR-04 Resilience | Service isolation; fallback; timeouts; self-recovery | S3, S6 | AC-17: RS-01 to RS-05 (Section 6.9) |
| NFR-05 Security | Centralized identity; hidden secrets; separate IAM | S1; Cross-cutting | AC-18: security checklist (Section 6.10) |
| FR-O01, FR-O02 | Daily report in Operations Monitoring; EventBridge | S7 | AC-13 (Section 6.11) |

## 4.10. Architecture Evaluation and Trade-offs

The thesis applies ATAM (Architecture Tradeoff Analysis Method) in a reduced form (Kazman et al., 2000; Bass et al., 2021), with three outputs: a utility tree that ranks scenarios by importance and difficulty (H – high, M – medium, L – low); sensitivity points and tradeoff points; and risks and non-risks. Because no workshops with stakeholders were held, the scenarios and rankings reflect only the author's assessment. Table 4.12 presents the results; the scenarios and thresholds are taken from Table 3.8. The codes in the first column read as follows: U is a scenario in the utility tree, SP is a sensitivity point, TP is a tradeoff point, R is a risk and NR is a non-risk.

**Table 4.12.** Utility tree, sensitivity points, tradeoff points, risks and non-risks

| ID | Type | Content | Attribute (importance / difficulty) | Handling |
|---|---|---|---|---|
| U-1 | Scenario | NFR-02: P95 latency ≤ 2 s | Performance (H / H) | Measure P50 and P95 per stage (Section 6.4) |
| U-2 | Scenario | NFR-04: the primary LLM fails and the fallback answers | Resilience (H / M) | RS-05 |
| U-3 | Scenario | NFR-04: an API or supporting service fails and the session continues | Resilience (H / L) | RS-01, RS-02, RS-04 |
| U-4 | Scenario | NFR-03: from 1 to 20 sessions, P95 increases by ≤ 20% | Scalability (M / M) | SC-01 to SC-03 |
| U-5 | Scenario | NFR-05: only Identity issues JWTs; logs contain no full phone numbers | Security (H / L) | Security check (Section 6.10) |
| U-6 | Scenario | NFR-01: 100% of risky operations are confirmed | Usability (H / L) | While-driving check (Section 6.7) |
| SP-1 | Sensitivity point | Time for the LLM to generate the first token | Performance | Measured separately per stage (Section 6.4) |
| SP-2 | Sensitivity point | Time to detect the end of an utterance: the silence wait (shorter is faster but more likely to interrupt the driver) plus the time for STT to return the final result | Performance, usability | Silence wait of 0.25–0.55 s; measured separately per stage (Section 6.4) |
| TP-1 | Tradeoff point | Every turn goes through the LLM (ADR-02) | Functional correctness ↔ performance | Offset with filler phrases: the first audio arrives within 2 s, but the content does not (Section 6.4) |
| TP-2 | Tradeoff point | API timeouts (8–25 s) | Resilience ↔ performance | Avoid false error reports when the network is slow |
| TP-3 | Tradeoff point | Fallback AI (STT and LLM wait at most 5 s per attempt) | Resilience ↔ cost, performance | Accept the cost; measure RS-05 |
| TP-4 | Tradeoff point | Business APIs on FaaS | Scalability ↔ cold start | Preload context when the session opens |
| R-1 | Risk | The first two stages (end-of-utterance detection, the LLM's first token) together exceed 2 s | Performance | Occurred in the first measurement run on 15 November 2026 (P95 2.58 s); after the filler phrase was fixed, the P95 time to first audio was 1.99 s, just under the threshold (Section 6.4) |
| R-2 | Risk | A single shared JWT secret key | Security | Asymmetric keys (future work) |
| R-3 | Risk | A single communications provider | Resilience | Outside the scope of the prototype |
| R-4 | Risk | Only one AWS region | Resilience | Accepted for the prototype |
| NR-1 | Non-risk | Separate data; the agent only calls APIs | Resilience, maintainability | Failures do not spread (RS-01, RS-02, RS-04) |
| NR-2 | Non-risk | The agent opens only outbound connections | Security | Accepts no inbound connections |

The largest risk is R-1, and it comes from two stages. The time for the LLM to generate the first token (SP-1) belongs to the external provider: the provider abstraction layer (Section 5.3.4) allows the LLM to be replaced without affecting other services, but the architecture cannot shorten this time. The time to detect the end of an utterance (SP-2) consists of two parts: the silence wait configured by the system (0.25–0.55 s; shortening it further makes the assistant more likely to interrupt when the driver hesitates) and the time for the STT provider to return the final result of the sentence. This second part takes up almost all of the stage (Section 6.4) and also lies outside the system. Chapter 6 verifies U-1 to U-6, SP-1, SP-2, TP-1 to TP-3, R-1 and NR-1; the remaining items (TP-4, R-2 to R-4, NR-2) have not been verified separately.

## Chapter Summary

This chapter has selected a microservices architecture based on the four non-functional requirements NFR-02 to NFR-05 (ADR-01; NFR-01 does not depend on the architectural style) and a cascaded pipeline in which every turn goes through the LLM with tool calls, together with a filler phrase played before the 2 s mark (ADR-02). The system consists of six services, each owning its own data. The driver uses the assistant in the app over WebRTC and over phone calls via SIP, and both channels share one agent and one set of business operations. The agent was developed in this thesis on the LiveKit Agents framework and consists of nine components, from session routing to the AI provider layer; the reused parts are only the runtime framework and the STT, LLM and TTS models. The reduced ATAM evaluation shows that the largest risk is latency (R-1), caused by the end-of-utterance detection time and the LLM's first-token generation time added together. Chapter 5 presents the implementation of this design; Chapter 6 verifies it with measurements.
