#!/bin/bash
# Same manual WEPPpy publisher as R12. Read the active pin for all arms.
set -euo pipefail
here=$(dirname "$(realpath "$0")")
sed -e 's/range(1, 865)/range(1, 602)/' -e 's/== 24/== 46/' \
    -e 's/resolve(1980, 24/resolve(1980, 46/' \
    -e '/^    revised = /,/^        )$/d' \
    -e 's/if case == "A":/if case == "serial":/' \
    "$here/../r12/publish.py" > "$X/publish.py"
bash "$here/private.sh" publish "$@"
