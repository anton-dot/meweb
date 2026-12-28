# Story translations

See the [story design standard](../docs/story-standard.md) and [audit checklist](../docs/story-audit.md) for all ME Story work.

Localize every story directly from the American English source into all 12 locales. Use the speaker, clues and surrounding dialogue to translate idioms, ambiguity and degrees of certainty. Use es-ES for Spanish and ar-SA for Modern Standard Arabic. Preserve English study forms, evidence IDs and times. Store text in logical order without directional overrides.

- Provide all 12 catalog titles even when the story is in progress.
- Before release, cover map points, chapters, activity and dialogue titles, lines, evidence, prompts and **all** choices, including distractors and hidden meanings. Keep the existing isHideTransl behavior. For a grammar option use the English form followed by a middle dot and the localized explanation.
- Run `python3 maintenance/check_story_translations.py` from the repository root. Check mixed Arabic and English text in the player and review answers against the English source.

# Speaking for a character

- For a line where the learner chooses, speaks, types or assembles a character’s reply, set the item-level `replyActor` to a portrait ID in this scene’s `actors`. Keep `actor` for the original speaker or leave it empty for narration. The answering character must be visible while the learner decides, including on a retry.
- A two-person portrait can be shared by both voices. Give each character their own ID and name pointing to the same image. Use a single portrait beside an illustrated clue. Check both the portrait and the tappable object fit.
- Leave menus, inventory selection, pure reading and search boards unmarked. In Broken Time use item-level `meta` of `tenseCheck` for the assessed meaning choices and independent sentence prompts. Show the situation before asking for a form. Only give the model answer after an attempt.

# Optional practice and written replies

- Keep the story moving. To offer practice on the last natural line, use `meta: practiceMenu` and `story.id: practiceLink` with two neutral actions in order. Continue skips via `story.next`. Practice has no `story` field and falls through. Both have `isCorrect: true`, `score: 0` and `countsAsAnswer: false`. Keep optional practice off the required route.
- Use `meta: sentenceCheck` for a whole written sentence outside the main tense checks. A `Write` line with `meta: tenseCheck` already counts in both groups. Preserve natural word boundaries, accept contractions and do not disclose solutions in the journal before the first attempt.
- For personal choices with no language assessment set both `score: 0` and `countsAsAnswer: false`. Keep consequences and test the resulting branches.
