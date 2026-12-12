"""Fetch public source releases outside the repository; no model calls."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile
import requests

FILES = {
    'ipl_male_json.zip': 'https://cricsheet.org/downloads/ipl_male_json.zip',
    't20s_male_json.zip': 'https://cricsheet.org/downloads/t20s_male_json.zip',
    'people.csv': 'https://cricsheet.org/register/people.csv',
    'names.csv': 'https://cricsheet.org/register/names.csv',
    'venues.csv': 'https://cricsheet.org/register/venues.csv',
    'venue_names.csv': 'https://cricsheet.org/register/venue_names.csv',
}

def download(root, documentation):
    repository = Path(__file__).resolve().parents[1]
    root = root.resolve()
    if root == repository or repository in root.parents:
        raise ValueError('Data root must be outside the repository')
    root.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, url in FILES.items():
        target = root / name
        if not target.exists():
            with requests.get(url, stream=True, timeout=(30, 180)) as response:
                response.raise_for_status()
                with target.with_suffix(target.suffix + '.part').open('wb') as output:
                    for chunk in response.iter_content(1024 * 1024):
                        output.write(chunk)
            target.with_suffix(target.suffix + '.part').replace(target)
        digest = hashlib.file_digest(target.open('rb'), 'sha256').hexdigest()
        row = {'file': name, 'url': url, 'sha256': digest, 'bytes': target.stat().st_size,
               'downloaded_utc': datetime.fromtimestamp(target.stat().st_mtime, timezone.utc).isoformat()}
        if name.endswith('.zip'):
            competition = 'ipl' if name.startswith('ipl') else 't20i'
            folder = root / competition
            folder.mkdir(exist_ok=True)
            with zipfile.ZipFile(target) as archive:
                members = [m for m in archive.infolist() if m.filename.endswith('.json')]
                row['matches'] = len(members)
                for member in members:
                    if Path(member.filename).name != member.filename:
                        raise ValueError('Unexpected archive path')
                    destination = folder / member.filename
                    if not destination.exists():
                        destination.write_bytes(archive.read(member))
        rows.append(row)
        print(name, row.get('matches', 'register'), row['bytes'], flush=True)
    (root / 'source-manifest.json').write_text(json.dumps(rows, indent=2), encoding='utf8')
    content = '# Source releases\n\nData from [Cricsheet](https://cricsheet.org/), downloaded outside git. '
    content += 'JSON match data and registers are licensed under [ODC Attribution 1.0](https://opendatacommons.org/licenses/by/1-0/). '
    content += 'See [Cricsheet licensing](https://cricsheet.org/licensing/) and [register licensing](https://cricsheet.org/register/).\n\n'
    content += '| File | Downloaded UTC | Matches | Bytes | SHA-256 |\n| --- | --- | --- | --- | --- |\n'
    for row in rows:
        content += f"| {row['file']} | {row['downloaded_utc']} | {row.get('matches', 'register')} | {row['bytes']} | `{row['sha256']}` |\n"
    content += '\nScope: all released men\'s IPL and men\'s T20 international JSON matches, not withheld matches. '
    content += 'The archives include only the release available on the recorded download date. '
    content += 'Name variants and venue registers support identity and venue normalization. Raw releases are not committed.\n'
    documentation.write_text(content, encoding='utf8')
    return rows

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', type=Path, required=True)
    parser.add_argument('--documentation', type=Path, default=Path('data/SOURCE.md'))
    args = parser.parse_args()
    download(args.data_root, args.documentation)
