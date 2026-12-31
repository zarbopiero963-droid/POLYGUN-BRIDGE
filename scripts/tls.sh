# Sourced by the installer and updater. HTTPS verification remains mandatory.
case "${PIP_TRUSTED_HOST:-}" in "") ;; *) echo "Remove PIP_TRUSTED_HOST before installing" >&2; exit 1;; esac
export PIP_CERT="${BRIDGE_CA_BUNDLE:-/etc/ssl/certs/ca-certificates.crt}"
[ -s "$PIP_CERT" ] || { echo "Install ca-certificates or provide BRIDGE_CA_BUNDLE" >&2; exit 1; }
export PIP_CONFIG_FILE=/dev/null
