"""Try the venue assistant.

  python run.py "Hi, can I book the garden for a wedding on 20 Feb, 180 guests?"
  python run.py            # chat mode: type messages as if you were a customer
  python run.py --staff "Is the main hall free on 9 Jan 2027, and the price for 250 guests premium?"
"""
import datetime as dt
import sys

from venue_desk.flow import handle


def show(state):
    e = state.enquiry
    print("\n--- understood:", e.model_dump(exclude_none=True) if e else None)
    print("--- route:", state.route, "| needs staff:", state.needs_human)
    if state.review_notes:
        print("--- reviewer corrected:", state.review_notes)
    if state.check_issues:
        print("--- code checks failed, safe template used:", state.check_issues)
    print("\n--- reply to send ---\n" + state.reply + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--staff"]:
        from venue_desk.staff import ask_staff_assistant
        print(ask_staff_assistant(" ".join(sys.argv[2:]), dt.date.today().isoformat()))
    elif len(sys.argv) > 1:
        show(handle(" ".join(sys.argv[1:])))
    else:
        print("Type a customer message (empty line to quit).")
        while (msg := input("customer> ").strip()):
            show(handle(msg))
