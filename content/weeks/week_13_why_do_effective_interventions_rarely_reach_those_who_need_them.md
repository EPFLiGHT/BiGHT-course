---
page_id: "Week_13"
page_title: "Week 13: Systems That Reach People"
nav_title: "Week 13 - Systems That Reach People"
sidebar_group: "Block III - Trustworthy Evidence"
order: 13
week: 13
lecture_date: "2026-12-09"
theme: "Systems That Reach People"
context_lecture: "Why Good Ideas Die at the Door"
slides_pdf: "slides/BiGHT-W13.pdf"
engineering_lecture: "Shipping to Scale: The MLOps of Global Health AI"
resource_1_label: "Google Slides"
resource_1_file: "https://docs.google.com/presentation/d/1ofqbi690dR3DEAOopEGIa11J2DUy4HEAlSTuNRlcJls/edit?usp=sharing"
---

## Overview

**Block III: Trustworthy Evidence** (Weeks 7, 10-13)

**Central question:** Why do effective interventions rarely reach those who need them?

**Big idea:** **A good model is not a good intervention.** Between an accurate model and a better patient outcome lie software that keeps working, clinicians who use it, decisions that change, and a health system that can pay for it after the research funding ends. Each link can break, and each one needs its own evidence.

**Block focus:** Design, evaluate, and deploy AI systems that are safe, effective, and ready for real-world use.

## Learning Objectives

After this lecture, you should be able to:

- List what must be in place before a trial enrols its first patient: protocol, approvals, database, data agreements, training, consent, and oversight.
- Distinguish effectiveness, process evaluation, and implementation research, and choose a hybrid trial type.
- Name the main implementation outcomes and explain why a negative trial may reflect implementation failure.
- Compute and interpret an ICER, and explain why a cost-effective intervention can still be unaffordable.
- Understand MLOps principles that are overlooked in research yet crucial when facing the real world, through the example of a multilingual speech pipeline.
- Attach evidence to every release and write a handover record that another team can use.

## Why Good Ideas Die at the Door

Last week we designed a trial of AI-supported lung ultrasound within IMCI. Getting from that protocol to the first patient takes a lot of unglamorous work:

- **Protocol and approvals:** endpoints, eligibility, procedures, and the statistical analysis plan; sponsorship, site responsibilities, ethics, and regulatory approvals.
- **Data:** a data dictionary and electronic case report forms (for example in REDCap) with validation, unique study IDs, audit trails, and tested exports. A **data transfer agreement** defines who may use which fields, for what, and for how long.
- **People:** training with simulated consultations, a documented site-readiness checklist, then supervision and refresher training as staff change.
- **Consent and oversight:** informed consent in accessible language, with assent where applicable. Adverse events are reviewed by an independent **data safety and monitoring board**, and a **trial steering committee** with independent members makes the major decisions.

**A good model is not a good intervention.** Think of a theory of change as a chain: accurate model → reliable software and hardware → clinician use → appropriate decision → patient behaviour → patient outcome. The model is only the first link. **Implementation strategies** such as training, supervision, workflow integration, and local champions strengthen the others. Decide early what must stay fixed (**fidelity**: the core function, such as decision support) and what may change (**adaptation**: language, interface, workflow, training).

These are three different scientific questions:

- **Effectiveness:** does AI-supported care improve outcomes compared with routine care?
- **Process evaluation:** how was it delivered, how did it produce its effects, and how did context shape them? The MRC framework looks at implementation, mechanisms of impact, and context.
- **Implementation research:** what determines uptake and sustainment, and which strategies improve them? Frameworks such as CFIR map barriers across the innovation, the outer and inner setting, individuals, and the process.

**Hybrid effectiveness-implementation trials** answer more than one of these questions at once. The type depends on how mature the intervention is: Type I tests effectiveness and explores uptake; Type II tests both; Type III tests an implementation strategy while monitoring clinical outcomes. Typical implementation outcomes are **acceptability, feasibility, adoption, and fidelity**. Collect them before, during, and after the trial, and triangulate quantitative and qualitative findings.

This matters most when a trial is negative. Was it an **intervention failure** (delivered well, but no benefit), an **implementation failure** (not delivered, adopted, or used as intended), or **inconclusive**?

Finally, the money. The **incremental cost-effectiveness ratio**, ICER = (cost<sub>intervention</sub> − cost<sub>control</sub>) / (effect<sub>intervention</sub> − effect<sub>control</sub>), asks whether the extra benefit justifies the extra cost: for example, $2,000 more to prevent 20 adverse outcomes is $100 per outcome prevented. **Budget impact** asks whether the health system can afford it at all: 100 clinics × $2,000 a year is $200,000 a year. **A cost-effective intervention can still be unaffordable.** And when the research ends, who owns the software, and who pays for hosting, devices, connectivity, training, and maintenance?

## Shipping to Scale: The MLOps of Global Health AI

**MLOps** covers the engineering practices teams use to deploy machine learning systems and keep them reliable as models, data, and conditions change. I told it as the story of a real request I received at LiGHT in May 2026: **in two weeks, build a proof of concept of a medical AI assistant that works with speech in Amharic**, a relatively low-resource language.

**Start as you did in Milestone 1.** Define the core use case, what is needed for a convincing POC, the riskiest assumptions you are making. And the hardest question came first: **how will we know it works, with no Amharic speaker in the lab?**

**Build one interaction end to end, one layer at a time.** Start with the core of the functionality: medical LLM call, add a browser UI (Streamlit), connect them through an orchestrator, then add layers around the model: **translation** in and out (the medical model works in English), **speech-to-text** for input, and **text-to-speech** for output. Our first, educated-guess defaults (whisper-1, NLLB-200 distilled 600M, Apertus-8B-MeditronFO) produced an Amharic transcript in the wrong script, a translation that repeated one nonsense word, and a medical model that politely pointed this out.

**Build a fast screening loop before choosing models.** Write a question in English, translate it into Amharic, play it through a phone speaker into a microphone, transcribe it, translate it back to English, and compare it with the original. It is cheap and quick, and it immediately showed the speech-to-text step was failing. Swapping in a Whisper model fine-tuned on Amharic fixed most of it.

**Attach evidence to "better."** When someone says "NLLB 3.3B is better than the 54B model," ask: better on which inputs, by which criterion, and is it enough to switch? On the same 24 questions, the smaller model lost the meaning of 9 instead of 17.

**Easy tests are not enough for real users.** A translated sentence read by a synthetic voice is a narrow test distribution. It exercises the speaker, room, and microphone and catches gross failures. It says nothing about spontaneous speech, real conditions, or whether clinical meaning survives. We also tried alternative architectures: a Whisper model that translates speech straight into English (it hallucinated confidently and failed), and a medical model fine-tuned to work in Amharic directly, which removes both translation steps but still needs its own evaluation.

**Make every release reproducible.** Track code and configuration in Git (YAML configs, prompts, routing, dependencies), log one run per evaluation in an experiment tracker such as W&B, and document the selected release in the README. Then you always know which configuration is live, how known configurations performed, and **what to roll back to**. For each new release: try it on examples, then expand or roll back.

**Plan for the team that inherits it.** Another team ran the system on a different stack, in a different environment: spontaneous speech in noisy rooms, sent over the internet to one GPU on a central server. Expect more transcription errors and slower answers. Measure before guessing: compare reviewed cases across **both** environments and releases, and time upload, processing, inference, and return separately. A **five-minute handover record** contains:

- The resolved configuration and exact model revisions.
- The hardware and launch command.
- One smoke test and the evaluation results.
- A known rollback target and instructions.
- A named owner.

## Key Terms

- **eCRF (electronic case report form):** the structured form that turns a protocol into data.
- **Data transfer agreement:** a contract setting the purposes, fields, recipients, access, and retention of shared data.
- **DSMB:** an independent board that reviews accumulating safety data and can recommend stopping a trial.
- **Theory of change:** the chain of steps by which an intervention is expected to produce its outcome.
- **Fidelity / adaptation:** delivering the core function as intended / changing what may be adapted to the setting.
- **Hybrid effectiveness-implementation trial:** a trial that studies clinical effectiveness and implementation together.
- **ICER:** extra cost per extra unit of effect, compared with routine care.
- **MLOps:** practices for deploying ML systems and keeping them reliable as models, data, and conditions change.
- **Rollback target:** a known-good release you can return to.

## Project Reflection

- Draw your project's theory of change. Which link is weakest, and what evidence do you have for each one?
- What is the core function of your system, and what could a new site adapt?
- If your system were deployed and outcomes did not improve, how would you tell intervention failure from implementation failure?
- What is the cheapest test that would catch your system's grossest failure, and what would it *not* tell you?
- Could you roll back to the configuration behind your reported results?
- Could another team run your system next semester from your handover record alone? Who owns it after the course?

## Further Reading

- Skivington et al., [A new framework for developing and evaluating complex interventions: update of Medical Research Council guidance](https://doi.org/10.1136/bmj.n2061), *BMJ*, 2021. How to evaluate interventions whose effect depends on context.
- Damschroder et al., [The updated Consolidated Framework for Implementation Research based on user feedback](https://doi.org/10.1186/s13012-022-01245-0), *Implementation Science*, 2022. A checklist of what makes implementation succeed or fail.
- Curran et al., [Effectiveness-implementation hybrid designs](https://doi.org/10.1097/MLR.0b013e3182408812), *Medical Care*, 2012. The original Type I, II, and III hybrid designs.
- Proctor et al., [Outcomes for Implementation Research: Conceptual Distinctions, Measurement Challenges, and Research Agenda](https://doi.org/10.1007/s10488-010-0319-7), *Administration and Policy in Mental Health*, 2011. Defines acceptability, adoption, fidelity, and the other implementation outcomes.
- [REDCap](https://projectredcap.org/). The electronic data capture platform used by many clinical studies.
- Sculley et al., [Hidden Technical Debt in Machine Learning Systems](https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning-systems), NeurIPS, 2015. Why the model is the smallest part of a production ML system.
- Mitchell et al., [Model Cards for Model Reporting](https://doi.org/10.1145/3287560.3287596), FAT\*, 2019. A template for documenting what a model is for and how it was evaluated.
