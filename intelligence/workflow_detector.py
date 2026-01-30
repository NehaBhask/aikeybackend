"""
Cross-app workflow detection.
"""
from typing import List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum


class WorkflowType(str, Enum):
    """Known workflow patterns."""
    REPORT_WRITING = "report_writing_from_research"
    EMAIL_COMPOSITION = "email_from_notes"
    CODE_DOCUMENTATION = "code_to_docs"
    RESEARCH_TO_PRESENTATION = "research_to_slides"
    DATA_ANALYSIS = "data_analysis_workflow"
    MEETING_NOTES = "meeting_notes_to_tasks"
    UNKNOWN = "unknown"


class WorkflowDetector:
    """Detect cross-application workflows."""
    
    # Known workflow patterns: sequence of apps
    WORKFLOW_PATTERNS = {
        WorkflowType.REPORT_WRITING: [
            ["chrome", "word"],
            ["firefox", "word"],
            ["chrome", "google docs"],
            ["browser", "document"],
        ],
        WorkflowType.EMAIL_COMPOSITION: [
            ["notepad", "outlook"],
            ["notepad", "gmail"],
            ["word", "outlook"],
            ["notes", "email"],
        ],
        WorkflowType.CODE_DOCUMENTATION: [
            ["vscode", "word"],
            ["visual studio", "confluence"],
            ["pycharm", "notion"],
            ["editor", "docs"],
        ],
        WorkflowType.RESEARCH_TO_PRESENTATION: [
            ["chrome", "powerpoint"],
            ["firefox", "google slides"],
            ["browser", "slides"],
        ],
        WorkflowType.DATA_ANALYSIS: [
            ["excel", "powerpoint"],
            ["jupyter", "word"],
            ["python", "docs"],
        ],
        WorkflowType.MEETING_NOTES: [
            ["teams", "onenote"],
            ["zoom", "notepad"],
            ["meeting", "notes"],
        ],
    }
    
    @staticmethod
    def normalize_app_name(app_name: str) -> str:
        """Normalize app name for pattern matching."""
        app_lower = app_name.lower()
        
        # Browser families
        if any(b in app_lower for b in ["chrome", "firefox", "edge", "safari"]):
            return "browser"
        
        # Document families
        if any(d in app_lower for d in ["word", "docs", "document"]):
            return "document"
        
        # Editor families
        if any(e in app_lower for e in ["vscode", "visual studio", "pycharm", "sublime"]):
            return "editor"
        
        # Spreadsheet
        if any(s in app_lower for s in ["excel", "sheets"]):
            return "spreadsheet"
        
        # Presentation
        if any(p in app_lower for p in ["powerpoint", "slides", "keynote"]):
            return "slides"
        
        # Email
        if any(m in app_lower for m in ["outlook", "gmail", "mail"]):
            return "email"
        
        # Notes
        if any(n in app_lower for n in ["notepad", "onenote", "evernote", "notion"]):
            return "notes"
        
        # Meeting
        if any(m in app_lower for m in ["teams", "zoom", "meet", "webex"]):
            return "meeting"
        
        return app_lower
    
    @staticmethod
    def detect_workflow(
        recent_apps: List[str],
        time_window_minutes: int = 15
    ) -> Tuple[WorkflowType, float]:
        """
        Detect workflow from recent app sequence.
        
        Args:
            recent_apps: List of app names (most recent first)
            time_window_minutes: Time window for workflow detection
        
        Returns:
            (workflow_type, confidence)
        """
        if len(recent_apps) < 2:
            return (WorkflowType.UNKNOWN, 0.0)
        
        # Normalize app names
        normalized_apps = [
            WorkflowDetector.normalize_app_name(app)
            for app in recent_apps
        ]
        
        # Check against known patterns
        best_match = (WorkflowType.UNKNOWN, 0.0)
        
        for workflow_type, patterns in WorkflowDetector.WORKFLOW_PATTERNS.items():
            for pattern in patterns:
                # Check if pattern matches recent apps
                confidence = WorkflowDetector._match_pattern(
                    normalized_apps,
                    pattern
                )
                
                if confidence > best_match[1]:
                    best_match = (workflow_type, confidence)
        
        return best_match
    
    @staticmethod
    def _match_pattern(apps: List[str], pattern: List[str]) -> float:
        """
        Match app sequence against pattern.
        
        Returns:
            Confidence 0.0-1.0
        """
        if len(apps) < len(pattern):
            return 0.0
        
        # Check if pattern appears in sequence (order matters)
        for i in range(len(apps) - len(pattern) + 1):
            window = apps[i:i+len(pattern)]
            
            # Count matches
            matches = sum(
                1 for a, p in zip(window, pattern)
                if a == p or a.startswith(p) or p.startswith(a)
            )
            
            if matches == len(pattern):
                # Perfect match
                return 1.0
            elif matches >= len(pattern) * 0.7:
                # Partial match
                return 0.7
        
        # Check for subset match (pattern elements present, maybe not in order)
        pattern_set = set(pattern)
        app_set = set(apps[:len(pattern)*2])  # Look at wider window
        
        overlap = len(pattern_set & app_set)
        if overlap >= len(pattern) * 0.5:
            return 0.4  # Weak match
        
        return 0.0
    
    @staticmethod
    def infer_context_from_workflow(
        workflow: WorkflowType
    ) -> dict:
        """
        Infer context hints from detected workflow.
        
        Returns:
            Dictionary with context hints
        """
        context_hints = {
            WorkflowType.REPORT_WRITING: {
                "document_type": "report",
                "likely_tasks": ["summarize", "cite", "organize"],
                "suggestion_style": "formal"
            },
            WorkflowType.EMAIL_COMPOSITION: {
                "document_type": "email",
                "likely_tasks": ["greet", "conclude", "call_to_action"],
                "suggestion_style": "professional"
            },
            WorkflowType.CODE_DOCUMENTATION: {
                "document_type": "documentation",
                "likely_tasks": ["explain", "example", "api_reference"],
                "suggestion_style": "technical"
            },
            WorkflowType.RESEARCH_TO_PRESENTATION: {
                "document_type": "presentation",
                "likely_tasks": ["bullet_points", "key_findings", "visualize"],
                "suggestion_style": "concise"
            },
            WorkflowType.DATA_ANALYSIS: {
                "document_type": "analysis",
                "likely_tasks": ["interpret", "visualize", "conclude"],
                "suggestion_style": "analytical"
            },
            WorkflowType.MEETING_NOTES: {
                "document_type": "notes",
                "likely_tasks": ["action_items", "decisions", "attendees"],
                "suggestion_style": "structured"
            },
        }
        
        return context_hints.get(workflow, {
            "document_type": "general",
            "likely_tasks": [],
            "suggestion_style": "neutral"
        })
