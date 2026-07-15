#!/usr/bin/env bash
set -e

# Config
SCRIPT_NAME="TempHumMon"
PROJECT_NAME="$(basename "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)")"
echo $PROJECT_NAME
PYTHON_FILE="TempHumMon.py"
INSTALL_PATH="/usr/local/bin/$SCRIPT_NAME"

# Install OS dependencies (Almalinux)
sudo dnf install -y gcc python3 python3-devel openssl-devel libffi-devel python3-pip

# Create virtual environment and install Python dependencies
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r setup/requirements.txt

# Install tmux
sudo dnf install -y tmux

# Run the Node.js setup script
bash setup/setup_node.sh $PROJECT_NAME

# Make the Python script executable
chmod +x "$PYTHON_FILE"

# Create global launcher script
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

sudo tee "$INSTALL_PATH" > /dev/null <<EOF
#!/usr/bin/env bash
"$SCRIPT_DIR/.venv/bin/python3" "$SCRIPT_DIR/$PYTHON_FILE" "\$@"
EOF

# Make the launcher script executable
sudo chmod +x "$INSTALL_PATH"

echo "Installation complete. You can run the script using '$SCRIPT_NAME'."
