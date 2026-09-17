from dataclasses import dataclass

from ai_layer.common.config_loader import AILayerConfig, load_config
from ai_layer.common.llm_provider import LLMProvider
from ai_layer.common.provider_factory import create_llm_provider, create_stt_provider
from ai_layer.common.stt_provider import STTProvider
from ai_layer.conversation_analysis.service import ConversationAnalysisService
from ai_layer.knowledge_memory.service import KnowledgeMemoryService
from ai_layer.models.analysis_models import AnalysisReport
from ai_layer.models.base_models import SessionMetadata
from ai_layer.models.knowledge_models import KnowledgeStore
from ai_layer.models.query_models import QueryAnswer, UserQuery
from ai_layer.models.speaker_models import SpeakerProfile, VerifiedTranscript
from ai_layer.models.summary_models import ProjectSummary, SessionSummary
from ai_layer.models.transcription_models import AudioClip
from ai_layer.query_answering.service import UserQueryService
from ai_layer.speaker_verification.service import SpeakerVerificationService
from ai_layer.storage.factory import create_repository
from ai_layer.storage.sqlite_repository import SQLiteRepository
from ai_layer.summarization.service import SummarizationService
from ai_layer.transcription.service import STTTranscriptionService


@dataclass
class SessionProcessingResult:
    verified_transcript: VerifiedTranscript
    analysis_report: AnalysisReport
    knowledge_store: KnowledgeStore
    session_summary: SessionSummary
    project_summary: ProjectSummary | None = None


class AILayerOrchestrator:
    def __init__(
        self,
        config: AILayerConfig,
        llm_provider: LLMProvider | None = None,
        stt_provider: STTProvider | None = None,
        knowledge_store: KnowledgeStore | None = None,
        repository: SQLiteRepository | None = None,
    ) -> None:
        self._config = config
        llm = llm_provider or create_llm_provider(config)
        stt = stt_provider or create_stt_provider(config)

        self._transcription_service = STTTranscriptionService(stt, config.transcription)
        self._speaker_verification_service = SpeakerVerificationService(
            llm, config.speaker_verification
        )
        self._conversation_analysis_service = ConversationAnalysisService(
            llm, config.conversation_analysis
        )
        self._knowledge_memory_service = KnowledgeMemoryService(llm, config.knowledge_memory)
        self._summarization_service = SummarizationService(llm, config.summarization)
        self._query_service = UserQueryService(llm, config.query_answering)
        self._knowledge_store = knowledge_store or KnowledgeStore()
        self._repository = repository

    @classmethod
    def from_config_file(
        cls,
        config_file_path: str = "configs/ai_layer_config.yaml",
        llm_provider: LLMProvider | None = None,
        stt_provider: STTProvider | None = None,
        repository: SQLiteRepository | None = None,
        enable_storage: bool = False,
    ) -> "AILayerOrchestrator":
        config = load_config(config_file_path)
        repo = repository
        if repo is None and enable_storage:
            repo = create_repository(config)
        return cls(config, llm_provider, stt_provider, repository=repo)

    def process_audio_session(
        self,
        session_metadata: SessionMetadata,
        clips: list[AudioClip],
        known_speakers: list[SpeakerProfile],
        existing_project_summary: ProjectSummary | None = None,
    ) -> SessionProcessingResult:
        transcript = self._transcription_service.process_session_clips(
            session_metadata.session_id,
            clips,
        )
        verified_transcript = self._speaker_verification_service.verify_speakers(
            transcript,
            known_speakers,
        )
        analysis_report = self._conversation_analysis_service.analyze_conversation(
            verified_transcript,
            session_metadata,
        )
        self._knowledge_store = self._knowledge_memory_service.integrate_session_insights(
            analysis_report,
            self._knowledge_store,
        )
        session_summary = self._summarization_service.summarize_session(
            verified_transcript,
            analysis_report,
            session_metadata,
        )

        project_summary = None
        if session_metadata.project_id:
            project_summary = self._summarization_service.update_project_summary(
                project_id=session_metadata.project_id,
                project_title=session_metadata.session_title,
                session_summary=session_summary,
                existing_summary=existing_project_summary,
            )

        return SessionProcessingResult(
            verified_transcript=verified_transcript,
            analysis_report=analysis_report,
            knowledge_store=self._knowledge_store,
            session_summary=session_summary,
            project_summary=project_summary,
        )

    def query_session_memory(
        self,
        query_text: str,
        transcripts: list[VerifiedTranscript],
        reports: list[AnalysisReport],
        target_session_id: str | None = None,
    ) -> QueryAnswer:
        return self._query_service.answer_query(
            UserQuery(query_text=query_text, target_session_id=target_session_id),
            transcripts,
            reports,
        )

    @property
    def knowledge_store(self) -> KnowledgeStore:
        return self._knowledge_store

    @property
    def repository(self) -> SQLiteRepository | None:
        return self._repository

    def save_session_result(
        self,
        workspace_id: str,
        session_metadata: SessionMetadata,
        result: SessionProcessingResult,
        audio_path: str | None = None,
    ) -> None:
        if self._repository is None:
            raise RuntimeError("Repository is not configured on this orchestrator.")
        self._repository.save_session_result(
            workspace_id=workspace_id,
            session_metadata=session_metadata,
            result=result,
            audio_path=audio_path,
        )

    def query_workspace(
        self,
        query_text: str,
        workspace_id: str,
        target_session_id: str | None = None,
    ) -> QueryAnswer:
        if self._repository is None:
            raise RuntimeError("Repository is not configured on this orchestrator.")
        session_ids = (
            [target_session_id]
            if target_session_id
            else self._repository.list_session_ids(workspace_id)
        )
        transcripts: list[VerifiedTranscript] = []
        reports: list[AnalysisReport] = []
        for sid in session_ids:
            transcript = self._repository.load_verified_transcript(sid)
            if transcript:
                transcripts.append(transcript)
            report = self._repository.load_analysis_report(sid)
            if report:
                reports.append(report)
        return self.query_session_memory(
            query_text=query_text,
            transcripts=transcripts,
            reports=reports,
            target_session_id=target_session_id,
        )
