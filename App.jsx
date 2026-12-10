import React, { useEffect, useState } from "react";
import ForceGraph2D from "react-force-graph-2d";

const API = "http://localhost:8000";
const WORKSPACE = "default";

export default function App() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [graph, setGraph] = useState({ nodes: [], links: [] });
  const [selected, setSelected] = useState(null);
  const [status, setStatus] = useState("Checking backend...");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function loadGraph() {
    try {
      const response = await fetch(`${API}/graph/${WORKSPACE}`);
      if (!response.ok) throw new Error("Could not load graph. Check Neo4j.");
      setGraph(await response.json());
    } catch (error) { setMessage(error.message); }
  }

  useEffect(() => {
    fetch(`${API}/health`).then(r => r.json())
      .then(data => setStatus(`API: ${data.api} · Neo4j: ${data.neo4j}`))
      .catch(() => setStatus("Backend not running"));
    loadGraph();
  }, []);

  async function search() {
    if (query.trim().length < 2) return;
    setBusy(true); setMessage("");
    try {
      const response = await fetch(`${API}/search`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query, per_page: 10 })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Search failed");
      setResults(data.results || []);
    } catch (error) { setMessage(error.message); }
    finally { setBusy(false); }
  }

  async function ingest(id) {
    setBusy(true); setMessage("Ingesting paper. Local AI extraction may take a few minutes...");
    try {
      const response = await fetch(`${API}/ingest`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ openalex_id: id, workspace_id: WORKSPACE })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Ingestion failed");
      setSelected({ ...data.paper, ...data.tlc });
      setMessage("Paper ingested successfully.");
      await loadGraph();
    } catch (error) { setMessage(error.message); }
    finally { setBusy(false); }
  }

  return <main className="shell">
    <header>
      <div><p className="eyebrow">LOCAL AI · KNOWLEDGE GRAPH</p><h1>ResearchBridge <span>AI</span></h1>
      <p className="sub">Discover connections. Understand research. Find what is missing.</p></div>
      <div className="status">{status}</div>
    </header>

    <section className="search panel">
      <h2>Find academic papers</h2>
      <div className="searchbar">
        <input value={query} onChange={e => setQuery(e.target.value)}
          onKeyDown={e => e.key === "Enter" && search()}
          placeholder="Try: neural networks in healthcare" />
        <button onClick={search} disabled={busy}>{busy ? "Working..." : "Search OpenAlex"}</button>
      </div>
      {message && <p className="notice">{message}</p>}
      <div className="results">
        {results.map(p => <article className="paper" key={p.id}>
          <div><h3>{p.title}</h3><p>{(p.authors || []).slice(0, 4).join(", ")}{p.publication_year ? ` · ${p.publication_year}` : ""}</p>
          <small>{p.cited_by_count || 0} citations · OpenAlex ID: {p.id}</small></div>
          <button className="secondary" disabled={busy || !p.abstract} onClick={() => ingest(p.id)}>
            {p.abstract ? "Analyse & save" : "No abstract"}
          </button>
        </article>)}
      </div>
    </section>

    <section className="grid">
      <div className="panel graph-panel">
        <div className="section-heading"><div><p className="eyebrow">CONNECTED LITERATURE</p><h2>Knowledge graph</h2></div>
          <button className="secondary" onClick={loadGraph}>Refresh</button></div>
        {graph.nodes.length ? <ForceGraph2D graphData={graph} height={430}
          nodeLabel={n => `${n.name}${n.stub ? " (not ingested)" : ""}`}
          nodeColor={n => n.stub ? "#8792a2" : "#67d5bb"}
          linkColor={() => "#63718a"} linkDirectionalArrowLength={3}
          onNodeClick={node => setSelected({ id: node.id, title: node.name, stub: node.stub })} />
          : <div className="empty">Your research graph will appear here after you ingest papers.</div>}
        <p className="hint">Solid mint nodes are ingested papers. Grey nodes are citation stubs.</p>
      </div>
      <aside className="panel inspector">
        <p className="eyebrow">PAPER INSPECTOR</p><h2>Research insights</h2>
        {selected ? <>
          <h3>{selected.title || selected.name}</h3>
          {selected.publication_year && <p className="muted">{selected.publication_year}</p>}
          {selected.stub ? <p>This is a citation stub. Search for its OpenAlex ID to ingest it.</p> : <>
            <h4>Theory</h4><p>{selected.theory || "Select an ingested paper to view its analysis."}</p>
            <h4>Limitations</h4><p>{selected.limitations || "Not available."}</p>
            <h4>Conclusion</h4><p>{selected.conclusion || "Not available."}</p>
          </>}
        </> : <div className="empty">Select a paper in the graph or analyse a search result to inspect its TLC extraction.</div>}
      </aside>
    </section>
    <footer>ResearchBridge AI · Mini Project Prototype · Data from OpenAlex</footer>
  </main>;
}
