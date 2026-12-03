#!/bin/bash
# BlockOS ISO Builder
# Builds a Lubuntu-based ISO for BlockOS (Lite or Full edition)
# Uses live-build to create a bootable ISO-hybrid image

set -euo pipefail

# Default values
EDITION="lite"
BUILD_DIR="/c/ai/projects/blockos/build"
OUTPUT_DIR="/c/ai/projects/blockos/output"
CLEAN_BUILD=false
VERBOSE=false
DRY_RUN=false
KEEP_CHROOT=false

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Helper functions
log_info() { echo -e "${BLUE}[INFO]${NC} $*"; }
log_success() { echo -e "${GREEN}[SUCCESS]${NC} $*"; }
log_warning() { echo -e "${YELLOW}[WARNING]${NC} $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }

usage() {
    cat <<EOF
Usage: $0 [OPTIONS]

Build BlockOS ISO using live-build.

OPTIONS:
    --edition lite|full     Edition to build (default: lite)
    --output-dir DIR        Output directory for ISO (default: ./output)
    --build-dir DIR         Build directory (default: ./build)
    --clean                 Clean build directory before building
    --keep-chroot           Keep chroot after build for debugging
    --verbose               Verbose output
    --dry-run               Show commands without executing
    -h, --help              Show this help

EXAMPLES:
    $0 --edition lite
    $0 --edition full --clean --verbose
    $0 --edition lite --dry-run

REQUIREMENTS:
    - live-build
    - debootstrap
    - squashfs-tools
    - grub-pc-bin
    - syslinux
    - e2fsprogs
    - xorriso
    - dosfstools
    - zstd
    - Root privileges (sudo)

EOF
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --edition)
            EDITION="$2"
            shift 2
            ;;
        --output-dir)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --build-dir)
            BUILD_DIR="$2"
            shift 2
            ;;
        --clean)
            CLEAN_BUILD=true
            shift
            ;;
        --keep-chroot)
            KEEP_CHROOT=true
            shift
            ;;
        --verbose)
            VERBOSE=true
            shift
            ;;
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            log_error "Unknown option: $1"
            usage
            exit 1
            ;;
    esac
done

# Validate edition
if [[ "$EDITION" != "lite" && "$EDITION" != "full" ]]; then
    log_error "Edition must be 'lite' or 'full', got '$EDITION'"
    exit 1
fi

# Check for root privileges
if [[ $EUID -ne 0 ]]; then
    log_error "This script must be run as root (use sudo)"
    exit 1
fi

# Check required tools
REQUIRED_TOOLS=(lb debootstrap mksquashfs grub-mkrescue xorriso mkfs.fat zstd)
for tool in "${REQUIRED_TOOLS[@]}"; do
    if ! command -v "$tool" &> /dev/null; then
        log_error "Required tool '$tool' not found. Please install it."
        exit 1
    fi
done

# Set up paths
BUILD_DIR="$(realpath "$BUILD_DIR")"
OUTPUT_DIR="$(realpath "$OUTPUT_DIR")"
LIVE_BUILD_DIR="$BUILD_DIR/live-build-${EDITION}"
CHROOT_DIR="$LIVE_BUILD_DIR/chroot"
ISO_OUTPUT="$OUTPUT_DIR/BlockOS-${EDITION}-$(date +%Y%m%d-%H%M).iso"

log_info "BlockOS ISO Builder"
log_info "Edition: $EDITION"
log_info "Build directory: $LIVE_BUILD_DIR"
log_info "Output: $ISO_OUTPUT"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Clean build if requested
if [[ "$CLEAN_BUILD" == true ]]; then
    log_info "Cleaning build directory..."
    if [[ "$DRY_RUN" == true ]]; then
        log_info "[DRY RUN] rm -rf $LIVE_BUILD_DIR"
    else
        rm -rf "$LIVE_BUILD_DIR"
    fi
fi

# Create live-build directory structure
mkdir -p "$LIVE_BUILD_DIR"
cd "$LIVE_BUILD_DIR"

# Copy auto/config
log_info "Setting up live-build configuration..."
if [[ "$DRY_RUN" == true ]]; then
    log_info "[DRY RUN] mkdir -p auto"
    log_info "[DRY RUN] cp $BUILD_DIR/auto/config auto/config"
    log_info "[DRY RUN] chmod +x auto/config"
    log_info "[DRY RUN] lb config --edition $EDITION"
else
    mkdir -p auto
    cp "$BUILD_DIR/auto/config" auto/config
    chmod +x auto/config
    export EDITION="$EDITION"
    lb config
fi

# Prepare package lists
log_info "Preparing package lists..."
PACKAGE_LIST_DIR="$LIVE_BUILD_DIR/config/package-lists"
mkdir -p "$PACKAGE_LIST_DIR"

# Clean ALL pre-existing package list files (lb config may create stale entries
# from host hardware detection on Ubuntu 26.04).
if [[ "$DRY_RUN" == true ]]; then
    log_info "[DRY RUN] rm -rf $PACKAGE_LIST_DIR/*"
    log_info "[DRY RUN] mkdir -p $PACKAGE_LIST_DIR"
else
    rm -rf "${PACKAGE_LIST_DIR:?}"/*
    mkdir -p "$PACKAGE_LIST_DIR"
fi

# Base packages (always included)
if [[ "$DRY_RUN" == true ]]; then
    log_info "[DRY RUN] cp $BUILD_DIR/packages.d/base.list $PACKAGE_LIST_DIR/base.list.chroot"
    log_info "[DRY RUN] cp $BUILD_DIR/packages.d/lite.list $PACKAGE_LIST_DIR/lite.list.chroot"
    if [[ "$EDITION" == "full" ]]; then
        log_info "[DRY RUN] cp $BUILD_DIR/packages.d/full.list $PACKAGE_LIST_DIR/full.list.chroot"
    fi
else
    cp "$BUILD_DIR/packages.d/base.list" "$PACKAGE_LIST_DIR/base.list.chroot"
    cp "$BUILD_DIR/packages.d/lite.list" "$PACKAGE_LIST_DIR/lite.list.chroot"
    if [[ "$EDITION" == "full" ]]; then
        cp "$BUILD_DIR/packages.d/full.list" "$PACKAGE_LIST_DIR/full.list.chroot"
    fi
fi

# Write edition info to a file that hooks can read
log_info "Writing edition configuration..."
EDITION_FILE="$LIVE_BUILD_DIR/config/includes.chroot/etc/blockos/edition.conf"
if [[ "$DRY_RUN" == true ]]; then
    log_info "[DRY RUN] mkdir -p $(dirname "$EDITION_FILE")"
    log_info "[DRY RUN] echo 'EDITION=$EDITION' > $EDITION_FILE"
else
    mkdir -p "$(dirname "$EDITION_FILE")"
    echo "EDITION=$EDITION" > "$EDITION_FILE"
fi

# Copy hooks
log_info "Copying live-build hooks..."
HOOKS_SRC="$BUILD_DIR/hooks"
HOOKS_DST="$LIVE_BUILD_DIR/config/hooks"
if [[ -d "$HOOKS_SRC" ]]; then
    if [[ "$DRY_RUN" == true ]]; then
        log_info "[DRY RUN] cp -r $HOOKS_SRC/* $HOOKS_DST/"
    else
        mkdir -p "$HOOKS_DST"
        cp -r "$HOOKS_SRC"/* "$HOOKS_DST/"
    fi
fi

# Copy includes (files to overlay on the filesystem)
INCLUDES_SRC="$BUILD_DIR/includes.chroot"
INCLUDES_DST="$LIVE_BUILD_DIR/config/includes.chroot"
if [[ -d "$INCLUDES_SRC" ]]; then
    if [[ "$DRY_RUN" == true ]]; then
        log_info "[DRY RUN] cp -r $INCLUDES_SRC/* $INCLUDES_DST/"
    else
        mkdir -p "$INCLUDES_DST"
        cp -r "$INCLUDES_SRC"/* "$INCLUDES_DST/"
    fi
fi

# Ensure start-stop-daemon is available in the chroot for dpkg.
# lb_chroot_dpkg remove deconfigures /sbin/start-stop-daemon during chroot
# cleanup, and dpkg needs to find start-stop-daemon in PATH during package
# upgrades/maintainer scripts in the binary phase. Deliver it via
# config/includes.chroot so it's copied into the chroot before any dpkg
# operations and survives dpkg cleanup (not a dpkg-managed file).
mkdir -p "$LIVE_BUILD_DIR/config/includes.chroot/usr/bin"
cat > "$LIVE_BUILD_DIR/config/includes.chroot/usr/bin/start-stop-daemon" <<'SSD_EOF'
#!/bin/sh
# No-op start-stop-daemon for live-build chroot.
# dpkg calls start-stop-daemon during package upgrades/maintainer scripts,
# but /sbin may not be in PATH inside the live-build chroot and
# lb_chroot_dpkg remove deconfigures /sbin/start-stop-daemon during cleanup.
# This file is delivered via config/includes.chroot (not a dpkg package), so
# it survives dpkg cleanup. Service management is blocked by policy-rc.d
# (exit 101), so this wrapper only needs to exist and exit 0.
exit 0
SSD_EOF
chmod +x "$LIVE_BUILD_DIR/config/includes.chroot/usr/bin/start-stop-daemon"

# Build the ISO
log_info "Starting live-build build process..."
log_warning "This will take 10-30 minutes depending on your system and network."

# Configure DNS resolution inside the chroot (live-build copies /etc/resolv.conf
# from the host during debootstrap). GitHub runners may have intermittent DNS
# issues reaching archive.ubuntu.com, so use reliable public nameservers.
# Remove any symlink (e.g. to systemd-resolved) and write a regular file.
log_info "Configuring DNS resolution for chroot..."
rm -f /etc/resolv.conf
cat > /etc/resolv.conf <<'RESOLV_EOF'
nameserver 8.8.8.8
nameserver 1.1.1.1
RESOLV_EOF

# Prevent debconf from waiting for interactive input inside chroot
export DEBIAN_FRONTEND=noninteractive

# Debug: show all package list files that lb build will read
log_info "Package list files in config/package-lists/:"
find "$PACKAGE_LIST_DIR" -type f -exec sh -c 'echo "  $1:"; cat "$1"' _ {} \;

# Build command (verbose flag controls --verbose)
if [[ "$VERBOSE" == "true" ]]; then
    BUILD_CMD=(lb build --verbose)
else
    BUILD_CMD=(lb build)
fi
MAX_BUILD_RETRIES=2

if [[ "$DRY_RUN" == true ]]; then
    log_info "[DRY RUN] ${BUILD_CMD[*]}"
else
    # Run live-build stages separately with per-stage background polling.
    # lb build() hangs on D-state processes because timeout()/wait() block
    # in waitpid(). Running stages separately lets us bound each stage's time.
    # We NEVER call wait() — D-state processes cannot be reaped and would
    # block the script indefinitely. Instead we check for ISO output at the end.
    STAGE_TIMEOUT=1800  # 30 minutes per stage

    run_lb_stage() {
        local stage_name="$1"
        shift
        local log_file="/tmp/lb-${stage_name}.log"
        log_info "Running lb $stage_name (logging to ${log_file})..."

        # Run stage in background, tee output to both log file and stdout
        # so CI logs capture live-build progress. Use a subshell so tee
        # doesn't interfere with $! capture.
        (
            "$@" 2>&1 | tee "$log_file"
        ) </dev/null &
        local pid=$!

        # Poll for completion or timeout — never call wait() as it blocks
        # on D-state (uninterruptible sleep) processes.
        local elapsed=0
        while [[ $elapsed -lt $STAGE_TIMEOUT ]]; do
            # Process fully gone (not even a zombie) — safe to wait() for exit code
            if ! kill -0 "$pid" 2>/dev/null; then
                local exit_code=0
                wait "$pid" 2>/dev/null || exit_code=$?
                if [[ $exit_code -eq 0 ]]; then
                    log_success "lb $stage_name completed"
                else
                    log_error "lb $stage_name failed with exit code $exit_code"
                fi
                return $exit_code
            fi
            # Process is a zombie (exited but not yet reaped) — wait() won't block
            if [[ -r /proc/$pid/status ]] && \
               grep -q '^State:\s*Z()' /proc/$pid/status 2>/dev/null; then
                local exit_code=0
                wait "$pid" 2>/dev/null || exit_code=$?
                if [[ $exit_code -eq 0 ]]; then
                    log_success "lb $stage_name completed"
                else
                    log_error "lb $stage_name failed with exit code $exit_code"
                fi
                return $exit_code
            fi
            sleep 15
            elapsed=$((elapsed + 15))
        done

        # Timeout: kill the process. kill -KILL may not remove D-state
        # processes immediately, but we don't wait() on them so the script
        # won't hang.
        log_warning "lb $stage_name timed out after ${STAGE_TIMEOUT}s"
        kill -KILL "$pid" 2>/dev/null || true
        return 1
    }

    BUILD_SUCCESS=false
    for attempt in 1 2; do
        log_info "=== Build attempt $attempt/$MAX_BUILD_RETRIES ==="
        rm -f /etc/resolv.conf
        cat > /etc/resolv.conf <<'RESOLV_EOF'
nameserver 8.8.8.8
nameserver 1.1.1.1
RESOLV_EOF

        # Run live-build stages sequentially. Each stage is bounded by
        # STAGE_TIMEOUT. If any stage fails or no ISO/IMG is produced,
        # show the stage logs for debugging.
        bootstrap_rc=0 chroot_rc=0 binary_rc=0
        run_lb_stage bootstrap lb bootstrap || bootstrap_rc=$?
        run_lb_stage chroot lb chroot || chroot_rc=$?
        run_lb_stage binary lb binary || binary_rc=$?

        # Check if ISO/IMG was produced
        if find . \( -name "*.iso" -o -name "*.img" \) -type f 2>/dev/null | head -1 | grep -q .; then
            BUILD_SUCCESS=true
            break
        fi

        log_warning "Build attempt $attempt did not produce an ISO/IMG"
        log_warning "Stage exit codes: bootstrap=$bootstrap_rc chroot=$chroot_rc binary=$binary_rc"
        # Dump stage logs for debugging
        for stage in bootstrap chroot binary; do
            stage_log="/tmp/lb-${stage}.log"
            if [[ -f "$stage_log" ]]; then
                log_warning "=== lb ${stage} log (last 50 lines) ==="
                tail -50 "$stage_log" >&2 || true
            fi
        done

        if [[ $attempt -lt $MAX_BUILD_RETRIES ]]; then
            # Clean live-build state between attempts. A previous failed attempt
            # may leave stage-completion flags (e.g. "binary_chroot already done")
            # that cause the next attempt to skip critical steps. lb clean removes
            # binary and chroot directories but keeps config and cache, so the
            # next attempt can bootstrap from cache and rebuild cleanly.
            log_info "Cleaning live-build state before retry..."
            lb clean || true
            log_info "Retrying in 10s..."
            sleep 10
        fi
    done

    if [[ "$BUILD_SUCCESS" != "true" ]]; then
        log_error "Build failed after $MAX_BUILD_RETRIES attempts"
        exit 1
    fi
    log_success "Build completed successfully!"

    # Find and copy the ISO/IMG
    BUILT_ISO=$(find . \( -name "*.iso" -o -name "*.img" \) -type f | head -1)
    if [[ -n "$BUILT_ISO" && -f "$BUILT_ISO" ]]; then
        log_info "Copying ISO to output directory..."
        cp "$BUILT_ISO" "$ISO_OUTPUT"
        log_success "ISO created: $ISO_OUTPUT"

        # Generate checksums
        log_info "Generating checksums..."
        cd "$OUTPUT_DIR"
        sha256sum "$(basename "$ISO_OUTPUT")" > "$(basename "$ISO_OUTPUT").sha256"
        log_success "Checksum saved: $(basename "$ISO_OUTPUT").sha256"
    else
        log_error "No ISO found after build!"
        exit 1
    fi

    # Clean up chroot if not keeping
    if [[ "$KEEP_CHROOT" == false ]]; then
        log_info "Cleaning up chroot..."
        lb clean --purge || true
    else
        log_info "Keeping chroot for debugging at: $CHROOT_DIR"
    fi
fi

log_success "BlockOS $EDITION ISO build complete!"
echo "ISO: $ISO_OUTPUT"
echo "Checksum: $ISO_OUTPUT.sha256"