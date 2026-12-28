import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import AppShell from './components/AppShell';
import { AuthProvider } from './context/AuthContext';
import { CompareProvider } from './context/CompareContext';
import { ToastProvider } from './context/ToastContext';
import { WorkspaceProvider } from './context/WorkspaceContext';
import AboutPage from './pages/AboutPage';
import AssistantPage from './pages/AssistantPage';
import ComparePage from './pages/ComparePage';
import HomePage from './pages/HomePage';
import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import NotificationsPage from './pages/NotificationsPage';
import OffersPage from './pages/OffersPage';
import PriceTrackerPage from './pages/PriceTrackerPage';
import ProductDetailPage from './pages/ProductDetailPage';
import ProductsPage from './pages/ProductsPage';
import ProfilePage from './pages/ProfilePage';
import ReviewsPage from './pages/ReviewsPage';
import SignUpPage from './pages/SignUpPage';
import WishlistPage from './pages/WishlistPage';

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <CompareProvider>
            <WorkspaceProvider>
              <AppShell>
                <Routes>
                  <Route path="/" element={<LandingPage />} />
                  <Route path="/dashboard" element={<HomePage />} />
                  <Route path="/products" element={<ProductsPage />} />
                  <Route path="/products/:id" element={<ProductDetailPage />} />
                  <Route path="/compare" element={<ComparePage />} />
                  <Route path="/assistant" element={<AssistantPage />} />
                  <Route path="/ai-assistant" element={<AssistantPage />} />
                  <Route path="/wishlist" element={<WishlistPage />} />
                  <Route path="/price-tracker" element={<PriceTrackerPage />} />
                  <Route path="/offers" element={<OffersPage />} />
                  <Route path="/reviews" element={<ReviewsPage />} />
                  <Route path="/notifications" element={<NotificationsPage />} />
                  <Route path="/login" element={<LoginPage />} />
                  <Route path="/signup" element={<SignUpPage />} />
                  <Route path="/register" element={<Navigate to="/signup" replace />} />
                  <Route path="/profile" element={<ProfilePage />} />
                  <Route path="/about" element={<AboutPage />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </AppShell>
            </WorkspaceProvider>
          </CompareProvider>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  );
}
