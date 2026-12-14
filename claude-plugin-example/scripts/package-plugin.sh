#!/bin/sh
# Build the MCP server for every platform Cowork runs on and zip the plugin.
#
#   scripts/package-plugin.sh            # all targets, writes dist/onceover-remote.plugin
#   TARGETS=aarch64-apple-darwin scripts/package-plugin.sh
#
# Cross-compiling uses cargo-zigbuild (cargo install cargo-zigbuild) with
# zig as the C compiler and linker (pip install ziglang, or a zig release).
# The macOS targets link against CoreFoundation; outside a Mac there is no
# macOS SDK, so scripts/macos-stubs holds a text stub listing the few
# CoreFoundation functions the program calls. The real library is loaded
# on the Mac at run time. On a Mac the native toolchain is used instead.
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)
targets=${TARGETS:-"aarch64-apple-darwin x86_64-apple-darwin x86_64-unknown-linux-musl aarch64-unknown-linux-musl"}
out=dist/onceover-remote

rm -rf "$out" dist/onceover-remote.plugin
mkdir -p dist
cp -R plugin "$out"

for t in $targets; do
    echo "building $t" >&2
    case "$t" in
        *-apple-darwin)
            if [ "$(uname -s)" = Darwin ]; then
                rustup target add "$t" >/dev/null 2>&1 || true
                cargo build --release --locked -p onceover-remote-mcp --target "$t"
            else
                var=CARGO_TARGET_$(echo "$t" | tr 'a-z-' 'A-Z_')_RUSTFLAGS
                env "$var=-C link-arg=-F$root/scripts/macos-stubs" \
                    cargo zigbuild --release --locked -p onceover-remote-mcp --target "$t"
            fi
            ;;
        *)
            cargo zigbuild --release --locked -p onceover-remote-mcp --target "$t"
            ;;
    esac
    mkdir -p "$out/server/$t"
    cp "target/$t/release/onceover-remote-mcp" "$out/server/$t/"
done

(cd "$out" && zip -qr -X ../onceover-remote.plugin . -x '*.DS_Store')
ls -l dist/onceover-remote.plugin >&2
