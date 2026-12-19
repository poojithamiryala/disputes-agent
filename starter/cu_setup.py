"""Loads a credit union's setup (config/*.json) and renders it into the system prompt.

The prompt template (prompts/system.md) holds the disputes behavior; the setup holds one credit
union's values. Template syntax, kept deliberately small:

    {{section.key}}                      a value from the setup
    {{section.list|or}}                  a list joined with "or"; |quoted puts each item in quotes
    {{#if behaviors.x}}                  on its own line: the lines up to {{else}} or {{/if}}
    ...                                  are kept only when the switch is true; blocks can nest
    {{else}}
    ...
    {{/if}}

Single braces like {provisional_credit_due} are left alone: those are filled from ClaimDesk at
run time by the model. Anything wrong (missing key, no approver, unknown checklist field) stops
the chat at startup instead of silently changing what the agent does.
"""
import json
import re

IF_LINE = re.compile(r"^\s*\{\{#if ([\w.]+)\}\}\s*$")
ELSE_LINE = re.compile(r"^\s*\{\{else\}\}\s*$")
END_LINE = re.compile(r"^\s*\{\{/if\}\}\s*$")
VALUE = re.compile(r"\{\{([\w.]+)(?:\|(or|quoted))?\}\}")


def _get(setup, path):
    node = setup
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(f"setup is missing '{path}'")
        node = node[part]
    return node


def _render_value(value, fmt=None):
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, list):
        if value and all(isinstance(v, dict) and "field" in v for v in value):
            return "; ".join(f'{v["field"]} ({v["covers"]})' for v in value)
        if fmt == "quoted":
            return ", ".join(f'"{v}"' for v in value)
        return (" or " if fmt == "or" else ", ").join(str(v) for v in value)
    if isinstance(value, dict):
        return ", ".join(f"{k}: {v}" for k, v in value.items())
    return str(value)


def load_setup(path, tools):
    setup = json.load(open(path, encoding="utf-8"))
    for name, section in setup.items():
        if isinstance(section, dict) and not section.get("approved_by"):
            raise ValueError(f"{path}: section '{name}' has no approved_by")
    allowed = set(next(t for t in tools if t["name"] == "create_claim")
                  ["input_schema"]["properties"]["answers"]["properties"])
    for claim_type, items in setup["claims"]["checklist"].items():
        for item in items:
            if item["field"] not in allowed:
                raise ValueError(f"{path}: checklist field '{item['field']}' ({claim_type}) isn't a ClaimDesk answer")
    return setup


def _switch(setup, path):
    on = _get(setup, path)
    if not isinstance(on, bool):
        raise ValueError(f"'{path}' is used in {{{{#if}}}} but isn't true/false")
    return on


def render(template, setup):
    out, stack = [], []  # stack of (switch on?, in else part?)
    for n, line in enumerate(template.splitlines(), 1):
        if m := IF_LINE.match(line):
            stack.append([_switch(setup, m.group(1)), False])
        elif ELSE_LINE.match(line):
            if not stack:
                raise ValueError(f"prompt line {n}: {{{{else}}}} without {{{{#if}}}}")
            stack[-1][1] = True
        elif END_LINE.match(line):
            if not stack:
                raise ValueError(f"prompt line {n}: {{{{/if}}}} without {{{{#if}}}}")
            stack.pop()
        elif all(on != in_else for on, in_else in stack):
            out.append(line)
    if stack:
        raise ValueError("prompt template has an {{#if}} without {{/if}}")
    text = VALUE.sub(lambda m: _render_value(_get(setup, m.group(1)), m.group(2)), "\n".join(out) + "\n")
    if "{{" in text:
        raise ValueError("prompt template has a {{...}} tag that isn't on its own line or isn't known")
    return text
