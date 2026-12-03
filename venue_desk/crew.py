"""Agents and tasks. Three agents, each with one job:
intake (read the message), writer (draft the WhatsApp reply), reviewer (check it)."""
import os
import re

from crewai import Agent, Task, Crew, Process, LLM

from .models import Enquiry, Review, Facts
from .venue_tools import VENUE, money


def get_llm() -> LLM:
    model = os.getenv("VENUE_LLM", "ollama/qwen2.5:7b")
    kw = {"temperature": 0}
    if model.startswith("ollama/"):
        kw["base_url"] = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        kw["context_window_size"] = 32768   # Qwen 2.5 window, so CrewAI does not assume 8k
    return LLM(model=model, **kw)


V = VENUE["venue"]


def vt_hold_hours() -> int:
    return V["hold_hours"]


# ---------------------------------------------------------------- intake
def intake_crew(llm: LLM) -> Crew:
    agent = Agent(
        role="Enquiry intake officer",
        goal="Turn a customer's WhatsApp message into clean structured booking details",
        backstory=f"You handle incoming messages for {V['name']} in {V['city']}. Customers write in "
                  "English or Swahili, often briefly. You never guess details they did not give.",
        llm=llm, allow_delegation=False, verbose=False, max_iter=3)
    task = Task(
        description=(
            "Today is {today}. Read this customer message and extract the details.\n"
            "Message: \"\"\"{message}\"\"\"\n\n"
            "Rules: convert dates to YYYY-MM-DD (a date with no year is the next such date after today; "
            "'next Saturday' etc. is counted from today). Spaces: main_hall, garden_terrace, board_room "
            "(garden, bustani or outdoor = garden_terrace, hall or ukumbi = main_hall, meeting room = board_room). "
            "Leave fields null when the customer did not say them. Swahili words such as harusi (wedding), "
            "wageni or watu (guests), tarehe (date) mean the message is in Swahili."),
        expected_output="The enquiry as structured fields",
        output_pydantic=Enquiry, agent=agent)
    return Crew(agents=[agent], tasks=[task], process=Process.sequential, verbose=False)


# ---------------------------------------------------------------- facts as text for the writer
def facts_text(f: Facts) -> str:
    lines = []
    if f.quote:
        q = f.quote
        lines += [f"Space: {q.space_label}", f"Date: {q.date} ({q.day_type} rate)", f"Guests: {q.guests}",
                  f"Venue hire: {money(q.hire)}",
                  f"Catering ({q.catering}): {money(q.catering_total)}",
                  f"VAT 18%: {money(q.vat)}", f"TOTAL: {money(q.total)}",
                  f"Deposit to confirm (30%): {money(q.deposit)}"]
    if f.available is True:
        lines.append(f"The date is AVAILABLE. A provisional hold {f.hold_reference} is placed for "
                     f"{V['hold_hours']} hours.")
    if f.available is False:
        lines.append(f"The requested date {f.requested_date} is NOT available for {f.requested_space}.")
    if f.alternatives:
        lines.append("Alternatives you may offer: " + "; ".join(f.alternatives))
    lines += [f"Policy: {a}" for a in f.faq_answers]
    if f.missing:
        lines.append("Ask the customer for: " + ", ".join(f.missing))
    lines += [f"Note: {n}" for n in f.notes]
    return "\n".join(lines) or "No booking facts. Answer politely and offer help."


def allowed_amounts(f: Facts) -> set:
    a = set()
    if f.quote:
        q = f.quote
        a |= {q.hire, q.catering_total, q.subtotal, q.vat, q.total, q.deposit}
    for alt in f.alternatives:
        a |= {int(x.replace(",", "")) for x in re.findall(r"TZS ([\d,]+)", alt)}
    return a


def amounts_in(text: str) -> set:
    """Every money figure written in the reply (TZS 1,234,567 or 1,234,567 TZS or Tsh)."""
    pats = [r"(?:TZS|Tsh|TSh|Sh)\.?\s*([\d][\d,\.]{3,})", r"([\d][\d,]{3,})\s*(?:TZS|Tsh|TSh|/=)"]
    out = set()
    for p in pats:
        for m in re.findall(p, text):
            out.add(int(re.sub(r"[,\.]", "", m)))
    return out


def check_reply(text: str, f: Facts) -> list:
    """Code checks every reply must pass before it can be sent."""
    issues = []
    bad = amounts_in(text) - allowed_amounts(f)
    if bad:
        issues.append(f"Reply contains amounts not in the facts: {sorted(bad)}")
    if f.quote and f.available and f"{f.quote.total:,}" not in text:
        issues.append("Reply does not state the total price")
    known = facts_text(f)
    bad_times = set(re.findall(r"\b\d{1,2}:\d{2}\b", text)) - set(re.findall(r"\b\d{1,2}:\d{2}\b", known))
    if bad_times:
        issues.append(f"Reply contains times not in the facts: {sorted(bad_times)}")
    if f.hold_reference and f.hold_reference in text and not re.search(rf"\b{vt_hold_hours()}\s*(hours|hrs|saa)", text, re.I):
        issues.append("Reply mentions the hold but not the correct hold period")
    if re.search(r"\[[^\]]*\]", text):
        issues.append("Reply contains a placeholder in square brackets")
    if len(text) > 1200:
        issues.append("Reply too long for WhatsApp (over 1200 characters)")
    return issues


# ---------------------------------------------------------------- writer and reviewer
def reply_crew(llm: LLM, facts: Facts) -> Crew:
    def guardrail(output):
        issues = check_reply(output.raw, facts)
        return (False, " ".join(issues) + " Use only the figures in FACTS, copied exactly.") if issues \
            else (True, output.raw)

    writer = Agent(
        role="Guest relations writer",
        goal="Write short, warm, accurate WhatsApp replies that move the customer toward a booking",
        backstory=f"You write for {V['name']}. You only state facts you were given. You never promise "
                  "anything that is not in the facts, and you never make up prices or dates.",
        llm=llm, allow_delegation=False, verbose=False, max_iter=3)
    reviewer = Agent(
        role="Booking quality reviewer",
        goal="Make sure no wrong price, date or promise reaches a customer",
        backstory="You are the senior events manager. You compare each draft line by line against the "
                  "facts and fix anything wrong. You flag anything unusual for a human.",
        llm=llm, allow_delegation=False, verbose=False, max_iter=3)

    write = Task(
        description=(
            "Customer message: \"\"\"{message}\"\"\"\n"
            "Customer name: {name}. Reply language: {language}.\n\n"
            "FACTS (the only information you may use):\n{facts}\n\n"
            "Write the WhatsApp reply. Under 120 words. Greet by name if known. If there is a quote, list "
            "the hire, catering, VAT, total and deposit with the exact figures. If the date is not "
            "available, say so and offer the alternatives. Answer any policy questions. If details are "
            "missing, ask for them. Do not add rules or conditions that are not in the FACTS. End with one clear "
            f"next step and sign off as \"{V['name']} team\". Plain text, no markdown headers."),
        expected_output="The reply text only",
        agent=writer, guardrail=guardrail, guardrail_max_retries=2)
    review = Task(
        description=(
            "FACTS:\n{facts}\n\nCheck the draft reply against the FACTS. Every price, date and policy must "
            "match exactly. Do not change any time, price or date that already matches the FACTS. Remove any rule or promise that is not in the FACTS. Fix errors yourself in the reply. "
            "Set NEEDS_HUMAN to yes only if the customer is upset, asks for a discount or special deal, or "
            "asks something the FACTS cannot answer. Errors you fixed yourself do not need a human."),
        expected_output=("Exactly this layout:\nAPPROVED: yes or no\nNEEDS_HUMAN: yes or no\n"
                         "ISSUES: short list, or none\nREPLY:\n<the final reply text>"),
        agent=reviewer, context=[write])
    return Crew(agents=[writer, reviewer], tasks=[write, review], process=Process.sequential, verbose=False)


def parse_review(raw: str) -> Review:
    """Read the reviewer's plain text layout. Plain text is more reliable than JSON for small
    local models, because replies contain line breaks."""
    def flag(name):
        m = re.search(name + r"\s*:\s*(yes|no|true|false)", raw, re.I)
        return bool(m) and m.group(1).lower() in ("yes", "true")
    m = re.search(r"ISSUES\s*:\s*(.*?)\n\s*REPLY\s*:", raw, re.S | re.I)
    issues = [] if not m or m.group(1).strip().lower() in ("none", "-", "") else [m.group(1).strip()]
    r = re.search(r"REPLY\s*:\s*(.*)", raw, re.S | re.I)
    return Review(approved=flag("APPROVED"), needs_human=flag("NEEDS_HUMAN"), issues=issues,
                  final_reply=(r.group(1) if r else raw).strip())
