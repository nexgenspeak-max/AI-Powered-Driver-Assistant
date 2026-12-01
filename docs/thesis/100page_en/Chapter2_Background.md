# Chapter 2. Background and Related Work

This chapter has three parts. Sections 2.1–2.3 present the technical foundations of a voice assistant: the processing pipeline, tool calling and real-time communication. Sections 2.4–2.7 present the software engineering foundations used in Chapters 3 and 4: requirements, quality models, architectural tactics, microservices and cloud computing. Sections 2.8–2.11 cover the basis for choosing the latency threshold, the related work and systems, the evaluation metrics and the gaps that the thesis addresses.

## 2.1. Processing Pipeline Architecture of a Voice Assistant

A conversation turn passes through three stages: speech recognition converts audio into text; a large language model generates a response or selects a business action; speech synthesis converts the response into audio. This cascaded pipeline allows each stage to be replaced independently but accumulates the latency of the steps: end-of-utterance detection, generation of the first token and synthesis of the first audio segment. A token is the smallest unit of text that the model generates. Earlier evaluations of voice assistants mainly used clean speech (Chen et al., 2024), whereas drivers speak amid cabin noise and need responses that match real data, without fabricated information.

## 2.2. Large Language Models with Tool-Calling Capability

Language models can learn to use external tools (Schick et al., 2023). With the tool-calling mechanism (function calling), the model selects a predefined tool and fills in parameters according to a schema so that the system can execute it through a server-side API (Patil et al., 2025). As a result, the assistant can accept a trip, update a status or call the customer on the driver's behalf. This approach faces three difficulties: tools with similar meanings, such as "cancel the ongoing trip" and "decline a new trip", are easily confused; hard-to-undo operations require the driver's confirmation beforehand; and spoken responses must be short because the driver cannot reread them as with text.

For questions that require knowledge outside the training data, retrieval-augmented generation combines a language model with an external document store: the system finds the relevant document passages and then places them in the model's context (Lewis et al., 2020). The thesis uses this method for questions about how to use the app (FR-F01, Chapter 5).

## 2.3. Real-Time Communication: WebRTC and SIP

WebRTC is the standard protocol suite for real-time voice and video (Alvestrand, 2021). SIP is a signaling protocol used to establish, modify and terminate communication sessions, including telephone calls over the Internet (Rosenberg et al., 2002). The driver and the conversational agent join the same conversation room on the media server. Calls from the PSTN are brought into the room through a SIP trunk (a SIP connection between the telecom carrier and the media server) and share the same business logic as the app channel. The thesis uses the LiveKit Agents framework (LiveKit Inc., n.d.) to transport audio, integrate the STT, LLM and TTS providers and fall back when a provider fails (Section 5.3.4).

## 2.4. Software Requirements and Quality Models

### 2.4.1. Stakeholders, User Classes and Personas

User requirements are written from the user's perspective, while system requirements describe in detail what the software must do (Sommerville, 2016). Users are divided into classes by frequency of use, functions used, circumstances and proficiency; when requirements conflict, the favored class is served first (Wiegers & Beatty, 2013). Each class is described by a persona (Cooper et al., 2014). The thesis identifies four user classes, of which drivers are the favored class (Table 3.1, Section 3.2).

### 2.4.2. Functional Requirements, Non-Functional Requirements and the ISO/IEC 25010 Model

Functional requirements describe what the system must do; non-functional requirements describe how well the system must do it. Non-functional requirements are classified according to ISO/IEC 25010:2023 with nine characteristics: functional suitability, performance efficiency, compatibility, interaction capability, reliability, security, maintainability, flexibility and safety (ISO/IEC, 2023). The thesis uses four terminology conventions:

- **Performance** is short for "performance efficiency"; latency belongs to the sub-characteristic "time behavior".
- **Usability** is equivalent to "interaction capability".
- **Scalability** is a sub-characteristic of flexibility.
- **Resilience** comprises three sub-characteristics of reliability: availability, fault tolerance and recoverability.

The goal of resilience is to prevent internal faults from becoming observable failures (Bass et al., 2021).

### 2.4.3. Quality Attribute Scenarios

Each quality requirement is specified by a six-part scenario: source of stimulus, stimulus, environment, artifact, response and response measure (Bass et al., 2021). The non-functional requirements in Chapter 3 are specified according to this structure and serve as architectural drivers for the design in Chapter 4.

### 2.4.4. Acceptance Criteria

An acceptance criterion is a condition that a product must satisfy to be accepted by stakeholders; criteria must be testable and give a clear pass/fail result (ISTQB, n.d.). The thesis writes criteria in the Given – When – Then form of behavior-driven development (North, 2006). In terms of a quality attribute scenario, Given corresponds to the source of stimulus and the environment, When corresponds to the stimulus and Then corresponds to the response together with the response measure.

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

Microservices organize an application into small services. Each service runs in its own process, communicates through lightweight mechanisms such as the Hypertext Transfer Protocol (HTTP), is built around a business capability and is deployed independently (Dragoni et al., 2017; Lewis & Fowler, 2014). Each service corresponds to a bounded context and hides its data (Newman, 2021); the architecture is usually accompanied by the "database per service" and "API gateway" patterns (Richardson, 2018). As a trade-off, this architecture makes operations more complex and makes it difficult to test and monitor across services and to ensure data consistency (Soldani et al., 2018). The choice of microservices must therefore be justified by the requirements and recorded in an architecture decision record (ADR) in Chapter 4.

## 2.7. Cloud Computing: Serverless and Containers

Serverless computing hands infrastructure management to the provider: the platform provisions resources automatically, scales with the number of requests and charges by usage (Jonas et al., 2019). Function as a service (FaaS), typified by AWS Lambda, suits fast, stateless APIs but is limited in execution time and suffers from cold-start latency (the first invocation after an idle period must wait for the function to initialize). For this reason, FaaS does not suit the conversational agent, which holds long-lived connections. The agent therefore runs on managed containers, namely Amazon Elastic Container Service (ECS) on AWS Fargate, and scales horizontally by increasing the number of replicas. The reliability and performance efficiency pillars of the AWS Well-Architected Framework (Amazon Web Services, 2024) correspond to the requirements for resilience, scalability and performance.

## 2.8. Driving Safety and the Basis for Choosing the Latency Threshold

The guidelines of the U.S. National Highway Traffic Safety Administration set criteria for visual-manual tasks: glances away from the road should average no more than 2.0 s, and no more than 15% of glances away should last longer than 2.0 s. In addition, the total eyes-off-road time should be no more than 12 s (National Highway Traffic Safety Administration, 2013). These criteria concern eyes-off-road time, not response waiting time; they are the reason the thesis chooses voice interaction, which reduces glancing away but does not eliminate cognitive load (Section 2.9.1).

Regarding waiting time, the most common turn-transition gap in natural conversation is 0–200 ms (Stivers et al., 2009), a level that is difficult for an STT – LLM – TTS pipeline over the network to reach. In human–computer interaction, about 1 s is the limit for the user's flow of thought to remain uninterrupted; when the wait is longer, the system should show that it is processing (Nielsen, 1993). For robots that communicate by speech, users rated the robot highest when it responded after about 1 s, and the rating remained stable up to 2 s (Shiwa et al., 2009). The same authors recommended that robots respond within 2 s and showed that a filler phrase softened the negative impression when users had to wait a long time. With an in-vehicle voice assistant, the driver does not look at the screen, so a prolonged silence can easily lead them to believe that the system has not heard them.

On the basis of these results, the thesis chooses P95 ≤ 2 s as the threshold for response latency and plays a short filler phrase before the 2-second mark when the response is not yet ready, to signal that the system is processing. This threshold is based on research on communicative robots and human–computer interfaces; the thesis has not yet validated it with drivers on the road.

## 2.9. Related Work

This section is not a systematic review. The sources were selected for their direct relevance to the problem and fall into two groups: research works with published evaluation data (Section 2.9.1) and official documentation of products and platforms in practical use (Section 2.9.2). Section 2.9.3 places the thesis alongside both groups.

### 2.9.1. Research Works

The works below are arranged by topic; for each topic, the published results and what the thesis builds on are stated.

**In-vehicle voice interaction and cognitive distraction.** Measurements of the visual and cognitive load of in-vehicle information systems showed that many functions were distracting enough that they should not be used while driving (Strayer et al., 2019). The same study showed that voice interaction reduced the need to look at and touch the screen but did not eliminate cognitive load. Therefore, the thesis restricts functions by session type (FR-L03), requires each response turn to carry one main point (NFR-01, Section 4.8) and treats on-road safety as a limitation of the evaluation (Section 6.13).

**Tool-calling language models and how they are evaluated.** Language models can learn to call tools (Schick et al., 2023). Gorilla (Patil et al., 2023) and ToolLLM (Qin et al., 2023) evaluated API-calling accuracy at scales from over 1,000 to over 16,000 APIs. The Berkeley Function-Calling Leaderboard (BFCL) (Patil et al., 2025) scores calls by abstract syntax tree matching; its results showed that strong models already handled single-turn calls well, while memory, multi-step decisions and long-horizon reasoning remained challenges. Closest to the thesis is τ-bench (Yao et al., 2024), in which an agent interacts with a simulated user under business policies and a task succeeds only when the final database state matches the expected state. The best model at the time of publication (GPT-4o) completed fewer than 50% of tasks, and fewer than 25% when success was required in all eight repeated runs in the retail domain. For voice agents, τ-Voice (Ray et al., 2026) evaluated 278 tasks involving tool calls. Full-duplex voice agents completed 31–51% of tasks with clean audio and 26–38% with noise and diverse voices, whereas the best text model reached 85%. Accordingly, the thesis defines the "business task completion rate" by the state of backend data (Section 6.3) and applies two-step confirmation to risky operations.

**Latency and turn-taking in conversational systems.** Many systems use a silence threshold to determine that the user has finished speaking, causing unnatural waits or interruptions (Skantze, 2021). The full-duplex end-to-end model Moshi (Défossez et al., 2024) achieved a latency of about 200 ms, much lower than that of a cascaded pipeline (the thesis measured a median, or P50, of 1.79 s to first audio; Section 6.4), but Moshi does not call tools. Some commercial real-time voice services already allow tools to be configured (Section 2.9.2). The thesis nevertheless retains the cascaded pipeline because each of the STT, LLM and TTS stages can be replaced and each stage has a fallback provider (Section 4.7). Latency is partly offset by filler phrases, and end-of-utterance detection time is separated out in the bottleneck analysis (Table 6.4).

**Vietnamese speech recognition and noisy conditions.** Whisper large-v2 achieved a word error rate of 10.3% on the Vietnamese portion of the Few-shot Learning Evaluation of Universal Representations of Speech (FLEURS) set (Radford et al., 2023). The thesis uses this figure to position the speech recognition results in Table 6.16. VoiceBench (Chen et al., 2024) pointed out that earlier evaluations of voice assistants had mainly used clean speech, so the thesis measures word error rate under both quiet conditions and conditions with simulated cabin noise (Section 6.5).

**Artificial intelligence in ride-hailing services.** One line of research uses language models as agents for order assignment, vehicle dispatch and driver repositioning to high-demand areas (Lyu et al., 2025); another uses a voice chatbot to increase passengers' sense of safety (Alvarado Contreras et al., 2024). Both lines differ from the thesis in their target users and problems.

**Microservices architecture in practice.** Taibi et al. (2017) surveyed practitioners who had migrated to microservices and summarized the motivations (maintainability, scalability) together with common issues (data decomposition, inter-service communication, complex orchestration). This work and Soldani et al. (2018) both considered enterprise systems in general; among the sources surveyed, the thesis has not found any work that evaluates microservices for a voice assistant that executes business operations.

### 2.9.2. Practical Systems and Applications

Beyond research works, there are commercial products that solve parts of the problem. These products usually do not publish their architecture or evaluation data, so the thesis compares them only by the capabilities that the vendors publish (accessed November 2026).

**In-vehicle voice assistants.** Android Auto lets drivers use voice to navigate, send messages and play music (Google, n.d.); CarPlay lets drivers use Siri to make calls, listen to and reply to messages and play music (Apple, n.d.). These assistants serve drivers in general and are tightly bound to the vehicle and the phone. The published documentation does not describe a connection to a taxi company's trip management system, so these assistants do not view the trip schedule or update trip status on the driver's behalf.

**Assistants in ride-hailing platforms' driver apps.** Grab has announced its Driver AI Assistant, which lets drivers speak or type requests to receive guidance on handling common situations, suggestions for increasing earnings, analysis of their work performance and drafts of messages to customers. The assistant is available in six countries, including Vietnam (Grab, 2026). The announcement does not state that the assistant accepts trips or updates trip status, nor does it state the supported languages. In Vietnam, Green SM has a "Trợ lý Tài xế" (Driver Assistant) that tracks the operating rate and sends suggestions and alerts in the app; the announcement does not mention voice interaction (Green SM, 2026). These products run in production with large numbers of drivers, something the thesis does not yet have. However, they are tied to each platform's own app, so taxi companies that take trips through a call center cannot use them.

**Platforms for building voice agents.** LiveKit Agents provides an STT – LLM – TTS pipeline, a tool declaration mechanism and the ability to make and receive calls over SIP (LiveKit Inc., n.d.). The OpenAI Realtime API receives telephone calls over SIP and connects each call to a real-time model configured with tools (OpenAI, n.d.). Thus, the voice processing pipeline and the telephone connection are off-the-shelf components, not contributions of the thesis. The contribution of the thesis lies in the requirements and business operations of a taxi company with dispatchers, an architecture derived from non-functional requirements and published evaluation results.

### 2.9.3. Comparison and Positioning

Table 2.2 places the thesis alongside the works and systems in the two sections above. "Partial" means present but not a focus, or only partly satisfied; "Not disclosed" means the cited source does not state it.

**Table 2.2.** Comparison of the thesis with related work and systems

| Work or system | Type | Real-time voice | Task execution via tools | Ride-hailing drivers | Telephone channel | Distributed system evaluation |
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

Table 2.2 shows that each individual capability already exists. Existing systems are stronger than the thesis in three respects: the products of large platforms already run with real drivers; in-vehicle assistants integrate deeply with the vehicle; and full-duplex models have much lower latency. The thesis differs in combining these capabilities for a context that has not been publicly described, namely a taxi company with dispatchers that takes trips through a call center. The assistant performs trip operations with a confirmation step and shares the same logic between the app and telephone calls. It also comes with a public architecture, source code and evaluation data, including results that did not meet their targets.

## 2.10. Evaluation Metrics

The thesis uses six quantitative metrics tied to the four research questions: scalability and resilience for the first question; P50 and P95 response latency for the second; word error rate for the third; and tool-calling accuracy and business task completion rate for the fourth. Business task completion rate is computed from the data state, following τ-bench (Yao et al., 2024); tool-calling accuracy is computed by matching the tool name and parameters, following BFCL (Patil et al., 2025). Usability and security are evaluated with two checklists (Sections 6.7 and 6.10). Definitions and measurement methods are presented in Section 6.3.

## 2.11. Research Gap and Thesis Direction

Table 2.2 reveals three gaps within the scope of the surveyed sources. First, no publication yet describes the combination of real-time voice conversation, execution of trip operations through tool calls and a telephone call channel for ride-hailing drivers, even though each component already exists on commercial platforms. Second, AI research in ride-hailing leans toward the platform or the passenger, while the driver assistants of large platforms are closed products tied to their own apps; taxi companies that take trips through a call center therefore have no publicly described solution. Third, these sources do not publish architectural reasoning from non-functional requirements, nor do they publish data on the scalability and resilience of a voice assistant that executes business operations. These gaps concern the public literature; they are not a claim that no similar system exists. The following chapters address these three gaps within the scope stated in Section 1.5.

## Chapter Summary

Chapter 2 has presented the technical and software engineering foundations, the basis for the 2-second latency threshold, the related work and systems (Table 2.2), the six evaluation metrics and the three gaps that the thesis addresses (Section 2.11). Chapter 3 applies these concepts to analyze the requirements.
