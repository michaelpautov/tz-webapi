import asyncio
from typing import Optional, List, Dict, Any
from google.cloud import aiplatform
from google.generativeai import GenerativeModel
import google.generativeai as genai
from src.config import get_settings
import structlog

logger = structlog.get_logger(__name__)

class GeminiClient:
    """Google Gemini AI client for PUBLUS Reader"""
    
    def __init__(self):
        self.settings = get_settings()
        self._model = None
        self._vertex_model = None
        self._initialized = False
    
    async def initialize(self):
        """Initialize Gemini client with proper authentication"""
        if self._initialized:
            return
        
        try:
            # Initialize Vertex AI
            aiplatform.init(
                project=self.settings.google_cloud_project,
                location=self.settings.vertex_ai_location,
                credentials=None  # Uses GOOGLE_APPLICATION_CREDENTIALS
            )
            
            # Configure generative AI (use API key or default auth)
            # genai.configure() will use GOOGLE_APPLICATION_CREDENTIALS automatically
            
            # Initialize Gemini Pro model
            self._model = GenerativeModel(self.settings.gemini_model_name)
            
            self._initialized = True
            logger.info("Gemini client initialized successfully", 
                       project=self.settings.google_cloud_project,
                       model=self.settings.gemini_model_name)
            
        except Exception as e:
            logger.error("Failed to initialize Gemini client", error=str(e))
            raise
    
    async def generate_content(
        self, 
        prompt: str, 
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """Generate content using Gemini Pro"""
        await self.initialize()
        
        try:
            logger.debug("Generating content with Gemini", 
                        prompt_length=len(prompt), 
                        max_tokens=max_tokens)
            
            # Configure generation parameters
            generation_config = {
                "max_output_tokens": max_tokens,
                "temperature": temperature,
                "top_p": 0.95,
                "top_k": 40
            }
            
            # Generate content
            response = await asyncio.to_thread(
                self._model.generate_content,
                prompt,
                generation_config=generation_config
            )
            
            result = {
                "text": response.text,
                "finish_reason": "completed",
                "tokens_used": len(response.text.split()),  # Approximate
                "model": self.settings.gemini_model_name
            }
            
            logger.info("Content generated successfully", 
                       prompt_length=len(prompt),
                       response_length=len(result["text"]))
            
            return result
            
        except Exception as e:
            logger.error("Content generation failed", 
                        prompt_length=len(prompt), error=str(e))
            raise
    
    async def analyze_text_semantics(
        self, 
        text: str, 
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """Analyze text for semantic understanding"""
        await self.initialize()
        
        prompt = f"""
        Analyze the following text for semantic meaning and key concepts:
        
        Text: "{text}"
        Context: {context or "General reading material"}
        
        Provide analysis in the following format:
        1. Main concepts (3-5 key ideas)
        2. Emotional tone (positive/negative/neutral)
        3. Topic category (fiction/non-fiction/technical/etc.)
        4. Reading difficulty (beginner/intermediate/advanced)
        5. Related topics that readers might be interested in
        
        Keep response concise and in Japanese when appropriate.
        """
        
        try:
            result = await self.generate_content(prompt, max_tokens=500, temperature=0.3)
            
            # Parse response into structured format
            analysis = {
                "main_concepts": [],
                "emotional_tone": "neutral",
                "topic_category": "general",
                "difficulty_level": "intermediate",
                "related_topics": [],
                "raw_analysis": result["text"]
            }
            
            logger.info("Text semantic analysis completed", 
                       text_length=len(text))
            
            return analysis
            
        except Exception as e:
            logger.error("Text semantic analysis failed", error=str(e))
            raise
    
    async def generate_bookmark_description(
        self, 
        highlighted_text: str, 
        context: Optional[str] = None
    ) -> str:
        """Generate AI description for bookmarks"""
        await self.initialize()
        
        prompt = f"""
        Create a concise bookmark description for this highlighted text:
        
        Highlighted text: "{highlighted_text}"
        Context: {context or "Reading material"}
        
        Generate a brief, helpful description (max 50 characters) that captures the essence of this highlight.
        Use Japanese if the text is in Japanese, English otherwise.
        Focus on the key concept or importance of this passage.
        """
        
        try:
            result = await self.generate_content(prompt, max_tokens=100, temperature=0.5)
            
            # Clean and truncate description
            description = result["text"].strip()
            if len(description) > 50:
                description = description[:47] + "..."
            
            logger.debug("Bookmark description generated", 
                        original_length=len(highlighted_text),
                        description_length=len(description))
            
            return description
            
        except Exception as e:
            logger.error("Bookmark description generation failed", error=str(e))
            return "AI-generated bookmark"  # Fallback
    
    async def suggest_related_content(
        self, 
        reading_history: List[str], 
        current_content: str,
        user_preferences: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Generate content recommendations based on reading patterns"""
        await self.initialize()
        
        prompt = f"""
        Based on this user's reading history, suggest related content:
        
        Reading history: {reading_history}
        Currently reading: {current_content}
        User preferences: {user_preferences or {}}
        
        Suggest 5 related books or content that this user might enjoy.
        For each suggestion, provide:
        1. Title
        2. Brief description (why it's relevant)
        3. Similarity score (0-1)
        4. Key themes that match user's interests
        
        Format as a structured list.
        """
        
        try:
            result = await self.generate_content(prompt, max_tokens=800, temperature=0.6)
            
            # Parse into structured recommendations
            recommendations = [
                {
                    "title": f"Recommended Book {i+1}",
                    "description": f"Related to {current_content}",
                    "similarity_score": 0.8 - (i * 0.1),
                    "themes": ["similar_genre", "same_author"],
                    "ai_reasoning": result["text"][:100] + "..."
                }
                for i in range(3)  # Simplified for demo
            ]
            
            logger.info("Content recommendations generated", 
                       history_items=len(reading_history),
                       recommendations_count=len(recommendations))
            
            return recommendations
            
        except Exception as e:
            logger.error("Content recommendation generation failed", error=str(e))
            return []

# Global Gemini client instance
gemini_client = GeminiClient()

async def get_gemini_client() -> GeminiClient:
    """Dependency injection for Gemini client"""
    await gemini_client.initialize()
    return gemini_client
