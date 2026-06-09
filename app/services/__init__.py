from __future__ import annotations

from dataclasses import dataclass

from app.config import Settings, get_settings
from app.services.azure_openai_service import AzureOpenAIService
from app.services.cache_service import CacheService
from app.services.control_loader import ControlLoader
from app.services.ingestion_service import IngestionService
from app.services.mapping_service import MappingService
from app.services.reporting_service import ReportingService
from app.services.scoring_service import ScoringService
from app.services.vector_service import VectorService


@dataclass
class ServiceContainer:
    settings: Settings
    control_loader: ControlLoader
    ingestion_service: IngestionService
    vector_service: VectorService
    azure_service: AzureOpenAIService
    mapping_service: MappingService
    scoring_service: ScoringService
    reporting_service: ReportingService
    cache_service: CacheService


def build_service_container(settings: Settings | None = None) -> ServiceContainer:
    active_settings = settings or get_settings()
    active_settings.ensure_directories()

    cache_service = CacheService(active_settings.cache_dir)
    control_loader = ControlLoader(active_settings)
    azure_service = AzureOpenAIService(active_settings)
    ingestion_service = IngestionService(active_settings)
    vector_service = VectorService(active_settings, azure_service)
    scoring_service = ScoringService()
    reporting_service = ReportingService(active_settings, azure_service)
    mapping_service = MappingService(
        settings=active_settings,
        control_loader=control_loader,
        vector_service=vector_service,
        azure_service=azure_service,
        cache_service=cache_service,
        scoring_service=scoring_service,
        reporting_service=reporting_service,
    )

    return ServiceContainer(
        settings=active_settings,
        control_loader=control_loader,
        ingestion_service=ingestion_service,
        vector_service=vector_service,
        azure_service=azure_service,
        mapping_service=mapping_service,
        scoring_service=scoring_service,
        reporting_service=reporting_service,
        cache_service=cache_service,
    )
