# TTS Streamer

A real-time Text-to-Speech streaming application with PDF reader support, powered by Kokoro-82M TTS engine.

![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)
![Python](https://img.shields.io/badge/Python-3.9%2B-green.svg)
![Status](https://img.shields.io/badge/Status-Active-success.svg)

## 🎯 Overview

TTS Streamer is a web-based application that provides real-time text-to-speech streaming with advanced features including PDF reading, speed control, and session persistence. Built on top of the powerful [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) TTS engine by [hexgrad](https://github.com/hexgrad/kokoro), this project adds a complete streaming infrastructure and user-friendly interface for seamless audio playback.

### Key Features

- 🎙️ **Real-time Streaming**: Progressive audio streaming with minimal latency
- 📄 **PDF Reader**: Load and read PDF documents with automatic paragraph detection
- 🎚️ **Speed Control**: Adjustable playback speed from 0.5x to 2.0x
- 💾 **Session Persistence**: Resume reading from where you left off
- 🌍 **Multi-language Support**: 54 voices across 8 languages (English, Spanish, French, German, Italian, Portuguese, Hindi, Chinese, Japanese)
- 💻 **CPU Optimized**: Runs efficiently without GPU requirements
- 🎨 **Modern UI**: Clean, minimalist interface with intuitive controls
- ⏸️ **Playback Controls**: Play, pause, stop, and rewind functionality
- 📊 **Progress Tracking**: Visual paragraph highlighting and progress indicators

## 🚀 What's New in TTS Streamer

This project extends the original Kokoro-TTS-Local with:

### Original Contributions by [Eusebio Mercado](https://github.com/emercado72)

- **Real-time Audio Streaming Engine**
  - Progressive chunk-based audio delivery
  - Adaptive buffering system for smooth playback
  - AudioContext-based Web Audio API implementation
  
- **PDF Integration**
  - PDF.js integration for document parsing
  - Intelligent paragraph segmentation
  - Progress persistence across sessions
  
- **Enhanced Web Interface**
  - Responsive single-page application
  - Real-time playback status indicators
  - Document management controls
  - Minimalist SVG-based UI controls
  
- **Session Management**
  - localStorage-based progress tracking
  - Resume functionality for long documents
  - Multi-document support

## 🛠️ Installation

### Prerequisites

- Python 3.9 or higher
- FFmpeg (optional, for additional audio format support)
- espeak-ng (for phonemization)

### macOS Installation

```bash
# Clone the repository
git clone https://github.com/emercado72/tts-streamer.git
cd tts-streamer

# Install espeak-ng
brew install espeak

# Install Python dependencies
pip install -r requirements.txt

# Download required models (automatic on first run)
python web_interface.py
```

### Linux Installation

```bash
# Clone the repository
git clone https://github.com/emercado72/tts-streamer.git
cd tts-streamer

# Install espeak-ng
sudo apt-get install espeak-ng

# Install Python dependencies
pip install -r requirements.txt

# Start the server
python web_interface.py
```

### Windows Installation

```bash
# Clone the repository
git clone https://github.com/emercado72/tts-streamer.git
cd tts-streamer

# Install espeak-ng from GitHub releases
# Download from: https://github.com/espeak-ng/espeak-ng/releases

# Install Python dependencies
pip install -r requirements.txt

# Start the server
python web_interface.py
```

## 📖 Usage

### Starting the Server

```bash
python web_interface.py
```

The server will start on `http://localhost:8080`

### Basic Text-to-Speech

1. Enter or paste text in the text area
2. Select language and voice
3. Adjust speed if desired (0.5x - 2.0x)
4. Click "Start Streaming" for real-time playback
5. Or click "Generate Audio" to create a downloadable file

### Reading PDF Documents

1. Click the PDF icon to load a document
2. Wait for automatic paragraph detection
3. Click "Start Streaming" to begin reading
4. Use pause/resume controls as needed
5. Progress is automatically saved
6. Click the ✖️ button to remove PDF and return to text input

### Playback Controls

- **Play/Pause**: Toggle between playing and paused states
- **Stop**: Stop playback and reset
- **Rewind**: Go back 10 seconds
- **Speed Slider**: Adjust playback speed in real-time
- **Buffer Size**: Control latency vs. smoothness trade-off

## 🎨 Available Voices

### English (American)
- af_bella, af_sarah, af_nicole, af_jessica (Female)
- am_michael, am_adam (Male)

### English (British)
- bf_emma, bf_isabella (Female)
- bm_george, bm_lewis (Male)

### Spanish
- ef_dora (Female)
- em_alex, em_santa (Male)

### French
- ff_siwis (Female)

### Hindi
- hf_alpha, hf_beta (Female)
- hm_omega, hm_psi (Male)

### Italian
- if_sara (Female)
- im_nicola (Male)

### Portuguese (Brazilian)
- pf_dora (Female)
- pm_alex, pm_santa (Male)

### Chinese (Mandarin)
- 20+ voices available with `zm_` and `zf_` prefixes

### Japanese
- Multiple voices available with `jf_` and `jm_` prefixes

## 🏗️ Architecture

### Backend (Python/Flask)
- `web_interface.py`: Main Flask application with embedded HTML/CSS/JS
- `models.py`: TTS model management and speech generation
- `config.py`: Configuration management
- Streaming endpoint: `/stream` (POST)
- Generation endpoint: `/generate` (POST)

### Frontend (Vanilla JavaScript)
- AudioContext-based streaming playback
- pdf.js for PDF parsing
- localStorage for progress persistence
- Real-time UI updates

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for bugs and feature requests.

### Development Setup

```bash
# Clone and install
git clone https://github.com/emercado72/tts-streamer.git
cd tts-streamer
pip install -r requirements.txt

# Run in development mode
python web_interface.py
```

## 📜 License

This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

### Core TTS Engine
- **[Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M)** by [hexgrad](https://github.com/hexgrad/kokoro) - The powerful TTS engine that makes this possible (Apache 2.0 License)
- **[StyleTTS 2](https://github.com/yl4579/StyleTTS2)** by [@yl4579](https://huggingface.co/yl4579) - Architecture foundation for Kokoro

### Original Base Project
- **[Kokoro-TTS-Local](https://github.com/PierrunoYT/Kokoro-TTS-Local)** by [PierrunoYT](https://github.com/PierrunoYT) - Initial local implementation with web interface

### Streaming Implementation & UI
- **Streaming Engine, PDF Integration, and Enhanced UI** by [Eusebio Mercado](https://github.com/emercado72) - Real-time streaming infrastructure, PDF reader, session management, and modern web interface

### Libraries & Tools
- **[pdf.js](https://mozilla.github.io/pdf.js/)** by Mozilla - PDF parsing and rendering
- **[Flask](https://flask.palletsprojects.com/)** - Web framework
- **[PyTorch](https://pytorch.org/)** - Machine learning framework
- **[espeak-ng](https://github.com/espeak-ng/espeak-ng)** - Text-to-phoneme conversion

## 🐛 Known Issues

- Large PDFs may take a few seconds to parse
- Browser cache may require hard refresh (Cmd+Shift+R / Ctrl+Shift+F5) after server restarts
- MPS (Apple Silicon GPU) support is experimental

## 🔮 Roadmap

- [ ] Playlist support for multiple documents
- [ ] Voice cloning capabilities
- [ ] Browser extension for reading web pages
- [ ] Mobile app version
- [ ] Cloud deployment templates
- [ ] API documentation
- [ ] Docker containerization

## 💬 Support

- **Issues**: [GitHub Issues](https://github.com/emercado72/tts-streamer/issues)
- **Discussions**: [GitHub Discussions](https://github.com/emercado72/tts-streamer/discussions)
- **Kokoro Discord**: [https://discord.gg/QuGxSWBfQy](https://discord.gg/QuGxSWBfQy)

## 📊 Project Stats

- **54 Voices** across 8 languages
- **82M Parameters** in the TTS model
- **Runs on CPU** - No GPU required
- **Real-time Streaming** - Progressive audio delivery
- **Apache 2.0 Licensed** - Free for commercial use

## 🌟 Star History

If you find this project useful, please consider giving it a star! ⭐

---

**Built with ❤️ by [Eusebio Mercado](https://github.com/emercado72)**

**Powered by [Kokoro-82M](https://github.com/hexgrad/kokoro) TTS Engine**
