#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Interfaz web simple para Kokoro TTS usando Flask
"""

import warnings
warnings.filterwarnings('ignore')

from flask import Flask, render_template_string, request, send_file, jsonify, Response, stream_with_context
from models import build_model, generate_speech, generate_speech_streaming, list_available_voices
import soundfile as sf
import os
from pathlib import Path
import tempfile
import io
import struct
import time
import logging
import numpy as np
import threading
import queue

# Configurar logger
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Inicializar el modelo globalmente
print("Inicializando Kokoro TTS...")

# Detectar dispositivo: CUDA > CPU
# Nota: AMD Radeon Pro en Intel Mac no es soportada por PyTorch
# - PyTorch en macOS solo soporta: CUDA (NVIDIA) o MPS (Apple Silicon)
# - ROCm (AMD) solo disponible en Linux
# - OpenCL fue deprecado por Apple
import torch
import os

if torch.cuda.is_available():
    DEVICE = 'cuda'
    print("🚀 Usando GPU NVIDIA via CUDA")
else:
    DEVICE = 'cpu'
    print("💻 Usando Intel Core i7 (6 cores) con multi-threading optimizado")
    print("   ℹ️  AMD Radeon Pro 5500M no soportada en PyTorch/macOS (sin ROCm/OpenCL)")
    print("   ✓ CPU con producer/consumer threads para máximo rendimiento")

# Lazy initialization - models are created on demand
# This avoids issues with espeak-ng initialization blocking startup
MODELS = {}
MODEL_LOCK = threading.Lock()

def get_model(lang_code: str):
    """Get or create model for the specified language code"""
    with MODEL_LOCK:
        if lang_code not in MODELS:
            print(f"⏳ Cargando modelo para lang_code='{lang_code}'...")
            MODELS[lang_code] = build_model(model_path='kokoro-v1_0.pth', device=DEVICE, lang_code=lang_code)
            print(f"✅ Modelo '{lang_code}' cargado")
        return MODELS[lang_code]

# Pre-load English model for faster first request
print("⏳ Cargando modelo de inglés (lang_code='a')...")
get_model('a')
print("✅ Modelo de inglés listo")

VOICES = list_available_voices()
print(f"✓ Sistema listo con {len(VOICES)} voces disponibles en {DEVICE.upper()}")
print("✓ Modelos adicionales se cargarán bajo demanda")
print(f"✓ Phonemizers: Inglés (a) y Español (e)")

# Infer language code from voice prefix so we send the right lang to the pipeline
def infer_lang_from_voice(voice_name: str) -> str:
    voice_name = voice_name.replace('.pt', '')
    if voice_name.startswith(('af_', 'am_', 'bf_', 'bm_')):
        return 'a'  # English
    if voice_name.startswith(('ef_', 'em_')):
        return 'e'  # Spanish
    # Fallback to English for any other voices
    return 'a'

def sanitize_language(lang_code: str, voice_name: str = None) -> str:
    allowed = {'a', 'e'}  # English or Spanish only per UI
    if lang_code in allowed:
        return lang_code
    if voice_name:
        return infer_lang_from_voice(voice_name)
    return 'a'

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TTS Streamer - Text to Speech</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            padding: 40px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
        }
        h1 {
            color: #667eea;
            margin-bottom: 10px;
            font-size: 2.5em;
        }
        .subtitle {
            color: #666;
            margin-bottom: 30px;
            font-size: 1.1em;
        }
        .form-group {
            margin-bottom: 25px;
        }
        label {
            display: block;
            margin-bottom: 10px;
            color: #333;
            font-weight: 600;
            font-size: 1.1em;
        }
        textarea {
            width: 100%;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 16px;
            font-family: inherit;
            resize: vertical;
            min-height: 120px;
            transition: border-color 0.3s;
        }
        textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        select {
            width: 100%;
            padding: 15px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 16px;
            background: white;
            cursor: pointer;
            transition: border-color 0.3s;
        }
        select:focus {
            outline: none;
            border-color: #667eea;
        }
        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 15px 40px;
            font-size: 18px;
            border-radius: 10px;
            cursor: pointer;
            font-weight: 600;
            width: 100%;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(102, 126, 234, 0.4);
        }
        button:active {
            transform: translateY(0);
        }
        button:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }
        #result {
            margin-top: 30px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
            display: none;
        }
        #result.success {
            background: #d4edda;
            border: 2px solid #c3e6cb;
        }
        #result.error {
            background: #f8d7da;
            border: 2px solid #f5c6cb;
        }
        audio {
            width: 100%;
            margin-top: 15px;
            border-radius: 10px;
        }
        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .info-box {
            background: #e7f3ff;
            border-left: 4px solid #667eea;
            padding: 15px;
            margin-bottom: 25px;
            border-radius: 5px;
        }
        .voice-info {
            color: #666;
            font-size: 0.9em;
            margin-top: 5px;
        }
        .doc-controls {
            display: flex;
            gap: 14px;
            margin-bottom: 20px;
            align-items: center;
            flex-wrap: wrap;
        }
        .player-controls {
            display: inline-flex;
            align-items: center;
            gap: 10px;
        }
        .icon-button {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background: transparent;
            color: #4a5578;
            font-size: 20px;
            cursor: pointer;
            transition: all 0.2s ease;
            border: none;
            padding: 0;
        }
        .icon-button svg {
            width: 24px;
            height: 24px;
            fill: currentColor;
        }
        .icon-button:hover,
        .icon-button:focus-visible {
            background: #f0f2f8;
            color: #2d3653;
        }
        .icon-button-danger {
            color: #dc3545;
        }
        .icon-button-danger:hover,
        .icon-button-danger:focus-visible {
            background: #fff5f6;
            color: #b02a37;
        }
        .control-button {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            border: none;
            background: transparent;
            color: #4a5578;
            font-size: 18px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            transition: all 0.2s ease;
            padding: 0;
        }
        .control-button svg {
            width: 24px;
            height: 24px;
            fill: currentColor;
        }
        .control-button:hover:not(:disabled) {
            background: #f0f2f8;
            color: #2d3653;
        }
        .control-button:disabled {
            opacity: 0.25;
            cursor: not-allowed;
        }
        .doc-status {
            background: #f5f7ff;
            border-radius: 10px;
            padding: 12px 16px;
            font-size: 0.95em;
            color: #4a4a7a;
            margin-bottom: 15px;
        }
        .paragraph-container {
            max-height: 260px;
            overflow-y: auto;
            padding: 12px;
            border: 2px solid #e0e4ff;
            border-radius: 12px;
            background: #fafbff;
            margin-bottom: 25px;
        }
        .paragraph-item {
            padding: 10px 12px;
            border-radius: 8px;
            margin-bottom: 8px;
            line-height: 1.5;
            cursor: pointer;
            transition: background 0.2s;
        }
        .paragraph-item:last-child {
            margin-bottom: 0;
        }
        .paragraph-item:hover {
            background: rgba(102, 126, 234, 0.08);
        }
        .paragraph-item.active {
            background: rgba(102, 126, 234, 0.18);
            border-left: 4px solid #667eea;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎙️ TTS Streamer <span style="font-size: 0.5em; font-weight: 400; color: #888; margin-left: 8px;">powered by Kokoro</span></h1>
        <p class="subtitle">Text to Speech Streamer and PDF Reader</p>
        
        <div class="info-box">
            <strong>✓ Streaming TTS and PDF Reader powered by Kokoro</strong><br>
            <span class="voice-info">{{ voices|length }} voices available in 8 languages • Runs on CPU (no GPU required)</span><br>
            <span style="display: inline-block; margin-top: 8px; padding: 6px 12px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 5px; font-weight: 600; font-size: 0.9em;">
                💻 Hardware: {{ device_name }}
            </span>
        </div>

        <div class="doc-controls">
            <label for="pdfInput" class="icon-button" title="Load PDF" aria-label="Load PDF">
                <svg viewBox="0 0 24 24"><path d="M14 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V8l-6-6zm4 18H6V4h7v5h5v11z"/></svg>
            </label>
            <input type="file" id="pdfInput" accept="application/pdf" hidden>
            <button type="button" class="icon-button icon-button-danger" id="cancelPdfBtn" title="Cancel PDF and return to text" aria-label="Cancel PDF" style="display: none;">
                <svg viewBox="0 0 24 24"><path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12 19 6.41z"/></svg>
            </button>
            <div class="player-controls">
                <button type="button" class="control-button" id="rewindBtn" title="Rewind 10 seconds" aria-label="Rewind 10 seconds" disabled>
                    <svg viewBox="0 0 24 24"><path d="M11 18V6l-8.5 6 8.5 6zm.5-6l8.5 6V6l-8.5 6z"/></svg>
                </button>
                <button type="button" class="control-button" id="pauseBtn" title="Pause" aria-label="Pause" disabled>
                    <svg viewBox="0 0 24 24"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>
                </button>
                <button type="button" class="control-button" id="stopBtn" title="Stop" aria-label="Stop" disabled>
                    <svg viewBox="0 0 24 24"><path d="M6 6h12v12H6z"/></svg>
                </button>
            </div>
        </div>

        <div id="documentStatus" class="doc-status">No document loaded.</div>
        <div id="paragraphContainer" class="paragraph-container"></div>
        
        <form id="ttsForm">
            <div class="form-group" id="textInputGroup">
                <label for="text">Text to convert:</label>
                <textarea id="text" name="text" placeholder="Welcome to Mr Robot Text to Speech. This is running locally in your computer." required>Welcome to Mr Robot Text to Speech. This is running locally in your computer.</textarea>
            </div>
            
            <div class="form-group" style="display: flex; gap: 15px; align-items: flex-end;">
                <div style="flex: 1;">
                    <label for="language">Language:</label>
                    <select id="language" name="language" required>
                        <option value="a" selected>English</option>
                        <option value="e">Español</option>
                    </select>
                </div>
                <div style="flex: 2;">
                    <label for="voice">Select a voice:</label>
                    <select id="voice" name="voice" required>
                    <optgroup label="🇺🇸 American English - Female">
                        {% for voice in voices %}
                            {% if voice.startswith('af_') %}
                                <option value="{{ voice }}" data-lang="a" {% if voice == 'af_bella' %}selected{% endif %}>{{ voice }}</option>
                            {% endif %}
                        {% endfor %}
                    </optgroup>
                    <optgroup label="🇺🇸 American English - Male">
                        {% for voice in voices %}
                            {% if voice.startswith('am_') %}
                                <option value="{{ voice }}" data-lang="a">{{ voice }}</option>
                            {% endif %}
                        {% endfor %}
                    </optgroup>
                    <optgroup label="🇬🇧 British English">
                        {% for voice in voices %}
                            {% if voice.startswith('b') and not voice.startswith('am_') and not voice.startswith('af_') %}
                                <option value="{{ voice }}" data-lang="a">{{ voice }}</option>
                            {% endif %}
                        {% endfor %}
                    </optgroup>
                    <optgroup label="🇪🇸 Español">
                        {% for voice in voices %}
                            {% if voice.startswith('ef_') or voice.startswith('em_') %}
                                <option value="{{ voice }}" data-lang="e">{{ voice }}</option>
                            {% endif %}
                        {% endfor %}
                    </optgroup>
                </select>
                </div>
            </div>
            
            <div class="form-group" style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">
                <div>
                    <label for="speed">🎚️ Speed: <span id="speedValue">1.0</span>x</label>
                    <input type="range" id="speed" min="0.5" max="2.0" step="0.1" value="1.0" style="width: 100%; cursor: pointer;">
                    <p style="font-size: 0.85em; color: #666; margin-top: 3px;">0.5x = Very slow | 1.0x = Normal | 2.0x = Fast</p>
                </div>
                <div>
                    <label for="bufferSize">Streaming Buffer: <span id="bufferValue">0.5</span>s</label>
                    <input type="range" id="bufferSize" min="0.5" max="8.0" step="0.5" value="0.5" style="width: 100%; cursor: pointer;">
                    <p style="font-size: 0.85em; color: #666; margin-top: 3px;">Higher = fewer interruptions, more latency</p>
                </div>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">
                <button type="submit" id="generateBtn">🎵 Generate Audio</button>
                <button type="button" id="streamBtn" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">▶️ Start Streaming</button>
            </div>
        </form>
        
        <div class="loading" id="loading">
            <div class="spinner"></div>
            <p style="margin-top: 15px; color: #667eea;" id="loadingText">Generating audio...</p>
        </div>
        
        <div id="timer" style="display: none; text-align: center; padding: 15px; background: #fff3cd; border-radius: 10px; margin-top: 20px;">
            <strong>⏱️ Generation time:</strong> <span id="timerValue">0.00</span>s
        </div>
        
        <div id="result"></div>
    </div>
    
    <script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
    <script>
        const pdfjsLib = window['pdfjs-dist/build/pdf'];
        if (pdfjsLib && pdfjsLib.GlobalWorkerOptions) {
            pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
        }

        const textarea = document.getElementById('text');
        const bufferSlider = document.getElementById('bufferSize');
        const bufferValueEl = document.getElementById('bufferValue');
        const speedSlider = document.getElementById('speed');
        const speedValueEl = document.getElementById('speedValue');
        const languageSelect = document.getElementById('language');
        const voiceSelect = document.getElementById('voice');
        const resultDiv = document.getElementById('result');
        const loadingDiv = document.getElementById('loading');
        const loadingText = document.getElementById('loadingText');
        const generateBtn = document.getElementById('generateBtn');
        const streamBtn = document.getElementById('streamBtn');
        const pdfInput = document.getElementById('pdfInput');
        const cancelPdfBtn = document.getElementById('cancelPdfBtn');
        const textInputGroup = document.getElementById('textInputGroup');
        const docStatus = document.getElementById('documentStatus');

        console.log('[TTS] Front-end initialized');
        const paragraphContainer = document.getElementById('paragraphContainer');
        const pauseBtn = document.getElementById('pauseBtn');
        const stopBtn = document.getElementById('stopBtn');
        const rewindBtn = document.getElementById('rewindBtn');
        const timerEl = document.getElementById('timer');
        const timerValueEl = document.getElementById('timerValue');

        let startTime = null;
        let timerInterval = null;
        
        // Update speed value display
        speedSlider.addEventListener('input', (e) => {
            speedValueEl.textContent = parseFloat(e.target.value).toFixed(1);
        });

        function updateTimer() {
            if (!startTime || !timerValueEl) {
                return;
            }
            const elapsed = (Date.now() - startTime) / 1000;
            timerValueEl.textContent = elapsed.toFixed(2);
        }

        function startTimer() {
            startTime = Date.now();
            if (timerEl) {
                timerEl.style.display = 'block';
            }
            if (timerInterval) {
                clearInterval(timerInterval);
            }
            timerInterval = setInterval(updateTimer, 200);
        }

        function stopTimer() {
            if (timerInterval) {
                clearInterval(timerInterval);
                timerInterval = null;
            }
            updateTimer();
        }

        function escapeHtml(str) {
            return str.replace(/[&<>"']/g, (ch) => ({
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#39;'
            }[ch] || ch));
        }

        function sanitizeDocName(name) {
            return (name || 'documento').toLowerCase().replace(/[^a-z0-9]+/g, '_').slice(0, 60) || 'documento';
        }

        function computeParagraphsFromText(text) {
            const newlineRegex = new RegExp('\\r\\n', 'g');
            const splitRegex = new RegExp('\\n\\s*\\n+');
            return text
                .replace(newlineRegex, '\\n')
                .split(splitRegex)
                .map((p) => p.trim())
                .filter(Boolean);
        }

        function renderParagraphs(activeIndex) {
            paragraphContainer.innerHTML = '';
            if (!documentState.paragraphs.length) {
                const emptyMsg = document.createElement('p');
                emptyMsg.style.color = '#667';
                emptyMsg.style.fontSize = '0.95em';
                emptyMsg.textContent = 'Load a PDF or write text to generate paragraphs.';
                paragraphContainer.appendChild(emptyMsg);
                return;
            }
            documentState.paragraphs.forEach((paragraph, index) => {
                const item = document.createElement('div');
                item.className = 'paragraph-item';
                item.dataset.index = String(index);
                item.textContent = paragraph;
                if (index === activeIndex) {
                    item.classList.add('active');
                }
                paragraphContainer.appendChild(item);
            });
            if (activeIndex >= 0) {
                const activeEl = paragraphContainer.querySelector('.paragraph-item.active');
                if (activeEl) {
                    activeEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
            }
        }

        function highlightParagraph(index) {
            const items = paragraphContainer.querySelectorAll('.paragraph-item');
            items.forEach((item) => item.classList.remove('active'));
            if (index >= 0 && index < items.length) {
                const target = items[index];
                target.classList.add('active');
                target.scrollIntoView({ behavior: 'smooth', block: 'center' });
            }
        }

        function updateDocumentStatus() {
            if (!documentState.docName) {
                docStatus.textContent = 'No document loaded.';
                return;
            }
            const total = documentState.paragraphs.length;
            if (!total) {
                docStatus.innerHTML = `📘 <strong>${escapeHtml(documentState.docName)}</strong> • No paragraphs detected`;
                return;
            }
            if (documentState.currentParagraphIndex >= total) {
                docStatus.innerHTML = `📘 <strong>${escapeHtml(documentState.docName)}</strong> • Completed (${total} paragraphs)`;
                return;
            }
            const current = Math.min(documentState.currentParagraphIndex + 1, total);
            docStatus.innerHTML = `📘 <strong>${escapeHtml(documentState.docName)}</strong> • Paragraph ${current} of ${total}`;
        }

        function saveProgress(paragraphIndex, seconds) {
            if (!documentState.progressKey) {
                return;
            }
            try {
                localStorage.setItem(documentState.progressKey, JSON.stringify({ paragraphIndex, seconds }));
            } catch (e) {
                console.warn('No se pudo guardar el progreso:', e);
            }
        }

        function loadProgress(key) {
            if (!key) {
                return null;
            }
            try {
                const raw = localStorage.getItem(key);
                if (!raw) {
                    return null;
                }
                const parsed = JSON.parse(raw);
                if (typeof parsed.paragraphIndex === 'number') {
                    return parsed;
                }
            } catch (e) {
                console.warn('No se pudo leer el progreso almacenado:', e);
            }
            return null;
        }

        function setDocumentFromText(text, docName) {
            const paragraphs = computeParagraphsFromText(text);
            documentState.docName = docName;
            documentState.paragraphs = paragraphs;
            documentState.currentParagraphIndex = 0;
            documentState.savedSeconds = 0;

            let highlightIndex = -1;

            if (docName === 'manual-input') {
                // Manual input: always start from the beginning, no persisted progress
                documentState.progressKey = null;
                if (paragraphs.length) {
                    highlightIndex = 0;
                }
            } else {
                // PDF or named document: restore last position if available
                documentState.progressKey = `tts-progress-${sanitizeDocName(docName)}`;
                const saved = loadProgress(documentState.progressKey);
                if (saved && paragraphs.length) {
                    if (saved.paragraphIndex >= paragraphs.length) {
                        documentState.currentParagraphIndex = paragraphs.length - 1;
                        documentState.savedSeconds = 0;
                    } else {
                        documentState.currentParagraphIndex = Math.max(0, saved.paragraphIndex);
                        documentState.savedSeconds = saved.seconds || 0;
                    }
                }
                if (paragraphs.length) {
                    highlightIndex = documentState.currentParagraphIndex;
                }
            }

            console.log('[TTS] setDocumentFromText', {
                docName,
                paragraphCount: documentState.paragraphs.length,
                highlightIndex,
                currentIndex: documentState.currentParagraphIndex
            });

            textarea.value = text;
            renderParagraphs(highlightIndex);
            if (highlightIndex >= 0) {
                highlightParagraph(highlightIndex);
            }
            updateDocumentStatus();

            if (docName === 'manual-input') {
                textInputGroup.style.display = 'block';
                cancelPdfBtn.style.display = 'none';
            } else {
                textInputGroup.style.display = 'none';
                cancelPdfBtn.style.display = 'inline-flex';
            }
        }

        const documentState = {
            docName: null,
            paragraphs: [],
            progressKey: null,
            currentParagraphIndex: 0,
            savedSeconds: 0,
            streaming: false
        };

        // Reset document state when text input changes (typing or pasting)
        function resetManualInputState() {
            if (documentState.docName === 'manual-input') {
                // Clear current manual playlist so it will be rebuilt on next Start Streaming
                documentState.docName = null;
                documentState.paragraphs = [];
                documentState.currentParagraphIndex = 0;
                documentState.savedSeconds = 0;
                documentState.progressKey = null;
                paragraphContainer.innerHTML = '';
                docStatus.textContent = 'Text modified. Press Start Streaming to play.';
                textInputGroup.style.display = 'block';
                cancelPdfBtn.style.display = 'none';
            }
        }

        textarea.addEventListener('input', resetManualInputState);
        textarea.addEventListener('paste', resetManualInputState);

        bufferSlider.addEventListener('input', (event) => {
            bufferValueEl.textContent = event.target.value;
            playback.setBufferSeconds(parseFloat(event.target.value));
        });

        function filterVoicesByLanguage(lang) {
            const options = Array.from(voiceSelect.options);
            let firstVisible = null;
            options.forEach((opt) => {
                const optLang = opt.dataset.lang;
                const visible = !optLang || optLang === lang;
                opt.hidden = !visible;
                if (visible && !firstVisible) {
                    firstVisible = opt;
                }
            });
            if (firstVisible) {
                voiceSelect.value = firstVisible.value;
            }
        }

        languageSelect.addEventListener('change', () => {
            filterVoicesByLanguage(languageSelect.value);
        });

        filterVoicesByLanguage(languageSelect.value);

        const playback = {
            audioContext: null,
            reader: null,
            sampleRate: 24000,
            scheduledTime: 0,
            playbackStarted: false,
            pendingSegments: [],
            pendingSamples: 0,
            floatHistory: [],
            totalBufferedSamples: 0,
            currentPlaybackSample: 0,
            isPaused: false,
            stopRequested: false,
            skipSamples: 0,
            bufferSeconds: parseFloat(bufferSlider.value),
            chunkSamples: Math.max(2048, Math.floor(24000 * 0.5)),
            setBufferSeconds(value) {
                this.bufferSeconds = value;
                this.chunkSamples = Math.max(2048, Math.floor(this.sampleRate * Math.min(value, 2)));
            },
            async requestStop() {
                this.stopRequested = true;
                if (this.reader) {
                    try {
                        await this.reader.cancel();
                    } catch (e) {
                        console.warn('Error cancelando reader:', e);
                    }
                    this.reader = null;
                }
                if (this.audioContext && this.audioContext.state !== 'closed') {
                    try {
                        await this.audioContext.close();
                    } catch (e) {
                        console.warn('Error cerrando AudioContext:', e);
                    }
                }
                this.audioContext = null;
                this.pendingSegments = [];
                this.pendingSamples = 0;
                this.floatHistory = [];
                this.totalBufferedSamples = 0;
                this.currentPlaybackSample = 0;
                this.playbackStarted = false;
                this.isPaused = false;
            },
            resetForParagraph(savedSeconds) {
                if (this.audioContext && this.audioContext.state !== 'closed') {
                    this.audioContext.close().catch(() => {});
                }
                this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
                this.scheduledTime = this.audioContext.currentTime;
                this.pendingSegments = [];
                this.pendingSamples = 0;
                this.floatHistory = [];
                this.totalBufferedSamples = 0;
                this.currentPlaybackSample = 0;
                this.playbackStarted = false;
                this.isPaused = false;
                this.stopRequested = false;
                this.skipSamples = Math.max(0, Math.floor(savedSeconds * this.sampleRate));
            },
            playChunk(segment, recordHistory = true) {
                if (!this.audioContext || this.audioContext.state === 'closed' || segment.length === 0) {
                    return;
                }
                if (recordHistory) {
                    this.floatHistory.push(segment);
                    this.totalBufferedSamples += segment.length;
                }
                const buffer = this.audioContext.createBuffer(1, segment.length, this.sampleRate);
                buffer.getChannelData(0).set(segment);
                const source = this.audioContext.createBufferSource();
                source.buffer = buffer;
                source.connect(this.audioContext.destination);
                const now = this.audioContext.currentTime;
                if (this.scheduledTime < now) {
                    this.scheduledTime = now;
                }
                source.start(this.scheduledTime);
                this.scheduledTime += buffer.duration;
                this.currentPlaybackSample += segment.length;
            },
            drainPending() {
                if (!this.audioContext || this.audioContext.state === 'closed') {
                    this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
                    this.scheduledTime = this.audioContext.currentTime;
                }
                while (this.pendingSegments.length > 0) {
                    const segment = this.pendingSegments.shift();
                    this.pendingSamples -= segment.length;
                    this.playChunk(segment, false);
                }
            },
            async consumeStream(response, paragraphIndex) {
                if (!response.body) {
                    throw new Error('Server response does not contain streaming data');
                }
                this.reader = response.body.getReader();
                const minBufferSamples = Math.floor(this.sampleRate * this.bufferSeconds);
                let receivedChunks = 0;
                while (!this.stopRequested) {
                    const { done, value } = await this.reader.read();
                    if (done) {
                        break;
                    }
                    if (!value) {
                        continue;
                    }
                    const int16 = new Int16Array(value.buffer, value.byteOffset, value.length / 2);
                    let float32 = new Float32Array(int16.length);
                    for (let i = 0; i < int16.length; i++) {
                        float32[i] = int16[i] / 32768;
                    }
                    if (this.skipSamples > 0) {
                        if (float32.length <= this.skipSamples) {
                            this.skipSamples -= float32.length;
                            continue;
                        }
                        float32 = float32.subarray(this.skipSamples);
                        this.skipSamples = 0;
                    }
                    if (!float32.length) {
                        continue;
                    }
                    this.floatHistory.push(float32);
                    this.totalBufferedSamples += float32.length;
                    this.pendingSegments.push(float32);
                    this.pendingSamples += float32.length;
                    receivedChunks += 1;
                    if (!this.playbackStarted) {
                        const bufferReady = this.totalBufferedSamples >= minBufferSamples;
                        if (bufferReady) {
                            this.playbackStarted = true;
                            loadingDiv.style.display = 'none';
                            resultDiv.style.display = 'block';
                            resultDiv.className = 'success';
                            resultDiv.innerHTML = `
                                <h3>▶️ Playing paragraph ${paragraphIndex + 1} / ${documentState.paragraphs.length}</h3>
                                <p>Chunks loaded: ${receivedChunks}</p>
                            `;
                            this.drainPending();
                        } else if (loadingDiv) {
                            loadingDiv.style.display = 'block';
                            if (loadingText) {
                                const percent = Math.min(100, Math.floor((this.totalBufferedSamples / Math.max(1, minBufferSamples)) * 100));
                                loadingText.textContent = `Buffering ${percent}% (${receivedChunks} chunks)`;
                            }
                        }
                    } else {
                        this.drainPending();
                    }
                }
                if (!this.stopRequested) {
                    this.drainPending();
                }
            },
            async finishPlayback() {
                if (!this.audioContext) {
                    return;
                }
                const remainingMs = Math.max(((this.scheduledTime - this.audioContext.currentTime) * 1000) + 500, 500);
                await new Promise((resolve) => setTimeout(resolve, remainingMs));
                if (this.audioContext && this.audioContext.state !== 'closed') {
                    await this.audioContext.close();
                }
                this.audioContext = null;
                this.reader = null;
                this.pendingSegments = [];
                this.pendingSamples = 0;
                this.playbackStarted = false;
            },
            async pauseOrResume() {
                if (!this.audioContext) {
                    return;
                }
                if (this.audioContext.state === 'suspended') {
                    await this.audioContext.resume();
                    this.isPaused = false;
                } else if (this.audioContext.state === 'running') {
                    await this.audioContext.suspend();
                    this.isPaused = true;
                }
            },
            async rewind(seconds) {
                if (!this.audioContext || !this.floatHistory.length) {
                    return null;
                }
                const totalSamples = this.floatHistory.reduce((acc, segment) => acc + segment.length, 0);
                if (!totalSamples) {
                    return null;
                }
                const rewindSamples = Math.floor(seconds * this.sampleRate);
                const targetSample = Math.max(this.currentPlaybackSample - rewindSamples, 0);
                const merged = new Float32Array(totalSamples);
                let offset = 0;
                for (const segment of this.floatHistory) {
                    merged.set(segment, offset);
                    offset += segment.length;
                }
                await this.audioContext.close();
                this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
                this.scheduledTime = this.audioContext.currentTime;
                this.pendingSegments = [];
                this.pendingSamples = 0;
                this.playbackStarted = true;
                this.isPaused = false;
                this.currentPlaybackSample = targetSample;
                let index = targetSample;
                while (index < merged.length) {
                    const end = Math.min(index + this.chunkSamples, merged.length);
                    const slice = merged.subarray(index, end);
                    this.playChunk(slice, false);
                    index = end;
                }
                return targetSample / this.sampleRate;
            }
        };

        paragraphContainer.addEventListener('click', (event) => {
            if (documentState.streaming) {
                return;
            }
            const item = event.target.closest('.paragraph-item');
            if (!item) {
                return;
            }
            const index = Number(item.dataset.index);
            if (Number.isNaN(index)) {
                return;
            }
            documentState.currentParagraphIndex = index;
            documentState.savedSeconds = 0;
            highlightParagraph(index);
            updateDocumentStatus();
            saveProgress(index, 0);
        });

        if (pdfInput) {
            pdfInput.addEventListener('change', async (event) => {
                const file = event.target.files && event.target.files[0];
                if (!file) {
                    return;
                }
                try {
                    if (!pdfjsLib) {
                        throw new Error('PDF.js no está disponible.');
                    }
                    const arrayBuffer = await file.arrayBuffer();
                    const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise;
                    const parts = [];
                    for (let pageNumber = 1; pageNumber <= pdf.numPages; pageNumber++) {
                        const page = await pdf.getPage(pageNumber);
                        const textContent = await page.getTextContent();
                        const pageText = textContent.items.map((item) => item.str).join(' ');
                        parts.push(pageText);
                    }
                    const newlineSeparator = String.fromCharCode(10, 10);
                    const fullText = parts.join(newlineSeparator);
                    setDocumentFromText(fullText, file.name);
                    resultDiv.style.display = 'none';
                } catch (error) {
                    alert(`No fue posible leer el PDF: ${error.message}`);
                } finally {
                    event.target.value = '';
                }
            });
        }

        document.getElementById('ttsForm').addEventListener('submit', async (event) => {
            event.preventDefault();
            const text = textarea.value.trim();
            const voice = voiceSelect.value;
            const language = languageSelect.value;
            if (!text) {
                alert('Enter text to generate audio.');
                return;
            }
            if (!documentState.docName || documentState.docName === 'manual-input') {
                setDocumentFromText(text, 'manual-input');
            }
            if (loadingText) {
                loadingText.textContent = 'Generating complete audio...';
            }
            loadingDiv.style.display = 'block';
            resultDiv.style.display = 'none';
            generateBtn.disabled = true;
            streamBtn.disabled = true;
            startTimer();
            try {
                const speed = parseFloat(speedSlider.value);
                const response = await fetch('/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ text, voice, language, speed })
                });
                const data = await response.json();
                stopTimer();
                loadingDiv.style.display = 'none';
                resultDiv.style.display = 'block';
                generateBtn.disabled = false;
                streamBtn.disabled = false;
                if (data.success) {
                    const elapsed = (Date.now() - startTime) / 1000;
                    resultDiv.className = 'success';
                    resultDiv.innerHTML = `
                        <h3>✅ Audio generated successfully</h3>
                        <p><strong>Duration:</strong> ${data.duration} seconds</p>
                        <p><strong>Generation time:</strong> ${elapsed.toFixed(2)} seconds</p>
                        <audio controls autoplay>
                            <source src="/audio/${data.filename}" type="audio/wav">
                        </audio>
                        <p style="margin-top: 10px; color: #666;">
                            <a href="/audio/${data.filename}" download style="color: #667eea;">Download audio</a>
                        </p>
                    `;
                } else {
                    resultDiv.className = 'error';
                    resultDiv.innerHTML = `<h3>❌ Error</h3><p>${data.error}</p>`;
                }
            } catch (error) {
                stopTimer();
                loadingDiv.style.display = 'none';
                resultDiv.style.display = 'block';
                resultDiv.className = 'error';
                resultDiv.innerHTML = `<h3>❌ Error</h3><p>${error.message}</p>`;
                generateBtn.disabled = false;
                streamBtn.disabled = false;
            }
        });

        async function streamDocument() {
            if (documentState.streaming) {
                return;
            }

            const voice = voiceSelect.value;
            const language = languageSelect.value;

            let paragraphsToStream = [];
            let startIndex = 0;

            // Manual text: always rebuild playlist from textarea and start at first paragraph
            if (!documentState.docName || documentState.docName === 'manual-input') {
                const manualText = textarea.value.trim();
                if (!manualText) {
                    alert('Enter text or load a PDF before starting streaming.');
                    return;
                }
                const paragraphs = computeParagraphsFromText(manualText);
                if (!paragraphs.length) {
                    alert('No paragraphs to read.');
                    return;
                }

                documentState.docName = 'manual-input';
                documentState.paragraphs = paragraphs;
                documentState.currentParagraphIndex = 0;
                documentState.savedSeconds = 0;
                documentState.progressKey = null;

                renderParagraphs(0);
                highlightParagraph(0);
                updateDocumentStatus();

                paragraphsToStream = paragraphs;
                startIndex = 0;
            } else {
                // PDF or named document: use existing playlist and progress
                if (!documentState.paragraphs.length) {
                    alert('No paragraphs to read.');
                    return;
                }
                if (documentState.currentParagraphIndex >= documentState.paragraphs.length) {
                    documentState.currentParagraphIndex = 0;
                    documentState.savedSeconds = 0;
                }
                highlightParagraph(documentState.currentParagraphIndex);
                updateDocumentStatus();

                paragraphsToStream = documentState.paragraphs;
                startIndex = documentState.currentParagraphIndex;
            }

            console.log('[TTS] streamDocument start', {
                paragraphCount: documentState.paragraphs.length,
                currentIndex: documentState.currentParagraphIndex,
                savedSeconds: documentState.savedSeconds,
                docName: documentState.docName
            });

            documentState.streaming = true;
            playback.stopRequested = false;
            pauseBtn.disabled = false;
            pauseBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>';
            stopBtn.disabled = false;
            rewindBtn.disabled = false;
            generateBtn.disabled = true;
            streamBtn.disabled = true;
            resultDiv.style.display = 'none';
            loadingDiv.style.display = 'none';
            startTimer();
            try {
                for (let index = startIndex; index < paragraphsToStream.length; index++) {
                    if (playback.stopRequested) {
                        break;
                    }
                    console.log('[TTS] streaming paragraph', {
                        index,
                        total: paragraphsToStream.length
                    });
                    documentState.currentParagraphIndex = index;
                    highlightParagraph(index);
                    updateDocumentStatus();
                    saveProgress(index, documentState.savedSeconds);
                    playback.setBufferSeconds(parseFloat(bufferSlider.value));
                    playback.resetForParagraph(index === documentState.currentParagraphIndex ? documentState.savedSeconds : 0);
                    if (loadingText) {
                        loadingText.textContent = 'Preparando streaming...';
                    }
                    loadingDiv.style.display = 'block';
                    const speed = parseFloat(speedSlider.value);
                    const response = await fetch('/stream', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            text: paragraphsToStream[index],
                            voice,
                            language,
                            speed
                        })
                    });
                    if (!response.ok) {
                        const errorData = await response.json().catch(() => ({}));
                        throw new Error(errorData.error || 'Failed to stream paragraph.');
                    }
                    if (!response.body) {
                        throw new Error('Server did not return audio data. Verify that the text is not empty.');
                    }
                    await playback.consumeStream(response, index);
                    if (playback.stopRequested) {
                        break;
                    }
                    await playback.finishPlayback();
                    documentState.savedSeconds = 0;
                    documentState.currentParagraphIndex = index + 1;
                    console.log('[TTS] paragraph finished', {
                        nextIndex: documentState.currentParagraphIndex,
                        total: paragraphsToStream.length
                    });
                    saveProgress(documentState.currentParagraphIndex, 0);
                    if (documentState.currentParagraphIndex < paragraphsToStream.length) {
                        highlightParagraph(documentState.currentParagraphIndex);
                    } else {
                        highlightParagraph(-1);
                    }
                    updateDocumentStatus();
                }
                if (!playback.stopRequested && documentState.currentParagraphIndex >= paragraphsToStream.length) {
                    highlightParagraph(-1);
                    updateDocumentStatus();
                    resultDiv.style.display = 'block';
                    resultDiv.className = 'success';
                    resultDiv.innerHTML = '<h3>✅ Documento completado</h3><p>Lectura finalizada.</p>';
                }
            } catch (error) {
                resultDiv.style.display = 'block';
                resultDiv.className = 'error';
                resultDiv.innerHTML = `<h3>❌ Error</h3><p>${error.message}</p>`;
            } finally {
                await playback.requestStop();
                playback.stopRequested = false;
                stopTimer();
                loadingDiv.style.display = 'none';
                pauseBtn.disabled = true;
                pauseBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>';
                stopBtn.disabled = true;
                rewindBtn.disabled = true;
                generateBtn.disabled = false;
                streamBtn.disabled = false;
                documentState.streaming = false;
                documentState.savedSeconds = 0;
                saveProgress(documentState.currentParagraphIndex, 0);
            }
        }

        streamBtn.addEventListener('click', () => {
            console.log('[TTS] Start Streaming clicked', {
                paragraphCount: documentState.paragraphs.length,
                currentIndex: documentState.currentParagraphIndex,
                savedSeconds: documentState.savedSeconds,
                docName: documentState.docName
            });
            streamDocument();
        });

        cancelPdfBtn.addEventListener('click', () => {
            // Clear document state
            documentState.docName = null;
            documentState.paragraphs = [];
            documentState.currentParagraphIndex = 0;
            documentState.savedSeconds = 0;
            documentState.progressKey = null;
            
            // Clear UI
            paragraphContainer.innerHTML = '';
            docStatus.textContent = 'Sin documento cargado.';
            resultDiv.style.display = 'none';
            
            // Show text input again
            textInputGroup.style.display = 'block';
            cancelPdfBtn.style.display = 'none';
            
            // Reset PDF input
            pdfInput.value = '';
        });

        pauseBtn.addEventListener('click', async () => {
            if (pauseBtn.disabled) {
                return;
            }
            await playback.pauseOrResume();
            if (playback.audioContext && playback.audioContext.state === 'suspended') {
                pauseBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>';
                saveProgress(documentState.currentParagraphIndex, 0);
            } else {
                pauseBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>';
            }
        });

        stopBtn.addEventListener('click', async () => {
            if (stopBtn.disabled) {
                return;
            }
            await playback.requestStop();
            documentState.streaming = false;
            documentState.savedSeconds = 0;
            saveProgress(documentState.currentParagraphIndex, 0);
            if (documentState.paragraphs.length) {
                if (documentState.currentParagraphIndex < documentState.paragraphs.length) {
                    highlightParagraph(documentState.currentParagraphIndex);
                } else {
                    highlightParagraph(-1);
                }
                updateDocumentStatus();
            }
            pauseBtn.disabled = true;
            pauseBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>';
            stopBtn.disabled = true;
            rewindBtn.disabled = true;
            generateBtn.disabled = false;
            streamBtn.disabled = false;
            loadingDiv.style.display = 'none';
            stopTimer();
        });

        rewindBtn.addEventListener('click', async () => {
            if (rewindBtn.disabled) {
                return;
            }
            const seconds = await playback.rewind(10);
            if (typeof seconds === 'number') {
                documentState.savedSeconds = seconds;
                saveProgress(documentState.currentParagraphIndex, seconds);
            }
        });
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    """Página principal"""
    if DEVICE == 'cuda':
        device_display = "NVIDIA GPU (CUDA)"
    else:
        device_display = "Intel Core i7 (6-core, multi-threaded)"
    return render_template_string(HTML_TEMPLATE, voices=sorted(VOICES), device_name=device_display)

@app.route('/generate', methods=['POST'])
def generate():
    """Genera audio a partir del texto"""
    try:
        data = request.json
        text = data.get('text', '')
        voice = data.get('voice', 'af_bella')
        speed = float(data.get('speed', 1.0))
        
        # Limpiar el texto: reemplazar CR/LF y otros caracteres problemáticos
        # Mantener saltos de línea simples pero limpiar caracteres de control
        text = text.replace('\r\n', ' ').replace('\r', ' ').replace('\n', ' ')
        # Eliminar múltiples espacios
        text = ' '.join(text.split())
        # Limpiar el texto de espacios al inicio y final
        text = text.strip()
        
        if not text:
            return jsonify({'success': False, 'error': 'Texto vacío'}), 400
        
        # Generar audio
        lang_code = sanitize_language(data.get('language'), voice)
        logger.info(f"🌍 IDIOMA SELECCIONADO: {data.get('language')} -> Lang code: {lang_code} (voz: {voice}) | Velocidad: {speed}x")
        
        # Obtener o crear el modelo correcto según el idioma
        model = get_model(lang_code if lang_code else 'a')

        audio, phonemes = generate_speech(
            model=model,
            text=text,
            voice=voice,
            lang=lang_code,
            device=DEVICE,
            speed=speed
        )
        
        if audio is None:
            return jsonify({'success': False, 'error': 'Error al generar audio'}), 500
        
        # Convertir a numpy
        audio_np = audio.cpu().numpy() if hasattr(audio, 'cpu') else audio
        sample_rate = 24000
        duration = len(audio_np) / sample_rate
        
        # Guardar en archivo temporal
        temp_dir = Path(tempfile.gettempdir()) / 'kokoro_tts'
        temp_dir.mkdir(exist_ok=True)
        
        import time
        filename = f"audio_{int(time.time())}.wav"
        filepath = temp_dir / filename
        
        sf.write(str(filepath), audio_np, sample_rate)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'duration': f'{duration:.2f}'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/audio/<filename>')
def serve_audio(filename):
    """Sirve archivos de audio"""
    try:
        temp_dir = Path(tempfile.gettempdir()) / 'kokoro_tts'
        filepath = temp_dir / filename
        
        if not filepath.exists():
            return "Archivo no encontrado", 404
        
        return send_file(str(filepath), mimetype='audio/wav')
    except Exception as e:
        return str(e), 500


@app.route('/stream', methods=['POST'])
def stream_audio():
    """Genera y transmite audio en tiempo real con MULTI-THREADING para generación paralela"""
    try:
        data = request.json
        text = data.get('text', '')
        voice = data.get('voice', 'af_bella')
        speed = float(data.get('speed', 1.0))
        
        # Limpiar el texto
        text = text.replace('\r\n', ' ').replace('\r', ' ').replace('\n', ' ')
        text = ' '.join(text.split()).strip()
        
        if not text:
            return jsonify({'success': False, 'error': 'Texto vacío'}), 400
        
        def generate():
            """Generador para streaming de audio con MULTI-THREADING"""
            from models import generate_speech_streaming
            sample_rate = 24000
            start_time = time.time()
            
            # Queue para comunicación entre threads
            audio_queue = queue.Queue(maxsize=5)  # Buffer de 5 chunks
            generation_complete = threading.Event()
            generation_error = []
            
            logger.info(f"🔥 MULTI-THREADED Streaming: Thread 1=Generación, Thread 2=Streaming | Velocidad: {speed}x")
            
            def producer_thread():
                """Thread dedicado a GENERAR audio (CPU-bound)"""
                try:
                    logger.info(f"🧵 Producer thread INICIADO (generando audio)")
                    chunk_num = 0
                    lang_code = sanitize_language(data.get('language'), voice)
                    logger.info(f"🌍 IDIOMA SELECCIONADO: {data.get('language')} -> Lang code: {lang_code} (voz: {voice})")
                    
                    # Seleccionar el modelo correcto según el idioma
                    model = get_model(lang_code if lang_code else 'a')
                    
                    for audio_chunk, phonemes, is_final in generate_speech_streaming(
                        model=model,
                        text=text,
                        voice=voice,
                        lang=lang_code,
                        device=DEVICE,
                        speed=speed
                    ):
                        if is_final:
                            logger.info(f"🧵 Producer: Generación COMPLETA ({chunk_num} chunks)")
                            break
                            
                        if audio_chunk is not None:
                            chunk_num += 1
                            # Convertir a int16 aquí en el producer thread
                            audio_int16 = (audio_chunk * 32767).astype(np.int16)
                            audio_bytes = audio_int16.tobytes()
                            
                            # Poner en queue (bloquea si está lleno - backpressure natural)
                            audio_queue.put((audio_bytes, len(audio_chunk)))
                            logger.info(f"🧵 Producer: Chunk {chunk_num} generado y encolado ({len(audio_chunk)} samples)")
                    
                    # Señal de finalización
                    audio_queue.put(None)
                    generation_complete.set()
                    
                except Exception as e:
                    logger.error(f"🧵 Producer ERROR: {e}")
                    generation_error.append(str(e))
                    audio_queue.put(None)
                    generation_complete.set()
            
            # Iniciar thread de generación
            producer = threading.Thread(target=producer_thread, name="AudioProducer", daemon=True)
            producer.start()
            logger.info(f"🚀 Producer thread lanzado - generando en paralelo")
            
            # Consumer (este thread): ENVIAR audio mientras se genera
            chunk_count = 0
            total_samples = 0
            
            try:
                while True:
                    # Obtener chunk del queue (bloquea hasta que haya datos)
                    try:
                        item = audio_queue.get(timeout=30)  # 30s timeout
                    except queue.Empty:
                        logger.error("⚠️ Consumer: Queue timeout (30s sin datos)")
                        break
                    
                    # None = señal de fin
                    if item is None:
                        logger.info(f"🏁 Consumer: Señal de FIN recibida")
                        break
                    
                    audio_bytes, num_samples = item
                    chunk_count += 1
                    total_samples += num_samples
                    
                    # ENVIAR chunk inmediatamente (I/O - no bloquea CPU)
                    yield audio_bytes
                    logger.info(f"📤 Consumer: Chunk {chunk_count} ENVIADO ({num_samples} samples = {num_samples/sample_rate:.2f}s)")
                
                # Esperar a que termine la generación
                producer.join(timeout=5)
                
                elapsed = time.time() - start_time
                duration = total_samples / sample_rate
                
                if generation_error:
                    logger.error(f"❌ Streaming con errores: {generation_error[0]}")
                else:
                    logger.info(f"✅ Streaming COMPLETO: {chunk_count} chunks, {duration:.2f}s audio en {elapsed:.2f}s, ratio: {duration/elapsed:.2f}x")
                
            except GeneratorExit:
                logger.warning("⚠️ Cliente cerró conexión - cancelando generación")
                generation_complete.set()  # Señalar al producer que pare
            
        return Response(
            stream_with_context(generate()),
            mimetype='application/octet-stream',
            headers={
                'Cache-Control': 'no-cache',
                'X-Accel-Buffering': 'no',
                'X-Sample-Rate': '24000',
                'X-Channels': '1',
                'X-Bit-Depth': '16'
            }
        )
        
    except Exception as e:
        logger.error(f"Error in stream_audio: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    print("\n" + "="*70)
    print("  🎙️  KOKORO TTS - Interfaz Web")
    print("="*70)
    print(f"\n✓ Servidor iniciado")
    print(f"✓ Abre tu navegador en: http://localhost:8080")
    print(f"✓ Presiona Ctrl+C para detener\n")
    
    app.run(host='0.0.0.0', port=8080, debug=False)
