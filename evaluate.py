"""Run every test message through the full flow and check the result automatically.

Checks per case: the route, availability and space decided, the exact total, whether staff are
flagged, the reply's language, and that every money figure in the reply came from the rate card.
Writes outputs/eval_report.md.
"""
import json
import os
import time
from pathlib import Path

from venue_desk import venue_tools as vt
from venue_desk.crew import amounts_in, allowed_amounts
from venue_desk.flow import handle

TODAY = "2026-12-02"   # fixed so results are repeatable
CASES = json.loads(Path("data/test_enquiries.json").read_text())


def check(case, st):
    exp, f, res = case["expect"], st.facts, {}
    res["route"] = st.route == exp["route"]
    if "available" in exp:
        res["availability"] = bool(f) and f.available == exp["available"]
    if "space" in exp:
        res["space"] = bool(f and f.quote) and f.quote.space == exp["space"]
    if "total" in exp:
        res["total in reply"] = bool(f and f.quote) and f.quote.total == exp["total"] \
            and f"{exp['total']:,}" in st.reply
    if "needs_human" in exp:
        res["staff flag"] = st.needs_human == exp["needs_human"]
    if exp.get("asks_for_missing"):
        res["asks for details"] = bool(f and f.missing) and "?" in st.reply
    if "language" in exp:
        res["language"] = st.enquiry.language == exp["language"]
    if f:
        res["no invented prices"] = not (amounts_in(st.reply) - allowed_amounts(f))
    return res


def main():
    rows, n_ok, n_all = [], 0, 0
    for c in CASES:
        vt.HOLDS.unlink(missing_ok=True)     # each case starts from the same calendar
        t = time.time()
        st = handle(c["message"], today=TODAY)
        res = check(c, st)
        n_ok += sum(res.values()); n_all += len(res)
        status = "PASS" if all(res.values()) else "FAIL"
        print(f"{status}  {c['id']:<20} {time.time()-t:5.1f}s  " +
              ", ".join(k for k, v in res.items() if not v))
        rows.append((c, st, res, status))
    vt.HOLDS.unlink(missing_ok=True)

    out = [f"# Evaluation report\n\nModel: `{os.getenv('VENUE_LLM', 'ollama/qwen2.5:7b')}`. Today fixed at {TODAY}. "
           f"Checks passed: **{n_ok}/{n_all}**. Cases passed: "
           f"**{sum(r[3] == 'PASS' for r in rows)}/{len(rows)}**.\n"]
    for c, st, res, status in rows:
        out.append(f"## {c['id']} ({status})\n\n**Customer:** {c['message']}\n\n"
                   f"**Route:** {st.route} | **Staff flag:** {st.needs_human}\n\n"
                   "**Checks:** " + ", ".join(f"{k} {'ok' if v else 'FAILED'}" for k, v in res.items()) +
                   ("\n\n**Reviewer corrected:** " + " ".join(st.review_notes) if st.review_notes else "") +
                   ("\n\n**Code checks failed, safe template sent:** " + "; ".join(st.check_issues)
                    if st.check_issues else "") +
                   "\n\n**Reply sent:**\n\n> " + st.reply.replace("\n", "\n> ") + "\n")
    Path("outputs").mkdir(exist_ok=True)
    Path(os.getenv("EVAL_REPORT", "outputs/eval_report.md")).write_text("\n".join(out))
    print(f"\n{n_ok}/{n_all} checks passed. Report: {os.getenv("EVAL_REPORT", "outputs/eval_report.md")}")


if __name__ == "__main__":
    main()
