"""Title / hashtag pack generator.

Rule: hashtags must match the video type. A non-horror video must not
get horror hashtags — pick the right ``kind``.
"""
from __future__ import annotations

HASHTAGS = {
    "horror": ["#horrorstory", "#hindihorror", "#darawnikahani",
               "#horrorshorts", "#bhoot", "#scary", "#shorts"],
    "story": ["#hindikahani", "#story", "#kahani", "#shorts",
              "#moralstory"],
    "islamic": ["#islamic", "#naat", "#islamichistory", "#shorts"],
    "funny": ["#funny", "#comedy", "#shorts", "#viral"],
}

HOOKS = {
    "horror": ["{topic} — aakhri second tak dekho 😱",
               "Raat ko akele mat dekhna: {topic}",
               "{topic} ka woh raaz jo koi nahi jaanta"],
    "story": ["{topic} — dil ko chhoo lene wali kahani",
              "{topic} | ek chhoti si seekh"],
    "islamic": ["{topic} — mukammal waqia",
                "{topic} | Islamic history"],
    "funny": ["{topic} 😂 end tak dekho",
              "{topic} — hasi rukegi nahi"],
}


def make_pack(topic: str, kind: str = "horror") -> str:
    if kind not in HASHTAGS:
        raise ValueError(f"kind must be one of {sorted(HASHTAGS)}")
    titles = [h.format(topic=topic) for h in HOOKS[kind]]
    tags = " ".join(HASHTAGS[kind])
    lines = [f"# Pack: {topic} ({kind})", "", "## Title options"]
    lines += [f"{i}. {t}" for i, t in enumerate(titles, 1)]
    lines += ["", "## Hashtags", tags, "",
              "## Checklist",
              "- [ ] Video dekha, type sahi chuna (horror hai ya nahi)",
              "- [ ] Start/middle/end frame check kiya",
              "- [ ] Sahi channel/account par post kar rahe ho",
              "- [ ] Ek hi copy public, duplicate nahi", ""]
    return "\n".join(lines)
