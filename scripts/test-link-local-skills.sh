#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
link_script="$repo_root/scripts/link-local-skills.sh"
skill_source_dir="$repo_root/skills"
test_root="$(mktemp -d "${TMPDIR:-/tmp}/link-local-skills-test.XXXXXX")"
test_root="$(cd -P -- "$test_root" && pwd -P)"

cleanup() {
  rm -rf -- "$test_root"
}
trap cleanup EXIT

fail() {
  printf 'FAIL: %s\n' "$1" >&2
  exit 1
}

same_root="$test_root/same-root"
mkdir -p "$same_root"
ln -s "$skill_source_dir/removed-skill" "$same_root/stale-skill"

if LOCAL_SKILL_ROOT="$same_root" \
  CODEX_SKILL_ROOT="$same_root/." \
  "$link_script" >"$test_root/same-root.out" 2>&1; then
  fail 'path aliases resolving to the same root were accepted'
fi

grep -Fq 'Skill roots must resolve to different directories' \
  "$test_root/same-root.out" || fail 'same-root failure did not explain the conflict'
[ -L "$same_root/stale-skill" ] || fail 'same-root rejection removed an existing skill link'
[ ! -e "$same_root/git-commit-helper" ] || fail 'same-root rejection created a skill link'

aliased_local_real="$test_root/aliased-local-real"
aliased_local_root="$test_root/aliased-local-root"
aliased_codex_root="$test_root/aliased-codex-root"
mkdir -p "$aliased_local_real" "$aliased_codex_root"
ln -s "$aliased_local_real" "$aliased_local_root"
ln -s "$skill_source_dir/removed-skill" "$aliased_local_real/removed-skill"
ln -s "$aliased_local_root/removed-skill" "$aliased_codex_root/stale-skill"

LOCAL_SKILL_ROOT="$aliased_local_root" \
  CODEX_SKILL_ROOT="$aliased_codex_root" \
  "$link_script" >"$test_root/aliased-local-root.out"

[ ! -L "$aliased_codex_root/stale-skill" ] || \
  fail 'aliased local root left a stale Codex link behind'
[ "$(readlink "$aliased_codex_root/git-commit-helper")" = \
  "$aliased_local_real/git-commit-helper" ] || \
    fail 'Codex link did not canonicalize the configured local root path'

relative_work="$test_root/relative-work"
mkdir -p "$relative_work"
(
  cd "$relative_work"
  LOCAL_SKILL_ROOT="relative-local" \
    CODEX_SKILL_ROOT="relative-codex" \
    "$link_script" >"$test_root/relative-roots.out"
)

relative_local="$relative_work/relative-local"
relative_codex="$relative_work/relative-codex"
[ -e "$relative_codex/git-commit-helper/SKILL.md" ] || \
  fail 'relative roots produced a broken second-hop Codex link'
[ "$(readlink "$relative_codex/git-commit-helper")" = \
  "$relative_local/git-commit-helper" ] || \
    fail 'relative roots were not canonicalized before linking'

fixture_source="$test_root/fixture-source"
first_skill='active-a'
last_skill='active-z'
stale_skill='stale-skill'
mkdir -p "$fixture_source/$first_skill" \
  "$fixture_source/$last_skill" \
  "$fixture_source/$stale_skill"
touch "$fixture_source/$first_skill/SKILL.md" \
  "$fixture_source/$last_skill/SKILL.md"

conflict_local="$test_root/conflict-local"
conflict_codex="$test_root/conflict-codex"
mkdir -p "$conflict_local" "$conflict_codex"
ln -s "$test_root/original-local-target" "$conflict_local/$first_skill"
ln -s "$test_root/original-codex-target" "$conflict_codex/$first_skill"

stale_source_dir="$fixture_source/$stale_skill"
ln -s "$stale_source_dir" "$conflict_local/$stale_skill"
ln -s "$conflict_local/$stale_skill" "$conflict_codex/$stale_skill"
mkdir "$conflict_codex/$last_skill"

if SKILL_LINK_SOURCE_DIR="$fixture_source" \
  LOCAL_SKILL_ROOT="$conflict_local" \
  CODEX_SKILL_ROOT="$conflict_codex" \
  "$link_script" >"$test_root/conflict.out" 2>&1; then
  fail 'late non-symlink conflict was accepted'
fi

grep -Fq 'Refusing to replace non-symlink Codex skill' \
  "$test_root/conflict.out" || fail 'late conflict failure was not explained'
[ "$(readlink "$conflict_local/$first_skill")" = \
  "$test_root/original-local-target" ] || \
    fail 'late conflict partially replaced an earlier local link'
[ "$(readlink "$conflict_codex/$first_skill")" = \
  "$test_root/original-codex-target" ] || \
    fail 'late conflict partially replaced an earlier Codex link'
[ -L "$conflict_local/$stale_skill" ] || \
  fail 'late conflict partially removed a stale local link'
[ -L "$conflict_codex/$stale_skill" ] || \
  fail 'late conflict partially removed a stale Codex link'

run_fixture_linker() {
  SKILL_LINK_SOURCE_DIR="$fixture_source" \
    LOCAL_SKILL_ROOT="$conflict_local" \
    CODEX_SKILL_ROOT="$conflict_codex" \
    "$link_script" "$@" >"$test_root/takeover.out" 2>&1
}

if run_fixture_linker --take-over "$first_skill" --take-over "$last_skill"; then
  fail 'takeover allowed replacing a directory'
fi
[ -d "$conflict_codex/$last_skill" ] || fail 'takeover removed a real directory'
rmdir "$conflict_codex/$last_skill"
mkdir "$test_root/original-local-target"
ln -s ../missing-external "$conflict_codex/$last_skill"
if run_fixture_linker; then
  fail 'accepted unmanaged same-name links without explicit takeover'
fi
for conflict in "$conflict_local/$first_skill" "$conflict_codex/$first_skill" "$conflict_codex/$last_skill"; do
  grep -Fq "$conflict" "$test_root/takeover.out" || fail "missing conflict: $conflict"
done
if run_fixture_linker --take-over "$first_skill"; then
  fail 'one takeover allowed an unrelated second conflict'
fi
[ "$(readlink "$conflict_local/$first_skill")" = "$test_root/original-local-target" ] &&
  [ "$(readlink "$conflict_codex/$first_skill")" = "$test_root/original-codex-target" ] &&
  [ "$(readlink "$conflict_codex/$last_skill")" = ../missing-external ] &&
  [ -L "$conflict_local/$stale_skill" ] && [ -L "$conflict_codex/$stale_skill" ] ||
    fail 'partial takeover changed links before all conflicts were resolved'
run_fixture_linker --take-over "$first_skill" --take-over "$last_skill" ||
  fail 'explicit takeover of both names was rejected'
for name in "$first_skill" "$last_skill"; do
  [ "$(readlink "$conflict_local/$name")" = "$fixture_source/$name" ] &&
    [ "$(readlink "$conflict_codex/$name")" = "$conflict_local/$name" ] ||
      fail 'explicit takeover did not link the requested name'
done
[ -d "$test_root/original-local-target" ] || fail 'takeover touched the external target'

if run_fixture_linker --take-over || run_fixture_linker --force ||
  run_fixture_linker --take-over unknown || run_fixture_linker --take-over "../$first_skill"; then
  fail 'invalid takeover arguments were accepted'
fi

conflict_local="$test_root/managed-local"
conflict_codex="$test_root/managed-codex"
mkdir "$conflict_local" "$conflict_codex"
ln -s "../fixture-source/$first_skill" "$conflict_local/$first_skill"
ln -s "../managed-local/$first_skill" "$conflict_codex/$first_skill"
ln -s "../fixture-source/$last_skill" "$conflict_codex/$last_skill"
run_fixture_linker || fail 'relative managed links or a direct Codex link were rejected'
[ "$(readlink "$conflict_codex/$last_skill")" = "$conflict_local/$last_skill" ] ||
  fail 'direct Codex link was not migrated to two hops'

stale_local="$test_root/stale-local"
stale_codex="$test_root/stale-codex"
mkdir -p "$stale_local" "$stale_codex"
ln -s "$stale_source_dir" "$stale_local/$stale_skill"
ln -s "$stale_local/$stale_skill" "$stale_codex/$stale_skill"
unmanaged_source="$test_root/unmanaged-source"
mkdir "$unmanaged_source"
ln -s "$unmanaged_source" "$stale_local/unmanaged-skill"
ln -s "$stale_local/unmanaged-skill" "$stale_codex/unmanaged-skill"
ln -s "$stale_local/missing-skill" "$stale_codex/missing-skill"
ln -s "$test_root/missing-external-source" "$stale_local/external-skill"
ln -s "$stale_local/external-skill" "$stale_codex/external-skill"
ln -s "$fixture_source/$first_skill" \
  "$stale_local/manual-git-alias"
ln -s "$stale_local/manual-git-alias" \
  "$stale_codex/manual-git-alias"

SKILL_LINK_SOURCE_DIR="$fixture_source" \
  LOCAL_SKILL_ROOT="$stale_local" \
  CODEX_SKILL_ROOT="$stale_codex" \
  "$link_script" >"$test_root/stale-existing-directory.out"

[ ! -L "$stale_local/$stale_skill" ] || \
  fail 'source directory without SKILL.md left a stale local link behind'
[ ! -L "$stale_codex/$stale_skill" ] || \
  fail 'source directory without SKILL.md left a stale Codex link behind'
[ -L "$stale_local/unmanaged-skill" ] || \
  fail 'stale cleanup removed an unmanaged local skill link'
[ -L "$stale_codex/unmanaged-skill" ] || \
  fail 'stale cleanup removed an unmanaged Codex skill link'
[ "$(readlink "$stale_codex/missing-skill")" = "$stale_local/missing-skill" ] || \
  fail 'stale cleanup removed a Codex skill link whose ownership was unknown'
[ "$(readlink "$stale_codex/external-skill")" = "$stale_local/external-skill" ] && \
  [ "$(readlink "$stale_local/external-skill")" = "$test_root/missing-external-source" ] || \
  fail 'stale cleanup removed a dangling unmanaged skill link'
[ -L "$stale_local/manual-git-alias" ] || \
  fail 'stale cleanup removed a valid local alias to a managed skill'
[ -L "$stale_codex/manual-git-alias" ] || \
  fail 'stale cleanup removed a valid Codex alias to a managed skill'

group="$fixture_source/threejs"
group_local="$test_root/group-local"
group_codex="$test_root/group-codex"
mkdir -p "$group/threejs-a" "$group/threejs-b" "$group_local" "$group_codex"
touch "$group/threejs-a/SKILL.md" "$group/threejs-b/SKILL.md"
ln -s "$fixture_source/threejs-a" "$group_local/threejs-a"
ln -s "$group_local/threejs-a" "$group_codex/threejs-a"

SKILL_LINK_SOURCE_DIR="$fixture_source" \
  LOCAL_SKILL_ROOT="$group_local" \
  CODEX_SKILL_ROOT="$group_codex" \
  "$link_script" >"$test_root/group-links.out"

[ "$(readlink "$group_local/threejs")" = "$group" ] || fail 'missing local group link'
[ "$(readlink "$group_codex/threejs")" = "$group_local/threejs" ] || fail 'missing Codex group link'
[ -f "$group_codex/threejs/threejs-a/SKILL.md" ] || fail 'first grouped skill is not reachable'
[ -f "$group_codex/threejs/threejs-b/SKILL.md" ] || fail 'second grouped skill is not reachable'
[ ! -L "$group_local/threejs-a" ] && [ ! -L "$group_codex/threejs-a" ] || \
  fail 'old links to an individual grouped skill were kept'
grep -Fq "Linked 4 skills into $group_codex via $group_local" \
  "$test_root/group-links.out" || fail 'group members were not counted individually'

local_root="$test_root/local-root"
codex_root="$test_root/codex-root"
LOCAL_SKILL_ROOT="$local_root" \
  CODEX_SKILL_ROOT="$codex_root" \
  "$link_script" >"$test_root/distinct-roots.out"

expected_count=0
for skill_dir in "$skill_source_dir"/*; do
  [ -d "$skill_dir" ] || continue
  skill_name="$(basename "$skill_dir")"
  skill_count=0
  for skill_file in "$skill_dir/SKILL.md" "$skill_dir"/*/SKILL.md; do
    [ -f "$skill_file" ] || continue
    member_path="${skill_file#"$skill_dir"/}"
    [ -f "$codex_root/$skill_name/$member_path" ] || fail "missing skill file for $skill_name/$member_path"
    skill_count=$((skill_count + 1))
  done
  [ "$skill_count" -gt 0 ] || continue

  [ -L "$local_root/$skill_name" ] || fail "missing local link for $skill_name"
  [ "$(readlink "$local_root/$skill_name")" = "$skill_dir" ] || \
    fail "incorrect local link target for $skill_name"
  [ -L "$codex_root/$skill_name" ] || fail "missing Codex link for $skill_name"
  [ "$(readlink "$codex_root/$skill_name")" = "$local_root/$skill_name" ] || \
    fail "incorrect Codex link target for $skill_name"
  expected_count=$((expected_count + skill_count))
done

grep -Fq "Linked $expected_count skills into $local_root" \
  "$test_root/distinct-roots.out" || fail 'distinct-root local summary was incorrect'
grep -Fq "Linked $expected_count skills into $codex_root via $local_root" \
  "$test_root/distinct-roots.out" || fail 'distinct-root Codex summary was incorrect'

printf 'PASS: rejected aliased same roots before link mutation\n'
printf 'PASS: canonicalized configured root aliases during stale-link cleanup\n'
printf 'PASS: canonicalized relative roots before creating second-hop links\n'
printf 'PASS: rejected a late conflict before any link mutation\n'
printf 'PASS: preserved same-name external links until explicit per-name takeover\n'
printf 'PASS: rejected invalid takeover arguments and non-symlink replacement\n'
printf 'PASS: recognized relative and direct managed links\n'
printf 'PASS: removed links to a source directory without SKILL.md\n'
printf 'PASS: preserved valid and dangling unmanaged skill links\n'
printf 'PASS: preserved aliases to current managed skills\n'
printf 'PASS: linked a group and removed the old flat links\n'
printf 'PASS: linked %s skills across distinct roots\n' "$expected_count"
