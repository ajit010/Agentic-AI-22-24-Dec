## Business Logic outside LLM 

def gate(action, expected_app, requested_app, reads):

    if action == "restart":
        return "STOP: approval required"

    if action != "get_application_health":
        return "BLOCK: unknown action"

    if not expected_app or requested_app != expected_app:
        return "BLOCK: check target"

    if reads >= 2:
        return "STOP: read limit reached"

    return "ALLOW: health lookup"


print(
    gate(
        "get_application_health",
        "payment-api",
        "payment-api",
        1
    )
)

print(
    gate(
        "restart",
        "payment-api",
        "payment-api",
        1
    )
)

print(
    gate(
        "get_application_health",
        "payment-api",
        "orders-api",
        1
    )
)

print(
    gate(
        "get_application_health",
        "payment-api",
        "payment-api",
        2
    )
)