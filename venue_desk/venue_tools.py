"""Venue business rules. Prices, capacity and availability are decided here,
in plain Python, so the language model can never invent a number."""
import csv
import datetime as dt
import re
import uuid
from pathlib import Path

import yaml
from crewai.tools import tool

ROOT = Path(__file__).resolve().parent.parent
VENUE = yaml.safe_load((ROOT / "data" / "venue.yaml").read_text())
BOOKINGS = ROOT / "data" / "bookings.csv"
HOLDS = ROOT / "outputs" / "holds.csv"


def money(x: int) -> str:
    return f"{VENUE['venue']['currency']} {x:,}"


def _taken(date: str) -> set:
    rows = list(csv.DictReader(BOOKINGS.open()))
    if HOLDS.exists():
        rows += list(csv.DictReader(HOLDS.open()))
    return {r["space"] for r in rows if r["date"] == date}


def fitting_spaces(guests: int) -> list:
    """Spaces that seat this many guests, smallest first."""
    s = [(v["capacity_banquet"], k) for k, v in VENUE["spaces"].items() if v["capacity_banquet"] >= guests]
    return [k for _, k in sorted(s)]


def is_free(date: str, space: str) -> bool:
    return space not in _taken(date)


def next_free_dates(date: str, space: str, n: int = 3) -> list:
    """Next free dates for the same space and weekday pattern (same weekday first)."""
    d0 = dt.date.fromisoformat(date)
    out = []
    for k in range(1, 9):  # same weekday, up to 8 weeks out
        d = (d0 + dt.timedelta(weeks=k)).isoformat()
        if is_free(d, space):
            out.append(d)
        if len(out) == n:
            break
    return out


def quote(date: str, space: str, guests: int, catering: str = "standard") -> dict:
    s = VENUE["spaces"][space]
    d = dt.date.fromisoformat(date)
    weekend = d.weekday() >= 4  # Friday, Saturday, Sunday
    hire = s["hire_weekend"] if weekend else s["hire_weekday"]
    cat = VENUE["catering_per_head"][catering] * guests
    sub = hire + cat
    vat = round(sub * VENUE["venue"]["vat_rate"])
    total = sub + vat
    return dict(space=space, space_label=s["label"], date=date,
                day_type="weekend" if weekend else "weekday", guests=guests, catering=catering,
                hire=hire, catering_total=cat, subtotal=sub, vat=vat, total=total,
                deposit=round(total * VENUE["venue"]["deposit_rate"]))


def faq_lookup(text: str) -> list:
    words = set(re.findall(r"[a-z\-]+", text.lower()))
    return [f["answer"] for f in VENUE["faq"] if words & set(f["keys"])]


def place_hold(date: str, space: str, client: str) -> str:
    """Write a provisional hold so the date is not double booked while staff confirm."""
    ref = "H-" + uuid.uuid4().hex[:6].upper()
    new = not HOLDS.exists()
    HOLDS.parent.mkdir(exist_ok=True)
    with HOLDS.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "space", "status", "client", "reference", "created"])
        w.writerow([date, space, "provisional", client, ref, dt.datetime.now().isoformat(timespec="seconds")])
    return ref


# The same rules exposed as CrewAI tools, so an agent can look things up on its own
# (used by the staff assistant, venue_desk/staff.py, via run.py --staff).
@tool("Check availability")
def check_availability_tool(date: str, space: str) -> str:
    """Check if a space (main_hall, garden_terrace, board_room) is free on a date (YYYY-MM-DD)."""
    if is_free(date, space):
        return f"{space} is free on {date}."
    return f"{space} is taken on {date}. Next free dates: {', '.join(next_free_dates(date, space))}"


@tool("Price quote")
def quote_tool(date: str, space: str, guests: int, catering: str = "standard") -> str:
    """Price a booking. catering is none, standard or premium. Returns hire, catering, VAT, total and deposit."""
    q = quote(date, space, guests, catering)
    return ", ".join(f"{k}: {money(v) if isinstance(v, int) and v > 1000 else v}" for k, v in q.items())


@tool("Venue FAQ")
def faq_tool(question: str) -> str:
    """Look up venue policies: parking, hours, music, decor, alcohol, payment, cancellation, location, power."""
    return " ".join(faq_lookup(question)) or "No policy found. Ask a staff member."
