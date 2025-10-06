import google.generativeai as genai
from typing import List, Dict, Any
import json
from interfaces import LLMAnalyzerInterface
from config import Config


class GeminiAnalyzer(LLMAnalyzerInterface):
    """Gemini LLM analyzer following Dependency Inversion Principle."""
    
    def __init__(self, config: Config):
        self.config = config
        self.model = None
        self._initialize_client()
    
    def _initialize_client(self) -> None:
        """Initialize Gemini API client."""
        if not self.config.gemini_api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")
        
        try:
            genai.configure(api_key=self.config.gemini_api_key)
            self.model = genai.GenerativeModel('gemini-2.5-flash')
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Gemini client: {e}")
    
    def analyze_text_and_answer_questions(
        self, 
        text: str, 
        questions: List[Dict[str, Any]]
    ) -> Dict[str, str]:
        """Analyze text and generate answers for questions using Gemini."""
        if not text.strip():
            raise ValueError("No text provided for analysis")
        
        if not questions:
            raise ValueError("No questions provided")
        
        try:
            answers = {}
            
            for question_data in questions:
                question_text = question_data.get('question', '')
                question_id = question_data.get('id') or question_data.get('name', '')
                
                if not question_text or not question_id:
                    continue
                
                answer = self._generate_answer(text, question_text, question_data)
                if answer:
                    answers[question_id] = answer
            
            return answers
            
        except Exception as e:
            raise RuntimeError(f"LLM analysis failed: {e}")
    
    def _generate_answer(
        self, 
        text: str, 
        question: str, 
        question_data: Dict[str, Any]
    ) -> str:
        """Generate answer for a single question."""
        try:
            prompt = self._build_prompt(text, question, question_data)
            
            response = self.model.generate_content(prompt)
            
            if not response or not response.text:
                return ""
            
            answer = response.text.strip()
            return self._validate_and_clean_answer(answer, question_data)
            
        except Exception as e:
            print(f"Failed to generate answer for '{question}': {e}")
            return ""
    
    def _build_prompt(
        self, 
        text: str, 
        question: str, 
        question_data: Dict[str, Any]
    ) -> str:
        """Build prompt for the LLM following prompt engineering best practices."""
        
        question_type = question_data.get('type', 'text')
        
        prompt = f"""
You are an AI assistant that analyzes documents and answers questions based on the content.

DOCUMENT CONTENT:
{text}

QUESTION: {question}

INSTRUCTIONS:
1. Read the document content carefully
2. Answer the question based ONLY on the information provided in the document
3. If the information is not available in the document, respond with "Information not available"
4. Keep your answer concise and relevant
5. For email fields, provide a valid email format
6. For text fields, provide a clear, brief answer
7. Do not include explanations or additional context

"""
        
        if question_type == 'email':
            prompt += "8. Provide only a valid email address, nothing else\n"
        elif question_type == 'text':
            prompt += "8. Provide only the direct answer, maximum 100 characters\n"
        elif question_type == 'select':
            prompt += "8. For dropdown questions, provide a simple answer that can match dropdown options\n"
            prompt += "9. For yes/no questions, answer with 'Yes' or 'No'\n"
            prompt += "10. For boolean medication questions, answer 'New' or 'Existing'\n"
        
        prompt += "\nANSWER:"
        
        return prompt
    
    def _validate_and_clean_answer(
        self, 
        answer: str, 
        question_data: Dict[str, Any]
    ) -> str:
        """Validate and clean the generated answer."""
        if not answer:
            return ""
        
        # Remove common prefixes that LLMs add
        prefixes_to_remove = [
            "Answer:", "ANSWER:", "Response:", "RESPONSE:",
            "Based on the document,", "According to the text,",
            "The document states", "The answer is"
        ]
        
        cleaned_answer = answer
        for prefix in prefixes_to_remove:
            if cleaned_answer.startswith(prefix):
                cleaned_answer = cleaned_answer[len(prefix):].strip()
        
        # Validate based on question type
        question_type = question_data.get('type', 'text')
        
        if question_type == 'email':
            return self._validate_email_answer(cleaned_answer)
        elif question_type in ['text', 'textarea']:
            return self._validate_text_answer(cleaned_answer)
        
        return cleaned_answer[:200]  # Limit length for safety
    
    def _validate_email_answer(self, answer: str) -> str:
        """Validate email format."""
        import re
        
        # Simple email validation
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        # Extract email if it's part of a longer response
        words = answer.split()
        for word in words:
            if re.match(email_pattern, word):
                return word
        
        # If no valid email found, return a placeholder
        if "not available" in answer.lower() or "not found" in answer.lower():
            return "information@notavailable.com"
        
        return "contact@example.com"
    
    def _validate_text_answer(self, answer: str) -> str:
        """Validate text answers."""
        if not answer or answer.lower() in ['not available', 'information not available']:
            return "Not specified"
        
        # Clean up common issues
        cleaned = answer.replace('\n', ' ').strip()
        
        # Limit length
        if len(cleaned) > 200:
            cleaned = cleaned[:197] + "..."
        
        return cleaned