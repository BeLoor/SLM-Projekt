---
status: proposed
date: 2026-11-28
decision-makers: BeLoor, Mystery676767
consulted: BeLoor, Mystery676767
informed: BeLoor, Mystery676767
---
# Wahl der Host-Plattform

## Kontext und Problemstellung

Im [Architekturentwurf](../planning/architekturentwurf.md) ist als erste Annahme festgehalten, dass das System auf einer schlanken Linux-Distribution läuft und die Komponenten in Docker-Containern betrieben werden. Das Modell soll wie im [Problemverständnis](../planning/problemverstaendnis.md) beschrieben, auf einer RTX 4080 SUPER laufen können. Für Entwicklung, Tests und Demonstration steht dafür ein Windows-Rechner mit dieser Grafikkarte zur Verfügung.

Die Frage über die grundlagende Infrastruktur ist während der Konzeption des Tests für ADR 002 aufgekommen, denn die Ergebnisse der Tests müssen auf den späteren Betrieb übertragbar sein. Das geht am besten, wenn die Tests direkt auf der finalen Host-Plattform laufen.

Host-Plattform meint hier alles, was unterhalb der Container liegt: Betriebssystem, Virtualisierung, Container-Laufzeit und GPU-Anbindung.

Auf welcher Host-Plattform laufen die Komponenten, damit Tests, Demonstration und späterer Betrieb dieselbe Softwareumgebung nutzen?

## Entscheidungstreiber

* Die Host-Plattform muss:
    * auf der vorhandenen Hardware laufen (Windows 11 Pro, AMD Ryzen 7 7800X3D, RTX 4080 SUPER, 32 GB RAM)
    * den Komponenten Zugriff auf die NVIDIA-GPU ermöglichen
    * für Tests, Demonstration und späteren Betrieb dieselbe Softwareumgebung bereitstellen
    * die Daten lokal verarbeiten (Urheberrecht und personenbezogene Daten, siehe ADR 002)
    * frei verfügbar und nutzbar sein
    * nach dem Klonen des Repositorys einfach aufzusetzen sein (Erfolgskriterium aus dem Problemverständnis)
* Die Host-Plattform sollte:
    * mit geringem Wartungsaufwand zuverlässig laufen
    * einen späteren Umzug auf einen Linux-Server ohne Änderungen an den Komponenten erlauben
    * gegenüber einer nativen Ausführung wenig Leistung verlieren
    * sich genauso einrichten lassen wie ein Linux-Server
    * ohne großen Mehraufwand auf Windowss für die Entwicklung laufen

## Betrachtete Optionen

* Native Installation unter Windows
* Docker Desktop mit WSL2-Backend unter Windows
* Docker Engine direkt in einer WSL2-Distribution
* Linux nativ auf demselben Rechner (Dual-Boot)
* Externer GPU-Server (Hochschule oder Cloud)

## Entscheidung

"Docker Engine direkt in einer WSL2-Distribution", weil damit alle Muss-Kriterien auf der vorhandenen Hardware erfüllt werden und die Einrichtung leicht auf einen Linux-Server übertragbar ist. Docker Desktop wäre zwar unter Windows initial schneller eingerichtet, aber es bringt die Docker Engine und GPU-Anbindung über einen eigenen Windows-Installer mit und wird anders gepflegt als ein Linux-Server.

Als WSL2-Distribution wird Ubuntu genutzt, das `wsl --install` standardmäßig installiert [10]. Dort ist systemd bereits aktiv, sodass Docker als Dienst laufen kann, ohne dass es nach jedem Start der Distribution von Hand gestartet werden muss. [9]. Die genaue Ubuntu-Version ist 22.04.

In der `.wslconfig` wird `instanceIdleTimeout=-1` gesetzt, damit WSL die Distribution nicht automatisch beendet [4] (siehe Konsequenzen).

### Konsequenzen

* Gut, weil die Container unverändert auf einem Linux-Server mit NVIDIA-GPU laufen
* Gut, weil Tests auf den späteren Betrieb übertragbar sind
* Gut, weil Windows-Rechner und Linux-Server mit derselben Anleitung eingerichtet werden. Unterschied ist nur der NVIDIA-Treiber, denn ein Linux-Treiber darf in WSL2 nicht installiert werden [2].
* Gut, weil die GPU im Container mit nahezu nativer Leistung nutzbar ist [2]
* Gut, weil Docker Engine unter Apache 2.0 steht [11]. Die Lizenzbedingungen von Docker Desktop gelten damit auch dann nicht, wenn später eine größere Organisation das System betreibt [5].
* Schlecht, weil die Einrichtung mehr Schritte braucht als mit Docker Desktop. Docker Engine und NVIDIA Container Toolkit werden in der Distribution installiert [12, 13]. Die Schritte werden als Skript im Repository abgelegt.
* Schlecht, weil eine zusätzliche Einstellung nötig ist. Ohne `instanceIdleTimeout=-1` beendet WSL die Distribution nach 15 Sekunden ohne Nutzung [4].
* Neutral, weil die WSL2-VM standardmäßig die Hälfte des Arbeitsspeichers (auf dem Entwicklungs-/Testsystem 16 GB) bekommt  [4]. Reicht das in den Tests nicht, wird der Wert in der `.wslconfig` erhöht.

### Bestätigung

* Ein CUDA-Testcontainer (z. B. das Beispiel aus [1]) zeigt die RTX 4080 SUPER im Container an.
* Das Testprotokoll zu ADR 002 hält die Umgebung fest: Versionen von Windows, WSL, Distribution, Docker Engine, NVIDIA Container Toolkit und NVIDIA-Treiber sowie die verwendeten Image-Tags.
* Ein frisch geklontes Repository lässt sich nach dem Einrichtungsskript mit `docker compose up` starten.
* Ein mehrstündiger Lauf bricht nicht ab, wenn alle Terminals geschlossen werden.
* Kein Teil der Pipeline läuft für Tests oder Demonstration außerhalb eines Containers.

## Vor- und Nachteile der Optionen

Legende:

* ✓ erfüllt
* (✓) grundsätzlich erfüllt, mit Einschränkung (siehe Anmerkung)
* X nicht erfüllt
* X! nicht erfüllt bei einem Muss-Kriterium (K.-o.)
* ? erst mit Test oder weiterer Klärung beurteilbar
* n. b. nicht bewertet, weil die Option bereits ausgeschieden ist

| Entscheidungstreiber                                     | Windows nativ | Docker Desktop | Docker Engine in WSL2 | Dual-Boot | Externer Server |
| -------------------------------------------------------- | ------------- | -------------- | --------------------- | --------- | --------------- |
| Muss: auf vorhandener Hardware lauffähig                 | ✓             | ✓              | ✓                     | ✓         | X! (a)          |
| Muss: Zugriff auf die NVIDIA-GPU                         | ✓             | ✓ [1]          | ✓ [2]                 | ✓         | n. b.           |
| Muss: dieselbe Softwareumgebung für Test, Demo, Betrieb  | X! (b) [6]    | ✓              | ✓                     | ✓         | n. b.           |
| Muss: lokale Datenverarbeitung                           | n. b.         | ✓              | ✓                     | ✓         | n. b.           |
| Muss: frei verfügbar und nutzbar                         | n. b.         | (✓) (c) [5]    | ✓ [11]                | ✓ [11]    | n. b.           |
| Muss: einfaches Aufsetzen nach dem Klonen                | n. b.         | ✓              | (✓) (d) [12, 13]      | ✓         | n. b.           |
| Soll: geringer Wartungsaufwand                           | n. b.         | ? (e)          | ? (e, h)              | X (f)     | n. b.           |
| Soll: Umzug auf Linux-Server ohne Änderungen             | n. b.         | ✓              | ✓                     | ✓         | n. b.           |
| Soll: geringer Leistungsverlust                          | n. b.         | (✓) (g) [2, 3] | (✓) (g) [2, 3]        | ✓         | n. b.           |
| Soll: Einrichtung wie auf einem Linux-Server             | n. b.         | X (i)          | ✓ [12, 13]            | ✓         | n. b.           |
| Soll: auf Windows laufen                                 | n. b.         | ✓              | ✓                     | X (j)     | n. b.           |

Anmerkungen:

* (a) Ein externer GPU-Server steht dem Projekt derzeit nicht zur Verfügung und ist auch nicht geplant. Bei einem Cloud-Server würden die Daten außerdem die eigene Infrastruktur verlassen (siehe ADR 002, Anmerkung i).
* (b) Unter Windows laufen andere Builds der Werkzeuge als unter Linux. Für aktuelle Tesseract-Versionen verweist die Dokumentation unter Windows auf Installer der UB Mannheim und weitere Builds [6]. Ergebnisse und Laufzeiten aus Tests sind damit nicht auf einen Linux-Betrieb übertragbar.
* (c) Docker Desktop ist für Bildung, private Nutzung und kleine Unternehmen kostenfrei [5]. Das Projekt fällt als Studienprojekt darunter. Kostenpflichtig wird es, wenn später eine Organisation mit 250 oder mehr Beschäftigten oder mindestens 10 Mio. US-Dollar Jahresumsatz das System betreibt [5].
* (d) Docker Engine und NVIDIA Container Toolkit müssen in der WSL2-Distribution selbst installiert werden [12, 13]. Für die Einrichtung werden zwein von Claud generierte Skripte zur Erzeugung und zur Kontrolle im Repository abgelegt und vor den [ADR 002](002-wahl-des-texterkennungsverfahrens.md)-Test getestet.
* (e) Lässt sich erst im Betrieb beurteilen.
* (f) Neben Windows muss ein zweites Betriebssystem mit eigenem NVIDIA-Treiber für Linux aufgesetzt und gepflegt werden.
* (g) Die GPU-Leistung unter WSL2 wird als nahezu nativ beschrieben [2]. Zugriffe aus der WSL2-VM auf das Windows-Dateisystem wären langsam [3]. Das entfällt, weil Repository und Daten im WSL-Dateisystem liegen.
* (h) WSL beendet die Distribution standardmäßig nach 15 Sekunden ohne Nutzung. Dann stoppen auch die Container. Mit `instanceIdleTimeout=-1` lässt sich das abschalten [4]. Dass das im Dauerbetrieb hält, zeigt ein mehrstündiger Lauf (siehe Bestätigung).
* (i) Docker Desktop bringt Docker Engine, Compose und GPU-Anbindung über einen eigenen Windows-Installer mit und aktualisiert sie selbst. Auf einem Linux-Server werden sie über die Paketverwaltung installiert [12, 13].
* (j) Das Linux-System bootet getrennt von Windows und für eine Switch zwischen den Beiden ist ein Reboot notwendig.

Über ein Muss-Kriterium scheiden damit aus: "Native Installation unter Windows" und "Externer GPU-Server". "Linux nativ (Dual-Boot)" erfüllt alle Muss-Kriterien, aber es braucht einen eigenen Linux-Treiber und für jeden Test und jede Demonstration einen Neustart. "Docker Desktop mit WSL2-Backend" ist am schnellsten eingerichtet, weicht dabei aber von einem Linux-Server ab. "Docker Engine direkt in einer WSL2-Distribution" braucht mehr Schritte und eine Einstellung gegen das automatische Beenden (h). Dafür wird sie genauso eingerichtet wie ein Linux-Server.

### Native Installation unter Windows

Python, Tesseract, Docling und die Laufzeitumgebung des Sprachmodells werden direkt unter Windows installiert.

* Gut, weil keine Virtualisierung dazwischen liegt
* Schlecht, weil jede Komponente einzeln von Hand eingerichtet werden muss
* Schlecht, weil kein direkter Vergleich zu einer möglichen Betriebusumgebung unter Linux möglich ist

### Docker Desktop mit WSL2-Backend unter Windows

Docker Desktop führt Linux-Container in einer WSL2-VM aus. Die GPU wird an die Container durchgereicht [1].

* Gut, weil Docker Engine, Docker Compose und GPU-Unterstützung mit einer Installation bereitstehen
* Gut, weil Docker Desktop die WSL2-Distribution selbst am Laufen hält [7]
* Schlecht, weil Docker Desktop zusätzlich zu WSL2 heruntergeladen und installiert werden muss, wenn der Betrieb auch auf einem Windows-Rechner läuft
* Schlecht, weil eine zusätzliche Schicht zwischen Windows und Container liegt, die bei Fehlern mit untersucht werden muss

### Docker Engine direkt in einer WSL2-Distribution

Docker Engine und NVIDIA Container Toolkit werden in einer WSL2-Distribution (z. B. Ubuntu) installiert. Docker Desktop entfällt.

* Gut, weil die Einrichtung der auf einem Linux-Server entspricht
* Gut, weil die Lizenzbedingungen von Docker Desktop nicht gelten
* Schlecht, weil die Einrichtung mehr Schritte braucht (können aber durch ein Skript automatisiert werden)

### Linux nativ auf demselben Rechner (Dual-Boot)

Auf dem Rechner wird zusätzlich eine Linux-Distribution installiert. Docker läuft dort ohne Virtualisierung.

* Gut, weil die Umgebung dem späteren Betrieb auf einem Linux-Server am nächsten kommt
* Schlecht, weil die Installation eines zweiten Betriebssystems in den bestehenden Rechner eingreift

### Externer GPU-Server (Hochschule oder Cloud)

Die Container laufen auf einem entfernten Server mit GPU.

* Gut, weil der eigene Rechner nicht belegt wird
* Schlecht, weil die Demonstration von Netzwerk und Verfügbarkeit des Servers abhängt

## Weitere Informationen


### Quellen

1. Docker Inc. (o. J.): GPU support in Docker Desktop for Windows. Online-Dokumentation. URL: https://docs.docker.com/desktop/features/gpu/ (Abruf: 28.11.2026)
2. NVIDIA (o. J.): CUDA on WSL User Guide. Online-Dokumentation, Version 12.9.2. URL: https://docs.nvidia.com/cuda/archive/12.9.2/wsl-user-guide/index.html (Abruf: 28.11.2026)
3. Microsoft (o. J.): Working across Windows and Linux file systems. Online-Dokumentation. URL: https://learn.microsoft.com/en-us/windows/wsl/filesystems (Abruf: 28.11.2026)
4. Microsoft (o. J.): Advanced settings configuration in WSL. Online-Dokumentation. URL: https://learn.microsoft.com/en-us/windows/wsl/wsl-config (Abruf: 28.11.2026)
5. Docker Inc. (o. J.): Docker Desktop license agreement. Online-Dokumentation. URL: https://docs.docker.com/subscription/desktop-license/ (Abruf: 28.11.2026)
6. Tesseract OCR (o. J.): Installation. Online-Dokumentation. URL: https://tesseract-ocr.github.io/tessdoc/Installation.html (Abruf: 28.11.2026)
7. Microsoft WSL (2022): vmIdleTimeout has no effect. GitHub-Diskussion #8659. URL: https://github.com/microsoft/WSL/discussions/8659 (Abruf: 28.11.2026)
8. Microsoft WSL (o. J.): WSL2 restarts approximately every minute under native Docker workload; Hyper-V VmSwitch logs Event ID 285 IOCTL_ENUM_NIC_COUNT_EX timeout. GitHub-Issue #40363. URL: https://github.com/microsoft/WSL/issues/40363 (Abruf: 28.11.2026)
9. Microsoft (o. J.): Use systemd to manage Linux services with WSL. Online-Dokumentation. URL: https://learn.microsoft.com/en-us/windows/wsl/systemd (Abruf: 28.11.2026)
10. Microsoft (o. J.): Basic commands for WSL. Online-Dokumentation. URL: https://learn.microsoft.com/en-us/windows/wsl/basic-commands (Abruf: 28.11.2026)
11. Docker Inc. (o. J.): Docker Engine. Online-Dokumentation, Abschnitt "Licensing". URL: https://docs.docker.com/engine/ (Abruf: 28.11.2026)
12. Docker Inc. (o. J.): Install Docker Engine on Ubuntu. Online-Dokumentation. URL: https://docs.docker.com/engine/install/ubuntu/ (Abruf: 28.11.2026)
13. NVIDIA (o. J.): Installing the NVIDIA Container Toolkit. Online-Dokumentation. URL: https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html (Abruf: 28.11.2026)
