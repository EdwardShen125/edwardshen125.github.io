#!/usr/bin/env bash
# Commands behind the figures in the essay (snapshot: release branch, 2026-11-27). Kept out
# of the post; a rerun lands a few commits off the values in the comments. Run from the
# repository root. Not executed as a whole: the "cd <path>" line and the per-loop
# timing are meant to be copy-pasted one block at a time.
# measured on the release branch as of 2026-11-27. The repository moves daily and a
# bare --since date takes the current clock time, so a rerun lands a few commits off;
# the exact value behind each figure in the text is at the end of its line.
cd <path to the repository>
git rev-list --count HEAD                                    # 96,181 commits
git shortlog -sn HEAD | wc -l                                # 81 authors
git ls-files '*.go' | grep -v _test.go | xargs cat | wc -l   # 1,268,475 non-test lines
git ls-files '*_test.go' | xargs cat | wc -l                 # 110,798 test lines, 8.0%
git log --since=2025-11-27 --merges --format=%H | wc -l      # 4,036 merges in the window
# the fifteen process roles and the 98 cron jobs in the figure were counted from the source tree, not git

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
comm -12 /tmp/all.txt /tmp/trunk.txt > /tmp/trunk-merges.txt; wc -l < /tmp/trunk-merges.txt          # 1,244 trunk merges
comm -23 /tmp/all.txt /tmp/trunk.txt > /tmp/feature-merges.txt; wc -l < /tmp/feature-merges.txt     # 2,792 feature-branch merges
comm -12 <(sort /tmp/trunk-merges.txt) <(sort /tmp/conflicted.txt) | wc -l; comm -12 <(sort /tmp/feature-merges.txt) <(sort /tmp/conflicted.txt) | wc -l   # conflicted in each: 336, 1,578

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

# direct pushes: non-merge commits on the release branch's first-parent line
git log --since=2025-11-27 --first-parent --format='%H %P' origin/release | awk 'NF==2' | wc -l  # 474 direct pushes, 28%

# tags from 2026-08-01 to 11-27: how many, and whether the target is on the release chain
git for-each-ref --format='%(creatordate:short)|%(taggerdate:unix)|%(*objectname)|%(objectname)|%(contents:subject)' refs/tags/v* | awk -F'|' '$1>="2026-08-01" && $1<="2026-11-27"' > /tmp/tags.txt
wc -l < /tmp/tags.txt                                        # 498 tags in 116 days, 4.3 a day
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
# format (28-39% from August) and share touching five or more files (6-7% through July,
# 32% by November)
git log --no-merges --since=2026-06-01 --format='%ad|%s' --date=format:%Y-%m | awk -F'|' '{t[$1]++; if ($2 ~ /^C:/) a[$1]++} END {for (m in t) printf "%s %d/%d\n", m, a[m]+0, t[m]}' | sort
git log --no-merges --since=2026-06-01 --format='@@%H %ad' --date=format:%Y-%m --name-only | awk '/^@@/{if(n){t[m]++; if(c>=5)w[m]++}; m=$2; n++; c=0; next} NF{c++} END{for (k in t) printf "%s %d/%d\n", k, w[k]+0, t[k]}' | sort
