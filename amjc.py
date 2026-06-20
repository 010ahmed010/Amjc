import os
import re
from flask import Flask, request, Response, render_template_string

app = Flask(__name__)

VIDEO_EXTENSIONS = (".mp4", ".webm", ".ogg")

def get_media_structure():
    """
    Scans the current directory for subdirectories (categories) and files.
    Returns a dictionary mapping category names to lists of video files.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    structure = {}
    
    # 1. Scan root directory videos for a default category
    root_videos = [f for f in os.listdir(current_dir) if os.path.isfile(os.path.join(current_dir, f)) and f.lower().endswith(VIDEO_EXTENSIONS)]
    if root_videos:
        root_videos.sort()
        structure["Main Room"] = root_videos

    # 2. Scan subdirectories for categorized media
    for item in os.listdir(current_dir):
        item_path = os.path.join(current_dir, item)
        if os.path.isdir(item_path) and not item.startswith('.'):
            dir_videos = [f for f in os.listdir(item_path) if os.path.isfile(os.path.join(item_path, f)) and f.lower().endswith(VIDEO_EXTENSIONS)]
            if dir_videos:
                dir_videos.sort()
                structure[item] = dir_videos
                
    return structure

# HTML/JS Template with clean custom TV playback buttons
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>amjC</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🎬</text></svg>">
    
    <style>
        body {
            font-family: system-ui, sans-serif;
            background-color: #0d1117;
            color: #f0f6fc;
            margin: 0; padding: 15px;
            display: flex; flex-direction: column; align-items: center;
        }
        .container {
            max-width: 900px; width: 100%;
            display: flex; flex-direction: column; gap: 15px;
        }
        h1 {
            color: #00f2fe; font-size: 2rem; margin: 10px 0;
            text-transform: uppercase; letter-spacing: 1px;
        }
        .video-player-container {
            background-color: #161b22; 
            padding: 12px; border-radius: 12px;
            border: 1px solid #30363d;
            box-shadow: 0 8px 24px rgba(0,242,254,0.1); 
            position: relative;
        }
        video { 
            width: 100%; border-radius: 8px; background: #000; 
            display: block; outline: none;
        }
        .video-title { margin: 12px 0 4px 0; font-weight: bold; color: #00f2fe; }

        /* PERMANENT ANDROID/TCL SYSTEM HIJACK OVERLAY INTERCEPTION */
        body.is-smart-tv video::-webkit-media-controls { display: none !important; }
        body.is-smart-tv video::-webkit-media-controls-enclosure { display: none !important; }
        
        /* Custom TV Controller Bar */
        .tv-fallback-controls {
            display: none;
            position: absolute;
            bottom: 20px; left: 20px; right: 20px;
            background: rgba(22, 27, 34, 0.95);
            padding: 12px; border-radius: 8px;
            align-items: center; gap: 15px;
            border: 1px solid #30363d; z-index: 2147483647;
        }
        body.is-smart-tv .tv-fallback-controls {
            display: flex; 
        }
        
        .control-btn {
            background: #21262d; color: #00f2fe; border: 1px solid #30363d;
            padding: 8px 16px; border-radius: 6px; cursor: pointer; 
            font-weight: bold; font-size: 1.1rem; transition: all 0.2s;
        }
        .control-btn:hover { 
            background: #30363d; border-color: #00f2fe;
        }
        
        .progress-container {
            flex-grow: 1; background: #30363d; height: 8px; border-radius: 4px; position: relative; cursor: pointer;
        }
        .progress-bar {
            background: linear-gradient(90deg, #00f2fe, #4facfe); height: 100%; width: 0%; border-radius: 4px;
        }

        /* Category Deck Layout */
        .category-selector {
            display: flex; gap: 10px; margin-bottom: 5px; overflow-x: auto; padding-bottom: 5px;
        }
        .cat-btn {
            background-color: #21262d; color: #8b949e; border: 1px solid #30363d;
            padding: 10px 20px; border-radius: 8px; cursor: pointer; font-weight: bold; transition: 0.2s;
        }
        .cat-btn.active {
            background-color: #30363d; color: #00f2fe; border-color: #00f2fe;
        }

        /* Playlist Views */
        .playlist-container {
            background-color: #161b22; padding: 15px; border-radius: 12px; border: 1px solid #30363d;
        }
        .playlist { list-style: none; padding: 0; margin: 0; display: none; }
        .playlist.active { display: block; }
        .playlist li {
            padding: 14px; margin-bottom: 8px; background-color: #21262d;
            border-radius: 6px; cursor: pointer; transition: 0.2s ease;
            white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
        }
        .playlist li.active { 
            background: linear-gradient(135deg, #00f2fe 0%, #4facfe 100%); 
            color: #050505; font-weight: bold; 
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎬 amjC</h1>
        
        <div class="video-player-container" id="playerWrapper">
            <video id="videoPlayer" autoplay preload="auto" onclick="togglePlay()"></video>
            <div id="currentTitle" class="video-title">Select a video</div>
            
            <div class="tv-fallback-controls" id="tvControls">
                <button class="control-btn" onclick="skipVideo(-10)">⏮</button>
                <button class="control-btn" id="tvPlayBtn" onclick="togglePlay()">⏸</button>
                
                <div class="progress-container" onclick="seekVideo(event)">
                    <div class="progress-bar" id="progressBar"></div>
                </div>
                
                <button class="control-btn" onclick="skipVideo(10)">⏭</button>
            </div>
        </div>

        <div class="category-selector">
            {% for category in structure.keys() %}
            <button class="cat-btn {% if loop.first %}active{% endif %}" onclick="switchCategory('{{ category }}', this)">
                📁 {{ category }}
            </button>
            {% endfor %}
        </div>

        <div class="playlist-container">
            {% for category, videos in structure.items() %}
            <ul class="playlist {% if loop.first %}active{% endif %}" id="cat-list-{{ category }}">
                {% for video in videos %}
                <li onclick="playVideo('{{ category }}', '{{ video }}', this)">{{ video }}</li>
                {% endfor %}
            </ul>
            {% endfor %}
        </div>
    </div>

    <script>
        const player = document.getElementById('videoPlayer');
        const currentTitle = document.getElementById('currentTitle');
        const progressBar = document.getElementById('progressBar');
        const tvPlayBtn = document.getElementById('tvPlayBtn');
        let currentPlayingCategory = "";

        function checkDeviceEnvironment() {
            const ua = navigator.userAgent.toLowerCase();
            const isTV = ua.includes('smarttv') || ua.includes('googletv') || ua.includes('appletv') || ua.includes('hbbtv') || ua.includes('pov_tv') || ua.includes('tcl') || ua.includes('android');
            
            if (isTV) {
                document.body.classList.add('is-smart-tv');
                player.removeAttribute('controls');
            } else {
                player.setAttribute('controls', 'true');
            }
        }

        function switchCategory(categoryName, element) {
            document.querySelectorAll('.cat-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelectorAll('.playlist').forEach(list => list.classList.remove('active'));
            
            element.classList.add('active');
            document.getElementById(`cat-list-${categoryName}`).classList.add('active');
        }

        function playVideo(category, filename, element) {
            currentPlayingCategory = category;
            
            const streamPath = category === "Main Room" ? encodeURIComponent(filename) : `${encodeURIComponent(category)}/${encodeURIComponent(filename)}`;
            player.src = `/stream/${streamPath}`;
            currentTitle.textContent = filename;
            player.load();
            player.play();
            if(tvPlayBtn) tvPlayBtn.textContent = "⏸";

            document.querySelectorAll('.playlist li').forEach(item => item.classList.remove('active'));
            if (element) element.classList.add('active');

            const savedTime = localStorage.getItem(`amjc_progress_${filename}`);
            if (savedTime) {
                player.currentTime = parseFloat(savedTime);
            }
        }

        function togglePlay() {
            if (player.paused) {
                player.play();
                if(tvPlayBtn) tvPlayBtn.textContent = "⏸";
            } else {
                player.pause();
                if(tvPlayBtn) tvPlayBtn.textContent = "▶";
            }
        }

        // Left/Right shift triggers
        function skipVideo(seconds) {
            player.currentTime += seconds;
        }

        function seekVideo(event) {
            const rect = event.currentTarget.getBoundingClientRect();
            const clickX = event.clientX - rect.left;
            const width = rect.width;
            player.currentTime = (clickX / width) * player.duration;
        }

        player.addEventListener('timeupdate', () => {
            if (player.src) {
                if (player.duration && document.body.classList.contains('is-smart-tv')) {
                    const percentage = (player.currentTime / player.duration) * 100;
                    progressBar.style.width = percentage + '%';
                }
                if (!player.paused) {
                    localStorage.setItem(`amjc_progress_${currentTitle.textContent}`, player.currentTime);
                }
            }
        });

        player.addEventListener('ended', () => {
            const activeItem = document.querySelector('.playlist.active li.active');
            if (activeItem && activeItem.nextElementSibling) {
                activeItem.nextElementSibling.click();
            }
        });

        window.addEventListener('DOMContentLoaded', () => {
            checkDeviceEnvironment();
            const firstPlaylist = document.querySelector('.playlist li');
            if (firstPlaylist) firstPlaylist.click();
        });
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    structure = get_media_structure()
    return render_template_string(HTML_TEMPLATE, structure=structure)

@app.route("/stream/<path:filename>")
def stream_video(filename):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(current_dir, filename)
    
    if not os.path.exists(file_path):
        return "File not found", 404

    file_size = os.path.getsize(file_path)
    byte_range = request.headers.get('Range', None)
    
    if not byte_range:
        def stream():
            with open(file_path, 'rb') as f:
                while chunk := f.read(8192 * 16):
                    yield chunk
        return Response(stream(), mimetype='video/mp4')

    match = re.search(r'bytes=(\d+)-(\d*)', byte_range)
    start = int(match.group(1))
    end = int(match.group(2)) if match.group(2) else file_size - 1
    length = end - start + 1

    def generate_range_data():
        with open(file_path, 'rb') as f:
            f.seek(start)
            remaining = length
            while remaining > 0:
                chunk_size = min(8192 * 16, remaining)
                data = f.read(chunk_size)
                if not data:
                    break
                remaining -= len(data)
                yield data

    rv = Response(generate_range_data(), 206, mimetype='video/mp4', direct_passthrough=True)
    rv.headers.add('Content-Range', f'bytes {start}-{end}/{file_size}')
    rv.headers.add('Accept-Ranges', 'bytes')
    rv.headers.add('Content-Length', str(length))
    return rv

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
