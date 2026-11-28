"""
Learnify AI 2.0 Normalized Database Models Export
"""
from app.core.database import Base
from app.models.user import User, UserPreferences
from app.models.user_session import UserSession
from app.models.student_profile import StudentProfile
from app.models.knowledge_base import KnowledgeDocument, KnowledgeChunk, EvaluationResult
from app.models.study_planner import StudyGoal, StudyScheduleItem
from app.models.quiz import QuizSession
from app.models.ai_provider_setting import AIProviderSetting
from app.models.academic import (
    AcademicSemester,
    Subject,
    StudyPlan,
    StudyTask,
    StudySession,
    Timetable,
    TimetableEntry,
    AcademicResult,
    Notification
)
from app.models.ai_learning import (
    AIConversation,
    AIMessage,
    AIMessageAttachment,
    AIUserPreferences,
    AIMessageFeedback,
    AIUsageLog,
    Document,
    DocumentChunk,
    GeneratedNote,
    GeneratedQuestion,
    FlashcardCollection,
    Flashcard,
    MindMap
)
from app.models.learning_brain import (
    LearningProfile,
    LearningMetrics,
    TopicPerformance,
    WeaknessRecord,
    KnowledgeGap,
    Recommendation,
    RecommendationFeedback,
    LearningPath,
    LearningPathStep,
    RevisionSchedule,
    LearningInsight,
    StudyBuddyActivity,
    AdaptiveThresholdConfig
)
from app.models.academic_intelligence import (
    GradingRuleConfig,
    AcademicRecord,
    SemesterResult,
    SubjectResult,
    PredictionHistory,
    AcademicRisk,
    MLModelMetadata,
    SimulationHistory
)
from app.models.examination import (
    Examination,
    ExaminationQuestion,
    ExaminationAttempt,
    StudentAnswer,
    EvaluationResult,
    QuestionBank,
    VivaSession,
    VivaMessage,
    PreviousQuestionPaper,
    CodingSubmission,
    ExamReadiness
)
from app.models.career import (
    Resume,
    ResumeVersion,
    CareerGoal,
    CareerRoadmap,
    CareerSkill,
    SkillGap,
    MockInterview,
    InterviewQuestion,
    InterviewAnswer,
    ProjectRecommendation,
    GitHubAnalysis,
    JobDescription,
    PlacementReadiness
)

__all__ = [
    "Base",
    "User",
    "UserPreferences",
    "StudentProfile",
    "AcademicSemester",
    "Subject",
    "StudyPlan",
    "StudyTask",
    "StudySession",
    "Timetable",
    "TimetableEntry",
    "AcademicResult",
    "Notification",
    "AIConversation",
    "AIMessage",
    "AIMessageAttachment",
    "AIUserPreferences",
    "AIMessageFeedback",
    "AIUsageLog",
    "Document",
    "DocumentChunk",
    "GeneratedNote",
    "GeneratedQuestion",
    "FlashcardCollection",
    "Flashcard",
    "MindMap",
    "LearningProfile",
    "LearningMetrics",
    "TopicPerformance",
    "WeaknessRecord",
    "KnowledgeGap",
    "Recommendation",
    "RecommendationFeedback",
    "LearningPath",
    "LearningPathStep",
    "RevisionSchedule",
    "LearningInsight",
    "StudyBuddyActivity",
    "AdaptiveThresholdConfig",
    "GradingRuleConfig",
    "AcademicRecord",
    "SemesterResult",
    "SubjectResult",
    "PredictionHistory",
    "AcademicRisk",
    "MLModelMetadata",
    "SimulationHistory",
    "Examination",
    "ExaminationQuestion",
    "ExaminationAttempt",
    "StudentAnswer",
    "EvaluationResult",
    "QuestionBank",
    "VivaSession",
    "VivaMessage",
    "PreviousQuestionPaper",
    "CodingSubmission",
    "ExamReadiness",
    "Resume",
    "ResumeVersion",
    "CareerGoal",
    "CareerRoadmap",
    "CareerSkill",
    "SkillGap",
    "MockInterview",
    "InterviewQuestion",
    "InterviewAnswer",
    "ProjectRecommendation",
    "GitHubAnalysis",
    "JobDescription",
    "PlacementReadiness"
]
