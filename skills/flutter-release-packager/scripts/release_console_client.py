#!/usr/bin/env python3
"""Contract-driven client for project-owned Flutter release consoles."""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import selectors
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_CONTRACT_PATH = "tool/release_console/agent-contract.json"
REDACTION_MARKER = "<redacted>"
SUPPORTED_SCHEMA_VERSIONS = {1, 2}
DIRTY_POLICIES = {"block", "block-store-release", "warn", "allow"}
UPLOAD_TRIGGER_FALLBACK = ("uploadAfterBuild", "iosUploadAfterBuild", "upload")
DEFAULT_STARTUP_URL_PATTERN = r"Release console:\s+(\S+)"


def parse_bool(value: str) -> bool:
    if value == "true":
        return True
    if value == "false":
        return False
    raise argparse.ArgumentTypeError("expected true or false")


def coerce_option_value(value: str) -> Any:
    if value == "true":
        return True
    if value == "false":
        return False
    return value


def load_contract(project: Path, contract_path: str) -> dict[str, Any]:
    path = Path(contract_path).expanduser()
    if not path.is_absolute():
        path = project / path
    if not path.is_file():
        raise SystemExit(f"release agent contract not found: {path}")
    with path.open(encoding="utf-8") as handle:
        contract = json.load(handle)
    if not isinstance(contract, dict):
        raise SystemExit("release agent contract must be a JSON object")
    validate_contract(contract)
    return contract


def require_string_list(
    value: Any,
    field_name: str,
    *,
    required: bool = False,
) -> list[str]:
    if value is None:
        if required:
            raise SystemExit(f"{field_name} must be a string array")
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise SystemExit(f"{field_name} must be a string array")
    return [str(item) for item in value]


def require_command(value: Any, field_name: str) -> list[str]:
    command = require_string_list(value, field_name, required=True)
    if not command or any(not item for item in command):
        raise SystemExit(f"{field_name} must be a non-empty command array")
    return command


def validate_startup_url_pattern(contract: dict[str, Any]) -> None:
    release_console = contract.get("releaseConsole")
    if not isinstance(release_console, dict):
        return
    pattern = release_console.get(
        "startupUrlPattern",
        DEFAULT_STARTUP_URL_PATTERN,
    )
    if not isinstance(pattern, str):
        raise SystemExit("releaseConsole.startupUrlPattern must be a string")
    try:
        compiled = re.compile(pattern)
    except re.error as error:
        raise SystemExit(
            "releaseConsole.startupUrlPattern must be a valid regular expression: "
            f"{error}"
        ) from error
    if compiled.groups < 1:
        raise SystemExit(
            "releaseConsole.startupUrlPattern must contain at least one capture group"
        )


def parse_startup_console_url(value: Any) -> urllib.parse.ParseResult:
    field_name = "releaseConsole.startupUrlPattern first capture group"
    if not isinstance(value, str) or not value:
        raise SystemExit(f"{field_name} must contain the console URL")
    try:
        parsed = urllib.parse.urlparse(value)
    except ValueError as error:
        raise SystemExit(
            f"{field_name} must be an absolute http(s) URL: {error}"
        ) from error
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise SystemExit(f"{field_name} must be an absolute http(s) URL")
    return parsed


def validate_contract(contract: dict[str, Any]) -> None:
    schema_version = contract.get("schemaVersion")
    if (
        type(schema_version) is not int
        or schema_version not in SUPPORTED_SCHEMA_VERSIONS
    ):
        raise SystemExit(
            "release agent contract schemaVersion must be an integer with one "
            "of these values: "
            + ", ".join(str(value) for value in sorted(SUPPORTED_SCHEMA_VERSIONS))
        )
    policy = contract.get("dirtyWorktreePolicy")
    if policy not in DIRTY_POLICIES:
        raise SystemExit(
            "dirtyWorktreePolicy must be one of: "
            + ", ".join(sorted(DIRTY_POLICIES))
        )
    validate_startup_url_pattern(contract)
    if not isinstance(contract.get("secretRedaction", {}), dict):
        raise SystemExit("secretRedaction must be an object")
    if not isinstance(contract.get("releaseConsole", {}), dict):
        raise SystemExit("releaseConsole must be an object")
    auth = contract.get("releaseConsole", {}).get("auth", {})
    if not isinstance(auth, dict) or not isinstance(auth.get("tokenQueryParameter", ""), str):
        raise SystemExit("releaseConsole.auth.tokenQueryParameter must be a string")
    redaction_key_names(contract)
    secret_prefixes(contract)
    for pattern in require_string_list(secret_redaction_config(contract).get("patterns"),
                                       "secretRedaction.patterns"):
        try:
            re.compile(pattern)
        except re.error as error:
            raise SystemExit(f"invalid secret redaction pattern: {error}") from error
    identity = contract.get("gitIdentity")
    if schema_version == 2 and "gitIdentity" in contract:
        if not isinstance(identity, dict):
            raise SystemExit("schema version 2 gitIdentity must be an object")
        if not isinstance(identity.get("requiresNamedBranch"), bool):
            raise SystemExit(
                "schema version 2 gitIdentity.requiresNamedBranch must be a boolean"
            )
    if isinstance(identity, dict):
        for field in (
            "requiresNamedBranch",
            "requiresCleanWorktree",
            "tagPushRequired",
            "pushTagsAutomatically",
            "requiresSeparatePushConfirmation",
        ):
            if field in identity and not isinstance(identity.get(field), bool):
                raise SystemExit(f"gitIdentity.{field} must be a boolean")
    requires_named_branch = (
        isinstance(identity, dict)
        and identity.get("requiresNamedBranch") is True
    )
    targets = contract.get("targets")
    if not isinstance(targets, list) or not targets:
        raise SystemExit("contract targets must be a non-empty list")
    seen: set[str] = set()
    for index, target in enumerate(targets):
        if not isinstance(target, dict):
            raise SystemExit(f"contract target at index {index} must be an object")
        target_id = target.get("id")
        if not isinstance(target_id, str) or not target_id:
            raise SystemExit(f"contract target at index {index} must define id")
        if target_id in seen:
            raise SystemExit(f"duplicate target id in contract: {target_id}")
        seen.add(target_id)
        if not isinstance(target.get("storeLike"), bool):
            raise SystemExit(f"target {target_id} must define boolean storeLike")
        for field in ("platform", "releaseLine"):
            value = target.get(field)
            if schema_version == 2 and (not isinstance(value, str) or not value):
                raise SystemExit(f"target {target_id} must define non-empty {field}")
            if value is not None and (not isinstance(value, str) or not value):
                raise SystemExit(f"target {target_id}.{field} must be a non-empty string")
        branch_template = target.get("branchTemplate")
        if (
            schema_version == 2
            and requires_named_branch
            and (not isinstance(branch_template, str) or not branch_template)
        ):
            raise SystemExit(f"target {target_id} must define non-empty branchTemplate")
        if branch_template is not None and (
            not isinstance(branch_template, str) or not branch_template
        ):
            raise SystemExit(
                f"target {target_id}.branchTemplate must be a non-empty string"
            )
        if schema_version == 2:
            require_command(target.get("command"), f"target {target_id}.command")
            if not isinstance(target.get("options"), list):
                raise SystemExit(f"target {target_id} must define options")
        elif "command" in target:
            require_command(target.get("command"), f"target {target_id}.command")
        for key in ("requiredFiles", "requiredEnvFiles"):
            if key in target:
                require_string_list(
                    target.get(key),
                    f"target {target_id}.{key}",
                    required=True,
                )
        if "target" in allowed_option_names(target):
            raise SystemExit("target is reserved for the validated build target")
        require_string_list(target.get("forbiddenOptions"), f"target {target_id}.forbiddenOptions")
        validate_upload_schema(target)
        validate_evidence_schema(target, schema_version=schema_version)
    records = contract.get("releaseRecords")
    if "releaseRecords" in contract:
        if not isinstance(records, dict):
            raise SystemExit("releaseRecords must be an object")
        require_command(records.get("tagCommand"), "releaseRecords.tagCommand")
        require_command(records.get("appendCommand"), "releaseRecords.appendCommand")
        require_string_list(records.get("draftLabels"), "releaseRecords.draftLabels", required=True)
        auto_record = records.get("autoRecordAfterBuildSuccess")
        if auto_record is not None and not isinstance(auto_record, bool):
            raise SystemExit(
                "releaseRecords.autoRecordAfterBuildSuccess must be a boolean"
            )
        identity = contract.get("gitIdentity")
        if not isinstance(identity, dict):
            raise SystemExit("releaseRecords requires gitIdentity")
        if not isinstance(identity.get("requiresNamedBranch"), bool):
            raise SystemExit(
                "releaseRecords requires boolean gitIdentity.requiresNamedBranch"
            )
        if identity.get("requiresCleanWorktree") is not True:
            raise SystemExit("releaseRecords requires a clean Git worktree")
        if identity.get("tagPushRequired") is True:
            push_command = require_command(
                records.get("pushCommand"),
                "releaseRecords.pushCommand",
            )
            tag_remote = identity.get("tagRemote")
            if not isinstance(tag_remote, str) or not tag_remote:
                raise SystemExit("required tag push must define gitIdentity.tagRemote")
            if not any(
                push_command[index] == "--remote"
                and index + 1 < len(push_command)
                and push_command[index + 1] == tag_remote
                for index in range(len(push_command))
            ):
                raise SystemExit(
                    "releaseRecords.pushCommand must use gitIdentity.tagRemote"
                )
            if identity.get("pushTagsAutomatically") is not False:
                raise SystemExit("required tag push must not run automatically")
            if identity.get("requiresSeparatePushConfirmation") is not True:
                raise SystemExit("required tag push needs separate confirmation")


def target_by_id(contract: dict[str, Any], target_id: str) -> dict[str, Any]:
    targets = contract.get("targets", [])
    if not isinstance(targets, list):
        raise SystemExit("contract targets must be a list")
    for target in targets:
        if isinstance(target, dict) and target.get("id") == target_id:
            return target
    raise SystemExit(f"unknown target in contract: {target_id}")


def git_status_short(project: Path, *, fail_closed: bool = False) -> list[str]:
    result = subprocess.run(
        ["git", "status", "--short", "--untracked-files=all"],
        cwd=project,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        if fail_closed:
            detail = result.stderr.strip() or result.stdout.strip() or "unknown error"
            raise SystemExit(f"unable to inspect git status before build: {detail}")
        return []
    return [line for line in result.stdout.splitlines() if line.strip()]


def secret_redaction_config(contract: dict[str, Any]) -> dict[str, Any]:
    secret_config = contract.get("secretRedaction", {})
    return secret_config if isinstance(secret_config, dict) else {}


def redaction_key_names(contract: dict[str, Any]) -> set[str]:
    keys = require_string_list(secret_redaction_config(contract).get("keyNames"),
                               "secretRedaction.keyNames")
    auth = contract.get("releaseConsole", {}).get("auth", {})
    token = auth.get("tokenQueryParameter") if isinstance(auth, dict) else None
    return {key.lower() for key in [*keys, "token", token] if key}


def secret_prefixes(contract: dict[str, Any]) -> tuple[str, ...]:
    prefixes = require_string_list(secret_redaction_config(contract).get("environmentPrefixes"),
                                   "secretRedaction.environmentPrefixes")
    return tuple(prefix.lower() for prefix in prefixes if prefix)


def redact_data(value: Any, contract: dict[str, Any], key_name: str | None = None) -> Any:
    if key_name is not None and (
        key_name.lower().endswith("token")
        or key_name.lower() in redaction_key_names(contract)
        or key_name.lower().startswith(secret_prefixes(contract))
    ):
        return REDACTION_MARKER
    if isinstance(value, dict):
        return {str(key): redact_data(item, contract, str(key)) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_data(item, contract) for item in value]
    if isinstance(value, str):
        return redact(value, contract)
    return value


def redact(value: str, contract: dict[str, Any]) -> str:
    if value.lstrip().startswith(("{", "[")):
        try:
            parsed = json.loads(value)
        except ValueError:
            pass
        else:
            value = json.dumps(redact_data(parsed, contract), ensure_ascii=False)
    keys = [re.escape(key) for key in sorted(redaction_key_names(contract))]
    keys.append(r"[\w.-]*token")
    keys.extend(re.escape(prefix) + r"\w*" for prefix in secret_prefixes(contract))
    # Match the whole quoted value, including escaped quotes and embedded spaces.
    names = "|".join(keys)
    field = rf"""(?<!\w)["']?(?:{names})["']?\s*[=:]\s*"""
    double_quoted = r'"(?:\\.|[^"\\])*(?:"|$)'
    single_quoted = r"'(?:\\.|[^'\\])*(?:'|$)"
    # Bare credentials can contain punctuation. Stop at an adjacent field
    # assignment so its own quoted value is still handled independently.
    bare = r"""\S+?(?=\s|$|[,;]["']?[\w.-]+["']?\s*[=:])"""
    secret = rf"{double_quoted}|{single_quoted}|{bare}"

    def mask(match: re.Match) -> str:
        raw = match[2]
        quote = raw[0] if raw[0] in "\"'" else ""
        return match[1] + quote + REDACTION_MARKER + quote

    def mask_query(match: re.Match) -> str:
        key = urllib.parse.unquote_plus(match[2])
        if re.fullmatch(names, key, flags=re.IGNORECASE):
            return match[1] + REDACTION_MARKER
        return match[0]

    query = rf"""([?&]([^?&=\s]+)=)(?:{double_quoted}|{single_quoted}|[^&\s"]+)"""
    redacted = re.sub(query, mask_query, value)
    redacted = re.sub(rf"(?<![?&])({field})({secret})", mask, redacted, flags=re.IGNORECASE)
    for pattern in require_string_list(secret_redaction_config(contract).get("patterns"),
                                       "secretRedaction.patterns"):
        redacted = re.sub(pattern, REDACTION_MARKER, redacted)
    return redacted


def sanitized_environment(contract: dict[str, Any]) -> dict[str, str]:
    env = dict(os.environ)
    prefixes = [str(item) for item in contract.get("stripEnvironmentPrefixes", [])]
    secret_config = contract.get("secretRedaction", {})
    if isinstance(secret_config, dict):
        prefixes.extend(str(item) for item in secret_config.get("stripPrefixes", []))
    for key in list(env):
        if any(key.startswith(prefix) for prefix in prefixes):
            env.pop(key, None)
    return env


def validate_required_files(project: Path, target: dict[str, Any]) -> None:
    missing: list[str] = []
    for key in ("requiredFiles", "requiredEnvFiles"):
        values = target.get(key, [])
        if not isinstance(values, list):
            continue
        for value in values:
            rel = str(value)
            if not (project / rel).exists():
                missing.append(rel)
    if missing:
        joined = "\n  ".join(missing)
        raise SystemExit(f"missing required release inputs:\n  {joined}")


def parse_options(items: list[str]) -> dict[str, Any]:
    options: dict[str, Any] = {}
    for item in items:
        if "=" not in item:
            raise SystemExit(f"--option must use key=value: {item}")
        key, raw_value = item.split("=", 1)
        if not key:
            raise SystemExit(f"--option key is empty: {item}")
        if key in options:
            raise SystemExit(f"duplicate --option is not allowed: {key}")
        options[key] = coerce_option_value(raw_value)
    return options


def allowed_option_names(target: dict[str, Any]) -> set[str]:
    target_id = str(target.get("id", "<unknown>"))
    option_schemas = target.get("options")
    allowed_options = target.get("allowedOptions")
    if option_schemas is not None:
        if not isinstance(option_schemas, list):
            raise SystemExit(f"target {target_id}.options must be an array")
        names: set[str] = set()
        for index, item in enumerate(option_schemas):
            if not isinstance(item, dict):
                raise SystemExit(f"target {target_id}.options[{index}] must be an object")
            name = item.get("name")
            if not isinstance(name, str) or not name:
                raise SystemExit(f"target {target_id}.options[{index}].name is required")
            if name in names:
                raise SystemExit(f"duplicate option schema for target {target_id}: {name}")
            option_type = item.get("type", "string")
            if option_type not in {"boolean", "string", "path"}:
                raise SystemExit(
                    f"target {target_id}.options[{index}].type is unsupported: {option_type}"
                )
            if "allowedValues" in item:
                require_string_list(
                    item.get("allowedValues"),
                    f"target {target_id}.options[{index}].allowedValues",
                )
            for field in ("default", "forcedValue"):
                if field in item:
                    validate_option_value(name, item[field], item)
            names.add(name)
        if allowed_options is not None:
            allowed_set = set(
                require_string_list(allowed_options, f"target {target_id}.allowedOptions")
            )
            if allowed_set != names:
                raise SystemExit(
                    f"target {target_id}.allowedOptions must match target options schema"
                )
        return names
    return set(require_string_list(allowed_options, f"target {target_id}.allowedOptions"))


def option_schema_by_name(target: dict[str, Any]) -> dict[str, dict[str, Any]]:
    schemas = target.get("options")
    if not isinstance(schemas, list):
        return {}
    return {
        str(item["name"]): item
        for item in schemas
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }


def validate_options(target: dict[str, Any], options: dict[str, Any]) -> None:
    allowed_set = allowed_option_names(target)
    forbidden_set = set(
        require_string_list(
            target.get("forbiddenOptions"),
            f"target {target.get('id', '<unknown>')}.forbiddenOptions",
        )
    )
    schemas = option_schema_by_name(target)
    for key in options:
        if key in forbidden_set:
            raise SystemExit(f"option is forbidden by contract for this target: {key}")
        if key not in allowed_set:
            raise SystemExit(f"option is not allowed by contract for this target: {key}")
        schema = schemas.get(key)
        if schema is not None:
            validate_option_value(key, options[key], schema)


def validate_option_value(key: str, value: Any, schema: dict[str, Any]) -> None:
    option_type = schema.get("type", "string")
    if option_type == "boolean" and not isinstance(value, bool):
        raise SystemExit(f"option {key} must be true or false")
    if option_type in {"string", "path"} and not isinstance(value, str):
        raise SystemExit(f"option {key} must be a string")
    allowed_values = schema.get("allowedValues")
    if allowed_values is not None:
        values = require_string_list(allowed_values, f"option {key}.allowedValues")
        if str(value) not in values:
            raise SystemExit(f"option {key} must be one of: {', '.join(values)}")
    if "forcedValue" in schema and value != schema.get("forcedValue"):
        raise SystemExit(f"option {key} is fixed by the contract and cannot be overridden")


def effective_option_value(target: dict[str, Any], payload: dict[str, Any], key: str) -> Any:
    if key in payload:
        return payload[key]
    schema = option_schema_by_name(target).get(key)
    if schema is None:
        return None
    if "forcedValue" in schema:
        return schema.get("forcedValue")
    return schema.get("default")


def validate_evidence_schema(
    target: dict[str, Any],
    *,
    schema_version: int,
) -> None:
    evidence = target.get("evidence", {})
    if evidence is None:
        return
    if not isinstance(evidence, dict):
        raise SystemExit(f"target {target.get('id', '<unknown>')}.evidence must be an object")
    if "requiredForSuccess" in evidence and not isinstance(
        evidence.get("requiredForSuccess"),
        bool,
    ):
        raise SystemExit(
            f"target {target.get('id', '<unknown>')}.evidence.requiredForSuccess "
            "must be boolean"
        )
    for key, value in evidence.items():
        if key.endswith("Labels"):
            require_string_list(value, f"target {target.get('id', '<unknown>')}.evidence.{key}")
    required_groups = require_string_list(
        evidence.get("requiredLabelGroups"),
        f"target {target.get('id', '<unknown>')}.evidence.requiredLabelGroups",
        required=(
            schema_version == 2 and evidence.get("requiredForSuccess") is True
        ),
    )
    if (
        schema_version == 2
        and evidence.get("requiredForSuccess") is True
        and not required_groups
    ):
        raise SystemExit(
            f"target {target.get('id', '<unknown>')}.evidence.requiredLabelGroups "
            "must not be empty"
        )
    for group in required_groups:
        labels = require_string_list(
            evidence.get(group),
            f"target {target.get('id', '<unknown>')}.evidence.{group}",
            required=True,
        )
        if not group.endswith("Labels") or not labels:
            raise SystemExit(
                f"target {target.get('id', '<unknown>')}.evidence required group "
                f"is invalid: {group}"
            )


def upload_action_targets(target: dict[str, Any]) -> list[dict[str, Any]]:
    """Separate external actions so one upload never satisfies another's guard."""
    upload = target.get("upload", {})
    if not isinstance(upload, dict) or "actions" not in upload:
        return []
    actions = upload["actions"]
    if not isinstance(actions, list) or not actions:
        raise SystemExit("upload.actions must be a non-empty array")
    result = []
    ids = set()
    for action in actions:
        if not isinstance(action, dict):
            raise SystemExit("upload.actions entries must be objects")
        action_id = action.get("id")
        if not isinstance(action_id, str) or not action_id or action_id in ids:
            raise SystemExit("upload.actions require unique non-empty ids")
        if "actions" in action:
            raise SystemExit("nested upload.actions are not supported")
        ids.add(action_id)
        result.append({**target, "id": f"{target.get('id')}/{action_id}", "upload": action})
    return result


def validate_upload_schema(target: dict[str, Any]) -> None:
    actions = upload_action_targets(target)
    for action_target in actions:
        if action_target["upload"].get("supported") is not True:
            raise SystemExit("upload.actions must explicitly declare supported=true")
        validate_upload_schema(action_target)
    target_id = str(target.get("id", "<unknown>"))
    upload = target.get("upload", {"supported": False})
    if not isinstance(upload, dict):
        raise SystemExit(f"target {target_id}.upload must be an object")
    supported = upload.get("supported", False)
    if not isinstance(supported, bool):
        raise SystemExit(f"target {target_id}.upload.supported must be boolean")
    if "requiresSeparateConfirmation" in upload and not isinstance(
        upload.get("requiresSeparateConfirmation"),
        bool,
    ):
        raise SystemExit(
            f"target {target_id}.upload.requiresSeparateConfirmation must be boolean"
        )
    if actions:
        if not supported:
            raise SystemExit("upload.actions requires upload.supported=true")
        for field in ("triggerOptions", "waitOptions"):
            union = {
                key for action in actions
                for key in require_string_list(action["upload"].get(field), f"action.{field}")
            }
            if set(require_string_list(upload.get(field), f"upload.{field}")) != union:
                raise SystemExit(f"upload.{field} must match the union of action options")
        if upload.get("required") is True and not any(
            action["upload"].get("required") is True for action in actions
        ):
            raise SystemExit("upload.required needs a mandatory action")
        defaults_on = any(upload_requested(action, {}) for action in actions)
        if upload.get("default", False) is not defaults_on:
            raise SystemExit("upload.default must match the effective action defaults")
    if not supported:
        return
    required = upload.get("required", False)
    default_upload = upload.get("default", False)
    if not isinstance(required, bool) or not isinstance(default_upload, bool):
        raise SystemExit(f"target {target_id}.upload required/default must be boolean")
    trigger_options = require_string_list(
        upload.get("triggerOptions"),
        f"target {target_id}.upload.triggerOptions",
    )
    wait_options = require_string_list(
        upload.get("waitOptions"),
        f"target {target_id}.upload.waitOptions",
    )
    if not required and not default_upload and not trigger_options:
        raise SystemExit(
            f"target {target_id}.upload.triggerOptions is required for optional uploads"
        )
    known_options = allowed_option_names(target)
    unknown_upload_options = [
        item for item in trigger_options + wait_options if item not in known_options
    ]
    if unknown_upload_options:
        raise SystemExit(
            f"target {target_id}.upload references unknown options: "
            + ", ".join(unknown_upload_options)
        )

    schemas = option_schema_by_name(target)
    for name in trigger_options + wait_options:
        if schemas and schemas[name].get("type") != "boolean":
            raise SystemExit(f"target {target_id}.upload option {name} must be boolean")
    condition = upload.get("condition")
    if condition is not None:
        if not isinstance(condition, dict) or condition.get("option") not in known_options:
            raise SystemExit(f"target {target_id}.upload.condition must reference a known option")
        if "equals" not in condition:
            raise SystemExit(f"target {target_id}.upload.condition.equals is required")


class ReleaseConsole:
    def __init__(self, project: Path, contract: dict[str, Any]) -> None:
        self.project = project
        self.contract = contract
        self.proc: subprocess.Popen[bytes] | None = None
        self.base_url = ""
        self.token_key = ""
        self.token = ""

    @property
    def config(self) -> dict[str, Any]:
        value = self.contract.get("releaseConsole")
        if not isinstance(value, dict):
            raise SystemExit("contract must define releaseConsole")
        return value

    def start(self, quiet: bool = False) -> None:
        command = self.config.get("startCommand")
        if not isinstance(command, list) or not command:
            raise SystemExit("releaseConsole.startCommand must be a non-empty array")
        cmd = [str(item) for item in command]
        pattern = str(self.config.get("startupUrlPattern", DEFAULT_STARTUP_URL_PATTERN))
        auth = self.config.get("auth", {})
        if isinstance(auth, dict):
            self.token_key = str(auth.get("tokenQueryParameter", ""))

        self.proc = subprocess.Popen(
            cmd,
            cwd=self.project,
            env=sanitized_environment(self.contract),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        assert self.proc.stdout is not None
        deadline = time.monotonic() + float(self.config.get("startupTimeoutSeconds", 30))
        url_pattern = re.compile(pattern)
        pending = b""
        with selectors.DefaultSelector() as selector:
            selector.register(self.proc.stdout, selectors.EVENT_READ)
            while time.monotonic() < deadline:
                if self.proc.poll() is not None:
                    raise SystemExit("release console exited before startup")
                if not selector.select(timeout=0.2):
                    continue
                # read1 performs at most one pipe read. Drain every complete line
                # before asking the selector for more bytes.
                chunk = self.proc.stdout.read1(65536)
                if not chunk:
                    raise SystemExit("release console closed stdout before startup")
                *lines, pending = (pending + chunk).split(b"\n")
                for raw in lines:
                    line = raw.decode("utf-8", errors="replace").rstrip("\r")
                    match = url_pattern.search(line)
                    if not quiet:
                        print("Release console URL received." if match else redact(line, self.contract))
                    if match:
                        parsed = parse_startup_console_url(match.group(1))
                        self.base_url = f"{parsed.scheme}://{parsed.netloc}"
                        if self.token_key:
                            query = urllib.parse.parse_qs(parsed.query)
                            self.token = query.get(self.token_key, [""])[0]
                            if not self.token:
                                raise SystemExit("release console URL did not include token")
                        return
        raise SystemExit("timed out waiting for release console startup")

    def close(self) -> None:
        if self.proc is None:
            return
        try:
            if self.proc.poll() is None:
                self._signal(signal.SIGTERM)
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self._signal(signal.SIGKILL)
                    self.proc.wait(timeout=5)
        finally:
            if self.proc.stdout is not None:
                self.proc.stdout.close()

    def _signal(self, sig: signal.Signals) -> None:
        assert self.proc is not None
        try:
            if hasattr(os, "killpg"):
                os.killpg(self.proc.pid, sig)
            else:
                self.proc.send_signal(sig)
        except ProcessLookupError:
            return

    def endpoint(self, key: str, **values: str) -> str:
        endpoint = self.config.get(key)
        if not isinstance(endpoint, str) or not endpoint:
            raise SystemExit(f"releaseConsole.{key} must be configured")
        for name, value in values.items():
            endpoint = endpoint.replace("{" + name + "}", urllib.parse.quote(value))
        return endpoint

    def request_json(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        query = ""
        if self.token_key:
            query = f"{self.token_key}={urllib.parse.quote(self.token)}"
        separator = "&" if "?" in path else "?"
        url = f"{self.base_url}{path}{separator}{query}" if query else f"{self.base_url}{path}"
        data = None
        headers: dict[str, str] = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", errors="replace")
            raise SystemExit(
                f"HTTP {error.code} from release console: {redact(body, self.contract)}"
            )


def print_status(status: dict[str, Any], project: Path, contract: dict[str, Any]) -> None:
    print("Project:", redact(str(status.get("projectRoot", project)), contract))
    print("Branch:", redact(str(status.get("branch", "-")), contract))
    print("Commit:", redact(str(status.get("commit", "-")), contract))
    print("Version:", redact(str(status.get("pubspecVersion", "-")), contract))
    print("History eligible:", status.get("historyEligible") is True)
    eligible_targets = status.get("historyEligibleTargets", [])
    if isinstance(eligible_targets, list) and eligible_targets:
        print(
            "History-eligible targets:",
            ", ".join(redact(str(item), contract) for item in eligible_targets),
        )
    dirty_files = git_status_short(project)
    print("Dirty count:", len(dirty_files) if dirty_files else status.get("dirtyCount", 0))
    if dirty_files:
        print("Dirty files:")
        for line in dirty_files:
            print(f"  {redact(line, contract)}")
    checks = status.get("checks", [])
    if isinstance(checks, list):
        print("Checks:")
        for item in checks:
            if not isinstance(item, dict):
                continue
            label = "OK" if item.get("exists") is True else "MISSING"
            print(f"  {label} {redact(str(item.get('path', '-')), contract)}")
    targets = status.get("targets", [])
    if isinstance(targets, list):
        print("Targets:")
        for item in targets:
            if isinstance(item, dict):
                print(
                    f"  {redact(str(item.get('id')), contract)}: "
                    f"{redact(str(item.get('label')), contract)}"
                )


def run_status(args: argparse.Namespace) -> int:
    project = Path(args.project).expanduser().resolve()
    contract = load_contract(project, args.contract)
    console = ReleaseConsole(project, contract)
    try:
        console.start(quiet=args.json)
        status = console.request_json("GET", console.endpoint("statusEndpoint"))
        if args.json:
            print(json.dumps(redact_data(status, contract), indent=2, sort_keys=True))
        else:
            print_status(status, project, contract)
        return 0
    finally:
        console.close()


def upload_related_option_names(target: dict[str, Any]) -> set[str]:
    upload = target.get("upload", {})
    names = set(UPLOAD_TRIGGER_FALLBACK)
    names.update(
        item
        for item in allowed_option_names(target)
        if "upload" in item.lower()
    )
    if isinstance(upload, dict):
        names.update(
            require_string_list(
                upload.get("triggerOptions"),
                f"target {target.get('id', '<unknown>')}.upload.triggerOptions",
            )
        )
        names.update(
            require_string_list(
                upload.get("waitOptions"),
                f"target {target.get('id', '<unknown>')}.upload.waitOptions",
            )
        )
    return names


def upload_condition_allows(target: dict[str, Any], payload: dict[str, Any]) -> bool:
    upload = target.get("upload", {})
    if not isinstance(upload, dict):
        return False
    condition = upload.get("condition")
    if condition is None:
        return True
    if not isinstance(condition, dict):
        raise SystemExit(f"target {target.get('id', '<unknown>')}.upload.condition must be an object")
    option = condition.get("option")
    equals = condition.get("equals")
    if not isinstance(option, str):
        raise SystemExit(
            f"target {target.get('id', '<unknown>')}.upload.condition.option is required"
        )
    return effective_option_value(target, payload, option) == equals


def upload_requested(target: dict[str, Any], payload: dict[str, Any]) -> bool:
    upload = target.get("upload", {})
    if not isinstance(upload, dict) or not upload.get("supported"):
        return False
    if upload.get("required") is True or upload.get("default") is True:
        return True
    trigger_options = require_string_list(
        upload.get("triggerOptions"),
        f"target {target.get('id', '<unknown>')}.upload.triggerOptions",
    )
    for key in trigger_options:
        if effective_option_value(target, payload, key) is True:
            return True
    return False


def validate_upload_request(target: dict[str, Any], payload: dict[str, Any]) -> bool:
    actions = upload_action_targets(target)
    if actions:
        # Evaluate all guards before reducing; a requested baseline must not
        # short-circuit an invalid Store upload or processing wait.
        requested = [validate_upload_request(action, payload) for action in actions]
        return any(requested)
    upload = target.get("upload", {})
    if not isinstance(upload, dict):
        raise SystemExit(f"target {target.get('id', '<unknown>')}.upload must be an object")
    related_keys = upload_related_option_names(target)
    present_upload_keys = [
        key for key in payload if key in related_keys and payload.get(key) not in (False, None, "")
    ]
    if not upload.get("supported", False):
        if present_upload_keys:
            raise SystemExit(
                "upload options are not supported for this target: "
                + ", ".join(present_upload_keys)
            )
        return False
    requested = upload_requested(target, payload)
    wait_options = require_string_list(
        upload.get("waitOptions"),
        f"target {target.get('id', '<unknown>')}.upload.waitOptions",
    )
    wait_without_upload = [
        key for key in wait_options
        if effective_option_value(target, payload, key) is True and not requested
    ]
    if wait_without_upload:
        raise SystemExit(
            "upload wait options require upload to be requested: "
            + ", ".join(wait_without_upload)
        )
    if requested and not upload_condition_allows(target, payload):
        raise SystemExit("upload requested but target upload condition is not satisfied")
    return requested


def enforce_dirty_policy(
    contract: dict[str, Any],
    target: dict[str, Any],
    project: Path,
) -> None:
    policy = str(contract.get("dirtyWorktreePolicy"))
    dirty_files = git_status_short(project, fail_closed=policy != "allow")
    if not dirty_files:
        return
    joined = "\n  ".join(redact(line, contract) for line in dirty_files)
    if policy == "allow":
        print(f"Dirty worktree detected; policy allows continuing:\n  {joined}")
        return
    if policy == "warn":
        print(f"Dirty worktree detected; continuing under warn policy:\n  {joined}")
        return
    should_block = policy == "block" or (
        policy == "block-store-release" and target.get("storeLike") is True
    )
    if should_block:
        raise SystemExit(
            f"refusing release under {policy} dirty-worktree policy:\n  {joined}"
        )
    print(f"Dirty worktree detected; non-store target may continue:\n  {joined}")


def _git_text(project: Path, arguments: list[str], label: str) -> str:
    result = subprocess.run(
        ["git", *arguments],
        cwd=project,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown error"
        raise SystemExit(f"unable to inspect {label} before build: {detail}")
    return result.stdout.strip()


def _pubspec_version(project: Path, contract: dict[str, Any]) -> str:
    if contract.get("versionSource") != "pubspec.yaml version":
        raise SystemExit(
            "exact <version> branch validation requires versionSource "
            "to be 'pubspec.yaml version'"
        )
    pubspec = project / "pubspec.yaml"
    if not pubspec.is_file():
        raise SystemExit("pubspec.yaml is required for exact release branch validation")
    for line in pubspec.read_text(encoding="utf-8").splitlines():
        if line.startswith("version:"):
            version = line.removeprefix("version:").strip()
            if version:
                return version
    raise SystemExit("pubspec.yaml does not define a release version")


def _branch_template_pattern(
    template: str,
    *,
    project: Path,
    contract: dict[str, Any],
    target: dict[str, Any],
) -> re.Pattern[str]:
    parts = re.split(r"(<[^>]+>)", template)
    pattern: list[str] = []
    for part in parts:
        if not part:
            continue
        if part == "<version>":
            pattern.append(re.escape(_pubspec_version(project, contract)))
        elif part == "<platform>":
            pattern.append(re.escape(str(target.get("platform", ""))))
        elif part == "<target>":
            pattern.append(re.escape(str(target.get("id", ""))))
        elif part == "<yyyy-mm-dd>":
            pattern.append(r"(?P<release_date>\d{4}-\d{2}-\d{2})")
        elif part.startswith("<") and part.endswith(">"):
            raise SystemExit(f"unsupported release branch placeholder: {part}")
        else:
            pattern.append(re.escape(part))
    return re.compile("^" + "".join(pattern) + "$")


def enforce_git_identity(
    contract: dict[str, Any],
    target: dict[str, Any],
    project: Path,
) -> None:
    identity = contract.get("gitIdentity")
    if not isinstance(identity, dict):
        return
    branch = _git_text(project, ["branch", "--show-current"], "Git branch")
    requires_named_branch = identity.get("requiresNamedBranch") is True
    if requires_named_branch and not branch:
        raise SystemExit("release packaging requires a named Git branch")
    if identity.get("requiresCleanWorktree") is True:
        dirty_files = git_status_short(project, fail_closed=True)
        if dirty_files:
            joined = "\n  ".join(redact(line, contract) for line in dirty_files)
            raise SystemExit(
                "release packaging requires a clean Git worktree:\n  " + joined
            )
    if not requires_named_branch:
        return
    template = target.get("branchTemplate")
    if not isinstance(template, str) or not template:
        return
    match = _branch_template_pattern(
        template,
        project=project,
        contract=contract,
        target=target,
    ).fullmatch(branch)
    if match is None:
        raise SystemExit(
            f"release branch {branch!r} does not match target template {template!r}"
        )
    release_date = match.groupdict().get("release_date")
    if release_date is not None:
        try:
            datetime.date.fromisoformat(release_date)
        except ValueError as error:
            raise SystemExit(
                f"release branch contains an invalid calendar date: {release_date}"
            ) from error


def release_job_id(job: dict[str, Any]) -> str:
    value = job.get("id")
    if type(value) not in (str, int) or not str(value).strip():
        raise SystemExit("release console did not return a valid job id")
    return str(value)


def run_build(args: argparse.Namespace) -> int:
    if not args.confirm_build:
        raise SystemExit("refusing to build without --confirm-build")
    project = Path(args.project).expanduser().resolve()
    contract = load_contract(project, args.contract)
    target = target_by_id(contract, args.target)
    options = parse_options(args.option)
    validate_options(target, options)
    validate_required_files(project, target)
    payload = {**options, "target": args.target}
    enforce_git_identity(contract, target, project)
    enforce_dirty_policy(contract, target, project)

    requested_upload = validate_upload_request(target, payload)
    if requested_upload and not args.confirm_upload:
        raise SystemExit("refusing upload without --confirm-upload")

    print("Build payload:")
    print(json.dumps(redact_data(payload, contract), indent=2, sort_keys=True))

    console = ReleaseConsole(project, contract)
    job_id = ""
    try:
        console.start()
        job = console.request_json("POST", console.endpoint("buildEndpoint"), payload)
        job_id = release_job_id(job)
        previous_logs: list[str] = []
        while True:
            logs = job.get("logs", [])
            if isinstance(logs, list):
                current_logs = [str(line) for line in logs]
                start = overlap_index(previous_logs, current_logs)
                for line in current_logs[start:]:
                    print(redact(line, contract))
                previous_logs = current_logs
            if job.get("running") is False:
                exit_code = job.get("exitCode")
                evidence_found = print_evidence(previous_logs, target, contract)
                # JSON false compares equal to 0 in Python.
                if type(exit_code) is not int:
                    print("Finished release job requires an integer exitCode.", file=sys.stderr)
                    return 1
                missing_evidence = missing_required_evidence_groups(
                    target,
                    evidence_found,
                    schema_version=int(contract["schemaVersion"]),
                )
                if (
                    exit_code == 0
                    and evidence_required(target)
                    and missing_evidence
                ):
                    print(
                        "Release evidence: missing required groups: "
                        + ", ".join(missing_evidence),
                        file=sys.stderr,
                    )
                    return 1
                if exit_code == 0:
                    finalize_release_record_after_build(
                        project,
                        previous_logs,
                        contract,
                    )
                return exit_code
            time.sleep(args.poll_interval)
            job = console.request_json(
                "GET",
                console.endpoint("jobEndpoint", id=job_id),
            )
            if "id" in job and release_job_id(job) != job_id:
                raise SystemExit("release console returned a different job id")
    except KeyboardInterrupt:
        if job_id:
            cancel = console.config.get("cancelEndpoint")
            if isinstance(cancel, str) and cancel:
                try:
                    console.request_json(
                        "POST",
                        console.endpoint("cancelEndpoint", id=job_id),
                    )
                except SystemExit as error:
                    print(
                        redact(f"cancel request failed: {error}", contract),
                        file=sys.stderr,
                    )
        print("interrupted; terminating release console", file=sys.stderr)
        if requested_upload:
            print("remote upload may already have started", file=sys.stderr)
        return 130
    finally:
        console.close()


def overlap_index(previous: list[str], current: list[str]) -> int:
    if not previous or not current:
        return 0
    max_overlap = min(len(previous), len(current))
    for size in range(max_overlap, 0, -1):
        if previous[-size:] == current[:size]:
            return size
    return 0


def print_evidence(
    logs: list[str],
    target: dict[str, Any],
    contract: dict[str, Any],
) -> set[str]:
    evidence_config = target.get("evidence", {})
    labels: list[str] = []
    if isinstance(evidence_config, dict):
        for key, value in evidence_config.items():
            if key.endswith("Labels"):
                labels.extend(
                    require_string_list(
                        value,
                        f"target {target.get('id', '<unknown>')}.evidence.{key}",
                    )
                )
    if not labels:
        return set()
    found: dict[str, str] = {}
    for line in logs:
        for label in labels:
            prefix = f"{label}:"
            if line.startswith(prefix):
                value = line[len(prefix) :].strip()
                if value:
                    found[label] = value
    if not found:
        print("Release evidence: none found in final logs")
        return set()
    print("Release evidence:")
    for label, value in found.items():
        print(f"  {label}: {redact(value, contract)}")
    return set(found)


def missing_required_evidence_groups(
    target: dict[str, Any],
    found_labels: set[str],
    *,
    schema_version: int = 2,
) -> list[str]:
    evidence = target.get("evidence", {})
    if not isinstance(evidence, dict):
        return ["evidence"]
    required = evidence.get("requiredForSuccess") is True
    groups = require_string_list(
        evidence.get("requiredLabelGroups"),
        f"target {target.get('id', '<unknown>')}.evidence.requiredLabelGroups",
        required=schema_version == 2 and required,
    )
    if schema_version == 1 and required and not groups:
        return [] if found_labels else ["evidence"]
    missing: list[str] = []
    for group in groups:
        labels = require_string_list(
            evidence.get(group),
            f"target {target.get('id', '<unknown>')}.evidence.{group}",
            required=True,
        )
        if not any(label in found_labels for label in labels):
            missing.append(group)
    return missing


def evidence_required(target: dict[str, Any]) -> bool:
    evidence_config = target.get("evidence", {})
    return isinstance(evidence_config, dict) and evidence_config.get(
        "requiredForSuccess",
        False,
    ) is True


def release_record_draft_value(
    logs: list[str], contract: dict[str, Any]
) -> str | None:
    records = contract.get("releaseRecords")
    if not isinstance(records, dict):
        return None
    labels = require_string_list(
        records.get("draftLabels"),
        "releaseRecords.draftLabels",
        required=True,
    )
    for line in reversed(logs):
        for label in labels:
            prefix = f"{label}:"
            if line.startswith(prefix):
                value = line[len(prefix) :].strip()
                if value:
                    return value
    return None


def print_pending_release_record(logs: list[str], contract: dict[str, Any]) -> None:
    value = release_record_draft_value(logs, contract)
    if value is None:
        return
    print(f"Release record draft pending review: {redact(value, contract)}")
    print("Use the record command only after explicit recovery confirmation.")


def finalize_release_record_after_build(
    project: Path,
    logs: list[str],
    contract: dict[str, Any],
) -> None:
    records = contract.get("releaseRecords")
    if not isinstance(records, dict):
        return
    if records.get("autoRecordAfterBuildSuccess") is not True:
        print_pending_release_record(logs, contract)
        return
    value = release_record_draft_value(logs, contract)
    if value is None:
        raise SystemExit(
            "successful package job did not expose the required release record draft"
        )
    event_file = resolve_event_file(value, base_dir=project)
    complete_release_record_locally(project, contract, event_file)
    print("Release record completed automatically after successful package job.")
    identity = contract.get("gitIdentity")
    if isinstance(identity, dict) and identity.get("tagPushRequired") is True:
        print(
            "Remote package tag push remains required. Use the separately "
            "confirmed push-tag flow with --event-file "
            + redact(str(event_file), contract)
            + "."
        )


def run_contract_command(
    project: Path,
    contract: dict[str, Any],
    command_key: str,
    event_file: Path,
) -> None:
    records = contract.get("releaseRecords")
    if not isinstance(records, dict):
        raise SystemExit("project contract does not define releaseRecords")
    command = require_command(records.get(command_key), f"releaseRecords.{command_key}")
    result = subprocess.run(
        [*command, "--event-file", str(event_file)],
        cwd=project,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        print(redact(result.stdout.rstrip(), contract))
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "unknown error"
        raise SystemExit(
            f"releaseRecords.{command_key} failed: {redact(detail, contract)}"
        )


def resolve_event_file(value: str, *, base_dir: Path | None = None) -> Path:
    event_file = Path(value).expanduser()
    if not event_file.is_absolute() and base_dir is not None:
        event_file = base_dir / event_file
    event_file = event_file.resolve()
    if not event_file.is_file():
        raise SystemExit(f"release record draft not found: {event_file}")
    return event_file


def complete_release_record_locally(
    project: Path,
    contract: dict[str, Any],
    event_file: Path,
) -> None:
    run_contract_command(project, contract, "tagCommand", event_file)
    run_contract_command(project, contract, "appendCommand", event_file)


def run_record(args: argparse.Namespace) -> int:
    if not args.confirm_record:
        raise SystemExit("refusing record without --confirm-record")
    project = Path(args.project).expanduser().resolve()
    contract = load_contract(project, args.contract)
    event_file = resolve_event_file(args.event_file)
    complete_release_record_locally(project, contract, event_file)
    identity = contract.get("gitIdentity")
    if isinstance(identity, dict) and identity.get("tagPushRequired") is True:
        print(
            "Release record completed locally. This command did not perform a "
            "remote tag push; package-tag remote handling uses the separately "
            "confirmed push-tag flow."
        )
    else:
        print("Release record completed locally.")
    return 0


def run_push_tag(args: argparse.Namespace) -> int:
    if not args.confirm_push:
        raise SystemExit("refusing remote tag push without --confirm-push")
    project = Path(args.project).expanduser().resolve()
    contract = load_contract(project, args.contract)
    identity = contract.get("gitIdentity")
    if not isinstance(identity, dict) or identity.get("tagPushRequired") is not True:
        raise SystemExit("project contract does not require remote package tags")
    event_file = resolve_event_file(args.event_file)
    run_contract_command(project, contract, "pushCommand", event_file)
    return 0


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=os.getcwd())
    parser.add_argument("--contract", default=DEFAULT_CONTRACT_PATH)
    subparsers = parser.add_subparsers(dest="command", required=True)

    status = subparsers.add_parser("status")
    status.add_argument("--project", default=argparse.SUPPRESS)
    status.add_argument("--contract", default=argparse.SUPPRESS)
    status.add_argument("--json", action="store_true")
    status.set_defaults(func=run_status)

    build = subparsers.add_parser("build")
    build.add_argument("--project", default=argparse.SUPPRESS)
    build.add_argument("--contract", default=argparse.SUPPRESS)
    build.add_argument("--target", required=True)
    build.add_argument("--option", action="append", default=[])
    build.add_argument("--confirm-build", action="store_true")
    build.add_argument("--confirm-upload", action="store_true")
    build.add_argument("--poll-interval", type=float, default=1.0)
    build.set_defaults(func=run_build)

    record = subparsers.add_parser("record")
    record.add_argument("--project", default=argparse.SUPPRESS)
    record.add_argument("--contract", default=argparse.SUPPRESS)
    record.add_argument("--event-file", required=True)
    record.add_argument("--confirm-record", action="store_true")
    record.set_defaults(func=run_record)

    push_tag = subparsers.add_parser("push-tag")
    push_tag.add_argument("--project", default=argparse.SUPPRESS)
    push_tag.add_argument("--contract", default=argparse.SUPPRESS)
    push_tag.add_argument("--event-file", required=True)
    push_tag.add_argument("--confirm-push", action="store_true")
    push_tag.set_defaults(func=run_push_tag)
    return parser


def main() -> int:
    parser = make_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
