# Chapter 2. Background and Related Work

This chapter has three parts. Sections 2.1 to 2.3 present the technical foundations of a voice assistant: the processing pipeline, tool calling and real-time communication. Sections 2.4 to 2.7 present the software engineering foundations used in Chapters 3 and 4: requirements, quality models, architectural tactics, microservices and cloud computing. Sections 2.8 to 2.11 give the basis for choosing the latency threshold, the related work and systems, the evaluation metrics and the gap that the thesis addresses.

## 2.1. Processing Pipeline Architecture of a Voice Assistant

A conversation turn passes through three stages: speech recognition (STT) converts audio into text; a large language model (LLM) generates a response or selects a business action; speech synthesis (TTS) converts the response into audio. This cascaded pipeline allows each stage to be replaced independently but accumulates the latency of the steps: end-of-utterance detection, generation of the first token and synthesis of the first audio segment. A token is the smallest unit of text that the model generates. Earlier evaluations of voice assistants mainly used clean speech (Chen et al., 2024), whereas drivers speak amid cabin noise and need responses that match real data, without fabricated information.

## 2.2. Large Language Models with Tool-Calling Capability

Language models can learn to use external tools (Schick et al., 2023). With the tool-calling mechanism (function calling), the model selects a predefined tool and fills in parameters according to a schema so that the system can execute it through a server-side API (Patil et al., 2025); thanks to this, the assistant can accept a trip, update a status or call the customer on the driver's behalf. This approach faces three difficulties: tools with similar meanings, such as "cancel the ongoing trip" and "decline a new trip" are easily confused; hard-to-undo operations require the driver's confirmation beforehand; spoken responses must be short because the driver cannot reread them as they could with text.

For questions that require knowledge outside the training data, retrieval-augmented generation combines a language model with an external document store: the system finds the relevant document passages and then places them into the model's context (Lewis et al., 2020). The thesis uses this method for questions about how to use the app (FR-F01, Chapter 5).

## 2.3. Real-Time Communication: WebRTC and SIP

WebRTC is the standard protocol suite for real-time voice and video (Alvestrand, 2021). SIP is a signaling protocol used to establish, modify and terminate communication sessions, including telephone calls over the Internet (Rosenberg et al., 2002). The driver and the conversational agent join the same conversation room on the media server; calls from the public switched telephone network (PSTN) are brought into the room through a SIP trunk (a SIP connection between the telecom carrier and the media server) and share the same business logic as the app channel. The thesis uses the LiveKit Agents framework (LiveKit Inc., n.d.) to transport audio, integrate the STT, LLM and TTS providers, and fall back when a provider fails (Section 5.3.4).

## 2.4. Software Requirements and Quality Models

### 2.4.1. Stakeholders, User Classes and Personas

User requirements are written from the user's perspective, while system requirements describe in detail what the software must do (Sommerville, 2016). Users are divided into classes by frequency of use, functions used, circumstances and proficiency; when requirements conflict, the favored class is served first (Wiegers & Beatty, 2013). Each class is described by a persona (Cooper et al., 2014). The thesis identifies four user classes, of which drivers are the favored class (Table 3.1, Section 3.2).

### 2.4.2. Functional Requirements, Non-Functional Requirements and the ISO/IEC 25010 Model

Functional requirements describe what the system must do; non-functional requirements (NFR) describe how well the system must do it. Non-functional requirements are classified according to ISO/IEC 25010:2023 with nine characteristics: functional suitability, performance efficiency, compatibility, interaction capability, reliability, security, maintainability, flexibility and safety (ISO/IEC, 2023). The thesis uses four terminology conventions:

- **Performance** is short for "performance efficiency"; latency belongs to the sub-characteristic "time behavior".
- **Usability** is equivalent to "interaction capability".
- **Scalability** is a sub-characteristic of flexibility.
- **Resilience** comprises three sub-characteristics of reliability: availability, fault tolerance and recoverability.

The goal of resilience is to prevent internal faults from becoming observable failures (Bass et al., 2021).

### 2.4.3. Quality Attribute Scenarios

Each quality requirement is specified by a six-part scenario: source of stimulus, stimulus, environment, artifact, response and response measure (Bass et al., 2021). The non-functional requirements in Chapter 3 are specified according to this structure and serve as architectural drivers for the design in Chapter 4.

### 2.4.4. Acceptance Criteria

An acceptance criterion is a condition that a product must satisfy to be accepted by stakeholders; criteria must be testable and give a clear pass/fail result (ISTQB, n.d.). The thesis writes criteria in the Given – When – Then form of behavior-driven development (North, 2006). Compared with a quality attribute scenario, Given corresponds to the source of stimulus and the environment, When corresponds to the stimulus, and Then corresponds to the response together with the response measure.

## 2.5. Architectural Tactics

An architectural tactic is a design decision that directly affects the system's response with respect to a quality attribute; an architectural pattern usually bundles several tactics (Bass et al., 2021). The thesis reasons from quality scenario to tactic and then to pattern; Table 2.1 lists the tactics for the attributes tied to the five non-functional requirements (Section 3.4.1) and the corresponding microservices properties.

**Table 2.1.** Architectural tactics used and the corresponding microservices properties

| Attribute (chapter in Bass et al., 2021) | Tactics used | Microservices property that realizes them |
|---|---|---|
| Performance (Chapter 9) | Control resource demand: reduce overhead, bound execution times. Manage resources: increase resources, introduce concurrency, maintain multiple copies | Independent scaling of each service (Newman, 2021) |
| Resilience – availability (Chapter 4) | Detect faults: monitoring, heartbeat, exceptions. Recover from faults: redundancy, retry, graceful degradation | Design for failure (Lewis & Fowler, 2014); isolation of a single service's failure (Newman, 2021) |
| Security (Chapter 11) | Identify, authenticate and authorize actors; limit access and exposure; encrypt data; keep an audit trail | Limited access because each service owns its own data (Lewis & Fowler, 2014); identity centralized in one service (Section 4.4) |
| Usability (Chapter 13) | Cancel; maintain task, user and system models | Realized in the conversational agent and the driver app (Section 4.8) |

Scalability uses the tactics of increasing resources and maintaining multiple copies, realized by running multiple agent replicas (AC-16, Table 3.8). Besides the tactics above, usability is further supported by Nielsen's 10 heuristics (Nielsen, 1994), applied in Section 4.8. Maintainability has no dedicated non-functional requirement, so the thesis does not select tactics specifically for it; the microservices architecture still supports this attribute through organization around business capabilities, infrastructure automation (Lewis & Fowler, 2014) and independent deployment (Newman, 2021).

## 2.6. Microservices Architecture

Microservices organize an application into small services; each service runs in its own process, communicates through lightweight mechanisms such as HTTP, is built around a business capability and is deployed independently (Dragoni et al., 2017; Lewis & Fowler, 2014). Each service corresponds to a bounded context and hides its data (Newman, 2021), and is usually accompanied by the "database per service" and "API gateway" patterns (Richardson, 2018). As a trade-off, this architecture makes operations more complex and makes cross-service testing, monitoring and data consistency difficult (Soldani et al., 2018), so the choice of microservices must be justified by the requirements and recorded in an Architecture Decision Record (ADR) in Chapter 4.

## 2.7. Cloud Computing: Serverless and Containers

Serverless computing hands infrastructure management to the provider: the platform provisions resources automatically, scales with the number of requests and charges by usage (Jonas et al., 2019). Function as a Service (FaaS), typified by AWS Lambda, suits fast, stateless APIs, but is limited in execution time and suffers cold-start latency (the first invocation after an idle period must wait for the function to initialize), so it does not suit the conversational agent, which holds long-lived connections. Therefore, the agent runs on managed containers (Amazon ECS on AWS Fargate) and scales horizontally by increasing the number of replicas. The reliability and performance efficiency pillars of the AWS Well-Architected Framework (Amazon Web Services, 2024) correspond to the requirements for resilience, scalability and performance.

## 2.8. Driving Safety and the Basis for Choosing the Latency Threshold

The guidelines of the U.S. National Highway Traffic Safety Administration set criteria for visual-manual tasks: glances away from the road average no more than 2.0 s, no more than 15% of glances away last longer than 2.0 s, and the total eyes-off-road time is no more than 12 s (National Highway Traffic Safety Administration, 2013). These criteria concern eyes-off-road time, not response waiting time; they are the reason the thesis chooses voice interaction, which reduces glancing away but does not eliminate cognitive load (Section 2.9.1).

Regarding waiting time, the most common turn-transition gap in natural conversation is 0–200 milliseconds (Stivers et al., 2009), a level that an STT – LLM – TTS pipeline over the network can hardly reach. In human–computer interaction, about 1 second is the limit for the user's flow of thought to remain uninterrupted; when the wait is longer, the system should show that it is processing (Nielsen, 1993). For robots that communicate by speech, users rate the robot highest when it responds after about 1 second, and the rating stays stable up to 2 seconds; the authors recommend that robots respond within 2 seconds, and show that a filler phrase softens the bad impression when users must wait a long time (Shiwa et al., 2009). With an in-vehicle voice assistant, the driver does not look at the screen, so a prolonged silence can easily make them think the system has not heard them.

From these results, the thesis chooses P95 ≤ 2 s as the threshold for response latency and plays a short filler phrase before the 2-second mark when the response is not yet ready, to signal that the system is processing. This threshold is based on research on communicative robots and human–computer interfaces; the thesis has not yet validated it with drivers on the road.

## 2.9. Related Work

This section is not a systematic review. The sources are selected for their direct relevance to the problem and fall into two groups: research works with published evaluation data (Section 2.9.1) and official documentation of products and platforms in practical use (Section 2.9.2). Section 2.9.3 places the thesis alongside both groups.

### 2.9.1. Research Works

The works below are arranged by topic; each topic states the published results and what the thesis builds on.

**In-vehicle voice interaction and cognitive distraction.** Measurements of the visual and cognitive load of in-vehicle information systems show that many functions are so distracting that they should not be used while driving; voice interaction reduces looking at and touching the screen but does not eliminate cognitive load (Strayer et al., 2019). Therefore, the thesis restricts functions by session type (FR-L03), requires each response turn to carry one main point (NFR-01, Section 4.8) and treats on-road safety as a limitation of the evaluation (Section 6.13).

**Tool-calling language models and how they are evaluated.** Language models can learn to call tools (Schick et al., 2023). Gorilla (Patil et al., 2023) and ToolLLM (Qin et al., 2023) evaluate API-calling accuracy at scales from over one thousand to over 16,000 APIs. BFCL (Patil et al., 2025) scores by abstract syntax tree matching and shows that strong models already handle single-turn calls well, while memory, multi-step decisions and long-horizon reasoning remain challenges. Closest to the thesis is τ-bench (Yao et al., 2024): an agent interacts with a simulated user under business policies, and a task succeeds only when the final database state matches the expected state; the best model at the time of publication (GPT-4o) completed fewer than 50% of tasks, and fewer than 25% when success was required in all eight repeated runs in the retail domain. For voice agents, τ-Voice (Ray et al., 2026) evaluates 278 tasks involving tool calls: full-duplex voice agents complete 31–51% of tasks with clean audio and 26–38% with noise and diverse voices, whereas the best text model reaches 85%. From this, the thesis defines the "business task completion rate" by the state of backend data (Section 6.3) and applies two-step confirmation to risky operations.

**Latency and turn-taking in conversational systems.** Many systems use a silence threshold to determine that the user has finished speaking, causing unnatural waits or interruptions (Skantze, 2021). The full-duplex end-to-end model Moshi (Défossez et al., 2024) achieves a latency of about 200 milliseconds, much lower than a cascaded pipeline (the thesis measures a P50 of 1.79 s to first audio, Section 6.4), but Moshi does not call tools. Some commercial real-time voice services already allow tools to be configured (Section 2.9.2). The thesis still keeps the cascaded pipeline because each of the STT, LLM and TTS stages can be replaced and each stage has a fallback provider (Section 4.7); latency is partly offset by filler phrases, and end-of-utterance detection time is separated out when analyzing bottlenecks (Table 6.4).

**Vietnamese speech recognition and noisy conditions.** Whisper large-v2 achieves a word error rate of 10.3% on the Vietnamese FLEURS set (Radford et al., 2023); the thesis uses this figure to position the speech recognition results in Table 6.16. VoiceBench (Chen et al., 2024) points out that earlier evaluations of voice assistants mainly used clean speech, so the thesis measures word error rate under both quiet conditions and conditions with simulated cabin noise (Section 6.5).

**Artificial intelligence in ride-hailing services.** One line of research uses language models as agents for order assignment, vehicle dispatch and driver repositioning to high-demand areas (Lyu et al., 2025); another uses a voice chatbot to increase passengers' sense of safety (Alvarado Contreras et al., 2024). Both lines differ from the thesis in their target users and problems.

**Microservices architecture in practice.** Taibi et al. (2017) survey practitioners who have migrated to microservices and summarize the motivations (maintainability, scalability) together with common issues (data decomposition, inter-service communication, complex orchestration). This work and Soldani et al. (2018) both consider enterprise systems in general; among the sources surveyed, the thesis has not found any work that evaluates microservices for a voice assistant that executes business operations.

### 2.9.2. Practical Systems and Applications

Beyond research works, there are commercial products that solve parts of the problem. These products usually do not publish their architecture or evaluation data, so the thesis compares them only by the capabilities that the vendors publish (accessed November 2026).

**In-vehicle voice assistants.** Android Auto lets drivers use voice to navigate, send messages and play music (Google, n.d.); CarPlay lets drivers make calls, listen to and reply to messages, and play music through Siri (Apple, n.d.). These assistants serve drivers in general and are tightly bound to the vehicle and the phone. The published documentation does not describe a connection to a taxi company's trip management system, so they do not view the trip schedule or update trip status on the driver's behalf.

**Assistants in ride-hailing platforms' driver apps.** Grab has announced its Driver AI Assistant, which lets drivers speak or type requests to get guidance on handling common situations, suggestions for increasing earnings, analysis of their work performance and drafts of messages to customers; the assistant is available in six countries, including Vietnam (Grab, 2026). The announcement does not state that the assistant accepts trips or updates trip status, nor does it state the supported languages. In Vietnam, Green SM has a "Trợ lý Tài xế" (Driver Assistant) that tracks the operating rate and sends suggestions and alerts in the app; the announcement does not mention voice interaction (Green SM, 2026). These products run in production with large numbers of drivers, something the thesis does not yet have. However, they are tied to each platform's own app, so taxi companies that take trips through a call center cannot use them.

**Platforms for building voice agents.** LiveKit Agents provides an STT – LLM – TTS pipeline, a tool declaration mechanism, and the ability to make and receive calls over SIP (LiveKit Inc., n.d.). The OpenAI Realtime API receives telephone calls over SIP and connects each call to a real-time model configured with tools (OpenAI, n.d.). Thus, the voice processing pipeline and the telephone connection are off-the-shelf components, not contributions of the thesis. The thesis's contribution lies in the requirements and business operations of a taxi company with dispatchers, an architecture derived from non-functional requirements, and published evaluation results.

### 2.9.3. Comparison and Positioning

Table 2.2 places the thesis alongside the works and systems in the two sections above. "Partial" means present but not a focus, or only partly satisfied; "Not disclosed" means the cited source does not state it.

**Table 2.2.** Comparison of the thesis with related works and systems

| Work, system | Type | Real-time voice | Task execution via tools | Ride-hailing drivers | Telephone channel | Distributed system evaluation |
|---|---|---|---|---|---|---|
| Strayer et al. (2019) | Driver study | Partial | No | No (drivers in general) | No | No |
| Patil et al. (2023) – Gorilla | Model | No | Yes | No | No | No |
| Yao et al. (2024) – τ-bench | Benchmark | No (text) | Yes | No | No | No |
| Ray et al. (2026) – τ-Voice | Benchmark | Yes | Yes | No | No | No |
| Chen et al. (2024) – VoiceBench | Benchmark | Partial | No | No | No | No |
| Défossez et al. (2024) – Moshi | Model | Yes | No | No | No | No |
| Lyu et al. (2025) | Vehicle dispatch framework | No | Partial | No | No | No |
| Alvarado Contreras et al. (2024) | Prototype | Yes | No | No (passengers) | No | No |
| Taibi et al. (2017) | Survey | No | No | No | No | Partial |
| Android Auto, CarPlay | Product | Yes | Partial (navigation, messages, music) | No (drivers in general) | No | Not disclosed |
| Grab – Driver AI Assistant | Product | Yes (speak or type) | Partial (advice, message drafting) | Yes | Not disclosed | Not disclosed |
| LiveKit Agents | Platform | Yes | Yes | No (general-purpose) | Yes | Not disclosed |
| OpenAI Realtime API | Platform | Yes | Yes | No (general-purpose) | Yes | Not disclosed |
| **This thesis** | **Prototype** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes (simulated)** |

Table 2.2 shows that each individual capability already exists. Existing systems are stronger than the thesis in three respects: the products of large platforms already run with real drivers, in-vehicle assistants integrate deeply with the vehicle, and full-duplex models have much lower latency. The thesis differs in combining these capabilities for a context that has not been publicly described, namely a taxi company with dispatchers that takes trips through a call center: the assistant performs trip operations with a confirmation step, shares the same logic between the app and telephone calls, and comes with a public architecture, source code and evaluation data, including results that did not pass.

## 2.10. Evaluation Metrics

The thesis uses six quantitative metrics, tied to the four research questions: scalability and resilience for the first question; P50 and P95 response latency for the second question; word error rate for the third question; tool-calling accuracy and business task completion rate for the fourth question. Business task completion rate is computed from the data state, following τ-bench (Yao et al., 2024); tool-calling accuracy is computed by matching the tool name and parameters, following BFCL (Patil et al., 2025). Usability and security are evaluated with two checklists (Sections 6.7 and 6.10). Definitions and measurement methods are presented in Section 6.3.

## 2.11. Research Gap and Thesis Direction

Table 2.2 reveals three gaps within the scope of the surveyed sources: (1) no publication yet describes the combination of real-time voice conversation, execution of trip operations through tool calls and a telephone call channel for ride-hailing drivers, even though each component already exists on commercial platforms; (2) AI research in ride-hailing leans toward the platform or the passenger, while the driver assistants of large platforms are closed products tied to their own apps, so taxi companies that take trips through a call center have no publicly described solution; (3) these sources do not publish architectural reasoning from non-functional requirements, nor do they publish data on the scalability and resilience of a voice assistant that executes business operations. These are gaps in the public literature, not a claim that no similar system exists. The following chapters address these three gaps within the scope stated in Section 1.5.

## Chapter Summary

Chapter 2 has presented the technical and software engineering foundations, the basis for the 2-second latency threshold, the related works and systems (Table 2.2), the six evaluation metrics and the three gaps that the thesis addresses (Section 2.11). Chapter 3 applies these concepts to analyze the requirements.
