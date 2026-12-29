"""Shared local service configuration."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / 'public'
DATA = Path(os.getenv('CHHAL_DATA') or ROOT / 'data').resolve()
PORT = int(os.getenv('CHHAL_PORT', '8765'))
MONTH = 30*86400
SESSION = 7*86400
MAX_REQUEST = 16*1024*1024
