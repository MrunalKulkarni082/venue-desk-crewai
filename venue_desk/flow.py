"""The CrewAI Flow that handles one customer message from start to finish.

message -> intake crew -> router -> booking facts / FAQ facts / human handoff
        -> writer + reviewer crew -> code checks -> reply (or safe fallback)
"""
import datetime as dt
import json
import os

from crewai.flow.flow import Flow, start, listen, router, or_

from . import venue_tools as vt
from .crew import get_llm, intake_crew, reply_crew, facts_text, check_reply, parse_review
from .models import VenueState, Enquiry, Facts, Quote, Review

HANDOFF = {
    "english": "Thank you for your message. I have passed it to our events manager, who will reply to you "
               "personally today. You can also reach the team on WhatsApp at {staff}.",
    "swahili": "Asante kwa ujumbe wako. Nimeupeleka kwa meneja wetu wa matukio, atakujibu binafsi leo. "
               "Unaweza pia kuwasiliana na timu kupitia WhatsApp {staff}.",
}


class VenueDeskFlow(Flow[VenueState]):

    # 1. read the message
    @start()
    def intake(self):
        if not self.state.today:
            self.state.today = dt.date.today().isoformat()
        out = intake_crew(get_llm()).kickoff(inputs={"message": self.state.message, "today": self.state.today})
        e = out.pydantic or Enquiry(intent="other")
        # Small models sometimes put a date with no year in the past. If the customer did not
        # write a year, move the date to its next occurrence.
        if e.event_date:
            try:
                d = dt.date.fromisoformat(e.event_date)
                if d.isoformat() <= self.state.today and str(d.year) not in self.state.message:
                    e.event_date = d.replace(year=d.year + 1).isoformat()
            except ValueError:
                e.event_date = None
        self.state.enquiry = e

    # 2. decide the path
    @router(intake)
    def route(self):
        e = self.state.enquiry
        if e.intent == "complaint":
            self.state.route = "handoff"
        elif e.intent == "booking" or e.event_date or e.guests or \
                (e.event_type and not vt.faq_lookup(self.state.message)):
            # someone planning an event who asks something the policy list cannot answer
            # (usually price) is a booking enquiry: the booking path asks for the missing details
            self.state.route = "booking"
        elif e.intent == "faq" and vt.faq_lookup(self.state.message + " " + " ".join(e.questions)):
            self.state.route = "faq"
        else:
            self.state.route = "handoff"
        return self.state.route

    # 3a. booking: all numbers come from code
    @listen("booking")
    def prepare_booking(self):
        e, f = self.state.enquiry, Facts()
        f.faq_answers = vt.faq_lookup(self.state.message)
        if not e.event_date:
            f.missing.append("the event date")
        if not e.guests:
            f.missing.append("the number of guests")
        if f.missing:
            self.state.facts = f
            return
        if e.event_date <= self.state.today:
            f.notes.append("The date given is in the past. Ask the customer to confirm the date.")
            self.state.facts = f
            return
        fits = vt.fitting_spaces(e.guests)
        if not fits:
            f.notes.append(f"{e.guests} guests is above our largest space (400 seated). A manager will "
                           "call to discuss options.")
            self.state.needs_human = True
            self.state.facts = f
            return
        wanted = e.space if e.space in fits else None
        if e.space and not wanted:
            f.notes.append(f"{vt.VENUE['spaces'][e.space]['label']} seats only "
                           f"{vt.VENUE['spaces'][e.space]['capacity_banquet']}, too small for {e.guests} guests.")
        order = [wanted] if wanted else fits
        free = [s for s in order if vt.is_free(e.event_date, s)]
        if free:
            s = free[0]
            f.available = True
            f.quote = Quote(**vt.quote(e.event_date, s, e.guests, e.catering))
            f.hold_reference = vt.place_hold(e.event_date, s, e.customer_name or "WhatsApp enquiry")
        else:
            s = order[0]
            f.available = False
            f.requested_date, f.requested_space = e.event_date, vt.VENUE["spaces"][s]["label"]
            for other in fits:
                if other != s and vt.is_free(e.event_date, other):
                    q = vt.quote(e.event_date, other, e.guests, e.catering)
                    f.alternatives.append(f"{q['space_label']} on the same date, total {vt.money(q['total'])}")
            for d in vt.next_free_dates(e.event_date, s, 2):
                q = vt.quote(d, s, e.guests, e.catering)
                f.alternatives.append(f"{q['space_label']} on {d}, total {vt.money(q['total'])}")
        self.state.facts = f

    # 3b. general question
    @listen("faq")
    def prepare_faq(self):
        e = self.state.enquiry
        self.state.facts = Facts(faq_answers=vt.faq_lookup(self.state.message + " " + " ".join(e.questions)))

    # 3c. complaint or anything unclear goes to a person
    @listen("handoff")
    def pass_to_staff(self):
        lang = self.state.enquiry.language if self.state.enquiry else "english"
        self.state.reply = HANDOFF[lang].format(staff=vt.VENUE["venue"]["whatsapp_staff"])
        self.state.needs_human = True
        self._log()

    # 4. write, review, check
    @listen(or_(prepare_booking, prepare_faq))
    def write_reply(self):
        e, f = self.state.enquiry, self.state.facts
        try:
            out = reply_crew(get_llm(), f).kickoff(inputs={
                "message": self.state.message, "name": e.customer_name or "unknown",
                "language": e.language, "facts": facts_text(f)})
            review = parse_review(out.raw)
            text = review.final_reply
            issues = check_reply(text, f)
        except Exception as err:   # e.g. the writer kept inventing figures and used up its retries
            review = Review(approved=False, needs_human=True, final_reply="", issues=[])
            text, issues = "", [f"Writer failed its checks: {str(err)[:200]}"]
        if issues:  # never send a figure the code did not produce
            self.state.check_issues = issues
            text = self._safe_reply(f)
            self.state.needs_human = True
        self.state.review_notes = review.issues
        self.state.needs_human |= review.needs_human
        local = os.environ.get("VENUE_LLM_LABEL", "").endswith("(local)")
        if e.language != "english" and local and os.getenv("SWAHILI_AUTO_SEND", "no") != "yes":
            # small local models write weak Swahili: a person reads it before it goes out
            self.state.needs_human = True
            self.state.review_notes.append("Swahili reply held for staff review")
        self.state.reply = text
        self._log()

    # ------------------------------------------------------------ helpers
    def _safe_reply(self, f: Facts) -> str:
        """Template reply used only if the agents' text fails the checks."""
        parts = ["Thank you for your enquiry."]
        if f.quote and f.available:
            q = f.quote
            parts.append(f"{q.space_label} is available on {q.date} for {q.guests} guests. "
                         f"Hire {vt.money(q.hire)}, catering {vt.money(q.catering_total)}, VAT {vt.money(q.vat)}, "
                         f"total {vt.money(q.total)}. A deposit of {vt.money(q.deposit)} confirms it. "
                         f"We are holding the date for you (ref {f.hold_reference}).")
        if f.available is False:
            parts.append("That date is taken. We can offer: " + "; ".join(f.alternatives) + ".")
        parts += f.faq_answers
        if f.missing:
            parts.append("Could you tell us " + " and ".join(f.missing) + "?")
        parts += f.notes
        return " ".join(parts)

    def _log(self):
        vt.ROOT.joinpath("outputs").mkdir(exist_ok=True)
        with vt.ROOT.joinpath("outputs", "conversations.jsonl").open("a") as fh:
            fh.write(json.dumps({"time": dt.datetime.now().isoformat(timespec="seconds"),
                                 **json.loads(self.state.model_dump_json())}) + "\n")


def handle(message: str, today: str = "") -> VenueState:
    flow = VenueDeskFlow()
    flow.kickoff(inputs={"message": message, "today": today})
    return flow.state
