import React from "react";
import { BrowserRouter, Routes, Route, useLocation } from "react-router-dom";
import Login from "./pages/Login";
import Home from "./pages/Home";
import Dashboard from "./pages/Dashboard";
import Departments from "./pages/admin/Departments";
import Users from "./pages/admin/Users";
import QuestionSets from "./pages/admin/QuestionSets";
import QuestionSetEditor from "./pages/admin/QuestionSetEditor";
import Assignments from "./pages/admin/Assignments";
import MyAssessments from "./pages/MyAssessments";
import TakeAssessment from "./pages/TakeAssessment";
import AssessmentResult from "./pages/AssessmentResult";
import RiskIndicators from "./pages/admin/RiskIndicators";
import TrainingContent from "./pages/admin/TrainingContent";
import TrainingAssignments from "./pages/admin/TrainingAssignments";
import MyTrainings from "./pages/MyTrainings";
import Reports from "./pages/admin/Reports";
import AuditLog from "./pages/admin/AuditLog";
import TopNav from "./components/TopNav";
import Topbar from "./components/Topbar";
import ProtectedRoute from "./components/ProtectedRoute";

function Layout({ children }) {
  const location = useLocation();
  const hideShell = location.pathname === "/login";
  if (hideShell) return children;
  return (
    <div className="app-shell">
      <TopNav />
      <Topbar />
      <main>{children}</main>
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Home />
              </ProtectedRoute>
            }
          />
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute allowedRoles={["admin", "manager"]}>
                <Dashboard />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/departments"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <Departments />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/users"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <Users />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/question-sets"
            element={
              <ProtectedRoute allowedRoles={["admin", "manager"]}>
                <QuestionSets />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/question-sets/:id"
            element={
              <ProtectedRoute allowedRoles={["admin", "manager"]}>
                <QuestionSetEditor />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/assignments"
            element={
              <ProtectedRoute allowedRoles={["admin", "manager"]}>
                <Assignments />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/risk-indicators"
            element={
              <ProtectedRoute allowedRoles={["admin", "manager"]}>
                <RiskIndicators />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/training-content"
            element={
              <ProtectedRoute allowedRoles={["admin", "manager"]}>
                <TrainingContent />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/training-assignments"
            element={
              <ProtectedRoute allowedRoles={["admin", "manager"]}>
                <TrainingAssignments />
              </ProtectedRoute>
            }
          />
          <Route
            path="/my-trainings"
            element={
              <ProtectedRoute>
                <MyTrainings />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/reports"
            element={
              <ProtectedRoute allowedRoles={["admin", "manager"]}>
                <Reports />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/audit"
            element={
              <ProtectedRoute allowedRoles={["admin"]}>
                <AuditLog />
              </ProtectedRoute>
            }
          />
          <Route
            path="/my-assessments"
            element={
              <ProtectedRoute>
                <MyAssessments />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessments/:id"
            element={
              <ProtectedRoute>
                <TakeAssessment />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessments/:id/result"
            element={
              <ProtectedRoute>
                <AssessmentResult />
              </ProtectedRoute>
            }
          />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

export default App;
