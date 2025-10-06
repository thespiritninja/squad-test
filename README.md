# Squad Health Assessment: PDF Data Extraction & LLM Analysis

This project automates PDF data extraction from a directory and uses LLM analysis to answer form questions based on the extracted content.

## Architecture & Design Principles

The codebase follows SOLID principles and clean code practices:

## Project Structure

```
├── main.py                # Main orchestrator
├── config.py              # Configuration management
├── interfaces.py          # Abstract interfaces
├── web_driver.py          # Selenium web driver implementation
├── pdf_processor.py       # PDF text extraction using OCR
├── llm_analyzer.py        # Gemini LLM integration
├── requirements.txt       # Python dependencies
└── .env.example           # Environment variables template
```

## Prerequisites

1. **Python 3.8+**
2. **Tesseract OCR**: Install tesseract-ocr on your system
   - macOS: `brew install tesseract`
   - Ubuntu: `sudo apt-get install tesseract-ocr`
   - Windows: Download from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)
3. **Chrome Browser**: Required for Selenium
4. **Gemini API Key**: Get from [Google AI Studio](https://makersuite.google.com/app/apikey)

## Installation

1. Clone or download the project
2. Install UV for package managment and faster build times
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | less
   ```
   ### OR
   ```bash
   wget -qO- https://astral.sh/uv/install.sh | sh
   ```
3. Setup environment
   ```bash
   uv venv --python 3.11 test-env
   source test-env/bin/activate
   ```
4. Install dependencies:

   ```bash
   uv pip install -r requirements.txt
   ```

5. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env and add your GEMINI_API_KEY
   ```

## Usage

Run the main script:

```bash
python main.py
```

## Features

- **OCR Text Extraction**: High-quality text extraction using Tesseract
- **Dynamic Form Processing**: Automatically detects and processes form questions
- **LLM Analysis**: Uses Gemini AI for intelligent text analysis and answer generation
- **Robust Error Handling**: Comprehensive error handling and logging
- **Clean Architecture**: Modular, testable, and maintainable code structure

## Error Handling

The application includes comprehensive error handling for:

- Network connectivity issues
- PDF download failures
- OCR processing errors
- LLM API failures
- Form submission issues

## Logging

All operations are logged to:

- Console output (INFO level)
- Log file: `squad_assessment.log`

## Components

### WebDriverInterface

Handles all web automation tasks including navigation, PDF download, form extraction, and submission.

### PDFProcessorInterface

Converts PDF files to text using OCR technology with image preprocessing for better accuracy.

### LLMAnalyzerInterface

Integrates with Gemini AI to analyze extracted text and generate contextual answers for form questions.

### Config

Centralized configuration management with validation and environment variable support.

## Extensibility

The modular architecture allows easy extension:

- Add new PDF processors (e.g., PyPDF2, pdfplumber)
- Integrate different LLM providers (OpenAI, Claude, etc.)
- Support additional web drivers (Firefox, Safari)
- Implement new OCR engines

### Using [Browser-use](https://docs.browser-use.com/quickstart)

- As an additional method to solve this, leveraged browser-use
  - Browser-use enabled to solve the iframe challenge, Time fell short to work with the next step of actions to run to its completion
- Setup instructions:
  ```bash
  uv pip install browser-use
  uvx playwright install chromium --with-deps
  ```
- Create OR use the same `.env` file and add your `GEMINI_API_KEY`:
- Run the script:
  ```bash
  python agent.py
  ```
