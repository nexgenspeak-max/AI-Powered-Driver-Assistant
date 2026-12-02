# Chapter 3. Requirements Analysis

This chapter answers four questions in order: who uses the system (Section 3.2); what the system must do, that is, the functional requirements (Section 3.3); how well the system must do it, that is, the non-functional requirements (Sections 3.4.1 to 3.4.3); and how to tell whether a requirement has been met, that is, the acceptance criteria (Section 3.4.4).

Each requirement, use case and criterion has an ID so that it can be traced to later chapters. The IDs are read as follows:

- **FR** is a functional requirement. The letter after the hyphen indicates the group: T (trips), C (customer communication), W (waiting for pickup), I (incidents), E (earnings), F (usage questions), A (assistant activation), L (conversation session), K (customer), Q (dispatcher), S and O (system administrator).
- **NFR** is a non-functional requirement, from NFR-01 to NFR-05.
- **UC** is a use case, **AC** is an acceptance criterion and **CON** is an architectural constraint.

## 3.1. Requirements Elicitation Method

The requirements were identified in five steps:

1. **User classes and personas** (Section 3.2): divide users into classes, choose the favored class (Wiegers & Beatty, 2013) and describe each class with a persona (Cooper et al., 2014).
2. **Functional requirements by persona** (Sections 3.3.1 to 3.3.4): each task that a user needs to perform is a requirement with its own ID (Sommerville, 2016).
3. **Use cases** (Section 3.3.5): because the ride-hailing business domain is already well understood, use cases serve to model the known requirements; each use case is one task the user wants to complete in full (Cockburn, 2001).
4. **Non-functional requirements** (Section 3.4): the constraints of the personas and the characteristics of the use cases are specified as quality attribute scenarios following ISO/IEC 25010 and Bass et al. (2021).
5. **Acceptance criteria** (Table 3.8, Section 3.4.4): the main functional requirements, the five non-functional requirements and the speech recognition stage have criteria in Given–When–Then form (Section 2.4.4), on which Chapter 6 bases its pass or fail decisions.

The requirements were drawn from four sources:

- **Research on ride-hailing drivers.** Drivers for digital platforms are nearly four times as likely as other drivers to frequently use phone apps while driving (Insurance Institute for Highway Safety, 2022) and often operate their phones to accept trips while driving (Song et al., 2023).
- **Direct conversations with drivers.** The author talked with ride-hailing drivers during the author's own rides about how they accept trips and communicate with customers and with the call center while driving. These were informal conversations: there was no questionnaire, no recording and no statistics, so they are used only to guide and cross-check the user personas in Section 3.2, not as data.
- **Internal project documents:** the project's requirements documents, handbook and conversation scripts.
- **Driving safety constraints** (Section 2.8).

The thesis has not yet re-validated the requirement set with drivers through a structured survey; this is a limitation, revisited in the future work section. The FR, UC, NFR and AC IDs are reused in Chapters 4 to 6.

## 3.2. Users

The system has four user classes (Section 2.4.1, Table 3.1), of which the driver is the favored class because it is the only group that operates the system while driving.

**Table 3.1.** User personas

| Persona | Main goals | Context | Interaction channel |
|---|---|---|---|
| Driver | Complete trips, communicate with customers, view earnings without needing to look at or touch the screen | Eyes on the road, hands on the steering wheel, noisy cabin | Voice in the app (WebRTC); trip offer call (SIP) |
| Customer | Book a ride, communicate with the driver | No need to install an app; books through the call center | Phone call, SMS |
| Dispatcher | Create and dispatch trips; manage drivers, customers and calls | Operations staff | Operations admin console |
| System administrator | Keep the system stable; monitor assistant quality | Technical operator | System monitoring console |

The driver is the main focus of the evaluation; the requirements of the other three personas are verified only at the functional testing level, and some have no dedicated acceptance criterion (Section 3.4.4).

## 3.3. Functional Requirements

Functional requirements describe what the system must be able to do for each persona. The thesis defines 38 functional requirements: 24 for the driver (Table 3.2), 4 for the customer (Table 3.3), 5 for the dispatcher (Table 3.4) and 5 for the system administrator (Table 3.5). The requirements are written from the user's point of view (their allocation to individual services is given in Chapter 4) and follow three general rules: the assistant presents only data retrieved from the system; it confirms verbally only after the data has been saved; and actions that are hard to undo (canceling a trip, reporting a customer no-show, calling or texting a number not linked to the trip) must be confirmed by the driver.

### 3.3.1. Driver Functional Requirements

The driver opens the assistant with a button or a wake word; a trip offer call opens a session that allows only accepting or declining. Table 3.2 divides the requirements into four groups: trips (FR-T); customer communication (FR-C, FR-A02); waiting for pickup, incidents, earnings and support (FR-W, FR-I, FR-E, FR-F); and conversation session (FR-A01, FR-L). Calling the customer has three modes: *agent-call mode* (the conversational agent talks with the customer, the driver listens and can intervene), *direct-talk mode* (the driver talks with the customer, ending with a prescribed phrase) and *background-call mode* (the conversational agent calls in a separate room and the driver hears a summary afterward).

**Table 3.2.** Driver functional requirements

| Group | ID | Requirement |
|---|---|---|
| Trips | FR-T01 | Ask about upcoming trips for the day |
| Trips | FR-T02 | Ask about the current trip's information |
| Trips | FR-T03 | Update trip status |
| Trips | FR-T04 | Accept/decline a new trip |
| Trips | FR-T05 | Cancel an active trip (two steps) |
| Trips | FR-T06 | Create a walk-up trip |
| Trips | FR-T07 | Ask about the next stop, stop order and traffic conditions |
| Customer communication | FR-C01 | Call the trip's customer (three modes) |
| Customer communication | FR-C02 | Call another number or a contact (with confirmation) |
| Customer communication | FR-C03 | Send an SMS to the customer or another number |
| Customer communication | FR-C04 | Ask for the pickup location; send a trip confirmation |
| Customer communication | FR-C05 | Hear a summary of the most recent call |
| Customer communication | FR-A02 | End direct talk with a prescribed phrase |
| Waiting for pickup | FR-W01 | Receive a reminder before pickup time |
| Waiting for pickup | FR-W02 | Extend the customer waiting time |
| Incidents | FR-I01 | Report a customer no-show (with confirmation) |
| Incidents | FR-I02 | Report an incident during the trip |
| Earnings, status | FR-E01 | Ask about earnings, trip history and personal metrics |
| Earnings, status | FR-E02 | Turn trip acceptance on/off |
| Usage questions | FR-F01 | Ask how to use the app according to the handbook |
| Conversation session | FR-A01 | Open the assistant with a wake word |
| Conversation session | FR-L01 | Converse in Vietnamese or English |
| Conversation session | FR-L02 | End the session verbally or after silence |
| Conversation session | FR-L03 | Restrict functions by session type |

### 3.3.2. Customer Functional Requirements

The customer books a ride through the call center; the dispatcher creates the trip on the operations admin console, recording the booking channel and notes (FR-Q02). Self-booking by the customer on the web is merely an option. After that, the customer interacts through an ordinary phone (Table 3.3). The assistant answers the customer only on the basis of trip data and the handbook, and sends a summary of the customer's request to the driver.

**Table 3.3.** Customer functional requirements

| ID | Requirement |
|---|---|
| FR-K01 | Receive the assistant's call and leave a request |
| FR-K02 | Talk directly with the driver |
| FR-K03 | Receive a confirmation SMS or a message |
| FR-K04 | Ask about trip information and services |

### 3.3.3. Dispatcher Functional Requirements

The dispatcher uses the operations admin console (Table 3.4). The trip offer is sent to the driver through a trip offer call (FR-T04) or a notification in the open session. A locked account cannot log in; the call records are view-only.

**Table 3.4.** Dispatcher functional requirements

| ID | Requirement |
|---|---|
| FR-Q01 | View the dispatch board, filter by status, assign drivers |
| FR-Q02 | Create a trip from a customer request, offer it to a driver |
| FR-Q03 | View the driver list and online status; lock accounts |
| FR-Q04 | View the customer list and account status |
| FR-Q05 | View call records with summaries |

### 3.3.4. System Administrator Functional Requirements

The system administrator monitors the technical health and the quality of the assistant (Table 3.5). The daily report (Vietnam time) includes the number of sessions, the number of drivers, the tool call success rate, the API error rate, the correct-answer rate on the graded sample, errors by type, average latency, P50 and P95; the report is generated automatically after midnight, can be regenerated and states the sample size and grading method. The configuration page does not display secret keys; the logs do not contain full phone numbers or tokens.

**Table 3.5.** System administrator functional requirements

| ID | Requirement |
|---|---|
| FR-S01 | View the health of each backend service |
| FR-S02 | View the STT – LLM – TTS configuration by language |
| FR-S03 | View live logs by room ID |
| FR-O01 | Generate the daily operations report |
| FR-O02 | View the daily report and the 7-day trend |

### 3.3.5. Use Case Model

The requirements are organized into 18 use cases: 12 for the driver (Figure 3.1) and two for each of the other personas (Figure 3.2); the full specifications of five representative use cases, following Cockburn's (2001) template, are in the source code repository (file docs/thesis/supplement/chuong3_use_case_va_kich_ban_chat_luong.md). Here an "actor" is a person or external system, distinct from the "conversational agent"; the two supporting actors are the telephony system and the timer that generates the daily report.

![Figure 3.1|h=11](../diagrams/H3_1_usecase_driver_thesis_en.png)

**Figure 3.1.** Use case diagram for the driver

![Figure 3.2|h=9](../diagrams/H3_2_usecase_others_thesis_en.png)

**Figure 3.2.** Use case diagram for the customer, dispatcher and system administrator

Table 3.6 does not list FR-L01 (bilingual) because this requirement applies to every driver use case; the use case IDs follow the project's requirements documents and so are not ordered consecutively by persona. All use cases share one exception: when data is missing or a service fails, the assistant says so clearly and does not guess.

**Table 3.6.** Use case catalog by user persona

| ID | Persona | Use case | Functional requirements |
|---|---|---|---|
| UC01 | Driver | View the trip schedule | FR-T01, FR-T02 |
| UC02 | Driver | Accept or decline a trip when receiving a trip offer call | FR-T04, FR-L03 |
| UC03 | Driver | Update trip progress | FR-T03 |
| UC04 | Driver | Communicate with the customer | FR-C01, FR-C02, FR-C03, FR-C05, FR-A02 |
| UC05 | Driver | Cancel a trip in two steps | FR-T05 |
| UC06 | Driver | Report a customer no-show or an incident | FR-I01, FR-I02 |
| UC07 | Driver | Ask how to use the app | FR-F01 |
| UC08 | Driver | View earnings and turn trip acceptance on/off | FR-E01, FR-E02 |
| UC09 | Driver | End the assistant session | FR-L02 |
| UC10 | Driver | Open the assistant with a wake word | FR-A01 |
| UC15 | Driver | Wait for the customer at pickup | FR-W01, FR-W02, FR-C04 |
| UC16 | Driver | Create a walk-up trip and ask about the route | FR-T06, FR-T07 |
| UC12 | Customer | Receive a call from the assistant or the driver | FR-K01, FR-K02, FR-K04 |
| UC13 | Customer | Receive a trip confirmation message | FR-K03 |
| UC14 | Dispatcher | Create a trip and offer it to a driver | FR-Q01, FR-Q02 |
| UC17 | Dispatcher | Manage drivers, customers and calls | FR-Q03, FR-Q04, FR-Q05 |
| UC18 | System administrator | Monitor services, configuration and logs | FR-S01, FR-S02, FR-S03 |
| UC11 | System administrator | View the daily operations report | FR-O01, FR-O02 |

The five representative use cases summarized below (related requirements are listed in Table 3.6) comprise four use cases in the main business flow of a trip (UC14, UC02, UC04, UC12) and UC11; sample dialogues for UC02 and for an in-app question-and-answer session are in Appendix B.

**UC14 – Create a trip and offer it to a driver.** The dispatcher enters the customer's name and phone number, the channel the customer used to book, the pickup point, the drop-off point, notes for the driver, the selected driver and the pickup time; the system saves the trip in the pending state and then calls the selected driver with the offer (UC02). If the driver accepts, the trip moves to the confirmed state; if the driver is offline or does not answer, the trip remains pending. A trip that is still pending or has been declined (UC02) can be assigned to another driver.

**UC02 – Accept or decline a trip when receiving a trip offer call.** The assistant reads out the pickup point and asks whether the driver accepts. If the driver accepts, the trip moves to the confirmed state, the assistant confirms verbally and then ends the session; if the driver declines, the trip moves to the declined state. The session allows only these two actions.

**UC04 – Communicate with the customer.** When calling the customer, the assistant uses the default mode unless the driver specifies another mode; the assistant dials (UC12), reports the result and reads a summary if it is a background call. When texting, the assistant reports whether sending the message succeeded or failed. For another number or a contact name, the assistant reads back the number or name and dials only when the driver confirms.

**UC12 – Receive a call from the assistant or the driver.** The assistant introduces itself as the driver's assistant, states the purpose of the call, records and confirms the customer's request and then sends a summary to the driver. If the customer does not answer, the driver is notified. When data on the fare or arrival time is missing, the assistant does not make up a figure.

**UC11 – View the daily operations report.** At 00:15 Vietnam time, the timer generates the report for the previous day (the metrics are listed in Section 3.3.4) and grades a sample of answers; the system administrator selects a date to view the report and the 7-day trend. If the API key of the grading model is missing, the report records that the sample has not been graded; if the selected date has no report yet, the system generates the report from the records.

The use cases do not yet say how well the system must perform: UC02 and UC04 need to respond quickly enough; every use case must still be executable when a supporting service fails; and customer data in UC12 and UC14 must be protected. These quality requirements are specified in Section 3.4.

## 3.4. Non-functional Requirements

### 3.4.1. Non-functional Requirements Specification

Non-functional requirements state how well the system must perform. The thesis defines five such requirements, each corresponding to one quality characteristic of ISO/IEC 25010 (ISO/IEC, 2023; terminology conventions in Section 2.4.2):

- **NFR-01 Usability.** Every driver use case can be completed by voice; actions that are hard to undo have a confirmation step. Rationale: the driver cannot look at or touch the screen while driving.
- **NFR-02 Performance.** Conversations and calls take place in real time, with a P95 response latency of no more than 2 s. Rationale: a long wait makes the speaker think the system has not heard them (Section 2.8).
- **NFR-03 Scalability.** The system serves many concurrent sessions at peak hours without a significant increase in latency. The load level used for testing is 20 concurrent sessions (AC-16).
- **NFR-04 Resilience.** A single failure in an external service or a supporting service does not break the conversation.
- **NFR-05 Security.** Only appropriate roles can access phone numbers and trip information; personal data is not exposed in logs.

Each requirement is specified as a quality attribute scenario (Bass et al., 2021) and has an acceptance criterion with a measurement threshold in Table 3.8 (AC-14 to AC-18).

For example, the quality attribute scenario of NFR-02 has all six parts (Section 2.4.3): the source of stimulus is the driver; the stimulus is the driver finishing an utterance; the environment is an open session under normal operating conditions; the artifact is the Real-time Conversational Communication Service; the response is the agent starting to play audio, either the answer or a filler phrase when the answer is not yet ready; the response measure is a P95 latency of no more than 2 s. The other four requirements are specified with the same structure. The full scenario table for all five requirements is in the supplementary file mentioned in Section 3.3.5, while Table 3.8 records the scenarios compactly: the Given column contains the source of stimulus and the environment, the When column the stimulus and the Then column the response with its measure.

### 3.4.2. Architectural Constraints

Table 3.7 lists four mandatory design constraints derived from the requirements; these constraints serve as the basis for checking whether the source code complies with the design.

**Table 3.7.** Architectural constraints

| ID | Constraint | Source requirement |
|---|---|---|
| CON-01 | The conversational agent accesses business data only through HTTP APIs | General rules (Section 3.3); NFR-03; NFR-04 |
| CON-02 | Each service owns its own data; other services access it through APIs | NFR-03; NFR-04 |
| CON-03 | Login JWTs are issued only by the Identity Service | NFR-05 |
| CON-04 | Every conversation session is tagged with a room ID in the logs | NFR-04 |

### 3.4.3. From Non-functional Requirements to Architectural Tactics

The architectural tactics (Bass et al., 2021; Section 2.5) for each non-functional requirement are recorded in the second column of AC-14 to AC-18 (Table 3.8); the implementation mechanisms are presented in Chapter 4. The tactics of NFR-02 to NFR-05 require three structural decisions: separating the conversational agent from the business services; separating the supporting functions (messaging, call records) from the trip data so that failures do not spread; and centralizing identity in one service. The properties of microservices realize these tactics (Table 2.1). By contrast, the tactics of NFR-01 reside in the conversational agent and therefore do not depend on the architectural style.

### 3.4.4. Acceptance Criteria

Acceptance criteria state when a requirement is considered met. Each criterion in Table 3.8 has three parts (Section 2.4.4): Given is the context before the test, taken from the use case; When is the user's action or the event that occurs; Then is the result that must be observable, with a measurement threshold where applicable. For example, AC-02 reads: when the driver has an accepted trip (Given) and says "đã đón khách" (picked up the customer) (When), the trip must move to the picked-up state and the assistant confirms only after the system has recorded it (Then).

Table 3.8 has three groups of criteria:

- **AC-01 to AC-13** test the functional requirements: AC-01 to AC-09 for the driver (AC-07 also covers the customer's FR-K04), AC-10 and AC-11 for the customer, AC-12 for the dispatcher and AC-13 for the system administrator. Each trial is scored as correct or incorrect.
- **AC-14 to AC-18** test the five non-functional requirements. The second column additionally records the chosen architectural tactics (Section 3.4.3); the Then column records the quantitative threshold.
- **AC-19** is a comparative measurement for the speech recognition stage, with no pass or fail threshold, because the thesis does not yet have a basis for setting a word error rate threshold for Vietnamese in the vehicle cabin.

In Chapter 6, a criterion is judged to pass when the measured result satisfies the Then column (Section 6.3). For AC-01 to AC-08, Chapter 6 reports the aggregate tool-calling accuracy and business task completion rate on the sample of graded turns (Section 6.6) instead of giving a verdict on each criterion; AC-09 and AC-12 are functionally tested on real devices (Table 6.15). In the Given column, SC and RS are the IDs of the load test and fault injection scenarios, described in Sections 6.8 and 6.9. Eighteen functional requirements have no dedicated criterion: FR-T06, FR-T07, FR-C03 to FR-C05, FR-W01, FR-W02, FR-I02, FR-K02, FR-L01, FR-A02, FR-Q01, FR-Q03 to FR-Q05 and FR-S01 to FR-S03; they are implemented but not quantitatively evaluated, except that FR-C03 is tested together with AC-11 (Table 6.13) and FR-T07 is additionally measured (Table 6.14).

**Table 3.8.** Architectural tactics and acceptance criteria by requirement

| ID | Requirement and architectural tactics | Given | When | Then |
|---|---|---|---|---|
| **Functional requirements** | | | | |
| AC-01 | FR-T01, FR-T02 | There are trips for the day | Ask about the number of trips and the current trip | Correct tool called; data matches |
| AC-02 | FR-T03 | There is an accepted trip | Say "đã đón khách" (picked up the customer) | Trip moves to the picked-up state; confirmed after recording |
| AC-03 | FR-T04, FR-L03 | There is a trip offer call | Say "nhận" (accept) / "không nhận" (decline) | Trip is updated correctly; session has no other functions |
| AC-04 | FR-T05, FR-I01 | Trip is active | Cancel the trip or report a customer no-show | Asks for confirmation; records only after the driver agrees |
| AC-05 | FR-C01, FR-C02 | Trip has the customer's number | Say "Gọi khách" (Call the customer) or read out another number | Calls the correct customer in the default mode; another number is dialed after confirmation |
| AC-06 | FR-E01, FR-E02 | Earnings data exists | Ask about earnings; turn off trip acceptance | Figures match; status confirmed after recording |
| AC-07 | FR-F01, FR-K04 | Handbook is loaded | Ask how to use the app or an out-of-scope question | Answers correctly per the handbook; declines out-of-scope questions and points to the appropriate channel |
| AC-08 | FR-L02 | Session is open | Driver stays silent | Prompts once after about 15 s; if still silent, ends the session |
| AC-09 | FR-A01 | Assistant is not yet open | Say the wake word | Session opens as it does when the button is pressed |
| AC-10 | FR-K01 | Agent is calling on the driver's behalf | Customer asks for more waiting time | Records it, sends a summary to the driver; does not make up a fare or arrival time |
| AC-11 | FR-K03 | Trip has the customer's number | Request a trip confirmation | Customer receives the correct SMS; assistant reports the result |
| AC-12 | FR-Q02 | Assigned driver is online | Dispatcher sends the offer | Driver receives the trip offer call or notification |
| AC-13 | FR-O01, FR-O02 | There are records for one day | 00:15 arrives or regeneration is requested | Report has all metrics, records the sample size and can be displayed |
| **Non-functional requirements** | | | | |
| AC-14 | NFR-01. Support the user: cancel; maintain task, user and system models | Driver is driving, UC01–UC06, UC09 | Risky action | 100% of risky actions have a confirmation step; every driving-behavior check item passes |
| AC-15 | NFR-02. Control resource demand: reduce overhead (preload context), bound execution times. Manage resources: introduce concurrency (filler phrases), maintain multiple copies of data (session state), increase resources (dedicated container) | UC01, UC03, UC04, UC07 | End of utterance | P95 ≤ 2 s, measured to the agent's first audio; when the answer is not yet ready, the first audio is a filler phrase |
| AC-16 | NFR-03. Manage resources: increase resources, multiple agent replicas independent of the API | Simulation; SC-01, SC-02 (sessions); SC-03 (API, reference only) | Number of sessions 1 → 20 | P95 increase ≤ 20%; failed sessions < 1% |
| AC-17 | NFR-04. Detect faults: monitor, heartbeat, exception. Recover: redundancy (AI provider, replicas), retry, graceful degradation | Session running; RS-01–RS-05 | Inject faults into the API, supporting services and the AI provider; stop one replica | No session ends abnormally (100%); failed action reported clearly; recovery time recorded |
| AC-18 | NFR-05. Resist attacks: identify, authenticate, authorize; limit exposure, encrypt. Recover: audit trail | Source code, configuration, logs | Run the security checklist | 100% of items pass: only the Identity Service issues login JWTs; no secrets in code; logs contain no full phone numbers or tokens |
| **Measurement** | | | | |
| AC-19 | Speech recognition | Fixed reference sentence set | Read aloud in quiet conditions and with vehicle cabin noise | Compare the word error rate between the two conditions |

## 3.5. Requirements Scope

**In scope:** the functional requirements of the driver (FR-T, FR-C, FR-W, FR-I, FR-E, FR-F, FR-A, FR-L), the customer (FR-K), the dispatcher (FR-Q), the system administrator (FR-S, FR-O) and the five non-functional requirements NFR-01 to NFR-05.

**Out of scope** (supplementing Section 1.5.3): turn-by-turn voice navigation (the in-app map directions described in Section 5.4.4 serve only as support); payment, refunds, insurance and disputes; profile changes, license plate changes and password recovery; other ride-hailing platforms; the channel through which customers book on the web themselves (optional, present in the source code but not evaluated).

## Chapter Summary

Chapter 3 has identified four personas (the driver is the favored class), 38 functional requirements, 18 use cases, five non-functional requirements tied to architectural tactics, four architectural constraints and 19 acceptance criteria; Chapter 4 uses these results as architectural drivers.
