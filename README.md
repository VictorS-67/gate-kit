# gate-kit

Shared checks and templates for how a change reaches a repository's default branch: its commits, its pull request, and its merge. A repository that uses the kit refers to a tagged version of it, so every repository runs the same check, and a change to a check reaches each one when that repository moves to the new tag.

The kit belongs to no single project. Its checks hold rules that are the same everywhere. What is specific to one repository stays in that repository.

## What the kit holds

- **Checks**, which a repository runs by reference, from its CI or from pre-commit, at a version tag of this repository.
- **Templates**, which a repository copies once and then owns, such as a contributing guide's sections or a workflow file to adapt. The first is the section of a contributing guide on the review before ready.

Each check reads its settings from one file in the repository that uses it, `.github/gate-kit.toml`, for the rules that differ from one repository to the next. Each check has a table of its own there.

A check is a Python script. It needs `git`, and Python 3.10 or later as `python3`. From Python 3.11 it uses the standard library alone, so a repository runs it without installing anything. Python 3.10 has no TOML reader of its own, so there it also needs the [`tomli`](https://pypi.org/project/tomli/) package, which pytest already installs there. As a hook, a check runs in an environment that pre-commit builds for the kit, with `tomli` where the Python needs it, so the hook does not depend on the `python3` of the PATH.

## The commit message check

It reads a commit message and reports each rule the message breaks. A merge commit is not read.

### The rules that hold everywhere

- **No `fixup!`, `squash!` or `amend!` commit**: it is squashed before review.
- **A blank line** separates the subject from the body.
- **No body paragraph is hard-wrapped**: each paragraph is one line. A line may still follow another when it starts a list item (`-`, `*`, `+`, `1.`) or is indented, as in a code block.
- **No git trailer**, such as `Co-Authored-By:` or `Signed-off-by:`: a line `Token-Name: value` in the last paragraph, with a hyphen in the token.

### The rules a repository sets

They are in the `[commit-messages]` table of the repository's `.github/gate-kit.toml`:

```toml
[commit-messages]
subject-pattern = '(?:feat|fix|test|docs|chore)(?:\([^()]+\))?: \S.*'
subject-form = "`type(scope): subject`, the scope optional, with a type from feat, fix, test, docs, chore"
subject-max-length = 72
```

| Key | What it sets |
|---|---|
| `subject-pattern` | A regular expression, in Python's syntax, that the whole subject matches. |
| `subject-form` | The words that name that form. A subject that does not match is reported as "the subject is not" followed by these words. |
| `subject-max-length` | The most characters a subject may have. Optional: without it, a subject has no limit. |

The single quotes around the pattern make it a TOML literal string, which keeps each backslash as it is.

### In CI

The check is a step of a job that runs on `pull_request`. It reads every commit the pull request adds to its base branch, so the job checks the repository out with its whole history:

```yaml
on:
  pull_request:

permissions:
  contents: read

jobs:
  commit-messages:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: VictorS-67/gate-kit/commit-messages@v0.1.2
```

### As a commit-msg hook

With [pre-commit](https://pre-commit.com), in the repository's `.pre-commit-config.yaml`:

```yaml
default_install_hook_types: [pre-commit, commit-msg]

repos:
  - repo: https://github.com/VictorS-67/gate-kit
    rev: v0.1.2
    hooks:
      - id: commit-messages
```

`pre-commit install` then installs the hook, and git runs it on every commit. The first run installs the kit in an environment of its own, on the Python that pre-commit runs on unless the repository's configuration names another (`default_language_version`, `language_version`). It reads the message as git will commit it: comment lines and the diff of `git commit --verbose` are dropped first. git keeps a message the hook refuses, and the hook prints the command that commits it once it is fixed.

### By hand

From the root of the repository to check, with a clone of the kit beside it at `../gate-kit`. The first command reads the commits a branch adds to `main`. The second reads one message file, here the one git keeps: the message of the last commit made or tried in this checkout. `git rev-parse --git-path` gives its place, in a linked worktree too:

```bash
python3 ../gate-kit/commit-messages/check.py --range origin/main..HEAD
python3 ../gate-kit/commit-messages/check.py "$(git rev-parse --git-path COMMIT_EDITMSG)"
```

### The exit status

- **0**: every message passes.
- **1**: a message breaks a rule.
- **2**: the check could not run. The settings file is missing or cannot give the rules, or git cannot read the range. A key the check does not know is such a case, since a misspelt key would otherwise leave its rule off.

## The templates

A template is a file under `templates/`. A repository copies it once, fills each place written between double braces, and then owns its copy: a later change to the template reaches no repository by itself.

| Template | What it is | The places to fill |
|---|---|---|
| `templates/review-before-ready.md` | The section of a contributing guide on the review before a pull request is marked ready: who reviews, the two reviews of round 1, the four triage words, what blocks and what gets a fix, the fix-checks after round 1, and the limit on rounds. | `{{default-branch}}`: the branch that a pull request is read against. `{{what-the-reviewer-checks}}`: the list of what the reviewer checks in this repository, one item per line. |

The review template takes two things as given: the remote that holds the default branch is named `origin`, and the pull request body has a section "Needs your eyes on", where a judgement call and the request for a further round go. A repository where either differs changes those words in its copy.

The kit's own `CONTRIBUTING.md` holds that section with the kit's values, and a test keeps the two equal.

## Planned

Neither of these exists yet. Each will come from the scripts of [pybvh](https://github.com/VictorS-67/pybvh).

- **A pull request check**: the pull request carries the labels the repository requires, and what a label calls for is there, such as a changelog entry.
- **A merge door**: a pull request that a revert undoes, that stays in one place, and that breaks nothing, merges itself once its checks pass. Every other pull request waits for a person.

## Versions

A release is a tag `vMAJOR.MINOR.PATCH`. A repository refers to a full tag, never to a branch. A change that can make a passing pull request fail is a new major version.

## License

MIT. See [LICENSE](LICENSE).
