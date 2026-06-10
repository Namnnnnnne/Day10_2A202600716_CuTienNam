from __future__ import annotations

import os
import sys
import json
from http.server import SimpleHTTPRequestHandler, HTTPServer
from pathlib import Path

# Add src directory to python path
project_dir = Path(__file__).resolve().parents[2]
import sys
sys.path.append(str(project_dir))

# Monkey patch chromadb to reuse PersistentClient instance for the same path
import chromadb
_CHROMA_CLIENTS = {}
_orig_persistent_client = chromadb.PersistentClient

def _patched_persistent_client(*args, **kwargs):
    path = args[0] if args else kwargs.get("path")
    if path:
        resolved_path = str(Path(path).resolve())
        if resolved_path not in _CHROMA_CLIENTS:
            _CHROMA_CLIENTS[resolved_path] = _orig_persistent_client(*args, **kwargs)
        return _CHROMA_CLIENTS[resolved_path]
    return _orig_persistent_client(*args, **kwargs)

chromadb.PersistentClient = _patched_persistent_client

from core.config import load_settings
from retrieval.index import LocalEmbeddingIndex
from retrieval.qa import answer_question

INDEXES = {}

def get_index(mode: str, settings):
    if mode not in INDEXES:
        if mode == "baseline":
            path = settings.paths.embeddings_json
        elif mode == "corrupted":
            path = settings.paths.corrupted_embeddings_json
        elif mode == "repaired":
            path = settings.paths.repaired_embeddings_json
        else:
            raise ValueError(f"Unknown mode: {mode}")
        
        if not path.exists():
            return None
        INDEXES[mode] = LocalEmbeddingIndex.load(settings, path)
    return INDEXES[mode]


class PipelineDashboardHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Set directory relative to project root
        super().__init__(*args, directory=str(project_dir), **kwargs)

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        # Map static web UI
        if self.path == '/' or self.path == '/index.html':
            self.path = '/src/web/static/index.html'
            return super().do_GET()
        elif self.path == '/style.css':
            self.path = '/src/web/static/style.css'
            return super().do_GET()
        elif self.path == '/script.js':
            self.path = '/src/web/static/script.js'
            return super().do_GET()
        
        # API endpoints
        elif self.path == '/api/metrics':
            settings = load_settings(project_dir)
            metrics = {}
            for name, path in [
                ("baseline", settings.paths.baseline_metrics),
                ("corrupted", settings.paths.corrupted_metrics),
                ("repaired", settings.paths.repaired_metrics),
            ]:
                if path.exists():
                    try:
                        metrics[name] = json.loads(path.read_text(encoding="utf-8"))
                    except Exception:
                        metrics[name] = {"error": "Failed to parse JSON"}
                else:
                    metrics[name] = {"error": f"File {name}_metrics not found"}
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(metrics).encode('utf-8'))
            
        elif self.path == '/api/quality':
            settings = load_settings(project_dir)
            quality = {}
            for name, file_name in [
                ("baseline", "baseline_quality.json"),
                ("corrupted", "corrupted_quality.json"),
                ("repaired", "repaired_quality.json")
            ]:
                report_file = settings.paths.quality_dir / file_name
                if report_file.exists():
                    try:
                        quality[name] = json.loads(report_file.read_text(encoding="utf-8"))
                    except Exception:
                        quality[name] = {"error": "Failed to parse JSON"}
                else:
                    quality[name] = {"error": f"Report {name} not found"}
                    
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(quality).encode('utf-8'))

        elif self.path == '/api/freshness':
            settings = load_settings(project_dir)
            freshness = {}
            path = settings.paths.freshness_report
            if path.exists():
                try:
                    freshness = json.loads(path.read_text(encoding="utf-8"))
                except Exception:
                    freshness = {"error": "Failed to parse JSON"}
            else:
                freshness = {"error": "Freshness report not found"}
                
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(freshness).encode('utf-8'))
        else:
            return super().do_GET()

    def do_POST(self):
        if self.path == '/api/chat':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            question = data.get("question", "")
            mode = data.get("mode", "baseline")
            
            settings = load_settings(project_dir)
            try:
                index = get_index(mode, settings)
                if index is None:
                    response = {"answer": f"Index for '{mode}' mode is not built. Please run the corresponding pipeline first."}
                else:
                    result = answer_question(question, settings, index)
                    response = {
                        "answer": result.answer,
                        "retrieved_doc_ids": result.retrieved_doc_ids,
                        "retrieved_contexts": result.retrieved_contexts,
                        "retrieved_titles": result.retrieved_titles
                    }
            except Exception as e:
                response = {"error": f"Error querying RAG Agent: {str(e)}"}
                
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))


def run(port=8000):
    # Load all indexes at startup to prevent SQLite lock issues during runtime
    settings = load_settings(project_dir)
    print("Loading indexes at startup...")
    for mode in ["baseline", "corrupted", "repaired"]:
        try:
            get_index(mode, settings)
            print(f"Loaded index for: {mode}")
        except Exception as e:
            print(f"Warning: Could not pre-load index for {mode}: {e}")

    server_address = ('', port)
    httpd = HTTPServer(server_address, PipelineDashboardHandler)
    print(f"Dashboard is running on http://localhost:{port} ...")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    run(port)
