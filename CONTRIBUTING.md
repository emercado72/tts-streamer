# Contributing to TTS Streamer

First off, thank you for considering contributing to TTS Streamer! It's people like you that make TTS Streamer such a great tool.

## Code of Conduct

This project and everyone participating in it is governed by respect and professionalism. By participating, you are expected to uphold this code.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues as you might find that you don't need to create one. When you are creating a bug report, please include as many details as possible:

* **Use a clear and descriptive title**
* **Describe the exact steps which reproduce the problem**
* **Provide specific examples to demonstrate the steps**
* **Describe the behavior you observed after following the steps**
* **Explain which behavior you expected to see instead and why**
* **Include screenshots if relevant**
* **Include your environment details** (OS, Python version, browser)

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, please include:

* **Use a clear and descriptive title**
* **Provide a detailed description of the suggested enhancement**
* **Provide specific examples to demonstrate the use case**
* **Describe the current behavior and explain the desired behavior**
* **Explain why this enhancement would be useful**

### Pull Requests

* Fill in the required template
* Follow the Python style guide (PEP 8)
* Include tests when adding new features
* Update documentation when changing functionality
* End all files with a newline
* Avoid platform-dependent code

## Development Setup

1. **Fork the repository** on GitHub

2. **Clone your fork locally:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/tts-streamer.git
   cd tts-streamer
   ```

3. **Create a branch for your changes:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Make your changes and test them:**
   ```bash
   python web_interface.py
   # Test in browser at http://localhost:8080
   ```

6. **Commit your changes:**
   ```bash
   git add .
   git commit -m "Add some feature"
   ```

7. **Push to your fork:**
   ```bash
   git push origin feature/your-feature-name
   ```

8. **Submit a pull request** through GitHub

## Development Guidelines

### Python Code Style

* Follow PEP 8 style guide
* Use meaningful variable and function names
* Add docstrings to functions and classes
* Keep functions focused and small
* Add type hints where possible

### JavaScript Code Style

* Use ES6+ features
* Use `const` and `let` instead of `var`
* Use meaningful variable names
* Add comments for complex logic
* Keep functions focused and small

### Commit Messages

* Use the present tense ("Add feature" not "Added feature")
* Use the imperative mood ("Move cursor to..." not "Moves cursor to...")
* Limit the first line to 72 characters or less
* Reference issues and pull requests after the first line

Example:
```
Add PDF bookmark navigation feature

- Implement bookmark extraction from PDF
- Add navigation controls for bookmarks
- Update UI to show bookmark hierarchy

Fixes #123
```

### Testing

* Test your changes with multiple voices
* Test with different file formats (text, PDF)
* Test on different browsers (Chrome, Firefox, Safari)
* Test playback controls (play, pause, stop, rewind)
* Test speed control functionality
* Verify progress persistence works correctly

## Project Structure

```
tts-streamer/
├── web_interface.py      # Main Flask app with embedded frontend
├── models.py             # TTS model and speech generation
├── config.py             # Configuration management
├── dependency_checker.py # Dependency validation
├── requirements.txt      # Python dependencies
├── voices/               # Downloaded voice models (auto-created)
├── audio/                # Generated audio files (auto-created)
├── README_TTS_STREAMER.md # Main documentation
├── NOTICE                # Attribution file
├── LICENSE               # Apache 2.0 license
└── CONTRIBUTING.md       # This file
```

## Areas for Contribution

### High Priority
- [ ] Browser extension for reading web pages
- [ ] Playlist support for multiple documents
- [ ] Docker containerization
- [ ] Comprehensive test suite
- [ ] API documentation

### Medium Priority
- [ ] Mobile app version
- [ ] Voice cloning capabilities
- [ ] Cloud deployment templates
- [ ] Performance optimizations
- [ ] Accessibility improvements

### Low Priority
- [ ] Theme customization
- [ ] Additional language support
- [ ] Audio export in multiple formats
- [ ] Keyboard shortcuts
- [ ] Advanced PDF features (tables, images)

## Attribution

When contributing significant features or improvements, feel free to add your name to the contributors list in the README.

## Questions?

Feel free to open an issue with the "question" label, or reach out through:
* GitHub Issues: https://github.com/emercado72/tts-streamer/issues
* GitHub Discussions: https://github.com/emercado72/tts-streamer/discussions

## License

By contributing, you agree that your contributions will be licensed under the Apache License 2.0, the same license as the project.

Thank you for contributing to TTS Streamer! 🎉
