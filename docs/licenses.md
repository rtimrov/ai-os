# Licenses and publication rights

## This candidate

`LICENSE` is the MIT grant for this tree. The copyright line names `rtimrov`.

The packaged note templates were generalized from the operator's private vault. They contain no client notes. On 2026-12-07 the owner confirmed that those templates are included in the MIT grant.

The synthetic vault under `examples/demo-vault/` uses fictional organizations. It was written for this candidate and is covered by the same grant.

The owner created https://github.com/rtimrov/ai-os and approved publishing this commit there. A GitHub Release and a public tag are still separate decisions.

## Dependencies

The core package declares no runtime dependencies.

The optional Telegram extra is not vendored:

| Package | Constraint | License |
| --- | --- | --- |
| python-telegram-bot | `~=21.6` | LGPLv3 |
| python-dotenv | `~=1.0` | BSD-3-Clause |

Installing the extra downloads those packages from PyPI. This repository does not copy their source. An operator who distributes a bundle that includes `python-telegram-bot` has to comply with LGPLv3 for that library. The core wheel does not include it. That obligation is on the redistributor of such a bundle, not on this source tree.

## Provenance

This tree was written as a public candidate. It does not contain the private vault's history, client notes, deployment files, or credentials. `scripts/scan_secrets.py` rejects known credential shapes and the private repository path.

## Confirmed for this commit

- MIT covers the candidate code, the workflow contracts, the packaged templates, and the synthetic demo.
- https://github.com/rtimrov/ai-os is the public remote. The owner approved publishing this commit to `main`.
- The private vault's history was not the source of the commit.

## Still the owner's decision

- Permission to create a GitHub Release or a public tag.
