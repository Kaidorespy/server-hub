# Server Hub

![Status](https://img.shields.io/badge/status-25%25-red)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Mac%20%7C%20Linux-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Central dashboard for local services. Access from anywhere on your Tailscale network.

## What It Does

A Flask web app that shows all your local services in one place:
- **Status indicators** - Green dot if port is open, red if not
- **Quick links** - Click to open any service using your Tailscale Magic DNS
- **Launch buttons** - Start services remotely if they're configured
- **Add/edit services** - Configure via the web UI

## Screenshot

Dark theme, card-based layout. Each service shows:
- Icon (emoji)
- Name
- Description
- Status dot (online/offline)
- Open button (links to `http://your-machine:port`)
- Launch button (if configured with a command)

## Installation

```bash
pip install flask
python hub.py
```

Runs on `http://localhost:5069`

## Usage

1. Run the hub
2. Enter your Tailscale Magic DNS name in the header (e.g., `my-pc`)
3. Add your services via "+ Add Server"
4. Access from any device on your Tailscale network

### Adding a Service

- **Name**: Display name
- **Port**: Local port number
- **Description**: What it does
- **Icon**: Pick an emoji
- **Protocol**: HTTP or HTTPS
- **Launch Command** (optional): Command to start the service
- **Working Directory** (optional): Where to run the command

## Status

**~25% Complete - Just Made This**

Basic functionality works. Lots of potential features missing.

### What Works
- Service listing with status
- Magic DNS link generation
- Add/edit/delete services
- Launch configured services
- Auto-refresh every 10 seconds

### What's Missing
- No authentication (anyone on your Tailscale can see/modify)
- No service health checks beyond port open
- No service logs/output
- No restart/stop buttons
- No grouping/categories
- Should probably be a system tray app

## Requirements

- Python 3.8+
- `flask`
- Tailscale (for remote access)

## License

MIT
