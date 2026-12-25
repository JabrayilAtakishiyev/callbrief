# src/rules.py
import re

DANGER = r"\b(not breathing|isn't breathing|can't breathe|unconscious|not responding|bleeding|gun|knife|shot|shooting|stabbed|trapped|fire|suicide|kill)\b"
NEGATED = r"\b(no|not a|without a)\s+(gun|knife|weapon|fire|bleeding)s?\b"
HUMAN = r"\b(operator|human|real person)\b"


def is_dangerous(caller_text: str) -> bool:
    text = caller_text.lower().replace("’", "'")
    return re.search(DANGER, re.sub(NEGATED, "", text)) is not None


def wants_human(caller_text: str) -> bool:
    return re.search(HUMAN, caller_text.lower()) is not None