from ops import INCIDENT, options, text

args = options()
prompt = "Summarise this incident in one sentence. " + INCIDENT
print("INPUT", prompt)
print("ANSWER", text(args.live, prompt, "Customers cannot pay. payment-api returns HTTP 503."))
