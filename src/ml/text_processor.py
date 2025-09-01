import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import structlog

logger = structlog.get_logger(__name__)

@dataclass
class TextChunk:
    """Represents a chunk of text with metadata"""
    content: str
    start_position: int
    end_position: int
    chapter: Optional[str] = None
    page_number: Optional[int] = None
    cfi: Optional[str] = None

@dataclass
class SearchResult:
    """Represents a search result with context"""
    text: str
    highlighted_text: str
    cfi: str
    relevance_score: float
    context_before: str
    context_after: str

class TextProcessor:
    """Text processing utilities for EPUB content"""
    
    def __init__(self):
        self.chunk_size = 1000  # Characters per chunk
        self.overlap_size = 100  # Overlap between chunks
    
    def extract_epub_text(self, epub_content: bytes) -> List[TextChunk]:
        """
        Extract text from EPUB content
        
        In production, this would:
        1. Parse EPUB ZIP structure
        2. Extract XHTML files
        3. Clean HTML tags
        4. Preserve structure and CFI mapping
        """
        # Simplified implementation for demo
        text_content = "Sample EPUB content for demonstration purposes."
        
        chunks = []
        for i in range(0, len(text_content), self.chunk_size):
            chunk_text = text_content[i:i + self.chunk_size]
            chunk = TextChunk(
                content=chunk_text,
                start_position=i,
                end_position=min(i + self.chunk_size, len(text_content)),
                chapter=f"chapter{i // self.chunk_size + 1}",
                page_number=i // 500 + 1,  # Approximate page
                cfi=f"epubcfi(/6/{(i // 500 + 1) * 2}!/4/2/2/2,/1:{i},/1:{min(i + self.chunk_size, len(text_content))})"
            )
            chunks.append(chunk)
        
        logger.info("EPUB text extracted", 
                   total_length=len(text_content),
                   chunks_created=len(chunks))
        
        return chunks
    
    def search_text(
        self, 
        chunks: List[TextChunk], 
        query: str,
        max_results: int = 10
    ) -> List[SearchResult]:
        """
        Search text chunks for query matches
        
        Performs basic text search with context.
        In production, would use Elasticsearch or similar.
        """
        results = []
        query_lower = query.lower()
        
        for chunk in chunks:
            content_lower = chunk.content.lower()
            
            # Find all occurrences
            start = 0
            while True:
                pos = content_lower.find(query_lower, start)
                if pos == -1:
                    break
                
                # Extract context
                context_start = max(0, pos - 50)
                context_end = min(len(chunk.content), pos + len(query) + 50)
                
                context_before = chunk.content[context_start:pos]
                highlighted_text = chunk.content[pos:pos + len(query)]
                context_after = chunk.content[pos + len(query):context_end]
                
                # Create highlighted version
                full_context = (
                    context_before + 
                    f"<em>{highlighted_text}</em>" + 
                    context_after
                )
                
                result = SearchResult(
                    text=full_context,
                    highlighted_text=highlighted_text,
                    cfi=chunk.cfi or f"epubcfi(/6/4!/4/2/2/2,/1:{pos},/1:{pos + len(query)})",
                    relevance_score=1.0,  # Basic exact match
                    context_before=context_before,
                    context_after=context_after
                )
                
                results.append(result)
                start = pos + 1
                
                if len(results) >= max_results:
                    break
            
            if len(results) >= max_results:
                break
        
        logger.info("Text search completed", 
                   query=query, results_found=len(results))
        
        return results
    
    def clean_html_content(self, html_content: str) -> str:
        """Clean HTML content to extract plain text"""
        # Remove HTML tags
        clean_text = re.sub(r'<[^>]+>', '', html_content)
        
        # Normalize whitespace
        clean_text = re.sub(r'\s+', ' ', clean_text)
        
        # Remove excessive line breaks
        clean_text = re.sub(r'\n\s*\n', '\n\n', clean_text)
        
        return clean_text.strip()
    
    def generate_cfi_from_position(
        self, 
        file_path: str, 
        start_pos: int, 
        end_pos: int,
        chapter_index: int = 1
    ) -> str:
        """Generate EPUB CFI from text position"""
        # Simplified CFI generation
        # In production, would need proper EPUB structure analysis
        
        file_name = file_path.split('/')[-1].split('.')[0]
        cfi = f"epubcfi(/6/{chapter_index * 2}!/4/2/2/2[{file_name}]/2,/1:{start_pos},/1:{end_pos})"
        
        return cfi
    
    def extract_reading_patterns(
        self, 
        bookmarks: List[Dict], 
        markers: List[Dict]
    ) -> Dict[str, Any]:
        """Analyze reading patterns from bookmarks and markers"""
        patterns = {
            "reading_frequency": self._calculate_reading_frequency(bookmarks),
            "preferred_content_types": self._analyze_content_preferences(markers),
            "annotation_style": self._analyze_annotation_patterns(markers),
            "reading_progress": self._calculate_reading_progress(bookmarks),
            "engagement_level": self._calculate_engagement(bookmarks, markers)
        }
        
        logger.debug("Reading patterns extracted", patterns=patterns)
        return patterns
    
    def _calculate_reading_frequency(self, bookmarks: List[Dict]) -> str:
        """Calculate how frequently user reads"""
        if len(bookmarks) < 2:
            return "insufficient_data"
        
        # Simplified frequency calculation
        if len(bookmarks) > 10:
            return "frequent"
        elif len(bookmarks) > 5:
            return "regular"
        else:
            return "occasional"
    
    def _analyze_content_preferences(self, markers: List[Dict]) -> List[str]:
        """Analyze what types of content user highlights"""
        preferences = []
        
        # Analyze marker text for patterns
        technical_keywords = ["algorithm", "method", "process", "system"]
        narrative_keywords = ["character", "story", "plot", "emotion"]
        
        technical_count = 0
        narrative_count = 0
        
        for marker in markers:
            text = marker.get("text", "").lower()
            memo = marker.get("memo", "").lower()
            combined_text = f"{text} {memo}"
            
            if any(keyword in combined_text for keyword in technical_keywords):
                technical_count += 1
            if any(keyword in combined_text for keyword in narrative_keywords):
                narrative_count += 1
        
        if technical_count > narrative_count:
            preferences.append("technical")
        elif narrative_count > technical_count:
            preferences.append("narrative")
        else:
            preferences.append("balanced")
        
        return preferences
    
    def _analyze_annotation_patterns(self, markers: List[Dict]) -> Dict[str, Any]:
        """Analyze how user creates annotations"""
        if not markers:
            return {"style": "none"}
        
        memo_count = len([m for m in markers if m.get("memo")])
        total_count = len(markers)
        
        return {
            "style": "detailed" if memo_count / total_count > 0.5 else "simple",
            "annotation_ratio": memo_count / total_count if total_count > 0 else 0,
            "average_memo_length": sum(len(m.get("memo", "")) for m in markers) / memo_count if memo_count > 0 else 0
        }
    
    def _calculate_reading_progress(self, bookmarks: List[Dict]) -> Dict[str, Any]:
        """Calculate reading progress patterns"""
        if not bookmarks:
            return {"pattern": "none"}
        
        # Get progress percentages
        progress_values = []
        for bookmark in bookmarks:
            if bookmark.get("progress_percentage") is not None:
                progress_values.append(bookmark["progress_percentage"])
        
        if not progress_values:
            return {"pattern": "unknown"}
        
        avg_progress = sum(progress_values) / len(progress_values)
        max_progress = max(progress_values)
        
        return {
            "pattern": "consistent" if max_progress > 80 else "exploratory",
            "average_progress": avg_progress,
            "completion_rate": max_progress,
            "sessions_count": len(bookmarks)
        }
    
    def _calculate_engagement(
        self, 
        bookmarks: List[Dict], 
        markers: List[Dict]
    ) -> str:
        """Calculate overall user engagement level"""
        bookmark_count = len(bookmarks)
        marker_count = len(markers)
        
        engagement_score = bookmark_count + (marker_count * 2)  # Markers weighted higher
        
        if engagement_score > 20:
            return "high"
        elif engagement_score > 10:
            return "medium"
        else:
            return "low"

# Global text processor instance
text_processor = TextProcessor()
