"""Regression tests for links between guide pages and the commands they document."""

from __future__ import annotations

import os
import re
import shlex
import unittest
from pathlib import Path

import markdown
import yaml


ROOT = Path(__file__).parents[1]

MINI_AWS_RUNBOOK = "https://github.com/redhat-et/enmaas-mini/blob/main/docs/testing/aws-pricetag.md"


class MkDocsTestLoader(yaml.SafeLoader):
    """Read MkDocs YAML without importing tagged Python objects."""


def preserve_python_name_as_text(loader, suffix, node):
    """Keep MkDocs' python/name tags as inert text for the nav contract test."""
    return suffix


MkDocsTestLoader.add_multi_constructor(
    "tag:yaml.org,2002:python/name:", preserve_python_name_as_text
)


def nav_leaves(entries):
    """Yield leaf pages from a nested MkDocs navigation section."""
    for item in entries:
        title, target = next(iter(item.items()))
        if isinstance(target, list):
            yield from nav_leaves(target)
        elif title != "Overview":
            yield title, target


def nav_section(entries, name):
    """Return the first nested navigation section titled ``name``."""
    for item in entries:
        title, target = next(iter(item.items()))
        if title == name and isinstance(target, list):
            return target
        if isinstance(target, list):
            found = nav_section(target, name)
            if found is not None:
                return found
    return None


class GuideContractTests(unittest.TestCase):
    def test_pricetag_collapsed_sections_render_markdown(self):
        base = ROOT / "docs/quickstarts/remote-gateway-pricetag"
        for path in base.glob("*.md"):
            source = path.read_text(encoding="utf-8")
            for block in re.findall(r"<details[^>]*>.*?</details>", source, re.DOTALL):
                with self.subTest(page=path.name, summary=block.split("</summary>")[0]):
                    rendered = markdown.markdown(
                        block, extensions=["md_in_html", "tables", "pymdownx.superfences"]
                    )
                    if re.search(r"\[[^\]]+\]\([^)]+\)", block):
                        self.assertIn('<a href="', rendered)
                    if "```" in block:
                        self.assertIn("<pre", rendered)
                        self.assertNotIn("```", rendered)
                    if "| ---" in block:
                        self.assertIn("<table>", rendered)
        source = (base / "README.md").read_text(encoding="utf-8")
        rendered = markdown.markdown(
            source, extensions=["md_in_html", "pymdownx.superfences"]
        )
        self.assertIn(f'href="{MINI_AWS_RUNBOOK}"', rendered)

    def test_every_scenario_nav_page_is_linked_from_the_scenarios_index(self):
        config = yaml.load(
            (ROOT / "mkdocs.yml").read_text(encoding="utf-8"),
            Loader=MkDocsTestLoader,
        )
        scenario_nav = nav_section(config["nav"], "Examples")
        self.assertIsNotNone(scenario_nav, "mkdocs.yml needs an Examples navigation section")
        index = (ROOT / "docs/examples/README.md").read_text(encoding="utf-8")
        for title, target in nav_leaves(scenario_nav):
            relative = os.path.relpath(ROOT / "docs" / target, ROOT / "docs/examples")
            with self.subTest(scenario=title, target=relative):
                self.assertIn(f"]({relative})", index)

    def test_older_vm_copy_command_lists_helper_sources(self):
        """The helper copy command must name every source from the Mini checkout.

        The helpers themselves live in the enmaas-mini repository, so this test
        checks the shape of the documented sources rather than their presence on
        the documentation build host.
        """
        guide = (ROOT / "docs/examples/praxis-quotas/README.md").read_text(
            encoding="utf-8"
        )
        section = guide.split("## Update the helpers on an existing VM", 1)[1]
        section = section.split("\n## ", 1)[0]
        code = re.search(r"```console\s*(.*?)```", section, re.DOTALL)
        self.assertIsNotNone(code, "the older-VM commands need a console block")
        tokens = shlex.split(code.group(1).replace("\\\n", " "))
        scp_index = tokens.index("scp")
        arguments = tokens[scp_index + 1 :]
        sources = []
        while arguments:
            item = arguments.pop(0)
            if item == "-p":
                continue
            if item in {"-o", "-i"}:
                self.assertTrue(arguments, f"missing value for scp {item}")
                arguments.pop(0)
                continue
            sources.append(item)

        self.assertGreaterEqual(len(sources), 2, "scp needs sources and a destination")
        destination = sources.pop()
        self.assertTrue(destination.startswith("$RHEL_HOST:"))
        self.assertIn("scripts/common/providers", sources)
        for source in sources:
            with self.subTest(source=source):
                self.assertTrue(
                    source.startswith("scripts/common/"),
                    f"helper source is not part of the Mini checkout: {source}",
                )
                self.assertFalse(
                    source.startswith("scripts/common/../"),
                    f"helper source escapes the Mini checkout: {source}",
                )


if __name__ == "__main__":
    unittest.main()
