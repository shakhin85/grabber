#!/usr/bin/env bash
# launch → doctor → drive (convert + doctor) → cleanup. Cleanup запускается всегда, в том числе после падения.
SK="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
"$SK/scripts/launch.sh" || exit 1
export VG_RUN_ID="$(cat "$SK/evidence/.current")"
rc=0
"$SK/scripts/doctor.sh" || rc=1
if [ $rc = 0 ]; then
  for f in "${@:-convert}"; do "$SK/scripts/drive.sh" "$f" || rc=1; done
fi
"$SK/scripts/cleanup.sh"
echo "evidence: $SK/evidence/$VG_RUN_ID"; exit $rc
