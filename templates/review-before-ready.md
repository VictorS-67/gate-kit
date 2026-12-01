<!-- A template of gate-kit, https://github.com/VictorS-67/gate-kit, templates/review-before-ready.md: copy it once into your contributing guide, fill each place written between double braces, and delete this comment. The copy is then yours. -->
## The review before ready

Every pull request is reviewed before it is marked ready, by someone who did not write it: a person, or an agent of another model than the author's, in a fresh session that holds none of the author's notes. The reviewer reads the diff against `{{default-branch}}` (`git diff origin/{{default-branch}}...HEAD`), with the issue and the pull request body, and checks that:

{{what-the-reviewer-checks}}

Each finding is triaged by how realistic it is: a **regression** breaks something that worked, a **likely** defect is one that realistic use will hit, a **theoretical** one needs a contrived input, and a **judgement** call is a choice, not a defect.

The reviewer reports, and the author commits the fixes. Each regression and each likely defect is fixed by a commit on top of the branch, whose message says which finding it answers. A theoretical finding gets no fix: it becomes a note on the issue, or under "Needs your eyes on" when the pull request has no issue, since a fix is a change and a change calls for a new round. A judgement call goes to "Needs your eyes on". An author who disagrees with a finding does not fix it, and says why there.

A new round, in a fresh session, reads the fixes, until one reports no regression and no likely defect. A fix to prose that does exactly what its finding asks, and changes no code or test, needs no new round: when every fix of a round is of that kind, the review ends with them. After four rounds, each further round needs the maintainer's word: the author says under "Needs your eyes on" what the rounds found and what is still open, and asks.
