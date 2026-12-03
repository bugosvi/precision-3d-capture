#!/usr/bin/env bash
# Prepare a Raspberry Pi that runs the OpenScan3 image for the Scanner HAT.
#
#   sudo bash setup-pi.sh mini      # OpenScan Mini mechanics
#   sudo bash setup-pi.sh midi      # OpenScan Midi mechanics
#
# What it does:
#   1. /boot/firmware/config.txt: hardware PWM on GPIO12/13 for the two light channels
#      (dtoverlay=pwm-2chan, on-board audio off). A backup of the file is kept next to it.
#      The serial port is left alone: while GPIO14 stays low the TMC2209 drivers lower the motor
#      current at standstill by themselves. The script only warns if the port is switched on.
#   2. Copies both device presets to /etc/openscan3/device/.
#   3. Asks the running OpenScan3 service to switch to the preset of the chosen mechanics.
#
# Running it twice is harmless. Reboot afterwards.

set -euo pipefail

variant="${1:-}"
case "$variant" in
    mini | midi) ;;
    *)
        echo "usage: sudo bash $0 mini|midi" >&2
        exit 2
        ;;
esac

if [ "$(id -u)" -ne 0 ]; then
    echo "run this with sudo" >&2
    exit 1
fi

here="$(cd "$(dirname "$0")" && pwd)"
boot_config="${BOOT_CONFIG:-/boot/firmware/config.txt}"
preset_dir="${PRESET_DIR:-/etc/openscan3/device}"
api="${OPENSCAN_API:-http://127.0.0.1:8000/latest}"
preset="scanner-hat-${variant}.json"

if [ ! -f "$boot_config" ]; then
    echo "$boot_config not found. This script expects Raspberry Pi OS Bookworm or newer." >&2
    exit 1
fi
if [ ! -d "$preset_dir" ]; then
    echo "$preset_dir not found. Is this the OpenScan3 image?" >&2
    exit 1
fi

# --- 1. boot configuration ---------------------------------------------------------------------------
wanted=("dtparam=audio=off" "dtoverlay=pwm-2chan")
missing=()
for line in "${wanted[@]}"; do
    grep -qxF "$line" "$boot_config" || missing+=("$line")
done

if [ "${#missing[@]}" -gt 0 ] || grep -qE '^dtparam=audio=on' "$boot_config"; then
    backup="${boot_config}.before-scanner-hat"
    [ -f "$backup" ] || cp "$boot_config" "$backup"
    # the stock file switches the on-board audio on; it shares the PWM hardware with GPIO12/13
    sed -i -E 's/^dtparam=audio=on/#&/' "$boot_config"
    if [ "${#missing[@]}" -gt 0 ]; then
        {
            echo ""
            echo "# Scanner HAT"
            echo "[all]"
            printf '%s\n' "${missing[@]}"
        } >>"$boot_config"
    fi
    echo "updated $boot_config (backup: $backup)"
else
    echo "$boot_config already has the Scanner HAT lines"
fi

if grep -qE '^enable_uart=1' "$boot_config"; then
    echo "note: enable_uart=1 is set. GPIO14 then idles high and the motor drivers keep the full current"
    echo "      at standstill. Remove that line unless you configure the drivers over UART yourself."
fi

# --- 2. device presets -------------------------------------------------------------------------------
for file in "$here"/openscan3/scanner-hat-*.json; do
    target="$preset_dir/$(basename "$file")"
    cp "$file" "$target"
    chown --reference="$preset_dir" "$target"
    chmod 644 "$target"
    echo "installed $target"
done

# --- 3. activate ---------------------------------------------------------------------------------------
if command -v curl >/dev/null &&
    curl -fs -o /dev/null -X PUT -H "Content-Type: application/json" \
        -d "{\"config_file\": \"$preset\"}" "$api/device/configurations/current"; then
    echo "OpenScan3 now uses $preset"
else
    echo "Could not switch the preset through the API at $api."
    echo "Open the web interface and choose \"Scanner HAT rev A, ${variant^}\" in the device settings instead."
fi

echo "Done. Reboot now: sudo reboot"
