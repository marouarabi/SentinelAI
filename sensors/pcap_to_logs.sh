#!/usr/bin/env bash
# Relecture d'une capture autorisée, pas d'injection/écoute réseau.
set -euo pipefail
if [[ $# != 2 ]]; then echo "Usage: $0 capture.pcap output_dir"; exit 2; fi
command -v zeek >/dev/null; command -v suricata >/dev/null
pcap="$(realpath "$1")"; mkdir -p "$2"; out="$(realpath "$2")"
mkdir -p "$out/zeek" "$out/suricata"
(cd "$out/zeek" && zeek -r "$pcap" LogAscii::use_json=T)
suricata -r "$pcap" -l "$out/suricata"
echo "Zeek conn.log/notice.log (si présent), Suricata eve.json : $out"
