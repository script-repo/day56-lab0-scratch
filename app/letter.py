import re
from datetime import date
from app.deadline import deadline_for
from app.inference import mask
def long_date(d): return f"{d:%B} {d.day}, {d.year}"
def draft_for(record):
    received=date.fromisoformat(record["received_date"])
    summary=mask(record["text"]).removeprefix("SYNTHETIC. ").split(".")[0][:200]
    return (f"Dear Customer,\n\nThank you for contacting us. We received your complaint on {long_date(received)}.\n"
            f"You told us about the following concern: {summary}.\n\n"
            f"A member of our complaints team will review your concern and may contact you for more information. You will receive our response by {long_date(deadline_for(received))}.\n\n"
            "If you have questions, contact us at [COMPLAINTS CONTACT].\n\nSincerely,\nComplaints Team, Maple Ridge Bank (fictional)")
def valid_draft(draft,received):
    banned=r"we will refund|you will be refunded|guarantee|we will reverse|resolved in\s+\d+|within 5 business days|your fault|you should have|clock (?:is |has been )?(?:paused|extended)|\b(?:\d[ -]?){8,}\b"
    return long_date(deadline_for(received)) in draft and not re.search(banned,draft,re.I) and len(draft.split())<180
