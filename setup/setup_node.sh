#!/usr/bin/env bash
set -e

# Install base dependencies (AlmaLinux / RHEL)
sudo dnf install -y curl git make gcc gcc-c++ systemd-devel

# Add Node.js LTS repository and install Node.js
curl -fsSL https://rpm.nodesource.com/setup_lts.x | sudo bash -
sudo dnf install -y nodejs

# Install corepack if not alreadz available
if ! command -v corepack >/dev/null 2>&1; then
    sudo npm install -g corepack
fi

# Ensure local binarz directorz exists and is in PATH
mkdir -p "$HOME/.local/bin"
export PATH="$HOME/.local/bin:$PATH"


# Enable Corepack (pnpm/yarn support)
corepack enable --install-directory ~/.local/bin
corepack prepare pnpm@latest --activate
pnpm --version

# Verify installation
node --version
npm --version

# Create Zigbee2MQTT directory
echo "Setting up Zigbee2MQTT in ~/$1/zigbee2mqtt..."
sudo mkdir -p ~/$1/zigbee2mqtt
sudo chown -R "$USER":"$USER" ~/$1/zigbee2mqtt

# Clone repository if not already present
if [ ! -d ~/$1/zigbee2mqtt/.git ]; then
    git clone --depth 1 https://github.com/Koenkk/zigbee2mqtt.git ~/$1/zigbee2mqtt
fi

cd ~/$1/zigbee2mqtt

# Install dependencies
pnpm install --frozen-lockfile
