#!/usr/bin/env bash
set -euo pipefail
fastboot devices
fastboot flash boot_a boot.img
fastboot flash vendor_a vendor.img
fastboot flash system_a system.img
fastboot set_active a
echo "Optional clean wipe (if coming from another ROM): fastboot flash userdata userdata.sparse"
fastboot reboot
