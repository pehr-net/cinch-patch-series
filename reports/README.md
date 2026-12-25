# Problem reports

Drafts of issues for upstream Cinch: a problem a maintainer can reproduce in a few lines,
offered as the problem rather than as our patch. One file per report, named for the friction
item it comes from. A draft goes upstream only when Pehr sends it, item by item, and only
after it is re-run on upstream's main of that day: a report against a fixed problem wastes a
maintainer's time.

Each draft says what was run, what happened, what was expected and the environment, with no
names of our hosts or private repositories; and at its top, outside the text that would be
sent, its status: draft, ready (re-run on main, the date), sent (the issue's address), or
withdrawn (why).

`upstream-prs.md` is not a draft: it is our reading of upstream's open pull requests against our
patches, with `upstream-prs.json` beside it for `upstream_conflicts.py`.
