import { useCallback, useMemo, useState } from "react";
import AppCard from "../../components/AppCard.jsx";
import DataTable from "../../components/DataTable.jsx";
import EmptyState from "../../components/EmptyState.jsx";
import ErrorPanel from "../../components/ErrorPanel.jsx";
import EventKindBadge from "../../components/EventKindBadge.jsx";
import LoadingState from "../../components/LoadingState.jsx";
import PageHeader from "../../components/PageHeader.jsx";
import StatusBadge from "../../components/StatusBadge.jsx";
import { useApiResource } from "../../hooks/useApiResource.js";
import useDocumentTitle from "../../hooks/useDocumentTitle.js";
import { fetchAdminActivity } from "../../services/admin.js";
import { formatTimestamp } from "../../utils/display.jsx";

function eventKind(eventType) {
  return typeof eventType === "string" && eventType.startsWith("ids.") ? "ids" : "audit";
}

export default function ActivityPage() {
  useDocumentTitle("Security activity");
  const load = useCallback(() => fetchAdminActivity(), []);
  const { data, error, loading, retry } = useApiResource(load);
  const events = data?.events ?? [];
  const [filter, setFilter] = useState("all");

  const visible = useMemo(() => {
    if (filter === "ids") {
      return events.filter((event) => eventKind(event.event_type) === "ids");
    }
    if (filter === "audit") {
      return events.filter((event) => eventKind(event.event_type) === "audit");
    }
    return events;
  }, [events, filter]);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Administrator"
        title="Security activity"
        description="IDS threshold alerts and routine audit events share security_logs. They stay distinguishable by event_type prefix."
      />
      <AppCard title="How events are labelled" description="IDS alerts use the ids. prefix. Everything else is an audit event.">
        <div className="flex flex-wrap gap-4">
          <div className="flex items-center gap-2">
            <EventKindBadge kind="ids" />
            <span className="text-sm text-base-content/70">ids.* threshold alerts</span>
          </div>
          <div className="flex items-center gap-2">
            <EventKindBadge kind="audit" />
            <span className="text-sm text-base-content/70">auth.*, access.*, banking.*</span>
          </div>
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wide text-base-content/55">Severity</span>
          <StatusBadge severity="info" />
          <StatusBadge severity="warning" />
          <StatusBadge severity="critical" />
        </div>
        <div className="mt-5 flex flex-wrap gap-2" role="group" aria-label="Filter security events">
          {[
            { id: "all", label: "All events" },
            { id: "ids", label: "IDS alerts" },
            { id: "audit", label: "Audit events" },
          ].map((option) => (
            <button
              key={option.id}
              type="button"
              className={`btn btn-sm ${filter === option.id ? "btn-primary" : "btn-outline"}`}
              aria-pressed={filter === option.id}
              onClick={() => setFilter(option.id)}
            >
              {option.label}
            </button>
          ))}
        </div>
      </AppCard>
      {error ? <ErrorPanel message={error} onRetry={retry} /> : null}
      {loading ? <LoadingState label="Loading security activity" /> : null}
      {!loading && !error ? (
        visible.length ? (
          <>
            <ul className="grid gap-3 xl:hidden">
              {visible.map((event, index) => (
                <li key={`${event.event_type}-${event.created_at}-${index}`} className="rounded-xl border border-base-300 bg-base-100 p-4 shadow-sm">
                  <div className="flex flex-wrap items-center gap-2">
                    <EventKindBadge kind={eventKind(event.event_type)} />
                    <StatusBadge severity={event.severity} />
                  </div>
                  <p className="mt-3 font-medium break-all">{event.event_type}</p>
                  <p className="mt-1 text-xs text-base-content/60">{formatTimestamp(event.created_at)}</p>
                  <p className="mt-2 text-xs text-base-content/60">IP {event.ip_address || "n/a"}</p>
                  <p className="mt-3 text-sm leading-relaxed text-base-content/75">{event.details || "—"}</p>
                </li>
              ))}
            </ul>
            <div className="hidden xl:block">
              <DataTable
                caption="Security logs"
                columns={["Kind", "Event type", "Severity", "Recorded at", "IP address", "Details"]}
                emptyMessage="No security-log events loaded. Details stay short and do not include secrets, keys, cookies, or hashes."
                rows={visible.map((event, index) => ({
                  key: `${event.event_type}-${event.created_at}-${index}`,
                  cells: [
                    <EventKindBadge kind={eventKind(event.event_type)} />,
                    event.event_type,
                    <StatusBadge severity={event.severity} />,
                    formatTimestamp(event.created_at),
                    event.ip_address || "n/a",
                    event.details || "—",
                  ],
                }))}
              />
            </div>
          </>
        ) : (
          <EmptyState
            title={filter === "all" ? "No security-log events loaded" : "No matching events in this view"}
            description="Details stay short and do not include secrets, keys, cookies, or hashes."
          />
        )
      ) : null}
    </div>
  );
}
