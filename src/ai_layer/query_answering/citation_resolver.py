from ai_layer.models.query_models import AnswerCitation, RetrievedSnippet


class CitationResolver:
    @staticmethod
    def resolve_citations(snippets: list[RetrievedSnippet]) -> list[AnswerCitation]:
        citations: list[AnswerCitation] = []
        for snippet in snippets:
            citations.append(
                AnswerCitation(
                    speaker_name=snippet.speaker_name,
                    timestamp_str=CitationResolver.format_timestamp(snippet.time_range.start_time_seconds),
                    verbatim_quote=snippet.content,
                )
            )
        return citations

    @staticmethod
    def format_timestamp(seconds: float) -> str:
        minutes = int(seconds // 60)
        remaining = int(seconds % 60)
        return f"{minutes:02d}:{remaining:02d}"
