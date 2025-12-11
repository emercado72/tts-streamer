# 🚀 TTS Streamer - Publication Commands

## Quick Publish (Copy & Paste)

```bash
# 1. Navigate to project directory
cd /Users/EusebioMercado_1/Kokoro-TTS-Local

# 2. Rename main README (IMPORTANT!)
mv README_TTS_STREAMER.md README.md
mv README.md README_OLD.md  # Backup old README

# 3. Initialize git (if not already done)
git init

# 4. Add all files
git add .

# 5. Create initial commit
git commit -m "Initial commit: TTS Streamer v1.0.0

Real-time Text-to-Speech streaming application with PDF reader support.

Features:
- Real-time audio streaming with progressive chunk delivery
- PDF reader with intelligent paragraph segmentation and navigation
- Session persistence with localStorage progress tracking
- Modern web interface with minimalist SVG-based controls
- 54 voices across 8 languages (English, Spanish, French, German, etc.)
- Adjustable speed control (0.5x-2.0x)
- Adaptive buffering for smooth playback
- CPU-optimized, no GPU required

Technical Stack:
- Backend: Python/Flask with streaming endpoints
- Frontend: Vanilla JavaScript with Web Audio API
- PDF: pdf.js integration
- TTS Engine: Kokoro-82M by hexgrad

Attribution:
- TTS Engine: Kokoro-82M by hexgrad (Apache 2.0)
- Base Implementation: Kokoro-TTS-Local by PierrunoYT (Apache 2.0)
- Streaming & UI: Eusebio Mercado (Apache 2.0)

Author: Eusebio Mercado
License: Apache 2.0
Repository: https://github.com/emercado72/tts-streamer"

# 6. Add GitHub remote
git remote add origin https://github.com/emercado72/tts-streamer.git

# 7. Rename branch to main
git branch -M main

# 8. Push to GitHub
git push -u origin main

# 9. Create and push first tag
git tag -a v1.0.0 -m "TTS Streamer v1.0.0 - Initial Release"
git push origin v1.0.0
```

## If Repository Already Exists

```bash
# If you already have commits, force push (CAUTION!)
git push -u origin main --force

# Or if you want to keep existing remote history
git pull origin main --allow-unrelated-histories
git push -u origin main
```

## Verify Before Publishing

```bash
# Check git status
git status

# Check what files will be committed
git ls-files

# Check what files are ignored
git status --ignored

# View last commit
git log -1

# Check remote URL
git remote -v
```

## After Publishing - Create Release on GitHub

1. Go to: https://github.com/emercado72/tts-streamer/releases/new
2. Choose tag: `v1.0.0`
3. Release title: `TTS Streamer v1.0.0 - Initial Release`
4. Description:
```markdown
# TTS Streamer v1.0.0 🎉

First public release of TTS Streamer - a real-time text-to-speech streaming application with PDF reader support.

## 🎯 Features

- **Real-time Streaming**: Progressive audio delivery with no waiting
- **PDF Reader**: Load and read entire PDF documents with smart paragraph detection
- **Session Persistence**: Resume reading exactly where you left off
- **Multi-language Support**: 54 voices across 8 languages
- **Speed Control**: Adjustable playback speed from 0.5x to 2.0x
- **CPU Optimized**: No GPU required, runs on any machine
- **Modern UI**: Clean, responsive interface with intuitive controls

## 🚀 Quick Start

```bash
# Install
git clone https://github.com/emercado72/tts-streamer.git
cd tts-streamer
bash install.sh

# Run
source venv/bin/activate
python web_interface.py

# Open browser
open http://localhost:8080
```

## 📦 What's Included

- Real-time audio streaming engine
- PDF reader with intelligent segmentation
- Web interface with playback controls
- 54 pre-trained voices
- Session management and progress tracking
- Comprehensive documentation

## 🙏 Acknowledgments

Built on the powerful [Kokoro-82M](https://github.com/hexgrad/kokoro) TTS engine by hexgrad.

## 📄 License

Apache 2.0 - See LICENSE file for details.

## 🐛 Known Issues

See [Issues](https://github.com/emercado72/tts-streamer/issues) for current bug reports and feature requests.

---

**Full Changelog**: Initial release
```

5. Click "Publish release"

## Update GitHub Repository Settings

```bash
# After creating the repository on GitHub, configure:

1. Repository Settings → General
   - Description: "Real-time Text-to-Speech streaming with PDF reader, powered by Kokoro-82M"
   - Website: (leave blank or add if you deploy)
   - Topics: tts, text-to-speech, speech-synthesis, pdf-reader, kokoro, 
             streaming, flask, python, real-time, audio-streaming

2. Repository Settings → Features
   - ✅ Issues
   - ✅ Discussions (optional)
   - ✅ Wiki (optional)
   - ❌ Projects (optional)

3. Repository Settings → Security
   - ✅ Enable Dependabot alerts
   - ✅ Enable Dependabot security updates
```

## Troubleshooting

### If push fails with authentication error:
```bash
# Use Personal Access Token
# 1. Go to GitHub → Settings → Developer settings → Personal access tokens
# 2. Generate new token with 'repo' scope
# 3. Use token as password when pushing

# Or configure SSH
ssh-keygen -t ed25519 -C "your_email@example.com"
# Add SSH key to GitHub account
git remote set-url origin git@github.com:emercado72/tts-streamer.git
```

### If files are too large:
```bash
# Check file sizes
find . -type f -size +50M

# If models/voices are committed by mistake:
git rm -r --cached voices/
git rm -r --cached models/
git commit -m "Remove large model files"
```

### If .gitignore not working:
```bash
# Clear git cache
git rm -r --cached .
git add .
git commit -m "Fix .gitignore"
```

## Post-Publication Checklist

- [ ] Repository created on GitHub
- [ ] Code pushed successfully
- [ ] README displays correctly
- [ ] LICENSE file visible
- [ ] Topics/tags added
- [ ] Issues enabled
- [ ] First release created (v1.0.0)
- [ ] Repository description set
- [ ] Test clone and installation on fresh machine
- [ ] Share on social media
- [ ] Post in relevant communities
- [ ] Star the Kokoro repository (give credit!)

## Social Media Announcement Template

```
🎉 Just released TTS Streamer v1.0.0!

Real-time text-to-speech with PDF reader support:
✨ Stream audio as it's generated
📄 Read PDFs with smart paragraph detection  
🌍 54 voices in 8 languages
💻 Runs on CPU (no GPU needed)

Built on Kokoro-82M TTS engine
100% open source (Apache 2.0)

https://github.com/emercado72/tts-streamer

#OpenSource #TTS #Python #MachineLearning #SpeechSynthesis
```

---

**You're all set!** 🚀

Run the commands above to publish your project to GitHub.
