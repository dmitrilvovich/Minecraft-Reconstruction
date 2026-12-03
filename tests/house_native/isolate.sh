#!/bin/sh
# Linux acceptance only. The runtime namespace has no interpreter, system executables,
# historical predictions, ground truth, or source checkout. Inputs and the binary are read-only.
set -eu
if [ "$#" -lt 6 ]; then echo "usage: isolate.sh CLI INPUT_DIR OUTPUT_DIR campaign|reconstruct ZIP_BASENAME NEW_RUN [OPTIONS]" >&2; exit 2; fi
cli=$(realpath "$1"); inputs=$(realpath "$2"); outputs=$(realpath "$3"); shift 3
mode=$1; zip=$2; run=$3; shift 3
# Preserve argv while assembling bwrap options; mount only this executable's shared libraries.
set -- /bin/house "$mode" "/input/$zip" /input/assets /input/apps/house_opening/protocol.json "/out/$run" "$@"
for dep in $(ldd "$cli" | awk '/=> \// {print $3} /^[[:space:]]*\// {print $1}'); do
  set -- --ro-bind "$(realpath "$dep")" "$dep" "$@"
done
exec bwrap --die-with-parent --cap-drop ALL --clearenv --setenv PATH /no-executables --setenv LC_ALL C \
  --ro-bind "$cli" /bin/house --ro-bind "$inputs" /input --bind "$outputs" /out --chdir /out "$@"
