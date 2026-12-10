from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent.parent
manifest=json.loads((root/'manifest_sha256.json').read_text(encoding='utf-8'))
for name,want in manifest.items():
    got=hashlib.sha256((root/name).read_bytes()).hexdigest()
    assert got==want,name
print(f'PASS: {len(manifest)} file hashes')
