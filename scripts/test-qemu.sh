#!/bin/bash
# BlockOS QEMU Test Script
# Boots the built ISO in QEMU for testing

set -euo pipefail

# Default values
ISO_PATH=""
EDITION="lite"
RAM="2G"
CPUS="2"
DISK_SIZE="8G"
ENABLE_KVM=true
UEFI=false
PERSISTENCE=false
GRAPHICS="virtio"
DISPLAY="gtk"
SNAPSHOT=false
TIMEOUT=120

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

Boot BlockOS ISO in QEMU for testing.

OPTIONS:
    --iso PATH              Path to ISO file (required, or auto-detect latest in output/)
    --edition lite|full     Edition to test (default: lite, used for auto-detection)
    --ram SIZE              RAM size (default: 2G, use 4G for full edition)
    --cpus N                Number of CPU cores (default: 2)
    --disk-size SIZE        Disk image size for persistence (default: 8G)
    --no-kvm                Disable KVM acceleration
    --uefi                  Boot with UEFI (OVMF) instead of BIOS
    --persistence           Enable persistence with a disk image
    --graphics TYPE         Graphics: virtio, vmware, qxl, std (default: virtio)
    --display TYPE          Display: gtk, sdl, vnc, none (default: gtk)
    --snapshot              Use snapshot mode (changes discarded on exit)
    --timeout SECONDS       Timeout for boot test (default: 120)
    -h, --help              Show this help

EXAMPLES:
    $0 --iso output/BlockOS-lite-20240115-1030.iso
    $0 --edition lite --ram 2G --uefi
    $0 --edition full --ram 4G --persistence --disk-size 16G
    $0 --edition lite --display vnc --timeout 180

NOTES:
    - Requires qemu-system-x86_64, qemu-utils
    - For UEFI: apt install ovmf
    - For KVM: user must be in kvm group or run with sudo
    - Default graphics (virtio) requires guest additions for best performance

EOF
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --iso)
            ISO_PATH="$2"
            shift 2
            ;;
        --edition)
            EDITION="$2"
            shift 2
            ;;
        --ram)
            RAM="$2"
            shift 2
            ;;
        --cpus)
            CPUS="$2"
            shift 2
            ;;
        --disk-size)
            DISK_SIZE="$2"
            shift 2
            ;;
        --no-kvm)
            ENABLE_KVM=false
            shift
            ;;
        --uefi)
            UEFI=true
            shift
            ;;
        --persistence)
            PERSISTENCE=true
            shift
            ;;
        --graphics)
            GRAPHICS="$2"
            shift 2
            ;;
        --display)
            DISPLAY="$2"
            shift 2
            ;;
        --snapshot)
            SNAPSHOT=true
            shift
            ;;
        --timeout)
            TIMEOUT="$2"
            shift 2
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

# Auto-detect ISO if not provided
if [[ -z "$ISO_PATH" ]]; then
    OUTPUT_DIR="/c/ai/projects/blockos/output"
    ISO_PATH=$(find "$OUTPUT_DIR" -name "BlockOS-${EDITION}-*.iso" -type f 2>/dev/null | sort -V | tail -1)
    if [[ -z "$ISO_PATH" ]]; then
        log_error "No ISO found for edition '$EDITION' in $OUTPUT_DIR"
        log_error "Build the ISO first with: sudo ./scripts/make-iso.sh --edition $EDITION"
        exit 1
    fi
    log_info "Auto-detected ISO: $ISO_PATH"
fi

# Validate ISO exists
if [[ ! -f "$ISO_PATH" ]]; then
    log_error "ISO file not found: $ISO_PATH"
    exit 1
fi

# Check QEMU
if ! command -v qemu-system-x86_64 &> /dev/null; then
    log_error "qemu-system-x86_64 not found. Install with: sudo apt install qemu-system-x86"
    exit 1
fi

# Check KVM
KVM_ARGS=()
if [[ "$ENABLE_KVM" == true ]]; then
    if [[ -e /dev/kvm ]]; then
        KVM_ARGS=(-enable-kvm -cpu host)
        log_info "KVM acceleration enabled"
    else
        log_warning "KVM requested but /dev/kvm not available. Falling back to TCG."
        log_warning "For better performance, run: sudo usermod -aG kvm \$USER && newgrp kvm"
    fi
else
    log_info "KVM disabled, using TCG (slower)"
fi

# UEFI firmware
UEFI_ARGS=()
if [[ "$UEFI" == true ]]; then
    OVMF_CODE="/usr/share/OVMF/OVMF_CODE_4M.fd"
    OVMF_VARS="/usr/share/OVMF/OVMF_VARS_4M.fd"
    if [[ ! -f "$OVMF_CODE" ]]; then
        OVMF_CODE="/usr/share/ovmf/OVMF_CODE.fd"
        OVMF_VARS="/usr/share/ovmf/OVMF_VARS.fd"
    fi
    if [[ ! -f "$OVMF_CODE" ]]; then
        log_error "OVMF firmware not found. Install with: sudo apt install ovmf"
        exit 1
    fi
    # shellcheck disable=SC2054
    UEFI_ARGS=(-drive if=pflash,format=raw,readonly=on,file="$OVMF_CODE"
               -drive if=pflash,format=raw,file="$OVMF_VARS")
    log_info "UEFI boot enabled"
fi

# Graphics
GRAPHICS_ARGS=()
case "$GRAPHICS" in
    virtio)
        # shellcheck disable=SC2054
        GRAPHICS_ARGS=(-device virtio-vga-gl -display "$DISPLAY",gl=on)
        ;;
    vmware)
        GRAPHICS_ARGS=(-device vmware-svga -display "$DISPLAY")
        ;;
    qxl)
        GRAPHICS_ARGS=(-device qxl-vga -display "$DISPLAY")
        ;;
    std)
        GRAPHICS_ARGS=(-vga std -display "$DISPLAY")
        ;;
    *)
        log_error "Unknown graphics type: $GRAPHICS"
        exit 1
        ;;
esac

# Disk for persistence
DISK_ARGS=()
DISK_IMG="/tmp/blockos-test-${EDITION}.qcow2"
if [[ "$PERSISTENCE" == true ]]; then
    if [[ ! -f "$DISK_IMG" ]]; then
        log_info "Creating persistence disk image: $DISK_IMG ($DISK_SIZE)"
        qemu-img create -f qcow2 "$DISK_IMG" "$DISK_SIZE"
    fi
    # shellcheck disable=SC2054
    DISK_ARGS=(-drive file="$DISK_IMG",format=qcow2,if=virtio)
    log_info "Persistence enabled with disk: $DISK_IMG"
fi

# Snapshot mode
SNAPSHOT_ARGS=()
if [[ "$SNAPSHOT" == true ]]; then
    SNAPSHOT_ARGS=(-snapshot)
    log_info "Snapshot mode enabled (changes will be discarded)"
fi

# Build QEMU command
# shellcheck disable=SC2054
QEMU_CMD=(
    qemu-system-x86_64
    -machine q35,accel=kvm:tcg
    -m "$RAM"
    -smp "$CPUS"
    "${KVM_ARGS[@]}"
    "${UEFI_ARGS[@]}"
    "${GRAPHICS_ARGS[@]}"
    -cdrom "$ISO_PATH"
    "${DISK_ARGS[@]}"
    "${SNAPSHOT_ARGS[@]}"
    -netdev user,id=net0 -device virtio-net-pci,netdev=net0
    -usb -device usb-tablet
    -rtc base=utc,clock=host
    -name "BlockOS-${EDITION}-test"
)

log_info "Starting QEMU with BlockOS $EDITION edition"
log_info "ISO: $ISO_PATH"
log_info "RAM: $RAM, CPUs: $CPUS"
log_info "Graphics: $GRAPHICS, Display: $DISPLAY"
log_info "Timeout: ${TIMEOUT}s"
echo ""
log_info "QEMU command: ${QEMU_CMD[*]}"
echo ""

# Run QEMU with timeout
if timeout "$TIMEOUT" "${QEMU_CMD[@]}"; then
    log_success "QEMU exited normally"
else
    EXIT_CODE=$?
    if [[ $EXIT_CODE -eq 124 ]]; then
        log_warning "QEMU timed out after ${TIMEOUT}s (this may be normal for first boot)"
    else
        log_error "QEMU exited with code $EXIT_CODE"
    fi
fi

# Cleanup snapshot disk if used
if [[ "$SNAPSHOT" == true && -f "$DISK_IMG" ]]; then
    # Keep the disk for snapshot mode, it's the overlay
    log_info "Snapshot disk preserved at: $DISK_IMG"
fi