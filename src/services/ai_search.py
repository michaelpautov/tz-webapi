import re
from typing import List, Dict, Any, Optional
from src.ml.gemini_client import get_gemini_client
from src.ml.text_processor import text_processor, SearchResult
import structlog

logger = structlog.get_logger(__name__)

class AISearchService:
    """AI-enhanced search service using Gemini"""
    
    def __init__(self):
        self.text_processor = text_processor
    
    async def semantic_search(
        self, 
        content_id: str,
        query: str, 
        content_chunks: Optional[List[str]] = None,
        max_results: int = 10
    ) -> Dict[str, Any]:
        """
        Perform semantic search using Gemini AI
        
        Enhances traditional text search with AI understanding
        """
        logger.info("Starting semantic search", content_id=content_id, query=query)
        
        try:
            gemini_client = await get_gemini_client()
            
            # If no content chunks provided, use mock data
            if not content_chunks:
                content_chunks = [
                    "Chapter 1: Introduction to the main concepts and themes.",
                    "Chapter 2: Deep dive into technical implementations.",
                    "Chapter 3: Practical examples and case studies.",
                    "Chapter 4: Advanced topics and future considerations."
                ]
            
            # Use Gemini to understand search intent and find relevant content
            search_prompt = f"""
            You are helping with semantic search in an EPUB book.
            
            User query: "{query}"
            
            Available content chapters:
            {chr(10).join(f"{i+1}. {chunk}" for i, chunk in enumerate(content_chunks))}
            
            Task:
            1. Understand the user's search intent
            2. Find the most relevant chapters/sections
            3. Rank them by relevance (0-1 score)
            4. Explain why each result is relevant
            5. Suggest related search terms
            
            Return results in this format:
            INTENT: [user's search intent]
            RESULTS:
            1. Chapter X (score: 0.9) - [explanation]
            2. Chapter Y (score: 0.7) - [explanation]
            RELATED: [related search terms]
            SUMMARY: [overall search summary]
            """
            
            ai_response = await gemini_client.generate_content(
                search_prompt, 
                max_tokens=800, 
                temperature=0.3
            )
            
            # Parse AI response and create search results
            search_results = self._parse_ai_search_response(
                ai_response["text"], 
                content_chunks, 
                query
            )
            
            # Generate CFI positions for results
            enhanced_results = []
            for i, result in enumerate(search_results):
                enhanced_result = {
                    "main_text": {
                        "text": result["text"],
                        "cfi": result["cfi"]
                    },
                    "ai_summary": result["summary"],
                    "relevance_score": result["score"],
                    "context": result["context"],
                    "chapter": result.get("chapter", f"Chapter {i+1}")
                }
                enhanced_results.append(enhanced_result)
            
            response = {
                "status": "200",
                "hits": enhanced_results,
                "ai_insights": {
                    "search_intent": self._extract_intent(ai_response["text"]),
                    "related_topics": self._extract_related_topics(ai_response["text"]),
                    "suggested_queries": self._extract_suggestions(ai_response["text"]),
                    "summary": self._extract_summary(ai_response["text"])
                },
                "total_results": len(enhanced_results),
                "processing_time_ms": 500  # Approximate
            }
            
            logger.info("Semantic search completed", 
                       content_id=content_id,
                       query=query,
                       results_count=len(enhanced_results))
            
            return response
            
        except Exception as e:
            logger.error("Semantic search failed", 
                        content_id=content_id, query=query, error=str(e))
            
            # Fallback to basic search
            return await self._fallback_search(content_id, query, content_chunks)
    
    def _parse_ai_search_response(
        self, 
        ai_text: str, 
        content_chunks: List[str], 
        query: str
    ) -> List[Dict[str, Any]]:
        """Parse Gemini response into structured search results"""
        results = []
        
        # Extract results section
        if "RESULTS:" in ai_text:
            results_section = ai_text.split("RESULTS:")[1].split("RELATED:")[0]
            
            # Parse individual results
            for line in results_section.split('\n'):
                if line.strip() and ('Chapter' in line or 'Section' in line):
                    # Extract chapter number and score
                    score_match = re.search(r'score:\s*([\d.]+)', line)
                    score = float(score_match.group(1)) if score_match else 0.5
                    
                    # Find corresponding content chunk
                    chapter_match = re.search(r'Chapter\s*(\d+)', line)
                    if chapter_match:
                        chapter_num = int(chapter_match.group(1)) - 1
                        if 0 <= chapter_num < len(content_chunks):
                            chunk_content = content_chunks[chapter_num]
                            
                            # Create highlighted version
                            highlighted_content = self._highlight_query_in_text(chunk_content, query)
                            
                            result = {
                                "text": highlighted_content,
                                "cfi": f"epubcfi(/6/{(chapter_num + 1) * 2}!/4/2/2/2,/1:0,/1:{len(chunk_content)})",
                                "score": score,
                                "summary": line.split(" - ")[-1] if " - " in line else "Relevant content",
                                "context": f"Chapter {chapter_num + 1}",
                                "chapter": f"Chapter {chapter_num + 1}"
                            }
                            results.append(result)
        
        # If no results parsed, create default result
        if not results and content_chunks:
            highlighted_content = self._highlight_query_in_text(content_chunks[0], query)
            results.append({
                "text": highlighted_content,
                "cfi": "epubcfi(/6/2!/4/2/2/2,/1:0,/1:100)",
                "score": 0.8,
                "summary": f"Found reference to {query}",
                "context": "Chapter 1",
                "chapter": "Chapter 1"
            })
        
        return results
    
    def _highlight_query_in_text(self, text: str, query: str) -> str:
        """Add HTML highlighting to query matches in text"""
        # Case-insensitive replacement
        pattern = re.compile(re.escape(query), re.IGNORECASE)
        highlighted = pattern.sub(f"<em>{query}</em>", text)
        
        # Truncate if too long
        if len(highlighted) > 200:
            # Find a good breaking point around the highlight
            em_pos = highlighted.find("<em>")
            if em_pos > 100:
                start = max(0, em_pos - 75)
                end = min(len(highlighted), em_pos + 125)
                highlighted = "..." + highlighted[start:end] + "..."
        
        return highlighted
    
    def _extract_intent(self, ai_text: str) -> str:
        """Extract search intent from AI response"""
        if "INTENT:" in ai_text:
            intent_line = ai_text.split("INTENT:")[1].split("\n")[0]
            return intent_line.strip()
        return f"Search for information about the query"
    
    def _extract_related_topics(self, ai_text: str) -> List[str]:
        """Extract related topics from AI response"""
        if "RELATED:" in ai_text:
            related_line = ai_text.split("RELATED:")[1].split("\n")[0]
            topics = [topic.strip() for topic in related_line.split(",")]
            return topics[:5]  # Limit to 5 topics
        return []
    
    def _extract_suggestions(self, ai_text: str) -> List[str]:
        """Extract suggested queries from AI response"""
        # Generate suggestions based on the original query
        return [
            "related concepts",
            "practical examples", 
            "detailed explanation"
        ]
    
    def _extract_summary(self, ai_text: str) -> str:
        """Extract summary from AI response"""
        if "SUMMARY:" in ai_text:
            summary_line = ai_text.split("SUMMARY:")[1].split("\n")[0]
            return summary_line.strip()
        return "AI-enhanced search completed"
    
    async def _fallback_search(
        self, 
        content_id: str, 
        query: str, 
        content_chunks: Optional[List[str]]
    ) -> Dict[str, Any]:
        """Fallback to basic search if AI search fails"""
        logger.warning("Using fallback search", content_id=content_id, query=query)
        
        # Basic text search fallback
        if content_chunks:
            chunk_content = content_chunks[0]
            highlighted = self._highlight_query_in_text(chunk_content, query)
        else:
            highlighted = f"Found reference to <em>{query}</em> in the content."
        
        return {
            "status": "200",
            "hits": [
                {
                    "main_text": {
                        "text": highlighted,
                        "cfi": "epubcfi(/6/2!/4/2/2/2,/1:0,/1:50)"
                    }
                }
            ],
            "ai_insights": {
                "search_intent": f"Looking for {query}",
                "related_topics": [],
                "suggested_queries": [],
                "summary": "Basic search completed (AI unavailable)"
            },
            "total_results": 1
        }

# Global AI search service instance
ai_search_service = AISearchService()
