#!/usr/bin/env bash
set -euo pipefail

if ! command -v npx >/dev/null 2>&1; then
  echo "Error: npx is required but not found on PATH." >&2
  exit 1
fi

# Only open creates a browser. Queries, existing-session commands and cleanup
# must reach the CLI without acquiring browser-launch permissions.
pw_command=""
pw_has_command="false"
pw_information="false"
pw_skip_value="false"
pw_skip_empty="true"
pw_skip_boolean="false"
pw_end_options="false"
for arg in "$@"; do
  if [[ "$pw_skip_value" == "true" ]]; then
    pw_skip_value="false"
    if [[ "$arg" != "--" && ! "$arg" =~ ^(-|--)[^-] \
          && ( -n "$arg" || "$pw_skip_empty" == "true" ) ]]; then
      continue
    fi
  fi
  if [[ "$pw_end_options" == "true" ]]; then
    if [[ "$pw_has_command" == "false" ]]; then
      pw_command="$arg"
      pw_has_command="true"
    fi
    continue
  fi
  if [[ "$pw_skip_boolean" == "true" ]]; then
    pw_skip_boolean="false"
    if [[ "$arg" == "true" || "$arg" == "false" ]]; then continue; fi
  fi
  case "$arg" in
    --_|--_=*|--no-_)
      echo "Error: reserved CLI option '_'; pass the command positionally." >&2
      exit 2
      ;;
    --help|--help=*|--no-help|--version|--version=*|--no-version|--h|--h=*|--no-h|--v|--v=*|--no-v)
      # These keys print information or fail CLI validation before launch.
      # Let the CLI handle their values, repeats and negated forms.
      pw_information="true"
      break
      ;;
    --) pw_end_options="true" ;;
    -s) pw_skip_value="true"; pw_skip_empty="false" ;;
    --*=*|--no-*) ;;
    # Match the CLI parser's Boolean options across all commands, not just open.
    --json|--raw|--g|--all|--headed|--mobile|--persistent|--submit|--boxes|--clear|--full-page|--hires|--httpOnly|--secure|--static|--global|--with-deps|--dry-run|--list|--force|--only-shell|--cursor|--annotate|--kill|--hide)
      pw_skip_boolean="true" ;;
    --*) pw_skip_value="true"; pw_skip_empty="true" ;;
    -[A-Za-z]*)
      # Scan short aliases only until a value begins, so h/v in a session
      # value (for example -s=hv or -sh4) cannot bypass the launch check.
      pw_short="${arg#-}"
      while [[ -n "$pw_short" ]]; do
        pw_letter="${pw_short:0:1}"
        pw_rest="${pw_short:1}"
        case "$pw_letter" in
          h|v) pw_information="true"; break 2 ;;
          _)
            echo "Error: reserved CLI option '_'; pass the command positionally." >&2
            exit 2
            ;;
        esac
        if [[ "$pw_rest" == =* \
              || ( "$pw_letter" =~ [A-Za-z] && "$pw_rest" =~ -?[0-9]+(\.[0-9]*)?(e-?[0-9]+)?$ ) \
              || ( -n "$pw_rest" && "${pw_rest:0:1}" =~ [^A-Za-z0-9_] ) ]]; then
          break
        fi
        if [[ "$pw_letter" == "s" && -z "$pw_rest" ]]; then
          pw_skip_value="true"
          pw_skip_empty="false"
        fi
        pw_short="$pw_rest"
      done
      ;;
    *)
      if [[ "$pw_has_command" == "false" ]]; then
        pw_command="$arg"
        pw_has_command="true"
      fi
      ;;
  esac
done
if [[ "$pw_command" == "open" && "$pw_information" == "false" && "$(uname -s)" == "Darwin" ]]; then
  pw_skill_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
  python3 "$pw_skill_dir/start_web_test_browser.py" --check-permissions >/dev/null
fi

has_session_flag="false"
for arg in "$@"; do
  case "$arg" in
    --session|--session=*)
      has_session_flag="true"
      break
      ;;
  esac
done

cmd=(npx --yes --package @playwright/cli playwright-cli)
if [[ "${has_session_flag}" != "true" && -n "${PLAYWRIGHT_CLI_SESSION:-}" ]]; then
  cmd+=("--session=${PLAYWRIGHT_CLI_SESSION}")
fi
cmd+=("$@")

exec "${cmd[@]}"
