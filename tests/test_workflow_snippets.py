"""Execute failure-prone guide commands without network or cloud mutations."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def console_block(page, marker):
    source = (ROOT / 'docs' / page).read_text()
    return next(block for block in re.findall(r'^```console\n(.*?)^```', source, re.M | re.S)
                if marker in block)


@unittest.skipUnless(shutil.which('jq'), 'jq is needed to execute these guide examples')
class WorkflowSnippets(unittest.TestCase):
    def test_bulk_budget_failure_stops_before_key_issuance(self):
        block = console_block('quickstarts/remote-gateway-pricetag/users.md', 'while IFS=')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            roster = root / 'docs/examples/pricetag/users-100.json'
            roster.parent.mkdir(parents=True)
            roster.write_text(json.dumps([{'subject': 'carol', 'name': 'Carol'}]))
            client = root / 'client'
            client.mkdir()
            (client / 'admin.key').write_text('synthetic-admin-key')
            (client / 'ca.pem').write_text('synthetic-ca')
            api = root / 'scripts/pricetag/api'
            api.parent.mkdir(parents=True)
            api.write_text('''import os, pathlib, sys
with pathlib.Path(os.environ['CALL_LOG']).open('a') as log:
    log.write(sys.argv[2] + '\\n')
sys.exit(1 if sys.argv[2].endswith('/budgets') else 0)
''')
            log = root / 'calls'
            env = dict(os.environ, DOCS_REPO=str(root), REPO=str(root),
                       CLIENT_DIR=str(client), GATEWAY_URL='https://gateway.example.com:8443',
                       CALL_LOG=str(log), TMPDIR=str(root))
            result = subprocess.run(['bash', '-c', block], env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(log.read_text().splitlines(),
                             ['/api/v1/management/users', '/api/v1/management/budgets'])

    def run_saved_config(self, catalog):
        block = console_block('quickstarts/remote-gateway-pricetag/clients.md', '--arg base')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'alice.key').write_text('synthetic-key')
            (root / 'opencode.json').write_text('{"previous":"working"}\n')
            (root / 'opencode').write_text('previous launcher\n')
            catalog_file = root / 'catalog.json'
            catalog_file.write_text(catalog)
            # Only replace HTTPS catalog delivery. Execute the documented jq and writes.
            stub = '''curl() {
  while [ "$#" -gt 0 ]; do
    if [ "$1" = -o ]; then cp "$CATALOG" "$2"; return; fi
    shift
  done
  return 1
}
'''
            env = dict(os.environ, CLIENT_DIR=str(root), MODEL='openai/removed-model',
                       GATEWAY_URL='https://gateway.example.com:8443', CATALOG=str(catalog_file))
            result = subprocess.run(['bash', '-c', stub + block], env=env,
                                    capture_output=True, text=True)
            return result, (root / 'opencode.json').read_text(), (root / 'opencode').read_text()

    def test_saved_config_selects_an_available_model_after_removal(self):
        catalog = {'data': [{'id': 'openai/current-model', 'praxis': {
            'apis': ['openai'], 'provider': 'openai', 'upstream_model': 'current-model',
            'context': 1000, 'output': 100}}]}
        result, config, _ = self.run_saved_config(json.dumps(catalog))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(config, 'catalog refresh emptied the saved configuration')
        self.assertEqual(json.loads(config)['model'], 'praxis-openai/openai/current-model')

    def test_invalid_catalog_preserves_existing_config_and_launcher(self):
        result, config, launcher = self.run_saved_config('{invalid json')
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(config, '{"previous":"working"}\n')
        self.assertEqual(launcher, 'previous launcher\n')

    def test_empty_catalog_response_preserves_existing_config_and_launcher(self):
        for catalog in ['', ' \n']:
            with self.subTest(catalog=catalog):
                result, config, launcher = self.run_saved_config(catalog)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(config, '{"previous":"working"}\n')
                self.assertEqual(launcher, 'previous launcher\n')

    def run_cleanup(self, journal):
        block = console_block('deploy/aws.md', 'aws ec2 terminate-instances')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            state = root / '.state/review-pricetag-real.json'
            state.parent.mkdir()
            state.write_text(json.dumps(journal))
            log = root / 'aws-calls'
            # Cloud calls are the boundary; run the real journal validation in Bash/jq.
            stub = '''aws_test_verify() { return 1; }  # Session wrapper rejects a stopped host.
python3() { test "$1" = "$AWS_TEST_REPO/scripts/aws/rhel-vm" && test "$2" = verify; }
aws() { printf '%s\\n' "$*" >> "$CALL_LOG"; }
'''
            env = dict(os.environ, AWS_TEST_REPO=str(root), RUN_PREFIX='review',
                       ACCOUNT='123456789012', REGION='us-east-1',
                       INSTANCE_ID='i-deadbeef', CALL_LOG=str(log))
            result = subprocess.run(['bash', '-c', stub + block], env=env,
                                    capture_output=True, text=True)
            return result, log.read_text() if log.exists() else ''

    def test_cleanup_uses_this_journal_instead_of_a_stale_instance_id(self):
        result, calls = self.run_cleanup({'AccountId': '123456789012', 'Region': 'us-east-1',
                                        'Prefix': 'review-pricetag-real',
                                        'InstanceId': 'i-0123456789abcdef0'})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('terminate-instances --region us-east-1 --instance-ids i-0123456789abcdef0', calls)
        self.assertNotIn('i-deadbeef', calls)

    def test_cleanup_rejects_a_mismatched_or_incomplete_journal(self):
        for field, value in [('AccountId', '999999999999'), ('Region', 'eu-central-1'),
                             ('Prefix', 'another-run'), ('InstanceId', None)]:
            with self.subTest(field=field):
                journal = {'AccountId': '123456789012', 'Region': 'us-east-1',
                           'Prefix': 'review-pricetag-real', 'InstanceId': 'i-0123456789abcdef0'}
                journal[field] = value
                result, calls = self.run_cleanup(journal)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(calls, '')

    def test_jwt_renewal_replaces_the_file_already_used_by_the_launcher(self):
        block = console_block('quickstarts/remote-gateway/users.md', 'Replacement caller JWT:')
        with tempfile.TemporaryDirectory() as directory:
            token = Path(directory) / 'caller.jwt'
            token.write_text('expired-token')
            env = dict(os.environ, CALLER_JWT=str(token))
            result = subprocess.run(['bash', '-c', block], env=env, input='replacement-token\n',
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(token.read_text(), 'replacement-token')
            self.assertNotIn('replacement-token', result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
