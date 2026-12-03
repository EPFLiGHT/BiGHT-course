---
page_id: "Week_12"
page_title: "Week 12: Responsibility in Clinical AI"
nav_title: "Week 12 - Responsibility in Clinical AI"
sidebar_group: "Block III - Trustworthy Evidence"
order: 12
week: 12
lecture_date: "2026-12-02"
theme: "Responsibility in Clinical AI"
context_lecture: "First, Do No Harm - Then, Prove It"
slides_pdf: "slides/BiGHT-W12.pdf"
engineering_lecture: "Governing What You Cannot Fully Understand"
resource_1_label: "Google Slides"
resource_1_file: "https://docs.google.com/presentation/d/17bs4GqDnszTDfAZT8zacpt62saCQfCuZQD3Xci9viZw/edit?usp=sharing"
---

## Overview

**Block III: Trustworthy Evidence** (Weeks 7, 10-13)

**Central question:** Who is responsible when AI causes harm?

**Big idea:** **Design choices are value choices, and they are made long before anything goes wrong.** A model that assumes connectivity has already chosen its users. A dataset that requires a clinic visit has already excluded the sickest. An objective function that maximizes throughput has already decided whose time matters. Responsibility starts with the people who build the system.

**Block focus:** Design, evaluate, and deploy AI systems that are safe, effective, and ready for real-world use.

Link to the [study protocol](https://www.preprints.org/manuscript/202407.2455)

## Learning Objectives

After this lecture, you should be able to:

- Turn a clinical problem into a research question that matters to patients, clinicians, and policymakers.
- Explain why diagnostic studies are hard without a reference standard.
- Choose between individual and cluster randomization for an AI-supported intervention.
- Distinguish covariate, label, concept, and manifestation shift.
- Compare fairness definitions, explain why they cannot all hold at once, and name pre-, in-, and post-processing mitigations.
- Name the main AI regulatory approaches and impact-assessment frameworks relevant to global health.

## First, Do No Harm - Then, Prove It

Clinical research is a deeply interdisciplinary field, and it needs engineers who understand it. Start with the basics: who the **sponsor** and the **principal investigator** are, what **patient consent** covers, and when **secondary use of data** is allowed. The free [TRREE e-learning modules](https://elearning.trree.org/) are a good first step.

We designed a study together. **The problem:** in many African health centres, health workers see many children with cough, with limited time, limited training, and simple tools such as WHO's IMCI algorithm. Many of these children receive antibiotics they do not need. **A proposed solution:** add AI-supported point-of-care lung ultrasound (POCUS) to IMCI.

- **Step 1: which question do we want to answer?** A mother asks: *does my child need antibiotics?* Start there. What would a portable ultrasound actually change, and which answer would matter to a caregiver, a clinician, or a policymaker?
- **Step 2: which design fits?** To ask whether lung ultrasound is a good and safe test for bacterial pneumonia, we need something to compare it against. **There is no reference standard for "bacterial pneumonia."** When accuracy cannot be measured directly, we can instead test whether using the device improves decisions and outcomes.
- **Step 3: what do we randomize?** **Individual randomization** assigns each child to routine IMCI care or IMCI with lung ultrasound. **Cluster randomization** assigns health workers or health centres, so the device *and* the health worker using it are evaluated as a unit. This also avoids contamination: a clinician who has learned from the device does not unlearn it for control patients.

And even a good trial leaves questions open: will it work in other settings, at scale, and in routine care? That is where Week 13 begins.

## Governing What You Cannot Fully Understand

We continued the **uncertainty as architecture** pipeline from [Week 11](../week-11/): estimate, detect, decide, monitor, recover. Below are the parts that were new this week.

**Shift has a mechanism.** Writing the joint distribution as p(x, y) = p(y | x) p(x) = p(x | y) p(y) shows four ways it can change:

- **Covariate shift**, p(x): patients who were rare in training arrive more often.
- **Label (prevalence) shift**, p(y): disease rates differ, for example between Switzerland and Tanzania.
- **Concept shift**, p(y | x): the definition changes, for example a new diagnostic handbook.
- **Manifestation shift**, p(x | y): the same disease looks different, for example after a new imaging protocol.

Any of these breaks the i.i.d. assumption behind your validation: accuracy, calibration, and uncertainty estimates may no longer hold.

**Fairness is monitored, not assumed.** Bias can come from the data, the model, or the people who build and use it. Find subgroup disparities through audits, then mitigate them at one of three stages:

- **Pre-processing (fix the data):** rebalance or reweight. Simply deleting a sensitive attribute does not help, because proxies such as postcode or language still carry it.
- **In-processing (fix the training):** add a fairness penalty, L = L<sub>task</sub> + λ L<sub>fair</sub>. This requires retraining.
- **Post-processing (fix the outputs):** adjust decision thresholds per group. This works with any model, but similar people may receive different decisions.

**Choosing a fairness metric is an ethical decision.** Equal false-negative rates, predictive parity, demographic parity, and equal accuracy all sound reasonable. If disease rates differ between groups and the model is not perfect, **they cannot all hold at the same time.** Fairness can also trade off against accuracy or "level down" everyone's performance. Passing a fairness check on one dataset does not make a model fair in deployment ("d-hacking"). In practice: report performance per subgroup, involve communities and domain experts, document your data and model, state your values and reasons, and keep monitoring.

**Regulation will not do this for you.** Regulatory approaches differ: market-driven in the US, state-centric in China, rights-driven in the EU. All are evolving quickly and are hard to implement, which leaves **developers with a lot of influence**. Impact and risk assessments help, and they belong at **every stage** of development, starting with the first question: **should we use AI to solve this problem at all?** Where do communities and experts want help, and which tasks should not be automated?

## Key Terms

- **Sponsor / principal investigator:** the organization responsible for a study / the person who leads it at a site.
- **Reference standard:** the best available method for establishing whether a condition is present.
- **Cluster randomization:** randomizing groups (such as clinics) rather than individuals.
- **Covariate / label / concept / manifestation shift:** a change in p(x), p(y), p(y | x), or p(x | y).
- **Predictive parity:** a positive prediction is equally likely to be correct in every group.
- **Demographic parity:** each group receives positive predictions (such as referrals) at the same rate.
- **D-hacking:** searching across models or datasets until one passes a fairness test.
- **Impact assessment:** a structured review of an AI system's potential effects on people and rights.

## Project Reflection

- What question would the person your system serves actually ask, and does your project answer it?
- Is there a reference standard for your outcome? If not, what would you measure instead?
- Would you evaluate your system with individuals or with clusters (health workers, clinics)?
- Which type of shift is most likely between your data and your deployment setting?
- Which fairness criterion matters most for your users, and which one are you willing to give up?
- Who would be accountable if your system caused harm, and what documentation would they need?

## Further Reading

- [TRREE: Training and Resources in Research Ethics Evaluation](https://elearning.trree.org/). Free introductory courses on research ethics.
- Kawakami et al., [The Situate AI Guidebook: Co-Designing a Toolkit to Support Multi-Stakeholder, Early-stage Deliberations Around Public Sector AI Proposals](https://arxiv.org/abs/2402.18774), CHI, 2024. Questions to ask before deciding to build an AI system.
- Black et al., [The Legal Duty to Search for Less Discriminatory Algorithms](https://arxiv.org/abs/2406.06817), FAccT, 2024. Why responsible assessment belongs to the whole development cycle.
- Black, Gillis, and Hall, [D-hacking](https://facctconference.org/static/papers24/facct24-43.pdf), FAccT, 2024. How a model can pass a fairness test without being fair.
- Chouldechova, [Fair prediction with disparate impact: a study of bias in recidivism prediction instruments](https://doi.org/10.1089/big.2016.0047), *Big Data*, 2017. The impossibility result behind competing fairness definitions.
- Lekadir et al., [FUTURE-AI: international consensus guideline for trustworthy and deployable artificial intelligence in healthcare](https://doi.org/10.1136/bmj-2024-081554), *BMJ*, 2025.
- WHO, [Ethics and governance of artificial intelligence for health: Guidance on large multi-modal models](https://www.who.int/publications/i/item/9789240084759), 2024.
- ICRC, [Handbook on Data Protection in Humanitarian Action](https://doi.org/10.1017/9781009414630), 3rd edition, 2024. Includes a chapter on AI and machine learning in humanitarian work.
- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework). A widely used risk-management reference.
- For the uncertainty and distribution-shift papers, see [Week 11](../week-11/).
- Going further at EPFL: DH-415 *Ethics and Law of AI* and CS-290 *Responsible Software*.
