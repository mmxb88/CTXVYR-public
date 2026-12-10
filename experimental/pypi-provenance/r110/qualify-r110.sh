#!/usr/bin/env bash
set -euo pipefail
umask 022
export SOURCE_DATE_EPOCH=1767225600 PYTHONHASHSEED=0 TZ=UTC LC_ALL=C.UTF-8 PIP_DISABLE_PIP_VERSION_CHECK=1
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
P="${PYTHON:-python3}"
"$P" -I -B -c 'import platform,sys; assert sys.version_info[:2]==(3,12) and sys.platform=="linux" and platform.machine()=="x86_64"'
W="${CTXVYR_R110_WORK:?Provide an empty working directory}"
mkdir -- "$W"
W="$(cd "$W" && pwd)"
cd "$W"
mkdir build-wheelhouse sdk1-wheelhouse sdk2-wheelhouse ctxvyr-pypi-check-0428 reconstruct
"$P" -m pip --isolated download --index-url https://pypi.org/simple --only-binary=:all: --require-hashes --no-deps -r "$ROOT/build.lock" -r "$ROOT/public-base.lock" -d build-wheelhouse
for sdk in 1 2; do
 "$P" -m pip --isolated download --index-url https://pypi.org/simple --only-binary=:all: --require-hashes --no-deps -r "$ROOT/sdk${sdk}-linux-x64.lock" -d "sdk$sdk-wheelhouse"
done
"$P" -m venv builder
"$W/builder/bin/python" -m pip --isolated install --no-index --find-links build-wheelhouse --no-deps --require-hashes -r "$ROOT/build.lock"
B="$W/builder/bin/python"
OLD=ctxvyr-0.1.0a6.post1-py3-none-any.whl
MID=ctxvyr-0.1.0a6.post3-py3-none-any.whl
NEW=ctxvyr-0.1.0a6.post4-py3-none-any.whl
H0=4f84853330eb22b9a3e2c32c8350913d33f2c9b5e7c84243da76a3765924d24a
H1=6ce644dacc5795524057473fe1a64cf5d2d8f6e6b4c4f6eb9c19ca3154a06696
H2=61fbaa770d322762c55c674aa82cf656640e6b488ba830c87785dc29b9a1aeb4
printf '%s  %s\n' "$H0" "build-wheelhouse/$OLD" | sha256sum -c -
cp -- "build-wheelhouse/$OLD" ctxvyr-pypi-check-0428/
# R108 used 0600 source files; preserve ZIP mode bits for its approved intermediate.
(cd reconstruct; umask 077; "$B" -I -B "$ROOT/build_r108.py"; cd a; "$B" -I -B -c 'from setuptools import build_meta; build_meta.build_wheel("dist")' > "$W/build-r108.log")
MID_PATH="$W/reconstruct/a/dist/$MID"
printf '%s  %s\n' "$H1" "$MID_PATH" | sha256sum -c -
for copy in a b; do
 "$B" -I -B "$ROOT/prepare_r109.py" "$MID_PATH" "r109-$copy"
 (cd "r109-$copy"; "$B" -I -B -c 'from setuptools import build_meta; build_meta.build_wheel("dist")') > "build-r109-$copy.log"
done
cmp "r109-a/dist/$NEW" "r109-b/dist/$NEW"
mkdir receipt
cp -- "r109-a/dist/$NEW" receipt/
printf '%s  %s\n' "$H2" "receipt/$NEW" | sha256sum -c -
"$P" -I -B "$ROOT/audit_sources.py" "build-wheelhouse/$OLD" "$MID_PATH" "receipt/$NEW" > receipt/sources.csv
test "$(wc -l < receipt/sources.csv)" = 47
"$P" -m venv clean
"$W/clean/bin/python" -m pip --isolated install --no-index --no-deps "receipt/$NEW"
"$W/clean/bin/python" -m pip check
for sdk in 1 2; do
 "$P" -m venv "sdk$sdk"
 CLIENT="$W/sdk$sdk/bin/python"
 "$CLIENT" -m pip --isolated install --no-index --no-deps --find-links "sdk$sdk-wheelhouse" --require-hashes -r "$ROOT/sdk${sdk}-linux-x64.lock"
 "$CLIENT" -m pip --isolated install --no-index --no-deps "receipt/$NEW"
 "$CLIENT" -m pip check
 "$CLIENT" -I -B "$ROOT/qualify_sdk_wire.py" "$W/clean/bin/ctxvyr"
done
"$W/clean/bin/python" -I -B "$ROOT/qualify_wire.py" "$W/clean/bin/ctxvyr"
printf 'R110_LOCAL_GATE=PASS wheel=%s sha256=%s\n' "$NEW" "$H2"
