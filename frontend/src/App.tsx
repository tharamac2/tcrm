import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Provider } from 'react-redux';
import { Toaster } from 'react-hot-toast';
import { store } from '@/store';
import { ProtectedRoute } from '@/routes/ProtectedRoute';
import DashboardLayout from '@/layouts/DashboardLayout';

// Auth
import LoginPage from '@/features/auth/LoginPage';

// Core
import DashboardPage from '@/features/dashboard/DashboardPage';
import ReportsPage from '@/features/dashboard/ReportsPage';
import LeadsPage from '@/features/leads/LeadsPage';
import LeadDetailPage from '@/features/leads/LeadDetailPage';
import CallLogsPage from '@/features/call-logs/CallLogsPage';
import CampaignsPage from '@/features/campaigns/CampaignsPage';
import DealsPage from '@/features/deals/DealsPage';
import TasksPage from '@/features/tasks/TasksPage';
import MessagesPage from '@/features/communication/MessagesPage';
import EscalationsPage from '@/features/escalations/EscalationsPage';
import UsersPage from '@/features/users/UsersPage';
import NotificationsPage from '@/features/notifications/NotificationsPage';

// v2 features
import CalendarPage from '@/features/calendar/CalendarPage';
import LeaderboardPage from '@/features/leaderboard/LeaderboardPage';
import GoalsPage from '@/features/goals/GoalsPage';
import ProfilePage from '@/features/profile/ProfilePage';
import SettingsPage from '@/features/settings/SettingsPage';
import AuditPage from '@/features/audit/AuditPage';
import QuotationsPage from '@/features/quotations/QuotationsPage';

// v3 features
import EmailTemplatesPage from '@/features/email-templates/EmailTemplatesPage';
import AnnouncementsPage from '@/features/announcements/AnnouncementsPage';
import WhatsAppPage from '@/features/whatsapp/WhatsAppPage';
import SMSPage from '@/features/sms/SMSPage';
import VideoCallsPage from '@/features/video-calls/VideoCallsPage';
import AnalyticsPage from '@/features/analytics/AnalyticsPage';
import WorkflowsPage from '@/features/workflows/WorkflowsPage';
import LeavesPage from '@/features/leaves/LeavesPage';
import AttendancePage from '@/features/attendance/AttendancePage';
import PerformanceReviewsPage from '@/features/performance/PerformanceReviewsPage';
import WebhooksPage from '@/features/webhooks/WebhooksPage';
import RecurringDealsPage from '@/features/recurring-deals/RecurringDealsPage';
import ProposalsPage from '@/features/proposals/ProposalsPage';
import PaymentLogsPage from '@/features/payments/PaymentLogsPage';

// v4 public pages (no auth required)
import PublicBookingPage from '@/features/booking/PublicBookingPage';
import PublicSurveyPage from '@/features/surveys/PublicSurveyPage';
import SignaturePage from '@/features/esignature/SignaturePage';

// v4 features
import ProductCatalogPage from '@/features/products/ProductCatalogPage';
import TwoFactorPage from '@/features/security/TwoFactorPage';
import DealApprovalsPage from '@/features/deal-approvals/DealApprovalsPage';
import ComparisonPage from '@/features/comparison/ComparisonPage';
import TeamAvailabilityPage from '@/features/team/TeamAvailabilityPage';
import NotificationSettingsPageV4 from '@/features/notification-settings/NotificationSettingsPage';
import QRPage from '@/features/qr/QRPage';
import BookingManagePage from '@/features/booking/BookingManagePage';
import EmailTrackingPage from '@/features/email-tracking/EmailTrackingPage';
import DashboardBuilderPage from '@/features/dashboard-builder/DashboardBuilderPage';

export default function App() {
  return (
    <Provider store={store}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />

          {/* Public pages — no authentication required */}
          <Route path="/book/:slug" element={<PublicBookingPage />} />
          <Route path="/survey/:token" element={<PublicSurveyPage />} />
          <Route path="/sign/:token" element={<SignaturePage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/dashboard" replace />} />

            {/* Core */}
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="leads" element={<LeadsPage />} />
            <Route path="leads/:id" element={<LeadDetailPage />} />
            <Route path="call-logs" element={<CallLogsPage />} />
            <Route path="campaigns" element={<CampaignsPage />} />
            <Route path="deals" element={<ProtectedRoute minLevel={2}><DealsPage /></ProtectedRoute>} />
            <Route path="tasks" element={<TasksPage />} />
            <Route path="messages" element={<MessagesPage />} />
            <Route path="escalations" element={<ProtectedRoute minLevel={2}><EscalationsPage /></ProtectedRoute>} />
            <Route path="users" element={<ProtectedRoute minLevel={3}><UsersPage /></ProtectedRoute>} />
            <Route path="reports" element={<ProtectedRoute minLevel={2}><ReportsPage /></ProtectedRoute>} />
            <Route path="notifications" element={<NotificationsPage />} />
            <Route path="profile" element={<ProfilePage />} />

            {/* v2 */}
            <Route path="calendar" element={<CalendarPage />} />
            <Route path="leaderboard" element={<LeaderboardPage />} />
            <Route path="goals" element={<GoalsPage />} />
            <Route path="settings" element={<ProtectedRoute minLevel={3}><SettingsPage /></ProtectedRoute>} />
            <Route path="audit" element={<ProtectedRoute minLevel={3}><AuditPage /></ProtectedRoute>} />
            <Route path="quotations" element={<ProtectedRoute minLevel={2}><QuotationsPage /></ProtectedRoute>} />

            {/* v3 — Communication */}
            <Route path="announcements" element={<AnnouncementsPage />} />
            <Route path="whatsapp" element={<WhatsAppPage />} />
            <Route path="sms" element={<SMSPage />} />
            <Route path="video-calls" element={<VideoCallsPage />} />
            <Route path="email-templates" element={<ProtectedRoute minLevel={2}><EmailTemplatesPage /></ProtectedRoute>} />

            {/* v3 — Sales */}
            <Route path="proposals" element={<ProtectedRoute minLevel={2}><ProposalsPage /></ProtectedRoute>} />
            <Route path="recurring-deals" element={<ProtectedRoute minLevel={2}><RecurringDealsPage /></ProtectedRoute>} />
            <Route path="payment-logs" element={<ProtectedRoute minLevel={2}><PaymentLogsPage /></ProtectedRoute>} />

            {/* v3 — Analytics & Automation */}
            <Route path="analytics" element={<ProtectedRoute minLevel={2}><AnalyticsPage /></ProtectedRoute>} />
            <Route path="workflows" element={<ProtectedRoute minLevel={2}><WorkflowsPage /></ProtectedRoute>} />
            <Route path="webhooks" element={<ProtectedRoute minLevel={3}><WebhooksPage /></ProtectedRoute>} />

            {/* v3 — HR */}
            <Route path="leaves" element={<LeavesPage />} />
            <Route path="attendance" element={<AttendancePage />} />
            <Route path="performance" element={<PerformanceReviewsPage />} />

            {/* v4 — AI & Intelligence */}
            <Route path="products" element={<ProductCatalogPage />} />
            <Route path="2fa" element={<TwoFactorPage />} />
            <Route path="deal-approvals" element={<ProtectedRoute minLevel={2}><DealApprovalsPage /></ProtectedRoute>} />
            <Route path="comparison" element={<ProtectedRoute minLevel={2}><ComparisonPage /></ProtectedRoute>} />
            <Route path="team-availability" element={<ProtectedRoute minLevel={2}><TeamAvailabilityPage /></ProtectedRoute>} />
            <Route path="notification-settings" element={<NotificationSettingsPageV4 />} />
            <Route path="qr" element={<QRPage />} />
            <Route path="booking" element={<BookingManagePage />} />
            <Route path="email-tracking" element={<EmailTrackingPage />} />
            <Route path="dashboard-builder" element={<DashboardBuilderPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
        <Toaster position="top-right" toastOptions={{ duration: 3000 }} />
      </BrowserRouter>
    </Provider>
  );
}
