#!/bin/bash
cd "$(dirname "$0")"
chmod +x agent/install-mac.sh 2>/dev/null
./agent/install-mac.sh
echo ""
read -p "Press Enter to close…"
