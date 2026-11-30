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

I have no fix to show. Two earlier posts describe work inside the same repository, [moving a scan off the request path](/posts/cutting-firestore-reads-by-moving-a-scan-off-the-request-path/) and [splitting a task index under live writes](/posts/migrating-a-billion-elasticsearch-documents-without-stopping-writes/); this is the background they sit on.

<!-- more -->

{% asset_img cover.png Hand-resolved merge conflicts per month over twelve months in a million-line Go monolith: 1,912 of 4,036 merges, 47.4% for the year, with the two months after the file split highlighted %}

## Where the conflicts come from

A few files are wired into every feature. Routes, constants, service singletons, Redis keys and script commands each live in one file, and every feature appends to them; every SDK bump edits `go.mod` and `go.sum`. The table lists the files that needed a manual resolution most often in the window.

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

Five of these are registries: thirty people appending to the same list, not two people editing the same function, and git cannot merge two appends to one place. The two controllers and the service are the largest files. `go.mod` is there on its own: about 820 changes in the window, because the shared SDKs are bumped by commit rather than by release.

By git's [combined diff](https://git-scm.com/docs/diff-format#_combined_diff_format), 1,912 of the 4,036 merges, 47.4%, carried a hand resolution, and that is a lower bound: a resolution that takes one side whole leaves no trace. The monthly rate stayed between 40% and 56% all year.

## The release flow that absorbs it

Conflicts get resolved on the feature branch, before integration: 56% of the roughly 2,800 merges that pull a trunk into a feature branch conflicted, against 28% of the merges that land on the trunks. The person who pays is the one who owns the branch, and four accounts resolved 1,014 of the 1,912.

The three trunks move together. The same 1,175 merge commits sit on `release`, `pre` and `develop`, 95% of the release merges, because someone pushes `develop` forward to `pre` and `release` by hand. Our release path takes one feature branch through them in order, and each step waits for a test pass:

```text
              ┌──▶ develop  (test)
feature ──────┼──▶ pre      (staging)
              └──▶ release ─▶ tag ─▶ deploy
```

The history matches it: for 196 of the last 200 feature branches that reached `release`, the tip is also reachable from `develop` and `pre`, and a feature branch lives a median of about half a day from fork to release.

Tags set the cadence: about 500 in under four months, four a day, 78% annotated, a median of 33 seconds after the commit they point at, which is what a person tagging after the merge looks like. The message is the release record: which service to deploy, which model to publish, or a note that the branch was cut from the live tag.

Two ways around the path are routine. More than a quarter of the commits on each trunk's first-parent line are direct pushes rather than merges, 474 on `release` in the year. And 53 of the 498 tags point outside the `release` chain, some with a message saying the branch was cut from the live tag; that hotfix path never passes `develop` or `pre`.

Fifteen process roles, 98 cron jobs and the scripts write to the same repository layer, and two sibling services write three of the same Firestore collections through a shared SDK, which is another post. Read alone, the cadence is a success story; read next to that, it is a compatibility window: a change to a shared model is live within hours, while everything else keeps reading and writing the same data through the definitions it was built with. The cadence does not cause the coupling; it removes every buffer that would hide it.

## What the year changed

Nothing I found in the history was aimed at the conflict rate itself; the changes the year brought had other reasons, and the conflict rate is a side observation each time.

The biggest change to the code's shape was for tooling: on 2026-10-19 a command split the 32 largest Go files into 82 files in the same package, about 300,000 lines, so that the IDE could index them and agents could read them whole. The conflict rate stayed put, 49% in October and 43% in November, inside the year's band: no effect is visible yet. That fits: the chunks share a package, and routes, constants, accessors and keys are still appended to the same files.

Every guardrail in the history arrived after the problem it guards: the Firestore dry-run rule for scripts came long after most of the scripts, and the production write restriction on a Firestore CLI came in August because the client-side check in front of it could be bypassed by calling the CLI directly.

## What agents change

Agents write a growing share of the commits: the two-field commit format the agent workflow brought in June covers 4% of that month's commits and 28% to 39% from August on. Changes widened with it: commits touching five or more files went from 6 to 7% through July to 32% by November. Merges fell from about 500 a month in April to about 150 in November while commits held near 800, so the same conflict rate now lands on fewer, wider changes.

The rate did not move, and I do not think that is the lesson. The lesson is what agents did with the shape they found: they appended to the same lists, and the first structure built for them, a knowledge index with a hook that requires a document before a change, has conflicted about sixty times since it arrived in August. An agent learns a repository by its pattern and extends it; when the pattern is a constant, a route, an accessor, a key and a switch case, that is what every session does all day.

That changes the arithmetic of the lists. The append rate used to be bounded by headcount: eighty people, about 1,900 interruptions a year. One engineer with agents is worth roughly n engineers of that rhythm, so the append rate is bounded by review and release capacity instead, and the lists fill n times faster. So for a system agents will code from the start, I would design the append points before the features: every place a feature wants to add itself should be generated or discovered rather than hand-edited, so a feature is a new file, never an edit to a shared list. The [contract-generated platform](/posts/scaling-four-engineers-to-eighteen-go-services-with-generated-contracts/) in an earlier post worked this way. And the size budget has to assume the n: a structure that carried eighty people's appends will not carry the same appends concentrated in a few people with agents.

## What is still open

The gates are in the environments, not in the repository. The only CI job is an AI review with a 32-item Go checklist, allowed to fail; the build and the deploy run in Jenkins, started by hand after the tag, and nothing in the repository says whether that job runs the tests. The hotfix path and the direct pushes go around the environments.

The history gives a rough proxy for what one conflict costs: the gap between the later parent and the merge, a median of 12 minutes for a hand-resolved merge against 4 for a clean one, and over an hour for a quarter. So the cost is about 1,900 interruptions a year, most of them minutes long, one in four running past an hour.

Reading this history left me with two reactions. I respect what the release process does: three or four releases a day from a codebase where half the merges need a human is process doing real work. And I think it pays for that with people: the 1,014 conflicts four accounts resolved in a year are time no dashboard shows, and the fixes so far make the code easier to read without making it easier to change. For this repository I still do not know what the right first move is, and splitting more files would not be it. For the next one, I would start from where a feature is allowed to add itself.

## How the numbers were obtained

```bash
# measured on the release branch as of 2026-11-27. The repository moves daily and a
# bare --since date takes the current clock time, so a rerun lands a few commits off;
# the exact value behind each figure in the text is at the end of its line.
cd <path to the repository>
git rev-list --count HEAD                                    # 96,181 commits
git shortlog -sn HEAD | wc -l                                # 81 authors
git ls-files '*.go' | grep -v _test.go | xargs cat | wc -l   # 1,268,475 non-test lines
git ls-files '*_test.go' | xargs cat | wc -l                 # 110,798 test lines, 8.0%
git log --since=2025-11-27 --merges --format=%H | wc -l      # 4,036 merges in the window
git log --since=2025-11-27 --format=%H -- go.mod | wc -l       # 816 go.mod changes
# the fifteen process roles and 98 cron jobs were counted from the source tree, not git

# merges with a manual resolution: the combined diff lists a file only when the
# result differs from both parents, so a one-sided resolution leaves no entry
for m in $(git log --since=2025-11-27 --merges --format=%H); do
  [ -n "$(git diff-tree --cc -r --name-only --no-commit-id $m)" ] && echo $m
done > /tmp/conflicted.txt; wc -l < /tmp/conflicted.txt    # 1,912, 47.4%
# the same count by month, conflicted merges then all merges, Dec 2025 .. Nov 2026
# (the first line is the partial month the window starts in):
#   271/613 335/753 107/240 213/384 250/507 110/198 121/243 131/254 85/214 103/233 92/186 64/150
git log --since=2025-11-27 --merges --format='%H %cd' --date=format:%Y-%m | while read h m; do
  [ -n "$(git diff-tree --cc -r --name-only --no-commit-id $h)" ] && echo $m; done | sort | uniq -c
git log --since=2025-11-27 --merges --format=%cd --date=format:%Y-%m | sort | uniq -c
# who resolved them: the author of each conflicted merge commit
git log --no-walk --format=%an $(cat /tmp/conflicted.txt) | sort | uniq -c | sort -rn | head -4   # 460, 295, 140, 119: 1,014 of 1,912
# trunk merges against feature-branch merges: a merge on any trunk's first-parent
# line is a trunk merge, any other merge in the window is a feature pulling a trunk in
for b in release pre develop; do git log --since=2025-11-27 --first-parent --merges --format=%H origin/$b; done | sort -u > /tmp/trunk.txt
git log --since=2025-11-27 --merges --format=%H | sort > /tmp/all.txt
comm -12 /tmp/all.txt /tmp/trunk.txt > /tmp/trunk-merges.txt; wc -l < /tmp/trunk-merges.txt          # 1,244 trunk merges, 28% conflicted
comm -23 /tmp/all.txt /tmp/trunk.txt > /tmp/feature-merges.txt; wc -l < /tmp/feature-merges.txt     # 2,792 feature-branch merges, 56% conflicted
comm -12 <(sort /tmp/trunk-merges.txt) <(sort /tmp/conflicted.txt) | wc -l; comm -12 <(sort /tmp/feature-merges.txt) <(sort /tmp/conflicted.txt) | wc -l   # the conflicted share of each: 336, 1,578

# the merges on the first-parent chain of all three trunks, same window
for b in release pre develop; do
  git log --since=2025-11-27 --first-parent --merges --format=%H origin/$b | sort > /tmp/$b.txt
done
comm -12 /tmp/release.txt /tmp/pre.txt | comm -12 - /tmp/develop.txt | wc -l   # 1,175, 95% of release merges

# the tip each of the last 200 release merges brought in, reachable from develop and pre
for t in $(git log --first-parent --merges -200 --format=%P origin/release | awk '{print $2}'); do
  git merge-base --is-ancestor $t origin/develop && \
  git merge-base --is-ancestor $t origin/pre && echo ok
done | wc -l                                                # 196 of 200
# fork-to-release lifetime of those branches in hours: the tip's commit time minus
# the merge-base's, median
git log --first-parent --merges -200 --format='%P' origin/release | while read a b; do
  echo $(( ($(git log -1 --format=%ct $b) - $(git log -1 --format=%ct $(git merge-base $a $b))) / 3600 ))
done | sort -n | awk '{a[NR]=$1} END{print a[int(NR/2)]}'    # 12 hours

# direct pushes: non-merge commits on a trunk's first-parent line
git log --since=2025-11-27 --first-parent --format=%H origin/release | wc -l                     # 1,708
git log --since=2025-11-27 --first-parent --format='%H %P' origin/release | awk 'NF==2' | wc -l  # 474 direct pushes, 28%

# tags from 2026-08-01 to 11-27: count, annotated share, seconds after the target
# commit, and whether the target is on the release chain
git for-each-ref --format='%(creatordate:short)|%(taggerdate:unix)|%(*objectname)|%(objectname)|%(contents:subject)' refs/tags/v* | awk -F'|' '$1>="2026-08-01" && $1<="2026-11-27"' > /tmp/tags.txt
wc -l < /tmp/tags.txt                                        # 498 tags in 116 days, 4.3 a day
awk -F'|' '$2!=""' /tmp/tags.txt | wc -l                    # 390 annotated, 78%
while IFS='|' read d t peeled obj s; do [ -n "$t" ] && echo $(( t - $(git log -1 --format=%ct ${peeled:-$obj}) )); done < /tmp/tags.txt | sort -n | awk '{a[NR]=$1} END{print a[int(NR/2)]}'
                                                             # 33 seconds between tag and target commit
while IFS='|' read d t peeled obj s; do git merge-base --is-ancestor ${peeled:-$obj} origin/release || echo off; done < /tmp/tags.txt | wc -l
                                                             # 53 off the release chain; 8 of their messages say cut from a live tag

# open-time proxy: merge commit time minus the later parent's committer time, an
# upper bound on the resolution time
git rev-list HEAD --format='%H %ct' | awk 'NF==2 && length($1)==40' > /tmp/ct.txt
git log --since=2025-11-27 --merges --format='%H %P %ct' | awk 'NR==FNR{ct[$1]=$2; next} NF==4{a=ct[$2]; b=ct[$3]; print $1, $4-(a>b?a:b)}' /tmp/ct.txt - > /tmp/open.txt
for k in clean hand; do
  awk -v k=$k 'NR==FNR{c[$1]=1; next} ((($1 in c)?"hand":"clean")==k){print $2}' /tmp/conflicted.txt /tmp/open.txt | sort -n > /tmp/$k.txt
  awk -v k=$k '{a[NR]=$1; if ($1>3600) h++} END{printf "%s: median %d min, over an hour %d%%\n", k, int(a[int(NR/2)]/60+0.5), int(100*h/NR+0.5)}' /tmp/$k.txt
done                                                           # clean 4 min and 13%, hand-resolved 12 min and 26%

# the file split: the files it added or renamed, and their lines at that commit
c=$(git log --format=%H --grep=大文件分片 -1)
git show --name-status --format= $c | awk -F'\t' '$1 ~ /^A/{print $2} $1 ~ /^R/{print $3}' | wc -l   # 82 files
git show --name-status --format= $c | awk -F'\t' '$1 ~ /^A/{print $2} $1 ~ /^R/{print $3}' | while read f; do git show $c:"$f" | wc -l; done | awk '{s+=$1} END{print s}'   # about 297,000 lines, 23% of the Go code

# agent-era shape by month, non-merge commits since June 2026: share in the two-field
# format (4% in June, 19% in July, 28-39% from August) and share touching five or more
# files (6-7% through July, 12% in August, 32% by November); merges per month since March
git log --no-merges --since=2026-06-01 --format='%ad|%s' --date=format:%Y-%m | awk -F'|' '{t[$1]++; if ($2 ~ /^C:/) a[$1]++} END {for (m in t) printf "%s %d/%d\n", m, a[m]+0, t[m]}' | sort
git log --no-merges --since=2026-06-01 --format='@@%H %ad' --date=format:%Y-%m --name-only | awk '/^@@/{if(n){t[m]++; if(c>=5)w[m]++}; m=$2; n++; c=0; next} NF{c++} END{for (k in t) printf "%s %d/%d\n", k, w[k]+0, t[k]}' | sort
git log --merges --since=2026-03-01 --format=%cd --date=format:%Y-%m | sort | uniq -c   # 507 in April, 165 in November

# conflicts that touched the agent knowledge index since it arrived (.claude/, 2026-08-14)
for m in $(git log --since=2026-08-14 --merges --format=%H); do
  git diff-tree --cc -r --name-only --no-commit-id $m | grep -q '^\.claude/' && echo x
done | wc -l                                                # 60
```
