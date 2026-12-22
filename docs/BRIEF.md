# AURELIA: The Autonomous Business Intelligence Engine

This file has two parts. Part 1 is the original brief. Part 2 is what the interview on 2026-12-23 added.
**Where the two disagree, Part 2 wins.**

---

# Part 1: Original brief

## The job
Business intelligence, AI and data analytics. AURELIA is an intelligent business analysis platform that connects to a company's internal business data and acts as an analytical intelligence system.

Imagine connecting a restaurant's sales records, expenses, inventory, customer information and employee schedules. AURELIA would analyze everything together and identify opportunities, inefficiencies and potential problems. For example, it might discover:
- A product with high sales but very little actual profit.
- Certain days with consistently higher operating expenses.
- Customer purchases declining despite stable customer traffic.
- Employee scheduling that causes unnecessary labor costs.
- A gradual decline in profitability.

It would then explain its findings in understandable language and recommend possible corrective actions.

## Why and who it is for
Many small and medium-sized businesses collect enormous amounts of information but lack the resources or expertise to interpret it. Their spreadsheets, accounting software, sales platforms and customer databases rarely give one complete picture of performance.

AURELIA aims to make advanced business intelligence accessible to businesses that cannot afford dedicated data analytics teams. It is also my portfolio project as a future MIS major.

## How to work with me
- I am a complete beginner in Python. Explain in plain, short language and define each new term once.
- After each step, tell me how to run it, what I should see, and give me 3 interview questions with answers about it (saved in `docs/LEARNING.md`).
- Use the simplest approach that works.

## The data
- There is no real data yet. In step 2, create realistic fake data for a Dubai café (AED, 5% VAT), with a few problems deliberately hidden in it and listed in a separate answer file that the app never reads.
- Label it as fake in the app and README. A real business's files should be able to replace it later.

## The rules
A convincing but incorrect recommendation could cause financial losses, so:
1. Recommendations must be supported by actual data, not AI-generated assumptions.
2. The system must distinguish between correlation and causation.
3. Financial calculations must use reliable numerical logic, not an LLM guessing figures.
4. Missing or incomplete datasets must be identified before generating conclusions.
5. Business owners must approve consequential actions. AI does not change business operations on its own.

## What done looks like
A working web application where a business uploads or connects its datasets and receives an automated performance analysis. It explores interactive visualizations and gets prioritized recommendations, each with its evidence.

The standout feature is an AI business analyst that answers questions about the company's actual performance.

The app finds the hidden problems in the fake data, and you tell me honestly which ones it missed.

## Build order and when to switch
Before each step, remind me to set the model and effort shown, and wait for me. Finish and test the step before moving on.

| Step | What to build | Model | Effort | Move on when |
|---|---|---|---|---|
| 1 | Plan: data layout, features, build order | Opus 5.6 | High | I understand and agree with the plan |
| 2 | Fake data, then sales and item-cost upload with missing-data checks | Sonnet 5.6 | Medium | Sample files load and gaps are flagged |
| 3 | Profit and cost calculations (sales and item costs) | Opus 5.6 | High | Results match my own hand calculation on a tiny example you give me |
| 4 | Dashboard and charts | Sonnet 5.6 | Medium | Charts show the same figures as step 3 |
| 5 | Findings and ranked recommendations with evidence | Opus 5.6 | High | Every recommendation points to its data |
| 6 | Add expenses, inventory, customers and staff schedules, and extend the calculations, charts and findings to them | Sonnet 5.6 | High | Each new file loads and its figures check out |
| 7 | AI analyst: how it gets facts and avoids guessing | Opus 5.6 | High | It refuses when the data is missing |
| 8 | AI analyst: chat screen | Sonnet 5.6 | Medium | Questions and answers work in the app |
| 9 | Final review of numbers and rules | Opus 5.6 | High | All five rules pass and the hidden-problem results are reported |
| 10 | Styling and publishing | Sonnet 5.6 | Medium | The live site works, with fake data only |

At any step, if Sonnet fails to fix the same bug twice, tell me to switch to Opus 5.6 on high. Switch back once it is fixed.

The AI analyst inside the finished app is a separate choice. Start it on Sonnet 5.6, with all figures calculated by code. It uses a paid API, so set a low spending limit and tell me the expected cost before turning it on. The rest of the app must work without it.

## Saving usage
- Save this brief as `docs/BRIEF.md`. At the end of each step, write what is done and what is next in `docs/PROGRESS.md`.
- I will start a fresh session for each step. Read those two files and continue.

---

# Part 2: Added by the interview (approved 2026-12-23)

## Who it is for
A public GitHub project shown to universities and internships, and something to pitch to a real business owner. No fixed deadline: follow all 10 steps in order.

## Decisions
| Topic | Decision |
|---|---|
| Public site | Shows the fake café only, with uploads switched off |
| Real owner's files | Used only in the copy of the app running on my laptop |
| AI analyst | Live on my laptop. The public site shows saved answers, labelled as recorded |
| Approve button | Records approved or rejected, the date and a note. It changes nothing else |

## Decisions that are mine
Stop and ask me, with a recommendation, about:
- how it looks
- business rules (for example, what counts as a low margin)
- the fake café (name, menu, prices, hours), without revealing the hidden problems
- technical tools

## Guardrails
The five rules, no logins, no stored customer accounts, and the simplest approach that works.

## Done also means
1. The hidden problems are found, and misses are reported honestly.
2. I can demo it in 5 minutes and explain any part.
3. Someone new to it understands the top finding without help.
4. It copes with a second, messier fake business it was not built around.

## Blind spots to respect
- **No peeking.** The sessions that build the findings (steps 5 and 6) must not open the answer file or the code that hides the problems. The data also contains harmless patterns that only look like problems, to catch false alarms.
- **Privacy.** With the AI analyst on, the question and the calculated figures it needs are sent to Anthropic. A real owner must agree first. With it off, nothing leaves the laptop.
- **Early profit is not final profit.** Until step 6 adds rent, wages and other expenses, the app only knows sales minus item costs, and must say so on screen.
- **Fake data proves the method, not the savings.** Never claim AURELIA has saved a business money.
