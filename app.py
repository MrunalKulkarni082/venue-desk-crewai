"""Web demo: chat with the venue assistant as a customer and see what happened behind the scenes.

  .venv/bin/python app.py          # opens on http://localhost:7860
"""
import datetime as dt
import os

import gradio as gr

from venue_desk import venue_tools as vt
from venue_desk.crew import get_llm
from venue_desk.flow import handle

get_llm()   # sets VENUE_LLM_LABEL

EXAMPLES = [
    "Hi, I'm Neema. Is the garden free on 20 February for a wedding with 180 guests? Is there parking?",
    "Hello, we want the main hall on 26 December for 300 people, premium food please.",
    "Can I book the meeting room on Tuesday 15 December 2026 for 12 people? No catering.",
    "Do you allow outside decorators, and until what time can music play?",
    "Habari, naomba bustani tarehe 23 Januari 2027 kwa harusi, wageni 200.",
    "I am very unhappy. Our event last Saturday had no working aircon and nobody helped us.",
]


def behind_the_scenes(st) -> str:
    e, f = st.enquiry, st.facts
    lines = [f"**Route:** {st.route}  |  **Staff flagged:** {'yes' if st.needs_human else 'no'}", ""]
    if e:
        got = {k: v for k, v in e.model_dump().items() if v not in (None, [], "")}
        lines += ["**Intake agent understood**", "", *[f"- {k}: {v}" for k, v in got.items()], ""]
    if f:
        if f.quote:
            q = f.quote
            lines += ["**Price worked out by code (not the model)**", "",
                      f"- {q.space_label}, {q.date} ({q.day_type}), {q.guests} guests, {q.catering} catering",
                      f"- hire {vt.money(q.hire)} + catering {vt.money(q.catering_total)} + VAT {vt.money(q.vat)}",
                      f"- **total {vt.money(q.total)}**, deposit {vt.money(q.deposit)}", ""]
        if f.available is not None:
            lines.append(f"- available: {'yes, hold ' + str(f.hold_reference) if f.available else 'no'}")
        lines += [f"- alternative: {a}" for a in f.alternatives]
        lines += [f"- asked for: {m}" for m in f.missing]
        lines += [f"- note: {n}" for n in f.notes]
    if st.review_notes:
        lines += ["", "**Reviewer agent**", "", *[f"- {n}" for n in st.review_notes]]
    if st.check_issues:
        lines += ["", "**Code checks failed, safe template sent instead**", "", *[f"- {n}" for n in st.check_issues]]
    elif st.route != "handoff":
        lines += ["", "**Code checks:** passed (every amount and time in the reply comes from the facts)"]
    return "\n".join(lines)


def respond(message, history):
    message = (message or "").strip()[:800]
    if not message:
        return history, "", ""
    vt.HOLDS.unlink(missing_ok=True)   # demo: every message sees the same starting calendar
    st = handle(message, today=dt.date.today().isoformat())
    history = (history or []) + [{"role": "user", "content": message},
                                 {"role": "assistant", "content": st.reply}]
    return history, "", behind_the_scenes(st)


with gr.Blocks(title="Venue Desk") as demo:
    gr.Markdown(
        "## Venue Desk: CrewAI assistant for an events venue\n"
        "Write as a customer of a (fictional) venue in Dar es Salaam, in English or Swahili. "
        "Three agents read your message, write the reply and review it. Prices, availability and holds "
        "are worked out by code, and every reply is checked before it is sent. "
        f"Model: open source `{os.environ['VENUE_LLM_LABEL']}`. A reply takes about 5 to 15 seconds.")
    with gr.Row():
        with gr.Column(scale=3):
            chat = gr.Chatbot(height=460, label="WhatsApp conversation")
            box = gr.Textbox(placeholder="Type a customer message and press Enter", label="Message")
            gr.Examples(EXAMPLES, inputs=box)
        with gr.Column(scale=2):
            panel = gr.Markdown("Behind the scenes will appear here after the first message.")
    box.submit(respond, [box, chat], [chat, box, panel], api_name="chat")
    with gr.Accordion("Venue calendar and rates (demo data)", open=False):
        gr.Markdown(
            "Booked: " + ", ".join(f"{r['date']} {r['space']}" for r in
                                   __import__('csv').DictReader(vt.BOOKINGS.open())) +
            "\n\nSpaces: " + "; ".join(f"{s['label']} seats {s['capacity_banquet']}, hire "
                                     f"{vt.money(s['hire_weekday'])} weekday / {vt.money(s['hire_weekend'])} weekend"
                                     for s in vt.VENUE['spaces'].values()) +
            "\n\nCatering per head: standard TZS 35,000, premium TZS 55,000. VAT 18%. Deposit 30%.")

if __name__ == "__main__":
    demo.queue(default_concurrency_limit=1, max_size=10).launch(
        server_name=os.getenv("HOST", "127.0.0.1"), server_port=int(os.getenv("PORT", "7860")),
        share=os.getenv("SHARE") == "1")
