[${REPO_NAME}](../../README.md) > [Governance](README.md) > LLM Adoption Policy
> *Version: 1.0.4 | Last Updated: 2026-03-06*

# LLM-GENERATED PRODUCT ADOPTION POLICY
**Version 1.0 | February 2026**
**CONFIDENTIAL — Internal Use Only**

## 1. Purpose and Scope
This policy governs how our organisation evaluates, takes ownership of, and transitions a software product that was entirely built by a large language model into a state of full human ownership. Once adopted, no LLM will be involved in maintaining, modifying, or extending the codebase. The humans who adopt it own it completely — as though they had written it themselves.

The central challenge this policy addresses is not purely technical. It is organisational. Engineers are understandably cautious about inheriting code they did not write and do not yet understand, produced by a system whose reasoning they cannot interrogate. This policy provides a structured, transparent process that turns that caution into confidence.

**What this policy is NOT**
This is not a policy about using LLMs going forward. It is not about AI-assisted coding workflows. It is specifically and exclusively about how a finished, LLM-built product gets handed over to human engineers who will own it permanently.

## 2. Guiding Principles
Every decision made under this policy is grounded in the following principles.

*   **Understand before you own.** No engineer is asked to accept ownership of code they have not personally understood. Comprehension is a gate, not a suggestion. If the code cannot be understood, it is not adopted — it is rewritten.
*   **Scepticism is healthy.** Engineers who raise concerns about LLM-generated code are not being obstructionist. They are doing exactly what this policy requires. Doubt is the starting point, not the obstacle.
*   **The code must earn its place.** LLM-generated code receives no credibility bonus for being novel or fast to produce. It is judged on the same standards as any other production code. If it does not meet those standards, it does not ship.
*   **Ownership is non-negotiable.** Once adopted, the code is ours. There is no "the LLM wrote it" defence for bugs, security issues, or technical debt. Human engineers are fully accountable from day one.
*   **Transparency over speed.** This process will take time. That is intentional. Rushing adoption to capture speed gains defeats the purpose. The organisation's confidence in the product is more valuable than its delivery timeline.

## 3. What We Are Actually Worried About
Before jumping into process, it is worth being explicit about the real risks.

| Risk Category | Why It Matters |
| :--- | :--- |
| **Plausible but wrong logic** | LLMs generate code that looks correct and even passes basic tests, but contains subtle logical errors that only surface under specific conditions. |
| **Security blind spots** | Training data contains insecure patterns. LLMs may reproduce known vulnerabilities — SQL injection, improper authentication, unsafe deserialisation — without flagging them. |
| **Licence and IP risk** | Generated code may closely mirror patterns from copyrighted open-source projects. Dependencies may carry incompatible licences. |
| **Undocumented assumptions** | The LLM made architectural decisions based on its prompt and training data, not on deep organisational context. Those decisions may be subtly misaligned with our systems and conventions. |
| **Brittle structure** | LLM code can lack the design sensibility of code written by someone who plans to maintain it. Error handling may be superficial, edge cases unhandled, and abstractions arbitrary. |
| **Confidence gap** | Engineers who do not trust the code will not maintain it well. Loss of confidence is a risk to the organisation even if the code is technically sound. |

## 4. The Adoption Process — Overview
Adoption follows a five-phase process. Each phase has a defined entry point, a set of activities, and a clear exit criterion. No phase is skipped.

| Phase | Name | Core Question |
| :--- | :--- | :--- |
| **1** | **Reconnaissance** | What did the LLM actually build, and does it make sense at a high level? |
| **2** | **Structured Audit** | Does the code meet our quality, security, and maintainability standards? |
| **3** | **Ownership & Deep Dive** | Can specific engineers understand and defend every part of this? |
| **4** | **Testing & Hardening** | Does it work correctly under real conditions, and is it production-ready? |
| **5** | **Sign-Off & Handover** | Are we confident enough to ship this and own it permanently? |

## 5. Phase 1 — Reconnaissance
Before any engineer opens the codebase to evaluate it, the organisation needs a clear picture of what exists. This phase is about orientation, not judgement.

**Steps**
1.  **Produce an architectural map.** Before anyone reads a line of code, document the system at a high level. What are the major components? How do they communicate? What are the external dependencies?
2.  **Inventory all dependencies.** Run dependency scanning tooling. Log every library, package, and external service. Flag deprecated items or incompatible licences.
3.  **Run baseline static analysis.** Execute standard linting/static analysis tools. Do not fix anything yet. Record the output as a baseline.
4.  **Write a reconnaissance summary.** A short document (1-2 pages) covering what the product does, structure, dependencies, and static analysis baseline.

**Exit Criterion**: The reconnaissance summary is complete, reviewed by at least two engineers, and signed off by the adoption lead.

## 6. Phase 2 — Structured Audit
This is the core technical evaluation. The code is examined systematically against defined criteria. This is a forensic audit, not a standard code review.

**6.1 Audit Dimensions**
| Dimension | What Is Being Assessed | Examples of Failure |
| :--- | :--- | :--- |
| **Correctness** | Does the code do what it is supposed to do? Are the core logic paths sound? | Off-by-one errors, incorrect assumptions about input formats. |
| **Security** | Are known vulnerability patterns present? Is input validated? | Hardcoded secrets, missing auth checks, unsafe deserialisation. |
| **Maintainability** | Could a human engineer read, understand, and modify this? | Deeply nested logic, inconsistent naming, no error handling. |
| **Testability** | Is the code structured so it can be meaningfully tested? | No tests at all, tightly coupled code that resists unit testing. |

**Steps**
1.  **Assign audit teams.** Divide codebase into modules. Assign to pairs of engineers (excluding the original champion).
2.  **Conduct the audit using the scorecard.** Rate each dimension: Pass, Pass with Remediation, or Fail.
3.  **Run security-specific tooling.** Run SAST/DAST tools.
4.  **Hold an audit review session.** Pairs present findings. Discussion is mandatory.
5.  **Produce the audit decision.** Adopt, Adopt with Remediation, or Do Not Adopt.

**Exit Criterion**: Audit scorecard complete for all modules. Review session held. Decision documented and signed off.

## 7. Phase 3 — Ownership Assignment and Deep Dive
This phase ensures specific engineers understand the code they will own.

**Steps**
1.  **Assign owners by module.** Primary and Secondary owners for each module.
2.  **Conduct the deep dive independently.** Owners spend uninterrupted time studying their module.
3.  **Write module documentation.** Owners write what it does, how it works, why it is structured that way.
4.  **Present to the team.** Walkthrough/Q&A session. Unanswerable questions are logged as gaps.
5.  **Address remediation items.** Fix issues identified in Phase 2.

**Exit Criterion**: Named owners for every module. Presentations completed. Remediation items resolved. Module documentation written and peer-reviewed.

## 8. Phase 4 — Acceptance Testing and Hardening
Proving it works under real-world conditions.

**Steps**
1.  **Establish test coverage and fill gaps.** Reach minimum threshold (e.g., 80%). Tests must be written or reviewed by human owners.
2.  **Run integration and end-to-end tests.** Test in a production-mirror environment.
3.  **Conduct performance and load testing.** Establish baselines.
4.  **Harden for production.** Logging, monitoring, error handling, externalised configuration.
5.  **Write operational runbooks.** How to deploy, monitor, diagnose, recover.

**Exit Criterion**: Coverage threshold met. Integration/Load tests pass. Hardening complete. Runbooks written.

## 9. Phase 5 — Sign-Off and Handover
The formal decision to ship.

**Steps**
1.  **Complete the sign-off checklist.** Factual check of all previous steps.
2.  **Hold a final sign-off review.** Lead, owners, and independent senior engineer review the state.
3.  **Plan the rollout.** Canary/Phased rollout strategy. Rollback criteria defined.
4.  **Deploy and monitor.** Execute rollout. Owners monitor actively.
5.  **Formally close the adoption.** Transfer full ownership.

**Exit Criterion**: Checklist complete. Adoption formally closed.

## 10. Adoption Sign-Off Checklist
(See original document for full checklist table)

## 11. Roles and Responsibilities
(See original document for roles table)

## 12. Addressing Organisational Scepticism
(See original document for scepticism Q&A)

## 13. After Adoption — Ongoing Ownership
*   Monthly health checks (first 3 months).
*   Encourage refactoring.
*   Standard incident review (LLM origin is context, not an excuse).
*   Knowledge sharing session (within 6 months).

## 14. Appendix — Suggested Timeline
*   **Total**: 8 to 13 weeks.

---
[Back to Governance](README.md) | [Back to Documentation Index](../README.md)
