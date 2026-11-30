---
title: A Year of Merge Conflicts in a Million-Line Go Monolith
date: 2026-11-28 12:00:00
categories:
  - Essays
tags:
  - monolith
  - release-process
  - go
  - ci
  - series:monolith
description: "Twelve months of history from a million-line Go monolith: 47% of merges carried a hand-resolved conflict, the release flow absorbs it, and a file split left the rate unchanged."
seo_image: cover.png
---

Over the twelve months to November 2026, 4,036 merges landed in the backend repository I work in, and 1,912 of them carried a conflict that someone resolved by hand. The repository is a single Go module: one binary that runs as fifteen process roles, about 1.3 million non-test lines, about 96,000 commits from about eighty people since March 2023.

Every number comes from the git history; the commands are at the end. What I found is that our release flow absorbs the cost, and that is why the structure has never had to change.

This post records what the history says, what changed around it, what agents change, and what is still open. I have no fix to show. Two earlier posts describe work inside the same repository, [moving a scan off the request path](/posts/cutting-firestore-reads-by-moving-a-scan-off-the-request-path/) and [splitting a task index under live writes](/posts/migrating-a-billion-elasticsearch-documents-without-stopping-writes/); this is the background they sit on.

<!-- more -->

{% asset_img cover.png Hand-resolved merge conflicts per month over twelve months in a million-line Go monolith: 1,912 of 4,036 merges, 47.4% for the year, with the two months after the file split highlighted %}

## Where the conflicts come from

A few files are wired into every feature. Routes, constants, service singletons, Redis keys and script commands each live in one file, and every feature appends to them; every SDK bump edits `go.mod` and `go.sum`.

That structure decides where the conflicts are. The table lists the files that needed a manual resolution most often in the twelve-month window.

| File | Conflicted merges | Authors | What it is |
| --- | --- | --- | --- |
| A 20,000-line controller | 476 | 27 | Feed assembly, one file |
| `consts.go` | 306 | 29 | Constants appended by everyone |
| Route registration (`api.go`) | 282 | 30 | 1,500-odd routes in one file |
| `go.mod` / `go.sum` | 258 / 246 | 22 | Shared SDK versions overwritten |
| `singleton.go` | 226 | 30 | About 350 accessors appended by everyone |
| Another 20,000-line controller | 188 | 20 | Task flows, one file |
| A 14,000-line service | 178 | 23 | Task flows, one file |
| Redis key registry | 103 | — | Keys appended by everyone |
| Script runner's command switch | 70 | 24 | One case per script |

Five of these are registries: thirty people appending to the same list, not two people editing the same function. Git cannot merge two appends to the same place in a file, so a person does it. The two controllers and the service are the largest files, touched by 20 to 27 authors each. `go.mod` is there on its own: it changed about 820 times in the window, more than twice a day, because the shared SDKs are bumped by commit rather than by release.

By git's [combined diff](https://git-scm.com/docs/diff-format#_combined_diff_format), which shows a file only when the merge result differs from both parents, 1,912 of the 4,036 merges, 47.4%, carried a hand resolution; the true number is higher, because a resolution that takes one side whole leaves no trace. The monthly rate stayed between 40% and 56% all year.

## Where the conflicts get resolved

Conflicts get resolved before integration. Of the roughly 2,800 merges made on feature branches to pull `develop`, `pre` or `release` in, 56% carried a conflict. The merges that land on the three trunks conflicted at 28%. The person who pays is the one who owns the branch, and the payment is concentrated: four accounts resolved 1,014 of the 1,912 conflicted merges, one account 460.

The three trunks move together. The same 1,175 merge commits sit on `release`, `pre` and `develop`, 95% of the release merges, which means the branches are moved to a common commit rather than merged separately: someone pushes `develop` forward to `pre` and `release` by hand. A commit that reaches `develop` reaches `release` the same day 99% of the time.

## The release flow that absorbs it

Our release path is feature → `develop` for test → feature → `pre` for staging → feature → `release` → tag → deploy, and the history matches it: for 196 of the last 200 feature branches that reached `release`, the tip is also reachable from `develop` and `pre`. A feature branch lives a median of 0.7 days from fork to release, and 87% are released the day of their last commit.

Tags set the cadence: about 400 in under four months, three or four a day, most annotated within seconds of the release commit, which is what a person tagging after the merge looks like. The tag message is the release record: which service to deploy, which model to publish, or a note that the branch was cut from the live tag.

Two ways around the path are routine. About 14% of the commits on each trunk are direct pushes rather than merges. And 22% of tags point outside the `release` chain, with messages saying the branch was cut from the live tag; that hotfix path never passes `develop` or `pre`.

Fifteen process roles, 98 cron jobs and the scripts all write to the same repository layer, and two sibling services write three of the same Firestore collections through a shared SDK, which is another post. Read alone, the cadence above is a success story. Read next to that, it is a compatibility window: a change to a shared model is written, merged, built and live within hours, while the cron jobs, the scripts and a sibling service keep reading and writing the same data through the definitions they were built with. The cadence does not cause the coupling; it removes every buffer that would hide it.

## What the year changed

Nothing I found in the history was aimed at the conflict rate itself; the changes the year brought had other reasons, and the conflict rate is a side observation each time.

### Splitting the largest files

The biggest change to the code's shape in the window was for tooling. On 2026-10-19 a command split the 32 largest Go files, each between 5,000 and 20,000 lines, into 82 files in the same package, about 300,000 lines in all, so that the IDE could index them and agents could read them whole.

The conflict rate stayed where it was: October closed at 49%, November at 43%, both inside the year's 40–56% band. One month cannot separate a small effect from noise, so what I can say is that no effect is visible. That fits the diagnosis: the chunks share a package, and routes, constants, accessors and keys are still appended to the same files.

### Rules written after the fact

Every guardrail in the history arrived after the problem it guards. Scripts that write to Firestore got a dry-run rule long after most of them were written. A CLI that runs Firestore operations got a production write restriction on 2026-08-20, because the client-side check in front of it could be bypassed by calling the CLI directly; a bulk import gained a `dry_run` flag the next day.

## What agents change

Agents write a growing share of the commits. A two-field commit format that the agent workflow brought in June covers 4% of that month's commits, 19% in July, and from August on between 28% and 39%. Changes also widened: 6 to 7% of commits touched five or more files from 2025 through July, 12% in August, 16% in September, 32% by November. Monthly commits held near 800 while merges fell from about 380 in March to 150 in November, so the same conflict rate now lands on fewer, wider changes, and the hand-resolved merges fell from 213 a month to 64.

The rate itself did not move, and I do not think that is the lesson. The lesson is what agents did with the shape they found: they appended to the same lists, and the first structure built for them, a knowledge index with a hook that requires a document before a change, conflicted 59 times in its first weeks. An agent learns a repository by its pattern and extends it. When the pattern is a constant, a route, an accessor, a key and a switch case, that is what every agent session does all day.

That changes the arithmetic of the lists. In the old rhythm the append rate was bounded by headcount: eighty people, 4,036 merges, about 1,900 interruptions a year. One engineer with agents is worth roughly n engineers of that rhythm, so the append rate is bounded by review and release capacity instead, and the lists fill n times faster. The cost of one append stays small; the number of appends is what a structure has to be sized for.

So for a system that agents will code from the start, I would design the append points before the features. Every place a new feature wants to add itself, the route table, the constants, the accessors, the key registry, the command switch, should be generated or discovered rather than hand-edited, so that a feature is a new file and never an edit to a shared list. The [contract-generated platform](/posts/scaling-four-engineers-to-eighteen-go-services-with-generated-contracts/) in an earlier post worked this way: the contract and the generated tree constrained what the agents produced, and the one hand-claimed registry was a service ID.

The size budget has to assume the n: a structure that carried eighty people's appends will not carry the same appends concentrated in a few people with agents.

## What is still open

Nothing in the history changes the append pattern: a feature still edits the same files as every other feature, and the split was for tooling and left that alone.

The gates are in the environments, not in the repository. The only CI job is an AI review with a 32-item Go checklist, allowed to fail. The build and the deploy run in Jenkins, started by hand after the tag, and nothing in the repository says whether that job runs the tests; tests are 8% of the lines. The hotfix path and the direct pushes are the two ways around the environments, and both are routine.

The history gives a rough proxy for what one conflict costs: the gap between the later parent commit and the merge commit, a median of 12 minutes for a hand-resolved merge against 4 for a clean one, and more than an hour for a quarter of them. So the cost is about 1,900 interruptions a year, most of them minutes long, one in four running past an hour.

Reading this history left me with two reactions. I respect what the release process does: three or four releases a day from a codebase where half the merges need a human, with three branch heads on the same commit most days, is process doing real work. And I think the process pays for it with people. The 1,014 conflicts four accounts resolved in a year are time no dashboard shows, cut into pieces too small to track, and the fixes so far make the code easier to read without making it easier to change. For this repository I still do not know what the right first move is, and splitting more files would not be it. For the next one, I would start from where a feature is allowed to add itself.

## Numbers

- 96,181 commits from 2023-03-08 to 2026-11-27, 81 authors.
- 1,268,475 non-test Go lines in 3,693 files; tests 110,798 lines in 697 files, 8.0% of the lines.
- One binary, 15 process roles. Route registration in one 2,827-line `Init`, 3,199 POST registrations of 3,338. Singleton file 3,426 lines, 349 accessors; `boot` imported by 542 files.
- Merges in the window: 4,036. With a manual resolution: 1,912 (47.4%, lower bound). Monthly rate 40%–56%; by month, Dec 2025 to Nov 2026: 44, 44, 45, 55, 49, 56, 50, 52, 40, 44, 49, 43.
- Merge open time (upper bound): clean median 4 min; hand-resolved median 12 min, p90 10.4 h; open for more than an hour 26% vs 13%.
- Feature-branch sync merges: 2,792, 56% conflicted. Trunk merges: 28%.
- 1,175 merges on the first-parent chain of all three trunks, 95% of release merges; `develop` to `release` same day 99%.
- Direct pushes: about 14% of first-parent commits on each trunk, 472 on `release` in a year.
- `go.mod` changed 816 times in the window, about twice a day; the shared SDKs are bumped by commit, as pseudo-versions, rather than by release.
- Feature branch lifetime: median 0.7 days; 87% released the day of the last commit; 196 of the last 200 release tips reachable from `develop` and `pre`.
- Tags: about 400 `v*` in 117 days, 3.4 a day; 84% annotated, about 30 seconds after the commit; 78% on the `release` chain, 22% off it.
- Conflict resolution: one account 460, the top four 1,014 of 1,912.
- Scripts: 276 in the main module, 43 write to Firestore, 14 to Elasticsearch, 16 have a dry-run flag.
- File split: 32 files into 82, 298,776 lines, 23.5% of the Go code; conflict rate 49% in October, 43% in November.
- Agent era: two-field commit format 4% of commits in June 2026, 19% in July, 28%–39% from August; commits touching five or more files 6%–7% from 2025 through July 2026, 12% in August, 16% in September, 27% in October, 32% in November.
- Volume in the agent era: commits a month 770–890 since June 2026; merges 384 in March, 150 in November; hand-resolved merges 213 in March, 64 in November; knowledge index of 133 documents, conflicted in 59 merges.

## How the numbers were obtained

```bash
# measured on the release branch as of 2026-11-27; the repository moves
# daily, and a bare --since date takes the current clock time as its boundary,
# so a rerun lands a few merges off
cd <path to the repository>
git rev-list --count HEAD                                    # 96,181
git shortlog -sn HEAD | wc -l                                # 81 names
git ls-files '*.go' | grep -v _test.go | xargs cat | wc -l   # 1,268,475
git log --since=2025-11-27 --merges --format=%H | wc -l      # 4,036
git log --since=2025-11-27 --format=%H -- go.mod | wc -l       # 816

# merges in the window with a manual resolution: the combined diff lists a
# file only when the merge result differs from both parents, so a resolution
# that took one side whole leaves no entry (lower bound)
n=0; for m in $(git log --since=2025-11-27 --merges --format=%H); do
  [ -n "$(git diff-tree --cc -r --name-only --no-commit-id $m)" ] && n=$((n+1))
done; echo $n                                                # 1,912

# merges on the first-parent chain of all three trunks, same window
for b in release pre develop; do
  git log --since=2025-11-27 --first-parent --merges --format=%H origin/$b | sort > /tmp/$b.txt
done
comm -12 /tmp/release.txt /tmp/pre.txt | comm -12 - /tmp/develop.txt | wc -l   # 1,175

# the branch tip each of the last 200 release merges brought in, reachable
# from develop and pre
for t in $(git log --first-parent --merges -200 --format=%P origin/release | awk '{print $2}'); do
  git merge-base --is-ancestor $t origin/develop && \
  git merge-base --is-ancestor $t origin/pre && echo ok
done | wc -l                                                # 196 of 200

# open-time proxy: merge commit time minus the later parent's committer time, in
# seconds; an upper bound on the resolution time (median 4 min clean, 12 min with
# a hand resolution). Bucket the same merge list by committer month for the chart.
git rev-list HEAD --format='%H %ct' | awk 'NF==2 && length($1)==40' > /tmp/ct.txt
git log --since=2025-11-27 --merges --format='%H %P %ct' | while read h p1 p2 t; do
  a=$(awk -v k=$p1 '$1==k{print $2}' /tmp/ct.txt); b=$(awk -v k=$p2 '$1==k{print $2}' /tmp/ct.txt)
  echo "$h $(( t - (a > b ? a : b) ))"
done

# agent-era shape, non-merge commits by month: share in the two-field format
# (subject starts with "C:", 4% in June 2026, 19% in July, 28-39% from August) and
# share touching five or more files (6-7% through July, 12% in August, 32% by November)
git log --no-merges --since=2026-06-01 --format='%ad|%s' --date=format:%Y-%m | awk -F'|' '{t[$1]++; if ($2 ~ /^C:/) a[$1]++} END {for (m in t) printf "%s %d/%d\n", m, a[m]+0, t[m]}' | sort
git log --no-merges --since=2026-06-01 --format='@@%H %ad' --date=format:%Y-%m --name-only | awk '/^@@/{if(n){t[m]++; if(c>=5)w[m]++}; m=$2; n++; c=0; next} NF{c++} END{for (k in t) printf "%s %d/%d\n", k, w[k]+0, t[k]}' | sort

# tags: creation time, tagger time, object type, target commit
git for-each-ref --format='%(creatordate:iso) %(taggerdate:iso) %(objecttype) %(*objectname)' refs/tags/v*
```
