import AppAlert from "./AppAlert.jsx";
import AppButton from "./AppButton.jsx";

export default function ErrorPanel({ message, onRetry }) {
  if (!message) {
    return null;
  }

  return (
    <div className="space-y-3">
      <AppAlert tone="error">{message}</AppAlert>
      {onRetry ? (
        <AppButton type="button" variant="outline" onClick={onRetry}>
          Try again
        </AppButton>
      ) : null}
    </div>
  );
}
