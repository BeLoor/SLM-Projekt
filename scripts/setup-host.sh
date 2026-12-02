#!/usr/bin/env bash
# setup-host.sh: Richtet den Host für die Pipeline ein (siehe ADR 003).
#
# Erstellt mit Claude (Anthropic) am 28.11.2026.
# Auftrag: Einrichtungsskript für Ubuntu unter WSL2 und für einen Linux-Server
# mit NVIDIA-GPU. Es aktiviert in WSL2 systemd, prüft den NVIDIA-Treiber,
# installiert Docker Engine aus dem offiziellen Docker-Repository, nimmt den
# Nutzer in die Gruppe docker auf, installiert das NVIDIA Container Toolkit,
# registriert es bei Docker und stellt die CDI-Spezifikation sicher. In WSL
# setzt es instanceIdleTimeout=-1 in der Windows-.wslconfig (mit Backup).
# Es darf mehrfach laufen und ruft am Ende check-host.sh auf.
#
# Aufruf als normaler Nutzer (sudo fragt das Skript selbst):
#   bash scripts/setup-host.sh
# Bestimmte Toolkit-Version statt der neuesten:
#   NVIDIA_CONTAINER_TOOLKIT_VERSION=1.20.1-1 bash scripts/setup-host.sh
#
# Grundlage:
#   https://docs.docker.com/engine/install/ubuntu/
#   https://docs.docker.com/engine/install/linux-postinstall/
#   https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html
#   https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/cdi-support.html
#   https://docs.nvidia.com/cuda/wsl-user-guide/index.html
#   https://learn.microsoft.com/en-us/windows/wsl/systemd
#   https://learn.microsoft.com/en-us/windows/wsl/wsl-config

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
CURRENT_USER=$(id -un)
WSL_RESTART_NEEDED=0
RELOGIN_NEEDED=0

info() { printf '\n==> %s\n' "$*"; }
warn() { printf 'WARNUNG: %s\n' "$*" >&2; }
die()  { printf 'FEHLER: %s\n' "$*" >&2; exit 1; }

is_wsl() { grep -qi microsoft /proc/sys/kernel/osrelease; }

existing_or_null() {
    if [[ -f $1 ]]; then echo "$1"; else echo /dev/null; fi
}

# Gibt die INI-Datei $1 so aus, dass im Abschnitt [$2] die Zeile $3=$4 steht.
# Fehlen Abschnitt oder Schlüssel, werden sie ergänzt. Alle anderen Zeilen
# bleiben erhalten. Windows-Zeilenenden werden zu LF (WSL liest beides).
ini_with_key() {
    awk -v section="$2" -v key="$3" -v value="$4" '
        function add_if_missing() {
            if (in_section && !done) { print key "=" value; done = 1 }
        }
        { sub(/\r$/, "") }
        /^[[:space:]]*\[.*\][[:space:]]*$/ {
            add_if_missing()
            name = $0
            gsub(/[][[:space:]]/, "", name)
            in_section = (tolower(name) == tolower(section))
            print
            next
        }
        in_section && $0 ~ "^[[:space:]]*" key "[[:space:]]*=" {
            if (!done) { print key "=" value; done = 1 }
            next
        }
        { print }
        END {
            add_if_missing()
            if (!done) {
                if (NR > 0) print ""
                print "[" section "]"
                print key "=" value
            }
        }
    ' "$1"
}

windows_wslconfig_path() {
    local profile
    # cmd.exe aus /mnt/c starten, sonst warnt es vor dem UNC-Pfad des WSL-Verzeichnisses.
    profile=$(cd /mnt/c && cmd.exe /c 'echo %USERPROFILE%' 2>/dev/null | tr -d '\r') || return 1
    [[ -n $profile && $profile != *%* ]] || return 1
    echo "$(wslpath -u "$profile")/.wslconfig"
}

check_prerequisites() {
    info "Voraussetzungen"
    [[ $EUID -ne 0 ]] || die "Bitte als normaler Nutzer starten, nicht mit sudo oder als root."
    # shellcheck source=/dev/null
    . /etc/os-release
    [[ ${ID:-} == ubuntu ]] || die "Das Skript ist nur für Ubuntu gedacht (gefunden: ${PRETTY_NAME:-unbekannt})."
    echo "System: $PRETTY_NAME$(is_wsl && echo ' unter WSL2')"
    echo "Für die Installation wird das sudo-Passwort benötigt."
    sudo -v
}

setup_wslconfig() {
    info "WSL: instanceIdleTimeout=-1 in der Windows-.wslconfig"
    local file tmp backup
    if ! file=$(windows_wslconfig_path); then
        warn "Windows-Benutzerprofil nicht gefunden. Bitte in %UserProfile%\\.wslconfig im Abschnitt [general] die Zeile instanceIdleTimeout=-1 selbst eintragen."
        return
    fi
    tmp=$(mktemp)
    ini_with_key "$(existing_or_null "$file")" general instanceIdleTimeout -1 > "$tmp"
    if [[ -f $file ]] && cmp -s "$tmp" "$file"; then
        echo "Bereits gesetzt in $file."
        rm -f "$tmp"
        return
    fi
    if [[ -f $file ]]; then
        backup="$file.bak-$(date +%Y%m%d-%H%M%S)"
        cp "$file" "$backup"
        echo "Backup der alten Datei: $backup"
    fi
    cp "$tmp" "$file"
    rm -f "$tmp"
    echo "Gesetzt in $file."
    WSL_RESTART_NEEDED=1
}

setup_wsl_systemd() {
    info "WSL: systemd"
    # /run/systemd/system gibt es nur, wenn systemd als PID 1 läuft.
    if [[ -d /run/systemd/system ]]; then
        echo "systemd läuft."
        return
    fi
    local tmp
    tmp=$(mktemp)
    ini_with_key "$(existing_or_null /etc/wsl.conf)" boot systemd true > "$tmp"
    sudo install -m 0644 "$tmp" /etc/wsl.conf
    rm -f "$tmp"
    cat <<'EOF'

systemd ist jetzt in /etc/wsl.conf eingetragen. Es startet erst nach einem Neustart von WSL:
  1. In PowerShell ausführen: wsl --shutdown
  2. Etwa 8 Sekunden warten, Ubuntu wieder öffnen und dieses Skript erneut starten.
EOF
    exit 1
}

check_nvidia_driver() {
    info "NVIDIA-Treiber"
    if is_wsl; then
        [[ -e /dev/dxg ]] || die "/dev/dxg fehlt, WSL hat keinen GPU-Zugriff. Bitte WSL aktualisieren (wsl --update in PowerShell)."
        /usr/lib/wsl/lib/nvidia-smi -L \
            || die "Keine GPU gefunden. Bitte den aktuellen NVIDIA-Treiber unter Windows installieren. In WSL wird kein Linux-Treiber installiert."
        if dpkg-query -W -f='${db:Status-Abbrev}${Package}\n' 'nvidia-driver-*' 2>/dev/null | grep -q '^ii'; then
            warn "In WSL ist ein Linux-Treiber (nvidia-driver-*) installiert. NVIDIA rät davon ab, weil er den Treiber von Windows überschreibt."
        fi
    else
        command -v nvidia-smi >/dev/null \
            || die "nvidia-smi fehlt. Bitte zuerst den NVIDIA-Treiber über die Paketverwaltung installieren (z. B. sudo ubuntu-drivers install) und neu starten."
        nvidia-smi -L || die "nvidia-smi findet keine GPU. Bitte den Treiber prüfen."
    fi
}

install_docker() {
    info "Docker Engine"
    local docker_path
    if docker_path=$(command -v docker) && [[ $(readlink -f "$docker_path") == *docker-desktop* ]]; then
        die "$docker_path gehört zu Docker Desktop. Laut ADR 003 wird Docker Desktop nicht genutzt. Bitte dort die WSL-Integration für diese Distribution abschalten."
    fi

    # Pakete, die laut Docker-Anleitung mit Docker Engine kollidieren
    local conflicting
    mapfile -t conflicting < <(dpkg --get-selections docker.io docker-compose docker-compose-v2 \
        docker-doc docker-buildx podman-docker containerd runc 2>/dev/null | awk '$2 == "install" { print $1 }')
    if (( ${#conflicting[@]} > 0 )); then
        sudo apt-get remove -y "${conflicting[@]}"
    fi

    sudo apt-get update
    sudo apt-get install -y ca-certificates curl
    sudo install -m 0755 -d /etc/apt/keyrings
    sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
    sudo chmod a+r /etc/apt/keyrings/docker.asc

    # Ältere Anleitungen legen docker.list an. Neben docker.sources führt sie zu doppelten Quellen.
    sudo rm -f /etc/apt/sources.list.d/docker.list

    local codename
    codename=$(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
    sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $codename
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF

    sudo apt-get update
    sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
    sudo systemctl enable --now docker.service containerd.service
}

add_user_to_docker_group() {
    info "Gruppe docker"
    sudo groupadd -f docker
    if id -nG "$CURRENT_USER" | tr ' ' '\n' | grep -qx docker; then
        echo "$CURRENT_USER ist bereits in der Gruppe docker."
    else
        sudo usermod -aG docker "$CURRENT_USER"
        echo "$CURRENT_USER wurde in die Gruppe docker aufgenommen."
        RELOGIN_NEEDED=1
    fi
}

install_nvidia_toolkit() {
    info "NVIDIA Container Toolkit"
    sudo apt-get install -y --no-install-recommends ca-certificates curl gnupg2
    # --batch --yes: beim zweiten Lauf existiert die Schlüsseldatei schon, ohne die Optionen fragt gpg nach.
    curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey \
        | sudo gpg --batch --yes --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
    curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
        | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
        | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list >/dev/null
    sudo apt-get update

    local v=""
    if [[ -n ${NVIDIA_CONTAINER_TOOLKIT_VERSION:-} ]]; then
        v="=$NVIDIA_CONTAINER_TOOLKIT_VERSION"
        echo "Gewünschte Version: $NVIDIA_CONTAINER_TOOLKIT_VERSION"
    fi
    # --allow-downgrades, damit eine ältere Wunschversion auch über eine neuere installiert werden kann
    sudo apt-get install -y --allow-downgrades \
        "nvidia-container-toolkit$v" \
        "nvidia-container-toolkit-base$v" \
        "libnvidia-container-tools$v" \
        "libnvidia-container1$v"
}

ensure_cdi_spec() {
    info "CDI-Spezifikation"
    # Ab Toolkit 1.18 erzeugt nvidia-cdi-refresh die Datei bei jedem Start neu.
    if systemctl cat nvidia-cdi-refresh.service >/dev/null 2>&1; then
        sudo systemctl enable --now nvidia-cdi-refresh.path
        sudo systemctl enable nvidia-cdi-refresh.service
        sudo systemctl restart nvidia-cdi-refresh.service || true
    fi
    if [[ ! -s /var/run/cdi/nvidia.yaml ]]; then
        warn "nvidia-cdi-refresh hat keine Spezifikation erzeugt (Log: sudo journalctl -u nvidia-cdi-refresh.service). Sie wird jetzt von Hand erzeugt. Nach einem Neustart fehlt sie dann wieder, bitte das Skript in dem Fall erneut starten."
        sudo nvidia-ctk cdi generate --output=/var/run/cdi/nvidia.yaml
    fi
    nvidia-ctk cdi list
}

register_nvidia_runtime() {
    info "NVIDIA-Runtime bei Docker registrieren"
    sudo nvidia-ctk runtime configure --runtime=docker
    sudo systemctl restart docker
}

print_notes() {
    if (( WSL_RESTART_NEEDED )); then
        echo
        echo "Hinweis: Die geänderte .wslconfig gilt erst nach 'wsl --shutdown' in PowerShell."
    fi
    if (( RELOGIN_NEEDED )); then
        echo
        echo "Hinweis: Die Gruppe docker gilt erst nach einer neuen Anmeldung (in WSL: 'wsl --shutdown' in PowerShell, dann Ubuntu neu öffnen)."
        echo "Bis dahin funktioniert docker nur mit sudo."
    fi
}

main() {
    check_prerequisites
    if is_wsl; then
        setup_wslconfig
        setup_wsl_systemd
    fi
    check_nvidia_driver
    install_docker
    add_user_to_docker_group
    install_nvidia_toolkit
    ensure_cdi_spec
    register_nvidia_runtime

    info "Prüfung mit check-host.sh"
    local status=0
    bash "$SCRIPT_DIR/check-host.sh" || status=$?
    print_notes
    exit "$status"
}

main "$@"
