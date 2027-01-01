from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import access_receipt as access


def folder(*parents, role='writer'):
    return dict(kind='folder', shared=True, parents=list(parents), can_share=True,
                roles=[dict(type='anyone', role=role, discover=False)])


class AccountReview(unittest.TestCase):
    def setUp(self):
        self.notes = {'principal_a': 'first', 'principal_b': 'separate'}
        self.active = {'reader': {'read'}, 'other': {'read', 'write'}}
        self.before = self.snapshot(1)

    def connection(self, person, label, rights, **changes):
        # Synthetic connector data plane. Grant metadata is supplied separately.
        enabled = self.active.get(label, set())
        item = dict(app='app_' + label, resource='note_' + person, rights=rights,
                    grant='active', session='active', ui='connected', refresh='available')
        item.update(changes)
        item['read'] = 'denied'
        item['write'] = 'denied'
        if 'read' in enabled:
            self.assertTrue(self.notes[person])
            item['read'] = 'allowed'
        if 'write' in enabled:
            self.notes[person] = 'updated_' + label
            item['write'] = 'allowed'
        return item

    def snapshot(self, seq):
        principals = {}
        for name, label, rights in [('principal_a', 'reader', ['read']),
                                    ('principal_b', 'other', ['read', 'write'])]:
            route = self.connection(name, label, rights)
            principals[name] = dict(recovery=['fallback_' + name], apps=[route['app']],
                                    forwarding=[], grants={label: route})
        return dict(scope='fixture', sequence=seq, complete=True, principals=principals)

    def test_recovery_and_unaffected_principal(self):
        compromised = self.snapshot(2)
        affected = compromised['principals']['principal_a']
        affected['recovery'] = ['replacement']
        affected['apps'].append('added')
        affected['forwarding'].append('new_rule')
        affected['grants']['reader'].update(ui='disconnected', session='expired')
        report = access.accounts(compromised, self.before)
        a, b = report['principals']
        for key in ('recovery_changed', 'apps_newly_observed', 'forwarding_newly_observed',
                    'access_with_ui_disconnected', 'access_with_expired_session'):
            self.assertEqual(a['review'][key], 1)
        self.assertEqual(a['checks']['read_allowed_write_denied'], 1)
        self.assertIn('session_observation_changed', a['changes'])
        self.assertIn('ui_observation_changed', a['changes'])
        self.assertNotIn('grant_observation_changed', a['changes'])
        self.assertEqual(self.notes['principal_a'], 'first')
        self.assertTrue(b['same_projection'])
        self.assertFalse(b['review'])

        del self.active['reader']
        self.active['fresh'] = {'read', 'write'}
        restored = self.snapshot(3)
        routes = restored['principals']['principal_a']['grants']
        routes['reader'].update(ui='disconnected', grant='revoked', session='closed', refresh='disabled')
        routes['fresh'] = self.connection('principal_a', 'fresh', ['read', 'write'], app='app_reader')
        a, b = access.accounts(restored, compromised)['principals']
        self.assertEqual(a['checks']['revoked_and_both_denied'], 1)
        self.assertEqual(a['checks']['active_read_write_observed'], 1)
        self.assertEqual((a['checks']['read_allowed'], a['checks']['write_allowed']), (1, 1))
        self.assertEqual(a['changes']['forwarding_not_observed'], 1)
        self.assertTrue(b['same_projection'])
        self.assertEqual(b['checks']['write_allowed'], 1)
        self.assertEqual(self.notes, {'principal_a': 'updated_fresh', 'principal_b': 'updated_other'})

    def test_unavailable_expired_or_contradictory_evidence(self):
        sample = self.snapshot(2)
        row = sample['principals']['principal_a']
        grant = row['grants']['reader']
        grant.update(ui='disconnected', session='expired', grant='expired', write='unavailable')
        first = access.accounts(sample, self.before)['principals'][0]
        self.assertEqual(first['review']['access_with_inactive_grant'], 1)
        self.assertEqual(first['checks']['grant_expired'], 1)
        self.assertNotIn('grant_revoked', first['checks'])
        self.assertIn('write_unavailable', first['gaps'])
        grant.update(grant='revoked', write='allowed', resource='different')
        second = access.accounts(sample, self.before)['principals'][0]
        for key in ('access_outside_listed_rights', 'grant_alias_rebound', 'access_with_inactive_grant'):
            self.assertIn(key, second['review'])
        self.assertNotIn('revoked_and_both_denied', second['checks'])
        row.update(recovery=None, forwarding=None, grants=None)
        del sample['principals']['principal_b']
        sample['complete'] = False
        missing = access.accounts(sample, self.before)
        self.assertEqual(missing['prior_not_observed'], 1)
        self.assertFalse(missing['complete_selection'])
        self.assertIn('grants_unknown', missing['principals'][0]['gaps'])
        self.assertFalse(missing['principals'][0]['changes'])
        self.assertFalse(missing['principals'][0]['review'])

    def test_no_combining_different_grants_or_reusing_a_retired_alias(self):
        split = self.snapshot(2)
        grants = split['principals']['principal_a']['grants']
        grants['separate'] = dict(grants['reader'], rights=['write'], read='denied', write='allowed')
        result = access.accounts(split, self.before)['principals'][0]
        self.assertNotIn('active_read_write_observed', result['checks'])
        grants['reader'].update(grant='revoked', read='denied')
        later = self.snapshot(3)
        later['principals']['principal_a']['grants']['reader'].update(rights=['read', 'write'])
        review = access.accounts(later, split)['principals'][0]['review']
        self.assertIn('revoked_alias_active_again', review)
        self.assertIn('broader_rights_observed', review)
        self.assertIn('listed_access_denied', review)

    def test_pins_redaction_scope_and_replay(self):
        current = self.snapshot(2)
        for wrong in (dict(current, sequence=1), dict(current, scope='other')):
            with self.assertRaises(ValueError):
                access.accounts(wrong, self.before)
        extra = deepcopy(current)
        extra['principals']['principal_a']['unexpected'] = 'not permitted'
        with self.assertRaises(ValueError):
            access.accounts(extra, self.before)
        with tempfile.TemporaryDirectory() as tmp:
            prior, source, receipt = [Path(tmp, name) for name in ('a', 'b', 'c')]
            prior.write_text(json.dumps(self.before))
            source.write_text(json.dumps(current))
            sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
            command = [sys.executable, '-B', access.__file__, 'accounts', source, sha(source),
                       '--prior', prior, sha(prior), '--receipt', receipt]
            done = subprocess.run(command, capture_output=True, check=True)
            for marker in (b'principal_a', b'app_reader', b'fixture', b'fallback_', b'principal_b'):
                self.assertNotIn(marker, done.stdout + done.stderr + receipt.read_bytes())
            self.assertFalse(json.loads(receipt.read_bytes())['provider_verified'])
            for path in (prior, source):
                raw = path.read_bytes()
                path.write_bytes(raw + b' ')
                output = Path(tmp, 'failed')
                failed = subprocess.run(command[:-1] + [output], capture_output=True)
                self.assertNotEqual(failed.returncode, 0)
                self.assertFalse(output.exists())
                path.write_bytes(raw)


class Review(unittest.TestCase):
    def test_ancestor_not_assumed_to_be_grant_source(self):
        data = dict(scope='one', complete=True, items={
            'a': folder(), 'b': folder('a'), 'c': folder('b', role='reader'),
            'd': folder('e'), 'e': folder('d'), 'f': folder('absent')})
        out = access.sharing(data)
        self.assertEqual(out['totals']['folder']['anyone/writer'], 5)
        self.assertEqual(out['review']['b'], dict(matching_ancestors=['a'],
                                                   incomplete_path=False, inherited='unverified'))
        for key in 'def':
            self.assertTrue(out['review'][key]['incomplete_path'])
        self.assertNotIn('c', out['review'])

    def test_drift_and_partial_pages(self):
        before = dict(scope='one', complete=True, items={
            'doc': folder(role='reader'), 'old': folder(), 'lost': folder()})
        prior = dict(kind='sharing', **access.sharing(before))
        after = dict(scope='one', complete=False, items={
            'doc': folder(), 'old': dict(folder(), can_share=False, roles=None),
            'new': dict(folder(), shared=False, roles=None)})
        out = access.sharing(after, prior)
        self.assertFalse(out['complete'])
        self.assertEqual(out['delta']['new_writer_signal'], ['doc'])
        self.assertEqual(out['delta']['not_observed'], ['lost'])
        self.assertEqual(out['items']['old']['status'], 'unknown')
        self.assertEqual(out['items']['new']['status'], 'reported_unshared')
        with self.assertRaises(ValueError):
            access.sharing(dict(after, scope='two'), prior)
        after['items']['old']['title'] = 'do not persist'
        with self.assertRaises(ValueError):
            access.sharing(after)

    def test_combined_loss_and_cycles(self):
        data = dict(available=['phone', 'pc'], unverified=['kit'],
                    routes={'mail': [['phone', 'pc'], ['kit'], ['sync']], 'sync': [['mail']],
                            'restore': [['pc', 'sync']], 'x': [['y']], 'y': [['x']]},
                    losses={'base': [], 'no_phone': ['phone'], 'both': ['phone', 'pc']})
        results = access.recovery(data)['scenarios']
        self.assertEqual(results['base']['restore'], 'reachable_in_model')
        self.assertEqual(results['no_phone']['restore'], 'needs_evidence')
        self.assertEqual(results['both']['restore'], 'no_recorded_path')
        self.assertEqual(results['base']['x'], 'no_recorded_path')
        for bad in [[[]], [['typo']]]:
            data['routes']['mail'] = bad
            with self.assertRaises(ValueError):
                access.recovery(data)

    def test_cli_pins_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'private-source'
            dest = Path(tmp) / 'review'
            src.write_text(json.dumps(dict(scope='local', complete=True, items={'a': folder()})))
            sha = hashlib.sha256(src.read_bytes()).hexdigest()
            command = [sys.executable, '-B', access.__file__, 'sharing', src, sha, '--receipt', dest]
            subprocess.run(command, check=True, capture_output=True)
            good = dest.read_bytes()
            self.assertIn('a', json.loads(good)['review'])
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(dest.read_bytes(), good)
            src.write_text('{}')
            command[-1] = Path(tmp) / 'other'
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertFalse(command[-1].exists())
            with self.assertRaises(ValueError):
                json.loads('{"k":1,"k":2}', object_pairs_hook=access.unique)


if __name__ == '__main__':
    unittest.main()
