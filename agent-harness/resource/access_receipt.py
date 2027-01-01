"""Project a local metadata snapshot or rehearse loss of a recovery dependency.

Read-only with respect to every provider. Only pseudonyms and role metadata
belong in the input. A matching ancestor is not proof of inheritance.
"""
import argparse
from collections import Counter
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from asset_receipt import private_output, write_private


def require(ok):
    if not ok:
        raise ValueError("invalid observation")


def alias(value):
    require(isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]+', value))
    return value


def aliases(items):
    require(isinstance(items, list))
    result = set(map(alias, items))
    require(len(result) == len(items))
    return result


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def grant(row):
    require(set(row) == {'type', 'role', 'discover'})
    require(row['type'] in ('user', 'group', 'domain', 'anyone'))
    require(row['role'] in ('owner', 'organizer', 'fileOrganizer', 'writer', 'reader', 'commenter'))
    require(row['discover'] is None or type(row['discover']) is bool)
    return row['type'], row['role'], row['discover']


def project(row):
    require(set(row) == {'kind', 'parents', 'shared', 'roles', 'can_share'})
    kind = row['kind']
    require(kind in ('folder', 'image', 'document', 'other'))
    parents = sorted(aliases(row['parents'])) if row['parents'] is not None else None
    shared, roles, can_share = row['shared'], row['roles'], row['can_share']
    require(all(x is None or type(x) is bool for x in (shared, can_share)))
    require(roles is None or isinstance(roles, list))
    grants = [grant(r) for r in roles or []]
    # Absent roles, incomplete visibility and contradictory samples cannot
    # be treated as removal. Preserve even a partial sighting of a writer.
    broad = sorted([g for g in grants if g[0] in ('anyone', 'domain')], key=str)
    status = 'unknown'
    if shared is False and not grants:
        status = 'reported_unshared'
    if shared is True and can_share is True and grants:
        status = 'observed'
    return dict(kind=kind, parents=parents, status=status, broad=sorted(map(list, broad), key=str),
                roles=dict(Counter(f'{t}/{r}' for t, r, _ in grants)))


def writer(row):
    return any(t == 'anyone' and r == 'writer' for t, r, _ in row['broad'])


def sharing(data, prior=None):
    require(set(data) == {'scope', 'complete', 'items'})
    scope = alias(data['scope'])
    require(type(data['complete']) is bool)
    items = {alias(k): project(v) for k, v in data['items'].items()}
    counts = {}
    review = {}
    for key, row in items.items():
        total = counts.setdefault(row['kind'], Counter())
        total['observed_items'] += 1
        total[row['status']] += 1
        for t, r in {(t, r) for t, r, _ in row['broad']}:
            total[f'{t}/{r}'] += 1
        if writer(row):
            seen = {key}
            pending = list(row['parents'] or [])
            missing = row['parents'] is None
            candidates = []
            while pending:
                parent = pending.pop()
                ancestor = items.get(parent)
                if parent in seen or not ancestor:
                    missing = True
                    continue
                seen.add(parent)
                if writer(ancestor):
                    candidates.append(parent)
                if ancestor['status'] == 'unknown' or ancestor['parents'] is None:
                    missing = True
                pending.extend(ancestor['parents'] or [])
            review[key] = dict(matching_ancestors=sorted(candidates),
                               incomplete_path=missing, inherited='unverified')
    result = dict(scope=scope, complete=data['complete'], items=items, totals=counts,
                  review=review)
    if prior is not None:
        require(prior['kind'] == 'sharing' and prior['scope'] == scope)
        old = prior['items']
        # Compare the projection only. A named user may have been replaced
        # with another of the same role, which this private summary cannot see.
        both = old.keys() & items.keys()
        result['delta'] = dict(
            newly_observed=sorted(items.keys() - old.keys()),
            not_observed=sorted(old.keys() - items.keys()),
            changed_projection=sorted(k for k in both if items[k] != old[k]),
            new_writer_signal=sorted(k for k in review if k in both and not writer(old[k])),
            writer_no_longer_observed=sorted(k for k in both if writer(old[k]) and not writer(items[k])))
    return result


def recovery(data):
    """Least fixed point. Alternative routes are OR, factors per route are AND.

    A cycle with no outside evidence never recovers itself. No external
    assumption (e.g. a formally independent identity) is added by default.
    """
    require(set(data) == {'available', 'unverified', 'routes', 'losses'})
    available, unknown = aliases(data['available']), aliases(data['unverified'])
    require(not (available & unknown))
    routes = {}
    for target, choices in data['routes'].items():
        require(isinstance(choices, list) and choices)
        routes[alias(target)] = [aliases(terms) for terms in choices]
        require(all(routes[target]))
    known = available | unknown | routes.keys()
    require(all(group <= known for choices in routes.values() for group in choices))

    def reachable(start, lost):
        found = start - lost
        while True:
            added = {k for k, choices in routes.items() if k not in found | lost
                     and any(terms <= found for terms in choices)}
            if not added:
                return found
            found.update(added)

    results = {}
    for scenario, removed in data['losses'].items():
        lost = aliases(removed)
        require(lost <= known)
        verified = reachable(available, lost)
        possible = reachable(available | unknown, lost)
        results[alias(scenario)] = {
            key: ('lost' if key in lost else 'reachable_in_model' if key in verified else
                  'needs_evidence' if key in possible else 'no_recorded_path')
            for key in sorted(routes)}
    require(routes and results)
    return {'scenarios': results}


ACCOUNT_LISTS = ('recovery', 'apps', 'forwarding')
CHECKS = ('read', 'write')
STATES = {
    'ui': ('connected', 'disconnected'),
    'session': ('active', 'expired', 'closed'),
    'grant': ('active', 'expired', 'revoked'),
    'refresh': ('available', 'disabled'),
    'read': ('allowed', 'denied', 'untested', 'unavailable'),
    'write': ('allowed', 'denied', 'untested', 'unavailable'),
}


def account_view(data):
    """An observation of each endpoint, never a source of permission."""
    require(set(data) == {'scope', 'sequence', 'complete', 'principals'})
    alias(data['scope'])
    require(type(data['sequence']) is int and data['sequence'] >= 0)
    require(type(data['complete']) is bool)
    principals = {}
    for principal, row in data['principals'].items():
        require(set(row) == {*ACCOUNT_LISTS, 'grants'})
        view = {k: None if row[k] is None else aliases(row[k]) for k in ACCOUNT_LISTS}
        grants = row['grants']
        if grants is not None:
            grants = dict(grants.items())
            for key, connection in grants.items():
                alias(key)
                require(set(connection) == {*STATES, 'app', 'resource', 'rights'})
                alias(connection['app'])
                alias(connection['resource'])
                require(all(connection[k] in (*states, 'unknown') for k, states in STATES.items()))
                if connection['rights'] is not None:
                    rights = aliases(connection['rights'])
                    require(rights <= set(CHECKS))
                    grants[key] = dict(connection, rights=rights)
        principals[alias(principal)] = dict(view, grants=grants)
    return principals


def inspect_connection(current, before, checks, review, gaps, changes):
    for field in STATES:
        state = current[field]
        if state in ('unknown', 'untested', 'unavailable'):
            gaps[field + '_' + state] += 1
        else:
            checks[field + '_' + state] += 1
    # Access observations are independent of the UI, session and provider's
    # authorization record. A denial alone does not establish revocation.
    allowed = {key for key in CHECKS if current[key] == 'allowed'}
    rights = current['rights']
    if rights is None:
        gaps['rights_unknown'] += 1
    elif allowed - rights:
        review['access_outside_listed_rights'] += 1
    if rights and current['grant'] == 'active' and any(current[k] == 'denied' for k in rights):
        review['listed_access_denied'] += 1
    if rights == allowed == set(CHECKS) and current['grant'] == 'active':
        checks['active_read_write_observed'] += 1
    if rights == {'read'} and current['read'] == 'allowed' and current['write'] == 'denied':
        checks['read_allowed_write_denied'] += 1
    if allowed:
        if current['ui'] == 'disconnected':
            review['access_with_ui_disconnected'] += 1
        if current['session'] in ('expired', 'closed'):
            review['access_with_' + current['session'] + '_session'] += 1
        if current['grant'] in ('expired', 'revoked'):
            review['access_with_inactive_grant'] += 1
    if current['grant'] == 'revoked' and all(current[k] == 'denied' for k in CHECKS):
        checks['revoked_and_both_denied'] += 1
    if before is None:
        return
    if any(current[k] != before[k] for k in ('app', 'resource')):
        review['grant_alias_rebound'] += 1
        return
    for key in STATES:
        if before[key] != current[key]:
            changes[key + '_observation_changed'] += 1
    if before['grant'] == 'revoked' and current['grant'] == 'active':
        review['revoked_alias_active_again'] += 1
    if rights is not None and before['rights'] is not None and rights - before['rights']:
        review['broader_rights_observed'] += 1


def accounts(data, prior):
    """Compare two pinned raw projections. Output ordinals follow current input order."""
    current = account_view(data)
    previous = account_view(prior)
    require(prior['scope'] == data['scope'] and prior['sequence'] < data['sequence'])
    results = []
    for position, (principal, now) in enumerate(current.items(), 1):
        old = previous.get(principal)
        checks, review, gaps, changes = Counter(), Counter(), Counter(), Counter()
        if old is None:
            gaps['no_prior_principal'] += 1
        if not prior['complete'] or not data['complete']:
            gaps['partial_selection'] += 1
        for key in (*ACCOUNT_LISTS, 'grants'):
            if now[key] is None:
                gaps[key + '_unknown'] += 1
            if old is None:
                continue
            if old[key] is None:
                gaps[key + '_baseline_unknown'] += 1
            if now[key] is None or old[key] is None:
                continue
            added, missing = set(now[key]) - set(old[key]), set(old[key]) - set(now[key])
            if added:
                review[key + '_newly_observed'] += len(added)
            if missing:
                changes[key + '_not_observed'] += len(missing)
            if key == 'recovery' and (added or missing) and prior['complete'] and data['complete']:
                review['recovery_changed'] += 1
        prior_grants = (old or {}).get('grants') or {}
        for key, connection in (now['grants'] or {}).items():
            inspect_connection(connection, prior_grants.get(key), checks, review, gaps, changes)
        results.append(dict(position=position, checks=checks, review=review, gaps=gaps, changes=changes,
                            same_projection=(now == old) if old is not None else None))
    return dict(principals=results, prior_not_observed=len(previous.keys() - current.keys()),
                complete_selection=prior['complete'] and data['complete'], provider_verified=False)


def read(path, expected):
    require(not path.is_symlink() and path.is_file())
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    require(digest == expected)
    return json.loads(raw, object_pairs_hook=unique)


class ReceiptParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid review arguments. See --help.\n")


def main():
    p = ReceiptParser(description=__doc__)
    p.add_argument('mode', choices=('sharing', 'recovery', 'accounts'))
    p.add_argument('source', type=Path)
    p.add_argument('digest')
    p.add_argument('--prior', nargs=2, metavar=('FILE', 'SHA256'))
    p.add_argument('--receipt', type=Path, required=True)
    args = p.parse_args()
    private_output(args.receipt)
    data = read(args.source, args.digest)
    if args.mode == 'sharing':
        prior = read(Path(args.prior[0]), args.prior[1]) if args.prior else None
        result = sharing(data, prior)
    elif args.mode == 'accounts':
        require(args.prior)
        result = accounts(data, read(Path(args.prior[0]), args.prior[1]))
        result['prior_sha256'] = args.prior[1]
    else:
        require(not args.prior)
        result = recovery(data)
    result.update(kind=args.mode, source_sha256=args.digest,
                  reviewed_at=dt.datetime.now(dt.timezone.utc).isoformat())
    write_private(args.receipt, result)
    print("Private review written. No provider action.")


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, TypeError, KeyError, AttributeError, RecursionError, subprocess.SubprocessError):
        sys.exit("Review incomplete. Check local scope, snapshot, pins and output.")
