"""Week 1 demo (deck slide 04): one task, five prompts, compared side by side.

    python week1/prompting_examples.py
    DEMO_OFFLINE=1 python week1/prompting_examples.py     no key: canned replies show the shape, not a real model

Task: turn a support ticket into something a team can act on.
Passes: 1 weak, 2 goal + context + format, 3 a system prompt, 4 examples (few-shot), 5 structured JSON (schema).
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the demos/ folder, for offline.py
from offline import get_client, reply, text  # noqa: E402

MODEL = os.environ.get("DEMO_MODEL", "claude-opus-5-5")
TICKET = (
    "Since this morning's UAT build, the crew roster page shows a blank screen "
    "for QA testers. The same roster is available in a CSV exported this morning. "
    "QA needs to finish release sign-off by 3 pm."
)
SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "priority": {"type": "string", "enum": ["P1", "P2", "P3"]},
        "next_action": {"type": "string"},
        "needs_human": {"type": "boolean"},
    },
    "required": ["summary", "priority", "next_action", "needs_human"],
    "additionalProperties": False,
}
SYSTEM = "You are a support triage assistant for an IT team. Be factual. Never promise a fix time."
STRONG = ("Summarize this support ticket for the on-call engineer in two sentences. "
          "Say what broke, since when, and the deadline. Do not guess a cause.\n\n<ticket>\n" + TICKET + "\n</ticket>")
EXAMPLES = ("Classify the ticket's priority as P1 (blocks payroll or customers), P2 (a team is slowed) or P3 (a nuisance). "
            "Answer with the label and one reason.\n\n"
            "<example>Ticket: The office printer is out of toner.\nAnswer: P3. No work is blocked.</example>\n"
            "<example>Ticket: Checkout page returns errors for all customers.\nAnswer: P1. Customers cannot pay.</example>\n\n"
            "<ticket>\n" + TICKET + "\n</ticket>")

PASSES = [  # (label, create() arguments)
    ("1 Weak prompt", dict(messages=[{"role": "user", "content": "summarize this ticket: " + TICKET}])),
    ("2 Goal + context + format", dict(messages=[{"role": "user", "content": STRONG}])),
    ("3 Plus a system prompt", dict(system=SYSTEM, messages=[{"role": "user", "content": STRONG}])),
    ("4 Examples (few-shot)", dict(system=SYSTEM, messages=[{"role": "user", "content": EXAMPLES}])),
    ("5 Structured output (JSON schema)", dict(system=SYSTEM, messages=[{"role": "user", "content": STRONG}],
        output_config={"format": {"type": "json_schema", "schema": SCHEMA}})),
]
CANNED = [  # illustrative replies for the UAT ticket in pass order
    "The recruiting team is having trouble exporting a file and needs help.",
    "Since Wednesday's UAT build, applicant list exports return blank files, including on a retry. "
    "Recruiting needs the list by 3 pm for interview scheduling and can copy the records manually.",
    "Applicant list exports have returned blank files since Wednesday's UAT build, including on a retry. "
    "Recruiting can copy records manually to meet the 3 pm deadline. The cause is unknown.",
    "P2. The export slows recruiting, but staff can copy the records manually.",
    json.dumps({
        "summary": "Applicant list exports return blank files in Wednesday's UAT build. "
                   "Recruiting needs the list by 3 pm and can copy records manually.",
        "priority": "P2",
        "next_action": "Reproduce the export in UAT and capture the export job ID for investigation.",
        "needs_human": True,
    }),
]
client = get_client(lambda kw, n: reply(text(CANNED[n - 1])))


def main():
    for label, args in PASSES:
        r = client.messages.create(model=MODEL, max_tokens=1024, **args)
        body = next(b.text for b in r.content if b.type == "text")
        print(f"\n=== {label}   [in={r.usage.input_tokens} out={r.usage.output_tokens}]")
        print("prompt:", args["messages"][0]["content"].split("\n")[0][:90])
        if "output_config" in args:
            data = json.loads(body)  # valid JSON by construction, but check what your code relies on
            missing = [k for k in SCHEMA["required"] if k not in data]
            print(json.dumps(data, indent=2))
            print("required keys present:", not missing, "| priority in P1/P2/P3:", data["priority"] in ("P1", "P2", "P3"))
        else:
            print(body)


if __name__ == "__main__":
    main()
