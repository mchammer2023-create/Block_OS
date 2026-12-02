#!/bin/bash
# BlockOS Persistence Setup Script
# Creates a persistence partition or file on a USB stick for BlockOS live mode.
# Safe by default: refuses to touch non-removable disks, requires confirmation.
#
# Usage:
#   sudo ./scripts/make-persistent.sh --device /dev/sdX [--size 4G] [--file]
#   sudo ./scripts/make-persistent.sh --list          # List removable disks
#
# Creates a casper-rw partition or file labeled for Ubuntu casper persistence.

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info()  { echo -e "${BLUE}[INFO]${NC}  $*"; }
log_success(){ echo -e "${GREEN}[OK]${NC}    $*"; }
log_warning(){ echo -e "${YELLOW}[WARN]${NC}  $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }

# Defaults
DEVICE=""
SIZE="4G"
MODE="partition"   # partition or file
FORCE=false
DRY_RUN=false
LOOPBACK_FILE="/tmp/blockos-persistence-test.img"
LOOPBACK_SIZE="1G"

usage() {
    cat <<EOF
Usage: $0 [OPTIONS]

Create BlockOS persistence storage on a USB stick.

OPTIONS:
    --device DEV     Target block device (e.g. /dev/sdb) - REQUIRED
    --size SIZE      Size of persistence (default: 4G, e.g. 8G, 16G)
    --file           Create casper-rw file instead of partition
    --list           List removable disks and exit
    --test-loopback  Test persistence using a loopback image file
    --loopback-file  Path for loopback test image (default: /tmp/blockos-persistence-test.img)
    --force          Skip safety checks and confirmation (DANGEROUS)
    --dry-run        Show what would be done without executing
    -h, --help       Show this help

EXAMPLES:
    $0 --list
    $0 --device /dev/sdb --size 8G
    $0 --device /dev/sdb --file --size 4G
    $0 --test-loopback --loopback-file /tmp/test-persistence.img

SAFETY:
    This script refuses to write to non-removable disks by default.
    Use --force to override (you will lose all data on the device).

EOF
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --device) DEVICE="$2"; shift 2 ;;
        --size)   SIZE="$2"; shift 2 ;;
        --file)   MODE="file"; shift ;;
        --list)   MODE="list"; shift ;;
        --test-loopback) MODE="test_loopback"; shift ;;
        --loopback-file) LOOPBACK_FILE="$2"; shift 2 ;;
        --force)  FORCE=true; shift ;;
        --dry-run) DRY_RUN=true; shift ;;
        -h|--help) usage; exit 0 ;;
        *) log_error "Unknown option: $1"; usage; exit 1 ;;
    esac
done

run() {
    if [[ "$DRY_RUN" == true ]]; then
        log_info "[DRY RUN] $*"
    else
        "$@"
    fi
}

# Check root
if [[ $EUID -ne 0 ]]; then
    log_error "This script must be run as root (use sudo)"
    exit 1
fi

# Check required tools
for tool in lsblk parted mkfs.ext4 dd; do
    if ! command -v "$tool" &>/dev/null; then
        log_error "Required tool '$tool' not found"
        exit 1
    fi
done

# ============================================================
# List removable disks
# ============================================================
if [[ "$MODE" == "list" ]]; then
    log_info "Removable block devices:"
    echo ""
    lsblk -d -o NAME,SIZE,TYPE,RO,MODEL | grep -E "disk" || true
    echo ""
    log_info "To check if a device is removable:"
    log_info "  cat /sys/block/DEVICE/removable  (1 = removable, 0 = fixed)"
    exit 0
fi

# ============================================================
# Validate device
# ============================================================
if [[ -z "$DEVICE" ]]; then
    log_error "No device specified. Use --device /dev/sdX or --list to see options."
    exit 1
fi

if [[ ! -b "$DEVICE" ]]; then
    log_error "Device '$DEVICE' is not a block device"
    exit 1
fi

# Check if device is removable
REMOVABLE=$(cat "/sys/block/$(basename "$DEVICE")/removable" 2>/dev/null || echo "0")
if [[ "$REMOVABLE" != "1" && "$FORCE" != "true" ]]; then
    log_error "Device '$DEVICE' is not removable (removable=$REMOVABLE)."
    log_error "Use --list to see removable devices, or --force to override."
    exit 1
fi

# Check if device is mounted
MOUNTED=$(lsblk "$DEVICE" -o MOUNTPOINT -n | grep -v "^$" || true)
if [[ -n "$MOUNTED" ]]; then
    log_error "Device '$DEVICE' is mounted at: $MOUNTED"
    log_error "Unmount it first: umount $DEVICE*"
    exit 1
fi

# Check if device is in use
if command -v fuser &>/dev/null; then
    if fuser "$DEVICE" &>/dev/null; then
        log_error "Device '$DEVICE' is in use. Unmount and close all applications using it."
        exit 1
    fi
fi

# Show device info
DEVICE_SIZE=$(lsblk "$DEVICE" -b -o SIZE -n | tr -d ' ')
DEVICE_MODEL=$(lsblk "$DEVICE" -d -o MODEL -n | tr -d ' ' || echo "unknown")
log_info "Target device: $DEVICE ($DEVICE_MODEL, $((DEVICE_SIZE / 1024 / 1024 / 1024)) GB)"
log_info "Persistence mode: $MODE, size: $SIZE"

# Confirmation
if [[ "$FORCE" != "true" && "$DRY_RUN" != "true" ]]; then
    echo ""
    log_warning "ALL DATA ON $DEVICE WILL BE ERASED!"
    read -p "Type 'YES' to continue: " -r
    if [[ "$REPLY" != "YES" ]]; then
        log_info "Aborted by user."
        exit 0
    fi
fi

# ============================================================
# Create persistence
# ============================================================
if [[ "$MODE" == "partition" ]]; then
    log_info "Creating persistence partition on $DEVICE..."

    # Create a new partition table and a single ext4 partition
    run parted -s "$DEVICE" mklabel gpt
    run parted -s "$DEVICE" mkpart primary ext4 0% 100%
    run parted -s "$DEVICE" set 1 legacy_boot on

    # Wait for device node to appear
    PART="${DEVICE}1"
    if [[ "$DEVICE" =~ nvme|mmcblk ]]; then
        PART="${DEVICE}p1"
    fi

    log_info "Waiting for partition $PART to appear..."
    for i in $(seq 1 10); do
        if [[ -b "$PART" ]]; then
            break
        fi
        sleep 1
    done

    if [[ ! -b "$PART" ]]; then
        log_error "Partition $PART not found after creating partition table"
        exit 1
    fi

    # Format as ext4 with casper-rw label
    run mkfs.ext4 -L casper-rw "$PART"

    log_success "Persistence partition created: $PART (label: casper-rw)"
    log_info "Boot with 'persistent' option to use it."

elif [[ "$MODE" == "file" ]]; then
    log_info "Creating persistence file on $DEVICE..."

    # Find the first partition on the device
    if [[ "$DEVICE" =~ nvme|mmcblk ]]; then
        PART="${DEVICE}p1"
    else
        PART="${DEVICE}1"
    fi

    if [[ ! -b "$PART" ]]; then
        log_error "No partition found on $DEVICE. Create a partition first."
        exit 1
    fi

    # Mount the partition
    MNT_DIR=$(mktemp -d)
    run mount "$PART" "$MNT_DIR"

    # Create casper-rw file
    CASPER_FILE="$MNT_DIR/casper-rw"
    log_info "Creating $SIZE persistence file at $CASPER_FILE..."
    run dd if=/dev/zero of="$CASPER_FILE" bs=1M count=0 seek="$SIZE" 2>/dev/null || \
        run truncate -s "$SIZE" "$CASPER_FILE"
    run mkfs.ext4 -L casper-rw "$CASPER_FILE"

    run umount "$MNT_DIR"
    rmdir "$MNT_DIR"

    log_success "Persistence file created: casper-rw on $PART"
    log_info "Boot with 'persistent' option to use it."
fi

# ============================================================
# Test persistence using a loopback image
# ============================================================
if [[ "$MODE" == "test_loopback" ]]; then
    log_info "Testing persistence with loopback image: $LOOPBACK_FILE ($LOOPBACK_SIZE)"

    # Create the loopback image file
    run truncate -s "$LOOPBACK_SIZE" "$LOOPBACK_FILE"
    run mkfs.ext4 -L casper-rw "$LOOPBACK_FILE"

    # Create a test file inside the image to verify persistence works
    MNT_DIR=$(mktemp -d)
    run mount -o loop "$LOOPBACK_FILE" "$MNT_DIR"

    TEST_FILE="$MNT_DIR/blockos-persistence-test"
    echo "BlockOS persistence test - $(date)" > "$TEST_FILE"
    echo "Test content: persistence is working!" >> "$TEST_FILE"

    run umount "$MNT_DIR"
    rmdir "$MNT_DIR"

    # Verify by mounting again and reading the test file
    run mount -o loop "$LOOPBACK_FILE" "$MNT_DIR"
    if [[ -f "$TEST_FILE" ]]; then
        log_success "Loopback persistence test PASSED"
        log_info "Test file contents:"
        cat "$TEST_FILE"
    else
        log_error "Loopback persistence test FAILED - test file not found"
        exit 1
    fi
    run umount "$MNT_DIR"
    rmdir "$MNT_DIR"

    log_success "Persistence loopback test complete: $LOOPBACK_FILE"
fi

log_success "Persistence setup complete."
log_info "To use: boot BlockOS and select 'Try BlockOS with saved files (persistence)'"
