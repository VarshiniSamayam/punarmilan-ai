from .guardian import verify

PROMPTS = {
    "Bottle":"Consider the base, cap, or a hidden marking.",
    "Bag":"Consider the lining or something attached inside.",
    "Notebook":"Consider a marking on an inside page.",
    "Keys":"Consider the arrangement or a recognizable attachment.",
}

def question(category):
    prompt = PROMPTS.get(category,"Consider a marking or design detail that a casual observer would miss.")
    return "Describe a distinctive detail that only the owner would know. " + prompt + " Keep passwords, ID numbers and unlock codes out of your answer."

def assess(answer,clue):
    return "Clue matched" if verify(answer,clue) else "Human review needed"
