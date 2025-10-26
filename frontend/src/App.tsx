import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { Layout } from "./components/Layout";
import Auth from "./pages/Auth";
import Dashboard from "./pages/Dashboard";
import Providers from "./pages/Providers";
import Rules from "./pages/Rules";
import CustomRules from "./pages/CustomRules";
import Evaluate from "./pages/Evaluate";
import FraudCheck from "./pages/FraudCheck";
import Alerts from "./pages/Alerts";
import Cases from "./pages/Cases";
import MLModels from "./pages/MLModels";
import Dispositions from "./pages/Dispositions";
import Watchlists from "./pages/Watchlists";
import Investigation from "./pages/Investigation";
import Metrics from "./pages/Metrics";
import Users from "./pages/Users";
import NotFound from "./pages/NotFound";

const queryClient = new QueryClient();

const ProtectedRoute = ({ children }: { children: React.ReactNode }) => {
  const { isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return <Navigate to="/auth" replace />;
  }

  return <>{children}</>;
};

const AppRoutes = () => {
  const { isAuthenticated } = useAuth();

  return (
    <Routes>
      <Route
        path="/auth"
        element={isAuthenticated ? <Navigate to="/dashboard" replace /> : <Auth />}
      />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="providers" element={<Providers />} />
        <Route path="rules" element={<Rules />} />
        {/* <Route path="custom-rules" element={<CustomRules />} /> */}
        <Route path="evaluate" element={<FraudCheck />} />
        <Route path="alerts" element={<Alerts />} />
        <Route path="cases" element={<Cases />} />
        <Route path="ml-models" element={<MLModels />} />
        {/* <Route path="dispositions" element={<Dispositions />} /> */}
        {/* <Route path="watchlists" element={<Watchlists />} /> */}
        {/* <Route path="investigation" element={<Investigation />} /> */}
        {/* <Route path="metrics" element={<Metrics />} /> */}
        <Route path="users" element={<Users />} />
      </Route>
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
};

const App = () => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <Toaster />
      <Sonner />
      <BrowserRouter>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </BrowserRouter>
    </TooltipProvider>
  </QueryClientProvider>
);

export default App;
