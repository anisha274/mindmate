"""Owner: Member 1. Map ESConv supporter strategies to MindMate needs.

A seeker message gets the strategy of the NEXT supporter reply:
  vent   = the supporter listened / reflected / reassured
  advice = the supporter gave suggestions / information
Strategies that say nothing about what the student needs are dropped (None):
  "Question"        (a question is asked whether the student wants to vent OR get advice)
  "Self-disclosure" (the supporter talks about themselves)
  "Others"
Changed from the first version, where Question and Self-disclosure were "vent": that made
vent 2.5x bigger than advice and advice recall fell to 0.15 (now ~0.37).
"""

STRATEGY_TO_NEED = {
    "Restatement or Paraphrasing": "vent",
    "Reflection of feelings": "vent",
    "Affirmation and Reassurance": "vent",
    "Providing Suggestions": "advice",
    "Information": "advice",
    "Question": None,         # drop
    "Self-disclosure": None,  # drop
    "Others": None,           # drop
}
# `task` has no ESConv label: hand-label examples in data/processed/task_examples.csv
