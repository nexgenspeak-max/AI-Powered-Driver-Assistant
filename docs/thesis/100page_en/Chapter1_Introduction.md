# Chapter 1. Introduction

## 1.1. Background and Research Motivation

Ride-hailing drivers still have to use their phones while driving to confirm trips, update pickup and drop-off status, contact customers and look up routes, which takes their eyes off the road and their hands off the steering wheel. The thesis targets taxi companies that take trip bookings through a call center, where dispatchers create trips and assign them to drivers; drivers are the only group that operates the system while driving, so they bear the greatest safety risk.

The SHRP 2 study of more than 900 crashes involving more than 3,500 drivers found that driver-related factors were present in nearly 90% of crashes and that operating handheld devices significantly increased the risk (Dingus et al., 2016). According to the U.S. Insurance Institute for Highway Safety, using a phone while driving makes the crash risk roughly two to six times higher (Insurance Institute for Highway Safety, n.d.). Voice interaction helps reduce the time spent looking at and touching the screen (see the limitations in Section 2.9.1).

On the technical side, speech recognition (Speech-to-Text – STT), large language models (Large Language Model – LLM) and speech synthesis (Text-to-Speech – TTS) are all available as artificial intelligence (Artificial Intelligence – AI) services that can be combined into a real-time processing pipeline. Tool calling (function calling) lets the model choose a function and its parameters for the software to execute through an application programming interface (Application Programming Interface – API) (Schick et al., 2023).

Audio reaches the system along two paths: the web real-time communication protocol (Web Real-Time Communication – WebRTC) connects the driver app to the server, while the session initiation protocol (Session Initiation Protocol – SIP) connects the system to the telephone network (LiveKit Inc., n.d.). The system needs to respond quickly, serve many concurrent sessions, withstand the failure of a service or an AI provider and protect personal data. It is precisely these non-functional requirements (Non-Functional Requirement – NFR) that lead the thesis to choose a microservices architecture on the cloud.

## 1.2. Problem Statement

The problem is to design, implement and evaluate an AI voice assistant for drivers while they are on trips: it listens to requests, understands intent, carries out business operations on the trip management system through tool calls and replies by voice in real time. The primary language is Vietnamese; English is supported at a functional level (illustrating that adding a language does not require changing the processing flow) and is not evaluated quantitatively.

The three groups of business operations are trip lookup and management, communication with customers (calling and messaging via the server) and operational support (pickup time reminders, guidance on using the app). Drivers use the assistant through two channels: within the driver app (WebRTC) and via a phone call (SIP). The system also serves customers, dispatchers and system administrators (Section 3.2). In addition to the non-functional requirements in Section 1.1, the system must be robust to noise in the vehicle cabin.

## 1.3. Research Objectives

The general objective is to build an AI voice assistant that reduces drivers' manual operations on the phone, and to evaluate its technical feasibility with a prototype and measured metrics. The four specific objectives are:

1. Analyze functional requirements (Functional Requirement – FR) by user group and non-functional requirements according to a standard quality model, together with testable acceptance criteria.
2. Propose a microservices architecture derived from the non-functional requirements through architectural tactics: separating the conversational agent from the business services, automatically switching to fallback STT, LLM and TTS providers, and distinguishing session types.
3. Implement a prototype that serves both channels (the app via WebRTC, phone calls via SIP), including a mobile app for drivers, backend services and infrastructure as code for Amazon Web Services (AWS).
4. Evaluate the prototype against each requirement: latency, accuracy of speech recognition and tool calling, business task completion rate, scalability and resilience; evaluate usability and security against checklists.

The target threshold for response latency (from when the driver finishes speaking to when the system starts replying) is P95 ≤ 2 s, meaning no more than 5 in 100 turns wait longer than 2 seconds (Section 2.8); the word error rate (Word Error Rate – WER) is compared between quiet and noisy conditions. The other thresholds are given in Table 3.8, and the measurement method in Section 6.3.

## 1.4. Research Questions

Four research questions (Research Question – RQ) are mapped to the objectives and chapters in Table 1.1.

- **RQ1.** Does a microservices architecture derived from the non-functional requirements provide the scalability and resilience needed for a real-time voice assistant that carries out business operations through tool calls?
- **RQ2.** For the core flows (viewing the trip schedule, updating progress, contacting customers, asking how to use the app), what level does response latency reach relative to the P95 ≤ 2 s threshold, and which component dominates it?
- **RQ3.** How does the word error rate of the speech recognition stage change between a quiet environment and a noisy environment simulating a vehicle cabin?
- **RQ4.** For the set of business scenarios, what levels do the correct tool selection rate and the correct business task completion rate reach, and which common errors affect the hands-free experience?

**Table 1.1.** Mapping between research objectives, research questions and the chapters that answer them

| No. | Specific objective | Question | Target criterion / metric | Chapter |
|---|---|---|---|---|
| 1 | Requirements analysis | Basis for RQ1–RQ4 | FR by user group; NFR according to ISO/IEC 25010; Given – When – Then criteria | 3 |
| 2 | Architecture proposal | RQ1 | Microservices derived from NFRs through architectural tactics; structural and behavioral models | 4 |
| 3 | Prototype implementation | RQ1 | Backend, conversational agent, driver app, infrastructure as code | 5 |
| 4 | Evaluation | RQ1–RQ4 | Scalability, resilience (RQ1); P95 ≤ 2 s (RQ2); WER (RQ3); tool calling, business task completion (RQ4) | 6 |

## 1.5. Research Scope and Limitations

### 1.5.1. Research Subject, Setting and Time Frame

The research subject is a voice assistant for ride-hailing drivers and the system architecture that serves the assistant. The research setting is a prototype running in development and test environments, not commercial operation. The research period is 2025–2026; the figures reflect the configuration at the time of measurement (Chapter 6).

### 1.5.2. Research Scope

The thesis focuses on the assistant and on the architecture that integrates the assistant with the trip operations platform, and does not build a complete transport management system (optimal trip assignment, fare calculation, payment). The scope covers the three groups of business operations and the bilingual conversation described in Section 1.2, the wake word and the SIP channel connecting to the public switched telephone network (Public Switched Telephone Network – PSTN). The system consists of six services (Section 4.4); the term "conversational agent" is used to refer to the conversational behavior of the Real-time Conversational Communication Service.

### 1.5.3. Limitations

The thesis does not retrain STT, LLM or TTS models but uses the providers' models through a replaceable intermediate layer. The scope does not include group messaging between drivers, turn-by-turn navigation, payment disputes or legal complaints. Scalability and resilience are tested in a local simulated environment, not on real AWS. The system has not yet been tested with real drivers; the conversation sessions were conducted by the author (analyzed in Section 6.13).

## 1.6. Research Methodology

The thesis applies design science research: building design artifacts (the architecture and the prototype) for a practical problem and then evaluating them rigorously (Hevner et al., 2004). The six activities of this method (Peffers et al., 2007)—problem identification, objective definition, design and development, demonstration, evaluation, communication—correspond, respectively, to Sections 1.1–1.2 and Chapter 2; Sections 1.3–1.4 and Chapter 3; Chapters 4–5; Chapter 5 and Appendix B; Chapter 6; the full text of the thesis together with the public source code (Section 5.2).

The evaluation strategy follows the FEDS framework (Venable et al., 2016): because the main risk is technical risk, the prototype is evaluated first under artificial conditions and later with real users. The thesis has so far carried out only the first stage, consisting of the author's session logs, two rounds of latency measurement with virtual drivers, a reference sentence set, manual scoring of a sample of turns, load testing and simulated fault injection. Each requirement has an ID (for example, FR-T01, NFR-02) so that it can be traced to design, implementation and evaluation (Sections 4.9, 5.7 and Table 6.15). Threats to validity are analyzed in Section 6.13 in four categories: internal, external, construct and conclusion (Wohlin et al., 2012).

## 1.7. Contributions of the Thesis

The four contributions below are positioned against related work and systems in Table 2.2 (by capability) and Table 6.16 (by measured results).

1. **A reference architecture for a voice assistant that executes business operations:** microservices targeting AWS, derived from five non-functional requirements, together with trade-off and risk analysis (Chapters 3 and 4).
2. **An end-to-end prototype with public source code:** a conversational agent developed in this thesis on the open-source LiveKit Agents framework (Section 4.6.1), with an STT – tool-calling LLM – TTS pipeline, filler phrases (played before the 2-second mark when the answer is not yet ready) and fallback providers, serving drivers through the app (WebRTC) and through phone calls (SIP) (Chapter 5).
3. **An evaluation framework tied to acceptance criteria:** 19 Given – When – Then criteria together with traceability from requirements to results (Chapters 3 and 6).
4. **Experimental evidence on the limits of the cascaded processing pipeline:** waiting for STT to return the final result of an utterance and waiting for the LLM to generate the first token of each leg take about 1 second, so the cascaded pipeline has almost no headroom left within the 2-second budget. The P95 latency to first audio was 2.58 s in the first measurement run and only came close to the threshold (1.99 s) after the filler phrase was changed to play earlier; the time to the actual answer still exceeded 2 seconds in most turns. Meeting the threshold therefore depends more on the AI providers than on how the services are divided (Chapter 6).

## 1.8. Thesis Structure

Chapter 2: theoretical background and related work; Chapter 3: requirements analysis; Chapter 4: system design; Chapter 5: implementation; Chapter 6: experiments and evaluation. The Conclusion presents the limitations and future work; the Appendices contain supplementary material.

## Chapter Summary

Chapter 1 has established the problem, objectives, research questions, methodology and contributions; Chapter 2 next presents the theoretical background.
