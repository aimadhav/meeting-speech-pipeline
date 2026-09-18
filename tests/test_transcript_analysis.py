"""Unit tests for TranscriptParser and the decoupled Main Analyzer pipeline."""

from ai_layer.common.config_loader import load_config
from ai_layer.models.base_models import SessionMetadata
from ai_layer.models.speaker_models import SpeakerProfile, VerifiedTranscript, VerifiedTurn
from ai_layer.models.transcription_models import STTTranscriptOutput
from ai_layer.pipeline_orchestrator import AILayerOrchestrator
from ai_layer.transcription.transcript_parser import TranscriptParser
from tests.conftest import orchestrator, sample_clips, sample_session_metadata, sample_speakers


def test_transcript_parser_standard_dialogue():
    text = """
    Sarah: Let's review the Q4 release roadmap.
    Alex: I've completed the database migration and verified all tests.
    David: I will finish the API security checklist by Friday 5 PM.
    """
    parser = TranscriptParser()
    profiles = [
        SpeakerProfile(speaker_id="spk_sarah", canonical_name="Sarah", aliases=["Sara"]),
        SpeakerProfile(speaker_id="spk_alex", canonical_name="Alex"),
    ]
    verified = parser.parse_to_verified_transcript(text, session_id="test_sess", known_speakers=profiles)

    assert len(verified.turns) == 3
    assert verified.turns[0].speaker_id == "spk_sarah"
    assert verified.turns[0].speaker_name == "Sarah"
    assert "roadmap" in verified.turns[0].text
    assert verified.turns[1].speaker_id == "spk_alex"
    assert verified.turns[2].speaker_id == "spk_david"
    # Ensure sequential timestamps are generated
    assert verified.turns[0].time_range.start_time_seconds == 0.0
    assert verified.turns[1].time_range.start_time_seconds >= verified.turns[0].time_range.end_time_seconds


def test_transcript_parser_timestamps():
    text = """
    [00:01:10 - 00:01:25] Sarah: We decided to reschedule the launch date to October 15.
    [00:01:28 - 00:01:40] Alex: Agreed, and David can prepare the slide deck.
    """
    parser = TranscriptParser()
    verified = parser.parse_to_verified_transcript(text, session_id="sess_ts")

    assert len(verified.turns) == 2
    assert verified.turns[0].time_range.start_time_seconds == 70.0
    assert verified.turns[0].time_range.end_time_seconds == 85.0
    assert verified.turns[1].time_range.start_time_seconds == 88.0
    assert verified.turns[1].time_range.end_time_seconds == 100.0


def test_transcript_parser_subtitles_and_json():
    # Test JSON array
    json_text = '[{"speaker": "Sarah", "text": "Hello world", "start": 0.0, "end": 4.0}]'
    parser = TranscriptParser()
    res_json = parser.parse_to_verified_transcript(json_text, session_id="sess_json")
    assert len(res_json.turns) == 1
    assert res_json.turns[0].speaker_name == "Sarah"
    assert res_json.turns[0].time_range.end_time_seconds == 4.0

    # Test WebVTT / SRT style
    srt_text = """
    1
    00:00:02,000 --> 00:00:06,000
    Sarah: Welcome to the project sync.

    2
    00:00:07,000 --> 00:00:11,000
    Alex: Thanks Sarah, glad to be here.
    """
    res_srt = parser.parse_to_verified_transcript(srt_text, session_id="sess_srt")
    assert len(res_srt.turns) == 2
    assert res_srt.turns[0].speaker_name == "Sarah"
    assert res_srt.turns[0].time_range.start_time_seconds == 2.0
    assert res_srt.turns[0].time_range.end_time_seconds == 6.0


def test_transcript_parser_plain_text():
    raw_notes = "We agreed that the product launch will be on October 1st. Sarah will send the invites."
    parser = TranscriptParser()
    verified = parser.parse_to_verified_transcript(raw_notes, session_id="sess_plain")
    assert len(verified.turns) >= 1
    assert "October 1st" in verified.turns[0].text


def test_orchestrator_analyze_transcript_direct():
    orch = orchestrator()
    metadata = SessionMetadata(
        session_id="session_direct_test",
        session_title="Direct Transcript Test",
        recorded_at="2026-09-17T12:00:00",
        participant_ids=["Speaker_1", "Speaker_2"],
        project_id="project_launch",
    )

    transcript_text = """
    Sarah: The client renewed the annual contract on Monday.
    Alex: The team decided to reschedule the launch date to October 15.
    David: I will prepare the slide deck by Friday.
    """

    result = orch.analyze_transcript(
        transcript_input=transcript_text,
        session_metadata=metadata,
        known_speakers=sample_speakers(),
    )

    assert len(result.verified_transcript.turns) == 3
    assert result.analysis_report.facts
    assert result.analysis_report.decisions
    assert result.analysis_report.action_items
    assert result.session_summary.overview
    assert result.project_summary is not None


def test_orchestrator_stt_and_analyzer_separation():
    orch = orchestrator()
    metadata = sample_session_metadata()
    clips = sample_clips()
    speakers = sample_speakers()

    # Step 1: Run STT Layer alone
    stt_output = orch.transcribe_audio_session(metadata.session_id, clips)
    assert isinstance(stt_output, STTTranscriptOutput)
    assert len(stt_output.turns) >= 4

    # Step 2: Run Main Analyzer alone on STT output
    analyzer_result = orch.analyze_transcript(
        transcript_input=stt_output,
        session_metadata=metadata,
        known_speakers=speakers,
    )
    assert analyzer_result.verified_transcript.turns
    assert analyzer_result.analysis_report.facts
    assert analyzer_result.session_summary.overview
