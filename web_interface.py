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
    <title>MrRobot TTS - Text to Speech</title>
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
    </style>
</head>
<body>
    <div class="container">
        <h1>🎙️ MrRobot TTS</h1>
        <p class="subtitle">Convierte texto a voz de alta calidad</p>
        
        <div class="info-box">
            <strong>✓ Sistema funcionando en tu MacBook Pro</strong><br>
            <span class="voice-info">{{ voices|length }} voces disponibles en 8 idiomas</span><br>
            <span style="display: inline-block; margin-top: 8px; padding: 6px 12px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 5px; font-weight: 600; font-size: 0.9em;">
                💻 Hardware: {{ device_name }}
            </span>
        </div>
        
        <form id="ttsForm">
            <div class="form-group">
                <label for="text">Texto a convertir:</label>
                <textarea id="text" name="text" placeholder="Welcome to Mr Robot Text to Speech. This is running locally in your computer." required>Welcome to Mr Robot Text to Speech. This is running locally in your computer.</textarea>
            </div>
            
            <div class="form-group" style="display: flex; gap: 15px; align-items: flex-end;">
                <div style="flex: 1;">
                    <label for="language">Idioma:</label>
                    <select id="language" name="language" required>
                        <option value="a" selected>English</option>
                        <option value="e">Español</option>
                    </select>
                </div>
                <div style="flex: 2;">
                    <label for="voice">Selecciona una voz:</label>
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
            
            <div class="form-group">
                <label for="bufferSize">Buffer de Streaming (segundos): <span id="bufferValue">0.5</span>s</label>
                <input type="range" id="bufferSize" min="0.5" max="8.0" step="0.5" value="0.5" style="width: 100%; cursor: pointer;">
                <p style="font-size: 0.9em; color: #666; margin-top: 5px;">Buffer más grande = menos interrupciones pero más latencia inicial</p>
            </div>
            
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 15px;">
                <button type="submit" id="generateBtn">🎵 Generar Audio</button>
                <button type="button" id="streamBtn" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">▶️ Start Streaming</button>
            </div>
        </form>
        
        <div class="loading" id="loading">
            <div class="spinner"></div>
            <p style="margin-top: 15px; color: #667eea;" id="loadingText">Generando audio...</p>
        </div>
        
        <div id="timer" style="display: none; text-align: center; padding: 15px; background: #fff3cd; border-radius: 10px; margin-top: 20px;">
            <strong>⏱️ Tiempo de generación:</strong> <span id="timerValue">0.00</span>s
        </div>
        
        <div id="result"></div>
    </div>
    
    <script>
        let startTime = null;
        let timerInterval = null;
        let currentAudioContext = null;
        let currentReader = null;
        
        // Actualizar el valor del buffer cuando cambia el slider
        document.getElementById('bufferSize').addEventListener('input', (e) => {
            const bufferValueEl = document.getElementById('bufferValue');
            if (bufferValueEl) {
                bufferValueEl.textContent = e.target.value;
            }
        });
        
        // Filtrar voces por idioma seleccionado
        const languageSelect = document.getElementById('language');
        const voiceSelect = document.getElementById('voice');

        function filterVoicesByLanguage(lang) {
            const options = Array.from(voiceSelect.options);
            let firstVisible = null;
            options.forEach(opt => {
                const optLang = opt.dataset.lang;
                const visible = !optLang || optLang === lang; // show if matches or unset
                opt.hidden = !visible;
                if (visible && !firstVisible) firstVisible = opt;
            });
            if (firstVisible) {
                voiceSelect.value = firstVisible.value;
            }
        }

        languageSelect.addEventListener('change', () => {
            filterVoicesByLanguage(languageSelect.value);
        });

        // Initial filter on load
        filterVoicesByLanguage(languageSelect.value);

        // Timer liviano (actualiza cada 200ms con chequeo de null)
        function updateTimer() {
            if (!startTime) return;
            const elapsed = (Date.now() - startTime) / 1000;
            const timerValueEl = document.getElementById('timerValue');
            if (timerValueEl) {
                timerValueEl.textContent = elapsed.toFixed(2);
            }
        }
        function startTimer() {
            startTime = Date.now();
            const timerEl = document.getElementById('timer');
            if (timerEl) timerEl.style.display = 'block';
            if (timerInterval) {
                clearInterval(timerInterval);
            }
            timerInterval = setInterval(updateTimer, 200); // 5 Hz para ser liviano
        }
        function stopTimer() {
            if (timerInterval) {
                clearInterval(timerInterval);
                timerInterval = null;
            }
            updateTimer();
        }
        
        // Modo 1: Generar Audio Completo (sin streaming)
        document.getElementById('ttsForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const text = document.getElementById('text').value;
            const voice = document.getElementById('voice').value;
            const language = document.getElementById('language').value;
            const resultDiv = document.getElementById('result');
            const loadingDiv = document.getElementById('loading');
            const loadingText = document.getElementById('loadingText');
            const generateBtn = document.getElementById('generateBtn');
            const streamBtn = document.getElementById('streamBtn');
            
            // Mostrar loading (con verificación por si el elemento no existe)
            if (loadingText) loadingText.textContent = 'Generando audio completo...';
            if (loadingDiv) loadingDiv.style.display = 'block';
            resultDiv.style.display = 'none';
            generateBtn.disabled = true;
            streamBtn.disabled = true;
            startTimer();
            
            try {
                const response = await fetch('/generate', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ text, voice, language })
                });
                
                const data = await response.json();
                
                stopTimer();
                loadingDiv.style.display = 'none';
                resultDiv.style.display = 'block';
                generateBtn.disabled = false;
                streamBtn.disabled = false;
                
                if (data.success) {
                    resultDiv.className = 'success';
                    const genTime = (Date.now() - startTime) / 1000;
                    resultDiv.innerHTML = `
                        <h3>✅ Audio generado exitosamente</h3>
                        <p><strong>Duración del audio:</strong> ${data.duration} segundos</p>
                        <p><strong>Tiempo de generación:</strong> ${genTime.toFixed(2)} segundos</p>
                        <audio controls autoplay>
                            <source src="/audio/${data.filename}" type="audio/wav">
                        </audio>
                        <p style="margin-top: 10px; color: #666;">
                            <a href="/audio/${data.filename}" download style="color: #667eea;">Descargar audio</a>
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
        
        // Modo 2: Streaming con Buffer
        document.getElementById('streamBtn').addEventListener('click', async () => {
            const text = document.getElementById('text').value;
            const voice = document.getElementById('voice').value;
            const language = document.getElementById('language').value;
            const resultDiv = document.getElementById('result');
            const loadingDiv = document.getElementById('loading');
            const loadingText = document.getElementById('loadingText');
            const generateBtn = document.getElementById('generateBtn');
            const streamBtn = document.getElementById('streamBtn');
            const bufferSize = parseFloat(document.getElementById('bufferSize').value);
            
            if (!text) {
                alert('Por favor ingresa un texto');
                return;
            }
            
            // Limpiar recursos anteriores de forma segura (no bloqueante)
            if (currentAudioContext) {
                const oldContext = currentAudioContext;
                currentAudioContext = null;
                // Close async sin await para no bloquear
                if (oldContext.state !== 'closed') {
                    oldContext.close().catch(e => console.log('Error cerrando contexto anterior:', e));
                }
            }
            
            if (currentReader) {
                const oldReader = currentReader;
                currentReader = null;
                oldReader.cancel().catch(e => console.log('Error cancelando reader anterior:', e));
            }
            
            // Mostrar loading (con verificación por si el elemento no existe)
            if (loadingText) loadingText.textContent = 'Generando audio con streaming...';
            if (loadingDiv) loadingDiv.style.display = 'block';
            resultDiv.style.display = 'none';
            generateBtn.disabled = true;
            streamBtn.disabled = true;
            startTimer();
            
            try {
                const response = await fetch('/stream', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ text, voice, language })
                });
                
                if (!response.ok) {
                    throw new Error('Error en streaming');
                }
                
                // TRUE STREAMING: Usar AudioContext para reproducir PCM raw en tiempo real
                const audioContext = new (window.AudioContext || window.webkitAudioContext)();
                currentAudioContext = audioContext;
                const sampleRate = 24000;
                const chunkSamples = Math.floor(sampleRate * 0.5); // 0.5s per chunk
                let scheduledTime = audioContext.currentTime;
                let totalSamples = 0;
                let chunkCount = 0;
                let receivedChunks = 0;
                const minBufferSeconds = bufferSize;
                const minChunksBeforePlay = Math.max(1, Math.ceil(bufferSize / 2));
                let playbackStarted = false;
                let audioBuffer = [];
                
                // Leer el stream y reproducir en tiempo real
                const reader = response.body.getReader();
                currentReader = reader;
                
                function playChunk(samples) {
                    if (samples.length === 0 || audioContext.state === 'closed') return;
                    
                    try {
                        const float32Data = new Float32Array(samples.length);
                        for (let i = 0; i < samples.length; i++) {
                            float32Data[i] = samples[i] / 32768.0;
                        }
                        
                        const buffer = audioContext.createBuffer(1, samples.length, sampleRate);
                        buffer.getChannelData(0).set(float32Data);
                        
                        const source = audioContext.createBufferSource();
                        source.buffer = buffer;
                        source.connect(audioContext.destination);
                        
                        const now = audioContext.currentTime;
                        if (scheduledTime < now) {
                            scheduledTime = now;
                        }
                        
                        source.start(scheduledTime);
                        scheduledTime += buffer.duration;
                        chunkCount++;
                    } catch (e) {
                        console.error('Error en playChunk:', e);
                    }
                }

                // Drain as many buffered chunks as possible without waiting for the next network read
                function scheduleFromBuffer() {
                    if (!playbackStarted) return;
                    while (audioBuffer.length >= chunkSamples && audioContext.state !== 'closed') {
                        const chunk = audioBuffer.splice(0, chunkSamples);
                        playChunk(chunk);
                    }
                }
                
                try {
                    while (true) {
                        const { done, value } = await reader.read();
                        
                        if (done) {
                            // Reproducir TODO el audio restante en el buffer
                            while (audioBuffer.length > 0) {
                                const remaining = audioBuffer.length;
                                const chunkSize = Math.min(remaining, Math.floor(sampleRate * 0.5));
                                const chunk = audioBuffer.splice(0, chunkSize);
                                playChunk(chunk);
                            }
                            
                            stopTimer();
                            const genTime = (Date.now() - startTime) / 1000;
                            const duration = totalSamples / sampleRate;
                            
                            loadingDiv.style.display = 'none';
                            resultDiv.style.display = 'block';
                            resultDiv.className = 'success';
                            resultDiv.innerHTML = `
                                <h3>✅ Streaming completado</h3>
                                <p><strong>Chunks recibidos:</strong> ${chunkCount}</p>
                                <p><strong>Duración:</strong> ${duration.toFixed(2)}s</p>
                                <p><strong>Tiempo de generación:</strong> ${genTime.toFixed(2)}s</p>
                                <p><strong>Ratio:</strong> ${(duration/genTime).toFixed(2)}x tiempo real</p>
                                <p><strong>Buffer usado:</strong> ${bufferSize}s</p>
                            `;
                            
                            // Re-habilitar botones inmediatamente
                            generateBtn.disabled = false;
                            streamBtn.disabled = false;
                            
                            // Limpiar referencias
                            currentReader = null;
                            
                            // Cerrar AudioContext DESPUÉS de que termine el último chunk
                            // scheduledTime indica cuándo terminará el último audio programado
                            const now = audioContext.currentTime;
                            const timeUntilEnd = (scheduledTime - now) * 1000; // Convert to ms
                            const closeDelay = Math.max(timeUntilEnd + 500, 1000); // +500ms buffer
                            
                            console.log(`🎵 Audio will finish in ${(timeUntilEnd/1000).toFixed(2)}s, closing context in ${(closeDelay/1000).toFixed(2)}s`);
                            
                            setTimeout(() => {
                                if (currentAudioContext === audioContext) {
                                    audioContext.close();
                                    currentAudioContext = null;
                                    console.log('✅ AudioContext cerrado después de reproducción completa');
                                }
                            }, closeDelay);
                            
                            break;
                        }
                        
                        // Convertir bytes a Int16Array
                        const int16Data = new Int16Array(value.buffer, value.byteOffset, value.length / 2);
                        
                        // Agregar al buffer
                        for (let i = 0; i < int16Data.length; i++) {
                            audioBuffer.push(int16Data[i]);
                        }
                        
                        totalSamples += int16Data.length;
                        receivedChunks++;
                        
                        // Mostrar progreso de buffering
                        if (!playbackStarted) {
                            const bufferProgress = (audioBuffer.length / (sampleRate * minBufferSeconds) * 100).toFixed(0);
                            loadingDiv.innerHTML = `
                                <div class="spinner"></div>
                                <p>🎵 Buffering... ${bufferProgress}% (${receivedChunks} chunks recibidos)</p>
                            `;
                        }
                        
                        // Empezar reproducción cuando tengamos suficiente buffer
                        const minBufferSamples = sampleRate * minBufferSeconds;
                        const hasEnoughBuffer = audioBuffer.length >= minBufferSamples;
                        const hasEnoughChunks = receivedChunks >= minChunksBeforePlay;
                        
                        if (!playbackStarted && hasEnoughBuffer && hasEnoughChunks) {
                            playbackStarted = true;
                            scheduledTime = audioContext.currentTime;
                            
                            loadingDiv.style.display = 'none';
                            resultDiv.style.display = 'block';
                            resultDiv.className = 'success';
                            resultDiv.innerHTML = `
                                <h3>▶️ Reproduciendo (streaming en tiempo real)</h3>
                                <p>🎵 Buffer: ${bufferSize}s | Chunks: ${receivedChunks}</p>
                                <p style="font-size: 0.9em; color: #666;">Generando y reproduciendo simultáneamente...</p>
                            `;

                            // Immediately schedule all buffered audio so the first seconds play smoothly
                            scheduleFromBuffer();
                        }
                        
                        // Keep draining buffered chunks so playback stays ahead of incoming data
                        scheduleFromBuffer();
                    }
                } catch (error) {
                    console.error('Error en streaming:', error);
                    stopTimer();
                    loadingDiv.style.display = 'none';
                    resultDiv.style.display = 'block';
                    resultDiv.className = 'error';
                    resultDiv.innerHTML = `<h3>❌ Error</h3><p>${error.message}</p>`;
                    
                    // Limpieza sin await (no bloquear)
                    if (currentReader === reader) {
                        reader.cancel().catch(e => console.log('Error cancelando reader:', e));
                        currentReader = null;
                    }
                    if (currentAudioContext === audioContext) {
                        audioContext.close().catch(e => console.log('Error cerrando AudioContext:', e));
                        currentAudioContext = null;
                    }
                    
                    // Re-habilitar botones INMEDIATAMENTE
                    generateBtn.disabled = false;
                    streamBtn.disabled = false;
                }
                
            } catch (error) {
                console.error('Error outer:', error);
                stopTimer();
                loadingDiv.style.display = 'none';
                resultDiv.style.display = 'block';
                resultDiv.className = 'error';
                resultDiv.innerHTML = `<h3>❌ Error</h3><p>${error.message}</p>`;
                
                // Limpieza sin await (no bloquear)
                if (currentReader) {
                    currentReader.cancel().catch(e => console.log('Error cancelando reader:', e));
                    currentReader = null;
                }
                if (currentAudioContext) {
                    currentAudioContext.close().catch(e => console.log('Error cerrando AudioContext:', e));
                    currentAudioContext = null;
                }
                
                // Re-habilitar botones INMEDIATAMENTE
                generateBtn.disabled = false;
                streamBtn.disabled = false;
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
        logger.info(f"🌍 IDIOMA SELECCIONADO: {data.get('language')} -> Lang code: {lang_code} (voz: {voice})")
        
        # Obtener o crear el modelo correcto según el idioma
        model = get_model(lang_code if lang_code else 'a')

        audio, phonemes = generate_speech(
            model=model,
            text=text,
            voice=voice,
            lang=lang_code,
            device=DEVICE,
            speed=1.0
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
            
            logger.info(f"🔥 MULTI-THREADED Streaming: Thread 1=Generación, Thread 2=Streaming")
            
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
                        speed=1.0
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
