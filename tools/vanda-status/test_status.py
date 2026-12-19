"""End-to-end offline checks. Stub SSH and PBS, use real shell and OpenSSL."""
import getpass
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml
import status


class StatusTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.request = self.tmp / 'request'
        cert = status.prepare(self.request)
        here = Path(__file__).resolve().parent
        workflow = yaml.safe_load((here.parents[1] / status.WORKFLOW).read_text())
        self.steps = workflow['jobs']['status']['steps']
        self.sha = 'a' * 40
        self.env = dict(os.environ, RUNNER_TEMP=tmp.name, GITHUB_SHA=self.sha,
                        GITHUB_RUN_ID='37', GITHUB_RUN_ATTEMPT='1', GATE='dGVzdA==',
                        GITHUB_REPOSITORY=status.REPO, RELAY='example.invalid',
                        CERT=str(cert), COLLECTOR=str(here/'snapshot.py'),
                        PATH=tmp.name + os.pathsep + os.environ['PATH'])
        self.mock('gh', '''case "$*" in
        *recipient.pem*) cat "$CERT";;
        *snapshot.py*) cat "$COLLECTOR";;
        *) exit 1;;
        esac''')
        self.mock('sleep', 'exit 0')
        self.mock('ssh', '''while (( $# > 1 )); do shift; done
        bash -c "$1"''')
        self.mock('qstat', 'exit 0')

    def mock(self, tool, script):
        path = self.tmp / tool
        path.write_text('#!/bin/bash\n' + script + '\n')
        path.chmod(0o700)

    def run_steps(self):
        for step in self.steps:
            result = subprocess.run(['bash', '-ec', step['run']], env=self.env,
                                    capture_output=True, text=True, timeout=15)
            if result.returncode:
                break
        return result

    def test_roundtrip(self):
        self.mock('qstat', '''if [[ "$1" == "-u" ]]; then
          printf "pbs:\\nJob ID User Queue Jobname S Time\\n123.pbs test q hidden-title R 01:00\\n"
        else
          printf '{"Jobs":{"123.pbs":{"Job_Owner":"%s@server","Job_Name":"hidden-title","job_state":"R"}}}' "$(id -un)"
        fi''')
        result = self.run_steps()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('hidden-title', result.stdout + result.stderr)
        self.assertNotIn('example.invalid', result.stdout + result.stderr)
        self.assertNotIn(self.env['GATE'], result.stdout + result.stderr)
        log = '\n'.join('2026-01-01T00:01:01.297Z ' + l for l in result.stdout.splitlines())
        args = [log, self.request, self.sha, 37, 1, getpass.getuser()]
        doc = status.read_report(*args)
        self.assertEqual(doc['jobs'][0]['name'], 'hidden-title')
        for pos, bad in [(0, log + '\n' + log), (0, log.replace('END PBS CMS', '')),
                         (2, 'b'*40), (3, 38), (4, 2), (5, 'different-account')]:
            copy = args.copy()
            copy[pos] = bad
            with self.assertRaises(ValueError):
                status.read_report(*copy)
        with self.assertRaises(ValueError):
            status.read_report(*args, max_age=-60)

    def test_downstream_refused(self):
        self.mock('ssh', '''while [[ "$1" != "-E" ]]; do shift; done
        echo "Authenticated to example.invalid" > "$2"
        echo "Connection refused on example.invalid" >&2
        exit 255''')
        result = self.run_steps()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('downstream after relay authentication, connection refused', result.stdout)
        self.assertIn('Attempt 2', result.stdout)
        self.assertNotIn('example.invalid', result.stdout + result.stderr)

    def test_empty_queue(self):
        result = self.run_steps()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(status.read_report(result.stdout, self.request, self.sha, 37, 1,
                                            getpass.getuser())['jobs'], [])

    def test_pbs_failure(self):
        self.mock('qstat', 'exit 1')
        result = self.run_steps()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('PBS query failed', result.stdout)
        self.assertNotIn('BEGIN PBS CMS', result.stdout)

    def test_wrong_host(self):
        self.mock('ssh', 'echo "Host key verification failed" >&2; exit 255')
        result = self.run_steps()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Host key verification failed', result.stdout)
        self.assertNotIn('Attempt 2', result.stdout)


if __name__ == '__main__':
    unittest.main()
