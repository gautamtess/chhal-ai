"""Validation shared by the API and background ingestion."""

class Problem(Exception):
    def __init__(self, error, code=400, **details):
        self.code = code
        self.payload = dict(error=error, **details)
        super().__init__(error)


def check(ok, message='Invalid request.', code=400):
    if not ok:
        raise Problem(message, code)


def field(d, key, length, required=True):
    value = d.get(key, '')
    check(isinstance(value, str) and '\x00' not in value, f'Invalid {key}.')
    value = value if key == 'password' else value.strip()
    check(len(value) <= length, f'{key.capitalize()} exceeds {length} characters.')
    check(value or not required, f'{key.capitalize()} required.')
    return value


def ident(d, key='id'):
    n = d.get(key)
    check(type(n) is int and 0 < n < 2**63)
    return n
