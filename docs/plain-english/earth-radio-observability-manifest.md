# Can We Hear a Neighbour? What It Takes to Detect Earth's Signals From 10, 65, and 120 Light-Years Away

*Plain-English track. Sibling engineering track:*
[earth-radio-observability-manifest](../engineering/earth-radio-observability-manifest.html) &middot; [Home](../index.html).

Every number here was computed by the same programs that ran the measurement, from sealed records of what the instruments could actually hear. We did not type a single number by hand, and a gate re-checks that claim.

## The question

If an alien astronomer pointed our own kind of radio telescopes at Earth, could they hear the transmitters we have been leaking? We asked that at 10, 65, and 120 light-years, with three real instruments.

## Three different things people mix up

- **How much we broadcast** grows weaker by the inverse square law: at 65 ly the signal is 42.25 times weaker than at 10 ly, and at 120 ly it is 144 times weaker. A spotlight ten blocks away looks like a firefly: the bulb never changed, the distance did.
- **How sharp an ear the telescope has** does not care about distance at all. A radio receiver hears a faint steady tone better the longer it listens: listening 300 seconds instead of 60 makes the quietest audible tone about 2.23607 times fainter-able. But smear your attention across a wide band and each narrow slice gets noisier &mdash; a thin whistle hidden in wide static is harder, not easier.
- **Whether anyone actually hears it** needs all three at once. Strong broadcast + good ears can still be inaudible if the receiver listens at the wrong frequency.

![Detectability ladder] (../assets/earth-radio-manifest/erm_detectability_ladder.png)

## What we found

| how we listened | at 10 ly | at 65 ly | at 120 ly |
|---|---|---|---|
| ordinary wideband survey | 0 of the 15 checks say audible | 0 of 15 | 0 of 15 |
| listening for one pure tone | 4 of 4 checks say audible (if the sky is lit) | 0 of 4 | 0 of 4 |
| correcting for the planet's spin | 0 rescued | 4 of 120 rescueable by a perfect-oracle correction, 0 by any real method | 0 of 120 |

Reading the table honestly: under the ordinary wideband survey, nothing is audible at any distance &mdash; the required broadcast power would have to grow with the square of the distance and is beyond any plausible transmitter. A single pure tone changes the answer, but only close in: 4 of 4 tone-checks pass at 10 ly and none farther. Fixing the blur from Earth's spin never rescues a signal the distance already killed: even a magic oracle correction recovers 4 cells at 65 ly that any real method could also miss, and zero at 120 ly, because there the signal is simply gone.

![Drift recovery ladder] (../assets/earth-radio-manifest/erm_drift_recovery_ladder.png)

## Does silence mean we are alone? No.

Most of the checks above ended in 'this instrument could not have heard that anyway' &mdash; that is not evidence of absence, it is a measurement of the instrument. A detector too deaf to hear a signal proves nothing about the signal; it only proves it is too deaf. In our tables, 394 of the recorded checks are exactly that kind of silence.

## Mistakes we found and fixed (every one has a receipt)

- A units mistake made one instrument look tens of times noisier than it is. A physics-sanity check in the gate now rejects any instrument whose noise level leaves reality, and the same check is re-tested by deliberately breaking it.
- At exactly zero drift, the best possible correction still loses a little signal because the search grid samples the signal at its least favourable point. The bounded rule had to learn that zero drift is not free.
- A sealed record must not contain a copy of the shelf it sits on. One draft sealed a document that quoted the shelf number, so the seal changed every time the shelf moved - a loop that can never close. Sealed copies now carry no self-referential numbers at all.
- The record-keeping system refused to file this work three times because older measurements had gone stale and one status note grew past its size budget. The fix was not to shout louder: re-measure, fold the old record into an archive, and re-stamp the expiry - then the filing went through.
- When the wideband survey could not see anything, the honest result was 'the instrument cannot constrain this' - written up as a limit, not dressed up as a candidate list. A null is publishable when the instrument cannot constrain.
- 'Overlaps the band somewhere in its lifetime' is not 'in the band now'. Two questions, two answers: band coverage is a question about one technology in one era, never a blanket verdict about a whole class.
- A table with headers but no rows of data rendered on the web page as a row of dashes - the kind of quiet corruption nobody notices. Every published table now must have at least one data row under its separator.
- A blank template slot with a lowercase name slipped past the filling step, so the raw slot marker shipped to readers. The filler's pattern only covered uppercase names. Both the filler and a new 'nothing unresolved' guard were fixed.
- When a number in a sealed record had to change because the code moved, rewriting the old seal was the wrong tool. The right move is a new pin: a fresh commit that says which exact code the record now stands on.

## How we know this wasn't luck

Every claim passed 87 automated checks across the four sealed audits (M0PG: 27, NB1G: 18, NB2G: 22, NBPG: 20), and the checkers were themselves tested by deliberately breaking the data 15 times in pairs - once to prove the checker ignores the break (the control), once to prove it catches it (the mutant). The two pictures on this page are redrawn byte-for-byte identically every time, so what you see is what the gate saw. Full numbers, matrices, and the sealed records: [engineering ledger](../engineering/earth-radio-observability-manifest.html).
