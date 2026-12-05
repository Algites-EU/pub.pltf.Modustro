"""Repository-specific bootstrap planning of the Builder artifacts."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]

def test_universal_bootstrap_plans_builder_artifacts():
    result = subprocess.run(['bash', str(ROOT / 'devops/bootstrap/bootstrap.sh'),
                             '--plan-only', '--root', 'platform/builder'],
                            cwd=ROOT, capture_output=True, text=True, check=True)
    assert result.returncode == 0, result.stderr
    modules = json.loads((ROOT / 'build/run/bootstrap/artifacts.json').read_text())
    expected = {p.parent.relative_to(ROOT).as_posix() for p in (ROOT / 'platform/builder').rglob('modustro-artifact.yml')
                if 'build' not in p.relative_to(ROOT).parts}
    assert {record['path'] for record in modules} == expected
