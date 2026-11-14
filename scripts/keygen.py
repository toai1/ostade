"""
ConvertX Key Generator — Dev tool
Generates unique, unguessable license keys for Pro and Enterprise plans.

Usage:
    python keygen.py --plan popular --count 50000 --month 202607
    python keygen.py --plan enterprise --count 50000 --month 202607

Output: keys-PR-202607.txt (one key per line)
"""

import argparse
import os
import secrets

ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
CHAR_MAP = {c: i for i, c in enumerate(ALPHABET)}


def fnv1a(data):
    """32-bit FNV-1a hash — identical results in Python and JavaScript."""
    h = 0x811C9DC5
    for ch in data:
        h = (h * 0x01000193) & 0xFFFFFFFF
        h = (h ^ ord(ch)) & 0xFFFFFFFF
    return h


def val_to_base32(val, pad_len):
    result = ''
    while val > 0:
        result = ALPHABET[val % 32] + result
        val //= 32
    return result.rjust(pad_len, ALPHABET[0])


def generate_key(plan_code, year, month, seq):
    """
    plan_code: 'PR' or 'EN'
    year: 2026
    month: 1-12
    seq: 0-49999

    Key structure: PLAN(2) + MONTH(4) + RANDOM(6) + CHECK(8) = 20 chars
    Displayed as: XXXX-XXXX-XXXX-XXXX-XXXX
    """
    # Encode month
    month_num = year * 12 + month
    month_code = val_to_base32(month_num, 4)

    # Generate 6 random base32 chars distinct per key
    random_part = ''.join(secrets.choice(ALPHABET) for _ in range(6))

    # Compute FNV-1a check
    raw = plan_code + month_code + random_part
    check_val = fnv1a(raw)
    check_code = val_to_base32(check_val, 8)

    key_raw = plan_code + month_code + random_part + check_code
    return '-'.join(key_raw[i:i + 4] for i in range(0, 20, 4))


def batch_generate(plan_code, count, year, month):
    """Generate `count` unique keys, ensuring no duplicates."""
    keys = set()
    while len(keys) < count:
        key = generate_key(plan_code, year, month, len(keys))
        keys.add(key)
        if len(keys) % 10000 == 0 and len(keys) > 0:
            print(f'  Generated {len(keys)}/{count} keys...')
    return list(keys)


def main():
    parser = argparse.ArgumentParser(description='ConvertX Key Generator')
    parser.add_argument('--plan', required=True, choices=['popular', 'enterprise'],
                        help='Plan type')
    parser.add_argument('--count', type=int, default=50000,
                        help='Number of keys to generate (default: 50000)')
    parser.add_argument('--month', required=True,
                        help='Month in YYYYMM format (e.g. 202607)')

    args = parser.parse_args()
    year = int(args.month[:4])
    month = int(args.month[4:6])
    plan_code = 'PR' if args.plan == 'popular' else 'EN'
    count = min(args.count, 50000)

    keys_dir = os.path.join(os.path.dirname(__file__) or '.', '..', 'keys')
    os.makedirs(keys_dir, exist_ok=True)
    output_file = os.path.join(keys_dir, f'keys-{plan_code}-{args.month}.txt')

    print(f'Generating {count} keys for {args.plan} plan ({plan_code}), month {args.month}...')
    print(f'Output: {output_file}')

    keys = batch_generate(plan_code, count, year, month)

    with open(output_file, 'w') as f:
        for k in keys:
            f.write(k + '\n')

    print(f'\nDone! Generated {len(keys)} keys.')
    print(f'First few keys (showing 5):')
    for k in keys[:5]:
        print(f'  {k}')


if __name__ == '__main__':
    main()
