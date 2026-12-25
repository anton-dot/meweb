# Story translations

From **The Last Witness** onward, localize every story directly from the American English source into all 12 locales. Use the speaker, clues and surrounding dialogue to translate idioms, ambiguity and degrees of certainty. Use es-ES for Spanish and ar-SA for Modern Standard Arabic. Preserve English study forms, evidence IDs and times. Store text in logical order without directional overrides.

- Provide all 12 catalog titles even when the story is in progress.
- Before release, cover map points, chapters, activity and dialogue titles, lines, evidence, prompts and **all** choices, including distractors and hidden meanings. Keep the existing isHideTransl behavior. For a grammar option use the English form followed by a middle dot and the localized explanation.
- Run `python3 maintenance/check_story_translations.py` from the repository root. Check mixed Arabic and English text in the player and review answers against the English source. The seven older stories retain their original languages.
