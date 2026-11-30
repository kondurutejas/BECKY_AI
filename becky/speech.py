"""Format Ollama replies for the iPhone's Speak Text action."""

import re


# Unicode Emoji_Presentation ranges. Text symbols such as © and ↔ stay
# speakable unless explicitly styled as emoji with a variation selector.
_PRESENTATION = (
    r"\u231a-\u231b\u23e9-\u23ec\u23f0\u23f3\u25fd-\u25fe\u2614-\u2615\u2648-\u2653"
    r"\u267f\u2693\u26a1\u26aa-\u26ab\u26bd-\u26be\u26c4-\u26c5\u26ce\u26d4\u26ea"
    r"\u26f2-\u26f3\u26f5\u26fa\u26fd\u2705\u270a-\u270b\u2728\u274c\u274e"
    r"\u2753-\u2755\u2757\u2795-\u2797\u27b0\u27bf\u2b1b-\u2b1c\u2b50\u2b55\U0001f004"
    r"\U0001f0cf\U0001f18e\U0001f191-\U0001f19a\U0001f1e6-\U0001f1ff\U0001f201"
    r"\U0001f21a\U0001f22f\U0001f232-\U0001f236\U0001f238-\U0001f23a"
    r"\U0001f250-\U0001f251\U0001f300-\U0001f320\U0001f32d-\U0001f335"
    r"\U0001f337-\U0001f37c\U0001f37e-\U0001f393\U0001f3a0-\U0001f3ca"
    r"\U0001f3cf-\U0001f3d3\U0001f3e0-\U0001f3f0\U0001f3f4\U0001f3f8-\U0001f43e"
    r"\U0001f440\U0001f442-\U0001f4fc\U0001f4ff-\U0001f53d\U0001f54b-\U0001f54e"
    r"\U0001f550-\U0001f567\U0001f57a\U0001f595-\U0001f596\U0001f5a4"
    r"\U0001f5fb-\U0001f64f\U0001f680-\U0001f6c5\U0001f6cc\U0001f6d0-\U0001f6d2"
    r"\U0001f6d5-\U0001f6d8\U0001f6dc-\U0001f6df\U0001f6eb-\U0001f6ec"
    r"\U0001f6f4-\U0001f6fc\U0001f7e0-\U0001f7eb\U0001f7f0\U0001f90c-\U0001f93a"
    r"\U0001f93c-\U0001f945\U0001f947-\U0001f9ff\U0001fa70-\U0001fa7c"
    r"\U0001fa80-\U0001fa8a\U0001fa8e-\U0001fac6\U0001fac8\U0001facd-\U0001fadc"
    r"\U0001fadf-\U0001faea\U0001faef-\U0001faf8"
)
_PICTURE = rf"(?:[{_PRESENTATION}\u2764]|[^\s]\ufe0f)"
# Consume joiners, skin tones and flag tags together with the base picture.
_PART = rf"{_PICTURE}[\ufe0e\ufe0f]?[\U0001f3fb-\U0001f3ff]?"
_EMOJI = re.compile(rf"{_PART}(?:\u200d{_PART})*[\U000e0020-\U000e007f]*")


def spoken_reply(reply: str) -> str:
    # A keycap may be the actual answer, so keep the underlying digit.
    text = re.sub(r"([0-9#*])\ufe0f?\u20e3", r"\1", reply)
    text = _EMOJI.sub(" ", text)
    text = re.sub(r"[ \t]+", " ", text).strip()
    text = re.sub(r" +([.,!?;:])", r"\1", text)
    return text or "Could you ask me again?"
