BOTH = "Both"
PEOPLE = ["Shohta", "Eriko"]
BENEFICIARIES = [BOTH] + PEOPLE
SHARED_WALLET = "Shared"


def other(person: str) -> str:
    return PEOPLE[1] if person == PEOPLE[0] else PEOPLE[0]


def owed_to(expenses: list[dict], person: str) -> float:
    """What the other person owes `person`, before netting the two directions."""
    owed = 0
    for e in expenses:
        if e["wallet"] != person:
            continue
        if e["beneficiary"] == BOTH:
            owed += e["amount"] / 2
        elif e["beneficiary"] == other(person):
            owed += e["amount"]
    return owed


def settle(expenses: list[dict]) -> tuple[str, str, int]:
    """Return (payer, receiver, yen) that evens things out. Yen is 0 if already even.

    The shared wallet is joint money, so what it paid is not part of this.
    """
    first, second = PEOPLE
    net = owed_to(expenses, first) - owed_to(expenses, second)
    # Round half a yen up, so an odd amount is never settled as zero
    yen = int(abs(net) + 0.5)
    return (second, first, yen) if net >= 0 else (first, second, yen)


def owed_to_shared(expenses: list[dict], person: str) -> int:
    """Personal spending of `person` that the shared wallet paid for."""
    return sum(e["amount"] for e in expenses if e["wallet"] == SHARED_WALLET and e["beneficiary"] == person)
