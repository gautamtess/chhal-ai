"""Read local personality bundles. Catalogs are loaded separately on demand."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'personalities'


def component(folder, name):
    return json.loads((folder / (name + '.json')).read_text(encoding='utf-8-sig'))


def load(folder):
    profile = component(folder, 'profile')
    if profile['name'] != folder.name:
        raise ValueError(f'Profile name does not match folder {folder}')
    profile['style'] = component(folder, 'behaviour')['style']
    profile['sources'] = component(folder, 'knowledge')
    return profile


def profiles(root=ROOT):
    for path in sorted(root.glob('*/profile.json')):
        yield load(path.parent)
    # Original benchmark fixtures predate the directory layout.
    if root.name == 'legacy-samples':
        for path in sorted(root.glob('*.json')):
            yield json.loads(path.read_text(encoding='utf-8-sig'))
