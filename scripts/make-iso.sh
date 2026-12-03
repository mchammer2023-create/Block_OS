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
    - grub-efi-amd64-bin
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
    # Disable Linux flavour/package auto-detection to prevent live-build
    # from reading host DMI strings as package names on Ubuntu 26.04.
    lb config --linux-flavours "" --linux-packages ""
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

# Build command
STAGE_TIMEOUT=2700  # 45 minutes per stage

if [[ "$DRY_RUN" == true ]]; then
    log_info "[DRY RUN] lb bootstrap"
    log_info "[DRY RUN] lb chroot"
    log_info "[DRY RUN] lb binary"
else
    # Run live-build stages separately for better diagnostics.
    # Each stage has its own timeout to prevent indefinite hangs.
    BUILD_SUCCESS=false
    for attempt in 1 2; do
        log_info "=== Build attempt $attempt/2 ==="

        # Stage 1: Bootstrap (debootstrap)
        log_info "Stage 1/3: lb bootstrap (debootstrap)..."
        rm -f /etc/resolv.conf
        cat > /etc/resolv.conf <<'RESOLV_EOF'
nameserver 8.8.8.8
nameserver 1.1.1.1
RESOLV_EOF
        if timeout "$STAGE_TIMEOUT" lb bootstrap; then
            log_success "lb bootstrap completed."
        else
            EXIT_CODE=$?
            if [[ $EXIT_CODE -eq 124 ]]; then
                log_warning "lb bootstrap timed out after ${STAGE_TIMEOUT}s"
            else
                log_warning "lb bootstrap failed with exit code $EXIT_CODE"
            fi
            if [[ $attempt -lt 2 ]]; then
                log_info "Retrying in 10s..."
                sleep 10
                continue
            fi
            log_error "Build failed at bootstrap stage after $attempt attempts"
            exit 1
        fi

        # Stage 2: Chroot (packages + hooks)
        log_info "Stage 2/3: lb chroot (packages and hooks)..."
        rm -f /etc/resolv.conf
        cat > /etc/resolv.conf <<'RESOLV_EOF'
nameserver 8.8.8.8
nameserver 1.1.1.1
RESOLV_EOF
        if timeout "$STAGE_TIMEOUT" lb chroot; then
            log_success "lb chroot completed."
        else
            EXIT_CODE=$?
            if [[ $EXIT_CODE -eq 124 ]]; then
                log_warning "lb chroot timed out after ${STAGE_TIMEOUT}s"
            else
                log_warning "lb chroot failed with exit code $EXIT_CODE"
            fi
            if [[ $attempt -lt 2 ]]; then
                log_info "Retrying in 10s..."
                sleep 10
                continue
            fi
            log_error "Build failed at chroot stage after $attempt attempts"
            exit 1
        fi

        # Stage 3: Binary (ISO creation)
        log_info "Stage 3/3: lb binary (create ISO)..."
        if timeout "$STAGE_TIMEOUT" lb binary; then
            log_success "lb binary completed."
        else
            EXIT_CODE=$?
            if [[ $EXIT_CODE -eq 124 ]]; then
                log_warning "lb binary timed out after ${STAGE_TIMEOUT}s"
            else
                log_warning "lb binary failed with exit code $EXIT_CODE"
            fi
            if [[ $attempt -lt 2 ]]; then
                log_info "Retrying in 10s..."
                sleep 10
                continue
            fi
            log_error "Build failed at binary stage after $attempt attempts"
            exit 1
        fi

        BUILD_SUCCESS=true
        break
    done

    if [[ "$BUILD_SUCCESS" != "true" ]]; then
        log_error "Build failed after 2 attempts"
        exit 1
    fi
    log_success "Build completed successfully!"

    # Find and copy the ISO
    BUILT_ISO=$(find . -name "*.iso" -type f | head -1)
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