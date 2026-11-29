import { useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useSession } from "./useSession.jsx";
import { ApiError, navigateForApiError } from "../services/http.js";

export function useApiGuard() {
  const navigate = useNavigate();
  const { setUser } = useSession();

  return useCallback(
    (error) => {
      if (navigateForApiError(error, navigate, setUser)) {
        return true;
      }
      return false;
    },
    [navigate, setUser],
  );
}

export function safeErrorMessage(error, fallback = "The request could not be completed.") {
  if (error instanceof ApiError) {
    return error.message;
  }
  return fallback;
}
