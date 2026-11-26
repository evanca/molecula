"""Verify original study inputs while recording the authorized collection UI change."""
from common import ROOT, load, sha

INTERFACE_FILES = {'ui/index.html', 'ui/tracing.js', 'ui/style.css'}

def verify_base_protocol():
    protocol = load('protocol.json')
    change = load('human-collection-interface.json')
    assert set(change['files']) == INTERFACE_FILES
    for name, original in protocol['hashes'].items():
        current = sha((ROOT / name).read_bytes())
        if name in INTERFACE_FILES:
            assert change['files'][name] == {'originalSha256': original, 'currentSha256': current}, name
        else:
            assert current == original, name
    return protocol
