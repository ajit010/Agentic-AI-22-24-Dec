from ops import INCIDENT, RULES, options, text

args = options(["engineer", "manager"])
if args.case == "engineer":
    task = "Give one observation and one next diagnostic check for an engineer."
    example = "One of three replicas is available. Check the other replicas' logs."
else:
    task = "Explain customer impact to a manager in under 25 words without jargon."
    example = "Customers cannot complete payments. The cause is still under investigation."

print("INSTRUCTIONS", RULES)
print("TASK", task)
print(text(args.live, task + "\n" + INCIDENT, example,
           system_instruction=RULES, temperature=1.0, max_output_tokens=2048))
