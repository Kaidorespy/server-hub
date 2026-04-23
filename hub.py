"""
Server Hub - Central dashboard for all your local services.
Access from anywhere on your Tailscale network.
"""

import json
import socket
import subprocess
import sys
from pathlib import Path
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)
CONFIG_FILE = Path(__file__).parent / "servers.json"
running_processes = {}  # Track launched processes

def load_servers():
    """Load server config."""
    if CONFIG_FILE.exists():
        return json.loads(CONFIG_FILE.read_text())
    return {"servers": []}

def save_servers(data):
    """Save server config."""
    CONFIG_FILE.write_text(json.dumps(data, indent=2))

def check_port(port, timeout=0.3):
    """Check if a port is open locally."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        result = sock.connect_ex(('127.0.0.1', port))
        sock.close()
        return result == 0
    except:
        return False

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Server Hub</title>
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        :root {
            --bg: #0f0f1a;
            --surface: #1a1a2e;
            --card: #242442;
            --primary: #6366f1;
            --success: #22c55e;
            --error: #ef4444;
            --text: #e4e4e7;
            --text-dim: #9ca3af;
        }

        body {
            background: var(--bg);
            color: var(--text);
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 900px;
            margin: 0 auto;
        }

        header {
            text-align: center;
            margin-bottom: 30px;
            padding: 30px;
            background: var(--surface);
            border-radius: 16px;
            border: 1px solid #333;
        }

        h1 {
            font-size: 2rem;
            margin-bottom: 10px;
        }

        .subtitle {
            color: var(--text-dim);
            margin-bottom: 20px;
        }

        .dns-config {
            display: flex;
            gap: 10px;
            justify-content: center;
            align-items: center;
            flex-wrap: wrap;
        }

        .dns-config label {
            color: var(--text-dim);
        }

        .dns-config input {
            padding: 10px 15px;
            border-radius: 8px;
            border: 1px solid #444;
            background: var(--bg);
            color: var(--text);
            font-size: 16px;
            width: 200px;
        }

        .dns-config button {
            padding: 10px 20px;
            border-radius: 8px;
            border: none;
            background: var(--primary);
            color: white;
            font-size: 14px;
            cursor: pointer;
        }

        .dns-config button:hover {
            filter: brightness(1.1);
        }

        .servers {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
            gap: 16px;
            margin-bottom: 30px;
        }

        .server-card {
            background: var(--card);
            border-radius: 12px;
            padding: 20px;
            border: 1px solid #333;
            transition: transform 0.2s, box-shadow 0.2s;
            position: relative;
        }

        .server-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 30px rgba(99, 102, 241, 0.15);
        }

        .server-card.offline {
            opacity: 0.6;
        }

        .server-header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 12px;
        }

        .server-icon {
            font-size: 28px;
        }

        .server-name {
            font-size: 18px;
            font-weight: 600;
            flex: 1;
        }

        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            background: var(--error);
        }

        .status-dot.online {
            background: var(--success);
            box-shadow: 0 0 10px var(--success);
        }

        .server-desc {
            color: var(--text-dim);
            font-size: 14px;
            margin-bottom: 15px;
            min-height: 40px;
        }

        .server-link {
            display: block;
            padding: 10px;
            background: var(--primary);
            color: white;
            text-decoration: none;
            border-radius: 8px;
            text-align: center;
            font-weight: 500;
        }

        .server-link:hover {
            filter: brightness(1.1);
        }

        .server-link.disabled {
            background: #444;
            pointer-events: none;
        }

        .server-buttons {
            display: flex;
            gap: 8px;
        }

        .server-link {
            flex: 1;
        }

        .launch-btn {
            padding: 10px 14px;
            background: var(--success);
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
        }

        .launch-btn:hover {
            filter: brightness(1.1);
        }

        .launch-btn:disabled {
            background: #444;
            cursor: not-allowed;
        }

        .launch-btn.launching {
            background: var(--primary);
            animation: pulse 1s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.6; }
        }

        .server-port {
            color: var(--text-dim);
            font-size: 12px;
            margin-top: 10px;
            text-align: center;
        }

        .add-server {
            background: var(--surface);
            border: 2px dashed #444;
            border-radius: 12px;
            padding: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            color: var(--text-dim);
            font-size: 16px;
            min-height: 180px;
        }

        .add-server:hover {
            border-color: var(--primary);
            color: var(--primary);
        }

        /* Modal */
        .modal {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0,0,0,0.8);
            display: none;
            align-items: center;
            justify-content: center;
            z-index: 1000;
        }

        .modal.show {
            display: flex;
        }

        .modal-content {
            background: var(--surface);
            border-radius: 16px;
            padding: 30px;
            width: 90%;
            max-width: 400px;
        }

        .modal h2 {
            margin-bottom: 20px;
        }

        .form-group {
            margin-bottom: 15px;
        }

        .form-group label {
            display: block;
            margin-bottom: 5px;
            color: var(--text-dim);
            font-size: 14px;
        }

        .form-group input {
            width: 100%;
            padding: 10px;
            border-radius: 8px;
            border: 1px solid #444;
            background: var(--bg);
            color: var(--text);
            font-size: 16px;
        }

        .modal-buttons {
            display: flex;
            gap: 10px;
            margin-top: 20px;
        }

        .modal-buttons button {
            flex: 1;
            padding: 12px;
            border-radius: 8px;
            border: none;
            font-size: 16px;
            cursor: pointer;
        }

        .btn-cancel {
            background: #444;
            color: var(--text);
        }

        .btn-save {
            background: var(--primary);
            color: white;
        }

        .btn-delete {
            background: var(--error);
            color: white;
            margin-top: 10px;
            width: 100%;
        }

        .edit-btn {
            position: absolute;
            top: 10px;
            right: 10px;
            background: none;
            border: none;
            color: var(--text-dim);
            cursor: pointer;
            font-size: 16px;
            padding: 5px;
        }

        .edit-btn:hover {
            color: var(--text);
        }

        .emoji-picker {
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
        }

        .emoji-option {
            width: 36px;
            height: 36px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            background: var(--bg);
            border: 2px solid transparent;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.15s;
        }

        .emoji-option:hover {
            background: var(--card);
            transform: scale(1.1);
        }

        .emoji-option.selected {
            border-color: var(--primary);
            background: rgba(99, 102, 241, 0.2);
        }

        .protocol-toggle {
            display: flex;
            gap: 8px;
        }

        .proto-btn {
            flex: 1;
            padding: 10px;
            border: 2px solid #444;
            background: var(--bg);
            color: var(--text-dim);
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
        }

        .proto-btn.selected {
            border-color: var(--primary);
            background: rgba(99, 102, 241, 0.2);
            color: var(--text);
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Server Hub</h1>
            <p class="subtitle">Your local services, accessible anywhere</p>
            <div class="dns-config">
                <label>Magic DNS:</label>
                <input type="text" id="dnsInput" placeholder="your-pc-name">
                <button onclick="saveDns()">Save</button>
            </div>
        </header>

        <div class="servers" id="serverGrid"></div>
    </div>

    <!-- Add/Edit Modal -->
    <div class="modal" id="modal">
        <div class="modal-content">
            <h2 id="modalTitle">Add Server</h2>
            <div class="form-group">
                <label>Name</label>
                <input type="text" id="serverName" placeholder="My Server">
            </div>
            <div class="form-group">
                <label>Port</label>
                <input type="number" id="serverPort" placeholder="5000">
            </div>
            <div class="form-group">
                <label>Description</label>
                <input type="text" id="serverDesc" placeholder="What does this server do?">
            </div>
            <div class="form-group">
                <label>Icon</label>
                <div class="emoji-picker" id="emojiPicker"></div>
                <input type="hidden" id="serverIcon" value="🌐">
            </div>
            <div class="form-group">
                <label>Protocol</label>
                <div class="protocol-toggle">
                    <button type="button" class="proto-btn" data-proto="http" onclick="selectProtocol('http')">HTTP</button>
                    <button type="button" class="proto-btn" data-proto="https" onclick="selectProtocol('https')">HTTPS</button>
                </div>
                <input type="hidden" id="serverProtocol" value="http">
            </div>
            <div class="form-group">
                <label>Launch Command (optional)</label>
                <input type="text" id="serverCommand" placeholder="python app.py">
            </div>
            <div class="form-group">
                <label>Working Directory (optional)</label>
                <input type="text" id="serverCwd" placeholder="C:\\path\\to\\project">
            </div>
            <div class="modal-buttons">
                <button class="btn-cancel" onclick="closeModal()">Cancel</button>
                <button class="btn-save" onclick="saveServer()">Save</button>
            </div>
            <button class="btn-delete" id="deleteBtn" onclick="deleteServer()" style="display:none">Delete Server</button>
        </div>
    </div>

    <script>
        let servers = [];
        let editingIndex = -1;
        let magicDns = localStorage.getItem('magicDns') || '';
        let selectedEmoji = '🌐';
        let selectedProtocol = 'http';

        const emojis = [
            '🌐', '🤖', '💬', '🎮', '🎵', '📊', '📁', '🔧',
            '⚡', '🚀', '💡', '🎯', '📝', '🔥', '✨', '💎',
            '🎨', '📷', '🎬', '📡', '🔒', '🌙', '☀️', '🌈',
            '🐍', '☕', '💻', '🖥️', '📱', '🎲', '🃏', '👾'
        ];

        // Init
        document.getElementById('dnsInput').value = magicDns;
        renderEmojiPicker();
        loadServers();

        function renderEmojiPicker() {
            const picker = document.getElementById('emojiPicker');
            picker.innerHTML = emojis.map(e => `
                <div class="emoji-option ${e === selectedEmoji ? 'selected' : ''}"
                     onclick="selectEmoji('${e}')">${e}</div>
            `).join('');
        }

        function selectEmoji(emoji) {
            selectedEmoji = emoji;
            document.getElementById('serverIcon').value = emoji;
            renderEmojiPicker();
        }

        function selectProtocol(proto) {
            selectedProtocol = proto;
            document.getElementById('serverProtocol').value = proto;
            document.querySelectorAll('.proto-btn').forEach(btn => {
                btn.classList.toggle('selected', btn.dataset.proto === proto);
            });
        }

        async function loadServers() {
            const res = await fetch('/api/servers');
            const data = await res.json();
            servers = data.servers;
            renderServers();
        }

        function renderServers() {
            const grid = document.getElementById('serverGrid');
            // Auto-detect: use whatever hostname you used to reach the hub
            const dns = magicDns || window.location.hostname;

            grid.innerHTML = servers.map((s, i) => `
                <div class="server-card ${s.online ? '' : 'offline'}">
                    <button class="edit-btn" onclick="editServer(${i})">✏️</button>
                    <div class="server-header">
                        <span class="server-icon">${s.icon || '🌐'}</span>
                        <span class="server-name">${s.name}</span>
                        <span class="status-dot ${s.online ? 'online' : ''}"></span>
                    </div>
                    <p class="server-desc">${s.description || 'No description'}</p>
                    <div class="server-buttons">
                        <a href="${s.protocol || 'http'}://${dns}:${s.port}" target="_blank"
                           class="server-link ${s.online ? '' : 'disabled'}">
                            ${s.online ? 'Open' : 'Offline'}
                        </a>
                        ${s.command && !s.online ? `
                            <button class="launch-btn" onclick="launchServer(${s.port}, this)">
                                🚀
                            </button>
                        ` : ''}
                    </div>
                    <p class="server-port">:${s.port}</p>
                </div>
            `).join('') + `
                <div class="add-server" onclick="openAddModal()">
                    + Add Server
                </div>
            `;
        }

        async function launchServer(port, btn) {
            btn.disabled = true;
            btn.classList.add('launching');
            btn.textContent = '...';

            try {
                const res = await fetch('/api/launch/' + port, { method: 'POST' });
                const data = await res.json();

                if (data.error) {
                    alert('Launch failed: ' + data.error);
                    btn.disabled = false;
                    btn.classList.remove('launching');
                    btn.textContent = '🚀';
                } else {
                    // Wait a bit for server to start, then refresh
                    btn.textContent = '✓';
                    setTimeout(loadServers, 2000);
                }
            } catch (e) {
                alert('Launch failed: ' + e);
                btn.disabled = false;
                btn.classList.remove('launching');
                btn.textContent = '🚀';
            }
        }

        function saveDns() {
            magicDns = document.getElementById('dnsInput').value.trim();
            localStorage.setItem('magicDns', magicDns);
            renderServers();
        }

        function openAddModal() {
            editingIndex = -1;
            document.getElementById('modalTitle').textContent = 'Add Server';
            document.getElementById('serverName').value = '';
            document.getElementById('serverPort').value = '';
            document.getElementById('serverDesc').value = '';
            document.getElementById('serverCommand').value = '';
            document.getElementById('serverCwd').value = '';
            selectEmoji('🌐');
            selectProtocol('http');
            document.getElementById('deleteBtn').style.display = 'none';
            document.getElementById('modal').classList.add('show');
        }

        function editServer(index) {
            editingIndex = index;
            const s = servers[index];
            document.getElementById('modalTitle').textContent = 'Edit Server';
            document.getElementById('serverName').value = s.name;
            document.getElementById('serverPort').value = s.port;
            document.getElementById('serverDesc').value = s.description || '';
            document.getElementById('serverCommand').value = s.command || '';
            document.getElementById('serverCwd').value = s.cwd || '';
            selectEmoji(s.icon || '🌐');
            selectProtocol(s.protocol || 'http');
            document.getElementById('deleteBtn').style.display = 'block';
            document.getElementById('modal').classList.add('show');
        }

        function closeModal() {
            document.getElementById('modal').classList.remove('show');
        }

        async function saveServer() {
            const server = {
                name: document.getElementById('serverName').value.trim(),
                port: parseInt(document.getElementById('serverPort').value),
                description: document.getElementById('serverDesc').value.trim(),
                icon: selectedEmoji,
                protocol: selectedProtocol,
                command: document.getElementById('serverCommand').value.trim(),
                cwd: document.getElementById('serverCwd').value.trim()
            };

            if (!server.name || !server.port) {
                alert('Name and port are required');
                return;
            }

            if (editingIndex >= 0) {
                servers[editingIndex] = server;
            } else {
                servers.push(server);
            }

            await fetch('/api/servers', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ servers })
            });

            closeModal();
            loadServers();
        }

        async function deleteServer() {
            if (editingIndex < 0) return;
            if (!confirm('Delete this server?')) return;

            servers.splice(editingIndex, 1);

            await fetch('/api/servers', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ servers })
            });

            closeModal();
            loadServers();
        }

        // Auto-refresh status every 10 seconds
        setInterval(loadServers, 10000);
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/servers')
def get_servers():
    data = load_servers()
    # Check which servers are online
    for server in data['servers']:
        server['online'] = check_port(server['port'])
    return jsonify(data)

@app.route('/api/servers', methods=['POST'])
def update_servers():
    data = request.get_json()
    save_servers(data)
    return jsonify({'success': True})

@app.route('/api/launch/<int:port>', methods=['POST'])
def launch_server(port):
    """Launch a server by its port."""
    data = load_servers()
    server = None
    for s in data['servers']:
        if s['port'] == port:
            server = s
            break

    if not server:
        return jsonify({'error': 'Server not found'}), 404

    if not server.get('command'):
        return jsonify({'error': 'No launch command configured'}), 400

    # Check if already running
    if check_port(port):
        return jsonify({'error': 'Server already running'}), 400

    try:
        cwd = server.get('cwd', str(Path.home()))
        command = server['command']

        # Launch detached process (Windows-compatible)
        if sys.platform == 'win32':
            # Use CREATE_NEW_PROCESS_GROUP and DETACHED_PROCESS
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            DETACHED_PROCESS = 0x00000008
            process = subprocess.Popen(
                command,
                shell=True,
                cwd=cwd,
                creationflags=CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            process = subprocess.Popen(
                command,
                shell=True,
                cwd=cwd,
                start_new_session=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        running_processes[port] = process.pid
        return jsonify({'success': True, 'pid': process.pid})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("Server Hub running at http://localhost:5069")
    print("Add your Tailscale magic DNS name in the UI to generate links")
    app.run(host='0.0.0.0', port=5069, debug=False)
