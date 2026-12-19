import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import snapshot as s

HEAD = """pbs.example:
                                                      Req'd    Req'd    Elap
Job ID          Username Queue    Jobname SessID NDS TSK Memory Time S Time
--------------- -------- -------- -------
"""
ROW = '1345[].pbs* tester* batch vasp 1 1 32 1gb 72:00 R 04:21\n'


class Checks(unittest.TestCase):
    def test_empty(self):
        for raw in ('', HEAD):
            with patch.object(s, 'query', return_value=raw) as query:
                self.assertEqual(s.snapshot()['jobs'], [])
                query.assert_called_once_with('-u', s.USER)

    def test_fail_closed(self):
        for error, code in [(FileNotFoundError(), 31), (subprocess.TimeoutExpired('qstat', 1), 33),
                            (ValueError(), 34)]:
            with patch.object(s, 'query', side_effect=error), self.assertRaises(SystemExit) as exc:
                s.snapshot()
            self.assertEqual(exc.exception.code, code)
        for raw in ('failure', HEAD + '123* bad', HEAD + ROW + ROW):
            with self.assertRaises(ValueError):
                s.table(raw)

    def test_owner_and_filter(self):
        raw = HEAD + ROW + '123.pbs test* batch other -- 1 1 1gb 72:00 Q --\n'
        details = {'Jobs': {
            '1345[].pbs': {'Job_Owner': s.USER + '@node', 'Job_Name': 'NEB',
                           'resources_used': {'walltime': '04:21:59'},
                           'Variable_List': {'private': 'hidden'}},
            '123.pbs': {'Job_Owner': 'other@node', 'Job_Name': 'hidden'}}}
        with patch.object(s, 'query', side_effect=[raw, json.dumps(details)]) as query:
            report = s.snapshot()
            self.assertTrue(report['partial'])
            query.assert_called_with('-f', '-F', 'json', '1345[]', '123')
            self.assertEqual(report['jobs'][0]['walltime'], '04:21:59')
            self.assertNotIn('hidden', json.dumps(report))

    def test_detail_failure(self):
        with patch.object(s, 'query', side_effect=[HEAD + ROW, 'broken']):
            result = s.snapshot()
            self.assertEqual(result['jobs'][0]['state'], 'R')
            self.assertTrue(result['partial'])

    def test_neb(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(s, 'ROOTS', (tmp,)):
            root = tmp + '/job'
            os.makedirs(root + '/00')
            os.mkdir(root + '/01')
            open(root + '/INCAR', 'w').close()
            with open(root + '/01/OSZICAR', 'w') as f:
                f.write(' 7 F= -2.00 E0= -2.51E+02\n8 F= -3 E0= -2.50E+02\n')
            os.symlink(root + '/01/OSZICAR', root + '/00/OSZICAR')
            rows = s.tails(root)
            self.assertEqual(len(rows), 1)
            self.assertEqual((rows[0]['step'], rows[0]['image'], rows[0]['E0_eV']), (8, '01', -250))
            self.assertEqual(s.tails(tmp + '-other/job'), [])


if __name__ == '__main__':
    unittest.main()
