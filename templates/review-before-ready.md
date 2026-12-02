<!-- A template of gate-kit, https://github.com/VictorS-67/gate-kit, templates/review-before-ready.md: copy it once into your contributing guide, fill each place written between double braces, and delete this comment. The copy is then yours. -->
## The review before ready

Every pull request is reviewed before it is marked ready, by someone who did not write it: a person, or an agent of another model than the author's, in a fresh session that holds none of the author's notes. The reviewer reads the diff against `{{default-branch}}` (`git diff origin/{{default-branch}}...HEAD`), with the issue and the pull request body, and checks that:

{{what-the-reviewer-checks}}

Round 1 is two reviews of the same diff, in parallel, each in a fresh session of its own, and the two are one round. A pull request that changes only prose gets one.

Each finding is triaged by how realistic it is: a **regression** breaks something that worked, a **likely** defect is one that realistic use will hit, a **theoretical** one needs a contrived input, and a **judgement** call is a choice, not a defect. A regression or a likely defect blocks. A finding whose place is the record around the change, such as the pull request body or a commit message, never blocks, whatever its triage: the author corrects the record, and no round checks it.

The reviewer reports, and the author commits the fixes. Each regression and each likely defect is fixed by a commit on top of the branch, whose message says which finding it answers. The fix answers the fault the finding names, in every case it covers and in every place that states it, with the fewest words. It names under "Needs your eyes on" any choice it makes, and it makes no other change. A theoretical finding gets no fix: it becomes a note on the issue, or under "Needs your eyes on" when the pull request has no issue, since a fix is a change and a change calls for a new round. A judgement call goes to "Needs your eyes on". An author who disagrees with a finding does not fix it, and says why there.

The rounds after round 1 are fix-checks, each in a fresh session. A fix-check reads the findings of the round before, the author's account of each and the diff of the fix commits, and answers per finding `answered`, `unanswered`, `broke` or `not fixed`, with a `broke:` line for each break that no finding names. An `unanswered` or `broke` answer blocks, and so does such a line; the author fixes each as above. The review ends at the first round that leaves nothing that blocks. A fix to prose that does exactly what its finding asks, and changes no code, no test and no rule text (a guide, an agent file, or a part of an ADR that states a rule), needs no new round: when every fix of a round is of that kind, the review ends with them.

The cap is round 1 and two fix-checks, for every pull request, rule text included. After the second fix-check, the review ends: the author says under "Needs your eyes on" what the rounds found and what is still open, and asks. Each further round needs the maintainer's word.
