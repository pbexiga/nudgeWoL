#!/usr/bin/env python3
"""
Simple web interface for Wake-on-LAN script
"""

from flask import Flask, render_template_string, request, jsonify
from flask_cors import CORS
import nudgewol

app = Flask(__name__)
CORS(app)

# Simple HTML template
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>nudgeWoL</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { 
            font-family: Arial, sans-serif; 
            max-width: 800px; 
            margin: 40px auto; 
            padding: 20px; 
            background: #1a1a1a;
            color: #e0e0e0;
        }
        .container { 
            background: #2d2d2d; 
            padding: 30px; 
            border-radius: 10px; 
            border: 1px solid #404040;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        }
        h1 { color: #ffffff; text-align: center; }
        .section { 
            margin: 30px 0; 
            padding: 20px; 
            background: #3a3a3a; 
            border-radius: 8px; 
            border: 1px solid #4a4a4a;
        }
        h3 { color: #ffffff; margin-top: 0; }
        select, input, button { 
            padding: 10px; 
            margin: 5px; 
            font-size: 16px; 
            background: #4a4a4a;
            color: #e0e0e0;
            border: 1px solid #5a5a5a;
            border-radius: 5px;
        }
        select:focus, input:focus {
            outline: none;
            border-color: #007bff;
            box-shadow: 0 0 0 2px rgba(0, 123, 255, 0.25);
        }
        button { 
            background: #007bff; 
            color: white; 
            border: none; 
            border-radius: 5px; 
            cursor: pointer;
            transition: background-color 0.2s;
        }
        button:hover { background: #0056b3; }
        .wake-all { background: #28a745; }
        .wake-all:hover { background: #1e7e34; }
        .result { 
            margin-top: 15px; 
            padding: 15px; 
            border-radius: 5px; 
        }
        .success { 
            background: rgba(40, 167, 69, 0.2); 
            color: #4dff4d; 
            border: 1px solid #28a745; 
        }
        .error { 
            background: rgba(220, 53, 69, 0.2); 
            color: #ff6b6b; 
            border: 1px solid #dc3545; 
        }
        .checking { 
            background: rgba(255, 193, 7, 0.2); 
            color: #ffd93d; 
            border: 1px solid #ffc107; 
        }
        .device-list { margin: 20px 0; }
        .device-item { 
            padding: 15px; 
            margin: 8px 0; 
            background: #4a4a4a; 
            border-radius: 8px; 
            border: 1px solid #5a5a5a;
            transition: background-color 0.2s;
        }
        .device-item:hover {
            background: #525252;
        }
        input[type="text"] { width: 200px; }
        
        /* Loading spinner animation */
        .spinner {
            display: inline-block;
            width: 16px;
            height: 16px;
            border: 2px solid #5a5a5a;
            border-top: 2px solid #ffd93d;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-right: 8px;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        /* Scrollbar styling for dark theme */
        ::-webkit-scrollbar {
            width: 8px;
        }
        ::-webkit-scrollbar-track {
            background: #2d2d2d;
        }
        ::-webkit-scrollbar-thumb {
            background: #5a5a5a;
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: #6a6a6a;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>⚡ nudgeWoL</h1>
        <p style="text-align: center; color: #666; margin-bottom: 30px;">Give your sleeping machines a gentle nudge</p>
        
        <div class="section">
            <h3>Configured Devices</h3>
            <div id="deviceList">Loading...</div>
            <button class="wake-all" onclick="wakeAll()">Wake All Devices</button>
            <div id="wakeAllResult"></div>
        </div>
        
        <div class="section">
            <h3>Wake Device</h3>
            <select id="deviceSelect">
                <option value="">Select a device...</option>
            </select>
            <button onclick="wakeSelected()">Wake Device</button>
            <button onclick="checkStatus()">Check Status</button>
            <div id="deviceResult"></div>
        </div>
        
        <div class="section">
            <h3>Wake by MAC Address</h3>
            <input type="text" id="macInput" placeholder="AA:BB:CC:DD:EE:FF">
            <button onclick="wakeByMac()">Wake Device</button>
            <div id="macResult"></div>
        </div>
    </div>

    <script>
        let devices = [];

        async function loadDevices() {
            try {
                const response = await fetch('/api/devices');
                const data = await response.json();
                devices = data.devices;
                
                // Populate device list
                const deviceList = document.getElementById('deviceList');
                deviceList.innerHTML = devices.map(device => 
                    `<div class="device-item">
                        <strong>${device.name || 'Unknown'}</strong> - ${device.description || 'No description'}<br>
                        MAC: ${device.mac || 'Unknown'} | IP: ${device.ip || 'Unknown'}
                        ${device.broadcast_address ? ` | Broadcast: ${device.broadcast_address}` : ''}
                    </div>`
                ).join('');
                
                // Populate select dropdown
                const select = document.getElementById('deviceSelect');
                select.innerHTML = '<option value="">Select a device...</option>' +
                    devices.map(device => 
                        `<option value="${device.name || ''}">${device.name || 'Unknown Device'}</option>`
                    ).join('');
                    
            } catch (error) {
                document.getElementById('deviceList').innerHTML = 
                    '<div class="error">Failed to load devices</div>';
            }
        }

        async function wakeSelected() {
            const deviceName = document.getElementById('deviceSelect').value;
            if (!deviceName) {
                showResult('deviceResult', 'Please select a device', false);
                return;
            }
            
            try {
                const response = await fetch('/api/wake', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({name: deviceName})
                });
                const result = await response.json();
                showResult('deviceResult', result.message || 'Wake packet sent', result.success);
            } catch (error) {
                showResult('deviceResult', 'Error: ' + error.message, false);
            }
        }

        async function checkStatus() {
            const deviceName = document.getElementById('deviceSelect').value;
            if (!deviceName) {
                showResult('deviceResult', 'Please select a device', false);
                return;
            }
            
            // Show checking status with spinner
            showResult('deviceResult', '<span class="spinner"></span>Checking device status...', 'checking');
            
            try {
                const response = await fetch('/api/status', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({name: deviceName})
                });
                const result = await response.json();
                const status = result.online ? 'ONLINE' : 'OFFLINE';
                showResult('deviceResult', `${result.device} (${result.ip}): ${status}`, result.online);
            } catch (error) {
                showResult('deviceResult', 'Error: ' + error.message, false);
            }
        }

        async function wakeByMac() {
            const mac = document.getElementById('macInput').value;
            if (!mac) {
                showResult('macResult', 'Please enter a MAC address', false);
                return;
            }
            
            try {
                const response = await fetch('/api/wake-mac', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({mac: mac})
                });
                const result = await response.json();
                showResult('macResult', result.message || 'Wake packet sent', result.success);
            } catch (error) {
                showResult('macResult', 'Error: ' + error.message, false);
            }
        }

        async function wakeAll() {
            try {
                const response = await fetch('/api/wake-all', {method: 'POST'});
                const result = await response.json();
                
                const messages = result.results.map(r => 
                    `${r.success ? '✓' : '✗'} ${r.device}`
                ).join('<br>');
                
                showResult('wakeAllResult', messages, result.success);
            } catch (error) {
                showResult('wakeAllResult', 'Error: ' + error.message, false);
            }
        }

        function showResult(elementId, message, success) {
            const element = document.getElementById(elementId);
            let className = 'error';
            if (success === true) className = 'success';
            if (success === 'checking') className = 'checking';
            element.innerHTML = `<div class="${className}">${message}</div>`;
        }

        // Load devices on page load
        loadDevices();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/devices')
def get_devices():
    devices, broadcast_addr = nudgewol.load_devices()
    return jsonify({
        "success": True, 
        "devices": devices, 
        "broadcast_address": broadcast_addr
    })

@app.route('/api/wake', methods=['POST'])
def wake_device():
    data = request.get_json()
    device_name = data.get('name')
    result = nudgewol.wake_device_by_name(device_name, json_output=True)
    return jsonify(result)

@app.route('/api/wake-mac', methods=['POST'])
def wake_by_mac():
    data = request.get_json()
    mac = data.get('mac')
    result = nudgewol.wake_device_by_mac(mac, json_output=True)
    return jsonify(result)

@app.route('/api/wake-all', methods=['POST'])
def wake_all():
    result = nudgewol.wake_all_devices(json_output=True)
    return jsonify(result)

@app.route('/api/status', methods=['POST'])
def check_status():
    data = request.get_json()
    device_name = data.get('name')
    result = nudgewol.check_device_status(device_name, json_output=True)
    return jsonify(result)

if __name__ == '__main__':
    print("Starting nudgeWoL web interface on http://0.0.0.0:3000")
    app.run(host='0.0.0.0', port=3000, debug=True)