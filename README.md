# Venue Desk: a CrewAI assistant for events venue enquiries

A small multi-agent system that answers WhatsApp style enquiries for an events venue. It reads the
customer's message, checks the calendar, prices the booking, places a provisional hold, answers
policy questions and writes the reply. Complaints and unusual requests go to a person.

The venue in `data/` is fictional demo data (Msasani Bay Events Hall, Dar es Salaam, prices in TZS).

## Design idea: the model writes, the code decides

Small language models are good at reading messy messages and writing friendly replies. They are
not safe to trust with prices, dates or availability. So the work is split:

| Step | Done by | Output |
|---|---|---|
| Read the message (English or Swahili) | **Intake agent** | structured `Enquiry` (date, guests, space, catering, intent, language) |
| Route: booking, FAQ, or staff | Python router in a CrewAI **Flow** | one of three paths |
| Availability, capacity, price, VAT, deposit, hold | **Plain Python** (`venue_tools.py`) | `Facts`, the only things the reply may say |
| Draft the reply | **Writer agent** with a code **guardrail** (retries if it invents a figure) | WhatsApp text |
| Check the draft against the facts | **Reviewer agent** | corrected reply and a "needs staff" flag |
| Final code checks | Python | every TZS amount and clock time must come from the facts. If a check fails, a safe template reply is sent and staff are flagged |

Every run is logged to `outputs/conversations.jsonl` as an audit trail, and holds are written to
`outputs/holds.csv` so the same date cannot be double booked.

```
message ─▶ Intake agent ─▶ router ─┬─ booking ─▶ calendar + price (code) ─┐
                                   ├─ faq ─────▶ policy lookup (code) ────┼─▶ Writer ─▶ Reviewer ─▶ code checks ─▶ reply
                                   └─ complaint / unclear ─▶ staff handoff message + flag
```

## Files

```
venue_desk/models.py       data passed between steps (Enquiry, Quote, Facts, Review, flow state)
venue_desk/venue_tools.py  business rules: capacity, calendar, pricing, FAQ, holds (+ CrewAI tools)
venue_desk/crew.py         the three agents, their tasks, the guardrail and the reply checks
venue_desk/flow.py         the CrewAI Flow that connects everything
venue_desk/staff.py        staff assistant: an agent that calls the venue tools itself
data/venue.yaml            spaces, rates, VAT, deposit, policies   (edit this for a real venue)
data/bookings.csv          the calendar
data/test_enquiries.json   8 test messages with the expected result
app.py                     web chat demo with a "behind the scenes" panel
run.py                     try one message, or chat as a customer
evaluate.py                run all tests and write outputs/eval_report.md
```

## Run it

Needs Python 3.10+ and [Ollama](https://ollama.com) with a model pulled (free, runs locally):

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
ollama pull qwen2.5:7b

.venv/bin/python run.py "Hi, I'm Neema. Is the garden free on 20 February for a wedding with 180 guests?"
.venv/bin/python run.py            # chat mode
.venv/bin/python app.py            # web chat demo on http://localhost:7860
.venv/bin/python evaluate.py       # full test set
.venv/bin/python run.py --staff "Is the main hall free on 9 Jan 2027? Price for 250 guests, premium?"
```

To use a free hosted open source model instead, put a free [Groq](https://console.groq.com) key in `.env`
as `GROQ_API_KEY=...` (default model `openai/gpt-oss-120b`). Hugging Face (`HF_TOKEN`) and OpenRouter
(`OPENROUTER_API_KEY`) work the same way; see `PROVIDERS` in `venue_desk/crew.py`.

## Test results

Each test checks the route, availability, the space chosen, the exact total in the reply, the staff
flag, the language, and that no money figure in the reply was invented. See `outputs/eval_report_*.md`
for every reply in full.

Local models on an RTX 3090 (2 December 2026) and an open-weight model on Groq's free API (3 December 2026).
The Swahili staff-review rule applies only to local models, so the Groq run has one check fewer.

| Model | Checks passed | Cases passed | Time per message |
|---|---|---|---|
| Qwen 2.5 7B (Ollama) | 32 / 33 | 7 / 8 | 2 to 12 s |
| Qwen 2.5 14B (Ollama) | 32 / 33 | 7 / 8 | 2 to 18 s |
| **gpt-oss-120b (open weights) on Groq free tier** | **32 / 32** | **8 / 8** | 12 to 24 s (free tier token limit) |

The one failure differs by model, and both are on the safe side:

* **7B, policy question:** the answer was right, but the reviewer agent flagged staff when it did not need to.
* **14B, date already taken:** the writer kept making up a price breakdown for the alternative dates.
  The guardrail rejected it three times, so the system sent the safe template reply (correct
  figures only) and flagged staff. This is the safety net working as designed.

## What I learned / known limits

* With the code checks in place, no invented price has reached a customer in any test run. Text
  quality is a separate matter: a 7B model sometimes adds small rules that are not in the venue
  policy, and its Swahili is weak. Swahili replies are therefore held for staff review by default
  (`SWAHILI_AUTO_SEND=yes` turns this off once a stronger model is used).
* Swahili from both 7B and 14B is grammatically weak, so local models hold Swahili replies for staff review.
  gpt-oss-120b writes natural Swahili, so with it replies go out directly.
* The reviewer agent sometimes flags staff when it does not need to. That is a safe failure, but it
  costs staff time, so it is a thing to measure on real messages.

## Next steps for a real venue

1. Connect WhatsApp (WhatsApp Business Cloud API webhook, or n8n in front of `handle()`).
2. Read the calendar from the venue's real system (Google Calendar or their booking sheet).
3. Add a staff inbox: flagged conversations, approve or edit, then send.
4. Keep growing `test_enquiries.json` from real anonymised messages and run `evaluate.py` before every change.
