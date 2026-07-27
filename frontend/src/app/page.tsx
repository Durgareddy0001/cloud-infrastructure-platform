"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

type RequestStatus = "PENDING" | "PENDING_REVIEW" | "IN_PROGRESS" | "COMPLETED" | "FAILED" | "CANCELLED";
type View = "dashboard" | "new-request" | "history";

type InfrastructureRequest = {
  request_id: string;
  application_name: string;
  environment: string;
  region: string;
  namespace: string;
  cpu: string;
  memory: string;
  node_pool: string;
  storage_bucket?: string | null;
  bigquery_dataset?: string | null;
  service_account?: string | null;
  failure_reason?: string | null;
  github_branch?: string | null;
  pull_request_number?: number | null;
  pull_request_url?: string | null;
  jira_issue_key?: string | null;
  jira_issue_url?: string | null;
  status: RequestStatus;
  created_at: string;
};

type RequestForm = {
  jira_issue_key: string;
  application_name: string;
  environment: string;
  region: string;
  namespace: string;
  cpu: string;
  memory: string;
  node_pool: string;
  bucket_required: boolean;
  bigquery_required: boolean;
  service_account_required: boolean;
  bucket_name: string;
  dataset_id: string;
  service_account_id: string;
};

type JiraIssue = {
  issue_key: string;
  summary: string;
  suggested_fields: Partial<RequestForm>;
};

type ApiErrorPayload = {
  detail?: string | Array<{ msg?: string }>;
};

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000/api/v1";
const statuses: RequestStatus[] = ["PENDING", "PENDING_REVIEW", "IN_PROGRESS", "COMPLETED", "FAILED", "CANCELLED"];
const pageSizes = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100];
const projectNames = ["parade", "marketing", "mrm", "cp", "crm"];
const initialForm: RequestForm = {
  jira_issue_key: "",
  application_name: "", environment: "dev", region: "asia-south1", namespace: "",
  cpu: "1", memory: "2Gi", node_pool: "existing-cluster",
  bucket_required: false, bigquery_required: false, service_account_required: false,
  bucket_name: "", dataset_id: "", service_account_id: "",
};

function estimateTokenUsage(request: InfrastructureRequest) {
  const payload = [
    request.application_name,
    request.environment,
    request.region,
    request.namespace,
    request.cpu,
    request.memory,
    request.node_pool,
    request.storage_bucket ?? "",
    request.bigquery_dataset ?? "",
    request.service_account ?? "",
  ].join(" ");

  const charCount = payload.trim().length;
  return Math.max(80, Math.round(charCount / 4));
}

function formatTokenCount(value: number) {
  if (value >= 1000) {
    return `${(value / 1000).toFixed(1)}k`;
  }
  return `${value}`;
}

function formatRequestedTime(value: string) {
  const requestedAt = new Date(value);
  if (Number.isNaN(requestedAt.getTime())) return "Unavailable";

  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(requestedAt);
}

async function getResponseError(response: Response, fallback: string) {
  try {
    const payload = await response.json() as ApiErrorPayload;
    if (typeof payload.detail === "string") return payload.detail;
    if (Array.isArray(payload.detail)) {
      const messages = payload.detail
        .map((item) => item.msg)
        .filter((message): message is string => Boolean(message));
      if (messages.length > 0) return messages.join(" ");
    }
  } catch {
    // Fall back to the caller's user-friendly message.
  }
  return fallback;
}

export default function Home() {
  const [requests, setRequests] = useState<InfrastructureRequest[]>([]);
  const [form, setForm] = useState<RequestForm>(initialForm);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [jiraLoading, setJiraLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [activeView, setActiveView] = useState<View>("dashboard");
  const [historyPage, setHistoryPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [searchFilter, setSearchFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [environmentFilter, setEnvironmentFilter] = useState("ALL");
  const [projectChoice, setProjectChoice] = useState("");
  const [customProjectName, setCustomProjectName] = useState("");

  const summary = useMemo(() => ({
    total: requests.length,
    pending: requests.filter((item) => item.status === "PENDING").length,
    progress: requests.filter((item) => item.status === "IN_PROGRESS").length,
    completed: requests.filter((item) => item.status === "COMPLETED").length,
    tokens: requests.reduce((total, item) => total + estimateTokenUsage(item), 0),
  }), [requests]);

  const filteredRequests = useMemo(() => {
    const searchTerm = searchFilter.trim().toLowerCase();
    return requests.filter((request) => {
      const matchesSearch = !searchTerm || [request.application_name, request.namespace]
        .some((value) => value.toLowerCase().includes(searchTerm));
      const matchesStatus = statusFilter === "ALL" || request.status === statusFilter;
      const matchesEnvironment = environmentFilter === "ALL" || request.environment === environmentFilter;
      return matchesSearch && matchesStatus && matchesEnvironment;
    });
  }, [environmentFilter, requests, searchFilter, statusFilter]);

  const totalHistoryPages = Math.max(1, Math.ceil(filteredRequests.length / pageSize));
  const visibleRequests = useMemo(() => {
    const firstRequest = (historyPage - 1) * pageSize;
    return filteredRequests.slice(firstRequest, firstRequest + pageSize);
  }, [filteredRequests, historyPage, pageSize]);

  const historyStart = filteredRequests.length === 0 ? 0 : (historyPage - 1) * pageSize + 1;
  const historyEnd = Math.min(historyPage * pageSize, filteredRequests.length);

  async function loadRequests() {
    try {
      const response = await fetch(`${API_URL}/requests`);
      if (!response.ok) throw new Error("Unable to load infrastructure requests.");
      const loadedRequests: InfrastructureRequest[] = await response.json();
      setRequests(loadedRequests);
      setHistoryPage(1);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load requests.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const requestTimer = window.setTimeout(() => { void loadRequests(); }, 0);
    return () => window.clearTimeout(requestTimer);
  }, []);

  function updateForm(field: keyof RequestForm, value: string | boolean) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function loadJiraIssue() {
    const issueKey = form.jira_issue_key.trim().toUpperCase();
    if (!issueKey) return;
    setJiraLoading(true); setError(""); setMessage("");
    try {
      const response = await fetch(`${API_URL}/jira/issues/${encodeURIComponent(issueKey)}`);
      if (!response.ok) throw new Error(await getResponseError(response, "Unable to load Jira ticket."));
      const issue: JiraIssue = await response.json();
      setForm((current) => ({
        ...current,
        ...issue.suggested_fields,
        jira_issue_key: issue.issue_key,
      }));
      if (typeof issue.suggested_fields.application_name === "string") {
        setProjectChoice("custom");
        setCustomProjectName(issue.suggested_fields.application_name);
      }
      setMessage(`Loaded ${issue.issue_key}: ${issue.summary}`);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to load Jira ticket.");
    } finally {
      setJiraLoading(false);
    }
  }

  async function createRequest(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true); setMessage(""); setError("");
    if (!form.namespace.trim() && !form.bucket_required && !form.bigquery_required && !form.service_account_required) {
      setError("Select at least one resource: provide a namespace or enable a storage bucket, BigQuery dataset, or service account.");
      setSubmitting(false);
      return;
    }
    if (form.bucket_required && !form.bucket_name.trim()) {
      setError("Provide a storage bucket name when bucket creation is True.");
      setSubmitting(false);
      return;
    }
    if (form.bigquery_required && !form.dataset_id.trim()) {
      setError("Provide a BigQuery dataset ID when dataset creation is True.");
      setSubmitting(false);
      return;
    }
    if (form.service_account_required && !form.service_account_id.trim()) {
      setError("Provide a service account ID when service account creation is True.");
      setSubmitting(false);
      return;
    }
    try {
      const response = await fetch(`${API_URL}/requests`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(form),
      });
      if (!response.ok) throw new Error(await getResponseError(response, "Unable to create the infrastructure request."));
      setForm(initialForm); setMessage("Infrastructure request created successfully.");
      setProjectChoice("");
      setCustomProjectName("");
      setActiveView("history");
      setHistoryPage(1);
      await loadRequests();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Unable to create request.");
    } finally { setSubmitting(false); }
  }

  async function updateStatus(requestId: string, status: RequestStatus) {
    const response = await fetch(`${API_URL}/requests/${requestId}/status`, {
      method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ status }),
    });
    if (!response.ok) { setError("Unable to update request status."); return; }
    await loadRequests();
  }

  async function deleteRequest(requestId: string) {
    if (!window.confirm("Delete this infrastructure request?")) return;
    const response = await fetch(`${API_URL}/requests/${requestId}`, { method: "DELETE" });
    if (!response.ok) { setError("Unable to delete request."); return; }
    setMessage("Infrastructure request deleted.");
    setHistoryPage(1);
    await loadRequests();
  }

  function selectView(view: View) {
    setActiveView(view);
    setMessage("");
    setError("");
  }

  function changePageSize(value: number) {
    setPageSize(value);
    setHistoryPage(1);
  }

  function selectProject(value: string) {
    setProjectChoice(value);
    if (value !== "custom") {
      setCustomProjectName("");
      updateForm("application_name", value);
    } else {
      updateForm("application_name", customProjectName);
    }
  }

  function updateCustomProjectName(value: string) {
    setCustomProjectName(value);
    updateForm("application_name", value);
  }

  function updateHistoryFilters(
    filter: "search" | "status" | "environment",
    value: string,
  ) {
    if (filter === "search") setSearchFilter(value);
    if (filter === "status") setStatusFilter(value);
    if (filter === "environment") setEnvironmentFilter(value);
    setHistoryPage(1);
  }

  const viewDetails: Record<View, { title: string; description: string }> = {
    dashboard: { title: "Dashboard", description: "Monitor your infrastructure requests from one place." },
    "new-request": { title: "New infrastructure request", description: "Create a namespace in the shared cluster and optional GCP resources." },
    history: { title: "Request history", description: "Review and manage infrastructure requests." },
  };
  const currentView = viewDetails[activeView];

  return (
    <div className="portal-shell">
      <aside className="sidebar">
        <div className="brand"><span>CP</span> google Cloud Platform</div>
        <nav>
          <button className={activeView === "dashboard" ? "active" : ""} onClick={() => selectView("dashboard")}>Dashboard</button>
          <button className={activeView === "new-request" ? "active" : ""} onClick={() => selectView("new-request")}>New request</button>
          <button className={activeView === "history" ? "active" : ""} onClick={() => selectView("history")}>Request history</button>
        </nav>
        <p className="sidebar-note">Sprint 2<br />Self-service portal</p>
      </aside>
      <main className="content">
        <header>
          <div><p className="eyebrow">INTERNAL DEVELOPER PLATFORM</p><h1>{currentView.title}</h1><p className="subtle">{currentView.description}</p></div>
          <button className="secondary" onClick={() => { setLoading(true); void loadRequests(); }}>Refresh</button>
        </header>
        {message && <p className="notice success">{message}</p>}
        {error && <p className="notice error">{error}</p>}
        {activeView === "dashboard" && <>
          <section className="summary-grid">
            <article><p>Total requests</p><strong>{summary.total}</strong></article>
            <article><p>Pending</p><strong>{summary.pending}</strong></article>
            <article><p>In progress</p><strong>{summary.progress}</strong></article>
            <article><p>Completed</p><strong>{summary.completed}</strong></article>
            <article><p>Estimated tokens</p><strong>{formatTokenCount(summary.tokens)}</strong></article>
          </section>
          <section className="card"><h2>Quick overview</h2><p className="subtle">Use the sidebar to create a request or review request history.</p></section>
        </>}
        {activeView === "new-request" && <section className="card">
          <h2>Create infrastructure request</h2><p className="subtle">Create an isolated namespace in marketing3-dev-gke and optional GCP resources.</p>
          <form onSubmit={createRequest} className="request-form">
            <label>Jira ticket <em>(optional)</em><input value={form.jira_issue_key} onChange={(event) => updateForm("jira_issue_key", event.target.value.toUpperCase())} placeholder="PLAT-123" pattern="[A-Z][A-Z0-9]+-[0-9]+" /><small>Enter a ticket key, then fetch its infrastructure fields.</small></label>
            <button type="button" className="secondary" disabled={jiraLoading || !form.jira_issue_key.trim()} onClick={() => void loadJiraIssue()}>{jiraLoading ? "Fetching Jira..." : "Fetch Jira ticket"}</button>
            <label>Project name<select required value={projectChoice} onChange={(event) => selectProject(event.target.value)}><option value="" disabled>Select a project</option>{projectNames.map((project) => <option key={project} value={project}>{project}</option>)}<option value="custom">Add a new project name</option></select></label>
            {projectChoice === "custom" && <label>New project name<input required value={customProjectName} onChange={(event) => updateCustomProjectName(event.target.value)} placeholder="payments" pattern="[a-z][a-z0-9-]*" title="Use lowercase letters, numbers, and hyphens; begin with a letter." /></label>}
            <label>Environment<select value={form.environment} onChange={(event) => updateForm("environment", event.target.value)}><option>dev</option><option>test</option><option>staging</option><option>prod</option></select></label>
            <label>Region<input required value={form.region} onChange={(event) => updateForm("region", event.target.value)} /></label>
            <label>Namespace <em>(optional)</em><input value={form.namespace} onChange={(event) => updateForm("namespace", event.target.value)} placeholder="payments-dev" /></label>
            <label>CPU<input required value={form.cpu} onChange={(event) => updateForm("cpu", event.target.value)} /></label>
            <label>Memory<input required value={form.memory} onChange={(event) => updateForm("memory", event.target.value)} /></label>
            <label>Node pool<input required value={form.node_pool} onChange={(event) => updateForm("node_pool", event.target.value)} /><small>Existing shared cluster; no node pool will be created.</small></label>
            <label>Create a storage bucket<select value={String(form.bucket_required)} onChange={(event) => updateForm("bucket_required", event.target.value === "true")}><option value="false">False</option><option value="true">True</option></select></label>
            {form.bucket_required && <label>Storage bucket name<input required value={form.bucket_name} onChange={(event) => updateForm("bucket_name", event.target.value)} placeholder="my-project-bucket" /></label>}
            <label>Create a BigQuery dataset<select value={String(form.bigquery_required)} onChange={(event) => updateForm("bigquery_required", event.target.value === "true")}><option value="false">False</option><option value="true">True</option></select></label>
            {form.bigquery_required && <label>BigQuery dataset ID<input required value={form.dataset_id} onChange={(event) => updateForm("dataset_id", event.target.value)} placeholder="my_project_dataset" /></label>}
            <label>Create a service account<select value={String(form.service_account_required)} onChange={(event) => updateForm("service_account_required", event.target.value === "true")}><option value="false">False</option><option value="true">True</option></select></label>
            {form.service_account_required && <label>Service account ID<input required value={form.service_account_id} onChange={(event) => updateForm("service_account_id", event.target.value)} placeholder="my-project-sa" /><small>The ID before @project-id.iam.gserviceaccount.com</small></label>}
            <p className="form-help">Select at least one resource. Namespace, bucket, BigQuery dataset, and service account are individually optional.</p>
            <button className="primary" disabled={submitting}>{submitting ? "Creating..." : "Create request"}</button>
          </form>
        </section>}
        {activeView === "history" && <section className="card">
          <div className="history-heading"><div><h2>Request history</h2><p className="subtle">Newest requests appear first.</p></div><label className="page-size">Rows per page<select value={pageSize} onChange={(event) => changePageSize(Number(event.target.value))}>{pageSizes.map((size) => <option key={size} value={size}>{size}</option>)}</select></label></div>
          <div className="history-filters"><input aria-label="Search request history" value={searchFilter} onChange={(event) => updateHistoryFilters("search", event.target.value)} placeholder="Search project or namespace" /><select aria-label="Filter by status" value={statusFilter} onChange={(event) => updateHistoryFilters("status", event.target.value)}><option value="ALL">All statuses</option>{statuses.map((status) => <option key={status} value={status}>{status.replace("_", " ")}</option>)}</select><select aria-label="Filter by environment" value={environmentFilter} onChange={(event) => updateHistoryFilters("environment", event.target.value)}><option value="ALL">All environments</option><option value="dev">Dev</option><option value="test">Test</option><option value="staging">Staging</option><option value="prod">Prod</option></select></div>
          {loading ? <p className="subtle">Loading requests...</p> : requests.length === 0 ? <p className="subtle">No requests yet. Create your first request above.</p> : filteredRequests.length === 0 ? <p className="subtle">No requests match the selected filters.</p> : (
            <div className="table-wrap"><table><thead><tr><th>Project</th><th>Environment</th><th>Resources</th><th>Requested time</th><th>Jira</th><th>GitHub</th><th>Reason</th><th>Tokens</th><th>Status</th><th>Actions</th></tr></thead><tbody>
              {visibleRequests.map((request) => <tr key={request.request_id}>
                <td><strong>{request.application_name}</strong><small>{request.namespace}</small></td>
                <td>{request.environment}<small>{request.region}</small></td>
                <td>{request.cpu} CPU · {request.memory}<small>{request.node_pool}</small></td>
                <td><small>{formatRequestedTime(request.created_at)}</small></td>
                <td>{request.jira_issue_url ? <a href={request.jira_issue_url} target="_blank" rel="noreferrer">{request.jira_issue_key}</a> : "—"}</td>
                <td>{request.pull_request_url ? <a href={request.pull_request_url} target="_blank" rel="noreferrer">PR #{request.pull_request_number}</a> : "—"}{request.github_branch && <small>{request.github_branch}</small>}</td>
                <td className="failure-reason" title={request.failure_reason ?? ""}>{request.failure_reason ?? "—"}</td>
                <td><strong>{formatTokenCount(estimateTokenUsage(request))}</strong><small>estimated</small></td>
                <td><span className={`status ${request.status.toLowerCase()}`}>{request.status.replace("_", " ")}</span></td>
                <td><select aria-label={`Status for ${request.application_name}`} value={request.status} onChange={(event) => void updateStatus(request.request_id, event.target.value as RequestStatus)}>{statuses.map((status) => <option key={status}>{status}</option>)}</select><button className="delete" onClick={() => void deleteRequest(request.request_id)}>Delete</button></td>
              </tr>)}
            </tbody></table></div>
          )}
          {!loading && filteredRequests.length > 0 && <div className="pagination"><span>Showing {historyStart}–{historyEnd} of {filteredRequests.length} matching requests</span><div><button className="secondary" disabled={historyPage === 1} onClick={() => setHistoryPage((page) => page - 1)}>Previous</button><span className="page-number">Page {historyPage} of {totalHistoryPages}</span><button className="secondary" disabled={historyPage === totalHistoryPages} onClick={() => setHistoryPage((page) => page + 1)}>Next</button></div></div>}
        </section>}
      </main>
    </div>
  );
}
