# Style guide: how we write

The one home for how articles, explainers and glossary entries read. It will change as we learn;
when it does, update the articles that break the new rule in the same change. Mechanics (MDX
syntax, components, numbers from `<Num>`) are in `CONVENTIONS.md § Writing`.

## Who we're writing for

Curious adults who aren't specialists. Many will arrive sceptical: they've heard a claim against
climate science and found it plausible, or they distrust the people who usually answer it. Write
for that reader as an equal who has asked a reasonable question. They should finish feeling that
they worked it out from the evidence, not that they were told what to think.

## Kinds of article

- **Questions about climate science** (our first series). A claim people actually make,
  examined. Most turn out to be wrong, but we show why rather than announce it.
- **Explorations** (later). An interesting question with no claim to check, such as how
  emissions vary with income. Same tone, same honesty, fewer refutations.
- **Companion articles.** The detailed evidence behind a main article, linked with
  `<GoDeeper>`. Readers come here by choice, so they can be longer and more technical.

## Tone

- **Eye to eye.** No verdicts, scores or labels passed on a claim ("False", "Myth", "Debunked").
  We aren't the judge; the evidence is. Lay it out and let the reader reach the conclusion.
- **No condescension.** Avoid phrases that imply the reader should have known: "anyone can
  check", "simply", "obviously", "of course", "it's easy to see". Avoid gotchas ("NASA's *own*
  data").
- **No triumph.** Not "here's the clincher", "settles it", "case closed", "rounding error".
  Calm, specific statements are more convincing than confident ones.
- **Talk about claims, not people.** No "deniers", "sceptics claim", "alarmists". Say what the
  claim is and where it comes from if that matters.
- Plain words, short sentences, units explained. Adult vocabulary ("rises and falls", not
  "zig-zags").

## Structure of a question article

1. **Headline**: the question as people ask it ("Is CO₂ rising, and is it us?").
2. **Dek** (standfirst): the answer in one plain sentence, plus what the article covers. Not
   "Yes, and yes."
3. **The claim box** (`<Claim text="…">`): the claim in its strongest, fairest form, then the
   main lines of evidence that bear on it, in two or three sentences. No verdict.
4. **One section per line of evidence.** Heading states the finding ("Higher than at any point
   in 800,000 years"). Explain, show the chart, say what to look for in it.
5. **A fair question after each main point** (`<Question>`, see below) where there's an obvious
   objection.
6. **What would change our mind / how sure we are**: say what result would have counted against
   the conclusion, and what's still uncertain. This is what makes the rest believable.
7. `<GoDeeper>` to the companion article, if there is one.

## Arguing fairly

These rules come from research on how people take in corrections (references at the end).

- **Lead with what's true, not with the claim.** The fact comes first and gets the most space;
  the claim is stated once, clearly, so the reader knows what's being examined. Don't repeat it
  in headings.
- **Steelman the claim.** State it as its best advocate would, and concede what's right in it
  (CO₂ *has* varied naturally; natural flows *are* bigger than ours). Readers who see their own
  view described fairly keep reading.
- **Replace, don't just remove.** Saying a claim is wrong leaves a gap. Fill it with the better
  explanation: if not volcanoes, then what, and how do we know?
- **Name the reasoning trap, gently.** When a claim works through a technique (starting a trend
  at an unusual year, comparing one year with an average, a true fact that doesn't lead where
  it seems to), explain the technique. It helps readers spot it next time, which is worth more
  than any single correction. Describe the move, never the motives of the people who make it.
- **Show the working.** Every number traces to a source; every chart has its data table. Invite
  checking by making it easy, not by saying so.
- **Be honest about uncertainty.** Say what we don't know. Admitting limits makes the confident
  parts more credible, not less.
- **Prefer evidence to authority.** "Scientists agree" persuades readers who already trust
  scientists. Measurements that the reader can follow persuade the rest. Mention consensus as
  context at most.

## Fair questions (`<Question>`)

Every main line of evidence invites an obvious comeback ("But are ice cores reliable?"). We
raise it ourselves, in a small box after the evidence it questions.

- Phrase it the way a thoughtful doubter would ask it, in the second person or as a plain
  question. Not a straw man.
- Always give a short answer in the box (one to three sentences), so the reader isn't left with
  a doubt and nothing else. Link to a fuller answer (an article or explainer) when one exists.
- Never link to an article that isn't written yet. Answer inline and add the question to the
  investigation README's "Open questions" list so we know what to write next.
- At most one per section, and only where the objection is real. Too many makes the article
  feel defensive, and can raise doubts the reader didn't have.
- The question boxes across articles form a map of the topic: each claim, its objections, and
  where they're answered. Keep it consistent: the same objection gets the same answer and link
  everywhere.

## Explainers and glossary

Same tone. An explainer explains; it doesn't argue. Where an explainer bears on a contested
claim, describe the evidence and leave the conclusion to the article.

## References

- Lewandowsky, S., Cook, J., Ecker, U. et al. (2020). *The Debunking Handbook 2020*.
  Fact–myth–fallacy–fact structure, replacing misinformation with an alternative explanation.
- Ecker, U. et al. (2022). The psychological drivers of misinformation belief and its resistance
  to correction. *Nature Reviews Psychology* 1, 13–29.
- Wood, T. & Porter, E. (2019). The elusive backfire effect. *Political Behavior* 41, 135–163.
  Corrections rarely backfire; they usually help, modestly.
- Kahan, D. (2012). Why we are poles apart on climate change. *Nature* 488, 255. Identity shapes
  how people weigh evidence, which is why tone and framing matter.
- Cook, J., Lewandowsky, S. & Ecker, U. (2017). Neutralizing misinformation through inoculation.
  *PLOS ONE* 12(5). Explaining the technique protects against the claim.
- van der Bles, A. M. et al. (2020). The effects of communicating uncertainty on public trust in
  facts and numbers. *PNAS* 117(14), 7672–7683. Stating uncertainty costs little trust.
