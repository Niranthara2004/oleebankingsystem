import { useEffect } from "react";

export default function useDocumentTitle(title) {
  useEffect(() => {
    document.title = title ? `${title} | Olee SecureBank` : "Olee SecureBank";
  }, [title]);
}
