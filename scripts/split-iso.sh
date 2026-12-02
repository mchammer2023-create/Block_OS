#!/bin/bash
# BlockOS ISO Splitter
# Splits ISO files into chunks <= 2 GB for GitHub release asset limits.
# GitHub free tier limits release assets to 2 GB per file.
#
# Usage:
#   sudo ./scripts/split-iso.sh blockos-lite-amd64.iso
#   sudo ./scripts/split-iso.sh blockos-full-amd64.iso --output-dir ./split
#
# Output: blockos-lite-amd64.iso.part-aa, .part-ab, ... (and .sha256)
# Recombine: cat blockos-lite-amd64.iso.part-* > blockos-lite-amd64.iso

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info()  { echo -e "${BLUE}[INFO]${NC}  $*"; }
log_success(){ echo -e "${GREEN}[OK]${NC}    $*"; }
log_warning(){ echo -e "${YELLOW}[WARN]${NC}  $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }

CHUNK_SIZE="2G"   # 2 GB = GitHub release asset limit

usage() {
    cat <<EOF
Usage: $0 [OPTIONS] <iso-file>

Split an ISO into chunks <= 2 GB for GitHub release assets.

ARGUMENTS:
    iso-file      Path to the ISO file to split

OPTIONS:
    --output-dir DIR   Output directory for chunks (default: ./split)
    --chunk-size SIZE  Max chunk size (default: 2G)
    --help             Show this help

EXAMPLES:
    $0 blockos-lite-amd64.iso
    $0 blockos-full-amd64.iso --output-dir ./split --chunk-size 2G

RECOMBINE:
    cat blockos-lite-amd64.iso.part-* > blockos-lite-amd64.iso
EOF
}

# Parse arguments
ISO_FILE=""
OUTPUT_DIR="./split"
while [[ $# -gt 0 ]]; do
    case "$1" in
        --output-dir) OUTPUT_DIR="$2"; shift 2 ;;
        --chunk-size) CHUNK_SIZE="$2"; shift 2 ;;
        --help) usage; exit 0 ;;
        -*) log_error "Unknown option: $1"; usage; exit 1 ;;
        *) ISO_FILE="$1"; shift ;;
    esac
done

if [[ -z "$ISO_FILE" ]]; then
    log_error "No ISO file specified. Usage: $0 <iso-file>"
    exit 1
fi

if [[ ! -f "$ISO_FILE" ]]; then
    log_error "ISO file not found: $ISO_FILE"
    exit 1
fi

# Check required tools
for tool in split sha256sum; do
    if ! command -v "$tool" &>/dev/null; then
        log_error "Required tool '$tool' not found"
        exit 1
    fi
done

ISO_SIZE=$(stat -c%s "$ISO_FILE")
ISO_SIZE_GB=$((ISO_SIZE / 1024 / 1024 / 1024))
log_info "ISO file: $ISO_FILE ($((ISO_SIZE / 1024 / 1024)) MB / ${ISO_SIZE_GB} GB)"

if [[ $ISO_SIZE -le $((2 * 1024 * 1024 * 1024)) ]]; then
    log_success "ISO is <= 2 GB, no splitting needed."
    log_info "Original file can be uploaded directly as a release asset."
    exit 0
fi

log_warning "ISO exceeds 2 GB, splitting into ${CHUNK_SIZE} chunks..."

mkdir -p "$OUTPUT_DIR"

BASENAME=$(basename "$ISO_FILE")
CHUNK_PREFIX="$OUTPUT_DIR/${BASENAME}.part-"

# Split into chunks
split -b "$CHUNK_SIZE" --numeric-suffixes=1 --suffix-length=2 \
    "$ISO_FILE" "${CHUNK_PREFIX}"

# Count chunks
CHUNK_COUNT=$(find "$OUTPUT_DIR" -maxdepth 1 -name "${BASENAME}.part-*" | wc -l)
log_success "Split into $CHUNK_COUNT chunks in $OUTPUT_DIR/"

# Generate checksums for each chunk
for chunk in "$OUTPUT_DIR/${BASENAME}.part-"*; do
    sha256sum "$chunk" > "${chunk}.sha256"
done
log_success "SHA-256 checksums generated for all chunks."

# Generate a combined checksum file for verification
sha256sum "$OUTPUT_DIR/${BASENAME}.part-"* > "$OUTPUT_DIR/${BASENAME}.sha256"
log_success "Combined checksum saved: $OUTPUT_DIR/${BASENAME}.sha256"

echo ""
log_info "To upload to GitHub release:"
log_info "  1. Upload each ${BASENAME}.part-* file as a separate release asset"
log_info "  2. Upload the .sha256 files as well"
log_info ""
log_info "To recombine after download:"
log_info "  cat ${BASENAME}.part-* > ${BASENAME}.iso"
log_info "  sha256sum -c ${BASENAME}.sha256  # verify integrity"
