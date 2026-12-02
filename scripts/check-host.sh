#!/usr/bin/env bash
# check-host.sh: Prüft die Host-Plattform nach ADR 003, Abschnitt "Bestätigung".
#
# Erstellt mit Claude (Anthropic) am 28.11.2026.
# Auftrag: Prüfskript zu setup-host.sh. Es prüft GPU auf dem Host, Docker,
# NVIDIA-Runtime, CDI-Gerät, GPU im Container, den nbody-Benchmark und in WSL
# die .wslconfig. Es gibt alle Versionen für das Testprotokoll aus und schreibt
# die Ausgabe auf Wunsch zusätzlich in eine Datei. Exit-Code 1, wenn eine
# Prüfung fehlschlägt.
#
# Aufruf:
#   bash scripts/check-host.sh                 # nur Ausgabe im Terminal
#   bash scripts/check-host.sh umgebung.txt    # zusätzlich in umgebung.txt

# Ohne -e: Alle Prüfungen sollen laufen, auch wenn eine davon fehlschlägt.
set -uo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
SMI_IMAGE=ubuntu:24.04
NBODY_IMAGE=nvcr.io/nvidia/k8s/cuda-sample:nbody
failures=0

ok()     { printf '[OK]      %s\n' "$*"; }
fail()   { printf '[FEHLER]  %s\n' "$*"; failures=$((failures + 1)); }
note()   { printf '[HINWEIS] %s\n' "$*"; }
indent() { sed 's/^/          /'; }
field()  { printf '  %-26s %s\n' "$1:" "${2:-nicht gefunden}"; }

is_wsl() { grep -qi microsoft /proc/sys/kernel/osrelease; }

# Unter WSL liegt nvidia-smi nicht im PATH von root, daher der feste Pfad.
nvidia_smi() {
    if [[ -x /usr/lib/wsl/lib/nvidia-smi ]]; then
        /usr/lib/wsl/lib/nvidia-smi "$@"
    else
        nvidia-smi "$@"
    fi
}

windows_wslconfig_path() {
    local profile
    profile=$(cd /mnt/c && cmd.exe /c 'echo %USERPROFILE%' 2>/dev/null | tr -d '\r') || return 1
    [[ -n $profile && $profile != *%* ]] || return 1
    echo "$(wslpath -u "$profile")/.wslconfig"
}

# Gibt den Wert von Schlüssel $3 im Abschnitt [$2] der INI-Datei $1 aus.
ini_get() {
    awk -v section="$2" -v key="$3" '
        { sub(/\r$/, "") }
        /^[[:space:]]*\[.*\][[:space:]]*$/ {
            name = $0
            gsub(/[][[:space:]]/, "", name)
            in_section = (tolower(name) == tolower(section))
            next
        }
        in_section && $0 ~ "^[[:space:]]*" key "[[:space:]]*=" {
            sub(/^[^=]*=[[:space:]]*/, "")
            sub(/[[:space:]]*$/, "")
            value = $0
        }
        END { print value }
    ' "$1"
}

check_gpu_host() {
    local out
    if out=$(nvidia_smi -L 2>&1) && [[ $out == GPU* ]]; then
        ok "GPU auf dem Host"
    else
        fail "GPU auf dem Host: nvidia-smi findet keine GPU"
    fi
    echo "$out" | indent
}

check_systemd() {
    if [[ -d /run/systemd/system ]]; then
        ok "systemd läuft"
    else
        fail "systemd läuft nicht (in WSL: setup-host.sh starten)"
    fi
}

check_docker() {
    if systemctl is-active --quiet docker && "${DOCKER[@]}" info >/dev/null 2>&1; then
        ok "Docker Engine läuft"
    else
        fail "Docker Engine läuft nicht oder ist nicht erreichbar"
        return
    fi
    if [[ ${DOCKER[0]} == sudo ]]; then
        note "docker geht nur mit sudo. Die Gruppe docker gilt erst nach einer neuen Anmeldung."
    fi
    if "${DOCKER[@]}" compose version >/dev/null 2>&1; then
        ok "Docker Compose vorhanden"
    else
        fail "Docker Compose fehlt (Paket docker-compose-plugin)"
    fi
}

check_nvidia_runtime() {
    if "${DOCKER[@]}" info --format '{{json .Runtimes}}' 2>/dev/null | grep -q '"nvidia"'; then
        ok "NVIDIA-Runtime bei Docker registriert"
    else
        fail "NVIDIA-Runtime fehlt in Docker (sudo nvidia-ctk runtime configure --runtime=docker)"
    fi
}

check_cdi() {
    local devices
    devices=$(nvidia-ctk cdi list 2>/dev/null)
    if grep -qx 'nvidia.com/gpu=all' <<<"$devices"; then
        ok "CDI-Gerät nvidia.com/gpu=all vorhanden"
        echo "$devices" | indent
    else
        fail "CDI-Gerät nvidia.com/gpu=all fehlt (setup-host.sh erneut starten)"
    fi
}

check_gpu_container() {
    local out
    if out=$("${DOCKER[@]}" run --rm --quiet --gpus=all "$SMI_IMAGE" nvidia-smi -L 2>&1) && [[ $out == *GPU\ 0* ]]; then
        ok "GPU im Container ($SMI_IMAGE)"
    else
        fail "GPU im Container ($SMI_IMAGE)"
    fi
    echo "$out" | indent
}

check_nbody() {
    local out
    if out=$("${DOCKER[@]}" run --rm --quiet --gpus=all "$NBODY_IMAGE" nbody -gpu -benchmark 2>&1) \
        && grep -q 'GFLOP/s' <<<"$out"; then
        ok "nbody-Benchmark ($NBODY_IMAGE)"
        grep -E 'CUDA device|GFLOP/s' <<<"$out" | indent
    else
        fail "nbody-Benchmark ($NBODY_IMAGE)"
        tail -n 5 <<<"$out" | indent
    fi
}

check_wslconfig() {
    local file value
    if ! file=$(windows_wslconfig_path); then
        fail ".wslconfig: Windows-Benutzerprofil nicht gefunden"
        return
    fi
    if [[ -f $file ]]; then
        value=$(ini_get "$file" general instanceIdleTimeout)
    fi
    if [[ ${value:-} == -1 ]]; then
        ok ".wslconfig: instanceIdleTimeout=-1 ($file)"
    else
        fail ".wslconfig: instanceIdleTimeout ist '${value:-nicht gesetzt}', erwartet -1 ($file)"
    fi
}

check_repo_location() {
    if [[ $SCRIPT_DIR == /mnt/[a-z]/* ]]; then
        note "Das Repository liegt im Windows-Dateisystem ($SCRIPT_DIR). Laut ADR 003 gehören Repository und Daten für die Tests ins WSL-Dateisystem."
    fi
}

cuda_version() { nvidia_smi 2>/dev/null | grep -o 'CUDA Version: [0-9.]*' | cut -d' ' -f3; }
image_digest() { "${DOCKER[@]}" image inspect --format '{{index .RepoDigests 0}}' "$1" 2>/dev/null; }

print_versions() {
    if is_wsl; then
        echo "  WSL und Windows (wsl --version):"
        # wsl.exe schreibt UTF-16, die Nullbytes werden entfernt.
        wsl.exe --version 2>/dev/null | tr -d '\0\r' | grep -v '^$' | sed 's/^/    /'
    fi
    field "Distribution" "$(. /etc/os-release && echo "$PRETTY_NAME")"
    field "Kernel" "$(uname -r)"
    field "Docker Engine" "$("${DOCKER[@]}" version --format '{{.Server.Version}}' 2>/dev/null)"
    field "containerd" "$(dpkg-query -W -f='${Version}' containerd.io 2>/dev/null)"
    field "Docker Compose" "$("${DOCKER[@]}" compose version --short 2>/dev/null)"
    field "NVIDIA Container Toolkit" "$(dpkg-query -W -f='${Version}' nvidia-container-toolkit 2>/dev/null)"
    field "NVIDIA-Treiber" "$(nvidia_smi --query-gpu=driver_version --format=csv,noheader 2>/dev/null | head -n 1)"
    field "CUDA (vom Treiber)" "$(cuda_version)"
    field "GPU" "$(nvidia_smi --query-gpu=name --format=csv,noheader 2>/dev/null | head -n 1)"
    echo "  Images (Tag und Digest):"
    local image
    for image in "$SMI_IMAGE" "$NBODY_IMAGE"; do
        printf '    %s\n' "$(image_digest "$image" || echo "$image (nicht vorhanden)")"
    done
}

main() {
    echo "Prüfung der Host-Plattform (ADR 003), $(date '+%Y-%m-%d %H:%M:%S'), Rechner $(hostname)"
    echo

    # Ohne Mitgliedschaft in der Gruppe docker (z. B. direkt nach setup-host.sh) über sudo
    if docker info >/dev/null 2>&1; then
        DOCKER=(docker)
    else
        DOCKER=(sudo docker)
    fi

    echo "Prüfungen"
    check_gpu_host
    check_systemd
    check_docker
    check_nvidia_runtime
    check_cdi
    check_gpu_container
    check_nbody
    if is_wsl; then
        check_wslconfig
        check_repo_location
    fi

    echo
    echo "Versionen"
    print_versions

    echo
    if (( failures > 0 )); then
        echo "Ergebnis: $failures Prüfung(en) fehlgeschlagen."
        return 1
    fi
    echo "Ergebnis: Alle Prüfungen bestanden."
}

if [[ $# -ge 1 ]]; then
    main 2>&1 | tee "$1"
    exit "${PIPESTATUS[0]}"
fi
main
