# gate-kit

Shared checks and templates for how a change reaches a repository's default branch: its commits, its pull request, and its merge. A repository that uses the kit refers to a tagged version of it, so every repository runs the same check, and a change to a check reaches each one when that repository moves to the new tag.

The kit belongs to no single project. Its checks hold rules that are the same everywhere. What is specific to one repository stays in that repository.

## What the kit holds

- **Checks**, which a repository runs by reference, from its CI or from pre-commit, at a version tag of this repository.
- **Templates**, which a repository copies once and then owns, such as a contributing guide's sections or a workflow file to adapt.

## Planned first pieces

None of these exists yet. Each will come from the scripts of [pybvh](https://github.com/VictorS-67/pybvh), which becomes the kit's first user and stops keeping its own copies.

- **A pull request check**: the body has the sections the repository asks for, and the labels it requires.
- **A commit message check**: each commit's subject follows the repository's style.
- **A merge door**: a pull request that a revert undoes, that stays in one place, and that breaks nothing, merges itself once its checks pass. Every other pull request waits for a person.

Each check reads a small file in the repository that uses it, for the rules that differ from one repository to the next.

## Versions

A release is a tag `vMAJOR.MINOR.PATCH`. A repository refers to a full tag, never to a branch. A change that can make a passing pull request fail is a new major version.

## License

MIT. See [LICENSE](LICENSE).
