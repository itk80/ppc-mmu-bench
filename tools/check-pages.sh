#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# Verify all 64 distinct text entry addresses in the final linked image.
set -eu
awk '$4 ~ /^stub_[abcd][abcd][abcd]$/ && $3 ~ /^[tT]$/ {
    if ($1 !~ /000$/ || $2 !~ /^0*([1-9a-f]|[1-3][0-9a-f]|40)$/ || addr[$1]++ || symbol[$4]++) bad = 1
    n++
}
END { if (bad || n != 64) exit 1; print "PASS 64 aligned G12 text entries" }' "$1"
