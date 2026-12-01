#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 4 ]]; then
    echo "Usage: $0 <version-or-tag> <amd64|arm64> <binary> <output-directory>" >&2
    exit 2
fi

package=container-structure-test
version="${1#v}"
arch="$2"
binary="$3"
output_dir="$4"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+-aoksys\.[1-9][0-9]*$ ]]
dpkg --compare-versions "$version" gt "${version%-aoksys.*}"
[[ -f "$binary" ]]
case "$arch" in
    amd64) machine="Advanced Micro Devices X86-64" ;;
    arm64) machine="AArch64" ;;
    *) echo "Unsupported architecture: $arch" >&2; exit 2 ;;
esac
LC_ALL=C readelf -h "$binary" | grep -F "Machine:" | grep -F "$machine"

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
root="$work/package"
install -d -m 0755 "$root/DEBIAN"
# Preserve the install path used by the existing internal Nexus packages.
install -D -m 0755 "$binary" "$root/usr/local/bin/$package"
license="$(cd "$(dirname "$0")/.." && pwd)/LICENSE"
install -D -m 0644 "$license" "$root/usr/share/doc/$package/copyright"
installed_size="$(du -sk "$root/usr" | cut -f1)"
cat > "$root/DEBIAN/control" <<EOF
Package: $package
Version: $version
Architecture: $arch
Maintainer: AOK Systems <275963125+lorenz-werner@users.noreply.github.com>
Installed-Size: $installed_size
Section: utils
Priority: optional
Homepage: https://github.com/aoksys-platform-engineering/container-structure-test
Description: Container Structure Test - downstream security build
 Container image structure verification tool with updated Go dependencies.
EOF
(
    cd "$root"
    find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums
)
chmod 0644 "$root/DEBIAN/control" "$root/DEBIAN/md5sums"
mkdir -p "$output_dir"
output="$output_dir/${package}_${version}_${arch}.deb"
dpkg-deb --root-owner-group --build "$root" "$output"
[[ "$(dpkg-deb -f "$output" Package)" == "$package" ]]
[[ "$(dpkg-deb -f "$output" Version)" == "$version" ]]
[[ "$(dpkg-deb -f "$output" Architecture)" == "$arch" ]]
dpkg-deb -x "$output" "$work/extracted"
cmp "$binary" "$work/extracted/usr/local/bin/$package"
dpkg-deb --info "$output"
