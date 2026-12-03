"""Structured data passed between the steps of the flow."""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field


class Enquiry(BaseModel):
    """What the intake agent extracts from one customer message."""
    intent: Literal["booking", "faq", "complaint", "other"] = Field(
        description="booking = wants a date, price or availability; faq = general question only; "
                    "complaint = unhappy about something; other = anything else")
    customer_name: Optional[str] = Field(None, description="Name if the customer gave one")
    event_date: Optional[str] = Field(None, description="Event date as YYYY-MM-DD, or null if not given")
    guests: Optional[int] = Field(None, description="Number of guests, or null if not given")
    event_type: Optional[str] = Field(None, description="e.g. wedding, conference, birthday")
    space: Optional[Literal["main_hall", "garden_terrace", "board_room"]] = Field(
        None, description="Space the customer asked for, or null if they did not say")
    catering: Literal["none", "standard", "premium"] = Field(
        "standard", description="Catering package asked for. Use standard if not mentioned")
    questions: List[str] = Field(default_factory=list, description="Other questions asked, in short form")
    language: Literal["english", "swahili"] = Field("english", description="Language of the message")


class Quote(BaseModel):
    space: str
    space_label: str
    date: str
    day_type: str
    guests: int
    catering: str
    hire: int
    catering_total: int
    subtotal: int
    vat: int
    total: int
    deposit: int


class Facts(BaseModel):
    """Everything the reply is allowed to say, computed by code, not by the model."""
    available: Optional[bool] = None
    requested_date: Optional[str] = None
    requested_space: Optional[str] = None
    quote: Optional[Quote] = None
    alternatives: List[str] = Field(default_factory=list)
    faq_answers: List[str] = Field(default_factory=list)
    missing: List[str] = Field(default_factory=list)
    hold_reference: Optional[str] = None
    notes: List[str] = Field(default_factory=list)


class Review(BaseModel):
    """Output of the reviewer agent."""
    approved: bool = Field(description="True if the draft is correct, polite and uses only the facts")
    issues: List[str] = Field(default_factory=list, description="Problems found in the draft")
    final_reply: str = Field(description="The reply to send, corrected if needed")
    needs_human: bool = Field(description="True if a staff member should look before or after sending")


class VenueState(BaseModel):
    """State carried through the CrewAI Flow for one message."""
    message: str = ""
    today: str = ""
    enquiry: Optional[Enquiry] = None
    facts: Optional[Facts] = None
    route: str = ""
    reply: str = ""
    needs_human: bool = False
    check_issues: List[str] = Field(default_factory=list)   # failed code checks (fallback used)
    review_notes: List[str] = Field(default_factory=list)   # what the reviewer agent corrected
