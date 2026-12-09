import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import AppLayout from './components/layout/AppLayout';
import { ProtectedRoute } from './components/layout/ProtectedRoute';
import LoginPage from './pages/auth/LoginPage';
import RegisterPage from './pages/auth/RegisterPage';
import ForgotResetPasswordPage from './pages/auth/ForgotResetPasswordPage';
import DashboardPage from './pages/dashboard/DashboardPage';
import MobileFieldHubPage from './pages/dashboard/MobileFieldHubPage';
import FarmsPage from './pages/farms/FarmsPage';
import FarmDetailPage from './pages/farms/FarmDetailPage';
import PlotsPage from './pages/farms/PlotsPage';
import PlotDetailPage from './pages/farms/PlotDetailPage';
import ProfilePage from './pages/profile/ProfilePage';
import AdminUsersPage from './pages/admin/AdminUsersPage';
import AdminRolesPage from './pages/admin/AdminRolesPage';
import AdminAuditLogsPage from './pages/admin/AdminAuditLogsPage';
import EnterpriseReportsPage from './pages/admin/EnterpriseReportsPage';
import CropRecommendationPage from './pages/ai/CropRecommendationPage';
import CropRotationPage from './pages/ai/CropRotationPage';
import DiseaseDetectionPage from './pages/ai/DiseaseDetectionPage';
import DiseaseOutbreakPage from './pages/ai/DiseaseOutbreakPage';
import AiModelsPage from './pages/ai/AiModelsPage';
import SoilManagementPage from './pages/soil/SoilManagementPage';
import IrrigationManagementPage from './pages/irrigation/IrrigationManagementPage';
import InventoryManagementPage from './pages/inventory/InventoryManagementPage';
import EquipmentManagementPage from './pages/equipment/EquipmentManagementPage';
import MarketplacePage from './pages/marketplace/MarketplacePage';
import TraceabilityPage from './pages/marketplace/TraceabilityPage';
import ForwardContractsPage from './pages/marketplace/ForwardContractsPage';
import QualityAssayPage from './pages/marketplace/QualityAssayPage';
import FinancePage from './pages/finance/FinancePage';
import CashflowForecastPage from './pages/finance/CashflowForecastPage';
import CropInsurancePage from './pages/finance/CropInsurancePage';
import SchemesPage from './pages/schemes/SchemesPage';
import ConsultationsPage from './pages/consultations/ConsultationsPage';
import CommunityPage from './pages/community/CommunityPage';
import LogisticsPage from './pages/logistics/LogisticsPage';
import AnalyticsPage from './pages/analytics/AnalyticsPage';
import IotTelemetryPage from './pages/iot/IotTelemetryPage';
import WeatherClimatePage from './pages/weather/WeatherClimatePage';
import PrecisionAgPage from './pages/precision/PrecisionAgPage';
import NotificationsPage from './pages/notifications/NotificationsPage';
import CarbonLedgerPage from './pages/sustainability/CarbonLedgerPage';
import FieldOperationsPage from './pages/operations/FieldOperationsPage';

import RemoteSensingPage from './pages/precision/RemoteSensingPage';
import LivestockHubPage from './pages/operations/LivestockHubPage';
import FpoGovernancePage from './pages/marketplace/FpoGovernancePage';
import PackhouseOpsPage from './pages/logistics/PackhouseOpsPage';
import AgronomyPrescriptionsPage from './pages/soil/AgronomyPrescriptionsPage';
import WarehouseReceiptsPage from './pages/finance/WarehouseReceiptsPage';
import ExportCompliancePage from './pages/marketplace/ExportCompliancePage';
import SolarAquiferPage from './pages/irrigation/SolarAquiferPage';
import AgronomicTrialsPage from './pages/ai/AgronomicTrialsPage';
import WorkforcePayrollPage from './pages/operations/WorkforcePayrollPage';
import SystemObservabilityPage from './pages/admin/SystemObservabilityPage';
import EngineeringCalculatorsPage from './pages/irrigation/EngineeringCalculatorsPage';
import AgronomyKnowledgeHubPage from './pages/ai/AgronomyKnowledgeHubPage';
import ApiculturePage from './pages/operations/ApiculturePage';
import WatershedAgroforestryPage from './pages/sustainability/WatershedAgroforestryPage';
import AssetAccountingPage from './pages/finance/AssetAccountingPage';
import SoilMicrobiomePage from './pages/soil/SoilMicrobiomePage';
import ChcFleetPage from './pages/equipment/ChcFleetPage';
import PolyhousePage from './pages/irrigation/PolyhousePage';
import SecurityCompliancePage from './pages/admin/SecurityCompliancePage';
import SchemesEligibilityPage from './pages/finance/SchemesEligibilityPage';
import SprayStewardshipPage from './pages/quality/SprayStewardshipPage';
export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotResetPasswordPage />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<AppLayout />}>
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/field-mode" element={<MobileFieldHubPage />} />
              <Route path="/farms" element={<FarmsPage />} />
              <Route path="/farms/:farmId" element={<FarmDetailPage />} />
              <Route path="/plots" element={<PlotsPage />} />
              <Route path="/plots/:plotId" element={<PlotDetailPage />} />
              <Route path="/profile" element={<ProfilePage />} />

              <Route element={<ProtectedRoute requiredPermission="ai:predict" />}>
                <Route path="/ai/crop-advisor" element={<CropRecommendationPage />} />
                <Route path="/ai/crop-rotation" element={<CropRotationPage />} />
                <Route path="/ai/disease-scanner" element={<DiseaseDetectionPage />} />
                <Route path="/ai/disease-outbreaks" element={<DiseaseOutbreakPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="soil:read" />}>
                <Route path="/soil" element={<SoilManagementPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="irrigation:read" />}>
                <Route path="/irrigation" element={<IrrigationManagementPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="inventory:read" />}>
                <Route path="/inventory" element={<InventoryManagementPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="equipment:read" />}>
                <Route path="/equipment" element={<EquipmentManagementPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="marketplace:read" />}>
                <Route path="/marketplace" element={<MarketplacePage />} />
                <Route path="/marketplace/traceability" element={<TraceabilityPage />} />
                <Route path="/marketplace/contracts" element={<ForwardContractsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="finance:read" />}>
                <Route path="/finance" element={<FinancePage />} />
                <Route path="/finance/forecast" element={<CashflowForecastPage />} />
                <Route path="/finance/insurance" element={<CropInsurancePage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="schemes:read" />}>
                <Route path="/schemes" element={<SchemesPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="consultation:read" />}>
                <Route path="/consultations" element={<ConsultationsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="community:read" />}>
                <Route path="/community" element={<CommunityPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="logistics:read" />}>
                <Route path="/logistics" element={<LogisticsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="analytics:read" />}>
                <Route path="/analytics" element={<AnalyticsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="iot:read" />}>
                <Route path="/iot" element={<IotTelemetryPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="weather:read" />}>
                <Route path="/weather" element={<WeatherClimatePage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="precision:read" />}>
                <Route path="/precision-ag" element={<PrecisionAgPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="precision:read" />}>
                <Route path="/remote-sensing" element={<RemoteSensingPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="operations:read" />}>
                <Route path="/livestock" element={<LivestockHubPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="marketplace:read" />}>
                <Route path="/fpo" element={<FpoGovernancePage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="logistics:read" />}>
                <Route path="/packhouse" element={<PackhouseOpsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="soil:read" />}>
                <Route path="/agronomy/prescriptions" element={<AgronomyPrescriptionsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="finance:read" />}>
                <Route path="/finance/warehouse-receipts" element={<WarehouseReceiptsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="quality:read" />}>
                <Route path="/marketplace/export-compliance" element={<ExportCompliancePage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="irrigation:read" />}>
                <Route path="/irrigation/solar-aquifer" element={<SolarAquiferPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="ai:predict" />}>
                <Route path="/ai/field-trials" element={<AgronomicTrialsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="operations:read" />}>
                <Route path="/operations/workforce" element={<WorkforcePayrollPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="irrigation:read" />}>
                <Route path="/irrigation/calculators" element={<EngineeringCalculatorsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="ai:history_read" />}>
                <Route path="/ai/knowledge-hub" element={<AgronomyKnowledgeHubPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="operations:read" />}>
                <Route path="/operations/apiculture" element={<ApiculturePage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="carbon:read" />}>
                <Route path="/sustainability/watershed" element={<WatershedAgroforestryPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="finance:read" />}>
                <Route path="/finance/assets" element={<AssetAccountingPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="soil:read" />}>
                <Route path="/soil/microbiome" element={<SoilMicrobiomePage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="equipment:read" />}>
                <Route path="/equipment/chc-fleet" element={<ChcFleetPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="irrigation:read" />}>
                <Route path="/irrigation/polyhouse" element={<PolyhousePage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="profile:manage_own" />}>
                <Route path="/security-compliance" element={<SecurityCompliancePage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="finance:read" />}>
                <Route path="/schemes-eligibility" element={<SchemesEligibilityPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="quality:read" />}>
                <Route path="/spray-stewardship" element={<SprayStewardshipPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="notifications:read" />}>
                <Route path="/notifications" element={<NotificationsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="carbon:read" />}>
                <Route path="/sustainability/carbon" element={<CarbonLedgerPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="operations:read" />}>
                <Route path="/operations/tasks" element={<FieldOperationsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="quality:read" />}>
                <Route path="/marketplace/quality" element={<QualityAssayPage />} />
              </Route>

              <Route element={<ProtectedRoute requiredPermission="users:read" />}>
                <Route path="/admin/users" element={<AdminUsersPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="roles:read" />}>
                <Route path="/admin/roles" element={<AdminRolesPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="audit:read" />}>
                <Route path="/admin/audit-logs" element={<AdminAuditLogsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="audit:read" />}>
                <Route path="/admin/observability" element={<SystemObservabilityPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="ai:models_manage" />}>
                <Route path="/admin/ai-models" element={<AiModelsPage />} />
              </Route>
              <Route element={<ProtectedRoute requiredPermission="reports:read" />}>
                <Route path="/admin/reports" element={<EnterpriseReportsPage />} />
              </Route>
            </Route>
          </Route>

          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
