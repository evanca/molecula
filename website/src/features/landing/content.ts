/** The landing's section copy, word for word from the Start board as updated for #63 and #75. */

export const steps = [
  ['Photo', 'Take or choose a clear photo of one spot. Check the framing, focus and lighting.'],
  ['Observations', 'Chrome’s built-in AI suggests answers for asymmetry, border and colour. For each suggestion, you can agree, correct it or say you’re unsure.'],
  ['Size question', 'Is the spot larger than 6 mm (0.25 in)?'],
  ['Questions', 'Answer a few questions about whether the spot has changed, from what you remember.'],
  ['Summary', 'See what you recorded next to general information about each sign. There is no score or verdict.'],
  ['Your worry and plan', 'Optional, with cloud AI. Pick what worries you most, talk it through for up to four replies, then leave with a plan.'],
] as const;

/** `ai` marks the letters Chrome's built-in AI suggests and the person reviews; the person answers the rest. */
export const letters = [
  { letter: 'A', name: 'Asymmetry', asks: 'Does one half of the spot match the other?', ai: true },
  { letter: 'B', name: 'Border', asks: 'Is the edge smooth, or ragged, notched or blurred?', ai: true },
  { letter: 'C', name: 'Colour', asks: 'Is it one even shade, or several?', ai: true },
  { letter: 'D', name: 'Diameter', asks: 'Is the spot larger than 6 mm (0.25 in)?', ai: false },
  { letter: 'E', name: 'Evolving', asks: 'Has its size, shape or colour changed over time?', ai: false },
] as const;

export const privacyPoints = [
  ['Analysis on your device', 'Chrome’s built-in AI runs on your computer. Once the model has downloaded, a check works offline.'],
  ['No account, no history', 'Your check stays in this tab, with no account and no analytics. Close the tab or start over to clear it.'],
  ['Cloud AI only after Talk it through', 'If you talk through your worry, your choices and your A to E answers go to cloud AI only after you press Talk it through. Your photo never does.'],
] as const;

export const limitations = 'Molecula is an educational self-check. Its wording hasn’t been through legal or clinical review. AI suggestions can be wrong, and a photo cannot diagnose skin cancer or rule it out. If you’d rather not photograph your own skin, the Photo step offers a sample photo.';
