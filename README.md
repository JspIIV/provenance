# Provenance

**Whether a real world asset's paperwork can actually be checked.**

* **Live on Studionet:** `0x39767efD4cb10CF6f46b4B5CF8cC4F5b47Aea49e`
* Source: [`provenance.py`](provenance.py) · `python tests/records_no_verdict.py`
* Contract only.

---

## What it refuses to do

Tokenising a real world asset asks strangers to accept that something exists, is
owned by who says so, and is worth roughly what is claimed. The paperwork is the
only thing between that claim and a promise.

This does not say whether an asset is good, safe, or worth its price. It cannot.
Everything it is given was written by the party who wants the tokens, and an
agent that reads a seller's own description and returns ELIGIBLE has performed no
diligence at all: it has restated the seller's position in a more official
typeface. That is worse than nothing, because the restatement is on chain and
looks like a finding.

An earlier version of this contract did exactly that. It asked a model for a
tokenization_verdict, a risk_rating and a valuation_assessment over text supplied
entirely by the applicant, and wrote the answer down as though something had been
established.

## What it does instead

One question a model reading text genuinely can answer:

> Does this submission cite things an independent party could go and check, or
> does it only assert?

A deed number and a registry, a dated valuation by a named firm with a report
number, a policy number, a permit file: a stranger can go and look, and a lie has
somewhere to be caught. "Excellent condition", "clear title", "worth 3.8 million"
are assertions, however true they may turn out to be.

## Verified on chain

Two submissions, both assessed:

| | Cites | Finding | Gaps named |
|---|---|---|---|
| Riverside warehouse | deed 4471/12 at the Konak registry, valuation KGD-2026-0412, policy 88-114-909122, permit file 2018/3391 | **SUPPORTED** | none |
| Seafront retail unit | nothing | **ASSERTED** | ownership, value, clear title, no encumbrances |

The second is fluent, confident and specific sounding. It buys nothing: the
prompt says in as many words that length is not evidence, detail is not evidence,
and a long, specific paragraph citing nothing is ASSERTED.

## The three decisions that matter

**One field goes to consensus.** SUPPORTED or ASSERTED. The named gaps are
recorded and never bound, because two honest readers name the same hole
differently and binding it costs agreement for nothing.

**An unreadable round records nothing.** Not a default, not a middle value. The
assessment simply does not exist and can be asked for again. The version this
replaces silently wrote CONDITIONAL and MEDIUM when the model returned something
it could not parse, which puts a finding on chain that nobody made, attached to
somebody's asset.

**Nothing inside the nondeterministic block raises or reads storage.** The
earlier version called `json.loads` inside it, so one malformed answer reverted
the whole transaction and the submission would have been permanently
unassessable. On chain id 4221 a round touching `self.<field>` from inside the
block ends `FINISHED_WITH_ERROR` every time.

## Interface

| | |
|---|---|
| `submit(kind, name, where, claimed_value, submission)` | record a claim in the claimant's own words. Deterministic, no round |
| `assess(submission_id)` | one consensus round. Permissionless: the party who wrote a submission does not decide whether it is examined |
| `submission(id)`, `assessment(id)`, `page(start, count)`, `size()` | views |

A submission with no assessment is shown as exactly that, never filled in with a
neutral placeholder, because a reader skimming a list would read the placeholder
as a finding.
