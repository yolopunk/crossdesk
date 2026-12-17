#!/usr/bin/env bash
set -euo pipefail
umask 077
case "${PACKAGE_ARCH:?}" in amd64|arm64) ;; *) exit 2;; esac
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
base=$(python3 scripts/version.py show desktop --field version)
[[ "$base" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
stamp=$(TZ=UTC date +%Y%m%d)
old="v${base}-${stamp}"
new="v${base}-1-${stamp}"
openssl genpkey -algorithm ED25519 -out "$work/fixture.pem"
public_key=$(openssl pkey -in "$work/fixture.pem" -pubout -outform DER | tail -c 32 | od -An -v -tx1 | tr -d ' \n')

# Only the test checkout is rewritten; the production configuration is untouched.
python3 - <<'PY'
from pathlib import Path
edits = {
    'apps/desktop/src/updater/update_package_names.h':
        ('https://downloads.crossdesk.cn', 'https://localhost:8443'),
    'apps/desktop/src/version_checker/version_checker.h':
        ('"version.crossdesk.cn"', '"localhost:8443"'),
    '.github/scripts/update_version_manifest.py':
        ('https://downloads.crossdesk.cn/', 'https://localhost:8443/'),
}
for path, (old, new) in edits.items():
    p = Path(path)
    text = p.read_text()
    if text.count(old) != 1:
        raise SystemExit(f'Unexpected upstream source in {path}')
    text = text.replace(old, new)
    if p.name == 'update_version_manifest.py':
        # The Ubuntu 20.04 build image supplies Python 3.8.
        text = text.replace('version.removeprefix("v")', '(version[1:] if version.startswith("v") else version)')
    p.write_text(text)
PY

mkdir -p arch-upgrade-lab/{old,feed}
for generation in old new; do
    version=${!generation}
    target=old
    [[ "$generation" != new ]] || target=feed
    xmake f -v --CROSSDESK_VERSION="$version" --CROSSDESK_UPDATE_PUBLIC_KEY="$public_key" \
        --USE_CUDA=true --USE_WAYLAND=true --cc=gcc-10 --cxx=g++-10 --root -y
    xmake b -vy --root crossdesk
    bash apps/desktop/scripts/linux/package_arch.sh "$PACKAGE_ARCH" "$version"
    for package in crossdesk crossdesk-virtual-desktop-xfce; do
        asset="${package}-linux-${PACKAGE_ARCH}-${version}.pkg.tar.zst"
        test -s "$asset"
        mv "$asset" "arch-upgrade-lab/$target/"
    done
done
# Pass only a file path to the fixture signing process, never a key to Actions outputs.
python3 .github/scripts/sign_arch_upgrade_lab.py "$work" "$public_key" "$new"
printf '%s\n' "$old" > arch-upgrade-lab/old.version
printf '%s\n' "$new" > arch-upgrade-lab/new.version
cp .github/scripts/serve_arch_upgrade_lab.py arch-upgrade-lab/
cp docs/ARCH_UPGRADE_LAB.md arch-upgrade-lab/README.md
