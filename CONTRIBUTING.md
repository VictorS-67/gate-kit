# Contributing to gate-kit

How a change reaches `main`: what a check is, what a template is, the tests, the branch, the commits, the pull request body, the review, the versions and the merge. It applies to the maintainer as much as to an outside contributor or an agent.

## What a change here reaches

A check of the kit runs in other repositories, each at the version tag it names. A merged change reaches a repository only when that repository moves to a tag that holds it.

**A change that can make a passing pull request fail is a new major version**: a new rule, a stricter rule, a setting that becomes required. The pull request says so under "Needs your eyes on".

## A check

- **One directory per check**, named as the check: `check.py` is the check, and `action.yml` is the step a workflow calls. Its hook for pre-commit, when it has one, is an entry of `.pre-commit-hooks.yaml` that calls a script named in `pyproject.toml`: pre-commit installs the kit in an environment of its own and runs the hook there, whatever `python3` is first on the PATH.
- **The standard library alone**, from Python 3.11: a repository runs a check without installing anything. The oldest Python a check supports is 3.10, which has no TOML reader, so there a check reads its settings with the `tomli` package, and uses nothing else from outside the standard library. `pyproject.toml` names `tomli` for the hook's environment.
- **The rules that are the same everywhere are in the check. A repository's own rules are settings**, in the table named as the check in that repository's `.github/gate-kit.toml`. A key the check does not know stops it.
- **The exit status** is 0 for a pass, 1 for a broken rule, and 2 when the check could not run. A check that could not run never passes.
- **`README.md` documents each check**: its rules, its settings, and how a repository calls it.

## A template

- **One file per template, under `templates/`**, with each place that a repository fills written `{{name}}`, and a first line that is a comment: where the template comes from, and how to use it.
- **A repository copies a template once and owns its copy**, so a change to a template reaches no repository, and is no new major version.
- **Where the kit's own guide has the section, it is the template with the kit's values**, and a test keeps the two equal: a change to one is a change to both.
- **`README.md` lists each template** with the places to fill.

## Tests

A check is built test-first: the test fails before the change and passes after it. The tests run the check through its command line and its public functions. They need only `git` and Python, with the `tomli` package on Python 3.10:

```bash
python3 -m unittest discover -s tests
```

The kit also holds its own rules. Before a push, run its commit message check over the branch:

```bash
python3 commit-messages/check.py --range origin/main..HEAD
```

CI runs both on every pull request, as the job `checks`. It also runs the hook through pre-commit, on a message that has to pass and on one that it has to refuse, since the tests load the check from its file and do not show that the hook's entry and the package hold together.

## Branches and pull requests

Every change reaches `main` through a pull request, and nothing is pushed to `main` directly.

- **One branch per change, from `main`, or from the branch of the open pull request it is stacked on**, named by intent: `feat/commit-messages`, `fix/trailer-in-a-list`, `docs/versions`.
- **Open the pull request as a draft on the first push.** Mark it ready when the list below is done.
- **Link the issue.** When the change has one, the body says `Closes #N`.

Before a pull request is marked ready:

- the tests pass on the finished branch, and the commit message check passes over it;
- `README.md` describes each check as the branch leaves it;
- the branch is rebased on its base: `main`, or the branch it is stacked on;
- the review below has ended, and its fixes are in;
- `checks` is green.

## Commits

Each commit is one logical step that leaves the tests passing. A fix and its test are one commit.

The subject is `type(scope): subject`, the scope optional:

```
feat(commit-messages): read the subject's limit from the settings
fix(commit-messages): a trailer in a list item is prose
docs: say which Python a check needs
```

The types are `feat`, `fix`, `test`, `docs`, `chore` and `ci`. The scope is the check's directory, or another area of the repository. The body, when there is one, gives the reason: the constraint, the bug's mechanism, the alternative that was rejected. The kit's own commit message check holds the rest, as `README.md` lists it; the kit's settings are in `.github/gate-kit.toml`.

## The pull request body

The body is written to the maintainer, who decides from its first lines how much attention the pull request needs. It shows the shape of the change, since the diff already holds its detail. It has four sections, in this order:

- **Needs your eyes on**: first, one item on what the change reaches: whether it can make a passing pull request fail in a repository that moves to it, and so which version it calls for. Then the decisions taken while building, the risks, and what was not tried. Each item opens with one bold sentence. "None." when there is nothing.
- **Why**: the reason for the change, in one or two sentences.
- **Change outline**: the shape of the change as the smallest views that show it, each next to one short sentence: a diff-sketch of a settings table, the step a workflow calls, pseudocode, a shallow file tree. A list of files covers only what the views leave out.
- **Evidence**: before and after. For a fix, the test that failed and now passes. For a check, its output on real messages. Then the commands run and what they showed, and what was not run.

## The review before ready

Every pull request is reviewed before it is marked ready, by someone who did not write it: a person, or an agent of another model than the author's, in a fresh session that holds none of the author's notes. The pull request's base is `main`, or, when it is stacked on an open pull request, the branch of that one. The reviewer reads the diff against the base (`git diff origin/<base>...HEAD`), with the issue and the pull request body, which says what the change must do when there is no issue, and checks that:

- the change does what the issue asks, or the body when there is no issue, and the tests show it;
- each rule that `README.md` and the check's docstring state is the rule the code holds, and each example in `README.md` works as written;
- a check that could not run does not pass;
- the body says whether the change can make a passing pull request fail, and the diff agrees;
- each claim in the Evidence names the command or the test that shows it.

Round 1 is two reviews of the same diff, in parallel, each in a fresh session of its own, and the two are one round. A pull request that changes only prose, and no rule text (text that states a rule that a contributor or a check follows, wherever it is), gets one. A fault that both reviews raise is one finding, fixed once if it gets a fix, and it blocks if either triage blocks.

Each finding is triaged by how realistic it is: a **regression** breaks something that worked, a **likely** defect is one that realistic use will hit, a **theoretical** one needs a contrived input, and a **judgement** call is a choice, not a defect. A regression or a likely defect blocks. A finding whose place is the record around the change, such as the pull request body or a commit message, never blocks, whatever its triage: the author corrects the record where it is, rewriting a commit message rather than adding a commit, and no round checks it.

The reviewer reports, and the author commits the fixes. Each regression and each likely defect not on the record is fixed by a commit on top of the branch, whose message says which finding it answers. The fix answers the fault the finding names, in every case it covers and in every place that states it, with the fewest words. It names under "Needs your eyes on" any choice it makes, and it makes no other change. A theoretical finding gets no fix: it becomes a note on the issue, or under "Needs your eyes on" when the pull request has no issue, since a fix is a change and a change calls for a new round. A judgement call goes to "Needs your eyes on". An author who disagrees with a finding does not fix it, and says why there.

The rounds after round 1 are fix-checks, each in a fresh session. In place of the branch's diff, a fix-check reads the findings of the round before but those on the record, the author's account of each and the diff of the fix commits, and answers per finding `answered`, `unanswered`, `broke` or `not fixed`, with a `broke:` line for each break that the fix commits made and no finding names. `not fixed` answers a finding that got no fix by the rules above (a theoretical one, a judgement call, or one the author declined with the reason under "Needs your eyes on"), and does not block; a blocking finding that the fixes leave standing otherwise is `unanswered`. An `unanswered` or `broke` answer blocks, and so does a `broke:` line; after the first fix-check, the author fixes each as above. A second fix-check's findings are the first's `unanswered` and `broke` answers and its `broke:` lines, each written as a finding with the author's account. The review ends at the first round that leaves nothing that blocks. A fix to prose that does exactly what its finding asks, and changes no code, no test and no rule text, needs no new round: when every fix of a round is of that kind, the review ends with them.

The cap is round 1 and two fix-checks, for every pull request, rule text included. After the second fix-check, the review ends, and what it leaves open gets no fix: the author says under "Needs your eyes on" what the rounds found and what is still open, and asks the maintainer what comes next, and the pull request is marked ready once its checks are green. Each further round needs the maintainer's word.

## Versions

A release is a tag `vMAJOR.MINOR.PATCH` on a commit of `main`. The maintainer creates it: a ruleset keeps the creation, the move and the deletion of a `v*` tag to the repository's admin. So a tag that a repository names is a version the maintainer released.

**Before the maintainer is asked for a tag, a repository that uses the kit runs the commit to be tagged.** A draft pull request there names the kit by that commit's hash, in its workflow and in its `.pre-commit-config.yaml`. Its checks pass, and its hook passes one commit and refuses one, in the environment that repository's own guide sets up. The hash is for that trial alone, and it is the one case where a repository names the kit by anything but a tag: the pull request names the tag before it is ready. The first three versions were tagged before such a trial. The first fix that followed, for a repository whose own environment is Python 3.10, is one that the trial would have shown; the second, for a `python3` without `tomli` first on the PATH, is not.

A pull request does not tag. Its body says which version the change calls for. A change that can make a passing pull request fail calls for a major version, a fix included. Any other fix calls for a patch, and a new check or a new optional setting calls for a minor version.

## Merging

The maintainer merges, and chooses the method for each pull request. An agent stops at ready.

## Prose

Markdown prose is never hard-wrapped: each paragraph and each list item is one line, and the editor wraps it. The same holds for a commit body and a pull request body.
