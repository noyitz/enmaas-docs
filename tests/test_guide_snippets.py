import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUIDES = sorted(
    [
        *(ROOT / 'docs' / 'quickstarts').rglob('*.md'),
        ROOT / 'docs' / 'deploy' / 'bootc.md',
        ROOT / 'docs' / 'deploy' / 'bootc-vllm.md',
    ]
)
SHELL_BLOCK = re.compile(r'^```(?:console|sh|bash)\n(.*?)^```\s*$', re.M | re.S)
LINK = re.compile(r'\]\(([^)\s]+?)(#[^)]*)?\)')


class GuideSnippets(unittest.TestCase):
    def test_shell_examples_parse(self):
        for path in GUIDES:
            for index, body in enumerate(SHELL_BLOCK.findall(path.read_text()), 1):
                with self.subTest(path=path.name, block=index):
                    result = subprocess.run(
                        ['bash', '-n'], input=body, text=True,
                        capture_output=True, check=False,
                    )
                    self.assertEqual(
                        result.returncode, 0,
                        f'{path.relative_to(ROOT)} shell block {index} does not parse',
                    )

    def test_relative_links_resolve(self):
        for path in GUIDES:
            for target in (match.group(1) for match in LINK.finditer(path.read_text())):
                if re.match(r'^(https?:|mailto:|#)', target):
                    continue
                with self.subTest(path=path.name, target=target):
                    self.assertTrue(
                        (path.parent / target.split('#')[0]).resolve().exists(),
                        f'{path.relative_to(ROOT)} links to missing {target}',
                    )

    def test_bad_remote_user_url_keeps_terminal_open_and_clears_credentials(self):
        document = (ROOT / 'docs/quickstarts/remote-gateway/users.md').read_text()
        blocks = re.findall(r'^```console\n(.*?)^```', document, re.M | re.S)
        validation = next(
            block for block in blocks
            if block.startswith('PRAXIS_URL="${PRAXIS_URL%/}"')
        )
        code = "set -eu\nPRAXIS_URL=http://invalid PRAXIS_CALLER_JWT=dummy PRAXIS_CA=''\n"
        proc = subprocess.run(
            ['bash', '-c', code + validation + """
printf 'URL:%s\\nJWT:%s\\nSHELL_ALIVE\\n' "${PRAXIS_URL:-}" "${PRAXIS_CALLER_JWT:-}"
"""],
            text=True, capture_output=True, check=False,
        )
        self.assertIn('URL:\nJWT:\n', proc.stdout)


if __name__ == '__main__':
    unittest.main()
