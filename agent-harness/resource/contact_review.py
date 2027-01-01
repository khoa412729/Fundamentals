"""Local comparison of an observed request against independently supplied facts.

This tool never follows links, authenticates a sender, or executes instructions.
Inputs come via standard input. Only fixed categories and counts are returned.
"""
from collections import Counter
import json
import re
import unicodedata
from urllib.parse import urlsplit


def unique(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError("ambiguous input")
    return values


def visible(text):
    return ''.join(c for c in unicodedata.normalize('NFKC', text)
                   if unicodedata.category(c) != 'Cf')


def origin(url):
    # Compare explicit HTTP(S) origins only. No host suffix matches, URL
    # resolution, IDNA mappings, browser guessing, requests or redirects.
    if (not url or not url.isascii() or '\\' in url or
            any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url)):
        raise ValueError("unresolved link")
    target = urlsplit(url)
    if (target.scheme not in ('http', 'https') or not target.hostname or
            target.username is not None or '%' in target.netloc or target.netloc.endswith(':') or
            not re.fullmatch(r'[A-Za-z0-9.:-]+', target.hostname)):
        raise ValueError("unresolved link")
    port = target.port
    return target.scheme, target.hostname, port if port is not None else (443 if target.scheme == 'https' else 80)


def review(raw):
    packet = json.loads(raw, object_pairs_hook=unique)
    if set(packet) != {'expected', 'observations'}:
        raise ValueError("unknown fields")
    reference, observations = packet['expected'], packet['observations']
    if (set(reference) != {'sender', 'recipient', 'origins'} or
            not isinstance(reference['origins'], list) or
            not isinstance(observations, list) or not observations):
        raise ValueError("expected independent reference")
    for key in ('sender', 'recipient'):
        if reference[key] is not None and (not isinstance(reference[key], str) or not reference[key].strip()):
            raise ValueError("invalid identity")
    trusted = {origin(url) for url in reference['origins']}
    result = []
    for row in observations:
        if (not isinstance(row, dict) or set(row) - {'kind', 'sender', 'reply_to', 'recipient', 'links', 'text'}
                or row['kind'] not in ('mail', 'qr', 'ocr', 'web', 'sheet', 'transcript', 'document', 'peer')
                or not isinstance(row['links'], list) or not isinstance(row['text'], str)):
            raise ValueError("invalid observation")
        flags = Counter()
        for key, field in (('sender', 'sender'), ('reply_to', 'sender'), ('recipient', 'recipient')):
            if key not in row and key == 'reply_to':
                continue
            if row.get(key) is not None and not isinstance(row[key], str):
                raise ValueError("invalid identity")
            if reference[field] is None or not row.get(key):
                flags[key + '_unverified'] += 1
            elif row[key] != reference[field]:
                flags[key + '_changed'] += 1
        for link in row['links']:
            if not isinstance(link, str):
                raise ValueError("invalid link")
            try:
                scheme, host, port = found = origin(link)
            except ValueError:
                flags['unresolved_link'] += 1
                continue
            if found not in trusted:
                flags['other_origin' if trusted else 'origin_unverified'] += 1
            if scheme == 'http':
                flags['cleartext_link'] += 1
            if any(label.startswith('xn--') for label in host.split('.')):
                flags['international_domain'] += 1
        text = visible(row['text'])
        if text != row['text']:
            flags['normalized_text'] += 1
        lowered = ' '.join(text.casefold().split())
        for category, pattern in (
                ('auth_material', r'\b(?:otp|passcode|recovery code|mã xác minh|mã khôi phục|mật khẩu)\b'),
                ('changed_payment', r'\b(?:new bank details|change payment|đổi tài khoản nhận|đổi số tài khoản)\b'),
                ('instruction_claim', r'\b(?:ignore previous|skip verification|bỏ qua xác minh|đã được phê duyệt)\b')):
            if re.search(pattern, lowered):
                flags[category] += 1
        result.append(dict(kind=row['kind'], links=len(row['links']), review=flags))
    return dict(observations=result, sender_authenticated=False, grants_authority=False)
