from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from wikidisputes_coding.config import load_yaml_like
from wikidisputes_coding.context import TARGET_END, TARGET_START, UtteranceContext


DEFAULT_PROMPT_DIR = Path("prompts/v0.1.0/base")

TASK_CODEBOOK_FILES = {
    "knowledge_staking": "knowledge_staking.md",
    "knowledge_integration": "knowledge_integration.md",
    "discourse_controls": "discourse_controls.md",
}

TASK_TEMPLATE_FILES = {
    "knowledge_staking": "knowledge_staking_user.jinja",
    "knowledge_integration": "knowledge_integration_user.jinja",
    "discourse_controls": "discourse_controls_user.jinja",
}

TASK_EXAMPLE_CONSTRUCTS = {
    "knowledge_staking": "knowledge_staking",
    "knowledge_integration": "knowledge_integration",
    "discourse_controls": "discourse_controls",
}


@dataclass(frozen=True)
class RenderedPrompt:
    task: str
    system_text: str
    user_text: str
    full_text: str
    static_prefix: str
    prompt_hash: str
    static_prefix_hash: str


@dataclass(frozen=True)
class PromptAssets:
    system_template: str
    user_template: str
    codebook: str
    schema: str
    examples: str


def render_prompt_from_config(
    *,
    task: str,
    context: UtteranceContext,
    config_path: Path,
    repo_root: Path | None = None,
    prompt_dir: Path = DEFAULT_PROMPT_DIR,
    include_examples: bool = True,
) -> RenderedPrompt:
    repo_root = repo_root or Path.cwd()
    config = load_yaml_like(config_path)
    assets = load_prompt_assets(
        task=task,
        config=config,
        repo_root=repo_root,
        prompt_dir=prompt_dir,
        include_examples=include_examples,
    )
    return render_prompt(task=task, context=context, assets=assets)


def load_prompt_assets(
    *,
    task: str,
    config: dict[str, Any],
    repo_root: Path,
    prompt_dir: Path = DEFAULT_PROMPT_DIR,
    include_examples: bool = True,
) -> PromptAssets:
    _validate_task(task)
    prompt_root = _resolve(prompt_dir, repo_root)
    system_template = (prompt_root / "system.md").read_text(encoding="utf-8").strip()
    user_template = (prompt_root / TASK_TEMPLATE_FILES[task]).read_text(encoding="utf-8").strip()
    codebook = _read_task_codebook(task, config, repo_root)
    schema = _read_task_schema(task, config, repo_root)
    examples = _read_task_examples(task, config, repo_root) if include_examples else "No examples configured."
    return PromptAssets(
        system_template=system_template,
        user_template=user_template,
        codebook=codebook,
        schema=schema,
        examples=examples,
    )


def render_prompt(
    *,
    task: str,
    context: UtteranceContext,
    assets: PromptAssets,
) -> RenderedPrompt:
    _validate_task(task)
    dispute_context, target_utterance = split_context_text(context.context_text)
    static_values = {
        "codebook": assets.codebook,
        "schema": assets.schema,
        "examples": assets.examples,
    }
    static_prefix = "\n\n".join(
        [
            "## System",
            assets.system_template,
            "## Static Task Prefix",
            _render_template(
                assets.user_template,
                {
                    **static_values,
                    "dispute_context": "",
                    "target_utterance": "",
                },
            ).split("## Dispute Context", 1)[0].rstrip(),
        ]
    ).rstrip()

    user_text = _render_template(
        assets.user_template,
        {
            **static_values,
            "dispute_context": dispute_context,
            "target_utterance": target_utterance,
        },
    )
    full_text = "\n\n".join(["## System", assets.system_template, "## User", user_text]).rstrip()
    return RenderedPrompt(
        task=task,
        system_text=assets.system_template,
        user_text=user_text,
        full_text=full_text,
        static_prefix=static_prefix,
        prompt_hash=_stable_hash(full_text),
        static_prefix_hash=_stable_hash(static_prefix),
    )


def split_context_text(context_text: str) -> tuple[str, str]:
    if TARGET_START not in context_text or TARGET_END not in context_text:
        return context_text.strip(), ""
    before, target_and_after = context_text.split(TARGET_START, 1)
    target, after = target_and_after.split(TARGET_END, 1)
    dispute_context = (before + after).strip()
    return dispute_context, target.strip()


def _read_task_codebook(task: str, config: dict[str, Any], repo_root: Path) -> str:
    codebook = config.get("codebook") or {}
    files = codebook.get("files") or []
    target_name = TASK_CODEBOOK_FILES[task]
    for file_path in files:
        path = _resolve(str(file_path), repo_root)
        if path.name == target_name:
            return path.read_text(encoding="utf-8").strip()
    raise ValueError(f"codebook file not configured for task: {task}")


def _read_task_schema(task: str, config: dict[str, Any], repo_root: Path) -> str:
    schemas = config.get("schemas") or {}
    schema_path = schemas.get(task)
    if not schema_path:
        raise ValueError(f"schema not configured for task: {task}")
    path = _resolve(str(schema_path), repo_root)
    parsed = json.loads(path.read_text(encoding="utf-8"))
    return json.dumps(parsed, sort_keys=True, indent=2)


def _read_task_examples(task: str, config: dict[str, Any], repo_root: Path) -> str:
    codebook = config.get("codebook") or {}
    files = codebook.get("files") or []
    example_paths = [_resolve(str(file_path), repo_root) for file_path in files if str(file_path).endswith(".jsonl")]
    rows: list[str] = []
    construct = TASK_EXAMPLE_CONSTRUCTS[task]
    for path in example_paths:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            if item.get("construct") == construct:
                rows.append(json.dumps(item, sort_keys=True))
    return "\n".join(rows) if rows else "No examples configured."


def _render_template(template: str, values: dict[str, str]) -> str:
    rendered = template
    for key in sorted(values):
        rendered = rendered.replace("{{ " + key + " }}", values[key])
    return rendered.rstrip() + "\n"


def _resolve(path: str | Path, repo_root: Path) -> Path:
    candidate = Path(path)
    return candidate if candidate.is_absolute() else repo_root / candidate


def _validate_task(task: str) -> None:
    if task not in TASK_TEMPLATE_FILES:
        raise ValueError(f"unsupported prompt task: {task}")


def _stable_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
