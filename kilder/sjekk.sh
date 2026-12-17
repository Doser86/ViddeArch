#!/usr/bin/env bash
# Kjøres FØR hver push. Stopper hvis noe ville feilet i GitHub, så det ikke kommer feilmeldinger på e-post.
set -euo pipefail
cd "$(dirname "$0")/.."
echo "1/5 Arbeidsflytene er gyldig YAML"
python3 -c "import yaml,glob; [yaml.safe_load(open(f)) for f in glob.glob('.github/workflows/*.yml')]"
echo "2/5 Skallkode i arbeidsflytene"
python3 - <<'PY'
import yaml, glob, subprocess, sys, re
feil = 0
for f in glob.glob('.github/workflows/*.yml'):
    for jobb in yaml.safe_load(open(f))['jobs'].values():
        for steg in jobb['steps']:
            kode = steg.get('run')
            if not kode:
                continue
            kode = re.sub(r"\$\{\{[^}]*\}\}", "X", kode)
            r = subprocess.run(['bash', '-n'], input=kode, text=True, capture_output=True)
            if r.returncode:
                feil += 1
                print(f, steg.get('name'), r.stderr)
sys.exit(feil)
PY
bash -n kilder/lisenser.sh
echo "3/5 TypeScript"
npx tsc --noEmit -p .
echo "4/5 Bygg av skjermbildet"
npx vite build > /dev/null
echo "5/5 Tegnemotoren"
python3 -I engine/test_motor.py > /tmp/sjekk-motor.log 2>&1 || { tail -20 /tmp/sjekk-motor.log; exit 1; }
echo "Alt OK – trygt å pushe."
