"""The answer path must never depend on a usage-gated provider.

Background: the answer pipeline used to default to Anthropic (`omni-claude-
sonnet`). Commit 01c0c77 ("llm: drop Anthropic defaults; non-gated deepseek
models everywhere") repointed every code default, but it shipped no test, so
nothing noticed that the two places an operator actually copies a model name
from -- the `answer` block in docs/QUICKSTART.md and the Pi extension's own
description -- still told people to run grader A on `claude-sonnet-5`. A
cancelled Anthropic subscription turns that into an HTTP 400 on every answer,
and `LLMClient.RETRY_STATUS` deliberately excludes 400, so there is no retry
and no warning: the tool just fails.

Each test here fails if its guard is reverted; that is the point of them.
"""

import ast
import pathlib
import re

from alexandria.cli import build_parser
from alexandria.llm import LLMClient

REPO = pathlib.Path(__file__).resolve().parent.parent

# Model families that need their own paid subscription/seat to route at all.
# `fable` is the other Anthropic family name used in this repo's calibration
# records. Matching is loose on purpose: the point is "did somebody write a
# model name here that Stanley has to be subscribed to", not exact IDs.
GATED = re.compile(r"anthropic|claude|sonnet|opus|haiku|fable", re.I)


def _model_valued_literals(*roots):
    """String literals that ARE a model choice: flag defaults, model= kwargs,
    and os.environ.get("..._MODEL", default) fallbacks.

    Deliberately excludes prose (docstrings, comments): the calibration records
    discuss claude models by name, and rewriting that history to satisfy a lint
    would destroy the evidence.
    """
    found = []
    for root in roots:
        for path in sorted((REPO / root).rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
                if (name == "add_argument" and node.args
                        and isinstance(node.args[0], ast.Constant)
                        and "model" in str(node.args[0].value)):
                    found += [(path, kw.value.value) for kw in node.keywords
                              if kw.arg == "default" and isinstance(kw.value, ast.Constant)
                              and isinstance(kw.value.value, str)]
                elif (isinstance(func, ast.Attribute) and func.attr == "get" and node.args
                      and isinstance(node.args[0], ast.Constant)
                      and "MODEL" in str(node.args[0].value) and len(node.args) > 1
                      and isinstance(node.args[1], ast.Constant)
                      and isinstance(node.args[1].value, str)):
                    found.append((path, node.args[1].value))
            for node in ast.walk(tree):
                if (isinstance(node, ast.keyword) and isinstance(node.value, ast.Constant)
                        and isinstance(node.value.value, str)
                        and (node.arg == "model" or (node.arg or "").endswith("_model"))):
                    found.append((path, node.value.value))
    return found


def test_no_model_choice_in_the_engine_names_a_gated_provider():
    offenders = {f"{path}:{value}" for path, value in _model_valued_literals("src", "scripts")
                 if GATED.search(value)}
    assert not offenders, (
        "these model defaults name a subscription-gated provider; the engine must "
        f"run on non-gated gateway models: {sorted(offenders)}")


def test_answer_cli_defaults_are_not_anthropic():
    answer = build_parser()._subparsers._group_actions[0].choices["answer"]
    defaults = {a.dest: a.default for a in answer._actions if a.dest}
    for flag in ("llm_model", "grader_a_model", "grader_b_model"):
        assert not GATED.search(str(defaults[flag])), (
            f"`alexandria answer --{flag.replace('_', '-')}` defaults to a "
            f"subscription-gated model: {defaults[flag]!r}")


def test_llmclient_default_model_is_not_anthropic():
    assert not GATED.search(LLMClient().model), LLMClient().model


def _fenced_commands(md_path):
    text = md_path.read_text(encoding="utf-8")
    return [block for block in re.findall(r"```[a-z]*\n(.*?)```", text, re.S)
            if re.search(r"\banswer\b", block)]


def test_quickstart_answer_commands_name_no_gated_model():
    blocks = _fenced_commands(REPO / "docs" / "QUICKSTART.md")
    assert blocks, "QUICKSTART.md no longer documents an `answer` command -- update this test"
    offenders = [line.strip() for block in blocks for line in block.splitlines()
                 if GATED.search(line)]
    assert not offenders, (
        "QUICKSTART.md tells operators to run `answer` on a subscription-gated "
        f"provider, which they will copy verbatim: {offenders}")


def test_pi_extension_never_names_a_gated_model():
    ext = REPO / "extensions" / "pi" / "alexandria.ts"
    offenders = [f"{i}: {line.strip()}" for i, line in enumerate(ext.read_text(
        encoding="utf-8").splitlines(), 1) if GATED.search(line)]
    assert not offenders, (
        "the Pi extension still describes `alexandria-answer` as running on a "
        f"subscription-gated provider: {offenders}")
