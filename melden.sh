#!/usr/bin/env bash
# Ein Vorgang je Ziel: oeffnen bei Alarm oder Warnung, kommentieren bei Wechsel, schliessen bei ok.
set -euo pipefail
python3 -I -c 'import json
for w in json.load(open("wechsel.json", encoding="utf-8")):
    print("\t".join([w["ziel"], w["nach"], "; ".join(w["gruende"]) or "alles in Ordnung"]))' | tr -d '\r' | while IFS=$'\t' read -r ziel nach grund; do
  titel="Betrieb: $ziel"
  nr=$(gh issue list --state open --limit 50 --json number,title | python3 -I -c 'import json, sys
print(next((v["number"] for v in json.load(sys.stdin) if v["title"] == sys.argv[1]), ""))' "$titel" | tr -d '\r')
  text="$ERWAEHNEN $ziel: $nach. $grund"
  if [ -n "$nr" ]; then gh issue comment "$nr" --body "$text"; elif [ "$nach" != ok ]; then gh issue create --title "$titel" --body "$text"; fi
  if [ -n "$nr" ] && [ "$nach" = ok ]; then gh issue close "$nr"; fi
done
