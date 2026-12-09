"""SQLAlchemy model registry imported by Alembic migrations."""

from agrimind.extensions import db  # noqa: F401
from agrimind.models.advisory_extras import ConsultationFollowupTask
from agrimind.models.ai_records import CropRecommendation, DiseaseDetection, MLModel
from agrimind.models.community import CommunityPost, CommunityReaction, CommunityReply
from agrimind.models.consultation import (
    ConsultationMessage,
    ExpertAvailabilitySlot,
    ExpertConsultation,
)
from agrimind.models.equipment import (
    EquipmentAsset,
    EquipmentBooking,
    EquipmentMaintenanceLog,
    EquipmentRentalSettlement,
)
from agrimind.models.equipment_usage import EquipmentUsageLog
from agrimind.models.finance import FarmExpenseBudget, FinanceTransaction
from agrimind.models.finance_credit import FarmLoan, FarmLoanRepayment
from agrimind.models.finance_credit_score import FarmCreditScoreReport
from agrimind.models.farm import Farm, FarmPlot, PlotHistory
from agrimind.models.soil import SoilLabReport, SoilTest
from agrimind.models.irrigation import (
    FertigationRecipeRun,
    IrrigationSchedule,
    PumpEnergyTelemetry,
    WaterConsumptionLog,
    WaterSourceBudget,
)
from agrimind.models.marketplace import (
    MarketplaceListing,
    MarketplaceOrder,
    MarketplaceOrderItem,
    MarketplacePayment,
)
from agrimind.models.marketplace_extras import MarketplacePriceOffer, MarketplaceReview
from agrimind.models.marketplace_invoice import MarketplaceTaxInvoice
from agrimind.models.schemes import GovernmentScheme, SchemeApplication
from agrimind.models.schemes_extras import SchemeBookmark, SchemeDocumentCheck
from agrimind.models.logistics import LogisticsShipment, LogisticsVehicle, ShipmentCheckpoint
from agrimind.models.logistics_alerts import ColdChainAlert
from agrimind.models.iot import (
    IotAlertRule,
    IotDevice,
    IotDeviceCalibrationLog,
    IotEdgeGatewaySync,
    IotRuleAlertEvent,
    IotSensorReading,
)
from agrimind.models.iot_automation import IotAutomationExecution, IotAutomationTrigger
from agrimind.models.weather import MicroclimateThresholdEvent, WeatherAdvisory, WeatherObservation
from agrimind.models.climate_resilience import ClimateContingencyPlan, ClimateRiskAssessment
from agrimind.models.crop_rotation import CropRotationPlan, CropRotationSeason
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert, PreventiveSprayProtocol
from agrimind.models.precision_ag import PlotGeoZone, PrecisionApplicationLog, VariableRatePrescription
from agrimind.models.field_scouting import ScoutingMission, ScoutingObservation
from agrimind.models.finance_forecast import FinancialForecast, ForecastScenario
from agrimind.models.finance_hedging import CashflowHedgePlan
from agrimind.models.crop_insurance import CropInsurancePolicy, InsuranceClaim
from agrimind.models.warehouse_traceability import TraceabilityEvent, WarehouseStorageLot
from agrimind.models.supply_contracts import (
    CooperativePoolOffer,
    ForwardContract,
    MandiPriceBenchmark,
)
from agrimind.models.supply_contracts_settlement import CooperativePoolSettlement
from agrimind.models.notifications import Notification, NotificationPreference
from agrimind.models.workflow_automation import AutomationExecutionLog, AutomationRule
from agrimind.models.workflow_webhook import AutomationWebhookDelivery
from agrimind.models.enterprise_ops import GeneratedReportRun, OrganizationQuota, ReportDefinition
from agrimind.models.enterprise_metering import TenantUsageSnapshot
from agrimind.models.enterprise_governance import DataQualityCheckRun, SlaBreachIncident
from agrimind.models.mobile_field import FieldQuickCapture, MobileFieldSyncBatch
from agrimind.models.carbon_ledger import CarbonCreditBatch, CarbonPracticeLog
from agrimind.models.carbon_transfer import CarbonCreditTransfer
from agrimind.models.field_operations import FieldTask, HarvestReadinessCheck
from agrimind.models.quality_grading import GrainQualityAssay, ProcessingBatchRun
from agrimind.models.ai_monitoring import (
    AgronomicAnomalyFlag,
    AiRecommendationFeedback,
    CropYieldForecast,
    MLModelHealthSnapshot,
    ModelDriftReport,
)
from agrimind.models.remote_sensing import DroneFlightPlan, PlotVegetationIndex, SatellitePassRecord
from agrimind.models.livestock import FeedRationPlan, LivestockHerd, MilkYieldLog, VeterinaryHealthEvent
from agrimind.models.fpo_governance import FpoDividendRun, FpoMemberShare, FpoOrganization, FpoResolutionVote
from agrimind.models.packhouse_ops import ColdChamberTelemetry, PackhouseDispatchManifest, PackhouseFacility, PreCoolingBatch
from agrimind.models.agronomy_prescriptions import NutrientBlendPrescription, PestIpmAlert, SeedLotCertification
from agrimind.models.agri_fintech import CropInputCreditLine, ElectronicWarehouseReceipt, PledgeLoanDrawdown
from agrimind.models.export_compliance import ExportLotInspection, PesticideMrlTest, PhytosanitaryCertificate, PreHarvestIntervalRule
from agrimind.models.energy_aquifer import AquiferDrawdownLog, NetMeteringFeedIn, SolarPumpArray
from agrimind.models.field_trials import AgronomicTrialProtocol, TrialObservationMetric, TrialStatisticalSummary
from agrimind.models.workforce import FarmWorkerProfile, WorkforceAttendanceLog, WorkforcePayrollRun
from agrimind.models.apiculture import ApiaryColony, HoneyHarvestLot, PollinationContract
from agrimind.models.watershed import AgroforestryTreeStand, WatershedStructure
from agrimind.models.asset_accounting import AssetDepreciationEntry, FarmFixedAsset
from agrimind.models.soil_microbiome import BiofertilizerInoculationLog, CompostBatchCuring, SoilMicrobiomeAssay
from agrimind.models.chc_fleet import ChcOperatorDispatch, ChcServiceCenter
from agrimind.models.polyhouse import HydroponicNutrientDose, PolyhouseBay
from agrimind.models.security_compliance import DataConsentRecord, ScopedApiKey
from agrimind.models.inventory import (
    FertilizerInventoryItem,
    FertilizerTransaction,
    PurchaseOrder,
    PurchaseOrderItem,
    SeedInventoryItem,
    SeedStockTransaction,
    Supplier,
)
from agrimind.models.user import (
    AuditLog,
    PasswordResetToken,
    RefreshToken,
    Role,
    User,
    UserProfile,
)

__all__ = [
    "db",
    "Role",
    "User",
    "UserProfile",
    "RefreshToken",
    "PasswordResetToken",
    "AuditLog",
    "Farm",
    "FarmPlot",
    "PlotHistory",
    "MLModel",
    "CropRecommendation",
    "DiseaseDetection",
    "SoilTest",
    "SoilLabReport",
    "IrrigationSchedule",
    "WaterConsumptionLog",
    "WaterSourceBudget",
    "PumpEnergyTelemetry",
    "FertigationRecipeRun",
    "SeedInventoryItem",
    "SeedStockTransaction",
    "FertilizerInventoryItem",
    "FertilizerTransaction",
    "Supplier",
    "PurchaseOrder",
    "PurchaseOrderItem",
    "EquipmentAsset",
    "EquipmentMaintenanceLog",
    "EquipmentBooking",
    "EquipmentRentalSettlement",
    "EquipmentUsageLog",
    "MarketplaceListing",
    "MarketplaceOrder",
    "MarketplaceOrderItem",
    "MarketplacePayment",
    "MarketplaceReview",
    "MarketplacePriceOffer",
    "MarketplaceTaxInvoice",
    "FinanceTransaction",
    "FarmExpenseBudget",
    "FarmLoan",
    "FarmLoanRepayment",
    "FarmCreditScoreReport",
    "GovernmentScheme",
    "SchemeApplication",
    "SchemeBookmark",
    "SchemeDocumentCheck",
    "ExpertConsultation",
    "ConsultationMessage",
    "ExpertAvailabilitySlot",
    "ConsultationFollowupTask",
    "CommunityPost",
    "CommunityReply",
    "CommunityReaction",
    "LogisticsVehicle",
    "LogisticsShipment",
    "ShipmentCheckpoint",
    "ColdChainAlert",
    "IotDevice",
    "IotSensorReading",
    "IotAlertRule",
    "IotDeviceCalibrationLog",
    "IotRuleAlertEvent",
    "IotEdgeGatewaySync",
    "IotAutomationTrigger",
    "IotAutomationExecution",
    "WeatherObservation",
    "WeatherAdvisory",
    "MicroclimateThresholdEvent",
    "ClimateRiskAssessment",
    "ClimateContingencyPlan",
    "CropRotationPlan",
    "CropRotationSeason",
    "DiseaseOutbreakAlert",
    "PreventiveSprayProtocol",
    "PlotGeoZone",
    "VariableRatePrescription",
    "PrecisionApplicationLog",
    "ScoutingMission",
    "ScoutingObservation",
    "FinancialForecast",
    "ForecastScenario",
    "CashflowHedgePlan",
    "CropInsurancePolicy",
    "InsuranceClaim",
    "WarehouseStorageLot",
    "TraceabilityEvent",
    "ForwardContract",
    "CooperativePoolOffer",
    "CooperativePoolSettlement",
    "MandiPriceBenchmark",
    "Notification",
    "NotificationPreference",
    "AutomationRule",
    "AutomationExecutionLog",
    "AutomationWebhookDelivery",
    "ReportDefinition",
    "GeneratedReportRun",
    "OrganizationQuota",
    "TenantUsageSnapshot",
    "DataQualityCheckRun",
    "SlaBreachIncident",
    "MobileFieldSyncBatch",
    "FieldQuickCapture",
    "CarbonPracticeLog",
    "CarbonCreditBatch",
    "CarbonCreditTransfer",
    "FieldTask",
    "HarvestReadinessCheck",
    "GrainQualityAssay",
    "ProcessingBatchRun",
    "MLModelHealthSnapshot",
    "CropYieldForecast",
    "AiRecommendationFeedback",
    "AgronomicAnomalyFlag",
    "ModelDriftReport",
    "SatellitePassRecord",
    "PlotVegetationIndex",
    "DroneFlightPlan",
    "LivestockHerd",
    "MilkYieldLog",
    "VeterinaryHealthEvent",
    "FeedRationPlan",
    "FpoOrganization",
    "FpoMemberShare",
    "FpoDividendRun",
    "FpoResolutionVote",
    "PackhouseFacility",
    "PreCoolingBatch",
    "ColdChamberTelemetry",
    "PackhouseDispatchManifest",
    "NutrientBlendPrescription",
    "PestIpmAlert",
    "SeedLotCertification",
    "ElectronicWarehouseReceipt",
    "PledgeLoanDrawdown",
    "CropInputCreditLine",
    "PreHarvestIntervalRule",
    "PesticideMrlTest",
    "PhytosanitaryCertificate",
    "ExportLotInspection",
    "SolarPumpArray",
    "AquiferDrawdownLog",
    "NetMeteringFeedIn",
    "AgronomicTrialProtocol",
    "TrialObservationMetric",
    "TrialStatisticalSummary",
    "FarmWorkerProfile",
    "WorkforceAttendanceLog",
    "WorkforcePayrollRun",
    "ApiaryColony",
    "PollinationContract",
    "HoneyHarvestLot",
    "WatershedStructure",
    "AgroforestryTreeStand",
    "FarmFixedAsset",
    "AssetDepreciationEntry",
    "SoilMicrobiomeAssay",
    "BiofertilizerInoculationLog",
    "CompostBatchCuring",
    "ChcServiceCenter",
    "ChcOperatorDispatch",
    "PolyhouseBay",
    "HydroponicNutrientDose",
    "DataConsentRecord",
    "ScopedApiKey",
]
