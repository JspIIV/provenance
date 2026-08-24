# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""Provenance: whether a real world asset's paperwork can actually be checked.

Tokenising a real world asset means asking strangers to accept that something
exists, is owned by who says so, and is worth roughly what is claimed. The
paperwork is the only thing standing between that claim and a promise.

What this refuses to do
-----------------------

It does not say whether an asset is good, safe, or worth its price. It cannot.
Everything it is given was written by the party who wants the tokens, and an
agent that reads a seller's own description and returns ELIGIBLE has performed
no diligence at all: it has restated the seller's position in a more official
typeface. That is worse than nothing, because the restatement is on chain and
looks like a finding.

An earlier version of this contract did exactly that. It asked a model for a
tokenization_verdict, a risk_rating and a valuation_assessment over text supplied
entirely by the applicant, and wrote the answer down as though something had been
established.

What it does instead
--------------------

One question, which a model reading text genuinely can answer:

    **Does this submission cite things an independent party could go and check,
    or does it only assert?**

"Title deed 4471/12 at the Kadikoy land registry, survey dated March 2026 by a
named firm, insurance policy number" is checkable: a stranger can go and look,
and a lie has somewhere to be caught. "The owner values the property at five
million and the building is in excellent condition" is an assertion, however
true it may turn out to be.

That distinction is what an investor actually needs before anything else, it is
decidable from the text alone, and it does not require the contract to pretend
it knows what a building in another country is worth.

The three decisions that matter
-------------------------------

**One field goes to consensus.** SUPPORTED or ASSERTED, nothing else. The named
gaps are recorded and never bound, because every field bound to an equivalence
rule costs agreement: on this network a round binding four fields returned
NOT_VOTED six times in a row and completed once a derivable field was removed.

**An unreadable round records nothing.** Not a default, not a middle value. The
earlier version silently wrote CONDITIONAL and MEDIUM when the model returned
something it could not parse, which puts a finding on the chain that nobody
made. Here the assessment simply does not exist and can be asked for again.

**Nothing inside the nondeterministic block raises.** The earlier version called
json.loads inside it, so one malformed answer reverted the whole transaction. On
chain id 4221 a throw there cannot be caught outside, and the submission would
have been permanently unassessable. Failures come back as data.

Storage is never read inside the block either: on that chain a round that
touches self.<field> from inside ends FINISHED_WITH_ERROR every time, while
Studio tolerates it.
"""

from genlayer import *
from datetime import datetime, timezone
import json
import hashlib
import typing


# The two answers. There is no middle one, because "partially documented" is
# where every weak submission would go to hide.
SUPPORTED = "SUPPORTED"
ASSERTED = "ASSERTED"

MAX_TEXT = 2500
MAX_NAME = 120
MAX_GAPS = 4
MAX_GAP = 160


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _addr(address) -> str:
    return str(address).lower()


def _clip(text: str, limit: int) -> str:
    text = str(text).strip()
    return text if len(text) <= limit else text[:limit] + " [...]"


def _digest(text: str) -> str:
    """A fingerprint of exactly the words that were assessed.

    A submission cannot be edited here, but a reader auditing an assessment
    later should not have to take that on trust.
    """
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:16]


def _read_support(raw: str) -> str:
    """The one field, or the empty string when nothing readable came back.

    Empty is not a verdict and is never stored as one. The earlier version of
    this contract defaulted an unreadable answer to CONDITIONAL, which wrote a
    finding nobody had made.
    """
    text = str(raw).strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            value = str(obj.get("support", "")).upper()
            if SUPPORTED in value:
                return SUPPORTED
            if ASSERTED in value:
                return ASSERTED
    except Exception:
        pass
    upper = text.upper()
    # Checked in this order: a sentence carrying both words has not established
    # that anything is checkable.
    if ASSERTED in upper or "NOT SUPPORTED" in upper:
        return ASSERTED
    if SUPPORTED in upper:
        return SUPPORTED
    return ""


def _read_gaps(raw: str) -> list:
    """What the submission asserts without offering anywhere to check it.

    Never bound between validators. Two honest readers will name these
    differently and requiring them to match would cost agreement for nothing.
    """
    try:
        obj = json.loads(str(raw).strip())
        if isinstance(obj, dict):
            gaps = obj.get("gaps", [])
            if isinstance(gaps, list):
                return [_clip(str(g), MAX_GAP) for g in gaps[:MAX_GAPS] if str(g).strip()]
    except Exception:
        pass
    return []


def _task(kind: str, name: str, where: str, claimed_value: str, submission: str) -> str:
    """Built from locals only. Nothing here may touch `self`."""
    return f"""You are reading a submission from someone who wants to tokenise a
real world asset. Everything below was written by that person. You have no
independent source and you are not being asked to guess whether any of it is
true.

Answer one question only: **could an independent party go and check the central
claims, using what is cited here?**

ASSET: {kind}, {name}
WHERE: {where}
CLAIMED VALUE: {claimed_value}

THE SUBMISSION:
{submission}

A claim is checkable when the submission points at something outside itself that
someone else could examine: a registry and an entry number, a dated valuation by
a named party, a policy number, a filed document, a public record. It does not
matter whether you can reach it; it matters that it exists to be reached and
that a false claim would have somewhere to be caught.

A claim is an assertion when the submission simply states it. "In excellent
condition", "worth five million", "clear title", "no encumbrances" are
assertions unless something outside the submission is named for each.

Answer {SUPPORTED} only if the central claims, that the asset exists, who owns
it, and what it is worth, are each tied to something checkable. If any one of
those three rests on the submitter's word alone, answer {ASSERTED}.

Confident writing is not evidence. Detail is not evidence. Length is not
evidence. A long, fluent, specific paragraph citing nothing is {ASSERTED}.

Then list up to four central claims that rest on the submitter's word alone,
shortest first, naming the claim rather than describing it.

Reply with bare JSON and nothing else:
{{"support": "{SUPPORTED}" or "{ASSERTED}", "gaps": ["...", "..."]}}"""


class Provenance(gl.Contract):
    # Submissions exactly as made, and assessments of them. Kept apart on
    # purpose: the submission is what someone said, the assessment is what the
    # network found, and conflating them is how a claim becomes a finding.
    submissions: DynArray[str]
    assessments: TreeMap[str, str]
    assessed_ids: DynArray[str]

    def __init__(self) -> None:
        pass

    # ------------------------------------------------------------ submitting

    @gl.public.write
    def submit(self, kind: str, name: str, where: str, claimed_value: str,
               submission: str) -> str:
        """Record a claim about an asset, exactly as its owner makes it.

        Deterministic, no round. Nothing is judged here and nothing is implied
        by being listed: this is the claim, in the claimant's words, with their
        address against it.
        """
        kind_s = _clip(kind, MAX_NAME)
        name_s = _clip(name, MAX_NAME)
        text = _clip(submission, MAX_TEXT)

        if not name_s or len(text) < 40:
            return json.dumps({
                "ok": False,
                "error": "a submission needs a name and enough text to assess",
            })

        index = len(self.submissions)
        record = {
            "id": str(index),
            "kind": kind_s,
            "name": name_s,
            "where": _clip(where, MAX_NAME),
            "claimed_value": _clip(claimed_value, 60),
            "submission": text,
            "digest": _digest(text),
            "submitted_by": _addr(gl.message.sender_address.as_hex),
            "submitted_at": _now_iso(),
        }
        self.submissions.append(json.dumps(record))
        return json.dumps({"ok": True, "id": str(index), "digest": record["digest"]})

    # ------------------------------------------------------------- assessing

    @gl.public.write
    def assess(self, submission_id: str) -> str:
        """Ask the network whether the submission cites anything checkable.

        Permissionless: the party who wrote a submission does not get to decide
        whether it is examined, which is the whole point of putting it here.
        """
        index = self._as_index(submission_id)
        if index is None:
            return json.dumps({"ok": False, "error": "no such submission"})

        key = str(index)
        if key in self.assessments:
            return self.assessments[key]

        # Everything the round needs, read into locals before the block opens.
        record = json.loads(self.submissions[index])
        task = _task(record["kind"], record["name"], record["where"],
                     record["claimed_value"], record["submission"])
        digest = str(record["digest"])

        def run() -> str:
            try:
                return str(gl.nondet.exec_prompt(task))
            except Exception:
                # A throw here cannot be caught outside the block; it would
                # revert the transaction and leave this submission permanently
                # unassessable.
                return ""

        raw = gl.eq_principle.prompt_comparative(
            run,
            principle=(
                "Both answers must carry the same value in the field named support, "
                f"either {SUPPORTED} or {ASSERTED}. That single field is the finding "
                "and something will be decided on it. The list of gaps is wording and "
                "is not compared: two readers may name the same hole differently."
            ),
        )

        support = _read_support(raw)
        if not support:
            # No finding is recorded. An unreadable round is not a middle
            # verdict, and writing one would put an assessment on the chain that
            # nobody made.
            return json.dumps({
                "ok": False,
                "error": "the round produced no readable finding; assess this submission again",
            })

        result = json.dumps({
            "ok": True,
            "id": key,
            "support": support,
            "gaps": _read_gaps(raw),
            "assessed_digest": digest,
            "assessed_at": _now_iso(),
            "means": ("SUPPORTED means the central claims cite something an independent party "
                      "could check. It is not a statement that the asset is sound, that the "
                      "documents are genuine, or that the value is right."),
        })
        self.assessments[key] = result
        self.assessed_ids.append(key)
        return result

    # ------------------------------------------------------------------ reads

    @gl.public.view
    def submission(self, submission_id: str) -> str:
        index = self._as_index(submission_id)
        if index is None:
            return json.dumps({"ok": False, "error": "no such submission"})
        return self.submissions[index]

    @gl.public.view
    def assessment(self, submission_id: str) -> str:
        index = self._as_index(submission_id)
        if index is None:
            return json.dumps({"ok": False, "error": "no such submission"})
        key = str(index)
        if key not in self.assessments:
            return json.dumps({"ok": False, "error": "this submission has not been assessed"})
        return self.assessments[key]

    @gl.public.view
    def page(self, start: str, count: str) -> str:
        """Submissions with their assessment where one exists.

        A submission with no assessment is shown as exactly that. It is never
        filled in with a neutral placeholder, because a reader skimming a list
        would read the placeholder as a finding.
        """
        try:
            first = max(0, int(str(start).strip()))
        except Exception:
            first = 0
        try:
            size = max(1, min(50, int(str(count).strip())))
        except Exception:
            size = 20

        out = []
        for position in range(first, min(first + size, len(self.submissions))):
            record = json.loads(self.submissions[position])
            key = str(position)
            record["assessment"] = (json.loads(self.assessments[key])
                                    if key in self.assessments else None)
            out.append(record)
        return json.dumps({"ok": True, "total": len(self.submissions),
                           "start": first, "submissions": out})

    @gl.public.view
    def size(self) -> str:
        supported = 0
        asserted = 0
        for key in self.assessed_ids:
            if json.loads(self.assessments[key])["support"] == SUPPORTED:
                supported += 1
            else:
                asserted += 1
        return json.dumps({
            "submissions": len(self.submissions),
            "assessed": len(self.assessed_ids),
            "supported": supported,
            "asserted": asserted,
        })

    # ----------------------------------------------------------------- helper

    def _as_index(self, value: str) -> typing.Optional[int]:
        """Ids arrive as strings from Studio, as bare ints from the CLI, and
        occasionally with their quote marks still attached."""
        try:
            index = int(str(value).strip().strip('"').strip("'").strip())
        except Exception:
            return None
        if index < 0 or index >= len(self.submissions):
            return None
        return index
