#!/bin/bash
# BlockOS Release Helper
# Creates a GitHub release with ISOs, checksums, and release notes.
# Handles splitting ISOs > 2 GB into chunks for GitHub's asset limit.
#
# Usage:
#   ./scripts/make-release.sh v1.0.0
#
# Requires: gh (GitHub CLI) authenticated with repo and workflow scopes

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

TAG="$1"
OUTPUT_DIR="./output"
SPLIT_DIR="./split"
RELEASE_NOTES="./RELEASE-NOTES.md"

if [[ -z "$TAG" ]]; then
    log_error "Usage: $0 <tag> (e.g. v1.0.0)"
    exit 1
fi

# Check gh is authenticated
if ! gh auth status &>/dev/null; then
    log_error "gh CLI not authenticated. Run: gh auth login"
    exit 1
fi

# Check for ISOs
if ! ls "$OUTPUT_DIR"/BlockOS-*.iso &>/dev/null; then
    log_error "No ISOs found in $OUTPUT_DIR/. Build them first."
    exit 1
fi

# Create split directory if any ISO > 2 GB
mkdir -p "$SPLIT_DIR"

# Generate release notes from template
VERSION="${TAG#v}"
if [[ -f "RELEASE-NOTES.md.template" ]]; then
    sed "s/{{VERSION}}/$VERSION/g" "RELEASE-NOTES.md.template" > "$RELEASE_NOTES"
    log_success "Release notes generated: $RELEASE_NOTES"
fi

# Process each ISO: checksum + split if needed
for iso in "$OUTPUT_DIR"/BlockOS-*.iso; do
    basename_iso=$(basename "$iso")

    # Generate checksum
    sha256sum "$iso" > "${iso}.sha256"
    log_success "Checksum: ${basename_iso}.sha256"

    # Split if > 2 GB
    iso_size=$(stat -c%s "$iso")
    if [[ $iso_size -gt $((2 * 1024 * 1024 * 1024)) ]]; then
        log_warning "$basename_iso exceeds 2 GB, splitting..."
        ./scripts/split-iso.sh "$iso" --output-dir "$SPLIT_DIR"
    fi
done

# Create or update GitHub release
if gh release view "$TAG" &>/dev/null; then
    log_info "Release $TAG already exists, updating..."
else
    log_info "Creating release $TAG..."
    gh release create "$TAG" --title "BlockOS $VERSION" --notes-file "$RELEASE_NOTES" --draft
fi

# Upload assets
for iso in "$OUTPUT_DIR"/BlockOS-*.iso; do
    basename_iso=$(basename "$iso")
    gh release upload "$TAG" "$iso" "${iso}.sha256"
    log_success "Uploaded: $basename_iso + checksum"
done

# Upload split chunks if any
if ls "$SPLIT_DIR"/*.part-* &>/dev/null; then
    for chunk in "$SPLIT_DIR"/*.part-*; do
        gh release upload "$TAG" "$chunk" "${chunk}.sha256"
    done
    log_success "Uploaded split chunks."
fi

# Upload release notes
gh release upload "$TAG" "$RELEASE_NOTES"

# Publish release (remove draft)
gh release edit "$TAG" --draft=false

log_success "Release $TAG published!"
log_info "View at: https://github.com/mchammer2023-create/Block_OS/releases/tag/$TAG"
